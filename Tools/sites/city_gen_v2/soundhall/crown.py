"""Calyx's ceiling. Swept lamellae, suspension cables and a suspended resonator."""

from math import sin, pi
from ..nightlane.metal import cubic
from .metal import (
    xy,
    course,
    disk,
    spoke,
    spot,
    cord,
    braid,
    horn,
    AMBER,
    PINK,
    ICE,
)
from .plan import CY


def leaf(p, idx):
    # Broad rolled spars whose leading edges sweep through forty degrees.
    # Each opens gradually near the bell and closes into a clevis at the tie.
    shell = []
    field = []
    low = []
    high = []
    for i in range(17):
        t = i / 16
        a = -19.7 + 48.2 * t - 9.0 * sin(pi * t)
        z = 8.21 + 1.441 * t - 0.526 * sin(pi * t) + 0.153 * sin(1.77 * pi * t + idx)
        r = 1.71 + 3.972 * t
        da = 2.14 + 6.64 * sin(pi * t) ** 1.47
        f = sin(pi * (t - 0.211))

        def at(alpha, dz):
            return (*xy(r, a + da * alpha), z + dz + 0.19 * f * alpha)

        row = [
            at(0.0, 0.077),
            at(0.766, 0.053),
            at(1.0, 0.0),
            at(0.923, -0.083),
            at(0.0, -0.198),
            at(-0.917, -0.102),
            at(-1.0, 0.0),
            at(-0.711, 0.062),
        ]
        # Normal at the far cap follows +R.
        shell.append(row[::-1])
        field.append(at(-0.906, -0.118))
        low.append(at(0.0, -0.181))
        high.append(at(0.939, -0.093))
    p.loft(shell, p.cobalt if idx % 2 else p.graphite)
    p.cable(low, 0.092, p.bronze, 7)
    p.cable(field, 0.064, p.rose if idx % 3 else p.honey, 7)
    p.cable(high, 0.057, p.brass, 6)
    a = spoke(p, 28.5, 5.684)
    a.drum(0.0, 0.0, 9.771, 0.219, 0.219, 0.577, p.graphite, 11)
    a.drum(0.0, 0.0, 9.567, 0.244, 0.244, 0.137, p.bronze, 11)
    a.ring(0.0, 0.0, 9.61, 0.263, 0.263, 0.043, 0.069, p.steel, 12)
    a.drum(0.0, 0.0, 9.412, 0.123, 0.123, 0.252, p.tire, 10)
    # Lower chain transfers the hanging load off the skin into these eyes.
    cord(p, low[8], (*xy(3.521, 8.714), 7.774), 0.069, 0.063, p.steel, 6)
    pos = low[12]
    p.beam(pos, (pos[0], pos[1], 10.09), 0.056, p.brass, n=7)


def torch(p, slot, d):
    p.lathe(
        [(-0.234, 0.043), (-0.216, 0.103), (-0.181, 0.105), (-0.079, 0.064), (0.0, 0.069), (0.089, 0.038)],
        p.bronze,
        10,
    )
    p.lathe([(-d, 0.034), (-0.827 * d, 0.069), (-0.164, 0.065)], slot, 10)
    p.drum(0.0, 0.0, -d + 0.066, 0.086, 0.086, 0.092, p.steel, 9)


def resonator(m):
    # Open truss, two dimensional strokes are never used for the picture.
    # Four suspension linkages terminate on the central roof bearing.
    for r, w, z, h, k in (
        (2.03, 0.43, 8.236, 0.276, m.tire),
        (2.051, 0.079, 8.432, 0.116, m.bronze),
        (1.927, 0.297, 8.072, 0.286, m.cobalt),
        (1.96, 0.138, 8.099, 0.093, m.honey),
        (1.855, 0.17, 7.957, 0.154, m.bronze),
        (1.777, 0.139, 7.918, 0.112, m.graphite),
        (3.562, 0.112, 7.731, 0.093, m.bronze),
        (3.472, 0.039, 7.728, 0.076, m.arc),
    ):
        disk(m, r - w, r, z, h, k, 56)
    for i in range(4):
        f = m.moved(yaw=90.0 * i + 9.0)
        f.beam((0.0, 0.0, 9.842), (1.823, 0.0, 8.416), 0.138, m.bronze, n=8)
        f.beam((1.769, 0.0, 8.385), (3.621, 0.0, 7.762), 0.091, m.graphite, n=8)
        f.drum(1.767, 0.0, 8.817, 0.044, 0.044, 1.482, m.steel, 8)
        f.drum(1.767, 0.0, 9.758, 0.087, 0.087, 0.629, m.graphite, 9)
        cord(f, (3.46, 0.0, 7.769), (0.0, 0.0, 9.614), 0.127, 0.039, m.steel)
        f.beam((0.0, 0.0, 8.32), (1.69, 0.0, 8.32), 0.148, m.steel)
    m.drum(0.0, 0.0, 9.848, 0.873, 0.873, 0.447, m.graphite, 16)
    m.drum(0.0, 0.0, 9.021, 0.288, 0.288, 1.662, m.bronze, 16)
    m.lathe(
        [
            (7.512, 0.236),
            (7.673, 0.497),
            (7.785, 0.704),
            (7.828, 0.966),
            (8.021, 1.071),
            (8.162, 0.751),
            (8.374, 0.536),
        ],
        m.graphite,
        28,
    )
    m.ring(0.0, 0.0, 7.979, 1.083, 1.083, 0.093, 0.083, m.brass, 28)
    m.ring(0.0, 0.0, 7.817, 0.966, 0.966, 0.161, 0.083, m.rose, 28)
    m.drum(0.0, 0.0, 7.682, 0.612, 0.612, 0.126, m.brass, 20)
    m.lathe([(7.201, 0.083), (7.264, 0.232), (7.496, 0.413), (7.657, 0.483)], m.honey, 24)
    m.drum(0.0, 0.0, 7.249, 0.196, 0.196, 0.132, m.bronze, 16)
    m.drum(0.0, 0.0, 7.175, 0.168, 0.168, 0.056, m.warm, 14)
    spot(m, "bay", (0.0, 0.0, 7.074), (0.261, 0.261), 5412, 10.67, AMBER)
    # A rhythm of dropped amber and rose lamps is visible from the walk
    # without closing the sight line across the room.
    for j in range(18):
        a = 360.0 * j / 18.0
        f = spoke(m, a, 1.727, 7.943)
        torch(f, m.rose if j % 3 else m.honey, 0.591 + 0.134 * sin(j * 1.0472))
        if j % 3 == 1:
            p = spoke(m, a, 3.526, 7.764)
            p.box(0.0, 0.0, 0.0, 0.396, 0.272, 0.224, m.cobalt, cut=0.059)
            p.box(0.0, 0.0, -0.129, 0.301, 0.147, 0.062, m.jade, cut=0.041)
            if j in (4, 7, 13, 16):
                spot(p, "bay", (0.0, 0.0, -0.222), (0.256, 0.134), 3394, 10.1, PINK if j in (4, 16) else ICE)


def cap(m):
    # Deeply fluted tops of the bays and trusses entering the perimeter.
    for i in range(8):
        p = m.moved(yaw=45.0 * i)
        length = 11.583 if i % 2 else (9.069 if i == 6 else 10.311)
        p.box((length + 5.6) * 0.5, 0.0, 9.937, length - 5.6, 0.413, 0.359, p.graphite, cut=0.061)
        p.box((length + 5.6) * 0.5, 0.0, 9.743, length - 5.6, 0.106, 0.073, p.bronze)
    for r, low, h, mat in (
        (1.153, 9.861, 0.231, m.bronze),
        (5.731, 9.744, 0.354, m.slate),
        (6.062, 9.832, 0.252, m.bronze),
        (7.584, 9.597, 0.472, m.graphite),
        (7.482, 9.594, 0.116, m.brass),
        (8.113, 9.687, 0.421, m.cobalt),
    ):
        disk(m, r - 0.219, r, low, h, mat, 64)
    for i in range(12):
        p = m.moved(yaw=30.0 * i + 7.0)
        leaf(p, i)
        # A dipped main feed and the smaller return. Their straps attach
        # to the rolled edge beam of the outer annulus.
        a = (*xy(7.456, 0.0), 9.685)
        b = (*xy(7.456, 30.0), 9.685)
        cord(p, a, b, 0.509 + 0.24 * sin(i * 4.129), 0.071, p.tire, 13)
        cord(p, a, b, 0.691 + 0.19 * sin(i * 4.129), 0.037, p.bronze, 13)
        p.box(7.513, 0.0, 9.667, 0.533, 0.273, 0.447, p.steel, cut=0.067)
        p.box(7.493, 0.0, 9.431, 0.424, 0.307, 0.092, p.tire, cut=0.047)
        course(p, 7.643, 7.862, 9.688, 0.121, 1.28, 29.37, 7, p.arc if i % 3 else p.rose)
        for j in range(4):
            a = spoke(p, j * 5.6 + 5.1, 6.792, 9.85)
            a.box(0.0, 0.0, 0.0, 0.149, 1.582, 0.403, a.slate, cut=0.05)
            a.box(0.0, 0.16, -0.188, 0.077, 0.672, 0.088, p.brass)
    for i, (x, y, z) in enumerate(
        ((-5.16, -4.663, 9.7), (6.0, 4.693, 9.724), (-5.9, 4.659, 9.713), (5.557, -5.0, 9.728))
    ):
        braid(m, (x, y, z), (0.0, 0.0, 9.843), 1.09 + i * 0.116)
        m.beam((x, y, z - 0.094), (x, y, 10.081), 0.144, m.bronze, n=8)


def overhead(m):
    # Stage batten with split reels and separate physical housings.
    p = m.moved(0.0, 15.416, 8.712)
    p.beam((-4.261, 0.0, 0.0), (4.261, 0.0, 0.0), 0.198, m.graphite, n=9)
    p.beam((-4.104, 0.0, 0.456), (4.126, 0.0, 0.456), 0.081, m.bronze, n=8)
    for i in range(12):
        f = p.moved(x=-3.988 + 0.722 * i)
        f.beam((-0.357, 0.0, 0.0), (0.0, 0.0, 0.458), 0.054, m.steel, n=6)
        f.beam((0.0, 0.0, 0.451), (0.361, 0.0, 0.0), 0.054, m.steel, n=6)
        if i % 2 == 0:
            f.beam((0.0, 0.0, 0.414), (0.0, 0.0, 1.382), 0.046, m.tire, n=6)
        if i % 2 == 1:
            a = f.moved(z=-0.291).pitched(180.0)
            a.drum(0.0, 0.0, -0.226, 0.086, 0.086, 0.409, m.bronze, 10)
            horn(a, 0.266, m.arc if i % 4 == 1 else m.rose)
            if i in (3, 9):
                spot(f, "task", (0.0, 0.0, -0.427), (0.314, 0.272), 5846, 10.33, PINK if i == 9 else ICE)
    for sign in (-1.0, 1.0):
        p.cable(
            cubic(
                (3.984 * sign, 0.0, 0.097),
                (3.841 * sign, -0.7, -1.493),
                (4.063 * sign, 1.571, -0.191),
                (3.73 * sign, 2.872, -2.114),
                16,
            ),
            0.059,
            m.graphite,
            7,
        )


def build(m):
    q = m.moved(y=CY)
    cap(q)
    resonator(q)
    overhead(m)
