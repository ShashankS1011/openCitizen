"""Give every copy of the listed buildings one of its roofs: a different one from its neighbours, and nothing where the city already has something."""
from __future__ import annotations

from collections import Counter

import numpy as np
import shapely as s

from .. import _walk_scene as scene, layers
from ..rainwalk import clearance
from ...quarters import survey
from ...quarters.wards import unit
from ...urban_blocks import kit
from ...urban_blocks.verify.sources import Sources
from . import HOSTS, PREFIX, build, levels


LABEL = dict(a="one", b="two", c="three", x="plain")    # "_c" at the end would mean a collision mesh


def install(district, data, base):
    folders = tuple(district.folders); A = Sources(folders); keys = data["block_part_ids"]; fac = scene.calibration(A)
    rows = [(k, r) for k, r in base if len(r) >= 6]+[(keys[r[0]], r) for r in data["instances"]]
    ext = {k: clearance.envelope(A, k, fac) for k in {k for k, _ in rows}}
    rows = [q for q in rows if not q[0].startswith(("mp45_", "meridian_next_chunk_")) and (ext[q[0]][3:5]-ext[q[0]][:2]).max() < 130]
    plans, low, high = survey.obbs(rows, ext); tree = s.STRtree(plans); poses, tally, spots, made = [], Counter(), {}, {}
    for key, (short, *_rest) in HOSTS.items():
        for v in "abcx": m = kit.studio(); made[key, v] = m, build(m, key, v, folders)
        roofs = [(z, s.box(*p.bounds)) for z, _, p in levels(key, folders)]; near = {}
        for i, (k, r) in enumerate(rows):
            if k != key or (len(r) > 6 and any(r[6:8])): continue
            x, y, z, yaw = map(float, r[2:6]); a = np.radians(yaw); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
            put = lambda b: s.Polygon(np.array([(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])])@R+[x, y])
            def free(boxes):
                if not boxes: return True
                j, t = tree.query([put(b) for b in boxes], predicate="intersects"); Z = np.array([b[4:] for b in boxes])+z
                own = np.array([rows[n][0] == key and np.hypot(rows[n][1][2]-x, rows[n][1][3]-y) < .5 for n in t], bool)
                return not (~own & (low[t] < Z[j, 1]) & (high[t] > Z[j, 0]+.02)).any()
            # A second storey, bridge or tower standing on the roof: leave it alone. The sorting halls' own plant is planned round.
            if short != "sorting" and not free([(*q.bounds, h+.6, h+1.6) for h, q in roofs[:1]]) and not free([(*q.buffer(-2.5).bounds, h+2., h+6.) for h, q in roofs[:1] if not q.buffer(-2.5).is_empty]): tally[short, "taken"] += 1; continue
            used = Counter(v for (u, w), v in near.items() if np.hypot(u-x, w-y) < 90)
            for v in sorted("abc", key=lambda v: (used[v], unit(i, v))):
                if free(made[key, v][1]): break
            else: v = "x"
            near[x, y] = v; poses.append([f"{PREFIX}{short}_{LABEL[v]}", [x, y, z, yaw]]); tally[short, v] += 1
    def export(folder, wanted):
        for name in wanted:
            short, label = name.removeprefix(PREFIX).rsplit("_", 1); v = next(k for k, q in LABEL.items() if q == label); key = next(k for k, q in HOSTS.items() if q[0] == short); yield kit.export(made[key, v][0], name, folder)
    return layers.append(district, data, "roofdecks", poses, export, [dict(tally={" ".join(k): n for k, n in tally.items()})]), tally
