"""Route on the stable outer edge of an acute sidewalk miter in site metres."""

from __future__ import annotations
import math

import shapely as s

from ..street_surface import lerp
from .crossings_bends import _folds, _pin
from .crossings_graph import Graph, _lane


def _lead(start, end, reach):
    span = math.dist(start[:2], end[:2])
    # The path splice reserves 20 cm outside each pin. Leave that approach intact.
    distance = min(reach, 0.88 * span, max(0., span - 0.26))
    return lerp(start, end, distance / max(0.001, span))


def corners(plan, road, *, fraction=0.04, lead=2.4):
    """Return pin packs in travel order for crossing and non-crossing turns.

    The inside edge of a short half-road can double back on itself, while
    the kerb has continuous grade. Do not replace the rest of an adjoining
    long street. In particular, do not skip its first dropped kerb.
    """
    by_node = {}
    for arm, stations in plan.strips:
        if stations:
            continue
        points = tuple(Graph.node(_lane(arm, t, 0.255)) for t in (0.0, 1.0))
        if not all(p in road for p in points):
            continue
        ring = s.Polygon([p[:2] for p in (*arm.start, *arm.end[::-1])])
        if ring.is_valid and (math.dist(*points) > 4.5 or abs(points[0][2] - points[1][2]) < 0.25):
            continue
        for t, node in enumerate(points):
            by_node[node, points[1 - t]] = arm, t
    for j in range(1, len(road) - 2):
        p, q = road[j : j + 2]
        item = by_node.get((p, q))
        if item is None:
            continue
        arm, t = item
        reverse = p[2] > q[2]
        way = road[::-1] if reverse else road
        i = len(way) - j - 2 if reverse else j
        if reverse:
            t = 1 - t
        low, high = way[i : i + 2]
        first = _lead(low, way[i - 1], lead)
        pins = [first, _lane(arm, t, fraction), _lane(arm, 1 - t, fraction)]
        follow = way[i + 2]
        if i + 3 < len(way) and math.dist(high[:2], follow[:2]) < 3.5:
            pins.append(follow)
            last = _lead(follow, way[i + 3], lead)
        else:
            last = _lead(high, follow, lead)
        pins.append(last)
        yield (pins[::-1], last, first) if reverse else (pins, first, last)


def follow(plan, road, path, *, fraction=0.04, lead=2.4):
    """Apply all the paired miter corrections along a proposed route."""
    guide = s.LineString(road)
    standard = list(_folds(plan, road))[int(fraction < 0.03) :: 2]
    for turn in standard:
        path = _pin(guide, path, turn) or path
    for turn in corners(plan, road, fraction=fraction, lead=lead):
        pins = turn[0]
        if any(p in old[0] for p in pins[1:-1] for old in standard):
            continue
        path = _pin(guide, path, turn) or path
    return path


def _pavement_anchors(plan, road, fraction):
    """Index emitted kerbs, including the surveyed lowered points, in XYZ."""
    requested = set(road)
    pins = {}
    segments = {}
    for arm, stops in plan.strips:
        ends = []
        for t in (0., 1., *stops):
            drop = .135 if t in stops else 0.
            node = Graph.node(_lane(arm, t, .255, drop))
            if node in requested:
                pins.setdefault(node, _lane(arm, t, fraction, drop))
            if t in (0., 1.):
                ends.append(node)
        if not stops and all(p in requested for p in ends):
            ring = s.Polygon([p[:2] for p in (*arm.start, *arm.end[::-1])])
            if not ring.is_valid or (math.dist(*ends) <= 4.5 and abs(ends[0][2]-ends[1][2]) >= .25):
                segments[tuple(ends)] = arm
                segments[tuple(reversed(ends))] = arm
    return pins, segments


def shoulder_turn(plan, road, path, fraction=-.055):
    """Carry the uphill approach along the kerb through its last dropped ramp.

    Where the inner miter doubles back across the footway the face beside
    the gutter remains continuous. The kerb stage checks the measured
    excursion against the road reserve and constructs the shoulder.
    """
    pins, bends = _pavement_anchors(plan, road, fraction)
    line = s.LineString(road)
    for j in range(1, len(road)-2):
        p, q = road[j:j+2]
        if (p, q) not in bends:
            continue
        i, k = (j-2, j+2) if p[2] < q[2] else (j-1, j+3)
        if i < 0 or k >= len(road):
            continue
        station = road[i:k+1]
        if not all(pt in pins for pt in station):
            continue
        path = _pin(line, path, ([pins[pt] for pt in station], station[0], station[-1])) or path
    return path
