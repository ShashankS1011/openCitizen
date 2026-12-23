"""Folded broadleaf crops and sea vegetables, fully opaque stem to blade."""

from math import pi, sin


def blade(q, h, reach, breadth, skin, segments=6, curl=0.0):
    # Join a rolled edge on both sides of a central rib in one loft.
    sections = []
    for i in range(segments + 1):
        t = i / segments
        x = reach * (t * t * 0.77 + 0.23 * t)
        y = breadth * curl * sin(t * 2.0 * pi)
        z = h * (1.617 * t - 0.617 * t * t)
        w = breadth * (0.083 + 0.88 * sin(pi * t) ** 0.728)
        sections.append([(x - w * 0.246, y, z), (x, y - w, z), (x + w * 0.175, y, z), (x, y + w, z)])
    q.loft(sections, skin)


def spray(q, height, reach, count=7, *, wet=False):
    for j in range(count):
        scale = 0.61 + 0.39 * ((j * 7 + 4) % 11) / 10.0
        f = q.moved(z=-0.008, yaw=43.0 + 137.52 * j)
        blade(
            f,
            height * scale,
            reach * (1.07 - scale * 0.31),
            min(0.059, reach * 0.274),
            f.sage if j % 3 == 0 else f.leaf,
            9 if wet else 6,
            curl=0.532 if wet else 0.082,
        )


def pot(q, r, h, skin, trim, n=14):
    q.lathe(
        [
            (-0.002, 0.701 * r),
            (0.08 * h, 0.761 * r),
            (0.74 * h, 0.918 * r),
            (0.862 * h, r),
            (0.962 * h, 0.99 * r),
        ],
        skin,
        n,
    )
    q.drum(0.0, 0.0, 0.939 * h, 1.011 * r, 1.011 * r, 0.108 * h, trim, n)
    q.drum(0.0, 0.0, 0.988 * h, 0.84 * r, 0.84 * r, 0.026 * h, q.tire, n)
    return q.moved(z=h)
