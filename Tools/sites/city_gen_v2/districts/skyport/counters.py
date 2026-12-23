"""Open-sided ticket and refreshment wagons facing local -Y.

The collision ledge runs exactly from Y=0 to .88 at hand height. Staff
enter from either side. Nothing seals the service well to the rear.
"""

from __future__ import annotations

from math import cos, sin, pi
from ...nightlane.metal import BULB, COOL, cubic, louvres
from ...waterfront_mesh import rect

DEPTH = 0.88
WIDTH = 4.36


def _millwork(m, tea):
    wood = m.timber if tea else m.cobalt
    edge = m.brass if tea else m.steel
    glow = m.warm if tea else m.arc
    m.taper(
        0.0,
        0.44,
        0.0,
        4.23,
        0.824,
        0.346,
        [(-0.021, 0.052), (0.027, 0.0), (0.114, 0.023), (0.235, 0.065)],
        m.graphite,
        n=5,
    )
    m.taper(
        0.0,
        0.44,
        0.0,
        WIDTH,
        DEPTH,
        0.387,
        [(0.182, 0.082), (0.291, 0.037), (0.767, 0.007), (0.916, 0.0)],
        wood,
        n=7,
    )
    for z, h, colour in ((0.239, 0.038, edge), (0.812, 0.025, glow), (0.859, 0.074, m.graphite)):
        m.rim(0.0, 0.44, z, 4.377, 0.896, 0.079, 0.382, h, colour, 6)
    # Cap overhangs its plinth. A channel on the back edge receives cables.
    m.taper(
        0.0,
        0.44,
        0.0,
        4.491,
        1.011,
        0.397,
        [(0.916, 0.038), (0.96, 0.0), (1.008, 0.0), (1.036, 0.032)],
        m.stone if tea else m.hull,
        n=6,
    )
    m.rim(0.0, 0.44, 0.976, 4.507, 1.029, 0.053, 0.391, 0.028, edge, 6)
    m.solid(0.0, 0.44, 0.452, WIDTH, DEPTH, 0.946, cut=0.294)
    m.solid(0.0, 0.44, 0.982, 4.468, 0.999, 0.109, cut=0.317)
    for j in range(3):
        x = (j - 1) * 1.065
        q = m.moved(x, 0.863, 0.573, 180.0).elevation()
        q.plate(0.98, 0.499, 0.033, m.graphite, 0.044)
        for i in (-1.0, 1.0):
            q.moved(0.0, i * 0.119, 0.031).plate(0.936, 0.216, 0.033, m.slate, 0.015)
            q.box(0.0, 0.051 + i * 0.119, 0.078, 0.356, 0.038, 0.036, edge, cut=0.009)
    m.box(0.0, 0.793, 1.042, 2.68, 0.088, 0.018, m.graphite, cut=0.026)
    for sign in (-1.0, 1.0):
        x = 1.669 * sign
        louvres(m.elevation(x, 0.015, 0.539), 0.26, 0.341, m.graphite, count=5)
    if tea:
        for j in range(28):
            x = (j - 13.5) * 0.101
            m.beam((x, 0.026, 0.291), (x, -0.011, 0.796), 0.058, m.bronze, 0.039, n=6)
        # A medallion keyed into the front rails, rather than a word sign.
        badge = m.elevation(0.0, 0.016, 0.549)
        badge.plate(0.641, 0.259, 0.114, m.bronze, 0.119)
        for x, r in ((-0.153, 0.039), (0.0, 0.078), (0.153, 0.039)):
            badge.drum(x, 0.0, 0.122, r, r, 0.019, m.graphite, 18)
            badge.ring(x, 0.0, 0.136, 0.91 * r, 0.91 * r, 0.011, 0.016, m.warm, 18)
    else:
        q = m.elevation(0.0, 0.012, 0.559)
        q.plate(2.729, 0.424, 0.051, m.darkport, 0.152)
        q.moved(z=0.047).plate(2.5, 0.314, 0.027, m.graphite, 0.109)
        for sign in (-1.0, 1.0):
            for j in range(5):
                x = sign * (0.358 + j * 0.173)
                q.box(x, 0.0, 0.086, 0.121, 0.057, 0.029, m.arc if j < 3 else m.slate, cut=0.011)
        q.ring(0.0, 0.0, 0.087, 0.178, 0.178, 0.039, 0.044, m.steel, 21)
        q.drum(0.0, 0.0, 0.095, 0.096, 0.096, 0.046, m.jade, 16)
    m.fixture(
        "counter", (0.0, 0.001, 2.467), (0.0, 0.0, -1.0), (1.91, 0.176), 1575, 3.88, BULB if tea else COOL
    )


def _arch(m, tea):
    trim = m.brass if tea else m.steel
    for sign in (-1.0, 1.0):
        base = m.moved(1.864 * sign, 0.637, 1.027, side=sign)
        # Machined arch shoe, articulated heel and curved front overhang.
        base.taper(
            0.0,
            0.0,
            0.0,
            0.329,
            0.429,
            0.124,
            [(-0.027, 0.021), (0.029, 0.0), (0.111, 0.027), (0.166, 0.067)],
            m.graphite,
            n=4,
        )
        spine = cubic(
            (0.0, 0.0, 0.116), (-0.036, -0.003, 1.354), (-0.363, -0.192, 1.446), (-0.824, -0.617, 1.617), 13
        )

        def plank(w, d, u, k):
            base.loft([rect(x + u, y, z, w, d, min(w, d) * 0.33, 2) for x, y, z in spine], k)

        plank(0.211, 0.237, 0.0, m.bronze if tea else m.hull)
        plank(0.06, 0.153, 0.107, m.slate)
        plank(0.033, 0.058, 0.135, m.honey if tea else m.arc)
        base.loft([rect(x, y, z, 0.223, 0.249, 0.051) for x, y, z in [*spine[::3], spine[-1]]], -1, True)
        base.beam((-0.109, -0.042, 0.609), (0.015, 0.133, 1.662), 0.078, trim, n=9)
        base.drum(0.012, 0.127, 1.607, 0.097, 0.097, 0.254, m.slate, 10)
        if tea:
            for i in range(3):
                base.ring(0.0, -0.013, 0.291 + 0.117 * i, 0.129, 0.144, 0.036, 0.042, trim, 11)
    if tea:
        m.taper(
            0.0,
            0.269,
            0.0,
            4.593,
            1.53,
            0.582,
            [(2.609, 0.111), (2.691, 0.0), (2.743, 0.009), (2.818, 0.118)],
            m.bronze,
            n=5,
        )
        for i in range(23):
            x = (i - 11) * 0.18
            m.box(x, 0.24, 2.609, 0.108, 1.234 - 0.277 * (x / 2.0) ** 4, 0.124, m.timber, cut=0.044)
        m.taper(0.0, 0.261, 0.0, 4.226, 1.36, 0.521, [(2.764, 0.011), (2.914, 0.143)], m.slate, n=5)
    else:
        m.taper(
            0.0,
            0.242,
            0.0,
            4.85,
            1.56,
            0.662,
            [(2.565, 0.112), (2.664, 0.0), (2.833, 0.003), (2.863, 0.044)],
            m.hull,
            n=7,
        )
        m.rim(0.0, 0.242, 2.714, 4.866, 1.576, 0.036, 0.667, 0.069, m.graphite, 7)
        m.rim(0.0, 0.242, 2.739, 4.878, 1.588, 0.032, 0.674, 0.023, m.arc, 7)
        m.taper(0.0, 0.24, 0.0, 4.259, 1.156, 0.548, [(2.835, 0.0), (2.938, 0.119)], m.cobalt, n=5)
    m.solid(0.0, 0.253, 2.731, 4.559, 1.452, 0.304, cut=0.44)
    m.box(0.0, 0.0, 2.559, 2.44, 0.367, 0.115, m.graphite, cut=0.136)
    m.box(0.0, 0.0, 2.501, 2.213, 0.196, 0.052, m.warm if tea else m.white, cut=0.082)


def _reader(q, k):
    q.taper(
        0.0,
        0.0,
        0.0,
        0.411,
        0.36,
        0.113,
        [(-0.015, 0.019), (0.036, 0.003), (0.089, 0.009), (0.196, 0.082)],
        q.slate,
        n=4,
    )
    e = q.elevation(0.0, -0.066, 0.218).pitched(-31.0)
    e.plate(0.413, 0.296, 0.121, q.graphite, 0.059, 0.017, 4)
    e.moved(z=0.119).plate(0.354, 0.235, 0.017, q.black, 0.044, n=3)
    e.ring(-0.091, 0.009, 0.139, 0.048, 0.048, 0.011, 0.011, k, 14)
    for j in range(3):
        e.box(
            0.064 - 0.014 * j,
            0.049 - j * 0.035,
            0.141,
            0.131 - 0.028 * j,
            0.011,
            0.009,
            q.arc if not j else q.steel,
        )
    q.solid(0.0, -0.066, 0.162, 0.377, 0.381, 0.361, cut=0.057)


def _scanner(m):
    # Actual optics are inset into a forked case, above the passenger tray.
    m.taper(
        0.0, 0.0, 0.0, 0.931, 0.724, 0.153, [(-0.014, 0.016), (0.07, 0.0), (0.097, 0.021)], m.graphite, n=4
    )
    m.moved(z=0.095).plate(0.756, 0.518, 0.027, m.steel, 0.123)
    for sign in (-1.0, 1.0):
        x = sign * 0.373
        m.taper(
            x, 0.127, 0.0, 0.182, 0.421, 0.086, [(0.047, 0.0), (0.413, 0.005), (0.495, 0.036)], m.hull, n=4
        )
        m.box(x, -0.097, 0.398, 0.067, 0.107, 0.109, m.jade, cut=0.025)
    m.solid(0.0, 0.0, 0.081, 0.913, 0.663, 0.164, cut=0.091)
    m.solid(0.0, 0.128, 0.336, 0.862, 0.32, 0.296, cut=0.058)
    for i in range(4):
        band = m.elevation(-0.186 + 0.124 * i, -0.346, 0.044)
        band.box(0.0, 0.0, 0.013, 0.079, 0.018, 0.009, m.jade if i <= 1 else m.slate)


def _orrery(m):
    # A mechanical route display. The elliptical rims have distinct planes
    # and share a central brass spindle, with no printed or extruded text.
    m.drum(0.0, 0.0, 0.073, 0.257, 0.257, 0.178, m.graphite, 20)
    m.drum(0.0, 0.0, 0.16, 0.234, 0.234, 0.04, m.brass, 20)
    m.drum(0.0, 0.0, 0.387, 0.052, 0.052, 0.428, m.steel, 10)
    for i, angle in enumerate((-18.0, 29.0, 64.0)):
        q = m.moved(z=0.748, yaw=i * 62.0).pitched(angle)
        r = 0.501 - i * 0.102
        q.ring(0.0, 0.0, 0.0, r, r, 0.027, 0.036, m.brass if i != 1 else m.arc, 36)
        q.beam((-r, 0.0, 0.0), (r, 0.0, 0.0), 0.024, m.brass, n=7)
        q.drum(r, 0.0, 0.0, 0.062, 0.062, 0.106, m.honey if i == 2 else m.white, 14)
    m.moved(z=0.749).lathe(
        [(-0.155, 0.05), (-0.106, 0.113), (0.0, 0.157), (0.102, 0.117), (0.157, 0.051)], m.cobalt, 18
    )
    m.drum(0.0, 0.0, 0.364, 0.216, 0.216, 0.733, -1, 10, True)
    m.drum(0.0, 0.0, 0.731, 0.429, 0.416, 0.658, -1, 10, True)


def ticket(m):
    _millwork(m, False)
    _arch(m, False)
    _scanner(m.moved(-1.044, 0.431, 1.032))
    _orrery(m.moved(1.141, 0.47, 1.029))
    _reader(m.moved(0.361, 0.193, 1.027, -11.0), m.jade)
    _reader(m.moved(-0.339, 0.62, 1.028, 178.0), m.arc)
    for j in range(2):
        m.box(
            -0.141 + j * 0.03, 0.174 + j * 0.038, 1.043 + 0.011 * j, 0.206, 0.162, 0.016, m.linen, cut=0.023
        )


def _cup(q, stack=1):
    for j in range(stack):
        q.moved(z=j * 0.051).lathe([(0.001, 0.044), (0.116, 0.056), (0.123, 0.057)], q.linen, 11)
    z = 0.126 + (stack - 1) * 0.051
    q.drum(0.0, 0.0, z, 0.059, 0.059, 0.015, q.graphite, 12)
    q.ring(0.0, 0.0, z - 0.048, 0.056, 0.056, 0.007, 0.029, q.bronze, 12)


def _urn(q):
    q.lathe(
        [
            (-0.012, 0.199),
            (0.044, 0.267),
            (0.088, 0.253),
            (0.133, 0.174),
            (0.461, 0.165),
            (0.532, 0.289),
            (0.583, 0.312),
            (0.919, 0.308),
            (0.992, 0.262),
            (1.056, 0.113),
        ],
        q.brass,
        18,
    )
    for z, h, r, mat in (
        (0.116, 0.046, 0.215, q.slate),
        (0.579, 0.062, 0.337, q.bronze),
        (0.858, 0.049, 0.321, q.timber),
        (0.92, 0.037, 0.319, q.tire),
        (1.057, 0.053, 0.107, q.graphite),
    ):
        q.ring(0.0, 0.0, z, r, r, 0.045, h, mat, 16)
    q.beam((0.0, -0.123, 0.407), (0.0, -0.283, 0.407), 0.071, q.slate, n=8)
    q.beam((0.0, -0.273, 0.425), (0.0, -0.273, 0.31), 0.063, q.slate, n=8)
    q.beam((0.0, -0.228, 0.482), (0.0, -0.228, 0.341), 0.023, q.graphite, n=7)
    q.drum(0.0, -0.232, 0.493, 0.07, 0.07, 0.028, q.honey, 10)
    q.elevation(0.0, -0.303, 0.723).drum(0.0, 0.0, 0.009, 0.098, 0.098, 0.051, q.graphite, 15)
    q.elevation(0.0, -0.331, 0.723).drum(0.0, 0.0, 0.013, 0.071, 0.071, 0.013, q.warm, 15)
    for side in (-1.0, 1.0):
        p = cubic(
            (side * 0.249, 0.0, 0.904),
            (side * 0.47, 0.014, 0.922),
            (side * 0.449, 0.0, 0.611),
            (side * 0.258, 0.0, 0.631),
            10,
        )
        q.cable(p, 0.045, q.wood, 7)
    q.drum(0.0, 0.0, 0.537, 0.317, 0.317, 1.064, -1, 11, True)


def tea(m):
    _millwork(m, True)
    _arch(m, True)
    _urn(m.moved(1.127, 0.446, 1.035))
    _reader(m.moved(-0.399, 0.19, 1.032, 14.0), m.warm)
    q = m.moved(-1.191, 0.382, 1.033, -4.0)
    q.plate(0.797, 0.621, 0.062, m.wood, 0.084)
    for i in range(3):
        for j in range(2):
            _cup(q.moved((i - 1) * 0.214, j * 0.222 - 0.09, 0.056), 1 + (i + 2 * j) % 4)
    q.solid(0.0, 0.0, 0.153, 0.708, 0.515, 0.292, cut=0.053)
    _cup(m.moved(0.427, 0.166, 1.034))
    # Nested pendant baskets carry small warm lamps clear of the counter.
    for x, h in ((-1.497, 0.256), (-0.791, 0.395)):
        q = m.moved(x, -0.093, 2.614 - h)
        q.beam((0.0, 0.0, 0.0), (0.0, 0.0, h), 0.033, m.graphite, n=6)
        q.drum(0.0, 0.0, -0.013, 0.107, 0.107, 0.081, m.graphite, 13)
        q.drum(0.0, 0.0, -0.158, 0.118, 0.118, 0.238, m.warm, 13)
        for i in range(10):
            a = i * pi / 5
            q.beam(
                (0.087 * cos(a), 0.087 * sin(a), 0.0),
                (0.164 * cos(a), 0.164 * sin(a), -0.308),
                0.021,
                m.brass,
                n=5,
            )
        q.ring(0.0, 0.0, -0.312, 0.179, 0.179, 0.031, 0.036, m.wood, 13)
