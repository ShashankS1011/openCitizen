"""Folded opaque fronds and climbing stems for the high planted shelves.

The planters are under 1.6 m deep. Shape the fronds along the wall,
with an independently varied lean towards the open air in front.
"""

from __future__ import annotations

from math import ceil, cos, sin, pi
from random import Random


def leaf(p, root, span, rise, lean, turn, width, face, back):
    """Taper both ends to a point and give the central vein real thickness."""
    x, z, d = root
    length = max(0.01, (rise**2 + span**2) ** 0.5)
    nx, nz = rise / length, -span / length

    def ring(t, w):
        a = sin(pi * t)
        ox = x + span * t - nx * a * turn
        oz = z + rise * t - nz * a * turn
        od = d + t * lean + 0.046 * a
        return [
            (ox + w * nx, oz + w * nz, od),
            (ox, oz, od + 0.33 * w),
            (ox - w * nx, oz - w * nz, od),
            (ox, oz, od - 0.11 * w),
        ][::-1]

    bottom, top = ring(0.266, 0.72 * width), ring(0.742, 0.768 * width)
    last = bottom
    for edge in (ring(0.548, width), top):
        for j in range(4):
            p.face(
                (last[j], last[(j + 1) % 4], edge[(j + 1) % 4], edge[j]),
                face if j in (1, 2) else back,
            )
        last = edge
    end = (x + span, z + rise, d + lean)
    for j in range(4):
        tone = face if j in (1, 2) else back
        p.face((root, bottom[(j + 1) % 4], bottom[j]), tone)
        p.face((end, top[j], top[(j + 1) % 4]), tone)


def rosette(p, x, z, d, size, rng, reeds):
    colours = (p.leaf, p.sage, p.leaf, p.fabric)
    lean = rng.uniform(-0.15, 0.15)
    for j in range(8 if reeds else 6):
        side = 1 - 2 * (j % 2)
        angle = (j // 2 + 0.37 + rng.uniform(-0.17, 0.17)) * (0.305 if reeds else 0.52)
        height = size * rng.uniform(0.71, 1.0) * (1.0 - 0.12 * angle)
        dx = height * sin(angle) * (0.48 if reeds else 0.77) * side + height * lean
        point = (x + rng.uniform(-0.05, 0.05), z - 0.055, d + rng.uniform(-0.065, 0.065))
        leaf(
            p,
            point,
            dx,
            height * cos(angle),
            rng.uniform(-0.09, 0.108),
            height * 0.11 * side,
            min(0.23, height * rng.uniform(0.113, 0.184)),
            rng.choice(colours),
            p.fabric,
        )
    if rng.random() < 0.37:
        top = (x + lean * size, z + 0.78 * size, d + 0.125)
        p.beam((x, z - 0.05, d), top, 0.032, p.sage)
        for k in range(3):
            leaf(
                p,
                top,
                (k - 1) * 0.188,
                0.35 - abs(k - 1) * 0.11,
                0.017 * k,
                0.018 * (k - 1),
                0.057,
                p.orange if k else p.red,
                p.bronze,
            )


def trailing(p, x, z, d, rng):
    """Paired small leaves follow the stem down the outer lip of a trough."""
    n = rng.randint(5, 11)
    delay = rng.random() * 2 * pi
    nodes = [(x, z - 0.113, d - 0.19), (x, z + 0.061, d - 0.14), (x, z + 0.12, d)]
    for k in range(n):
        point = (x + 0.094 * sin(delay + k * 0.8), z - 0.177 * k, d + 0.012 * sin(k * 0.83))
        nodes.append(point)
        for side in (-1, 1):
            a = rng.uniform(0.13, 0.23) * (1.0 - 0.47 * k / n)
            leaf(
                p,
                point,
                a * side,
                -a * 0.79,
                -0.021,
                0.024,
                a * 0.46,
                p.sage if k % 3 else p.leaf,
                p.fabric,
            )
    p.cable(nodes, 0.025, p.leaf, n=4)


def fern(p, x, d, h, rng):
    """Cropped pennate leaves echo the plants on the solar side."""
    sign = rng.choice((-1, 1))
    nodes = [(x, -0.062, d)]
    height = max(0.49, h)
    for k in range(1, 8):
        t = k / 7
        a = (x + sign * height * t * t * 0.312, height * (t - 0.18 * t * t), d + 0.082 * t)
        nodes.append(a)
        for side in (-1, 1):
            size = height * (0.236 - 0.075 * t)
            leaf(
                p,
                a,
                side * size,
                0.61 * size,
                0.026,
                side * 0.026,
                0.23 * size,
                p.sage if k > 3 else p.leaf,
                p.fabric,
            )
    p.cable(nodes, 0.016, p.leaf, n=4)


def bed(p, x, z, width, seed, *, deep=False, fall=False, height=1.24):
    """Seat both the folded brise-soleil and the plant crowns on a sill."""
    rng = Random(seed)
    q = p.moved(x, z)
    lip = 0.77 if not deep else 1.476
    q.taper(
        0.0,
        -0.232,
        0.194,
        width,
        0.48,
        0.152,
        [(0.0, 0.077), (0.108, 0.0), (lip - 0.269, 0.012), (lip - 0.194, 0.078)],
        p.slate,
        True,
        n=1,
    )
    for side in (-1, 1):
        q.box(width * 0.324 * side, -0.209, 0.15, 0.168, 0.293, 0.341, p.graphite, True)
    q.box(0.0, -0.026, lip * 0.5 + 0.104, width - 0.19, 0.07, lip - 0.207, p.bronze)
    q.box(0.0, -0.009, lip * 0.5 + 0.12, width - 0.37, 0.064, lip - 0.378, p.tire)
    q.box(0.0, -0.156, lip - 0.011, width - 0.18, 0.141, 0.063, p.hull, cut=0.05)
    q.box(0.04 * width, -0.311, lip + 0.002, width * 0.67, 0.035, 0.027, p.lit)
    n = max(2, ceil((width - 0.5) / (0.89 if deep else 0.72)))
    for i in range(n):
        cx = ((i + 0.5) / n - 0.5) * (width - 0.82)
        rosette(
            q, cx, 0.005, 0.661 if deep else lip - 0.2, height * rng.uniform(0.72, 1.11), rng, deep
        )
    if deep:
        for j in range(n + 1):
            cx = ((j + 0.5) / (n + 1) - 0.5) * (width - 0.66)
            if rng.random() < 0.48:
                fern(q, cx, lip - 0.235, height * rng.uniform(0.44, 0.66), rng)
            else:
                rosette(q, cx, 0.008, lip - 0.27, height * rng.uniform(0.36, 0.64), rng, False)
        for sign in (-1, 1):
            q.beam(
                (sign * width * 0.347, -0.408, lip - 0.268),
                (sign * width * 0.319, -0.941, 0.149),
                0.127,
                p.hull,
                0.15,
                True,
            )
    if fall:
        for j in range(1 + int(width / 2.48)):
            trailing(q, rng.uniform(-0.416, 0.416) * (width - 0.65), 0.047, lip + 0.047, rng)
