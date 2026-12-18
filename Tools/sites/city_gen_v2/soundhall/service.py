"""Objects scaled for the guests' hands. All sit on an authored work plane."""

from math import sin, cos
from .metal import course, pad


def bottle(p, idx, s=1.0):
    # Reusable ceramic flasks. Alternate two shoulders, throat lengths,
    # overglaze bands and lids, with sufficient air between neighbouring necks.
    slot = (p.cobalt, p.blue, p.enamel, p.wine, p.slate, p.bronze)[idx % 6]
    r = (0.062 + 0.008 * (idx % 3)) * s
    h = (0.257 + 0.029 * (idx % 4)) * s
    b = 0.67 if idx % 2 else 0.53
    p.lathe(
        [
            (-0.003, 0.87 * r),
            (0.096 * h, r),
            (b * h, r),
            ((b + 0.119) * h, 0.387 * r),
            (h * 0.934, 0.352 * r),
            (h, 0.453 * r),
        ],
        slot,
        9,
    )
    p.drum(0.0, 0.0, h * 0.373, r * 1.052, r * 1.052, 0.188 * h, p.brass if idx % 3 else p.enamel, 9)
    p.drum(0.0, 0.0, h, 0.487 * r, 0.487 * r, 0.136 * h, p.tire if idx % 2 else p.brass, 8)


def julep(p, slot):
    p.lathe(
        [
            (-0.004, 0.052),
            (0.007, 0.059),
            (0.014, 0.023),
            (0.081, 0.011),
            (0.121, 0.051),
            (0.193, 0.071),
            (0.193, 0.061),
            (0.123, 0.032),
        ],
        p.steel,
        10,
    )
    p.drum(0.0, 0.0, 0.167, 0.061, 0.061, 0.019, slot, 11)
    p.beam((0.0, 0.0, 0.138), (0.063, 0.0, 0.251), 0.007, p.bronze, n=5)
    p.elevation(0.046, 0.0, 0.193).drum(0.0, 0.0, 0.0, 0.035, 0.035, 0.011, p.orange, 8)


def dish(p, j):
    p.lathe(
        [(-0.002, 0.081), (0.012, 0.103), (0.036, 0.141), (0.041, 0.143), (0.039, 0.119), (0.019, 0.076)],
        p.enamel,
        12,
    )
    p.ring(0.0, 0.0, 0.034, 0.144, 0.144, 0.012, 0.014, p.bronze, 12)
    if j % 2:
        for i in range(4):
            a = p.moved(yaw=i * 90.0 + j * 12.0).moved(0.063)
            a.lathe([(0.013, 0.036), (0.041, 0.045), (0.069, 0.038), (0.073, 0.027)], p.linen, 8)
            a.drum(0.0, 0.0, 0.071, 0.027, 0.027, 0.009, p.wine if i else p.orange, 7)
    else:
        p.lathe([(0.011, 0.067), (0.032, 0.076), (0.071, 0.084), (0.094, 0.054)], p.hide, 11)
        p.drum(0.0, 0.0, 0.091, 0.053, 0.053, 0.013, p.orange, 10)


def supper(p, index):
    # Two orders, a folded napkin, skewed cutlery and a small table lamp.
    for i in range(2):
        f = p.moved(yaw=i * 174.0 + 3.0 * index)
        dish(f.moved(0.219, 0.0), index + i)
        for j in range(2):
            f.moved(0.213, -0.175 - j * 0.029, 0.019, yaw=2.7 * j).box(
                0.0, 0.0, 0.0, 0.208, 0.017, 0.041, p.bronze
            )
        if index % 2 == i:
            julep(f.moved(0.027, 0.294, yaw=35.0), p.wine)
    a = p.moved(-0.018, -0.062)
    a.drum(0.0, 0.0, 0.028, 0.061, 0.061, 0.059, p.bronze, 10)
    a.lathe([(0.047, 0.059), (0.176, 0.043), (0.209, 0.027)], p.warm, 10)
    a.drum(0.0, 0.0, 0.213, 0.036, 0.036, 0.048, p.tire, 8)
    p.moved(0.071, 0.089, 0.019, yaw=39.0).box(0.0, 0.0, 0.0, 0.127, 0.099, 0.042, p.wine, cut=0.016)


def stool(p, colour):
    p.lathe(
        [(-0.004, 0.236), (0.037, 0.241), (0.091, 0.173), (0.156, 0.083), (0.613, 0.071), (0.681, 0.244)],
        p.graphite,
        12,
    )
    p.drum(0.0, 0.0, 0.169, 0.093, 0.093, 0.117, p.bronze, 9)
    p.ring(0.0, 0.0, 0.293, 0.238, 0.238, 0.029, 0.042, p.steel, 13)
    for x in (-0.123, 0.123):
        p.box(x, 0.0, 0.29, 0.219, 0.052, 0.041, p.bronze)
    p.drum(0.0, 0.0, 0.677, 0.296, 0.296, 0.066, p.bronze, 12)
    p.lathe([(0.69, 0.263), (0.734, 0.321), (0.797, 0.311), (0.844, 0.268)], colour, 14)
    course(p, 0.246, 0.315, 0.822, 0.301, 31.0, 149.0, 8, p.slate, 0.024)
    for x in (-0.142, 0.142):
        p.box(x, 0.207, 0.788, 0.067, 0.081, 0.221, p.bronze, cut=0.021)
    course(p, 0.222, 0.277, 0.94, 0.181, 30.0, 150.0, 8, colour, 0.021)
    p.solid(0.0, 0.0, 0.424, 0.534, 0.537, 0.857, cut=0.097)


def rack(p, index):
    p.box(0.0, 0.0, 1.249, 2.204, 0.154, 2.584, p.tire, cut=0.036)
    for i in (-1.0, 1.0):
        p.box(i * 1.047, -0.158, 1.265, 0.123, 0.451, 2.614, p.bronze, cut=0.049)
        p.box(i * 0.933, -0.078, 1.291, 0.077, 0.074, 2.371, p.arc)
    for j in range(4):
        a = p.moved(z=0.096 + j * 0.596)
        a.box(0.0, -0.211, 0.0, 2.14, 0.431, 0.071, p.wood, cut=0.034)
        a.box(0.0, -0.413, 0.0, 2.087, 0.061, 0.051, p.steel, cut=0.016)
        a.box(0.0, -0.212, 0.061, 1.791, 0.163, 0.063, p.honey if j % 2 else p.arc)
        for i in range(5 + (index + j) % 2):
            if i == 3 and j == index:
                continue
            b = a.moved(
                x=-0.768 + 0.294 * i + 0.031 * sin(j + i), y=-0.248 + 0.053 * sin(j * 3.0 + i), z=0.089
            )
            bottle(b, index * 19 + j * 7 + i, 1.0 + 0.207 * cos(i + j * 0.83))
    p.box(0.0, -0.164, 2.521, 2.204, 0.487, 0.169, p.cobalt, cut=0.073)
    p.box(0.0, -0.324, 2.441, 1.839, 0.161, 0.057, p.rose, cut=0.024)


def tap(p):
    p.drum(0.0, 0.0, 0.048, 0.183, 0.183, 0.108, p.tire, 12)
    p.drum(0.0, 0.0, 0.234, 0.081, 0.081, 0.362, p.bronze, 11)
    p.beam((-0.283, 0.0, 0.412), (0.266, 0.0, 0.412), 0.136, p.brass, n=10)
    for j in range(3):
        f = p.moved((j - 1) * 0.166)
        f.cable([(0.0, 0.0, 0.424), (0.0, 0.101, 0.416), (0.0, 0.143, 0.334)], 0.047, p.steel, 7)
        f.beam((0.0, 0.0, 0.421), (0.0, -0.026, 0.616), 0.037, p.graphite, n=7)
        f.elevation(0.0, -0.031, 0.609).drum(
            0.0, 0.0, 0.0, 0.057, 0.057, 0.073, (p.rose, p.jade, p.honey)[j], 9
        )


def till(p):
    pad(p, 0.437, 0.339, 0.067, p.tire)
    p.box(0.0, 0.067, 0.128, 0.116, 0.167, 0.219, p.bronze)
    a = p.moved(z=0.226).pitched(47.0)
    pad(a, 0.529, 0.354, 0.073, p.cobalt, 0.041, 0.013)
    a.box(0.0, 0.0, 0.067, 0.479, 0.319, 0.048, p.tire, cut=0.024)
    for i in range(3):
        a.box(-0.083, 0.093 - 0.053 * i, 0.088, 0.181 + 0.031 * i, 0.026, 0.017, p.jade if i else p.arc)
    a.box(0.128, 0.039, 0.094, 0.113, 0.133, 0.019, p.blue, cut=0.023)
    a.box(0.0, -0.091, 0.094, 0.384, 0.034, 0.021, p.bronze)
