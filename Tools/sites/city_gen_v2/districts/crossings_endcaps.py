"""A crossing can exist on the plan but have no usable landing on one side.

Retain the painted crossing where possible by taking a connected sequence
of existing crossings. Otherwise use the nearest clear, unmarked bay on
the same two reachable footways. No relabelling an unmarked road as pavement.
"""

from __future__ import annotations

from itertools import islice, pairwise

import numpy as np
import shapely as s

from ..quarters import survey
from . import crossings as c, crossings_grade as grade, crossings_missing as missing
from .crossings_traffic import Traffic


def _alternatives(world, plan, graph, decks, options, a, b):
    for cost, first, last, road, marks in missing._links(graph, a, b):
        if cost <= 250.0 and len(marks) > 1:
            yield first, last, road, marks, None, None

    # _shortcuts requires accessible opposite footways on one street,
    # explicit tactile plates outside traffic and an unmarked, uncut strip.
    # Rank by the walk along the actual footways, not by bay centre.
    for cost, _, first, last, _ in options:
        trials = missing._shortcuts(world, plan, graph, decks, first, last, min(250.0, cost + 90.0))

        def length(record):
            return s.LineString(record[0]).length

        for road, marks, details, band in sorted(islice(trials, 8), key=length):
            yield first, last, road, marks, details, band


def _clear(line, marks, natural, traffic):
    if not marks or not line.is_simple:
        return
    stations = [s.Point(m[:2]) for m in marks]
    if any(line.distance(p) > c.CENTRE_TOLERANCE for p in stations):
        return
    if any(b <= a for a, b in pairwise(map(line.project, stations))):
        return
    exposed = line.difference(natural.buffer(0.0004))
    if exposed.is_empty:
        return 0.0, 0.0
    # A short return can take a curb extension. Keep the whole off-pavement
    # run outside the swept envelope, with room for the raised walk.
    if exposed.distance(traffic.reserve(exposed)) < 0.66:
        return
    depth = float(np.max(s.distance(natural, s.points(s.get_coordinates(exposed.segmentize(0.22))))))
    return exposed.length, depth


def repair(world, plan, graph, gates, tree, district, decks, lanes, options, a, b):
    traffic = Traffic(world, survey.load("streets")["lanes"])
    for first, last, road, marks, paint, band in _alternatives(world, plan, graph, decks, options, a, b):
        if any(decks.blocked(s.Point(p[:2])) for p in marks):
            continue
        route = missing._approach(first, last, road, marks, gates, tree, district, decks)
        active = lanes
        if paint:
            if route.hard.intersects(band):
                continue
            active = {m: missing._Lane(lane, band) for m, lane in lanes.items()}
        natural = active[0.0].available(route.near, s.Polygon())
        for trial in missing._paths(route, plan, road, marks, active, paint):
            path = missing._fit(district, route, trial)
            if path is None:
                continue
            line = s.LineString(path[len(route.a) - 1 : len(path) - len(route.b) + 1, :2])
            margin = _clear(line, marks, natural, traffic)
            if margin is None:
                continue
            reverse = c.Walk(0, c.GROUP, path[::-1], None)
            scene = district.scene([reverse])
            if c.measure(scene, [reverse])["failures"] or next(
                grade.floor_gaps(scene, reverse.points), None
            ):
                continue
            extra = dict(marking=paint) if paint else dict(centres=marks)
            return c._record(first, last, marks[0], path, *margin, **extra)
    return None
