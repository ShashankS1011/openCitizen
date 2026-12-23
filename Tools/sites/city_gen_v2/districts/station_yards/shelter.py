"""Shelters with open streetside views. All roofs carry collision."""

from math import pi, sin

from ...nightlane.metal import BULB, COOL, cubic
from ...waterfront_mesh import rect
from .datum import LOGGIA, QUAY


def rib(p, points, w, coat, solid=False):
    p.loft([rect(x, y, z, w, w * 1.24, w * 0.203) for x, y, z in points], coat, solid)


def shell(m, *, civic):
    """Cross-laminated petals drain into a rear spar above the seat backs."""
    span = 2.13 if civic else 1.923
    length = 2.627 if civic else 2.178
    top = 3.289 if civic else 2.936
    skin = m.hull if civic else m.cobalt
    under = m.bronze if civic else m.steel
    glow = m.warm if civic else m.cyan

    def pos(u, t, h=0.0):
        x = span * u * (0.881 + 0.113 * sin(pi * t))
        y = 0.733 - 0.155 * u**4 - length * t + 0.269 * u * u * t
        z = top - 0.263 * (1.0 - t) ** 2 + 0.304 * u * u + 0.11 * sin(pi * t)
        return (x, y, z + h)

    # A lower shell ties the leaves. Real openings between each raised rib.
    for i in range(-4, 4):
        a, b = i * 0.25, (i + 1) * 0.25
        for j in range(6):
            c, d = j / 6.0, (j + 1) / 6.0

            def ring(h):
                return [pos(a, d, h), pos(b, d, h), pos(b, c, h), pos(a, c, h)]

            m.loft([ring(-0.107), ring(0.0)], skin, True)
        for u in (a, b) if i == 3 else (a,):
            line = [pos(u, j / 10.0, -0.098) for j in range(11)]
            m.cable(line, 0.075, under, 8)
            if i in (-3, 2):
                m.cable([pos(u, j / 10.0, -0.141) for j in range(2, 9)], 0.025, glow, 6)
    for t, w, coat, h in (
        (0.0, 0.143, under, -0.077),
        (1.0, 0.1, m.hull, -0.052),
        (1.0, 0.034, glow, -0.108),
        (0.27, 0.083, under, -0.13),
    ):
        m.cable([pos(i / 12.0, t, h) for i in range(-12, 13)], w, coat, 10)
    for sign in (-1, 1):
        x = sign * (span - 0.305)
        foot = (x, 0.478, -0.008)
        hip = (x, 0.517, 1.72)
        m.taper(
            x,
            0.481,
            0.0,
            0.367,
            0.347,
            0.12,
            [(-0.011, 0.01), (0.047, 0.0), (0.131, 0.026), (0.21, 0.078)],
            under,
            True,
        )
        rib(m, [foot, hip], 0.164, under, True)
        for k in (0.91, 0.56):
            finish = pos(sign * k, 0.267, -0.084)
            path = cubic(hip, (x, 0.512, 2.26), (finish[0], 0.364, finish[2] - 0.295), finish, 9)
            rib(m, path, 0.104, m.hull, True)
        for h, slot in ((0.305, m.brass), (1.419, m.brass), (1.557, glow), (1.643, under)):
            m.drum(x, 0.493, h, 0.117, 0.128, 0.078, slot, 12)
    for x in (-0.375, 0.375):
        m.box(x, 0.076, top - 0.189, 0.068, 0.089, 0.209, under)
    m.box(0.0, 0.076, top - 0.297, 1.167, 0.139, 0.113, m.graphite, cut=0.06)
    m.box(0.0, 0.076, top - 0.353, 1.034, 0.082, 0.017, m.white if civic else m.warm)
    m.fixture("bench", (0.0, 0.076, top - 0.383), (0.0, 0.0, -1.0), (0.998, 0.12), 510, 3.7, BULB)


def cloister(m):
    """An open colonnade on one side of the existing planted parapet."""
    p = m.moved(58.23, 387.745, 9.704)
    span = 4.593
    for i in range(6):
        q = p.moved(x=i * span)
        q.taper(
            0.0,
            0.0,
            0.0,
            0.348,
            0.291,
            0.083,
            [(-0.006, 0.0), (0.097, 0.006), (0.261, 0.056)],
            m.bronze,
            True,
        )
        heel = (0.0, 0.0, 1.459)
        rib(q, [(0.0, 0.0, 0.187), heel], 0.143, m.graphite, True)
        for h, coat in ((0.289, m.brass), (1.316, m.warm), (1.391, m.brass)):
            q.drum(0.0, 0.0, h, 0.123, 0.107, 0.051, coat, 12)
        for sign in (-1, 1):
            branch = cubic(
                heel, (0.0, -0.017, 2.235), (0.235 * sign, -0.908, 2.767), (0.447 * sign, -1.647, 2.849), 9
            )
            rib(q, branch, 0.117, m.hull, True)
            q.cable([(x, y - 0.036, z - 0.052) for x, y, z in branch[2:]], 0.04, m.brass, 8)
        # Ties join the rising fins at their exact spring points.
        for y, z, w in ((-0.116, 2.066, 0.22), (-1.019, 2.684, 0.61)):
            q.beam((-0.5 * w, y, z), (0.5 * w, y, z), 0.111, m.bronze)
        # Inward lenses. The glare source sits inside its dark surround.
        q.beam((-0.442, -1.602, 2.805), (0.442, -1.602, 2.805), 0.128, m.bronze)
        q.box(0.0, -1.602, 2.743, 0.719, 0.091, 0.035, m.warm, cut=0.031)
        if i == 5:
            continue
        # Three rising fins leave the sky open above the planted edge.
        for j, (y, z) in enumerate(((-0.116, 2.066), (-1.019, 2.684), (-1.586, 2.856))):

            def rail(k):
                t = k / 16.0
                return (span * t, y - 0.135 * sin(pi * t), z + (0.47 - j * 0.063) * sin(pi * t))

            line = [rail(k) for k in range(17)]
            q.cable(line, 0.089, m.bronze if j != 1 else m.hull, 8)
            q.cable([(x, v, h - 0.036) for x, v, h in line[1:-1]], 0.029, m.brass, 6)
            for a, b in zip(line[::2], line[2::2]):
                q.beam(a, b, 0.1, -1, solid=True)
    for j in range(12):
        x = 56.55 + j * 2.87
        for y, w, k in ((386.121, 0.043, m.bronze), (387.661, 0.047, m.bronze), (387.565, 0.014, m.brass)):
            m.box(x + 1.397, y, 9.706, 2.786, w, 0.003, k)
        m.box(x, 386.91, 9.706, 0.031, 1.451, 0.003, m.bronze)
        m.drum(x, 386.91, 9.709, 0.094, 0.094, 0.005, m.brass, 12)
        m.drum(x, 386.91, 9.712, 0.046, 0.046, 0.004, m.slate, 12)
    # A bronze compass rose centres the waiting space.
    for r in (0.726, 0.776, 1.164):
        m.ring(85.52, 384.486, 9.707, r, r, 0.024, 0.005, m.brass, 56)
    for i in range(16):
        p = m.moved(85.52, 384.486, 9.707, yaw=i * 22.5)
        p.box(0.944, 0.0, 0.0, 0.217, 0.026 if i % 4 else 0.067, 0.006, m.slate)


def rack(m):
    """Parcel porch, built from two tired loader frames and pressure tanks."""
    for side in (-1.0, 1.0):
        x = 1.394 * side
        p = m.moved(x, 0.272, 0.0)
        p.taper(
            0.0,
            0.0,
            0.0,
            0.327,
            0.316,
            0.062,
            [(-0.009, 0.023), (0.063, 0.0), (0.192, 0.026)],
            m.slate,
            True,
        )
        p.box(0.0, 0.0, 1.29, 0.181, 0.214, 2.356, m.graphite, True, cut=0.035)
        for z in (0.37, 1.793, 2.26):
            p.box(0.0, 0.0, z, 0.204, 0.245, 0.105, m.orange, cut=0.037)
        p.beam((0.0, -0.014, 1.867), (0.0, -1.164, 2.606), 0.126, m.slate, solid=True)
        p.beam((0.0, 0.0, 2.404), (0.0, -2.215, 2.752), 0.183, m.orange, depth=0.194, solid=True)
        p.cable(
            cubic((0.0, -0.115, 2.208), (0.0, -0.49, 2.403), (0.0, -1.496, 2.212), (0.0, -2.026, 2.639)),
            0.051,
            m.tire,
        )
        for i in range(3):
            p.box(0.0, -1.71 - 0.126 * i, 2.77 + i * 0.016, 0.207, 0.055, 0.06, m.graphite)
    q = m.moved(y=0.307, z=2.483).pitched(-8.95)
    q.box(0.0, -1.102, 0.058, 3.175, 2.34, 0.11, m.slate, True, cut=0.112)
    for i in range(7):
        q.box(0.0, -0.15 - i * 0.321, 0.124, 2.797, 0.283, 0.041, m.weathered, cut=0.053)
        q.box(0.0, -0.15 - i * 0.321, 0.146, 2.639, 0.016, 0.016, m.steel)
    for x in (-0.642, 0.642):
        q.box(x, -1.183, -0.032, 0.198, 1.749, 0.083, m.graphite, cut=0.066)
        q.box(x, -1.183, -0.078, 0.091, 1.493, 0.017, m.white, cut=0.035)
    q.fixture("rack", (0.0, -1.231, -0.104), (0.0, 0.0, -1.0), (1.317, 0.43), 690, 3.72, COOL)
    p = m.moved(2.039, 0.022)
    for side in (-1.0, 1.0):
        u = p.moved(x=0.215 * side)
        u.lathe(
            [(0.0, 0.143), (0.094, 0.193), (1.155, 0.193), (1.232, 0.174), (1.288, 0.076)],
            m.cobalt if side < 0 else m.orange,
            14,
        )
        u.drum(0.0, 0.0, 0.683, 0.192, 0.192, 1.378, -1, 10, True)
        for h in (0.138, 0.386, 0.999, 1.313):
            u.drum(
                0.0, 0.0, h, 0.20 if h < 1.2 else 0.085, 0.20 if h < 1.2 else 0.085, 0.049, m.graphite, 12
            )
        u.drum(0.0, 0.0, 1.373, 0.049, 0.049, 0.142, m.brass, 10)
        u.cable(
            cubic(
                (0.0, 0.0, 1.419),
                (0.0, 0.0, 1.707),
                (-0.65 - 0.215 * side, 0.251, 1.707),
                (-0.65 - 0.215 * side, 0.251, 1.329),
            ),
            0.031,
            m.tire,
        )
    for h in (0.395, 1.009):
        for sign in (-1.0, 1.0):
            p.box(0.394 * sign, 0.03, h, 0.062, 0.534, 0.062, m.steel)
        p.box(-0.306, 0.254, h, 1.469, 0.068, 0.076, m.graphite)
        p.box(0.0, -0.212, h, 0.846, 0.041, 0.082, m.steel, cut=0.018)


def shelter(m, site):
    if site is LOGGIA:
        cloister(m)
        shell(m.moved(85.52, 381.78, 9.704, yaw=180.0), civic=True)
    elif site is QUAY:
        shell(m.moved(-17.084, 1.542, -0.01), civic=False)
    else:
        rack(m.moved(15.949, -4.43, -0.01, yaw=-90.0))
