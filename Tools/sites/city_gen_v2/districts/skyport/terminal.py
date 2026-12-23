"""Modular waiting bays around the surveyed, level departures aisle."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial

import numpy as np
import shapely as s

from ...quarters.plan import Axis
from ...quarters import survey
from ...quarters.publish import read
from ..crossings_traffic import Traffic
from ...urban_blocks import kit
from .access import BLOCK, CROSS_AISLE, TAIL, access
from . import canopy, counters, gates, instrument, seating, thresholds

PREFIX = "ub49_apron_hall_"
BUILDERS = dict(
    bay=canopy.bay,
    reach=gates.reach,
    porch=gates.porch,
    seats=seating.seats,
    quiet=partial(seating.seats, quiet=True),
    carousel=seating.carousel,
    cases=seating.cases,
    tea=counters.tea,
    ticket=counters.ticket,
    freight=seating.freight,
    orbits=instrument.build,
    **{f"lamps{i}": partial(gates.lamps, count=i) for i in (1, 2, 3)},
)
VENUES = frozenset(("tea", "ticket", "carousel", "seats", "quiet"))


@dataclass(frozen=True)
class Item:
    role: str
    x: float
    y: float
    yaw: float = 0.0
    z: float = canopy.PLATFORM

    @property
    def key(self):
        return PREFIX + self.role

    @property
    def axis(self):
        return Axis(self.x, self.y, self.yaw)

    def stamp(self, frame):
        return [self.key, [*frame.world(self.x, self.y, self.z), frame.axis.angle + self.yaw]]


def layout(frame):
    """Subdivide each measured interval into four 14 m structural bays.

    At the three gates the hall is open through its full depth. The other
    bays face one another across the central lane. Three seats fit to a
    single beam. Loose luggage stays at its end, off the passenger walk.
    """
    pitch = 2.0 * canopy.HALF
    for a, b in zip(frame.exits, frame.exits[1:]):
        if abs(b.x - a.x - 4.0 * pitch) > 0.002:
            raise ValueError("Unsupported skyport gate spacing")
    centre = frame.exits[len(frame.exits) // 2].x
    for j in range(-5, 5):
        yield Item("bay", centre + (j + 0.5) * pitch, CROSS_AISLE, z=0.0)
    for i, e in enumerate(frame.exits, 1):
        yield Item("reach", e.x, CROSS_AISLE, -90.0, 0.0)
        yield Item("porch", e.x, CROSS_AISLE, 90.0, 0.0)
        yield Item(f"lamps{i}", e.x, CROSS_AISLE, -90.0, 0.0)
    yield Item("orbits", centre, CROSS_AISLE, z=0.0)
    # Service desks are staggered with respect to the existing fuel
    # stations and flight information pylons, which remain accessible.
    # Desk faces, queuing spaces and seats fit the 8 cm platform.
    # Nothing stands on the step at Y=28.
    for i, gate in enumerate(frame.exits[:-1]):
        for j in range(3):
            x = gate.x + (j + 1) * pitch
            role = (("ticket", "carousel", "tea"), ("ticket", "quiet", "tea"))[i][j]
            sign = (-1.0, 1.0)[(j + i) % 2]
            yield Item(role, x + 0.57 * sign, 20.186, 180.0)
            yield Item("quiet" if (j == 1 or j == i * 2) else "seats", x - 1.173 * sign, 27.039)
            if j != i:
                yield Item("cases" if j == 1 else "freight", x + 2.089 * sign, 26.98, 6.1 * sign)
            if j == 1:
                yield Item("seats", x - 3.967 * sign, 20.318, 180.0)
    for gate, side in ((frame.exits[0], -1.0), (frame.exits[-1], 1.0)):
        # The end pockets extend the public walk by one covered landing.
        yield Item("carousel" if side > 0 else "seats", gate.x + (TAIL - 1.38) * side, 20.188, 180.0)
        yield Item("quiet", gate.x + (TAIL - 1.9) * side, 27.039)
        yield Item("cases" if side > 0 else "freight", gate.x + 4.396 * side, 27.027, -3.2 * side)


def _guards(frame):
    # The original apron includes fuel elbows, hose loops and the backs of
    # two departures screens. Keep clearance around them even though they
    # have no dedicated walk rows on the old placement tape.
    stock = [s.box(x - 2.72, 15.29, x + 2.72, 16.72) for x in (-31.68, 31.68)]
    fuel = [s.box(e.x - 8.22, 16.28, e.x - 3.43, 18.61) for e in frame.exits]
    return s.union_all(stock).buffer(0.44), s.union_all(fuel).buffer(0.44)


def _check(frame, pieces, models):
    """Test real low geometry and overheads separately.

    Fixed furniture must leave the full 4.5 m passenger strips. Roofs
    may shelter them but neither roofs nor trims may enter a pad envelope.
    """
    zone = s.box(-77.0, 5.5, 77.0, 36.45)
    site = frame.axis.global_geometry(zone)
    traffic = Traffic(read(survey.GEOMETRY), survey.load("streets")["lanes"])
    if traffic.reserve(site).intersects(site):
        raise ValueError("Skyport reaches a vehicle sweep")
    screens, fuel = _guards(frame)
    reserved = s.union_all([frame.passengers, frame.streets, fuel])
    s.prepare(reserved)
    for row in pieces:
        lo, hi, body = models[row.role]
        xy = row.axis.global_geometry(s.box(*lo[:2], *hi[:2]))
        if not zone.covers(xy) or xy.intersects(frame.pads) or xy.intersects(screens):
            raise ValueError(("Skyport reservation", row))
        if not len(body):
            continue
        # Broad-phase face bounds avoid any reliance on collider metadata
        # for visual loops, cables or the overhang of a passenger desk.
        c, t = row.axis.rotation
        coords = body[:, :, :2] @ np.array([[c, t], [-t, c]]) + [row.x, row.y]
        a, b = coords.min(1), coords.max(1)
        bounds = s.box(a[:, 0], a[:, 1], b[:, 0], b[:, 1])
        if s.intersects(reserved, bounds).any():
            raise ValueError(("Intrusion into passenger or service space", row))


def stage(work, jobs):
    frame = access(jobs)
    if frame is None:
        return dict(jobs=jobs, placements=[], parts=[])
    if any(k.startswith(PREFIX) for j in jobs for k, _ in j["placements"]):
        raise ValueError("Skyport hall already present")
    staged = thresholds.stage(work, jobs)
    pieces = list(layout(frame))
    parts = []
    models = {}
    for role in sorted({q.role for q in pieces}):
        m = kit.studio()
        BUILDERS[role](m)
        tri = np.concatenate(list(m.mesh.triangles().values()))
        z = next(row.z for row in pieces if row.role == role)
        body = tri[(tri[:, :, 2].max(1) + z > 0.124) & (tri[:, :, 2].min(1) + z < 2.31)]
        models[role] = (tri.min((0, 1)), tri.max((0, 1)), body)
        parts.append(kit.export(m, PREFIX + role, work / "meridian_works"))
    _check(frame, pieces, models)
    stamps = [p.stamp(frame) for p in pieces]
    (owner,) = (j for j in staged["jobs"] if j["bid"] == BLOCK)
    owner["placements"].extend(stamps)
    staged["placements"].extend(stamps)
    staged["parts"].extend(parts)
    return staged
