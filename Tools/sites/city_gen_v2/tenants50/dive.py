"""Blue Lung. Stacked empty hard suits facing a dry pressure-test chamber."""

from math import cos, sin, pi
from ..nightlane.metal import cubic, louvres
from .shop import arc, line, halo, needle, lower, curve, compact


def crest(q):
    halo(q, 0.461, q.steel, 32, 0.026)
    for s in (-1.0, 1.0):
        p = q.moved(side=s)
        arc(p, 18.0, 92.0, 0.304, 0.032, q.arc, 0.016, 14, 0.288)
        curve(p, (0.0, 0.053), (0.064, -0.119), (0.293, -0.052), (0.246, 0.099), 0.037, q.arc, 0.02)
        line(p, [(0.243, 0.109), (0.114, 0.117), (0.0, 0.053)], 0.027, q.steel, 0.012)
        curve(p, (0.0, -0.185), (0.116, -0.114), (0.128, -0.238), (0.251, -0.159), 0.026, q.arc, 0.011)


def helmet(p, body, trim):
    """Bulged shell, seat ring and dogged view port. The neck is empty."""
    p.ring(0.0, 0.0, 0.047, 0.164, 0.164, 0.051, 0.096, p.tire, 18)
    p.lathe(
        [
            (0.049, 0.133),
            (0.091, 0.179),
            (0.186, 0.207),
            (0.293, 0.184),
            (0.354, 0.136),
            (0.384, 0.084),
            (0.393, 0.047),
        ],
        body,
        18,
    )
    p.ring(0.0, 0.0, 0.104, 0.194, 0.194, 0.026, 0.034, trim, 19)
    p.ring(0.0, 0.0, 0.047, 0.186, 0.186, 0.036, 0.019, p.steel, 18)
    lens = p.elevation(0.0, -0.179, 0.226)
    lens.plate(0.388, 0.243, 0.036, p.graphite, 0.11, n=4)
    lens.banding(0.377, 0.23, 0.028, 0.055, trim, 0.104, 4)
    lens.plate(0.311, 0.167, 0.048, p.tire, 0.073, n=4)
    # Narrow specular facets separate the inset visor from the metal shell.
    lens.box(0.0, 0.036, 0.049, 0.215, 0.011, 0.012, p.cobalt, cut=0.003)
    lens.box(-0.091, 0.049, 0.051, 0.044, 0.012, 0.014, p.steel)
    for s in (-1.0, 1.0):
        q = p.moved(0.171 * s, 0.0, 0.22, yaw=90.0 * s).elevation()
        q.drum(0.0, 0.0, 0.018, 0.081, 0.081, 0.093, p.graphite, 12)
        q.drum(0.0, 0.0, 0.057, 0.051, 0.051, 0.041, trim, 10)
        q.drum(0.0, 0.0, 0.082, 0.032, 0.032, 0.014, p.arc, 9)
        p.beam((s * 0.126, 0.006, 0.35), (s * 0.076, -0.173, 0.342), 0.018, p.steel, n=6)


def boot(q, body):
    q.box(0.0, -0.054, 0.033, 0.166, 0.314, 0.073, q.tire, cut=0.054, segments=2)
    q.taper(
        0.0,
        -0.059,
        0.057,
        0.176,
        0.291,
        0.058,
        [(-0.02, 0.001), (0.057, 0.0), (0.079, 0.016), (0.098, 0.032)],
        body,
    )
    q.box(0.0, -0.152, 0.112, 0.166, 0.104, 0.063, q.graphite, cut=0.027)
    q.lathe(
        [(0.118, 0.072), (0.176, 0.089), (0.238, 0.084), (0.392, 0.104), (0.444, 0.081), (0.469, 0.077)],
        body,
        11,
    )
    for z in (0.188, 0.217, 0.252, 0.429):
        q.drum(0.0, 0.0, z, 0.094, 0.094, 0.021, q.tire, 12)
    cap = q.elevation(0.0, -0.087, 0.495)
    cap.plate(0.161, 0.193, 0.051, q.slate, 0.047)
    cap.box(0.0, 0.0, 0.054, 0.11, 0.047, 0.012, q.orange)


def suit(p, skin, accent, variant):
    """A pair of reinforced boots, segmented trouser cells and a separate
    jacket hanging on a rack. The arm cuffs terminate in open metal rings.
    """
    torso = p.moved(z=0.861)
    torso.loft(
        [
            [(a * cos(j * pi / 8), b * sin(j * pi / 8), z) for j in range(16)]
            for z, a, b in (
                (-0.084, 0.184, 0.115),
                (0.026, 0.229, 0.166),
                (0.124, 0.205, 0.136),
                (0.296, 0.231, 0.147),
                (0.466, 0.283, 0.193),
                (0.574, 0.256, 0.157),
                (0.629, 0.149, 0.116),
            )
        ],
        skin,
    )
    torso.ring(0.0, 0.0, 0.148, 0.226, 0.161, 0.044, 0.064, p.tire, 18)
    for j in (-1.0, 0.0, 1.0):
        torso.box(
            0.139 * j,
            -0.156 + 0.034 * abs(j),
            0.151,
            0.112,
            0.081,
            0.104,
            p.graphite if j else accent,
            cut=0.021,
        )
    # Breastplate, valve assembly and gauge bank.
    q = torso.elevation(0.0, -0.143, 0.399)
    q.plate(0.393, 0.276, 0.079, p.graphite, 0.076)
    q.banding(0.339, 0.24, 0.017, 0.095, accent, 0.071)
    q.drum(-0.081, 0.0, 0.091, 0.069, 0.069, 0.038, p.steel, 12)
    q.drum(-0.081, 0.0, 0.119, 0.045, 0.045, 0.031, p.tire, 10)
    for i in range(5):
        q.box(0.064, 0.069 - i * 0.034, 0.087, 0.083, 0.016, 0.029, p.arc if i < 2 + variant else p.slate)
    for s in (-1.0, 1.0):
        leg = p.moved(0.148 * s)
        boot(leg, skin)
        leg.drum(0.0, 0.0, 0.495, 0.081, 0.081, 0.219, p.graphite, 10)
        leg.lathe([(0.511, 0.073), (0.563, 0.106), (0.792, 0.119), (0.869, 0.097), (0.914, 0.074)], skin, 11)
        leg.drum(0.0, 0.0, 0.613, 0.117, 0.117, 0.057, p.tire, 11)
        leg.box(0.087 * s, 0.0, 0.731, 0.071, 0.211, 0.188, accent, cut=0.025)
        for j in range(3):
            leg.drum(0.0, 0.0, 0.438 + j * 0.029, 0.091, 0.091, 0.021, p.tire, 11)
        a = p.moved(side=s)
        x = 0.316 + 0.041 * (variant == 1 and s == -1)
        a.drum(0.309, 0.0, 1.349, 0.136, 0.139, 0.201, accent, 12)
        arm = a.along((0.296, 0.0, 1.369), (x + 0.067, -0.041, 1.011))
        arm.lathe(
            [(-0.059, 0.096), (0.013, 0.138), (0.057, 0.129), (0.228, 0.113), (0.278, 0.099), (0.366, 0.084)],
            skin,
            11,
        )
        arm.drum(0.0, 0.0, 0.186, 0.123, 0.123, 0.071, p.graphite, 10)
        wrist = a.along((x + 0.068, -0.04, 1.072), (x + 0.046, -0.198, 0.761))
        wrist.drum(0.0, 0.0, 0.052, 0.093, 0.093, 0.198, p.tire, 11)
        wrist.lathe([(0.093, 0.079), (0.123, 0.103), (0.296, 0.082), (0.321, 0.071)], skin, 11)
        wrist.ring(0.0, 0.0, 0.323, 0.092, 0.092, 0.028, 0.069, accent, 13)
        wrist.ring(0.0, 0.0, 0.367, 0.086, 0.086, 0.024, 0.024, p.steel, 12)
        a.beam((0.128, 0.163, 0.97), (0.128, 0.163, 1.426), 0.127, p.steel, n=11)
    helmet(p.moved(z=1.422), skin, accent)
    p.cable(
        cubic(
            (-0.082, -0.261, 1.255),
            (-0.364, -0.383, 0.911),
            (-0.438, 0.339, 1.611),
            (-0.129, 0.192, 1.386),
            18,
        ),
        0.043,
        p.graphite,
        7,
    )
    p.cable(
        cubic((0.17, 0.106, 1.653), (0.442, 0.29, 1.679), (0.21, 0.362, 1.382), (0.128, 0.217, 1.238), 13),
        0.041,
        p.tire,
        7,
    )


def tank(q, hue):
    q.lathe(
        [(-0.004, 0.114), (0.041, 0.144), (0.717, 0.146), (0.847, 0.131), (0.929, 0.082), (0.964, 0.049)],
        hue,
        14,
    )
    for z in (0.143, 0.77):
        q.drum(0.0, 0.0, z, 0.151, 0.151, 0.085, q.graphite, 13)
        q.box(0.0, -0.137, z, 0.086, 0.057, 0.098, q.steel, cut=0.016)
    q.drum(0.0, 0.0, 0.438, 0.149, 0.149, 0.121, q.enamel, 14)
    q.drum(0.0, 0.0, 0.984, 0.059, 0.059, 0.091, q.brass, 10)
    q.beam((-0.086, 0.0, 1.001), (0.081, 0.0, 1.001), 0.037, q.orange, n=6)


def dock(q):
    # Chamber seal with opposed dogs. The hatch is shut on a real rear wall.
    q.drum(0.0, 0.0, 0.215, 1.507, 1.507, 0.493, q.slate, 37)
    q.ring(0.0, 0.0, 0.417, 1.524, 1.524, 0.197, 0.262, q.steel, 36)
    q.drum(0.0, 0.0, 0.448, 1.221, 1.221, 0.211, q.tire, 36)
    q.ring(0.0, 0.0, 0.548, 1.276, 1.276, 0.079, 0.166, q.cobalt, 36)
    q.ring(0.0, 0.0, 0.632, 1.233, 1.233, 0.041, 0.022, q.arc, 36)
    q.drum(0.0, 0.0, 0.553, 1.063, 1.063, 0.134, q.hull, 36)
    q.ring(0.0, 0.0, 0.612, 0.862, 0.862, 0.118, 0.113, q.slate, 30)
    for j in range(16):
        p = q.moved(yaw=j * 22.5)
        p.box(0.0, 1.404, 0.532, 0.213, 0.293, 0.188, q.tire, cut=0.046)
        p.box(0.0, 1.421, 0.634, 0.086, 0.263, 0.081, q.cobalt, cut=0.031)
        p.drum(0.0, 1.43, 0.681, 0.024, 0.024, 0.019, q.arc if j % 3 else q.orange, 8)
        p.box(0.0, 0.699, 0.628, 0.036, 0.312, 0.026, q.steel, cut=0.011)
        if j % 2 == 0:
            p.box(0.0, 0.915, 0.667, 0.147, 0.373, 0.103, q.slate, cut=0.031)
            p.drum(0.0, 0.94, 0.724, 0.046, 0.046, 0.038, q.tire, 8)
            p.box(0.0, 1.046, 0.727, 0.081, 0.044, 0.022, q.orange)
    q.drum(0.0, 0.0, 0.644, 0.497, 0.497, 0.195, q.tire, 24)
    q.ring(0.0, 0.0, 0.741, 0.481, 0.481, 0.108, 0.106, q.steel, 24)
    q.drum(0.0, 0.0, 0.708, 0.351, 0.351, 0.091, q.cobalt, 24)
    q.ring(0.0, 0.0, 0.768, 0.316, 0.316, 0.016, 0.038, q.arc, 24)
    for j in range(5):
        p = q.moved(yaw=j * 72.0)
        p.box(0.0, 0.217, 0.789, 0.061, 0.329, 0.047, q.graphite, cut=0.018)
    q.drum(0.0, 0.0, 0.811, 0.171, 0.171, 0.116, q.tire, 15)
    q.drum(0.0, 0.0, 0.861, 0.121, 0.121, 0.046, q.orange, 15)
    q.solid(0.0, 0.0, 0.322, 2.879, 2.992, 0.711, cut=0.673)
    for side in (-1.0, 1.0):
        p = q.moved(x=1.149 * side)
        p.box(0.0, -1.231, 0.256, 0.334, 0.988, 0.566, q.graphite, True, cut=0.067)
        p.box(0.0, -1.507, 0.511, 0.376, 0.178, 0.106, q.orange, cut=0.032)


def reels(q):
    q.plate(1.013, 2.983, 0.119, q.graphite, 0.113)
    for k in range(3):
        a = q.moved(y=(k - 1) * 0.933, z=0.097)
        a.drum(0.0, 0.0, 0.093, 0.389, 0.389, 0.212, q.tire, 18)
        a.drum(0.0, 0.0, 0.21, 0.294, 0.294, 0.144, q.steel, 16)
        a.ring(0.0, 0.0, 0.298, 0.317, 0.317, 0.036, 0.069, q.orange, 18)
        for j in range(4):
            a.ring(
                0.0, 0.0, 0.086 + j * 0.04, 0.417, 0.417, 0.067, 0.036, q.orange if k == 1 else q.cobalt, 18
            )
        a.drum(0.0, 0.0, 0.319, 0.116, 0.116, 0.072, q.graphite, 8)
        for j in range(4):
            p = a.moved(yaw=90.0 * j)
            p.box(0.0, 0.171, 0.312, 0.056, 0.311, 0.039, q.orange, cut=0.019)
        a.cable(
            cubic(
                (-0.339, 0.068, 0.166),
                (-0.512, 0.174, 0.16),
                (-0.562, -0.641, 0.201),
                (0.0, -0.422, 0.05),
                12,
            ),
            0.061,
            q.tire,
            7,
        )


def fit(r):
    m = r.m
    crest(r.crest)
    panel = m.elevation(r.center, 0.097, 3.266)
    # Reflecting waveguide in the front beam.
    panel.plate(r.span + 0.133, 0.695, 0.085, m.cobalt, 0.168, 0.019, n=3)
    panel.banding(r.span + 0.038, 0.626, 0.028, 0.126, m.steel, 0.144, 3)
    for i in range(3):
        a = [(-2.34 + j * 0.13, 0.107 * sin(0.71 * j + i * 0.871) + (0.086 * i - 0.089)) for j in range(37)]
        line(panel, a, 0.032, m.arc if i == 1 else m.steel, 0.09)
    # A continuous docking bench keeps the display separate from the entrance.
    top = lower(m, r.center, 0.458, r.span + 0.091, 0.882, 0.511, m.cobalt, m.graphite, m.steel)
    for i, s in enumerate((-1.0, 1.0)):
        a = top.moved(1.471 * s, 0.014)
        a.drum(0.0, 0.0, 0.052, 0.579, 0.402, 0.128, m.steel, 19)
        a.drum(0.0, 0.0, 0.119, 0.527, 0.362, 0.049, m.graphite, 20)
        suit(a.moved(z=0.142, yaw=-8.0 * s), [m.hull, m.cobalt][i], [m.orange, m.hull][i], i)
        a.elevation(0.0, 0.241, 1.021).ring(0.0, 0.0, 0.0, 0.709, 1.231, 0.092, 0.175, m.cobalt, 28)
        a.elevation(0.0, 0.159, 1.021).ring(0.0, 0.0, 0.0, 0.669, 1.193, 0.032, 0.021, m.arc, 28)
        a.box(0.0, 0.331, 2.224, 0.217, 0.141, 0.634, m.graphite, cut=0.026)
        a.solid(0.0, 0.0, 1.051, 1.077, 0.662, 1.929, cut=0.142)
    for j in (-1.0, 1.0):
        helmet(top.moved(0.411 * j, -0.06, yaw=19.0 * j), m.hull, m.bronze)
    p = m.elevation(r.center, 0.0, 2.913)
    for s in (-1.0, 1.0):
        q = p.moved(side=s)
        q.beam((2.463, -0.847, -0.118), (1.849, 0.019, -0.118), 0.19, m.graphite)
        q.beam((2.467, -0.747, -0.041), (1.91, 0.015, -0.041), 0.038, m.arc, n=7)
        q.box(2.446, -1.316, -0.139, 0.144, 2.363, 0.348, m.hull, cut=0.033)
        q.box(2.456, -1.334, 0.031, 0.056, 1.961, 0.043, m.arc, cut=0.021)
    p.box(0.0, 0.0, -0.091, r.span, 0.14, 0.217, m.graphite, cut=0.013)
    p.box(0.0, -0.067, -0.057, r.span - 0.036, 0.034, 0.11, m.arc)
    dock(m.elevation(1.312, 4.855, 1.767))
    # Overhead retractors beside the pressure door. Keep the return into
    # the staff well clear below the rack, including the hanging leads.
    reels(compact(m.elevation(-0.789, 4.879, 2.82), 0.52))
    q = lower(m, 3.239, 4.128, 0.893, 1.164, 0.801, m.cobalt, m.hull, m.steel)
    for i in range(4):
        tank(q.moved(0.189 * (i % 2 * 2 - 1), 0.196 * ((i // 2) * 2 - 1)), m.hull if i % 2 else m.orange)
    # Behind the suit rack is an open public test console along the end wall.
    p = m.moved(3.828, 2.286, yaw=-90.0)
    desk = lower(p, 0.0, -0.43, 2.118, 0.807, 0.932, m.slate, m.hull, m.steel)
    panel = p.elevation(0.0, -0.087, 1.957)
    panel.plate(2.083, 1.948, 0.149, m.cobalt, 0.131, n=3)
    panel.banding(2.019, 1.873, 0.044, 0.176, m.steel, 0.147)
    for j in range(3):
        f = panel.moved(0.621 * (j - 1), 0.416, 0.139)
        f.plate(0.579, 0.777, 0.091, m.graphite, 0.061)
        needle(f.moved(y=0.086, z=0.089), 0.196, 74.0 - j * 58.0, m.steel, m.red, m.tire, 23)
        for i in range(6):
            f.box(0.073 * (i - 2.5), -0.233, 0.091, 0.046, 0.063, 0.044, m.arc if i <= j + 1 else m.slate)
        louvres(f.moved(y=-1.171), 0.509, 0.473, m.steel, depth=0.092, count=6)
        f.box(0.0, -0.751, 0.016, 0.564, 0.239, 0.127, m.hull, cut=0.039)
        f.box(0.0, -0.751, 0.083, 0.319, 0.107, 0.027, m.graphite, cut=0.023)
    helmet(desk.moved(x=0.63, yaw=-28.0), m.orange, m.steel)
    # Folding pressure bench in the narrow aisle. The main path is continuous.
    p = m.moved(-3.821, 2.048, yaw=90.0)
    p.box(0.0, -0.211, 0.243, 2.177, 0.412, 0.413, m.graphite, True, cut=0.092)
    p.box(0.0, -0.058, 0.909, 2.243, 0.226, 1.235, m.slate, True, cut=0.116)
    for j in range(3):
        q = p.moved((j - 1) * 0.737)
        q.box(0.0, -0.274, 0.492, 0.711, 0.446, 0.114, m.cobalt, cut=0.073, segments=3)
        q.box(0.0, -0.168, 0.951, 0.646, 0.123, 0.814, m.cobalt, cut=0.047, segments=3)
        q.box(0.0, -0.184, 1.353, 0.461, 0.181, 0.107, m.orange, cut=0.038)
    p.elevation(0.0, 0.0, 2.369).plate(2.298, 1.229, 0.052, m.graphite, 0.159)
    for i in range(7):
        q = p.elevation((i - 3) * 0.306, -0.049, 2.423)
        q.plate(0.269, 0.889, 0.063, m.steel, 0.041)
        q.box(0.0, 0.0, 0.043, 0.121, 0.801, 0.069, m.tire)
        q.box(0.0, -0.262 + 0.054 * i, 0.081, 0.071, 0.231 + 0.085 * i, 0.038, m.arc, cut=0.012)
    p = m.elevation(-2.352, 4.872, 2.762)
    p.plate(2.018, 1.351, 0.086, m.graphite, 0.169)
    for j in range(3):
        a = p.moved(x=0.606 * (j - 1), z=0.082)
        louvres(a, 0.456, 1.067, m.hull, count=12, depth=0.11)
        a.drum(0.0, 0.0, 0.104, 0.174, 0.174, 0.094, m.tire, 12)
        arc(a, -192.0, 19.0, 0.123, 0.024, m.arc, 0.147, 13)
    helmet(r.bar, m.cobalt, m.steel)
    # Pressure station threshold. A buckled inlay aligns the inspection
    # station with the chamber centreline, clear of both entry and counter.
    f = m.moved(1.289, 3.492, 0.045)
    for i, x in enumerate((0.811, 0.885, 1.014)):
        p = f.moved(z=0.003 + i * 0.0004)
        t = [(k + 1) * pi / 38 for k in range(37)]
        for a, b in zip(t, t[1:]):
            if i == 2 and int(38 * a / pi) % 3 == 0:
                continue
            p.loft(
                [
                    [
                        (rad * cos(turn), -rad * sin(turn), z)
                        for rad, turn in ((x, a), (x, b), (x + 0.041, b), (x + 0.041, a))
                    ]
                    for z in (-0.006, 0.0)
                ],
                (m.steel, m.cobalt, m.orange)[i],
            )
    # Radius tracks, moving air ducts and plenum feeds.
    for i in range(3):
        q = m.moved(1.212, 1.236 + 1.247 * i, 3.126).elevation()
        arc(q, 9.0, 171.0, 2.346, 0.17, m.slate, 0.0, 21, 0.653)
        arc(q, 9.0, 171.0, 2.337, 0.046, m.arc, 0.086, 21, 0.637)
        for s in (-1.0, 1.0):
            q.box(s * 2.302, 0.425, 0.0, 0.182, 0.869, 0.221, m.graphite, cut=0.027)
            q.box(s * 0.592, 0.684, 0.0, 0.193, 0.464, 0.27, m.hull, cut=0.031)
    r.task(-2.51, 2.028, 3.173, 1.799, lumens=3342)
    r.task(1.331, 2.692, 3.253, 2.653, lumens=3221, shade=m.graphite, key="bay", tone=(0.353, 0.709, 1.0))
