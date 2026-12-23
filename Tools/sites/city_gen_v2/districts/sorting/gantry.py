"""A twin-runway transfer crane parked over the left roller bed.

All heights here are relative to the original warehouse. The rail heads
land over its interior crane columns and span the five roof trusses.
"""

from __future__ import annotations
from . import apron, wall
from .craft import paints, face, plate, span, vent, fan

RUNWAY = 10.469
BRIDGE = 7.557
LANE = 3.632
SHOE = 17.633


def track(m, p):
    """Riveted bearing plates, rail profile and the two dead stops."""
    m.box(0.0, 0.0, 16.96, 2.319, 44.845, 0.32, p.wall, cut=0.234)
    m.box(0.0, 0.0, 17.187, 0.889, 43.974, 0.26, p.casing)
    m.box(0.0, 0.0, 17.408, 0.163, 44.136, 0.317, p.rib)
    m.box(0.0, 0.0, SHOE - 0.081, 0.381, 44.185, 0.162, p.trim)
    for i, y in enumerate(wall.FRAMES):
        q = m.moved(y=y)
        q.box(0.0, 0.0, 17.103, 3.966, 1.066, 0.512, p.casing, cut=0.216)
        q.box(1.591, 0.0, 17.366, 0.672, 0.842, 0.121, p.rib, cut=0.128)
        for x in (-0.41, 0.41):
            q.box(x, 0.0, 17.378, 0.483, 0.697, 0.216, q.tire, cut=0.113)
            q.drum(x, 0.0, 17.459, 0.165, 0.165, 0.167, p.trim, 6)
    for s in (-1.0, 1.0):
        q = m.moved(y=s * 20.925)
        plate(q, 0.0, 0.0, 1.975, 1.899, 0.394, 17.03, 18.527, p.rib, 0.149)
        q.box(0.0, -0.86 * s, 18.094, 1.384, 0.61, 0.709, q.tire, cut=0.141)
        q.box(0.0, -1.142 * s, 18.071, 1.147, 0.216, 0.493, p.stripe, cut=0.059)
        q.box(0.0, 0.0, 18.538, 0.741, 0.791, 0.043, p.wall)
        q.drum(0.0, 0.0, 18.648, 0.162, 0.162, 0.219, p.light, 10)
    # Two protected raceways run outside the moving gear.
    for j in range(2):
        x = 1.646 + j * 0.432
        m.beam((x, -21.657, 17.151), (x, 21.59, 17.151), 0.247, p.stripe if j else p.trim, n=8)
        for y in (-18.564, -11.178, -3.884, 4.663, 12.148, 18.794):
            if j:
                continue
            m.box(x + 0.252, y, 17.024, 1.34, 0.609, 0.426, p.wall, cut=0.132)


def leg(q, p):
    """Half of one A frame, drawn outside the roller axle."""
    # Bogie, insulated motor pod and wheels. Local positive Z points
    # outwards along the axle. Rolling surfaces touch the top of the rail.
    q.box(3.626, 18.248, 0.0, 2.921, 0.779, 1.597, p.casing, cut=0.161)
    q.box(3.636, 18.594, 0.0, 2.576, 0.448, 1.75, p.rib, cut=0.117)
    for x in (2.765, 4.423):
        q.drum(x, SHOE + 0.366, 0.0, 0.372, 0.372, 1.697, q.tire, 16)
        q.drum(x, SHOE + 0.366, 0.86, 0.294, 0.294, 0.117, p.trim, 12)
        q.drum(x, SHOE + 0.366, 0.936, 0.131, 0.131, 0.064, p.wall, 7)
    q.box(3.579, 18.249, 0.804, 0.971, 0.607, 0.447, p.wall, cut=0.108)
    for x in (3.34, 3.57, 3.8):
        q.box(x, 18.243, 1.03, 0.081, 0.372, 0.081, p.trim)
    # Deep tapered twin webs with an inside heel and a return flange.
    face(q, [(2.341, 18.424), (4.72, 18.424), (2.323, 24.38), (0.472, 24.38)], -0.676, 0.689, p.rib)
    face(q, [(2.82, 18.841), (4.102, 18.841), (2.087, 23.695), (1.077, 23.695)], 0.624, 0.731, p.wall)
    for a, b in (((4.509, 18.534), (2.192, 24.046)), ((2.42, 18.573), (0.666, 24.211))):
        span(q, a, b, 0.161, -0.794, 0.815, p.casing)
    # A split steel heel reinforces the open side of the web.
    span(q, (4.168, 19.315), (3.875, 20.029), 0.693, -0.871, 0.86, p.wall, 0.066)
    span(q, (4.262, 19.681), (4.198, 19.838), 0.476, -0.882, 0.87, p.stripe, 0.031)
    span(q, (2.859, 22.303), (2.336, 23.596), 0.414, -0.819, 0.824, p.trim)
    span(q, (3.041, 19.737), (1.861, 23.014), 0.259, 0.664, 0.834, p.trim)
    span(q, (3.172, 19.126), (2.704, 20.358), 0.792, 0.719, 0.927, p.rib, 0.148)
    for x, y in ((3.005, 19.421), (1.598, 23.524)):
        q.drum(x, y, 0.81, 0.388, 0.388, 0.285, p.wall, 10)
        q.drum(x, y, 0.94, 0.246, 0.246, 0.184, p.trim, 10)
        q.drum(x, y, 1.02, 0.13, 0.13, 0.051, p.stripe, 6)
    # Oil and electrical returns are clamped against the structural rib.
    for j in range(2):
        q.cable(
            [
                (3.167 + 0.223 * j, 18.687, 0.754),
                (3.211 + 0.234 * j, 18.941, 0.763),
                (3.178 + 0.206 * j, 19.291, 0.763),
                (1.706 + 0.219 * j, 23.114, 0.79),
                (1.611 + 0.227 * j, 23.807, 0.788),
            ],
            0.104,
            p.stripe if j else p.trim,
            n=6,
        )


def truck(m, p):
    q = m.section()
    for s in (-1.0, 1.0):
        leg(q.moved(side=s), p)
    q.box(0.0, 18.287, 0.0, 6.943, 0.582, 1.219, p.wall, cut=0.071)
    q.box(0.0, 18.418, 0.602, 5.592, 0.111, 0.142, p.rib)
    q.box(0.0, 22.531, 0.0, 3.672, 0.496, 1.193, p.casing, cut=0.127)
    for side in (-1.0, 1.0):
        span(q, (0.0, 22.328), (1.973 * side, 21.199), 0.266, -0.368, 0.361, p.wall)
    plate(q, 0.0, 24.78, 5.297, 2.711, 0.483, -0.862, 0.818, p.wall, 0.162)
    plate(q, 0.0, 24.957, 4.969, 2.149, 0.393, 0.567, 0.932, p.rib, 0.071)
    vent(q.moved(0.0, 25.163, 0.959), 3.71, 1.119, p, n=5)
    for x in (-1.856, 1.856):
        q.box(x, 24.27, 0.956, 1.007, 0.194, 0.176, q.tire, cut=0.059)
        q.box(x, 24.27, 1.041, 0.818, 0.089, 0.054, p.light)
    q.box(0.0, 26.131, 0.042, 3.702, 0.377, 1.463, p.casing, cut=0.071)
    for x in (-1.281, 1.281):
        q.drum(x, 26.446, 0.0, 0.198, 0.198, 0.559, p.wall, 8)
        m.drum(0.0, x, 26.579, 0.151, 0.151, 0.371, p.light, 10)


def girder(q, p):
    """An open Warren truss, twin trolley tracks and an outer walk rail."""
    for y in (24.151, 25.778):
        q.box(0.0, y, 0.0, 21.292, 0.346, 0.713, p.rib)
        q.box(0.0, y + 0.151, 0.0, 21.489, 0.102, 0.848, p.wall)
        q.box(0.0, y + 0.249, 0.0, 21.37, 0.152, 0.301, p.trim)
    pts = [(i * 1.329, 24.242 if i % 2 == 0 else 25.737) for i in range(-8, 9)]
    for a, b in zip(pts, pts[1:]):
        span(q, a, b, 0.236, -0.203, 0.213, p.rib)
        span(q, a, b, 0.084, 0.16, 0.245, p.wall)
    for x, y in pts:
        q.box(x, y, 0.211, 0.458, 0.443, 0.191, p.rib, cut=0.126)
        q.drum(x, y, 0.304, 0.109, 0.109, 0.069, p.trim, 6)
    q.box(0.0, 25.798, 0.644, 20.913, 0.181, 0.714, p.casing)
    q.box(0.0, 25.802, 0.979, 20.822, 0.158, 0.138, p.rib)
    for i in range(-7, 8):
        q.box(i * 1.328, 26.253, 0.965, 0.082, 0.865, 0.087, p.trim)
    for y in (26.288, 26.707):
        q.beam((-9.47, y, 0.965), (9.47, y, 0.965), 0.063, p.trim, n=6)
    for i in (-6, -2, 2, 6):
        q.box(i * 1.328, 24.104, 0.371, 2.137, 0.241, 0.112, p.wall, cut=0.067)
        q.box(i * 1.328, 24.081, 0.439, 1.836, 0.084, 0.054, p.light)


def trolley(q, p):
    """Double drum lifting winch. Cable falls terminate at the spreader."""
    q.box(0.0, 0.0, 24.216, 3.301, 2.633, 0.491, p.wall, cut=0.291)
    for s in (-1.0, 1.0):
        f = q.moved(yaw=180.0 if s < 0.0 else 0.0)
        f.box(0.0, -1.21, 24.011, 3.276, 1.239, 0.38, p.casing, cut=0.111)
        f.box(0.0, -1.891, 24.244, 3.507, 0.391, 0.946, p.rib, cut=0.123)
        for x in (-1.312, 1.312):
            a = f.elevation(x, -2.074, 24.347)
            a.drum(0.0, 0.0, 0.0, 0.281, 0.281, 0.151, f.tire, 12)
            a.drum(0.0, 0.0, 0.087, 0.189, 0.189, 0.096, p.trim, 10)
        drum = f.section(-1.248, -0.51, 23.775)
        drum.lathe(
            [
                (0.0, 0.434),
                (0.089, 0.483),
                (0.218, 0.483),
                (0.227, 0.318),
                (2.299, 0.318),
                (2.362, 0.483),
                (2.491, 0.483),
                (2.563, 0.432),
            ],
            p.trim,
            12,
        )
        for x in (-1.016, 1.016):
            f.beam((x, -0.807, 23.789), (1.831 * x, -1.121, 21.819), 0.083, f.tire, n=7)
            f.beam((x, -0.219, 23.789), (1.831 * x, -0.973, 21.819), 0.078, p.trim, n=7)
        f.box(0.0, -1.051, 21.724, 4.428, 0.393, 0.47, p.rib, cut=0.078)
        f.box(1.883, 0.0, 21.709, 0.451, 2.228, 0.425, p.wall, cut=0.081)
        for x in (-1.861, 1.861):
            f.box(x, -1.062, 21.825, 0.673, 0.671, 0.522, p.casing, cut=0.098)
            f.box(x, -1.377, 21.827, 0.378, 0.123, 0.147, p.light)
    q.box(0.0, 0.0, 21.639, 3.897, 0.422, 0.487, p.rib)


def bridge(m, p):
    for s in (-1.0, 1.0):
        truck(m.moved(s * RUNWAY, side=s), p)
        girder(m.moved(y=s * 1.597, yaw=180.0 if s > 0 else 0.0).elevation(), p)
    trolley(m.moved(-LANE), p)
    # A festoon cable sags from the bridge into the trolley's gland.
    q = m.elevation(y=2.117)
    for j in range(2):
        knots = [
            (-2.03, 24.287, 0.03),
            (-1.628, 23.92, 0.062),
            (-1.084, 23.482, 0.083),
            (-0.318, 23.235, 0.126),
            (1.374, 23.111, 0.134),
            (3.467, 23.242, 0.136),
            (6.701, 23.686, 0.131),
            (9.986, 24.38, 0.153),
        ]
        q.cable([(x, y + 0.142 * j, z) for x, y, z in knots], 0.099, p.stripe if j else q.tire, n=7)


def pod(q, p, skin):
    """Twist locks and a cheek corrugation fit the overhead spreader."""
    plate(q, 0.0, 0.0, 5.14, 2.919, 0.412, 0.0, 2.438, skin, 0.203)
    for z in (0.167, 2.338):
        q.box(0.0, 0.0, z, 5.291, 2.994, 0.274, p.wall, cut=0.395)
        q.box(0.0, 0.0, z + 0.104, 5.203, 3.034, 0.092, p.trim, cut=0.426)
    for s in (-1.0, 1.0):
        f = q.moved(yaw=180.0 if s > 0.0 else 0.0)
        a = f.elevation(y=-1.452)
        a.box(0.0, 1.218, 0.006, 4.469, 1.76, 0.138, p.wall, cut=0.233)
        for i in range(-5, 6):
            a.box(i * 0.376, 1.239, 0.058, 0.307, 1.637, 0.141, skin, cut=0.078)
        for x in (-1.842, 1.842):
            a.box(x, 1.269, 0.117, 0.251, 2.297, 0.223, p.wall, cut=0.041)
            for z in (0.587, 1.864):
                a.box(x, z, 0.209, 0.342, 0.153, 0.113, p.trim)
            f.box(x, -1.061, 2.438, 0.513, 0.536, 0.21, p.rib, cut=0.089)
        b = f.section(x=2.536)
        b.box(0.0, 1.222, 0.048, 1.797, 1.722, 0.142, p.wall, cut=0.117)
        for k in (-1.0, 0.0, 1.0):
            b.box(0.0, 1.238 + 0.482 * k, 0.106, 1.529, 0.397, 0.128, skin, cut=0.037)
        b.box(0.0, 1.223, 0.193, 0.214, 1.819, 0.134, p.trim, cut=0.058)
    for i in range(-4, 5):
        q.box(i * 0.448, 0.0, 2.439, 0.188, 2.087, 0.101, p.casing, cut=0.072)


def bed(q, p):
    """Longitudinal roller table running the full length of one rail."""
    plate(q, 0.0, 0.0, 6.39, 43.931, 0.436, 16.747, 17.091, q.tire, 0.102)
    for x in (-3.194, 3.194):
        q.box(x, 0.0, 17.329, 0.377, 43.568, 0.786, p.casing, cut=0.123)
        q.box(x, 0.0, 17.703, 0.402, 43.317, 0.127, p.rib, cut=0.071)
        for y in wall.FRAMES:
            q.box(x, y, 17.36, 0.629, 0.946, 0.936, p.wall, cut=0.119)
            q.box(x, y, 17.837, 0.284, 0.702, 0.058, p.light)
    for i in range(-21, 22):
        y = 0.957 * i
        q.beam((-3.147, y, 17.458), (3.147, y, 17.458), 0.527, p.trim if i % 4 else p.casing, n=8)
    for s in (-1.0, 1.0):
        f = q.moved(y=21.495 * s)
        f.box(0.0, 0.0, 17.238, 5.844, 0.751, 0.597, p.wall, cut=0.108)
        for x in (-2.149, 2.149):
            f.box(x, 0.0, 17.71, 0.692, 0.711, 1.282, p.rib, cut=0.107)
            f.box(x, -s * 0.336, 18.027, 0.531, 0.38, 0.499, q.tire, cut=0.061)


def service(q, p):
    """An independently coupled motor and filter bank beside the track."""
    plate(q, 0.0, 0.0, 2.079, 11.942, 0.317, 16.78, 18.222, p.casing, 0.193)
    for y in (-4.327, 1.003):
        a = q.moved(y=y)
        plate(a, 0.0, 0.0, 1.776, 2.398, 0.441, 18.031, 18.389, p.wall, 0.086)
        fan(a.moved(z=18.437), 0.784, p, thin=True)
    vent(q.moved(y=-1.67, z=18.251), 1.659, 2.251, p, n=6)
    for x in (-0.63, 0.0, 0.63):
        q.cable(
            [
                (x, 2.0, 17.96),
                (x, 2.202, 18.497),
                (x, 2.511, 18.676),
                (x, 4.818, 18.676),
                (x, 5.219, 18.403),
                (x, 5.471, 17.967),
            ],
            0.311,
            p.trim if x else p.stripe,
            n=7,
        )
    for y in (2.977, 4.172):
        q.box(0.0, y, 18.527, 1.847, 0.247, 0.718, p.wall, cut=0.091)


def build(m, *, omit_corners=(), openings=()):
    p = paints(m, "gantry")
    wall.build(m, p, omit_corners=omit_corners, openings=openings)
    apron.build(m, p)
    for s in (-1.0, 1.0):
        track(m.moved(s * RUNWAY, side=s), p)
        bed(m.moved(s * LANE), p)
        service(m.moved(8.225 * s, -3.163 + 6.241 * s, yaw=180.0 if s < 0 else 0.0), p)
    bridge(m.moved(y=BRIDGE), p)
    for x, y, z, skin in (
        (-LANE, BRIDGE, 19.038, m.cobalt),
        (-LANE, -11.911, 17.708, m.red),
        (LANE, -16.413, 17.708, m.cobalt),
        (LANE, 15.968, 17.708, m.slate),
    ):
        pod(m.moved(x, y, z), p, skin)
