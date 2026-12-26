"""Give every crescent tower a back: one of three looks, other than its neighbours', without galleries where something stands close, none where it touches."""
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
from . import DEEP, FACES, HOST, PREFIX, Bent, build, name, pieces

WALK = .44                                              # free width kept between the new skin and a walking line


def strip(face, near, far, z0, z1):
    """The space a face takes: its outline from near to far before the wall, cut at the bends."""
    side = Bent(*FACES[face][:3]); u = side.steps(side.u0+.3, side.u1-.3)
    return [(np.array([side.place(a, near), side.place(b, near), side.place(b, far), side.place(a, far)]), z0, z1) for a, b in zip(u, u[1:])]


def install(district, data, base, walks):
    A = Sources(tuple(district.folders)); keys = data["block_part_ids"]; fac = scene.calibration(A)
    rows = [(k, r) for k, r in base if len(r) >= 6]+[(keys[r[0]], r) for r in data["instances"]]; ext = {k: clearance.envelope(A, k, fac) for k in {k for k, _ in rows}}
    rows = [q for q in rows if not q[0].startswith(("mp45_", "meridian_next_chunk_")) and (ext[q[0]][3:5]-ext[q[0]][:2]).max() < 130 and ext[q[0]][5]-ext[q[0]][2] > .06]
    spot = np.array([r[2:4] for _, r in rows], float); plans, low, high = survey.obbs(rows, ext); tree = s.STRtree(plans)
    lines = [s.LineString(p[:, :2]) for p in walks]; zs = np.array([(p[:, 2].min(), p[:, 2].max()) for p in walks]); wt = s.STRtree(lines)
    poses, tally, near, blocks = [], Counter(), {}, Counter()
    for i, (k, r) in enumerate(rows):
        if k != HOST or (len(r) > 6 and any(r[6:8])): continue
        x, y, z, yaw = map(float, r[2:6]); an = math.radians(yaw); R = np.array([[math.cos(an), math.sin(an)], [-math.sin(an), math.cos(an)]])
        def free(face, near_, far, z0, z1, ways=False):
            B = strip(face, near_, far, z0, z1); P = [s.Polygon(q@R+[x, y]) for q, _, _ in B]; j, e = tree.query(P, predicate="intersects"); own = np.hypot(*(spot[e]-spot[i]).T) < .5
            hit = (low[e] < z+z1) & (high[e] > z+z0) & ~own; blocks.update(rows[n][0] for n in set(e[hit]))
            if hit.any(): return False
            if not ways: return True
            j, e = wt.query(P, predicate="dwithin", distance=WALK); return not ((zs[e, 0] < z+z1) & (zs[e, 1]+2.1 > z+z0)).any()
        used = Counter(v for (p, q), v in near.items() if math.hypot(p-x, q-y) < 130); v = min("abc", key=lambda v: (used[v], unit(i, v))); near[x, y] = v
        for face, half in pieces(v):
            z0, z1 = FACES[face][1:3]
            if half == "low":
                ok = free(face, .04, .3, .1, 5.4, True); tally["ground floor" if ok else "ground floor: no room"] += 1
                if ok: poses.append([name(face, v, half), [x, y, z, yaw]])
                continue
            a = max(z0, 5.8); pick = v if free(face, .04, DEEP+.05, a, z1) else "x" if free(face, .04, .3, a, z1) else None; tally["galleries and balconies" if pick == v else "shallow" if pick else "no room"] += 1
            if pick: poses.append([name(face, pick, half), [x, y, z, yaw]])
    def export(folder, wanted):
        for key in wanted: face, v, half = key.removeprefix(PREFIX).split("_"); m = kit.studio(); build(m, face, v, half); yield kit.export(m, key, folder)
    return layers.append(district, data, "crescents", poses, export, [dict(tally=dict(tally))]), (tally, blocks)
