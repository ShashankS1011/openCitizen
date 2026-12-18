"""A small reading perch with a folded shawl, travel flask and wind chimes."""

from __future__ import annotations

from math import pi, sin, cos, hypot
from ...nightlane.metal import cubic
from .hardware import trough, pot, light, cushion, cup
from .plants import rosette, bush, blossoms, fringe


def seat(q):
    q.taper(
        0.0,
        0.0,
        0.0,
        1.791,
        0.844,
        0.158,
        [(-0.042, 0.041), (0.138, 0.0), (0.361, 0.043), (0.398, 0.017)],
        q.graphite,
        n=3,
    )
    q.box(0.0, 0.0, 0.397, 1.887, 0.904, 0.104, q.timber, cut=0.144, segments=3)
    q.solid(0.0, 0.0, 0.238, 1.824, 0.85, 0.558, cut=0.157)
    for i in range(7):
        f = q.moved((i - 3) * 0.213, -0.399, 0.234)
        f.box(0.0, 0.0, 0.0, 0.191, 0.089, 0.168, q.timber, cut=0.032)
        f.box(0.0, -0.043, 0.016, 0.023, 0.021, 0.079, q.brass, cut=0.009)
    q.box(0.0, -0.422, 0.108, 1.554, 0.042, 0.045, q.brass, cut=0.017)
    q.box(0.0, -0.441, 0.114, 1.173, 0.024, 0.019, q.warm)
    for side in (-1.0, 1.0):
        x = side * 0.775
        q.beam((x, 0.322, 0.238), (x, 0.498, 1.096), 0.082, q.brass)
        q.box(x, -0.017, 0.671, 0.119, 0.654, 0.089, q.timber, cut=0.044)
        q.box(x, -0.253, 0.553, 0.078, 0.114, 0.274, q.graphite, cut=0.029)
    for j in range(4):
        q.box(0.0, 0.348 + j * 0.029, 0.55 + j * 0.146, 1.733, 0.136, 0.127, q.timber, cut=0.029)
    q.solid(0.0, 0.419, 0.732, 1.686, 0.158, 0.719, cut=0.046)
    cushion(q.moved(0.0, -0.021, 0.444), 1.581, 0.704, 0.113, q.indigo)
    for x, yaw in ((-0.446, 8.0), (0.151, -7.0)):
        g = q.moved(x, 0.281, 0.782, yaw=yaw).pitched(79.0)
        cushion(g, 0.592, 0.497, 0.143, q.linen if x > 0 else q.indigo)
        g.drum(0.0, 0.0, 0.151, 0.031, 0.031, 0.029, q.brass, 8)


def shawl(q):
    # A real two-sided folded strip over the left arm and across the pad.
    for band in range(5):
        y = -0.302 + 0.098 * band
        rows = []
        for j in range(4):
            t = band + j / 3.0
            k = 0.021 * cos(t * 4.71)
            v = y + j * (0.098 / 3.0)
            p = [
                (-0.947 - k, 0.283 + 0.023 * sin(t * 2.71)),
                (-0.953 - k, 0.596),
                (-0.893 - k, 0.729),
                (-0.769, 0.757 + k),
                (-0.664, 0.729 + k),
                (-0.621, 0.613),
                (-0.548, 0.575 + k),
                (-0.389, 0.571 + k),
            ]
            bottom = []
            for i, (x, z) in enumerate(p):
                a, b = p[max(0, i - 1)]
                u, w = p[min(len(p) - 1, i + 1)]
                size = 0.016 / hypot(u - a, w - b)
                bottom.append((x + (w - b) * size, v, z - (u - a) * size))
            rows.append([(x, v, z) for x, z in p] + list(reversed(bottom)))
        coat = q.linen if band in (1, 4) else q.wine
        for a, b in zip(rows, rows[1:]):
            q.band(a, b, coat)
        # The selvages close each folded strip with a shallow hem.
        for k in range(7):
            if band in (0, 4):
                row = rows[0] if band == 0 else rows[-1]
                edge = (row[k], row[k + 1], row[-k - 2], row[-k - 1])
                q.face(edge[::-1] if band == 0 else edge, coat)
        for j in range(3):
            f = rows[j]
            x, y, z = f[0]
            q.beam((x + 0.003, y, z + 0.012), (x - 0.011, y - 0.005, z - 0.077), 0.012, q.linen)


def chimes(q):
    foot = q.moved(0.0, 0.0, 0.426)
    foot.drum(0.0, 0.0, 0.934, 0.071, 0.071, 2.114, q.graphite, 11)
    foot.drum(0.0, 0.0, 0.93, 0.083, 0.083, 2.119, -1, 7, True)
    for h in (0.184, 1.279, 1.879):
        foot.drum(0.0, 0.0, h, 0.086, 0.086, 0.154, q.brass, 11)
        foot.drum(0.0, 0.0, h, 0.088, 0.088, 0.084, q.warm, 11)
    foot.cable(
        cubic((0.0, 0.0, 1.96), (0.064, -0.192, 2.34), (-0.241, -0.843, 2.058), (-0.292, -0.887, 1.884), 13),
        0.081,
        q.graphite,
        8,
    )
    foot.beam((0.0, 0.0, 1.594), (-0.194, -0.599, 2.061), 0.046, q.brass, n=6)
    p = foot.moved(-0.291, -0.887, 1.835)
    p.drum(0.0, 0.0, 0.063, 0.042, 0.042, 0.174, q.brass, 8)
    light(p, 0.183)
    foot.cable(
        cubic(
            (0.0, 0.0, 1.782), (-0.307, -0.186, 2.091), (-0.669, -0.229, 1.989), (-0.814, -0.256, 1.721), 8
        ),
        0.053,
        q.brass,
        7,
    )
    p = foot.moved(-0.814, -0.256, 1.696)
    p.lathe([(-0.101, 0.161), (-0.051, 0.13), (0.042, 0.062)], q.indigo, 11)
    p.ring(0.0, 0.0, -0.099, 0.161, 0.161, 0.031, 0.031, q.brass, 14)
    for k in range(5):
        a = 2.0 * pi * k / 5.0
        f = p.moved(0.117 * cos(a), 0.117 * sin(a))
        h = 0.143 + 0.047 * k
        f.drum(0.0, 0.0, -0.143, 0.012, 0.012, 0.144, q.graphite, 5)
        f.drum(0.0, 0.0, -0.184 - h * 0.5, 0.024, 0.024, h, q.brass, 7)
    p.drum(0.0, 0.0, -0.313, 0.014, 0.014, 0.451, q.timber, 5)
    p.drum(0.0, 0.0, -0.526, 0.046, 0.046, 0.076, q.wine, 8)


def build(q):
    bed = q.moved(0.0, 1.348)
    z = trough(bed, 2.836, 0.556, 0.469, q.timber, cut=0.259)
    for j in range(5):
        rosette(q, (j - 2) * 0.497, 1.311, z, 0.356, 0.991 + 0.291 * sin(11.0 * j), 19 + j, n=19, broad=True)
    bush(q, -0.971, 1.238, z, 1.282, 0.434, 55)
    blossoms(q, -0.989, 1.254, z, 1.384, 45, q.wine)
    f = q.moved(-0.439, 0.756)
    seat(f)
    shawl(f)
    # A small table cantilevered from the right arm leaves the road clear.
    f.drum(0.812, -0.139, 0.719, 0.218, 0.218, 0.051, q.brass, 18)
    f.drum(0.812, -0.139, 0.744, 0.19, 0.19, 0.032, q.timber, 18)
    g = f.moved(0.879, -0.079, 0.754)
    g.lathe([(0.0, 0.061), (0.176, 0.064), (0.196, 0.047), (0.259, 0.038)], q.indigo, 11)
    g.drum(0.0, 0.0, 0.211, 0.048, 0.048, 0.087, q.brass, 9)
    g.drum(0.0, 0.0, 0.265, 0.047, 0.047, 0.028, q.linen, 8)
    cup(f.moved(0.731, -0.203, 0.762, -79.0), q.linen)
    p = q.moved(0.991, 0.816)
    top = pot(p, 0.431, 0.693, q.indigo, bottom=-0.018, solid=True, n=21)
    p.ring(0.0, 0.0, 0.318, 0.432, 0.432, 0.051, 0.031, q.brass, 21)
    rosette(p, 0.0, 0.0, top, 0.422, 0.872, 22, n=23, broad=True)
    bush(p, -0.027, 0.0, top, 1.048, 0.523, 4)
    fringe(p, 0.0, -0.179, top, 0.475, 0.225, 145)
    blossoms(p, -0.042, -0.103, top, 1.062, 11, q.wine)
    chimes(q.moved(0.947, 1.309))
