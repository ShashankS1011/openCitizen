"""Give the city's equal squares six different centres. The old monument stays in a dozen places; the others are taken away as fixtures."""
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
from . import ARTS, HOST, KINDS, PREFIX, REACH, SOCKET, TREE, build

KEEP = 12                                               # the old monument stays here, nearest to the middle of the city first, never two in one quarter
APART = 700.


def install(district, data, base, walks, city):
    """city: the old city's document. Its rows are addressed by number."""
    keys = city["block_part_ids"]; gone = {r[0] for r in data["renewal"]["rows"]}; done = {r[0] for r in data["fixture_refits"]}; kind = keys.index(HOST); old = [(i, r) for i, r in enumerate(city["instances"]) if r and r[0] == kind and len(r) == 6 and i not in gone | done]
    A = Sources(tuple(district.folders)); own = data["block_part_ids"]; fac = scene.calibration(A); rows = [(k, r) for k, r in base if len(r) >= 6 and k != HOST]+[(own[r[0]], r) for r in data["instances"]]
    ext = {k: clearance.envelope(A, k, fac) for k in {k for k, _ in rows}|{HOST}}; rows = [q for q in rows if not q[0].startswith(("mp45_", "meridian_next_chunk_")) and (ext[q[0]][3:5]-ext[q[0]][:2]).max() < 130 and ext[q[0]][5]-ext[q[0]][2] > .06]
    plans, low, high = survey.obbs(rows, ext); tree = s.STRtree(plans); arts = [(np.array(r[2:4], float), k) for k, r in rows if k in ARTS]
    lines = [s.LineString(p[:, :2]) for p in walks if len(p) > 1]; zs = np.array([p[:, 2].mean() for p in walks if len(p) > 1]); wt = s.STRtree(lines)
    kept = []; cache = {}; poses, tally, refits, blocks, near, seen = [], Counter(), [], Counter(), [], []
    for i, r in sorted(old, key=lambda q: math.hypot(*q[1][2:4])):
        if len(kept) < KEEP and all(math.hypot(r[2]-x, r[3]-y) > APART for x, y in kept): kept.append(tuple(r[2:4])); near.append((r[2], r[3], "old")); seen.append((r[2], r[3], ARTS[0])); tally["old"] += 1; continue
        x, y, z, yaw = map(float, r[2:6]); P = s.Point(x, y).buffer(REACH+.05); hit = [j for j in tree.query(P, predicate="intersects") if low[j] < z+7 and high[j] > z+.22]
        hit = [j for j in hit if inside(A, fac, cache, *rows[j], (x, y, z, yaw), (-5.3, -5.3, 5.3, 5.3)) or inside(A, fac, cache, *rows[j], (x, y, z, yaw), (-7.2, -2.8, 7.2, 2.8))]
        tall = [j for j in hit if high[j] > z+2.6]; blocks.update(rows[j][0] for j in hit)
        if hit: tally["kept: something reaches in"] += 1; near.append((x, y, "old")); continue
        if any(abs(zs[j]-z) < 4 for j in wt.query(P, predicate='dwithin', distance=.4)): tally["kept: a walk passes too near"] += 1; near.append((x, y, "old")); continue
        used = Counter()
        for p, o, v in near:
            d = math.hypot(p-x, o-y)
            if d < 900: used[v] += 1/(20+d)
        v = min(KINDS, key=lambda v: (round(used[v], 4), unit(i, v))); near.append((x, y, v)); tally[v] += 1; front = [j for j in wt.query(P, predicate='dwithin', distance=30.) if abs(zs[j]-z) < 4]
        if front:                                       # -Y looks at the nearest walk
            g = min((lines[j] for j in front), key=lambda g: g.distance(s.Point(x, y))); o = g.interpolate(g.project(s.Point(x, y))); yaw = round(math.degrees(math.atan2(o.y-y, o.x-x))+90+(180 if v == 'basin' else 0), 2)
        a = math.radians(yaw); c, q = math.cos(a), math.sin(a); refits.append([i, HOST, [float(n) if isinstance(n, float) else n for n in r[2:6]], []]); poses.append([PREFIX+v, [x, y, z, yaw]])
        def at(p, turn=0.): return [x+p[0]*c-p[1]*q, y+p[0]*q+p[1]*c, z+p[2], yaw+turn]
        if v in SOCKET:
            w = Counter()
            for p, o, k in seen+[(*p, k) for p, k in arts]:
                d = math.hypot(p-x, o-y)
                if d < 700: w[k] += 1/(20+d)
            k = min(ARTS, key=lambda k: (round(w[k], 4), unit(i, k))); seen.append((x, y, k)); tally[k] += 1; poses.append([k, at(SOCKET[v])])
        elif v == "grove": poses.append([TREE, at((0., 0., .7), 90.*(i % 4)+13)])
    data["fixture_refits"] = sorted(data["fixture_refits"]+refits)
    def export(folder, wanted):
        for key in wanted:
            if key.startswith(PREFIX): m = kit.studio(); build(m, key.removeprefix(PREFIX)); yield kit.export(m, key, folder)
    return layers.append(district, data, "plazas", poses, export, [dict(tally=dict(tally))]), (tally, blocks)
