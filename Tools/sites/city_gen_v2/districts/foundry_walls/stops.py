"""Find a real return from a public lane to a wall-mounted tea dispenser."""

from __future__ import annotations

from collections import defaultdict
from math import dist
from types import SimpleNamespace

import numpy as np

from .. import aisle_clearance as ac, walkways, vendors, podia
from ...quarters import wards
from ...urban_blocks.plans import Axis
from . import tea

SOURCES = {
    "tn50_steam",
    "tn50_oven",
    "tn50_kelp",
    "tn50_pulse",
    "nl41_broth",
    "ub49_square_tea",
    "ub49_square_kettle",
    "ub49_porcelain",
    "ub49_streetlife_coffee",
    "ub49_streetlife_perch",
}


def _identity(slot):
    return slot.building.row, slot.ordinal


def _fronts(slots, blocked, job_map):
    shelters = {_identity(p) for i, p in enumerate(slots) if p.bay.style == "cover" and i not in blocked}
    for i, p in enumerate(slots):
        if i in blocked or p.bay.style != "kiosk" or _identity(p) not in shelters:
            continue
        # Pair a canteen wall with a nearby food workshop or market. A service
        # alley with no occupied ground floor keeps its existing process line.
        use = []
        for name, pose in job_map[p.bid]["placements"]:
            if name not in SOURCES:
                continue
            x, y, z = (np.array(pose[:3]) - p.origin) @ ac.matrix(-p.pose()[3])
            if 1.8 < -y < 11.6 and -0.91 < z < 0.48 and abs(x) < 6.2:
                use.append((abs(x) * 0.46 - y, name))
        if use:
            yield min(use)[0], p


def _starts(job, grade):
    """Use only existing XYZ knots with an exact connection to a public gate."""
    paths = {}
    gates = []
    for i, (r, label) in enumerate(zip(job["walks"], job["labels"], strict=True)):
        if r[1] == 15 or r[1] == 14 and all(abs(h - grade) < 0.5 for h in r[4::3]):
            paths[i] = walkways._points(r)
            if r[1] == 15 and label.startswith("entrance "):
                gates.append(paths[i][0])
    return walkways._flood(paths, gates[0]) if gates else set()


def _lanes(slot, points, counter):
    x, y, z, a = slot.pose()
    turn = ac.matrix(a)
    center = np.array([x, y, z])
    approach, foot = slot.waiting(counter)
    ordered = []
    for knot in points:
        u, v, h = (knot - center) @ turn.T
        distance = dist(knot, approach)
        if v < -2.27 and abs(h + 1.0 - tea.TABLE) < 0.081 and 0.66 < distance < 8.3:
            ordered.append((distance, knot))
    for _, knot in sorted(ordered)[:12]:
        yield np.array([knot, approach, foot])


def _proposal(slot, path, plan, counter):
    x, y, z, a = slot.pose()
    axis = Axis(x, y, a)
    zone = plan["zone"]
    target = SimpleNamespace(
        bid=slot.bid, district=zone, axis=axis, climate=wards.local(zone, slot.bid, x, y)
    )
    facing = np.array([0.0, 1.0, 0.0]) @ ac.matrix(a)
    bind = dict(
        use="customer",
        point=path[-1].tolist(),
        approach=path[-2].tolist(),
        facing=facing.round(6).tolist(),
        seat_height=0.0,
    )
    place = vendors._place(
        target, "reclaim/" + str(slot.building.row), "tea", tea.KEY, (counter, -tea.FRONT - 0.552), 0, [bind]
    )
    return dict(
        bid=slot.bid,
        address=slot.building.row,
        bay=slot.ordinal,
        place=place,
        counter=counter,
        pose=slot.pose(),
        walk=[slot.bid, 14, *path[:-1].ravel().tolist()],
    )


def _assess(scene, art, busy, path, grade):
    heights, _, _ = ac.sample_floor(scene, path[1:])
    if not np.isfinite(heights).all() or max(abs(heights - path[1:, 2])) > 0.04:
        return False
    path[1:, 2] = np.round(heights, 5)
    return max(abs(path[:, 2] - grade)) < 0.5 and not ac.assess(scene, art, busy, None, path)


def select(data, jobs, slots, blocked, folders, plans):
    job_map = {j["bid"]: j for j in jobs}
    plan_map = {p["bid"]: p for p in plans}
    options = defaultdict(list)
    for score, slot in _fronts(slots, blocked, job_map):
        if slot.bid in plan_map:
            options[slot.bid].append((score, slot))
    if not options:
        return {}
    district = podia.scene(data, folders)
    art = ac.Furnishings(district, jobs)
    busy = ac.Occupants(jobs)
    offers = {}
    for bid, items in sorted(options.items()):
        plan = plan_map[bid]
        points = _starts(job_map[bid], plan["z"])
        for _, slot in sorted(items, key=lambda x: (x[0], *_identity(x[1]))):
            lanes = [(c, t) for c in slot.counters for t in _lanes(slot, points, c)]
            if not lanes:
                continue
            scene = district.scene([ac.Walk(i, 14, t, None) for i, (_, t) in enumerate(lanes)])
            accepted = next(((c, t) for c, t in lanes if _assess(scene, art, busy, t, plan["z"])), None)
            if accepted is not None:
                c, t = accepted
                offers[_identity(slot)] = _proposal(slot, t, plan, c)
                break
    return offers


def prove(data, jobs, services, placements, folders):
    """Use the exported proxy for the hand and all visible shapes for the body."""
    if not services:
        return
    district = podia.scene(data, folders)
    places = [r["place"] for r in services]
    errors = vendors.validate(district, places)
    if errors:
        raise ValueError(("Unusable tea worktop", errors[:3]))
    extra = dict(placements=placements, activity=places)
    busy = ac.Occupants([*jobs, extra])
    art = ac.Furnishings(district, [*jobs, extra])
    surface = ac.Triangles()
    surface.index_faces(district.assets.triangles(district.assets.files[tea.KEY]))
    for record in services:
        place = record["place"]
        slot = place["slots"][0]
        path = np.array([*walkways._points(record["walk"]), slot["point"]])
        # Include the full customer reach in the geometry gather.
        face = np.array(slot["facing"])
        test = np.vstack((path, path[-1] + face * vendors.REACH))
        scene = district.scene([ac.Walk(0, 14, test, None)])
        issue = ac.assess(scene, art, busy, (place["id"], 0), path)
        dist, owner = scene.ray(path[-1] + [0.0, 0.0, 0.7], face, vendors.REACH)
        if issue or owner is None or scene.owner(owner).key != tea.KEY or dist < ac.RADIUS:
            raise ValueError(("Rejected customer route", place["id"], issue, dist))
        # Confirm the player touches visible metal as well as the collider.
        pose = record["pose"]
        if [tea.KEY, pose] not in placements:
            raise ValueError(("Missing measured dispenser", place["id"]))
        turn = ac.matrix(-pose[3])
        visible, _ = surface.ray((path[-1] - pose[:3] + [0.0, 0.0, 0.7]) @ turn, face @ turn, vendors.REACH)
        if visible is None or visible < ac.RADIUS or abs(visible - dist) > 0.05:
            raise ValueError(("Missing or inaccurate worktop face", place["id"], visible, dist))
        record["reach_m"] = round(float(dist), 5)
        record["visible_m"] = round(float(visible), 5)


def append(job, record, plan):
    place = record["place"]
    walk = record["walk"]
    nodes = walkways._points(walk)
    if (
        not job["bid"] == record["bid"] == place["block"] == walk[0]
        or walk[1] != 14
        or nodes[0] not in _starts(job, plan["z"])
        or tuple(place["slots"][0]["approach"]) != nodes[-1]
        or any(p["id"] == place["id"] for p in job.get("activity", ()))
    ):
        raise ValueError(("Duplicate or disconnected tea counter", place["id"]))
    place["walk"] = len(job["walks"])
    job["walks"].append(walk)
    job["labels"].append("refill " + str(record["address"]))
    job.setdefault("activity", []).append(place)
