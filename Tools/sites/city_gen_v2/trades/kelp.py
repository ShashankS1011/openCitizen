"""Maritime press and living stock nursery, small enough to serve from a boat."""

from .botany import pot, spray
from .details import disc, flask, sweep
from .racks import back, bench, flank, lit_tray, rail, shelf


def kettle(p, trim, skin):
    p.lathe(
        [
            (-0.003, 0.139),
            (0.037, 0.189),
            (0.171, 0.232),
            (0.248, 0.215),
            (0.284, 0.171),
            (0.361, 0.154),
            (0.379, 0.161),
        ],
        skin,
        18,
    )
    p.drum(0.0, 0.0, 0.353, 0.164, 0.164, 0.031, trim, 18)
    p.drum(0.0, 0.0, 0.382, 0.18, 0.18, 0.035, p.enamel, 18)
    disc(p.moved(z=0.395), 0.054, 0.067, trim, 12)
    q = p.elevation()
    sweep(q, ((-0.112, 0.248), (-0.353, 0.201), (-0.264, 0.394), (-0.398, 0.346)), 0.068, trim, steps=8)
    sweep(q, ((0.159, 0.272), (0.422, 0.439), (0.432, 0.063), (0.173, 0.083)), 0.041, p.wood, steps=10)
    sweep(q, ((-0.201, 0.18), (-0.258, 0.748), (0.269, 0.724), (0.189, 0.182)), 0.044, trim)
    for sign in (-1.0, 1.0):
        q.drum(0.198 * sign, 0.19, 0.0, 0.04, 0.04, 0.118, trim, 9)


def column(q, r, h):
    q.drum(0.0, 0.0, 0.057, 0.204, 0.204, 0.118, r.frame, 15)
    base = pot(q.moved(z=0.114), 0.217, 0.332, q.enamel, r.trim)
    spray(base, 0.506, 0.291, 9, wet=True)
    q.cable(
        [
            (-0.138, 0.086, 0.116),
            (-0.148, 0.079, 0.274),
            (-0.189, 0.079, 0.296),
            (-0.193, 0.079, h - 0.41),
            (-0.133, 0.079, h - 0.33),
            (0.014, 0.079, h - 0.288),
        ],
        0.056,
        r.trim,
        8,
    )
    p = q.moved(z=h)
    p.lathe([(-0.323, 0.084), (-0.287, 0.191), (-0.188, 0.21), (-0.041, 0.143), (0.0, 0.101)], r.frame, 16)
    p.drum(0.0, 0.0, -0.277, 0.203, 0.203, 0.041, q.jade, 16)
    p.ring(0.0, 0.0, -0.201, 0.229, 0.229, 0.025, 0.044, r.trim, 16)
    spray(p.moved(z=-0.036), 0.373, 0.237, 6, wet=True)
    p.drum(0.0, 0.0, -0.324, 0.072, 0.072, 0.038, q.enamel, 14)
    p.drum(0.0, 0.0, -0.355, 0.049, 0.049, 0.041, q.tire, 11)
    q.solid(0.0, 0.0, 0.49 * h, 0.388, 0.402, h, cut=0.117)


def fit(r):
    q = r.case
    base = lit_tray(q, 1.47, 0.667, r.frame, r.tube)
    for sign in (-1.0, 1.0):
        p = base.moved(0.491 * sign, 0.0, yaw=0.0 if sign < 0.0 else 180.0)
        column(p, r, 1.437 if sign < 0.0 else 1.386)
    kettle(base.moved(y=-0.021, yaw=-6.0), r.trim, q.enamel)
    rail(base, 1.423, 0.772, r.trim, r.tube, 0.092)
    # Three curved blades on the canopy rail, without text.
    for x in (-0.088, 0.0, 0.088):
        sweep(
            r.mark,
            ((x, -0.082), (x - 0.109, -0.002), (x + 0.104, 0.012), (x, 0.084)),
            0.023,
            r.tube,
            0.007,
            9,
        )
    b = bench(r, 0.767, 0.775, 3)
    c = b.moved(0.431, y=-0.117, yaw=13.0)
    kettle(c, r.trim, r.frame)
    for i in range(3):
        h = pot(b.moved(-0.782 + i * 0.308), 0.141, 0.31, b.enamel, r.trim, 11)
        spray(h, 0.59 - 0.084 * i, 0.187, 6, wet=True)
    # A recessed tea wall, its ledges bolted right into the end frame.
    u = flank(r, True, z=1.552)
    u.plate(2.066, 2.636, 0.066, r.wall, 0.104)
    for j, h in enumerate((0.132, 0.726, 1.261)):
        p = shelf(u, 1.888, 0.357, h, r.top, r.trim)
        for i in range(7):
            w = p.moved((i - 3) * 0.252)
            flask(w, 0.309 + 0.039 * ((i + j) % 4), 0.088, b.enamel if i % 3 else r.frame, r.trim, 12)
    left = flank(r, False, z=1.559)
    left.plate(1.677, 1.74, 0.037, r.frame, 0.177, n=4)
    for j in range(2):
        h = shelf(left, 1.52, 0.279, 0.61 * j - 0.683, b.wood, r.trim)
        for i in range(6):
            item = pot(h.moved((i - 2.5) * 0.232), 0.086, 0.154, b.enamel, b.blue, 9)
            spray(item, 0.317, 0.123, 5)
    t = back(r, z=2.334)
    p = shelf(t, 3.19, 0.376, 0.068, r.frame, r.trim)
    for i in range(7):
        h = pot(p.moved((i - 3) * 0.426), 0.179, 0.233, b.slip, r.trim)
        spray(h, 0.43 + 0.103 * (i % 3), 0.217, 8)
    s = r.inlay
    for i in range(6):
        f = s.moved((i - 2.5) * 0.27)
        for sign in (-1.0, 1.0):
            g = f.moved(side=sign)
            sweep(
                g,
                ((0.0, -0.318), (0.17, 0.134), (0.149, 0.171), (0.0, 0.294)),
                0.017,
                r.tube if i % 2 else r.trim,
                0.008,
            )
        f.box(0.0, 0.0, 0.003, 0.017, 0.64, 0.013, r.trim)
    for sign in (-1.0, 1.0):
        p = r.bar.moved(0.083 * sign)
        pot(p, 0.063, 0.106, q.enamel, r.trim, 12)
