"""Washed goods, patched awnings and lashings from the district dyeworks."""

from __future__ import annotations

from math import cos, sin, pi, tau

from .cloth import bolt, swag
from .nursery import wicker, cordon
from .maintenance import braid


def rope(p, colour, w, r, y):
    def point(t):
        return ((t - 0.5) * w, y - 0.141 * sin(t * pi), 0.021 * sin(t * 2 * pi - 0.3))

    pts = [point(j / 19) for j in range(20)]
    p.cable(pts, r, colour, 6)
    return point


def drape(q, w, h, dye, cut, *, seed=2.0, rake=0.0, batik=False):
    """Traditional banded indigo. The fold and thickness carry around
    each pleat, so the teeth in the hem catch low light across the alley.
    """
    n = 18 if w < 0.5 else 26

    def point(t, f):
        sway = sin(2 * pi * t + seed * 0.173)
        turn = 0.67 * sin(t * 3.34 * tau + seed + f * 0.524) + 0.274 * sin(5.25 * t * tau + seed - f)
        x = w * (t - 0.5) * (0.985 - 0.034 * f) + rake * f * f + 0.048 * sin(pi * f) * sin(seed)
        y = (
            -h * f * (1.0 - cut * 0.118 * sway)
            - 0.012 * sin(pi * t)
            - 0.041 * t * f
            - 0.011 * sin(pi * turn) * f
        )
        z = 0.017 * sin(t * 4 * tau + seed) + (turn * 0.042 + 0.061 * f) * f
        return x, y, z

    def colour(i, j):
        k = min(i, n - 1 - i)
        band = abs(j - (8 - abs((i % 8) - 4) // 2))
        return (
            q.linen
            if k == 1 or not batik and j in (9, 11) or batik and band == 0
            else q.wine
            if batik and (j == 10 or k == 2 and j < 4)
            else dye
        )

    bolt(q, point, n, 13, colour)
    for x in (-0.323 * w, 0.294 * w):
        p = q.moved(x, -0.021, 0.0)
        p.box(0.0, 0.0, 0.0, 0.039, 0.092, 0.068, q.woodgrain, cut=0.009)
        p.box(0.0, -0.008, 0.0, 0.044, 0.028, 0.072, q.brass, cut=0.007)
    for j in range(1, n, 2):
        x, y, z = point(j / n, 1.0)
        lift = 0.024 + 0.046 * (1.0 - 0.379 * sin(j * 2.72 + seed))
        q.beam((x, y + 0.022, z - 0.006), (x + 0.008, y - lift, z + 0.017 * sin(j)), 0.011, q.linen, n=5)
        if j % 3:
            q.box(x + 0.007, y - lift, z + 0.017 * sin(j), 0.017, 0.029, 0.016, dye, cut=0.004)


def roll(q, length, r, colour, trim):
    q.drum(0.0, 0.0, 0.5 * length, r, r, length, colour, 12)
    for z in (length * 0.109, length * 0.827):
        q.ring(0.0, 0.0, z, r + 0.004, r + 0.004, 0.014, 0.023, trim, 12)
    for z in (0.0, length):
        q.drum(0.0, 0.0, z, 0.756 * r, 0.756 * r, 0.009, trim, 11)
        q.drum(0.0, 0.0, z, 0.439 * r, 0.439 * r, 0.014, colour, 9)


def basket(q, r, h):
    wicker(q, r, h, open_top=True)
    roll(q.moved(0.048, 0.012, h * 0.76).pitched(13.0), h * 0.721, r * 0.438, q.wine, q.linen)
    roll(q.moved(-0.053, 0.014, h * 0.687).pitched(-11.0), h * 0.787, r * 0.379, q.indigo, q.linen)
    q.lathe([(0.539 * h, r * 0.62), (0.78 * h, r * 0.88), (0.9 * h, r * 0.694)], q.linen, 9)

    # The top towel twists its quarter-turn out of the basket.
    def point(t, f):
        a = pi * min(1.0, f * 1.242)
        return (
            r * (t - 0.537),
            -r * (0.54 + 0.641 * sin(a * 0.594)) + 0.014 * cos(7.81 * t + f),
            h * 0.778 + r * 0.661 * sin(a) - 0.071 * f * f * f,
        )

    bolt(q, point, 8, 9, lambda i, j: q.indigo if j == 7 else q.linen, edge=(0.0, 0.0, 1.0))


def carton(q, w, d, h, shade):
    q.box(0.0, 0.0, 0.5 * h, w, d, h, shade, cut=0.031, segments=2)
    for x in (-0.326 * w, 0.291 * w):
        q.box(x, 0.0, 0.512 * h, 0.026, d + 0.018, h + 0.005, q.hide, cut=0.009)
    a = q.elevation(w * 0.18, -0.5 * d, 0.537 * h).moved(yaw=-9.0)
    a.plate(0.112, 0.074, 0.011, q.linen, 0.004)
    a.box(-0.016, 0.014, 0.011, 0.064, 0.011, 0.007, q.wine)
    a.box(-0.021, -0.007, 0.012, 0.052, 0.006, 0.006, q.hide)


def folds(m):
    """Sample shawls folded over the display rod on the returned shutter."""
    p = cordon(m, -1.523, 0.091, 2.532, -0.093, m.woodgrain)
    for j, (x, w, h, col) in enumerate(
        ((-1.231, 0.537, 0.866, m.wine), (-0.723, 0.449, 1.057, m.indigo), (-0.248, 0.458, 1.146, m.linen))
    ):
        drape(p.moved(x), w, h, col, 1, seed=1.0 + 1.65 * j, rake=-0.039, batik=(j != 2))
    m.box(-0.937, -0.025, 0.944, 1.206, 0.382, 0.033, m.woodgrain, cut=0.014)
    basket(m.moved(-1.174, -0.064, 0.96), 0.14, 0.254)
    for i, colour in enumerate((m.indigo, m.wine, m.wine)):
        p = m.moved(-0.722 + 0.011 * i, -0.071, 0.998 + i * 0.064, yaw=2.0 - i * 2)
        p.box(0.0, 0.0, 0.0, 0.433, 0.217, 0.076, colour, cut=0.03, segments=2)
        p.box(0.138, 0.0, 0.0, 0.023, 0.232, 0.081, m.linen, cut=0.008)


def washing(m):
    """A partly shorted sail secured by service clamps along its upper rope."""
    p = cordon(m, 0.288, 1.588, 2.677, -0.157, m.woodgrain)
    for x, w, h, skin, i in (
        (0.532, 0.452, 0.861, m.indigo, 4.0),
        (0.92, 0.227, 0.596, m.fabric, 8.0),
        (1.339, 0.458, 0.421, m.wine, 2.0),
    ):
        drape(p.moved(x), w, h, skin, 1, seed=i, rake=0.084 if x < 0.8 else 0.039, batik=x < 0.8)
    # Basket on the low folding tray to the right of the open station.
    m.box(1.37, -0.11, 0.342, 0.397, 0.337, 0.046, m.graphite, cut=0.022)
    for x in (1.226, 1.503):
        m.beam((x, 0.107, 0.184), (x, -0.226, 0.321), 0.026, m.woodgrain, n=6)
    basket(m.moved(1.334, -0.124, 0.364, yaw=29.0), 0.136, 0.287)


def quilt(m):
    q = m.moved(0.541, -0.096, 0.192)
    for x in (-0.181, 0.181):
        q.box(x, 0.144, 0.0, 0.089, 0.235, 0.135, m.graphite, cut=0.023)
    q.box(0.0, 0.051, 0.0, 0.536, 0.353, 0.044, m.woodgrain, cut=0.017)
    q.box(0.0, 0.0, -0.073, 0.516, 0.249, 0.119, m.timber, cut=0.023)
    for x in (-0.139, 0.139):
        q.beam((x, 0.236, -0.059), (x, -0.08, -0.013), 0.028, m.graphite, n=6)
    for j, col in enumerate((m.wine, m.indigo, m.linen)):
        p = q.moved(x=0.022 * sin(j * 3.0), z=0.064 + j * 0.076, yaw=6.0 - 6.0 * j)
        p.box(0.0, 0.0, 0.0, 0.39, 0.236, 0.097, col, cut=0.035, segments=2)
        p.box(-0.124, 0.0, 0.0, 0.026, 0.25, 0.101, m.linen if j < 2 else m.wine, cut=0.009)
    p = cordon(m, 1.133, 1.606, 2.437, -0.096, m.graphite)
    drape(p.moved(1.421), 0.322, 1.301, m.fabric, 1, seed=1.2, rake=0.046, batik=True)
    # A second length slumped over the back of the narrow hanging panel.
    swag(p.moved(1.396, 0.017, 0.052), 0.388, 0.473, m.linen, m.indigo, seed=6.0, wind=0.091, fold=0.051)


def patches(m):
    """Cloth screen over the top of a street-side freight lock. The broad
    latch and its controls remain unobstructed below the repair."""
    p = cordon(m, -1.622, 1.601, 2.996, -0.097, m.graphite)
    point = rope(p, m.hide, 3.13, 0.021, -0.013)
    for i, (u, w, h, r) in enumerate(
        (
            (0.103, 0.433, 0.681, 0.113),
            (0.262, 0.422, 0.712, -0.011),
            (0.458, 0.638, 0.674, -0.043),
            (0.707, 0.641, 0.711, 0.093),
        )
    ):
        x, y, z = point(u)
        q = p.moved(x, y, z, yaw=(-3, -2, 1, 3)[i])
        drape(q, w, h, (m.indigo, m.fabric, m.indigo, m.fabric)[i], 1, seed=1.7 * i, rake=r, batik=i != 1)
        q.box(0.0, 0.0, 0.0, w, 0.028, 0.028, m.timber, cut=0.01)
    a = p.moved(x=1.161, z=0.0)
    braid(
        a,
        [(-0.114, 0.0, 0.0), (-0.161, -0.762, 0.13), (0.131, -0.837, 0.146), (0.244, 0.0, 0.0)],
        0.024,
        m.hide,
        n=11,
    )
    a.box(0.0, -0.578, 0.096, 0.087, 0.134, 0.083, m.brass, cut=0.019)
