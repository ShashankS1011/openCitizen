"""Clock-out in the market. Tea, dumplings and a slung courier satchel."""

from ..nightlane.metal import cubic
from .bench import arc, stool, pin
from .sewn import runner


def kettle(q):
    # Sand-cast neck and spout, pinched ceramic lid and bent bronze handle.
    q.lathe(
        [
            (-0.003, 0.113),
            (0.021, 0.122),
            (0.057, 0.144),
            (0.133, 0.148),
            (0.164, 0.141),
            (0.205, 0.091),
            (0.221, 0.077),
        ],
        q.cobalt,
        18,
    )
    q.drum(0.0, 0.0, 0.022, 0.127, 0.127, 0.024, q.steel, 17)
    q.drum(0.0, 0.0, 0.206, 0.1, 0.1, 0.024, q.brass, 17)
    q.lathe(
        [(0.212, 0.096), (0.231, 0.094), (0.248, 0.049), (0.254, 0.019), (0.266, 0.039), (0.285, 0.026)],
        q.enamel,
        15,
    )
    q.cable(
        cubic((0.094, 0.0, 0.041), (0.247, 0.0, 0.041), (0.166, 0.0, 0.221), (0.256, 0.0, 0.206), 9),
        lambda t: 0.092 - 0.049 * t,
        q.cobalt,
        10,
    )
    q.drum(0.248, 0.0, 0.212, 0.029, 0.029, 0.022, q.brass, 10)
    for x in (-0.119, 0.119):
        q.drum(x, 0.0, 0.173, 0.029, 0.029, 0.051, q.brass, 10)
    arc(q.elevation(z=0.18), 0.0, 180.0, 0.123, 0.022, q.bronze, 16, ry=0.241)
    arc(q.elevation(z=0.18), 71.0, 121.0, 0.123, 0.031, q.hide, 9, ry=0.243)
    q.ring(0.0, 0.0, 0.112, 0.156, 0.156, 0.027, 0.026, q.enamel, 16)


def cup(q, r, colour, drink):
    h = r * 1.971
    q.drum(0.0, 0.0, 0.006, 0.089, 0.089, 0.014, q.cobalt, 14)
    q.ring(0.0, 0.0, 0.013, 0.094, 0.094, 0.015, 0.019, q.brass, 15)
    q.lathe(
        [
            (0.011, 0.67 * r),
            (0.026, 0.778 * r),
            (0.89 * h, r),
            (h, 0.951 * r),
            (h, 0.832 * r),
            (0.407 * h, 0.753 * r),
        ],
        colour,
        14,
    )
    q.ring(0.0, 0.0, 0.918 * h, 1.051 * r, 1.051 * r, 0.021, 0.017, q.bronze, 14)
    q.drum(0.0, 0.0, 0.804 * h, 0.861 * r, 0.861 * r, 0.022, drink, 14)
    arc(q.elevation(0.052, 0.0, 0.059), -102.0, 94.0, 0.029, 0.014, colour, 11, ry=0.034)


def bun(q, shade):
    q.lathe([(-0.002, 0.029), (0.014, 0.047), (0.051, 0.053), (0.081, 0.028), (0.084, 0.017)], shade, 10)
    for j in range(6):
        p = q.moved(yaw=j * 60.0)
        p.cable([(0.0, 0.0, 0.083), (0.031, 0.005, 0.074), (0.049, 0.011, 0.044)], 0.011, q.hide, 5)


def tray(q, h, cover=False):
    n = 16
    q.drum(0.0, 0.0, 0.013, 0.152, 0.152, 0.029, q.timber, n)
    q.ring(0.0, 0.0, 0.541 * h, 0.169, 0.169, 0.019, h, q.timber, n)
    for z in (0.016, h - 0.009):
        q.ring(0.0, 0.0, z, 0.174, 0.174, 0.011, 0.02, q.brass, n)
    if cover:
        q.drum(0.0, 0.0, h, 0.154, 0.154, 0.016, q.wood, n)
        for j in range(7):
            x = (j - 3) * 0.037
            q.box(x, 0.0, h + 0.009, 0.029, 2 * (0.143**2 - x * x) ** 0.5, 0.014, q.timber)
        arc(q.elevation(z=h + 0.001), 0.0, 180.0, 0.05, 0.017, q.bronze, 9, ry=0.061)
    else:
        for i in range(5):
            bun(q.moved(yaw=i * 72.0).moved(0.092, 0.0, 0.027), q.linen)


def satchel(q):
    q.taper(
        0.0,
        0.0,
        0.0,
        0.391,
        0.176,
        0.047,
        [(0.0, 0.014), (0.08, 0.0), (0.285, 0.0), (0.332, 0.021)],
        q.indigo,
        n=3,
    )
    q.box(0.0, -0.073, 0.235, 0.379, 0.071, 0.171, q.hide, cut=0.029)
    q.box(0.0, -0.084, 0.123, 0.269, 0.071, 0.098, q.cobalt, cut=0.029)
    for sign in (-1.0, 1.0):
        x = 0.121 * sign
        q.box(x, -0.108, 0.169, 0.047, 0.041, 0.257, q.wood, cut=0.012)
        q.box(x, -0.129, 0.178, 0.062, 0.019, 0.079, q.brass)
        pin(q.elevation(x, -0.139, 0.181), 0.036)
    q.box(0.0, 0.0, 0.307, 0.369, 0.171, 0.056, q.hide, cut=0.037)
    arc(q.elevation(z=0.311), 0.0, 180.0, 0.137, 0.031, q.wood, 14, ry=0.167)


def build(m):
    p = m.moved(-0.034, -0.832, 0.0, yaw=-8.0)
    # Double octagonal foot with an offset folding trestle.
    p.drum(0.0, 0.0, 0.042, 0.277, 0.277, 0.084, m.tire, 12)
    p.drum(0.0, 0.0, 0.079, 0.219, 0.219, 0.053, m.bronze, 11)
    p.drum(0.0, 0.0, 0.381, 0.089, 0.089, 0.629, m.graphite, 9)
    p.drum(0.0, 0.0, 0.473, 0.106, 0.106, 0.133, m.graphite, 12)
    for side in (-1.0, 1.0):
        p.beam((0.0, 0.0, 0.419), (0.337 * side, 0.0, 0.721), 0.053, m.steel)
        p.beam((0.0, 0.0, 0.284), (0.269 * side, 0.0, 0.074), 0.041, m.graphite)
    p.taper(
        0.0,
        0.0,
        0.71,
        1.021,
        0.728,
        0.127,
        [(-0.043, 0.017), (0.0, 0.0), (0.013, 0.0), (0.039, 0.017)],
        m.wood,
        n=3,
    )
    p.rim(0.0, 0.0, 0.687, 1.023, 0.726, 0.026, 0.119, 0.024, m.brass, 3)
    p.box(0.0, 0.0, 0.736, 0.979, 0.671, 0.049, m.timber, cut=0.096, segments=3)
    p.solid(0.0, 0.0, 0.375, 0.893, 0.629, 0.75, cut=0.083)
    # Two cups are at different stages of the meal. A spare handle emerges
    # from the bamboo covers and a pair of sticks rests across the open tray.
    f = p.moved(z=0.761)
    runner(f.moved(-0.151, -0.348, 0.009), 0.301, 0.668, 0.273, m.wine, m.linen, -0.073)
    kettle(f.moved(0.061, 0.156, 0.001, yaw=6.0))
    cup(f.moved(-0.349, 0.166, yaw=65.0), 0.056, m.enamel, m.wood)
    cup(f.moved(0.381, -0.051, yaw=-8.0), 0.055, m.cobalt, m.bronze)
    tray(f.moved(0.123, -0.158), 0.091)
    for j in range(2):
        p.beam((0.096 + 0.044 * j, -0.294, 0.863), (0.211 + 0.034 * j, -0.026, 0.879), 0.013, m.bronze, n=6)
    tray(f.moved(-0.221, -0.108, 0.008), 0.108, True)
    tray(f.moved(-0.221, -0.108, 0.121), 0.111, True)
    g = f.moved(0.361, 0.191)
    g.drum(0.0, 0.0, 0.078, 0.059, 0.059, 0.163, m.bronze, 9)
    g.drum(0.0, 0.0, 0.161, 0.054, 0.054, 0.056, m.red, 10)
    g.box(0.0, 0.0, 0.193, 0.083, 0.039, 0.034, m.steel, cut=0.013)
    for i in range(3):
        p.drum(0.323 - 0.037 * i, -0.221 - 0.034 * i, 0.764, 0.021, 0.021, 0.009, m.brass, 8)
    # A jacket across the seat, left there in a hurry.
    seat = stool(m.moved(-0.684, -1.183, 0.0, yaw=-34.0), m.cobalt)
    seat.box(0.0, 0.0, 0.032, 0.351, 0.296, 0.074, m.sage, cut=0.069)
    runner(seat.moved(0.006, -0.13, 0.081), 0.317, 0.279, 0.269, m.indigo, m.sage, -0.029)
    f = m.moved(0.674, -0.519, 0.0, yaw=21.0)
    chair = stool(f, m.red)
    satchel(chair.moved(y=-0.024, yaw=36.0))
