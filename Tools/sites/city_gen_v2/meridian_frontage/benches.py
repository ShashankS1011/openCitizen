"""Physical counters and seat surfaces shared by the frontages.

The seated host is a single structure. Small merchant's wares and fittings
are part of the visual casting, outside the collision mesh.
"""

from __future__ import annotations

import numpy as np

from ..kharis_windworks.clay import point
from .joinery import METALS, fit

SEAT_Z = 0.488
STEP = 0.799
# X, Y and usable chair count. Local front is -Y.
BENCHES = {
    "saltstill": (1.927, 0.744, 1),
    "leaftea": (2.162, 0.747, 2),
    "rainfruit": (-2.433, 0.729, 1),
    "chartroom": (2.427, 1.341, 2),
    "soundings": (-2.487, 0.734, 1),
}


def seats(g):
    if g.family not in BENCHES:
        return
    x, y, count = BENCHES[g.family]
    for j in range(count):
        xx = round(x + STEP * (j - 0.5 * (count - 1)), 5)
        yield dict(
            point=[xx, round(y - 0.097, 4), SEAT_Z],
            facing=[0.0, -1.0, 0.0],
            approach=[xx, round(y - 0.883, 4), 0.04],
        )


def bench(p, g):
    if g.family not in BENCHES:
        return
    x, y, count = BENCHES[g.family]
    c = METALS[g.family]
    q = p.place((x, y, 0.0))
    w = STEP * count + 0.083
    h = 0.893 if g.width == 6 else 1.129
    if p.collision:
        q.block((0.0, 0.0, 0.291), (w, 0.686, 0.394), c.shoe)
        q.block((0.0, 0.369, (h + 0.317) * 0.5), (w, 0.167, h - 0.317), c.body)
    else:
        q.tile((0.0, 0.0, 0.307), (w, 0.711, 0.167), c.shoe, 0.096, 0.037, 3)
        q.tile((0.0, 0.0, 0.392), (w - 0.034, 0.693, 0.089), c.pin, 0.088, 0.019, 2)
        q.block((0.0, -0.348, 0.302), (w - 0.067, 0.056, 0.043), c.lamp)
        for k in range(count):
            a = q.place((STEP * (k - 0.5 * (count - 1)), 0.0, 0.0))
            for j in range(5):
                a.tile(
                    (0.0, -0.258 + 0.129 * j, 0.451),
                    (STEP - 0.028, 0.125, 0.074),
                    c.counter,
                    0.037,
                    0.011,
                    2,
                )
            b = a.place((0.0, 0.367, (h + 0.399) * 0.5), roll=-9.0)
            b.front().tile((0.0, 0.0, 0.0), (STEP - 0.019, h - 0.386, 0.142), c.shoe, 0.111, 0.036, 2)
            b.front().tile((0.0, 0.0, -0.072), (STEP - 0.063, h - 0.457, 0.064), c.counter, 0.093, 0.011, 2)
            b.block((0.0, -0.09, 0.5 * (h - 0.623)), (STEP - 0.133, 0.047, 0.048), c.pin)
        q.rod((-0.51 * w, 0.412, h), (0.51 * w, 0.412, h), 0.036, c.pin, n=8)
    for s in (-1.0, 1.0):
        x = 0.5 * w * s
        q.tile((x, -0.011, 0.373), (0.137, 0.716, 0.707), c.shoe, 0.049, 0.0 if p.collision else 0.014, 1)
        q.tile((x, -0.013, 0.719), (0.159, 0.744, 0.093), c.counter, 0.046, 0.0 if p.collision else 0.01, 1)
        if not p.collision:
            q.brace((x, 0.301, 0.567), (x, 0.411, h + 0.028), 0.104, 0.119, c.body, bevel=0.013)
            fit(q, (x, -0.365, 0.517), 0.051, c.pin, edge=c.shoe)


def counter(a, w, d, h, c, *, folded=False):
    """A backed, waisted display counter. Local origin is at floor level."""
    r = min(0.147, 0.26 * d)
    if a.collision:
        a.tile((0.0, 0.0, 0.5 * h), (w - 0.108, d - 0.092, h), c.shoe, r, 0.0, 1)
        a.tile((0.0, -0.011, h - 0.069), (w, d, 0.138), c.counter, r, 0.0, 1)
        return
    a.tile((0.0, 0.0, 0.121), (w - 0.121, d - 0.068, 0.219), c.shoe, r, 0.029, 2)
    a.tile((0.0, 0.0, 0.216), (w - 0.147, d - 0.08, 0.047), c.lamp2, r, 0.0, 2)
    a.tile((0.0, 0.0, 0.526 * h), (w - 0.178, d - 0.116, 0.751 * h), c.lining, r, 0.047, 3)
    for f, m in ((0.269, c.pin), (0.815, c.shoe)):
        a.tile((0.0, 0.0, h * f), (w - 0.112, d - 0.083, 0.093), m, r, 0.012, 2)
    a.tile((0.0, -0.011, h - 0.119), (w - 0.031, d - 0.027, 0.129), c.pin, r, 0.023, 3)
    a.tile((0.0, -0.011, h - 0.044), (w, d, 0.088), c.counter, r, 0.017, 3)
    x = np.linspace(0.224 - w * 0.5, w * 0.5 - 0.224, max(3, round(w / 0.222)))
    for index, u in enumerate(x):
        off = 0.069 * (-1) ** index if folded else 0.0
        a.brace(
            (u - off, 0.051 - d * 0.5, h * 0.243),
            (u + off, 0.044 - d * 0.5, h * 0.836),
            0.061,
            0.068,
            c.body if index % 3 else c.pin,
            bevel=0.012,
        )
    for s in (-1.0, 1.0):
        q = a.place((s * (w * 0.5 - 0.084), 0.0, 0.542 * h), yaw=90 * s)
        q.front(0.0, -0.023, 0.0).tile(
            (0.0, 0.0, 0.0), (d - 0.281, 0.396 * h, 0.071), c.shoe, 0.041, 0.011, 1
        )
        for i in range(4):
            q.block((0.0, -0.069, (i - 1.5) * 0.072), (d - 0.309, 0.041, 0.034), c.body)


def rack(q, width, depth, z, c, *, lamps=True):
    """The origin is the wall surface. The shelf serves the -Y side."""
    q.tile((0.0, -0.391 * depth, z - 0.032), (width, depth, 0.064), c.counter, 0.067, 0.011, 2)
    q.tile((0.0, -0.383 * depth, z - 0.061), (width - 0.017, depth + 0.016, 0.037), c.pin, 0.049, 0.007, 2)
    if lamps:
        q.block((0.0, -0.737 * depth, z - 0.079), (width - 0.113, 0.051, 0.026), c.lamp)
    for side in (-1.0, 1.0):
        x = 0.394 * side * width
        q.brace((x, 0.022, z - 0.22), (x, -0.694 * depth, z - 0.052), 0.067, 0.053, c.shoe, bevel=0.0)


def pail(p, height, r, c, *, jacket=None, n=12):
    """A banded delivery flask with a turned collar and a sealed handle."""
    body = jacket or c.body
    p.pot(
        (0.0, 0.0, -0.005),
        [
            (0.0, 0.842 * r),
            (0.097 * height, r),
            (0.192 * height, 0.943 * r),
            (0.657 * height, 0.98 * r),
            (0.769 * height, r),
            (0.839 * height, 0.683 * r),
            (0.911 * height, 0.487 * r),
        ],
        [c.shoe, c.pin, body, c.pin, body, c.lining],
        n=n,
    )
    p.disc((0.0, 0.0, 0.898 * height), 0.564 * r, 0.113 * height, c.shoe, n=n, b=0.008)
    p.disc((0.0, 0.0, 0.946 * height), 0.417 * r, 0.108 * height, c.pin, n=n, b=0.007)
    p.tile(
        (0.0, -0.953 * r, 0.474 * height),
        (0.661 * r, 0.187 * r, 0.252 * height),
        c.lining,
        0.062 * r,
        0.011 * r,
        1,
    )
    p.block((0.0, -1.051 * r, 0.514 * height), (0.468 * r, 0.061 * r, 0.044 * height), c.lamp2)
    t = np.linspace(0.0, np.pi, 11)
    hoop = point(1.084 * r * np.cos(t), 0.0, 0.673 * height + 0.436 * height * np.sin(t))
    p.tube(hoop, 0.087 * r, c.pin, n=6)
    p.rod((-0.989 * r, 0.0, 0.674 * height), (1.114 * r, 0.0, 0.674 * height), 0.14 * r, c.shoe, n=6)
    p.rod((-1.117 * r, 0.0, 0.674 * height), (-0.917 * r, 0.0, 0.674 * height), 0.14 * r, c.shoe, n=6)
