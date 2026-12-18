"""Shallow wind folds and saddle-shaped weather cloth in vertical XY frames."""

from __future__ import annotations

from math import sin, pi, tau


def bolt(q, point, nx, ny, colour, *, depth=0.008, edge=(0.0, 0.0, 1.0)):
    """Weave front, back and rolled edges with coincident loops.

    The first course runs left to right at the upper seam. Down the bolt
    runs in the negative Y direction or forward along the canopy.
    """
    front = [[point(i / nx, j / ny) for i in range(nx + 1)] for j in range(ny + 1)]
    back = [[tuple(v - depth * d for v, d in zip(p, edge)) for p in course] for course in front]
    for j in range(ny):
        for i in range(nx):
            slot = colour(i, j)
            q.face((front[j][i], front[j + 1][i], front[j + 1][i + 1], front[j][i + 1]), slot)
            q.face((back[j][i], back[j][i + 1], back[j + 1][i + 1], back[j + 1][i]), slot)
    for i in range(nx):
        q.face((front[0][i], front[0][i + 1], back[0][i + 1], back[0][i]), colour(i, 0))
        q.face((front[-1][i + 1], front[-1][i], back[-1][i], back[-1][i + 1]), colour(i, ny - 1))
    for j in range(ny):
        q.face((front[j + 1][0], front[j][0], back[j][0], back[j + 1][0]), colour(0, j))
        q.face((front[j][-1], front[j + 1][-1], back[j + 1][-1], back[j][-1]), colour(nx - 1, j))


def swag(q, w, h, face, stripe, *, seed=1.0, rake=0.0, wind=0.041, fold=0.033, split=0.0, n=16):
    """Hemmed cotton hanging from the centre of a rail. Rolled edge on the
    exposed side curls around the lower rope. Preserve the loaded top seam.
    """

    def point(t, f):
        dip = (0.016 + 0.009 * sin(seed)) * sin(t * pi)
        wave = sin((t * 2.11 + f * 0.091) * tau + seed)
        ripple = sin(t * tau * 3.127 + seed + 0.268 + f * 0.623)
        pleat = 0.497 * wave + 0.617 * ripple
        lift = 1.0 - split * (1.0 - abs(t - 0.5) * 2.0)
        x = w * (t - 0.5) * (0.986 - 0.027 * f) + rake * f * f + wind * 0.163 * sin(f * pi)
        y = -h * f * lift - dip + 0.022 * f * wave + 0.017 * (t - 0.5)
        z = 0.013 * ripple + fold * pleat * f + wind * f**1.23
        return x, y, z

    bolt(q, point, n, 9, lambda i, j: stripe if j == 7 or i == 1 else face)
    for u in (0.152, 0.837):
        x, y, z = point(u, 0.0)
        p = q.moved(x, y, z - 0.004)
        p.box(0.0, 0.006, 0.0, max(w * 0.064, 0.014), 0.074, 0.022, face, cut=0.004)
        p.drum(0.0, -0.021, 0.011, 0.009, 0.009, 0.006, q.brass, 7)
    return point


def eyebrow(q, w, fall, depth, colour, trim, *, bands=3):
    """Eyelets, load path and sagging canvas over the corner. Rear rod sits
    against a Night Lane equipment wall at Z=-0.09 m in the local drawing.
    """
    back = -0.036
    for s in (-1.0, 1.0):
        u = s * (w * 0.5 - 0.106)
        a = q.moved(u)
        a.box(0.0, -0.164, -0.054, 0.131, 0.474, 0.134, q.graphite, cut=0.014)
        a.beam((0.0, -0.36, -0.061), (0.0, -fall - 0.016, depth - 0.011), 0.036, q.steel, n=7)
        a.beam((0.0, 0.0, back), (0.0, -fall - 0.022, depth), 0.038, q.graphite, n=8)
        a.drum(0.0, -0.374, 0.02, 0.031, 0.031, 0.042, q.brass, 8)
        a.drum(0.0, -fall - 0.021, depth, 0.047, 0.047, 0.043, q.brass, 9)
    for z, y in ((back, 0.0), (depth, -fall)):
        q.beam((-w * 0.5, y, z), (w * 0.5, y, z), 0.049, q.graphite, n=8)

    def point(t, f):
        sag = sin(pi * f) * (0.037 * sin(t * 2 * pi) + 0.043)
        return (t - 0.5) * w, -fall * f + 0.018 - sag, back + f * (depth - back)

    bolt(
        q,
        point,
        bands * 8,
        5,
        lambda i, j: trim if i % 8 == 0 or i == bands * 8 - 1 else colour,
        edge=(0.0, 1.0, 0.0),
    )
    for i in range(bands):
        a = q.moved((i + 0.5 - bands * 0.5) * w / bands, -fall + 0.001, depth)
        swag(
            a,
            w / bands - 0.008,
            0.217 + 0.074 * (i % 2),
            colour,
            trim,
            seed=i * 1.24,
            wind=0.033,
            fold=0.015,
            n=10,
        )
        a.box(0.0, -0.023, -0.037, w / bands - 0.138, 0.037, 0.051, q.graphite)
        a.box(0.0, -0.046, -0.036, w / bands - 0.169, 0.018, 0.031, q.warm)
