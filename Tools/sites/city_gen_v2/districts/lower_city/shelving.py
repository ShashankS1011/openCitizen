"""Fitted wall racks. A deep service bay can take side racks and a pair of
returning wings. In the most constrained court only the back lightbox fits."""

from __future__ import annotations

from math import sin, cos, tau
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
    WHITE,
)
from ..podia.portico.plan import ROSE
from ..streetgoods.hardware import eye
from .operators import TEA, GAUGE, GROW, STORE, REPAIR, KITCHEN, ISSUE, FOLIO
from . import stalls
from .addresses import LOFT

PREFIX = "ub49_vault_shelf_"


def stock(m, t, i, k):
    if t == TEA:
        if i == 3 and k == 0:
            stalls.kettle(m, BRASS)
        else:
            for j in range(3):
                h = 0.211 + 0.06 * ((j + i + k) % 3)
                r = m.moved(x=(j - 1) * 0.188)
                r.lathe(
                    [
                        (0.0, 0.056),
                        (0.026, 0.078),
                        (h - 0.054, 0.077),
                        (h - 0.016, 0.042),
                        (h, 0.04),
                    ],
                    (COPPER, SLATE, BLUE, ROSE)[(i + j * 3 + k) % 4],
                    10,
                )
                r.drum(0.0, 0.0, h, 0.048, 0.042, 0.024, BRASS, 10)
                r.box(0.0, -0.076, h * 0.462, 0.055, 0.015, 0.084, PEARL)
                r.box(0.0, -0.079, h * 0.469, 0.036, 0.018, 0.011, INK)
    elif t == GROW:
        stalls.pot(
            m.moved(x=-0.117), (PEARL, COPPER, BLUE)[(i + k) % 3], seed=4 * i + 2 * k
        )
        stalls.pot(m.moved(x=0.123), SPAR, seed=4 * i + 2 * k + 1)
    elif t == FOLIO:
        stalls.folios(m, 3 * i + k)
    elif t == STORE:
        stalls.case(m, (BLUE, SLATE, DARK, PEARL)[(i + k) % 4], PAINT)
    elif t == REPAIR:
        if i + k == 2:
            stalls.motor(m, ALLOY)
        elif i == 3:
            m.box(0.0, 0.0, 0.185, 0.482, 0.32, 0.371, SPAR, cut=0.055)
            for j in range(4):
                m.box(
                    0.0,
                    -0.16,
                    0.051 + j * 0.091,
                    0.433,
                    0.077,
                    0.057,
                    PAINT if j == k else DARK,
                )
        else:
            for j in range(3):
                r = m.moved(x=(j - 1) * 0.174)
                r.drum(0.0, 0.0, 0.117, 0.077, 0.077, 0.234, DARK if j else PAINT, n=8)
                r.drum(0.0, 0.0, 0.245, 0.081, 0.081, 0.041, ALLOY, n=8)
                r.drum(0.0, 0.0, 0.281, 0.033, 0.033, 0.049, IRON, n=8)
    elif t == GAUGE:
        if i == k:
            stalls.dial(m, ICE)
        else:
            u = m.moved(z=0.163)
            u.box(0.0, 0.0, 0.0, 0.51, 0.274, 0.327, SLATE, cut=0.061, segments=2)
            u.box(0.052, -0.129, 0.018, 0.314, 0.037, 0.223, INK)
            for j in range(6):
                x = (j - 2.5) * 0.042 + 0.051
                n = 0.01 + 0.122 * abs(sin(tau * (j + i) / (7.0 + k)))
                u.box(
                    x,
                    -0.152,
                    n * 0.5 - 0.06,
                    0.024,
                    0.013,
                    n,
                    ICE if (i + j) % 3 else HONEY,
                )
            for j in range(2):
                u.beam(
                    (-0.168, -0.131, 0.119 * j - 0.048),
                    (-0.168, -0.179, 0.119 * j - 0.048),
                    0.086,
                    ALLOY,
                    n=10,
                )
    elif t == ISSUE:
        if i % 2 == 1 or not k:
            stalls.helmet(m, (PEARL, BLUE, SPAR)[(i + k) % 3], (HONEY, ICE)[k])
        else:
            stalls.case(m, DARK, BRASS)
    elif t == KITCHEN:
        if i % 2 == 0:
            stalls.cups(m, True)
            m.drum(0.192, 0.0, 0.107, 0.061, 0.061, 0.213, COPPER, n=8)
        else:
            stalls.kettle(m, ALLOY if k else PEARL)


def casework(m, t):
    c, k, lamp = stalls.DESKS[t]
    m.box(0.0, -0.254, 0.239, 1.435, 0.517, 0.478, c, cut=0.056, segments=2)
    m.box(0.0, -0.046, 1.503, 1.37, 0.109, 2.106, INK)
    for sign in (-1.0, 1.0):
        r = m.moved(0.663 * sign, -0.259)
        r.box(0.0, 0.0, 1.422, 0.083, 0.447, 2.157, c)
        r.box(0.0, -0.217, 1.546, 0.065, 0.125, 1.947, k, cut=0.027)
        r.box(0.0, -0.276, 1.536, 0.033, 0.024, 1.721, lamp)
        r.box(-sign * 0.314, -0.237, 0.283, 0.591, 0.092, 0.294, SLATE, cut=0.044)
        r.box(-sign * 0.314, -0.289, 0.304, 0.282, 0.069, 0.055, ALLOY)
    for i in range(5):
        r = m.moved(y=-0.318, z=0.51 + i * 0.493)
        r.box(0.0, 0.0, -0.031, 1.376, 0.485, 0.063, c, cut=0.027)
        r.box(0.0, -0.232, -0.028, 1.373, 0.064, 0.041, k)
        if i:
            r.box(0.0, -0.184, -0.069, 1.257, 0.062, 0.027, lamp)
        if i < 4:
            for j in range(2):
                stock(r.moved(x=(j - 0.5) * 0.621, y=-0.007, z=-0.001), t, i, j)
    m.box(0.0, -0.278, 2.525, 1.435, 0.546, 0.137, DARK, cut=0.047)
    eye(m.moved(y=-0.551, z=2.484), 0.416, 0.083, k, 0.036)
    m.solid(0.0, -0.283, 1.298, 1.436, 0.604, 2.596)


def displays(q, v):
    """Reusable shelf, centre of back edge on local floor, yaw in degrees."""
    d = stalls.pos(q)
    x = 0 if not q.loft else d[0]
    width = q.width * 0.5
    left = -width + 0.531 if not q.loft else 0.69 - width * 0.01
    right = width - 0.531
    secondary = {
        TEA: FOLIO,
        REPAIR: STORE,
        GROW: TEA,
        ISSUE: STORE,
        KITCHEN: TEA,
        GAUGE: REPAIR,
        STORE: ISSUE,
        FOLIO: GAUGE,
    }
    # Align the returns alongside the back-of-house standing position.
    for sign, extent in ((-1, x - left), (1, right - x)):
        n = max(0, int((extent - 1.476) / 1.493))
        for i in range(n):
            yield v.trade, (x + sign * (2.242 + 1.494 * i), q.depth - 0.018, 0.0, 0.0)
    # The stairs occupy the left return of a loft. Stop a short rack ahead
    # of the gradient and leave a service gap on the working side of the desk.
    if q.width >= 5.41:
        count = 2 if q.depth > 5.5 else 1
        for side in (-1, 1):
            if q.loft and side < 0:
                continue
            for i in range(count):
                if i == 1 and q.width < 6.112:
                    continue
                trade = secondary[v.trade] if (i + side + q.seed) % 3 == 0 else v.trade
                yield (
                    trade,
                    (side * (width - 0.321), 2.383 + 1.642 * i, 0.0, -side * 90.0),
                )
    if q.loft:
        # Narrow end of the balcony, overlooked from the opposite landing.
        yield secondary[v.trade], (-width + 0.326, 2.325, LOFT, 90.0)


def memorial(m, v, width, height, seed):
    """Point of sale silhouette cut from a spun metal instrument surround."""
    d = height * 0.516
    m.box(0.0, -0.054, d, width, 0.109, height - 0.218, v.counter, cut=0.052)
    m.box(0.0, -0.113, d, width - 0.13, 0.047, height - 0.391, INK)
    radius = min(width * 0.382, height * 0.327)
    r = m.moved(y=-0.129, z=d + 0.145)
    for size, col in ((1.0, v.accent), (0.936, SPAR), (0.776, INK)):
        r.beam((0.0, 0.017, 0.0), (0.0, -0.027, 0.0), size * 2 * radius, col, n=24)
        r = r.moved(y=-0.019)
    for i in range(24):
        a = tau * i / 24.0
        q = r.moved(x=radius * 0.83 * sin(a), z=radius * 0.83 * cos(a))
        q.beam(
            (0.0, 0.023, 0.0),
            (0.0, -0.024, 0.0),
            0.041,
            v.lamp if i % 3 else ALLOY,
            n=6,
        )
    for i in range(3):
        a = tau * i / 3.0 + seed * 0.089
        dx = radius * sin(a)
        dz = radius * cos(a)
        r.beam(
            (dx * 0.083, -0.005, dz * 0.083),
            (dx * 0.606, -0.009, dz * 0.606),
            0.034,
            v.accent,
            n=6,
        )
        r.beam(
            (dx * 0.571, 0.027, dz * 0.571),
            (dx * 0.571, -0.019, dz * 0.571),
            0.125,
            v.lamp,
            n=9,
        )
    r.beam((0.0, 0.074, 0.0), (0.0, -0.031, 0.0), 0.201, v.lamp, n=12)
    for sign in (-1, 1):
        m.box(
            sign * (width * 0.5 - 0.098),
            -0.124,
            d,
            0.052,
            0.053,
            height - 0.318,
            v.accent,
        )
    m.solid(0.0, -0.103, d, width, 0.234, height - 0.212)
