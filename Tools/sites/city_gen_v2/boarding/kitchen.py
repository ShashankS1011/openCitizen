"""One shared cooker, plate rack, low sink and three mismatched place settings."""

from math import cos
from ..nightlane.metal import cubic
from .craft import wheel, pad, handle, drawer, hand, spot, PEARL, GLOW
from .textiles import hanging
from .plan import FLOOR


def cup(p, slot):
    p.lathe(
        [(-0.003, 0.043), (0.027, 0.058), (0.121, 0.063), (0.127, 0.061), (0.124, 0.049), (0.035, 0.041)],
        slot,
        8,
    )
    p.drum(0.0, 0.0, 0.103, 0.052, 0.052, 0.01, p.wood, 8)
    p.cable(
        [
            (0.046, 0.0, 0.091),
            (0.097, 0.0, 0.092),
            (0.113, 0.0, 0.061),
            (0.104, 0.0, 0.029),
            (0.034, 0.0, 0.031),
        ],
        0.016,
        slot,
        5,
    )


def crock(q, j):
    r = 0.093 + 0.016 * (j % 3)
    h = 0.172 + 0.097 * (j % 2) + 0.059 * (j % 3)
    q.lathe(
        [(-0.003, 0.77 * r), (0.033, r), (0.741 * h, r), (0.941 * h, 0.71 * r), (h, 0.763 * r)],
        (q.enamel, q.orange, q.cobalt, q.timber)[j % 4],
        9,
    )
    q.drum(0.0, 0.0, 0.472 * h, r * 1.049, r * 1.049, h * 0.134, q.bronze, 9)
    q.drum(0.0, 0.0, h, 0.811 * r, 0.811 * r, 0.043, q.tire, 10)
    q.drum(0.0, 0.0, h + 0.029, 0.341 * r, 0.341 * r, 0.028, q.steel, 8)


def bowl(p, soup=False, slot=None):
    slot = p.enamel if slot is None else slot
    p.lathe(
        [
            (-0.003, 0.069),
            (0.013, 0.076),
            (0.029, 0.098),
            (0.096, 0.154),
            (0.107, 0.157),
            (0.108, 0.147),
            (0.031, 0.081),
        ],
        slot,
        10,
    )
    p.ring(0.0, 0.0, 0.094, 0.156, 0.156, 0.014, 0.018, p.bronze, 10)
    if soup:
        p.drum(0.0, 0.0, 0.083, 0.132, 0.132, 0.014, p.orange, 9)
        for j in range(5):
            f = p.moved(yaw=71.0 * j)
            f.box(0.046, 0.014, 0.091, 0.039, 0.026, 0.018, p.fabric if j % 2 else p.linen, cut=0.009)
        for j in range(2):
            p.beam((0.0, 0.012 * j, 0.082), (-0.167, -0.033 + 0.025 * j, 0.29), 0.011, p.timber, n=5)


def teapot(q):
    q.lathe(
        [(-0.002, 0.117), (0.024, 0.143), (0.103, 0.178), (0.18, 0.156), (0.234, 0.123), (0.24, 0.089)],
        q.blue,
        12,
    )
    q.drum(0.0, 0.0, 0.239, 0.117, 0.117, 0.036, q.bronze, 12)
    q.drum(0.0, 0.0, 0.274, 0.056, 0.056, 0.063, q.wood, 9)
    q.cable(
        cubic((-0.139, 0.0, 0.098), (-0.311, 0.0, 0.124), (-0.224, 0.0, 0.257), (-0.369, 0.0, 0.281), 7),
        lambda t: 0.114 - 0.043 * t,
        q.enamel,
        7,
    )
    q.cable(
        cubic((0.0, -0.156, 0.151), (0.0, -0.29, 0.683), (0.0, 0.29, 0.683), (0.0, 0.156, 0.151), 10),
        0.039,
        q.bronze,
        6,
    )
    q.drum(0.0, 0.0, 0.041, 0.157, 0.157, 0.036, q.tire, 11)


def oven(p, night):
    panel, joinery, tint, lamp = hand(p, night)
    pad(p, 0.951, 0.927, 2.511, p.tire, 0.081, 0.029)
    a = p.elevation(0.0, -0.451, 0.778)
    a.plate(0.927, 1.404, 0.093, panel, 0.109, 0.026)
    a.moved(z=0.082).plate(0.799, 1.221, 0.051, p.graphite, 0.114)
    a.moved(y=-0.027, z=0.132).plate(0.619, 1.011, 0.031, p.tire, 0.084)
    for i in range(3):
        b = a.moved(0.0, 0.243 - 0.312 * i, 0.15)
        b.box(0.0, 0.0, 0.0, 0.594, 0.043, 0.083, p.bronze)
        b.box(0.0, 0.028, 0.014, 0.43, 0.024, 0.017, p.honey)
        if i != 2:
            b.lathe([(0.0, 0.039), (0.043, 0.051), (0.072, 0.048)], p.timber, 8)
    handle(a.moved(y=0.548, z=0.136), 0.633)
    b = p.elevation(0.0, -0.464, 1.676)
    b.plate(0.887, 0.31, 0.066, p.slate)
    for s in (-1.0, 1.0):
        wheel(b.moved(0.299 * s, 0.0, 0.064), 0.091)
    b.box(0.0, 0.0, 0.059, 0.243, 0.126, 0.046, p.tire)
    for j in range(3):
        b.box(-0.043, 0.036 - 0.037 * j, 0.082, 0.109 - 0.017 * j, 0.019, 0.017, p.jade)
    for i in range(5):
        p.box(0.0, -0.468, 2.014 + 0.056 * i, 0.686, 0.051, 0.023, p.bronze)
    p.box(0.0, 0.182, 3.427, 0.843, 0.462, 2.064, p.slate, cut=0.061)
    for i in range(3):
        p.drum((i - 1) * 0.239, -0.053, 3.552, 0.081, 0.081, 2.447, p.steel, 8)
    for h in (2.624, 4.133):
        p.box(0.0, -0.042, h, 0.831, 0.372, 0.221, p.graphite, cut=0.039)
        p.box(0.0, -0.221, h, 0.623, 0.051, 0.077, tint)
    p.solid(0.0, 0.021, 1.499, 0.931, 1.001, 3.016)


def range_top(q, night):
    # The raised lid and the second cold ring make the active hob legible.
    pad(q, 1.131, 0.776, 0.051, q.tire)
    for i in (-1.0, 1.0):
        f = q.moved(i * 0.276, 0.0, 0.049)
        f.drum(0.0, 0.0, 0.012, 0.253, 0.253, 0.039, q.slate, 12)
        f.ring(0.0, 0.0, 0.037, 0.224, 0.224, 0.029, 0.019, q.honey if i > 0 else q.tire, 10)
        f.drum(0.0, 0.0, 0.026, 0.174, 0.174, 0.041, q.graphite, 12)
    p = q.moved(0.276, 0.0, 0.091)
    teapot(p.moved(yaw=18.0 if night else -12.0))
    f = q.moved(-0.264, 0.0, 0.087)
    f.lathe([(0.0, 0.171), (0.042, 0.196), (0.089, 0.213), (0.087, 0.181), (0.04, 0.143)], q.bronze, 11)
    f.beam((0.0, -0.169, 0.058), (-0.09, -0.42, 0.113), 0.067, q.wood)
    f.drum(0.0, 0.0, 0.041, 0.153, 0.151, 0.033, q.tire, 12)


def sink(q):
    # Bowl returns into the counter below the raised ceramic rim.
    q.rim(0.0, 0.0, 0.008, 0.801, 0.659, 0.067, 0.117, 0.069, q.steel, 2)
    q.box(0.0, 0.0, 0.026, 0.739, 0.607, 0.043, q.graphite, cut=0.087)
    q.drum(0.062, 0.086, 0.054, 0.074, 0.074, 0.022, q.slate, 8)
    f = q.moved(x=0.063, y=0.314)
    f.drum(0.0, 0.0, 0.091, 0.046, 0.046, 0.201, q.bronze, 10)
    f.cable(
        cubic((0.0, 0.0, 0.164), (0.0, 0.0, 0.543), (0.0, -0.286, 0.518), (0.0, -0.269, 0.29), 9),
        0.043,
        q.steel,
        7,
    )
    f.drum(0.0, -0.269, 0.292, 0.033, 0.033, 0.083, q.bronze, 7)
    for i in (-1.0, 1.0):
        f.drum(i * 0.138, 0.013, 0.076, 0.041, 0.041, 0.089, q.steel, 7)
        f.box(i * 0.146, 0.014, 0.116, 0.104, 0.071, 0.051, q.orange if i > 0 else q.blue, cut=0.031)


def pantry(p, night):
    panel, joinery, tint, lamp = hand(p, night)
    # Cabinet carcass follows the wall. The slide-out end drawer has a
    # drying towel caught between the drawer front and the rail.
    p.box(0.0, 0.0, 0.491, 3.813, 0.884, 0.972, joinery, cut=0.047)
    p.box(0.0, -0.043, 0.957, 3.876, 1.004, 0.119, p.enamel, cut=0.048)
    p.box(0.0, -0.528, 0.967, 3.741, 0.061, 0.049, p.bronze)
    p.solid(0.0, -0.009, 0.517, 3.831, 1.012, 1.047)
    for i in range(5):
        f = p.moved((i - 2) * 0.75, -0.437)
        for j, h in enumerate((0.27, 0.686)):
            g = f.elevation(0.0, 0.0, h)
            drawer(g, 0.696, 0.344, panel if i % 3 else p.cobalt, 0.269)
            if i == 3 and j:
                hanging(
                    f.moved(y=-0.116, z=0.06 + h), 0.315, 0.513, p.linen, p.wine, 0.347, 0.014, 2, 8, 0.027
                )
    # Heat shield and gantry over the cooker.
    p.box(0.0, 0.381, 1.797, 3.812, 0.167, 1.874, p.slate)
    for j in range(8):
        f = p.moved((j - 3.5) * 0.466, 0.279, 1.712)
        f.box(0.0, 0.0, 0.0, 0.456, 0.047, 1.343, p.slip if j % 3 else p.graphite)
        f.box(-0.216, -0.027, 0.0, 0.017, 0.019, 1.107, p.bronze)
    q = p.moved(0.0, -0.046, 1.016)
    range_top(q.moved(-0.68), night)
    sink(q.moved(x=0.746))
    p.box(0.0, 0.124, 2.777, 3.807, 0.655, 0.254, p.tire, cut=0.069)
    p.box(0.0, -0.166, 2.694, 3.376, 0.084, 0.086, p.warm, cut=0.029)
    p.box(0.0, 0.086, 2.628, 3.576, 0.297, 0.063, p.warm, cut=0.027)
    spot(p, "serving", (0.0, 0.012, 2.527), (2.131, 0.171), 1681, 6.637, GLOW if not night else PEARL)
    # Four stowage doors and a higher pipe returning to the shaft.
    for j in range(4):
        f = p.moved((j - 1.5) * 0.937, 0.163, 3.439)
        f.box(0.0, 0.0, 0.0, 0.946, 0.544, 1.21, p.slate, cut=0.036)
        g = f.elevation(0.0, -0.271, 0.0)
        g.plate(0.917, 1.117, 0.064, panel, 0.067)
        g.banding(0.794, 0.944, 0.039, 0.07, p.bronze, 0.064, n=1)
        g.box(0.0, -0.261, 0.063, 0.479, 0.067, 0.027, joinery)
        if j == 2:
            g.moved(y=0.163, z=0.047).plate(0.483, 0.292, 0.029, p.tire)
            for i in range(3):
                g.box(-0.131, 0.239 - 0.062 * i, 0.079, 0.113, 0.029, 0.019, p.jade if i == 1 else p.steel)
    for h in (4.117, 4.294):
        p.beam((-1.933, 0.167, h), (1.896, 0.167, h), 0.133, p.steel, n=8)
        for x in (-1.467, 0.173, 1.516):
            p.box(x, 0.243, h, 0.133, 0.479, 0.184, p.bronze, cut=0.021)
    f = p.moved(0.0, 0.073, 2.142)
    f.beam((-1.877, 0.0, 0.0), (1.783, 0.0, 0.0), 0.055, p.bronze, n=7)
    for x in (-1.736, -0.317, 1.694):
        f.box(x, 0.12, 0.0, 0.071, 0.311, 0.153, p.graphite)
    for i in range(5):
        g = f.moved(-1.51 + 0.31 * i, 0.0, -0.013)
        g.cable(
            [(0.0, 0.041, -0.072), (0.0, 0.041, 0.038), (0.0, -0.033, 0.049), (0.0, -0.061, -0.157)],
            0.017,
            p.steel,
            5,
        )
        h = 0.564 - 0.094 * cos(i)
        g.drum(0.0, -0.061, -0.5 * h, 0.023, 0.023, h - 0.102, joinery, 6)
        if i % 3 == 1:
            g.box(0.0, -0.064, -h, 0.149, 0.056, 0.157, p.steel, cut=0.019)
        else:
            g.elevation(0.0, -0.054, -h).drum(0.0, 0.0, 0.0, 0.073, 0.104, 0.073, p.steel, 8)
    for j in range(3):
        f = q.moved(-1.636, 0.196 - 0.248 * j)
        crock(f, j)
    for i in range(3):
        bowl(q.moved(1.506, 0.171, 0.057 * i), False, p.enamel if not i else p.blue)
    cup(q.moved(1.408, -0.253, yaw=-12.0), p.linen)
    f = p.moved(1.06, 0.13, 1.793)
    f.box(0.0, 0.0, 0.0, 1.297, 0.387, 0.069, joinery, cut=0.026)
    for i in range(4):
        crock(f.moved(-0.462 + 0.297 * i, 0.0, 0.031), i + 2)


def build(m, night):
    # Reflected apartments leave both public openings fixed.
    f = m.moved(side=-1.0 if night else 1.0).moved(-5.686, 5.477, FLOOR, yaw=90.0)
    oven(f.moved(-1.978, -0.376), night)
    pantry(f.moved(0.517, -0.398), night)
