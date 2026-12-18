"""Upper dining ledges and the listening bar on the rear promenade."""

from math import sin, cos
from .metal import bend, course, spoke, spot, PINK, AMBER
from .lounge import banquette, pendant, table, velvet
from .service import stool, tap, bottle, rack, till, julep
from .plan import PITCH, CY, LEDGE as INNER, LIFT as RISE, RUN

OUTER = 11.511


def ledge(q, a, b, count, tint):
    """A curved bank of seats, with three shallow steps across its whole arc."""
    n = 4 * count
    course(q, INNER + RUN, OUTER, -0.046, RISE + 0.046, a, b, n, q.wood, body=True)
    bend(
        q,
        [(INNER, -0.059), (INNER, 0.0), (INNER + RUN, RISE), (INNER + RUN, RISE - 0.067)],
        a,
        b,
        n,
        -1,
        body=True,
    )
    for j in range(3):
        r = INNER + j * RUN / 3.0
        h = (j + 0.5) * RISE / 3.0
        course(q, r, r + RUN / 3.0 - 0.003, -0.017, h + 0.017, a, b, n, q.slip)
        course(q, r - 0.014, r + 0.052, h - 0.021, 0.033, a, b, n, q.brass)
        for k in range(count):
            angle = a + (k + 0.5) * (b - a) / count
            course(q, r - 0.02, r + 0.047, h - 0.059, 0.027, angle - 2.04, angle + 2.04, 2, q.honey)
    d = q.moved(z=RISE)
    banquette(d, 11.055, a + 0.66, b - 0.66, n, tint)
    for i in range(count):
        spread = 3.18 if b - a < 20.0 else 4.153
        angle = a + spread + (b - a - 2.0 * spread) * i / (count - 1)
        f = spoke(d, angle, 10.373)
        table(f, 0.423, 3 * i + count, True)
        f = spoke(q, angle, 10.354, 4.84)
        pendant(f, 1.233 + 0.219 * cos(i + count), q.rose if i % 2 else q.honey, AMBER if not i else None)
    # The leading foot curves into a full-depth support. A brass arm and a
    # pair of centreline luminaires provide separation without a blank wall.
    for angle in (a + 0.461, b - 0.461):
        f = spoke(q, angle, 10.414)
        f.box(0.0, 0.0, 0.573, 0.164, 1.961, 0.117, q.bronze, cut=0.041)
        f.box(0.0, -0.873, 2.59, 0.132, 0.197, 4.518, q.slate, cut=0.051)
        f.box(0.0, -0.787, 2.816, 0.081, 0.093, 3.177, q.brass, cut=0.031)
        f.drum(0.0, 0.837, 0.589, 0.094, 0.094, 0.847, q.graphite, 9)
        f.drum(0.0, 0.837, 1.036, 0.086, 0.086, 0.126, q.honey, 10)
        f.solid(0.0, -0.807, 1.628, 0.133, 0.166, 2.693)
    course(q, 11.182, 11.296, 2.131, 0.088, a + 0.12, b - 0.12, n, q.brass)
    course(q, 11.205, 11.289, 2.196, 0.059, a + 0.17, b - 0.17, n, q.rose)
    course(q, 11.218, 11.354, 3.519, 0.097, a, b, n, q.bronze)
    for i in range(2 * count):
        angle = a + (i + 0.5) * (b - a) / (2 * count)
        f = spoke(q, angle, 11.291)
        f.drum(0.0, 0.0, 2.824, 0.054, 0.054, 1.484, q.steel, 8)
        for sign in (-1.0, 1.0):
            h = 0.684 + 0.439 * sin(i * 1.236 + sign)
            f.drum(sign * 0.127, 0.0, 2.171 + h * 0.5, 0.039, 0.039, h, q.arc if i % 3 else q.rose, 7)


def salon(q):
    # The access on the other side of the bar is left open. A free end
    # returns into the high shelf on the back wall.
    a, b = -101.0, 8.0
    for r, u, z, h, slot in (
        (1.819, 2.532, -0.017, 0.939, q.graphite),
        (1.927, 2.661, 0.152, 0.829, q.wine),
        (1.806, 2.673, 0.941, 0.163, q.bronze),
        (1.751, 2.733, 1.063, 0.114, q.wood),
        (2.44, 2.683, 0.31, 0.073, q.brass),
        (2.594, 2.719, 0.821, 0.033, q.arc),
    ):
        course(q, r, u, z, h, a, b, 16, slot, 0.022 if h > 0.071 else 0.0)
    course(q, 1.814, 2.625, -0.004, 1.177, a, b, 12, -1, body=True)
    for j in range(9):
        p = spoke(q, a + (b - a) * j / 8.0, 2.576)
        p.box(0.0, 0.0, 0.594, 0.097, 0.291, 0.867, q.slate, cut=0.036)
        p.box(0.0, -0.151, 0.578, 0.054, 0.041, 0.456, q.brass, cut=0.017)
    for j, angle in enumerate((-81.0, -54.0, -27.0)):
        p = spoke(q, angle, 3.27)
        stool(p.moved(yaw=180.0 + 9.0 * sin(j)), q.hide if j else q.wine)
        bottle(spoke(q, angle, 2.261, 1.176), 2 * j + 1)
        julep(spoke(q, angle + 5.0, 2.501, 1.176), q.orange)
    tap(spoke(q, -68.0, 1.946, 1.176))
    till(spoke(q, -7.0, 2.112, 1.176))
    f = q.moved(0.381, 0.951)
    f.box(0.0, -0.209, 0.587, 2.389, 0.544, 1.18, q.cobalt, cut=0.071)
    f.solid(0.0, -0.273, 1.863, 2.265, 0.441, 3.794)
    rack(f.moved(y=-0.117, z=1.18), 2)
    # A warm reflected ceiling with amber light beneath the shelf.
    course(q, 1.479, 2.388, 3.679, 0.344, a, b, 17, q.slate, 0.081)
    course(q, 2.341, 2.477, 3.66, 0.107, a, b, 17, q.bronze)
    course(q, 2.362, 2.462, 3.819, 0.031, a, b, 17, q.rose)
    for i in range(4):
        f = spoke(q, -93.0 + 31.6 * i, 1.933)
        f.drum(0.0, 0.0, 4.298, 0.088, 0.088, 1.171, q.graphite, 9)
        f.drum(0.0, 0.0, 3.661, 0.166, 0.166, 0.173, q.bronze, 9)
        f.drum(0.0, 0.0, 3.577, 0.149, 0.149, 0.039, q.warm, 11)
        if i == 1:
            spot(f, "serving", (0.0, 0.0, 3.503), (0.297, 0.273), 1279, 4.61, AMBER)
    f = q.moved(-1.027, -0.356, yaw=90.0)
    f.box(0.0, 0.0, 1.878, 2.016, 0.264, 3.784, q.cobalt, cut=0.097)
    for i in range(5):
        f.box((i - 2) * 0.317, -0.117, 1.909, 0.178, 0.167, 3.213, q.slate, cut=0.055)
        f.box((i - 2) * 0.317, -0.198, 1.853, 0.067, 0.066, 2.777, q.bronze, cut=0.023)
    f.solid(0.0, 0.0, 1.894, 1.997, 0.226, 3.812)


def broadside(p):
    # A carved acoustic panel that faces the stage. The three chords
    # continue around an inlaid elliptical drum at its apex.
    p.box(0.0, 0.0, 2.522, 8.78, 0.168, 4.591, p.slate, cut=0.067)
    p.box(0.0, -0.106, 2.496, 8.371, 0.176, 4.341, p.graphite, cut=0.063)
    for i in range(21):
        f = p.moved(-3.997 + 0.4 * i, -0.192)
        h = 1.314 + 1.097 * cos(0.413 * i + 0.723) ** 2 + 0.918 * (1.0 - abs(i - 10) * 0.1)
        f.box(0.0, 0.0, 2.521, 0.191, 0.217, h, p.bronze, cut=0.064)
        f.box(0.0, -0.113, 2.542, 0.067, 0.074, h - 0.263, p.rose if i % 3 else p.honey)
    for j in range(2):
        for sign in (-1.0, 1.0):
            p.cable(
                [
                    (
                        -4.193 + i * 0.262,
                        -0.276,
                        2.553 + sign * (1.706 - 0.171 * j + 0.291 * sin(i * 0.301 + j * 0.359)),
                    )
                    for i in range(33)
                ],
                0.067,
                p.bronze if j else p.arc,
                6,
            )
    for sign in (-1.0, 1.0):
        p.box(4.146 * sign, -0.211, 2.519, 0.111, 0.239, 4.089, p.bronze, cut=0.039)
    q = p.elevation(0.0, -0.253, 2.489)
    q.drum(0.0, 0.0, 0.0, 1.207, 1.207, 0.137, p.tire, 24)
    for j in range(4):
        r = 1.17 - j * 0.217
        course(
            q,
            r - 0.084,
            r,
            0.048,
            0.114,
            j * 104.0,
            j * 104.0 + 306.0,
            24,
            (p.brass, p.honey, p.rose, p.steel)[j],
        )
    q.drum(0.0, 0.0, 0.091, 0.277, 0.277, 0.204, p.cobalt, 16)
    q.drum(0.0, 0.0, 0.196, 0.118, 0.118, 0.052, p.honey, 13)
    for i in range(3):
        a = p.moved((i - 1) * 3.153, -0.354, 4.727)
        a.box(0.0, 0.0, 0.0, 1.249, 0.782, 0.359, p.graphite, cut=0.124)
        a.box(0.0, 0.0, -0.173, 0.917, 0.376, 0.093, p.rose, cut=0.079)
        if i == 1:
            a.fixture("plenum", (0.0, -0.079, -0.286), (0.0, -0.461, -1.0), (0.691, 0.279), 2584, 7.41, PINK)


def curtain(m):
    # The high ribbon of folded fabric breaks off at the rear entrance.
    # The clear walkway behind the stage has low built-in acoustic lamp niches.
    for j in range(6):
        a = m.moved((j - 2.5) * 2.177, 21.594, PITCH)
        a.box(0.0, 0.0, 2.311, 2.119, 0.314, 4.703, m.cobalt, cut=0.117)
        a.box(0.0, -0.157, 0.201, 2.173, 0.253, 0.407, m.graphite, cut=0.071)
        a.box(0.0, -0.147, 4.319, 2.179, 0.33, 0.784, m.graphite, cut=0.079)
        a.box(0.0, -0.281, 4.041, 1.873, 0.132, 0.093, m.honey)
        velvet(a.moved(0.0, -0.189, 0.361), 1.753, 3.619, m.wine if j % 2 else m.indigo, 7, j * 0.874)
        a.box(0.936, -0.156, 2.189, 0.143, 0.174, 3.961, m.bronze, cut=0.037)
        a.box(0.944, -0.227, 2.11, 0.071, 0.046, 2.436, m.rose)
    # Behind the tall resonator, an array of isolated service strips.
    for j in range(8):
        a = m.moved((j - 3.5) * 0.699, 19.23, PITCH, yaw=180.0)
        a.box(0.0, 0.0, 2.326, 0.604, 0.287, 4.496, m.slate, cut=0.037)
        a.box(0.0, -0.119, 2.327, 0.344, 0.103, 4.431, m.graphite, cut=0.032)
        a.box(0.0, -0.161, 2.324, 0.126, 0.079, 2.891, m.bronze)


def build(m):
    q = m.moved(y=CY, z=PITCH)
    ledge(q, 213.0, 230.833, 2, m.wine)
    ledge(q, 309.751, 342.0, 3, m.indigo)
    ledge(q, 15.32, 41.771, 2, m.wine)
    salon(m.moved(-10.184, 20.581, PITCH))
    broadside(m.moved(y=1.176, z=PITCH, yaw=180.0))
    curtain(m)
    f = m.moved(9.113, 19.253, PITCH, yaw=-23.0)
    banquette(f, 1.62, 6.0, 174.0, 9, m.indigo)
    table(f.moved(y=0.412), 0.593, 1)
    pendant(f.moved(y=0.411, z=4.819), 1.817, m.honey, AMBER)
