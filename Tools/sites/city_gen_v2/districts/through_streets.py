"""Connect public entrances beyond immediately adjoining blocks.

The estuary separates the two quays. A diagonal station forecourt
separates the other two blocks. The district plan selects both entrances.
The solver traces each walk over existing sidewalks and paired dropped
kerbs, using the actual installed collision at street level.

Run after entrance grading and placement, before assigning city walk indices.
Earlier crossings remain in place. Roadside furniture then sees these walks
in its normal reservation pass.
"""

from __future__ import annotations

from collections import defaultdict
from types import SimpleNamespace

import numpy as np
import shapely as s

from ..quarters import survey
from ..quarters.publish import read
from ..urban_blocks.verify.replay import measure
from . import crossings as street
from . import crossings_missing, podia
from .crossings_grade import floor_gaps
from .crossings_graph import Graph, _lane
from .crossings_shoulder import _foot
from .legacy_links import intersections
from .legacy_links.geometry import Occupancy

# Each endpoint is a block and local entrance number. The chosen
# port gate also serves the southern quays. The east-facing market gate avoids
# the tracks on the station side and opens directly onto the boulevard.
CORRIDORS = (((84, 0), (111, 6)), ((703, 2), (711, 1)))


def _gates(jobs):
    gates = {}
    for job in jobs:
        for row, label in zip(job["walks"], job["labels"], strict=True):
            if not label.startswith("entrance "):
                continue
            key = job["bid"], int(label.split()[1])
            pts = np.asarray(row[2:], float).reshape(-1, 3)
            if (
                key in gates
                or row[:2] != [key[0], 15]
                or len(pts) < 2
                or np.linalg.norm(pts[0, :2] - pts[1, :2]) < 0.001
            ):
                raise ValueError(("Invalid street entrance", key))
            gates[key] = pts
    return gates


class Blocked(ValueError):
    """A legal physical route could not be fitted along this pavement chain."""


def _drops(arm, t):
    """The actual 2.8 m level band emitted at a crossing, up to the curb."""
    span = arm.chainage(arm.end[0]) - arm.chainage(arm.start[0])
    sides = []
    for sign in (-1, 1):
        kerb = arm.curb(t + sign * 1.4 / span)
        axis = street.lerp(arm.a, arm.b, arm.chainage(kerb) / arm.length)
        sides.append((kerb[:2], axis[:2]))
    return s.Polygon([*sides[0], *sides[1][::-1]])


def _corridor(plan, route, line, marks, bridges):
    """Outline the legal crossing, reserve the wall side, aim along the deck."""
    strips = []
    edges = []
    paired = defaultdict(list)
    controls = {p: p[:2] for p in marks}
    for arm, stations in plan.strips:
        if not route.near.intersects(s.LineString([arm.start[0], arm.end[0]])):
            continue
        a, b = arm.start
        u, v = arm.end
        # Reserve a margin against the terrace wall. At a map kiosk the
        # public standing position can otherwise close this narrow pass.
        left = 0.52 / arm.pavement
        edges.append(s.Polygon([b, street.lerp(b, a, left), street.lerp(v, u, left), v]).buffer(0))
        strips.append(s.Polygon([a, b, v, u]).buffer(0))
        for t in stations:
            at = arm.chainage(arm.curb(t)) / arm.length
            centre = Graph.node(street.lerp(arm.a, arm.b, at))
            if centre in marks:
                paired[centre].append(_drops(arm, t))
        if (arm.a, arm.b) in bridges:
            ends = [Graph.node(_lane(arm, t, 0.255)) for t in (0.0, 1.0)]
            if all(p in line for p in ends):
                # Keep the long straight on the raised public promenade.
                for t in (0.09, 0.91):
                    q = _lane(arm, t, 0.58)
                    controls[q] = q[:2]
    if any(len(paired[m]) != 2 for m in marks):
        raise Blocked("Missing paired drop on a through street")
    stripes = [strip for m in marks for strip in paired[m]]
    pavement = s.union_all([*strips, *stripes], grid_size=0.0001)
    ordered = sorted(controls.values(), key=lambda p: route.line.project(s.Point(p)))
    return pavement.buffer(0.0004), s.union_all(edges, grid_size=0.0001), ordered


def _admissible(points, footway, marks):
    """Deny excursions onto a vehicle lane, including diagonal turns."""
    line = s.LineString(points[:, :2])
    if not line.is_simple or not footway.covers(line):
        return False
    last = -1.0
    for p in marks:
        point = s.Point(p[:2])
        at = line.project(point)
        if at <= last or line.distance(point) > 0.025:
            return False
        last = at
    return True


def _fit(world, plan, route, line, marks, bridges, lane):
    legal, edges, controls = _corridor(plan, route, line, marks, bridges)

    # Reserve the shoulder of each access ramp so the first turn runs
    # outside its cheek, even where the enclosing building is very wide.
    def mouth(gate, reach):
        lip = _foot(gate, reach)
        return s.LineString([lip, gate[1, :2]]).buffer(1.42, cap_style="flat")

    route.first, route.last = _foot(route.a, 0.46), _foot(route.b, 0.32)
    busy = intersections._occupied(world, route)
    exclusion = s.union_all([busy, edges, mouth(route.a, 0.36), mouth(route.b, 0.25)])
    hard = exclusion.union(route.hard).buffer(0.017, quad_segs=4)
    room = s.set_precision(lane.available(route.near, s.Polygon()).difference(hard), 0.0001)
    trial = intersections._path(room, route, controls)
    if trial is None:
        raise Blocked("No clear public pavement between the marked crossings")
    points = crossings_missing._fit(world.district, route, trial)
    if points is None:
        raise Blocked("No supported, unobstructed crossing at this grade")
    mid = points[len(route.a) - 1 : len(points) - len(route.b) + 1]
    if not _admissible(mid, legal, marks) or world.occupants.intersects(points):
        raise Blocked("Through street conflicts with a kerb, turn or occupied position")
    # _fit proved the outward sweep and exact XYZ support. Check the return
    # independently, including both already registered approach flights.
    back = street.Walk(0, street.GROUP, points[::-1], None)
    scene = world.district.scene([back])
    if measure(scene, [back])["failures"] or next(floor_gaps(scene, back.points), None):
        raise Blocked("Blocked return path on a through street")
    return points


def _survey(data, jobs, targets, folders):
    gates = _gates(jobs)
    tree = s.STRtree([s.LineString(p[:, :2]) for p in gates.values()])
    layout = read(survey.GEOMETRY)
    plan = street.Pavements(layout, gates)
    graph = plan.network(0.255)
    decks = street._Decks(layout)
    lane = street._Pavement(plan, 0.32)
    bridges = {
        (tuple(road[k]), tuple(road[j]))
        for road in survey.chunks(layout, "streets")
        if road["is_bridge"]
        for k, j in (("p0", "p1"), ("p1", "p0"))
    }
    district = podia.scene(data, folders)
    active = [p for job in jobs for p in job.get("activity", ())]
    people = Occupancy(district.assets.city(), dict(data, activity=dict(places=active)))
    world = SimpleNamespace(district=district, occupants=people)
    cache = {}
    for first, last in targets:
        options = crossings_missing._links(graph, first[0], last[0])
        item = next((q for q in options if q[1:3] == (first, last)), None)
        if item is None:
            raise ValueError(("Missing through-street entrances or marked route", first, last))
        _, _, _, line, marks = item
        if any(decks.blocked(s.Point(v[:2])) for v in marks):
            raise ValueError(("Through street over station excavation", first, last))
        route = street._Route(first, last, line, gates, tree, district, cache, decks)
        try:
            pts = _fit(world, plan, route, line, marks, bridges, lane)
        except ValueError as error:
            raise ValueError(("Failed public through street", first, last, str(error))) from error
        yield street._record(first, last, marks[0], pts, 0.0, 0.0, centres=marks)
    if list(district.assets.changed()):
        raise ValueError("Collision changed during the through-street survey")


def connect(data, jobs, crossings, *, folders=(), corridors=CORRIDORS):
    """Fit the whole requested group before changing any job or crossing."""
    by_id = {j["bid"]: j for j in jobs}
    seen = {frozenset((v["a"], v["b"])) for v in crossings}
    targets = []
    for first, last in corridors:
        pair = frozenset((first[0], last[0]))
        if len(pair) != 2:
            raise ValueError("A through street must join two distinct blocks")
        if pair <= by_id.keys() and pair not in seen:
            targets.append((first, last))
            seen.add(pair)
    if not targets:
        return []
    links = list(_survey(data, jobs, targets, folders))
    for link in links:
        a, b = link["a"], link["b"]
        job = by_id[a]
        link["walk"] = len(job["walks"])
        job["walks"].append([a, street.GROUP, *link.pop("points")])
        job["labels"].append(f"crossing {a}/{link['start']} to {b}/{link['end']}")
    crossings.extend(links)
    return links
