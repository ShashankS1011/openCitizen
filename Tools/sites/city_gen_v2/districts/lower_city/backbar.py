"""Service walls within reach of a shopkeeper. All protrusions below the
head stay within the measured 25 cm service chase behind the counter."""

from __future__ import annotations
from math import cos, sin, tau
from random import Random
from ..crowns.saddle import (
    ALLOY,
    BRASS,
    BLUE,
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
from .cabinets import plant_cluster
from .operators import TEA, GAUGE, GROW, STORE, REPAIR, KITCHEN, ISSUE, FOLIO
from . import shelving


def _brewer(m, h, v, rng):
    w = 0.721 + rng.random() * 0.137
    r = m.moved(y=-0.137, z=h * 0.623)
    for j in range(3):
        s = r.moved(x=w * (j - 1))
        s.box(0.0, 0.02, 0.0, 0.519, 0.123, 1.017, ROSE, cut=0.058)
        for sign in (-1, 1):
            s.drum(0.201 * sign, 0.0, 0.0, 0.071, 0.073, 1.164, COPPER, n=10)
            s.drum(0.201 * sign, 0.0, -0.52, 0.085, 0.085, 0.04, BRASS, n=10)
        for i in range(5):
            s.box(
                0.0,
                -0.043,
                0.112 * i - 0.152,
                0.262,
                0.04,
                0.045,
                HONEY if i in (1, 3) else COPPER,
            )
        eye(s.moved(y=0.028, z=0.56), 0.401, 0.175, BRASS, 0.047)
        s.box(0.0, 0.024, -0.517, 0.303, 0.085, 0.183, INK)
        s.beam((0.0, 0.0, -0.48), (0.0, -0.065, -0.48), 0.076, ALLOY, n=8)
        s.beam((0.0, -0.065, -0.48), (0.0, -0.065, -0.639), 0.057, COPPER, n=7)
    r.box(0.0, 0.0, -0.775, 2.092, 0.191, 0.06, BRASS)
    r.box(0.0, -0.04, 0.371, 2.043, 0.084, 0.097, v.frame)
    for j in range(6):
        r.box((j - 2.5) * 0.323, -0.074, 0.371, 0.171, 0.046, 0.072, HONEY)


def _stove(m, h, v, rng):
    p = m.moved(y=-0.126, z=h * 0.552)
    p.box(0.0, 0.019, 0.07, 1.99, 0.136, 0.66, SPAR, cut=0.051)
    for j in range(14):
        p.box(
            (j - 6.5) * 0.132,
            -0.062,
            0.154,
            0.096,
            0.052,
            0.409,
            ALLOY if j % 3 else IRON,
        )
    p.box(0.0, -0.049, -0.166, 2.112, 0.092, 0.121, ALLOY)
    for j in range(9):
        p.beam(
            (0.192 * (j - 4), -0.082, -0.164),
            (0.192 * (j - 4), -0.107, -0.164),
            0.063,
            HONEY if j % 3 == 0 else DARK,
            n=8,
        )
    # Hammered canopy and a lower rail carrying the ladles.
    p.box(0.0, -0.015, 0.511, 2.156, 0.172, 0.207, IRON, cut=0.061)
    p.box(0.0, -0.077, 0.461, 1.891, 0.063, 0.087, BRASS)
    p.beam((-0.951, -0.091, 0.365), (0.964, -0.091, 0.365), 0.029, COPPER, n=7)
    for i in (-2, -1, 0, 1, 2):
        x = i * 0.342
        z = -rng.uniform(0.0, 0.097)
        p.beam((x, -0.091, 0.36), (x, -0.091, z), 0.023, ALLOY, n=6)
        p.beam((x, -0.079, z), (x, -0.106, z), 0.153, COPPER if i % 2 else DARK, n=10)
    for j in range(3):
        p.box(
            (j - 1) * 0.624, -0.014, -0.372, 0.584, 0.148, 0.222, v.counter, cut=0.044
        )


def _seedbank(m, h, v, rng):
    """Two irrigated growing bays with unequal shelf pitches.

    All troughs key through the service rails. Resolve the root first so
    produce can neither float above the rim nor cross the quarter-metre chase.
    """
    # Stop the cap 3 mm below the existing service chase.
    top = min(0.991 * h - 0.151, 3.071)
    for x in (-1.041, -0.266, 1.041):
        m.box(
            x, -0.112, (top + 0.181) * 0.5, 0.058, 0.133, top - 0.181, ALLOY, cut=0.019
        )
        m.box(
            x,
            -0.171,
            (top + 0.215) * 0.5,
            0.016,
            0.041,
            top - 0.344,
            BRASS if x < 0.0 else WHITE,
        )
    m.box(0.0, -0.123, 0.349, 2.077, 0.166, 0.393, v.frame, cut=0.063, segments=3)
    for i in (-1, 1):
        p = m.elevation(i * 0.472, -0.205, 0.345)
        p.plate(0.82, 0.249, 0.011, INK, 0.035)
        for j in range(7):
            p.box(
                (j - 3) * 0.097,
                0.0,
                0.014,
                0.054,
                0.186,
                0.015,
                ALLOY if j % 3 else COPPER,
            )
    for side, (lo, hi, rows) in enumerate(((-1.025, -0.289, 3), (-0.247, 1.017, 4))):
        middle = (lo + hi) * 0.5
        width = hi - lo
        pitch = (top - 0.514) / rows
        for j in range(rows):
            r = m.moved(x=middle, y=-0.15, z=0.514 + j * pitch)
            r.box(
                0.0,
                0.0,
                0.058,
                width,
                0.165,
                0.116,
                PEARL if side else v.counter,
                cut=0.029,
                segments=2,
            )
            r.box(0.0, 0.0, 0.116, width - 0.04, 0.146, 0.026, INK, cut=0.029)
            r.box(0.0, -0.08, 0.084, width - 0.032, 0.012, 0.013, COPPER)
            count = (3, 4, 3, 4)[j] if side else 2
            landing = (width - 0.028) / count
            for k in range(count):
                x = landing * (k - (count - 1) * 0.5 + rng.uniform(-0.069, 0.069))
                q = r.moved(x, -0.011, 0.123)
                q.drum(
                    0.0, 0.0, 0.011, 0.098, 0.059, 0.03, BRASS if j % 2 else ALLOY, n=10
                )
                q.drum(0.0, 0.0, 0.029, 0.084, 0.051, 0.018, q.wood, n=10)
                bud = (
                    (q.wine if side else q.linen)
                    if (k + j * 3 + side) % 4 == 0
                    else None
                )
                plant_cluster(
                    q.moved(z=0.034),
                    rng.randrange(737),
                    radius=landing * 0.44,
                    depth=0.068,
                    height=(pitch - 0.18) * rng.uniform(0.837, 1.0),
                    leaves=11,
                    flower=bud,
                )
            # The strip lights face down toward the leaf margins.
            r.box(
                0.0,
                -0.021,
                pitch - 0.019,
                width - 0.026,
                0.095,
                0.048,
                v.accent,
                cut=0.019,
            )
            r.box(
                0.0,
                -0.039,
                pitch - 0.044,
                width - 0.097,
                0.044,
                0.012,
                WHITE if side else HONEY,
            )
    m.box(0.0, -0.116, top + 0.039, 2.122, 0.175, 0.101, v.frame, cut=0.039, segments=3)
    m.box(0.0, -0.206, top + 0.049, 1.853, 0.013, 0.023, COPPER)


def _packets(m, h, v, rng):
    for i in range(4):
        for k in range(5):
            p = m.moved((i - 1.5) * 0.533, -0.128, (k + 0.75) * h * 0.162)
            p.box(
                0.0,
                0.023,
                0.0,
                0.496,
                0.134,
                h * 0.147,
                SPAR if (k + i) % 4 else v.frame,
                cut=0.043,
            )
            p.box(0.132, -0.057, 0.017, 0.131, 0.046, 0.219, INK)
            p.box(
                0.126,
                -0.083,
                0.062,
                0.076,
                0.023,
                0.042,
                (HONEY, ICE, ALLOY)[rng.randrange(3)],
            )
            p.box(
                -0.085, -0.058, 0.032, 0.217, 0.043, 0.072, PAINT if k == i else ALLOY
            )
            p.box(-0.085, -0.057, -0.03, 0.157, 0.049, 0.019, INK)


def _compressor(m, h, v, rng):
    for side in (-1, 1):
        e = m.moved(x=side * 0.683, y=-0.115, z=h * 0.51)
        for i in range(3):
            x = (i - 1) * 0.226
            e.drum(x, 0.0, 0.0, 0.089, 0.082, h * 0.836, (DARK, ALLOY, SPAR)[i], n=8)
            for j in (-1, 1):
                e.drum(
                    x,
                    0.0,
                    j * h * 0.272,
                    0.102,
                    0.099,
                    0.122,
                    PAINT if j * i == 1 else ALLOY,
                    n=8,
                )
        e.box(0.0, -0.026, 0.254, 0.713, 0.175, 0.238, SPAR, cut=0.078)
        for i in range(5):
            e.box((i - 2) * 0.124, -0.108, 0.277, 0.077, 0.022, 0.036, v.lamp)
    for i in range(3):
        z = h * (0.389 + i * 0.116)
        m.cable(
            [
                (-0.528, -0.199, z),
                (-0.331, -0.211, z),
                (-0.174, -0.209, z - 0.214),
                (0.126, -0.199, z - 0.194),
                (0.311, -0.151, z + 0.026),
                (0.538, -0.168, z - 0.031),
            ],
            0.033,
            (ALLOY, PAINT, INK)[i],
            n=6,
        )


def _suits(m, h, v, rng):
    r = m.moved(y=-0.102, z=h * 0.514)
    for i in (-1, 0, 1):
        p = r.moved(x=i * 0.667)
        p.box(0.0, 0.0, -0.042, 0.539, 0.071, h * 0.699, BLUE, cut=0.026)
        for sign in (-1.0, 1.0):
            p.box(sign * 0.232, 0.0, 0.0, 0.036, 0.073, h * 0.741, ICE)
            p.box(sign * 0.102, -0.027, -0.545, 0.172, 0.096, 0.617, SLATE)
            p.box(sign * 0.102, -0.064, -0.494, 0.137, 0.057, 0.196, PEARL)
        p.box(0.0, -0.039, 0.076, 0.353, 0.104, 0.698, DARK, cut=0.031)
        p.box(0.0, -0.069, 0.202, 0.366, 0.063, 0.244, PEARL, cut=0.029)
        p.box(0.0, -0.101, 0.196, 0.094, 0.016, 0.076, INK)
        p.box(0.0, -0.103, 0.221, 0.059, 0.024, 0.018, ICE)
        for k in range(3):
            p.box(0.0, -0.087, -0.046 - 0.061 * k, 0.291, 0.036, 0.031, ALLOY)
        p.beam((0.0, -0.024, 0.617), (0.0, -0.071, 0.617), 0.322, PEARL, n=12)
        p.beam((0.0, -0.066, 0.617), (0.0, -0.117, 0.617), 0.261, INK, n=12)
        p.box(0.0, -0.113, 0.612, 0.181, 0.024, 0.02, v.lamp)


def back(m, v, h, seed):
    if v.trade == GAUGE:
        shelving.memorial(m, v, 2.389, h, seed)
        return
    m.box(0.0, -0.026, h * 0.491, 2.389, 0.072, h - 0.095, v.frame, cut=0.031)
    m.box(0.0, -0.041, h * 0.51, 2.186, 0.069, h - 0.326, INK)
    m.solid(0.0, -0.127, h * 0.491, 2.368, 0.221, h - 0.117)
    if v.trade == FOLIO:
        for j in (-1, 1):
            x = 0.993 * j
            m.box(x, -0.126, h * 0.52, 0.054, 0.151, h * 0.802, BRASS)
            m.box(x, -0.198, h * 0.52, 0.026, 0.021, h * 0.751, HONEY)
        z = h * 0.578
        for j in range(42):
            t = tau * j / 42
            r = 0.71 + 0.119 * sin(t * 5.0)
            m.beam(
                (0.0, -0.117, z),
                (r * cos(t), -0.127, z + r * sin(t)),
                0.016,
                ALLOY if j % 7 else HONEY,
                n=5,
            )
            m.beam(
                (r * cos(t), -0.117, z + r * sin(t)),
                (r * cos(t), -0.149, z + r * sin(t)),
                0.064 if j % 3 else 0.091,
                BRASS,
                n=7,
            )
        m.beam((0.0, -0.068, z), (0.0, -0.21, z), 0.342, HONEY, n=20)
    else:
        {
            TEA: _brewer,
            KITCHEN: _stove,
            ISSUE: _suits,
            GROW: _seedbank,
            STORE: _packets,
            REPAIR: _compressor,
        }[v.trade](m, h, v, Random(seed))
