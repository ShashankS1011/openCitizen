"""A port gantry repair shop. The bench and window crane share a service tool."""

from math import atan2, degrees, hypot
from ..tenants50.shop import compact
from .details import bolts, disc, fans, loop, sweep, toggle, tube, vent
from .racks import back, bench, flank, lit_tray


def gear(q, r, skin, n=13):
    loop(q, 0.821 * r, 0.244 * r, 0.131 * r, skin, n * 2)
    loop(q.moved(z=0.011 * r), 0.661 * r, 0.071 * r, 0.167 * r, q.tire, n * 2)
    for x, y, a in fans(0.831 * r, n):
        q.moved(x, y, yaw=a).box(0.0, 0.0, r * 0.051, 0.247 * r, 0.222 * r, r * 0.114, skin)
    disc(q, 0.226 * r, 0.238 * r, skin, n)
    for i in range(5):
        q.moved(yaw=i * 72.0).box(r * 0.393, 0.0, 0.063 * r, 0.538 * r, 0.089 * r, 0.102 * r, q.graphite)


def bearing(p, r, case, hue):
    p.drum(0.0, 0.0, 0.0, r, r, 1.92 * r, case, 18)
    for side in (-1.0, 1.0):
        f = p.pitched(90.0 - side * 90.0).moved(z=r * 0.92)
        loop(f, r * 0.877, r * 0.184, r * 0.306, f.tire, 18)
        loop(f.moved(z=0.021 * r), r * 0.667, 0.113 * r, 0.173 * r, hue, 18)
        disc(f, r * 0.451, r * 0.338, p.steel, 12)
        bolts(f.moved(z=0.283 * r), 0.769 * r, 7, 0.071 * r)


def arm(p, skin, trim, hue):
    p.lathe([(-0.003, 0.271), (0.052, 0.294), (0.081, 0.297), (0.19, 0.227), (0.21, 0.183)], skin, 16)
    p.drum(0.0, 0.0, 0.206, 0.239, 0.239, 0.059, trim, 16)
    p.box(0.0, 0.0, 0.296, 0.259, 0.291, 0.207, p.graphite, cut=0.045)
    q = p.elevation()
    points = ((0.0, 0.378), (-0.184, 1.061), (0.533, 1.364), (0.79, 0.884))
    for i, (x, y) in enumerate(points):
        bearing(q.moved(x, y), 0.171 - 0.023 * i, skin if i else trim, hue)
    for i, ((ax, ay), (bx, by)) in enumerate(zip(points, points[1:])):
        delta = hypot(bx - ax, by - ay)
        f = q.moved(ax, ay, yaw=degrees(atan2(by - ay, bx - ax)))
        for sign in (-1.0, 1.0):
            g = f.moved(z=sign * 0.108)
            g.box(delta * 0.5, 0.0, 0.0, delta - 0.13, 0.169, 0.07, trim, cut=0.044)
            g.box(delta * 0.5, 0.025, sign * 0.036, delta - 0.248, 0.038, 0.02, p.tire, cut=0.016)
        f.box(0.5 * delta, 0.0, 0.0, delta - 0.074, 0.074, 0.157, skin, cut=0.022)
        f.beam((0.069, 0.118, 0.0), (delta * 0.682, 0.118, 0.0), 0.081, p.graphite, n=8)
        f.beam((delta * 0.67, 0.118, 0.0), (delta - 0.064, 0.118, 0.0), 0.044, p.steel, n=8)
        sweep(
            f,
            ((0.039, -0.041), (0.027, -0.196), (0.937 * delta, -0.198), (delta - 0.039, -0.04)),
            0.027,
            p.tire,
        )
    hand = q.moved(*points[-1])
    hand.box(0.0, -0.108, 0.0, 0.193, 0.094, 0.127, p.tire, cut=0.023)
    for side in (-1.0, 1.0):
        t = hand.moved(side=side)
        t.beam((0.07, -0.124, 0.0), (0.149, -0.216, 0.0), 0.043, p.steel, 0.084)
        t.beam((0.149, -0.216, 0.0), (0.071, -0.309, 0.0), 0.031, trim, 0.069)
    gear(hand.moved(0.0, -0.327, 0.0), 0.119, p.steel)
    p.solid(0.172, 0.0, 0.461, 0.779, 0.441, 0.923, cut=0.104)
    p.solid(0.256, 0.0, 1.103, 1.10, 0.311, 0.524, cut=0.063)


def fit(r):
    b = lit_tray(r.case, 1.519, 0.676, r.frame, r.tube)
    arm(b.moved(-0.294), r.frame, r.trim, r.tube)
    b.box(0.413, 0.0, 0.093, 0.518, 0.418, 0.193, b.tire, cut=0.057)
    b.box(0.413, 0.0, 0.202, 0.455, 0.347, 0.051, r.trim, cut=0.039)
    for i in range(4):
        b.drum(0.413, 0.0, 0.241 + 0.043 * i, 0.125, 0.125, 0.049, b.steel, 10)
    gear(r.mark, 0.119, r.trim)
    p = bench(r, 0.72, 0.803)
    arm(compact(p.moved(0.212, yaw=-12.0), 0.878), b.steel, r.frame, b.arc)
    for i in range(2):
        for j in range(2):
            q = p.moved(-0.812 + i * 0.319, 0.177 - j * 0.376)
            q.lathe([(-0.003, 0.121), (0.177, 0.132), (0.204, 0.097), (0.298, 0.097)], b.tire, 11)
            gear(q.moved(z=0.272), 0.156, r.trim if i + j == 1 else b.steel)
    f = flank(r, True, z=2.673)
    f.plate(1.934, 1.36, 0.121, r.frame, 0.111)
    for i in range(7):
        q = f.moved((i - 3) * 0.244, 0.077, 0.123)
        q.drum(0.0, 0.416, 0.017, 0.022, 0.022, 0.128, b.steel, 7)
        loop(q.moved(y=0.353, z=0.043), 0.092, 0.029, 0.047, b.steel, 10)
        height = 0.774 - 0.123 * (i % 4)
        q.box(0.0, 0.31 - height * 0.5, 0.063, 0.083, height, 0.044, r.trim, cut=0.024)
        q.box(0.0, 0.212 - height, 0.067, 0.036, 0.312, 0.063, b.steel)
    f = flank(r, False, z=1.792)
    for i in range(3):
        p = f.moved(0.585 * (i - 1), 0.0)
        p.plate(0.547, 1.611, 0.143, b.tire, 0.042)
        vent(p.moved(y=0.496, z=0.139), 0.46, 0.43, 6, b.graphite, b.steel)
        for j in range(5):
            u = p.moved(y=0.107 - j * 0.179, z=0.114)
            u.box(0.0, 0.0, 0.04, 0.451, 0.161, 0.147, r.frame, cut=0.036)
            u.box(-0.074, 0.0, 0.117, 0.138, 0.044, 0.036, r.trim)
            toggle(u.moved(x=0.129, z=0.108), 0.051, b.steel, b.arc)
    f = back(r, z=2.858)
    f.plate(3.52, 1.30, 0.129, b.graphite, 0.087)
    for i in range(5):
        c = f.moved((i - 2) * 0.682, 0.119 * (-1) ** i, 0.128)
        gear(c, 0.349, b.steel if i % 2 else r.trim, 15)
        bolts(c.moved(z=0.075), 0.043, 5, 0.009, slot=b.tire)
    # The diagram in the back is the actual pose of the working arm.
    for i in (-1.0, 1.0):
        p = r.inlay.moved(i * 0.412, -0.001, side=i)
        pts = ((-0.227, -0.279), (-0.294, 0.072), (0.126, 0.317), (0.293, 0.046))
        tube(p, pts, 0.03, r.trim, 0.003)
        for x, y in pts:
            loop(p.moved(x, y), 0.066, 0.019, 0.011, r.lens, 13)
        p.box(0.0, -0.323, 0.006, 0.663, 0.047, 0.017, b.steel)
    for j in range(3):
        r.bar.drum(0.0, 0.0, 0.007 + 0.0165 * j, 0.082, 0.082, 0.0165, b.steel, 10)
    gear(r.bar.moved(z=0.047), 0.09, r.trim, 11)
