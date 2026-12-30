#!/usr/bin/env python3
"""Execute Spin's actual LLVM or Cranelift HTTP actor on the shared native transport."""
import argparse
import concurrent.futures
import hashlib
import http.client
import json
import os
from pathlib import Path
import selectors
import signal
import subprocess
import time

RUNTIME_OBJECTS = (
    'NativeActorScheduler', 'ActorOwnedI64Heap', 'NativeOresVM', 'NativeActorFuture',
    'SourceActorBootstrap', 'NativeExecutionContextStore', 'NativeContinuationStore',
    'NativeAwaitTraceBridge', 'NativeLogicalTrace', 'NativeActorLogicalFramesV1',
    'NativeStringRegion', 'SourceActorStringIngress',
)
PAYLOADS = (b'', b'actual source echo', 'é😀中\x00ok'.encode(), b'x' * 8192)


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()


def identity(root):
    if Path(git(root, 'rev-parse', '--show-toplevel')).resolve() != root:
        raise ValueError(f'Expected checkout root: {root}')
    if git(root, 'status', '--porcelain', '--untracked-files=all', '--ignore-submodules=none'):
        raise ValueError(f'Expected clean checkout: {root}')
    return {'commit': git(root, 'rev-parse', 'HEAD'), 'tree': git(root, 'rev-parse', 'HEAD^{tree}')}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def listener(process):
    deadline = time.monotonic() + 10
    line = bytearray()
    with selectors.DefaultSelector() as selector:
        selector.register(process.stdout, selectors.EVENT_READ)
        while len(line) < 512:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not selector.select(remaining):
                raise TimeoutError('native test transport did not announce listener')
            byte = os.read(process.stdout.fileno(), 1)
            if not byte:
                raise RuntimeError('native test transport exited before listener announcement')
            if byte == b'\n':
                break
            line.extend(byte)
        else:
            raise ValueError('invalid listener announcement length')
    fields = line.decode('ascii').split()
    if not fields or fields[0] != 'LISTENING':
        raise ValueError('invalid listener announcement')
    pairs = [field.split('=', 1) for field in fields[1:]]
    values = dict(pairs)
    if len(values) != len(pairs) or not 1 <= int(values['port']) <= 65535:
        raise ValueError('invalid listener port')
    return int(values['port'])


def verify_client(port):
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
    try:
        for payload in PAYLOADS:
            conn.request('POST', '/any-path', body=payload)
            response = conn.getresponse()
            body = response.read()
            if response.status != 200 or response.getheader('Content-Type') != 'text/plain; charset=utf-8' or body != payload:
                raise AssertionError((response.status, response.getheaders(), body[:64]))
    finally:
        conn.close()
    return len(PAYLOADS)


def build(spin, llvm, compiler, clang, cxx, output, backend):
    include = llvm / 'src/main/cpp'
    runtime = include / 'oreslang/runtime'
    # Compile only trusted runtime code. In Cranelift mode no LLVM source
    # compiler or reference native guest is invoked, linked, or executed.
    with (output / 'transport-build.log').open('wb') as log:
        for name in RUNTIME_OBJECTS:
            subprocess.run([clang, '-O2', '-g', '-std=c11', '-pthread', '-I', str(include),
                            '-c', str(runtime / f'{name}.c'), '-o', str(output / f'{name}.o')],
                           stdout=log, stderr=subprocess.STDOUT, check=True, timeout=90)
    guest = spin / 'verification/http_text_actor.atto'
    obj = output / 'spin-echo.o'
    binary = output / 'spin-http-text-server'
    ir = None
    if backend == 'llvm':
        ir = output / 'spin-echo.ll'
        with ir.open('wb') as file:
            subprocess.run([str(compiler), str(guest)], stdout=file, check=True, timeout=90)
        subprocess.run([clang, '-O2', '-g', '-x', 'ir', '-c', str(ir), '-o', str(obj)], check=True, timeout=90)
    else:
        with obj.open('wb') as file:
            subprocess.run([str(compiler), 'emit-hosted-http-actor-object-v1', str(guest)],
                           stdout=file, check=True, timeout=90)
    if not obj.stat().st_size:
        raise RuntimeError('source compiler emitted an empty actor object')
    symbols = [f'-Doreslang_actor_HttpWorker_{name}=oreslang_actor_HttpTextEcho_{name}' for name in
               ('init', 'receive_string', 'http_terminal', 'http_execution_domain', 'http_heap_slots')]
    subprocess.run([cxx, '-O2', '-g', '-std=c++17', '-pthread', '-I', str(include),
                    *symbols, str(llvm / 'examples/native-http/server.cpp'),
                    str(runtime / 'NativeHttpActorTurn.cpp'), str(obj),
                    *(str(output / f'{name}.o') for name in RUNTIME_OBJECTS),
                    '-o', str(binary)], check=True, timeout=120)
    return binary, ir, obj


def execute(binary, output, carriers):
    with (output / 'guest.stderr.log').open('w+') as log:
        process = subprocess.Popen([str(binary), '0', '16', str(carriers)], stdout=subprocess.PIPE, stderr=log, text=True)
        try:
            port = listener(process)
            with concurrent.futures.ThreadPoolExecutor(max_workers=50) as clients:
                count = sum(clients.map(verify_client, [port] * 50))
            process.send_signal(signal.SIGTERM)
            stdout, _ = process.communicate(timeout=20)
            log.seek(0)
            errors = log.read()
            if process.returncode != 0 or errors:
                raise RuntimeError((process.returncode, errors))
            metrics = json.loads(stdout.strip())
            if (count != 200 or metrics['accepted'] != count or metrics['completed'] != count
                    or metrics['response_await_ready'] != count or metrics['response_await_failed']
                    or metrics['transport_errors'] or metrics['guest_scheduler_completed'] != 2 * count
                    or metrics['scheduler_carriers'] != carriers or metrics['pending_io_watches']
                    or metrics['pending_timers'] or metrics['isolated_domains'] or metrics['isolated_carriers']
                    or metrics['transport_io_turns'] <= 0 or metrics['transport_control_turns'] <= 0
                    or metrics['scheduler_completed'] != metrics['guest_scheduler_completed']
                        + metrics['transport_io_turns'] + metrics['transport_control_turns'] + metrics['transport_timer_turns']):
                raise AssertionError(metrics)
            return count, metrics
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spin', type=Path, required=True)
    parser.add_argument('--llvm', type=Path, required=True, help='clean native runtime checkout (and LLVM compiler source by default)')
    parser.add_argument('--cranelift', type=Path, help='clean Cranelift compiler checkout, using the same pinned native runtime')
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='a new directory outside the source checkouts')
    parser.add_argument('--carriers', type=int, choices=range(1, 65), default=4)
    parser.add_argument('--clang', default='clang')
    parser.add_argument('--cxx', default='clang++')
    args = parser.parse_args()
    spin, llvm, compiler, output = (p.resolve() for p in (args.spin, args.llvm, args.compiler, args.output))
    cranelift = args.cranelift.resolve() if args.cranelift else None
    backend = 'cranelift' if cranelift else 'llvm'
    roots = [spin, llvm] + ([cranelift] if cranelift else [])
    if any(output.is_relative_to(root) for root in roots):
        raise ValueError('output must be outside the source checkouts')
    spin_identity, llvm_identity = identity(spin), identity(llvm)
    cranelift_identity = identity(cranelift) if cranelift else None
    compiler_hash = digest(compiler)
    output.mkdir(parents=True, exist_ok=False)
    binary, ir, obj = build(spin, llvm, compiler, args.clang, args.cxx, output, backend)
    count, metrics = execute(binary, output, args.carriers)
    if (identity(spin) != spin_identity or identity(llvm) != llvm_identity or digest(compiler) != compiler_hash
            or (cranelift and identity(cranelift) != cranelift_identity)):
        raise RuntimeError('source or compiler changed during verification')
    result = {'status': 'PARTIAL', 'slice': 'Spin verification/http_text_actor.atto',
              'backend': backend, 'spin': spin_identity, 'llvm': llvm_identity,
              'native_runtime': llvm_identity, 'compiler_sha256': compiler_hash,
              **({'cranelift': cranelift_identity} if cranelift else {}),
              'source_sha256': digest(spin / 'verification/http_text_actor.atto'),
              'import_sha256': digest(spin / 'src/http_text.atto'),
              'ir_sha256': digest(ir) if ir else None, 'object_sha256': digest(obj), 'binary_sha256': digest(binary),
              'checks': count, 'requested_carriers': args.carriers, 'metrics': metrics, 'result': 'PASS'}
    (output / 'receipt.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
