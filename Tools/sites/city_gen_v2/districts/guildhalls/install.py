"""Furnish every harbour guildhouse: one of three boat halls and one of three side rooms, other than its neighbours', and only where the room is free."""
from __future__ import annotations

import math
from collections import Counter

import numpy as np
import shapely as s

from .. import _walk_scene as scene, layers
from ..rainwalk import clearance
from ...quarters import survey
from ...quarters.wards import unit
from ...urban_blocks import kit
from ...urban_blocks.verify.sources import Sources
from . import EAST, HOST, PREFIX, W0, W1, WEST, X0, X1, Y0, Y1, build

ROOMS = {"east": (EAST, (X0+.3, Y0+.9, X1-.3, Y1-.3)), "west": (WEST, (W0+.3, Y0+.9, W1-.3, Y1-.3))}
WALK = .45                                              # free width kept beside a walking line


def inside(A, fac, cache, key, row, at, box):
    """Does any face of a part really reach into the room? Its frame can surround a house without touching it."""
    if key not in cache: cache[key] = np.concatenate([np.asarray(A.proxy(p), float).reshape(-1, 3, 3) for p in clearance.parts(A, key)])*fac.get(key, 1.)
    t = cache[key]*(float(row[8]) if len(row) > 8 else 1.); a = math.radians(float(row[5])); c, q = math.cos(a), math.sin(a)
    X = t[..., 0]*c-t[..., 1]*q+float(row[2])-at[0]; Y = t[..., 0]*q+t[..., 1]*c+float(row[3])-at[1]; Z = t[..., 2]+float(row[4])-at[2]
    a = math.radians(at[3]); c, q = math.cos(a), math.sin(a); U, V = X*c+Y*q, Y*c-X*q
    return bool(((U.min(1) < box[2]) & (U.max(1) > box[0]) & (V.min(1) < box[3]) & (V.max(1) > box[1]) & (Z.min(1) < 10.) & (Z.max(1) > .3)).any())


def install(district, data, base, walks):
    A = Sources(tuple(district.folders)); keys = data["block_part_ids"]; fac = scene.calibration(A)
    rows = [(k, r) for k, r in base if len(r) >= 6]+[(keys[r[0]], r) for r in data["instances"]]; ext = {k: clearance.envelope(A, k, fac) for k in {k for k, _ in rows}}
    rows = [q for q in rows if not q[0].startswith(("mp45_", "meridian_next_chunk_")) and (ext[q[0]][3:5]-ext[q[0]][:2]).max() < 130 and ext[q[0]][5]-ext[q[0]][2] > .06]
    spot = np.array([r[2:5] for _, r in rows], float); plans, low, high = survey.obbs(rows, ext); tree = s.STRtree(plans)
    lines = [s.LineString(p[:, :2]) for p in walks]; zs = np.array([(p[:, 2].min(), p[:, 2].max()) for p in walks]); wt = s.STRtree(lines)
    cache = {}; poses, tally, near, blocks = [], Counter(), {"east": {}, "west": {}}, Counter()
    for i, (k, r) in enumerate(rows):
        if k != HOST or (len(r) > 6 and any(r[6:8])): continue
        x, y, z, yaw = map(float, r[2:6]); an = math.radians(yaw); c, q = math.cos(an), math.sin(an)
        for side, (kinds, (a, b, d, e)) in ROOMS.items():
            P = s.Polygon([(x+u*c-v*q, y+u*q+v*c) for u, v in ((a, b), (d, b), (d, e), (a, e))]); hit = tree.query(P, predicate="intersects")
            hit = [j for j in hit if low[j] < z+10 and high[j] > z+.3 and np.abs(spot[j]-spot[i]).max() > .5 and inside(A, fac, cache, *rows[j], (x, y, z, yaw), (a, b, d, e))]; blocks.update(rows[j][0] for j in hit)
            way = any(zs[j, 0] < z+4 and zs[j, 1]+2.1 > z for j in wt.query(P, predicate="dwithin", distance=WALK))
            if hit or way: tally[side+(": something stands inside" if hit else ": a walk runs through")] += 1; continue
            used = Counter(v for (p, o), v in near[side].items() if math.hypot(p-x, o-y) < 220); v = min(kinds, key=lambda v: (used[v], unit(i, v))); near[side][x, y] = v; tally[v] += 1; poses.append([PREFIX+v, [x, y, z, yaw]])
    def export(folder, wanted):
        for key in wanted: m = kit.studio(); build(m, key.removeprefix(PREFIX)); yield kit.export(m, key, folder)
    return layers.append(district, data, "guildhalls", poses, export, [dict(tally=dict(tally))]), (tally, blocks)
