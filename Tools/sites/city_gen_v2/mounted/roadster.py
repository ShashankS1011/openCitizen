"""A courier's step-through on an inspection lift, open and still charging."""

from math import sin, cos, tau
from ..nightlane.metal import cubic
from .bench import mat, turn, screw, arc, stool, cell, spanner


def wheel(q, front):
    # Local Z points to the axle. Undercut sidewall, bead, cast spokes and
    # a wire through the motor. Both sides are built to withstand end views.
    turn(
        q,
        [
            (-0.096, 0.189),
            (-0.092, 0.232),
            (-0.077, 0.264),
            (-0.052, 0.277),
            (0.055, 0.277),
            (0.083, 0.252),
            (0.094, 0.231),
            (0.096, 0.189),
        ],
        q.tire,
        26,
    )
    turn(
        q,
        [(-0.094, 0.141), (-0.098, 0.187), (-0.074, 0.206), (0.078, 0.206), (0.096, 0.186), (0.094, 0.137)],
        q.steel,
        25,
    )
    for i in range(27):
        a = q.moved(yaw=360.0 * i / 27.0)
        a.moved(y=0.276).pitched(-9.0).box(0.0, 0.0, 0.0, 0.049, 0.017, 0.128, q.graphite)
    q.drum(0.0, 0.0, 0.0, 0.098, 0.098, 0.233, q.graphite, 16)
    for j in range(6):
        a = q.moved(yaw=j * 60.0)
        a.beam((0.047, 0.059, 0.0), (-0.021, 0.197, 0.0), 0.036, q.slate, depth=0.13)
    for s in (-1.0, 1.0):
        a = q if s == 1 else q.pitched(180.0)
        a.ring(0.0, 0.0, 0.097, 0.188, 0.188, 0.019, 0.015, q.orange if front else q.bronze, 23)
        a.ring(0.0, 0.0, 0.094, 0.239, 0.239, 0.009, 0.012, q.slate, 23)
        a.drum(0.0, 0.0, 0.099, 0.119, 0.119, 0.047, q.slate, 15)
        for i in range(6):
            screw(a.moved(yaw=i * 60.0).moved(0.083, 0.0, 0.121), 0.012)


def front(p):
    # A steering lock turned a few degrees off the line of the jack.
    q = p.moved(0.683, 0.0, 0.388, yaw=-13.0)
    wheel(q.elevation(), True)
    for s in (-1.0, 1.0):
        a = q.moved(y=0.133 * s)
        a.beam((0.0, 0.0, 0.0), (-0.086, 0.0, 0.362), 0.071, p.steel, n=8)
        a.beam((-0.036, 0.0, 0.154), (-0.082, 0.0, 0.325), 0.102, p.orange, n=9)
        a.beam((-0.07, 0.0, 0.274), (-0.122, 0.0, 0.551), 0.093, p.graphite, n=9)
        a.elevation().drum(0.0, 0.0, -0.008 * s, 0.057, 0.057, 0.063, p.tire, 10)
        screw(a.elevation(0.0, 0.0, 0.0).moved(z=0.038))
    for z in (0.432, 0.524):
        q.box(-0.104, 0.0, z, 0.141, 0.357, 0.055, p.steel, cut=0.029)
    q.beam((-0.078, 0.0, 0.352), (-0.194, 0.0, 0.912), 0.132, p.graphite, n=10)
    q.beam((-0.156, 0.0, 0.715), (-0.211, 0.0, 0.966), 0.085, p.steel, n=10)
    q.beam((-0.199, -0.314, 0.947), (-0.199, 0.314, 0.947), 0.039, p.steel, n=8)
    for s in (-1.0, 1.0):
        a = q.moved(-0.193, 0.237 * s, 0.948)
        a.beam((0.0, 0.0, 0.0), (0.0, 0.164 * s, 0.0), 0.058, p.graphite, n=8)
        a.beam((0.0, 0.146 * s, 0.0), (0.0, 0.174 * s, 0.0), 0.069, p.orange, n=8)
        a.box(0.0, 0.0, -0.02, 0.069, 0.092, 0.114, p.cobalt, cut=0.014)
        a.beam((0.019, 0.0, -0.039), (0.081, 0.132 * s, -0.048), 0.018, p.steel, n=6)
        if s == -1:
            a.beam((0.0, 0.022, 0.0), (0.05, -0.014, 0.207), 0.017, p.tire, n=7)
            view = a.moved(0.046, 0.0, 0.219, yaw=-19.0).section()
            view.plate(0.164, 0.097, 0.029, p.cobalt, 0.048)
            view.box(0.0, 0.0, 0.029, 0.134, 0.071, 0.017, p.steel, cut=0.028)
    q.box(-0.193, 0.0, 0.911, 0.192, 0.282, 0.126, p.graphite, cut=0.047)
    display = q.moved(-0.208, 0.0, 0.963).pitched(-7.0)
    display.box(0.0, 0.0, 0.0, 0.125, 0.216, 0.071, p.tire, cut=0.027)
    display.box(0.0, 0.0, 0.037, 0.087, 0.176, 0.017, p.arc, cut=0.018)
    q.box(-0.079, 0.0, 0.614, 0.221, 0.357, 0.304, p.orange, cut=0.074, segments=2)
    light = q.section(0.014, 0.0, 0.613)
    light.plate(0.355, 0.21, 0.067, p.graphite, 0.067)
    light.banding(0.319, 0.183, 0.024, 0.083, p.steel, 0.046)
    light.box(0.0, 0.0, 0.066, 0.254, 0.121, 0.027, p.white, cut=0.043)
    light.box(0.0, 0.0, 0.078, 0.263, 0.019, 0.012, p.tire)
    q.cable(
        cubic(
            (-0.199, -0.241, 0.922),
            (0.101, -0.244, 0.717),
            (-0.357, -0.291, 0.607),
            (-0.11, -0.155, 0.339),
            17,
        ),
        0.024,
        p.tire,
        7,
    )
    # The cap wraps only the upper tire, leaving daylight beneath it.
    for s in (-1.0, 1.0):
        arc(q.elevation(y=0.069 * s), 35.0, 169.0, 0.337, 0.074, p.cobalt, 16)
    arc(q.elevation(), 35.0, 169.0, 0.338, 0.079, p.cobalt, 16)


def rear(p):
    wheel(p.elevation(-0.683, 0.0, 0.381), False)
    for s in (-1.0, 1.0):
        a = p.moved(y=0.152 * s)
        a.beam((-0.683, 0.0, 0.381), (-0.126, 0.0, 0.335), 0.114, p.graphite, depth=0.082)
        a.beam((-0.671, 0.0, 0.381), (-0.433, 0.0, 0.752), 0.064, p.steel, n=8)
        spring = a.along((-0.651, 0.0, 0.398), (-0.493, 0.0, 0.656))
        spring.drum(0.0, 0.0, 0.198, 0.043, 0.043, 0.258, p.tire, 9)
        spring.cable(
            [
                (0.057 * cos(t), 0.057 * sin(t), 0.072 + 0.242 * j / 47)
                for j in range(48)
                for t in [tau * j * 5.0 / 47]
            ],
            0.023,
            p.orange,
            6,
        )
        a.elevation().drum(-0.683, 0.381, 0.0, 0.062, 0.062, 0.096, p.slate, 11)
    p.box(-0.693, 0.0, 0.732, 0.552, 0.352, 0.117, p.graphite, cut=0.107, segments=3)
    p.box(-0.919, 0.0, 0.779, 0.152, 0.393, 0.097, p.cobalt, cut=0.053)
    p.box(-0.983, 0.0, 0.774, 0.059, 0.293, 0.047, p.rose, cut=0.017)
    for s in (-1.0, 1.0):
        p.box(-0.834, 0.189 * s, 0.784, 0.231, 0.048, 0.029, p.honey)
    # The seat kick-up follows the forward body curve.
    p.taper(
        -0.498, 0.0, 0.809, 0.738, 0.401, 0.142, [(-0.041, 0.0), (0.009, 0.0), (0.034, 0.032)], p.cobalt, n=3
    )
    p.taper(
        -0.488,
        0.0,
        0.831,
        0.721,
        0.376,
        0.136,
        [(-0.018, 0.0), (0.043, 0.0), (0.079, 0.029), (0.101, 0.07)],
        p.hide,
        n=3,
    )
    p.rim(-0.488, 0.0, 0.839, 0.737, 0.394, 0.037, 0.141, 0.022, p.steel, 3)
    for j in range(6):
        p.moved(-0.619 + 0.071 * j, 0.0, 0.925).box(0.0, 0.0, 0.0, 0.014, 0.273, 0.024, p.wood, cut=0.005)


def cowling(p, inner):
    # Formed shell, drawn on the visible XY face of the side elevation.
    p.plate(0.649, 0.321, 0.087, p.cobalt, 0.126, n=4)
    p.banding(0.620, 0.306, 0.024, 0.094, p.steel, 0.123, 3)
    p.box(0.087, 0.069, 0.086, 0.247, 0.037, 0.022, p.orange, cut=0.009)
    for i in range(5):
        p.moved(x=-0.209 + 0.051 * i, y=-0.004, z=0.081, yaw=-23.0).box(
            0.0, 0.0, 0.0, 0.032, 0.14, 0.049, p.tire, cut=0.008
        )
    for i in (-1.0, 1.0):
        screw(p.moved(i * 0.238, 0.0, 0.088), 0.023)
    if inner:
        p.box(0.0, 0.149, 0.057, 0.241, 0.054, 0.069, p.graphite, cut=0.009)


def body(p):
    p.box(-0.282, 0.0, 0.624, 0.648, 0.386, 0.342, p.graphite, cut=0.079, segments=2)
    for s in (-1.0, 1.0):
        y = 0.182 * s
        p.beam((-0.182, y, 0.523), (0.101, y, 0.308), 0.097, p.cobalt)
        p.beam((0.074, y, 0.308), (0.414, y, 0.314), 0.096, p.cobalt)
        p.beam((0.414, y, 0.314), (0.62, y, 0.912), 0.109, p.cobalt, n=8)
        p.beam((0.341, y, 0.353), (0.58, y, 0.823), 0.042, p.steel, n=8)
    p.box(0.146, 0.0, 0.359, 0.684, 0.408, 0.097, p.graphite, cut=0.067)
    for j in range(9):
        p.box(-0.093 + j * 0.063, 0.0, 0.403, 0.027, 0.323, 0.029, p.slate, cut=0.009)
    p.beam((0.491, -0.176, 0.514), (0.491, 0.176, 0.514), 0.192, p.cobalt)
    p.beam((0.584, -0.155, 0.793), (0.584, 0.155, 0.793), 0.092, p.steel, n=7)
    p.beam((0.532, 0.0, 0.647), (0.618, 0.0, 0.963), 0.085, p.steel, n=8)
    cowling(p.elevation(-0.267, 0.189, 0.648).pitched(180.0), True)
    # Bare stator and worn coolant loops exposed when the outside cowl is removed.
    q = p.elevation(-0.268, -0.187, 0.609)
    q.drum(0.0, 0.0, 0.049, 0.191, 0.191, 0.141, p.tire, 23)
    q.ring(0.0, 0.0, 0.127, 0.191, 0.191, 0.038, 0.041, p.steel, 23)
    q.ring(0.0, 0.0, 0.117, 0.149, 0.149, 0.051, 0.059, p.graphite, 24)
    q.drum(0.0, 0.0, 0.134, 0.086, 0.086, 0.093, p.slate, 14)
    q.drum(0.0, 0.0, 0.193, 0.043, 0.043, 0.039, p.brass, 11)
    for j in range(15):
        a = q.moved(yaw=24.0 * j)
        a.box(0.118, 0.0, 0.161, 0.053, 0.03, 0.047, p.brass, cut=0.009)
        if not j % 3:
            screw(a.moved(0.176, 0.0, 0.149), 0.013)
    for j in range(2):
        p.cable(
            cubic(
                (-0.513, -0.181, 0.671 + 0.051 * j),
                (-0.497, -0.341 - 0.053 * j, 0.238 + 0.031 * j),
                (-0.298, -0.426 - 0.042 * j, 0.379 + 0.011 * j),
                (-0.142, -0.26, 0.528 + j * 0.02),
                14,
            ),
            0.036,
            p.orange if j else p.cobalt,
            7,
        )


def charger(m):
    # Common post centre on the 8 m repair and dive shops. The shoe seats
    # between 5 and 15 cm in front of the threshold depending on post type.
    mount = m.elevation(1.503, -0.047, 0.927)
    mount.box(0.0, 0.0, 0.067, 0.136, 0.308, 0.134, m.graphite, cut=0.021)
    p = mount.moved(z=0.114)
    p.plate(0.179, 0.274, 0.096, m.orange, 0.042)
    p.box(0.0, 0.067, 0.098, 0.107, 0.021, 0.017, m.arc, cut=0.007)
    p.drum(0.0, -0.043, 0.109, 0.067, 0.067, 0.101, m.tire, 13)
    p.drum(0.0, -0.043, 0.142, 0.042, 0.042, 0.133, m.steel, 10)
    p.drum(0.0, -0.043, 0.19, 0.057, 0.057, 0.053, m.orange, 10)
    points = cubic(
        (1.503, -0.368, 0.884), (1.53, -0.926, 0.806), (1.26, -0.281, 0.227), (1.034, -0.604, 0.122), 14
    )
    points.extend(
        cubic(points[-1], (0.754, -0.906, 0.068), (0.557, -0.086, 0.056), (0.223, -0.347, 0.136), 15)[1:]
    )
    points.extend(
        cubic(points[-1], (0.041, -0.441, 0.212), (0.151, -0.49, 0.647), (-0.101, -0.64, 0.688), 11)[1:]
    )
    m.cable(points, 0.041, m.graphite, 8)
    for i in (2, 4, 7, 16):
        m.beam(points[i - 1], points[i], 0.059, m.honey if i == 4 else m.orange, n=8)


def build(m):
    a = mat(m.moved(0.037, -0.933, yaw=1.0), 2.158, 1.453, m.slate)
    a.solid(0.0, 0.0, -0.042, 2.128, 1.422, 0.088)
    # Raised centre scissor jack carries both underframe spars.
    a.box(0.0, 0.113, 0.024, 0.718, 0.374, 0.059, m.graphite, cut=0.044)
    for s in (-1.0, 1.0):
        for sign in (-1.0, 1.0):
            a.beam(
                (0.236 * sign, 0.223 * s + 0.113, 0.032),
                (-0.239 * sign, 0.168 * s + 0.113, 0.227),
                0.043,
                m.orange,
            )
    a.box(0.0, 0.113, 0.216, 0.672, 0.434, 0.081, m.steel, cut=0.049)
    p = m.moved(-0.036, -0.753, 0.031, yaw=6.0)
    front(p)
    rear(p)
    body(p)
    m.solid(0.0, -0.751, 0.441, 1.759, 0.502, 0.882, cut=0.057)
    m.solid(0.514, -0.702, 1.071, 0.318, 0.606, 0.492, cut=0.051)
    cowling(a.moved(-0.431, -0.534, yaw=-4.0), False)
    spanner(a.moved(0.1, -0.479, yaw=-67.0), 0.26, m.steel)
    g = a.moved(0.706, -0.439, yaw=11.0)
    g.box(0.0, 0.0, 0.04, 0.454, 0.367, 0.089, m.graphite, cut=0.053)
    g.rim(0.0, 0.0, 0.078, 0.441, 0.346, 0.027, 0.039, 0.044, m.steel)
    for j in range(3):
        x = (j - 1) * 0.112
        g.ring(x, 0.0, 0.111, 0.047, 0.047, 0.018, 0.059, m.bronze, 9)
        g.box(x, 0.08, 0.095, 0.073, 0.039, 0.039, m.orange, cut=0.01)
    q = stool(m.moved(-1.328, -0.871, yaw=-17.0), m.cobalt)
    cell(q.moved(yaw=11.0), m.orange)
    m.box(-0.914, -0.685, 0.126, 0.109, 0.127, 0.089, m.graphite, cut=0.021)
    m.box(-0.914, -0.685, 0.162, 0.066, 0.097, 0.061, m.orange, cut=0.017)
    m.cable(
        cubic(
            (-1.394, -0.887, 0.651),
            (-1.753, -0.622, 0.674),
            (-1.095, -0.502, 0.122),
            (-0.936, -0.677, 0.184),
            15,
        ),
        0.027,
        m.tire,
        6,
    )
    charger(m)
