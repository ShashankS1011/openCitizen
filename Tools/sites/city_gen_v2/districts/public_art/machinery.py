"""Maritime and industrial exhibits in a shared public square bay, in metres."""

from __future__ import annotations


from ...nightlane.metal import AMBER, MINT


def lathe_base(m, rim, *, r=1.56, seats=0):
    """Recessed foot, two-piece apron and a concealed inspection seam."""
    m.lathe(
        [
            (-0.021, r - 0.19),
            (0.09, r - 0.09),
            (0.15, r - 0.09),
            (0.28, r - 0.27),
            (0.334, r - 0.27),
            (0.372, r - 0.07),
        ],
        m.slate,
        48,
    )
    m.ring(0, 0, 0.116, r - 0.072, r - 0.072, 0.072, 0.034, rim, 48)
    m.ring(0, 0, 0.394, r, r, 0.14, 0.085, m.graphite, 48)
    m.ring(0, 0, 0.44, r - 0.019, r - 0.019, 0.081, 0.019, rim, 48)
    m.drum(0, 0, 0.382, r - 0.132, r - 0.132, 0.082, m.slate, 48)
    m.drum(0, 0, 0.216, r, r, 0.458, -1, 24, True)
    for j in range(24):
        p = m.moved(yaw=j * 15.0)
        if seats:
            p.box(
                r - 0.257,
                0,
                0.474,
                0.492,
                0.31,
                0.075,
                m.timber if j % 4 else rim,
                cut=0.021,
            )
        else:
            p.box(r - 0.135, 0, 0.437, 0.139, 0.055, 0.025, rim, cut=0.009)
        if j % 6 == 0:
            p.box(r - 0.088, 0, 0.123, 0.115, 0.247, 0.087, m.graphite, cut=0.022)
            p.box(r - 0.024, 0, 0.123, 0.024, 0.157, 0.027, m.honey)


def dial(m, radius, hand, *, illuminated=False):
    """Build in a face plane. The hands and the moon boss sit proud of the dial."""
    m.drum(0, 0, -0.036, radius, radius, 0.1, m.slate, 48)
    m.ring(0, 0, 0.028, radius + 0.036, radius + 0.036, 0.083, 0.122, m.bronze, 48)
    m.ring(
        0,
        0,
        0.082,
        radius - 0.047,
        radius - 0.047,
        0.026,
        0.028,
        m.jade if illuminated else m.brass,
        48,
    )
    m.ring(0, 0, 0.018, radius * 0.64, radius * 0.64, 0.012, 0.014, m.brass, 48)
    for i in range(48):
        p = m.moved(yaw=i * 7.5)
        span = 0.177 if i % 4 == 0 else 0.068
        p.box(
            radius - 0.115 - 0.5 * span,
            0,
            0.042,
            span,
            0.037 if i % 4 == 0 else 0.018,
            0.052,
            m.brass if i % 4 or not illuminated else m.warm,
        )
        if i % 8 == 0:
            p.drum(radius - 0.359, 0, 0.041, 0.041, 0.041, 0.046, m.bronze, 10)
    for j, (a, r, slot) in enumerate(
        ((hand, 0.81, m.brass), (hand - 109.0, 0.55, m.honey))
    ):
        p = m.moved(z=0.109 + j * 0.046, yaw=a)
        length = r * radius
        p.box(0.407 * length, 0, 0, 1.128 * length, 0.059, 0.034, slot, cut=0.015)
        p.drum(-0.155 * length, 0, 0, 0.089, 0.089, 0.036, m.bronze, 14)
    m.drum(0, 0, 0.106, 0.133, 0.133, 0.188, m.brass, 24)
    m.drum(0, 0, 0.207, 0.077, 0.077, 0.032, m.jade, 20)


def tideclock(m):
    """An escapement over a float gauge, with a clock facing each promenade."""
    lathe_base(m, m.brass, r=1.498, seats=True)
    m.lathe(
        [(0.39, 0.89), (0.52, 0.87), (0.681, 0.536), (0.842, 0.522), (0.97, 0.367)],
        m.bronze,
        32,
    )
    m.drum(0, 0, 0.65, 0.77, 0.77, 0.544, -1, 16, True)
    for i in (-1, 1):
        s = m.moved(i * 0.504)
        s.drum(0, 0, 1.721, 0.105, 0.105, 2.535, m.graphite, 14)
        for h in (0.81, 1.0, 1.147, 2.308, 2.457):
            s.drum(0, 0, h, 0.144, 0.144, 0.057, m.brass, 16)
        # Cast yokes surround the rim and meet in the weather finial.
        points = [
            (i * x, 0.0, z)
            for x, z in (
                (0.52, 1.14),
                (0.645, 1.858),
                (1.126, 2.81),
                (1.253, 3.384),
                (1.189, 3.822),
                (0.915, 4.414),
                (0.304, 4.825),
                (0.078, 4.876),
            )
        ]
        m.cable(points, 0.143, m.bronze, 10)
        for j in (2, 4, 6):
            m.moved(*points[j]).pitched(90.0).drum(
                0, 0, 0, 0.124, 0.124, 0.262, m.brass, 12
            )
        # A rigid crossbar carries the movement, rather than hanging from the trim.
        m.beam((i * 0.502, 0, 0.49), (i * 0.502, 0, 2.719), 0.221, -1, solid=True)
    m.box(0, 0, 1.625, 0.432, 0.363, 1.646, m.slate, cut=0.082)
    m.solid(0, 0, 1.615, 0.477, 0.397, 1.657, cut=0.06)
    for side in (0, 180):
        face = m.moved(yaw=side)
        for j in range(15):
            face.box(
                -0.088,
                -0.19,
                1.027 + 0.079 * j,
                0.151 if j % 5 == 0 else 0.082,
                0.029,
                0.018,
                m.brass,
            )
        face.box(0.089, -0.199, 1.428, 0.063, 0.028, 0.843, m.jade)
        face.box(0.089, -0.22, 1.846, 0.151, 0.068, 0.053, m.brass, cut=0.017)
        dial(face.moved(0, -0.138, 3.55).pitched(90.0), 1.071, 28.0, illuminated=True)
    case = m.moved(0, 0, 3.55).pitched(90.0)
    case.drum(0, 0, 0, 1.105, 1.105, 0.213, m.graphite, 48)
    case.drum(0, 0, 0, 1.136, 1.136, 0.492, -1, 24, True)
    m.box(0, 0, 2.493, 1.212, 0.429, 0.195, m.bronze, cut=0.062)
    m.drum(0, 0, 4.796, 0.174, 0.174, 0.4, m.brass, 16)
    m.lathe(
        [(4.954, 0.19), (5.081, 0.287), (5.242, 0.143), (5.768, 0.022)], m.graphite, 20
    )
    m.ring(0, 0, 5.087, 0.294, 0.294, 0.036, 0.046, m.honey, 20)
    m.fixture(
        "shade", (0.0, -0.375, 2.406), (0.0, 0.0, -1.0), (0.45, 0.16), 1090, 3.9, MINT
    )


def _wheel(m, radius, teeth, mat):
    """Open-backed flywheel with staggered webs and a balance weight."""
    m.ring(0, 0, 0, radius, radius, 0.18 * radius, 0.184, mat, 64)
    for side in (-1, 1):
        m.ring(
            0,
            0,
            side * 0.092,
            radius * 0.968,
            radius * 0.968,
            0.035,
            0.033,
            m.steel,
            64,
        )
    for j in range(teeth):
        t = m.moved(yaw=360 * j / teeth)
        t.box(radius + 0.018, 0, 0, 0.108, 0.084, 0.117, m.steel, cut=0.013)
        if j % (teeth // 8) == 0:
            t.beam((0.06, -0.04, 0), (0.862 * radius, 0.033, 0), 0.095, mat, 0.135)
            for s in (-1, 1):
                t.drum(radius * 0.875, 0, 0.097 * s, 0.029, 0.029, 0.051, m.brass, 8)
    m.drum(0, 0, 0, 0.24, 0.24, 0.37, m.graphite, 24)
    for side in (-1, 1):
        m.drum(0, 0, 0.176 * side, 0.223, 0.223, 0.07, m.steel, 24)
        m.drum(0, 0, 0.215 * side, 0.123, 0.123, 0.063, m.brass, 12)
    for i in range(-2, 3):
        m.moved(yaw=i * 7.6).box(
            0.746 * radius,
            0,
            0,
            0.17 * radius,
            0.088 * radius,
            0.159,
            m.graphite,
            cut=0.023,
        )


def flywheel(m):
    """A retired induction winch, cut open to reveal the transmission."""
    m.taper(
        0,
        0,
        0,
        3.42,
        2.16,
        0.25,
        [(-0.018, 0.032), (0.132, 0), (0.272, 0.043), (0.484, 0.148)],
        m.graphite,
    )
    m.box(0, 0, 0.476, 3.23, 1.917, 0.104, m.steel, cut=0.156)
    m.solid(0, 0, 0.259, 3.397, 2.124, 0.546, cut=0.216)
    for i in (-1, 1):
        q = m.moved(-0.313, 0.517 * i)
        q.box(0, 0, 0.678, 1.93, 0.38, 0.317, m.slate, cut=0.075)
        for side in (-1, 1):
            q.beam((side * 0.774, 0, 0.756), (0, 0, 2.496), 0.248, m.bronze, 0.223)
            q.beam(
                (side * 0.841, 0, 0.545), (side * 0.051, 0, 2.462), 0.25, -1, 0.25, True
            )
            q.drum(side * 0.872, 0, 0.881, 0.072, 0.072, 0.1, m.steel, 6)
        q.moved(0, 0, 2.483).pitched(90.0).drum(
            0, 0, 0, 0.338, 0.338, 0.382, m.graphite, 20
        )
        q.moved(0, 0, 2.483).pitched(90.0).ring(
            0, 0, 0, 0.341, 0.341, 0.039, 0.072, m.honey, 24
        )
        q.box(0.0, 0, 2.449, 0.671, 0.386, 0.475, m.slate, cut=0.073)
    shaft = m.moved(-0.313, 0, 2.483).pitched(90.0)
    shaft.drum(0, 0, -0.057, 0.122, 0.122, 1.964, m.steel, 20)
    _wheel(shaft.moved(0, 0, yaw=14), 1.327, 48, m.orange)
    # The driving pinion sits on the same shaft as the exposed orange gear.
    _wheel(shaft.moved(0, 0, 0.826, yaw=-30), 0.733, 32, m.bronze)
    shaft.drum(0, 0, 0, 1.377, 1.377, 0.237, -1, 24, True)
    shaft.drum(0, 0, 0.831, 0.789, 0.789, 0.265, -1, 16, True)
    shaft.drum(0, 0, 0, 0.294, 0.294, 2.09, -1, 12, True)
    for j in range(5):
        m.box(1.18, 0.539, 1.242 + 0.133 * j, 0.575, 0.719, 0.071, m.steel, cut=0.048)
    m.box(1.18, 0.529, 1.182, 0.498, 0.58, 1.31, m.slate, cut=0.079)
    m.solid(1.18, 0.532, 1.171, 0.583, 0.716, 1.326, cut=0.062)
    for x in (1.047, 1.31):
        m.cable(
            [
                (x, 0.42, 1.781),
                (x, 0.42, 2.222),
                (x, 0.489, 2.315),
                (x, 0.63, 2.354),
                (x, 0.875, 2.354),
                (0.38, 0.875, 2.354),
                (-0.312, 0.875, 2.465),
            ],
            0.085,
            m.bronze,
            8,
        )
    for x in (-1.25, -0.86, -0.47, -0.08, 0.31, 0.7, 1.09):
        m.box(x, -0.981, 0.271, 0.214, 0.037, 0.036, m.honey)
    m.fixture(
        "task", (0.0, -0.941, 2.083), (0.0, 0.0, -1.0), (0.49, 0.137), 934, 3.4, AMBER
    )
