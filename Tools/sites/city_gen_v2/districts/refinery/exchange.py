"""Fin banks and the open induction yoke. The two units share a low drum,
but differ in their long axis, frame, profile and coolant return."""

from __future__ import annotations

from math import cos, sin, tau
from ..crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    COPPER,
    DARK,
    HONEY,
    ICE,
    INK,
    IRON,
    PAINT,
    PEARL,
    SLATE,
    SPAR,
)
from .core import FERRIC, STEEL
from .machinery import (
    balcony,
    collar,
    locker,
    manifold,
    markers,
    radial,
    shell,
    shoulder,
)


def _pumps(m, r, h):
    shoulder(m, r, BRASS)
    shell(
        m,
        [(0.96, r + 0.71), (1.63, r + 0.71), (3.18, r), (h - 1.0, r), (h, r - 0.56)],
        SLATE,
    )
    balcony(m, h - 1.7, r, 1.94, 32)
    for i, b in radial(m, 8):
        manifold(b, r, 3.8, h - 3.67, ALLOY if i % 3 == 0 else COPPER, 0.0, 0.61)
        b.box(r, 0.94, (h + 0.61) * 0.5, 1.28, 0.54, h - 2.56, SPAR, cut=0.17)
    collar(m, h - 4.34, r, ALLOY, 0.266)


def radiator(m):
    """Three stacks of fluted cassettes and a pair of coolant chimneys."""
    _pumps(m, 11.04, 18.0)
    # The central stack penetrates the boiler cap. Two side towers
    # step back in both directions, exposing their air intakes.
    for j, x, y, levels in ((0, 0.0, 0.0, 5), (-1, -9.0, 2.43, 3), (1, 9.0, -2.43, 2)):
        a = m.moved(x=x, y=y)
        height = 17.0 + 13.13 * levels
        a.taper(
            0.0,
            0.0,
            15.0,
            7.31,
            13.48,
            0.9,
            [(0.0, 0.52), (4.26, 0.0), (height - 15.0, 0.0), (height - 14.0, 0.66)],
            SPAR,
            True,
            n=3,
        )
        for sign in (-1, 1):
            b = a.moved(yaw=90.0 * sign)
            b.box(
                6.75,
                0.0,
                (height + 17.0) * 0.5,
                1.44,
                6.69,
                height - 16.0,
                BLUE if j == 0 else STEEL,
                True,
                cut=0.65,
                segments=4,
            )
            b.box(7.436, 0.0, (height + 17.0) * 0.5, 0.16, 5.5, height - 17.3, INK)
            for y0 in (-3.41, 3.41):
                b.box(
                    6.94,
                    y0,
                    (height + 17.0) * 0.5,
                    0.94,
                    0.71,
                    height - 15.76,
                    SLATE,
                    True,
                    cut=0.235,
                    segments=3,
                )
                b.drum(
                    7.43,
                    y0,
                    (height + 17.0) * 0.5,
                    0.16,
                    0.16,
                    height - 16.23,
                    ALLOY,
                    10,
                )
            for i in range(levels):
                z = 17.0 + i * 13.13
                b.box(
                    6.9,
                    0.0,
                    z + 0.73,
                    2.79,
                    7.98,
                    1.31,
                    SPAR,
                    True,
                    cut=0.36,
                    segments=2,
                )
                b.box(8.28, 0.0, z + 0.87, 0.17, 6.35, 0.52, PEARL)
                b.box(
                    8.39,
                    1.38,
                    z + 0.87,
                    0.087,
                    2.74,
                    0.52,
                    PAINT if i != levels - 1 else ICE,
                )
                for k in range(11):
                    # The blades overhang their measured backplate. Side
                    # mullions carry their edges and divide the air path.
                    b.beam(
                        (7.44, 0.0, z + 2.51 + 0.884 * k),
                        (8.782, 0.0, z + 2.11 + 0.884 * k),
                        6.14,
                        ALLOY if k % 6 == 0 else SLATE,
                        0.26,
                    )
                for y0 in (-2.96, 2.96):
                    b.box(8.27, y0, z + 7.28, 1.53, 0.24, 11.96, DARK, True)
                b.box(8.66, 0.0, z + 7.29, 0.47, 0.24, 11.87, BRASS)
            b.box(
                7.46,
                0.0,
                height + 0.079,
                2.87,
                7.85,
                0.82,
                STEEL,
                True,
                cut=0.41,
                segments=3,
            )
            for k in (-1, 1):
                markers(b, 7.36, 3.31 * k, height + 0.38)
        for sign in (-1, 1):
            b = a.moved(yaw=0.0 if sign > 0 else 180.0)
            for i in range(levels):
                z = 17.0 + i * 13.13
                b.box(3.72, 0.0, z + 6.4, 0.33, 11.4, 12.76, STEEL, True, cut=0.152)
                b.box(3.92, 0.0, z + 6.4, 0.21, 9.66, 10.88, SLATE)
                for y0 in (-3.54, 3.54):
                    b.box(4.06, y0, z + 6.4, 0.38, 1.76, 9.37, BLUE, cut=0.148)
                b.beam((4.16, -5.72, z + 0.82), (4.16, 5.72, z + 12.41), 0.391, SPAR)
                b.box(4.0, 0.0, z + 0.58, 0.47, 13.0, 0.76, ALLOY)
        for y0 in (-3.0, 3.0):
            fan = a.moved(y=y0)
            fan.drum(0.0, 0.0, height + 1.02, 2.78, 2.78, 0.35, INK, 24, True)
            fan.ring(0.0, 0.0, height + 1.59, 2.76, 2.76, 0.359, 0.96, STEEL, 28, True)
            fan.drum(0.0, 0.0, height + 1.65, 0.584, 0.584, 1.07, SPAR, 16)
            for k, blade in radial(fan, 10):
                blade.box(1.376, 0.0, height + 1.54, 1.85, 0.35, 0.21, ALLOY, cut=0.167)
    for i, q in radial(m, 2, 0.0):
        for k in range(2):
            x = 12.81 + k * 0.84
            y = -1.46 - k * 2.86
            q.drum(x, y, 22.65, 0.59, 0.59, 43.3, BRASS if k else ALLOY, 16, True)
            for z in (2.0, 9.0, 16.0, 20.0, 26.0, 31.0, 39.0, 43.0):
                q.drum(x, y, z, 0.751, 0.751, 0.49, STEEL, 16)
                q.box(x - 0.483, y, z, 1.59, 1.42, 0.31, SPAR)
            q.cable(
                [
                    (x, y, 44.0),
                    (x - 0.47, y, 44.9),
                    (x - 1.041, y, 45.35),
                    (11.21, y, 45.35),
                    (9.79, y, 42.0),
                ],
                1.07,
                ALLOY,
                14,
            )


def _turn(m, origin, rx, rz):
    """Extrude a closed section around a vertical elliptical race."""

    def hoops(t0, t1, r, w, depth, y, coat, count, solid=False):
        sections = []
        for i in range(count + 1):
            t = t0 + (t1 - t0) * i / count
            sections.append(
                [
                    (
                        cos(t) * (rx + r + s * w / 2),
                        y + d * depth / 2,
                        origin + sin(t) * (rz + r + s * w / 2),
                    )
                    for s, d in ((1, 1), (-1, 1), (-1, -1), (1, -1))
                ]
            )
        m.loft(sections, coat, solid, t1 - t0 < tau - 0.0001)

    hoops(0.0, tau, 0.0, 2.32, 5.74, 0.0, IRON, 80, True)
    hoops(0.0, tau, -1.13, 0.92, 2.61, 0.0, ICE, 80)
    for side in (-1, 1):
        hoops(0.0, tau, -0.62, 0.93, 0.81, 2.86 * side, BRASS, 80)
        hoops(0.0, tau, -0.08, 0.18, 0.46, 3.01 * side, HONEY, 80)
    for i in range(20):
        mid = i * tau / 20
        w = 0.133
        hoops(mid - w, mid + w, 1.03, 1.44, 6.69, 0.0, SLATE, 5, True)
        hoops(mid - w * 0.81, mid + w * 0.81, 1.32, 1.162, 6.98, 0.0, STEEL, 4)
        hoops(
            mid - 0.024,
            mid + 0.024,
            1.14,
            1.72,
            7.27,
            0.0,
            PEARL if i % 4 else PAINT,
            2,
        )


def yoke(m):
    _pumps(m, 10.68, 17.0)
    _turn(m, 49.35, 10.63, 25.39)
    m.taper(
        0.0,
        0.0,
        16.02,
        15.0,
        11.0,
        1.03,
        [(0.0, 0.0), (2.0, 0.0), (6.89, 1.62), (9.5, 1.62)],
        SPAR,
        True,
    )
    m.box(0.0, 0.0, 22.21, 13.38, 9.4, 1.36, STEEL, True, cut=0.52, segments=2)
    for _, b in radial(m, 2):
        b.taper(
            13.2,
            0.0,
            0.95,
            4.61,
            10.0,
            0.73,
            [(0.0, 0.26), (5.0, 0.0), (35.0, 0.0), (50.6, 0.58), (54.7, 1.69)],
            SLATE,
            True,
            n=3,
        )
        b.box(15.39, 0.0, 21.42, 0.77, 6.77, 32.12, IRON, True)
        for z in (7.0, 14.0, 21.0, 28.0, 35.0):
            b.box(14.16, 0.0, z, 3.6, 10.63, 0.74, ALLOY, True, cut=0.25)
        for k in (-1, 1):
            y = 2.56 * k
            b.drum(15.86, y, 22.87, 0.47, 0.47, 34.66, COPPER if k > 0 else STEEL, 14)
            b.cable(
                [(15.86, y, 40.0), (15.62, y, 41.69), (13.43, y, 43.82)],
                0.923,
                BRASS,
                12,
            )
            b.box(13.0, k * 4.97, 21.0, 2.76, 0.67, 31.17, FERRIC, cut=0.289)
            b.beam(
                (12.38, k * 4.04, 37.0), (11.16, k * 2.3, 46.0), 1.69, ALLOY, 1.29, True
            )
        b.box(14.52, 0.0, 45.19, 1.72, 4.2, 10.45, STEEL, True, cut=0.69)
        b.box(15.34, 0.0, 45.21, 0.37, 1.06, 7.33, ICE)
        markers(b, 13.0, 0.0, 55.61, 1.74)
        q = b.moved(yaw=90.0)
        for j in (-1, 1):
            q.cable(
                [
                    (11.7, 4.02 * j, 1.0),
                    (11.7, 4.02 * j, 19.0),
                    (10.83, 4.02 * j, 20.0),
                    (4.56, 4.02 * j, 20.0),
                ],
                0.86,
                ALLOY,
                12,
            )
            locker(q, 13.3, 2.16 * j, 1.08, 1.36, FERRIC)
            q.box(11.44, j * 4.03, 17.0, 1.75, 1.43, 0.85, SPAR, cut=0.21)
        q.beam((5.0, 0.0, 18.0), (8.0, 0.0, 2.0), 0.87, BRASS, 1.11, True)
