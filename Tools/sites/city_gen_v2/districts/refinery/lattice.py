"""Lifting works at two scales. One low gantry over a working group
of compressors and one open steel derrick above the purge lines."""

from __future__ import annotations

from ..crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    COPPER,
    DARK,
    HONEY,
    INK,
    IRON,
    PAINT,
    PEARL,
    SLATE,
    SPAR,
)
from .core import DECK, FERRIC, RUST, STEEL
from .machinery import balcony, collar, locker, markers, radial, shell, shoulder, track


def _transfer(m, x0, x1, z, w, h, n):
    """Box girder with twin trusses and a maintenance walkway across the top."""
    L = x1 - x0
    mid = (x0 + x1) * 0.5
    for side in (-1, 1):
        y = side * 0.5 * w
        for offset in (0.0, h):
            m.box(mid, y, z + offset, L + 0.31, 0.52, 0.58, PAINT, True)
        for i in range(n):
            a = x0 + L * i / n
            b = x0 + L * (i + 1) / n
            m.beam((a, y, z), (a, y, z + h), 0.36, FERRIC)
            m.beam((a, y, z + (i % 2) * h), (b, y, z + ((i + 1) % 2) * h), 0.282, STEEL)
        m.box(x1, y, z + 0.5 * h, 0.431, 0.572, h, FERRIC)
        m.box(mid, y * 0.81, z - 0.317, L, 0.224, 0.185, ALLOY)
        markers(m, x1, y, z + h + 0.19, 1.32)
    m.box(mid, 0.0, z + h, L, w, 0.34, DECK, True)
    track(m, z + h + 0.25, L, w * 0.5 - 0.22, mid)
    for x in (x0, x1):
        m.box(x, 0.0, z, 0.43, w, 0.41, SPAR)


def gantry(m):
    shoulder(m, 3.0, PAINT)
    # Two parallel banks on two pressure circuits, with hemispherical
    # transitions and removable heat shields at the bolted joints.
    for i in range(2):
        for j in range(3):
            x, y = -6.31 + j * 6.72, (-7.27 if i == 0 else 7.27)
            b = m.moved(x=x, y=y, yaw=90.0 if i else -90.0)
            h = (13.0, 18.0, 11.0)[j] + 2.0 * i
            shell(
                b,
                [
                    (0.96, 3.0),
                    (2.21, 3.0),
                    (2.58, 2.63),
                    (h - 2.0, 2.63),
                    (h - 1.06, 2.41),
                    (h - 0.37, 1.92),
                    (h, 1.04),
                ],
                STEEL if i else SLATE,
            )
            b.drum(0.0, 0.0, h + 0.58, 0.81, 0.81, 1.39, BRASS, 16, True)
            b.drum(0.0, 0.0, h + 1.18, 1.08, 1.08, 0.37, SPAR, 16)
            collar(b, 3.0, 2.62, STEEL)
            collar(b, h - 2.42, 2.63, COPPER)
            for k, p in radial(b, 10):
                p.box(
                    2.644,
                    0.0,
                    0.5 * (h + 0.41),
                    0.49,
                    1.016,
                    h - 7.0,
                    RUST if k in (3, 4) else DARK,
                    cut=0.14,
                )
                p.box(2.86, 0.0, h - 4.52, 0.113, 0.82, 0.42, ALLOY if k else HONEY)
            b.cable(
                [
                    (-2.42, 0.0, h - 4.0),
                    (-3.0, 0.0, h - 4.0),
                    (-3.566, 0.0, h - 4.68),
                    (-3.566, 0.0, 1.0),
                ],
                0.71,
                ALLOY,
                14,
            )
            b.box(0.59, 0.0, 1.46, 5.1, 5.62, 0.94, SPAR, True, cut=1.0)
            b.box(0.0, 0.0, 3.91, 5.73, 1.0, 0.44, IRON)
    p = m.moved(x=-8.0)
    p.drum(0.0, 0.0, 2.58, 4.36, 4.36, 3.18, SPAR, 32, True)
    for s in (-1, 1):
        for t in (-1, 1):
            p.beam(
                (3.23 * s, 2.14 * t, 3.76),
                (1.58 * s, 1.65 * t, 23.0),
                0.85,
                FERRIC,
                0.865,
                True,
            )
        for j in range(4):
            x = 3.175 - j * 0.36
            a = 2.078 - 0.102 * j
            z = 4.0 + j * 4.69
            p.beam((-x, a * s, z), (x - 0.43, (a - 0.11) * s, z + 4.73), 0.314, PAINT)
            p.beam((x, a * s, z), (-x + 0.43, (a - 0.11) * s, z + 4.73), 0.298, ALLOY)
            p.box(0.0, a * s, z, 2.0 * x, 0.63, 0.48, SPAR)
    p.drum(0.0, 0.0, 22.76, 3.35, 3.35, 1.49, SLATE, 24, True)
    p.ring(0.0, 0.0, 23.22, 3.58, 3.58, 0.36, 0.34, BRASS, 24)
    _transfer(m, -14.79, 15.9, 24.0, 3.94, 3.11, 10)
    m.box(-13.0, 0.0, 21.8, 4.15, 4.13, 4.1, DARK, True, cut=0.418, segments=2)
    for j in range(4):
        m.box(
            -13.0,
            0.0,
            20.32 + 0.858 * j,
            4.26,
            4.24,
            0.618,
            STEEL,
            cut=0.36,
            segments=2,
        )
    for t in (-1, 1):
        m.box(
            -7.58, 2.48 * t, 25.52, 3.77, 1.58, 3.17, PAINT, True, cut=0.39, segments=2
        )
        m.box(-7.37, 2.94 * t, 25.69, 3.39, 1.0, 2.18, INK, cut=0.28, segments=2)
        m.box(-7.37, 3.45 * t, 26.21, 2.82, 0.076, 0.196, HONEY)
        m.beam((-9.26, 1.924 * t, 27.2), (-6.22, 1.924 * t, 35.42), 0.468, PAINT)
        m.beam((-6.22, 1.924 * t, 35.42), (-4.0, 1.924 * t, 27.2), 0.424, STEEL)
        for x in (-14.7, 5.0, 15.7):
            m.beam((-6.22, 1.924 * t, 35.34), (x, 1.924 * t, 27.2), 0.13, ALLOY, n=8)
        markers(m, -6.22, 1.924 * t, 35.36)
    m.box(-6.22, 0.0, 35.21, 0.43, 4.12, 0.395, FERRIC)
    m.box(9.46, 0.0, 23.13, 3.47, 3.87, 1.18, STEEL, True, cut=0.19)
    for sign in (-1, 1):
        m.beam(
            (9.46, sign * 1.251, 22.91),
            (9.46, sign * 0.65, 11.0),
            0.119,
            IRON,
            n=8,
            solid=True,
        )
    m.box(9.46, 0.0, 10.67, 2.13, 2.16, 1.12, PAINT, True, cut=0.24)
    m.cable(
        [
            (9.46, 0.0, 10.5),
            (9.46, 0.0, 9.74),
            (9.92, 0.0, 9.33),
            (9.82, 0.0, 8.78),
            (9.28, 0.0, 8.48),
            (8.83, 0.0, 8.88),
        ],
        0.24,
        STEEL,
        12,
    )
    m.box(8.44, 0.0, 1.34, 10.82, 4.19, 0.54, DECK, True, cut=0.41, segments=2)
    for j in (-1, 1):
        m.box(8.55, j * 1.44, 1.68, 10.23, 0.28, 0.21, PAINT)
        locker(m, 6.82, j * 0.81, 1.59, 2.0, BLUE)


def _derrick_bay(m, x0, x1, z, h, cross, coat):
    for i, p in radial(m, 4):
        p.beam((x0, -x0, z), (x1, -x1, z + h), 1.11, coat, 1.11, True)
        p.box(x0, 0.0, z, 1.12, x0 * 2.0 + 1.05, 0.73, SPAR, True)
        p.beam((x0, -x0, z), (x1, x1, z + h), 0.37, STEEL, 0.37, True)
        p.beam((x0, x0, z), (x1, -x1, z + h), 0.37, STEEL, 0.37, True)
        p.box((x0 + x1) * 0.5, 0.0, z + h / 2.0, 1.06, 0.86, 0.87, coat, cut=0.11)
        if cross:
            p.box(x0, -x0, z + 1.18, 1.48, 1.39, 2.6, PAINT, True, cut=0.29)
            p.box(x0 + 0.768, -x0, z + 1.33, 0.098, 0.97, 1.25, ALLOY)


def derrick(m):
    shoulder(m, 7.81, FERRIC)
    shell(
        m,
        [(0.88, 10.78), (2.0, 10.78), (9.0, 8.11), (17.0, 8.11), (22.0, 5.51)],
        SLATE,
        40,
    )
    for h in (11.0, 15.0):
        collar(m, h, 8.07, BRASS, 0.64, 24)
    for _, p in radial(m, 12):
        p.beam((10.28, 0.0, 1.6), (7.73, 0.0, 10.0), 1.09, STEEL, 2.57)
        p.box(8.11, 0.0, 12.86, 0.816, 1.699, 6.7, IRON, cut=0.26)
    shell(
        m,
        [
            (21.0, 5.68),
            (25.0, 5.68),
            (28.0, 4.27),
            (39.0, 4.27),
            (42.0, 2.86),
            (64.0, 2.86),
            (72.0, 1.71),
            (95.0, 1.71),
        ],
        STEEL,
        32,
    )
    for k in range(6):
        h = 22.0 + k * 11.37
        r = (5.7, 4.25, 2.86, 2.86, 2.36, 1.72)[k]
        balcony(m, h, r, 2.0, 24)
        collar(m, h + 1.38, 2.177 if k == 4 else r, ALLOY)
    for k in range(6):
        x0 = 10.347 - 1.197 * k
        _derrick_bay(
            m,
            x0,
            x0 - 1.197,
            1.22 + k * 13.6,
            13.6,
            k % 2 == 0,
            FERRIC if k % 2 == 0 else SLATE,
        )
    # Cross-bracing continues up to a flanged bleeder, with cable lightning
    # protection on two opposing corners.
    _derrick_bay(m, 3.165, 2.31, 82.82, 9.21, False, STEEL)
    for _, p in radial(m, 4):
        p.box(2.31, 0.0, 92.03, 1.37, 5.83, 0.79, PAINT, True)
        p.box(2.31, -2.31, 94.79, 0.82, 0.82, 6.34, PEARL, True, cut=0.26)
        markers(p, 2.31, -2.31, 97.85, 4.17)
        p.box(7.66, 0.0, 28.26, 1.48, 14.97, 0.66, DARK)
        p.box(8.291, 0.0, 28.66, 0.533, 8.98, 0.217, HONEY)
        p.drum(6.55, 0.0, 19.0, 0.64, 0.64, 21.0, COPPER, 16)
    collar(m, 94.23, 1.72, ALLOY, 0.351)
    shell(m, [(94.68, 1.66), (97.0, 1.66), (98.0, 2.07), (99.12, 2.07)], SPAR, 24)
    m.ring(0.0, 0.0, 99.65, 2.05, 2.05, 0.36, 1.24, BRASS, 24, True)
    m.drum(0.0, 0.0, 99.18, 1.68, 1.68, 0.19, INK, 24)
