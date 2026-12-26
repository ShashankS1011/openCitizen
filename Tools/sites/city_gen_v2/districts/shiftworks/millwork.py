"""Pressed metal, sealed rooms and occupied edges for the industrial terraces.

Face local -Y, with X across the face. Depth here runs out into the air.
All the dimensioned openings use the city room shader and its own UVs.
"""

from __future__ import annotations

from math import cos, sin, pi

from ...windward import panes


def room(p, x, z, width, height, depth, seed, *, solid=True, trim=None):
    """Set a sealed bay in a steel cassette with a storm transom and a sill."""
    side = p.trim if trim is None else trim
    p.box(x, -depth + 0.137, z, width, 0.238, height, p.darkport, solid)
    panes.window(p, x, -depth, z, width - 0.18, height - 0.16, seed % 16, (seed // 5) % 4)
    for d in (-1, 1):
        p.box(x + (width * 0.5 - 0.063) * d, -depth + 0.012, z, 0.126, 0.148, height, p.graphite)
    p.box(x, -depth - 0.024, z - height * 0.5 + 0.061, width, 0.26, 0.122, side)
    p.box(x, -depth, z + height * 0.5 - 0.052, width, 0.157, 0.104, p.graphite)
    # Sash positions are independent of the camera, room lighting and neighbours.
    for i in range(1, 1 + int(width / 2.42)):
        step = width / (1 + int(width / 2.42))
        p.box(x - width * 0.5 + i * step, -depth - 0.019, z, 0.075, 0.085, height - 0.182, p.slate)
    if height > 2.1:
        p.box(x, -depth - 0.032, z + height * 0.286, width - 0.104, 0.109, 0.081, p.slate)
    if seed % 4 == 1:
        p.box(
            x + width * 0.174,
            -depth - 0.069,
            z + height * 0.5 - 0.029,
            width * 0.37,
            0.044,
            0.052,
            p.lit,
        )


def rail(p, x, z, width, depth, paint, *, tall=1.12):
    """Connecting handrail. Stanchions extend into the edge of the slab."""
    posts = max(1, round(width / 2.66))
    p.box(x, -depth, z + tall, width + 0.035, 0.103, 0.077, paint)
    for j in range(posts + 1):
        p.box(
            x + width * (j / posts - 0.5),
            -depth,
            z + tall * 0.47,
            0.094,
            0.109,
            tall * 1.082,
            p.graphite,
        )
    p.box(x, -depth - 0.043, z + tall * 0.47, width, 0.062, 0.60, p.slate)
    p.box(x - width * 0.22, -depth - 0.082, z + tall * 0.47, width * 0.51, 0.053, 0.37, paint)


def cowl(p, x, z, width, height, depth, coat, *, n=4):
    """Louvers over a dark intake throat, set in a return hood."""
    p.box(x, -depth + 0.112, z, width, 0.22, height, p.black, True)
    for hand in (-1, 1):
        p.box(x + hand * (width * 0.5 - 0.079), -depth - 0.074, z, 0.163, 0.405, height, coat)
    for i in range(n):
        p.moved(x, -depth - 0.114, z + ((i + 0.5) / n - 0.5) * height).pitched(25.0).box(
            0.0,
            0.0,
            0.0,
            width - 0.18,
            0.415,
            min(0.156, height / n * 0.29),
            p.trim if i else p.slate,
        )


def grow(p, x, y, z, width, seed):
    """A shallow rain bed with folded leaves, different along each sill."""
    p.box(x, y, z + 0.167, width, 0.524, 0.352, p.deck, True, cut=0.094)
    p.box(x, y, z + 0.333, width + 0.023, 0.565, 0.095, p.bronze, cut=0.08)
    # Folded, pointed blades. Both sides catch light from the street and roof.
    n = max(4, round(3.2 * width))
    for j in range(n):
        u = x + width * 0.884 * ((j + 0.5) / n - 0.5)
        a = 2.39996 * (seed * 3 + j)
        h = 0.54 + 0.252 * sin(7 * a)
        delta = 0.324 * cos(a)
        width0 = 0.184 + 0.034 * cos(5 * a)
        start = (u, y + 0.126 * sin(a), z + 0.319)
        tip = (u + delta, y + 0.42 * sin(a), z + 0.536 + h)
        mid = (u + 0.45 * delta, y + 0.178 * sin(a), z + 0.495 + 0.68 * h)
        left = (mid[0] - width0, mid[1] + 0.089, mid[2] - 0.098)
        right = (mid[0] + width0, mid[1] + 0.089, mid[2] - 0.058)
        for a, b, c in ((start, mid, left), (start, right, mid), (left, mid, tip), (mid, right, tip)):
            slot = p.sage if j % 3 == 1 else p.leaf
            p.face((a, b, c), slot)
            p.face((c, b, a), p.leaf)


def linen(p, x, z, width, depth, seed):
    """Loose canvas screens on a sagging wire, each with a stitched hem."""
    n = 3 + seed % 3

    def wire(u):
        return x + (u - 0.5) * width, -depth, z - 0.224 * sin(pi * u)

    p.cable([wire(i / 8.0) for i in range(9)], 0.047, p.trim, n=5)
    for j in range(n):
        paint = (p.linen, p.wine, p.indigo, p.fabric, p.oxide)[(seed + 2 * j) % 5]
        h = 0.62 + 0.15 * ((seed + 3 * j) % 6)

        def drape(t):
            a, b, c = wire((j + 0.08 + 0.84 * t) / n)
            flare = sin(2 * pi * t + 0.62 * j)
            return (
                (a, b, c + 0.020),
                (a + 0.056, b + 0.086 * flare, c - h * 0.54),
                (a - 0.039, b + 0.112 * flare - 0.125, c - h),
            )

        # Turn both sides into the breeze. These are unmasked opaque fabric.
        last = drape(0.0)
        for i in range(1, 4):
            now = drape(i / 3)
            for a, b, c, d in zip(last, last[1:], now, now[1:]):
                p.face((a, b, d, c), paint)
                p.face((a, c, d, b), paint)
            last = now
