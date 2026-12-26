"""Most of the equal fans and heat exchangers in the street walls give their place, not only their address, to something else."""
from __future__ import annotations

import hashlib
import math
from collections import Counter

import numpy as np
from scipy.spatial import cKDTree

from .. import layers
from ...quarters.publish import packed
from ...quarters.wards import unit
from ...urban_blocks import kit
from ...urban_blocks.verify.sources import Sources
from ..rainwalk import clearance
from . import COMMON, KINDS, MACHINES, OLD, PREFIX, build

NEAR = 75.


def restore(doc):
    """Give every exchanged frame its first unit again and forget the parts, for a repeat run or an audit."""
    was = doc.pop("frames", None)
    if not was: return
    spots = [(a["placements"], j) for a in doc["assemblies"] for j in range(len(a["placements"]))]
    for key, rows in was.items():
        for i in rows:
            row = [key, doc["placements"][i][1]]; doc["placements"][i] = row
            if i < len(spots): spots[i][0][spots[i][1]] = row
    doc["parts"] = [p for p in doc["parts"] if not p["id"].startswith(PREFIX)]


def barred(district, data, poses):
    """Which places have a grille of the house before them: only a machine belongs behind bars."""
    from ..wallfronts import anchors
    A = Sources(tuple(district.folders)); keys = data["block_part_ids"]; P = np.array([p[:3] for p in poses]); yaw = np.radians([p[3] for p in poses]); tree = cKDTree(P[:, :2]); out = np.zeros(len(P), int); cache = {}
    for r in data["instances"]:
        k = keys[r[0]]
        if not k.startswith("ub49_lot") or k.endswith(("_curb", "_grade")): continue
        if k not in cache: t = [np.asarray(t, float).mean(1) for _, t in anchors._groups(clearance.parts(A, k)[0]) if len(t)]; cache[k] = np.concatenate(t) if t else np.zeros((0, 3))
        c = cache[k]
        if not len(c): continue
        a = math.radians(r[5]); X = np.stack([c[:, 0]*math.cos(a)-c[:, 1]*math.sin(a)+r[2], c[:, 0]*math.sin(a)+c[:, 1]*math.cos(a)+r[3], c[:, 2]+r[4]], 1); near = tree.query_ball_point(X[:, :2].mean(0), float(np.hypot(*(X[:, :2]-X[:, :2].mean(0)).T).max())+1.5)
        for n in near:
            d = X-P[n]; u = d[:, 0]*math.cos(yaw[n])+d[:, 1]*math.sin(yaw[n]); v = d[:, 1]*math.cos(yaw[n])-d[:, 0]*math.sin(yaw[n]); out[n] += int(((abs(u) < .8) & (v < -.3) & (v > -.95) & (d[:, 2] > 1.35) & (d[:, 2] < 3.1)).sum())
    return out > 3


def install(district, data):
    doc, start = layers.current(district, data); folder = district.manifest.parent; keys = data["block_part_ids"]; rows = [i for i, (k, _) in enumerate(doc["placements"]) if k in OLD]
    signed = [(t["first"], t["first"]+t["count"]) for t in (*doc["layers"], doc["decks"], doc["roadside"])]+[(a, b) for a, b, *_ in doc["tower_banks"]]; rows = [i for i in rows if not any(a <= i < b for a, b in signed)]
    P = np.array([doc["placements"][i][1][:3] for i in rows]); near = cKDTree(P).query_ball_point(P, NEAR); new, tally, cats = {}, Counter(), 0; bars = barred(district, data, [doc['placements'][i][1] for i in rows])
    for n, i in enumerate(rows):                        # the kind least seen around here; the old two take part in the choice
        used = Counter()
        for m in near[n]:
            if m in new: used[new[m]] += 1/(4+float(math.dist(P[m], P[n])))
        new[n] = min((*OLD, *MACHINES) if bars[n] else (*OLD, *COMMON), key=lambda k: (round(used[k], 4), unit(i, k)))
    tally['behind bars'] = int(bars.sum()); records = []
    for k in KINDS: m = kit.studio(); build(m, k); records.append(kit.export(m, PREFIX+k, folder))
    index = {}
    for r in records: index[r["id"]] = len(keys); keys.append(r["id"]); data["blocks"].append(r["path"])
    doc["parts"] = sorted(doc["parts"]+records, key=lambda p: p["id"]); data["required"] = sorted(set(data["required"]) | {r["path"].split(".")[0]+c for r in records for c in ("", "_c")}); data["package_count"] = len(data["required"])
    doc["frames"] = {k: [i for i in rows if doc["placements"][i][0] == k] for k in OLD}
    spots = [(a["placements"], j) for a in doc["assemblies"] for j in range(len(a["placements"]))]
    for n, i in enumerate(rows):
        k = new[n]; tally[k] += 1
        if k in OLD: k_ = k
        else:
            if k == "window": cats += 1; k = "cat" if cats % 14 == 5 else k
            k_ = PREFIX+k
        pose = doc["placements"][i][1]; doc["placements"][i] = [k_, pose]; data["instances"][start+i] = [keys.index(k_) if k in OLD else index[k_], 0, *pose]
        if i < len(spots): spots[i][0][spots[i][1]] = [k_, pose]
    raw = packed(doc); district.manifest.write_bytes(raw); data["works"] = district.works = hashlib.sha256(raw).hexdigest(); district.assemblies = doc; layers.current(district, data)
    return tally
