"""Protect live pedestrian, passenger, freight and traffic clearances."""

from __future__ import annotations

from itertools import groupby

import numpy as np
import shapely as s

from ...quarters import survey
from ...quarters.renewal_space import Corridors
from ..bridges.bridge_clearance import protected
from ..crossings_traffic import Traffic
from .network import BURIAL, HEIGHT


def _bands(stock, layout):
    # Includes full door approaches, rail, transfers, landing pads, both
    # retained and refitted paths, and all registered legacy interactions.
    yield from protected(stock.assets.city(), stock.active, layout)
    # Pedestrian.graph can insert a branch between two existing walk
    # points. Protect the resolved movement segments too.
    graph = layout["walkways"]
    knots = []
    for route, *steps in graph.get("points", ()):
        walk = layout["walks"][route]
        knots.extend(walk[2 + 3 * i : 5 + 3 * i] for i in steps)
    edges = graph.get("edges", ())
    for a, b in zip(edges[::2], edges[1::2], strict=True):
        yield "movement", [knots[a], knots[b]], 0.57, 0.20, 2.25, 0.57
    for place in layout.get("activity", {}).get("places", ()):
        for slot in place["slots"]:
            yield "activity", [slot["approach"], slot["point"]], 0.65, 0.25, 2.25, 0.9


def available(world, stock, layout, bays, reserved):
    """Exclude existing use before resolving the expensive mesh contacts."""
    if not bays:
        return []
    lanes = survey.load("streets")["lanes"]
    stops = [s.Point(line["samples"][line["stop"]][:2]).buffer(7.25) for line in lanes if line["stop"] >= 0]
    avoid = s.STRtree([*reserved, *stops])
    sweep = Corridors(_bands(stock, layout))
    heights = np.array([b.center[2] for b in bays])
    traffic = Traffic(world, lanes)

    def blocked(space):
        marked = np.zeros(len(bays), dtype=bool)
        marked[avoid.query(space, predicate="dwithin", distance=0.35)[0]] = True
        # Include both sides of a pitched base before measuring its feet.
        hits = sweep.cuts(space, heights - BURIAL - 0.17, heights + HEIGHT + 0.17, True)[0]
        marked[hits] = True
        return marked

    footprints = np.asarray([b.space(0.09) for b in bays])
    seats = np.asarray([b.space(0.09, 0.66) for b in bays])
    occupied = blocked(footprints)
    seated = blocked(seats)
    accepted = []
    for _, group in groupby(range(len(bays)), key=lambda i: (bays[i].panel.road, bays[i].panel.half)):
        ids = [i for i in group if not occupied[i]]
        if not ids:
            continue
        # This checks real service trips, curved turns and the theoretical
        # two-way vehicle body on a street without an installed service.
        traffic_space = traffic.reserve(bays[ids[0]].panel.outline)
        for i in ids:
            b = bays[i]
            if traffic_space.distance(footprints[i]) <= 0.2:
                continue
            b.seat = not seated[i] and b.walk >= 2.45 and traffic_space.distance(seats[i]) > 0.2
            accepted.append(b)
    return accepted
