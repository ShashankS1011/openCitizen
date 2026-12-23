#!/usr/bin/env python3
"""No tables inside a thread. What a `thread_local` holds itself comes off the stack of every thread, and the engine starts some with 128 KB:
once it was 132 KB, and the game ended before its first line. A table belongs on the heap, with a thread_local pointer to it."""
import re, sys
from pathlib import Path

SMALL = {"kept[4]"} # 608 bytes (PlanetWildland.inl)
bad = []
for path in sorted((Path(__file__).resolve().parents[2] / "Source").rglob("*")):
    if path.suffix not in (".cpp", ".h", ".inl"): continue
    for number, line in enumerate(path.read_text(errors="ignore").splitlines(), 1):
        found = re.search(r"\bthread_local\b[^;=({]*?\b(\w+\s*\[[^\]]*\])", line.split("//")[0])
        held = re.search(r"\bthread_local\b[^;]*\b(std::array|TStaticArray)\s*<", line.split("//")[0])
        if held or (found and "unique_ptr" not in line and found[1].replace(" ", "") not in SMALL): bad.append(f"{path.name}:{number}: {line.strip()[:120]}")
print("tables inside a thread: " + ("none" if not bad else "\n  ".join([""] + bad)))
sys.exit(1 if bad else 0)
