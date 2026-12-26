"""Most of the equal museum cases in the streets give way to eight small harbour things; one stays about every 300 m."""
from __future__ import annotations

import math
from collections import Counter

import shapely as s

from .. import layers
from ...quarters.wards import unit
from ...urban_blocks import kit
from . import HOST, KINDS, PREFIX, build

APART = 300.


def install(district, data, walks, city, stand):
    here = {(round(float(r[2]), 2), round(float(r[3]), 2)) for k, r in stand if k == HOST}      # older layers took a few cases away
    gone = {r[0] for r in data["renewal"]["rows"]}|{r[0] for r in data["fixture_refits"]}; kind = city["block_part_ids"].index(HOST)
    lines = [s.LineString(p[:, :2]) for p in walks if len(p) > 1]; high = [float(p[:, 2].mean()) for p in walks if len(p) > 1]; wt = s.STRtree(lines); kept, near, poses, refits, tally = [], [], [], [], Counter()
    for i, r in enumerate(city["instances"]):
        if not r or r[0] != kind or len(r) != 6 or i in gone or (round(float(r[2]), 2), round(float(r[3]), 2)) not in here: continue
        x, y, z, yaw = map(float, r[2:6])
        if all(math.hypot(x-p, y-o) > APART for p, o in kept): kept.append((x, y)); tally["case"] += 1; continue
        used = Counter()
        for p, o, v in near:
            d = math.hypot(p-x, o-y)
            if d < 400: used[v] += 1/(10+d)
        v = min(KINDS, key=lambda v: (round(used[v], 4), unit(i, v))); near.append((x, y, v)); tally[v] += 1; P = s.Point(x, y)
        j = [j for j in wt.query(P, predicate="dwithin", distance=14.) if abs(high[j]-z) < 4]
        if j: g = min((lines[k] for k in j), key=lambda g: g.distance(P)); o = g.interpolate(g.project(P)); yaw = round(math.degrees(math.atan2(o.y-y, o.x-x))+90, 2)
        refits.append([i, HOST, list(r[2:6]), []]); poses.append([PREFIX+v, [x, y, z, yaw]])
    data["fixture_refits"] = sorted(data["fixture_refits"]+refits)
    def export(folder, wanted):
        for key in wanted: m = kit.studio(); build(m, key.removeprefix(PREFIX)); yield kit.export(m, key, folder)
    return layers.append(district, data, "wayside", poses, export, [dict(tally=dict(tally))]), tally
