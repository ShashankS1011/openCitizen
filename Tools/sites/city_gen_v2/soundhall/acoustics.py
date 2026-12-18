"""The west baffle and the smaller acoustic screens at the house doors."""

from math import sin, cos
from .plan import PITCH
from .metal import button, cord, spot, IRIS, ICE
from .lounge import velvet


def transducer(q, r, slot):
    q.drum(0.0, 0.0, 0.0, r, r, 0.111, q.tire, 19)
    q.ring(0.0, 0.0, 0.068, r * 0.951, r * 0.951, r * 0.107, 0.074, q.bronze, 19)
    q.drum(0.0, 0.0, 0.074, r * 0.871, r * 0.871, 0.097, q.slate, 20)
    q.ring(0.0, 0.0, 0.122, 0.614 * r, 0.614 * r, 0.077 * r, 0.053, slot, 18)
    q.lathe([(0.09, 0.423 * r), (0.148, 0.344 * r), (0.166, 0.254 * r)], q.graphite, 12)
    q.drum(0.0, 0.0, 0.173, r * 0.177, r * 0.177, 0.032, q.brass, 12)
    for i in range(6):
        a = q.moved(yaw=i * 60.0 + 3.0)
        button(a.moved(x=0.746 * r, z=0.119), 0.061 * r, q.bronze)


def baffle(p):
    # The reinforcing edge is fixed to the upper curtain wall. A sharp
    # elbow projects out of the wall into half of the lower track.
    p.box(0.0, 0.0, 2.201, 10.967, 0.158, 4.293, p.graphite, cut=0.067)
    p.box(0.0, -0.067, 2.344, 10.589, 0.163, 3.818, p.tire, cut=0.081)
    for j in range(33):
        x = (j - 16) * 0.312
        h = 0.822 + 0.91 * (0.5 + 0.5 * cos(0.811 * x + 1.118)) + 0.45 * sin(3.031 * x + 0.3)
        z = 2.344 + 0.56 * cos(0.88 * x - 0.8)
        q = p.moved(x, -0.136, z)
        q.box(0.0, 0.0, 0.0, 0.164, 0.139, h + 0.594, p.cobalt, cut=0.039)
        q.box(0.0, -0.063, 0.0, 0.084, 0.076, h, p.bronze, cut=0.024)
        if j % 2 == 0:
            q.box(0.0, -0.082, 0.027, 0.027, 0.061, 0.741 * h, p.rose if j % 6 else p.honey)
    # Two braided resonator traces converge at the middle drive.
    for j in range(3):
        pts = []
        for i in range(47):
            x = (i - 23) * 0.222
            z = 2.29 + 0.78 * sin(x * 0.956 + j * 1.01) + 0.29 * cos(x * 1.67 + j * 1.173)
            pts.append((x, -0.224 - j * 0.026, z))
        p.cable(pts, 0.082, p.steel, 7)
        p.cable([(x, y - 0.041, z) for x, y, z in pts], 0.036, (p.rose, p.arc, p.honey)[j], 6)
    for x, z, r, slot in (
        (-3.814, 2.426, 0.636, p.arc),
        (-0.451, 2.336, 0.812, p.rose),
        (4.13, 1.811, 0.527, p.honey),
    ):
        transducer(p.elevation(x, -0.229, z), r, slot)
    for sign in (-1.0, 1.0):
        p.box(sign * 5.134, -0.106, 2.131, 0.314, 0.319, 4.224, p.graphite, cut=0.066)
        p.box(sign * 5.096, -0.231, 2.263, 0.067, 0.132, 3.664, p.brass)
        q = p.moved(sign * 3.49, -0.516, 4.232)
        q.box(0.0, 0.0, 0.0, 1.991, 1.016, 0.486, p.graphite, cut=0.094)
        q.box(0.0, 0.0, -0.221, 1.733, 0.813, 0.13, p.bronze, cut=0.056)
        q.box(0.0, -0.074, -0.279, 1.273, 0.266, 0.071, p.arc, cut=0.042)
        q.fixture(
            "shade",
            (0.0, -0.12, -0.411),
            (0.0, -0.854, -1.0),
            (1.048, 0.189),
            2153,
            6.96,
            ICE if sign > 0 else IRIS,
        )


def inset(p, tint, side):
    # Impact strip to the floor and a light over a split acoustic cone.
    p.box(0.0, 0.0, 2.148, 1.841, 0.131, 4.23, p.slate, cut=0.049)
    p.box(0.0, -0.064, 2.166, 1.624, 0.117, 3.674, p.graphite, cut=0.052)
    p.box(0.0, -0.106, 0.286, 1.767, 0.231, 0.456, p.tire, cut=0.089)
    for i in range(7):
        q = p.moved((i - 3) * 0.211, -0.137)
        h = 2.443 + 0.436 * sin(i * 0.419 + 0.777 * side)
        q.box(0.0, 0.0, 1.996, 0.121, 0.101, h, p.bronze, cut=0.031)
        q.box(0.0, -0.049, 2.314, 0.041, 0.049, h - 0.724, tint if i % 3 == 0 else p.steel)
    transducer(p.elevation(-0.173, -0.197, 2.322), 0.567, tint)
    p.box(0.0, -0.149, 3.918, 1.112, 0.277, 0.229, p.tire, cut=0.049)
    p.box(0.0, -0.262, 3.869, 0.882, 0.123, 0.073, p.honey, cut=0.023)


def finish(p):
    # Vertical coves to either side of the cloakroom.
    for sign in (-1.0, 1.0):
        inset(p.moved(3.717 * sign, 1.214, yaw=180.0), p.arc if sign > 0 else p.rose, sign)
        a = p.moved(2.353 * sign, 1.449)
        for dx, mat in ((0.0, p.brass), (0.19, p.tire), (0.261, p.bronze)):
            a.box(-dx * sign, 0.0, 0.04, 0.037, 2.251, 0.022, mat)
        for j in range(5):
            a.box(
                -0.164 * sign, 1.036 - j * 0.267, 0.051, 0.309, 0.041, 0.011, p.honey if j == 1 else p.bronze
            )
    for x in (-10.734, -5.276):
        q = p.moved(x, 21.636)
        inset(q, p.rose, -1)
    # The aisle to the rear door is subtly picked out from the dance floor.
    for side in (-1.0, 1.0):
        f = p.moved(-8.0 + side * 1.364, 17.955)
        f.box(0.0, 0.0, 0.035, 0.052, 6.491, 0.044, p.bronze)
        for j in range(9):
            f.box(
                0.0, j * 0.564 - 1.31, 0.044, 0.094, 0.153, 0.038, p.arc if not j % 4 else p.steel, cut=0.034
            )
    a = p.moved(-7.865, 19.117, 4.621)
    a.box(0.0, 0.0, 0.037, 3.821, 0.711, 0.414, p.graphite, cut=0.098)
    a.box(0.0, 0.0, -0.139, 2.326, 0.316, 0.109, p.bronze, cut=0.047)
    a.box(0.0, 0.0, -0.177, 1.749, 0.192, 0.081, p.arc, cut=0.044)
    spot(a, "plenum", (0.0, 0.0, -0.292), (1.327, 0.167), 1838, 5.8, ICE)
    # Service conduits return into a shallow cavity at the back.
    for side in (-1.0, 1.0):
        f = p.moved(side * 2.214, 21.371)
        f.box(0.0, 0.0, 2.462, 1.597, 0.104, 2.88, p.slate, cut=0.049)
        for i in range(6):
            q = f.moved((i - 2.5) * 0.206, -0.096)
            q.drum(0.0, 0.0, 2.478, 0.057, 0.057, 2.614, p.bronze if i % 3 else p.graphite, 8)
            q.box(0.0, 0.0, 1.997, 0.189, 0.176, 0.343, p.cobalt, cut=0.063)
            q.box(0.0, -0.082, 2.024, 0.064, 0.036, 0.239, p.arc)
        for z in (1.246, 3.733):
            f.box(0.0, -0.083, z, 1.537, 0.221, 0.231, p.graphite, cut=0.047)


def rib(q):
    # Recessed wall strips create soft rhythm beneath the high stair.
    for i in range(4):
        p = q.moved((i - 1.5) * 1.977)
        p.box(0.0, -0.011, 2.422, 1.729, 0.207, 2.328, p.graphite, cut=0.067)
        for j in range(4):
            a = p.moved((j - 1.5) * 0.308, -0.109)
            a.box(0.0, 0.0, 2.421, 0.149, 0.137, 1.969, p.bronze, cut=0.029)
            a.box(0.0, -0.067, 2.479, 0.061, 0.053, 1.371, p.rose if j == i else p.slate, cut=0.019)
        p.box(0.0, -0.166, 3.637, 1.621, 0.316, 0.174, p.tire, cut=0.073)
        p.box(0.0, -0.294, 3.601, 1.377, 0.126, 0.054, p.honey, cut=0.019)
    for sign in (-1.0, 1.0):
        a = q.moved(3.466 * sign, -0.234, 3.977)
        a.box(0.0, 0.0, 0.0, 0.339, 0.47, 0.546, p.slate, cut=0.074)
        a.box(0.0, -0.164, -0.213, 0.231, 0.231, 0.214, p.bronze, cut=0.069)
    cord(q, (-3.467, -0.361, 4.034), (3.468, -0.361, 4.034), 0.211, 0.069, p.bronze, n=24)


def build(m):
    finish(m)
    baffle(m.moved(-11.55, 10.631, PITCH, yaw=90.0))
    rib(m.moved(-11.471, 10.031, yaw=90.0))
    # Folded velvet lines the far ends of the front and rear dining rooms.
    for x, z, tint in ((7.915, 0.0, m.wine), (7.766, PITCH, m.indigo), (-8.264, PITCH, m.wine)):
        p = m.moved(x, 1.418, z, yaw=180.0)
        velvet(p.moved(z=0.684), 5.766, 3.647, tint, 17, 1.663 + x * 0.132)
        for i in (-1.0, 1.0):
            p.box(i * 2.851, -0.012, 4.549, 0.146, 0.293, 0.552, m.bronze, cut=0.067)
    q = m.moved(9.413, 21.471, PITCH)
    velvet(q.moved(z=0.161), 4.296, 4.176, m.indigo, 13, 2.741)
    for sign in (-1.0, 1.0):
        q.drum(sign * 2.056, 0.0, 2.451, 0.091, 0.091, 4.864, q.bronze, 10)
