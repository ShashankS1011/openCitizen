"""Preserve the three old station aisles, the public streets and every joint."""

from __future__ import annotations

import math

import numpy as np

from ...urban_blocks.east_foundry import INGRESS, ORIGIN
from ..station_links import tread
from ..walkways import _points
from .outer import CHANNEL, DELTA, EAST, KILN, LOFT, RIVER, UPTOWN
from .passages import _over


def _river(district, entry):
    # Stay on the skewed public apron. The first flight off its long
    # edge ends in a carriageway. The new steps meet the corner instead.
    upper = _over(
        district,
        (entry[:-2], (1489.85110, 1596.39501, 36.09), (1486.88143, 1588.28, 36.09)),
    )
    steps = [DELTA.world(*p) for p in DELTA.stair.down()]
    # Keep the retained municipal bench on the inside of the hill walk.
    lower = _over(
        district,
        (
            steps[-1],
            (1491.5, 1588.28, 35.044),
            (1497.4, 1589.79, 34.6),
            (1515.4, 1589.79, 33.32),
            (1525.0, 1589.79, 32.56),
            (1535.0, 1589.79, 31.84),
            (1543.0, 1589.79, 31.3),
            (1548.0, 1589.79, 31.02),
            RIVER.join,
        ),
    )
    return np.vstack((upper, steps, lower[1:]))


def _uptown(district, entry):
    # Leave the old stair on the west side of its cheek. Both flights of
    # the bridge are outside the traffic reserve, including the end piers.
    approach = _over(
        district,
        (entry, (243.64, 1128.383, 19.55), (242.83, 1129.48, 19.55), (242.83, 1131.15, 19.725)),
    )
    return np.vstack((approach, LOFT.crossing(), UPTOWN.join))


def foundry(walks):
    """Find the actual retained furnace street between the two stairheads.

    The plaza has several layers. Projecting between the two entrances
    would lead through the rolling mill. Reuse every original survey knot.
    """
    a, b = [np.array([*ORIGIN.xy(*INGRESS[i]), 17.64]).round(5) for i in (-1, 0)]
    paths = []
    for row in walks:
        if row[:2] != [113, 10]:
            continue
        pts = np.asarray(_points(row))
        if np.array_equal(pts[0], b):
            pts = pts[::-1]
        if len(pts) > 2 and np.array_equal(pts[0], a) and np.array_equal(pts[-1], b):
            paths.append(pts)
    if len(paths) != 1:
        raise ValueError("Missing or ambiguous East Foundry pavement")
    return paths[0]


def _east(district, entry, walks):
    street = foundry(walks)
    canal = CHANNEL.crossing()
    quay = KILN.crossing()
    # The old ascending stair's last step is the bank itself. At the
    # upper lip sample its real pavement instead of a tread offset.
    entry[-1, 2] = CHANNEL.origin[2] + 0.083
    walk = _over(district, (entry, CHANNEL.world(0.996, 14.47, 0.086), canal[0]))
    arrive = _over(district, (canal[-1], CHANNEL.world(17.65, -14.644, 1.65), street[0]))
    depart = _over(district, (street[-1], KILN.world(-30.591, 14.367, 1.65), quay[0]))
    gate = _over(district, (quay[-1], KILN.world(-48.26, -12.648, -0.83), EAST.join))
    return np.vstack((walk[:-1], canal, arrive[1:-1], street, depart[1:-1], quay, gate[1:]))


def itinerary(district, route, station, walks):
    entrance = tread(station)
    if route is RIVER:
        path = _river(district, entrance)
    elif route is UPTOWN:
        path = _uptown(district, entrance)
    elif route is EAST:
        path = _east(district, entrance, walks)
    else:
        raise ValueError("Unsurveyed station link")
    path = path.round(5)
    if (
        not np.array_equal(path[0], station[0])
        or min(math.dist(p, station[-3]) for p in path) > 0.06
        or not np.array_equal(path[-1], route.join)
    ):
        raise ValueError(("Incomplete retained transfer", route.station))
    return path
