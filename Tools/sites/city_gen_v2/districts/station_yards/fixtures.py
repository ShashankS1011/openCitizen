"""Seating, orbital tables and a roller pick-up hatch, facing local -Y."""

from math import cos, sin, tau

from ...nightlane.metal import cubic, louvres
from ...waterfront_mesh import rect

PITCH = 0.979
CUSHION = 0.462


def chairs(m, marine):
    # Twin suspension bars through three separate cast shells. The wood
    # strip and button serve as an armrest with a recessed reading light.
    coat = m.cobalt if marine else m.fabric
    rail = m.steel if marine else m.bronze
    m.box(0.0, 0.07, 0.279, 3.12, 0.257, 0.099, m.graphite, True, cut=0.061)
    for x in (-0.911, 0.911):
        p = m.moved(x, 0.0)
        p.taper(
            0.0, 0.0, 0.0, 0.291, 0.627, 0.079, [(-0.006, 0.017), (0.035, 0.0), (0.061, 0.023)], rail, True
        )
        for sign in (-1.0, 1.0):
            p.beam(
                (0.0, sign * 0.211, 0.049), (0.0, 0.011, 0.27), 0.104, m.graphite, depth=0.134, solid=True
            )
        p.drum(0.0, 0.22, 0.055, 0.038, 0.038, 0.028, m.brass, 8)
    for j in (-1, 0, 1):
        p = m.moved(PITCH * j, 0.0)
        p.taper(
            0.0, 0.0, 0.0, 0.889, 0.692, 0.161, [(0.302, 0.077), (0.335, 0.0), (0.382, 0.016)], m.slate, n=3
        )
        p.taper(
            0.0,
            -0.012,
            0.0,
            0.817,
            0.564,
            0.118,
            [(0.362, 0.015), (0.41, 0.0), (0.447, 0.008), (CUSHION, 0.034)],
            coat,
            n=4,
        )
        p.solid(0.0, 0.0, (0.3 + CUSHION) * 0.5, 0.846, 0.624, CUSHION - 0.3, cut=0.094)
        # Lean the backs away from the passenger and curl the wings forward.
        sections = []
        for i in range(-5, 6):
            t = i / 5.0
            y = 0.201 - 0.084 * t**4
            top = 1.149 - 0.139 * t**6
            sections.append(
                [
                    (0.427 * t, v, h)
                    for v, h in (
                        (y, 0.424),
                        (y + 0.098, 0.316),
                        (y + 0.256, top - 0.084),
                        (y + 0.186, top),
                        (y + 0.113, top - 0.017),
                        (y + 0.041, 0.664),
                    )
                ]
            )
        p.loft(sections, m.hull if marine else m.wood)
        p.moved(y=0.215, z=0.423).pitched(-11.0).box(
            0.0, 0.0, 0.296, 0.733, 0.112, 0.59, coat, True, cut=0.042
        )
        p.box(0.0, 0.254, 1.034, 0.591, 0.116, 0.113, rail, cut=0.043)
        p.box(0.0, 0.191, 1.034, 0.252, 0.018, 0.015, p.warm)
    for i in range(-3, 4, 2):
        p = m.moved(0.5 * PITCH * i, 0.0)
        path = cubic((0.0, 0.141, 0.287), (0.0, 0.246, 0.547), (0.0, 0.201, 0.622), (0.0, 0.095, 0.675), 7)
        p.loft([rect(x, y, z, 0.099, 0.144, 0.033) for x, y, z in path], rail)
        p.taper(
            0.0,
            -0.054,
            0.646,
            0.126,
            0.511,
            0.056,
            [(0.0, 0.014), (0.022, 0.0), (0.058, 0.009)],
            m.timber,
            True,
            n=3,
        )
        p.drum(0.0, -0.211, 0.705, 0.032, 0.032, 0.009, rail, 12)
        p.drum(0.0, -0.211, 0.711, 0.021, 0.021, 0.004, m.cyan, 12)


def dial(m, marine):
    """Tilted tide scope at the quay, armillary table in the civic garden."""
    p = m.moved()
    p.lathe(
        [
            (-0.01, 0.337),
            (0.045, 0.427),
            (0.112, 0.427),
            (0.193, 0.264),
            (0.67, 0.141),
            (0.73, 0.185),
            (0.879, 0.48),
            (0.936, 0.509),
            (0.983, 0.467),
        ],
        m.slate,
        20,
    )
    p.drum(0.0, 0.0, 0.103, 0.381, 0.381, 0.23, -1, 10, True)
    p.drum(0.0, 0.0, 0.493, 0.227, 0.227, 0.591, -1, 10, True)
    p.drum(0.0, 0.0, 0.863, 0.493, 0.493, 0.234, -1, 16, True)
    p.drum(0.0, 0.0, 0.914, 0.521, 0.521, 0.069, m.bronze, 32)
    p.drum(0.0, 0.0, 0.951, 0.505, 0.505, 0.013, m.warm, 32)
    p.drum(0.0, 0.0, 0.985, 0.441, 0.441, 0.023, m.graphite, 32)
    for n in range(28):
        t = n * tau / 28.0
        p.moved(x=0.41 * cos(t), y=0.41 * sin(t), yaw=n * 360.0 / 28.0).box(
            0.0, 0.0, 0.999, 0.038 + 0.033 * (n % 7 == 0), 0.017, 0.008, m.cyan if n % 7 == 0 else m.brass
        )
    if marine:
        # A twin-eyepiece brass scope mounted in an open azimuth fork.
        p.drum(0.0, 0.0, 1.021, 0.301, 0.301, 0.074, m.brass, 18, True)
        for sign in (-1.0, 1.0):
            p.beam((0.217 * sign, 0.0, 1.029), (0.188 * sign, 0.0, 1.382), 0.063, m.graphite, n=8)
            p.beam((0.188 * sign, 0.0, 1.382), (0.098 * sign, 0.0, 1.382), 0.061, m.brass, n=8)
            q = p.moved(x=sign * 0.075, z=1.382).pitched(-79.0)
            q.lathe(
                [
                    (-0.254, 0.032),
                    (-0.209, 0.045),
                    (-0.156, 0.038),
                    (-0.129, 0.054),
                    (0.147, 0.059),
                    (0.197, 0.071),
                    (0.238, 0.068),
                ],
                m.slate,
                14,
            )
            for z, r, k in (
                (-0.251, 0.043, m.graphite),
                (-0.182, 0.044, m.brass),
                (0.107, 0.068, m.brass),
                (0.239, 0.069, m.steel),
                (0.252, 0.051, m.cyan),
            ):
                q.drum(0.0, 0.0, z, r, r, 0.019, k, 14)
        p.solid(0.0, 0.0, 1.227, 0.399, 0.442, 0.435, cut=0.071)
    else:
        p.drum(0.0, 0.0, 1.201, 0.043, 0.043, 0.439, m.bronze, 12)
        q = p.moved(z=1.449)
        q.lathe(
            [
                (-0.141, 0.029),
                (-0.103, 0.102),
                (-0.052, 0.138),
                (0.052, 0.138),
                (0.103, 0.102),
                (0.141, 0.029),
            ],
            m.cobalt,
            20,
        )
        q.drum(0.0, 0.0, 0.0, 0.138, 0.138, 0.268, -1, 12, True)
        for t, yaw, r in ((0.0, 0.0, 0.298), (-62.0, 29.0, 0.399), (81.0, 31.0, 0.471)):
            v = q.moved(yaw=yaw).pitched(t)
            v.ring(0.0, 0.0, 0.0, r, r, 0.023, 0.043, m.brass, 32, True)
            v.ring(0.0, 0.0, 0.023, r, r, 0.009, 0.005, m.white, 32)
            v.drum(-r, 0.0, 0.0, 0.051, 0.051, 0.073, m.warm, 10)
        for sign in (-1.0, 1.0):
            q.beam((0.0, sign * 0.126, 0.0), (0.0, sign * 0.29, 0.0), 0.024, m.brass, n=8)


def pickup(m):
    """A bank of two mechanical luggage hatches facing the Foundry porch."""
    m.taper(
        0.0,
        0.0,
        0.0,
        2.312,
        0.791,
        0.144,
        [(0.0, 0.065), (0.081, 0.0), (0.123, 0.046), (0.494, 0.048)],
        m.graphite,
        True,
    )
    for x in (-0.506, 0.506):
        p = m.moved(x, 0.0)
        p.box(0.0, 0.277, 1.012, 0.986, 0.193, 1.17, m.slate, True, cut=0.06)
        p.box(0.0, 0.175, 0.913, 0.79, 0.067, 0.673, m.tire)
        p.box(0.0, 0.12, 1.27, 0.887, 0.136, 0.109, m.orange, cut=0.039)
        louvres(p.elevation(y=0.151, z=1.462), 0.774, 0.169, m.steel, back=m.graphite, count=5)
        for i in range(7):
            y = 0.133 - i * 0.084
            p.beam((-0.43, y, 0.55), (0.43, y, 0.55), 0.079, m.steel, n=10)
        p.box(0.0, -0.383, 0.519, 0.922, 0.064, 0.084, m.orange)
        p.solid(0.0, -0.085, 0.534, 0.884, 0.646, 0.133, cut=0.034)
        for i in range(5):
            p.box(-0.284 + i * 0.142, 0.044, 1.274, 0.084, 0.027, 0.026, m.warm if i < 3 else m.steel)
    for i in (-1, 0, 1):
        p = m.moved(1.012 * i, 0.0)
        p.box(0.0, 0.0, 1.0, 0.121, 0.772, 1.128, m.slate, True, cut=0.036)
        p.box(0.0, -0.315, 1.051, 0.176, 0.194, 0.258, m.graphite, cut=0.048)
        p.box(0.0, -0.414, 1.073, 0.121, 0.017, 0.051, m.cyan, cut=0.008)
        p.drum(0.0, -0.308, 1.181, 0.039, 0.039, 0.04, m.orange, 8)
    m.box(0.0, 0.034, 1.582, 2.307, 0.778, 0.137, m.orange, True, cut=0.121)
    m.box(0.0, 0.034, 1.654, 1.989, 0.574, 0.038, m.slate, cut=0.08)
    # One real insulated travel crate, with edge bands and a folded bail.
    q = m.moved(x=0.524, y=-0.087, z=0.586, yaw=-4.0)
    q.box(0.0, 0.0, 0.185, 0.574, 0.427, 0.367, m.cobalt, True, cut=0.063, segments=2)
    q.box(0.0, 0.0, 0.35, 0.6, 0.453, 0.068, m.hull, cut=0.062)
    for side in (-1.0, 1.0):
        q.box(0.201 * side, 0.0, 0.198, 0.046, 0.459, 0.396, m.graphite, cut=0.013)
        q.box(0.201 * side, -0.232, 0.231, 0.069, 0.016, 0.075, m.brass)
    q.box(0.0, 0.0, 0.397, 0.235, 0.084, 0.033, m.tire, cut=0.019)
