"""Fluted Ardentine water cress, coral pods and the garden-market trades.

Everything here grows from a tray, swings from a hook or sits in a rack.
No masked quads or evergreen scatter in the real walking lane.
"""

from __future__ import annotations

from math import cos, sin, pi
from random import Random

from .cloth import swag


def frond(q, reach, lift, fall, width, blade, lilt):
    # A keeled, tapering succulent blade. Cross-sections run around +X
    # with a consistent YZ winding. Pale underside is the rolled edge.
    rings = []
    for f in (0.0, 0.239, 0.538, 0.804, 1.0):
        w = width * (0.077 + 0.984 * sin(pi * f) ** 0.694)
        x = reach * f
        y = lilt * sin(f * 2.13) * reach
        z = f * (lift - f * fall)
        norm = (reach * reach + (lift - 2 * fall * f) ** 2) ** 0.5
        dx = (2.0 * fall * f - lift) / norm
        dz = reach / norm
        bank = lilt * 2.04 * f
        r = []
        for s, h in ((1.0, 0.052), (-0.146, 0.295), (-1.0, 0.158), (0.032, -0.186)):
            k = w * (h + s * bank)
            r.append((x + dx * k, y + s * w, z + dz * k))
        rings.append(r)
    q.loft(rings, blade, False, True)


def bunch(q, size, rng, count=9, *, flowering=False, pendant=False):
    spin = rng.uniform(-48.0, 32.0)
    for i in range(count):
        r = 0.0 if count < 2 else i / (count - 1)
        lap = spin + i * 137.408
        a = q.moved(yaw=lap)
        reach = size * (0.184 + 0.816 * r) * rng.uniform(0.79, 1.0)
        lift = size * (1.49 - 0.47 * r) * rng.uniform(0.67, 1.18)
        weight = size * (0.168 + r * r * r * (1.23 if pendant else 0.873))
        frond(
            a,
            reach,
            lift,
            weight,
            size * rng.uniform(0.093, 0.196),
            a.sage if i % 4 == 2 else a.leaf,
            rng.uniform(-0.187, 0.187),
        )
    if flowering:
        a = q.moved(yaw=spin + 24.0)
        v = (size * 0.162, 0.0, size * 1.327)
        a.beam((0.0, 0.0, -0.011), v, 0.013, a.leaf, n=5)
        blossom(a.moved(*v), size * 0.187)


def blossom(q, r):
    q.drum(0.0, 0.0, 0.0, 0.491 * r, 0.491 * r, 0.783 * r, q.brass, 6)
    for j in range(4):
        p = q.moved(yaw=j * 90 + 13).pitched(-41.0)
        p.lathe([(0.0, r * 0.104), (r * 0.43, r * 0.508), (r * 1.21, r * 0.063)], p.orange, 6)


def wicker(q, r, h, *, open_top=False):
    q.lathe(
        (
            (-0.003, 0.723 * r),
            (0.12 * h, r * 0.794),
            (0.718 * h, r),
            (0.991 * h, 0.981 * r),
            (0.981 * h, 0.876 * r),
            (0.454 * h, r * 0.693),
        ),
        q.woodgrain,
        14,
    )
    for j in range(12):
        a = q.moved(yaw=30 * j)
        a.cable(
            [(0.74 * r, 0.0, 0.019), (0.988 * r, 0.011, h * 0.713), (0.978 * r, 0.014, h * 0.984)],
            0.019,
            q.timber,
            5,
        )
    for z, rx in ((0.128, 0.826), (0.238, 0.874), (0.788, 1.0), (0.974, 1.042)):
        q.ring(0.0, 0.0, h * z, r * rx, r * rx, r * 0.147, h * 0.081, q.timber if z < 0.95 else q.hide, 16)
    if not open_top:
        q.drum(0.0, 0.0, h * 0.871, r * 0.926, r * 0.926, 0.132 * h, q.woodgrain, 14)
    for s in (-1.0, 1.0):
        q.beam((s * r * 0.844, 0.0, h * 0.766), (s * r * 1.107, 0.0, h * 1.156), 0.029, q.timber, n=5)
        q.beam((s * r * 1.186, 0.0, h * 1.053), (s * r * 0.907, 0.0, h * 1.163), 0.025, q.hide, n=5)


def bean(q, slot, len_m=0.156, bend=0.051, weight=0.031):
    # A pair of bell-end lobes and a drawn tail, twisted out of the bunch.
    path = [
        (f**2 * bend, -0.121 * bend * sin(f * 5.6), -f * len_m)
        for f in (0.0, 0.138, 0.267, 0.551, 0.848, 1.0)
    ]
    q.cable(path, lambda t: weight * (0.131 + (0.84 + 0.136 * cos(t * 9.0)) * sin(pi * t) ** 0.613), slot, 7)


def garland(p, seed=3, n=7, *, hot=True):
    """In label-plane coordinates with Y up. Plaited market peppers."""
    rng = Random(seed)
    w = p.pitched(90.0)
    # In this frame local +Z goes down. Each pendant uses an upright cradle.
    w.lathe([(-0.013, 0.009), (0.009, 0.011), (0.058, 0.012), (0.094, 0.032), (0.112, 0.029)], p.timber, 6)
    w.ring(0.0, 0.0, 0.073, 0.029, 0.029, 0.018, 0.046, p.linen, 8)
    for j in range(n):
        c = w.moved(0.0, 0.0, 0.102 + j * 0.035)
        t = c.moved(yaw=136.72 * j + seed).pitched(180.0)
        if j < n - 1:
            c.drum(0.0, 0.0, 0.0175, 0.012, 0.012, 0.043, p.timber, 5)
        t = t.moved(x=0.006).pitched(rng.uniform(-24.0, 17.0))
        t.beam((-0.009, 0.0, 0.0), (0.033, -0.006, -0.009), 0.021, p.sage, n=5)
        bean(
            t.moved(0.019, -0.006, -0.005),
            p.orange if hot and j % 5 == 2 else p.wine,
            rng.uniform(0.13, 0.207),
            rng.uniform(0.024, 0.083),
            rng.uniform(0.045, 0.078),
        )


def herb_tub(q, w, d, h, rng, *, flowers=True, spill=False):
    """Self-watering trough with inserted corner collars and rim-drip slots."""
    q.box(0.0, 0.0, h * 0.469, w, d, h * 0.968, q.woodgrain, cut=0.028)
    for y in (-1.0, 1.0):
        for j in range(3):
            t = h * (0.216 + j * 0.288)
            q.box(0.0, y * (d * 0.5 - 0.003), t, w + 0.013, 0.016, h * 0.226, q.timber, cut=0.004)
    for k in (-1.0, 1.0):
        a = q.moved(k * (0.5 * w - 0.092))
        a.box(0.0, 0.0, h * 0.531, 0.044, d + 0.028, h * 1.028, q.graphite, cut=0.011)
        a.box(0.0, -d * 0.5 - 0.016, h * 0.718, 0.066, 0.019, 0.041, q.brass, cut=0.006)
    q.box(0.0, 0.0, h * 0.953, w + 0.024, d + 0.019, 0.034, q.hide, cut=0.013)
    q.box(0.0, 0.0, h * 1.011, w - 0.041, d - 0.032, 0.017, q.woodgrain, cut=0.011)
    n = max(2, round(w / 0.193))
    for j in range(n):
        x = w * ((0.5 + j) / n - 0.5)
        y = rng.uniform(-0.017, 0.038)
        plant = q.moved(x, y, h * 0.999, yaw=-j * 3.57)
        bunch(
            plant, rng.uniform(0.18, 0.257), rng, 8 + j % 4, flowering=flowers and j % 3 == 1, pendant=spill
        )


def cordon(p, x0, x1, h, y, shade):
    """Horizontal hanging rod. End brackets mount behind the exposed hook."""
    for x in (x0 + 0.052, x1 - 0.052):
        q = p.moved(x, y, h)
        q.box(0.0, 0.109, 0.0, 0.057, 0.281, 0.158, q.graphite, cut=0.013)
        q.drum(0.0, 0.21, 0.0, 0.034, 0.034, 0.193, q.graphite, 7)
        q.elevation(0.0, -0.016, 0.012).drum(0.0, 0.0, 0.0, 0.019, 0.019, 0.034, q.brass, 7)
    p.beam((x0, y, h), (x1, y, h), 0.031, shade, n=8)
    return p.elevation(0.0, y, h)


def herbs(m):
    """A closed broker lends the narrow shutter to a daylight herb gardener."""
    rng = Random(866)
    post = cordon(m, -1.568, 0.104, 2.504, -0.084, m.timber)
    for u, w, h, i in ((-1.118, 0.774, 0.538, 2.0), (-0.368, 0.657, 0.629, 4.0)):
        swag(
            post.moved(u),
            w,
            h,
            m.fabric,
            m.linen,
            seed=i,
            rake=-0.053,
            fold=0.031,
            wind=0.023,
            split=0.042 if i == 2 else 0.319,
            n=16,
        )
    for j, x in enumerate((-0.918, -0.508, -0.211)):
        post.beam((x, 0.0, 0.0), (x, -0.021, 0.122), 0.024, m.graphite, n=6)
        post.ring(x, -0.041, 0.122, 0.041, 0.043, 0.011, 0.015, m.hide, 9)
        garland(post.moved(x, -0.081, 0.122), j * 1047 + 6, (11, 8, 5)[j])
    m.box(-0.804, -0.072, 0.951, 1.361, 0.343, 0.037, m.timber, cut=0.011)
    for x in (-1.335, -0.263):
        m.beam((x, 0.044, 0.718), (x, -0.198, 0.942), 0.029, m.graphite)
    herb_tub(m.moved(-0.812, -0.094, 0.967), 1.191, 0.203, 0.181, rng)
    # A packet kept high and dry between sessions.
    p = m.moved(-1.347, -0.085, 1.115)
    p.beam((0.0, 0.0, 0.0), (-0.051, 0.0, 0.332), 0.013, p.timber, n=6)
    p.elevation(-0.051, 0.0, 0.333).moved(yaw=9.0).plate(0.096, 0.061, 0.009, p.linen, 0.008)


def hanging(q, length, rng, plant=True):
    # Hanging points are at q (XYZ world-up).
    r = 0.129
    h = 0.192
    p = q.moved(z=-length)
    wicker(p, r, h)
    for i in range(3):
        a = p.moved(yaw=120 * i + 4.0)
        a.beam((r * 0.89, 0.0, h * 0.719), (0.0, 0.0, length + 0.008), 0.011, p.hide, n=5)
    if plant:
        bunch(p.moved(z=0.92 * h), 0.215, rng, 12, flowering=True, pendant=True)
    p.drum(0.0, 0.0, length - 0.047, 0.014, 0.014, 0.091, p.hide, 6)


def palms(m):
    """Succulent propagation cuttings and two coir drip baskets."""
    rng = Random(43)
    bar = cordon(m, -1.582, 1.582, 2.467, -0.102, m.graphite)
    for i, (x, h) in enumerate(((-1.14, 1.034), (-0.562, 0.72), (0.764, 0.871))):
        q = m.moved(x, -0.084, 2.463)
        hanging(q, h, rng)
        bar.ring(x, 0.0, 0.0, 0.048, 0.048, 0.017, 0.031, bar.timber, 10)
    herb_tub(m.moved(-1.002, 0.019, 0.945), 0.891, 0.197, 0.174, rng, flowers=False, spill=True)
    p = m.elevation(-1.146, -0.188, 1.525)

    def vine(q, n):
        q.beam((0.0, 0.0, -0.05), (0.0, 0.0, 0.0), 0.015, q.sage, n=5)
        last = (0.0, 0.0, 0.0)
        for i in range(n):
            cur = (0.067 * sin(i * 0.695) + 0.019 * sin(i * 1.377), -0.074 * (i + 1), 0.003 * i)
            q.beam(last, cur, 0.009, q.sage, n=5)
            a = q.moved(*cur, yaw=(-1.0) ** i * 45.0)
            frond(a.pitched(-32.0), 0.072 * (1.0 - 0.041 * i), 0.087, 0.116, 0.033, q.leaf, 0.073)
            last = cur

    vine(p, 9)
    vine(p.moved(0.566, 0.306, 0.004), 6)
    m.box(-1.002, -0.064, 0.947, 0.981, 0.24, 0.019, m.woodgrain, cut=0.006)
