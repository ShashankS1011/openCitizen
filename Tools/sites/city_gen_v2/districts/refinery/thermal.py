"""Two different thermal processes sharing the original refinery bearing.

The induction vessel has an open exhaust. The paired towers exchange at
two different levels and run separate external reflux lines.
"""

from __future__ import annotations

from ..crowns.saddle import (
    ALLOY,
    BRASS,
    COPPER,
    DARK,
    ICE,
    INK,
    IRON,
    PAINT,
    PEARL,
    SLATE,
    SPAR,
)
from .core import DECK, FERRIC, HOT, RUST, STEEL
from .machinery import (
    balcony,
    collar,
    locker,
    manifold,
    markers,
    radial,
    seam,
    shell,
    shoulder,
    track,
)


def hearth(m):
    """Induction vessel with broad open lip, water jacket and return bus."""
    shoulder(m, 12.7, FERRIC)
    shell(
        m,
        [
            (0.8, 13.6),
            (3.0, 13.6),
            (5.8, 12.14),
            (20.72, 12.14),
            (25.81, 10.89),
            (29.2, 10.89),
            (34.12, 13.45),
            (36.0, 13.45),
        ],
        IRON,
        48,
    )
    for i, b in radial(m, 16, 11.25):
        b.beam((13.13, 0.0, 1.2), (11.89, 0.0, 10.42), 1.21, SLATE, 2.81, True)
        b.box(
            12.03,
            0.0,
            14.93,
            1.0,
            3.77,
            10.19,
            RUST if i % 3 == 0 else STEEL,
            True,
            cut=0.19,
        )
        b.box(12.55, 0.0, 14.93, 0.21, 2.98, 9.42, SLATE, cut=0.066)
        for y in (-1.0, 1.0):
            b.drum(12.821, y, 14.7, 0.245, 0.245, 9.34, COPPER, 12)
        for z in (10.74, 14.82, 19.1):
            b.box(12.71, 0.0, z, 0.87, 2.95, 0.216, SPAR)
        b.box(12.86, 0.0, 17.81, 0.47, 0.37, 2.63, HOT if i % 3 == 0 else PAINT)
        b.box(10.92, 0.0, 26.91, 0.67, 2.7, 3.61, FERRIC, cut=0.25)
    collar(m, 3.0, 13.54, STEEL, 0.55, 36)
    balcony(m, 9.67, 12.14, 2.33, 40)
    balcony(m, 21.0, 12.02, 2.72, 40, FERRIC)
    collar(m, 23.67, 11.48, BRASS, 0.58, 32)
    for j in range(6):
        seam(m, 25.99 + j * 0.579, 10.96, COPPER, 0.22)
    # The throat is recessed. No opaque closure across the top of the lip.
    m.drum(0.0, 0.0, 36.084, 12.99, 12.99, 0.205, INK, 48, True)
    m.drum(0.0, 0.0, 36.182, 7.09, 7.09, 0.12, HOT, 48, True)
    for i in range(5):
        r = 7.76 + i * 0.89
        m.ring(
            0.0,
            0.0,
            36.56 + i * 0.78,
            r,
            r,
            1.08,
            0.86,
            HOT if i in (0, 2) else DARK,
            48,
            True,
        )
    m.ring(0.0, 0.0, 37.53, 13.34, 13.34, 2.34, 3.33, SLATE, 48, True)
    for z in (34.65, 36.11, 38.1, 39.27):
        m.ring(0.0, 0.0, z, 13.68, 13.68, 0.63, 0.31, ALLOY if z != 38.1 else HOT, 48)
    for i, b in radial(m, 12):
        b.beam((12.4, 0.0, 30.39), (14.76, 0.0, 35.7), 1.54, SPAR, 2.17, True)
        b.taper(
            14.46,
            0.0,
            35.27,
            2.51,
            2.42,
            0.39,
            [(0.0, 0.14), (3.86, 0.0), (9.0, 0.22), (9.47, 0.43)],
            PEARL,
            True,
            n=3,
        )
        b.box(15.53, 0.0, 39.16, 0.62, 1.31, 5.97, STEEL, cut=0.29)
        b.box(15.791, 0.0, 40.0, 0.177, 0.89, 2.49, PAINT, cut=0.078)
        b.box(13.421, 0.0, 41.27, 0.32, 1.0, 3.19, COPPER)
        if i % 3 == 0:
            markers(b, 14.46, 0.0, 44.63)
    for i, b in radial(m, 4, 22.5):
        for side in (-1, 1):
            q = b.moved(y=side * 1.84)
            q.cable(
                [
                    (13.0, 0.0, 2.0),
                    (15.1, 0.0, 2.0),
                    (15.73, 0.0, 2.57),
                    (15.73, 0.0, 27.5),
                    (15.51, 0.0, 28.49),
                    (14.46, 0.0, 28.91),
                    (10.14, 0.0, 28.91),
                ],
                0.792,
                STEEL,
                14,
            )
            for z in (9.44, 20.76):
                q.box(14.84, 0.0, z, 2.83, 1.31, 0.57, SPAR)
                q.drum(15.73, 0.0, z + 0.33, 0.52, 0.52, 0.31, COPPER, 16)


def _rectifier(m, r, h, cladding, trim):
    shell(
        m,
        [
            (0.88, r + 0.52),
            (6.0, r + 0.52),
            (7.7, r),
            (h * 0.67, r),
            (h * 0.67 + 2.0, r - 0.54),
            (h - 6.0, r - 0.54),
            (h - 4.41, r - 0.65),
            (h - 3.0, r - 1.42),
            (h - 2.25, r - 2.36),
            (h - 2.0, 0.98),
        ],
        cladding,
        40,
    )
    collar(m, 6.0, r + 0.5, trim, 0.389)
    for z in range(12, int(h * 0.67), 5):
        seam(m, z, r, STEEL)
    for i in range(3):
        a = h * 0.67 + 5.0 + i * 6.0
        if a < h - 5.0:
            manifold(m, r - 0.54, a - 2.51, a + 2.38, BRASS, phase=60.0, width=0.41)
    for z in range(int(h * 0.67 + 4.0), int(h - 6.0), 4):
        seam(m, z, r - 0.54, ALLOY)
    collar(m, h - 5.0, r - 0.54, trim, 0.4)
    for i, b in radial(m, 8, 22.5):
        b.box(r + 0.245, 0.0, 4.86, 1.07, 1.04, 7.64, SLATE, True, cut=0.23)
        b.box(r + 0.65, 0.0, 6.47, 0.51, 0.93, 2.14, trim, cut=0.12)
    for i in (55, 119, 211, 258, 300):
        manifold(
            m,
            r,
            9.0,
            h * 0.67 - 1.17,
            COPPER if i == 119 else STEEL,
            i,
            0.53 if i == 258 else 0.366,
        )
    for i in (106, 244):
        manifold(m, r - 0.54, h * 0.67 + 3.0, h - 6.46, trim, i, 0.5)
    balcony(m, h * 0.67 + 1.0, r - 0.32, 2.09, 28)
    balcony(m, h - 5.6, r - 0.55, 1.87, 24, trim)
    shell(
        m,
        [(h - 2.19, 1.38), (h + 1.0, 1.38), (h + 1.27, 1.72), (h + 2.0, 1.72)],
        STEEL,
        20,
    )
    m.drum(0.0, 0.0, h + 2.041, 1.45, 1.45, 0.11, INK, 24)
    m.ring(0.0, 0.0, h + 2.445, 1.64, 1.64, 0.22, 0.91, trim, 24, True)
    m.ring(0.0, 0.0, h + 2.19, 1.489, 1.489, 0.19, 0.23, ICE, 24)
    for i in (-1, 1):
        markers(m, 0.0, i * 1.52, h + 2.82)
    b = m.moved(yaw=-71.0)
    b.box(r - 0.27, 0.0, h - 13.0, 0.86, 1.16, 13.0, DARK, cut=0.17)
    for z in (h - 9.0, h - 11.4, h - 13.8, h - 16.2):
        b.box(r + 0.167, 0.0, z, 0.102, 1.02, 1.73, trim)


def still(m):
    """Brushed steel and ceramic towers on opposite ends of a draw-off bridge."""
    shoulder(m, 3.0, PAINT)
    for side, r, h, coat, trim in (
        (-1, 5.97, 118.0, SLATE, PAINT),
        (1, 4.35, 78.0, PEARL, BRASS),
    ):
        b = m.moved(x=side * 7.68, yaw=180.0 if side > 0 else 0.0)
        _rectifier(b, r, h, coat, trim)
        for j in range(2):
            manifold(b, r, 19.0 + 24.0 * j, 32.0 + j * 24.0, ALLOY, 33.0, 0.43)
    for z in (23.0, 57.0):
        m.box(0.5, 0.0, z - 0.36, 8.84, 3.47, 0.72, SPAR, True, cut=0.31)
        m.box(0.5, 0.0, z - 0.033, 8.68, 3.09, 0.12, DECK)
        track(m, z, 8.73, 1.582, 0.5)
        for side in (-1, 1):
            m.beam(
                (side * 5.76, 0.0, z - 5.91),
                (0.58, 0.0, z - 0.58),
                0.518,
                STEEL,
                0.94,
                True,
            )
        for y in (-2.17, 2.17):
            m.beam((-4.0, y, z - 0.24), (5.0, y, z - 0.24), 0.81, COPPER, n=16)
            for x in (-0.63, 2.0):
                m.beam(
                    (x - 0.23, y, z - 0.24), (x + 0.23, y, z - 0.24), 1.19, ALLOY, n=16
                )
                m.box(x, 0.87 * y, z - 0.521, 0.264, 1.54, 0.67, SPAR)
    for j in range(3):
        # External counterflow line with different tap-off elevations.
        m.moved(y=(j - 1) * 1.53).cable(
            [
                (-7.68, 0.0, 96.0 - j * 8.0),
                (-0.61, 0.0, 96.0 - j * 8.0),
                (0.38, 0.0, 95.03 - j * 8.0),
                (0.38, 0.0, 74.0 - j * 4.0),
                (1.03, 0.0, 73.28 - j * 4.0),
                (7.68, 0.0, 73.28 - j * 4.0),
            ],
            0.98 if j == 0 else 0.71,
            STEEL if j == 0 else BRASS,
            14,
        )
    for side in (-1, 1):
        b = m.moved(yaw=90.0 * side)
        for k in (-1, 1):
            locker(b, 6.86, 2.16 * k, 1.086, 1.82)
