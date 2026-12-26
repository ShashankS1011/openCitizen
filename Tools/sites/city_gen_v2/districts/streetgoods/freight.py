"""Interchangeable payloads for the common 2.2 metre dock tug.

The drawbar is at +X. Keep lashing points clear of the folding lever and
put hose couplers and service tools on the pedestrian side of the frame.
"""

from math import cos, sin, tau
from ...nightlane.metal import cubic
from . import carts
from .hardware import eye


def cable(m):
    carts.loaded(m, _drum)


def _drum(q):
    # A reel turns about Y. A single helix carries the loose end to the fairlead.
    c = q.moved(-0.22, 0, 0.989)
    c.elevation().drum(0, 0, 0, 0.325, 0.325, 0.732, q.tire, 22)
    c.elevation().drum(0, 0, 0, 0.458, 0.458, 0.815, -1, 10, True)
    c.solid(0, 0, -0.278, 1.03, 0.893, 0.554, cut=0.09)
    for side in (-1, 1):
        f = c.moved(yaw=0 if side == 1 else 180)
        plate = f.elevation(0, -0.328, 0)
        plate.lathe(
            [
                (-0.042, 0.413),
                (-0.016, 0.466),
                (0.009, 0.473),
                (0.032, 0.442),
                (0.038, 0.385),
            ],
            q.red,
            20,
        )
        plate.ring(0, 0, 0.035, 0.442, 0.442, 0.035, 0.041, q.steel, 20)
        plate.drum(0, 0, 0.063, 0.236, 0.236, 0.062, q.tire, 16)
        for i in range(8):
            r = plate.moved(yaw=45 * i)
            r.box(0.298, 0, 0.045, 0.214, 0.072, 0.052, q.graphite, cut=0.018)
            r.drum(0.35, 0, 0.074, 0.021, 0.021, 0.012, q.steel, 6)
        # Two pin bearings tied into a pair of A-frames.
        f.box(0, -0.425, -0.514, 1.112, 0.109, 0.079, q.graphite, cut=0.021)
        for x in (-0.428, 0.428):
            f.beam((x, -0.427, -0.52), (0, -0.427, 0.026), 0.097, q.orange, n=6)
        plate.drum(0, 0, 0.109, 0.155, 0.155, 0.105, q.graphite, 12)
        plate.drum(0, 0, 0.163, 0.102, 0.102, 0.044, q.steel, 12)
        plate.drum(0, 0, 0.187, 0.065, 0.065, 0.023, q.orange, 6)
    line = []
    for j in range(10 * 15 + 1):
        a = tau * j / 15 + 1.26
        line.append((0.351 * sin(a), 0.268 - 0.536 * j / 150, 0.351 * cos(a)))
    c.cable(line, 0.054, q.orange, n=5)
    c.cable(
        cubic(
            line[-1],
            (0.508, -0.266, -0.232),
            (0.51, -0.32, -0.403),
            (0.675, -0.302, -0.391),
            8,
        ),
        0.048,
        q.orange,
        n=6,
    )
    c.box(0.706, 0, -0.445, 0.24, 0.68, 0.194, q.blue, cut=0.047)
    for i in (-1, 1):
        face = c.elevation(0.711, -0.337 * i, -0.44)
        face.drum(0, 0, 0, 0.065, 0.065, 0.072, q.graphite, 10)
        face.drum(0, 0, 0, 0.037, 0.037, 0.081, q.arc, 8)
    c.solid(0.703, 0, -0.452, 0.24, 0.678, 0.195, cut=0.05)


def oxygen(m):
    carts.loaded(m, _bank)


def _bank(q):
    # Removable bottle cage, two rows of four. Each valve has its own pressure
    # line, shutoff cap and short flexible tail into the overhead manifold.
    c = q.moved(-0.131, 0, 0.449)
    c.box(0.0, 0, 0.043, 1.556, 0.848, 0.107, q.graphite, cut=0.044)
    c.solid(0, 0, 0.532, 1.517, 0.85, 1.098, cut=0.063)
    for side in (0, 180):
        f = c.moved(yaw=side)
        x0 = 0.704
        for x in (-x0, x0):
            f.box(x, -0.388, 0.53, 0.073, 0.073, 0.955, q.steel, cut=0.011)
        for z in (0.155, 0.642):
            f.box(0, -0.397, z, 1.423, 0.048, 0.067, q.steel)
            f.box(0.702, 0, z, 0.048, 0.797, 0.067, q.steel)
            f.box(0.0, -0.424, z, 0.354, 0.018, 0.055, q.orange)
        f.beam((0.702, -0.384, 0.994), (0.702, 0.384, 0.994), 0.068, q.steel, n=8)
        f.beam((0.719, -0.063, 0.984), (-0.719, -0.063, 0.984), 0.092, q.graphite, n=8)
        for j, x in enumerate((-0.507, -0.171, 0.167, 0.504)):
            r = f.moved(x, -0.22, 0.086)
            r.lathe(
                [
                    (-0.011, 0.126),
                    (0.02, 0.152),
                    (0.565, 0.152),
                    (0.629, 0.135),
                    (0.699, 0.056),
                ],
                q.red if j == 2 else q.hull,
                12,
            )
            r.drum(0, 0, 0.04, 0.16, 0.16, 0.071, q.tire, 12)
            r.drum(0, 0, 0.442, 0.154, 0.154, 0.07, q.orange if j == 2 else q.blue, 12)
            r.drum(0, 0, 0.703, 0.065, 0.065, 0.104, q.steel, 10)
            r.drum(0, 0, 0.772, 0.087, 0.087, 0.04, q.tire, 10)
            r.box(0, 0, 0.793, 0.101, 0.041, 0.022, q.arc)
            r.cable(
                cubic(
                    (0, 0.049, 0.715),
                    (0, 0.202, 0.72),
                    (0.07, 0.204, 0.883),
                    (0.07, 0.16, 0.888),
                    5,
                ),
                0.036,
                q.graphite,
                6,
            )
        for x in (-0.576, 0.576):
            r = f.moved(x, -0.037, 1)
            r.drum(0, 0, 0.004, 0.065, 0.065, 0.093, q.steel, 10)
            r.drum(0, 0, 0.066, 0.081, 0.081, 0.047, q.orange, 10)
        f.box(0.648, 0, 0.962, 0.048, 0.117, 0.11, q.graphite)


def courier(m):
    carts.loaded(m, _load)


def _load(q):
    # Independent mag-clamps hold two different size instrument trunks.
    for x, w, h, skin in ((-0.595, 0.72, 0.963, q.blue), (0.195, 0.773, 0.563, q.hull)):
        c = q.moved(x, 0, 0.449)
        c.taper(
            0,
            0,
            0,
            w,
            0.852,
            0.105,
            [(-0.01, 0.032), (0.055, 0), (h - 0.109, 0), (h - 0.064, 0.033)],
            skin,
            n=2,
        )
        c.box(
            0, 0, h - 0.093, w + 0.017, 0.868, 0.106, q.graphite, cut=0.094, segments=2
        )
        c.box(0, 0, h - 0.033, w, 0.852, 0.077, skin, cut=0.103, segments=3)
        c.solid(0, 0, h / 2 - 0.004, w, 0.845, h + 0.008, cut=0.104)
        for side in (0, 180):
            a = c.moved(yaw=side)
            a.box(0, -0.423, h * 0.5, 0.294, 0.035, 0.197, q.graphite, cut=0.013)
            eye(a.elevation(0, -0.442, h * 0.5), 0.167, 0.058, q.steel)
            a.box(0, -0.429, h * 0.346, 0.153, 0.021, 0.029, q.arc)
            for i in (-1, 1):
                u = a.moved(w * 0.286 * i)
                u.box(0, -0.433, h * 0.5, 0.065, 0.034, h - 0.027, q.tire)
                u.box(0, -0.453, h - 0.129, 0.082, 0.066, 0.153, q.orange, cut=0.014)
                u.box(0, -0.486, h - 0.126, 0.056, 0.021, 0.092, q.steel)
                u.box(0, -0.218, h + 0.008, 0.067, 0.441, 0.027, q.tire)
            a.box(0.0, -0.445, 0.075, w - 0.114, 0.093, 0.076, q.graphite, cut=0.018)
    e = q.moved(0.2, -0.025, 1.019, yaw=-4)
    e.taper(
        0,
        0,
        0,
        0.525,
        0.703,
        0.063,
        [(-0.007, 0.03), (0.02, 0), (0.252, 0), (0.279, 0.028)],
        q.tire,
        n=3,
    )
    for y in (-0.226, 0.226):
        e.box(0, y, 0.136, 0.541, 0.083, 0.299, q.orange, cut=0.014)
    e.solid(0, 0, 0.13, 0.534, 0.698, 0.31, cut=0.073)
    eye(e.elevation(0, -0.346, 0.149), 0.193, 0.038, q.steel)


ROLE = "haul"
CATALOGUE = ("cable", "oxygen", "courier")
