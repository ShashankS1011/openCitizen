"""A two-level reading gallery built into the deepest retaining faces.

The public stair descends along the back, where the shop slab above it is
absent. The reading ledge is on the bright side, facing the street.
"""

from __future__ import annotations

import math
from ..crowns.saddle import ALLOY, BRASS, DARK, HONEY, INK, IRON, SLATE, SPAR
from ..podia.portico.plan import ROSE
from .addresses import LOFT

COUNT = 18
TREAD = 0.308  # Keep the 176 mm rise below the shared .58 walking slope limit.
FLIGHT = COUNT * TREAD
STAIR_Y = 4.714
HALF = 1.026
START = 1.96
FRONT = 1.096
CUT = 3.518
PROMENADE = 2.305


def first(h):
    return START - h.width * 0.5


def route(h):
    x = first(h)
    y = STAIR_Y
    u = x + FLIGHT
    r = u + 1.132
    # Each bend is a walkable standing position, including the reading end.
    yield (x - 0.451, 2.413, 0.0)
    yield (x - 0.451, y, 0.0)
    yield (x, y, 0.0)
    for i in range(1, COUNT + 1):
        yield (x + i * TREAD, y, LOFT * i / COUNT)
    yield (r, y, LOFT)
    yield (r, PROMENADE, LOFT)
    yield (1.731 - h.width * 0.5, PROMENADE, LOFT)


def _rail(p, v, length):
    n = math.ceil(length / 1.41)
    for i in range(n + 1):
        x = length * i / n
        p.box(x, 0.0, 0.518, 0.077, 0.173, 1.138, v.accent)
        p.box(x, 0.0, 0.087, 0.148, 0.174, 0.25, IRON)
        p.box(x, -0.088, 0.31, 0.058, 0.041, 0.32, v.lamp)
    for z, size, ink in (
        (0.11, 0.11, DARK),
        (0.422, 0.034, ALLOY),
        (0.695, 0.043, ALLOY),
        (0.943, 0.061, BRASS),
        (1.013, 0.094, ROSE),
    ):
        p.beam((0.0, 0.0, z), (length, 0.0, z), size, ink, n=8)
    p.solid(length * 0.5, 0.0, 0.54, length, 0.121, 1.084)


def _landing(m, v, a, b, c, d):
    w, z = b - a, d - c
    q = m.moved((a + b) * 0.5, (c + d) * 0.5, LOFT)
    q.box(0.0, 0.0, -0.117, w, z, 0.234, SPAR, True)
    q.box(0.0, 0.0, -0.271, w - 0.021, z - 0.024, 0.144, v.shell)
    n = math.ceil(w / 1.62)
    for k in range(n):
        p = q.moved((k - (n - 1) * 0.5) * w / n)
        p.box(0.0, 0.0, -0.343, w / n - 0.17, z - 0.267, 0.054, INK, cut=0.021)
        p.box(0.0, 0.0, -0.376, 0.11, z - 0.398, 0.021, v.lamp)
        p.box(0.0, 0.0, 0.002, 0.028, z - 0.183, 0.006, IRON)
    for side in (-1, 1):
        p = q.moved(y=side * (z * 0.5 - 0.012))
        p.box(0.0, 0.0, -0.173, w, 0.071, 0.334, SLATE)
        p.box(0.0, 0.0, -0.102, w, 0.109, 0.051, ALLOY)


def _flight(m, v):
    half = HALF

    def section(z):
        return [
            (0.0, -half, z),
            (FLIGHT, -half, LOFT + z),
            (FLIGHT, half, LOFT + z),
            (0.0, half, z),
        ]

    # Smooth physical surface matches the centre of each textured tread.
    m.loft([section(-0.148), section(0.0)], -1, True)
    m.loft([section(-0.241), section(-0.133)], SPAR)
    for i in range(COUNT):
        x = (i + 0.5) * TREAD
        z = (i + 0.5) * LOFT / COUNT
        q = m.moved(x, 0.0, z)
        q.box(
            0.0,
            0.0,
            -0.044,
            TREAD - 0.004,
            2 * half - 0.053,
            0.088,
            ROSE if i % 3 else SLATE,
        )
        q.box(
            -TREAD * 0.5 + 0.011,
            0.0,
            -0.092,
            0.046,
            2 * half - 0.052,
            0.166 if i else 0.031,
            INK,
        )
        q.box(-0.129, 0.0, -0.014, 0.042, 2 * half - 0.024, 0.045, ALLOY)
        for sign in (-1, 1):
            q.box(-0.123, sign * 0.822, 0.008, 0.027, 0.218, 0.011, v.lamp)
        # Close the space under low treads with bronze shutter grilles.
        if i > 0:
            q.box(
                0.0,
                0.0,
                -z * 0.5 - 0.056,
                TREAD + 0.001,
                1.922,
                max(0.127, z - 0.018),
                DARK,
                True,
            )
            q.box(
                0.063,
                -0.962,
                -z * 0.5 - 0.065,
                0.087,
                0.107,
                max(0.109, z - 0.121),
                v.accent,
            )
    for sign in (-1.0, 1.0):
        y = sign * (half - 0.054)

        def slope(z):
            return [
                (0.0, y - 0.057, z),
                (FLIGHT, y - 0.057, LOFT + z),
                (FLIGHT, y + 0.057, LOFT + z),
                (0.0, y + 0.057, z),
            ]

        m.loft([slope(-0.152), slope(1.018)], -1, True)
        for i in range(0, COUNT + 1, 3):
            r = m.moved(i * TREAD, y, LOFT * i / COUNT)
            r.box(0.0, 0.0, 0.458, 0.084, 0.098, 1.174, v.frame)
            r.box(0.0, 0.0, 0.072, 0.129, 0.17, 0.186, ALLOY)
            r.box(-0.049, 0.0, 0.634, 0.036, 0.06, 0.238, v.lamp)
        for height, size, ink in (
            (-0.08, 0.18, IRON),
            (0.134, 0.065, ALLOY),
            (0.503, 0.046, BRASS),
            (0.912, 0.052, v.lamp),
            (1.011, 0.089, ROSE),
        ):
            m.beam((0.0, y, height), (FLIGHT, y, LOFT + height), size, ink, n=6)


def _shelves(m, v, width, seed):
    from .stalls import folios

    # Tiny folio labels catch the warm shelf lighting. Keep books behind
    # the guard line of the gallery, away from both standing landings.
    n = max(1, int(width / 1.38))
    for j in range(n):
        p = m.moved((j - (n - 1) * 0.5) * width / n)
        p.box(
            0.0, 0.112, 1.211, width / n - 0.023, 0.26, 2.423, v.counter, True, cut=0.07
        )
        p.box(0.0, -0.012, 1.215, width / n - 0.146, 0.066, 2.183, INK)
        for i in range(4):
            q = p.moved(y=-0.161, z=0.423 + 0.468 * i)
            q.box(0.0, 0.0, -0.035, width / n - 0.066, 0.34, 0.07, v.counter)
            q.box(0.0, -0.145, -0.032, width / n - 0.06, 0.06, 0.051, BRASS)
            q.box(0.0, -0.093, -0.079, width / n - 0.17, 0.031, 0.029, HONEY)
            if (i + j + seed) % 3 != 0:
                folios(q.moved(-0.24, 0.014), seed + i + j)
            if (i + j + seed) % 3 != 1:
                folios(q.moved(0.254, 0.039), seed + 2 * i - j)
        p.solid(0.0, -0.161, 1.102, width / n - 0.082, 0.312, 2.209)


def build(m, h, v):
    x = first(h)
    top = x + FLIGHT
    a = h.width * 0.5 - 0.256
    y = STAIR_Y
    _landing(m, v, -a, a, FRONT, CUT)
    _landing(m, v, top, a, CUT, h.depth + 0.01)
    _flight(m.moved(x, y), v)
    _rail(m.moved(-a, FRONT + 0.064, LOFT), v, 2 * a)
    _rail(m.moved(-a, CUT - 0.077, LOFT), v, top + a + 0.015)
    p = m.moved(0.0, FRONT, LOFT)
    p.box(0.0, -0.011, -0.203, 2 * a + 0.061, 0.191, 0.244, v.counter)
    p.box(0.0, -0.097, -0.174, 2 * a, 0.05, 0.062, v.accent)
    p.box(0.0, -0.094, -0.227, 2 * a, 0.057, 0.035, v.lamp)
    # Tension rods carry the open frontage without columns through the route.
    for j in range(-2, 3):
        q = p.moved(j * a * 0.442, -0.024)
        q.beam((0.0, 0.0, -0.216), (0.0, 0.0, h.head - LOFT - 0.053), 0.053, BRASS, n=7)
        q.drum(0.0, 0.0, 0.121, 0.071, 0.071, 0.565, ALLOY, n=8)
        q.drum(0.0, 0.0, h.head - LOFT - 0.202, 0.097, 0.097, 0.304, DARK, n=8)
    _shelves(m.moved((a + top + 1.539) * 0.5, 5.717, LOFT), v, a - top - 1.95, h.seed)
    _rail(m.moved(top + 0.069, 5.791, LOFT, yaw=-90.0), v, 0.221)
    m.fixture(
        "plenum",
        (0.0, 2.32, LOFT - 0.442),
        (0.0, 0.0, -1.0),
        (3.21, 0.434),
        2492.0,
        4.767,
        v.tint,
    )
    m.fixture(
        "plenum",
        (0.0, 3.14, h.head - 0.413),
        (0.0, 0.0, -1.0),
        (2.966, 0.46),
        3123.0,
        4.852,
        v.tint,
    )
