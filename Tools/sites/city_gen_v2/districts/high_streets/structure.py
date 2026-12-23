"""An elevated crossing and two usable studios above a covered lane.

The high ends arrive at opposite ends of an outdoor street. Each arrival
receives its own raised landing set away from the tenancies. The passage beneath
the street stays open. All local heights are relative to the existing deck.
"""

from __future__ import annotations
from dataclasses import dataclass
from functools import cache, cached_property
import numpy as np
import shapely as s

from ...urban_blocks import deck, kit, plans, sections
from ...tenants50.catalogue import pieces as shops
from ...urban_blocks.plans import PITCH, RUN, Axis

SIDE = 4.65
LANE = 2.96
OUTER = 6.38
STEP = RUN * 0.5
ZERO = Axis(0.0, 0.0, 0.0)


@cache
def units():
    return {**sections.catalogue(), **{q["id"]: q for q in shops()}}


@dataclass(frozen=True)
class Span:
    west: int
    east: int
    twin: bool = True

    @property
    def name(self):
        return f"ub49_highwalk_{self.west}_{self.east}" + ("" if self.twin else "_end")

    @property
    def edges(self):
        return (-2.48 - max(6, self.west) if self.twin else -max(6, self.west) - 0.64), 2.48 + max(
            6, self.east
        )

    @cached_property
    def footprint(self):
        x, y = self.edges
        return s.box(x, -OUTER, y, OUTER if self.twin else LANE)

    @cached_property
    def stairs(self):
        return (Axis(-STEP, -SIDE, 0.0), Axis(STEP, SIDE, 180.0))[: 1 + int(self.twin)]

    @cached_property
    def rooms(self):
        return tuple(
            Axis(sign * (0.08 + w * 0.5), 0.48 if w == 4 else -1.0, 180.0)
            for sign, w in [(-1, self.west), (1, self.east)]
        )

    @property
    def height(self):
        return {4: 4.32, 6: 9.35, 8: 11.6}[max(self.west, self.east)]

    @cached_property
    def units(self):
        return s.box(-self.west - 0.16, -2.68, self.east + 0.16, 0.74)

    @cached_property
    def pillars(self):
        # Grounded steel in four transverse frames. The stair courts
        # bear on their own two outer columns, clear of both approaches.
        x, y = self.edges
        return (
            tuple((u, v) for u in (x + 0.72, -1.83, 1.83, y - 0.72) for v in (-2.28, 2.28))
            + ((y - 0.72, 0.62 - OUTER), (x + 0.72, OUTER - 0.62))[: 1 + int(self.twin)]
        )

    @cached_property
    def lower(self):
        return s.union_all(
            [
                *(a.box(-0.12, -1.63, RUN + 0.12, 1.63) for a in self.stairs),
                *(s.box(x - 0.415, y - 0.415, x + 0.415, y + 0.415) for x, y in self.pillars),
            ]
        )

    @cached_property
    def upper(self):
        x, y = self.edges
        return plans.union(
            [s.box(x, -LANE, y, LANE), s.box(STEP, -OUTER, y, -LANE)]
            + ([s.box(x, LANE, -STEP, OUTER)] if self.twin else [])
        )

    @cached_property
    def outside(self):
        return tuple((a.xy(-1.11, 0.0), a.xy(RUN + 1.11, 0.0)) for a in self.stairs)

    def day(self, keys):
        t = plans.Project(-1, ZERO, 0.0, self.name, "gallery")
        t.extend(0, self.footprint)
        t.extend(1, self.upper)
        for a in self.stairs:
            t.stair(a.x, a.y, a.angle)
        for i, (key, pose, w) in enumerate(zip(keys, self.rooms, (self.west, self.east), strict=True)):
            book = units()[key]
            depth = 3.0 if w == 4 else 3.2
            if book["width_m"] != w or book["depth_m"] != depth or len(book["exits"]) != 1:
                raise ValueError(("Invalid raised tenancy", key))
            name = "high" + str(i)
            if w == 4:
                item = plans.Let(key, pose, 1, "booth", name)
                t.occupy(item, pose.box(-w * 0.5, -0.18, w * 0.5, depth), book["height_m"])
                x = book["exits"][0]["point"][0]
                t.ports.append((1, pose.xy(x, -1.18), key, name))
            else:
                sections.crown(t, name, key, pose, 1, role="suite")
        if issues := t.validate():
            raise ValueError(("Unsupported raised frontage", issues))
        return t


def _column(m):
    m.solid(0.0, 0.0, 0.17, 0.803, 0.803, 0.34, cut=0.097)
    m.solid(0.0, 0.0, 2.22, 0.51, 0.51, 3.90, cut=0.055)
    m.taper(
        0.0,
        0.0,
        0.0,
        0.782,
        0.782,
        0.102,
        ((0.0, 0.0), (0.13, 0.0), (0.2, 0.039), (0.32, 0.039), (0.41, 0.146)),
        m.graphite,
    )
    m.box(0.0, 0.0, 2.11, 0.476, 0.476, 3.57, m.slate, cut=0.06)
    for turn in range(0, 360, 90):
        q = m.moved(yaw=turn)
        q.box(0.0, -0.225, 2.18, 0.269, 0.046, 3.34, m.tire)
        q.box(0.0, -0.248, 2.16, 0.088, 0.023, 3.29, m.steel)
        q.box(0.0, -0.24, 0.59, 0.364, 0.084, 0.22, m.graphite, cut=0.019)
        q.box(0.0, -0.282, 0.59, 0.226, 0.018, 0.06, m.orange)
        q.box(0.0, -0.229, 3.56, 0.352, 0.086, 0.538, m.graphite, cut=0.018)
        q.box(0.0, -0.269, 3.44, 0.239, 0.019, 0.067, m.amber)
    m.box(0.0, 0.0, 3.92, 0.591, 0.591, 0.226, m.graphite, cut=0.063)
    m.box(0.0, 0.0, 4.075, 0.691, 0.691, 0.162, m.steel, cut=0.058)


def _girder(m, a, b):
    # A full-depth member seated in the deck. The lower flange stays
    # above a standing person at the highest covered tread.
    m.beam((*a, 4.185), (*b, 4.185), 0.236, m.graphite, 0.38)
    m.beam((*a, 4.004), (*b, 4.004), 0.384, m.slate, 0.078)
    m.beam((*a, 3.976), (*b, 3.976), 0.291, m.steel, 0.043)


def build(m, span, keys, scheme=None):
    from . import colonnade, fascia

    town = span.day(keys)
    if scheme:
        fascia.build(m.moved(z=PITCH), town, scheme.trim, colonnade.finish(m, scheme.trim))
    else:
        deck.deck(m.moved(z=PITCH), town, 1)
    left, right = span.edges
    for x, y in span.pillars:
        if scheme:
            if scheme.wing and span.east != 8 and x * scheme.wing > 5.0 and y * scheme.wing < 0:
                continue
            colonnade.pier(m.moved(x, y), colonnade.finish(m, scheme.trim))
        else:
            _column(m.moved(x, y))
        if abs(x) < 2.0:
            for sign in (-1, 1):
                m.beam((x, y, 3.18), (x + sign * 1.10, y, 4.14), 0.168, m.graphite, 0.22)
    for sign, x in ((1, left + 0.72), (-1, right - 0.72)):
        if scheme and scheme.wing == -sign:
            a = -sign * (6.0 if span.east == 8 else 5.75)
            _girder(m, ((left + 0.16 if sign < 0 else right - 0.16), sign * 2.28), (a, sign * 2.28))
            _girder(m, (x, -sign * (LANE - 0.16)), (x, sign * 1.556))
            _girder(m, (x, sign * 1.556), (a, sign * 1.556))
            _girder(m, (a, sign * 6.09), (x, sign * 6.09))
            if span.east == 8:
                _girder(m, (x, sign * 1.556), (x, sign * 6.09))
            continue
        _girder(m, (left + 0.16, sign * 2.28), (right - 0.16, sign * 2.28))
        if sign > 0 and not span.twin:
            _girder(m, (x, -LANE + 0.16), (x, LANE - 0.16))
            continue
        _girder(m, (-sign * (STEP + 0.35), sign * (OUTER - 0.62)), (x, sign * (OUTER - 0.62)))
        _girder(m, (-sign * (STEP + 0.35), sign * 2.28), (-sign * (STEP + 0.35), sign * (OUTER - 0.62)))
        _girder(m, (x, -sign * (LANE - 0.16)), (x, sign * (OUTER - 0.16)))
    for x in (-1.83, 1.83):
        _girder(m, (x, -LANE + 0.16), (x, LANE - 0.16))
    for x in (left + 2.16, -1.58, 1.58, right - 2.16):
        m.box(x, 0.0, 4.161, 0.291, 1.82, 0.211, m.tire, cut=0.06)
        m.box(x, 0.0, 4.026, 0.195, 1.46, 0.075, m.graphite)
        m.box(x, 0.0, 3.991, 0.118, 1.36, 0.051, m.warm)
        m.fixture("shade", (x, 0.0, 3.94), (0.0, 0.0, -1.0), (0.15, 1.22), 695, 5.1, (1.0, 0.65, 0.26))
    if scheme:
        colonnade.arcade(m, span, scheme)
    return town


def module(span, keys, scheme=None):
    m = kit.studio()
    build(m, span, keys, scheme)
    return m


def track(span, keys):
    """The public return touches each entrance, private probes start on it."""
    t = span.day(keys)
    for i, step in enumerate(t.stairs):
        start, end = span.outside[i]
        line = [
            (*start, 0.0),
            *((*step.axis.xy(x, 0.0), z) for x, z in step.centres()[1:-1]),
            (*end, PITCH),
        ]
        yield 14, "rise" + str(i), line
    doors = [(*p, PITCH) for level, p, *_ in t.ports]
    first = (*span.outside[0][1], PITCH)
    x = max(6, span.east) + 1.20
    upper = [
        first,
        (x, -SIDE, PITCH),
        (x, doors[1][1], PITCH),
        doors[1],
        (0.0, doors[1][1], PITCH),
        doors[0],
    ]
    if span.twin:
        last = (*span.outside[1][1], PITCH)
        upper.extend([(last[0], doors[0][1], PITCH), last])
    else:
        # The short version is an open belvedere beyond both workshops.
        upper.append((span.edges[0] + 1.04, doors[0][1], PITCH))
    yield 14, "upper", upper
    for i, item in enumerate(t.homes):
        (route,) = units()[item.key]["routes"]
        line = [doors[i], *((*item.axis.xy(x, y), PITCH + z) for x, y, z in route["points"])]
        if item.role == "booth":
            # The tenant contract extends to the actual worktop. The public
            # stop is inside, at arm's reach. Group 4 signs the separate
            # inspection out to the counter using its own service setback.
            a, b = line[-2:]
            contact = [a, b]
            line[-1] = (
                np.array(b) - 0.68 * (np.array(b) - a) / np.linalg.norm(np.array(b) - a)
            ).tolist()
        yield 16, item.key + " " + route["role"], line
        if item.role == "booth":
            yield 4, item.key + " at counter", contact
