"""Heat recovery, two domestic drums and a rail of half-dry shirts."""

from math import sin, cos
from ..mounted.sewn import fold
from .craft import hand, spot, MIST, PEARL, handle, button
from .textiles import hanging
from .plan import FLOOR


def jersey(p, tint, trim, j):
    # A hooked metal hanger passes through the collar. Rows follow the
    # shoulder seam. Cuffs fall outside the vertical side seams.
    p.cable(
        [(-0.353, 0.0, -0.244), (0.0, 0.0, -0.078), (0.348, 0.0, -0.244), (-0.353, 0.0, -0.244)],
        0.021,
        p.timber,
        5,
    )
    p.cable(
        [(0.0, 0.0, -0.101), (0.0, 0.0, 0.063), (0.0, 0.072, 0.087), (0.0, 0.081, -0.01)], 0.022, p.bronze, 6
    )
    q = p.elevation(0.0, 0.0, -0.124)
    rows = []
    for k, (span, start, rise, depth) in enumerate(
        (
            (0.323, -0.914, 0.013, 0.029),
            (0.31, -0.871, 0.013, 0.037),
            (0.271, -0.734, -0.027, 0.044),
            (0.281, -0.422, 0.079, 0.042),
            (0.287, -0.249, 0.028, 0.067),
            (0.281, -0.049, 0.117, 0.056),
            (0.123, 0.026, 0.014, 0.049),
        )
    ):
        line = []
        for i in range(13):
            t = i / 6.0 - 1.0
            x = t * span + 0.027 * sin(0.624 * k + j * 1.23)
            y = start - rise * t * t + 0.017 * sin(3.14159 * t + 1.184)
            z = 0.029 * cos(11.0 * t + j * 4.16 + 0.326 * k) + depth
            line.append((x, y, z))
        rows.append(line)
    back = [[(x, y, z - 0.116) for x, y, z in line] for line in rows]
    for k in range(len(rows) - 1):
        for i in range(12):

            def patch(a):
                return [a[k][i], a[k][i + 1], a[k + 1][i + 1], a[k + 1][i]]

            q.face(patch(rows), trim if k == 0 else tint)
            q.face(patch(back)[::-1], trim if k == 0 else tint)

    def border(g):
        return g[0][:-1] + [row[-1] for row in g[:-1]] + g[-1][:0:-1] + [row[0] for row in g[:0:-1]]

    q.band(border(back), border(rows), tint)
    for i in (-1.0, 1.0):
        a = (0.238 * i, 0.0, -0.271)
        b = (0.417 * i, 0.016, -0.58 + 0.057 * i)
        axis = p.along(a, b)
        axis.taper(
            0.0, 0.0, 0.0, 0.26, 0.166, 0.069, [(-0.044, 0.027), (0.046, 0.0), (0.327, 0.019)], tint, n=2
        )
        axis.box(0.0, 0.0, 0.319, 0.227, 0.139, 0.054, trim, cut=0.046)
    p.ring(0.0, 0.0, -0.101, 0.131, 0.084, 0.034, 0.071, trim, 11)


def hamper(p, night):
    # The lower coil narrows towards the foot. Loops cover an actual
    # tapered basket. Supper linen waits on the rim.
    base = p.timber if not night else p.blue
    p.taper(0.0, 0.0, 0.0, 0.717, 0.628, 0.086, [(-0.004, 0.093), (0.431, 0.017), (0.496, 0.0)], base)
    for i in range(5):
        z = 0.079 + 0.084 * i
        p.rim(0.0, 0.0, z, 0.57 + 0.155 * z * 2.0, 0.484 + 0.152 * z * 2.0, 0.037, 0.073, 0.027, p.bronze, 1)
    for i in range(6):
        p.beam(((i - 2.5) * 0.079, -0.215, 0.011), ((i - 2.5) * 0.106, -0.316, 0.456), 0.039, p.linen)
    p.rim(0.0, 0.0, 0.459, 0.743, 0.647, 0.044, 0.082, 0.061, p.wood, 2)
    slot = p.wine if night else p.fabric
    fold(p.moved(-0.061, 0.011, 0.489, yaw=-6.0), 0.528, 0.422, slot, p.bronze)
    hanging(p.moved(0.147, -0.29, 0.542), 0.269, 0.307, p.linen, slot, 0.51, 0.026, 3, 9, 0.031)


def washer(p, j, night):
    panel, wood, tint, wick = hand(p, night)
    p.taper(
        0.0,
        0.0,
        0.0,
        1.049,
        1.033,
        0.081,
        [(0.0, 0.047), (0.064, 0.0), (1.142, 0.0), (1.192, 0.037)],
        panel,
        n=2,
    )
    p.box(0.0, -0.037, 0.093, 1.064, 1.013, 0.138, p.graphite, cut=0.063)
    a = p.elevation(0.0, -0.507, 0.553)
    a.drum(0.0, 0.0, 0.033, 0.438, 0.438, 0.091, p.tire, 17)
    a.drum(0.0, 0.0, 0.079, 0.397, 0.397, 0.089, p.slate, 17)
    a.ring(0.0, 0.0, 0.129, 0.363, 0.363, 0.067, 0.108, p.steel, 17)
    a.drum(0.0, 0.0, 0.137, 0.307, 0.307, 0.084, p.graphite, 15)
    for i in range(8):
        f = a.moved(yaw=i * 45.0 + j * 11.0)
        f.box(0.184, 0.0, 0.177, 0.189, 0.041, 0.041, p.slate, cut=0.014)
        if i % 2 == 0:
            button(f.moved(0.402, 0.0, 0.086), 0.022, p.bronze)
    a.ring(0.0, 0.0, 0.196, 0.257, 0.257, 0.031, 0.068, p.bronze, 17)
    a.drum(0.0, 0.0, 0.217, 0.096, 0.096, 0.083, p.blue if j else p.wine, 11)
    for sign in (-1.0, 1.0):
        a.box(0.324 * sign, 0.0, 0.179, 0.108, 0.263, 0.091, p.tire, cut=0.036)
        a.box(0.324 * sign, 0.0, 0.209, 0.041, 0.116, 0.053, tint)
    g = p.elevation(0.0, -0.514, 1.069)
    g.plate(0.971, 0.151, 0.064, p.slate, 0.033, 0.014, n=1)
    g.box(-0.101, 0.0, 0.061, 0.374, 0.112, 0.033, p.tire)
    for i in range(5):
        g.box(-0.248 + 0.064 * i, 0.0, 0.081, 0.037, 0.061, 0.014, p.jade if i < 2 + j else p.steel)
    for k in (-0.379, 0.213, 0.364):
        g.drum(k, 0.0, 0.061, 0.059, 0.059, 0.073, p.bronze, 8)
        g.box(k, 0.021, 0.097, 0.017, 0.043, 0.019, p.linen)


def unit(p, night):
    panel, wood, tint, wick = hand(p, night)
    p.solid(0.0, 0.039, 1.553, 2.271, 1.281, 3.09)
    for i in range(2):
        f = p.moved((i - 0.5) * 1.134)
        washer(f, i, night)
        washer(f.moved(z=1.187), 1 - i, night)
    p.box(0.0, 0.0, 2.398, 2.389, 1.156, 0.164, p.slate, cut=0.067)
    p.box(0.0, -0.561, 2.403, 2.303, 0.109, 0.081, p.bronze, cut=0.018)
    for j in range(4):
        f = p.moved((j - 1.5) * 0.548, 0.096, 2.473)
        f.drum(0.0, 0.0, 0.519, 0.218, 0.218, 1.056, p.tire, 10)
        f.drum(0.0, 0.0, 0.551, 0.224, 0.224, 0.773, p.steel, 10)
        for h in (0.167, 0.891):
            f.ring(0.0, 0.0, h, 0.237, 0.237, 0.051, 0.071, p.bronze, 10)
        f.box(0.0, -0.216, 0.513, 0.227, 0.073, 0.363, p.slate, cut=0.027)
        f.box(0.0, -0.251, 0.541, 0.143, 0.04, 0.121, tint)
        f.cable(
            [
                (0.0, 0.0, 0.997),
                (0.0, 0.0, 1.189),
                (-0.109, 0.0, 1.277),
                (-0.183, 0.0, 1.419),
                (-0.183, 0.0, 2.277),
            ],
            0.103,
            p.graphite,
            8,
        )
        f.drum(-0.183, 0.0, 1.86, 0.073, 0.073, 0.156, tint, 8)
    f = p.moved(y=0.334, z=3.442)
    f.box(0.0, 0.0, 0.0, 2.341, 0.389, 1.217, wood, cut=0.057)
    p.box(0.0, -0.221, 3.713, 2.279, 0.677, 0.291, p.graphite, cut=0.069)
    p.box(0.0, -0.417, 3.576, 1.872, 0.261, 0.094, p.white)
    spot(p, "task", (0.0, -0.467, 3.451), (0.866, 0.161), 1283, 6.16, MIST if night else PEARL)


def clothesrail(p, night):
    panel, wood, tint, wick = hand(p, night)
    p.solid(0.0, 0.0, 0.479, 2.361, 1.007, 0.981)
    p.box(0.0, 0.0, 0.433, 2.373, 0.907, 0.841, p.graphite, cut=0.033)
    p.box(0.0, -0.019, 0.902, 2.481, 0.971, 0.126, wood, cut=0.044)
    for j in range(2):
        f = p.elevation((j - 0.5) * 1.174, -0.447, 0.457)
        f.plate(1.082, 0.707, 0.054, panel, 0.067, n=1)
        f.banding(0.961, 0.589, 0.036, 0.061, p.bronze, 0.083, n=1)
        handle(f.moved(y=0.138, z=0.053), 0.369)
        for k in range(3):
            f.box(0.0, -0.086 - 0.061 * k, 0.067, 0.619, 0.034, 0.041, p.tire)
    p.box(0.0, 0.413, 2.179, 2.451, 0.157, 2.531, p.slate)
    for j in range(5):
        p.box((j - 2) * 0.473, 0.331, 2.117, 0.437, 0.116, 2.246, p.cobalt if not j % 2 else p.graphite)
    p.beam((-1.195, -0.191, 2.806), (1.206, -0.191, 2.806), 0.058, p.steel, n=8)
    for i in (-1.0, 1.0):
        f = p.moved(1.143 * i, 0.096)
        f.box(0.0, 0.0, 2.816, 0.117, 0.696, 0.173, p.bronze, cut=0.026)
        f.drum(0.0, 0.046, 2.326, 0.059, 0.059, 2.857, p.tire, 8)
    p.box(0.0, 0.0, 3.268, 2.493, 0.813, 0.184, wood, cut=0.061)
    p.box(0.0, -0.041, 3.181, 1.95, 0.257, 0.071, p.warm, cut=0.032)
    for j in range(2):
        f = p.moved(-0.791 + j * 0.812, -0.23, 2.806, yaw=19.0 + j * 6.0)
        jersey(f, (p.wine if night else p.fabric) if j else p.linen, p.hide, j)
    hanging(p.moved(0.697, -0.219, 2.803), 0.537, 0.924, p.indigo, p.orange, 0.78, 0.071, 4, 14, 0.059, True)
    hamper(p.moved(0.591, -0.027, 0.964), night)
    for i in range(3):
        f = p.moved(-0.643 + 0.022 * i, 0.0, 0.964 + 0.089 * i, yaw=3.4 - 2.6 * i)
        fold(f, 0.631, 0.521, (p.blue, p.timber, p.linen)[i], p.bronze)
    for i in range(3):
        f = p.moved((i - 1) * 0.786, 0.016, 3.336)
        f.box(0.0, 0.0, 0.397, 0.744, 0.692, 0.794, panel, cut=0.069)
        f.box(0.0, -0.338, 0.297, 0.493, 0.071, 0.142, p.graphite, cut=0.027)
        f.box(0.0, -0.379, 0.289, 0.267, 0.044, 0.071, tint)
        f.rim(0.0, 0.0, 0.626, 0.774, 0.73, 0.081, 0.074, 0.064, p.slate, 2)


def build(m, night):
    f = m.moved(side=-1.0 if night else 1.0).moved(5.669, 5.532, FLOOR, yaw=-90.0)
    unit(f.moved(-1.179, -0.503), night)
    clothesrail(f.moved(1.259, -0.414), night)
