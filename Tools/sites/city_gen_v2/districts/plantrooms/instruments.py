"""Put one usable sampler on an already public promenade in each eligible lot.

The crew stands on the higher, continuous street, with no step down onto the
unreserved casting apron. Try the extended and ordinary equipment together,
then exchange only the selected fronts. A permanently occupied standing pose
must leave all previous pedestrian paths available.
"""

from __future__ import annotations

from collections import defaultdict
from math import dist
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
import shapely as s

from . import PREFIX, console, models
from .. import aisle_clearance as ac, vendors, podia, walkways
from ..footings import clearance
from ..foundry_walls import _preview, stops, survey
from ...quarters import wards
from ...urban_blocks import kit
from ...urban_blocks.plans import Axis


def facing(pose):
    return np.array([0.0, 1.0, 0.0]) @ ac.matrix(pose[3])


def lanes(pose, knots):
    """Approach from the footway side via an exact public graph knot."""
    x, y, z, a = pose
    centre = np.array([x, y, z])
    turn = ac.matrix(a)
    foot = centre - console.SETBACK * facing(pose)
    approach = foot - console.PULLBACK * facing(pose)
    ordered = []
    for knot in knots:
        _, v, h = (knot - centre) @ turn.T
        length = dist(knot, approach)
        if v <= -console.SETBACK - console.PULLBACK and -0.52 < h < -0.24 and 0.4 < length < 8.25:
            ordered.append((length, knot))
    for _, knot in sorted(ordered)[:12]:
        path = np.array([knot, approach, foot])
        path[1:, 2] = knot[2]
        path[1:] = path[1:].round(5)
        yield path


def _choices(district, data, fitted, instruments):
    jobs = {j["bid"]: j for j in district.jobs}
    plans = {p["bid"]: p for p in district.plans}
    knots = {}
    groups = []
    for i, old in enumerate(fitted):
        slot = instruments.get((old.address, old.ordinal))
        if slot is None or slot.recipe[1] != console.LEAN:
            continue
        bid = slot.bid
        if bid not in knots:
            knots[bid] = stops._starts(jobs[bid], plans[bid]["z"])
        paths = list(lanes(slot.pose(), knots[bid]))
        if paths:
            groups.append((i, slot, paths))
    if not groups:
        return []
    # Extra width around both the standing point and its turn. The pedestrian
    # pass already includes 0.52 m, leaving 0.71 m total for two 34 cm bodies.
    tree = s.STRtree([s.LineString(paths[0][1:, :2]).buffer(0.19) for _, _, paths in groups])
    lo = np.array([min(t[0, 2] for t in paths) for _, _, paths in groups])
    hi = np.array([max(t[0, 2] for t in paths) for _, _, paths in groups])
    reserved = ([a, *legs, b] for (a, b), legs in district.resident_approaches.items())
    busy = clearance.pedestrians(
        tree, lo - 0.11, hi + 2.0, survey.all_legs(data, district.jobs, reserved)
    )
    return [group for i, group in enumerate(groups) if i not in busy]


def _reach(scene, metal, path, slot):
    """Check both a low contact and a normal hand height on the actual GLB."""
    key = models.name(slot.recipe)
    pose = slot.pose()
    face = facing(pose)
    turn = ac.matrix(-pose[3])
    for h in (0.70, 1.05):
        hand = path[-1] + [0.0, 0.0, h]
        d, owner = scene.ray(hand, face, vendors.REACH)
        if owner is None or scene.owner(owner).key != key or d < ac.RADIUS:
            return False
        visible, _ = metal[key].ray((hand - pose[:3]) @ turn, face @ turn, vendors.REACH)
        if visible is None or visible < ac.RADIUS or abs(visible - d) > 0.025:
            return False
    return True


def _inspect(scene, art, busy, metal, path, slot, grade):
    heights, _, _ = ac.sample_floor(scene, path[1:])
    if not np.isfinite(heights).all() or max(abs(heights - path[1:, 2])) > 0.04:
        return False
    path[1:, 2] = heights.round(5)
    if max(abs(path[:, 2] - grade)) >= 0.5:
        return False
    if ac.assess(scene, art, busy, None, path) or ac.assess(scene, art, busy, None, path[::-1]):
        return False
    return _reach(scene, metal, path, slot)


def _stop(job, plan, slot, path):
    x, y, _, a = slot.pose()
    zone = plan["zone"]
    target = SimpleNamespace(
        bid=slot.bid, district=zone, axis=Axis(x, y, a), climate=wards.local(zone, slot.bid, x, y)
    )
    bind = dict(
        use="stand",
        point=path[-1].tolist(),
        approach=path[-2].tolist(),
        facing=facing(slot.pose()).round(6).tolist(),
        seat_height=0.0,
    )
    place = vendors._place(
        target,
        f"sampler/{slot.address}",
        "maintenance",
        models.name(slot.recipe),
        (0.0, -console.SETBACK),
        len(job["walks"]),
        [bind],
    )
    return place, [slot.bid, 14, *path[:-1].ravel().tolist()]


def _commit(job, plan, place, walk):
    nodes = walkways._points(walk)
    if (
        not job["bid"] == plan["bid"] == walk[0] == place["block"]
        or walk[1] != 14
        or place["walk"] != len(job["walks"])
        or nodes[0] not in stops._starts(job, plan["z"])
        or nodes[-1] != tuple(place["slots"][0]["approach"])
        or any(p["id"] == place["id"] for p in job.get("activity", ()))
    ):
        raise ValueError(("Invalid sampler connection", place["id"]))
    job["walks"].append(walk)
    job["labels"].append("sampler " + place["id"])
    job.setdefault("activity", []).append(place)


def _find(district, scene, groups, art):
    jobs = {j["bid"]: j for j in district.jobs}
    plans = {p["bid"]: p for p in district.plans}
    metal = {}
    for key in sorted({models.name(slot.recipe) for _, slot, _ in groups}):
        metal[key] = ac.Triangles()
        metal[key].index_faces(scene.assets.triangles(scene.assets.files[key]))
    by_bid = defaultdict(list)
    for i, slot, paths in groups:
        by_bid[slot.bid].extend((i, slot, path) for path in paths)
    found = []
    for bid, options in sorted(by_bid.items()):
        # A new occupant may constrain the next block even if its footway is
        # shared. Check arrival and departure against every earlier stop.
        busy = ac.Occupants([*district.jobs, dict(activity=[p for _, p, _ in found])])
        paths = [
            ac.Walk(j, 14, np.vstack((path, path[-1] + vendors.REACH * facing(slot.pose()))), None)
            for j, (_, slot, path) in enumerate(options)
        ]
        surface = scene.scene(paths)
        for i, slot, path in sorted(
            options, key=lambda row: (dist(*row[2][:2]), row[0], tuple(row[2][0]))
        ):
            if _inspect(surface, art, busy, metal, path, slot, plans[bid]["z"]):
                place, walk = _stop(jobs[bid], plans[bid], slot, path)
                # A later occupant must not block an earlier path either.
                candidate = ac.Occupants([dict(activity=[place])])
                if any(
                    any(candidate.others(None, np.array([*walkways._points(w), p["slots"][0]["point"]])))
                    for _, p, w in found
                ):
                    continue
                found.append((i, place, walk))
                break
    if found and (errors := vendors.validate(scene, [p for _, p, _ in found])):
        raise ValueError(("Unsafe sampler", errors[:3]))
    return found


def install(district, data, poses, fitted, parts, mounts, instruments):
    groups = _choices(district, data, fitted, instruments)
    if not groups:
        return []
    alternatives = {i: slot for i, slot, _ in groups}
    survey.independent([alternatives.get(i, slot) for i, slot in enumerate(fitted)])
    test = [[models.name(slot.recipe), slot.pose()] for _, slot, _ in groups]
    extras = [*poses, *mounts, *test]
    # The temporary export stays outside the Works directory unless at least
    # one physical approach really reaches it from the public graph.
    with TemporaryDirectory(dir=district.work) as temp:
        folder = Path(temp)
        records = {
            models.name(spec): kit.export(models.build(spec), models.name(spec), folder)
            for spec in sorted({slot.recipe for _, slot, _ in groups})
        }
        city = podia.scene(_preview(data, extras), (*district.folders, folder))
        art = ac.Furnishings(city, [*district.jobs, dict(placements=extras)], extra=(PREFIX,))
        selected = _find(district, city, groups, art)
        if not selected:
            return []
        for key in sorted({models.name(alternatives[i].recipe) for i, _, _ in selected}):
            for suffix in (".glb", "_c.glb"):
                (folder / (key + suffix)).replace(district.work / "meridian_works" / (key + suffix))
            parts.append(records[key])
    jobs = {j["bid"]: j for j in district.jobs}
    plans = {p["bid"]: p for p in district.plans}
    for i, place, walk in selected:
        bid = place["block"]
        _commit(jobs[bid], plans[bid], place, walk)
        mounts[i] = [models.name(alternatives[i].recipe), alternatives[i].pose()]
    used = {key for key, _ in mounts}
    parts[:] = [p for p in parts if p["id"] in used]
    return [place["id"] for _, place, _ in selected]
