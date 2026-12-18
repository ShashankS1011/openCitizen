"""Measured skyline for Mos Karris, fitted onto the existing houses.

The three larger buildings use surveyed anchors. House chimneys appear in
small groups around working roofs, leaving the other courts open. A dry
kiln stands out in the old salvage lots. The cistern quarter uses blue
still heads and the upper bazaar has taller, cloth-sided drying chambers.
"""
from collections import Counter
from hashlib import blake2s
import json
import math

import numpy as np

from ..medina_survey import SITE
from ..kharis_windworks import clearance as C
from ..kharis_windworks.build import OUT as WINDS, KIT as SHELLS
from ..kharis_souk.build import OUT as SOUK, KIT as SHOPS


DOMES = "fs_roof_dome_4m"
WALL = "kwg_wall_corner_bastion_16m"
HEADS = {
    64: ("sh2_atmo_condenser_spire_32m", "dockmaster", 30.31),
    123: ("sh3_windcatcher_adobe_tower_16m", "cistern", 32.17),
    181: (DOMES, "bazaar", 25.14),
}
# Ordered in the same way as the authored districts in mos_karran_v2.
DISTRICTS = [
    ("grand_bazaar", 7, ("dryer", "tall_dryer", "tall_dryer", "still")),
    ("central_starport", 5, ("windmill", "still", "still", "kiln")),
    ("old_medina", 6, ("dryer", "windmill", "dryer", "tall_dryer")),
    ("south_freight", 5, ("windmill", "kiln", "still")),
    ("scrapper", 6, ("kiln", "kiln", "still", "windmill")),
    ("moisture_guild", 5, ("still", "windmill", "still", "dryer")),
    ("smuggler", 6, ("windmill", "kiln", "tall_dryer", "dryer")),
]


def _order(i, seed):
    return int.from_bytes(blake2s(f"{i}/{seed}".encode(), digest_size=4).digest(), "big")


def _envelopes(visible, body):
    t = np.concatenate((C.mesh(visible), C.mesh(body)))
    # Slice on centre of face but bound the entire triangle. Narrow feet of
    # the towers clear nearby masts while the eaves can span above them.
    mid = t.mean(axis=1)
    key = np.floor(mid[:, 2]/1.25)*4 + 2*(mid[:, 0] > 0.) + (mid[:, 1] > 0.)
    if visible.stem == "ksky_dockmaster":
        # The sensor tower immediately SE of the harbour has less than a metre
        # of clearance at the base. Follow the round collar more closely.
        key = key*1024 + np.floor(mid[:,0]*1.6)*32 + np.floor(mid[:,1]*1.6)
    return np.asarray([C._bounds(t[key == k]) for k in np.unique(key)], dtype=float)


def _add_layer(street, plan, folder):
    first = len(street.files)
    files = [folder/(part+".glb") for part in plan["block_part_ids"]]
    draws = []
    for j, row in enumerate(plan["instances"]):
        if "mounts" in plan:
            seat = plan["anchors"][plan["mounts"][j]]
            if len(seat) == 9:
                row = [*row, 0., 0., seat[8]]
        draws.append(row)
    lo, hi = C.survey.extents(draws, [C.corners(p)[0] for p in files])
    street.files.extend(files)
    street.ids.extend(plan["block_part_ids"])
    for r, a, b in zip(draws, lo, hi):
        street.solid.add(len(street.rows), a, b)
        street.rows.append([r[0]+first, *r[1:]])


def _prepare(directory, names):
    street = C.Street(directory, [])
    wind = json.loads(WINDS.read_text())
    souk = json.loads(SOUK.read_text())
    _add_layer(street, wind, SHELLS)
    _add_layer(street, souk, SHOPS)
    for path in souk["walk_paths"]:
        nodes = path["points"] + path["points"][:int(path.get("closed", False))]
        for a, b in zip(nodes, nodes[1:]):
            street.paths.add(len(street.routes), np.minimum(a, b)-[C.BODY, C.BODY, .077],
                             np.maximum(a, b)+[C.BODY, C.BODY, C.HEAD])
            street.routes.append((a, b, C.BODY, C.HEAD))
    for name in names:
        pid = "ksky_"+name
        visible = directory/(pid+".glb")
        street.boxes[name] = _envelopes(visible, directory/(pid+"_c.glb"))
        street.parts[name] = visible
        street.index[name] = len(street.files)
        street.files.append(visible)
        street.ids.append(pid)
    return street, {q[0] for q in wind["anchors"]}


def _pose(row, z):
    return (row[2], row[3], round(z, 5), row[5])


def _distance(a, b):
    return math.hypot(a[0]-b[0], a[1]-b[1])


def resolve(scene, directory, names, report):
    street, occupied = _prepare(directory, names)
    ids, rows = scene["block_part_ids"], scene["instances"]
    picked = []
    rejected = Counter()
    population = Counter()

    def try_part(i, name, z, mandatory=False):
        if i in occupied:
            if mandatory:
                raise ValueError(f"{name} shares roof {i}")
            return False
        if street.rows[i][2:6] != rows[i][2:6]:
            raise ValueError(f"Moved host {i}")
        mount = (i, name, _pose(rows[i], z), 1.)
        reason = street.consider(mount)
        if reason:
            if mandatory:
                raise ValueError(f"{name} blocked by {reason}")
            rejected[reason.split()[-1]] += 1
            return False
        occupied.add(i)
        picked.append(mount)
        population[name] += 1
        return True

    for i, (pid, name, z) in HEADS.items():
        if ids[rows[i][0]] != pid:
            raise ValueError(f"Changed host {i}")
        try_part(i, name, z, True)
    bastions = [i for i, r in enumerate(rows) if ids[r[0]] == WALL]
    # Frame the caravan entrance, with a quieter sector over the open sands.
    for k in (0, 2, 5, 6, 9, 12, 15, 17, 18, 21, 23):
        i = bastions[k]
        try_part(i, "gate" if k in (5, 6, 12, 17, 18) else "post", rows[i][4]+11.48)
    districts = json.loads(SITE.read_text())["districts"]
    centres = [d["centre"] for d in districts]
    clusters = [[] for _ in centres]
    for i, row in enumerate(rows):
        if i in occupied or ids[row[0]] != DOMES or len(row) != 9:
            continue
        if row[6] or row[7] or not 1.05 <= row[8] <= 1.30:
            continue
        k = min(range(len(centres)), key=lambda j: _distance(row[2:4], centres[j]))
        clusters[k].append(i)

    def chimney(i, variants, choice):
        row = rows[i]
        if min(_distance(row[2:4], pos) for _, _, pos, _ in picked) < 9.1:
            return False
        return try_part(i, variants[choice % len(variants)], row[4]+1.635*row[8])

    groups = Counter()
    for d, (label, count, variants) in enumerate(DISTRICTS):
        if label not in districts[d]["id"]:
            raise ValueError(f"Reordered district {label}")
        houses = clusters[d]
        for i in sorted(houses, key=lambda j: _order(j, 31)):
            xy = rows[i][2:4]
            if min(_distance(xy, pos) for _, _, pos, _ in picked) < 37.:
                continue
            rank = _order(i, 808)
            if not chimney(i, variants, rank):
                continue
            groups[label] += 1
            # Filter first, so minor changes on an opposite roof don't make
            # the neighbours jump. Each group contains one to three homes.
            near = [j for j in houses if 9.1 <= _distance(xy, rows[j][2:4]) <= 26.]
            remaining = 0 if rank%7 == 0 else (2 if rank%7 < 4 else 1)
            for j in sorted(near, key=lambda q: _order(q, i)):
                if not remaining:
                    break
                if chimney(j, variants, rank+remaining):
                    remaining -= 1
            if groups[label] == count:
                break
    report.update(groups=dict(groups), population=dict(population), rejected=dict(rejected),
                  tested_envelopes=len(street.routes), exclusions=len(street.reserved))
    return picked
