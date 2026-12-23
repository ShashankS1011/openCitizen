"""Civic jeweller and astronomical clockmaker. Pivoted celestial presentation rings."""

from math import cos, sin, pi
from .details import bolts, disc, fans, loop, tube
from .racks import back, bench, flank, lit_tray
from ..tenants50.shop import needle


def jewel(q, r, body, trim):
    q.lathe([(-0.16 * r, 0.21 * r), (0.379 * r, r), (0.691 * r, r), (0.923 * r, 0.591 * r)], body, 8)
    q.drum(0.0, 0.0, 0.581 * r, 1.019 * r, 1.019 * r, 0.119 * r, trim, 8)


def sphere(p, r, slot, n=14):
    p.lathe([(r * sin(i * pi / 12.0), r * cos(i * pi / 12.0)) for i in range(-5, 6)], slot, n)


def mobile(p, r, hue):
    # Two brass trunnions carry the inclined inner ring. Its third hand
    # is a polished stem running out to the glinting steel moon.
    p.lathe([(-0.004, 0.296), (0.062, 0.324), (0.082, 0.236), (0.131, 0.187), (0.206, 0.141)], r.frame, 20)
    p.drum(0.0, 0.0, 0.122, 0.234, 0.234, 0.045, r.trim, 22)
    p.drum(0.0, 0.0, 0.207, 0.168, 0.168, 0.065, p.graphite, 18)
    centre = p.elevation(0.0, 0.0, 0.862)
    loop(centre.moved(z=-0.032), 0.663, 0.067, 0.082, r.trim, 44)
    loop(centre.moved(z=0.041), 0.647, 0.014, 0.023, hue, 44)
    for x, y, a in fans(0.616, 48):
        d = centre.moved(x, y, z=0.048, yaw=a)
        d.box(0.0, 0.0, 0.002, 0.038, 0.012, 0.016, r.top)
    spine = centre.moved(yaw=36.0)
    spine.beam((-0.631, 0.0, 0.0), (0.631, 0.0, 0.0), 0.031, p.steel, n=9)
    for sign in (-1.0, 1.0):
        pegs = spine.moved(sign * 0.622)
        pegs.drum(0.0, 0.0, 0.022, 0.059, 0.059, 0.172, p.graphite, 12)
        jewel(pegs.moved(z=0.099), 0.045, hue, p.steel)
    axle = spine.pitched(38.0)
    loop(axle.moved(z=-0.027), 0.539, 0.031, 0.063, p.steel, 37)
    axle.beam((0.0, -0.521, 0.0), (0.0, 0.521, 0.0), 0.023, r.trim, n=7)
    inner = axle.moved(yaw=90.0).pitched(-43.0)
    loop(inner.moved(z=-0.016), 0.417, 0.041, 0.048, r.trim, 31)
    loop(inner.moved(z=0.021), 0.403, 0.013, 0.019, hue, 31)
    sphere(centre, 0.169, r.trim, 22)
    sphere(axle.moved(0.379, 0.371), 0.064, p.steel)
    # A shaped arm links this satellite to the actual axle.
    axle.beam((0.0, 0.374, 0.0), (0.379, 0.371, 0.0), 0.018, p.steel, n=6)
    for i in range(3):
        f = inner.moved(yaw=i * 134.0 + 17.0)
        f.beam((0.0, 0.0, 0.0), (0.403, 0.0, 0.0), 0.012, r.trim, n=7)
        sphere(f.moved(x=0.29 + 0.051 * (i % 2)), 0.039 + 0.014 * i, p.cobalt if i else hue)
    p.solid(0.0, 0.0, 0.707, 1.105, 0.214, 1.464, cut=0.069)


def fit(r):
    p = lit_tray(r.case, 1.466, 0.742, r.wall, r.trim, height=0.079)
    mobile(p, r, r.tube)
    loop(r.mark, 0.091, 0.016, 0.036, r.trim, 22)
    disc(r.mark, 0.071, 0.051, r.tube, 12)
    tube(r.mark, [(-0.186, -0.044), (0.186, 0.044)], 0.017, r.trim, 0.044)
    p = bench(r, 0.939, 0.843, 3)
    for i in range(3):
        f = p.moved((i - 1) * 0.617, 0.07)
        f.lathe([(-0.005, 0.196), (0.041, 0.222), (0.081, 0.144), (0.14, 0.15)], r.wall, 16)
        q = f.moved(z=0.101).pitched(29.0)
        needle(q, 0.161, 41.0 * i - 12.0, r.trim, r.frame, p.tire)
        jewel(q.moved(z=0.05), 0.042, r.tube, r.trim)
    q = flank(r, z=2.237)
    q.plate(1.902, 2.324, 0.094, p.cobalt, 0.199, n=5)
    for i in range(3):
        for j in range(3):
            b = q.moved((i - 1) * 0.571, (j - 1) * 0.71, 0.089)
            disc(b, 0.226, 0.038, r.wall, 18)
            loop(b.moved(z=0.034), 0.211, 0.019, 0.059, r.trim, 22)
            for x, y, t in fans(0.153, 5, 42 * i + j * 23):
                jewel(b.moved(x, y, 0.034), 0.047, p.honey if j % 2 else p.jade, r.trim)
            jewel(b.moved(z=0.032), 0.113, p.steel if i == j else r.frame, r.trim)
    q = flank(r, False, z=1.762)
    q.plate(1.531, 1.941, 0.052, r.top, 0.171)
    for x in (-0.42, 0.0, 0.42):
        p = q.moved(x, 0.567, 0.041)
        disc(p, 0.151, 0.039, r.wall, 18)
        needle(p.moved(z=0.029), 0.132, 137.0 + x * 170.0, r.trim, q.cobalt, q.graphite)
        p.box(0.0, -0.571, 0.029, 0.024, 0.849, 0.042, r.trim)
        disc(p.moved(y=-0.996), 0.117, 0.057, r.trim, 18)
        jewel(p.moved(y=-0.996, z=0.046), 0.078, q.cobalt, r.trim)
    q = back(r, z=2.798)
    q.plate(3.453, 1.192, 0.053, r.wall, 0.264, n=5)
    for i in range(5):
        p = q.moved((i - 2) * 0.649, 0.116 * (-1) ** i, 0.049)
        needle(p, 0.28, 71.0 + 55 * i, r.trim, r.top, r.lens)
        bolts(p.moved(z=0.035), 0.268, 5, 0.013)
    # A shallow sidereal chart, physically set into the crowded staff wall.
    p = r.inlay
    for x in (-0.377, 0.413):
        for i in range(3):
            loop(p.moved(x, -0.001), 0.171 + 0.114 * i, 0.012, 0.016, r.trim, 26)
        disc(p.moved(x), 0.094, 0.014, r.tube, 14)
    for sign in (-1.0, 1.0):
        p.box(0.0, sign * 0.094, 0.007, 1.611, 0.016, 0.017, r.trim)
    q = r.bar
    q.box(0.0, 0.0, 0.02, 0.171, 0.154, 0.047, r.wall, cut=0.023)
    jewel(q.moved(z=0.041), 0.076, r.tube, r.trim)
