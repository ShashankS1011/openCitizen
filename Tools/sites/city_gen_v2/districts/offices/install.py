"""New houses on the ground floors of the cube offices: which form goes where, and their signed layer."""
from __future__ import annotations

import hashlib
from collections import Counter

import numpy as np

from .. import layers
from ...quarters.publish import packed
from ...urban_blocks import kit
from . import ground
from .houses import HOUSES

PREFIX = "ub49_office_"
BRIDGES = ("mkvm_enclosed_glass_skybridge_8m", "mkvm_open_mezzanine_catwalk_6m", "mc3_armored_skybridge_16m")


def choose(hosts, towers, bridges):
    """hosts: poses x, y, z, yaw. Tall forms among the towers, low ones at the edge; near neighbours always differ."""
    P = np.array([h[:3] for h in hosts]); T = np.array(towers)[:, :2]; B = np.array(bridges)
    crowd = np.array([(np.hypot(*(T-p[:2]).T) < 330.).sum() for p in P]); out = {}
    for i in np.argsort(-crowd, kind="stable"):
        a = np.radians(hosts[i][3]); d = B[:, :2]-P[i, :2]; x, y = d[:, 0]*np.cos(a)+d[:, 1]*np.sin(a), -d[:, 0]*np.sin(a)+d[:, 1]*np.cos(a); z = B[:, 2]-P[i, 2]
        if ((np.abs(x) < 21) & (np.abs(y) < 19) & (z > 6) & (z < 40)).any():
            out[i] = "link"; continue
        order = ("trio", "blade", "terrace", "court") if crowd[i] >= 3 else ("terrace", "court", "trio", "blade") if crowd[i] else ("court", "terrace", "trio", "blade")
        near = [out[j] for j in np.argsort(np.hypot(*(P[:, :2]-P[i, :2]).T))[1:9] if j in out and np.hypot(*(P[j, :2]-P[i, :2])) < 190]
        used = Counter(near); allow = order[:3] if crowd[i] else order[:2]
        out[i] = min(allow, key=lambda k: (used[k], order.index(k)))
    return [out[i] for i in range(len(hosts))], crowd


def export(folder, keys):
    for key in keys:
        m = kit.studio(); HOUSES[key.removeprefix(PREFIX)](m)
        yield kit.export(m, key, folder)


OLD = "ub49_upper_woven"                                # window units made for the cube: each gives its row to the house at the same place


def install(district, data, hosts, towers, bridges):
    names, crowd = choose(hosts, towers, bridges); want = {tuple(np.round(h[:2], 1)): (PREFIX+n, [float(v) for v in h[:4]]) for n, h in zip(names, hosts)}
    doc, start = layers.current(district, data); folder = district.manifest.parent; keys = data["block_part_ids"]; at = keys.index(OLD); rows = [i for i, (k, _) in enumerate(doc["placements"]) if k == OLD]
    if any(t["first"] <= i < t["first"]+t["count"] for i in rows for t in (*doc["layers"], doc["decks"], doc["roadside"])) or any(a <= i < b for i in rows for a, b, *_ in doc["tower_banks"]): raise ValueError("The old window units lie in a signed slice")
    records = list(export(folder, [PREFIX+k for k in HOUSES])); doc["parts"] = sorted([p for p in doc["parts"] if p["id"] != OLD]+records, key=lambda p: p["id"])
    index = {}
    for n, r in enumerate(records):                     # the first new house takes the old name's place in the list, the others follow at the end
        if n == 0: keys[at] = r["id"]; data["blocks"][at] = r["path"]; index[r["id"]] = at
        else: index[r["id"]] = len(keys); keys.append(r["id"]); data["blocks"].append(r["path"])
    gone = r"/Game/Art/Modular/MeridianWorks/SM_"+OLD; data["required"] = sorted((set(data["required"])-{gone, gone+"_c"}) | {r["path"].split(".")[0]+c for r in records for c in ("", "_c")}); data["package_count"] = len(data["required"])
    spots, n = [], 0
    for a in doc["assemblies"]: spots += [(a["placements"], j) for j in range(len(a["placements"]))]
    for i in rows:
        k, pose = want.pop(tuple(np.round(doc["placements"][i][1][:2], 1))); doc["placements"][i] = [k, pose]; data["instances"][start+i] = [index[k], 0, *pose]
        if i < len(spots): spots[i][0][spots[i][1]] = [k, pose]
    for p in folder.glob(OLD+"*.glb"): p.unlink()
    raw = packed(doc); district.manifest.write_bytes(raw); data["works"] = district.works = hashlib.sha256(raw).hexdigest(); district.assemblies = doc; layers.current(district, data)
    tag = layers.append(district, data, "houses", [[k, p] for k, p in want.values()], lambda f, ks: [], [dict(form=n, towers=int(c)) for n, c in zip(names, crowd)]) if want else None
    return dict(swapped=len(rows), added=len(want), layer=tag), Counter(names)
