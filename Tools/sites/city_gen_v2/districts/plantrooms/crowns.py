"""Pressure tower service galleries. The folds and rain shelves run into
the existing lean instead of dropping freestanding walls onto the street.
"""

from __future__ import annotations


from ...urban_blocks.fabrication import GRATE
from ..footings.relief import rib
from .joints import channels, duct, sheathed


def _hood(p, w, d, paint, lit):
    """A rolled, tapered steel rain hood with two cantilever seats and a drip line."""
    # The long folded surface is a succession of transverse profiles.
    p.loft(
        [
            [
                (x, h, z)
                for h, z in (
                    (0.587, -0.011),
                    (1.188, -0.011),
                    (1.12, k - 0.22),
                    (0.962, k),
                    (0.822, k),
                    (0.697, k - 0.108),
                )
            ]
            for x, k in (
                (-w * 0.5, d - 0.322),
                (-w * 0.43, d),
                (0.29 * w, d),
                (0.388 * w, d - 0.032),
                (0.5 * w, d - 0.37),
            )
        ],
        p.graphite,
        True,
    )
    p.box(0.0, 0.809, d - 0.047, w * 0.687, 0.168, 0.129, paint, True, cut=0.042)
    p.box(0.0, 0.753, d + 0.018, w * 0.624, 0.062, 0.045, p.brass)
    p.box(0.0, 0.715, d - 0.122, w * 0.642, 0.103, 0.203, p.tire)
    p.box(0.0, 0.669, d - 0.144, w * 0.566, 0.034, 0.103, lit)
    for sign in (-1.0, 1.0):
        q = p.moved(x=sign * (w * 0.5 - 0.548), side=sign)
        q.box(0.0, 0.44, 0.111, 0.52, 0.815, 0.246, p.slate, True, cut=0.087)
        q.beam((0.0, 0.157, 0.096), (0.0, 0.836, d - 0.268), 0.155, p.weathered, depth=0.245, solid=True)
        q.beam((0.122, 0.187, 0.211), (0.122, 0.79, d - 0.335), 0.062, p.bronze, n=8)
        q.drum(0.0, 0.193, 0.243, 0.117, 0.117, 0.076, p.tire, 12)
        q.drum(0.0, 0.193, 0.299, 0.068, 0.068, 0.052, p.steel, 6)
        for j in range(5):
            x = -0.471 - j * 0.308
            q.beam((x, 0.566, 0.036), (x, 0.787, d - 0.211), 0.055, p.slate, depth=0.144)
    for j in (-1.0, 0.0, 1.0):
        a = p.moved(x=j * w * 0.224, y=0.67, z=d * 0.657)
        b = a.pitched(90.0)
        b.drum(0.0, 0.0, 0.006, 0.108, 0.108, 0.143, p.tire, 12)
        b.drum(0.0, 0.0, 0.073, 0.081, 0.081, 0.023, lit, 12)


def visor(p):
    _hood(p, 5.326, 1.576, p.bronze, p.warm)


def _duct_top(p, h, w, coat, signal):
    p.taper(
        0.0,
        h - 0.296,
        0.0,
        w,
        0.499,
        0.115,
        [(-0.01, 0.0), (0.41, 0.0), (0.83, 0.056), (0.882, 0.118)],
        coat,
        True,
        2,
    )
    p.box(0.0, h - 0.342, 0.87, w - 0.91, 0.125, 0.094, p.graphite)
    for sign in (-1.0, 1.0):
        p.box(sign * w * 0.318, h - 0.34, 0.917, w * 0.179, 0.056, 0.042, signal)
        for j in range(3):
            p.box(sign * (0.175 + j * 0.104), h - 0.34, 0.921, 0.049, 0.076, 0.043, p.bronze)


def hood(p):
    """A deep jet deflector. Fan-shaped plates splay about an inclined bearing,
    protecting an amber-glazed ribbon between two existing vent banks.
    """
    _hood(p, 5.352, 1.767, p.cobalt, p.warm)
    p.box(0.0, 3.677, 0.092, 4.79, 4.883, 0.211, p.tire, True, cut=0.243)
    for i in range(-4, 5):
        x = i * 0.463
        u = p.moved(x=x, y=1.814)
        u.box(0.0, 0.0, 0.228, 0.422, 1.098, 0.165, p.darkport, True, cut=0.071)
        u.box(0.0, 0.044, 0.316, 0.287, 0.902, 0.031, p.cobalt if i % 3 else p.slate, cut=0.027)
        u.box(0.0, 0.469, 0.34, 0.276, 0.061, 0.037, p.warm if i in (-3, -2, 2) else p.bronze)
        u.box(0.196, 0.033, 0.405, 0.065, 1.121, 0.254, p.graphite)
        r = u.moved(y=0.835)
        x1 = x * 0.158
        tip = 1.46 - 0.21 * abs(i * 0.5)
        rib(
            r,
            [
                (0.04, -x1, 0.217, 0.573),
                (0.483, -x1 * 0.63, 0.113, 0.97),
                (2.344, x1 * 0.134, 0.126, tip),
                (2.918, x1 * 0.34, 0.204, tip - 0.216),
                (3.119, x1 * 0.29, 0.23, 0.582),
            ],
            p.slate,
            back=0.134,
            solid=True,
        )
        r.beam((-x1 * 0.63, 0.483, 0.97), (x1 * 0.134, 2.344, tip), 0.049, p.brass)
        if i in (-3, 0, 3):
            r.box(-x1, 0.121, 0.658, 0.119, 0.067, 0.122, p.amber)
    p.box(0.0, 2.546, 0.296, 4.438, 0.201, 0.606, p.graphite, True, cut=0.066)
    p.box(0.0, 2.555, 0.585, 4.296, 0.073, 0.076, p.bronze)
    for j in range(11):
        p.box(0.0, 2.805 + j * 0.246, 0.219, 4.401, 0.11, 0.11, GRATE)
    for side in (-1.0, 1.0):
        q = p.moved(x=side * 2.361, side=side)
        rib(
            q,
            [
                (1.04, -0.092, 0.506, 0.44),
                (2.461, -0.181, 0.365, 0.648),
                (3.03, 0.0, 0.317, 0.707),
                (4.83, 0.067, 0.252, 0.91),
                (5.987, 0.035, 0.551, 0.421),
            ],
            p.cobalt,
            solid=True,
        )
    _duct_top(p, 6.489, 5.27, p.weathered, p.amber)


def stack(p):
    """Three independently jacketed downpipes inside a split return arch."""
    _hood(p, 5.347, 1.807, p.oxide, p.amber)
    p.box(0.0, 4.687, 0.106, 4.692, 7.208, 0.235, p.tire, True, cut=0.319)
    for hand in (-1.0, 1.0):
        q = p.moved(x=1.967 * hand, side=hand)
        rib(
            q,
            [
                (1.039, -0.158, 0.725, 0.684),
                (2.396, -0.033, 0.534, 0.834),
                (3.757, 0.346, 0.496, 0.697),
                (6.93, 0.38, 0.524, 1.324),
                (7.814, -0.485, 0.55, 1.313),
                (8.395, -1.139, 0.53, 0.62),
            ],
            p.weathered,
            solid=True,
        )
        q.beam((0.378, 3.75, 0.698), (0.38, 6.93, 1.33), 0.102, p.oxide, depth=0.144)
        for h in (3.221, 5.091, 6.961):
            q.box(-0.286, h, 0.338, 0.421, 0.466, 0.556, p.graphite, True, cut=0.074)
            q.drum(-0.286, h, 0.619, 0.141, 0.141, 0.074, p.bronze, 14)
        sheathed(
            q,
            [
                (0.15, 1.371, 0.061),
                (0.288, 1.815, 0.543),
                (0.269, 2.747, 0.621),
                (0.616, 3.802, 0.454),
                (0.608, 7.216, 0.505),
                (-0.342, 8.231, 0.521),
                (-0.342, 8.231, 0.211),
            ],
            0.101,
            p.orange if hand > 0 else p.steel,
            8,
        )
    for j in (-1, 0, 1):
        u = p.moved(x=j * 0.978)
        r = 0.296 if j else 0.438
        d = 0.612 if j else 0.88
        duct(u, (0.0, 1.197, d), (0.0, 8.272, d), r, p.bronze if j == 0 else p.slate)
        u.solid(0.0, 4.723, 0.5 * (d + r), r * 1.807, 6.979, d + r, cut=0.143)
        for y in (1.86, 3.141, 6.313, 7.797):
            u.box(0.0, y, d * 0.662, 2.19 * r, 0.155, d * 0.931, p.graphite, cut=0.047)
            u.along((0.0, y - 0.088, d), (0.0, y + 0.088, d)).drum(
                0.0, 0.0, 0.089, r * 1.177, r * 1.177, 0.168, p.steel, 14
            )
        u.box(0.0, 4.669, d + r, 0.111 if j else 0.213, 2.594, 0.081, p.tire, cut=0.039)
        u.box(
            0.0, 4.669, d + r + 0.047, 0.038 if j else 0.104, 2.203, 0.022, p.amber if not j else p.steel
        )
    _duct_top(p, 8.768, 5.037, p.graphite, p.warm)


def _portal(p, h, ink, lip):
    """Wide bearing seats for a full double-height industrial gallery."""
    p.taper(
        0.0,
        0.5 * h,
        0.0,
        11.615,
        h - 0.292,
        0.496,
        [(-0.012, 0.0), (0.176, 0.0), (0.237, 0.052)],
        p.tire,
        True,
    )
    channels(p, h - 0.018, 11.768, 0.889, 1.131, ink)
    _hood(p, 10.48, 1.966, lip, p.warm)
    _duct_top(p, h - 0.027, 11.232, p.graphite, p.amber)
    for sign in (-1.0, 1.0):
        q = p.moved(x=4.848 * sign)
        q.box(0.0, 0.509 * h, 0.37, 0.324, h - 1.771, 0.497, p.slate, True, cut=0.099)
        q.box(0.0, 0.529 * h, 0.619, 0.107, h - 2.863, 0.066, p.tire)
        q.box(0.0, 0.529 * h, 0.652, 0.046, h - 3.395, 0.052, p.brass)
        for j in range(3):
            q.box(0.0, 2.21 + j * (0.5 * h - 1.927), 0.647, 0.251, 0.198, 0.132, p.graphite, cut=0.047)


def drum(p):
    """A horizontally mounted, rolled pressure vessel with radial locking dogs."""
    _portal(p, 9.069, p.slate, p.oxide)
    centre = p.moved(-0.746, 4.848)
    centre.drum(0.0, 0.0, 0.342, 3.609, 3.609, 0.374, p.black, 44)
    centre.ring(0.0, 0.0, 0.321, 3.523, 3.523, 0.342, 0.667, p.graphite, 44)
    centre.ring(0.0, 0.0, 0.961, 3.352, 3.352, 0.089, 0.121, p.bronze, 44)
    centre.lathe(
        [(0.524, 2.847), (0.898, 2.847), (1.171, 2.693), (1.317, 2.305), (1.404, 1.356)], p.weathered, 44
    )
    centre.drum(0.0, 0.0, 0.805, 3.456, 3.456, 1.296, -1, 20, True)
    for j in range(12):
        q = centre.moved(yaw=30.0 * j + 7.0)
        q.box(0.0, 3.085, 0.792, 0.427, 0.776, 0.776, p.tire, cut=0.089)
        q.box(0.0, 3.069, 1.174, 0.281, 0.641, 0.098, p.slate, cut=0.062)
        q.drum(0.0, 3.121, 1.243, 0.094, 0.094, 0.069, p.steel, 8)
        if j % 3 == 1:
            q.box(0.0, 2.563, 1.21, 0.228, 0.663, 0.132, p.oxide, cut=0.067)
        else:
            q.box(0.0, 2.563, 1.182, 0.097, 0.695, 0.095, p.graphite)
    centre.ring(0.0, 0.0, 1.301, 2.238, 2.238, 0.153, 0.162, p.slate, 42)
    centre.ring(0.0, 0.0, 1.398, 2.061, 2.061, 0.037, 0.062, p.brass, 42)
    centre.drum(0.0, 0.0, 1.412, 1.847, 1.847, 0.16, p.darkport, 40)
    # The warm lines turn behind the ventilated shutter with no live lamp.
    for j in range(-6, 7):
        r = (1.738**2 - (j * 0.253) ** 2) ** 0.5
        centre.box(0.0, j * 0.253, 1.497, 2 * r, 0.075, 0.049, p.amber if j % 3 else p.orange)
        centre.moved(y=j * 0.253 + 0.087, z=1.52).pitched(38.0).box(
            0.0, 0.0, 0.016, 2.052 * r, 0.199, 0.086, p.graphite, cut=0.041
        )
    for j in range(3):
        a = centre.moved(yaw=j * 120.0 + 26.0)
        a.beam((0.0, 0.408, 1.776), (0.0, 2.791, 1.432), 0.186, p.steel, depth=0.226)
        a.box(0.0, 2.565, 1.352, 0.301, 0.434, 0.378, p.graphite, cut=0.085)
    centre.lathe([(1.467, 0.799), (1.819, 0.699), (1.916, 0.576), (2.106, 0.438)], p.oxide, 24)
    centre.drum(0.0, 0.0, 1.758, 0.633, 0.633, 0.690, -1, 12, True)
    centre.ring(0.0, 0.0, 2.077, 0.414, 0.414, 0.075, 0.086, p.brass, 24)
    centre.drum(0.0, 0.0, 2.112, 0.357, 0.357, 0.054, p.graphite, 24)
    # One-sided compressor drives keep the retainer clear of the access hinge.
    for j in range(2):
        x = 3.309 + j * 0.728
        duct(p, (x, 1.162, 0.756), (x, 8.527, 0.756), 0.294, p.bronze if j else p.slate)
        p.solid(x, 4.92, 0.598, 0.624, 7.364, 0.944, cut=0.043)
    for k in range(4):
        q = p.moved(x=3.652, y=1.781 + 2.067 * k)
        q.box(0.0, 0.0, 0.672, 1.563, 0.357, 0.924, p.graphite, True, cut=0.076)
        q.box(0.0, 0.0, 1.141, 1.183, 0.154, 0.081, p.trim, cut=0.041)
        q.box(0.258, 0.0, 1.188, 0.48, 0.051, 0.036, p.warm)


def branch(p):
    """Splayed supply and return lines on a deep, tapered spine."""
    _portal(p, 10.934, p.weathered, p.cobalt)
    rib(
        p,
        [
            (0.989, 0.0, 3.024, 0.954),
            (3.441, 0.0, 1.048, 1.124),
            (7.17, 0.0, 0.737, 1.417),
            (9.517, 0.0, 1.057, 1.122),
            (10.693, 0.0, 3.226, 0.569),
        ],
        p.slate,
        solid=True,
    )
    for j in range(13):
        p.box(0.0, 1.581 + j * 0.67, 0.351, 9.041, 0.223, 0.256, GRATE, cut=0.046)
    for hand in (-1.0, 1.0):
        q = p.moved(side=hand)
        metal = p.bronze if hand > 0 else p.cobalt
        for i in range(2):
            x = 1.203 + i * 1.218
            top = 3.096 + i
            h = 3.526 + (1 - i) * 1.331
            d = 1.207 - i * 0.279
            line = [
                (x, 1.045, 0.169),
                (x, 1.182, d - 0.159),
                (x, 1.627, d),
                (x, h - 0.526, d),
                (x + 0.16, h, d),
                (top - 0.214, h + 1.806, d),
                (top, h + 2.24, d),
                (top, 8.752 + i * 0.448, d),
                (top, 9.267 + i * 0.448, 0.856),
                (top, 9.601 + i * 0.41, 0.293),
            ]
            sheathed(q, line, 0.656 - i * 0.162, metal if not i else p.steel, 14)
            for x1, y1 in ((x, 1.994), (x, h - 0.637), (top, h + 2.862), (top, 8.614)):
                a = q.along((x1, y1 - 0.166, d), (x1, y1 + 0.166, d))
                a.drum(0.0, 0.0, 0.166, 0.424 - i * 0.082, 0.424 - i * 0.082, 0.281, p.graphite, 12)
                a.drum(
                    0.0,
                    0.0,
                    0.166,
                    0.427 - i * 0.082,
                    0.427 - i * 0.082,
                    0.105,
                    p.orange if not i else p.oxide,
                    12,
                )
                q.box(x1, y1, d * 0.558, 0.537, 0.166, d * 0.867, p.graphite, True)
            for a, b in zip(line[1:7], line[2:8]):
                q.beam(a, b, 0.689 - i * 0.159, -1, n=6, solid=True)
        q.beam((0.536, 6.169, 0.225), (3.333, 9.744, 0.764), 0.402, p.graphite, solid=True)
        q.beam((0.556, 6.025, 0.319), (3.57, 9.81, 0.941), 0.11, p.brass)
        q.box(2.311, 2.967, 1.317, 3.246, 0.348, 0.702, p.tire, True, cut=0.079)
        q.box(2.311, 2.967, 1.667, 2.895, 0.166, 0.107, metal)
        for x in (1.034, 1.86, 3.487):
            q.box(x, 2.967, 1.701, 0.116, 0.282, 0.125, p.weathered)
    p.box(0.0, 6.846, 1.367, 0.396, 3.215, 0.212, p.black, cut=0.141)
    p.box(0.0, 6.876, 1.472, 0.133, 2.916, 0.061, p.amber)
    p.taper(
        0.0,
        1.779,
        0.0,
        1.612,
        1.083,
        0.217,
        [(0.852, 0.0), (1.577, 0.043), (1.632, 0.09)],
        p.cobalt,
        True,
    )
    p.ring(0.0, 1.782, 1.597, 0.437, 0.437, 0.11, 0.205, p.slate, 24)
    p.drum(0.0, 1.782, 1.664, 0.315, 0.315, 0.121, p.darkport, 24)
    p.drum(0.0, 1.782, 1.724, 0.206, 0.206, 0.018, p.warm, 24)
