"""An air orchid grown down through the glass nutrient bell at the crossing."""

from __future__ import annotations

from math import cos, sin
from random import Random

from .forms import (
    BERRY,
    CLAY,
    HONEY,
    JADE,
    TEAL,
    TILE,
    WHITE,
    along,
    loop,
    oval,
    polar,
    radial,
    revolved,
    tube,
)
from .leaves import blade, cubic, sample
from .nursery import bud, frond, petal

X = -0.041
Y = 0.146


def suspension(p):
    """Splay four tensile supports into the opaque crown between the flumes."""
    from .aviary import arc, station

    for j in range(4):
        f = 1.0 if j % 2 else -1.0
        s = 1.0 if j < 2 else -1.0
        x = 1.417 * f + X
        y = 0.364 * s + Y
        z = arc(x, station(x, y), -0.096)[-1]
        top = (x - X, y - Y, z)
        p.drum(*top, 0.191, 0.191, 0.183, p.brass, 12)
        at = (f * 0.274, s * 0.246, 7.638)
        p.beam(at, top, 0.071, p.slate, n=6)
        d = tuple(a - b for a, b in zip(top, at))
        p.beam(along(at, d, 0.012), along(at, d, 0.166), 0.152, p.steel, n=8)
    # A flexible high return supplies the enclosed root crown from above.
    tube(
        p,
        [
            (0.0, 0.0, 7.78),
            (0.0, 0.0, 8.041),
            (0.117, 0.0, 8.421),
            (0.123, 0.064, 8.889),
            (0.037, 0.130, 9.355),
            (0.027, 0.133, 9.663),
        ],
        0.116,
        TILE,
        9,
    )
    revolved(p, [(7.392, 0.411), (7.457, 0.534), (7.61, 0.502), (7.754, 0.276), (7.871, 0.216)], p.slate, 18)
    loop(p, 0.496, 7.483, 0.122, 0.106, p.brass, 22)
    loop(p, 0.394, 7.385, 0.098, 0.046, TEAL, 22)
    for j in range(8):
        q = radial(p, 0.0, 0.0, 45.0 * j, 0.493, 7.54)
        q.box(0.0, 0.0, 0.0, 0.086, 0.167, 0.166, WHITE, False, 0.023)


def chamber(p):
    # Three spiral braces retain a continuous optical inspection window.
    ring = [(5.399, 0.386), (5.774, 0.323), (6.415, 0.378), (7.132, 0.418), (7.472, 0.394)]
    p.loft([oval(0.0, 0.0, h, r, r, 18) for h, r in ring], p.glass, caps=False)
    revolved(p, [(5.291, 0.505), (7.536, 0.475)], -1, 10, True)
    for j in range(3):
        a = 120.0 * j
        tube(
            p,
            [polar(r + 0.034, a + 48.0 * i, z) for i, (z, r) in enumerate(ring)],
            0.043,
            WHITE if j == 0 else p.brass,
            7,
        )
        # Pale branching root stems are visible through the inspection glass.
        path = [polar(0.141 + 0.066 * sin(i * 1.836 + j), a - 27.0 * i, 5.434 + i * 0.132) for i in range(16)]
        tube(p, path, [0.086 - i * 0.003 for i in range(16)], p.timber, 8)
        for k in (5, 9, 12):
            tip = polar(0.263, a - 27.0 * k + 39.0, path[k][2] + 0.083)
            p.beam(path[k], tip, 0.046, JADE, n=6)
            p.drum(*tip, 0.051, 0.051, 0.089, HONEY if j == k % 3 else p.orange, 7)
    revolved(p, [(5.247, 0.314), (5.305, 0.525), (5.452, 0.491), (5.588, 0.392)], TILE, 20)
    loop(p, 0.394, 5.546, 0.102, 0.064, p.brass)
    loop(p, 0.522, 5.326, 0.061, 0.104, WHITE)
    loop(p, 0.464, 5.279, 0.056, 0.031, TEAL)
    for j in range(6):
        at = polar(0.281, 60.0 * j, 7.454)
        p.drum(*at, 0.057, 0.057, 0.173, TEAL, 8)


def cluster(p):
    """Five unevenly branching racemes instead of a single symmetric lamp."""
    rng = Random(144)
    stem = cubic((0.0, 0.0, 5.368), (0.113, 0.17, 5.004), (-0.091, -0.16, 4.944), (0.084, 0.0, 4.589), 8)
    tube(p, stem, [0.226 - 0.018 * i for i in range(9)], p.leaf, 9)
    for j, (angle, r, h) in enumerate(
        (
            (23.0, 1.28, 4.52),
            (97.0, 0.83, 4.31),
            (149.0, 1.61, 4.81),
            (211.0, 0.918, 4.318),
            (284.0, 1.298, 4.675),
        )
    ):
        q = p.moved(yaw=angle)
        tip = (r, 0.183 * r, h)
        root = (0.0, 0.0, 5.147 - j * 0.052)
        path = cubic(root, (r * 0.314, -0.193, 5.117), (0.893 * r, 0.024 * r, 5.012), tip, 9)
        tube(q, path, [0.097 - i * 0.008 for i in range(10)], JADE, 7)
        # Last, broad petal opens downward, the smaller buds in sequence.
        blossom = q.moved(*tip, yaw=j * 49.0)
        h0 = 0.471 if h > 4.4 else 0.357
        bud(blossom, h0, h0 * 0.522, j * 8 + 1, BERRY if j != 2 else WHITE)
        for k in range(2):
            node = sample(path, 0.507 + k * 0.212)
            side = (-1) ** (j + k)
            end = along(node, (0.192, 0.337 * side, -0.167), r * 0.813)
            shoot = cubic(
                node,
                along(node, (0.0, 0.2 * side, 0.051), 1.0),
                along(end, (-0.107, -0.017 * side, 0.155), 1.0),
                end,
                6,
            )
            tube(q, shoot, [0.041 - 0.004 * i for i in range(7)], p.leaf, 6)
            bud(q.moved(*end), 0.273, 0.144, k * 3 + j, CLAY if k else BERRY)
        radius = r * 0.832
        drape = cubic(root, (0.535, 0.095, 5.047), (0.716, -0.577, 5.064), (radius, -0.561, 4.991), 7)
        blade(q, drape, 0.201, 17 + j * 14, twist=-0.943, roll=0.161, fluted=0.18)
        a = sample(path, 0.31)
        tendril = cubic(
            a,
            along(a, (0.456, 0.031, 0.0), 1.0),
            (0.772 * r, -0.194, h - 0.238),
            (0.671 * r, -0.112, h - 0.386),
            11,
        )
        frond(q, tendril, 0.214, 10, j * 52)
        # A sparse drop of nectar reflects the same warm colour as the
        # specimen lamps. Keep it clear of the secondaries in the arc.
        for k in range(3):
            theta = k * 120.0 + angle
            glide = min(rng.uniform(0.208, 0.376), h - h0 - 3.807)
            tail = cubic(
                (0.0, 0.0, -0.819 * h0),
                polar(0.137, theta, -0.812 * h0),
                polar(0.182, theta + 13.0, -h0 - glide * 0.543),
                polar(0.129, theta + 27.0, -h0 - glide),
                5,
            )
            tube(blossom, tail, 0.012, p.orange, 5)
            blossom.drum(*tail[-1], 0.034, 0.034, 0.079, HONEY if k == 1 else WHITE, 7)
    # A larger, still-opening centre blooms toward the traveller below.
    centre = p.moved(*stem[-1])
    for j in range(7):
        a = centre.moved(yaw=51.43 * j)
        r = 0.382 + 0.094 * cos(j * 2.51)
        petal(
            a,
            [(0.0, 0.0, 0.0), (0.213, 0.0, 0.0), (0.211, -0.062, -0.368), (r, 0.131, -0.352)],
            0.163,
            WHITE if j % 3 else p.orange,
            n=7,
            curl=0.411,
        )
    revolved(centre, [(-0.26, 0.048), (-0.201, 0.093), (-0.048, 0.077), (0.048, 0.106)], p.orange, 9)
    bud(centre.moved(z=-0.21), 0.411, 0.172, 51, BERRY)


def orchid(p):
    bell = p.moved(X, Y)
    suspension(bell)
    chamber(bell)
    cluster(bell)
