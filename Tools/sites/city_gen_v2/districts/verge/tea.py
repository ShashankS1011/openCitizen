"""A pair of upholstered settees and a late tea service under a stitched sail."""

from __future__ import annotations

from math import sin, cos, pi
from .hardware import trough, pot, light, cup, cushion
from .plants import rosette, bush, fringe, blossoms
from ...nightlane.metal import cubic

HALF = 2.587
STRIP = 2.0 * HALF / 9.0


def sail(x, t):
    # Equal catenary at both valances, with a deeper diagonal sag between.
    across = x / HALF
    y = 0.184 + t * 1.664
    seam = 0.043 * cos((x + HALF) / STRIP * 2.0 * pi)
    z = 2.979 + 0.373 * t - 0.372 * (1.0 - across * across) - 0.114 * sin(t * pi) + seam + 0.061 * across
    return x, y, z


def canopy(q):
    def section(x):
        top = [sail(x, i * 0.2) for i in range(6)]
        return top + [(u, v, z - 0.026) for u, v, z in reversed(top)]

    # The two sides of the membrane and their hems are real folded fabric.
    for i in range(9):
        x = -HALF + i * STRIP
        rows = [section(x + STRIP * j / 4.0) for j in range(5)]
        slot = q.linen if i in (0, 3, 4, 6, 8) else q.wine
        for a, b in zip(rows, rows[1:]):
            q.band(a[::-1], b[::-1], slot)
        if i == 0:
            for j in range(5):
                q.face((rows[0][j], rows[0][j + 1], rows[0][-2 - j], rows[0][-1 - j]), q.brass)
        if i == 8:
            for j in range(5):
                q.face((rows[-1][j], rows[-1][-1 - j], rows[-1][-2 - j], rows[-1][j + 1]), q.brass)
        q.cable([sail(x, k / 5.0) for k in range(6)], 0.029, q.brass, 5)
        # Little scallops weighted by a copper end bead along the street.
        skirt = []
        for j in range(5):
            u, v, z = rows[j][0]
            bottom = z - 0.134 - 0.093 * sin(pi * j / 4.0)
            skirt.append(
                [
                    (u, v - 0.012, bottom),
                    (u, v + 0.016, bottom),
                    (u, v + 0.016, z - 0.017),
                    (u, v - 0.012, z - 0.017),
                ]
            )
        q.loft(skirt, slot)
        x, y, z = rows[2][0]
        q.drum(x, y, z - 0.237, 0.026, 0.026, 0.069, q.brass, 7)
    # Both valances share a tensile stay, tying the cloth to the post caps.
    for t in (0.0, 1.0):
        points = []
        for j in range(19):
            u, v, z = sail(-HALF + STRIP * j * 0.5, t)
            points.append((u, v + 0.046 * (1.0 - 2.0 * t), z - 0.021))
        q.cable(points, 0.071, q.brass, 7)
    for side in (-1.0, 1.0):
        x = side * HALF
        f = q.moved(x, 1.673)
        h = sail(x, 0.896)[2]
        f.drum(0.0, 0.0, h * 0.5, 0.077, 0.077, h + 0.027, q.graphite, 10)
        f.drum(0.0, 0.0, h * 0.5, 0.084, 0.084, h, -1, 6, True)
        for z in (0.721, 2.051, h - 0.101):
            f.drum(0.0, 0.0, z, 0.098, 0.098, 0.19, q.brass, 10)
        x, y, z = sail(x, 0.0)
        q.beam((x, y, z - 0.063), (x, 1.667, h - 0.077), 0.072, q.graphite, n=6)
        q.beam((x, 1.671, 2.013), (x, 0.589, z + 0.004), 0.057, q.brass, n=6)
        q.cable([sail(x, t / 5.0) for t in range(6)], 0.094, q.graphite, 7)
        f.drum(0.0, 0.0, h + 0.016, 0.102, 0.102, 0.087, q.brass, 10)
        f.drum(0.0, 0.0, h + 0.076, 0.058, 0.058, 0.041, q.warm, 9)


def settee(q):
    # Inset foot bar and slatted timber stand. Keep the space below visible.
    for x in (-0.631, 0.631):
        q.box(x, 0.038, 0.217, 0.124, 0.497, 0.511, q.graphite, cut=0.043)
        q.box(x, 0.013, 0.103, 0.172, 0.517, 0.107, q.brass, cut=0.053)
        q.solid(x, 0.0, 0.171, 0.16, 0.487, 0.403)
        q.beam((x, 0.292, 0.174), (x, 0.617, 0.276), 0.106, q.graphite)
        q.beam((x, 0.317, 0.318), (x, 0.488, 1.116), 0.093, q.brass)
        f = q.moved(x, -0.02, 0.602)
        f.box(0.0, 0.0, 0.0, 0.114, 0.519, 0.071, q.timber, cut=0.043)
        f.box(0.0, -0.181, -0.084, 0.066, 0.073, 0.199, q.brass, cut=0.016)
    q.box(0.0, 0.0, 0.339, 1.589, 0.753, 0.143, q.timber, cut=0.099, segments=2)
    q.box(0.0, 0.0, 0.417, 1.607, 0.752, 0.052, q.brass, cut=0.087, segments=2)
    q.box(0.0, -0.347, 0.298, 1.097, 0.086, 0.049, q.graphite, cut=0.023)
    q.box(0.0, -0.388, 0.296, 0.823, 0.021, 0.018, q.warm)
    q.solid(0.0, 0.0, 0.389, 1.584, 0.736, 0.244, cut=0.118)
    for i in range(4):
        q.box(0.0, 0.355 + i * 0.033, 0.504 + i * 0.153, 1.54, 0.098, 0.134, q.timber, cut=0.028)
    q.solid(0.0, 0.408, 0.721, 1.501, 0.157, 0.717, cut=0.033)
    cushion(q.moved(0.0, -0.023, 0.43), 1.437, 0.639, 0.121, q.wine)
    # Two soft lumbar pads lean against separate wood slats.
    for side in (-1.0, 1.0):
        back = q.moved(0.351 * side, 0.329, 0.761).pitched(78.0)
        cushion(back, 0.677, 0.493, 0.141, q.linen if side < 0 else q.wine)
        back.drum(0.0, 0.0, 0.141, 0.033, 0.033, 0.022, q.brass, 9)


def kettle(f):
    f.lathe(
        [(-0.013, 0.09), (0.014, 0.101), (0.057, 0.138), (0.138, 0.141), (0.193, 0.102), (0.221, 0.064)],
        f.hull,
        14,
    )
    f.drum(0.0, 0.0, 0.224, 0.081, 0.081, 0.031, f.brass, 12)
    f.drum(0.0, 0.0, 0.248, 0.023, 0.023, 0.033, f.timber, 8)
    f.cable(
        cubic((0.077, 0.0, 0.083), (0.214, 0.0, 0.077), (0.176, 0.0, 0.198), (0.248, 0.0, 0.194), 8),
        lambda t: 0.093 - 0.045 * t,
        f.hull,
        8,
    )
    f.cable(
        cubic((0.0, -0.12, 0.142), (0.0, -0.219, 0.497), (0.0, 0.23, 0.502), (0.0, 0.116, 0.147), 13),
        0.027,
        f.brass,
        7,
    )


def table(q):
    q.lathe(
        [(-0.044, 0.239), (0.096, 0.319), (0.166, 0.21), (0.293, 0.098), (0.614, 0.092), (0.762, 0.334)],
        q.graphite,
        16,
    )
    for z, r, h in ((0.149, 0.269, 0.047), (0.319, 0.114, 0.092), (0.694, 0.227, 0.068)):
        q.drum(0.0, 0.0, z, r, r, h, q.brass, 12)
    q.drum(0.0, 0.0, 0.738, 0.541, 0.541, 0.063, q.timber, 26)
    q.ring(0.0, 0.0, 0.763, 0.541, 0.541, 0.027, 0.033, q.brass, 28)
    q.drum(0.0, 0.0, 0.378, 0.221, 0.221, 0.799, -1, 9, True)
    q.drum(0.0, 0.0, 0.746, 0.535, 0.535, 0.071, -1, 13, True)
    q.drum(0.0, 0.0, 0.777, 0.416, 0.416, 0.029, q.brass, 19)
    q.drum(0.0, 0.0, 0.791, 0.394, 0.394, 0.022, q.graphite, 19)
    kettle(q.moved(-0.034, 0.116, 0.802, 19.0))
    for x, angle in ((-0.244, -162.0), (0.233, -28.0)):
        g = q.moved(x, -0.113, 0.803, angle)
        g.drum(0.0, 0.0, 0.007, 0.108, 0.108, 0.016, g.hull, 13)
        cup(g.moved(z=0.017), g.wine)
    f = q.moved(0.0, -0.226, 0.802)
    f.drum(0.0, 0.0, 0.014, 0.11, 0.11, 0.029, q.hull, 13)
    for i in range(3):
        f.drum(
            0.025 * cos(2.0 * i), 0.023 * sin(2.0 * i), 0.039 + 0.024 * i, 0.062, 0.062, 0.031, q.timber, 8
        )


def hanging(q):
    for i, (x, length) in enumerate(((-1.43, 0.37), (0.0, 0.251), (1.678, 0.55))):
        x, y, z = sail(x, 0.415)
        f = q.moved(x, y, z)
        f.drum(0.0, 0.0, -length * 0.5, 0.021, 0.021, length + 0.057, q.graphite, 6)
        light(f.moved(z=-length), 0.185 if i == 1 else 0.138, real=i == 1)
    x, y, z = sail(-2.134, 0.238)
    f = q.moved(x, y, z - 1.188)
    h = pot(f, 0.216, 0.283, q.brass, lip=q.graphite, n=11)
    for j in range(3):
        a = j * 2.0 * pi / 3.0
        f.beam((0.197 * cos(a), 0.197 * sin(a), 0.201), (0.0, 0.0, 1.192), 0.017, q.graphite, n=5)
    rosette(f, 0.0, 0.0, h, 0.365, 0.439, 58, n=17, broad=True)
    fringe(f, 0.0, -0.065, h, 0.337, 0.226, 43)


def build(q):
    bed = q.moved(0.0, 1.647)
    z = trough(bed, 5.694, 0.661, 0.623, q.graphite, cut=0.25, n=2)
    for i in range(9):
        rosette(
            q,
            (i - 4) * 0.558,
            1.593,
            z,
            0.41,
            0.774 + 0.283 * sin(i * 4.325),
            194 + i,
            n=13,
            broad=i % 3 == 2,
        )
    for side in (-1.0, 1.0):
        settee(q.moved(1.375 * side, 0.874))
        f = q.moved(2.543 * side, 1.037)
        top = pot(f, 0.394, 0.681, q.hull, bottom=-0.027, solid=True, n=21)
        rosette(f, 0.0, 0.0, top, 0.396, 0.711, 74 + int(side), n=19, broad=True)
        bush(f, -0.051 * side, 0.137, top, 1.028 if side > 0 else 0.596, 0.421, 143 + int(side), stems=2)
        blossoms(f, 0.0, -0.054, top, 0.755, 67 + int(side), q.wine, n=3)
    # Recessed power channel ties the tea warmer to the planter.
    q.box(0.0, 1.174, 0.174, 0.233, 0.668, 0.254, q.graphite, cut=0.048)
    q.box(0.0, 1.149, 0.288, 0.191, 0.621, 0.059, q.brass, cut=0.029)
    q.solid(0.0, 1.154, 0.148, 0.209, 0.735, 0.301)
    table(q.moved(0.0, 0.689))
    canopy(q)
    hanging(q)
