"""Oldtown ceramics. A ribbed double handled vessel and the firing shelves."""

from .details import disc, fans, loop, sweep
from .racks import back, bench, flank, lit_tray, rail, shelf
from ..tenants50.shop import compact


def vessel(p, body, trim, ring, *, fluted=False):
    # The actual silhouette is the potter's profile including the narrow
    # lip and the glazed recess just inside the opening.
    shape = [
        (0.0, 0.127),
        (0.052, 0.161),
        (0.109, 0.154),
        (0.343, 0.226),
        (0.537, 0.255),
        (0.657, 0.243),
        (0.762, 0.207),
        (0.84, 0.123),
        (0.945, 0.104),
        (0.986, 0.149),
        (1.01, 0.148),
        (1.01, 0.109),
        (0.971, 0.077),
        (0.891, 0.078),
    ]
    p.lathe([(-0.006, 0.118), *shape], body, 19 if fluted else 12)
    p.drum(0.0, 0.0, 0.125, 0.171, 0.171, 0.031, trim, 16)
    p.drum(0.0, 0.0, 0.588, 0.256, 0.256, 0.059, trim, 20)
    p.drum(0.0, 0.0, 0.621, 0.251, 0.251, 0.017, ring, 20)
    p.drum(0.0, 0.0, 0.664, 0.245, 0.245, 0.017, ring, 20)
    if fluted:
        for _, _, a in fans(1.0, 13):
            q = p.moved(yaw=a)
            q.cable(
                [(0.134, 0.0, 0.099), (0.224, 0.0, 0.343), (0.253, 0.0, 0.531), (0.249, 0.0, 0.576)],
                0.023,
                trim,
                6,
            )
        p.ring(0.0, 0.0, 0.987, 0.154, 0.154, 0.017, 0.027, trim, 19)
    for side in (-1.0, 1.0):
        q = p.elevation().moved(side=side)
        sweep(q, ((0.192, 0.704), (0.462, 0.894), (0.306, 1.068), (0.115, 0.964)), 0.043, trim, steps=12)


def lamps(p, slot, hue):
    p.lathe([(-0.27, 0.039), (-0.199, 0.123), (0.031, 0.154), (0.179, 0.096), (0.222, 0.045)], hue, 9)
    for i in range(9):
        q = p.moved(yaw=40.0 * i)
        q.cable(
            [
                (0.046, 0.0, -0.269),
                (0.121, 0.0, -0.194),
                (0.154, 0.0, 0.031),
                (0.095, 0.0, 0.181),
                (0.046, 0.0, 0.221),
            ],
            0.014,
            slot,
            5,
        )
    for z in (-0.269, 0.211):
        p.drum(0.0, 0.0, z, 0.063, 0.063, 0.063, slot, 9)
    p.beam((0.0, 0.0, -0.29), (0.0, 0.0, -0.405), 0.014, slot, n=6)


def fit(r):
    p = r.case
    q = lit_tray(p, 1.509, 0.663, r.top, r.trim, height=0.132)
    vessel(q.moved(-0.075, 0.0, yaw=-3.0), r.frame, r.trim, p.enamel, fluted=True)
    q.solid(-0.081, 0.0, 0.486, 0.446, 0.461, 1.008, cut=0.124)
    for sign in (-1.0, 1.0):
        g = q.moved(sign * 0.551, -0.064)
        vessel(compact(g, 0.49 if sign < 0 else 0.72), p.enamel, r.frame, r.trim)
        g.solid(0.0, 0.0, 0.227, 0.251, 0.257, 0.484, cut=0.078)
    rail(q, 1.378, 0.666, r.trim, p.honey, 0.125)
    for i in (-1, 0, 1):
        h = 2.231 if i == 0 else 1.954
        f = r.m.moved(0.932 + 0.469 * i, 0.114, h)
        f.drum(0.0, 0.0, (3.444 - h) * 0.5, 0.014, 0.014, 3.499 - h, r.trim, 8)
        lamps(f, r.trim, p.honey if i else p.warm)
    # Sandstone recesses at working height and irregular stock drying above.
    q = bench(r, 0.782, 0.794, bays=2)
    for i in range(4):
        u = q.moved((i - 1.5) * 0.457)
        vessel(compact(u, 0.593 if i % 2 else 0.471), p.enamel, r.frame, p.blue)
    f = flank(r, True, z=2.144)
    f.plate(2.074, 1.931, 0.098, r.wall, 0.099)
    for j in range(3):
        ledge = shelf(f, 2.017, 0.414, -0.736 + 0.672 * j, p.woodgrain, r.trim)
        for i in range(4):
            g = ledge.moved((i - 1.5) * 0.474, yaw=(j - i) * 17.0)
            scale = 0.362 + ((j + 3 * i) % 4) * 0.066
            vessel(compact(g, scale), r.frame if i % 2 else p.enamel, r.trim, p.hull)
    f = flank(r, False, z=1.767)
    f.plate(1.866, 1.602, 0.096, p.wine, 0.059)
    for i in range(3):
        g = f.moved(0.573 * (i - 1), 0.006, 0.151)
        g.box(0.0, 0.0, -0.061, 0.473, 1.374, 0.137, r.top, cut=0.051)
        for j in range(3):
            a = g.moved(y=(j - 1) * 0.443)
            disc(a, 0.186, 0.051, p.enamel, 21)
            loop(a.moved(z=0.046), 0.19, 0.022, 0.018, r.trim, 20)
            disc(a.moved(z=0.05), 0.084, 0.027, p.blue if (i + j) % 2 else p.adobe, 12)
    # Repeating radial corbels pick up the scallop of the transom.
    p = back(r, z=2.784)
    p.plate(3.452, 1.371, 0.097, r.top, 0.191, n=5)
    for i in range(5):
        a = p.moved((i - 2) * 0.628, z=0.081)
        for j in range(6):
            f = a.moved(yaw=j * 60.0)
            f.drum(0.166, 0.0, 0.051, 0.126, 0.069, 0.102, r.frame if j % 2 else r.wall, 13)
        disc(a.moved(z=0.094), 0.121, 0.057, r.trim, 13)
        disc(a.moved(z=0.143), 0.067, 0.041, r.lens, 12)
    for i in range(3):
        q = r.inlay.moved(x=(i - 1) * 0.563)
        for j in range(10):
            f = q.moved(yaw=j * 36.0)
            f.drum(0.153, 0.0, 0.003, 0.117, 0.037, 0.016, r.trim, 10)
        loop(q, 0.084, 0.023, 0.018, r.tube, 14)
    vessel(compact(r.bar, 0.256), r.frame, r.trim, r.lens)
    for i in range(5):
        q = r.mark.moved(yaw=i * 72.0)
        q.drum(0.057, 0.0, 0.006, 0.056, 0.026, 0.026, r.tube, 9)
