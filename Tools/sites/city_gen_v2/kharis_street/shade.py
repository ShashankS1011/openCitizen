"""Working counterweights and folded sling cloth on the old front uprights.

The front and rear rows of the legacy frame are different. These fittings
belong only to the pair at +1.72 m. Their bindings clear the existing
valance and its wrist wraps by at least 10 cm at all supported scales.
"""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.canopy import cloth
from ..kharis_windworks.clay import path, point, frame
from .sections import SIDES, lip, rim, boss, ferrule


def _shoe(q, paint):
    # The old concrete socket is 220 mm high. Seat over its rim and leave
    # the pieced sides exposed below the added cable brace and foot.
    q.pot(
        (0.0, 0.0, 0.0),
        [
            (0.161, 0.103),
            (0.178, 0.123),
            (0.212, 0.135),
            (0.244, 0.127),
            (0.277, 0.105),
            (0.292, 0.078),
            (0.41, 0.074),
            (0.447, 0.101),
            (0.479, 0.092),
            (0.504, 0.076),
        ],
        ["bronze", "iron", "bronze", "brass", "bronze", paint, "bronze", "iron", "brass"],
        n=12,
    )
    for a in (54.0, 144.0, 234.0, 324.0):
        f = q.place(yaw=a)
        f.brace((0.096, 0.0, 0.219), (0.073, 0.0, 0.423), 0.029, 0.027, "bronze", bevel=0.005)
        f.disc((0.099, 0.0, 0.245), 0.019, 0.023, "brass", n=6)
    # A loose turn protects the shoulder of the socket.
    for i in range(4):
        q.disc((0.011, 0.0, 0.535 + i * 0.022), 0.078 + i * 0.001, 0.025, "reed", n=12, b=0.007)
    q.disc((0.014, 0.0, 0.628), 0.082, 0.037, "bronze", n=12, b=0.006)


def _ratchet(q, hand, paint):
    # Regulate load on each guy where it crosses the sliding shoulder.
    x, y = (0.299, 0.182) if hand > 0 else (0.261, 0.146)
    f = q.place((0.049, 0.0, 1.873))
    for z in (-0.161, 0.14):
        f.disc((0.0, 0.0, z), 0.097, 0.063, "bronze", n=12, b=0.009)
        f.disc((0.0, 0.0, z - 0.013), 0.101, 0.019, "brass", n=12, b=0.003)
    lip(f, (0.038, 0.0, -0.011), (0.198, 0.161, 0.318), "iron", "bronze", 0.026)
    f.brace((0.0, -0.022, -0.152), (x - 0.035, y - 0.03, -0.06), 0.079, 0.053, "bronze", bevel=0.009)
    f.brace((0.0, -0.02, 0.123), (x - 0.017, y, 0.026), 0.069, 0.047, "brass", bevel=0.006)
    lip(f, (x, y, 0.0), (0.142, 0.135, 0.2), "bronze", "brass", 0.022)
    f.place((x, y, 0.0), axes=frame((-0.181, -0.156, 1.0))).disc(
        (0.0, 0.0, 0.0), 0.059, 0.268, "iron", n=10, b=0.009
    )
    # Toothed drum, counter-dial and a folding handle.
    g = f.front(0.055, 0.098, 0.006)
    g.disc((0.0, 0.0, 0.0), 0.138, 0.047, "bronze", n=14, b=0.007)
    g.disc((0.0, 0.0, 0.038), 0.102, 0.058, paint, n=14, b=0.008)
    rim(g, 0.112, 0.016, 0.054, 0.02, "brass", n=16)
    for i in range(7):
        u = g.place(yaw=29.0 * i + 34.0)
        u.tile((0.13, 0.0, 0.014), (0.043, 0.038, 0.026), "iron", 0.009, 0.002, 1)
    boss(g, (0.0, 0.0, 0.073), 0.078, "iron", 4, n=10)
    g.brace((0.0, 0.0, 0.102), (0.13, -0.096, 0.122), 0.026, 0.037, "brass", bevel=0.004)
    g.disc((0.141, -0.105, 0.136), 0.024, 0.057, "bronze", n=8, b=0.004)


def _swag(q, hand, band):
    # A spare sling hung from an upper hook and drawn in around the standard.
    # The pleats close toward the knot, and relax below it into a short tail.
    def run(u, v):
        cut = np.exp(-(((v - 0.627) / 0.092) ** 2))
        width = (0.188 + 0.023 * np.cos(3.0 * pi * v)) * (1.0 - 0.32 * cut)
        wave = 0.021 * np.sin(3.17 * pi * u + v) + 0.009 * np.sin(5.323 * pi * u - 0.777 * v)
        alpha = 0.39 * u + 1.348
        bow = 0.08 * np.sin(1.191 * pi * v)
        spread = width * u
        x = 0.031 - 0.079 * np.sin(0.86 * pi * v) + spread
        y = 0.093 + 0.008 * u + 0.015 * np.cos(alpha) + bow * (1.0 - cut) + wave * (1.0 - 0.4 * cut)
        z = 2.099 - 0.817 * v - 0.025 * np.sin(pi * (u + v)) + 0.066 * u * v**2 * hand
        return point(x, y, z)

    f = q.place(yaw=57.0)
    u = np.linspace(-1.0, 1.0, 27)[None, :]
    v = np.linspace(0.0, 1.0, 25)[:, None]
    b = run(u, v)
    cloth(f, b, band, 0.006)
    for row in (b[0], b[-1], b[:, 0], b[:, -1]):
        f.tube(row, 0.009, "linen", n=5)
    for j in (-1.0, 1.0):
        # The top hem wraps onto a bronze spreader fixed to the post.
        q.disc((0.063, 0.0, 2.079 + 0.048 * j), 0.079, 0.041, "brass", n=10, b=0.006)
        f.brace((0.059, -0.021, 2.128), (0.033 + 0.204 * j, 0.107, 2.107), 0.037, 0.033, "bronze", bevel=0.004)
    # The top spreader is deliberately long so its pins show at both ends.
    ferrule(f, (-0.239, 0.088, 2.089), (0.295, 0.088, 2.105), 0.034, "bronze", band="brass")
    for n in (0.802, 0.843):
        pts = run(u, np.array([[n]])).reshape(-1, 3)
        pts[:, 1] += 0.009
        f.tube(pts, 0.011, "linen", n=6)
    # Two taut circles through the knot. No hem crosses the old hand binding.
    a = np.linspace(0.0, 2 * pi, 25)
    for k in (-1.0, 1.0):
        q.tube(
            point(0.013 + 0.151 * np.cos(a), 0.0 + 0.149 * np.sin(a), 1.587 + 0.026 * k + 0.029 * np.sin(a)),
            0.019,
            "reed",
            n=7,
            loop=True,
        )
    start = (-0.126, 0.041, 1.587)
    for dx, sz in ((-0.025, 0.0), (-0.079, 0.079)):
        line = path(
            start,
            (-0.188, 0.059, 1.519),
            (-0.14 + dx, 0.149, 1.434 + sz),
            (-0.156 + dx, 0.167, 1.385 + sz),
            n=9,
        )
        q.tube(line, 0.014, "reed", n=7)
        k = q.place(line[-1])
        k.pot(
            (0.0, 0.0, 0.0),
            [(-0.135, 0.034), (-0.057, 0.027), (-0.036, 0.018), (-0.024, 0.033), (0.0, 0.023), (0.019, 0.014)],
            ["reed", band, "bronze", "brass", "reed"],
            n=8,
        )


def upright(p, hand):
    # Mirrored in X about its own inclined standard; the original forward
    # left post is 300 mm taller than the right one.
    q = p.place((1.78 * hand, 1.72, 0.0), mirror=hand < 0)
    paint = "clay" if hand > 0 else "slate"
    _shoe(q, paint)
    _ratchet(q, hand, paint)
    _swag(q, hand, "madder" if hand > 0 else "indigo")


def spill(p):
    """In a crowded pitch the tail is looped on the alley side of the staff."""
    q = p.place((-1.812, 1.714, 1.704), pitch=-1.42)
    lip(q, (0.063, 0.005, 0.0), (0.09, 0.144, 0.729), "bronze", "brass", 0.021)
    for z in (-0.294, 0.263):
        k = q.place((0.139, 0.023, z))
        k.brace((-0.093, 0.0, 0.0), (0.224, 0.0, 0.0), 0.082, 0.057, "iron", bevel=0.01)
        for s in SIDES:
            k.disc((0.172, 0.0, 0.027 * s), 0.052, 0.035, "brass", n=10, b=0.006)
        k.disc((0.172, 0.0, 0.0), 0.031, 0.097, "iron", n=8, b=0.004)
        f = k.front(0.0, 0.052, 0.0)
        boss(f, (0.0, 0.0, 0.0), 0.092, "slate", 4, n=10)

    def lay(u, v):
        r = 0.121 * (1.0 - 0.27 * np.exp(-(((v - 0.302) / 0.154) ** 2)))
        x = 0.211 + r * u + 0.016 * np.sin(3.74 * pi * v + 0.173 * u)
        y = (
            0.073
            + 0.06 * np.sin(v * pi)
            + 0.007 * np.sin(6.4 * pi * u)
            + 0.025 * np.sin(2.38 * pi * u + 0.327 * v)
        )
        z = 0.279 - 0.711 * v + 0.034 * u * v - 0.017 * np.cos(3.796 * u)
        return point(x, y, z)

    u = np.linspace(-1.0, 1.0, 24)[None, :]
    v = np.linspace(0.0, 1.0, 14)[:, None]
    fabric = lay(u, v)
    cloth(q, fabric, "indigo", 0.011)
    for a in (fabric[0], fabric[-1], fabric[:, 0], fabric[:, -1]):
        q.tube(a, 0.008, "linen", n=5)
    for h in (0.102, 0.763, 0.814):
        q.tube(lay(u, h)[0] + [0.0, 0.009, 0.0], 0.009, "linen", n=5)
    # A rod through the high hem plus a leather roll over the inner heel.
    ferrule(q, (0.024, 0.071, 0.274), (0.381, 0.072, 0.278), 0.033, "bronze")
    f = q.front(0.054, 0.092, 0.011)
    lip(f, (0.04, 0.0, 0.0), (0.113, 0.414, 0.066), "bronze", "brass", 0.013)
    for i in range(4):
        lip(f, (0.04, -0.112 + 0.069 * i, 0.049), (0.096, 0.042, 0.038), "slate", "iron", 0.009)
    for i in (-0.037, 0.017):
        q.tube(
            path(
                (0.012, -0.015, 0.128 + i),
                (0.122, 0.301, 0.207 + i),
                (0.348, 0.237, 0.079 + i),
                (0.384, -0.024, 0.041 + i),
                (0.293, 0.01, -0.079 + i),
                n=15,
            ),
            0.018,
            "reed",
            n=7,
        )
    q.brace((0.0, 0.0, 0.069), (0.047, 0.113, 0.073), 0.032, 0.031, "iron")
