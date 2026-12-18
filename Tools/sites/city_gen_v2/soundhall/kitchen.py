"""Crescent cocktail counter with a staff aisle, hot service and bottle house."""

from math import sin
from .plan import CY
from .metal import course, spoke, cord, spot, rail, AMBER, ICE
from .service import rack, tap, bottle, till, julep, dish, stool
from ..nightlane.metal import cubic


def counter(p):
    # The countertop, toe recess and standing space are distinct profiles.
    for r1, r2, z, h, slot, cut in (
        (7.387, 8.021, 0.022, 0.22, p.graphite, 0.031),
        (7.336, 8.05, 0.159, 0.914, p.cobalt, 0.039),
        (7.274, 8.087, 0.961, 0.197, p.tire, 0.037),
        (7.178, 8.159, 1.083, 0.097, p.bronze, 0.021),
        (7.227, 8.093, 1.17, 0.075, p.wood, 0.021),
        (7.241, 7.379, 1.041, 0.034, p.rose, 0.0),
        (7.226, 7.379, 0.267, 0.049, p.brass, 0.0),
        (7.183, 7.272, 1.184, 0.042, p.brass, 0.0),
        (7.383, 7.416, 1.228, 0.022, p.bronze, 0.0),
    ):
        course(p, r1, r2, z, h, -37.0, 37.0, 27, slot, cut)
    course(p, 7.238, 8.118, 0.0, 1.219, -37.0, 37.0, 18, -1, body=True)
    for i in range(13):
        a = -37.0 + i * 74.0 / 12.0
        q = spoke(p, a, 7.288)
        q.box(0.0, 0.0, 0.646, 0.115, 0.202, 0.799, p.bronze, cut=0.049)
        if i % 2 == 0:
            q.beam((0.0, 0.0, 0.31), (0.0, 0.28, 0.31), 0.047, p.steel, n=7)
        if i == 12:
            continue
        q = spoke(p, a + 3.08, 7.322, 0.6)
        q.box(0.0, 0.0, 0.0, 0.599, 0.187, 0.617, p.graphite, cut=0.086)
        for j in range(3):
            f = q.moved((j - 1) * 0.146, 0.087, -0.064 * j + 0.057, yaw=8.0)
            f.box(0.0, 0.0, 0.0, 0.062, 0.067, 0.284, p.honey if j == 2 else p.bronze, cut=0.019)
    rail(p, 7.002, 0.311, -37.0, 37.0, 29, 0.069, p.steel)
    for sign in (-1.0, 1.0):
        a = spoke(p, sign * 37.0, 7.683)
        a.drum(0.0, 0.0, 0.622, 0.376, 0.376, 1.215, p.graphite, 14)
        a.drum(0.0, 0.0, 1.146, 0.439, 0.439, 0.134, p.bronze, 14)
        a.drum(0.0, 0.0, 1.227, 0.399, 0.399, 0.039, p.wood, 14)
        a.drum(0.0, 0.0, 0.309, 0.391, 0.391, 0.073, p.arc, 14)
        a.solid(0.0, 0.0, 0.6085, 0.546, 0.564, 1.217, cut=0.107)
    for i, a in enumerate((-30.7, -20.6, -10.6, 11.1, 21.0, 30.3)):
        q = spoke(p, a, (6.529, 6.408, 6.442)[i % 3], 0.034)
        stool(q.moved(yaw=sin(i * 2.2) * 16.0), p.wine if i % 3 else p.hide)
    for a in (-24.0, 18.0):
        tap(spoke(p, a, 7.743, 1.242))
    till(spoke(p, -6.0, 7.676, 1.243))
    for i, a in enumerate((-16.0, 0.0, 10.8, 29.8)):
        q = spoke(p, a, 7.611, 1.243)
        if i % 2 == 0:
            dish(q, i)
        else:
            bottle(q, i, 1.08)
        julep(q.moved(0.211, 0.161, yaw=32.0), p.wine)
    for j in range(3):
        bottle(spoke(p, -32.0 + j * 1.691, 7.869, 1.243), j)


def canopy(p):
    course(p, 7.115, 8.294, 3.58, 0.237, -39.0, 39.0, 26, p.graphite, 0.063)
    course(p, 7.188, 8.213, 3.401, 0.221, -38.0, 38.0, 26, p.slate, 0.051)
    for r, z, mat in (
        (7.137, 3.442, p.brass),
        (7.069, 3.66, p.rose),
        (7.317, 3.348, p.honey),
        (8.06, 3.353, p.brass),
    ):
        course(p, r, r + 0.081, z, 0.076, -38.0, 38.0, 26, mat)
    for i in range(7):
        f = spoke(p, -35.0 + i * 11.667, 7.776)
        f.drum(0.0, 0.0, 4.227, 0.071, 0.071, 1.314, p.bronze, 9)
        f.drum(0.0, 0.0, 4.496, 0.109, 0.109, 0.328, p.slate, 9)
        f.box(0.0, 0.0, 3.61, 0.147, 1.211, 0.524, p.tire, cut=0.066)
        f.box(0.0, 0.0, 3.356, 0.097, 0.896, 0.094, p.honey, cut=0.038)
        if i == 6:
            continue
        lamp = spoke(p, -29.16 + i * 11.666, 7.803)
        lamp.box(0.0, 0.0, 3.387, 0.837, 0.461, 0.116, p.graphite, cut=0.097)
        lamp.box(0.0, 0.0, 3.328, 0.673, 0.274, 0.061, p.arc if i % 2 else p.warm, cut=0.064)
        if i in (0, 2, 5):
            spot(lamp, "serving", (0.0, 0.0, 3.249), (0.631, 0.212), 1281, 4.36, ICE if i == 2 else AMBER)
        cord(lamp, (-0.759, 0.031, 4.417), (0.751, 0.031, 4.39), 0.497, 0.038, p.tire, n=9)
    # The foot of each glass is retained under the hanging rail.
    for i in range(18):
        a = -34.0 + i * 4.0
        if i in (3, 6, 14):
            continue
        q = spoke(p, a, 7.369, 3.353).pitched(180.0)
        q.lathe(
            [
                (-0.011, 0.074),
                (0.021, 0.071),
                (0.032, 0.019),
                (0.109, 0.013),
                (0.164, 0.061),
                (0.239, 0.084),
                (0.239, 0.071),
                (0.186, 0.054),
            ],
            p.steel,
            9,
        )


def brewer(p):
    # The copper boiler is visibly suspended over a slotted drain bed.
    p.box(0.0, 0.0, 1.246, 2.341, 0.269, 2.69, p.slate, cut=0.107)
    p.box(0.0, -0.306, 0.086, 2.236, 0.711, 0.184, p.tire, cut=0.064)
    p.box(0.0, -0.182, 2.523, 2.448, 0.913, 0.281, p.graphite, cut=0.109)
    p.box(0.0, -0.618, 2.501, 1.823, 0.123, 0.092, p.rose, cut=0.039)
    for j in range(14):
        p.box((j - 6.5) * 0.14, -0.417, 0.183, 0.071, 0.393, 0.039, p.steel, cut=0.017)
    for sign in (-1.0, 1.0):
        a = p.moved(sign * 0.739, -0.449)
        a.drum(0.0, 0.0, 0.983, 0.207, 0.207, 1.583, p.graphite, 13)
        a.drum(0.0, 0.0, 1.022, 0.173, 0.173, 1.121, p.blue, 12)
        for z in (0.33, 1.136, 1.743):
            a.ring(0.0, 0.0, z, 0.229, 0.229, 0.039, 0.074, p.bronze, 14)
        g = a.elevation(y=-0.216, z=1.449)
        g.drum(0.0, 0.0, 0.0, 0.187, 0.187, 0.137, p.steel, 14)
        g.drum(0.0, 0.0, 0.049, 0.139, 0.139, 0.089, p.tire, 14)
        course(g, 0.097, 0.119, 0.081, 0.034, -52.0, 181.0, 13, p.honey)
        g.box(0.0, 0.0, 0.098, 0.019, 0.199, 0.019, p.enamel)
        a.cable(
            cubic(
                (0.0, 0.0, 1.716),
                (-0.01, -0.018, 2.171),
                (-0.14 * sign, 0.0, 1.94),
                (-0.531 * sign, 0.0, 1.86),
                11,
            ),
            0.081,
            p.brass,
            7,
        )
    a = p.moved(y=-0.336)
    a.lathe(
        [
            (0.684, 0.139),
            (0.777, 0.147),
            (0.879, 0.292),
            (1.621, 0.412),
            (1.764, 0.387),
            (1.823, 0.211),
            (1.897, 0.123),
            (2.488, 0.117),
        ],
        p.bronze,
        17,
    )
    a.drum(0.0, 0.0, 2.107, 0.183, 0.183, 0.336, p.steel, 10)
    a.ring(0.0, 0.0, 0.91, 0.334, 0.334, 0.062, 0.123, p.brass, 14)
    a.ring(0.0, 0.0, 1.693, 0.461, 0.461, 0.102, 0.091, p.graphite, 14)
    a.ring(0.0, 0.0, 1.735, 0.46, 0.46, 0.069, 0.047, p.arc, 16)
    a.drum(0.0, 0.0, 0.652, 0.066, 0.066, 0.097, p.tire, 11)
    a.drum(0.0, 0.0, 0.321, 0.151, 0.151, 0.249, p.enamel, 12)
    a.ring(0.0, 0.0, 0.421, 0.167, 0.167, 0.047, 0.043, p.bronze, 12)
    a.box(0.0, 0.0, 0.197, 0.221, 0.229, 0.076, p.graphite)
    a.drum(0.0, 0.0, 0.484, 0.119, 0.119, 0.113, p.wine, 12)
    for j in range(3):
        f = a.moved((j - 1) * 0.094, -0.362, 1.403)
        f.box(0.0, 0.0, 0.0, 0.059, 0.084, 0.359, p.tire, cut=0.021)
        f.box(0.0, -0.044, 0.037 * j, 0.021, 0.016, 0.123, p.honey)


def oven(p):
    p.box(0.0, -0.223, 1.306, 1.839, 0.726, 2.632, p.slate, cut=0.049)
    for j in range(2):
        a = p.elevation(0.0, -0.577, 0.607 + j * 1.052)
        a.plate(1.641, 0.958, 0.111, p.graphite, 0.123)
        a.moved(z=0.098).plate(1.479, 0.728, 0.073, p.tire, 0.087)
        for i in range(3):
            a.box(0.0, 0.116 * (i - 1), 0.171, 1.143, 0.038, 0.039, p.honey if i else p.bronze)
        a.box(0.0, -0.267, 0.189, 1.239, 0.043, 0.086, p.steel)
    p.box(0.0, -0.571, 2.366, 1.737, 0.184, 0.317, p.graphite, cut=0.049)
    for i in range(4):
        p.elevation(-0.63 + i * 0.194, -0.691, 2.36).drum(0.0, 0.0, 0.0, 0.071, 0.071, 0.129, p.bronze, 9)
    p.box(0.463, -0.668, 2.351, 0.418, 0.063, 0.106, p.jade, cut=0.016)


def wall(p):
    p.box(0.0, -0.357, 0.571, 10.506, 0.816, 1.141, p.slate, cut=0.094)
    p.box(0.0, -0.357, 1.086, 10.486, 0.914, 0.149, p.graphite, cut=0.061)
    p.box(0.0, -0.357, 1.181, 10.411, 0.877, 0.071, p.steel, cut=0.053)
    p.solid(0.0, -0.344, 1.957, 10.206, 0.819, 3.914)
    for j in range(9):
        f = p.elevation((j - 4) * 1.133, -0.762, 0.577)
        f.plate(1.093, 0.804, 0.041, p.graphite, 0.036)
        f.box(0.0, 0.249, 0.05, 0.574, 0.064, 0.044, p.bronze)
        f.box(0.0, 0.097, 0.044, 0.771, 0.023, 0.024, p.steel)
    brewer(p.moved(0.0, -0.191, 1.213))
    for sign in (-1.0, 1.0):
        rack(p.moved(sign * 2.313, -0.243, 1.211), int(sign + 1.0))
    oven(p.moved(-4.386, -0.067, 1.215))
    p.box(4.17, -0.166, 2.37, 1.976, 0.389, 2.504, p.cobalt, cut=0.091)
    for j in range(2):
        a = p.moved(3.932 + 0.744 * j, -0.431, 1.208)
        a.drum(0.0, 0.0, 1.035, 0.329, 0.329, 2.089, p.steel, 14)
        for h in (0.113, 0.526, 1.817):
            a.ring(0.0, 0.0, h, 0.359, 0.359, 0.091, 0.118, p.bronze, 14)
        a.drum(0.0, 0.0, 2.118, 0.161, 0.161, 0.276, p.graphite, 11)
        a.box(0.0, -0.299, 1.433, 0.414, 0.123, 0.232, p.tire, cut=0.05)
        a.box(0.0, -0.366, 1.433, 0.294, 0.039, 0.056, p.jade, cut=0.016)
    for x in (-3.77, 0.0, 3.77):
        f = p.moved(x, -0.331, 4.441)
        f.box(0.0, 0.0, 0.0, 3.814, 0.899, 0.867, p.graphite, cut=0.12)
        f.box(0.0, -0.432, 0.014, 3.416, 0.106, 0.149, p.bronze, cut=0.036)
        f.box(0.0, 0.0, -0.433, 2.267, 0.299, 0.114, p.warm, cut=0.071)
        for sign in (-1.0, 1.0):
            f.drum(0.837 * sign, 0.0, -0.561, 0.156, 0.156, 0.622, p.steel, 10)
        if not x:
            f.box(0.0, -0.428, -0.263, 1.017, 0.131, 0.163, p.warm, cut=0.04)
            f.fixture("rack", (0.0, -0.581, -0.311), (0.0, -1.0, -0.526), (0.879, 0.127), 2261, 5.24, AMBER)


def build(m):
    p = m.moved(y=CY)
    counter(p)
    canopy(p)
    wall(m.moved(11.521, CY, yaw=-90.0))
