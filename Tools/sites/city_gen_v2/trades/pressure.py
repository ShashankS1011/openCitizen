"""Short-range jetpack outfitter. Bell modules, back harness and rebuild bench."""

from .details import bolts, disc, loop, sweep, toggle, tube, vent
from .racks import back, bench, flank, lit_tray
from ..tenants50.shop import needle


def bell(q, skin):
    # Open nozzle, flared throat and inner injector. The annular shell
    # turns back on itself around the mouth instead of capping the exhaust.
    q.lathe(
        [
            (0.456, 0.118),
            (0.211, 0.098),
            (0.037, 0.176),
            (0.0, 0.15),
            (0.164, 0.077),
            (0.292, 0.052),
            (0.443, 0.069),
            (0.456, 0.118),
        ][::-1],
        q.steel,
        16,
        False,
    )
    q.drum(0.0, 0.0, 0.311, 0.071, 0.071, 0.039, q.tire, 16)
    q.drum(0.0, 0.0, 0.258, 0.101, 0.101, 0.024, q.arc, 16)
    q.drum(0.0, 0.0, 0.384, 0.125, 0.125, 0.127, skin, 16)
    for i in range(10):
        f = q.moved(yaw=36.0 * i)
        f.beam((0.166, 0.0, 0.023), (0.094, 0.0, 0.218), 0.033, q.graphite, 0.057)
    q.lathe([(0.396, 0.141), (0.477, 0.172), (0.622, 0.151), (0.783, 0.144), (0.861, 0.063)], skin, 15)
    for h in (0.463, 0.525):
        q.drum(0.0, 0.0, h, 0.176, 0.176, 0.027, q.hull, 15)
    q.drum(0.0, 0.0, 0.854, 0.072, 0.072, 0.074, q.steel, 14)


def pack(p, r):
    p.lathe([(-0.004, 0.351), (0.039, 0.362), (0.087, 0.316), (0.106, 0.167)], r.frame, 18)
    p.drum(0.0, 0.0, 0.289, 0.059, 0.059, 0.414, p.steel, 11)
    q = p.elevation(0.0, 0.011, 0.849)
    q.box(0.0, 0.0, 0.0, 0.506, 1.01, 0.379, r.frame, cut=0.122, segments=3)
    q.plate(0.369, 0.871, 0.244, r.top, 0.129)
    q.box(0.0, 0.021, 0.238, 0.257, 0.747, 0.093, r.trim, cut=0.053, segments=2)
    vent(q.moved(0.0, 0.227, 0.277), 0.214, 0.248, 5, p.steel, p.graphite, r.tube)
    for sign in (-1.0, 1.0):
        f = p.moved(side=sign)
        b = f.moved(0.513, -0.02, 0.143).elevation().moved(yaw=12.0).pitched(-90.0)
        bell(b, r.frame)
        f.box(0.288, 0.036, 0.799, 0.313, 0.237, 0.341, p.graphite, cut=0.045)
        f.box(0.362, 0.025, 0.868, 0.348, 0.256, 0.071, r.trim, cut=0.029)
        g = q.moved(side=sign)
        g.box(0.179, 0.01, 0.217, 0.065, 0.831, 0.067, p.graphite)
        g.box(0.182, -0.118, 0.247, 0.07, 0.292, 0.042, r.tube)
        g.box(0.183, -0.317, 0.237, 0.079, 0.074, 0.078, p.red)
        # A load strap returns from the open material edge to the hard shell.
        sweep(g, ((0.19, 0.318), (0.586, 0.934), (0.412, 0.205), (0.288, 0.14)), 0.075, p.tire, -0.078)
        sweep(g, ((0.154, 0.481), (0.413, 0.733), (0.549, 0.489), (0.442, 0.318)), 0.042, p.steel, 0.118)
        g.beam((0.176, -0.441, 0.0), (0.423, -0.316, 0.0), 0.049, r.trim, 0.112)
        g.drum(0.264, -0.41, 0.013, 0.074, 0.074, 0.233, r.frame, 12)
        g.drum(0.264, -0.41, 0.139, 0.047, 0.047, 0.04, r.lens, 9)
    disc(q.moved(y=-0.061, z=0.264), 0.101, 0.073, p.graphite, 13)
    bolts(q.moved(y=-0.061, z=0.333), 0.072, 6, 0.012)
    loop(q.moved(y=-0.061, z=0.334), 0.052, 0.016, 0.02, r.tube, 16)
    p.solid(0.0, 0.003, 0.696, 0.562, 0.433, 1.387, cut=0.071)
    for sign in (-1.0, 1.0):
        p.solid(0.467 * sign, 0.0, 0.649, 0.297, 0.291, 0.846, cut=0.061)


def fit(r):
    p = lit_tray(r.case, 1.515, 0.741, r.wall, r.trim, height=0.134)
    pack(p.moved(y=0.029), r)
    for s in (-1.0, 1.0):
        f = r.mark.moved(side=s)
        tube(f, [(0.0, -0.068), (0.166, 0.077), (0.054, 0.042)], 0.024, r.tube, 0.006)
    p = bench(r, 0.912, 0.732, bays=3)
    # Three nozzles tilted out of their sockets for inspection.
    for i in range(3):
        f = p.moved((i - 1) * 0.614)
        f.drum(0.0, 0.0, 0.047, 0.229, 0.229, 0.099, r.top, 14)
        f.box(0.0, 0.133, 0.33, 0.117, 0.118, 0.601, p.steel, cut=0.036)
        bell(f.moved(y=-0.158, z=0.345).pitched(-31.0), p.red if i == 0 else r.frame)
        f.beam((-0.195, -0.163, 0.031), (-0.195, 0.106, 0.49), 0.029, p.steel, n=7)
        f.box(0.0, 0.114, 0.488, 0.416, 0.058, 0.073, r.trim, cut=0.025)
    f = flank(r, True, z=2.524)
    f.plate(1.954, 1.467, 0.119, p.graphite, 0.174)
    for i in range(4):
        g = f.moved((i - 1.5) * 0.448, 0.136, 0.117)
        g.plate(0.381, 1.012, 0.128, p.cobalt, 0.041)
        h = g.moved(y=0.263, z=0.114)
        needle(h, 0.142, 152.0 - 40.0 * i, p.steel, p.red, p.graphite)
        vent(g.moved(y=-0.211, z=0.124), 0.294, 0.354, 5, p.graphite, r.trim, p.arc)
    q = back(r, z=2.777)
    for i in range(7):
        g = q.moved((i - 3) * 0.456)
        g.plate(0.427, 1.073, 0.184, p.graphite, 0.037)
        for j in range(3):
            h = g.moved((j - 1) * 0.11, 0.0, 0.213)
            h.box(0.0, 0.0, 0.0, 0.067, 0.764, 0.087, p.steel, cut=0.011)
            h.box(0.0, 0.0, 0.042, 0.036, 0.67, 0.019, r.frame)
            h.box(0.0, -0.28 + 0.217 * ((i + j) % 4), 0.054, 0.057, 0.104, 0.047, r.tube)
    q = flank(r, False, z=1.644)
    for i in range(3):
        f = q.moved((i - 1) * 0.619)
        f.plate(0.576, 1.748, 0.074, p.graphite, 0.087)
        g = f.moved(y=0.424, z=0.066)
        needle(g, 0.219, 43.0 + 47.0 * i, p.steel, p.red, p.tire)
        for j in range(3):
            u = f.moved(0.0, 0.019 - 0.306 * j, 0.031)
            u.box(0.0, 0.0, 0.083, 0.423, 0.221, 0.166, r.frame, cut=0.068, segments=2)
            toggle(u.moved(x=0.092, z=0.158), 0.061, r.trim, r.tube, 12)
            u.box(-0.083, -0.011, 0.168, 0.129, 0.029, 0.074, p.steel)
    # Twin landing ellipses and climb ticks in an instrument panel.
    for sign in (-1.0, 1.0):
        f = r.inlay.moved(0.472 * sign)
        for j in range(3):
            loop(f, 0.172 + 0.112 * j, 0.014, 0.012, r.trim, 16, 0.81)
        f.box(0.0, 0.0, 0.004, 0.032, 0.852, 0.015, r.tube)
        f.box(0.0, 0.0, 0.006, 0.856, 0.019, 0.013, r.tube)
    f = r.bar
    f.lathe([(-0.006, 0.06), (0.032, 0.064), (0.076, 0.04), (0.117, 0.043)], p.steel, 11)
    disc(f.moved(z=0.114), 0.04, 0.021, r.tube, 12)
