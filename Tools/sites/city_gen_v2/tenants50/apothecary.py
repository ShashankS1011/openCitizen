"""Tidegarden. Pharmacy with a working distillation bench and a tea dispensary."""

from math import sin, cos, tau
import numpy as np
from ..nightlane.metal import cubic
from .shop import arch, curve, line, arc, needle, lower, ledge


def mortar(q, rad, h):
    q.lathe(
        [
            (-0.002, 0.63 * rad),
            (0.17 * h, 0.718 * rad),
            (0.28 * h, 0.601 * rad),
            (0.49 * h, 0.84 * rad),
            (0.82 * h, rad),
            (h, 0.98 * rad),
            (h, 0.81 * rad),
            (0.72 * h, 0.744 * rad),
            (0.38 * h, 0.423 * rad),
        ],
        q.enamel,
        16,
    )
    q.ring(0.0, 0.0, 0.796 * h, 1.016 * rad, 1.016 * rad, 0.017, h * 0.081, q.brass, 17)
    q.drum(0.0, 0.0, h * 0.614, 0.715 * rad, 0.715 * rad, 0.059, q.leaf, 13)
    p = q.along((-0.25 * rad, 0.01, h * 0.612), (0.96 * rad, -0.01, 1.86 * h))
    p.lathe(
        [
            (-0.012, 0.038),
            (0.021, 0.044),
            (0.046, 0.036),
            (0.058, 0.024),
            (0.19, 0.021),
            (0.209, 0.031),
            (0.224, 0.024),
        ],
        q.wood,
        10,
    )


def jar(q, r, h, base, label):
    q.lathe(
        [
            (-0.002, 0.83 * r),
            (0.06 * h, r),
            (0.69 * h, r),
            (0.78 * h, 0.90 * r),
            (0.79 * h, 0.643 * r),
            (0.93 * h, 0.643 * r),
        ],
        base,
        10,
    )
    q.drum(0.0, 0.0, 0.922 * h, 0.768 * r, 0.768 * r, 0.17 * h, q.bronze, 10)
    q.drum(0.0, 0.0, 1.013 * h, 0.436 * r, 0.436 * r, 0.05 * h, q.brass, 10)
    q.ring(0.0, 0.0, 0.427 * h, 1.018 * r, 1.018 * r, 0.011, 0.33 * h, label, 10)
    q.drum(0.0, 0.0, h * 0.179, 1.009 * r, 1.009 * r, 0.02 * h, q.brass, 10)
    q.box(0.0, -0.964 * r, 0.443 * h, 0.477 * r, 0.147 * r, 0.169 * h, q.wood, cut=0.032 * r)


def sprout(q, height, phase, material):
    r = height * 0.195
    q.lathe(
        [(-0.004, 0.65 * r), (0.23 * height, r), (0.292 * height, r), (0.339 * height, 0.91 * r)],
        q.enamel,
        10,
    )
    q.drum(0.0, 0.0, 0.345 * height, 0.741 * r, 0.741 * r, 0.018, q.wood, 10)
    for j in range(7):
        p = q.moved(z=0.356 * height, yaw=(j + phase) * 137.5)
        h = height * (0.591 - 0.052 * (j % 5))
        lean = (0.29 + 0.075 * j) * h
        p.cable(
            cubic(
                (0.0, 0.0, -0.023),
                (0.0, 0.0, h * 0.541),
                (0.272 * lean, 0.0, h * 0.946),
                (lean * 0.51, 0.0, h * 0.893),
                5,
            ),
            0.016,
            q.sage,
            5,
        )
        sections = []
        for t, w in zip((0.15, 0.41, 0.79, 1.17), (0.12, 0.76, 0.88, 0.073)):
            u, z = t * lean, (0.67 + 0.311 * sin((t - 0.134) * 2.68)) * h
            sections.append(
                [
                    (u, -w * h * 0.163, z),
                    (u, 0.0, z - 0.042 * h),
                    (u, w * h * 0.163, z),
                    (u, 0.0, z + 0.019 * h),
                ]
            )
        p.loft(sections, material if j % 3 else p.leaf)
    q.ring(0.0, 0.0, 0.267 * height, 1.076 * r, 1.076 * r, 0.015, 0.033, q.brass, 11)


def crest(q):
    q.ring(0.0, 0.0, 0.013, 0.458, 0.452, 0.031, 0.033, q.brass, 8)
    arc(q, -165.0, -15.0, 0.268, 0.036, q.jade, 0.009, n=11, ry=0.188)
    line(q, [(-0.312, 0.0), (0.312, 0.0)], 0.033, q.jade, 0.01)
    line(q, [(0.0, -0.162), (0.0, -0.262)], 0.046, q.brass, 0.018)
    line(q, [(-0.131, -0.274), (0.131, -0.274)], 0.043, q.jade, 0.017)
    for sign in (-1.0, 1.0):
        f = q.moved(side=sign)
        curve(f, (0.0, 0.0), (-0.004, 0.162), (0.123, 0.183), (0.218, 0.274), 0.029, q.jade, 0.014)
        curve(f, (0.218, 0.274), (0.232, 0.089), (0.151, 0.048), (0.021, 0.063), 0.021, q.brass, 0.017)


def still(q, y):
    # Coil and condenser volumes share the water feed and a pressure dial.
    a = q.moved(0.403, y)
    b = q.moved(-0.412, y + 0.029)
    for p, skin in ((a, q.brass), (b, q.blue)):
        p.lathe(
            [
                (-0.003, 0.216),
                (0.061, 0.241),
                (0.093, 0.223),
                (0.119, 0.154),
                (0.19, 0.213),
                (0.228, 0.233),
                (0.661, 0.233),
                (0.712, 0.223),
                (0.801, 0.156),
                (0.843, 0.097),
                (0.971, 0.085),
            ],
            skin,
            16,
        )
        for z in (0.235, 0.627):
            p.ring(0.0, 0.0, z, 0.249, 0.249, 0.028, 0.05, q.bronze, 18)
        p.drum(0.0, 0.0, 0.924, 0.132, 0.132, 0.097, q.brass, 13)
        needle(p.elevation(0.0, -0.215, 0.46), 0.116, -31.0, q.graphite, q.red, q.tire)
        p.box(0.124, -0.198, 0.432, 0.036, 0.06, 0.285, q.steel, cut=0.011)
        p.box(0.129, -0.223, 0.431, 0.025, 0.015, 0.176, q.jade, cut=0.006)
    q.cable(
        cubic((0.403, y, 0.947), (0.384, y, 1.562), (-0.369, y, 1.612), (-0.412, y + 0.029, 0.947), 15),
        0.104,
        q.bronze,
        9,
    )
    q.cable(
        cubic(
            (0.169, y, 0.292), (0.017, y - 0.143, 0.212), (-0.051, y - 0.166, 0.519), (-0.209, y, 0.545), 8
        ),
        0.054,
        q.brass,
        8,
    )
    q.cable(
        [
            (0.405 + 0.263 * cos(t), y + 0.263 * sin(t), 0.306 + 0.015 * t)
            for t in np.linspace(0.0, 2.0 * tau, 33)
        ],
        0.027,
        q.brass,
        6,
    )
    for t in (0.312, 0.482):
        q.beam((0.557, y, t), (0.714, y, t), 0.053, q.brass, n=7)


def fit(r):
    m = r.m
    crest(r.crest)
    # A low ceramic stall leaves the round copper burners visible from the lane.
    lip = lower(m, r.center, 0.264, r.span + 0.089, 0.528, 0.746, m.blue, m.wood, m.brass, 11)
    window = m.elevation(r.center, 0.161, 2.196)
    edge = arch(window, r.span + 0.063, 0.896, 0.584, 0.177, m.blue, m.brass)
    line(window, [(x, z + 0.063) for x, z in edge], 0.028, m.jade, 0.107)
    for sign in (-1.0, 1.0):
        x = r.center + sign * (0.5 * r.span - 0.016)
        m.drum(x, 0.15, 1.479, 0.076, 0.076, 1.657, m.brass, 12)
        for z in (0.804, 2.031, 2.214):
            m.drum(x, 0.15, z, 0.097, 0.097, 0.089, m.wood, 11)
    # Three ribs of the conservatory transom spring off the arch.
    for i in (3, 6, 9, 12, 15):
        x, h = edge[i]
        window.box(x, 0.5 * (h + 0.914), 0.087, 0.043, 0.942 - h, 0.029, m.brass)
        window.drum(x, 0.824, 0.101, 0.056, 0.056, 0.028, m.jade, 9)
    for i in range(3):
        sprout(lip.moved(-0.502 + i * 0.506, 0.0), (0.66, 0.741, 0.53)[i], i, m.sage)
    # Engraved fruiting vine on the upper face of the transom.
    transom = m.elevation(r.center, 0.006, 3.381)
    for s in (-1.0, 1.0):
        p = transom.moved(side=s)
        curve(p, (-0.014, -0.182), (0.114, 0.064), (0.49, -0.002), (0.781, 0.177), 0.031, m.brass, 0.013)
        for j in range(4):
            a = p.moved(0.141 + j * 0.179, -0.021 + 0.061 * j, 0.022, yaw=-31.0)
            a.drum(0.0, 0.0, 0.0, 0.047, 0.119, 0.04, m.brass, 10)
            a.drum(0.0, 0.0, 0.021, 0.034, 0.081, 0.015, m.jade, 8)
            a.drum(0.062, -0.179, 0.0, 0.033, 0.033, 0.059, m.honey, 9)
    # Distillation bench and the rear storage wall.
    table = lower(m, r.center, 1.973, r.span + 0.066, 0.856, 0.86, m.enamel, m.blue, m.brass)
    still(table, 0.049)
    m.box(r.center + 0.711, 2.357, 1.357, 0.116, 0.814, 0.08, m.brass)
    mortar(table.moved(0.0, -0.252), 0.146, 0.149)
    for i in range(4):
        jar(table.moved(-0.582 + 0.146 * i, -0.29), 0.06, 0.145 + 0.062 * (i % 2), m.wood, m.linen)
    # Shallow stock drawers beside the pharmacist. Higher shelves span
    # the counter so a person can reach both from the same standing pocket.
    rack = m.moved(-0.791, 2.743)
    rack.box(0.0, 0.091, 2.607, 1.776, 0.126, 1.026, m.wood)
    for z in (2.198, 2.563, 2.943):
        ledge(rack.moved(y=-0.008, z=z), 1.809, 0.323, 0.061, m.wood, m.brass)
    for j in range(2):
        for i in range(8):
            jar(
                rack.moved((i - 3.5) * 0.214, -0.041, (2.198, 2.563)[j]),
                0.089,
                0.238 + 0.049 * ((i + 2 * j) % 3 == 1),
                [m.blue, m.wood, m.wine, m.enamel][(i // 2 + j) % 4],
                m.linen,
            )
    for s in (-1.0, 1.0):
        rack.box(s * 0.873, -0.004, 2.607, 0.068, 0.276, 1.163, m.brass, cut=0.018)
    for i in range(3):
        jar(r.bar.moved(-0.142 + 0.13 * i), 0.054, 0.142 + 0.044 * i, m.blue, m.enamel)
    # Specimen index, twin coils of the still and the canopy of drying teas.
    inset = m.elevation(-0.755, r.back - 0.011, 1.614)
    inset.plate(1.42, 0.447, 0.064, m.blue, 0.094)
    inset.banding(1.374, 0.419, 0.028, 0.083, m.brass, 0.091)
    for i in range(6):
        f = inset.moved((i - 2.5) * 0.212, z=0.059)
        f.plate(0.173, 0.29, 0.036, m.wood, 0.018)
        f.box(0.0, 0.06, 0.034, 0.133, 0.092, 0.014, m.linen)
        f.box(0.0, -0.067, 0.036, 0.081, 0.043, 0.056, m.brass, cut=0.017)
        for j in range(3):
            f.box(0.0, 0.081 - j * 0.023, 0.042, 0.065 + 0.014 * ((i + j) % 3), 0.008, 0.003, m.tire)
    feed = m.elevation(0.804, r.back - 0.01, 1.986)
    feed.plate(1.381, 2.297, 0.052, m.graphite, 0.102)
    feed.banding(1.329, 2.273, 0.047, 0.08, m.brass, 0.092)
    for i in range(7):
        f = feed.moved(y=i * 0.209 - 0.037, z=0.055)
        f.box(0.0, -0.22, 0.0, 1.181, 0.074, 0.077, m.blue, cut=0.018)
    for k in (-1.0, 1.0):
        f = feed.moved(0.438 * k, -0.324, 0.15)
        f.box(0.0, 0.0, -0.081, 0.148, 1.873, 0.082, m.blue, cut=0.031)
        f.beam((0.0, -0.787, 0.0), (0.0, 0.932, 0.0), 0.081, m.brass, n=8)
        f.box(0.0, 0.978, -0.041, 0.169, 0.14, 0.14, m.steel, cut=0.027)
        for j in range(5):
            f.box(0.0, 0.721 - 0.33 * j, -0.009, 0.129, 0.073, 0.134, m.bronze, cut=0.029)
    side = m.moved(1.801, 1.391, 2.056, yaw=-90.0).elevation()
    side.plate(1.74, 1.062, 0.062, m.wood, 0.106)
    side.banding(1.665, 0.973, 0.025, 0.078, m.brass, 0.074)
    for k in range(5):
        f = side.moved((k - 2) * 0.306, 0.0, 0.06)
        f.plate(0.265, 0.826, 0.031, m.enamel, 0.041)
        f.box(0.0, 0.273, 0.046, 0.104, 0.097, 0.089, m.blue, cut=0.017)
        f.box(0.0, -0.311, 0.046, 0.171, 0.069, 0.068, m.brass)
        f.beam((0.0, 0.262, 0.066), (0.0, -0.286, 0.066), 0.026, m.sage, n=6)
        for j in range(5):
            leaf = f.moved(y=0.184 - 0.098 * j, z=0.067, yaw=(43.0 + k * 6) * (-1.0) ** (k + j))
            leaf.drum(-0.057, 0.0, 0.0, 0.084, 0.034, 0.028, m.leaf if j % 2 else m.sage, 9)
    for i in range(3):
        p = m.moved(0.462 + i * 0.41, 0.841, 2.696)
        p.beam((0.0, 0.0, 1.307), (0.0, 0.0, -0.046), 0.017, m.brass, n=6)
        p.drum(0.0, 0.0, -0.027, 0.071, 0.071, 0.078, m.brass, 9)
        for j in range(7):
            a = p.moved(z=-0.048, yaw=j * 137 + i * 49.0)
            length = 0.289 + 0.15 * sin(i * 1.38 + j * 0.76)
            a.cable(
                cubic(
                    (0.0, 0.0, 0.024),
                    (0.211, 0.0, 0.0),
                    (0.114, 0.0, -length * 0.632),
                    (0.143, 0.0, -length),
                    5,
                ),
                0.021,
                m.sage,
                5,
            )
            for k in range(3):
                b = a.moved(0.132, 0.0, -(0.491 + 0.219 * k) * length, yaw=21.0 * k)
                b.drum(0.0, 0.0, 0.0, 0.077, 0.035, 0.054, m.leaf if k != 2 else m.wine, 7)
    # Green safety wash rail and a coil of warm inspection light.
    r.task(r.x, 1.328, 3.094, 1.113, lumens=1637)
    r.task(
        r.center,
        1.573,
        2.976,
        1.176,
        shade=m.brass,
        lumens=784,
        aim=-14.0,
        key="bench",
        tone=(0.364, 1.0, 0.752),
    )
    for i in range(4):
        p = m.moved(0.489, 0.612 + 0.584 * i, 3.527)
        p.beam((-0.911, 0.0, 0.414), (-0.911, 0.0, 0.0), 0.046, m.brass, n=7)
        p.beam((0.911, 0.0, 0.414), (0.911, 0.0, 0.0), 0.046, m.brass, n=7)
        arc(p.elevation(), 180.0, 360.0, 0.911, 0.068, m.brass, 0.0, ry=0.234)
        arc(p.elevation(), 181.0, 359.0, 0.902, 0.023, m.jade, 0.038, ry=0.229)
    # Luminous bedside register over a narrow checked side-wall instrument.
    p = m.moved(-1.803, 1.171, 1.596, yaw=90.0).elevation()
    p.plate(1.156, 0.871, 0.051, m.wood, 0.085)
    p.banding(1.092, 0.808, 0.036, 0.069, m.brass, 0.062)
    for i in range(5):
        f = p.moved(-0.424 + i * 0.21, 0.006, 0.049)
        f.plate(0.138, 0.644, 0.029, m.tire)
        f.box(0.0, 0.0, 0.027, 0.074, 0.521, 0.041, m.jade if i % 2 else m.warm, cut=0.029)
        for j in range(4):
            f.box(0.0, -0.166 + j * 0.103, 0.058, 0.116, 0.024, 0.031, m.graphite)
