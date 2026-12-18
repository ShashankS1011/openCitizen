"""Short outward-facing returns. Each leaves the host service hatch under
the left-hand grille, so the compact appliance remains maintainable.
"""

from __future__ import annotations
from math import sin
from random import Random

from .maintenance import braid
from .spanners import ledger, lanyard
from .tenter import drape, basket, roll, carton
from .nursery import hanging, herb_tub, frond


def bench(p, x, h, w, d):
    p.box(x, h, 0.0, w, 0.062, d + 0.169, p.woodgrain, cut=0.024)
    p.box(x, h + 0.022, 0.028, w - 0.029, 0.034, d + 0.143, p.timber, cut=0.011)
    for sign in (-1.0, 1.0):
        x0 = x + sign * (w * 0.5 - 0.117)
        p.beam((x0, h - 0.247, -0.061), (x0, h, 0.119), 0.039, p.woodgrain, n=6)
        p.box(x0, h - 0.115, -0.071, 0.052, 0.327, 0.109, p.graphite, cut=0.019)


def rig(p, x, h, w):
    for sign in (-1.0, 1.0):
        s = x + sign * (w * 0.5 - 0.073)
        p.box(s, h - 0.071, -0.046, 0.088, 0.287, 0.141, p.graphite, cut=0.031)
        p.beam((s, h - 0.169, -0.028), (s, h, 0.29), 0.024, p.brass, n=6)
        p.beam((s, h, 0.0), (s, h, 0.297), 0.031, p.woodgrain, n=6)
        p.drum(s, h, 0.308, 0.036, 0.036, 0.041, p.brass, 9)
    p.beam((x - 0.5 * w, h, 0.297), (x + 0.5 * w, h, 0.297), 0.037, p.woodgrain, n=7)


def draper(m):
    """Rolled sheets on a suspended rack, ready to trim."""
    a = m.moved(2.0, yaw=90.0).moved(3.0, side=-1.0)
    p = a.elevation()
    rig(p, 1.508, 3.128, 2.419)
    for i, (x, w, h, r) in enumerate(
        ((0.634, 0.385, 0.237, -0.087), (1.169, 0.548, 0.304, 0.041), (2.553, 0.315, 0.921, 0.039))
    ):
        drape(
            p.moved(x, 3.13, 0.301),
            w,
            h,
            (p.wine, p.indigo, p.wine)[i],
            1,
            seed=4.0 + i * 1.6,
            rake=r,
            batik=i == 2,
        )
    bench(p, 2.139, 0.747, 1.096, 0.341)
    basket(a.moved(2.407, -0.045, 0.784), 0.193, 0.304)
    q = a.moved(1.914, -0.082, 0.784)
    carton(q, 0.487, 0.301, 0.29, q.timber)
    for i in (0, 1, 2):
        a = q.moved(0.042 * sin(i * 3.63), 0.0, 0.316 + i * 0.072, yaw=6.0 * i - 4.0)
        a.box(0.0, 0.0, 0.0, 0.419, 0.228, 0.083, q.linen if i != 1 else q.wine, cut=0.024)
        a.box(0.134, 0.0, 0.0, 0.024, 0.239, 0.089, q.indigo, cut=0.011)
    # A pair of glassy pins strung into the wall, one bolt withdrawn.
    for x in (1.793, 2.431):
        p.box(x, 1.851, -0.036, 0.072, 0.837, 0.159, p.graphite, cut=0.026)
        p.drum(x, 1.73, 0.052, 0.039, 0.039, 0.093, p.brass, 9)
    for j, (h, r, col) in enumerate(((1.574, 0.113, p.linen), (1.877, 0.121, p.indigo))):
        p.beam((1.751, h, 0.031), (2.478, h, 0.031), 0.061, p.timber, n=6)
        q = p.moved(1.836, h, 0.034).moved(yaw=90.0).pitched(90.0)
        roll(q, 0.53, r, col, q.timber)


def repairman(m):
    """Borrowed cable ends and the supplier's shadow ledger."""
    a = m.moved(2.0, yaw=90.0)
    p = a.elevation()
    p.box(2.091, 1.326, -0.016, 1.061, 0.642, 0.143, p.graphite, cut=0.036)
    ledger(p.moved(2.089, 1.318, 0.05), missing=(0, 2, 3))
    bench(p, 2.082, 0.642, 1.147, 0.329)
    for i, (x, mat) in enumerate(((1.76, p.bronze), (2.046, p.steel), (2.381, p.tire))):
        q = a.moved(x, -0.0, 0.678, yaw=7.0 - i * 6)
        h = 0.231 + 0.027 * i
        q.drum(0.0, 0.0, h * 0.5, 0.103, 0.103, h, mat, 12)
        for s in (0.0, h):
            q.drum(0.0, 0.0, s, 0.134, 0.134, 0.019, p.graphite, 13)
            q.drum(0.0, 0.0, s, 0.059, 0.059, 0.046, p.steel, 11)
    p.box(2.481, 2.341, -0.011, 0.104, 0.419, 0.193, p.graphite, cut=0.016)
    p.drum(2.481, 2.471, 0.111, 0.063, 0.063, 0.062, p.bronze, 9)
    lanyard(p.moved(2.481, 2.436, 0.145, yaw=-4.0))
    braid(
        p,
        [
            (2.381, 0.953, 0.044),
            (2.06, 1.006, 0.364),
            (2.303, 2.348, 0.073),
            (2.469, 2.489, 0.163),
            (2.613, 2.616, 0.18),
            (2.593, 2.207, 0.173),
            (2.549, 1.703, 0.127),
        ],
        0.017,
        p.bronze,
        n=9,
    )


def shade_garden(m):
    """A trellis spreading around a sunny outward return."""
    a = m.moved(3.0, yaw=90.0)
    p = a.elevation()
    rig(p, 2.64, 3.211, 2.125)
    rng = Random(209)
    for x, h in ((1.684, 0.958), (2.58, 0.633), (3.319, 1.041)):
        hanging(a.moved(x, -0.293, 3.212), h, rng)
    bench(p, 2.736, 0.732, 1.943, 0.366)
    herb_tub(a.moved(2.719, -0.061, 0.769), 1.684, 0.266, 0.263, rng, spill=True)
    braid(
        p,
        [
            (1.693, 3.199, 0.286),
            (1.626, 2.139, 0.173),
            (2.389, 1.826, 0.192),
            (2.731, 1.869, 0.189),
            (3.346, 1.947, 0.249),
            (3.536, 2.118, 0.229),
            (3.393, 3.187, 0.299),
        ],
        0.034,
        p.timber,
        n=11,
    )
    for i in range(6):
        x = 1.962 + 0.279 * i
        p.beam((x, 0.929, 0.057), (x, 1.886, 0.191), 0.011, p.timber, n=5)
        for j in (0, 1, 2, 3):
            u = 0.34 + 0.183 * j
            q = p.moved(x, 0.929 + u * 0.957, 0.057 + u * 0.134, yaw=(-1.0) ** (i + j) * 94.0)
            frond(q, 0.145, 0.023, 0.089, 0.044, p.leaf if i % 3 else p.sage, -0.121)
    p.beam((1.827, 1.853, 0.19), (3.514, 1.853, 0.19), 0.027, p.timber, n=6)
