"""Cold-chain store with paired receivers and a pumped heat exchange spine."""

from __future__ import annotations
from math import pi, cos, sin
from . import apron, wall
from .craft import paints, plate, vent, fan

OFFSET = 8.713
AXIS = 19.208
RADIUS = 2.064


def vessel(q, p):
    """Rolled pressure vessel on five individual saddles with band clamps."""
    a = q.elevation(z=AXIS)
    radii = [(18.298, RADIUS)]
    # Revolve the ellipsoidal end caps. Stop at the necks of the fittings.
    radii.extend((18.298 + 1.972 * sin(k * pi / 16), RADIUS * cos(k * pi / 16)) for k in range(1, 7))
    a.lathe([(-y, r) for y, r in radii[::-1]] + radii, p.wall, 28)
    for y in wall.FRAMES[1:-1]:
        m = q.moved(y=y)
        plate(m, 0.0, 0.0, 5.652, 1.246, 0.361, 16.768, 17.823, p.rib, 0.187)
        m.box(0.0, 0.0, 17.921, 4.209, 0.898, 0.751, p.casing, cut=0.209)
        a.drum(0.0, 0.0, y, 2.187, 2.187, 0.628, p.casing, 24)
        a.drum(0.0, 0.0, y, 2.232, 2.232, 0.257, p.trim, 24)
        for x in (-2.129, 2.129):
            m.box(x, 0.0, 18.923, 0.427, 1.063, 1.889, q.graphite, cut=0.173)
            m.box(x, 0.0, 19.816, 0.49, 0.846, 0.264, p.stripe, cut=0.092)
    for s in (-1.0, 1.0):
        f = q.moved(yaw=180.0 if s > 0 else 0.0)
        h = f.elevation(y=-20.008, z=AXIS)
        h.lathe([(0.0, 0.819), (0.271, 1.168), (0.796, 1.168), (0.959, 0.891)], p.casing, 18)
        h.drum(0.0, 0.0, 0.728, 1.236, 1.236, 0.163, p.trim, 18)
        h.drum(0.0, 0.0, 0.983, 0.866, 0.866, 0.149, q.graphite, 18)
        h.ring(0.0, 0.0, 1.054, 0.727, 0.727, 0.128, 0.112, p.light, 18)
        h.drum(0.0, 0.0, 1.153, 0.453, 0.453, 0.283, p.trim, 10)
        for j in (-1, 1):
            a.drum(0.0, 0.0, 12.307 * s + 0.38 * j, 2.096, 2.096, 0.355, p.stripe, 28)
        f.box(0.0, -19.918, 17.193, 3.443, 2.497, 0.734, p.rib, cut=0.369)
        f.box(0.0, -20.003, 17.63, 2.371, 1.796, 0.578, q.graphite, cut=0.233)
    # The upper supply line is held by the standing seams, with a return
    # into the head of each receiver rather than an exposed open end.
    q.cable(
        [
            (0.0, -18.66, 21.026),
            (0.0, -18.211, 21.466),
            (0.0, -17.784, 21.589),
            (0.0, 17.759, 21.589),
            (0.0, 18.209, 21.452),
            (0.0, 18.648, 20.957),
        ],
        0.217,
        p.trim,
        n=8,
    )
    for y in wall.FRAMES[1:-1]:
        q.box(0.0, y, 21.475, 0.576, 0.539, 0.419, p.casing, cut=0.123)
        q.box(0.0, y, 21.693, 0.476, 0.273, 0.102, p.rib)


def pipe_rack(q, p):
    for i in range(2):
        x = 2.817 + i * 0.748
        z = 18.821 + i * 0.704
        q.beam((x, -17.958, z), (x, 17.941, z), 0.48, p.stripe if i else p.trim, n=9)
        for s in (-1.0, 1.0):
            gland = q.section(1.627, s * 20.958, z)
            gland.lathe([(-0.287, 0.291), (-0.199, 0.343), (0.166, 0.343), (0.204, 0.296)], p.rib, n=10)
            gland.drum(0.0, 0.0, 0.153, 0.352, 0.352, 0.106, p.wall, 10)
            # Fold the pipes into the vessel's discharge heads.
            q.cable(
                [
                    (x, s * 17.931, z),
                    (x, s * 19.771, z),
                    (x - 0.258, s * 20.428, z),
                    (x - 0.836, s * 20.884, z),
                    (1.331, s * 20.958, z),
                    (0.679, s * 20.958, z),
                ],
                0.482,
                p.stripe if i else p.trim,
                n=9,
            )
        for y in (-16.063, 16.063):
            q.elevation(y=y).drum(x, z, 0.0, 0.344, 0.344, 1.216, p.casing, 10)
    for y in wall.FRAMES[1:-1]:
        q.box(3.236, y, 18.229, 1.633, 0.714, 2.806, p.rib, cut=0.172)
        q.box(3.234, y, 19.736, 1.794, 0.843, 0.361, q.graphite, cut=0.09)
        q.box(3.421, y, 19.932, 0.978, 0.662, 0.119, p.trim, cut=0.044)
        q.box(3.955, y, 18.443, 0.386, 0.878, 2.176, p.casing, cut=0.141)
        for z in (17.961, 18.87):
            q.box(4.117, y, z, 0.166, 0.479, 0.097, p.light)


def tower(q, p, phase):
    """A flared heat rejection drum with outriggers and a segmented cowling."""
    n = 28
    q.lathe(
        [
            (16.781, 4.947),
            (17.464, 4.876),
            (18.347, 4.273),
            (19.186, 4.064),
            (19.387, 4.207),
            (19.793, 4.624),
        ],
        p.casing,
        n,
    )
    q.drum(0.0, 0.0, 17.583, 4.971, 4.971, 0.181, p.trim, n)
    q.drum(0.0, 0.0, 19.783, 4.878, 4.878, 0.269, p.wall, n)
    q.drum(0.0, 0.0, 19.979, 4.734, 4.734, 0.193, q.graphite, n)
    fan(q.moved(z=20.137), 4.504, p, phase=phase)
    for i in range(14):
        f = q.moved(yaw=i * 360.0 / 14.0)
        f.beam((4.72, 0.0, 17.471), (4.326, 0.0, 19.891), 0.681, p.wall, depth=0.476)
        f.box(4.694, 0.0, 18.261, 0.443, 0.352, 1.217, p.rib, cut=0.139)
        f.box(4.889, 0.0, 18.085, 0.132, 0.148, 0.538, p.light)
        g = f.moved(yaw=180.0 / 14.0)
        g.beam((4.552, 0.0, 17.678), (4.117, 0.0, 19.48), 0.226, p.trim, n=6)


def spine(q, p):
    plate(q, 0.0, 0.0, 10.493, 7.823, 0.882, 16.779, 18.887, q.graphite, 0.252, 2)
    plate(q, 0.0, 0.0, 8.952, 7.006, 0.861, 18.631, 20.307, p.casing, 0.182, 2)
    plate(q, 0.0, 0.0, 6.557, 6.897, 0.712, 20.139, 21.584, p.wall, 0.274, 2)
    vent(q.moved(z=21.613), 5.107, 5.507, p, n=12)
    for s in (-1.0, 1.0):
        f = q.moved(side=s)
        for i in range(-2, 3):
            y = i * 1.294
            f.cable(
                [
                    (2.837, y, 20.719),
                    (3.998, y, 20.719),
                    (4.567, y, 20.589),
                    (5.014, y, 20.203),
                    (5.339, y, 19.786),
                    (5.811, y, 19.588),
                    (7.246, y, 19.558),
                ],
                0.718,
                p.trim if i % 2 else p.stripe,
                n=9,
            )
            f.section(x=5.934).drum(y, 19.573, 0.0, 0.456, 0.456, 0.698, p.rib, 10)
        for y in (-4.166, 4.166):
            f.box(3.941, y, 18.226, 0.608, 2.714, 2.133, p.wall, cut=0.129)
            f.box(3.932, y, 19.286, 0.429, 1.939, 0.111, p.light)


def manifold(q, p):
    """Insulated returns between the tower bases and both pressure heads."""
    plate(q, 0.0, 0.0, 12.814, 4.931, 0.451, 16.693, 17.483, p.rib, 0.18)
    plate(q, 0.0, 0.0, 7.864, 3.922, 0.609, 17.341, 18.774, p.casing, 0.231)
    vent(q.moved(z=18.813), 6.851, 2.332, p, n=6)
    for s in (-1.0, 1.0):
        f = q.moved(side=s)
        for i in range(2):
            y = 0.894 - 1.261 * i
            f.cable(
                [
                    (3.398, y, 17.906),
                    (4.307, y, 17.906),
                    (4.881, y, 18.113),
                    (5.516, y, 18.698),
                    (6.164, y, 19.032),
                    (7.932, y, 19.122),
                ],
                0.574,
                p.trim if i else p.stripe,
                n=9,
            )
        f.box(4.228, 0.21, 17.934, 0.581, 2.449, 1.385, p.wall, cut=0.148)
        f.box(4.231, 0.276, 18.613, 0.284, 1.768, 0.082, p.casing, cut=0.057)


def build(m, *, omit_corners=(), openings=()):
    p = paints(m, "chill")
    wall.build(m, p, omit_corners=omit_corners, openings=openings)
    apron.build(m, p)
    for s in (-1.0, 1.0):
        q = m.moved(s * OFFSET, side=s)
        vessel(q, p)
        pipe_rack(q, p)
        tower(m.moved(y=s * 10.495), p, 0.148 * s)
        manifold(m.moved(y=s * 18.762, yaw=180 if s < 0 else 0), p)
    spine(m, p)
