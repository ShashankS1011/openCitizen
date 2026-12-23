"""Stepped side spans, cantilevered rooms and independent street piers."""

from itertools import pairwise
from math import ceil, cos, radians, sin

import shapely as s

from ...urban_blocks.fabrication import plate
from .outer import CHANNEL, DELTA, KILN, LOFT
from . import trusses
from .places import furnish
from .steps import descent, guard


def deck(span):
    """Preserve the skew between curb landings. Widen over the water or
    boulevard for a pause, leaving a full through aisle behind the bay.
    """
    (x, y), (u, v) = span.ends
    w = span.breadth / 2
    a, b = span.run[0][1], span.run[1][1]
    middle = s.Polygon([(x - w, a), (x + w, a), (u + w, b), (u - w, b)])
    ends = [
        s.box(x - w, a, x + w, y + span.stair.width / 2),
        s.box(u - w, v - span.opposite.width / 2, u + w, b),
    ]
    if span.bay:
        c, t = cos(radians(span.yaw)), sin(radians(span.yaw))

        def at(dx, dy):
            return (
                span.centre[0] + c * dx * span.bay - t * dy,
                span.centre[1] + t * dx * span.bay + c * dy,
            )

        ends.append(
            s.Polygon(
                [
                    at(dx, dy)
                    for dx, dy in (
                        (0.0, -3.94),
                        (2.86, -2.82),
                        (3.36, -1.84),
                        (3.36, 1.84),
                        (2.86, 2.82),
                        (0.0, 3.94),
                    )
                ]
            )
        )
    return s.union_all([middle, *ends])


def terrace(m):
    stair = DELTA.stair
    descent(m, DELTA)
    left = -1.081
    m.box(
        (left + stair.x) * 0.5,
        stair.y,
        stair.top - 0.14,
        stair.x - left,
        stair.width,
        0.28,
        m.stone,
        True,
    )
    for sign in (-1.0, 1.0):
        y = stair.y + sign * (stair.width / 2 - 0.031)
        guard(m, (-0.37 + sign * 0.42, y, stair.top), (stair.x, y, stair.top))
    # The station face is diagonal on the corner. Two deep ribs carry the
    # projecting landing and the first half of the flight down to the curb.
    for x, z in ((0.33, -0.839), (1.25, -0.905)):
        # Set the rib under the lowest tread it carries. Its far edge
        # reaches farther down the flight than its centreline.
        n = max(0, ceil((x + 0.215 - stair.x) / stair.going))
        cap = stair.top - (n * stair.rise + 0.06 if n else 0.21)
        m.box(
            x,
            stair.y,
            (z + cap) / 2 - 0.021,
            0.43,
            0.84,
            cap - z + 0.042,
            m.graphite,
            True,
            cut=0.071,
        )


def support(m, span, side):
    for i, (x, y, z, h) in enumerate(span.pins(side)):
        top = h - 0.204
        p = m.moved(x, y, z)
        height = top - z
        if height > 0.35:
            # Build out the bearing under each turn. The normal load goes
            # into a keyed centre casting. Short diagonal arms pick up the
            # outer box girders above the old pavement.
            skin = p.hull if span is LOFT else p.slate
            if height > 2.25:
                p.taper(
                    0.0,
                    0.0,
                    0.0,
                    0.522,
                    0.515,
                    0.127,
                    [(0.115, 0.011), (0.243, 0.0), (0.72, 0.023), (1.13, 0.079)],
                    skin,
                    True,
                )
                p.box(0.0, 0.0, 0.428, 0.554, 0.532, 0.073, p.bronze, True, cut=0.121)
                p.drum(0.0, 0.0, height - 0.479, 0.235, 0.235, 0.317, p.steel, 12)
                p.drum(
                    0.0,
                    0.0,
                    height - 0.32,
                    0.247,
                    0.247,
                    0.061,
                    p.orange if span is KILN else p.brass,
                    12,
                )
                for sign in (-1.0, 1.0):
                    p.box(0.264 * sign, 0.0, 0.672, 0.031, 0.205, 0.436, p.graphite, cut=0.014)
                    for k in range(4):
                        p.box(
                            0.281 * sign,
                            0.0,
                            0.561 + 0.078 * k,
                            0.011,
                            0.16,
                            0.027,
                            p.brass if k else p.warm,
                        )
            if not i:
                sign = 1 if side else -1
                for x in (-0.615, 0.615):
                    p.beam(
                        (0.0, 0.0, height - 1.77),
                        (x, -span.offsets[side] + sign * 0.812, height - 0.124),
                        0.196,
                        skin,
                        depth=0.227,
                        solid=True,
                    )
                    p.beam(
                        (0.028, 0.0, height - 1.745),
                        (x + 0.026, -span.offsets[side] + sign * 0.826, height - 0.153),
                        0.194,
                        p.bronze,
                        depth=0.092,
                    )
                p.box(
                    0.0,
                    -span.offsets[side] + sign * 0.81,
                    height - 0.148,
                    1.755,
                    0.289,
                    0.184,
                    p.graphite,
                    True,
                    cut=0.064,
                )
            p.drum(0.0, 0.0, height / 2 - 0.017, 0.193, 0.193, height + 0.034, p.graphite, 10, True)
            p.drum(0.0, 0.0, height - 0.049, 0.267, 0.267, 0.18, p.bronze, 12, True)
            p.box(
                0.0,
                -span.offsets[side],
                height - 0.072,
                0.334,
                1.65,
                0.172,
                m.steel,
                True,
                cut=0.046,
            )
            for u in (-1.0, 1.0):
                p.beam(
                    (0.0, 0.0, height - 0.744),
                    (0.0, u * 0.718 - span.offsets[side], height - 0.121),
                    0.171,
                    p.steel,
                    depth=0.147,
                )
        p.drum(0.0, 0.0, 0.057, 0.274, 0.274, 0.182, p.slate, 10, True)
        p.drum(0.0, 0.0, 0.134, 0.248, 0.248, 0.036, p.brass, 10)


def stairway(m, span, side):
    """Independent treads between deep, raked side beams. Keep the space
    under a tall first landing open, including both neighbouring sidewalks.
    """
    g = (span.stair, span.opposite)[side]
    p = m.moved(g.x, g.y, 0.0, g.yaw)
    half = g.width * 0.5
    for x, z, landing in g.flights():
        end = x + g.span
        low = z - g.rise_count * g.rise
        for k in range(g.rise_count):
            t = x + k * g.going
            h = z - k * g.rise
            if k:
                p.box(
                    t - g.going * 0.5,
                    0.0,
                    h - 0.113,
                    g.going,
                    g.width,
                    0.226,
                    p.slate if span is KILN else p.stone,
                    True,
                )
            # Bronze nose with two independent tread markers.
            p.box(t - 0.002, 0.0, h - 0.041, 0.016, g.width - 0.036, 0.062, p.bronze)
            p.box(t - 0.017, 0.0, h + 0.002, 0.023, g.width - 0.16, 0.004, p.brass)
            for u in (-1.0, 1.0):
                p.box(
                    t + 0.009,
                    u * (half - 0.23),
                    h - 0.043,
                    0.012,
                    0.18,
                    0.019,
                    p.cyan if span is CHANNEL else p.warm,
                )
        if landing:
            p.box(end + landing * 0.5, 0.0, low - 0.121, landing, g.width, 0.242, p.deck, True)
        for u in (-1.0, 1.0):
            y = u * (half - 0.031)
            guard(p, (x, y, z), (end, y, low), first=False)
            if landing:
                guard(p, (end, y, low), (end + landing, y, low), first=False)
                p.box(end + 0.5 * landing, y, low - 0.205, landing, 0.186, 0.30, p.graphite, True)
            p.beam((x, y, z - 0.17), (end, y, low - 0.17), 0.187, p.graphite, depth=0.374)
            p.beam((x, y, z - 0.07), (end, y, low - 0.07), 0.201, p.brass, depth=0.037)
        # Roll the structural belly under the open flights. Close the
        # last hip over the foot of the staircase to prevent a false door.
        p.beam(
            (x, 0.0, z - 0.299),
            (end, 0.0, low - 0.262),
            g.width - 0.13,
            p.graphite,
            depth=0.16,
            solid=True,
        )
        if not landing:
            foot = span.bases[side][-1] - 0.046
            for k in range(1, g.rise_count):
                h = low + g.rise * k
                p.box(
                    end - (k - 0.5) * g.going,
                    0.0,
                    (foot + h - 0.176) * 0.5,
                    g.going,
                    g.width - 0.156,
                    h - foot - 0.176,
                    p.graphite,
                    True,
                )
    support(m, span, side)


def build(m, span):
    if span is DELTA:
        terrace(m)
        trusses.landing(m)
        return
    polygon = deck(span)
    plate(m, polygon, span.top - 0.31, span.top, m.deck, m.slate, m.graphite, solid=True)
    # Keep both stair heads open. An upright belongs to the incoming
    # rail, except at an opening where the departing rail carries it.
    edges = list(pairwise(polygon.exterior.coords))
    doors = {
        b
        for a, b in edges
        if any(
            abs(a[0] - k.x) < 0.00001
            and abs(b[0] - k.x) < 0.00001
            and abs((a[1] + b[1]) * 0.5 - k.y) < 0.001
            for k in (span.stair, span.opposite)
        )
    }
    if len(doors) != 2:
        raise ValueError(("Missing stair head", span.key))
    for a, b in edges:
        if b not in doors:
            guard(m, (*a, span.top), (*b, span.top), first=a in doors)
    for i in (0, 1):
        stairway(m, span, i)
    furnish(m, span)
    trusses.build(m, span)
