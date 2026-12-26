"""Three civic pieces from the potteries, lantern makers and plant nurseries."""

from __future__ import annotations

from math import cos, sin

from ...nightlane.metal import BULB, MINT, PETAL, cubic
from .machinery import lathe_base


def _leaf(q, length, width, slot, curl):
    """Fold the leaves over a central rib. The returns are modeled, including from below."""
    sections = []
    for k in range(7):
        t = k / 6.0
        s = width * (0.037 + 0.963 * sin(t * 3.14159) ** 0.774)
        x = length * t
        z = length * (0.32 * sin(t * 3.14159) - t * t * curl)
        y = x * 0.169 * t
        sections.append(
            [
                (x, y - s, z + 0.21 * s),
                (x, y, z - 0.004),
                (x, y + s, z + 0.32 * s),
                (x, y, z + 0.131 * s + 0.003),
            ]
        )
    q.loft(sections, slot)
    if length > 0.49:
        q.cable([k[3] for k in sections[:6]], 0.01, q.sage, 5)


def _rosette(p, seed):
    for n in range(8):
        q = p.moved(z=0.018 * n, yaw=137.51 * n + 41.5 * seed)
        length = 0.575 - 0.039 * n + 0.056 * cos(1.72 * seed + 2.69 * n)
        _leaf(
            q,
            length,
            length * 0.154,
            p.sage if n in (1, 3, 6) else p.leaf,
            0.438 - 0.184 * n + 0.19 * sin(n * 2.33 + seed),
        )


def hanginggarden(m):
    """An irrigation return runs up a fluted centre through three cantilevered growing beds."""
    m.lathe(
        [
            (-0.017, 1.2),
            (0.066, 1.36),
            (0.178, 1.36),
            (0.225, 1.213),
            (0.768, 1.476),
            (0.816, 1.461),
        ],
        m.slate,
        40,
    )
    m.ring(0, 0, 0.191, 1.362, 1.362, 0.104, 0.04, m.brass, 48)
    m.ring(0, 0, 0.833, 1.509, 1.509, 0.113, 0.115, m.enamel, 48)
    m.drum(0, 0, 0.428, 1.459, 1.459, 0.905, -1, 24, True)
    for j in range(27):
        q = m.moved(yaw=j * 360 / 27)
        q.beam((1.21, 0, 0.21), (1.445, 0, 0.763), 0.066, m.bronze, n=5)
    m.drum(0, 0, 0.84, 1.419, 1.419, 0.048, m.graphite, 40)
    for j in range(11):
        q = m.moved(yaw=360 * j / 11).moved(1.033, 0, 0.855)
        _rosette(q, j)
    for j in range(3):
        q = m.moved(yaw=j * 120.0 + 21.0)
        q.cable(
            cubic(
                (0.973, 0, 0.782),
                (0.364, 0, 1.196),
                (0.241, 0, 2.976),
                (0.089, 0, 4.429),
                11,
            ),
            lambda t: 0.163 - 0.052 * t,
            m.bronze,
            9,
        )
    m.drum(0, 0, 2.521, 0.197, 0.197, 3.675, m.graphite, 16)
    m.drum(0, 0, 2.65, 0.313, 0.313, 3.731, -1, 12, True)
    for j, (z, x, r) in enumerate(
        ((1.844, 0.563, 0.653), (2.902, 0.496, 0.672), (3.982, 0.364, 0.58))
    ):
        side = m.moved(z=z, yaw=-23.0 + 134.0 * j)
        side.box(x * 0.57, 0, -0.135, x + 0.469, 0.267, 0.251, m.brass, cut=0.082)
        bowl = side.moved(x)
        bowl.lathe(
            [
                (-0.362, r * 0.51),
                (-0.264, r * 0.564),
                (-0.096, r * 0.981),
                (-0.042, r),
                (0.032, r),
            ],
            m.enamel,
            24,
        )
        bowl.ring(0, 0, 0.022, r + 0.023, r + 0.023, 0.075, 0.048, m.brass, 32)
        bowl.ring(0, 0, -0.142, r * 0.912, r * 0.912, 0.045, 0.033, m.jade, 32)
        bowl.drum(0, 0, 0.044, r - 0.052, r - 0.052, 0.054, m.slate, 24)
        bowl.drum(0, 0, -0.201, r, r, 0.501, -1, 14, True)
        for k in range(6):
            _rosette(bowl.moved(yaw=k * 60.0).moved(0.347, 0, 0.062), k + 11 * j)
        # One longer trailing spray per bowl follows the rim towards the light.
        shoot = cubic(
            (r - 0.103, 0, 0.096),
            (r + 0.29, 0.03, 0.366),
            (r + 0.325, -0.14, -0.652),
            (r + 0.17, 0.142, -0.861),
            11,
        )
        bowl.cable(shoot, 0.038, m.leaf, 6)
        for k, v in enumerate(shoot[1:-1]):
            _leaf(
                bowl.moved(*v, yaw=-61.0 + 131.0 * (k % 2)),
                0.205,
                0.053,
                m.sage if k % 3 else m.leaf,
                0.356,
            )
    m.lathe([(4.16, 0.166), (4.337, 0.27), (4.498, 0.219), (4.673, 0.06)], m.bronze, 20)
    m.ring(0, 0, 4.387, 0.278, 0.278, 0.07, 0.051, m.jade, 24)
    m.fixture(
        "shade", (0.0, 0.0, 4.107), (0.0, 0.0, -1.0), (0.409, 0.264), 1377, 4.52, MINT
    )


def _lamp(p, r, h, slot):
    """Fluted shades, metal ribs, vented collar and hanging silk cords."""
    p.lathe(
        [
            (-h, 0.34 * r),
            (-0.837 * h, 0.816 * r),
            (-0.512 * h, 0.978 * r),
            (0.44 * h, r),
            (0.816 * h, 0.84 * r),
            (h, 0.326 * r),
        ],
        slot,
        20,
    )
    for n in range(8):
        q = p.moved(yaw=n * 45.0)
        q.cable(
            [
                (0.286 * r, 0.0, -h),
                (0.851 * r, 0.0, -0.82 * h),
                (r, 0.0, -0.51 * h),
                (1.026 * r, 0.0, 0.452 * h),
                (0.852 * r, 0.0, 0.836 * h),
                (0.268 * r, 0.0, h),
            ],
            0.021,
            p.bronze,
            5,
        )
    for side in (-1.0, 1.0):
        p.ring(0, 0, h * side * 0.778, 0.898 * r, 0.898 * r, 0.037, 0.046, p.indigo, 18)
        p.drum(0, 0, h * side * 0.993, 0.438 * r, 0.438 * r, 0.123, p.brass, 14)
    p.drum(0, 0, -h - 0.113, 0.014, 0.014, 0.166, p.brass, 8)
    p.lathe(
        [
            (-h - 0.387, 0.047),
            (-h - 0.271, 0.034),
            (-h - 0.206, 0.048),
            (-h - 0.174, 0.02),
        ],
        p.red,
        9,
    )
    p.drum(0, 0, 0, r, r, h * 1.98, -1, 10, True)


def lanterns(m):
    """Bent ceramic branches carry prayer lanterns at staggered heights."""
    lathe_base(m, m.bronze, r=1.63, seats=True)
    m.lathe(
        [(0.422, 1.019), (0.757, 0.582), (0.932, 0.419), (1.398, 0.274)], m.indigo, 24
    )
    m.drum(0, 0, 0.746, 0.666, 0.666, 0.599, -1, 16, True)
    m.drum(0, 0, 2.68, 0.202, 0.202, 3.645, m.graphite, 16)
    m.drum(0, 0, 2.68, 0.276, 0.276, 3.791, -1, 12, True)
    for z in (0.78, 1.15, 1.34, 1.65, 2.13, 3.61, 4.48):
        r = 0.559 if z < 1 else 0.36 if z < 1.24 else 0.294
        m.ring(0, 0, z, r, r, 0.149, 0.059, m.brass, 20)
    for j, (angle, reach, z, r, h) in enumerate(
        (
            (27, 1.26, 2.341, 0.288, 0.472),
            (156, 1.094, 3.047, 0.362, 0.581),
            (253, 1.241, 2.692, 0.238, 0.36),
            (91, 1.287, 3.968, 0.281, 0.58),
            (317, 1.061, 3.836, 0.341, 0.442),
            (202, 0.76, 4.79, 0.31, 0.352),
            (37, 0.45, 5.134, 0.217, 0.442),
        )
    ):
        arm = m.moved(yaw=angle)
        top = z + h + 0.337
        a = (0.122, 0.0, min(top - 1.68, 3.969))
        d = (reach + 0.109, 0.0, top)
        c = (max(0.431, reach - 0.356), 0.0, top - 0.189)
        curve = cubic(a, (0.481, 0.0, a[2] + 0.688), c, d, 11)
        arm.cable(curve, lambda t: 0.117 - 0.062 * t, m.bronze, 9)
        arm.cable([(x, y + 0.048, v) for x, y, v in curve], 0.021, m.brass, 7)
        arm.drum(reach, 0, z + h + 0.141, 0.018, 0.018, 0.398, m.graphite, 7)
        arm.drum(reach, 0, top - 0.027, 0.059, 0.059, 0.076, m.brass, 10)
        arm.beam(a, c, 0.125, -1, solid=True, n=6)
        arm.beam(c, d, 0.089, -1, solid=True, n=6)
        arm.beam(d, (reach, 0.0, z), 0.035, -1, solid=True, n=6)
        lamp = arm.moved(reach, 0, z)
        _lamp(lamp, r, h, (m.warm, m.rose, m.honey, m.warm, m.honey, m.warm, m.rose)[j])
        if j in (0, 1):
            lamp.fixture(
                "shade",
                (0, 0, -h - 0.068),
                (0, 0, -1),
                (0.4, 0.3),
                1003,
                3.84,
                PETAL if j else BULB,
            )


def fountain(m):
    """A gravity-fed rain chain with turned ceramic catch bowls.

    The port's condenser captures vapour between showers. Slender lengths
    of glass show the water level within the brass fall-pipes.
    """
    lathe_base(m, m.bronze, r=1.767)
    m.lathe([(0.381, 1.59), (0.666, 1.675), (0.764, 1.685)], m.indigo, 48)
    m.ring(0, 0, 0.779, 1.731, 1.731, 0.169, 0.096, m.enamel, 48)
    m.drum(0, 0, 0.742, 1.628, 1.628, 0.087, m.blue, 48)
    m.drum(0, 0, 0.605, 1.704, 1.704, 0.452, -1, 24, True)
    for j in range(32):
        a = m.moved(yaw=j * 11.25)
        a.box(
            1.645, 0, 0.837, 0.093, 0.14, 0.018, m.bronze if j % 4 else m.jade, cut=0.02
        )
    m.drum(0, 0, 2.514, 0.144, 0.144, 3.553, m.brass, 16)
    m.drum(0, 0, 2.744, 0.23, 0.23, 4.043, -1, 12, True)
    for j, (r, z) in enumerate(((1.205, 1.82), (0.793, 2.842), (0.513, 3.902))):
        p = m.moved(z=z)
        p.lathe(
            [
                (-0.657, 0.206),
                (-0.554, r * 0.44),
                (-0.341, r * 0.546),
                (-0.182, r * 0.872),
                (-0.075, r),
            ],
            m.enamel,
            40,
        )
        p.ring(0, 0, -0.097, r + 0.021, r + 0.021, 0.081, 0.093, m.bronze, 40)
        p.drum(0, 0, -0.077, r - 0.024, r - 0.024, 0.056, m.blue, 40)
        p.ring(
            0,
            0,
            -0.35,
            max(0.31, r * 0.572),
            max(0.31, r * 0.572),
            0.079,
            0.073,
            m.jade,
            32,
        )
        p.drum(0, 0, -0.262, r, r, 0.469, -1, 16, True)
        span = z - (0.778, 1.743, 2.759)[j]
        for i in range(6):
            q = p.moved(yaw=32.0 * j + i * 60.0)
            q.box(r + 0.064, 0.0, -0.091, 0.334, 0.157, 0.149, m.brass, cut=0.039)
            q.drum(r + 0.17, 0.0, -0.5 * span, 0.049, 0.049, span, m.arc, 9)
            q.drum(r + 0.17, 0.0, -0.174, 0.08, 0.08, 0.137, m.bronze, 10)
            q.drum(r + 0.17, 0.0, 0.026 - span, 0.152, 0.152, 0.044, m.brass, 13)
            q.ring(r + 0.17, 0.0, 0.055 - span, 0.124, 0.124, 0.047, 0.051, m.jade, 13)
            q.drum(r + 0.17, 0.0, -0.5 * span, 0.073, 0.073, span, -1, 6, True)
    m.lathe(
        [
            (3.718, 0.237),
            (3.942, 0.287),
            (4.104, 0.292),
            (4.214, 0.225),
            (4.566, 0.079),
            (4.706, 0.019),
        ],
        m.brass,
        24,
    )
    for j in range(8):
        q = m.moved(yaw=45.0 * j)
        q.cable(
            cubic(
                (0.154, 0, 4.092),
                (0.263, 0.0, 4.28),
                (0.561, 0.0, 4.486),
                (0.421, 0.0, 4.715),
                7,
            ),
            0.043,
            m.bronze,
            7,
        )
        q.drum(0.421, 0.0, 4.726, 0.063, 0.063, 0.112, m.jade, 8)
    m.fixture(
        "shade", (0.0, 0.0, 3.296), (0.0, 0.0, -1.0), (0.61, 0.31), 1250, 4.4, MINT
    )
