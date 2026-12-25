"""Outcrops: whole bodies of rock standing out of a meadow (numpy, scipy). Used by import job `outcrops`.

One rock, not a heap: a closed core, cut into tall slabs that all lean the same way by joints running right through it. Slabs break
off at different heights, lower ones stand before them, both ends fall to the height of a knee. The fine
relief is the scan's own (worked back from its normal picture), laid on where its colour picture lies as well.

    build_outcrops.py <normal picture, green down> <out folder> [name ...]

Written per form: <name>.npz with points (m, x along the strike, -y the steep side, z up from the turf), faces, uv, and what the
lie of the rock says of it (r: hollow, g: ledge that holds soil, b: how near the turf it is); and <name>.glb for the import, in
centimetres' terms of the game x along the strike and y out of the steep side. Its vertex colour is 1 less those marks: the scans,
which have none, are white and so are never taken for hollows; alpha is 0 for whole outcrops and blocks, by which the shader knows them.
"""
import json
import os
import struct
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage, sparse

DEEP = 7.0      # m the body goes on under the turf, for land that is not level
TILE = 3.2      # m of rock to one scan picture

# name: seed, length, height, depth, lean of the slabs along the strike and backwards (deg), slab width, how much it is broken
FORMS = {
    "crag_a": (11, 104.0, 21.0, 26.0, 24.0, 12.0, 5.6, 0.50),
    "crag_b": (23, 72.0, 15.0, 20.0, 18.0, 14.0, 4.8, 0.55),
    "crag_c": (37, 52.0, 9.5, 14.0, 24.0, 9.0, 3.5, 0.60),
    "crag_d": (41, 34.0, 5.6, 10.0, 19.0, 14.0, 2.4, 0.70),
    "crag_e": (59, 19.0, 3.0, 7.0, 23.0, 10.0, 1.6, 0.75),
    # Another region's: thinner slabs that lie farther over.
    "crag_f": (71, 96.0, 17.0, 24.0, 29.0, 8.0, 4.6, 0.60),
    "crag_g": (83, 66.0, 15.5, 18.0, 33.0, 10.0, 3.1, 0.45),
    "crag_h": (97, 58.0, 8.0, 14.0, 38.0, 6.0, 2.5, 0.70),
    "crag_i": (101, 31.0, 6.4, 9.0, 34.0, 9.0, 1.8, 0.55),
    "crag_j": (113, 23.0, 2.6, 7.0, 37.0, 7.0, 1.3, 0.75),
}

# What fell off them: broken along the same joints. seed, length, depth, height (m)
BLOCKS = {"block_a": (3, 3.0, 2.1, 1.7), "block_b": (8, 3.0, 1.5, 1.1), "block_c": (15, 3.0, 2.4, 2.3), "block_d": (21, 3.0, 1.7, 0.75)}

# What gathers at their foot: earth and turf with the chips of the wall in it, highest where it leans on the rock. seed, length along the wall, reach
# downhill, height (m), stones
BANKS = {"foot_a": (5, 6.4, 3.0, 0.75, 95), "foot_b": (12, 4.6, 2.2, 0.50, 60), "foot_c": (27, 8.5, 4.2, 0.95, 150)}


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


class Noise:
    """Smooth noise of about -1..1 anywhere in space, from one box of random numbers that repeats after 64 cells."""

    def __init__(self, seed):
        rng = np.random.default_rng(seed)
        box = rng.standard_normal((64, 64, 64)).astype(np.float32)
        self.box = ndimage.spline_filter(box, order=3, mode="grid-wrap").astype(np.float32)
        self.shift = rng.uniform(0, 64, 3)

    def __call__(self, x, y, z, wave):
        at = [np.asarray(q, np.float32) / wave + s for q, s in zip((x, y, z), self.shift)]
        at = np.broadcast_arrays(*at)
        return ndimage.map_coordinates(self.box, at, order=3, mode="grid-wrap", prefilter=False, output=np.float32) * 1.1


def wide(n, x, y, z, order, wave, every=5):
    """Noise of long waves over the whole box, asked at every fifth cell and drawn out between: the same to a finger's breadth, and minutes faster."""
    ends = [np.append(q[::every], q[-1] + every * (q[1] - q[0])) for q in (x, y, z)]
    grid = np.meshgrid(*ends, indexing="ij", copy=False)
    a = n(*(grid[k] for k in order), wave)
    for axis, q in enumerate((x, y, z)):
        at = np.arange(len(q)) / every
        low = at.astype(int)
        t = (at - low).astype(np.float32).reshape([-1 if k == axis else 1 for k in range(3)])
        a = np.take(a, low, axis) * (1 - t) + np.take(a, low + 1, axis) * t
    return a


def union(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def polytope(rng, x, y, z, half, planes, cuts, chips, plates, step, worn=0.0, covered=False):
    """Distance to one broken block in its own box (x, y, z from its middle): flat faces a little out of true, corners and edges cut off by planes, and chips
    out of the edges, each with two flat faces of its own. Everything meets in edges; only `worn` metres of the topmost corners are rubbed round.
    covered: another block lies on it, so nothing breaks out of its edges above and below (that left dark mouths in the joints)."""
    d = np.full(x.shape, -1e3, np.float32)
    for n, reach in planes:
        d = np.maximum(d, n[0] * x + n[1] * y + n[2] * z - reach)
    round_ = d if worn > 0 else None
    for _ in range(cuts):
        n = rng.choice([-1.0, 1.0], 3) * rng.uniform(0.35, 1.0, 3)
        if rng.random() < 0.6:
            n[rng.integers(3)] *= 0.12
        n /= np.linalg.norm(n)
        reach = float((np.abs(n) * half).sum())
        d = np.maximum(d, n[0] * x + n[1] * y + n[2] * z - max(reach - rng.uniform(0.10, 0.34) * half.min(), 0.55 * reach))
    for _ in range(chips):
        # On an edge of the box: two of its sides, some length along the third.
        k = 2 if covered else rng.integers(3)
        a, b = [(k + 1) % 3, (k + 2) % 3][:: rng.choice([-1, 1])]
        q = (x, y, z)
        u, v = q[a] * (1 if a == 2 else rng.choice([-1, 1])), q[b] * (1 if b == 2 else rng.choice([-1, 1]))
        w = q[k] - rng.uniform(-0.9, 0.9) * half[k]
        deep, tall, run = min(0.7, rng.uniform(0.08, 0.30) * half[a]), min(1.5, rng.uniform(0.15, 0.55) * half[b]), rng.uniform(0.2, 0.7) * half[k]
        lean1, lean2, lean3 = rng.uniform(-0.25, 0.25, 3)
        hole = np.maximum(half[a] - deep - u + lean1 * v + lean3 * w, half[b] - tall - v + lean2 * w)
        hole = np.maximum(hole, np.abs(w + 0.35 * u) - run)
        d = np.maximum(d, -hole)
    # Right across a large face runs a joint: beyond it the face stands back by a hand's breadth or two (what the grid can hold as an edge), so that low sun draws it.
    for k in range(4):
        b = 1 - k // 2
        if min(half[b], half[2]) < 0.8:
            continue
        n, reach = planes[k]
        face = n[0] * x + n[1] * y + n[2] * z - reach
        for _ in range(int(rng.integers(1, 4))):
            turn, back = rng.uniform(0, 2 * np.pi), rng.uniform(1.2, 2.6) * step
            u, v = (x, y)[b], z
            line = np.cos(turn) * u + np.sin(turn) * v - rng.uniform(-0.6, 0.6) * (abs(np.cos(turn)) * half[b] + abs(np.sin(turn)) * half[2])
            line = line + 0.10 * np.sin(u * 1.7 + turn) + 0.07 * np.sin(v * 2.9 + 3.0 * turn)
            d = np.maximum(d, np.minimum(face + back, line))
    for _ in range(plates):
        # On a face: a shell has come off, some centimetres thick, bounded by three to five breaks.
        a = int(rng.choice(3, p=[0.42, 0.42, 0.16]))
        b, c = (a + 1) % 3, (a + 2) % 3
        q = (x, y, z)
        u, v = q[b] - rng.uniform(-0.9, 0.9) * half[b], q[c] - rng.uniform(-0.9, 0.9) * half[c]
        wide_ = rng.uniform(0.25, 0.9) * min(1.6, half[b], half[c]) + 0.15
        hole = half[a] - rng.uniform(0.05, 0.17) - q[a] * rng.choice([-1, 1]) + rng.uniform(-0.05, 0.05) * u + rng.uniform(-0.05, 0.05) * v
        turn = rng.uniform(0, 2 * np.pi)
        for side in range(int(rng.integers(3, 6))):
            hole = np.maximum(hole, np.cos(turn) * u + np.sin(turn) * v - wide_ * rng.uniform(0.6, 1.6))
            turn += rng.uniform(0.9, 1.7)
        d = np.maximum(d, -hole)
    if worn > 0:
        # (The same block with its upper corners gone, drawn together smoothly.)
        s = np.sqrt(np.maximum(np.abs(x) - half[0] + worn, 0) ** 2 + np.maximum(np.abs(y) - half[1] + worn, 0) ** 2 + np.maximum(round_ + worn, 0) ** 2) - worn
        d = np.maximum(d, s)
    return d


def grid_step(name):
    """m, the grid a form is carved on: finer for the small ones, which one stands close to."""
    return 0.028 if name in BANKS else 0.045 if name in BLOCKS else float(np.clip(FORMS[name][1] / 640.0, 0.05, 0.13)) * float(os.environ.get("COARSE", 1))  # (COARSE=2: a quick look)


def body(name):
    seed, length, tall, deep, lean, back, slab, broken = FORMS[name]
    rng, n, step = np.random.default_rng(seed), Noise(seed), grid_step(name)
    gaps = np.random.default_rng(seed + 500)
    x = np.arange(-0.5 * length - 5.0, 0.5 * length + 5.0, step, dtype=np.float32)
    y = np.arange(-0.5 * deep - 7.0, 0.5 * deep + 7.0, step, dtype=np.float32)
    z = np.arange(-DEEP, tall * 1.18 + 1.5, step, dtype=np.float32)
    X, Y, Z = np.meshgrid(x, y, z, indexing="ij", copy=False)
    # The joints are planes, but no plane in rock is flat over ten metres.
    wx, wy = 0.11 * slab * wide(n, x, y, z, (0, 1, 2), 12.0) + 0.010 * slab * wide(n, x, y, z, (0, 1, 2), 2.9), 0.50 * wide(n, x, y, z, (1, 2, 0), 10.0) + 0.04 * wide(n, x, y, z, (1, 2, 0), 2.3, 4)
    U = X - Z * np.tan(np.radians(lean)) + wx
    V = Y - Z * np.tan(np.radians(back)) + wy
    # Along the strike: one main summit off the middle, one or two lesser ones, ends that run out.
    line = np.linspace(-0.5 * length, 0.5 * length, 256)
    q = line / length
    peak = rng.uniform(-0.10, 0.16)
    crest = np.exp(-((q - peak) / 0.17) ** 2) + 0.62 * np.exp(-((q - peak - rng.choice([-1, 1]) * rng.uniform(0.24, 0.30)) / 0.075) ** 2) + 0.30 * np.exp(-((q + 0.32) / 0.09) ** 2)
    crest = crest / crest.max()
    crest = (0.05 + 0.95 * crest) * np.clip((0.5 - np.abs(q)) / 0.10, 0.0, 1.0) ** 0.6
    out = np.full(X.shape, 50.0, np.float32)
    core = np.full(X.shape, 50.0, np.float32)
    # Rows from the steep side to the back: a low one before, the high one, one that sinks into the bank behind.
    rows = [(-0.36, 0.17, 0.40), (-0.12, 0.20, 1.12), (0.14, 0.19, 0.84), (0.36, 0.16, 0.34)]
    for row, (mid, half, much) in enumerate(rows):
        at = -0.5 * length + rng.uniform(0, slab)
        while at < 0.5 * length:
            w = slab * float(np.clip(rng.lognormal(-0.08, 0.45), 0.5, 2.1)) * (0.8 if row in (0, 3) else 1.0)
            c = at + 0.5 * w
            at += w
            top = float(np.interp(c, line, crest)) * tall * much * rng.uniform(0.70, 1.14)
            # A joint is shut, or open wide enough to look into.
            slot = 0.0 if rng.random() < 0.4 else rng.uniform(0.16, 0.45)
            # About one joint in ten of the front stands open as wide as a fern or a small tree needs: a niche with soil in it.
            open_ = gaps.uniform(0.35, 0.80) * min(1.0, slab / 3.5) if gaps.random() < 0.13 and (row == 0 or row == 1 and top < 6.0) else 0.0
            if row != 1 and rng.random() < 0.18 * broken:
                top *= rng.uniform(0.15, 0.6)
            if lean > 20.0:  # (Slabs that lean far carry one another: none stands alone above stumps.)
                level = float(np.interp(c, line, crest)) * tall * much
                top = float(np.clip(top, 0.62 * level, 0.98 * level)) if row == 1 else top
            top = min(top, (3.4 - 0.12 * max(0.0, lean - 26.0)) * (max(w, slab) if lean > 20.0 else w) + 1.0)  # (the farther a slab leans the sooner it broke)
            if top < 0.35:
                continue
            vm, vh = mid * deep + rng.uniform(-0.10, 0.10) * deep, half * deep * rng.uniform(0.82, 1.15) * float(np.clip(0.35 + top / (0.55 * tall), 0.45, 1.0))
            run = float(np.interp(c + 0.6 * w, line, crest) - np.interp(c - 0.6 * w, line, crest)) * tall * much / (1.2 * w)
            tilt, fall = float(np.clip(0.75 * run + rng.uniform(0.02, 0.50), -0.6, 0.85)), rng.uniform(0.0, 0.45)
            # (Only the part of the box this slab can reach.)
            lift, drop = np.tan(np.radians(lean)), np.tan(np.radians(back))
            far = 0.45 * slab + 1.5
            part = (slice(*np.searchsorted(x, (c - w - far - lift * DEEP, c + w + far + lift * z[-1]))),
                    slice(*np.searchsorted(y, (vm - 1.3 * vh - 2.5 - drop * DEEP, vm + 1.3 * vh + 2.5 + drop * z[-1]))))
            PU, PV, PZ = U[part], V[part], Z[part]
            # The slab is broken across into blocks, one on another along its lean: each a little back or aside, none ever free of the one below.
            low, k = -DEEP - 2.0, 0
            while low < top - 0.05:
                high = low + (DEEP + 2.0 if k == 0 else 0.0) + float(np.clip(w * rng.uniform(0.7, 1.9), 0.8, 7.0))
                last = high > top - 0.35 * w
                high = top if last else high
                shrink = (0.96 ** k) * (1.0 if k == 0 else rng.uniform(0.86, 1.02))
                box = np.array([0.5 * w * (1.0 if k == 0 else rng.uniform(0.90, 1.0)) - slot - 0.5 * open_, vh * shrink, 0.5 * (high - low) + 0.03])
                bu, bv, bz = PU - c + 0.5 * open_ - (0 if k == 0 else rng.uniform(-0.05, 0.05) * w), PV - vm - (0 if k == 0 else rng.uniform(-0.05, 0.09) * vh), PZ - 0.5 * (low + high)
                out_of_true = lambda much: rng.uniform(-much, much)
                planes = [((1.0, out_of_true(0.10), out_of_true(0.07)), box[0]), ((-1.0, out_of_true(0.10), out_of_true(0.07)), box[0]),
                          ((out_of_true(0.14), 1.0, 0.10 + out_of_true(0.10)), box[1]), ((out_of_true(0.14), -1.0, out_of_true(0.09)), box[1]),
                          ((0.0, 0.0, -1.0), box[2]),
                          ((-tilt / np.hypot(1.0, tilt), -0.6 * fall, 1.0 / np.hypot(1.0, tilt)), box[2] / np.hypot(1.0, tilt)) if last else ((out_of_true(0.06), out_of_true(0.06), 1.0), box[2])]
                if last and abs(tilt) > 0.2:
                    # (The high corner of a leaning top is thin and stands in the weather: it broke off long ago, or it would be a horn.)
                    side, steep = np.sign(tilt), rng.uniform(0.6, 1.3)
                    top_u = side * box[0] * (1.0 - rng.uniform(0.35, 0.85))
                    planes.append(((side * steep / np.hypot(1.0, steep), rng.uniform(-0.2, 0.2), 1.0 / np.hypot(1.0, steep)), (side * steep * top_u + box[2] + tilt * top_u) / np.hypot(1.0, steep)))
                if last and tilt + np.tan(np.radians(lean)) > (0.58 if lean > 20.0 else 0.72):
                    # (Where the slab leans over and its top rises the same way the corner is a blade: gone to the middle.)
                    steep, top_u = gaps.uniform(0.5, 1.0), box[0] * gaps.uniform(-0.25, 0.30)
                    planes.append(((steep / np.hypot(1.0, steep), gaps.uniform(-0.2, 0.2), 1.0 / np.hypot(1.0, steep)), (steep * top_u + box[2] + tilt * top_u) / np.hypot(1.0, steep)))
                size = min(w, high - max(low, 0.0))
                d = polytope(rng, bu, bv, bz, box, planes, int(rng.integers(4, 9)), int(rng.integers(7, 14)), min(26, int(4 + 1.5 * box[1] * box[2])), step, 0.035 * size if last else 0.0, not last)
                out[part] = np.minimum(out[part], d.astype(np.float32))
                inner = np.maximum(np.maximum(np.abs(bu) - box[0] - 0.35, np.abs(bv) - box[1] + 0.25 + 0.07 * w), PZ - high + (tilt * -bu if last else 0.0) + (0.35 + 0.12 * w if last else -0.5))
                core[part] = np.minimum(core[part], inner.astype(np.float32))
                low, k = high, k + 1
                if last:
                    if open_ > 0.3 and top > 0.8:
                        print(f"{name}: niche {{{c + 0.5 * w - 0.5 * open_:.1f}, {vm - vh:.1f}, {open_ + slot:.2f}, {top:.1f}}}", flush=True)
                    break
    out = np.minimum(out, core)
    near = np.abs(out) < 0.5
    out[near] += 0.035 * n(X[near], Y[near], Z[near], 1.6)
    # Thin joints across the grain, each only part of the way.
    bent = 0.25 * wide(n, x, y, z, (0, 1, 2), 6.0)
    for _ in range(int(5 + 0.16 * length)):
        slope, s0 = rng.uniform(-0.30, 0.30), rng.uniform(-0.45, 0.45) * length
        h0 = rng.uniform(0.15, 0.85) * tall
        plane = Z - h0 - slope * (X - s0) + bent
        out += 0.24 * np.exp(-(plane / 0.10) ** 2) * smooth(0.30, 0.10, np.abs(X - s0) / length * 2.2)
    return x, y, z, out


def block(name):
    """A slab's broken end lying on its side, on z = 0: a few flat faces, corners worn, a joint or two half open."""
    seed, length, deep, tall = BLOCKS[name]
    rng, n, step = np.random.default_rng(seed), Noise(seed + 100), 0.045
    x, y, z = (np.arange(-0.5 * q - 0.4, 0.5 * q + 0.4, step, dtype=np.float32) for q in (length, deep, tall))
    X, Y, Z = np.meshgrid(x, y, z, indexing="ij")
    half = 0.5 * np.array([length, deep, tall])
    lie = lambda much: rng.uniform(-much, much)
    planes = [((s, lie(0.2), lie(0.2)), half[0]) for s in (1.0, -1.0)] + [((lie(0.2), s, lie(0.2)), half[1]) for s in (1.0, -1.0)] + [((lie(0.12), lie(0.12), s), half[2]) for s in (1.0, -1.0)]
    out = polytope(rng, X, Y, Z, half, planes, 9, 14, 8, step) + 0.012 * n(X, Y, Z, 0.7)
    return x, y, z + half[2], out.astype(np.float32)


def bank(name):
    """Out of the wall is -y, which stands at y = 0; the bank goes on under it. Its stones: many small, few large, the large ones farther out, all half sunk."""
    seed, length, reach, tall, many = BANKS[name]
    rng, n, step = np.random.default_rng(seed), Noise(seed + 100), grid_step(name)
    x, y, z = np.arange(-0.5 * length - 0.3, 0.5 * length + 0.3, step, dtype=np.float32), np.arange(-reach - 0.5, 1.7, step, dtype=np.float32), np.arange(-0.6, tall + 0.7, step, dtype=np.float32)
    flat = np.meshgrid(x, y, indexing="ij")
    out = np.clip(-flat[1] / reach, 0.0, 1.0)
    # (Its edge runs in and out; at both ends and in front it goes under the turf.)
    ragged = 1.0 + 0.30 * n(flat[0], 0 * flat[0], 0 * flat[0] + 3.0, 1.4)
    earth = (tall + 0.30) * smooth(1.0, 0.0, out / ragged) ** 1.25 * np.sqrt(np.clip(1.0 - np.abs(2.0 * flat[0] / length) ** 2.4, 0.0, 1.0)) - 0.30
    earth += 0.07 * n(flat[0], flat[1], 0 * flat[0], 0.9) + 0.030 * n(flat[0], flat[1], 0 * flat[0] + 5.0, 0.30)
    X, Y, Z = np.meshgrid(x, y, z, indexing="ij")
    ground = ((Z - earth[:, :, None]) * 0.8).astype(np.float32)
    stones = np.full(ground.shape, 1.0, np.float32)
    for _ in range(many):
        run = rng.beta(1.2, 1.6)
        size = 0.5 * float(np.clip(0.13 * (1.0 - rng.random()) ** -0.55 * (0.8 + 0.8 * run), 0.13, 0.85))
        half = size * np.array([rng.uniform(0.75, 1.15), rng.uniform(0.55, 1.0), rng.uniform(0.32, 0.70)])
        cx, cy = rng.uniform(-0.46, 0.46) * length, -run * reach * 1.02
        i, j = int(np.clip((cx - x[0]) / step, 0, len(x) - 1)), int(np.clip((cy - y[0]) / step, 0, len(y) - 1))
        cz = earth[i, j] + half[2] * rng.uniform(-0.30, 0.45)
        r = int(1.3 * size / step) + 3
        w = tuple(slice(max(0, k - r), k + r + 1) for k in (i, j, int((cz - z[0]) / step)))
        if min(q.stop - q.start for q in w) < 2 or ground[w].size == 0:
            continue
        yaw, tip = rng.uniform(0, np.pi), rng.normal(0, 0.28)
        a, b, c = X[w] - cx, Y[w] - cy, Z[w] - cz
        a, b = a * np.cos(yaw) + b * np.sin(yaw), b * np.cos(yaw) - a * np.sin(yaw)
        a, c = a * np.cos(tip) + c * np.sin(tip), c * np.cos(tip) - a * np.sin(tip)
        lie = lambda much: rng.uniform(-much, much)
        faces = [((s, lie(0.3), lie(0.3)), half[0]) for s in (1.0, -1.0)] + [((lie(0.3), s, lie(0.3)), half[1]) for s in (1.0, -1.0)] + [((lie(0.2), lie(0.2), s), half[2]) for s in (1.0, -1.0)]
        for _ in range(4):
            v = rng.standard_normal(3)
            v /= np.linalg.norm(v)
            faces.append((v, float(np.abs(v * half).sum()) * rng.uniform(0.62, 0.85)))
        d = np.full(a.shape, -9.0, np.float32)
        for v, far in faces:
            v = np.asarray(v) / np.linalg.norm(v)
            d = np.maximum(d, a * v[0] + b * v[1] + c * v[2] - far)
        stones[w] = np.minimum(stones[w], d)
    return x, y, z, np.minimum(ground, stones), ground - stones


def passable(field, step):
    """What the grid cannot draw goes: a gap narrower than two and a half cells closes towards its end, a blade of rock as thin as that wears away.
    Left alone, both walls share one point there, and the surface comes out as a knot of splinters."""
    field = np.asarray(field, np.float32)
    for sign in (1.0, -1.0):
        deepest = ndimage.maximum_filter(sign * field, 5)  # (how far the gap opens within two cells; at an inner corner that is far enough)
        field = field - sign * 1.4 * step * smooth(2.0 * step, 1.15 * step, deepest) * (sign * field > -1.5 * step)
    # Where rock and air lie crosswise on one face of the grid, two sheets would share an edge: the corner nearest the surface changes sides, till there is none.
    for turn in range(40):
        rock, found = field < 0, 0
        for a, b in ((0, 1), (0, 2), (1, 2)):
            part = lambda i, j: tuple(slice(i, -1 if i == 0 else None) if k == a else slice(j, -1 if j == 0 else None) if k == b else slice(None) for k in range(3))
            at = np.nonzero((rock[part(0, 0)] == rock[part(1, 1)]) & (rock[part(0, 1)] == rock[part(1, 0)]) & (rock[part(0, 0)] != rock[part(0, 1)]))
            if not len(at[0]):
                continue
            found += len(at[0])
            corners = [tuple(q + (i if k == a else j if k == b else 0) for k, q in enumerate(at)) for i, j in ((0, 0), (0, 1), (1, 0), (1, 1))]
            how = np.stack([np.abs(field[c]) + (1e3 * step * (field[c] < 0) if turn > 6 else 0.0) for c in corners])  # (later only air turns to rock, or it could go round for ever)
            pick = how.argmin(0)
            for k, c in enumerate(corners):
                c = tuple(q[pick == k] for q in c)
                field[c] = np.where(field[c] < 0, 0.12, -0.12) * step
        if not found:
            break
    return field


def surface(x, y, z, field, step):
    """Dual contouring (Ju and others 2002): one point per cell the surface passes, faces across the edges that cross it. The point lies where the flat
    faces seen at those crossings meet, so that a broken edge is an edge and does not step from cell to cell."""
    field = field.copy()
    for a in range(3):  # (closed at the borders of the box)
        s = [slice(None)] * 3
        for e in (0, -1):
            s[a] = e
            field[tuple(s)] = np.maximum(field[tuple(s)], 0.05)
    inside = field < 0
    count = np.zeros([k - 1 for k in field.shape], np.uint8)
    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    part = lambda f, c: f[c[0]:f.shape[0] - 1 + c[0], c[1]:f.shape[1] - 1 + c[1], c[2]:f.shape[2] - 1 + c[2]]
    for c in corners:
        count += part(inside, c)
    cells = np.nonzero((count > 0) & (count < 8))
    index = np.full(count.shape, -1, np.int32)
    index[cells] = np.arange(len(cells[0]))
    value = [field[cells[0] + c[0], cells[1] + c[1], cells[2] + c[2]] for c in corners]
    def slope(c):  # (of the field at one corner of each cell)
        at = [cells[k] + c[k] for k in range(3)]
        g = []
        for a in range(3):
            lo, hi = list(at), list(at)
            lo[a], hi[a] = np.maximum(at[a] - 1, 0), np.minimum(at[a] + 1, field.shape[a] - 1)
            g.append(field[tuple(hi)] - field[tuple(lo)])
        g = np.stack(g, 1)
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    slopes = [slope(c) for c in corners]
    many = len(cells[0])
    total, weight, met = np.zeros((many, 3)), np.zeros(many), []
    for a, ca in enumerate(corners):
        for b, cb in enumerate(corners):
            if b <= a or sum(p != q for p, q in zip(ca, cb)) != 1:
                continue
            cross = (value[a] < 0) != (value[b] < 0)
            t = np.where(cross, value[a] / np.where(cross, value[a] - value[b], 1.0), 0.0)
            at = np.array(ca) + t[:, None] * (np.array(cb) - np.array(ca))
            # (Of its two ends the nearer one tells which face this is: between them lies the mixture of two.)
            n = np.where(t[:, None] < 0.5, slopes[a], slopes[b])
            total += at * cross[:, None]
            weight += cross
            met.append((at, n, cross))
    middle = total / weight[:, None]
    left, right = np.zeros((many, 3, 3)), np.zeros((many, 3))
    for at, n, cross in met:
        n = n * cross[:, None]
        left += n[:, :, None] * n[:, None, :]
        right += n * (n * (at - middle)).sum(1, keepdims=True)
    left += 0.06 * np.eye(3)
    off = np.linalg.solve(left, right[:, :, None])[:, :, 0]
    points = (np.stack(cells, 1) + np.clip(middle + np.clip(off, -0.8, 0.8), -0.15, 1.15)) * step + np.array([x[0], y[0], z[0]])
    faces = []
    for a in range(3):
        u, v = (a + 1) % 3, (a + 2) % 3
        lo, hi = [slice(1, -1)] * 3, [slice(1, -1)] * 3
        lo[a], hi[a] = slice(0, -1), slice(1, None)
        starts, ends = inside[tuple(lo)], inside[tuple(hi)]
        for flip in (False, True):
            at = np.stack(np.nonzero(starts & ~ends if not flip else ~starts & ends), 1)
            at[:, u] += 1
            at[:, v] += 1
            ring = []
            for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                q = at.copy()
                q[:, u] += du - 1
                q[:, v] += dv - 1
                ring.append(index[q[:, 0], q[:, 1], q[:, 2]])
            quad = np.stack(ring if not flip else ring[::-1], 1)
            faces.append(quad[(quad >= 0).all(1)])
    return points, np.concatenate(faces), (np.stack(cells, 1) + middle) * step + np.array([x[0], y[0], z[0]])


def normals(points, tris):
    a, b, c = points[tris[:, 0]], points[tris[:, 1]], points[tris[:, 2]]
    f = np.cross(b - a, c - a)
    n = np.stack([np.bincount(tris.ravel(), np.repeat(f[:, k], 3), len(points)) for k in range(3)], 1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def settle(points, tris, turns=9, step=0.1):
    """Takes the grid's own steps out of the surface and leaves its edges: the faces' directions are evened out among those that nearly agree, then the
    points are moved until the faces have them (Sun, Rosin, Martin, Langbein 2007)."""
    count = len(tris)
    # (Round each corner as well as over each side: a step of the grid is two faces wide.)
    round_ = sparse.csr_matrix((np.ones(3 * count, np.float32), (np.repeat(np.arange(count), 3), tris.ravel())), (count, len(points)))
    beside = (round_ @ round_.T).tocoo()
    a, b = beside.row, beside.col
    p = points.copy()
    f = np.cross(p[tris[:, 1]] - p[tris[:, 0]], p[tris[:, 2]] - p[tris[:, 0]])
    area = np.linalg.norm(f, axis=1)
    n = (f / np.maximum(area[:, None], 1e-12)).astype(np.float32)
    area = area.astype(np.float32)
    for _ in range(turns):
        w = np.maximum((n[a] * n[b]).sum(1) - 0.62, 0.0) ** 2 * area[b]
        n = np.stack([np.bincount(a, w * n[b, k], count) for k in range(3)], 1).astype(np.float32)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    share = np.maximum(np.bincount(tris.ravel(), minlength=len(p)), 1)[:, None]
    for _ in range(14):
        c = p[tris].mean(1)
        off = np.zeros_like(p)
        for k in range(3):
            v = tris[:, k]
            d = (n * (c - p[v])).sum(1)[:, None] * n
            off += np.stack([np.bincount(v, d[:, q], len(p)) for q in range(3)], 1)
        p += off / share
    far = p - points
    return points + far * np.minimum(1.0, 1.6 * step / np.maximum(np.linalg.norm(far, axis=1, keepdims=True), 1e-9))


def split(points, quads, out):
    """Every quad into two faces across that diagonal which folds it less."""
    one, two = quads[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 2, 3), quads[:, [0, 1, 3, 1, 2, 3]].reshape(-1, 2, 3)
    def worst(pair):
        f = np.cross(points[pair[:, :, 1]] - points[pair[:, :, 0]], points[pair[:, :, 2]] - points[pair[:, :, 0]])
        return ((f * out[:, None]).sum(2) / np.maximum(np.linalg.norm(f, axis=2), 1e-9)).min(1)
    return np.where((worst(one) >= worst(two) - 0.05)[:, None, None], one, two).reshape(-1, 3)


def unfold(points, quads, plain):
    """No face may look into the rock: the engine draws only its front, and there it would be a hole. plain: the same surface with each point in the middle of
    its cell, which has no folds but no edges either. Where a face looks the other way than there, its points go back towards that, step by step."""
    out = np.cross(plain[quads[:, 2]] - plain[quads[:, 0]], plain[quads[:, 3]] - plain[quads[:, 1]])
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    share = np.zeros(len(points))
    first, left = points, 0
    for turn in range(60):
        tris = split(points, quads, out)
        f = np.cross(points[tris[:, 1]] - points[tris[:, 0]], points[tris[:, 2]] - points[tris[:, 0]])
        size = np.linalg.norm(f, axis=1)
        bad = ((f * np.repeat(out, 2, 0)).sum(1) < 0.05 * size) & (size > 1e-7)
        left = int(bad.sum())
        if not left:
            break
        v = np.unique(tris[bad])
        share[v] = np.minimum(1.0, share[v] + 0.25)
        if turn > 10:  # (a stubborn one: those beside it as well)
            v = np.unique(quads[np.isin(quads, v[share[v] >= 1.0]).any(1)])
            share[v] = np.minimum(1.0, share[v] + 0.25)
        points = first + share[:, None] * (plain - first)
    return points, tris, left


def folds(points, tris):
    """Which faces are turned against two or more of those beside them, and which edges have one face only."""
    f = np.cross(points[tris[:, 1]] - points[tris[:, 0]], points[tris[:, 2]] - points[tris[:, 0]])
    size = np.linalg.norm(f, axis=1)
    n = f / np.maximum(size[:, None], 1e-12)
    e = np.sort(np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]), 1)
    who = np.tile(np.arange(len(tris)), 3)
    order = np.lexsort((e[:, 1], e[:, 0]))
    e, who = e[order], who[order]
    first = np.concatenate([[True], (e[1:] != e[:-1]).any(1)])
    start = np.nonzero(first)[0]
    count = np.diff(np.append(start, len(e)))
    pair = start[count == 2]
    against = np.zeros(len(tris), int)
    sides = np.zeros(len(tris), int)
    a, b = who[pair], who[pair + 1]
    turned = (n[a] * n[b]).sum(1) < -0.5
    for k in (a, b):
        np.add.at(against, k, turned)
        np.add.at(sides, k, 1)
    return (against >= 2) & (size > 1e-6), e[start[count == 1]], size


def faults(points, tris, foot):
    """Folded faces and open edges over the ground: how many, and the largest (cm across)."""
    folded, lone, size = folds(points, tris)
    e = np.sort(np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]), 1).astype(np.int64)
    key, many = np.unique(e[:, 0] * len(points) + e[:, 1], return_counts=True)  # (edges where more than two faces meet)
    knots = int((points[key[many > 2] // len(points), 2] > foot).sum())
    folded &= points[tris].mean(1)[:, 2] > foot
    open_ = points[lone].mean(1)[:, 2] > foot if len(lone) else np.zeros(0, bool)
    return int(folded.sum()), 100.0 * float(np.sqrt(size[folded].max())) if folded.any() else 0.0, int(open_.sum()), knots


def iron(points, quads, tris):
    """Where two walls of a crevice nearly touch, spikes are left that look into no rock and yet are none: there the points go to the middle of those
    beside them, over a wider patch the longer it takes."""
    points = points.copy()
    for turn in range(14):
        folded, _, _ = folds(points, tris)
        if not folded.any():
            break
        near = np.zeros(len(points), bool)
        near[tris[folded]] = True
        for _ in range(1 + turn // 4):
            near[quads[near[quads].any(1)]] = True
        q = quads[near[quads].any(1)]
        a, b = q.ravel(), np.roll(q, -1, 1).ravel()
        a, b = np.concatenate([a, b]), np.concatenate([b, a])
        who, back = np.unique(a, return_inverse=True)
        many = np.bincount(back)[:, None]
        inside = near[who]
        for _ in range(4):
            mean = np.stack([np.bincount(back, points[b, k]) for k in range(3)], 1) / many
            points[who[inside]] = mean[inside]
    return points


def halve(points, quads):
    """Every quad into four, with the new points on the middles."""
    e = np.sort(np.stack([quads, np.roll(quads, -1, 1)], 2).reshape(-1, 2), 1)
    key, back = np.unique(e[:, 0].astype(np.int64) * len(points) + e[:, 1], return_inverse=True)
    mid = 0.5 * (points[key // len(points)] + points[key % len(points)])
    centre = points[quads].mean(1)
    m = back.reshape(-1, 4) + len(points)
    c = np.arange(len(quads)) + len(points) + len(mid)
    new = np.concatenate([np.stack([quads[:, k], m[:, k], c, m[:, k - 1]], 1) for k in range(4)])
    return np.concatenate([points, mid, centre]), new


def build(name, scan):
    heap, small = name in BANKS, name in BLOCKS or name in BANKS
    x, y, z, field, *stone = bank(name) if heap else block(name) if small else body(name)
    step, tall, lean = (grid_step(name), (BANKS if heap else BLOCKS)[name][3], 0.0) if small else (grid_step(name), FORMS[name][2], np.radians(FORMS[name][4]))
    field = ndimage.gaussian_filter(np.clip(field, -0.6, 0.6), 0.45)
    # Shells thinner than a hand's length and slots too narrow to look into are not left standing: they show as shreds and worm holes.
    inside = field < 0
    ball = np.zeros((5, 5, 5), bool)
    i, j, k = np.indices(ball.shape) - 2
    ball[i * i + j * j + k * k <= (5 if small and not heap else 1)] = True
    opened = ndimage.binary_opening(np.pad(inside, 3, mode="edge"), ball)[3:-3, 3:-3, 3:-3]
    field = np.where(inside & ~opened, 0.04, field)
    closed = ndimage.binary_closing(np.pad(opened, 3, mode="edge"), ball)[3:-3, 3:-3, 3:-3]
    field = np.where(closed & ~opened, -0.04, field)
    # Only what hangs together with the ground: chips cut free in the air go.
    solid, _ = ndimage.label(field < 0)
    size = np.bincount(solid.ravel())
    size[0] = 0
    grounded = np.unique(solid[:, :, int(((0.5 * tall if small and not heap else -0.35 if heap else 0.0) - z[0]) / step)])
    keep = np.isin(solid, grounded[size[grounded] > 40])
    field = np.where((field < 0) & ~keep, 0.05, field)
    # Nor what hangs on it by a neck no wider than two hands: it would look laid on, or as if it floated. (What is left when a skin as thick as half that
    # neck is taken off everywhere, and is still joined to the ground, is the rock; round that core it gets its skin back.)
    if not small:
        neck = 0.20 / step
        core = ndimage.distance_transform_edt(np.pad(field < 0, 1, mode="edge"))[1:-1, 1:-1, 1:-1] > neck
        joined, _ = ndimage.label(core)
        core = np.isin(joined, np.setdiff1d(np.unique(joined[:, :, int(-z[0] / step)]), [0]))
        field = np.where((field < 0) & (ndimage.distance_transform_edt(~core) > neck + 1.8), 0.05, field)
        # And what reaches out thin beyond the thick rock, a horn on a crest, broke off long ago. (Corners and edges of a sound block stay: they are nearer to it.)
        stout = float(np.clip(0.04 + 0.13 * FORMS[name][6], 0.20, 0.55))
        thick = ndimage.distance_transform_edt(np.pad(field < 0, 1, mode="edge"))[1:-1, 1:-1, 1:-1] * step > stout
        beyond = (ndimage.distance_transform_edt(~thick) * step - 1.7 * stout).astype(np.float32)
        field = np.maximum(field, np.clip(beyond - 3.0 * smooth(1.2, 0.5, z)[None, None, :], -0.6, 0.6))
        solid, _ = ndimage.label(field < 0)  # (and what it carried)
        field = np.where((field < 0) & ~np.isin(solid, np.setdiff1d(np.unique(solid[:, :, int(-z[0] / step)]), [0])), 0.05, field)
    field = passable(field, step)
    shade = ndimage.gaussian_filter((field < 0).astype(np.float32), 1.1 / step)
    points, quads, plain = surface(x, y, z, field, step)
    raw = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    before = faults(points, raw, -0.5)
    points = settle(points, raw, step=step)
    points, tris, _ = unfold(points, quads, plain)
    if small and not heap:
        plain = halve(plain, quads)[0]
        points, quads = halve(points, quads)
        tris = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    nor = normals(points, tris)
    # The scan's relief from three sides, along the grain of the slabs; its picture is laid the same way (uv by the stronger side).
    turn = lambda p: np.stack([p[:, 0] * np.cos(lean) - p[:, 2] * np.sin(lean), p[:, 1], p[:, 0] * np.sin(lean) + p[:, 2] * np.cos(lean)], 1)
    q, m = turn(points), turn(nor)
    sides = [(1, 2, 0), (0, 2, 1), (0, 1, 2)]
    w = np.abs(m) ** 6
    w /= w.sum(1, keepdims=True)
    size = scan.shape[0]
    lift = np.zeros(len(points))
    for u, v, a in sides:
        for span, much in ((TILE, 0.012 if heap else 0.05),):
            lift += w[:, a] * much * ndimage.map_coordinates(scan, [(-q[:, v] / span) % 1.0 * size, (q[:, u] / span) % 1.0 * size], order=1, mode="grid-wrap")
    points = points + nor * lift[:, None]
    points, tris, left = unfold(points, quads, plain)
    points = iron(points, quads, tris)
    f = np.cross(points[tris[:, 1]] - points[tris[:, 0]], points[tris[:, 2]] - points[tris[:, 0]])
    out = np.repeat(np.cross(plain[quads[:, 2]] - plain[quads[:, 0]], plain[quads[:, 3]] - plain[quads[:, 1]]), 2, 0)
    left = int((((f * out).sum(1) < 0.0) & (np.linalg.norm(f, axis=1) > 1e-7)).sum())
    after = faults(points, tris, -0.5)
    print(f"{name}: folded faces {before[0]} -> {after[0]} (largest {after[1]:.0f} cm), open edges {after[2]}, knots {before[3]} -> {after[3]}, looking inwards {left}", flush=True)
    nor = normals(points, tris)
    # One corner per point and side, so that the picture has a clean edge where the side changes.
    face = np.abs(turn(nor))[tris].mean(1).argmax(1)
    key, back = np.unique(tris.astype(np.int64).ravel() * 3 + np.repeat(face, 3), return_inverse=True)
    own, side = key // 3, key % 3
    q = turn(points)[own]
    table = np.array(sides)
    uv = np.stack([np.take_along_axis(q, table[side][:, :1], 1)[:, 0], -np.take_along_axis(q, table[side][:, 1:2], 1)[:, 0]], 1) / TILE
    at = (points - np.array([x[0], y[0], z[0]])) / step
    hollow = np.clip((ndimage.map_coordinates(shade, at.T, order=1) - 0.42) / 0.45, 0, 1)
    # (How level the rock lies over half a metre: soil does not see its chips.)
    level = np.stack([ndimage.gaussian_filter(np.where(field < 0, 1.0, 0.0).astype(np.float32), 0.45 / step, order=[int(k == a) for k in range(3)]) for a in range(3)])
    broad = -np.stack([ndimage.map_coordinates(g, at.T, order=1) for g in level], 1)
    broad = broad[:, 2] / np.maximum(np.linalg.norm(broad, axis=1), 1e-6)
    ledge = smooth(0.66, 0.86, broad) * smooth(0.03, 0.25, hollow) * smooth(0.92, 0.60, points[:, 2] / tall) * (0.0 if small else 1.0)
    near = smooth(0.45 if small else 1.7, 0.0, points[:, 2])
    if heap:  # earth between the stones, and turf on it
        ledge, near = smooth(-0.012, 0.012, -ndimage.map_coordinates(stone[0], at.T, order=1)), 0.5 * near
    marks = np.stack([hollow, ledge, near], 1)
    points, nor, marks, faces = points[own], nor[own], marks[own], back.reshape(-1, 3)
    # An edge stays an edge: where a face turns away from the mean of its neighbours it keeps its own direction.
    flat = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    flat /= np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-12)
    corner = faces.ravel()
    dirs = np.repeat(flat, 3, axis=0)
    sharp = np.nonzero((dirs * nor[corner]).sum(1) < 0.90)[0]
    mixed = dirs[sharp] + 0.25 * nor[corner[sharp]]
    corner = corner.copy()
    first = len(points)
    points, uv, marks = np.concatenate([points, points[corner[sharp]]]), np.concatenate([uv, uv[corner[sharp]]]), np.concatenate([marks, marks[corner[sharp]]])
    nor = np.concatenate([nor, mixed / np.linalg.norm(mixed, axis=1, keepdims=True)])
    corner[sharp] = np.arange(len(sharp)) + first
    if not small:  # how far out the rock stands at the turf, before and behind, at nine places along it: there lies what fell off it
        low, places = points[(points[:, 2] > -0.6) & (points[:, 2] < 0.6)], np.linspace(-0.45, 0.45, 9) * np.ptp(points[:, 0])
        at_ = [low[np.abs(low[:, 0] - q) < 0.045 * np.ptp(points[:, 0]), 1] for q in places]
        print(f"{name}: outline {{" + ", ".join(f"{-np.percentile(q, 4) if len(q) else 0:.1f}" for q in at_) + "}, {" + ", ".join(f"{np.percentile(q, 96) if len(q) else 0:.1f}" for q in at_) + "}", flush=True)
    return points.astype(np.float32), corner.reshape(-1, 3).astype(np.int32), nor.astype(np.float32), uv.astype(np.float32), marks.astype(np.float32)


def heights(n):
    """The surface whose slopes a normal picture shows; it repeats, so its waves can be summed one by one. Spread to about -0.5..0.5."""
    sx, sy = n[..., 0] / np.maximum(n[..., 2], 0.2), n[..., 1] / np.maximum(n[..., 2], 0.2)
    fy, fx = np.meshgrid(np.fft.fftfreq(n.shape[0]), np.fft.fftfreq(n.shape[1]), indexing="ij")
    k = fx * fx + fy * fy
    k[0, 0] = 1.0
    # (Right in the picture is x and down is y; a slope facing right falls to the right.)
    h = np.real(np.fft.ifft2(1j * (fx * np.fft.fft2(sx) + fy * np.fft.fft2(sy)) / (2.0 * np.pi * k)))
    return (h - h.mean()) / np.ptp(h)


def write_glb(path, points, faces, normals, uv, marks):
    turn = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1).astype(np.float32)  # (glTF has y up; the engine swaps y and z)
    colour = np.concatenate([1.0 - marks, np.zeros((len(marks), 1))], 1)
    parts = [("POSITION", turn(points), 5126, "VEC3", 34962), ("NORMAL", turn(normals), 5126, "VEC3", 34962), ("TEXCOORD_0", uv.astype(np.float32), 5126, "VEC2", 34962),
             ("COLOR_0", np.round(colour * 255).astype(np.uint8), 5121, "VEC4", 34962), ("", faces.astype(np.uint32).reshape(-1, 1), 5125, "SCALAR", 34963)]
    views, accessors, blob = [], [], b""
    for name, data, kind, shape, target in parts:
        raw = data.tobytes()
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(raw), "target": target})
        entry = {"bufferView": len(views) - 1, "componentType": kind, "count": len(data), "type": shape}
        if name == "POSITION":
            entry.update(min=data.min(0).tolist(), max=data.max(0).tolist())
        if name == "COLOR_0":
            entry["normalized"] = True
        accessors.append(entry)
        blob += raw
    used = {name: k for k, (name, *_) in enumerate(parts) if name}
    head = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": path.stem}], "materials": [{"name": "rock"}],
            "meshes": [{"name": path.stem, "primitives": [{"attributes": used, "indices": len(parts) - 1, "material": 0}]}],
            "buffers": [{"byteLength": len(blob)}], "bufferViews": views, "accessors": accessors}
    text = json.dumps(head).encode()
    text += b" " * (-len(text) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


def main():
    from PIL import Image
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    scan = heights(np.asarray(Image.open(source).convert("RGB").resize((1024, 1024), Image.LANCZOS), np.float64) / 127.5 - 1.0)
    out.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[3:] or [*BLOCKS, *BANKS, *FORMS]:
        p, f, n, uv, marks = build(name, scan)
        np.savez(out / (name + ".npz"), points=p, faces=f, normals=n, uv=uv, marks=marks)
        write_glb(out / (name + ".glb"), p, f, n, uv, marks)
        print(name, len(p), "points", len(f), "triangles", p.min(0).round(1), p.max(0).round(1), flush=True)


if __name__ == "__main__":
    main()
