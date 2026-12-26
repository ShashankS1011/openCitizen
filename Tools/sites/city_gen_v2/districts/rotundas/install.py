"""Which round house stands on which of the old round lobbies, and the change of the city's lists. The six towers that footbridges run into keep the old shaft."""
from __future__ import annotations

import hashlib
import math
from collections import Counter

import numpy as np

from .. import layers
from ...quarters.publish import packed
from ...urban_blocks import kit
from . import FORMS, HOST, ground

PREFIX, OLD, SHAFT = "ub49_rotunda_", "ub49_upper_drum", "ub49_rotunda_drum"
TALL, LOW = ("prism", "halves", "twist"), ("crescent", "stack", "holder")
BRIDGES = ("mkvm_enclosed_glass_skybridge_8m", "mkvm_open_mezzanine_catwalk_6m", "mc3_armored_skybridge_16m")


def choose(hosts, towers, bridged, works):
    """hosts: x, y, z, yaw. towers, works: x, y of tall buildings and of workshops. -> a form and a turn for each host; None keeps the old shaft."""
    P = np.array([h[:2] for h in hosts]); near = lambda q, r: np.array([(np.hypot(*(np.asarray(q)-p).T) < r).sum() for p in P]) if len(q) else np.zeros(len(P))
    crowd, craft = near(towers, 330.), near(works, 220.); D = np.hypot(P[:, None, 0]-P[None, :, 0], P[:, None, 1]-P[None, :, 1]); out = {i: None for i in range(len(P)) if bridged[i]}; used = Counter()
    dense = (D < 300).sum(1)
    for i in sorted(set(range(len(P)))-set(out), key=lambda i: (-dense[i], i)):
        def cost(k):
            c = sum(1000./(40.+D[i, j]) for j, v in out.items() if v == k and D[i, j] < 420.)
            c += 2.2*used[k]/(4. if k == "holder" else 7.)
            c += 1.6*(k in TALL)*(crowd[i] < 2)+1.1*(k in LOW)*(crowd[i] >= 4)
            return c+(k == "holder")*(1.4 if craft[i] == 0 else -.8)
        k = min(FORMS, key=lambda k: (round(cost(k), 6), k)); out[i] = k; used[k] += 1
    turns = [0. if k is None or k == "crescent" else 40.*((i*5) % 9) for i, k in sorted(out.items())]
    return [out[i] for i in range(len(P))], turns, dict(crowd=crowd.tolist(), craft=craft.tolist())


def export(folder, keys, lobby):
    for key in keys:
        if key == SHAFT: m = ground.split(lobby, True)
        else: m = kit.studio(); FORMS[key.removeprefix(PREFIX)](m)
        yield kit.export(m, key, folder)


def install(district, data, hosts, names, turns, source):
    """The overlay row of each changed tower becomes its new house; the kept ones get their shaft in a layer of their own. source: the old tower's mesh."""
    doc, start = layers.current(district, data); folder = district.manifest.parent; keys = data["block_part_ids"]
    want = {tuple(np.round(h[:2], 1)): (n, [*map(float, h[:3]), float(h[3]+t) % 360.], [float(v) for v in h[:4]]) for h, n, t in zip(hosts, names, turns)}
    rows = [i for i, (k, _) in enumerate(doc["placements"]) if k == OLD]
    signed = [(t["first"], t["first"]+t["count"]) for t in (*doc["layers"], doc["decks"], doc["roadside"])]+[(a, b) for a, b, *_ in doc["tower_banks"]]
    if any(a <= i < b for i in rows for a, b in signed): raise ValueError("The old drums lie in a signed slice")
    forms = sorted({n for n in names if n}); records = list(export(folder, [PREFIX+k for k in forms], source)); doc["parts"] = sorted(doc["parts"]+records, key=lambda p: p["id"]); index = {}
    for r in records: index[r["id"]] = len(keys); keys.append(r["id"]); data["blocks"].append(r["path"])
    data["required"] = sorted(set(data["required"]) | {r["path"].split(".")[0]+c for r in records for c in ("", "_c")}); data["package_count"] = len(data["required"])
    spots = [(a["placements"], j) for a in doc["assemblies"] for j in range(len(a["placements"]))]; done, late = 0, []
    for i in rows:
        at = tuple(np.round(doc["placements"][i][1][:2], 1)); n, pose, plain = want.pop(at)
        if n is None: late.append([SHAFT, plain]); continue
        k = PREFIX+n; doc["placements"][i] = [k, pose]; data["instances"][start+i] = [index[k], 0, *pose]; done += 1
        if i < len(spots): spots[i][0][spots[i][1]] = [k, pose]
    late += [[SHAFT, plain] if n is None else [PREFIX+n, pose] for n, pose, plain in want.values()]
    raw = packed(doc); district.manifest.write_bytes(raw); data["works"] = district.works = hashlib.sha256(raw).hexdigest(); district.assemblies = doc; layers.current(district, data)
    tag = layers.append(district, data, "rotundas", late, lambda f, ks: export(f, ks, source), [dict(form=n or "old shaft") for n in names])
    return dict(swapped=done, late=len(late), layer=tag and tag["count"]), Counter(n or "old shaft" for n in names)
