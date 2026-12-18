"""The public apron and the artists' door meet on a real raised stage."""

from math import sin, pi
import shapely as s

from .plan import DAIS, FLOOR, STEP, UP, APRON
from .metal import button, course, pad, stair, PINK
from ..nightlane.metal import cubic, radial
from ..urban_blocks.fabrication import plate

R = 2.171
END = 4.52 - R


def steps(m, w):
    rise = (DAIS - FLOOR) / UP
    stair(m, w, STEP * UP, FLOOR, DAIS, 0.036)
    for j in range(UP):
        z = FLOOR + rise * (j + 0.5)
        q = m.moved(y=STEP * j)
        q.box(0.0, 0.5 * STEP, z * 0.5, w, STEP - 0.006, z, m.graphite)
        q.box(0.0, 0.5 * STEP, z - 0.019, w + 0.016, STEP, 0.044, m.wood)
        q.box(0.0, 0.021, z - 0.009, w + 0.03, 0.062, 0.041, m.brass, cut=0.023)
        q.box(0.0, 0.028, max(z - 0.069, 0.042), 0.67 * w, 0.071, 0.024, m.honey)
        for sign in (-1.0, 1.0):
            q.box(0.413 * w * sign, 0.116, z + 0.002, 0.172, 0.041, 0.014, m.steel)
    for side in (-1.0, 1.0):
        q = m.moved(x=side * (0.5 * w + 0.113))
        q.beam((0.0, 0.013, 0.149), (0.0, STEP * UP, 0.934), 0.206, m.bronze, 0.153)
        q.beam((0.0, 0.028, 0.211), (0.0, STEP * UP, 0.994), 0.097, m.arc, n=8)
        for i in (0, 1):
            h = 0.239 + 0.797 * i
            q.drum(0.0, STEP * UP * i, 0.5 * h, 0.141, 0.141, h, m.graphite, 11)
            q.drum(0.0, STEP * UP * i, h, 0.144, 0.144, 0.093, m.bronze, 11)
            q.solid(0.0, STEP * UP * i, h * 0.5, 0.261, 0.261, h, cut=0.045)


def stage(m):
    edge = [
        *radial(180.0, 270.0, R, 11, centre=(-END, APRON + R)),
        *radial(270.0, 360.0, R, 11, centre=(END, APRON + R)),
        (4.52, 21.664, 0.0),
        (-4.52, 21.664, 0.0),
    ]
    shape = s.Polygon([p[:2] for p in edge])
    plate(m, shape, 0.019, DAIS, m.wood, m.cobalt, m.graphite, True)
    plate(m, shape.buffer(-0.128), DAIS - 0.007, DAIS + 0.009, m.deck)
    for sign in (-1.0, 1.0):
        q = m.moved(sign * END, APRON + R, side=sign)
        for r, z, d, h, slot in (
            (0.062, 0.107, 0.11, 0.133, q.graphite),
            (0.076, 0.315, 0.103, 0.049, q.bronze),
            (0.057, 0.421, 0.13, 0.061, q.rose),
            (0.038, 0.688, 0.101, 0.114, q.bronze),
            (0.029, 0.783, 0.133, 0.047, q.steel),
            (-0.18, 0.796, 0.041, 0.039, q.brass),
        ):
            course(q, R + r - d, R + r, z, h, -90.0, 0.0, 11, slot)
        for j in range(6):
            a = q.moved(yaw=-85.0 + j * 15.0).moved(x=R + 0.043)
            a.box(0.0, 0.0, 0.43, 0.161, 0.084, 0.714, q.graphite, cut=0.021)
            a.box(0.079, 0.0, 0.564, 0.022, 0.049, 0.214, q.brass)
        q.box(-0.247, -R - 0.023, 0.42, 0.497, 0.111, 0.769, q.graphite, cut=0.018)
        q.box(-0.222, -R - 0.033, 0.72, 0.451, 0.131, 0.047, q.bronze)
        q.box(R, 1.137, 0.783, 0.096, 2.293, 0.084, q.bronze)
    steps(m.moved(y=APRON - UP * STEP), 3.467)
    steps(m.moved(-4.52 - UP * STEP, 20.436, yaw=-90.0), 1.469)
    for i in range(10):
        m.box((i - 4.5) * 0.624, 17.058, DAIS + 0.007, 0.022, 3.479, 0.013, m.tire)


def blade(m, x, height, tint, light):
    # A bent copper instrument throat with a bell narrowing at the crown.
    points = cubic(
        (x * 0.39, 0.0, 1.21),
        (x * 0.57, -0.171, 4.19),
        (x * 1.09, 0.136, height - 0.663),
        (x, 0.0, height),
        15,
    )
    skins = []
    for i, (u, v, z) in enumerate(points):
        t = i / 15.0
        w = 0.085 + 0.132 * t + 0.123 * sin(pi * t) - 0.166 * t**6
        d = 0.071 + 0.097 * sin(t * pi * 0.763)
        y = v + 0.019
        skins.append(
            [
                (u + a * w, y + b * d, z)
                for a, b in (
                    (-0.681, -1.0),
                    (0.681, -1.0),
                    (1.0, -0.52),
                    (1.0, 0.61),
                    (0.814, 1.0),
                    (-0.814, 1.0),
                    (-1.0, 0.61),
                    (-1.0, -0.52),
                )
            ]
        )
    m.loft(skins, tint)
    for sign in (-1.0, 1.0):
        rim = [row[0 if sign < 0 else 1] for row in skins]
        m.cable(rim, 0.049 if sign > 0 else 0.031, m.brass if sign > 0 else light, 6)
    spine = [((f[0][0] + f[1][0]) * 0.5, f[0][1] - 0.008, f[0][2]) for f in skins]
    m.cable(spine, 0.081, m.graphite, 7)
    m.cable([(u, v - 0.028, z) for u, v, z in spine[4:]], 0.039, light, 6)


def instrument(m):
    # An open eye: a suspended iris, two incomplete shell rings and a
    # spun brass centre in front of the blue and crimson resonator wall.
    for r, z, t, h, a, b, slot in (
        (2.356, 0.046, 0.181, 0.241, 11.0, 168.0, m.graphite),
        (2.408, 0.276, 0.056, 0.109, 11.0, 168.0, m.brass),
        (2.211, 0.193, 0.054, 0.131, -26.0, 211.0, m.rose),
        (2.148, 0.041, 0.076, 0.156, -69.0, 263.0, m.bronze),
        (1.789, 0.179, 0.123, 0.263, -52.0, 198.0, m.cobalt),
        (1.739, 0.42, 0.084, 0.093, -49.0, 197.0, m.honey),
        (1.361, 0.262, 0.157, 0.204, 153.0, 373.0, m.bronze),
        (1.312, 0.462, 0.061, 0.071, 161.0, 379.0, m.arc),
    ):
        course(m, r, r + t, z, h, a, b, 44 if b - a > 180 else 28, slot)
    for angle in (17.0, 76.0, 139.0, 211.0, 251.0):
        p = m.moved(yaw=angle)
        p.box(1.958, 0.0, 0.134, 1.191, 0.147, 0.313, p.graphite, cut=0.032)
        p.drum(2.136, 0.0, -0.241, 0.115, 0.115, 1.176, p.bronze, 10)
        p.drum(2.137, 0.0, 0.321, 0.081, 0.081, 0.083, p.steel, 8)
    for i in (0, 1, 2):
        a = m.moved(yaw=120.0 * i + 72.0)
        a.box(0.0, 0.962, 0.178, 0.106, 1.735, 0.171, m.steel, cut=0.026)
        q = a.moved(0.0, 1.656, 0.249)
        q.box(0.0, 0.0, 0.0, 0.189, 0.437, 0.331, m.graphite, cut=0.045)
        button(q.moved(z=0.166), 0.117, m.brass)
        # The asymmetric swept blades flare away from the central axle.
        curve = cubic(
            (-0.081, 0.16, 0.539), (-1.044, 0.368, 0.716), (-0.748, 1.059, 0.399), (0.385, 1.317, 0.277), 13
        )
        a.cable(curve, lambda t: 0.061 + 0.258 * sin(pi * t) ** 0.67, m.bronze, 10)
        a.cable(
            [(x, y, z + 0.031 + 0.107 * sin(pi * i / 13.0)) for i, (x, y, z) in enumerate(curve)],
            0.043,
            m.rose,
            7,
        )
    m.lathe(
        [(-0.312, 0.237), (0.209, 0.341), (0.343, 0.536), (0.487, 0.411), (0.593, 0.396), (0.683, 0.211)],
        m.graphite,
        19,
    )
    for r, z, t, h, slot in (
        (0.562, 0.332, 0.127, 0.064, m.brass),
        (0.417, 0.479, 0.073, 0.093, m.steel),
        (0.406, 0.557, 0.067, 0.071, m.jade),
    ):
        m.ring(0.0, 0.0, z, r, r, t, h, slot, 24)
    m.drum(0.0, 0.0, 0.679, 0.214, 0.214, 0.072, m.honey, 16)
    m.fixture("bay", (0.0, 0.0, 0.788), (0.0, -0.256, 1.0), (0.379, 0.357), 3189, 9.38, PINK)


def backdrop(m):
    m.box(0.0, 19.081, 5.337, 5.727, 0.374, 9.496, m.tire, cut=0.116)
    m.solid(0.0, 18.958, 5.162, 5.817, 0.877, 9.676)
    for sign in (-1.0, 1.0):
        m.box(2.894 * sign, 19.021, 5.341, 0.207, 0.314, 9.482, m.bronze, cut=0.051)
        for k in range(4):
            h = 2.466 + k * 2.061
            m.box(2.899 * sign, 18.939, h, 0.247, 0.516, 0.227, m.cobalt, cut=0.044)
            if h > 3.0:
                m.beam((2.942 * sign, 19.014, h), (4.914 * sign, 18.061, h + 0.351), 0.191, m.slate, n=10)
    for i in range(-7, 8):
        x = i * 0.565
        h = 9.72 - 0.691 * abs(i) - 0.326 * (i % 2)
        q = m.moved(y=18.719 + 0.019 * abs(i))
        blade(q, x, h, m.wine if i % 3 else m.cobalt, m.rose if i % 2 else m.arc)
    m.box(0.0, 18.736, 1.31, 5.257, 0.513, 0.996, m.graphite, cut=0.072)
    m.box(0.0, 18.469, 1.471, 5.338, 0.156, 0.093, m.bronze, cut=0.034)
    m.box(0.0, 18.463, 1.611, 5.142, 0.107, 0.068, m.rose)
    instrument(m.elevation(0.0, 18.217, 5.911))
    # The bridge behind the instruments opens onto the artists' door.
    for sign in (-1.0, 1.0):
        p = m.moved(2.16 * sign, 19.25, 1.931, yaw=180.0)
        p.box(0.0, 0.0, 0.0, 0.937, 0.232, 2.199, m.cobalt, cut=0.099)
        for j in range(7):
            p.box(0.0, -0.112, 0.191 + j * 0.083, 0.731, 0.084, 0.041, m.steel)
        p.box(0.0, -0.128, -0.214, 0.723, 0.126, 0.196, m.graphite)
        p.box(0.0, -0.194, -0.213, 0.591, 0.047, 0.036, m.arc)
    for side in (-1.0, 1.0):
        p = m.moved(x=3.757 * side, y=18.276)
        for k in range(3):
            speaker(p.moved(z=5.114 + 0.687 * k, yaw=13.0 * side), 0.837)
        p.beam((0.0, 0.0, 6.58), (0.0, 0.0, 10.061), 0.162, m.graphite, n=8)
        p.box(0.0, 0.0, 6.863, 0.947, 0.746, 0.217, m.slate, cut=0.063)
        p.cable(
            cubic(
                (0.0, 0.067, 6.716),
                (0.105, 0.245, 8.691),
                (-1.155 * side, 0.159, 6.49),
                (-0.865 * side, 0.759, 8.561),
                16,
            ),
            0.073,
            m.tire,
            7,
        )
        p.cable(
            cubic(
                (-0.239, 0.094, 6.717), (-0.572, 0.631, 8.37), (0.638, 0.512, 9.146), (0.0, 0.013, 9.827), 13
            ),
            0.047,
            m.bronze,
            7,
        )
    m.box(0.0, 21.551, 2.543, 8.719, 0.164, 3.871, m.indigo)
    for i in range(9):
        m.box((i - 4) * 0.922, 21.458, 2.49, 0.048, 0.091, 3.386, m.bronze)


def speaker(p, w):
    p.box(0.0, 0.0, 0.0, w, 0.659, 0.733, p.tire, cut=0.087, segments=2)
    p.box(0.0, -0.313, 0.0, w * 0.873, 0.107, 0.691, p.graphite, cut=0.028)
    q = p.elevation(0.0, -0.358, 0.0)
    q.ring(0.0, 0.0, 0.037, 0.307, 0.307, 0.051, 0.066, p.steel, 16)
    q.drum(0.0, 0.0, 0.049, 0.269, 0.269, 0.055, p.tire, 16)
    q.drum(0.0, 0.0, 0.083, 0.113, 0.113, 0.051, p.slate, 11)
    q.ring(0.0, 0.0, 0.086, 0.219, 0.219, 0.013, 0.021, p.bronze, 16)


def stand(p, h, r=0.36):
    p.drum(0.0, 0.0, h * 0.5, 0.024, 0.024, h, p.steel, 7)
    p.drum(0.0, 0.0, 0.219, 0.054, 0.054, 0.109, p.graphite, 9)
    for i in range(3):
        a = p.moved(yaw=120.0 * i + 11.0)
        a.beam((0.0, 0.0, 0.23), (r, 0.0, 0.019), 0.037, p.steel, n=6)
        a.drum(r, 0.0, 0.013, 0.043, 0.043, 0.034, p.tire, 8)


def percussion(p):
    def skin(q, r, h):
        q.drum(0.0, 0.0, 0.0, r, r, h, p.wine, 16)
        for sign in (-1.0, 1.0):
            q.ring(0.0, 0.0, sign * 0.493 * h, r + 0.026, r + 0.026, 0.042, 0.038, p.steel, 16)
            q.drum(0.0, 0.0, sign * 0.506 * h, r * 0.941, r * 0.941, 0.022, p.tire, 16)
        for i in range(6):
            a = q.moved(yaw=i * 60.0)
            a.box(r, 0.0, 0.0, 0.043, 0.043, h, p.bronze)

    skin(p.elevation(0.0, -0.271, 0.394), 0.368, 0.473)
    for x, y, r, z in (
        (-0.467, -0.067, 0.214, 0.717),
        (0.383, 0.17, 0.255, 0.651),
        (0.076, -0.287, 0.172, 0.941),
    ):
        p.drum(x, y, z * 0.45, 0.037, 0.037, z * 0.909, p.steel, 8)
        p.drum(x, y, 0.042, 0.144, 0.144, 0.091, p.graphite, 9)
        skin(p.moved(x, y, z).pitched(-14.0), r, 0.281)
    for x, y, h, r in (
        (-0.736, 0.183, 1.187, 0.319),
        (0.721, -0.238, 1.423, 0.371),
        (-0.383, -0.53, 1.329, 0.261),
    ):
        q = p.moved(x, y, yaw=17.0 * x)
        stand(q, h, 0.267)
        q.moved(z=h - 0.027).pitched(-11.0).lathe(
            [(-0.046, 0.024), (-0.04, r), (-0.021, r), (0.0, 0.206 * r), (0.053, 0.043)], p.brass, 15
        )
        q.drum(0.0, 0.0, h, 0.037, 0.037, 0.169, p.graphite, 7)
    p.drum(0.0, 0.366, 0.237, 0.069, 0.069, 0.484, p.graphite, 9)
    p.drum(0.0, 0.366, 0.473, 0.227, 0.227, 0.091, p.hide, 13)
    p.solid(0.0, 0.0, 0.508, 1.676, 1.107, 1.041, cut=0.144)


def keys(p):
    for sign in (-1.0, 1.0):
        q = p.moved(y=0.183 * sign)
        for side in (-1.0, 1.0):
            q.beam((0.59 * side, 0.0, 0.016), (-0.419 * side, 0.0, 0.886), 0.069, p.steel)
            q.box(0.57 * side, 0.0, 0.024, 0.229, 0.171, 0.057, p.graphite, cut=0.022)
    pad(p.moved(z=0.827), 1.479, 0.591, 0.169, p.cobalt, 0.081)
    for j in range(28):
        x = (j - 13.5) * 0.046
        p.box(x, 0.068, 0.99, 0.041, 0.304, 0.061, p.enamel)
        if j % 7 not in (1, 4):
            p.box(x + 0.024, 0.017, 1.015, 0.027, 0.184, 0.077, p.tire)
        p.box(x, -0.187, 1.009, 0.026, 0.089, 0.037, p.rose if j % 4 == 0 else p.graphite)
    for i in range(2):
        p.box((i - 0.5) * 0.817, -0.287, 0.916, 0.384, 0.026, 0.039, p.jade)
    p.solid(0.0, 0.0, 0.491, 1.431, 0.558, 1.01)


def microphone(p, h):
    stand(p, h)
    p.beam((-0.061, 0.16, h - 0.158), (0.147, -0.208, h + 0.161), 0.026, p.bronze, n=7)
    p.beam((0.11, -0.145, h + 0.099), (0.161, -0.266, h + 0.206), 0.059, p.graphite, n=9)
    p.beam((0.144, -0.236, h + 0.179), (0.18, -0.287, h + 0.22), 0.083, p.steel, n=9)
    p.cable(
        cubic(
            (0.139, -0.129, h + 0.108),
            (0.376, 0.231, h * 0.5),
            (0.065, 0.367, 0.021),
            (0.477, 0.216, 0.013),
            16,
        ),
        0.017,
        p.tire,
        6,
    )


def build(m):
    stage(m)
    backdrop(m)
    q = m.moved(y=17.364, z=DAIS + 0.008)
    percussion(q.moved(x=0.044, yaw=8.0))
    keys(q.moved(-2.016, -0.196, yaw=-18.0))
    microphone(q.moved(-1.352, -1.406, yaw=21.0), 1.431)
    microphone(q.moved(1.268, -1.58, yaw=-26.0), 1.377)
    for j in range(2):
        a = q.moved(x=2.085, y=-0.059, yaw=18.0)
        speaker(a.moved(z=0.366 + j * 0.724), 0.961)
    a.solid(0.0, 0.0, 0.706, 0.949, 0.651, 1.439)
    for sign in (-1.0, 1.0):
        p = m.moved(sign * 2.681, 15.619, DAIS + 0.007, yaw=-sign * 11.0)
        p.box(0.0, 0.0, 0.183, 0.939, 0.533, 0.357, m.tire, cut=0.073)
        p.moved(z=0.272).pitched(23.0).box(0.0, 0.0, 0.0, 0.838, 0.421, 0.161, m.slate, cut=0.051)
        p.box(0.0, -0.244, 0.171, 0.607, 0.076, 0.111, m.graphite)
        p.solid(0.0, 0.0, 0.197, 0.877, 0.46, 0.418, cut=0.051)
