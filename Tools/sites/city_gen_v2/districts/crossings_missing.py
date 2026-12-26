"""Reach a neighbouring frontage beyond a single drop-kerb walk.

Some large lots have a public entrance only on their far side. A fork can
also leave a pedestrian island between two signed crossings. Keep the same
measured entrances, look for real contiguous footways in the street graph,
and fit the entire route to the collision before advertising it.
"""

from __future__ import annotations

from copy import copy
from heapq import heappop, heappush
import math

import numpy as np
import shapely as s

from ..quarters import survey
from ..urban_blocks.verify.replay import contact, measure, RADIUS
from . import crossings as c
from . import crossings_grade as grade
from .crossings_graph import _lane
from .crossings_repairs import _Lane, _tactile
from .crossings_traffic import Traffic
from .crossings_turns import follow


def _reach(graph, start, foot_only=False, limit=430.0):
    """Shortest pavement chains on the original xyz graph. No plan-view joins."""
    parent = {start: None}
    cost = {start: 0.0}
    todo = [(0.0, start)]
    while todo:
        d, p = heappop(todo)
        if d != cost[p]:
            continue
        for q, span in graph.links[p].items():
            if foot_only and q in graph.zebra:
                continue
            via = d + span
            if via <= limit and via < cost.get(q, math.inf):
                cost[q] = via
                parent[q] = p
                heappush(todo, (via, q))
    return cost, parent


def _links(graph, a, b):
    ends = sorted(k for k in graph.gates if k[0] == b)
    choices = []
    for first in sorted(k for k in graph.gates if k[0] == a):
        costs, parent = _reach(graph, graph.gates[first])
        for last in ends:
            goal = graph.gates[last]
            if goal not in parent:
                continue
            line = []
            p = goal
            while p is not None:
                line.append(p)
                p = parent[p]
            line.reverse()
            marks = [q for q in line if q in graph.zebra]
            if 1 <= len(marks) <= 3:
                choices.append((costs[goal], first, last, line, marks))
    return sorted(choices)


def _frontages(plan, graph, first, last, limit):
    """Match opposite footways by reachability, not just the gates on one strip."""
    left, _ = _reach(graph, graph.gates[first], True, limit)
    right, _ = _reach(graph, graph.gates[last], True, limit)
    reverse = {(arm.b, arm.a): i for i, (arm, _) in enumerate(plan.strips)}
    for i, (arm, stops) in enumerate(plan.strips):
        j = reverse.get((arm.a, arm.b))
        if j is None or stops:
            continue
        other, marks = plan.strips[j]
        if marks:
            continue
        u = graph.node(_lane(arm, 0.0, 0.255))
        v = graph.node(_lane(other, 0.0, 0.255))
        if u not in left or v not in right:
            continue
        low = max(arm.chainage(arm.start[0]), arm.chainage(other.end[0]), 0.0)
        high = min(arm.chainage(arm.end[0]), arm.chainage(other.start[0]), arm.length)
        if high - low < 5.0:
            continue
        yield left[u] + right[v] + 2 * arm.road, i, j, low, high


def _shortcuts(world, plan, graph, decks, first, last, limit):
    """Add one flush zebra where adjacent side streets otherwise force a long loop."""
    strips = sorted(_frontages(plan, graph, first, last, limit))
    if not strips:
        return
    roads = {
        frozenset((tuple(r["p0"]), tuple(r["p1"])))
        for r in survey.chunks(world, "streets")
        if not r["is_bridge"] and not r["is_stair"]
    }
    traffic = Traffic(world, survey.load("streets")["lanes"])
    for _, i, j, low, high in strips:
        arm = plan.strips[i][0]
        if frozenset((arm.a, arm.b)) not in roads:
            continue
        for fraction in (0.5, 0.36, 0.64, 0.25, 0.75):
            along = low + (high - low) * fraction
            if min(along - low, high - along) < 2.2:
                continue
            centre = graph.node(c.lerp(arm.a, arm.b, along / arm.length))
            proposed = copy(plan)
            proposed.strips = plan.strips.copy()
            edges = []
            plates = []
            for index in (i, j):
                side = plan.strips[index][0]
                start = side.chainage(side.start[0])
                t = (side.chainage(centre) - start) / (side.chainage(side.end[0]) - start)
                proposed.strips[index] = side, [t]
                edges.append(side.curb(t))
                plates.append(_tactile(side, t))
            if not all(plates):
                continue
            stripe = s.LineString(edges)
            band = stripe.buffer(1.35, cap_style="square")
            if decks.blocked(band.buffer(0.44)):
                continue
            reserve = traffic.reserve(band)
            if any(s.Polygon(q).distance(reserve) < 0.12 for q in plates):
                continue
            network = proposed.network(0.255)
            for cost, _, road in network.routes(first, [last], limit=limit):
                if centre in road and cost + 8.0 < limit:
                    yield road, [centre], dict(edges=edges, plates=plates), band
                    break


def _overhangs(district, route):
    """Add precise building projections for unusually long, flat street runs.

    Large buildings are intentionally absent from the cheap lamp/tree
    footprints. Here only the facets near the path and body height matter.
    """
    for i in sorted(district.tree.query(route.line, predicate="dwithin", distance=4.5)):
        shape = district.tree.geometries[i]
        if shape.area <= 170.0 or not district.roles[i].startswith("base["):
            continue
        key, row = district.rows[i]
        z = route.line.interpolate(route.line.project(shape.centroid)).z
        if district.bottom[i] > z + 1.9 or district.top[i] < z + 0.17:
            continue
        turn = c.rotation(row) * (row[8] if len(row) == 9 else 1.0)
        if key in district.calibrated:
            turn = district.calibrated[key][:, None] * turn
        faces = district.assets.proxy(district.files[key]) @ turn + row[2:5]
        box = route.near.bounds
        lo, hi = faces.min(1), faces.max(1)
        keep = (hi[:, :2] >= box[:2]).all(1) & (lo[:, :2] <= box[2:]).all(1)
        local = faces[keep & (hi[:, 2] >= z + 0.17) & (lo[:, 2] <= z + 1.9)]
        if not len(local):
            continue
        faces2 = s.convex_hull(s.linestrings(local[:, :, :2]))
        selected = faces2[s.intersects(faces2, route.near)]
        if len(selected):
            yield s.union_all(s.buffer(selected, 0.391, quad_segs=3), grid_size=0.002)


def _approach(first, last, road, marks, gates, tree, district, decks):
    nominal = s.LineString(np.vstack((gates[first][0], road, gates[last][0])))
    fixtures = {}
    list(c._fixtures(district, nominal, fixtures))
    # A step-height sill can be the entire pavement under a pergola. Exclude
    # low panels only from the sketch. They remain in every physical check.
    for index, level in fixtures:
        if district.top[index] <= level / 10.0 + 0.22:
            fixtures[index, level] = None
    route = c._Route(first, last, road, gates, tree, district, fixtures, decks)
    if len(marks) == 1 and route.line.length > 250.0:
        for shape in _overhangs(district, route):
            route.hard = route.hard.union(shape)
    # At an obstructed drop, complete the turn a capsule radius before
    # reaching the obstruction. Keep the rest of the sidewalk available.
    turns = [road[i + j] for i, p in enumerate(road) if p in marks for j in (-1, 1)]
    nearby = [p for p in s.get_parts(route.hard) if any(p.dwithin(s.Point(q), 0.85) for q in turns)]
    if nearby:
        route.hard = route.hard.union(s.union_all(nearby).buffer(RADIUS, quad_segs=4))
    return route


def _drape(scene, u, v):
    """Seed a missed grade transition from the physical floor under each foot."""
    n = max(7, math.ceil(math.dist(u[:2], v[:2]) / 0.08))
    pts = np.linspace(u, v, n + 1)
    pts[:, 2] += contact(scene, pts)
    if not np.isfinite(pts).all():
        return None
    tangent = grade.footprint(scene, pts)
    pts[:, 2] = np.minimum(pts[:, 2] + 0.119, np.maximum(tangent, pts[:, 2]) + 0.006)
    return pts[grade.simplify(pts[:, 2], 0.004)]


def _pin_ends(points, first, last):
    """Carry the descent from a fixed sill back onto its adjoining pavement.

    The upward grade envelope can lift a registered address when the first
    sample is very close to a raised traction plate. Keep its exact XYZ.
    Limit the approach from both ends. A candidate still needs full interval
    support, both body sweeps and a new grade check after quantisation.
    """
    result = points.copy()
    result[0], result[-1] = first, last
    for leg in (result, result[::-1]):
        for i in range(1, len(leg) - 1):
            rise = .655 * math.dist(leg[i, :2], leg[i - 1, :2])
            leg[i, 2] = min(leg[i, 2], leg[i - 1, 2] + rise)
    return result


def _fit(district, route, trial, *, obstacles=None, pin_addresses=False):
    a, b = route.a, route.b
    walk = c.Walk(0, c.GROUP, np.vstack((a[::-1], trial, b)), None)
    scene = district.scene([walk])
    path = [*a[::-1]]
    nominal = np.vstack((a[0], trial, b[0]))
    for i, (u, v) in enumerate(zip(nominal, nominal[1:])):
        if math.dist(u[:2], v[:2]) < 0.005:
            return None
        piece = grade.fitted(scene, u, v)
        if piece is None:
            piece = _drape(scene, u, v)
            if piece is None:
                return None
        if i:
            path[-1][2] = max(path[-1][2], piece[0, 2])
        path.extend(piece[1:])
    points = np.array([*path[:-1], *b])
    grade.smooth_grade(points[len(a) - 1 : len(points) - len(b) + 1])
    if pin_addresses and len(a) == len(b) == 1 and (
        not np.array_equal(points[0], a[0]) or not np.array_equal(points[-1], b[0])
    ):
        points = _pin_ends(points, a[0], b[0])
    try:
        points = grade.seat(scene, np.round(points, 5), a, b)
    except ValueError:
        return None
    step = np.diff(points, axis=0)
    if (abs(step[:, 2]) > 0.74 * np.linalg.norm(step[:, :2], axis=1) + 0.001).any():
        return None
    final = c.Walk(0, c.GROUP, points, None)
    del scene
    live = district.scene([final])
    issues = measure(live, [final])["failures"]
    if issues and obstacles is not None:
        obstacles.extend(
            np.asarray([event["start"], event["end"]])[:, :2]
            for event in issues[:4] if event["kind"] == "blocked"
        )
    if issues or next(grade.floor_gaps(live, points), None):
        return None
    return points


def _aim(path, edges):
    """Approach both tactile plates and keep the player within the painted band."""
    a, b = np.asarray(edges)[:, :2]
    along = (b - a) / math.dist(a, b)
    across = along[::-1] * [-1.0, 1.0]
    points = np.asarray(path, float).copy()
    xy = points[:, :2]
    side = (xy - a) @ across
    depth = np.minimum((xy - a) @ along, (b - xy) @ along)
    # Ease over the last 1.5 m of pavement on either side. Outside the paint
    # corridor leave the surrounding route and both entrance toes alone.
    blend = np.clip(depth + 1.5, 0.0, 1.0) * np.clip(2.5 - abs(side), 0.0, 1.0)
    # Retain some approach angle to clear street furniture at the landing.
    xy -= (0.55 * blend * side)[:, None] * across
    return [tuple(row) for row in points]


def _paths(route, plan, road, marks, active, details):
    seen = set()
    for _, path, _, _ in route.alternatives(active, marks[0]):
        for lead in (2.4, 1.4, 0.95):
            trial = follow(plan, road, path, lead=lead)
            if details:
                trial = _aim(trial, details["edges"])
            key = tuple(map(tuple, trial))
            if key in seen:
                continue
            seen.add(key)
            line = s.LineString(np.vstack((route.a[0], trial, route.b[0]))[:, :2])
            if not line.is_simple or line.intersection(route.hard).length > 0.005:
                continue
            if any(line.distance(s.Point(p)) > c.CENTRE_TOLERANCE for p in marks):
                continue
            yield trial


def extend(world, plan, graph, gates, tree, district, decks, lanes, a, b):
    """Last fallback after no ordinary one-zebra route is found."""

    def options():
        tried = set()
        for cost, first, last, road, marks in _links(graph, a, b):
            token = tuple(marks)
            if token in tried:
                continue
            tried.add(token)
            if len(marks) > 1:
                for new, stops, details, band in _shortcuts(
                    world, plan, graph, decks, first, last, cost
                ):
                    yield first, last, new, stops, details, band
            yield first, last, road, marks, None, None

    for first, last, road, marks, details, band in options():
        if any(decks.blocked(s.Point(p[:2])) for p in marks):
            continue
        route = _approach(first, last, road, marks, gates, tree, district, decks)
        active = {m: _Lane(lane, band) for m, lane in lanes.items()} if details else lanes
        natural = active[0.0].available(route.near, s.Polygon()).buffer(0.0004)
        for trial in _paths(route, plan, road, marks, active, details):
            points = _fit(district, route, trial)
            if points is None:
                continue
            first_i, last_i = len(route.a) - 1, len(points) - len(route.b) + 1
            outside = s.LineString(points[first_i:last_i, :2]).difference(natural)
            depth = (
                0.0
                if outside.is_empty
                else float(
                    np.max(s.distance(natural, s.points(s.get_coordinates(outside.segmentize(0.2)))))
                )
            )
            extra = {"marking": details} if details else {"centres": marks} if len(marks) > 1 else {}
            return c._record(first, last, marks[0], points, outside.length, depth, **extra)
    return None


def _landings(district, entrance, traffic):
    """Bridge a raised bottom tread on a cambered street.

    Test both ways of tapering the landing. The narrowest edge still
    accommodates a player on the registered entry line. Check the deck
    against both service turns and future through traffic.
    """
    from .crossings_repairs import _Trial

    top, inside = entrance[:2]
    if inside[2] - top[2] < .10:
        return
    axis = top - inside
    axis[2] = 0.
    run = np.linalg.norm(axis)
    if run < .001:
        return
    axis /= run
    flank = np.array((-axis[1], axis[0], 0.))
    tip = top + axis * .5
    widths = ((.8, .8), (.48, .395))
    for left, right in ((0, 0), (1, 0), (0, 1)):
        high_l, low_l = widths[left]
        high_r, low_r = widths[right]
        quad = np.array((top - high_l*flank, tip - low_l*flank,
                         tip + low_r*flank, top + high_r*flank))
        footprint = s.Polygon(quad)
        if footprint.distance(traffic.reserve(footprint)) < .045:
            continue
        scene = district.scene([c.Walk(0, c.GROUP, quad, None)])
        falls = contact(scene, quad[1:3])
        if not (np.isfinite(falls).all() and -.31 < min(falls) and max(falls) < -.085
                and np.ptp(falls) < .16):
            continue
        quad[1:3, 2] += falls + .016
        yield _Trial(district, quad), dict(ramp=quad.tolist(), ring=quad[:, :2].tolist())


def folded(world, plan, graph, gates, tree, district, cache, decks, lanes, options):
    """Try the curb of a sharp uphill bend when the direct sidewalk failed."""
    from .crossings_turns import corners, shoulder_turn

    candidates = []
    for _, _, first, last, road in options:
        if not next(corners(plan, road), None):
            continue
        mark, = graph.zebra.intersection(road)
        if decks.blocked(s.Point(mark)):
            continue
        route = c._Route(first, last, road, gates, tree, district, cache, decks)
        area = lanes[0.].available(route.near, s.Polygon()).buffer(.0004)
        seen = set()
        paths = sorted(route.alternatives(lanes, mark), key=lambda row: row[0])
        for _, path, _, _ in paths:
            for trial in (follow(plan, road, path, fraction=.06, lead=3.2),
                          shoulder_turn(plan, road, path)):
                token = tuple(map(tuple, trial))
                if token in seen:
                    continue
                seen.add(token)
                line = s.LineString(np.vstack((route.a[0], trial, route.b[0]))[:, :2])
                if (not line.is_simple or line.intersection(route.hard).length > .005
                        or line.distance(s.Point(mark)) > c.CENTRE_TOLERANCE):
                    continue
                exposed = line.difference(area)
                depth = 0. if exposed.is_empty else float(np.max(s.distance(
                    area, s.points(s.get_coordinates(exposed.segmentize(.2))))))
                pts = _fit(district, route, trial)
                if pts is not None:
                    return c._record(first, last, mark, pts, exposed.length, depth)
                candidates.append((first, last, mark, route, trial, exposed.length, depth))
    if candidates:
        traffic = Traffic(world, survey.load("streets")["lanes"])
        for first, last, mark, route, trial, length, depth in candidates:
            for entrance in (route.b, route.a):
                for fitted, apron in _landings(district, entrance, traffic):
                    pts = _fit(fitted, route, trial)
                    if pts is not None:
                        return c._record(first, last, mark, pts, length, depth, apron=apron)
    return None
