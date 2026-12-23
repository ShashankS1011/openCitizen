"""Bell & Tern. A harbour outfitter with a suspended tender, sails and fruit."""

from math import cos, sin, pi
from ..nightlane.metal import cubic
from .shop import curve, arc, lower, needle, ledge, compact


def tern(q):
    for s in (-1.0, 1.0):
        p = q.moved(side=s)
        curve(p, (0.0, 0.014), (0.048, 0.198), (0.362, 0.102), (0.556, 0.274), 0.047, q.honey, 0.012)
        curve(p, (0.0, -0.109), (0.189, 0.093), (0.321, -0.011), (0.553, 0.274), 0.037, q.brass, 0.013)
        curve(p, (0.0, -0.259), (0.164, -0.124), (0.307, -0.381), (0.487, -0.189), 0.029, q.rose, 0.011)
    q.drum(0.0, 0.316, 0.0, 0.097, 0.097, 0.069, q.rose, 14)
    q.drum(0.0, 0.316, -0.061, 0.054, 0.054, 0.167, q.brass, 11)
    q.ring(0.0, 0.0, 0.0, 0.474, 0.474, 0.026, 0.034, q.brass, 27)


def hull(p):
    # Keel and outer chines taper at both ends. The forward sheer rises to
    # a pointed bow. Every rib continues down to a shared load-bearing strip.
    def xform(t, s, h, scale=1.0):
        rise = 0.19 * t * t + 0.124 * t**3
        half = (0.212 + 0.419 * (1.0 - t * t)) * (1.0 - 0.39 * t)
        return (2.137 * t, s * scale * half * (0.218 + 0.776 * h), rise + 0.381 * h)

    def section(t):
        return [
            xform(t, s, h)
            for s, h in (
                (-0.42, 0.0),
                (0.42, 0.0),
                (0.796, 0.228),
                (0.987, 0.614),
                (1.0, 1.0),
                (-1.0, 1.0),
                (-0.987, 0.614),
                (-0.796, 0.228),
            )
        ]

    # Transverse profiles are CCW in the YZ plane. Skin encloses the
    # flotation chamber. The deck and motor cover are separately raised.
    times = [i / 10 for i in range(-10, 11)]
    p.loft([section(t) for t in times], p.timber)
    for i, t in enumerate(times[1:-1:2]):
        q = p.moved(x=2.137 * t)
        p.cable(
            [
                xform(t, s, h, 1.014)
                for s, h in (
                    (-1.0, 1.0),
                    (-0.942, 0.576),
                    (-0.766, 0.224),
                    (-0.429, -0.014),
                    (0.417, -0.014),
                    (0.787, 0.234),
                    (0.939, 0.574),
                    (1.0, 1.0),
                )
            ],
            0.064,
            p.bronze if i % 3 else p.steel,
            7,
        )
        if i % 2:
            x, _, z = xform(t, 0.0, 1.0)
            a = xform(t, 0.84, 0.971)[1]
            q.box(0.0, 0.0, z + 0.017, 0.187, a * 2.0, 0.077, p.wood, cut=0.027)
            q.box(0.0, 0.0, z + 0.053, 0.099, a * 1.89, 0.024, p.brass, cut=0.011)
    p.cable([xform(t, 0.0, -0.054) for t in times], 0.103, p.wood, 7)
    for s in (-1.0, 1.0):
        for h, mat, w in ((1.0, p.wood, 0.093), (0.73, p.brass, 0.051), (0.538, p.rose, 0.027)):
            p.cable([xform(t, s, h, 1.027) for t in times], w, mat, 8)
        q = p.moved(-1.361, 0.267 * s, 0.464)
        q.box(0.0, 0.0, 0.079, 0.731, 0.297, 0.296, p.cobalt, cut=0.104, segments=2)
        q.box(0.0, 0.0, 0.207, 0.557, 0.246, 0.087, p.steel, cut=0.061)
        for i in range(4):
            q.box(-0.172 + i * 0.087, 0.141 * s, 0.102, 0.041, 0.03, 0.123, p.warm, cut=0.009)
    for s in (-1.0, 1.0):
        t = 0.608 * s
        x, y, z = xform(t, 1.0, 1.0)
        for sign in (-1.0, 1.0):
            p.cable(
                cubic(
                    (x, 0.0, z - 0.381),
                    (x, 1.163 * y * sign, z - 0.466),
                    (x, 1.223 * y * sign, z + 0.09),
                    (x, 0.372 * sign, 1.55),
                    13,
                ),
                0.047,
                p.tire,
                7,
            )
            p.box(x, 0.379 * sign, 1.452, 0.196, 0.176, 0.216, p.brass, cut=0.042)
    # Brass rubbing plates and the coloured harbour running lights.
    for sign in (-1.0, 1.0):
        q = p.moved(sign * 2.083)
        z = xform(0.985 * sign, 0.0, 1.0)[2]
        q.drum(0.0, 0.0, z + 0.023, 0.124, 0.124, 0.066, p.bronze, 12)
        q.drum(0.0, 0.0, z + 0.071, 0.091, 0.091, 0.074, p.jade if sign > 0 else p.rose, 12)


def lantern(q, lit):
    q.lathe([(-0.003, 0.098), (0.026, 0.127), (0.046, 0.118), (0.063, 0.102), (0.079, 0.078)], q.bronze, 12)
    q.lathe([(0.061, 0.067), (0.092, 0.103), (0.229, 0.087), (0.301, 0.074)], lit, 12)
    q.lathe([(0.274, 0.111), (0.299, 0.126), (0.331, 0.091), (0.349, 0.081), (0.378, 0.042)], q.brass, 12)
    for i in range(5):
        a = q.moved(yaw=72.0 * i)
        a.beam((0.118, 0.0, 0.037), (0.104, 0.0, 0.281), 0.017, q.graphite, n=6)
    arc(q.elevation(0.0, 0.0, 0.324), 0.0, 180.0, 0.089, 0.018, q.bronze, n=10)


def coil(q, slot, loops=5):
    q.drum(0.0, 0.0, 0.047, 0.236, 0.236, 0.139, q.wood, 14)
    q.drum(0.0, 0.0, 0.146, 0.076, 0.076, 0.139, q.brass, 10)
    for j in range(loops):
        p = q.moved(z=0.112 + j * 0.046)
        p.ring(0.0, 0.0, 0.0, 0.226, 0.226, 0.143, 0.043, slot, 19)
        p.ring(0.0, 0.0, 0.0, 0.234, 0.234, 0.021, 0.031, q.timber, 19)
    for j in range(3):
        p = q.moved(yaw=j * 120)
        p.box(0.162, 0.0, 0.183, 0.171, 0.047, 0.388, q.bronze, cut=0.017)
        p.drum(0.164, 0.0, 0.373, 0.016, 0.016, 0.033, q.steel, 7)


def fruit(q, index):
    # Ventilated shallow timber trays, wicker rails and fruit in
    # alternating offset rows. The top layer sits in the valleys below.
    q.box(0.0, 0.0, 0.048, 1.089, 0.653, 0.112, q.woodgrain, cut=0.061)
    for k in range(2):
        q.rim(0.0, 0.0, 0.079 + k * 0.096, 1.103, 0.674, 0.031, 0.061, 0.068, q.wood, 2)
    for s in (-1.0, 1.0):
        for t in (-1.0, 1.0):
            q.box(0.513 * s, 0.288 * t, 0.161, 0.089, 0.081, 0.239, q.bronze, cut=0.019)
        q.box(0.0, 0.318 * s, 0.166, 0.337, 0.048, 0.142, q.sand)
        q.box(0.0, 0.339 * s, 0.168, 0.203, 0.022, 0.041, q.wood)
    for k in range(2):
        for j in range(3 - k):
            for i in range(5 - k):
                p = q.moved(
                    (i - 2.0 + 0.5 * k) * 0.189,
                    (j - 1.0 + 0.5 * k) * 0.172,
                    0.191 + 0.128 * k,
                    yaw=29.0 * i + j * 103.0,
                )
                b = 0.094 + 0.009 * sin(index + j * 2.1 + i + 0.541)
                p.lathe(
                    [(-0.093, 0.027), (-0.062, 0.071), (0.001, b), (0.076, b * 0.631), (0.084, 0.028)],
                    [q.orange, q.red, q.sage, q.adobe][(index + (i + j % 2 == 4)) % 4],
                    8,
                )
                if k:
                    p.box(0.0, 0.0, 0.091, 0.023, 0.021, 0.041, q.wood)
                    p.moved(yaw=i * 57.0 + j * 13.0).drum(0.033, 0.0, 0.094, 0.041, 0.024, 0.011, q.leaf, 7)


def keg(q, skin):
    q.lathe(
        [(-0.003, 0.244), (0.059, 0.251), (0.218, 0.279), (0.428, 0.284), (0.608, 0.256), (0.67, 0.249)],
        skin,
        16,
    )
    for z, r in ((0.038, 0.263), (0.17, 0.287), (0.503, 0.296), (0.648, 0.261)):
        q.ring(0.0, 0.0, z, r, r, 0.031, 0.05, q.tire, 16)
    q.drum(0.0, 0.0, 0.673, 0.23, 0.23, 0.031, q.woodgrain, 15)
    q.elevation(0.0, -0.256, 0.366).drum(0.0, 0.0, 0.039, 0.116, 0.116, 0.087, q.brass, 13)
    q.elevation(0.0, -0.327, 0.366).drum(0.0, 0.0, 0.01, 0.063, 0.063, 0.079, q.bronze, 11)
    q.box(0.0, -0.358, 0.404, 0.147, 0.049, 0.081, q.steel, cut=0.011)


def textile(q, w, h, skin, lean):
    # Double-sided sewn bunting with one scalloped corner lifted by the draft.
    def point(u, t):
        return (
            (u - 0.5) * w * (1.0 - 0.482 * t) + t * lean,
            -0.031 * sin(4 * pi * u + 0.399 * t) - 0.02 * t,
            -t * h * (1.0 - 0.172 * (0.5 - abs(u - 0.5)) * 2.0) + 0.036 * t * sin(2.36 * u),
        )

    def strip(a, b, slot, y):
        for i in range(8):
            u = i / 8
            v = (i + 1) / 8
            vertices = [point(u, a), point(u, b), point(v, b), point(v, a)]
            lo = [(x, v + y, z) for x, v, z in vertices]
            hi = [(x, v + y + 0.008, z) for x, v, z in vertices]
            q.loft([lo[::-1], hi[::-1]], slot)

    strip(0.0, 0.107, q.brass, 0.0)
    strip(0.093, 0.817, skin, 0.0)
    strip(0.806, 0.867, q.linen, 0.0)
    strip(0.858, 1.0, skin, 0.0)


def fit(r):
    m = r.m
    tern(r.crest)
    # A changing canopy of real pennants marks the bay beneath the cloth shade.
    m.beam((r.a - 0.156, -0.089, 3.505), (r.b + 0.072, -0.089, 3.505), 0.086, m.bronze, n=8)
    for i in range(12):
        p = m.moved(r.a + 0.174 + i * 0.419, -0.091, 3.518)
        textile(
            p,
            0.401,
            0.656 + 0.103 * sin(2.36 * i),
            (m.wine, m.indigo, m.linen, m.sage)[i % 4],
            0.045 * cos(i),
        )
    for i in range(7):
        x = r.a + 0.174 + i * 0.76
        m.box(x, 0.134, 3.127, 0.062, 0.346, 0.879, m.wood, cut=0.014)
        m.box(x, -0.046, 3.562, 0.083, 0.052, 0.094, m.warm, cut=0.011)
        m.box(x, -0.062, 3.505, 0.093, 0.163, 0.111, m.brass, cut=0.016)
    hull(m.moved(1.191, 0.891, 2.432))
    table = lower(m, r.center, 0.448, r.span + 0.069, 0.874, 0.736, m.woodgrain, m.timber, m.brass, 29)
    for i in range(4):
        fruit(table.moved((i - 1.5) * 1.181), i)
    for s in (-1.0, 1.0):
        q = m.moved(r.center + 2.389 * s, 0.217)
        q.drum(0.0, 0.0, 1.845, 0.079, 0.079, 2.367, m.wood, 13)
        for z in (1.046, 2.201, 2.541):
            q.drum(0.0, 0.0, z, 0.093, 0.093, 0.079, m.brass, 12)
        q.beam((0.0, 0.0, 2.235), (-0.414 * s, 0.0, 2.821), 0.061, m.bronze, n=8)
        q.beam((0.0, 0.0, 2.674), (-0.392 * s, 0.0, 2.674), 0.048, m.brass, n=7)
        q.beam((-0.347 * s, 0.0, 1.902), (-0.347 * s, 0.0, 2.697), 0.021, m.tire, n=6)
        lantern(q.moved(-0.347 * s, 0.0, 1.498), m.honey)
    # Real aisles lead behind this window and past the goods on both sides.
    # Shorten the stock wall from the till end, including the solid base.
    # Four smaller bays hold the same inventory without sealing the well.
    pitch = 0.935
    width = 4 * pitch + 0.128
    p = m.moved(3.663 - width / 2, 4.594)
    base = lower(p, 0.0, -0.187, width, 0.835, 0.728, m.cobalt, m.wood, m.brass, drawers=7)
    p.box(0.0, 0.236, 2.047, width - 0.023, 0.136, 2.918, m.wood)
    for i in range(5):
        p.box((i - 2) * pitch, 0.004, 2.076, 0.094, 0.523, 2.761, m.timber, cut=0.023)
    for i in range(4):
        x = (i - 1.5) * pitch
        q = p.moved(x)
        for z in (1.528, 2.232, 2.922, 3.311):
            ledge(q.moved(z=z), pitch - 0.004, 0.549, 0.091, m.timber, m.brass)
        for j in (-1.0, 1.0):
            keg(
                compact(base.moved(x + 0.21 * j, -0.018, yaw=8 * j), 0.67),
                m.woodgrain if i % 2 else m.bronze,
            )
            coil(compact(q.moved(0.21 * j, -0.023, 1.544), 0.79), m.wood if i % 2 else m.linen)
        for j in range(3):
            lantern(q.moved((j - 1) * 0.266, -0.047, 2.231), (m.honey, m.rose, m.warm, m.jade)[i])
        for j in range(4):
            q.box(
                (j - 1.5) * 0.194,
                0.0,
                3.052,
                0.168,
                0.423,
                0.267,
                m.wine if (i + j) % 2 else m.indigo,
                cut=0.036,
                segments=2,
            )
    # End wall signal cable drums and a table of brass instruments.
    a = m.moved(3.816, 2.471, yaw=-90.0)
    p = lower(a, 0.0, -0.471, 2.281, 0.858, 0.871, m.cobalt, m.timber, m.brass)
    q = a.elevation(0.0, 0.0, 2.071)
    q.plate(2.621, 2.063, 0.073, m.wood, 0.123)
    q.banding(2.547, 1.994, 0.035, 0.109, m.brass, 0.118)
    for j in range(3):
        b = q.moved((j - 1) * 0.799, 0.362, 0.081)
        coil(b, m.linen if j % 2 else m.wine)
        for i in (-1.0, 1.0):
            b.drum(0.0, i * 0.29, 0.091, 0.069, 0.069, 0.233, m.brass, 11)
        b.cable(
            cubic(
                (0.0, 0.257, 0.214), (0.493, 0.55, 0.173), (0.381, -1.267, 0.123), (0.0, -1.025, 0.136), 14
            ),
            0.048,
            m.hide,
            7,
        )
        b.box(0.0, -1.034, 0.092, 0.176, 0.126, 0.224, m.steel, cut=0.034)
        c = p.moved((j - 1) * 0.682, 0.016)
        c.drum(0.0, 0.0, 0.09, 0.099, 0.099, 0.191, m.bronze, 12)
        needle(c.moved(z=0.195).pitched(36.0), 0.178, j * 37.0 - 49.0, m.brass, m.red, m.cobalt, 24)
    # Tied canvas stock beside the entrance. It leaves a full shoulder-width
    # aisle along the original exposed centre line all the way to the till.
    q = m.moved(-3.818, 2.087, yaw=90.0)
    lower(q, 0.0, -0.178, 2.894, 0.396, 0.678, m.cobalt, m.timber, m.brass)
    q.box(0.0, -0.082, 1.866, 2.834, 0.182, 2.644, m.wood, True)
    q.box(0.0, -0.189, 2.793, 2.921, 0.139, 0.098, m.brass)
    for i in range(6):
        a = q.moved((i - 2.5) * 0.451, -0.211, 2.79)
        textile(a, 0.441, 1.79 - 0.25 * sin(i * 2.27), [m.wine, m.indigo, m.sage, m.linen][i % 4], 0.062)
        a.box(0.0, 0.0, 0.0, 0.127, 0.164, 0.087, m.bronze, cut=0.024)
    p = m.elevation(-2.248, 4.879, 2.727)
    p.plate(2.039, 1.308, 0.095, m.indigo, 0.183)
    p.banding(1.972, 1.254, 0.046, 0.124, m.brass, 0.15)
    for i in range(6):
        q = p.moved((i - 2.5) * 0.293, 0.033, 0.097)
        q.beam((0.0, 0.424, 0.0), (0.0, -0.33, 0.108), 0.074, m.timber, n=9)
        q.box(0.0, -0.367, 0.103, 0.167, 0.347, 0.086, m.woodgrain, cut=0.041)
        q.drum(0.0, 0.376, 0.011, 0.068, 0.068, 0.089, m.brass, 9)
    lantern(r.bar, m.rose)
    # Two laced lineways follow the ceiling to the stock wall.
    for j in (-1.0, 1.0):
        q = m.moved(1.044 + 1.466 * j, 2.416, 3.814)
        q.box(0.0, 0.0, 0.0, 0.212, 4.392, 0.331, m.wood, cut=0.037)
        q.box(0.0, 0.0, -0.172, 0.142, 4.364, 0.047, m.brass)
        for i in range(3):
            a = q.moved(y=-1.806 + i * 1.419, z=-0.119)
            a.cable(
                cubic((0.0, 0.0, 0.0), (0.271, 0.269, -0.534), (0.0, 1.228, -0.646), (0.0, 1.418, 0.0), 13),
                0.047,
                m.hide,
                7,
            )
    r.task(-2.44, 2.197, 3.264, 1.774, lumens=3134)
    r.task(1.137, 3.016, 3.29, 2.333, key="rack", tone=(1.0, 0.548, 0.302), lumens=2772, aim=21.0)
