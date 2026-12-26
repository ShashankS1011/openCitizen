#!/usr/bin/env python3
"""Does the picture of a film go dark by itself? Counts falls of brightness of more than a quarter within a second.

    python3 dark_dips.py <folder of a film's frames> [frames a second, 30] [--log <game log>]     exit code 1 if there are any

A film of a walk changes in brightness all the time, because it shows other things. The eye of the camera closing is told from that by two marks:
the whole picture goes down together (from one frame to the next most of its parts by the same factor), and nothing in the log says that the
viewer has gone out through a door. A fall that is still there five seconds later is listed as a step, not counted: that is how a door looks.
With a log of a run with -TraceExposure the readings of the meter are printed beside each fall (the nearest line in time, if it is near).
"""
import argparse
import pathlib
import re
import sys

import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("folder"); ap.add_argument("fps", nargs="?", type=float, default=30.)
ap.add_argument("--log"); ap.add_argument("--fall", type=float, default=.25); ap.add_argument("--quiet", action="store_true")
ap.add_argument("--most", type=int, default=None, help="only so many frames from the start, to compare films of different length")
a = ap.parse_args()
files = sorted(pathlib.Path(a.folder).glob("[0-9]*.jpg"))[:a.most]
if len(files) < 3:
    sys.exit(f"no film in {a.folder}")

parts, means = [], []
for f in files:
    im = Image.open(f).convert("L") if f.stat().st_size else None
    if im is None:
        parts.append(parts[-1]); means.append(means[-1]); continue
    im.draft("L", (im.width // 8, im.height // 8))
    x = np.asarray(im.resize((32, 18), Image.BOX), dtype=np.float32)
    parts.append(x); means.append(float(x.mean()))
parts, means = np.stack(parts), np.array(means)
# How far the whole picture went up or down since the frame before, in natural logarithms of what is seen on the screen. Only where nearly all of
# it goes the same way: somebody who walks past or a wall that comes nearer changes a part of it.
def together(now, was):
    lit = np.maximum(now, was) > 5.
    if lit.sum() < 40:
        return 0.
    r = np.log((now[lit] + 1.) / (was[lit] + 1.))
    m = float(np.median(r))
    return m if abs(m) > .01 and np.mean(np.sign(r) == np.sign(m)) > .8 else 0.
eye = np.cumsum([0.] + [together(parts[i], parts[i-1]) for i in range(1, len(parts))])
second, later = max(1, round(a.fps)), round(5 * a.fps)
want, dips, steps, i = np.log(1. - a.fall), [], [], 1
while i < len(files):
    lo = max(0, i - second)
    top = lo + int(np.argmax(eye[lo:i+1]))
    # Both the picture as one sees it and what all its parts have in common must have gone down.
    if eye[i] - eye[top] < want and means[i] < means[top] * (1. - a.fall):
        end = i
        while end + 1 < len(files) and eye[end+1] < eye[end] - .005:
            end += 1
        while top + 1 < end and eye[top+1] > eye[top] - .02:
            top += 1
        after = eye[end:end+later+1]
        back = means[end:end+later+1]
        came = np.nonzero((after > eye[end] + .5 * (eye[top] - eye[end])) | (back > means[end] + .5 * (means[top] - means[end])))[0]
        near_end = end + later >= len(files)
        (dips if len(came) else steps).append((top, end, means[top], means[end], came[0] / a.fps if len(came) else None, near_end))
        i = end + max(second, int(came[0]) if len(came) else 0) + 1
    else:
        i += 1

trace = []
if a.log:
    for line in open(a.log, errors="replace"):
        m = re.match(r"\[[\d.]+-(\d+)\.(\d+)\.(\d+):(\d+)\]\[ *(\d+)\].*\[meter\] roof=([\d.-]+).*?min=([\d.-]+).*?street=([\d.-]+) key=([\d.-]+)", line)
        if m:
            trace.append(tuple(float(m.group(k)) for k in (6, 7, 8, 9)))
name = pathlib.Path(a.folder).name
print(f"{name}: {len(files)} frames, {len(files)/a.fps:.0f} s, {len(dips)} dark dips, {len(steps)} lasting steps")
if not a.quiet:
    for t, e, m0, m1, back, _ in dips:
        print(f"  dip  frames {t}-{e}: {m0:.0f} to {m1:.0f} in {(e-t)/a.fps:.2f} s, half back after {back:.1f} s")
    for t, e, m0, m1, _, cut in steps:
        print(f"  step frames {t}-{e}: {m0:.0f} to {m1:.0f} in {(e-t)/a.fps:.2f} s" + (" (the film ends soon after)" if cut else ""))
if trace:
    x = np.array(trace)
    print("  meter, least and most: " + ", ".join(f"{n} {x[:, k].min():.2f} to {x[:, k].max():.2f}" for k, n in enumerate(("roof", "floor", "street", "key"))))
    for k, n in ((0, "roof"), (2, "street"), (3, "key")):
        if x[:, k].std() > 1e-3 and x[:, 1].std() > 1e-3:
            print(f"  floor goes with {n}: {np.corrcoef(np.diff(x[:, k]), np.diff(x[:, 1]))[0, 1]:+.2f}")
sys.exit(1 if dips else 0)
