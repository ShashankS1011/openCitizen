"""Inlaid pavement of the west stair.

The open axis runs between the street kerb and the public stair. The
highest copper line projects 13 millimetres above the original stone.
"""

from __future__ import annotations

from math import cos, sin, tau
from ..harbour import metal

WEST = (-54.576, 312.011, 3.64, -22.65)


def tile(m, r1, r2, h, slot, a, b, n):
    def section(t):
        x, y = cos(t), sin(t)
        return [(w * x, w * y, z) for w, z in ((r1, -0.016), (r1, h), (r2, h), (r2, -0.016))]

    m.loft([section(a + (b - a) * j / n) for j in range(n + 1)], slot)


def mosaic(m, inner, outer, count, h, materials, turn=0.0, space=0.036):
    gap = space / (inner + outer)
    for j in range(count):
        start = turn + tau * j / count + gap
        end = turn + tau * (j + 1) / count - gap
        tile(m, inner, outer, h, materials[j % len(materials)], start, end, 6 if count < 23 else 4)


def dial(m):
    # The faces of the wind rose share seams with the stone cutters' grid.
    m.drum(0.0, 0.0, -0.007, 2.115, 2.115, 0.023, m.slate, n=64)
    for j in range(16):
        p = m.moved(yaw=j * 22.5)
        length = (1.918, 0.934, 1.377, 0.934)[j % 4]
        metal.plate(p, ((0.191, 0.0), (0.573, -0.133), (length, 0.0)), -0.006, 0.011, m.brass)
        metal.plate(p, ((0.191, 0.0), (length, 0.0), (0.573, 0.133)), -0.006, 0.011, m.bronze)
    m.drum(0.0, 0.0, 0.0, 0.264, 0.264, 0.026, metal.STONE, n=32)
    m.ring(0.0, 0.0, -0.003, 2.151, 2.151, 0.114, 0.03, m.bronze, 84)
    mosaic(m, 2.187, 2.676, 32, 0.009, (metal.STONE, m.stone))
    m.ring(0.0, 0.0, -0.001, 2.788, 2.788, 0.076, 0.026, m.brass, 84)
    for i in range(32):
        r = m.moved(yaw=(i + 0.5) * 11.25)
        if i % 2:
            r.box(2.423, 0.0, -0.001, 0.221, 0.063, 0.028, m.bronze)
        else:
            r.drum(2.433, 0.0, -0.001, 0.066, 0.066, 0.027, m.bronze, 12)


def course(q):
    # Two ribbons of cut stone draw the eye towards the stair, leaving
    # a broad walking surface of the original, textured pavement between.
    for sy in (-1.0, 1.0):
        lane = q.moved(y=sy * 1.416)
        for index in range(4):
            p = lane.moved(x=5.854 + 1.328 * index)
            p.box(0.0, 0.0, -0.005, 1.302, 0.541, 0.027, metal.STONE)
            for k, m in ((-1, q.bronze), (1, q.slate)):
                p.box(0.0, k * 0.345, -0.004, 1.327, 0.071, 0.029, m)
            if index in (0, 3):
                p.drum(0.0, 0.0, -0.003, 0.139, 0.139, 0.031, q.brass, n=16)


def build(m):
    dial(m)
    mosaic(m, 2.836, 3.661, 24, 0.009, (metal.CONCRETE, m.stone, m.stone), tau / 48)
    mosaic(m, 3.721, 4.798, 24, 0.009, (m.stone, metal.STONE, m.stone))
    m.ring(0.0, 0.0, -0.004, 4.945, 4.945, 0.091, 0.026, m.bronze, 112)
    # Unequal brass seams and one coarse row of split pavers. The open
    # flanks let the bronze edge rise and fall against the local footway.
    for i in range(8):
        start = tau * i / 8 + 0.012
        end = tau * (i + 1) / 8 - 0.012
        tile(m, 5.009, 5.086, 0.011, m.slate, start, end, 14)
    course(m)
    course(m.moved(yaw=180.0))
