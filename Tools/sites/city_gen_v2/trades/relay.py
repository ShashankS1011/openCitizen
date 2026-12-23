"""Weather relay instrument exchange, including the articulated receiver mount."""

from .details import arc, disc, fans, loop, sweep, toggle, tube, vent
from .racks import back, bench, flank, lit_tray
from ..tenants50.shop import compact, needle
from math import sin


def dish(f, skin, hue):
    p = f.elevation(0.0, 0.0, 0.847)
    p.drum(0.0, 0.0, -0.019, 0.117, 0.117, 0.419, f.graphite, 12)
    p.drum(0.0, 0.0, -0.161, 0.249, 0.249, 0.119, skin, 15)
    q = p.moved(z=0.073).pitched(-11.0)
    q.lathe(
        [
            (-0.216, 0.097),
            (-0.189, 0.302),
            (-0.148, 0.462),
            (-0.056, 0.609),
            (0.027, 0.682),
            (0.045, 0.663),
            (-0.024, 0.579),
            (-0.112, 0.437),
            (-0.167, 0.247),
            (-0.173, 0.117),
        ],
        f.hull,
        32,
        False,
    )
    loop(q, 0.686, 0.027, 0.077, skin, 36)
    loop(q.moved(z=0.048), 0.671, 0.019, 0.032, hue, 36)
    for x, y, a in fans(0.678, 12):
        f = q.moved(yaw=a)
        f.cable(
            [
                (0.124, 0.0, -0.196),
                (0.311, 0.0, -0.165),
                (0.449, 0.0, -0.132),
                (0.595, 0.0, -0.042),
                (0.676, 0.0, 0.031),
            ],
            0.023,
            skin,
            7,
        )
        f.box(0.679, 0.0, 0.038, 0.048, 0.036, 0.115, f.steel)
        if a % 120 == 0:
            f.beam((0.577, 0.0, -0.023), (0.064, 0.0, 0.289), 0.026, f.graphite, n=7)
    q.drum(0.0, 0.0, 0.146, 0.032, 0.032, 0.334, f.steel, 9)
    q.lathe([(0.165, 0.117), (0.203, 0.13), (0.297, 0.061), (0.346, 0.053)], skin, 13)
    q.drum(0.0, 0.0, 0.229, 0.118, 0.118, 0.036, hue, 14)
    for sign in (-1.0, 1.0):
        p.beam((sign * 0.264, -0.838, -0.267), (sign * 0.103, 0.048, -0.131), 0.062, f.steel, 0.135)
        p.box(sign * 0.186, -0.771, -0.156, 0.239, 0.153, 0.387, skin, cut=0.054)
    # The actual occupied gear is a dish on two feet, not a solid box.
    p.drum(0.0, 0.0, -0.046, 0.636, 0.636, 0.14, -1, 20, True)
    p.solid(0.0, -0.123, 0.004, 0.447, 1.411, 0.238, cut=0.076)


def receiver(p, case, trim, lamp):
    p.box(0.0, 0.0, 0.175, 0.701, 0.471, 0.37, case, cut=0.047)
    q = p.elevation(0.0, -0.234, 0.181)
    q.plate(0.63, 0.291, 0.034, p.tire, 0.036)
    q.box(-0.088, 0.0, 0.036, 0.384, 0.186, 0.021, p.cobalt, cut=0.028)
    for i in range(9):
        q.box(-0.243 + i * 0.039, 0.0, 0.052, 0.019, 0.121 - 0.017 * (i % 5), 0.016, lamp if i % 3 else trim)
    toggle(q.moved(0.198, 0.023, 0.025), 0.068, trim, p.honey)
    for sign in (-1.0, 1.0):
        t = p.moved(0.271 * sign, 0.166, 0.319)
        t.drum(0.0, 0.0, 0.139, 0.023, 0.023, 0.269, trim, 8)
        t.drum(0.0, 0.0, 0.361, 0.012, 0.012, 0.267, p.steel, 7)
        t.drum(0.0, 0.0, 0.488, 0.019, 0.019, 0.044, lamp, 7)


def fit(r):
    d = lit_tray(r.case, 1.541, 0.739, r.frame, r.tube)
    dish(d, r.frame, r.tube)
    for i in range(3):
        arc(r.mark, 0.037 + 0.053 * i, r.tube, 0.018, -46.0, 99.0, 10, z=0.005)
    q = bench(r, 0.679, 0.801, bays=3)
    for i in range(2):
        f = q.moved(x=0.44 * (2 * i - 1), yaw=8.0 if i == 0 else -14.0)
        receiver(f, r.frame, r.trim, r.lens)
    f = flank(r, z=2.459)
    f.plate(1.946, 1.508, 0.186, r.frame, 0.171)
    for i in range(2):
        g = f.moved(x=0.462 * (2 * i - 1), z=0.176)
        g.plate(0.869, 1.347, 0.059, q.graphite, 0.062)
        needle(g.moved(y=0.241, z=0.051), 0.333, 117.0 + 34.0 * i, r.trim, q.red, q.tire)
        vent(g.moved(y=-0.379, z=0.05), 0.631, 0.421, 6, q.graphite, r.trim, r.lens)
    p = flank(r, False, z=1.765)
    p.plate(1.64, 1.57, 0.059, r.top, 0.171)
    for i in range(4):
        f = p.moved(y=(i - 1.5) * 0.337, z=0.049)
        f.plate(1.456, 0.316, 0.077, q.graphite, 0.058)
        for j in range(9):
            g = f.moved((j - 4) * 0.148, 0.0, 0.066)
            g.drum(0.0, 0.0, 0.029, 0.044, 0.044, 0.084, r.trim, 10)
            g.drum(0.0, 0.0, 0.089, 0.033, 0.033, 0.046, q.tire, 9)
            g.box(0.0, -0.084, 0.0, 0.019, 0.031, 0.037, r.lens if (i + j) % 4 else r.tube)
        for j in range(3):
            x = 0.148 * (3 * j - 4)
            sweep(
                f,
                ((x, 0.0), (x, -0.129), (x + 0.284, -0.133), (x + 0.296, 0.0)),
                0.028,
                q.red if i % 2 else q.orange,
                0.111,
            )
    p = back(r, z=2.862)
    p.plate(3.413, 1.199, 0.109, r.frame, 0.114)
    p.box(0.0, 0.0, 0.121, 2.914, 0.791, 0.136, q.graphite, cut=0.081)
    for i in range(4):
        g = p.moved(y=(i - 1.5) * 0.139, z=0.197)
        pts = [(j * 0.093, 0.127 * sin(i * 0.752 + j * 0.67)) for j in range(-14, 15)]
        tube(g, pts, 0.017, r.lens if i % 2 else r.tube, 0.0)
    for sign in (-1.0, 1.0):
        for i in range(6):
            toggle(p.moved(sign * 1.533, (i - 2.5) * 0.142, 0.103), 0.047, r.trim, r.tube)
    for x in (-0.369, 0.416):
        p = r.inlay.moved(x)
        for i in range(4):
            arc(p, 0.111 + 0.069 * i, r.lens if i % 2 else q.steel, 0.014, -21.0, 217.0, 21, z=0.004)
        p.beam((0.0, -0.307, 0.0), (0.0, 0.117, 0.0), 0.026, r.trim)
        disc(p, 0.073, 0.012, r.tube, 14)
    receiver(compact(r.bar, 0.32), r.frame, r.trim, r.tube)
