#!/usr/bin/env python3
"""What moved: the posture of every act, part by part, whether or not anything is over a limit. See README.md in this folder.

    python3 Tools/qa/body/posture.py <run folder or tape...> [--solve]              the ten acts whose posture moved most
    python3 Tools/qa/body/posture.py <run folder or tape...> [--solve] --approve    from now on this is what they are held against

Two comparisons, in one list:
  since approved   how far a part points from any way it pointed in the approved round (posture_approved.json)
  by the solves    how far the last solves of the game push a part from the pose they were given, for half the time or for seconds on end;
                   for an act that is known, only what they do more than when it was approved
A row is something to look at, not a fault: a cure moves limbs too. But what nobody meant to move stands here first.
Acts seen for less than two seconds are left out. Python with numpy.
"""
import argparse
import json
import os
from collections import defaultdict
from pathlib import Path
import subprocess
import sys

import numpy as np

from body_check import name_of, tapes, tool

STORE = Path(__file__).resolve().parent / "posture_approved.json"


def apart(a, b):
    return np.degrees(np.arccos(np.clip(a @ b, -1., 1.)))


def unit(v):
    return v / max(float(np.linalg.norm(v)), 1e-6)


def covering(q):
    """A few directions that between them stand for all that was seen, but for the odd moment. (An act may be done with either arm: there is no middle.)"""
    mid = unit(q.mean(axis=0))
    q = q[apart(q, mid) <= np.percentile(apart(q, mid), 97) + 1.]
    picked = [q[int(np.argmin(apart(q, mid)))]]
    near = apart(q, picked[0])
    while near.max() > 10. and len(picked) < 12:
        picked.append(q[int(np.argmax(near))])
        near = np.minimum(near, apart(q, picked[-1]))
    return np.array(picked)


def longest(t, over):
    best = run = 0.
    for i in range(1, len(t)):
        run = run + (t[i] - t[i - 1]) if over[i] and over[i - 1] and t[i] - t[i - 1] < .5 else 0.
        best = max(best, run)
    return best


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--solve", action="store_true", help="run the last solve of this source tree on the poses, without the game")
    ap.add_argument("--approve", action="store_true", help="only for a round somebody has looked at and found good")
    ap.add_argument("--top", type=int, default=10)
    o = ap.parse_args()
    env = dict(os.environ, **({"SOLVE": "1"} if o.solve else {}))
    acts, joints = defaultdict(list), []
    text = subprocess.run([str(tool("posture")), *map(str, tapes(o.runs))], check=True, capture_output=True, text=True, env=env).stdout
    for line in text.splitlines():
        f = line.split("\t")
        if f[0] == "#parts":
            joints = f[1:]
            continue
        stage, frame, who, t, label, seated, kneel, garment = f[:8]
        acts[name_of(label, {"seated": seated, "kneel": kneel})].append((stage, frame, who, float(t), garment, [float(x) for j in f[8:] for x in j.split()]))
    old = json.loads(STORE.read_text()) if STORE.exists() else {}
    rows, new = [], {}
    for act, seen in acts.items():
        if len(seen) < 20:
            continue
        data = np.array([s[5] for s in seen]).reshape(len(seen), len(joints), 4)
        people = defaultdict(list)
        for i, s in enumerate(seen):
            people[s[0], s[2]].append(i)
        moved = []
        for j, joint in enumerate(joints):
            q, by = data[:, j, :3], data[:, j, 3]
            q = q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-6)
            half, much = float(np.median(by)), float(np.percentile(by, 95))
            new.setdefault(act, {})[joint] = [[[round(float(x), 2) for x in d] for d in covering(q)], len(seen), round(half), round(much)]
            was = old.get(act, {}).get(joint)
            if was:
                off = np.min([apart(q, unit(np.array(d))) for d in was[0]], axis=0)
                hold = max(longest([seen[i][3] for i in p], off[p] > 25.) for p in people.values())
                far = float(np.percentile(off, 90))
                # (Few moments then, and much is new that is not wrong.)
                sure = min(1., (was[1] / 100.) ** .5)
                moved.append((max(far, float(off.max()) * min(1., hold / 6.)) * sure, "since approved", joint, f"{np.median(off):.0f} usually, {off.max():.0f} at most, {hold:.0f} s on end", int(np.argmax(off))))
            # (Known and approved: only what the solves do more of than they did then.)
            hold = max((longest([seen[i][3] for i in p], by[p] > 25.) for p in people.values()), default=0.)
            more = max(half - (was[2] if was else 0.), (much - (was[3] if was else 0.)) * min(1., hold / 6.))
            if more > 12.:
                i = int(np.argmax(by))
                moved.append((more, "by the solves", joint, f"{half:.0f} usually, {by[i]:.0f} at most, {hold:.0f} s on end", i))
        if moved:
            moved.sort(key=lambda m: -m[0])
            rows.append((moved[0][0], act, moved, seen))
    if o.approve:
        old.update(new)
        STORE.write_text("{\n" + ",\n".join(f"{json.dumps(a)}: {json.dumps(old[a], separators=(',', ':'))}" for a in sorted(old)) + "\n}\n")
        print(f"approved: {len(new)} acts, {len(old)} in all")
        return 0
    rows.sort(key=lambda r: -r[0])
    known = sum(a in old for a in new)
    print(f"POSTURE: {len(new)} acts, {known} of them known from an approved round. The {min(o.top, len(rows))} that moved most, to look at (degrees):")
    for score, act, moved, seen in rows[:o.top]:
        for n, (much, kind, joint, words, i) in enumerate(moved[:2]):
            if n and much < 20.:
                continue
            s = seen[i]
            print(f"{act[:36] if not n else '':36} {joint:18} {much:4.0f}  {kind:15} {words:42} {s[0]} {s[1]}:{s[2]} {s[4].replace('SKM_Orbital_', '')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
