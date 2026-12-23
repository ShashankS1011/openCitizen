"""Old cinema archive. Restoration counter with a cutaway projector and lens bench."""

from .details import arc, disc, fans, loop, vent
from .racks import back, bench, flank, lit_tray
from ..tenants50.shop import compact


def reel(f, skin, tube, n=22):
    f.drum(0.0, 0.0, -0.045, 0.272, 0.272, 0.128, f.tire, n)
    loop(f, 0.274, 0.018, 0.052, skin, n)
    loop(f.moved(z=0.034), 0.241, 0.008, 0.019, tube, n)
    disc(f, 0.081, 0.067, skin, 14)
    disc(f.moved(z=0.059), 0.043, 0.023, f.steel, 8)
    for x, y, a in fans(0.161, 6):
        q = f.moved(x, y, 0.024, yaw=a)
        q.box(0.0, 0.0, 0.0, 0.217, 0.053, 0.047, skin, cut=0.017)
        q.drum(0.032, 0.0, 0.021, 0.01, 0.01, 0.017, f.tire, 7)


def lens(f, tube, metal):
    f.lathe([(-0.021, 0.147), (0.043, 0.184), (0.102, 0.153), (0.217, 0.149), (0.267, 0.189)], f.tire, 18)
    for i in range(5):
        f.drum(0.0, 0.0, 0.089 + 0.031 * i, 0.159, 0.159, 0.019, metal if i % 3 else f.graphite, 18)
    loop(f.moved(z=0.251), 0.201, 0.027, 0.041, metal, 19)
    disc(f.moved(z=0.259), 0.154, 0.033, f.cobalt, 22)
    loop(f.moved(z=0.283), 0.142, 0.013, 0.034, tube, 23)
    disc(f.moved(z=0.287), 0.073, 0.031, f.graphite, 18)
    for i in range(6):
        q = f.moved(z=0.306, yaw=i * 60.0)
        q.box(0.045, 0.041, 0.0, 0.116, 0.009, 0.011, f.steel)
    disc(f.moved(z=0.304), 0.05, 0.039, tube, 16)


def project(p, r):
    # A drive shared by a projected front objective and two large reels.
    p.box(0.0, 0.076, 0.294, 0.946, 0.347, 0.621, r.top, cut=0.093, segments=2)
    p.box(0.0, 0.054, 0.63, 1.166, 0.422, 0.171, r.frame, cut=0.071)
    q = p.elevation(0.0, -0.136, 0.414)
    q.plate(1.231, 0.584, 0.146, p.graphite, 0.131, n=4)
    lens(compact(q.moved(0.253, 0.011, 0.124), 0.824), r.tube, r.trim)
    q.drum(0.253, 0.011, 0.154, 0.147, 0.147, 0.428, -1, 13, True)
    vent(q.moved(-0.264, 0.0, 0.141), 0.413, 0.284, 5, p.tire, r.trim, p.steel)
    for side in (-1.0, 1.0):
        a = p.moved(0.322 * side, 0.136)
        a.box(0.0, 0.0, 0.833, 0.119, 0.094, 0.557, r.trim, cut=0.032)
        a.beam((0.0, 0.0, 1.017), (0.0, -0.215, 1.017), 0.074, p.steel, n=8)
        reel(a.elevation(0.0, -0.291, 1.017), r.trim, r.tube)
    p.box(0.0, -0.089, 1.259, 0.654, 0.104, 0.027, p.tire)
    for i in range(10):
        p.box((i - 4.5) * 0.061, -0.137, 1.258, 0.026, 0.019, 0.021, p.steel)
    p.solid(0.0, 0.0, 0.365, 1.193, 0.431, 0.732, cut=0.071)
    for sign in (-1.0, 1.0):
        p.elevation().drum(0.322 * sign, 1.017, 0.107, 0.25, 0.25, 0.156, -1, 14, True)


def fit(r):
    p = lit_tray(r.case, 1.476, 0.712, r.top, r.tube)
    project(p.moved(y=0.119, yaw=-7.0), r)
    for x in (-0.072, 0.072):
        loop(r.mark.moved(x, 0.041), 0.067, 0.026, 0.031, r.tube, 14)
    r.mark.box(0.0, -0.041, 0.014, 0.234, 0.067, 0.043, r.trim)
    b = bench(r, height=0.78, depth=0.811)
    for i in range(3):
        for j in range(2):
            p = b.moved((i - 1) * 0.55, (j - 0.5) * 0.381)
            p.drum(0.0, 0.0, 0.055, 0.157, 0.157, 0.123, r.trim, 16)
            lens(compact(p.moved(z=0.109), 0.789), r.tube if i == 1 else b.arc, r.trim)
    q = flank(r, True, z=2.352)
    q.plate(1.897, 2.119, 0.107, b.indigo, 0.058)
    for i in range(3):
        for j in range(3):
            f = q.moved((i - 1) * 0.589, (j - 1) * 0.644, 0.201)
            reel(f, r.trim, r.tube if i == j else b.steel, 16)
    p = flank(r, False, z=1.663)
    p.plate(1.828, 1.873, 0.088, r.wall, 0.167, n=3)
    for j in range(4):
        for i in range(6):
            f = p.moved((i - 2.5) * 0.273, (j - 1.5) * 0.393, 0.074)
            f.plate(0.24, 0.359, 0.108, b.graphite, 0.021, n=1)
            f.box(0.0, 0.064, 0.106, 0.202, 0.188, 0.025, r.trim if i == j else b.indigo)
            f.box(-0.042, -0.086, 0.111, 0.113, 0.018, 0.035, b.steel)
    # Looping film around the projection room, with physical sprocket holes.
    q = back(r, z=2.857)
    q.plate(3.18, 1.155, 0.083, b.indigo, 0.157, n=5)
    for i in range(5):
        f = q.moved((i - 2) * 0.543, 0.0, 0.08)
        f.box(0.0, 0.0, 0.011, 0.516, 0.746, 0.088, r.frame, cut=0.042)
        f.box(0.0, 0.0, 0.048, 0.453, 0.668, 0.038, b.tire, cut=0.024)
        arc(f, 0.128, b.warm, 0.014, 17.0 * i, 113.0 + 39.0 * i, 15, z=0.07)
        disc(f.moved(x=0.015 * i, y=0.01 * i, z=0.064), 0.024 + 0.013 * i, 0.033, b.warm, 13)
    for sign in (-1.0, 1.0):
        for i in range(24):
            q.box((i - 11.5) * 0.112, sign * 0.449, 0.087, 0.054, 0.08, 0.024, r.trim, cut=0.009)
    p = r.inlay
    for j in range(3):
        loop(p, 0.241 + 0.061 * j, 0.016, 0.016, r.trim, 24)
    for i in range(8):
        q = p.moved(yaw=i * 45.0)
        q.box(0.122, 0.063, 0.007, 0.139, 0.022, 0.017, r.tube)
    for sign in (-1.0, 1.0):
        for i in range(5):
            q = p.moved(sign * (0.429 + 0.098 * i), -0.077 * i)
            q.box(0.0, 0.149, 0.008, 0.053, 0.294, 0.016, r.trim)
            q.box(0.0, 0.337, 0.006, 0.051, 0.042, 0.014, r.tube)
    r.bar.drum(0.0, 0.0, 0.039, 0.081, 0.081, 0.086, b.graphite, 13)
    lens(compact(r.bar.moved(z=0.076), 0.41), r.tube, r.trim)
