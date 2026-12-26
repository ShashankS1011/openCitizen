"""Register the original raised landmark concourses under surviving towers.

These blocks have a built quarter and a retained upper deck, but no ordinary
job. Carry their signed pedestrian lines through a full two-way replay. A
geometrically adjacent section does not imply a live portal.
"""

from __future__ import annotations
from collections import Counter, defaultdict
from itertools import pairwise
import json
import math
from types import SimpleNamespace
import numpy as np

from ...quarters import survey
from ...quarters.publish import packed
from .. import walkways
from ..lower_city import streets
from ..podia import joint
from . import arcades, geometry, live, verify
from .openings import Route


def _chains(edges, pins):
    """Only coalesce degree-two runs, preserving the exact intermediate knots."""
    links = defaultdict(set)
    available = set()
    for a, b in edges:
        if a == b:
            continue
        links[a].add(b)
        links[b].add(a)
        available.add(tuple(sorted((a, b))))
    ends = {p for p in links if len(links[p]) != 2 or p in pins}

    def follow(a, b):
        path = [a, b]
        while True:
            available.remove(tuple(sorted((a, b))))
            if b in ends or b == path[0]:
                break
            a, b = b, next(iter(links[b] - {a}))
            path.append(b)
        return path

    for key in sorted(ends):
        for other in sorted(links[key]):
            if tuple(sorted((key, other))) in available:
                yield follow(key, other)
    while available:
        yield follow(*min(available))


def _floor(world, points):
    """Confirm both capsule directions, continuous support and original addresses."""
    if streets.valid(world, points):
        return points
    _, scene = walkways._corridor(world.district, points)
    for check in (walkways.landing_grade, walkways.refit):
        p = check(scene, points, False)
        if p is not None and streets.valid(world, p):
            return p
    return None


def _stair(world, stair, anchors):
    start = np.array(stair["terrace"])
    toe = np.array(stair["pavement"])
    graded = _floor(world, np.array([start, toe]))
    starts = sorted(
        (math.dist(k, start), k) for k in anchors if math.dist(k, start) < 3.0
    )
    for _, k in starts:
        for path in ([graded] if graded is not None else []) + [np.array([start, toe])]:
            line = _floor(world, np.vstack([k, path]))
            if line is not None and tuple(line[0]) == k:
                return line
    return None


def _public(world, data, bid):
    # Group 10 is the surveyed walking surface of an original quarter. Group 4
    # has hand targets, and group 12 includes viewpoints, neither is a street.
    edges = {
        tuple(sorted((a, b)))
        for row in data["walks"]
        if row[:2] == [bid, 10]
        for a, b in pairwise(live.zip_points(row))
        if a != b
    }
    checks = [
        Route("street", i, np.asarray(pair)) for i, pair in enumerate(sorted(edges))
    ]
    approved = verify.approved(world, checks, Counter(), Counter())
    forest = live.Forest()
    for path in approved:
        forest.path(path.points)
    if not forest.size:
        raise ValueError(("No open landmark concourse", bid))
    main = max(forest.size, key=forest.size.get)
    knots = {k for k in forest.parent if forest.root(k) == main}
    routes = [
        tuple(map(tuple, r.points)) for r in approved if tuple(r.points[0]) in knots
    ]
    return knots, routes, len(checks) - len(approved)


def _streets(world, data, bid, knots):
    worldmap = json.loads(survey.GEOMETRY.read_bytes())
    flights = {}
    for i, stair in enumerate(survey.chunks(worldmap, "terrace_access")):
        if stair["block_id"] != bid:
            continue
        flight = _stair(world, stair, knots)
        if flight is not None:
            flights[i] = flight
    if not flights:
        return
    # The first two knots at the stair toe locate the correct sidewalk strip.
    name = SimpleNamespace(span=SimpleNamespace(bid=bid))
    jobs = [(i, name, None, {"counter": path[::-1]}) for i, path in flights.items()]
    linked = streets.plan(world, data, jobs, attempts=14)
    for idx, (street, old) in linked.items():
        source = jobs[idx][0]
        steps = flights[source]
        if not np.array_equal(street[0], steps[-1]):
            continue
        full = np.vstack([street[::-1], steps[-2::-1]])
        if streets.valid(world, full):
            yield source, full, old


def plan(world, data, hosts):
    by_block = defaultdict(list)
    for h in hosts:
        by_block[h.bid].append(h)
    rows = []
    public = {"paths": [], "gates": [], "retained": []}
    report = []

    def append(bid, path, mark=None):
        idx = len(rows)
        rows.append([bid, 15, *np.asarray(path).ravel().tolist()])
        public["paths"].append(idx)
        if mark:
            public[mark].append(idx)
        return idx + len(data["walks"])

    for bid, bank in sorted(by_block.items()):
        knots, accepted, dropped = _public(world, data, bid)
        stairs = list(_streets(world, data, bid, knots))
        if not stairs:
            raise ValueError(("Landmark lacks a checked street approach", bid))
        starts = set()
        exits = []
        for number, path, old in stairs:
            starts.add(tuple(path[-1]))
            exits.append(
                {
                    "stair": number,
                    "walk": append(bid, path, "gates" if old else None),
                    "existing": old,
                }
            )
        entrances = []
        for h in bank:
            seams = joint.outlets(world.district, h, knots, count=4, limit=21.0)
            doors = []
            for side, path in seams:
                if not streets.valid(world, path):
                    continue
                starts.add(tuple(path[-1]))
                doors.append([side, append(bid, path, "retained")])
            if not doors:
                raise ValueError(("Detached landmark tower", h.address, bid))
            entrances.append(dict(address=h.address, doors=doors))
        courses = [append(bid, path) for path in _chains(accepted, starts)]
        report.append(
            dict(
                bid=bid,
                knots=len(knots),
                segments=len(accepted),
                dropped=dropped,
                streets=exits,
                entrances=entrances,
                courses=courses,
            )
        )
    world.check()
    return dict(
        version=1,
        input=verify._installation(data),
        proof=verify.digest([rows, public]),
        rows=rows,
        index=public,
    ), report


def reserve(district, data):
    """Protect every usable original stair toe before fitting out the footway."""
    import shapely as s
    original = set(data["sections"]) - {j["bid"] for j in district.jobs}
    streets = sorted({h.bid for h in district.towers if h.bid in original})
    if not streets:
        return {}, []
    world = geometry.Geometry(data, district.folders)
    expected, lanes = {}, []
    for bid in streets:
        knots, _, _ = _public(world, data, bid)
        expected[bid] = []
        for number, path, _ in _streets(world, data, bid, knots):
            expected[bid].append(number)
            lanes.append(s.LineString(path[:, :2]).buffer(.46, quad_segs=4))
    world.check()
    return expected, lanes


def _check(expected, report):
    remaining = {row["bid"]:{s["stair"] for s in row["streets"]} for row in report}
    for bid, numbers in expected.items():
        lost = set(numbers) - remaining.get(bid, set())
        if lost:
            raise ValueError(("Street furniture blocked a landmark stair",bid,sorted(lost)))


def install(district, data, traffic, *, expected=None):
    original = set(data["sections"]) - {j["bid"] for j in district.jobs}
    hosts = [h for h in district.towers if h.bid in original]
    if not hosts:
        return
    world = geometry.Geometry(data, district.folders)
    batch, report = plan(world, data, hosts)
    _check(expected or {}, report)
    verify.install(data, traffic, batch)
    del world
    shops = arcades.install(
        data, traffic, hosts, folders=district.folders, landmarks=original
    )
    if shops["summary"]["hosts"] != len(hosts):
        raise ValueError("Missing landmark interior")
    receipt = dict(blocks=report, shops=shops)
    (district.work / "tower_landmarks.json").write_bytes(packed(receipt))
    print(
        "Public landmark concourses", len(batch["rows"]), shops["summary"], flush=True
    )
    return receipt
