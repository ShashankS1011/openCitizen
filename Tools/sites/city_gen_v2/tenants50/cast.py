"""Aureate. Lost-foam casting cell with an overhead die trolley and pouring cradle."""

from math import sin, cos, pi
from ..nightlane.metal import cubic, louvres
from .shop import lower, needle, arc, line


def wheel(q, r, thick, slot, accent, teeth=12):
    q.ring(0.0, 0.0, 0.0, r * 0.884, r * 0.884, r * 0.169, thick, slot, 2 * teeth)
    q.ring(0.0, 0.0, 0.0, r * 0.272, r * 0.272, r * 0.122, thick * 1.361, slot, 14)
    q.ring(0.0, 0.0, 0.49 * thick, r * 0.813, r * 0.813, r * 0.064, thick * 0.13, accent, 2 * teeth)
    for i in range(teeth):
        p = q.moved(yaw=360.0 * i / teeth)
        p.box(
            0.0, 0.912 * r, 0.0, 2.993 * r / teeth, 0.176 * r, 0.977 * thick, slot, cut=min(0.016, 0.043 * r)
        )
        if i % 2 == 0:
            p.box(0.0, 0.471 * r, 0.0, 0.123 * r, 0.597 * r, 0.589 * thick, slot)
            p.drum(0.0, 0.537 * r, 0.313 * thick, 0.038 * r, 0.038 * r, 0.097 * thick, accent, 7)


def dial(q):
    wheel(q, 0.492, 0.077, q.bronze, q.honey)
    q.drum(0.0, 0.0, 0.0, 0.098, 0.098, 0.076, q.tire, 12)
    arc(q, 48.0, 132.0, 0.373, 0.036, q.honey, 0.051)
    line(q, [(-0.169, 0.07), (-0.095, -0.102), (0.102, -0.102), (0.169, 0.07)], 0.033, q.honey, 0.051)
    q.drum(0.0, 0.019, 0.046, 0.051, 0.051, 0.042, q.rose, 10)


def ladle(m):
    # Y axis along pour. Both cheeks bolt into the raised refractory deck.
    m.box(0.0, 0.0, 0.211, 2.011, 1.579, 0.351, m.tire, cut=0.128)
    m.solid(0.0, 0.0, 1.287, 1.942, 1.561, 2.473, cut=0.127)
    m.box(0.0, 0.0, 0.398, 1.981, 1.469, 0.121, m.orange, cut=0.129)
    m.box(0.0, 0.0, 0.467, 1.936, 1.447, 0.079, m.graphite, cut=0.116)
    for sign in (-1.0, 1.0):
        q = m.moved(sign * 0.767)
        q.box(0.0, 0.0, 0.934, 0.249, 0.564, 1.222, m.graphite, cut=0.062)
        q.box(0.0, -0.267, 0.921, 0.116, 0.073, 0.673, m.orange, cut=0.022)
        q.box(0.0, 0.0, 0.567, 0.371, 0.711, 0.184, m.steel, cut=0.049)
        q.section().drum(0.0, 1.56, 0.0, 0.332, 0.332, 0.543, m.steel, 18)
        q.section().drum(0.0, 1.56, 0.347 * sign, 0.301, 0.301, 0.163, m.tire, 18)
        cap = q.moved(x=0.421 * sign, yaw=90.0 * sign).elevation(z=1.56)
        cap.ring(0.0, 0.0, 0.014, 0.244, 0.244, 0.038, 0.064, m.orange, 20)
        cap.drum(0.0, 0.0, 0.036, 0.136, 0.136, 0.119, m.bronze, 11)
        for j in range(8):
            cap.moved(yaw=j * 45.0).drum(0.0, 0.194, 0.02, 0.026, 0.026, 0.059, m.steel, 6)
        q.beam((0.0, -0.131, 1.391), (0.0, -0.584, 0.53), 0.119, m.bronze, n=7)
        q.beam((0.0, 0.171, 1.448), (0.0, 0.561, 0.512), 0.131, m.steel, n=7)
    vessel = m.moved(z=1.56).pitched(29.0)
    vessel.lathe(
        [
            (-0.692, 0.421),
            (-0.647, 0.464),
            (-0.219, 0.509),
            (0.413, 0.611),
            (0.499, 0.657),
            (0.552, 0.667),
            (0.559, 0.559),
            (0.46, 0.516),
            (-0.392, 0.384),
        ],
        m.graphite,
        24,
    )
    for z, r in ((-0.553, 0.489), (-0.175, 0.543), (0.228, 0.614), (0.426, 0.671)):
        vessel.ring(0.0, 0.0, z, r, r, 0.068, 0.064, m.steel, 24)
        vessel.ring(0.0, 0.0, z + 0.036, r - 0.019, r - 0.019, 0.076, 0.029, m.orange, 24)
    for i in range(12):
        p = vessel.moved(yaw=30.0 * i)
        p.beam((0.0, 0.49, -0.428), (0.0, 0.585, 0.307), 0.064, m.tire, n=7)
        p.beam((0.0, 0.524, -0.073), (0.0, 0.586, 0.279), 0.033, m.honey, n=7)
    # The basin surface remains level in world space within the pitched rim.
    m.drum(0.0, -0.113, 1.739, 0.474, 0.557, 0.12, m.honey, 26)
    m.beam((0.0, -0.634, 1.785), (0.0, -0.943, 1.758), 0.124, m.bronze, n=7)
    m.cable(
        cubic((0.0, -0.519, 1.804), (0.0, -0.794, 1.856), (0.0, -0.982, 1.762), (0.0, -0.997, 1.659), 8)
        + [(0.0, -1.002, 1.092), (0.0, -0.983, 0.647)],
        0.078,
        m.honey,
        9,
    )
    for s in (-1.0, 1.0):
        m.beam((0.091 * s, -0.59, 1.758), (0.091 * s, -0.961, 1.798), 0.089, m.graphite)
    # Carrier line and two open dies.
    m.box(0.0, -1.011, 0.352, 1.971, 0.533, 0.621, m.slate, True, cut=0.067)
    for j in range(13):
        p = m.moved((j - 6) * 0.149)
        p.beam((0.0, -1.222, 0.663), (0.0, -0.743, 0.663), 0.132, m.steel, n=8)
    for i in (-1.0, 0.0, 1.0):
        p = m.moved(i * 0.568, -0.999, 0.724)
        p.box(0.0, 0.0, 0.024, 0.497, 0.409, 0.081, m.tire, cut=0.035)
        p.rim(0.0, 0.0, 0.053, 0.489, 0.402, 0.037, 0.041, 0.126, m.graphite)
        if i == 0.0:
            p.drum(0.0, 0.0, 0.097, 0.203, 0.165, 0.068, m.honey, 13)
            p.box(0.0, 0.0, 0.116, 0.253, 0.314, 0.07, m.honey, cut=0.054)
        else:
            wheel(p.moved(z=0.119), 0.178, 0.091, m.bronze if i > 0 else m.steel, m.orange)
    # Hood and vertically fluted flue.
    hood = m.moved(z=2.594)
    hood.taper(
        0.0,
        0.0,
        0.0,
        2.012,
        1.702,
        0.562,
        [(-0.113, 0.0), (-0.027, 0.0), (0.186, 0.098), (0.537, 0.475)],
        m.graphite,
        n=3,
    )
    hood.rim(0.0, 0.0, -0.143, 2.02, 1.707, 0.079, 0.276, 0.091, m.orange, 3)
    hood.rim(0.0, 0.0, -0.158, 1.903, 1.606, 0.047, 0.209, 0.033, m.honey, 3)
    hood.box(0.0, 0.0, 0.913, 1.012, 0.689, 0.956, m.steel, cut=0.121, segments=2)
    for j in range(6):
        hood.rim(0.0, 0.0, 0.53 + 0.136 * j, 1.064, 0.734, 0.061, 0.154, 0.061, m.tire, 2)
    louvres(hood.elevation(0.0, -0.346, 0.997), 0.819, 0.728, m.orange, count=7)
    for s in (-1.0, 1.0):
        hood.beam((0.916 * s, 0.177, 0.0), (0.916 * s, 0.177, 1.363), 0.118, m.bronze, n=7)
    m.fixture(
        "serving", (0.0, -1.079, 1.711), (0.0, -1.0, -0.086), (0.326, 0.644), 1660, 3.59, (1.0, 0.244, 0.062)
    )


def winch(m):
    # Double race runs all the way to the billet wall.
    for s in (-1.0, 1.0):
        q = m.moved(0.193 * s, z=3.582)
        q.box(0.0, 0.327, 0.0, 0.131, 2.697, 0.268, m.orange, cut=0.021)
        q.box(0.0, 0.327, -0.121, 0.22, 2.716, 0.074, m.tire, cut=0.018)
        for y in (1.427, -0.659):
            q.box(0.0, y, 0.212, 0.073, 0.253, 0.453, m.steel)
    m.box(0.0, 0.079, 3.313, 0.682, 0.944, 0.246, m.graphite, cut=0.062)
    m.box(0.0, -0.061, 3.192, 0.719, 0.597, 0.108, m.orange, cut=0.037)
    p = m.elevation(0.0, -0.356, 3.287)
    p.box(0.0, 0.0, 0.025, 0.642, 0.171, 0.048, m.orange)
    for i in range(5):
        p.moved((i - 2) * 0.117, yaw=-26.0).box(0.0, 0.0, 0.053, 0.051, 0.131, 0.028, m.tire)
    for i in (-1.0, 1.0):
        x = 0.146 * i
        m.beam((x, -0.027, 3.284), (x, -0.028, 2.598), 0.037, m.bronze, n=7)
    m.elevation().drum(0.0, 2.608, 0.04, 0.194, 0.194, 0.258, m.slate, 14)
    wheel(m.elevation(0.0, -0.167, 2.608), 0.172, 0.064, m.bronze, m.honey)
    m.cable(
        [(0.0, -0.061, 2.507), (0.0, -0.061, 2.261)]
        + [
            (0.142 + 0.142 * cos(i * pi / 12), -0.061, 2.261 + 0.142 * sin(i * pi / 12))
            for i in range(13, 26)
        ],
        0.085,
        m.steel,
        8,
    )


def fit(r):
    m = r.m
    dial(r.crest)
    p = m.elevation(r.center, 0.154, 2.596)
    # Slide tracks behind a partially lifted concertina shutter.
    for i in range(6):
        p.box(0.0, 0.058 + i * 0.141, 0.0, r.span + 0.197, 0.117, 0.219, m.graphite, cut=0.034)
        p.box(0.0, 0.109 + i * 0.141, 0.109, r.span + 0.138, 0.031, 0.017, m.steel)
    p.box(0.0, -0.021, 0.087, r.span + 0.151, 0.106, 0.336, m.orange, cut=0.021)
    for s in (-1.0, 1.0):
        b = p.moved(side=s)
        b.box(1.651, -0.908, 0.0, 0.228, 1.836, 0.324, m.graphite, cut=0.043)
        b.beam((1.633, -0.677, 0.064), (0.967, 0.0, 0.064), 0.164, m.orange, depth=0.146)
        b.beam((1.633, -0.53, 0.069), (1.083, 0.0, 0.069), 0.061, m.steel, n=7)
        b.box(1.637, -1.191, 0.146, 0.089, 0.704, 0.081, m.orange, cut=0.017)
        for i in range(3):
            b.box(1.639, -1.085 + i * 0.321, 0.178, 0.112, 0.039, 0.051, m.steel)
    for i in range(9):
        p.moved(x=(i - 4) * 0.269, y=-0.015, z=0.253, yaw=-28.0).box(
            0.0, 0.0, 0.0, 0.121, 0.117, 0.018, m.graphite
        )
    p.box(0.0, 0.958, 0.206, r.span - 0.123, 0.179, 0.178, m.tire, cut=0.061)
    for i in range(10):
        p.box(0.328 * (i - 4.5), 0.958, 0.303, 0.271, 0.073, 0.024, m.honey if i % 3 else m.rose, cut=0.02)
    # The shutter roller is partly exposed behind the shallow drip tray.
    for i in (-1.0, 0.0, 1.0):
        louvres(p.moved(i * 1.303, 0.699, 0.137), 0.871, 0.313, m.slate, count=5, vertical=True)
        p.box(i * 1.303, 0.699, 0.071, 0.834, 0.267, 0.199, m.tire, cut=0.04)
    ladle(m.moved(1.468, 2.691))
    winch(m.moved(-0.259, 1.834))
    # Matched raw, quenched and finished parts on the public counter.
    table = lower(m, r.center, 0.363, r.span + 0.076, 0.716, 0.837, m.slate, m.graphite, m.orange)
    for i in range(5):
        p = table.moved((i - 2) * 0.631, -0.043, yaw=11.0 * sin(1.27 * i))
        skin = m.bronze if i % 2 else m.steel
        p.box(0.0, 0.0, 0.039, 0.552, 0.411, 0.091, m.tire, cut=0.072)
        p.box(0.0, 0.0, 0.088, 0.37, 0.21, 0.077, m.orange, cut=0.046)
        p.box(0.0, 0.04, 0.253, 0.129, 0.106, 0.374, m.tire, cut=0.026)
        p.elevation().drum(0.0, 0.371, 0.031, 0.064, 0.064, 0.213, m.steel, 12)
        wheel(p.elevation(0.0, -0.063, 0.371), 0.236 + 0.038 * sin(i), 0.092, skin, m.orange, 10 + i * 2)
    # Tooling wall visible from the street. Uprights and shafts sit in clamps.
    p = m.elevation(-1.553, 3.874, 2.765)
    p.plate(2.119, 1.367, 0.062, m.tire, 0.136)
    p.banding(2.081, 1.306, 0.039, 0.086, m.orange, 0.141)
    for j in range(8):
        p.box(0.0, -0.472 + j * 0.139, 0.066, 1.914, 0.039, 0.046, m.steel)
    for j in range(4):
        a = p.moved((j - 1.5) * 0.483, 0.218 * sin(j * 3.881), 0.153)
        a.drum(0.0, 0.0, -0.039, 0.052, 0.052, 0.193, m.steel, 9)
        wheel(a, 0.233, 0.091, m.slate if j % 2 else m.bronze, m.orange, 10)
    side = m.moved(-2.817, 1.653, 1.651, yaw=90.0).elevation()
    side.plate(2.567, 2.953, 0.119, m.graphite, 0.146)
    side.banding(2.477, 2.826, 0.052, 0.136, m.orange, 0.111)
    for j in range(3):
        p = side.moved((j - 1) * 0.756, 0.862, 0.116)
        louvres(p, 0.682, 0.784, m.steel, depth=0.126, count=9, vertical=True)
        p.box(0.0, -0.994, 0.032, 0.693, 1.018, 0.094, m.slate, cut=0.041)
        needle(p.moved(y=-0.861, z=0.067), 0.192, 39.0 - j * 51.0, m.graphite, m.red, m.bronze)
        for i in range(4):
            p.box(-0.185 + i * 0.125, -1.247, 0.074, 0.046, 0.102, 0.047, m.honey if i <= j else m.tire)
        for i in range(3):
            a = p.moved(-0.126 + i * 0.126, -1.519, 0.061)
            a.beam((0.0, 0.0, 0.0), (0.0, -0.62, 0.0), 0.091, m.bronze, n=8)
            a.box(0.0, -0.491, 0.0, 0.109, 0.089, 0.137, m.orange, cut=0.021)
    # Ventilation trunk and quick-change dies against the blind return.
    p = m.moved(2.822, 1.839, 1.862, yaw=-90.0).elevation()
    p.plate(2.822, 3.238, 0.056, m.graphite, 0.126)
    for j in range(7):
        a = p.moved((j - 3) * 0.373, z=0.05)
        a.beam((0.0, -1.32, 0.092), (0.0, 1.364, 0.092), 0.184, m.slate if j % 3 else m.bronze, n=8)
        for dy in (-1.314, -0.337, 0.597, 1.362):
            a.box(0.0, dy, 0.083, 0.241, 0.144, 0.231, m.tire, cut=0.029)
            a.box(0.0, dy, 0.198, 0.144, 0.076, 0.025, m.orange, cut=0.016)
    # Feed pillar and relay controls. Keep this entirely clear of the clerk.
    q = m.moved(-0.109, 3.742)
    q.box(0.0, 0.0, 1.901, 0.661, 0.336, 3.745, m.graphite, True, cut=0.041)
    q.box(0.0, -0.151, 1.741, 0.513, 0.184, 2.369, m.slate, cut=0.031)
    for j in range(3):
        p = q.elevation(0.0, -0.239, 1.025 + j * 0.621)
        p.plate(0.461, 0.501, 0.048, m.tire, 0.052)
        needle(p.moved(y=0.071, z=0.039), 0.141, 59.0 - j * 39.0, m.orange, m.red, m.graphite)
        for i in range(4):
            p.box(
                -0.141 + i * 0.094,
                -0.142,
                0.053,
                0.049,
                0.079,
                0.039,
                m.honey if i <= j else m.bronze,
                cut=0.013,
            )
    for j in range(3):
        m.cable(
            cubic(
                (-0.28 + 0.141 * j, 3.682, 2.921),
                (-0.28 + 0.139 * j, 3.377, 3.562),
                (0.644, 3.374, 3.633),
                (0.717, 3.373, 3.131 + 0.111 * j),
                11,
            ),
            0.079,
            m.bronze if j == 2 else m.tire,
            7,
        )
    # Floor controls and apprentice inspection disc.
    q = r.bar.moved(-0.037)
    q.drum(0.0, 0.0, 0.044, 0.132, 0.132, 0.103, m.tire, 13)
    wheel(q.moved(z=0.114), 0.126, 0.057, m.steel, m.orange)
    r.task(-1.75, 2.149, 3.091, 1.477, shade=m.tire, lumens=3017)
