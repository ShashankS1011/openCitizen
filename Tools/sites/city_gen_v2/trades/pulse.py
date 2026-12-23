"""Neon listening rooms. An open shell shows a bass horn and a cutting bench."""

from math import cos, sin, pi
from .details import arc, bolts, fans, loop, toggle
from .racks import bench, lit_tray, flank, back


def cone(q, r, accent, skin, n):
    q.lathe(
        [
            (0.0, r * 0.48),
            (0.091 * r, r * 0.714),
            (0.422 * r, r),
            (0.513 * r, r),
            (0.523 * r, r * 0.904),
            (0.423 * r, r * 0.858),
            (0.269 * r, r * 0.416),
        ],
        q.tire,
        n,
        False,
    )
    q.drum(0.0, 0.0, 0.188 * r, 0.543 * r, 0.543 * r, 0.326 * r, q.graphite, n)
    q.ring(0.0, 0.0, 0.464 * r, 0.985 * r, 0.985 * r, 0.066 * r, 0.153 * r, skin, n)
    q.ring(0.0, 0.0, 0.519 * r, 0.908 * r, 0.908 * r, 0.021 * r, 0.061 * r, accent, n)
    f = q.moved(z=0.337 * r)
    f.lathe(
        [
            (-0.033 * r, 0.419 * r),
            (0.069 * r, 0.404 * r),
            (0.11 * r, 0.326 * r),
            (0.146 * r, 0.213 * r),
            (0.157 * r, 0.094 * r),
        ],
        skin,
        n,
    )
    loop(f.moved(z=0.132 * r), 0.234 * r, 0.045 * r, 0.034 * r, accent, n)
    bolts(q.moved(z=0.531 * r), 0.956 * r, 8, 0.026 * r, slot=q.graphite)


def headset(q, case, accent):
    for sign in (-1.0, 1.0):
        f = q.moved(x=sign * 0.102, yaw=90.0 * sign)
        f.drum(0.0, 0.029, 0.012, 0.053, 0.068, 0.032, case, 10)
        f.elevation().drum(0.0, 0.0, 0.002, 0.087, 0.087, 0.058, q.tire, 16)
        loop(f.elevation().moved(z=0.022), 0.077, 0.012, 0.017, accent, 16)
        f.elevation().drum(0.0, 0.0, 0.026, 0.049, 0.049, 0.042, q.steel, 12)
    arc(q.elevation(), 0.112, case, 0.027, -15, 195, 17, 1.451)


def deck(q):
    q.taper(0.0, 0.0, 0.0, 0.668, 0.63, 0.073, [(-0.004, 0.021), (0.071, 0.0), (0.106, 0.024)], q.graphite)
    for h, r, s in (
        (0.112, 0.229, q.steel),
        (0.129, 0.213, q.tire),
        (0.134, 0.161, q.indigo),
        (0.14, 0.058, q.rose),
    ):
        q.drum(-0.034, 0.018, h, r, r, 0.021, s, 28)
    q.drum(-0.034, 0.018, 0.159, 0.014, 0.014, 0.066, q.steel, 9)
    arm = q.moved(0.217, 0.169, 0.103)
    arm.drum(0.0, 0.0, 0.041, 0.04, 0.04, 0.114, q.tire, 11)
    arm.beam((0.0, 0.0, 0.083), (-0.136, -0.217, 0.074), 0.024, q.steel, n=8)
    arm.box(-0.137, -0.216, 0.062, 0.031, 0.068, 0.048, q.arc)
    toggle(q.moved(-0.242, -0.217, 0.104), 0.04, q.steel, q.rose)


def fit(r):
    q = r.case
    p = lit_tray(q, 1.492, 0.679, r.frame, r.tube)
    p.box(0.0, 0.106, 0.701, 1.373, 0.343, 1.461, r.wall, cut=0.061, segments=2)
    p.solid(0.0, 0.012, 0.709, 1.374, 0.548, 1.482, cut=0.114)
    horn = p.elevation(0.0, -0.038, 0.712)
    cone(horn, 0.651, q.rose, q.cobalt, 36)
    for u, v, a in fans(0.633, 8, 22.5):
        f = horn.moved(u, v, 0.021, yaw=a)
        f.box(0.019, 0.0, 0.082, 0.121, 0.072, 0.264, q.steel, cut=0.026)
    for s in (-1, 1):
        for i in range(4):
            p.box(0.689 * s, 0.034, 0.27 + 0.304 * i, 0.067, 0.314, 0.218, q.graphite, cut=0.022)
            p.box(0.683 * s, -0.12, 0.294 + 0.304 * i, 0.057, 0.042, 0.129, r.lens, cut=0.016)
    # Sound pressure pulses are physically wound filaments, not a text decal.
    for j in range(3):
        arc(r.mark, 0.059 + 0.058 * j, r.tube, 0.019, -42, 42, 8, z=0.004)
    x = bench(r, height=0.991, depth=0.785, bays=2)
    for side in (-1.0, 1.0):
        deck(x.moved(x=0.547 * side))
    mixer = x.moved().pitched(14.0)
    mixer.box(0.0, 0.0, 0.064, 0.311, 0.639, 0.113, x.tire, cut=0.039)
    for i in range(5):
        f = mixer.moved(x=(i - 2) * 0.054, z=0.117)
        f.box(0.0, -0.063, 0.003, 0.017, 0.3, 0.009, r.trim)
        f.box(0.0, -0.13 + 0.039 * (i % 4), 0.012, 0.041, 0.031, 0.031, x.arc if i in (1, 3) else x.steel)
        for j in range(3):
            f.drum(0.0, 0.132 + j * 0.058, 0.017, 0.021, 0.021, 0.042, r.frame if j else r.tube, 9)
    # Indigo wall, open headphones on lit hooks, each headband bears on one pin.
    u = flank(r, z=2.086)
    u.plate(1.986, 1.965, 0.098, q.indigo, 0.126)
    for i in range(4):
        for j in range(3):
            f = u.moved((i - 1.5) * 0.44, (j - 1) * 0.579, 0.093)
            f.box(0.0, 0.131, 0.124, 0.061, 0.028, 0.274, q.steel, cut=0.011)
            headset(f.moved(z=0.191).pitched(-90.0), q.cobalt, q.arc if (i + j) % 2 else q.rose)
    f = flank(r, False, z=1.886)
    for side in (-1.0, 1.0):
        cone(f.moved(0.434 * side, 0.0, -0.005), 0.415, q.arc, q.steel, 23)
    # The ceiling baffle continues over the rear monitor pair.
    p = back(r, z=2.894)
    for i in range(24):
        h = 0.932 + 0.253 * sin(pi * i / 6)
        p.box((i - 11.5) * 0.139, 0.0, 0.055, 0.094, h, 0.157, r.wall if i % 2 else r.frame, cut=0.041)
    for side in (-1.0, 1.0):
        cone(p.moved(0.67 * side, 0.0, 0.108), 0.454, q.rose, q.graphite, 28)
    p = r.inlay
    for i in range(31):
        x = (i - 15) * 0.056
        h = 0.143 + abs(cos(i * 1.981) * sin(0.213 * i)) * 0.663
        p.box(x, 0.0, 0.006, 0.026, h, 0.017, q.arc if (i // 8) % 2 else q.rose)
    p = r.bar
    for j in range(4):
        p.box(0.0, 0.0, 0.012 + j * 0.027, 0.168, 0.156, 0.027, q.indigo if j else r.trim, cut=0.014)
        p.box(0.034, -0.077, 0.019 + j * 0.027, 0.052, 0.007, 0.011, r.tube)
