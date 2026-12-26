"""Cut the real pressure volume and reface the two sides of each opening.

Local +Y at each mouth goes into the block. Inside the passage +X runs
between two knees. Only the service fabric can be cut. Other walls keep
their original indices because those are inputs to the return detailing.
"""
from __future__ import annotations

from copy import copy
from dataclasses import dataclass
from math import atan2, degrees, dist

import shapely as s

from ...urban_blocks.plans import Axis, clean, union
from ..return_shutters import HALF
from .stations import BEARINGS

KNEE = 2.47
COLLAR = 1.67
THROAT = 1.355


@dataclass(frozen=True)
class Street:
    ends: tuple[Axis, Axis]
    centre: Axis
    span: float
    radius: float
    volume: s.Polygon
    recess: tuple[float, int] | None
    phase: int


def _opening(town, record):
    x, y, angle, *_ = record
    basis = town.basis
    aim = basis.local_geometry(s.Point(x, y))
    matches = []
    for k, (wall, span) in enumerate(town.exposed[0]):
        if abs((wall.angle + basis.angle - angle + 180.) % 360. - 180.) > .001:
            continue
        site = wall.local_geometry(aim)
        if abs(site.y) < .002 and abs(site.x) + COLLAR <= span / 2. + .0001:
            matches.append((k, wall, span, site.x))
    if len(matches) != 1:
        raise ValueError(f"Expected an unleased passage front on {town.bid} at {(x, y)}")
    k, wall, span, station = matches[0]
    remainder = span / 2. - COLLAR
    shift = min(remainder, max(-remainder, station))
    mouth = wall.subframe(shift, 0.)
    shoulder = mouth.box(-COLLAR, -.61, COLLAR, .07)
    for device in town.attachments:
        if device.level == 0 and device.role == "machine":
            if shoulder.distance(s.Point(device.axis.x, device.axis.y)) < HALF + .01:
                raise ValueError(f"Opening would unmount an appliance on {town.bid}")
    returns = []
    for a, b in ((-span / 2., shift - COLLAR), (shift + COLLAR, span / 2.)):
        if b - a > .002:
            returns.append((wall.subframe((a + b) / 2., 0.), b - a))
    return k, mouth, returns


def _profile(source, centre, span, phase):
    """Widen the tunnel only in continuously supported material."""
    last = span / 2. - .24
    pivot = min(2., .26 * span)
    for radius in (2.17, 1.879, 1.59):
        run = last - pivot
        if run < 1.15:
            break
        side = [(-last, 1.31), (-run, radius), (run, radius), (last, 1.31)]
        flare = s.Polygon(side + [(x, -y) for x, y in reversed(side)])
        if not source.covers(centre.global_geometry(flare.buffer(.28))):
            continue
        if run > 7.8:
            # Chamfer both ends of an actual pocket on the usable side.
            for offset in (-span * .119, span * .119, 0.):
                for hand in ((1, -1) if phase % 2 else (-1, 1)):
                    points = [(-3.87, -.23), (-2.30, 1.34), (2.30, 1.34), (3.87, -.23)]
                    pocket = s.Polygon([(offset + x, hand * (radius + y)) for x, y in points])
                    if source.covers(centre.global_geometry(pocket.buffer(.28))):
                        return radius, centre.global_geometry(flare.union(pocket)), (offset, hand)
        return radius, centre.global_geometry(flare), None
    return THROAT, s.Polygon(), None


def open_shell(town):
    records = BEARINGS.get(town.bid)
    if records is None:
        return town, None
    runs = [_opening(town, row) for row in records]
    (_, a, _), (_, b, _) = runs
    if runs[0][0] == runs[1][0]:
        raise ValueError("A passage must serve two different fronts")
    start, finish = (axis.xy(0., KNEE) for axis in (a, b))
    (x, y), (u, v) = start, finish
    length = dist(start, finish)
    if length < 1.4:
        raise ValueError("Insufficient clearance for the inside turn")
    spine = town.footings[0]
    centre = Axis((x + u) / 2., (y + v) / 2., degrees(atan2(v - y, u - x)))
    phase = round(length * 111.) + town.bid
    radius, flare, recess = _profile(spine, centre, length, phase)
    line = s.LineString((start, finish))
    cut = union([flare, line.buffer(THROAT, quad_segs=4),
                 *(k.box(-THROAT, -.24, THROAT, KNEE + .04) for k in (a, b))])
    sills = union(k.box(-THROAT - .004, -.25, THROAT + .004, .004) for k in (a, b))
    # Keep a supporting web on both sides of the entire public walk.
    outside = cut.difference(sills)
    if (cut.geom_type != "Polygon" or cut.interiors or
            not spine.covers(outside) or not spine.covers(line.buffer(1.495))):
        raise ValueError(f"Passage intersects a lease or a void on {town.bid}")
    front = copy(town)
    front.footings = town.footings.copy()
    front.footings[0] = clean(spine.difference(cut))
    front.exposed = dict(town.exposed)
    walls = front.exposed[0] = list(town.exposed[0])
    for index, mouth, pieces in runs:
        walls[index] = (mouth, 0.)
        walls.extend(pieces)
    return front, Street((a, b), centre, length, radius, cut, recess, phase)
