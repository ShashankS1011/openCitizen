"""Find a usable crossing bay between entrances on consecutive road pieces."""

from __future__ import annotations

from collections import defaultdict
from copy import copy

import shapely as s

from ..quarters import survey
from ..street_surface import lerp
from .crossings_traffic import Traffic


def _edge(points):
    # Match Graph.node precision, including height. Both kerb and back edge
    # have to continue through the joint, not just the street centreline.
    return tuple(round(v, 5) for p in points for v in p)


def _between(plan, strips, eligible, a, b):
    starts = defaultdict(list)
    ends = defaultdict(list)
    for i, gates in plan.by_strip.items():
        for key, _ in gates:
            if key[0] not in (a, b):
                continue
            arm, _ = plan.strips[i]
            if frozenset((arm.a, arm.b)) not in eligible:
                continue
            starts[key[0], _edge(arm.start)].append(key)
            ends[key[0], _edge(arm.end)].append(key)

    for i, (arm, marks) in enumerate(plan.strips):
        j = strips.get((arm.b, arm.a))
        if marks or j is None or frozenset((arm.a, arm.b)) not in eligible:
            continue
        other, reverse_marks = plan.strips[j]
        if reverse_marks:
            continue
        # One approach at either end, facing opposite shoulders of this bay.
        for nearby, left, right in ((starts, arm.end, other.end), (ends, arm.start, other.start)):
            for first in sorted(nearby.get((a, _edge(left)), ())):
                for last in sorted(nearby.get((b, _edge(right)), ())):
                    yield i, j, first, last


def intervening(world, plan, decks, strips, eligible, a, b, tactile):
    """Mark a clear cross section. Leave the original gate anchors in place."""
    traffic = None
    for i, j, first, last in _between(plan, strips, eligible, a, b):
        arm, other = plan.strips[i][0], plan.strips[j][0]
        for fraction in (.5, .35, .65):
            centre = tuple(round(v, 5) for v in lerp(arm.a, arm.b, fraction))
            trial = copy(plan)
            trial.strips = plan.strips.copy()
            edges, plates = [], []
            for index, side in ((i, arm), (j, other)):
                lo = side.chainage(side.start[0])
                hi = side.chainage(side.end[0])
                t = (side.chainage(centre) - lo) / (hi - lo)
                plate = tactile(side, t)
                if not plate or min(t, 1. - t) * (hi - lo) < 4.:
                    break
                edges.append(side.curb(t))
                plates.append(plate)
                trial.strips[index] = side, [t]
            if len(plates) != 2:
                continue
            line = s.LineString([edge[:2] for edge in edges])
            if decks.blocked(line.buffer(1.35, cap_style="square").buffer(.44)):
                continue
            # Only the tactile plates have collision. Reject a tight turn
            # before choosing this marker, as the kerb exporter will do.
            if traffic is None:
                traffic = Traffic(world, survey.load("streets")["lanes"])
            surface = s.union_all(s.polygons(plates))
            if traffic.reserve(surface).intersects(surface):
                continue
            graph = trial.network(.255)
            # Keep pedestrians inside the two tactile pads while retaining the
            # full painted width and excavation clearance on the carriageway.
            corridor = line.buffer(.58, cap_style="square")
            for _, _, road in graph.routes(first, [last], limit=100.):
                if centre in road:
                    yield first, last, road, centre, corridor, dict(edges=edges, plates=plates)
                    break
