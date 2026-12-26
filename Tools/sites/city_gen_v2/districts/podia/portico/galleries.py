"""Climbable side stairs, return landings and restrained rails for a public gallery."""

from __future__ import annotations

import math

from ...crowns.saddle import ALLOY, DARK, INK, IRON, SLATE, SPAR
from . import plan as p


def guard(q, x1, y1, x2, y2, s):
    """Keep the centre of the rail open for views from the concourse."""
    width = math.hypot(x2 - x1, y2 - y1)
    n = max(1, math.ceil(width / 2.12))
    r = q.moved(
        (x1 + x2) * 0.5,
        (y1 + y2) * 0.5,
        p.DECK,
        math.degrees(math.atan2(y2 - y1, x2 - x1)),
    )
    r.solid(0.0, 0.0, 0.512, width, 0.098, 1.024)
    r.box(0.0, 0.0, 0.072, width, 0.149, 0.157, SLATE, cut=0.029)
    for h, t, m in ((0.441, 0.042, DARK), (0.73, 0.027, ALLOY), (1.024, 0.089, s.trim)):
        r.beam(
            (-width * 0.5, 0.0, h), (width * 0.5, 0.0, h), t, m, n=6 if t > 0.06 else 4
        )
    for i in range(n + 1):
        x = (i / n - 0.5) * width
        r.box(x, 0.0, 0.508, 0.071, 0.096, 1.03, SPAR)
        r.box(x, 0.0, 0.977, 0.137, 0.113, 0.077, ALLOY, cut=0.017)
    r.box(0.0, 0.0, 0.936, width, 0.047, 0.023, s.lamp)


def flight(q, s):
    """Treads sit astride the player collision plane. Flush exits at both ends."""
    length = p.LAND - p.FIRST
    rise = p.DECK - p.WALK
    q = q.moved(0.0, p.FIRST, p.WALK)

    def section(z):
        return [
            (-1.287, 0.0, z),
            (1.287, 0.0, z),
            (1.287, length, z + rise),
            (-1.287, length, z + rise),
        ]

    q.loft([section(-0.344), section(0.0)], -1, True)
    q.loft([section(-0.349), section(-0.194)], SPAR)
    for k in range(p.TREADS):
        r = q.moved(y=p.GOING * (k + 0.5), z=p.STEP * (k + 0.5))
        r.box(0.0, 0.0, -0.043, 2.564, p.GOING - 0.004, 0.085, SLATE if k % 4 else DARK)
        r.box(0.0, -0.137, -0.123, 2.563, 0.042, 0.236, INK)
        r.box(0.0, -0.132, -0.013, 2.573, 0.069, 0.038, ALLOY)
        for y in (-0.064, -0.016):
            r.box(0.0, y, 0.001, 2.378, 0.017, 0.006, IRON)
        for x in (-1.068, 1.068):
            r.box(
                x,
                -0.135,
                0.006,
                0.235,
                0.058,
                0.016,
                s.lamp if k % 3 == 0 else s.trim,
                cut=0.012,
            )
    for sign in (-1, 1):
        r = q.moved(x=sign * 1.257, side=sign)
        for x, h, width, depth, mat in (
            (0.0, -0.166, 0.196, 0.474, s.rim),
            (0.092, -0.161, 0.071, 0.159, s.trim),
            (0.0, 0.553, 0.055, 0.055, ALLOY),
            (0.0, 0.951, 0.089, 0.107, DARK),
            (-0.02, 1.02, 0.094, 0.081, s.trim),
            (-0.058, 0.904, 0.035, 0.027, s.lamp),
        ):
            r.beam(
                (x, 0.0, h),
                (x, length, h + rise),
                width,
                mat,
                depth,
                solid=width > 0.067,
            )
        for i in range(7):
            u = i / 6.0
            a = r.moved(0.0, u * length, u * rise)
            a.box(0.0, 0.0, 0.386, 0.082, 0.114, 1.27, SLATE, True)
            a.box(0.0, 0.0, 0.065, 0.179, 0.226, 0.179, s.trim, cut=0.034)
    # Support the underside without a solid triangular cheek wall.
    for u in (0.377, 0.827):
        h = u * rise - 0.37
        q.box(
            0.0, length * u, h * 0.5, 1.95, 0.447, h, DARK, True, cut=0.164, segments=3
        )
        q.box(0.0, length * u, 0.103, 2.182, 0.688, 0.226, IRON, True, cut=0.149)


Y_IN = 3.35
Y_OUT = 15.71
WIDTH = 1.49


def plate(m, x1, y1, x2, y2, s, *, slim=False):
    x, y = (x1 + x2) * 0.5, (y1 + y2) * 0.5
    w, d = x2 - x1, y2 - y1
    q = m.moved(x, y, p.DECK)
    q.box(0.0, 0.0, -0.163, w, d, 0.326, SPAR, True)
    q.box(0.0, 0.0, -0.292, w + 0.032, d + 0.032, 0.119, s.rim, cut=0.076, segments=2)
    q.box(0.0, 0.0, -0.117, w + 0.047, d + 0.047, 0.051, s.trim, cut=0.067)
    nx, ny = max(1, round(w / 2.2)), max(1, round(d / 2.2))
    for i in range(nx):
        for j in range(ny):
            q.box(
                (i + 0.5 - nx * 0.5) * w / nx,
                (j + 0.5 - ny * 0.5) * d / ny,
                0.001,
                w / nx - 0.019,
                d / ny - 0.019,
                0.008,
                s.cladding if slim else ALLOY,
                cut=0.066,
                segments=2,
            )
    # Plane of recessed lights, a continuous reading edge under either span.
    if slim:
        q.box(0.0, 0.0, -0.379, w - 0.289, d - 0.283, 0.079, INK, cut=0.191, segments=3)
        for side in (-1.0, 1.0):
            q.box(0.0, side * (d * 0.5 - 0.37), -0.42, w - 0.65, 0.061, 0.026, s.lamp)


def galleries(m, s):
    """Build a real open circuit with voids over both crossing streets."""
    q = m.moved(x=s.ox)
    a, b, h, k = p.DECK_IN, p.DECK_OUT, Y_IN, Y_OUT
    for side, end in p.CORNERS:
        r = q.moved(yaw=0.0 if end > 0 else 180.0, side=end * side)
        plate(r, a, h, b, k, s)
        # Continuous rail on each exposed edge, interrupted only at the two
        # bridges and, for opposite quadrants, a full landing at the stair.
        guard(r, a, h, a, p.RING - WIDTH, s)
        guard(r, a, p.RING + WIDTH, a, k, s)
        guard(r, a, h, p.BAR - WIDTH, h, s)
        guard(r, p.BAR + WIDTH, h, b, h, s)
        guard(r, a, k, b, k, s)
        if side * end == s.turn:
            u = p.RISE_X
            flight(r.moved(u), s)
            plate(r, b, p.LAND, u + 1.37, 14.18, s)
            guard(r, b, h, b, p.LAND, s)
            guard(r, b, p.LAND, u - 1.25, p.LAND, s)
            guard(r, u + 1.28, p.LAND, u + 1.28, 14.18, s)
            guard(r, u + 1.28, 14.18, b, 14.18, s)
            guard(r, b, 14.18, b, k, s)
        else:
            guard(r, b, h, b, k, s)

    for angle in (0.0, 180.0):
        r = q.moved(yaw=angle)
        plate(r, -a, p.RING - WIDTH, a, p.RING + WIDTH, s, slim=True)
        plate(r, p.BAR - WIDTH, -h, p.BAR + WIDTH, h, s, slim=True)
        for d in (-WIDTH, WIDTH):
            guard(r, -a, p.RING + d, a, p.RING + d, s)
            guard(r, p.BAR + d, -h, p.BAR + d, h, s)
