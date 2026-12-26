"""Windows on the sides of the stock buildings, side by side with what already hangs on them: placed only where a wall is free and seen."""
from __future__ import annotations

from collections import Counter
from copy import copy

import numpy as np
import shapely as s

from .. import _walk_scene as scene, layers
from ..rainwalk import clearance
from ...quarters import survey
from ...urban_blocks import kit
from ...urban_blocks.verify.sources import Sources
from . import Side
from .bays import dress
from .hosts import HOSTS

PREFIX = "ub49_wallfront_sides_"
AIR = .05
WALK = .74                                              # from the wall to the line people walk on


HALVES = ("low0", "low1", "low2", "high0", "high1", "high2")   # each side in six pieces, so that one pipe or stall does not leave the whole wall bare


def level(half): return half.rstrip("ab0123456789")
def third(half): return int(half[-1]) if half[-1].isdigit() else int(half[-2])+(.5 if half[-1] == "b" else 0.)


def name(host, angle, half): return f"{PREFIX}{host}_{angle}_{half}"


def tris(assets, key):
    from ..wallfronts import anchors
    return np.concatenate([t for _, t in anchors._groups(clearance.parts(assets, key)[0]) if len(t)])


MEASURED = {}


def draw(m, shape, host, angle, half):
    if (host, angle) not in MEASURED: MEASURED[host, angle] = Side(shape, angle)
    side = copy(MEASURED[host, angle]); side.used = np.zeros_like(side.used); side.openings = []; dress(m, side, HOSTS[host][0], seed=angle+len(host), half=level(half), third=third(half)); return side


def survey_sides(data, folders, walks, base):
    """base: every standing row of the old city as (key, row). Returns poses, the sides by part name and a tally."""
    A = Sources(folders); keys = data["block_part_ids"]; fac = scene.calibration(A); shapes = {}; sides = {}
    rows = [(k, r) for k, r in base if len(r) >= 6]+[(keys[r[0]], r) for r in data["instances"]]
    rows = [q for q in rows if not q[0].startswith(("mp45_", "meridian_next_chunk_", "ub49_office_"))]
    ext = {}
    for k in {k for k, _ in rows}: ext[k] = clearance.envelope(A, k, fac)
    rows = [q for q in rows if (ext[q[0]][3:5]-ext[q[0]][:2]).max() < 130 and ext[q[0]][5]-ext[q[0]][2] > .06]
    plans, low, high = survey.obbs(rows, ext); tree = s.STRtree(plans)
    house = np.array([min(ext[k][3:]-ext[k][:3]) > 4.5 for k, _ in rows]); lines = [s.LineString(p[:, :2]) for p in walks]; zs = np.array([(p[:, 2].min(), p[:, 2].max()) for p in walks]); wt = s.STRtree(lines)
    spots = np.array([[*map(float, p[2:5])] for p in data["activity"]["places"]]) if False else None
    poses, tally = [], Counter(); at = {}
    for i, (k, r) in enumerate(rows):
        if k in HOSTS and k not in fac and not (len(r) > 6 and any(r[6:8])): at.setdefault(k, []).append(i)
    for k, own in at.items():
        shapes[k] = tris(A, k); own = np.array(own); P = np.array([rows[i][1][2:6] for i in own], float)
        c, q = np.cos(np.radians(P[:, 3])), np.sin(np.radians(P[:, 3])); R = np.stack([np.stack([c, q], -1), np.stack([-q, c], -1)], 1)
        for angle in HOSTS[k][1]:
            left = {}
            for half in HALVES+tuple(h+e for h in HALVES for e in "ab"):   # where a third is refused, each half of it may still stand
                key = name(k, angle, half); m = kit.studio(); side = draw(m, shapes[k], k, angle, half); sides[key] = side if m.mesh.faces and side.openings else None
                if sides[key] is None: continue
                O = side.openings; n = len(O)
                def plan(near, far):                    # copies x openings, as plans in the city
                    q = np.array([[side.t*u+side.n*v for u, v in ((a, w+near), (b, w+near), (b, w+far), (a, w+far))] for a, b, _, _, w in O])
                    return s.polygons((np.einsum("oci,pij->pocj", q, R)+P[:, None, None, :2]).reshape(-1, 4, 2))
                H = np.array([(h0, h1) for _, _, h0, h1, _ in O]); H = (P[:, None, 2, None]+H[None]).reshape(-1, 2); copy_ = np.repeat(np.arange(len(own)), n); self_ = own[copy_]
                j, t = tree.query(plan(.02, .3), predicate="dwithin", distance=AIR); ok = (low[t] < H[j, 1]) & (high[t] > H[j, 0]) & (t != self_[j]); j, t = j[ok], t[ok]
                hung = np.zeros(len(own), bool); hung[copy_[j[~house[t]]]] = True; behind = np.zeros(len(H), bool); behind[j[house[t]]] = True
                j, t = tree.query(plan(.35, 1.8), predicate="intersects"); ok = house[t] & (low[t] < H[j, 0]+.5) & (high[t] > H[j, 1]-.5) & (t != self_[j]); behind[j[ok]] = True
                shut = behind.reshape(-1, n).mean(1) > .55; walk = np.zeros(len(own), bool)
                if level(half) == "low":
                    j, t = wt.query(plan(.02, .3), predicate="dwithin", distance=WALK-.3); ok = (zs[t, 0] < H[j, 1]) & (zs[t, 1]+2.1 > H[j, 0]); walk[copy_[j[ok]]] = True
                small = half[-1] in "ab"; h = level(half)+(" half" if small else "")
                for i, a, b, w in zip(range(len(own)), hung, shut, walk):
                    if small and i not in left.get(half[:-1], ()): continue
                    if a or b or w: left.setdefault(half, set()).add(i); tally[h, "something hangs there" if a else "against a neighbour" if b else "too near a walk"] += 1; continue
                    poses.append([key, [float(v) for v in P[i]]]); tally[h, "placed"] += 1
    return poses, sides, shapes, tally


def install(district, data, walks, base):
    poses, sides, shapes, tally = survey_sides(data, tuple(district.folders), walks, base)
    def export(folder, keys):
        for key in keys:
            host, angle, half = key.removeprefix(PREFIX).rsplit("_", 2); m = kit.studio(); draw(m, shapes[host], host, int(angle), half)
            yield kit.export(m, key, folder)
    return layers.append(district, data, "sides", poses, export, [dict(tally={"/".join(k): v for k, v in tally.items()})]), tally
