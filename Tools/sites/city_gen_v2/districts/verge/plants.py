"""Folded leaves with real thickness for opaque, one-sided materials.

Plants are deterministic in the part's local frame. Arcing blades and
spiral shoots share a physical stem or penetrate the soil, even on slopes.
"""

from __future__ import annotations
from math import pi, sin, cos
from random import Random

GOLDEN = 2.39996323


def leaf(q, seat, angle, length, height, width, bow, turn, coat, *, full=True):
    """A tapered blade with an offset midrib and a strongly cupped margin."""
    x, y, z = seat
    c, s = cos(angle), sin(angle)

    def pt(t, u, lift):
        d = length * t
        w = u + turn * length * sin(pi * t)
        return (x + c * d - s * w, y + s * d + c * w, z + t * height + bow * sin(pi * t) + lift)

    rows = []
    stations = ((0.115, 0.46), (0.418, 1.0), (0.766, 0.579)) if full else ((0.23, 0.752), (0.664, 0.777))
    if full is None:
        stations = ((0.391, 0.936),)
    for t, k in stations:
        w = width * k
        lean = w * (0.15 + turn * 2.7) * (t - 0.24)
        vein = max(w * 0.34, 0.008)
        rows.append([pt(t, -w, -lean), pt(t, 0.0, -0.018 - w * 0.12), pt(t, w, lean), pt(t, 0.0, vein)])
    # The section normal follows the blade. Leave no reverse duplicates.
    q.loft(rows, coat, caps=False)
    tip = pt(1.0, 0.0, 0.0)
    for i in range(4):
        q.face((seat, rows[0][i], rows[0][i - 1]), coat)
        q.face((tip, rows[-1][i - 1], rows[-1][i]), coat)


def rosette(q, x, y, z, r, h, seed, *, n=17, broad=False):
    """Low fountain of older recurved blades and upright younger growth."""
    rand = Random(6109 + seed * 137)
    for i in range(n):
        t = (i + 0.438) / n
        a = i * GOLDEN + seed * 0.819 + rand.uniform(-0.278, 0.278)
        reach = r * (1.0 - 0.614 * t**1.77) * rand.uniform(0.721, 1.056)
        rise = h * (0.051 + 0.949 * t**1.46) * rand.uniform(0.624, 1.037)
        bow = h * (0.267 - 0.143 * t) * rand.uniform(0.52, 1.21)
        w = r * rand.uniform(0.132, 0.294) if broad else r * rand.uniform(0.053, 0.171)
        material = q.sage if rand.random() < 0.21 else q.leaf
        leaf(
            q,
            (x + 0.024 * cos(a), y + 0.024 * sin(a), z),
            a,
            reach,
            rise,
            w,
            bow,
            rand.uniform(-0.229, 0.229),
            material,
            full=(i % 4 != 0 if broad else None if i % 2 else False),
        )


def blossoms(q, x, y, z, h, seed, paint, n=3):
    """Sparse hanging flowers on long copper-coloured stems."""
    rand = Random(47 + seed)
    for i in range(n):
        a = i * GOLDEN + seed * 0.327
        dx, dy = 0.109 * cos(a), 0.109 * sin(a)
        hh = rand.uniform(0.669, 1.0) * h
        tip = (x + dx, y + dy, z + hh)
        q.beam((x, y, z), tip, 0.016, q.sage, n=5)
        f = q.moved(*tip)
        f.lathe([(-0.043, 0.012), (0.017, 0.039), (0.057, 0.009)], paint, 6)
        f.drum(0.0, 0.0, 0.059, 0.016, 0.016, 0.032, q.brass, 5)
        for j in range(3):
            b = a + j * (pi * 2.0 / 3.0)
            leaf(f, (0.0, 0.0, 0.008), b, 0.087, 0.039, 0.041, 0.018, 0.087, paint, full=None)


def bush(q, x, y, z, h, r, seed, *, stems=3, levels=5):
    """Upright clustered stems with uneven pairs of lanceolate leaves."""
    rand = Random(199 + seed * 71)
    for k in range(stems):
        a = seed * 0.761 + k * GOLDEN
        d = r * rand.uniform(0.14, 0.36)
        ht = h * (1.0 - 0.346 * k / max(1, stems - 1))
        dx, dy = d * cos(a), d * sin(a)
        tip = (x + dx, y + dy, z + ht)
        q.beam((x, y, z), tip, 0.029, q.sage, n=5)
        for i in range(levels):
            u = 0.259 + 0.727 * i / max(1, levels - 1)
            pt = (x + u * dx, y + u * dy, z + ht * u)
            for side in (0.0, pi):
                reach = r * (0.646 - 0.233 * u) * rand.uniform(0.843, 1.171)
                rise = h * rand.uniform(0.019, 0.124)
                leaf(
                    q,
                    pt,
                    a + i * 1.944 + side,
                    reach,
                    rise,
                    0.23 * reach,
                    0.092 * h,
                    rand.uniform(-0.113, 0.113),
                    q.sage if (i + seed) % 5 == 1 else q.leaf,
                    full=False,
                )


def palm(q, x, y, z, h, r, seed):
    """A leaning fan of high broad foliage. The skirt shades the root bed."""
    head = (x - 0.102, y + 0.048, z + h * 0.611)
    q.beam((x, y, z), head, 0.146, q.wood, n=8)
    for i in range(7):
        t = 0.195 + 0.116 * i
        f = q.moved(x - 0.102 * t, y + 0.048 * t, z + h * 0.611 * t)
        f.drum(0.0, 0.0, 0.0, 0.084, 0.084, 0.039, q.sage if i % 3 else q.wood, 7)
    rand = Random(97 * seed)
    for i in range(19):
        a = seed * 0.61 + i * GOLDEN
        t = (i + 0.5) / 19.0
        direction = a + rand.uniform(-0.18, 0.18)
        length = r * (1.0 - 0.62 * t**1.6) * rand.uniform(0.84, 1.0)
        rise = h * (-0.112 + 0.486 * t)
        offset = 0.087 * sin(a)
        root = head[0], head[1], head[2] - 0.096 + offset
        leaf(
            q,
            root,
            direction,
            length,
            rise,
            0.129 * length + 0.041,
            0.217 * h - 0.135 * h * t,
            0.134 * sin(i * 3.03),
            q.leaf if i % 4 else q.sage,
        )


def trail(q, x, y, z, h, seed, *, n=11):
    """A trailing plant hangs from a shelf, each leaf meeting the same vine."""
    path = [
        (x + 0.043 * sin(1.317 * i + seed), y + 0.026 * cos(1.83 * i + seed), z - h * i / n)
        for i in range(n + 1)
    ]
    q.cable(path, 0.024, q.sage, 5)
    for i, p in enumerate(path):
        edge = 1.0 - 0.59 * i / n
        leaf(
            q,
            p,
            -0.521 if (i + seed) % 2 else pi + 0.521,
            0.154 * edge,
            -0.092 * edge,
            0.073 * edge,
            0.034,
            -0.193,
            q.leaf,
            full=False,
        )


def fringe(q, x, y, z, r, h, seed, n=13):
    """Thin sprays of grass lying over the edge of a raised bed."""
    rand = Random(37 * seed + 111)
    for i in range(n):
        a = rand.uniform(-pi - 0.11, 0.11)
        length = r * rand.uniform(0.51, 1.04)
        leaf(
            q,
            (x + 0.049 * cos(a), y + 0.092 * sin(a), z),
            a,
            length,
            h * rand.uniform(-0.389, 0.956),
            0.034,
            0.219 * h + 0.081,
            -0.18,
            q.sage if (i + seed) % 3 == 0 else q.leaf,
            full=None,
        )
