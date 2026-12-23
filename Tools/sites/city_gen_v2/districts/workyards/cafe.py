"""A serving counter and two real seating groups under the same sail."""

from __future__ import annotations

from dataclasses import dataclass

import shapely as s

from ...quarters.wards import unit
from ...urban_blocks.plans import Axis, union
from .. import awning, squares, streetscape
from ..promenade import Lane


@dataclass(frozen=True)
class Cafe:
    axis: Axis
    canopy: object
    base: object
    stand: squares.Stand
    tables: tuple
    key = "ub49_awning_arbour"

    @property
    def builder(self):
        return awning.BUILDERS["arbour"]


def table(road, a, mood, floor, claimed):
    """Connect the correct side of each table to a point on its own aisle."""
    w, d, _ = streetscape.SIZES["coffee"]
    feet = a.box(-w * 0.5, 0.0, w * 0.5, d)
    turn = a.box(-w * 0.5, -1.40, w * 0.5, 0.03)
    mouth = a.xy(0.0, -0.83)
    meeting = road.line.interpolate(road.line.project(s.Point(mouth))).coords[0]
    branch = Lane("tea", road.source, (mouth, meeting), 1.14, "visit")
    space = union([feet, turn, branch.pavement])
    if branch.line.length < 0.62 or branch.line.length > 4.2:
        return
    if not floor.covers(space) or any(p.dwithin(space, 0.13) for p in claimed):
        return
    return streetscape.Detail("coffee", a, feet, space, branch, mood)


def occupy(bay, axis, canopy, floor, mood, occupied):
    base = union(axis.box(x - 0.46, y - 0.46, x + 0.46, y + 0.46) for x, y in awning.COLUMNS)
    key = "ub49_square_kettle"
    stand = squares.SIZES[key].place(key, axis.subframe(0.0, 0.63))
    claimed = [*occupied, base, stand.queue, stand.base]
    tables = []
    for side in (-1, 1):
        pose = axis.subframe(
            side * 3.20,
            -1.0 + 0.37 * (unit(bay.seed, side, "lag") - 0.5),
            (unit(bay.seed, side, "angle") - 0.5) * 8.0,
        )
        fit = table(bay.road, pose, mood, floor, claimed)
        if not fit:
            return
        tables.append(fit)
        claimed.append(fit.space)
    return Cafe(axis, canopy, base, stand, tuple(tables))


def settle(yard, bays, clear, air, occupied):
    w, d, _ = awning.SIZES["arbour"]
    for bay in bays:
        if bay.road.line.length < 8.0:
            continue
        for start in (1.24, 2.12):
            a = bay.axis.subframe(0.0, d * 0.5 + start)
            roof = a.box(-w * 0.5, -d * 0.5, w * 0.5, d * 0.5)
            if not air[8.8].covers(roof) or not yard.bank.base.covers(roof):
                continue
            # A modest cantilever over the edge of the promenade is fine.
            # Keep all four feet, the chairs and the service queue clear.
            body = a.box(-5.55, -2.65, 5.55, 2.65)
            if not clear.covers(body) or any(p.dwithin(roof, 0.43) for p in occupied):
                continue
            cafe = occupy(bay, a, roof, yard.bank.base, yard.mood, occupied)
            if cafe:
                occupied.append(cafe.canopy)
                occupied.extend(p.space for p in cafe.tables)
                yard.cafes.append(cafe)
                yard.details.extend(cafe.tables)
                yard.stands.append(cafe.stand)
                return
