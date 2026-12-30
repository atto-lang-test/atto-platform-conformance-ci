#!/usr/bin/env python3
"""Measure actual streaming graph AOT execution and verify every checkpoint."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--backend", required=True, choices=("llvm", "cranelift", "net"))
    p.add_argument("--compiler-commit", required=True)
    p.add_argument("--runtime-commit")
    p.add_argument("--demo-root", required=True, type=Path)
    p.add_argument("--demo-commit", required=True)
    p.add_argument("--carriers", required=True, type=int, choices=(1, 4))
    p.add_argument("binary", type=Path)
    a = p.parse_args()
    demo = a.demo_root.resolve()
    commit = subprocess.check_output(["git", "-C", demo, "rev-parse", "HEAD"], text=True).strip()
    if commit != a.demo_commit:
        p.error("demo commit does not match checkout")
    spec = importlib.util.spec_from_file_location("graph_probe", demo / "tests/guest_probe.py")
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    binary = a.binary.resolve()
    env = dict(os.environ, ATTO_ROOT_CARRIERS=str(a.carriers))
    start = time.monotonic_ns()
    result = subprocess.run([binary], env=env, text=True, capture_output=True, timeout=60)
    seconds = (time.monotonic_ns() - start) / 1e9
    if result.returncode:
        raise RuntimeError((result.returncode, result.stdout, result.stderr))
    evidence = probe.verify(result.stdout)
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    if sys.platform == "darwin":
        rss //= 1024
    evidence.update(backend=a.backend, compiler_commit=a.compiler_commit,
                    runtime_commit=a.runtime_commit, demo_commit=commit,
                    binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
                    carriers=a.carriers, elapsed_seconds=seconds,
                    verified_lane_updates_per_second=2012 / seconds,
                    peak_rss_kib=rss)
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
