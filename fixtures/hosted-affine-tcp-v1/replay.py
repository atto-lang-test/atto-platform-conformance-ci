#!/usr/bin/env python3
"""Run a native source guest against an independent real loopback peer."""
import argparse
import os
import select
import socket
import subprocess
import time


def exact(peer, size):
    result = bytearray()
    while len(result) < size:
        chunk = peer.recv(size - len(result))
        if not chunk:
            raise AssertionError("premature EOF")
        result.extend(chunk)
    return bytes(result)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--carriers", required=True, type=int, choices=(1, 4))
    p.add_argument("command", nargs=argparse.REMAINDER)
    a = p.parse_args()
    command = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not command:
        p.error("provide a compiled guest command after --")
    env = dict(os.environ, ATTO_ROOT_CARRIERS=str(a.carriers))
    guest = subprocess.Popen(command + ["--allow-net-listen=127.0.0.1:0"], env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        if not select.select([guest.stdout], [], [], 15)[0]:
            raise AssertionError("listener did not announce")
        port = int(guest.stdout.readline())
        payload = bytes([1, 0, 255, 13, 10, 2, 128])
        with socket.create_connection(("127.0.0.1", port), timeout=5) as peer:
            assert exact(peer, 4) == bytes([0, 255, 13, 10])
            peer.sendall(payload[:2])
            time.sleep(.02)
            peer.sendall(payload[2:])
            peer.shutdown(socket.SHUT_WR)
            assert exact(peer, len(payload)) == payload
            assert peer.recv(1) == b""
        stdout, stderr = guest.communicate(timeout=10)
        assert guest.returncode == 0, (guest.returncode, stdout, stderr)
    finally:
        if guest.poll() is None:
            guest.kill()
            guest.wait()
    denied = subprocess.run(command, env=env, capture_output=True, timeout=10)
    assert denied.returncode != 0, "missing network grant was accepted"
    print("PASS binary split, independent half progress, EOF, and denied listener")


if __name__ == "__main__":
    main()
