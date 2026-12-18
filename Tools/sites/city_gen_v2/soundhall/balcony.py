"""The balcony has a theatre opening at the back and a spiral cut on the west."""

from math import atan2, degrees, hypot
import shapely as s

from .plan import GAP, TURN, TOP, CY, PITCH, HIGH, arc, polar
from .metal import course, button, spoke, spot, ICE, PINK, AMBER
from ..urban_blocks.fabrication import plate

BOTTOM = PITCH - 0.386
EAST = 180.0 - TURN
LIP = HIGH + 1.15
UPSTAGE = 19.42
WIDTH = polar(GAP, EAST)[0]
BACK = polar(GAP, EAST)[1]


def void():
    return s.Polygon(
        [
            *(p[:2] for p in arc(GAP, TOP, EAST + 360.0, 70)),
            (WIDTH, UPSTAGE - 0.642),
            (WIDTH - 0.642, UPSTAGE),
            (-WIDTH + 0.642, UPSTAGE),
            (-WIDTH, UPSTAGE - 0.642),
            (-WIDTH, BACK),
            *(p[:2] for p in arc(LIP, TURN, TOP, 22)),
        ]
    )


def baluster(p):
    p.box(0.0, 0.0, 0.488, 0.098, 0.139, 1.174, p.graphite, cut=0.024)
    p.box(0.0, 0.0, 0.081, 0.201, 0.214, 0.276, p.bronze, cut=0.048)
    p.box(0.0, 0.0, 0.973, 0.134, 0.183, 0.146, p.steel, cut=0.023)
    p.box(0.0, -0.067, 0.521, 0.048, 0.036, 0.586, p.brass, cut=0.009)
    button(p.elevation(y=-0.091, z=0.971), 0.042, p.tire)


def railing(p, w, n, light):
    """Straight run. The inner face looks towards -Y."""
    p.box(0.0, 0.0, 0.097, w, 0.179, 0.221, p.tire)
    p.box(0.0, -0.087, 0.156, w, 0.044, 0.034, light)
    for z, diam, mat in (
        (1.054, 0.113, p.bronze),
        (0.958, 0.031, p.steel),
        (0.631, 0.034, p.brass),
        (0.377, 0.028, p.steel),
    ):
        p.beam((-w * 0.5, 0.0, z), (w * 0.5, 0.0, z), diam, mat, n=8)
    for i in range(n):
        baluster(p.moved((i + 0.5) * w / n - w * 0.5))
    p.solid(0.0, 0.0, 0.533, w, 0.142, 1.119)


def straight(m, a, b, light):
    w = hypot(b[0] - a[0], b[1] - a[1])
    p = m.moved((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, PITCH, yaw=degrees(atan2(b[1] - a[1], b[0] - a[0])))
    p.box(0.0, 0.0, -0.248, w + 0.041, 0.188, 0.524, m.graphite)
    p.box(0.0, -0.078, -0.079, w + 0.035, 0.126, 0.077, m.brass)
    p.box(0.0, -0.085, -0.239, w, 0.057, 0.066, light)
    p.box(0.0, 0.038, -0.465, w + 0.064, 0.352, 0.142, m.bronze)
    railing(p.moved(y=0.083), w + 0.014, max(1, int(w * 0.791)), light)


def arc_guard(m, start, end, r, n, mat):
    q = m.moved(z=PITCH)
    course(q, r - 0.086, r + 0.106, -0.042, 0.229, start, end, n, m.tire)
    course(q, r - 0.097, r - 0.028, 0.128, 0.026, start, end, n, mat)
    for z, w, slot in (
        (1.047, 0.11, m.bronze),
        (0.971, 0.036, m.brass),
        (0.656, 0.042, m.steel),
        (0.368, 0.033, m.steel),
    ):
        course(q, r - w * 0.5, r + w * 0.5, z - w * 0.5, w, start, end, n, slot, 0.027 if z > 1.0 else 0.0)
    course(q, r - 0.061, r + 0.073, -0.021, 1.128, start, end, n, -1, body=True)
    count = max(2, int((end - start) * r / 74.0))
    for i in range(count + 1):
        a = start + (end - start) * i / count
        p = spoke(q, a, r)
        baluster(p)
        if i == count:
            continue
        b = start + (end - start) * (i + 1) / count
        # Slightly bowed diagonal wire. A real open rail preserves the
        # view of the performers from the top of the flight.
        p = polar(r, a, 0.213, 0.0)
        u = polar(r, (a + b) * 0.5, 0.473, 0.0)
        v = polar(r, b, 0.911, 0.0)
        q.cable((p, u, v), 0.024, q.bronze, 5)


def apron(q):
    a, b = TOP, 360.0 + EAST
    # A substantial shadow below the rolled brass lip, punctuated by
    # separated curved neon ribbons rather than one level luminous band.
    course(q, 6.616, 6.931, 4.643, 0.513, a, b, 70, q.graphite, 0.066)
    course(q, 6.531, 6.785, 4.747, 0.174, a, b, 70, q.cobalt, 0.031)
    course(q, 6.54, 6.86, 5.132, 0.122, a, b, 70, q.bronze, 0.036)
    course(q, 6.512, 6.687, 4.908, 0.043, a, b, 70, q.brass)
    course(q, 6.534, 6.813, 4.641, 0.064, a, b, 70, q.brass)
    course(q, 6.816, 7.651, 4.696, 0.231, a, b, 70, q.tire, 0.045)
    n = 14
    for i in range(n):
        x = a + (b - a) * i / n
        y = a + (b - a) * (i + 1) / n
        p = spoke(q, x + 0.81, 6.56, 4.856)
        p.box(0.0, 0.0, 0.0, 0.229, 0.169, 0.514, p.graphite, cut=0.017)
        p.box(0.0, 0.083, -0.011, 0.086, 0.028, 0.292, p.brass)
        for r, z, slot in ((6.499, 4.79, q.rose), (6.531, 5.023, q.arc if i % 5 == 1 else q.honey)):
            course(q, r, r + 0.112, z, 0.038, x + 2.31, y - 0.643, 5, slot)
        t = spoke(q, (x + y) * 0.5, 7.232, 4.601)
        t.box(0.0, 0.0, 0.138, 0.883, 0.533, 0.211, t.graphite, cut=0.106)
        t.box(0.0, 0.0, 0.049, 0.754, 0.417, 0.119, t.tire, cut=0.096)
        t.box(0.0, 0.0, 0.0, 0.532, 0.279, 0.031, t.honey if i % 3 else t.arc, cut=0.071, segments=2)
        if i in (1, 5, 9, 12):
            spot(
                t,
                "shade",
                (0.0, 0.0, -0.044),
                (0.491, 0.194),
                1241,
                6.0,
                (ICE, AMBER, PINK, ICE)[(1, 5, 9, 12).index(i)],
            )
        # A bronze web returns into a slab rib.
        t = spoke(q, x + 0.909, 7.247)
        t.box(0.0, -0.206, 4.65, 0.184, 1.372, 0.219, t.slate, cut=0.038)
    for r in (7.421, 8.864):
        course(q, r, r + 0.042, 5.228, 0.019, a, b, 70, q.bronze)
    for i in range(21):
        start = a + (b - a) * i / 21
        p = spoke(q, start + 0.928, 7.265)
        p.box(0.0, 0.0, 5.241, 0.052, 0.228, 0.019, q.brass)
    arc_guard(q, a, b, 6.863, 70, q.honey)


def build(m):
    plate(
        m,
        s.box(-11.748, 1.066, 11.748, 21.725).difference(void()),
        BOTTOM,
        PITCH,
        m.deck,
        m.slate,
        m.tire,
        True,
    )
    m.box(11.874, 10.0, PITCH - 0.161, 0.252, 3.893, 0.322, m.deck, True)
    q = m.moved(y=CY)
    apron(q)
    edge = [
        (-WIDTH, BACK),
        (-WIDTH, UPSTAGE - 0.642),
        (-WIDTH + 0.642, UPSTAGE),
        (WIDTH - 0.642, UPSTAGE),
        (WIDTH, UPSTAGE - 0.642),
        (WIDTH, BACK),
    ]
    # Face each run so the upholstered face remains inside the room
    # and the curb lands on the solid side of the opening.
    for a, b in zip(edge, edge[1:]):
        straight(m, a, b, m.rose)
    # U-shaped guard round the landing and the two edges of its stair well.
    p = spoke(q, TURN, (GAP + LIP) * 0.5, PITCH)
    railing(p.moved(-0.084, yaw=90.0), LIP - GAP + 0.042, 2, m.arc)
    p = spoke(q, TOP, 6.93, PITCH)
    railing(p.moved(0.061, yaw=90.0), 0.417, 1, m.arc)
    arc_guard(q, TURN, TOP, LIP + 0.11, 22, m.arc)
    course(q, LIP - 0.061, LIP + 0.281, 4.647, 0.451, TURN, TOP, 22, m.graphite, 0.041)
    course(q, LIP - 0.083, LIP + 0.072, 4.771, 0.037, TURN, TOP, 22, m.arc)
