"""Fitted thresholds and inlaid floors beneath the measured shop routes.

The existing continuous flood sill supports the floor. Recessed tile joints,
brass and rubber details all sit within the first 10 mm above the public datum.
"""

from math import sin, cos, radians


def strip(p, x, y, w, d, mat, layer=1):
    p.box(x, y, 0.0009 * layer, w, d, 0.0035, mat)


def mosaic(r):
    p = r.m.moved(-0.244, 1.216, 0.043)
    skin = r.top if r.name in ("orrery", "relic") else r.wall
    p.drum(0.0, 0.0, 0.0008, 0.973, 0.616, 0.0031, skin, 40)
    for i, edge in enumerate((0.952, 0.903, 0.728)):
        p.ring(0.0, 0.0, 0.0024, edge, edge * 0.62, 0.013 + 0.007 * (i == 1), 0.0026, r.trim, 40)
    if r.name == "luthier":
        for i in range(-8, 9):
            strip(p, 0.079 * i, 0.0, 0.021, 0.772 * (1.0 - abs(i * 0.109) ** 2) ** 0.5, p.tire, 3)
    elif r.name == "relic":
        for i in range(10):
            a = 36.0 * i
            q = p.moved(0.352 * cos(radians(a)), 0.211 * sin(radians(a)), yaw=a)
            q.drum(0.0, 0.0, 0.0029, 0.19, 0.047, 0.0026, r.trim if i % 2 else r.wall, 9)
        p.drum(0.0, 0.0, 0.003, 0.114, 0.084, 0.0026, r.trim, 12)
    elif r.name == "brocade":
        for i in (-1, 0, 1):
            for sign in (-1.0, 1.0):
                q = p.moved(0.391 * i, side=sign)
                for other in (-1.0, 1.0):
                    t = q.moved(0.083, 0.171 * other, yaw=24.0 * other)
                    strip(t, 0.0, 0.0, 0.366, 0.032, r.trim, 3)
    else:
        for i in range(16):
            a = 22.5 * i
            h = 0.456 if i % 4 == 0 else 0.228 if i % 2 == 0 else 0.147
            q = p.moved(yaw=a)
            strip(q, h * 0.57, 0.0, h, 0.034, r.trim, 3)
        p.drum(0.0, 0.0, 0.0043, 0.083, 0.083, 0.0023, p.brass, 12)
    for side in (-1.0, 1.0):
        for i in (0, 1):
            strip(p, side * (1.284 + i * 0.052), 0.093, 0.012, 2.168, r.trim, 2)


def runners(r):
    p = r.m.moved(r.x, 1.047, 0.043)
    strip(p, 0.0, 0.0, 1.162, 1.528, p.tire, 1)
    for i in range(3):
        z = p.moved(y=(i - 1) * 0.497)
        strip(z, 0.0, 0.0, 1.102, 0.469, r.wall if i != 1 else r.frame, 2)
        for j in range(5):
            strip(z, 0.0, (j - 2) * 0.077, 0.714, 0.029, p.tire, 3)
        for side in (-1.0, 1.0):
            strip(z, side * 0.425, -0.044, 0.043, 0.278, r.trim if i == 1 else p.steel, 3)
            z.drum(side * 0.485, 0.164, 0.0032, 0.024, 0.024, 0.0025, p.graphite, 6)
    q = r.m.moved(0.667, 1.748, 0.043)
    strip(q, 0.0, 0.0, 0.346, 1.923, p.graphite, 1)
    for side in (-1.0, 1.0):
        strip(q, 0.137 * side, 0.0, 0.019, 1.847, p.steel, 2)
    for i in range(19):
        mat = r.trim if (i + r.i) % 6 == 4 else r.wall
        strip(q, 0.0, (i - 9) * 0.094, 0.222, 0.031, mat, 2)


def terrazzo(r):
    p = r.m.moved(r.x, 0.985, 0.043)
    strip(p, 0.0, 0.0, 1.237, 1.413, r.wall if r.name in ("steam", "kelp") else p.graphite, 1)
    for j in range(-5, 6):
        for side in (-1.0, 1.0):
            q = p.moved(
                0.291 * side, 0.109 * j - (0.071 if j < 0 else 0.0), yaw=side * (12.0 if j >= 0 else -12.0)
            )
            strip(q, 0.0, 0.0, 0.504, 0.068, r.top if (j + r.i) % 5 else r.trim, 2)
    for side in (-1.0, 1.0):
        strip(p, side * 0.604, 0.0, 0.016, 1.399, r.trim, 3)
    if r.name in ("pulse", "camera"):
        for side in (-1.0, 1.0):
            q = p.moved(1.219 + 0.186 * side, 0.644)
            for j in range(8):
                strip(q, 0.0, 0.19 * (j - 3), 0.138, 0.143, p.tire, 1)
                strip(q, 0.0, 0.19 * (j - 3), 0.071, 0.073, r.tube if (j + r.i) % 7 == 3 else r.frame, 2)
    else:
        for i in range(6):
            p.ring(1.236, 0.118 + i * 0.273, 0.002, 0.112, 0.112, 0.013, 0.0036, r.trim, 13)


def build(r):
    if r.name in ("luthier", "brocade", "orrery", "relic"):
        mosaic(r)
    elif r.name in ("armature", "pressure", "courier", "relay"):
        runners(r)
    else:
        terrazzo(r)
