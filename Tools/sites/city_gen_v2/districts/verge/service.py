"""A market gardener's potting bench on the verge of a working street."""

from __future__ import annotations

from math import sin, cos, tau
from ...nightlane.metal import cubic
from .hardware import trough, pot, light
from .plants import rosette, bush, fringe


def filter_cart(q):
    # The return hose is wound on a forward-facing reel. A loose last turn
    # runs back to the valve bank above the wash tray.
    q.taper(
        0.0, 0.0, 0.0, 1.427, 1.076, 0.159, [(-0.041, 0.067), (0.083, 0.0), (0.197, 0.034)], q.graphite, n=3
    )
    tank = q.moved(-0.119, 0.126)
    tank.lathe(
        [
            (0.164, 0.341),
            (0.264, 0.396),
            (0.414, 0.468),
            (1.343, 0.451),
            (1.519, 0.369),
            (1.616, 0.194),
            (1.651, 0.115),
        ],
        q.orange,
        20,
    )
    for z, r in ((0.413, 0.489), (0.576, 0.488), (1.141, 0.476), (1.328, 0.471)):
        tank.ring(0.0, 0.0, z, r, r, 0.076, 0.064, q.tire if z < 0.5 else q.graphite, 19)
    tank.drum(0.0, 0.0, 1.666, 0.167, 0.167, 0.119, q.brass, 12)
    tank.drum(0.0, 0.0, 1.781, 0.083, 0.083, 0.188, q.graphite, 9)
    valve = tank.moved(0.0, -0.027, 1.838).pitched(19.0)
    valve.ring(0.0, 0.0, 0.0, 0.206, 0.206, 0.031, 0.048, q.red, 17)
    for k in range(3):
        a = k * tau / 3.0
        valve.beam((0.0, 0.0, 0.0), (0.19 * cos(a), 0.19 * sin(a), 0.0), 0.031, q.red)
    tank.drum(0.0, 0.0, 0.911, 0.452, 0.452, 1.559, -1, 10, True)
    q.solid(0.0, 0.0, 0.104, 1.326, 1.063, 0.268, cut=0.164)
    for s in (-1.0, 1.0):
        q.box(s * 0.599, 0.0, 0.421, 0.151, 0.733, 0.622, q.graphite, cut=0.034)
        q.box(s * 0.599, -0.27, 0.547, 0.166, 0.094, 0.293, q.orange, cut=0.022)
    q.cable(
        [
            (-0.596, 0.112, 0.431),
            (-0.596, 0.178, 1.291),
            (-0.577, 0.221, 1.483),
            (-0.421, 0.217, 1.539),
            (-0.202, 0.174, 1.563),
        ],
        0.084,
        q.brass,
        6,
    )
    reel = q.elevation(0.161, -0.279, 0.817)
    reel.drum(0.0, 0.0, 0.052, 0.281, 0.281, 0.32, q.tire, 14)
    for j in range(3):
        reel.ring(0.0, 0.0, 0.061 + j * 0.076, 0.349, 0.349, 0.097, 0.067, q.blue, 19)
    for z in (-0.027, 0.284):
        reel.ring(0.0, 0.0, z, 0.417, 0.417, 0.064, 0.046, q.graphite, 20)
        for i in range(5):
            k = reel.moved(yaw=i * 72.0)
            k.box(0.199, 0.0, z, 0.393, 0.053, 0.037, q.brass, cut=0.013)
    reel.drum(0.0, 0.0, 0.256, 0.136, 0.136, 0.173, q.orange, 12)
    reel.drum(0.0, 0.0, 0.335, 0.077, 0.077, 0.047, q.graphite, 6)
    q.solid(0.139, -0.325, 0.813, 0.833, 0.451, 0.782, cut=0.123)
    # Mechanical dial with a guarded stem and a single painted needle.
    dial = tank.elevation(0.0, -0.381, 1.414)
    dial.drum(0.0, 0.0, 0.043, 0.177, 0.177, 0.19, q.tire, 17)
    dial.drum(0.0, 0.0, 0.133, 0.139, 0.139, 0.026, q.weathered, 17)
    dial.ring(0.0, 0.0, 0.144, 0.172, 0.172, 0.042, 0.052, q.brass, 17)
    for k in range(8):
        dial.moved(yaw=35.0 + k * 25.0).box(
            0.102, 0.0, 0.148, 0.031, 0.014, 0.014, q.red if k > 5 else q.tire
        )
    dial.moved(yaw=91.0).box(0.043, 0.0, 0.161, 0.14, 0.017, 0.018, q.red)
    dial.drum(0.0, 0.0, 0.169, 0.027, 0.027, 0.028, q.graphite, 8)


def bench(m):
    q = m.moved(0.069, 0.719)
    for s in (-1.0, 1.0):
        for u in (-1.0, 1.0):
            p = q.moved(0.861 * s, u * 0.377)
            p.box(0.0, 0.0, 0.583, 0.097, 0.099, 0.707, q.graphite, cut=0.023)
            f = p.elevation(0.0, -0.039, 0.169)
            f.drum(0.0, 0.0, 0.0, 0.149, 0.149, 0.127, m.tire, 12)
            f.drum(0.0, 0.0, 0.063, 0.081, 0.081, 0.034, m.brass, 9)
        q.box(0.0, 0.401 * s, 0.359, 2.061, 0.069, 0.163, q.orange, cut=0.014)
        f = q.moved(0.968 * s, 0.018)
        f.beam((0.0, -0.327, 0.381), (0.0, 0.383, 0.929), 0.064, q.brass)
    q.box(0.0, 0.0, 0.337, 2.026, 0.91, 0.11, q.graphite, cut=0.063)
    q.box(0.0, 0.0, 0.936, 2.167, 0.962, 0.131, q.graphite, cut=0.074)
    q.box(0.0, 0.0, 0.997, 2.12, 0.942, 0.034, q.weathered, cut=0.056)
    q.solid(0.0, 0.0, 0.502, 2.074, 0.957, 1.003, cut=0.092)
    # The water line is loosely coiled on the shelf below the bench.
    for i in range(4):
        q.moved(-0.195 + 0.025 * i, 0.0, 0.409 + i * 0.068, yaw=7.0 - 4.0 * i).ring(
            0.0, 0.0, 0.0, 0.528, 0.321, 0.088, 0.078, q.blue, 17
        )
    for x, r in ((0.548, 0.136), (0.796, 0.116)):
        f = q.moved(x, -0.168)
        for i in range(3):
            a = 0.382 + 0.074 * i
            f.lathe([(a, 0.582 * r), (a + 0.196, 0.947 * r), (a + 0.221, r)], q.orange, 9)
    # Real apron folds hang from the stainless worktop.
    sections = []
    for i in range(10):
        x = 0.6 - 0.047 * i
        curl = sin(i * 1.169)
        y = -0.489 - 0.024 * curl
        z = 0.566 + 0.041 * curl + 0.014 * i
        sections.append(
            [
                (x, y - 0.011, z),
                (x, y - 0.009, 0.948),
                (x, -0.39, 1.008),
                (x, -0.454, 0.912),
                (x, y + 0.011, z),
            ]
        )
    # Reversed X section uses the opposite winding.
    q.loft(sections, m.red)
    q.box(0.385, -0.474, 0.976, 0.511, 0.081, 0.039, q.brass, cut=0.019)
    for i in range(4):
        x = -0.781 + i * 0.405
        y = 0.169 - 0.211 * (i % 2)
        f = q.moved(x, y, 1.012)
        z = pot(f, 0.176, 0.229, q.orange if i != 2 else q.blue, n=10)
        rosette(f, 0.0, 0.0, z, 0.25, 0.319 + 0.097 * i, 11 + i, n=11, broad=i % 2 == 0)
    # Flexible pipe from the reel to the valve block.
    q.cable(
        cubic(
            (-1.847, -0.517, 0.783),
            (-1.793, -0.553, 0.104),
            (-1.263, -0.511, 0.078),
            (-1.26, -0.463, 0.777),
            13,
        )
        + cubic(
            (-1.26, -0.463, 0.777),
            (-1.286, -0.317, 1.229),
            (-1.214, 0.137, 1.379),
            (-0.893, 0.321, 1.213),
            10,
        )[1:],
        0.069,
        q.blue,
        7,
    )
    q.box(-0.866, 0.318, 1.121, 0.174, 0.154, 0.255, q.brass, cut=0.031)
    q.drum(-0.856, 0.321, 1.264, 0.082, 0.082, 0.064, q.red, 8)


def rack(m):
    p = m.moved(0.0, 1.391)
    for s in (-1.0, 1.0):
        x = -1.172 if s < 0 else 0.996
        f = p.moved(x)
        f.box(0.0, 0.0, 1.389, 0.124, 0.156, 2.147, m.graphite, cut=0.028)
        f.box(0.0, -0.063, 1.467, 0.133, 0.097, 0.444, m.orange, cut=0.017)
        f.beam((0.0, -0.016, 2.069), (0.0, -0.622, 2.396), 0.056, m.brass)
        f.box(0.0, -0.299, 2.414, 0.102, 0.844, 0.093, m.graphite, cut=0.023)
        f.solid(0.0, 0.0, 1.389, 0.118, 0.139, 2.15)
    p.box(-0.093, -0.614, 2.401, 2.473, 0.141, 0.125, m.orange, cut=0.051)
    p.box(-0.08, -0.61, 2.325, 1.711, 0.127, 0.041, m.arc, cut=0.019)
    p.cable(
        cubic(
            (-0.992, -0.61, 2.384),
            (-0.421, -0.579, 1.804),
            (0.294, -0.358, 2.113),
            (0.903, -0.609, 2.387),
            11,
        ),
        0.023,
        m.tire,
        5,
    )
    p.drum(-0.811, -0.611, 2.29, 0.041, 0.041, 0.161, m.brass, 8)
    light(p.moved(-0.811, -0.61, 2.223), 0.144, cool=True)
    # Cuttings hung to dry on a short cord in the shade.
    p.drum(-0.399, -0.087, 1.886, 0.019, 0.019, 0.266, m.brass, 6)
    harvest = p.moved(-0.399, -0.087, 1.811).pitched(180.0)
    rosette(harvest, 0.0, 0.0, 0.0, 0.206, 0.399, 77, n=17, broad=True)
    harvest.drum(0.0, 0.0, 0.045, 0.058, 0.058, 0.061, m.red, 9)
    # A fork, two probes and a short scoop hang above the seedlings.
    p.box(0.0, -0.028, 1.994, 2.254, 0.093, 0.088, m.brass, cut=0.022)
    for i in range(4):
        f = p.moved(0.194 + i * 0.185, -0.113, 1.989, yaw=13.0 - i * 5.0)
        f.ring(0.0, 0.0, 0.0, 0.066, 0.066, 0.019, 0.031, m.graphite, 10)
        f.drum(0.0, -0.029, -0.114, 0.035, 0.035, 0.236, m.orange, 7)
        f.box(0.0, -0.034, -0.292, 0.027, 0.021, 0.177, m.brass)
        if i in (0, 2):
            f.box(0.0, -0.034, -0.391, 0.111, 0.047, 0.138, m.weathered, cut=0.019)
        else:
            for k in (-1, 0, 1):
                f.box(0.037 * k, -0.034, -0.398, 0.018, 0.021, 0.122, m.weathered)
            f.box(0.0, -0.034, -0.354, 0.106, 0.028, 0.033, m.brass)


def build(m):
    bed = m.moved(0.0, 1.432)
    z = trough(bed, 5.773, 0.677, 0.494, m.weathered, cut=0.175, n=2)
    for i in range(9):
        x = (i - 4) * 0.594
        rosette(m, x, 1.371, z, 0.387, 0.759 + 0.321 * sin(i * 1.473), 34 + i, n=13)
    for x in (-2.231, 1.736, 2.308):
        bush(m, x, 1.239, z, 1.351 + 0.113 * x, 0.496, 57 + int(x * 17), stems=2)
    filter_cart(m.moved(-1.941, 0.767))
    bench(m)
    rack(m)
    f = m.moved(1.982, 0.782)
    top = trough(f, 1.441, 0.991, 0.778, m.orange, cut=0.16, n=2)
    for i in range(4):
        f.box((i - 1.5) * 0.341, -0.446, 0.42, 0.073, 0.109, 0.548, m.graphite, cut=0.012)
        fringe(f, (i - 1.5) * 0.303, -0.254, top, 0.381, 0.487, 119 + i)
        rosette(f, (i - 1.5) * 0.316, 0.083, top, 0.458, 0.932 - i * 0.063, 68 + i, n=16, broad=True)
    for i in range(3):
        g = f.moved((i - 1) * 0.341, -0.488, 0.314)
        for j in range(3):
            g.box(0.0, 0.0, 0.067 * j, 0.181, 0.043, 0.027, m.tire, cut=0.012)
        g.box(0.0, 0.0, 0.269, 0.197, 0.041, 0.059, m.weathered, cut=0.014)
        g.box(0.049, -0.021, 0.269, 0.071, 0.024, 0.027, m.arc, cut=0.008)
    bush(f, 0.19, 0.026, top, 1.316, 0.693, 14)
