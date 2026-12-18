"""Boathouse roof at the public landing. Cross ribs are visible from the steps.

The rolled edge curls up to reveal a lit timber-inspired soffit. The two
halves are ventilated along a longitudinal slot with its own rain hood.
"""

from __future__ import annotations

import math
import numpy as np

from .metal import shell, plate, pin, bend, flank, skin


def loft_point(u, t, dz=0.0):
    """Camber across the waiting deck, reversed kick at both ends."""
    a = 1.0 - u * u
    s = math.sin(math.pi * t)
    x = u * (3.993 + 0.625 * s + 0.224 * t)
    y = -5.694 - 9.683 * t + a * (1.061 * (1.0 - t) ** 3 - 1.124 * t**3)
    z = (
        4.078
        + 0.51 * (1.0 - t)
        + 0.395 * t**5
        - 0.355 * s
        + a * (1.428 + a * (0.962 * (1.0 - t) ** 4 + 1.18 * t**4))
    )
    return np.array((x, y, z + dz))


def stave(m, u, z, span, height, material, start=0.0, end=1.0, n=18, **options):
    bend(m, [loft_point(u, t, z) for t in np.linspace(start, end, n + 1)], span, height, material, **options)


def rib(m, t, z, span, height, material, start=-1.0, end=1.0, n=24, **options):
    bend(
        m,
        [loft_point(u, t, z) for u in np.linspace(start, end, n + 1)],
        span,
        height,
        material,
        along=(0.0, 1.0, 0.0),
        **options,
    )


def panel(m, u0, u1, t0, t1, z, h, slot, n, mul, solid=False):
    skin(
        m,
        [[loft_point(x, t, z) for x in np.linspace(u0, u1, n + 1)] for t in np.linspace(t1, t0, mul + 1)],
        h,
        slot,
        solid,
    )


def plating(m):
    # Collision is over the original slab only, with the same profile.
    panel(m, -1.0, 1.0, 0.0, 1.0, -0.017, 0.146, -1, 12, 10, True)
    rib(m, -0.005, -0.54, 0.336, 0.142, m.bronze, cut=0.034)
    rib(m, -0.004, -0.24, 0.359, 0.478, m.hull, cut=0.053)
    rib(m, -0.012, -0.458, 0.283, 0.069, m.lit)
    rib(m, 1.005, -0.604, 0.319, 0.154, m.bronze, cut=0.031)
    rib(m, 1.007, -0.281, 0.356, 0.556, m.hull, cut=0.076)
    rib(m, 1.021, -0.324, 0.102, 0.166, m.graphite)
    for i in range(1, 8):
        t = i / 8.0
        deep = i in (1, 4, 7)
        z = -0.306 if deep else -0.231
        rib(m, t, z, 0.275 if deep else 0.165, 0.422 if deep else 0.227, m.slate, cut=0.035)
        rib(m, t, z - (0.207 if deep else 0.1), 0.196 if deep else 0.113, 0.088, m.bronze)
        if deep:
            for hand in (-1.0, 1.0):
                rib(m, t, z - 0.266, 0.096, 0.039, m.lit, 0.277 * hand, 0.647 * hand, n=7)
    for hand in (-1.0, 1.0):
        # Folded eaves and the longitudinal rain gutters.
        stave(m, hand, -0.197, 0.348, 0.454, m.graphite, start=-0.012, end=1.016, cut=0.052)
        stave(m, hand * 1.03, -0.112, 0.166, 0.24, m.hull, start=-0.008, end=1.012, cut=0.039)
        stave(m, hand * 1.047, -0.253, 0.107, 0.069, m.brass, cut=0.012)
        stave(m, hand * 0.104, -0.126, 0.144, 0.216, m.steel, cut=0.027)
        stave(m, hand * 0.114, 0.02, 0.079, 0.122, m.brass, cut=0.018)
        # Dark reveals along the transverse folds expose the cabin ribs.
        a, b = sorted((hand * 0.094, hand * 0.990))
        panel(m, a, b, 0.001, 0.999, -0.041, 0.112, m.graphite, 10, 16)
        for i in range(8):
            lo = (i + 0.023) / 8.0
            hi = (i + 0.977) / 8.0
            for left, right, slot in ((0.121, 0.33, m.hull), (0.34, 0.752, m.hull), (0.763, 0.982, m.cobalt)):
                u0, u1 = sorted((hand * left, hand * right))
                panel(m, u0, u1, lo, hi, 0.013, 0.087, slot, 4, 3)
            for u in (0.246, 0.727):
                stave(m, u * hand, -0.158, 0.138, 0.088, m.bronze, start=lo - 0.005, end=hi + 0.005, n=3)
            if i in (1, 2, 5, 6):
                for j in range(4):
                    t = (i + 0.26 + j * 0.157) / 8
                    rib(m, t, 0.028, 0.052, 0.065, m.steel, 0.825 * hand, 0.947 * hand, n=3)
    # The raised rain hood clears the shoulders of the opening.
    panel(m, -0.117, 0.117, -0.007, 1.008, 0.128, 0.134, m.slate, 6, 24)
    stave(m, 0.0, 0.171, 0.204, 0.173, m.brass, n=28, cut=0.027)


def leg(m, rear):
    """Two pairs of cast knees. The measured outer cheek carries the spindle."""
    y = -6.788 if rear else -13.917
    t = 0.113 if rear else 0.852
    centre = m.moved(4.285, y)
    d = 1.0 if rear else -1.0
    shell(
        centre,
        [
            (0.0, 0.0, 0.043, 0.90, 0.879, 0.117),
            (0.0, 0.0, 0.398, 0.921, 0.916, 0.145),
            (0.027, -0.048 * d, 0.781, 0.613, 0.552, 0.136),
            (0.09, 0.114 * d, 2.32, 0.439, 0.434, 0.083),
            (0.135, 0.192 * d, 2.708, 0.582, 0.648, 0.08),
        ],
        m.slate,
        True,
    )
    shell(
        centre, [(0.0, 0.0, 0.341, 0.971, 0.972, 0.133), (0.021, -0.031 * d, 0.572, 0.798, 0.793, 0.097)], m.bronze
    )
    shell(
        centre,
        [
            (0.249, -0.022 * d, 0.513, 0.318, 0.354, 0.077),
            (0.301, 0.143 * d, 2.34, 0.246, 0.261, 0.048),
            (0.325, 0.16 * d, 2.634, 0.39, 0.473, 0.047),
        ],
        m.hull,
    )
    # One brace lands in the longitudinal beam and the other reaches
    # back into the crown of a transverse arch.
    r = 0.125 if rear else 0.875
    a = np.array([4.392, y + 0.137 * d, 2.461])
    b = loft_point(0.972, t, -0.228)
    c = loft_point(0.657, r, -0.365)
    e = loft_point(1.0, t + d * 0.209, -0.204)
    for p, span, start in ((b, 0.474, 2.429), (c, 0.324, 2.26), (e, 0.344, 2.153)):
        foot = a.copy()
        foot[2] = start
        hinge = foot * 0.601 + p * 0.399 + np.array([0.118, -0.042 * d, 0.26])
        bend(
            m,
            [foot, hinge, p],
            span,
            0.347,
            m.graphite,
            cut=0.039,
            solid=True,
            along=(0, 1.0, 0) if p is c else (1.0, 0.0, 0.0),
        )
    outer = m.section(4.481, y, 2.61)
    pin(outer, 0.148 * d, 0.0, 0.219, 0.314)
    for dx in (-1.0, 1.0):
        centre.box(0.054, dx * 0.228, 1.767, 0.19, 0.108, 0.919, m.steel, cut=0.033)
        centre.box(0.041, dx * 0.286, 1.771, 0.079, 0.044, 0.741, m.lit, cut=0.011)


def cove(m):
    # A secondary inspection lamp sits between the ribs at the head of
    # each knee. The hand access plate and the driver share the same case.
    for t in (0.221, 0.772):
        slot = loft_point(0.763, t, -0.199)
        p = m.moved(*slot)
        p.drum(0, 0, -0.091, 0.154, 0.154, 0.261, m.slate, n=14)
        p.drum(0, 0, -0.217, 0.183, 0.183, 0.074, m.brass, n=14)
        p.drum(0, 0, -0.267, 0.126, 0.126, 0.069, m.lit, n=14)
    for i in range(8):
        # Longitudinal shadow seams give each bay a cut-to-fit soffit.
        a, b = (i + 0.023) / 8, (i + 0.977) / 8
        for u in (0.808, 0.874, 0.94):
            stave(m, u, -0.151, 0.121, 0.072, m.cobalt, start=a, end=b, n=4)
        if i in (2, 5):
            for u in (0.303, 0.66):
                stave(m, u, -0.208, 0.096, 0.083, m.graphite, start=a, end=b, n=4)
                stave(m, u, -0.246, 0.058, 0.025, m.lit, start=a + 0.018, end=b - 0.018, n=4)
    # Paired clips close the joint in the exposed gutter.
    for j in range(5):
        t = (j + 0.29) / 5
        q = loft_point(1.032, t, -0.144)
        c = m.moved(*q)
        c.box(0.016, 0.0, -0.096, 0.181, 0.131, 0.375, m.graphite, cut=0.027)
        pin(c.section(), 0.0, -0.045, 0.122, 0.069, m.bronze)


def compass(m):
    """An inlaid bearing star facing the approach, hung from an open fork."""
    centre = m.elevation(0.0, -16.388, 6.217)
    centre.ring(0.0, 0.0, 0.0, 0.663, 0.663, 0.176, 0.347, m.graphite, 28)
    centre.ring(0.0, 0.0, 0.184, 0.684, 0.684, 0.077, 0.086, m.brass, 28)
    centre.ring(0.0, 0.0, 0.216, 0.578, 0.578, 0.041, 0.076, m.lit, 28)
    centre.drum(0.0, 0.0, 0.198, 0.211, 0.211, 0.239, m.steel, n=16)
    for i in range(8):
        blade = centre.moved(yaw=i * 45.0)
        tip = 0.633 if i % 2 == 0 else 0.494
        plate(blade, [(0.157, -0.053), (tip, 0.0), (0.161, 0.062)], 0.041, 0.173, m.bronze)
    centre.drum(0.0, 0.0, 0.34, 0.111, 0.111, 0.094, m.brass, n=12)
    # Underside lamp at the back of the shield.
    centre.ring(0.0, 0.0, -0.149, 0.594, 0.594, 0.071, 0.073, m.brass, 28)
    for side in flank(m):
        side.beam((0.319, -16.338, 6.053), loft_point(0.434, 1.0, -0.413), 0.131, m.graphite, depth=0.179)


def build(m):
    plating(m)
    # A short inspection bar on the inboard edge lights the actual steps.
    bar = m.moved(*loft_point(0.0, -0.012, -0.611))
    bar.box(0.0, 0.0, -0.036, 1.561, 0.329, 0.248, m.graphite, cut=0.073)
    bar.box(0.0, 0.0, -0.161, 1.316, 0.202, 0.078, m.lit, cut=0.064)
    for side in flank(m):
        cove(side)
        leg(side, True)
        leg(side, False)
    compass(m)
