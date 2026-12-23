"""Flush casework across the rear staff pocket.

Mechanical workshops mount equipment and gauges directly to a narrow chassis.
The public rooms use the same depth for plaster, mosaics and acoustic panels.
Fronts protrude by at most a few centimetres, clear of the occupied position.
"""

from math import sin, cos, radians
from .details import disc


def veneer(r, p):
    # Rout the brass curve into a fan of staves, each with its own end pin.
    for i in range(-13, 14):
        h = 0.298 + 0.86 * (1.0 - (i / 13.0) ** 2) ** 0.51
        x = 0.073 * i
        bar = p.moved(x)
        bar.box(0.0, 0.0, 0.002, 0.069, h, 0.012, r.frame if i % 3 else p.wood)
        for side in (-1.0, 1.0):
            bar.drum(0.0, 0.455 * side * h, 0.011, 0.013, 0.013, 0.009, r.trim, 6)


def crop(r, p):
    # Brass stems grow from a pair of rails below the actual plant shelf.
    for y in (-0.497, 0.486):
        p.box(0.0, y, 0.005, 2.011, 0.058, 0.019, r.top)
        p.box(0.0, y - 0.031, 0.011, 1.866, 0.019, 0.014, r.trim)
    for i in range(6):
        x = (i - 2.5) * 0.27
        q = p.moved(x)
        q.drum(0.0, 0.0, 0.003, 0.124, 0.383, 0.01, r.frame if i % 2 else q.sage, 16)
        q.box(0.0, -0.405, 0.004, 0.047, 0.181, 0.016, r.trim)
        disc(q.moved(y=0.421), 0.031, 0.017, r.trim, 8)


def mosaic(r, p):
    for j in range(5):
        for i in range(9):
            x = 0.226 * (i - 4)
            y = 0.226 * (j - 2)
            q = p.moved(x, y)
            q.box(0.0, 0.0, 0.002, 0.22, 0.22, 0.012, q.sand if (3 * i + j) % 7 else q.adobe, cut=0.011)
            q.drum(0.113, 0.113, 0.008, 0.019, 0.019, 0.008, r.trim, 4)
    for i in range(3):
        h = p.moved((i - 1) * 0.563)
        h.drum(0.0, 0.0, 0.006, 0.304, 0.304, 0.007, p.wood, 8)
        h.ring(0.0, 0.0, 0.011, 0.286, 0.286, 0.018, 0.007, r.trim, 8)


def medallions(r, p):
    for i, x in enumerate((-0.377, 0.413)):
        h = p.moved(x)
        h.drum(0.0, 0.0, 0.002 + i * 0.0007, 0.523, 0.523, 0.012, p.indigo if not i else p.cobalt, 34)
        h.ring(0.0, 0.0, 0.01 + i * 0.001, 0.49, 0.49, 0.026, 0.009, r.trim, 34)
        for j in range(18):
            angle = 20.0 * j
            if (-1 if i else 1) * cos(radians(angle)) > 0.72:
                continue
            f = h.moved(yaw=angle)
            f.box(0.441, 0.0, 0.008, 0.045, 0.015, 0.011, p.steel)
    for y in (-0.176, 0.176):
        p.box(0.0, y, 0.005, 2.09, 0.017, 0.016, r.trim)


def fabric(r, p):
    for i in range(5):
        h = p.moved((i - 2) * 0.323)
        h.box(0.0, 0.0, 0.003, 0.316, 0.924, 0.01, p.red if i % 2 else r.frame, cut=0.055)
        h.drum(0.0, 0.0, 0.007, 0.06, 0.06, 0.009, p.wine, 10)
        h.drum(0.0, 0.0, 0.013, 0.035, 0.035, 0.01, r.trim, 9)
        for side in (-1.0, 1.0):
            h.box(0.0, side * 0.482, 0.007, 0.253, 0.058, 0.016, r.trim, cut=0.014)
    for side in (-1.0, 1.0):
        for i in range(3):
            p.box(side * (0.854 + 0.064 * i), 0.0, 0.004, 0.037, 1.1 - 0.103 * i, 0.014, r.top)


def steam(r, p):
    # Water feeds run behind the counter in contrasting ceramic tiles.
    for i in range(6):
        q = p.moved((i - 2.5) * 0.29)
        q.plate(0.279, 0.942, 0.007, p.slip if i % 2 else p.graphite, 0.117, n=3)
        for y in (-0.399, 0.399):
            q.drum(0.0, y, 0.008, 0.032, 0.032, 0.018, r.trim, 7)
    for j in (-1.0, 1.0):
        p.box(0.0, j * 0.49, 0.004, 1.986, 0.032, 0.018, r.trim)
        p.box(0.0, j * 0.432, 0.004, 1.941, 0.018, 0.017, r.top)
        p.box(j * 0.94, 0.0, 0.007, 0.033, 0.97, 0.017, r.trim)


def chassis(r, p):
    p.plate(2.006, 1.08, 0.006, p.graphite, 0.042, n=1)
    for y in (-1.0, 1.0):
        p.box(0.0, y * 0.504, 0.007, 2.126, 0.076, 0.011, r.frame)
        p.box(0.0, y * 0.489, 0.013, 2.029, 0.018, 0.014, r.trim)
        for x in (-0.944, -0.36, 0.36, 0.944):
            p.drum(x, y * 0.488, 0.018, 0.021, 0.021, 0.013, p.steel, 6)
    for sign in (-1.0, 1.0):
        s = p.moved(sign * 0.921)
        s.box(0.0, 0.0, 0.007, 0.091, 1.152, 0.015, p.steel)
        for i in range(7):
            s.box(0.0, 0.109 * (i - 3), 0.015, 0.042, 0.037, 0.009, p.tire)
    if r.name == "armature":
        for i in range(7):
            for j in (-1.0, 1.0):
                p.drum(0.22 * (i - 3), 0.403 * j, 0.008, 0.014, 0.014, 0.006, p.tire, 7)
    else:
        for i in range(5):
            p.box(-0.697, 0.173 * (i - 2) - 0.046, 0.004, 0.317, 0.019, 0.011, r.frame)


def pulse(r, p):
    for i in range(15):
        h = 0.61 + 0.273 * sin(radians(19.0 * i)) + 0.176 * sin(radians(55.0 * i)) ** 2
        p.box(
            0.133 * (i - 7),
            0.0,
            0.004,
            0.119,
            h,
            0.015,
            p.indigo if i % 2 else r.frame,
            cut=0.046,
            segments=2,
        )


def pressure(r, p):
    for sign in (-1.0, 1.0):
        f = p.moved(0.472 * sign)
        f.drum(0.0, 0.0, 0.002, 0.463, 0.463, 0.012, p.graphite, 26)
        f.ring(0.0, 0.0, 0.009, 0.462, 0.462, 0.031, 0.007, p.steel, 26)
        for i in range(28):
            q = f.moved(yaw=360.0 * i / 28.0)
            q.box(0.414, 0.0, 0.009, 0.043 if i % 7 == 0 else 0.022, 0.012, 0.006, r.trim)


def console(r, p):
    p.plate(2.033, 1.023, 0.008, p.graphite, 0.125, n=1)
    if r.name == "camera":
        for sign in (-1.0, 1.0):
            for i in range(15):
                p.box((i - 7) * 0.119, 0.446 * sign, 0.01, 0.058, 0.043, 0.008, r.trim)
    else:
        p.moved(z=0.006).banding(1.968, 0.979, 0.024, 0.007, r.trim, 0.095, n=1)
        for x in (-0.893, 0.893):
            for i in range(7):
                p.box(x, 0.079 * (i - 3), 0.009, 0.086, 0.036, 0.012, r.tube if i % 4 == 0 else p.steel)


def build(r, p):
    method = {
        "luthier": veneer,
        "kelp": crop,
        "relic": mosaic,
        "orrery": medallions,
        "brocade": fabric,
        "steam": steam,
        "armature": chassis,
        "courier": chassis,
        "pressure": pressure,
        "relay": console,
        "camera": console,
        "pulse": pulse,
    }[r.name]
    method(r, p)
    # Small negative overlaps keep thin metal inlays seated into plaster.
    r.inlay = p.moved(z=0.007)
