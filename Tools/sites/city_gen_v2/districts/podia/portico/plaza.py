"""Continuous level paving up to the kerb and a steel transfer floor at 8.15 m."""

from __future__ import annotations

from ...crowns.saddle import ALLOY, DARK, INK, SLATE, SPAR
from .. import shopfront
from ..piers import MATT, STONE, TILE
from . import plan as p


def fronts(m, s):
    for angle in (0.0, 90.0, 180.0, 270.0):
        width, depth = (s.width, s.depth) if angle % 180 == 0 else (s.depth, s.width)
        yield m.moved(s.ox, yaw=angle), width, depth, angle


def pave(m, s):
    q = m.moved(s.ox)
    # The city's own carrying surface is 0.14 m above tower datum. Sink the
    # bedding inside that surface, far below the top skin of the nosing.
    stone = (
        STONE if s.name in ("consulate", "solarium", "laguna", "observatory") else MATT
    )
    shopfront.portico(q, s, TILE, stone)
    for axis, width, length, _ in fronts(m, s):
        # The shoulders chamfer away from the corner of each crossing.
        axis.box(
            0.0,
            -length + 0.166,
            p.WALK + 0.001,
            width * 2 - 4.173,
            0.337,
            0.009,
            ALLOY,
            cut=0.074,
        )
        for side in (-1, 1):
            r = axis.moved(x=side * width * 0.5, y=-length + 0.678)
            r.box(
                0.0,
                0.0,
                p.WALK + 0.003,
                width - 3.985,
                0.725,
                0.012,
                DARK,
                cut=0.123,
                segments=2,
            )
            count = round((width - 4.0) / 0.344)
            step = (width - 4.23) / count
            for i in range(count):
                r.box(
                    (i - count * 0.5 + 0.5) * step,
                    0.0,
                    p.WALK + 0.009,
                    step * 0.708,
                    0.565,
                    0.014,
                    s.trim if i % 6 == 2 else SPAR,
                    cut=0.046,
                )
        size = 3.03
        n = max(4, round((length - 4.28) / 1.679))
        step = (length - 4.28) / n
        for i in range(n):
            y = -size - (i + 0.5) * step
            axis.box(
                0.0,
                y,
                p.WALK + 0.003,
                4.862,
                step - 0.021,
                0.013,
                stone,
                cut=0.073,
                segments=2,
            )
            for side in (-1, 1):
                x = side * 2.654
                axis.box(
                    x, y, p.WALK + 0.004, 0.363, step - 0.053, 0.012, SLATE, cut=0.095
                )
                axis.box(
                    side * 2.877, y, p.WALK + 0.004, 0.036, step + 0.006, 0.014, s.trim
                )
                if i % 4 == 0:
                    axis.box(
                        x, y, p.WALK + 0.012, 0.177, 0.517, 0.009, s.lamp, cut=0.079
                    )
        axis.box(
            0.0, -length + 0.698, p.WALK + 0.005, 3.784, 0.829, 0.014, stone, cut=0.191
        )
    q.box(0.0, 0.0, p.WALK + 0.002, 6.026, 6.026, 0.017, stone, cut=0.719, segments=4)


def ceiling(m, s):
    r = m.moved(s.ox)
    w, d = s.width, s.depth
    # A shallow, stepped truss closes the cut. The only overhead slab sits
    # two floors above the sidewalk and carries the retained tower shell.
    r.box(0.0, 0.0, 8.021, w * 2, d * 2, 0.453, s.cladding, True, cut=2.563, segments=6)
    r.box(
        0.0,
        0.0,
        7.917,
        w * 2 + 0.052,
        d * 2 + 0.052,
        0.088,
        s.trim,
        cut=2.546,
        segments=6,
    )
    r.box(
        0.0, 0.0, 7.778, w * 2 - 0.169, d * 2 - 0.169, 0.197, INK, cut=2.442, segments=6
    )
    for q, width, depth, angle in fronts(m, s):
        width -= 2.22
        face = q.moved(y=-depth + 0.457)
        face.box(0.0, 0.0, 7.698, width * 2, 0.961, 0.459, s.rim, cut=0.218, segments=3)
        face.box(
            0.0,
            -0.389,
            7.542,
            width * 2 - 0.411,
            0.334,
            0.176,
            s.trim,
            cut=0.149,
            segments=3,
        )
        face.box(0.0, -0.174, 7.474, width * 2 - 0.697, 0.107, 0.073, s.lamp, cut=0.042)
        for side in (-1, 1):
            bay = width - 6.38
            n = round(bay / 1.26)
            for j in range(n):
                a = 6.113 + (j + 0.5) * bay / n
                face.box(
                    a * side,
                    -0.536,
                    7.893,
                    bay / n - 0.05,
                    0.15,
                    0.431,
                    s.cladding,
                    cut=0.052,
                )
        # Sound baffles run across the opening, with a longer textured panel
        # under the projecting end of each upper residential bay.
        for i in range(round(depth) - 6):
            y = -depth + 1.32 + i
            q.box(0.0, y, 7.65, 6.616, 0.735, 0.153, s.rim, cut=0.093)
            q.box(
                0.0,
                y + 0.388,
                7.592,
                5.327,
                0.051,
                0.092,
                s.lamp if not i % 3 else ALLOY,
            )
        for side in (-1.0, 1.0):
            q.box(
                3.461 * side, -depth * 0.5, 7.557, 0.384, depth, 0.263, SPAR, cut=0.147
            )
            q.box(
                3.429 * side, -depth * 0.5, 7.429, 0.083, depth - 0.517, 0.049, s.trim
            )
