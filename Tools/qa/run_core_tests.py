#!/usr/bin/env python3
"""Run the planet library's tests in parts side by side: run_core_tests.py <core_tests> [parts]

Every test runs exactly once. The parts say how many tests they ran and how many there are; if the sum is not the whole, that is a failure."""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor


def main() -> int:
    program = sys.argv[1]
    parts = int(sys.argv[2]) if len(sys.argv) > 2 else max(1, min(4, os.cpu_count() or 1))
    with ThreadPoolExecutor(parts) as pool:
        runs = list(pool.map(lambda k: subprocess.run([program, f"{k}/{parts}"], capture_output=True, text=True), range(parts)))
    ran, whole, checks, bad, slow = 0, set(), 0, [], []
    for k, run in enumerate(runs):
        print(run.stdout, end="")
        print(run.stderr, end="", file=sys.stderr)
        last = re.search(r"(\d+) of (\d+) tests, (\d+) checks, (\d+) failed tests", run.stdout)
        if run.returncode or not last:
            bad.append(f"part {k}/{parts} ended with {run.returncode}")
        if last:
            ran, checks = ran + int(last[1]), checks + int(last[3])
            whole.add(int(last[2]))
        bad += re.findall(r"^FAIL .*", run.stdout, re.M)
        slow += [(float(s), name) for name, s in re.findall(r"^\S+\s+(\S+) \(([\d.]+) s\)", run.stdout, re.M)]
    if whole != {ran}:
        bad.append(f"{ran} tests ran, there are {sorted(whole)}")
    print(f"\nall {parts} parts: {ran} tests, {checks} checks. Slowest: " + ", ".join(f"{name} {s:.0f} s" for s, name in sorted(slow, reverse=True)[:5]))
    for line in bad:
        print("NOT GOOD:", line)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
