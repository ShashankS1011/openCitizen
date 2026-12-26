"""Hang the new storeys on every bevelled tower that keeps its old top; neighbours get different looks."""
from __future__ import annotations

import math
from collections import Counter

import numpy as np

from .. import layers
from ..sidewalls.install import tris
from ...urban_blocks import kit
from ...urban_blocks.verify.sources import Sources
from . import HUNG, LOOKS, PREFIX, TOP, build


def install(district, data):
    A = Sources(tuple(district.folders)); keys = data["block_part_ids"]; shape = np.concatenate([tris(A, k) for k in (TOP, *HUNG)]); poses, near, tally = [], {}, Counter()
    for r in data["instances"]:
        if keys[r[0]] != TOP or any(r[6:8]): continue
        x, y, z, yaw = map(float, r[2:6]); d = sorted((math.hypot(p-x, q-y), v) for (p, q), v in near.items()); v = next(v for v in LOOKS if not d or v != d[0][1]); near[x, y] = v; tally[v] += 1; poses.append([PREFIX+v, [x, y, z, yaw]])
    def export(folder, wanted):
        for key in wanted: m = kit.studio(); build(m, key.removeprefix(PREFIX), shape); yield kit.export(m, key, folder)
    return layers.append(district, data, "hoods", poses, export, [dict(tally=dict(tally))]), tally
