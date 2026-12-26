"""Give every research lab one of the three fronts, other than its neighbours'; a face with too little room gets the shallow one, or none."""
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
from . import FACES, HIGH, HOST, LOW, PREFIX, boxes, build


def install(district, data, base):
    A = Sources(tuple(district.folders)); keys = data["block_part_ids"]; fac = scene.calibration(A)
    rows = [(k, r) for k, r in base if len(r) >= 6]+[(keys[r[0]], r) for r in data["instances"]]; ext = {k: clearance.envelope(A, k, fac) for k in {k for k, _ in rows}}
    rows = [q for q in rows if not q[0].startswith(("mp45_", "meridian_next_chunk_")) and (ext[q[0]][3:5]-ext[q[0]][:2]).max() < 130]
    spot = np.array([r[2:4] for _, r in rows], float)
    plans, low, high = survey.obbs(rows, ext); tree = s.STRtree(plans); poses, tally, near, blocks = [], Counter(), {}, Counter()
    for i, (k, r) in enumerate(rows):
        if k != HOST or (len(r) > 6 and any(r[6:8])): continue
        x, y, z, yaw = map(float, r[2:6]); an = math.radians(yaw); R = np.array([[math.cos(an), math.sin(an)], [-math.sin(an), math.cos(an)]])
        def free(face, B):
            w, *_ = FACES[face]; g = math.radians(face-90); n = np.array([math.cos(g), math.sin(g)]); t = np.array([-n[1], n[0]])
            P = [s.Polygon(np.array([t*a+n*(w+.06), t*b+n*(w+.06), t*b+n*(w+o), t*a+n*(w+o)])@R+[x, y]) for a, b, _, _, o in B]; H = np.array([(p, q) for _, _, p, q, _ in B])+z
            j, e = tree.query(P, predicate="intersects"); own = np.hypot(*(spot[e]-spot[i]).T) < .5      # its own roof and windows are fitted to the building, not in the way
            hit = (low[e] < H[j, 1]) & (high[e] > H[j, 0]) & ~own; blocks.update(rows[k][0] for k in set(e[hit])); return not hit.any()
        used = Counter(v for (p, q), v in near.items() if math.hypot(p-x, q-y) < 130); v = min("abc", key=lambda v: (used[v], unit(i, v))); near[x, y] = v
        for face, (w, a, b) in FACES.items():
            sheet = lambda o: [(a-.6, b+.6, LOW, HIGH+.9, o)]
            pick = v if free(face, sheet(1.35)+boxes(face, v)) else "x" if free(face, sheet(.4)) else None
            tally[pick or "no room"] += 1
            if pick: poses.append([f"{PREFIX}{face}_{pick}s", [x, y, z, yaw]])
    def export(folder, wanted):
        for name in wanted: face, v = name.removeprefix(PREFIX).split("_"); m = kit.studio(); build(m, int(face), v[0]); yield kit.export(m, name, folder)
    return layers.append(district, data, "labs", poses, export, [dict(tally=dict(tally))]), (tally, blocks)
