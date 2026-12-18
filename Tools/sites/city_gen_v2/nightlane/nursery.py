"""Hydroponic nursery, hanging baskets and the rolled-stem street planters."""

from __future__ import annotations

from math import sin, cos
from random import Random

from . import front, plant
from .metal import MINT, add, cubic, lerp, louvres, strip


def leaf(m, base, end, arch, w, mat, *, tilt=0.0):
    """Thin closed spear leaf with a raised midrib and a cupped underside."""
    dx, dy = end[0] - base[0], end[1] - base[1]
    norm = max(0.0001, (dx * dx + dy * dy) ** 0.5)
    sections = []
    u = (dy / norm, -dx / norm)
    for t, b in ((0.0, 0.084), (0.263, 0.719), (0.519, 1.0), (0.795, 0.724), (1.0, 0.063)):
        x, y, z = lerp(base, end, t)
        x += tilt * t * (1.0 - t) * u[0]
        y += tilt * t * (1.0 - t) * u[1]
        z += arch * 4.0 * t * (1.0 - t)
        s = w * b
        sections.append(
            [
                (x + s * u[0], y + s * u[1], z - 0.124 * s),
                (x, y, z + 0.224 * s + 0.002),
                (x - s * u[0], y - s * u[1], z - 0.238 * s),
                (x, y, z - 0.114 * s - 0.002),
            ]
        )
    # With the sweep axis radial and the transverse vector pointing
    # clockwise, +midrib followed by the free edge points outward.
    m.loft([s[::-1] for s in sections], mat)


def flower(q, size, stem, slot):
    p = (0.0, 0.0, 0.0)
    tip = (0.217 * size, 0.0, stem)
    q.cable(
        cubic(p, (-0.15 * size, 0.0, 0.29 * stem), (0.0, -0.061 * size, stem), tip, 6),
        0.102 * size,
        q.sage,
        6,
    )
    top = q.moved(*tip)
    top.drum(0.0, 0.0, 0.021 * size, 0.19 * size, 0.19 * size, 0.503 * size, slot, 8)
    for k in range(5):
        g = top.moved(yaw=k * 72.0)
        leaf(
            g,
            (0.0, 0.0, -0.07 * size),
            (0.835 * size, 0.0, (0.226 + 0.179 * (k % 2)) * size),
            0.197 * size,
            0.254 * size,
            q.linen if k == 2 else slot,
        )


def spray(q, r, h, seed, *, blooms=True, flaring=1.0, count=11):
    """Variation is deterministic per owned tray. No runtime material jitter."""
    dice = Random(seed)
    for j in range(count):
        rise = (j + 0.38) / count
        g = q.moved(yaw=j * 137.508 + seed * 2.69)
        extent = r * (1.0 - 0.613 * rise) * flaring * dice.uniform(0.841, 1.086)
        mat = q.leaf if j % 4 else q.sage
        leaf(
            g,
            (0.0, 0.0, -0.011),
            (extent, dice.uniform(-0.24, 0.24) * r, h * (rise - 0.269) * dice.uniform(0.88, 1.224)),
            (0.213 + 0.25 * (1.0 - rise)) * h,
            (0.108 + 0.061 * rise) * r,
            mat,
            tilt=dice.uniform(-0.254, 0.109) * r,
        )
    if blooms:
        for j in range(3):
            t = q.moved(0.042 * cos(j * 2.094), 0.042 * sin(j * 2.094), -0.013, yaw=j * 120.0 + seed)
            flower(t, r * 0.269, h * (0.55 + 0.134 * j), q.honey if j == 0 else q.linen)


def planter(q, r, h, coat, *, foot=True):
    q.lathe(
        (
            (-0.003, 0.641 * r),
            (0.092 * h, 0.666 * r),
            (0.136 * h, 0.792 * r),
            (0.833 * h, 0.966 * r),
            (0.902 * h, r),
            (0.966 * h, r),
            (h, 0.932 * r),
            (h, 0.864 * r),
            (0.907 * h, 0.813 * r),
        ),
        coat,
        14,
    )
    q.drum(0.0, 0.0, 0.916 * h, 0.903 * r, 0.903 * r, 0.052 * h, q.tire, 14)
    q.ring(0.0, 0.0, 0.829 * h, 0.983 * r, 0.983 * r, 0.117 * r, 0.066 * h, q.steel, 14)
    if foot:
        q.drum(0.0, 0.0, 0.033 * h, 0.778 * r, 0.778 * r, 0.083 * h, q.graphite, 12)


def hanging(q, seed, *, beam=1.131, r=0.247):
    # Suspended on three tension wires from a shared yoke.
    planter(q, r, r * 1.311, q.graphite)
    for k in range(3):
        b = q.moved(yaw=k * 120.0)
        b.beam((r * 0.917, 0.0, r * 0.967), (0.014, 0.0, beam), 0.017, q.bronze, n=6)
    q.drum(0.0, 0.0, beam - 0.031, 0.051, 0.051, 0.099, q.steel, 10)
    spray(q.moved(z=r * 1.212), r * 1.58, r * 1.547, seed, blooms=False)
    for j in range(5):
        u = q.moved(yaw=j * 72.0 + seed)
        last = (0.021, 0.0, r * 1.161)
        for k in range(5 + (j % 2)):
            t = (k + 1) / 5.0
            pt = ((0.84 + 0.429 * t) * r, 0.137 * r * sin(6.8 * t), r * 1.32 - 1.941 * r * t * t)
            u.beam(last, pt, 0.012, q.sage, n=5)
            s = 1.0 if k % 2 else -1.0
            leaf(u, pt, add(pt, (0.063, 0.108 * s, -0.083)), 0.032, 0.039, q.leaf)
            last = pt


def bed(q, w, d, seed, skin, *, h=0.66, small=False):
    q.solid(0.0, 0.0, (0.041 + h) * 0.5, w - 0.031, d - 0.026, h - 0.041, cut=0.064)
    q.box(0.0, 0.0, 0.168, w - 0.092, d - 0.098, 0.271, q.graphite, cut=0.062)
    q.taper(
        0.0, 0.0, 0.193, w, d, 0.086, ((0.0, 0.049), (0.082, 0.0), (h - 0.252, 0.0), (h - 0.193, 0.028)), skin
    )
    q.rim(0.0, 0.0, h - 0.036, w + 0.016, d + 0.016, 0.063, 0.056, 0.079, q.steel)
    q.box(0.0, 0.0, h + 0.006, w - 0.077, d - 0.079, 0.031, q.tire, cut=0.032)
    n = max(1, int(w / 0.53))
    for j in range(n):
        x = (j + 0.5 - 0.5 * n) * (w - 0.088) / n
        spray(
            q.moved(x, 0.0, h + 0.017),
            min(d * 0.593, w * 0.516),
            (0.426 if small else 0.712) + 0.174 * (j % 2),
            seed + j,
            blooms=(j + seed) % 2 == 0,
            count=10,
        )


def garden(m, skin, hue):
    bed(m.moved(1.658, 0.721), 2.107, 0.968, 92, skin, h=0.711)
    # A nutrient line winds through real staggered trays. Heavy flanges
    # land in the trough base and the accessible perforated side rail.
    for x in (0.773, 2.422):
        m.drum(x, 1.132, 1.739, 0.053, 0.053, 3.339, m.steel, 10)
        for z in (0.846, 1.629, 2.514, 3.221):
            m.drum(x, 1.132, z, 0.091, 0.091, 0.083, m.bronze, 12)
    m.box(1.617, 1.132, 1.658, 2.013, 0.39, 0.094, m.graphite, cut=0.042)
    m.box(1.617, 0.952, 1.614, 1.938, 0.069, 0.044, hue, cut=0.012)
    for j in range(4):
        p = m.moved(0.97 + j * 0.44, 1.129, 1.702)
        planter(p, 0.172, 0.273, m.steel if j % 2 else m.bronze)
        spray(p.moved(z=0.243), 0.299, 0.524, 632 + j, count=8, blooms=j in (1, 3))
    m.box(1.614, 1.132, 2.561, 2.102, 0.138, 0.104, skin, cut=0.024)
    m.box(1.614, 0.983, 2.572, 2.031, 0.269, 0.069, m.steel, cut=0.041)
    strip(m.moved(1.614, 0.974, 2.544).pitched(188.0), "trays", 1.791, m.jade, MINT, 731, 2.646)
    for i, x in enumerate((0.741, 1.545, 2.349)):
        hanging(m.moved(x, 0.423, 2.481), 321 + i, beam=1.176, r=0.21)
    m.beam((0.303, 0.423, 3.633), (2.791, 0.423, 3.633), 0.082, m.bronze, n=8)
    # Irregular stepped return with an inlet and discharge at the left.
    side = m.moved(-2.168, 0.736)
    bed(side, 0.884, 0.856, 419, m.bronze, h=0.859)
    q = side.moved(y=0.781)
    q.drum(0.0, 0.0, 1.19, 0.176, 0.176, 2.337, m.steel, 14)
    q.solid(0.0, 0.0, 1.174, 0.387, 0.394, 2.332, cut=0.066)
    for z in (0.21, 0.61, 1.114, 1.726, 2.31):
        q.ring(0.0, 0.0, z, 0.218, 0.218, 0.067, 0.113, m.graphite, 14)
        q.ring(0.0, 0.0, z, 0.229, 0.229, 0.019, 0.028, m.jade, 14)
    q.cable(
        cubic((0.0, 0.0, 2.318), (0.0, 0.0, 2.63), (-0.245, 0.0, 2.663), (-0.634, 0.0, 2.647)),
        0.092,
        m.bronze,
    )
    plant.pressure(q.elevation(0.0, -0.164, 1.411), 0.164, m.bronze)
    # Curved working table and three grouped grow cells behind the aisle.
    back = m.moved(y=3.04)
    front.counter(back, 5.386, 0.563, 0.798, m.graphite, ribbed=False)
    for i in range(3):
        x = -1.664 + i * 1.642
        u = back.moved(x, 0.286, 0.783)
        u.box(0.0, 0.156, 0.841, 1.571, 0.169, 1.632, skin, cut=0.063)
        u.elevation(0.0, 0.126, 0.862).banding(1.502, 1.547, 0.044, 0.109, m.steel, 0.136, 4)
        for z in (0.037, 0.832, 1.649):
            u.box(0.0, 0.0, z, 1.569, 0.503, 0.079, m.steel, cut=0.038)
            if z > 0.1:
                u.box(0.0, -0.211, z - 0.031, 1.407, 0.083, 0.041, hue, cut=0.021)
        for k in range(2):
            for j in range(3):
                t = u.moved(-0.446 + 0.446 * j, -0.077, 0.069 + 0.795 * k)
                planter(t, 0.16, 0.216, m.graphite)
                spray(
                    t.moved(z=0.192),
                    0.238,
                    0.341,
                    i * 7 + j + 3 * k,
                    blooms=k == 0 and (i + j) % 2 == 1,
                    count=6,
                )
        louvres(back.elevation(x, 0.031, 0.394), 1.401, 0.441, skin, depth=0.061, count=5)
    for s in (-1.0, 1.0):
        q = m.moved(2.773 * s, 1.911, 1.756, yaw=-s * 90.0).elevation()
        q.plate(1.846, 3.071, 0.041, m.graphite)
        for j in range(5):
            plant.downspout(
                q.moved((j - 2.0) * 0.31, -1.431, 0.038),
                2.83,
                0.069,
                m.bronze if j % 2 else m.steel,
                kick=0.121,
            )
    # The side return is conspicuous when approaching the basket from
    # either end of the block. Feed tubes run into a recessed ceramic
    # level gauge instead of stopping on a blank wall.
    for side in (-1.0, 1.0):
        u = m.moved(side * 2.774, 0.632, 1.879, yaw=-side * 90.0).elevation()
        u.plate(0.635, 1.829, 0.066, m.graphite, 0.058)
        u.moved(z=0.054).banding(0.579, 1.773, 0.047, 0.043, m.bronze, 0.059)
        plant.pressure(u.moved(0.0, 0.468, 0.061), 0.201, m.steel)
        for j in (-1.0, 0.0, 1.0):
            x = 0.137 * j
            u.beam((x, -0.641, 0.104), (x, 0.126, 0.104), 0.074, m.steel, n=8)
            u.beam((x, -0.574, 0.135), (x, 0.032 + j * 0.049, 0.135), 0.032, hue, n=6)
        for h in (-0.662, 0.122):
            u.box(0.0, h, 0.076, 0.407, 0.079, 0.126, m.tire, cut=0.021)
        u.beam((0.0, 0.748, 0.061), (0.0, 1.979, 0.076), 0.088, m.bronze, n=9)
    g = m.moved(x=-0.221, y=3.561, z=2.84).elevation()
    for s in (-1.0, 1.0):
        plant.cooler(g.moved(s * 0.954), 1.624, 0.641, m.graphite, pair=True, tell=hue)
