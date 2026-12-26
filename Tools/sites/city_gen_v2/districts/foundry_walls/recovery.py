"""Folded heat-recovery hoods and valve connections over the public court."""

from __future__ import annotations

from ..footings.relief import rib
from .plant import coupling, louvres, rotor


def eaves(p, metal, lit, sense):
    """Drain back to a header above the lower equipment line."""
    h = 0.497 if sense else 0.648
    p.box(0.0, 0.131, 0.102, 6.10, 0.234, 0.223, p.graphite, True, cut=0.028)
    p.box(0.0, 0.106, 0.269, 6.046, 0.128, 0.164, p.slate)
    p.box(0.0, 0.081, 0.348, 5.954, 0.031, 0.012, p.bronze)
    p.box(0.0, 4.073, 0.124, 6.035, 0.448, 0.265, p.graphite, True, cut=0.059)
    q = p.moved(y=4.182)
    q.taper(0.0, 0.0, 0.0, 6.11, 0.253, 0.087, [(-0.012, 0.0), (h - 0.036, 0.0), (h, 0.028)], metal, True, 1)
    q.box(0.0, -0.082, h - 0.003, 5.241, 0.068, 0.059, p.bronze)
    q.box(0.0, -0.158, h - 0.074, 4.672, 0.096, 0.155, p.tire)
    for side in (-1.0, 1.0):
        q.box(1.129 * side, -0.182, h + 0.004, 1.69, 0.038, 0.019, lit)
        u = p.moved(side * 2.812)
        rib(
            u,
            [
                (0.175, 0.0, 0.369, 0.224),
                (0.662, 0.03 * side, 0.295, 0.416),
                (3.276, 0.03 * side, 0.244, 0.396),
                (3.922, 0.0, 0.471, h - 0.018),
                (4.128, 0.0, 0.472, h - 0.002),
            ],
            p.slate,
            solid=True,
        )
        u.box(0.0, 1.899, 0.398, 0.086, 2.252, 0.086, metal)
        u.box(0.0, 2.322, 0.438, 0.048, 0.991, 0.028, p.bronze)
        u.box(0.0, 3.719, h - 0.017, 0.236, 0.148, 0.093, p.graphite, cut=0.032)
        u.drum(0.0, 3.716, h + 0.038, 0.047, 0.047, 0.051, p.steel, 8)


def hang(p, w, y, h, metal):
    """A sloping visor folded onto the back wall with a shadow gap."""
    q = p.moved(y=y)
    q.taper(
        0.0,
        0.0,
        0.0,
        w,
        h,
        0.104,
        [(-0.011, 0.0), (0.39, 0.012), (0.814, 0.059), (0.862, 0.095)],
        metal,
        True,
        1,
    )
    q.box(0.0, -0.014, 0.852, w - 0.453, 0.072, 0.051, p.graphite)
    q.box(0.0, -0.014, 0.881, w - 0.734, 0.038, 0.019, p.bronze)
    for s in (-1.0, 1.0):
        a = q.moved(x=s * (0.5 * w - 0.338))
        a.beam((0.0, -0.466, 0.042), (0.0, -0.054, 0.692), 0.122, p.graphite, depth=0.161, solid=True)
        a.box(0.0, -0.426, 0.068, 0.24, 0.331, 0.16, p.slate, cut=0.037)


def shutters(p, metal, lit):
    """A bank of radial sun baffles on real upper and lower chord bearings."""
    p.box(0.0, 1.869, 0.053, 5.022, 2.892, 0.117, p.graphite, True, cut=0.12)
    top = 3.479
    hang(p, 5.28, top, 0.396, metal)
    p.box(0.0, 0.598, 0.246, 5.034, 0.247, 0.512, p.slate, True, cut=0.055)
    n = 11
    for i in range(n):
        x = (i - 5) * 0.445
        h = 2.26 - 0.09 * (i % 3)
        q = p.moved(x, 0.677)
        # The toe is cast as one piece with the blade. Its depth reduces
        # at the outer ends, following the splay of the lintel.
        e = 0.69 - 0.035 * abs(i - 5)
        rib(
            q,
            [
                (-0.076, 0.0, 0.259, 0.299),
                (0.312, 0.059, 0.224, e),
                (h - 0.176, 0.053, 0.177, e + 0.056),
                (h + 0.202, -0.026, 0.282, 0.341),
            ],
            metal if i % 3 else p.slate,
            0.066,
            solid=True,
        )
        q.beam(
            (0.059, 0.354, e),
            (0.055, h - 0.218, e + 0.055),
            0.036,
            lit if i in (1, 9) else p.bronze,
            depth=0.039,
        )
    for side in (-1, 1):
        p.box(1.392 * side, 0.593, 0.498, 1.646, 0.109, 0.043, p.black)


def drum(p, metal, lit):
    """Suspended round air return with a dewatering connection on one side."""
    p.box(-0.594, 1.814, 0.036, 3.12, 3.026, 0.097, p.slate, cut=0.238)
    rotor(p.moved(-0.595, 1.812, z=0.071), 1.353, metal, lit)
    hang(p, 5.222, 3.563, 0.368, p.slate)
    # Keep the vertical supply and the axial outlet visually distinct.
    for j in range(3):
        x = 1.409 + j * 0.305
        p.beam((x, 0.374, 0.218), (x, 3.38, 0.218), 0.227, p.bronze if j == 1 else p.steel, n=10)
    for y in (0.39, 1.41, 3.19):
        p.box(1.715, y, 0.179, 1.079, 0.143, 0.382, p.slate, cut=0.057)
        p.box(1.71, y, 0.367, 0.823, 0.068, 0.022, metal)
    p.solid(1.705, 1.766, 0.175, 1.114, 2.998, 0.378, cut=0.066)
    p.box(-0.549, 3.357, 0.14, 3.279, 0.136, 0.292, p.graphite, cut=0.059)


def condenser(p, metal, lit):
    """Stacked condenser with offset capture vanes and a common exhaust header."""
    hang(p, 5.29, 3.351, 0.392, metal)
    for j in (0, 1):
        q = p.moved(x=0.937, y=1.056 + 1.319 * j)
        louvres(q, 2.898, 1.249, metal, lit if not j else p.bronze)
    p.box(-1.626, 1.728, 0.058, 1.68, 2.643, 0.137, p.black, True, cut=0.132)
    for j in range(4):
        q = p.moved(x=-2.184 + 0.368 * j)
        rib(
            q,
            [
                (0.46, 0.0, 0.284, 0.204),
                (0.63, 0.0, 0.269, 0.382),
                (2.41, 0.0, 0.224, 0.524),
                (2.814, 0.0, 0.292, 0.151),
            ],
            p.slate,
            0.093,
            solid=True,
        )
        q.beam((0.0, 0.681, 0.383), (0.0, 2.398, 0.523), 0.052, metal, depth=0.041)
    p.box(-1.638, 0.486, 0.151, 1.644, 0.14, 0.318, p.bronze, True)


def steelwork(p, metal, lit):
    """Paired insulated runs sweep from an inlet foot into the high chase."""
    p.box(-1.442, 1.529, 0.032, 1.802, 2.387, 0.076, p.graphite, True, cut=0.132)
    p.box(1.958, 2.79, 0.198, 0.587, 1.644, 0.414, p.graphite, True, cut=0.097)
    for j in range(3):
        x = -1.122 - 0.338 * j
        y = 2.24 + j * 0.366
        z = 0.323
        metalj = (p.slate, p.bronze, metal)[j]
        p.cable(
            [
                (x, 0.339, z),
                (x, y - 0.428, z),
                (x + 0.041, y - 0.231, z),
                (x + 0.144, y - 0.1, z),
                (x + 0.271, y - 0.026, z),
                (x + 0.455, y, z),
                (1.544, y, z),
                (1.737, y, 0.244),
            ],
            0.255,
            metalj,
            12,
        )
        coupling(p, (x, 0.836, z), (x, 1.019, z), 0.255, p.steel)
        coupling(p, (1.062, y, z), (1.239, y, z), 0.255, p.graphite)
    p.box(-1.458, 0.422, 0.23, 1.48, 0.293, 0.476, p.slate, True, cut=0.053)
    p.solid(-1.472, 1.517, 0.229, 1.166, 2.416, 0.482)
    p.solid(0.398, 2.619, 0.225, 2.884, 1.086, 0.474, cut=0.072)
    # Load straps on the horizontal runs hold their lower housing clear.
    p.box(0.512, 2.59, 0.243, 0.186, 1.31, 0.506, p.slate, True, cut=0.035)
    p.box(0.512, 2.58, 0.496, 0.077, 1.091, 0.04, metal)
    louvres(p.moved(0.743, 1.221), 3.018, 1.385, p.armour, lit)
    p.box(1.957, 2.773, 0.416, 0.139, 1.163, 0.054, p.bronze)


def governor(p, side):
    """Keep the original handwheel and the live shutter above it exposed.

    The wheel guard and the surrounding hood are hollow. The existing stem,
    shutter, panel edges and the old outermost spokes are kept in the clear.
    The through-wall supply and bypass return into flanges outside both holes.
    """
    p = p.moved(side=side)
    a = p.moved(1.92, 1.118)
    a.ring(0.0, 0.0, 0.045, 0.591, 0.591, 0.102, 0.111, p.graphite, 28, True)
    a.ring(0.0, 0.0, 0.108, 0.579, 0.579, 0.039, 0.042, p.bronze, 28)
    for i in range(8):
        q = a.moved(yaw=i * 45.0)
        q.drum(0.0, 0.54, 0.132, 0.029, 0.029, 0.037, p.steel, 6)
    # Mask the edges of the old recessed shutter with a returned rim.
    q = p.moved(-0.851, 2.346)
    q.rim(0.0, 0.0, -0.008, 1.788, 0.973, 0.124, 0.12, 0.132, p.slate, 1)
    q.rim(0.0, 0.0, 0.119, 1.671, 0.856, 0.029, 0.066, 0.028, p.bronze, 1)
    for u in (-1.637, -0.067):
        p.solid(u, 2.346, 0.061, 0.122, 0.926, 0.142)
    for y in (1.92, 2.772):
        p.solid(-0.851, y, 0.061, 1.669, 0.107, 0.142)
    p.box(-0.85, 2.893, 0.177, 1.917, 0.166, 0.368, p.armour, True, cut=0.056)
    p.box(-0.85, 2.85, 0.365, 1.513, 0.038, 0.024, p.warm)
    # The three clipped lines enter the same lower header as the valve.
    p.box(-1.203, 0.889, 0.056, 2.826, 0.91, 0.137, p.graphite, cut=0.074)
    for j in range(3):
        x = 0.847 + 0.166 * j
        y = 0.701 + 0.182 * j
        p.cable(
            [
                (-2.322, y, 0.101),
                (-2.086, y, 0.219),
                (-1.881, y, 0.219),
                (x - 0.296, y, 0.219),
                (x - 0.113, y + 0.051, 0.219),
                (x, y + 0.21, 0.219),
                (x, 2.884, 0.219),
                (x, 3.018, 0.099),
            ],
            0.116,
            p.steel if j != 1 else p.bronze,
            9,
        )
        coupling(p, (-1.806, y, 0.219), (-1.704, y, 0.219), 0.116, p.graphite)
    p.box(-2.262, 0.885, 0.151, 0.277, 0.739, 0.326, p.slate, cut=0.044)
    p.box(0.976, 3.001, 0.154, 0.816, 0.329, 0.33, p.slate, True, cut=0.072)
    p.solid(0.986, 1.883, 0.144, 0.573, 2.598, 0.299)
    p.solid(-0.772, 0.896, 0.137, 3.302, 0.715, 0.294)
    p.box(0.219, 0.896, 0.144, 0.137, 0.767, 0.313, p.slate, cut=0.042)
    p.box(1.993, 2.59, 0.083, 0.689, 1.34, 0.182, p.slate, True, cut=0.096)
    for j in range(7):
        p.box(1.993, 2.112 + j * 0.148, 0.189, 0.528, 0.066, 0.113, p.graphite)
    p.box(-0.14, 3.541, 0.12, 3.707, 0.428, 0.258, p.graphite, True, cut=0.072)
    p.box(-0.484, 3.541, 0.251, 2.88, 0.071, 0.034, p.bronze)


def plant(p, k):
    metal = (p.slate, p.armour, p.weathered, p.armour, p.oxide, p.oxide)[k]
    lit = p.warm if k % 3 else p.honey
    eaves(p, metal, lit, k % 2)
    if k >= 4:
        governor(p, 1 if k == 4 else -1)
    else:
        (shutters, drum, condenser, steelwork)[k](p, metal, lit)
