"""Give the cut corner of every narrow arcade house its door, other than its neighbours', where nothing stands before it."""
from __future__ import annotations

import math
from collections import Counter

import numpy as np
import shapely as s

from .. import _walk_scene as scene, layers
from ..guildhalls.install import inside
from ..rainwalk import clearance
from ...quarters import survey
from ...quarters.wards import unit
from ...urban_blocks import kit
from ...urban_blocks.verify.sources import Sources
from . import HALF, HIGH, HOST, KINDS, OUT, PREFIX, SPOT, TURN, build

WALK = .3                                               # from the front of the door to a walking line
AHEAD = 1.3                                             # a door needs this much free ground


def install(district, data, base, walks):
    A = Sources(tuple(district.folders)); keys = data["block_part_ids"]; fac = scene.calibration(A)
    rows = [(k, r) for k, r in base if len(r) >= 6]+[(keys[r[0]], r) for r in data["instances"]]; ext = {k: clearance.envelope(A, k, fac) for k in {k for k, _ in rows}}
    rows = [q for q in rows if not q[0].startswith(("mp45_", "meridian_next_chunk_")) and (ext[q[0]][3:5]-ext[q[0]][:2]).max() < 130 and ext[q[0]][5]-ext[q[0]][2] > .06]
    plans, low, high = survey.obbs(rows, ext); tree = s.STRtree(plans); lines = [s.LineString(p[:, :2]) for p in walks]; zs = np.array([(p[:, 2].min(), p[:, 2].max()) for p in walks]); wt = s.STRtree(lines)
    cache, poses, tally, blocks, near = {}, [], Counter(), Counter(), []
    for i, (k, r) in enumerate(rows):
        if k != HOST or k in fac or (len(r) > 6 and any(r[6:8])): continue
        x, y, z, yaw = map(float, r[2:6]); a = math.radians(yaw); X = x+SPOT[0]*math.cos(a)-SPOT[1]*math.sin(a); Y = y+SPOT[0]*math.sin(a)+SPOT[1]*math.cos(a); turn = yaw+TURN; a = math.radians(turn); c, q = math.cos(a), math.sin(a)
        def box(u0, u1, v0, v1): return s.Polygon([(X+u*c-v*q, Y+u*q+v*c) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])
        P = box(-HALF, HALF, -AHEAD, -.05); hit = [j for j in tree.query(P, predicate="intersects") if j != i and low[j] < z+HIGH-.1 and high[j] > z+.25]
        hit = [j for j in hit if inside(A, fac, cache, *rows[j], (X, Y, z, turn), (-HALF, -OUT, HALF, -.05)) or inside(A, fac, cache, *rows[j], (X, Y, z, turn), (-.9, -AHEAD, .3, -OUT))]
        if hit: tally["something stands before it"] += 1; blocks.update(rows[j][0] for j in hit); continue
        if any(zs[j, 0] < z+3 and zs[j, 1]+2.1 > z for j in wt.query(box(-HALF, HALF, -OUT, -.05), predicate="dwithin", distance=WALK)): tally["a walk runs too near"] += 1; continue
        used = Counter()
        for p, o, v in near:
            d = math.hypot(p-X, o-Y)
            if d < 140: used[v] += 1/(8+d)
        v = min(KINDS, key=lambda v: (round(used[v], 3), unit(i, v))); near.append((X, Y, v)); tally[v] += 1; poses.append([PREFIX+v, [X, Y, z, turn]])
    def export(folder, wanted):
        for key in wanted: m = kit.studio(); build(m, key.removeprefix(PREFIX)); yield kit.export(m, key, folder)
    return layers.append(district, data, "corners", poses, export, [dict(tally=dict(tally))]), (tally, blocks)
