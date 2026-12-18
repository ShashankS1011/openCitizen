"""Zenith. Harbour navigation survey, tide charts and mechanical star fixes."""

from math import sin
from .shop import halo, lower, line, arc


def star(q, r, bright, n=4):
    """A folded compass rose built from alternating metal fins."""
    for i in range(2 * n):
        p = q.moved(yaw=180 * i / n)
        end = (0.0, r * (1.0 if i % 2 else 0.648), 0.013)
        a, b = (-0.111 * r, 0.124 * r, -0.004), (0.111 * r, 0.124 * r, -0.004)
        k = (0.0, 0.0, 0.152 * r)
        p.face((a, k, end), q.brass if i % 2 else q.steel)
        p.face((k, b, end), bright if i % 2 else q.bronze)
        p.face((a, end, b), q.bronze)
        p.face((a, b, k), q.wood)
    q.drum(0.0, 0.0, 0.016, 0.163 * r, 0.163 * r, 0.125 * r, q.brass, 12)
    q.drum(0.0, 0.0, 0.13 * r, 0.093 * r, 0.093 * r, 0.099 * r, q.arc, 10)


def rose(q):
    star(q, 0.389, q.rose)
    halo(q, 0.438, q.brass, 6, 0.024)
    arc(q, 19.0, 161.0, 0.289, 0.026, q.rose, 0.012, 13)
    arc(q, -163.0, -16.0, 0.288, 0.027, q.rose, 0.012, 13)


def polar(q, r):
    q.drum(0.0, 0.0, 0.029, r, r, 0.086, q.graphite, 32)
    q.drum(0.0, 0.0, 0.077, r * 0.931, r * 0.931, 0.047, q.cobalt, 32)
    for j, t in enumerate((0.289, 0.489, 0.72, 0.949)):
        q.ring(
            0.0,
            0.0,
            0.097,
            t * r,
            t * r,
            0.009 if j < 3 else 0.039,
            0.028,
            (q.brass, q.bronze, q.arc, q.brass)[j],
            32,
        )
    for i in range(32):
        p = q.moved(yaw=i * 11.25, z=0.102)
        p.box(
            0.0,
            0.792 * r,
            0.007,
            0.015,
            (0.163 if i % 4 == 0 else 0.081) * r,
            0.026,
            q.rose if i % 4 == 0 else q.enamel,
        )
        if i % 4 == 0:
            p.box(0.0, r * 0.427, 0.002, 0.007, 0.537 * r, 0.014, q.brass)
            p.drum(0.0, 0.951 * r, 0.016, 0.019, 0.019, 0.021, q.steel, 7)
    star(q.moved(z=0.104), r * 0.661, q.rose)
    for a, b in ((0.62, 0.322), (-0.433, 0.129), (0.375, 0.155), (-0.579, -0.352), (-0.149, 0.582)):
        p = q.moved(a * r, b * r, 0.094)
        p.drum(0.0, 0.0, 0.016, 0.036, 0.036, 0.036, q.brass, 8)
        p.drum(0.0, 0.0, 0.033, 0.019, 0.019, 0.022, q.arc, 7)


def armillary(p):
    # Three independent gimbals and brass planet carriages share an inclined axle.
    p.lathe(
        [
            (-0.003, 0.267),
            (0.029, 0.274),
            (0.047, 0.241),
            (0.074, 0.234),
            (0.095, 0.119),
            (0.153, 0.089),
            (0.179, 0.132),
            (0.201, 0.126),
            (0.242, 0.081),
        ],
        p.brass,
    )
    p.drum(0.0, 0.0, 0.253, 0.126, 0.126, 0.056, p.wood, 14)
    centre = p.moved(z=0.817)
    halo(centre.elevation(), 0.563, p.bronze, 40, 0.043)
    q = centre.moved(yaw=24.0).pitched(18.0)
    q.beam((0.0, 0.0, -0.602), (0.0, 0.0, 0.555), 0.044, p.steel, n=8)
    for i, (radius, yaw, tilt) in enumerate(((0.478, 0.0, 0.0), (0.404, 126.0, 39.0), (0.259, 43.0, -26.0))):
        b = q.moved(yaw=yaw).pitched(tilt)
        b.ring(0.0, 0.0, 0.0, radius, radius, 0.024, 0.054, p.brass, 34)
        b.ring(0.0, 0.0, 0.001, radius + 0.006, radius + 0.006, 0.009, 0.015, p.rose if i == 1 else p.arc, 34)
        for j in range(10):
            a = b.moved(yaw=36.0 * j)
            a.box(0.0, radius - 0.009, 0.022, 0.013, 0.042, 0.071, p.wood)
        a = b.moved(yaw=72.0 + i * 37.0).moved(0.0, radius)
        a.lathe(
            [(-0.061, 0.031), (-0.033, 0.062), (0.0, 0.069), (0.041, 0.062), (0.063, 0.029)],
            [p.enamel, p.blue, p.rose][i],
            11,
        )
        b.beam((0.0, 0.0, 0.0), (0.0, -radius, 0.0), 0.022, p.bronze, n=7)
    for sign in (-1.0, 1.0):
        b = centre.moved(x=0.519 * sign)
        b.elevation().drum(0.0, 0.0, 0.024, 0.089, 0.089, 0.124, p.brass, 12)
        b.beam((0.0, 0.0, 0.0), (0.0, 0.327, 0.0), 0.044, p.steel, n=7)
    q.lathe(
        [
            (-0.132, 0.022),
            (-0.108, 0.076),
            (-0.061, 0.124),
            (0.0, 0.141),
            (0.058, 0.124),
            (0.118, 0.074),
            (0.131, 0.031),
        ],
        p.arc,
    )
    q.ring(0.0, 0.0, 0.0, 0.164, 0.164, 0.039, 0.034, p.bronze, 20)


def survey(q):
    # Curved relief of the channel islands in a draughting jig.
    q.plate(1.459, 0.817, 0.069, q.wood, 0.069)
    q.banding(1.406, 0.784, 0.046, 0.101, q.brass, 0.059)
    q.box(0.0, 0.0, 0.078, 1.296, 0.689, 0.026, q.cobalt, cut=0.041)
    for i in range(11):
        q.box(0.111 * (i - 5), 0.0, 0.092, 0.004, 0.676, 0.005, q.arc)
    for j in range(6):
        q.box(0.0, 0.107 * (j - 2.5), 0.093, 1.276, 0.003, 0.004, q.brass)
    for i, (x, y, r, t) in enumerate(
        (
            (-0.427, 0.118, 0.199, 39.0),
            (0.049, 0.031, 0.238, -15.0),
            (0.294, -0.079, 0.171, 31.0),
            (-0.416, -0.139, 0.106, 18.0),
            (0.471, 0.201, 0.139, -29.0),
            (-0.083, -0.22, 0.103, 52.0),
        )
    ):
        p = q.moved(x, y, 0.094, t)
        for j in range(4):
            a = r * (1.0 - 0.172 * j)
            p.drum(
                0.012 * j,
                0.007 * j,
                0.014 * j,
                a,
                0.568 * a,
                0.018,
                (p.blue, p.sage, p.brass, p.enamel)[j],
                8,
                False,
            )
    for s in (-1.0, 1.0):
        q.beam((0.673 * s, -0.413, 0.101), (0.673 * s, 0.412, 0.101), 0.076, q.bronze, n=10)
        for y in (-0.358, 0.347):
            q.beam((0.673 * s, y - 0.018, 0.101), (0.673 * s, y + 0.019, 0.101), 0.102, q.steel, n=9)
    for s in (-1.0, 1.0):
        q.box(0.675 * s, 0.188, 0.139, 0.087, 0.081, 0.118, q.wood, cut=0.013)
    q.beam((-0.702, 0.188, 0.167), (0.696, 0.188, 0.167), 0.031, q.brass, n=7)
    q.box(-0.191, 0.188, 0.169, 0.104, 0.126, 0.069, q.graphite, cut=0.023)
    q.drum(-0.191, 0.188, 0.215, 0.048, 0.048, 0.059, q.steel, 12)
    q.drum(-0.191, 0.188, 0.245, 0.029, 0.029, 0.018, q.rose, 12)


def archives(m):
    # Open pockets stop above the operator standing area.
    up = m.elevation(-0.791, 2.874, 2.627)
    up.plate(1.661, 0.935, 0.058, m.wood, 0.065)
    up.banding(1.606, 0.906, 0.037, 0.208, m.brass, 0.052)
    for i in range(4):
        up.box((i - 1.5) * 0.305, 0.0, 0.156, 0.033, 0.849, 0.243, m.wood)
    for i in range(2):
        up.box(0.0, (i - 0.5) * 0.274, 0.159, 1.519, 0.031, 0.24, m.wood)
    for i in range(5):
        for j in range(3):
            roll = up.moved((i - 2) * 0.303, (j - 1) * 0.275, 0.05)
            if (2 * i + j) % 5 == 2:
                roll.box(0.0, -0.032, 0.087, 0.257, 0.162, 0.231, roll.indigo, cut=0.021)
                roll.box(0.0, -0.015, 0.191, 0.123, 0.046, 0.039, roll.brass)
                continue
            d = 0.211 + 0.042 * sin(i * 0.827 + j * 3.0)
            roll.ring(
                0.0, 0.0, 0.51 * d, 0.106, 0.106, 0.047, d, roll.linen if (i + j) % 3 else roll.blue, 12
            )
            roll.ring(0.0, 0.0, d, 0.113, 0.113, 0.027, 0.022, roll.bronze, 12)
            roll.drum(0.0, 0.0, d - 0.011, 0.058, 0.058, 0.028, roll.tire, 10)


def fit(r):
    m = r.m
    rose(r.crest)
    deck = lower(m, r.center, 0.714, r.span + 0.067, 1.087, 0.835, m.graphite, m.cobalt, m.brass)
    # The steel side frames follow the same cut as the brass celestial dial.
    arch = m.elevation(r.center, 0.09, 2.284)
    for s in (-1.0, 1.0):
        p = arch.moved(side=s)
        line(p, [(0.767, -1.533), (0.767, 0.092), (0.281, 0.673), (-0.034, 0.673)], 0.124, m.cobalt, n=6)
        line(p, [(0.711, -1.501), (0.711, 0.076), (0.229, 0.629), (-0.01, 0.629)], 0.033, m.arc, 0.046)
        for i in range(5):
            p.beam(
                (0.724 - i * 0.067, 0.321 + i * 0.084, 0.0), (0.724 - i * 0.067, 0.744, 0.0), 0.041, m.brass
            )
    # Gold orbit paths cross the solid web above the aperture.
    sky = m.elevation(r.center, 0.002, 3.311)
    for i in range(3):
        a = sky.moved(yaw=-19.0 + i * 17.0)
        arc(
            a,
            -180.0,
            179.0,
            0.717 - 0.079 * i,
            0.027,
            m.brass if i != 1 else m.rose,
            0.031 + i * 0.014,
            25,
            0.112,
        )
        f = a.moved(0.0, 0.112, 0.031 + i * 0.014)
        f.drum(0.0, 0.0, 0.0, 0.048, 0.048, 0.046, m.rose if i == 0 else m.brass, 11)
        for sign in (-1.0, 1.0):
            a.drum(0.691 * sign, 0.0, 0.018, 0.042, 0.042, 0.124, m.steel, 8)
    armillary(deck.moved(0.019, -0.059))
    q = m.elevation(0.868, 2.874, 2.017)
    polar(q, 0.745)
    for sign in (-1.0, 1.0):
        p = q.moved(0.753 * sign, z=0.01)
        p.box(0.0, 0.0, 0.016, 0.069, 2.309, 0.158, m.bronze, cut=0.029)
        for j in range(4):
            p.box(0.0, -1.058 + j * 0.689, 0.019, 0.114, 0.106, 0.169, m.steel, cut=0.019)
    table = lower(m, 0.892, 2.234, 1.597, 0.831, 0.766, m.cobalt, m.wood, m.brass, 12)
    table.box(0.0, 0.026, 0.152, 1.131, 0.316, 0.309, m.graphite, cut=0.042)
    survey(table.moved(z=0.257).pitched(23.0))
    archives(m)
    # A drawing suspended on two end battens. The chart hangs on the side
    # wall and is legible from the entry even when the roller is at rest.
    p = m.moved(-1.816, 1.156, 1.599, yaw=90.0).elevation()
    p.plate(1.279, 1.461, 0.043, m.wood, 0.047)
    p.box(0.0, 0.0, 0.052, 1.115, 1.384, 0.029, m.linen)
    polar(p.moved(z=0.061), 0.476)
    for j in (-1.0, 1.0):
        p.beam((-0.649, 0.669 * j, 0.059), (0.649, 0.669 * j, 0.059), 0.138, m.wood, n=10)
        for sign in (-1.0, 1.0):
            x = sign * 0.562
            p.beam((x - 0.027, 0.669 * j, 0.059), (x + 0.027, 0.669 * j, 0.059), 0.162, m.brass, n=10)
    for i in range(7):
        p.box(-0.484 + i * 0.159, -0.531, 0.067, 0.051, 0.024, 0.012, m.bronze)
    # Archive reader over the standing pocket, with two independently
    # supported sets of pointers and a projected run to the north.
    p = m.elevation(-0.706, 2.872, 1.64)
    p.plate(1.229, 0.491, 0.014, m.graphite, 0.11, n=3)
    p.banding(1.176, 0.427, 0.014, 0.023, m.brass, 0.091)
    points = [(-0.48, 0.006), (-0.381, 0.118), (-0.069, -0.09), (0.192, 0.114), (0.296, -0.038), (0.46, 0.04)]
    line(p, points, 0.012, m.arc, 0.016)
    for i, (x, y) in enumerate(points):
        p.drum(x, y, 0.021, 0.034, 0.034, 0.021, m.rose if i % 2 else m.brass, 8)
    for k in (-1.0, 1.0):
        q = r.bar.moved(0.31 * k, 0.018)
        q.beam((-0.126, 0.0, 0.042), (0.131, 0.0, 0.042), 0.089, m.linen, n=9)
        q.beam((-0.031, 0.0, 0.042), (0.032, 0.0, 0.042), 0.099, m.bronze, n=9)
    # Paired carriage arrests avoid a free end to the orrery axle.
    for s in (-1.0, 1.0):
        f = deck.moved(0.519 * s, 0.266)
        f.beam((0.0, 0.0, -0.008), (0.0, 0.0, 0.831), 0.058, m.steel, n=8)
        for z in (0.038, 0.748):
            f.drum(0.0, 0.0, z, 0.057, 0.057, 0.082, m.bronze, 10)
    # Calibrated angle arcs across the pocket wall.
    q = m.moved(1.803, 1.328, 1.889, yaw=-90.0).elevation()
    q.plate(1.969, 2.352, 0.036, m.graphite, 0.104)
    q.banding(1.918, 2.302, 0.042, 0.056, m.bronze, 0.095)
    for i in range(5):
        a = q.moved(x=(i - 2) * 0.339, z=0.046)
        a.box(0.0, 0.0, 0.0, 0.086, 2.027, 0.042, m.tire)
        a.box(0.0, 0.0, 0.011, 0.018, 1.932, 0.031, m.brass)
        a.box(0.0, 0.69 * sin(2.4 * i - 0.6), 0.031, 0.172, 0.099, 0.082, m.steel, cut=0.023)
        a.box(0.0, 0.69 * sin(2.4 * i - 0.6), 0.072, 0.12, 0.024, 0.009, m.arc if i % 2 else m.rose)
    for i in range(4):
        arc(q, 27.0, 153.0, 0.873, 0.027, m.brass, 0.067, ry=0.864 - i * 0.132)
    r.task(r.x, 1.016, 3.182, 1.076, lumens=1832)
    r.task(0.874, 1.856, 3.137, 1.341, key="bench", tone=(1.0, 0.416, 0.537), lumens=934, aim=34.0)
    for i in range(3):
        p = m.moved(0.0, 1.128 + 0.615 * i, 3.572)
        p.ring(0.0, 0.0, 0.0, 1.476, 0.611, 0.064, 0.123, m.brass, 25)
        p.ring(0.0, 0.0, -0.061, 1.461, 0.607, 0.037, 0.031, m.rose, 25)
        for s in (-1.0, 1.0):
            p.beam((1.441 * s, 0.0, 0.0), (1.441 * s, 0.0, 0.386), 0.036, m.graphite, n=7)
