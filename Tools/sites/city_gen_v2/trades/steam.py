"""A low-gravity coffee bar. Suspended boilers feed a three-station pressure press."""

from .details import arc, flask, sweep, toggle
from .racks import back, bench, flank, lit_tray, shelf
from ..tenants50.shop import needle, compact


def cup(p, skin, trim, full=False):
    p.lathe(
        [
            (-0.002, 0.052),
            (0.018, 0.054),
            (0.041, 0.069),
            (0.107, 0.079),
            (0.113, 0.079),
            (0.113, 0.067),
            (0.051, 0.059),
            (0.029, 0.041),
        ],
        skin,
        13,
    )
    p.ring(0.0, 0.0, 0.093, 0.081, 0.081, 0.006, 0.022, trim, 13)
    arc(p.elevation(0.079, 0.0, 0.068), 0.039, skin, 0.016, -119, 119, 9)
    if full:
        p.drum(0.0, 0.0, 0.096, 0.071, 0.071, 0.019, p.wood, 14)


def pressure(p, skin, trim):
    p.box(0.0, 0.122, 0.473, 1.194, 0.262, 0.893, skin, cut=0.072, segments=3)
    p.box(0.0, -0.028, 0.083, 1.343, 0.577, 0.176, p.graphite, cut=0.069)
    p.box(0.0, -0.109, 0.179, 1.231, 0.314, 0.038, p.steel, cut=0.031)
    for i in range(17):
        p.box(0.068 * (i - 8), -0.126, 0.199, 0.029, 0.223, 0.014, p.tire, cut=0.011)
    for side in (-1.0, 1.0):
        q = p.moved(0.642 * side)
        q.drum(0.0, 0.108, 0.448, 0.079, 0.079, 0.786, p.steel, 14)
        q.drum(0.0, 0.108, 0.573, 0.094, 0.094, 0.157, trim, 14)
        f = q.elevation(0.0, -0.029, 0.971)
        arc(f, 0.126, p.steel, 0.036, -106, 106, 13)
        f.beam((0.0, -0.126, 0.0), (0.0, -0.391, 0.0), 0.053, p.steel, n=9)
        toggle(f, 0.063, trim, p.honey)
    p.taper(
        0.0,
        -0.059,
        0.687,
        1.387,
        0.489,
        0.164,
        [(0.0, 0.031), (0.069, 0.0), (0.333, 0.031), (0.394, 0.137)],
        skin,
    )
    p.box(0.0, -0.059, 0.766, 1.395, 0.496, 0.034, p.steel, cut=0.083)
    for i in range(3):
        q = p.moved((i - 1) * 0.378)
        cup(q.moved(y=-0.15, z=0.203), q.enamel, trim, i == 0)
        q.drum(0.0, -0.157, 0.683, 0.119, 0.119, 0.096, trim, 14)
        q.drum(0.0, -0.157, 0.616, 0.098, 0.098, 0.084, p.tire, 15)
        q.drum(0.0, -0.157, 0.565, 0.029, 0.029, 0.077, p.steel, 10)
        q.beam((0.0, -0.157, 0.617), (-0.107, -0.325, 0.617), 0.044, p.tire, n=8)
        needle(q.elevation(0.0, -0.274, 0.908), 0.108, 34.0 - 47.0 * i, trim, p.red, p.tire, 14)
        q.lathe([(1.019, 0.118), (1.088, 0.109), (1.197, 0.167), (1.382, 0.136), (1.434, 0.076)], trim, 14)
        q.drum(0.0, 0.0, 1.265, 0.169, 0.169, 0.022, p.graphite, 14)
        q.drum(0.0, 0.0, 1.379, 0.144, 0.144, 0.027, p.warm, 14)
        q.drum(0.0, 0.0, 1.431, 0.099, 0.099, 0.041, skin, 12)
        q.drum(0.0, 0.0, 1.464, 0.046, 0.046, 0.066, p.steel, 12)
    p.solid(0.0, 0.115, 0.521, 1.25, 0.242, 1.052, cut=0.066)
    p.solid(0.0, -0.147, 0.843, 1.321, 0.269, 0.397, cut=0.066)
    p.solid(0.0, 0.0, 1.227, 1.022, 0.29, 0.397, cut=0.063)


def fit(r):
    f = lit_tray(r.case, 1.531, 0.719, r.trim, r.tube, height=0.097)
    pressure(f, r.frame, r.trim)
    p = bench(r, height=0.796, depth=0.751, bays=4)
    for i in range(2):
        g = p.moved(x=0.481 * (2 * i - 1))
        pressure(compact(g, 0.578), r.frame if i == 1 else p.cobalt, r.trim)
    # A cup tree descends from each bright rail.
    q = flank(r, z=2.417)
    q.plate(1.927, 1.56, 0.099, r.top, 0.141)
    for i in range(6):
        s = q.moved((i - 2.5) * 0.274, 0.0, 0.069)
        s.box(0.0, 0.0, 0.026, 0.024, 1.396, 0.036, p.steel)
        for j in range(4):
            t = s.moved(0.0, (j - 1.5) * 0.321, 0.151)
            t.drum(0.095, 0.087, -0.024, 0.017, 0.017, 0.281, r.trim, 8)
            cup(t.pitched(-90.0), p.enamel if (i + j) % 2 else r.frame, r.trim)
    f = flank(r, False, z=1.513)
    f.plate(1.696, 2.036, 0.042, p.wood, 0.154)
    for i in range(3):
        bar = shelf(f, 1.51, 0.243, -0.797 + i * 0.558, r.top, r.trim)
        for j in range(6):
            flask(
                bar.moved(x=0.231 * (j - 2.5)),
                0.34 if i == 1 else 0.39,
                0.095,
                [p.enamel, r.frame, p.cobalt][(i + j) % 3],
                r.trim,
                12,
            )
    q = back(r, z=2.682)
    q.plate(3.307, 0.948, 0.088, r.frame, 0.127, n=4)
    for i in range(9):
        f = q.moved((i - 4) * 0.347, z=0.267)
        f.box(0.0, 0.047, -0.111, 0.263, 0.523, 0.217, r.trim, cut=0.091)
        f.lathe([(-0.101, 0.133), (0.069, 0.133), (0.131, 0.112), (0.156, 0.071)], p.enamel, 13)
        f.drum(0.0, 0.0, 0.16, 0.05, 0.05, 0.073, p.tire, 9)
        f.box(0.0, -0.238, -0.114, 0.051, 0.155, 0.063, p.steel)
        f.drum(0.0, -0.306, -0.089, 0.041, 0.041, 0.121, p.steel, 9)
    for i in range(6):
        q = r.inlay.moved((i - 2.5) * 0.29)
        sweep(q, ((0.0, -0.325), (-0.326, -0.124), (0.327, 0.056), (0.0, 0.323)), 0.019, r.trim, 0.007)
    cup(r.bar, p.enamel, r.trim, True)
    for i in range(3):
        q = r.mark.moved(x=(i - 1) * 0.119)
        sweep(q, ((0.0, -0.083), (-0.119, -0.047), (0.125, 0.039), (0.0, 0.079)), 0.029, r.tube, 0.005)
