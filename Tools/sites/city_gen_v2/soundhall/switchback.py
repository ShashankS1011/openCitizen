"""A left-hand flight sweeping up to a level turn and a wider outer return."""

from math import exp
from ..nightlane.metal import Fit
from .plan import COUNT, LOW, HIGH, RISE, CY, MID, PITCH, TURN, HALF, TOP
from .metal import course, spoke, rail
from .balcony import railing

WIDTH = 2.08
SIDE = 0.947
A = HALF
B = TOP


def rolling(p, r, upper):
    # A cantilevered pair of steel box stringers supports the radial treads.
    # The top of the independent collision ribbon intersects tread centres.
    start = MID
    lift = COUNT * RISE if upper else -COUNT * RISE
    course(p, r - 1.034, r + 1.034, start - 0.179, 0.179, A, B, COUNT, -1, rise=lift, body=True)
    for sign in (-1.0, 1.0):
        centre = r + SIDE * sign
        course(
            p, centre - 0.096, centre + 0.096, start - 0.246, 0.384, A, B, COUNT, p.graphite, 0.037, rise=lift
        )
        outer = centre + 0.119 * sign
        course(p, outer - 0.03, outer + 0.03, start - 0.108, 0.161, A, B, COUNT, p.bronze, 0.024, rise=lift)
        course(
            p,
            outer - 0.036,
            outer + 0.036,
            start - 0.119,
            0.039,
            A,
            B,
            COUNT,
            p.rose if not upper else p.arc,
            rise=lift,
        )
        course(p, centre - 0.074, centre + 0.074, start - 0.099, 1.219, A, B, COUNT, -1, rise=lift, body=True)
        course(
            p, centre - 0.061, centre + 0.061, start + 1.004, 0.112, A, B, COUNT * 2, p.wood, 0.031, rise=lift
        )
        for dz, low, mat in ((0.975, 0.064, p.brass), (0.573, 0.031, p.bronze), (0.223, 0.042, p.steel)):
            course(
                p, centre - low * 0.5, centre + low * 0.5, start + dz, low, A, B, COUNT * 2, mat, rise=lift
            )
        for j in range(5):
            t = j / 4.0
            q = spoke(p, A + (B - A) * t, centre, start + lift * t)
            q.box(0.0, 0.0, 0.437, 0.092, 0.099, 1.271, p.steel, cut=0.016)
            q.box(0.0, 0.0, 0.138, 0.154, 0.151, 0.282, p.graphite, cut=0.026)
            q.box(0.0, 0.0, 0.947, 0.147, 0.161, 0.126, p.bronze, cut=0.026)
            q.box(0.0, -0.086 * sign, 0.159, 0.071, 0.039, 0.138, p.honey, cut=0.011)
    course(p, r - 0.204, r + 0.204, start - 0.287, 0.181, A, B, COUNT, p.graphite, 0.029, rise=lift)
    for k in range(COUNT):
        a = A + (B - A) * k / COUNT
        b = A + (B - A) * (k + 1) / COUNT
        z = start + lift * (k + 0.5) / COUNT
        course(p, r - 1.018, r + 1.018, z - 0.087, 0.088, a + 0.008, b - 0.008, 1, p.deck)
        front = a if upper else b
        da = 0.347 if upper else -0.347
        angle0, angle1 = sorted((front, front + da))
        course(p, r - 1.0, r + 1.0, z - RISE - 0.049, RISE + 0.031, angle0, angle1, 1, p.tire)
        course(p, r - 0.941, r + 0.941, z - 0.021, 0.033, angle0 - 0.04, angle1 + 0.04, 1, p.brass)
        q = spoke(p, (a + b) * 0.5, r, z)
        for i in (-1.0, 1.0):
            q.box(0.0, 0.751 * i, 0.002, 0.092, 0.144, 0.012, p.honey if k % 4 == 0 else p.steel, cut=0.015)
        q.box(0.0, 0.0, 0.0, 0.032, 1.146, 0.011, p.tire)
    # At the high end of either flight a neat threshold spans the half-rise.
    d = A if not upper else B
    p = spoke(p, d, r, MID if not upper else PITCH)
    p.box(0.0, 0.0, -0.051, 0.117, 1.889, 0.098, p.steel)
    p.box(0.0, 0.0, 0.0, 0.043, 1.719, 0.014, p.arc)


def cradle(p):
    low, high = LOW - 1.04, HIGH + 1.04
    # Separate the collision from the visible end. A radial butt joint can
    # leave a submicrometre crack when triangles are rounded into a GLB.
    # Carry the bearing 11–20 mm under the start of each angled flight.
    course(p, low, high, MID - 0.267, 0.267, TURN, HALF, 6, p.slate)
    course(p, low, high, MID - 0.267, 0.267, TURN, HALF + 0.126, 6, -1, body=True)
    course(p, low + 0.123, high - 0.117, MID - 0.036, 0.046, TURN + 0.67, HALF - 0.49, 6, p.deck)
    for sign, r in ((-1.0, LOW - SIDE), (1.0, HIGH + SIDE)):
        course(p, r - 0.089, r + 0.089, MID - 0.346, 0.367, TURN, HALF, 6, p.graphite)
        course(p, r - 0.067, r + 0.067, MID - 0.106, 1.193, TURN, HALF, 6, -1, body=True)
        for z, mat in ((-0.136, p.rose), (0.396, p.steel), (0.712, p.brass), (1.043, p.wood)):
            rail(p, r, MID + z, TURN, HALF, 8, 0.097 if z > 1.0 else 0.052, mat)
        for a in (TURN, 149.0625):
            q = spoke(p, a, r, MID)
            q.box(0.0, 0.0, 0.519, 0.107, 0.132, 1.093, p.bronze, cut=0.016)
            q.box(0.0, 0.0, 0.016, 0.182, 0.194, 0.206, p.graphite, cut=0.031)
    q = spoke(p, TURN, (high + low) * 0.5, MID)
    railing(q.moved(x=0.091, yaw=-90.0), high - low - 0.114, 3, p.rose)
    # A single annular newel supports the flight and a glowing guide.
    post = spoke(p, HALF, 7.117)
    post.drum(0.0, 0.0, 1.202, 0.247, 0.247, 2.387, p.graphite, 12)
    post.drum(0.0, 0.0, 0.247, 0.416, 0.416, 0.468, p.bronze, 12)
    post.drum(0.0, 0.0, 2.239, 0.371, 0.371, 0.294, p.steel, 12)
    post.solid(0.0, 0.0, 1.269, 0.681, 0.681, 2.535, cut=0.11)
    post.drum(0.0, 0.0, 3.229, 0.118, 0.118, 1.201, p.graphite, 12)
    post.drum(0.0, 0.0, 3.723, 0.183, 0.183, 0.264, p.bronze, 12)
    post.drum(0.0, 0.0, 3.883, 0.139, 0.139, 0.217, p.honey, 12)
    post.drum(0.0, 0.0, 3.982, 0.164, 0.164, 0.069, p.steel, 12)
    post.solid(0.0, 0.0, 3.311, 0.236, 0.376, 1.39, cut=0.062)


def skirt(p):
    # Fill the low headroom beneath the inner run with the sound rack's
    # ventilated plinth, closed at the high end. The landing stays open.
    for k in range(COUNT - 1):
        a = A + (B - A) * k / COUNT
        b = A + (B - A) * (k + 1) / COUNT
        h = MID - RISE * (k + 0.5) - 0.119
        course(p, LOW - 0.919, LOW + 0.915, 0.021, h, a, b, 1, p.tire, body=True)
        q = spoke(p, (a + b) * 0.5, LOW - 0.917)
        q.box(0.0, 0.0, h * 0.5, 0.191, 0.067, h * 0.984, p.cobalt, cut=0.024)
        if k < 13:
            q.box(-0.046, 0.033, h * 0.473, 0.027, 0.042, h * 0.762, p.bronze)
            q.box(0.041, 0.036, h * 0.381, 0.017, 0.031, h * 0.496, p.arc if k % 3 else p.rose)
    course(p, LOW - 0.99, LOW + 0.974, 0.025, 0.145, A, B - 0.79, 17, p.graphite)


def build(m):
    # Taper the lower stringer feet into the 40 mm walking slab without
    # protruding through the structural underside at the first riser.
    def shoe(x, y, z):
        if z < 0.027:
            z = 0.005 + 0.022 * exp((z - 0.027) / 0.061)
        return m.pt(x, y + CY, z)

    p = Fit(m.mesh, shoe, m.flip, m.lights)
    rolling(p, LOW, False)
    rolling(p, HIGH, True)
    cradle(p)
    skirt(p)
