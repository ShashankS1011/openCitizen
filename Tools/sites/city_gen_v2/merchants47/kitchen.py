"""Ladle, tea and brine trades. All dimensions in metres.

Bowls and tea stations are registered to the original meal trays, preserving
the existing crockery, stools, payment pad and the cook's aisle.
"""

from __future__ import annotations

from math import pi, sin, cos
from random import Random
from ..nightlane.metal import radial, cubic
from .cloth import bolt
from .nursery import garland, herb_tub
from .maintenance import braid

# Hot broth only. Tray 1 is the empty setting.
TRAYS = ((-0.273, -8.0), (0.847, 6.0), (1.967, -11.0))


def oil(p, r, h, body, seal):
    p.lathe(
        [
            (-0.003, 0.746 * r),
            (0.061 * h, r),
            (0.614 * h, 0.991 * r),
            (0.788 * h, 0.467 * r),
            (0.904 * h, 0.463 * r),
            (0.917 * h, 0.523 * r),
        ],
        body,
        11,
    )
    p.drum(0.0, 0.0, h * 0.92, 0.524 * r, 0.524 * r, 0.154 * h, seal, 9)
    p.ring(0.0, 0.0, h * 0.213, r * 1.044, r * 1.044, r * 0.114, h * 0.16, seal, 12)
    p.ring(0.0, 0.0, h * 0.447, r * 1.033, r * 1.033, r * 0.129, h * 0.044, seal, 12)


def pickling_jar(q, r, h, body, trim):
    q.lathe(
        [
            (-0.003, r * 0.781),
            (0.07 * h, 0.846 * r),
            (0.243 * h, 0.912 * r),
            (0.531 * h, r),
            (0.687 * h, r * 0.978),
            (0.816 * h, 0.738 * r),
            (0.926 * h, 0.703 * r),
        ],
        body,
        15,
    )
    # Lid tucks over the lip. The paper is pinned beneath a separate
    # copper band, with a braided cord and tag tilted in the prevailing wind.
    q.drum(0.0, 0.0, 0.876 * h, 0.831 * r, 0.831 * r, 0.074 * h, trim, 15)
    q.ring(0.0, 0.0, 0.713 * h, r, 0.991 * r, 0.176 * r, 0.06 * h, trim, 16)
    q.lathe(
        [(0.888 * h, 0.738 * r), (0.949 * h, 0.812 * r), (0.979 * h, 0.349 * r), (h, 0.311 * r)],
        q.woodgrain,
        12,
    )
    for yaw in (-7.0, 19.0):
        a = q.moved(yaw=yaw)
        a.beam((0.0, -0.737 * r, 0.836 * h), (0.0, -0.994 * r, 0.627 * h), 0.017, q.linen, n=5)
        a.elevation(0.0, -0.969 * r, 0.576 * h).moved(yaw=yaw * 0.391).plate(
            0.419 * r, 0.221 * h, 0.015, q.linen, 0.011
        )
        if yaw < 0:
            a.elevation(0.0, -0.993 * r, 0.614 * h).box(
                0.0, 0.0, 0.007, 0.247 * r, max(0.032 * h, 0.01), 0.018, q.wine, cut=0.002
            )


def kettle(p, r=0.123, paint=None):
    if paint is None:
        paint = p.indigo
    p.lathe(
        [
            (-0.002, 0.704 * r),
            (0.211 * r, 0.959 * r),
            (0.656 * r, r),
            (0.822 * r, 0.912 * r),
            (1.058 * r, 0.616 * r),
        ],
        paint,
        16,
    )
    p.ring(0.0, 0.0, 0.166 * r, 0.944 * r, 0.944 * r, r * 0.119, r * 0.087, p.brass, 16)
    p.ring(0.0, 0.0, 0.649 * r, 1.036 * r, 1.036 * r, r * 0.131, r * 0.074, p.brass, 16)
    p.lathe([(0.983 * r, 0.735 * r), (1.123 * r, 0.538 * r), (1.184 * r, 0.117 * r)], p.brass, 14)
    p.drum(0.0, 0.0, 1.218 * r, 0.157 * r, 0.157 * r, 0.203 * r, p.woodgrain, 8)
    for i in (-1.0, 1.0):
        a = p.moved(yaw=i * 90.0)
        a.beam((r * 0.777, 0.0, 0.746 * r), (0.011 + r, 0.0, 0.935 * r), 0.031, p.brass, n=7)
    v = p.section(0.0, 0.0, 0.937 * r)
    v.cable(radial(0.0, 180.0, r * 1.072, 12, ry=1.136 * r), 0.019, p.woodgrain, 7)
    v.cable(radial(52.0, 126.0, r * 1.072, 6, ry=1.136 * r), 0.029, p.hide, 7)
    t = p.moved(yaw=13.0)
    path = cubic(
        (0.714 * r, 0.0, 0.364 * r),
        (1.517 * r, 0.0, 0.336 * r),
        (1.305 * r, 0.0, 1.057 * r),
        (r * 1.643, 0.0, 1.172 * r),
        8,
    )
    t.cable(path, lambda f: (0.471 - f * 0.26) * r, paint, 10)
    a = t.along(path[-1], (1.928 * r, 0.0, 1.266 * r))
    a.drum(0.0, 0.0, 0.0, 0.143 * r, 0.143 * r, 0.151 * r, p.brass, 10)
    a.drum(0.0, 0.0, 0.086 * r, 0.098 * r, 0.098 * r, 0.052 * r, p.woodgrain, 9)


def cup(q, r, h, body):
    q.lathe(
        [
            (-0.003, r * 0.584),
            (0.139 * h, r * 0.594),
            (0.346 * h, r * 0.772),
            (0.871 * h, 0.988 * r),
            (0.965 * h, r),
            (h, r * 0.837),
            (0.401 * h, r * 0.578),
        ],
        body,
        12,
    )
    q.drum(0.0, 0.0, 0.784 * h, 0.852 * r, 0.852 * r, 0.019, q.woodgrain, 12)
    q.ring(0.0, 0.0, 0.828 * h, r * 1.014, r * 1.014, 0.092 * r, 0.068 * h, q.brass, 12)


def bao(q, seed, r):
    q.lathe(
        [
            (-0.004, r * 0.612),
            (0.195 * r, 0.948 * r),
            (0.782 * r, r),
            (0.988 * r, 0.659 * r),
            (1.221 * r, 0.286 * r),
        ],
        q.linen,
        9,
    )
    for j in range(5):
        a = q.moved(yaw=72.0 * j + seed)
        a.beam((0.921 * r, 0.0, 0.519 * r), (0.219 * r, 0.152 * r, 1.208 * r), 0.01, q.linen, n=5)
    q.drum(0.0, 0.0, 1.182 * r, 0.119 * r, 0.119 * r, 0.181 * r, q.wine, 6)


def basket_pot(q, r, n=3):
    pitch = 0.096
    for j in range(n):
        p = q.moved(z=pitch * j, yaw=j * 17.0)
        p.lathe(
            [
                (-0.013, r * 0.923),
                (0.011, r),
                (0.084, r),
                (0.096, r * 0.977),
                (0.091, r * 0.917),
                (0.043, r * 0.909),
            ],
            p.timber,
            18,
        )
        for z in (0.022, 0.079):
            p.ring(0.0, 0.0, z, 1.02 * r, 1.02 * r, 0.148 * r, 0.012, p.woodgrain, 18)
        for i in range(3):
            a = p.moved(yaw=i * 120 + 13.0)
            a.box(r, 0.0, 0.046, 0.01, 0.026, 0.074, p.linen, cut=0.004)
    for i in range(5):
        p = q.moved(yaw=i * 72.0)
        bao(p.moved(x=0.594 * r, z=n * pitch - 0.053), i, 0.271 * r)
    bao(q.moved(z=n * pitch - 0.053), 3.0, 0.312 * r)


def supper(q, seed, *, garnished=True):
    """The top of the stock is at Z=0. Noodles reach down into it."""
    p = q.moved(yaw=41 * seed)
    for j in range(4):
        path = []
        for i in range(15):
            t = i / 14.0
            x = -0.107 + 0.197 * t
            y = (j - 1.5) * 0.031 + 0.019 * sin(2.91 * pi * t + seed)
            z = -0.003 + 0.011 * sin(t * pi) ** 0.66 * (0.91 + 0.291 * cos(13.0 * t + j))
            path.append((x, y, z))
        p.cable(path, 0.008, p.linen, 5)
    for i in range(2):
        a = q.moved(yaw=-68 + 89 * i + 16 * seed).moved(0.074, 0.0, yaw=9 * i + 10.0)
        a = a.pitched(11.0 - 21 * i)
        a.lathe([(-0.013, 0.032), (0.007, 0.039), (0.013, 0.034)], a.linen, 12)
        a.drum(0.0, 0.0, 0.013, 0.022, 0.022, 0.008, a.orange, 10)
    if not garnished:
        return
    rng = Random(seed)
    for i in range(14):
        a = q.moved(yaw=rng.uniform(0.0, 360.0)).moved(x=rng.uniform(0.006, 0.118))
        a.ring(0.0, 0.0, 0.006, 0.014, 0.012, 0.006, 0.017, a.leaf, 6)
    for i in range(3):
        a = q.moved(yaw=96 + i * 24 + seed).moved(x=0.109)
        a.box(0.0, 0.0, 0.003, 0.033, 0.029, 0.017, a.wine, cut=0.008)


def rollcloth(q, w, depth, hue):
    q.box(0.0, 0.0, 0.007, w, depth, 0.022, q.linen, cut=0.009)
    a = q.moved(yaw=6.0)
    a.box(0.0, 0.0, 0.024, w, depth, 0.018, q.linen, cut=0.008)
    for i in (-0.29, 0.24):
        a.box(0.0, i * depth, 0.027, w + 0.003, 0.013, 0.018, hue, cut=0.003)


def broth(m):
    for i, (x, yaw) in enumerate(TRAYS):
        p = m.moved(x, 0.981, 1.077, yaw=yaw)
        # Rim collars, turned ceramic footings and a pair of chopstick rests.
        a = p.moved(-0.058, 0.0, 0.02)
        a.ring(0.0, 0.0, 0.109, 0.147, 0.147, 0.012, 0.008, m.indigo, 18)
        if i != 1:
            supper(a.moved(z=0.10085), i + 1)
        b = p.moved(0.151, 0.047, 0.02)
        b.drum(0.0, 0.0, 0.079, 0.047, 0.047, 0.008, m.woodgrain, 11)
        b.ring(0.0, 0.0, 0.083, 0.051, 0.051, 0.007, 0.007, m.wine, 14)
        if i == 1:
            rollcloth(p.moved(0.134, -0.095, 0.021, yaw=-16.0), 0.121, 0.094, m.indigo)
            for j in range(2):
                b.beam(
                    (-0.273, -0.147 + j * 0.011, 0.011),
                    (-0.101, 0.14 + j * 0.018, 0.019),
                    0.011,
                    m.woodgrain,
                    n=5,
                )
    a = m.moved(0.279, 1.026, 1.073, yaw=-7.0)
    a.box(0.0, 0.0, 0.019, 0.316, 0.284, 0.043, m.woodgrain, cut=0.02)
    a.box(0.0, 0.0, 0.033, 0.302, 0.265, 0.022, m.timber, cut=0.009)
    for j, (x, y, mat) in enumerate(
        ((-0.073, 0.044, m.wine), (0.048, 0.044, m.indigo), (0.099, -0.063, m.enamel))
    ):
        oil(a.moved(x, y, 0.042), 0.052, 0.241 - 0.039 * j, mat, m.linen)
    cup(a.moved(-0.034, -0.077, 0.043), 0.061, 0.079, m.enamel)
    basket_pot(m.moved(1.409, 1.428, 1.075), 0.151, 2)
    rollcloth(m.moved(1.487, 1.0, 1.075, yaw=11.0), 0.213, 0.184, m.wine)
    # Folded napkins on the near return. Hand width between each place.
    a = m.moved(-0.627, 1.316, 1.075, yaw=-3.0)
    for i in range(3):
        rollcloth(a.moved(z=0.035 * i, yaw=-i * 4), 0.127, 0.242, m.indigo)
    # Brass-socket hanging display crosses only the service counter.
    q = m.elevation(-0.622, 0.261, 2.748)
    q.box(0.0, 0.0, -0.064, 0.131, 0.122, 0.163, q.woodgrain, cut=0.013)
    q.beam((0.0, 0.375, -0.117), (0.0, 0.0, 0.0), 0.027, q.brass, n=7)
    q.beam((0.0, 0.0, 0.0), (0.641, 0.0, 0.0), 0.037, q.woodgrain, n=7)
    q.beam((0.641, 0.0, 0.0), (0.641, 0.371, -0.112), 0.027, q.brass, n=7)
    for i, x in enumerate((0.067, 0.285, 0.562)):
        garland(q.moved(x, 0.0, 0.0), 31 + i, (10, 7, 5)[i])


def pantry(m):
    """Blocked end of the old broth shop. Re-use the two blank structural
    bays for pickling spices. The grille and red control door stay uncovered.
    """
    a = m.moved(3.0, 0.0, yaw=90.0)
    p = a.elevation()
    wings(p.moved(1.547, 3.314), 2.486)
    for x in (0.423, 1.477, 2.363):
        p.box(x, 1.371, -0.01, 0.067, 1.702, 0.16, p.woodgrain, cut=0.013)
    for j, (x, w, z) in enumerate(((1.406, 2.102, 0.676), (1.491, 1.886, 1.274))):
        q = p.moved(x, z, 0.0)
        q.box(0.0, 0.0, 0.016, w, 0.066, 0.438, p.woodgrain, cut=0.013)
        q.box(0.0, 0.031, 0.042, w - 0.062, 0.037, 0.358, p.timber, cut=0.011)
        q.box(0.0, 0.114, 0.211, w - 0.017, 0.043, 0.031, p.timber, cut=0.013)
        for sign in (-1.0, 1.0):
            u = sign * (w * 0.5 - 0.087)
            q.beam((u, -0.247, -0.061), (u, 0.0, 0.167), 0.031, p.woodgrain, n=6)
            q.beam((u, 0.0, 0.192), (u, 0.179, 0.211), 0.031, p.timber, n=6)
    for i, x in enumerate((0.583, 0.977, 1.353, 1.776, 2.198)):
        pickling_jar(
            a.moved(x, -0.049, 0.724, yaw=(1, 37, -32, -11, 19)[i]),
            0.188,
            0.389 + 0.033 * (i % 3),
            p.wine if i in (0, 3) else p.indigo,
            p.linen,
        )
    for i, x in enumerate((0.75, 1.068, 1.344)):
        pickling_jar(a.moved(x, -0.056, 1.322, yaw=i * 19.0), 0.134, 0.324 - 0.036 * i, p.linen, p.wine)
    herb_tub(a.moved(1.955, -0.037, 1.322), 0.79, 0.227, 0.199, Random(5771), flowers=False)
    p.box(1.196, 2.267, 0.033, 1.774, 0.094, 0.147, p.woodgrain, cut=0.024)
    for i, x in enumerate((0.472, 0.764, 0.979, 1.231, 1.768)):
        p.beam((x, 2.267, 0.075), (x, 2.267, 0.148), 0.021, p.brass, n=6)
        garland(p.moved(x, 2.267, 0.143), i + 14, 6 + i % 3)


def wings(p, w):
    """Hand-tensioned offcut of a port sail. One high corner with a
    short strap, a slack bound runner and a folded return at the other.
    """

    def point(u, v):
        lift = 0.061 + 0.146 * sin(pi * u) ** 0.729
        xo = 0.126 * (u - 0.5) * v + 0.061 * v * v
        rocker = (0.076 + 0.192 * u) + 0.068 * sin(u * 3.161 * pi)
        sag = v * (lift + rocker) + (0.104 - 0.087 * u) * sin(pi * v)
        sway = 0.023 * v * sin(u * 18.61 + v)
        return ((u - 0.5) * w + xo, -sag + sway, -0.052 + v * (0.477 + 0.243 * u))

    def stripe(i, j):
        if i in (2, 29, 30) or j in (1, 9):
            return p.linen
        if i == 5 or i == 8:
            return p.wine
        return p.fabric

    bolt(p, point, 32, 11, stripe, edge=(0.0, 1.0, 0.0))
    for s in (0.0, 1.0):
        a = point(s, 0.0)
        b = point(s, 1.0)
        p.box(a[0], -0.14, -0.037, 0.113, 0.414, 0.128, p.woodgrain, cut=0.011)
        p.beam(a, b, 0.052, p.woodgrain, n=7)
        p.beam((a[0], -0.312, -0.054), b, 0.027, p.brass, n=6)
        p.drum(*b, 0.041, 0.041, 0.054, p.brass, 8)
        p.beam((a[0], -0.017, -0.049), (0.0, -0.017, -0.049), 0.039, p.woodgrain, n=7)
    edge = [point(i / 32, 1.0) for i in range(33)]
    p.cable(edge, 0.028, p.hide, 7)
    for i, (x, y, z) in enumerate(edge[:-1:3]):
        d = 0.153 if i > 6 else 0.096
        p.beam((x, y, z), (x + 0.006, y - d, z - 0.039), 0.013, p.linen, n=5)
        p.drum(x + 0.006, y - d, z - 0.037, 0.022, 0.022, 0.041, p.brass, 7)
    # Lowered parasol tie at the free corner. Keep behind the front
    # rail until the final loop so the hatch can still open.
    x, y, z = edge[-1]
    braid(
        p,
        [
            (x, y, z),
            (x - 0.196, y - 0.246, z - 0.077),
            (x + 0.109, -0.497, 0.081),
            (x - 0.137, -0.291, -0.017),
        ],
        0.022,
        p.hide,
        12,
    )
    p.beam((x, y, z), (x - 0.04, y - 0.101, z - 0.134), 0.019, p.hide, n=6)
    p.cable(
        radial(2.0, 362.0, 0.088, 11, z - 0.134, centre=(x - 0.041, y - 0.219), ry=0.119),
        0.016,
        p.hide,
        6,
        False,
    )
