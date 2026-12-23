"""Reserve the working sides of real cabinets, windows and seats.

The activity contract points at a group 14 public branch. Its slots use
existing XYZ approach nodes of their own. A worktop's inspection probe
ends at the counter, but a walk and its standing place must stop short.
"""

from __future__ import annotations

from collections import Counter
from math import radians, cos, sin
from itertools import pairwise
from types import SimpleNamespace
import numpy as np

from ...quarters import wards
from ...trades import catalogue as trades
from .. import vendors, walkways, aisles, aisle_clearance as ac, podia
from ..streetlife.seating import BENCH
from ..podia import joint

TEA = "ub49_highwalk_tea"
CUSHION = 0.19


def _point(axis, z, x, y):
    return [round(float(v), 5) for v in (*axis.xy(x, y), z)]


def _slot(axis, z, use, at, arrive, sign, h=0.0):
    t = radians(axis.angle)
    return dict(
        use=use,
        point=_point(axis, z, *at),
        approach=_point(axis, z, *arrive),
        facing=[round(-sin(t) * sign, 6), round(cos(t) * sign, 6), 0.0],
        seat_height=h,
    )


def _place(record, zone, axis, tag, kind, key, public, slots, branches):
    bid = record["bid"]
    climate = wards.local(zone, bid, axis.x, axis.y)
    site = SimpleNamespace(bid=bid, district=zone, climate=climate, axis=axis)
    p = vendors._place(site, "arcade/" + tag, kind, key, (0.0, 0.0), public, slots)
    record.setdefault("activity", []).append(p)
    record.setdefault("branches", []).append(branches)


def at_bay(record, zone, root, z, bay, start, add):
    axis = root.subframe(bay.axis.x, bay.axis.y, bay.axis.angle)
    first = len(record["walks"])
    slots = []

    def stop(slot, *via):
        path = [start, *[_point(axis, z, *p) for p in via], slot["approach"]]
        add(record, 14, bay.use + " " + slot["use"] + " " + str(len(slots)), path)
        slots.append(slot)

    if bay.use == "seat":
        for x, y, h, _ in BENCH:
            stop(_slot(axis, z, "seat", (x, CUSHION + y), (x, -0.42), -1, h))
        kind, key = "loge", "bench"
    elif bay.use == "stall":
        # Keep the lane between raised displays entirely clear, even with
        # a second customer on the inside end of the counter.
        kind, key = "tea", TEA
        position = [round(v, 5) for v in (axis.x, axis.y, z, (axis.angle + 180.0) % 360.0 - 180.0)]
        record["placements"].append([key, position])
        stop(_slot(axis, z, "customer", (-0.40, -0.395), (-0.40, -0.785), 1))
        stop(_slot(axis, z, "queue", (-1.21, -0.465), (-1.24, -0.792), 1))
        stop(_slot(axis, z, "staff", (-0.42, 0.924), (0.14, 0.924), -1), (0.99, -0.532), (0.99, 0.924))
    else:
        return
    _place(record, zone, axis, bay.use, kind, key, first, slots, list(range(first, first + len(slots))))


def counter(record, zone, pose, z, room, public, private, add):
    axis = pose
    key = room["id"]
    x, _, reach, h = vendors.BOOTHS[key]
    floor = z + h
    customer = _slot(
        axis,
        floor,
        "customer",
        (x - 0.27 * (1.0 if x < 0.0 else -1.0), reach - 0.46),
        (x, reach - 0.68),
        1,
    )
    actual = record["walks"][private][-3:]
    if np.linalg.norm(np.subtract(customer["approach"], actual)) > 2e-5:
        raise ValueError(("Changed shop stop", record["bid"], key))
    customer["approach"] = actual
    slots = [customer]
    indices = [private]
    label = key.removeprefix(trades.PREFIX)
    if key in trades.OPEN:
        a, b = trades.staff(label)[-2:]
        side = 1.0 if x < 0.0 else -1.0
        arrival = _slot(axis, floor, "staff", b[:2], a[:2], -1)
        # The public tip can be occupied. Peel away at the clear doorway
        # and turn around the actual end of the counter instead.
        line = record["walks"][private]
        entry = _point(axis, floor, x, 0.24)
        line[-3:-3] = entry
        path = [
            entry,
            *(
                _point(axis, floor, u, v)
                for u, v in (
                    (-side * 0.361, 0.858),
                    (-side * 0.162, 1.121),
                    (side * 0.39, 1.24),
                    (side * 0.39, b[1]),
                )
            ),
            arrival["approach"],
        ]
        indices.append(len(record["walks"]))
        add(record, 14, key + " service aisle", path)
        slots.append(arrival)
    _place(record, zone, axis, label, "counter", key, public, slots, indices)


def _visible(district, record, walks, checks):
    """A proxy may miss a slender guard rail or a pendant in the occupied
    aisle. Sweep both the original walking lines and occupied movements
    against the actual new render triangles too. Leave deliberate hand
    contacts out of this body sweep.
    """
    paths = [np.array(walkways._points(w)) for w in walks if w[1] in (14, 15, 16, 18)]
    paths.extend(p for slot, p in checks if slot is not None)
    edges = np.asarray([ab for path in paths for ab in pairwise(path)]) + [0.0, 0.0, ac.SHOE]
    for key, pose in record["placements"]:
        if not key.startswith("ub49_highwalk_"):
            continue
        faces = district.assets.triangles(district.assets.files[key])
        mesh = ac.Triangles()
        mesh.index_faces(faces)
        local = (edges - pose[:3]) @ ac.matrix(pose[3]).T
        hit = next(ac.body_hits(mesh, local, ac.RADIUS, ac.HEIGHT, tolerance=0.0), None)
        if hit:
            raise ValueError(
                ("Arcade finish obstructs body", record["bid"], key, edges[hit[0]].tolist())
            )


def prove(data, jobs, records, folders):
    """On the final paired meshes, measure occupied swept approaches both
    ways, including the short step from the signed stop to each worktop.
    """
    if not records:
        return {}
    district = podia.scene(data, folders)
    art = ac.Furnishings(district, jobs)
    busy = ac.Occupants(jobs)
    blocks = {j["bid"]: j for j in jobs}
    counts = Counter()
    for r in records:
        job = blocks[r["bid"]]
        offset = r["first_walk"]
        places = {p["id"]: p for p in job.get("activity", [])}
        checks = []
        for p, indices in zip(r.get("activity", ()), r.get("branches", ()), strict=True):
            actual = places[p["id"]]
            if actual != dict(p, walk=offset + p["walk"]):
                raise ValueError(("Changed arcade venue", p["id"]))
            for i, (slot, index) in enumerate(zip(actual["slots"], indices, strict=True)):
                row = job["walks"][offset + index]
                pts = np.array(walkways._points(row))
                if row[1] not in (14, 16) or not np.array_equal(pts[-1], slot["approach"]):
                    raise ValueError(("Unsigned arcade approach", p["id"], i))
                checks.append(((p["id"], i), aisles._sweep(slot, pts[::-1])))
                counts[slot["use"]] += 1
        branch_indices = {k for ls in r.get("branches", ()) for k in ls}
        for i, name in enumerate(r["labels"]):
            if name.startswith("arcade ") and i not in branch_indices:
                row = job["walks"][offset + i]
                checks.append((None, np.array(walkways._points(row))))
        _visible(district, r, job["walks"], checks)
        if not checks:
            continue
        scene = district.scene([ac.Walk(0, 14, pts, None) for _, pts in checks])
        for ident, pts in checks:
            reason = ac.assess(scene, art, busy, ident, pts)
            if reason or not joint._both(scene, pts):
                raise ValueError(("Blocked arcade", r["bid"], ident, reason))
            counts["legs"] += 2 * (len(pts) - 1)
        errors = vendors.validate(district, [places[p["id"]] for p in r.get("activity", ())])
        if errors:
            raise ValueError(("Invalid arcade slot", errors[0]))
    if list(district.assets.changed()):
        raise ValueError("Changed arcade meshes")
    return dict(counts)
