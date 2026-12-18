"""Pierced trade marks, vitreous drops and chased spinning beads.

The local seal is built around a well basin. The same folded lip reads as
a cup, a cooling trough or an oven mouth. These are closed solids and
bent rods, usable from the back or seen edge-on.
"""

from __future__ import annotations

from math import pi
import numpy as np
from ..kharis_windworks.clay import path, point


def scaled(g, x, y, z, r, a=0.0):
    return g.place((x, y, z), axes=np.eye(3) * r, yaw=a)


def rivet(g, x, y, z, r, coat="brass", n=10):
    g.disc((x, y, z), r, r * 0.76, coat, n, b=min(r * 0.19, 0.002))


def loop(g, x, y, z, r, b, coat="brass", sy=1.0, n=24, sides=6):
    t = np.arange(n) * (2 * pi / n)
    g.tube(point(x + r * np.cos(t), y + r * sy * np.sin(t), z), b, coat, sides, loop=True, caps=False)


def curve(g, xy, z, r, coat="brass", n=13, sides=6):
    g.tube(path(*[(x, y, z) for x, y in xy], n=n), r, coat, sides)


def leafshape():
    row = path((0.0, -1.0), (0.73, -0.928), (0.913, -0.347), (0.0, 1.0), n=10)
    return np.vstack((row, row[-2:0:-1] * [-1.0, 1.0]))


def jewel(g, shape, tint, bead="brass", thick=0.16, both=False):
    """A convex copper setting rolled onto a coloured piece of kiln glass."""
    xy = np.asarray(shape)
    centre = xy.mean(axis=0)

    def ring(k, h):
        pts = (xy - centre) * k + centre
        return point(pts[:, 0], pts[:, 1], h * thick)

    r = [ring(0.946, -0.77), ring(1.0, -0.47), ring(1.0, 0.52), ring(0.858, 0.88), ring(0.805, 1.0)]
    for a, b, c in zip(r, r[1:], ("iron", bead, bead, tint)):
        g.skin(np.array([[*a, a[0]], [*b, b[0]]]), c, smooth=False)
    g.lid(r[0], tint if both else "iron", flip=True)
    g.lid(r[-1], tint)


def drop(g, x, y, z, r, tint, a=0.0, bead="brass", both=False):
    jewel(scaled(g, x, y, z, r, a), leafshape(), tint, bead, both=both)


def sun(g, paint="clay", rays=8):
    for k in range(rays):
        u = g.place(yaw=360.0 * k / rays)
        u.rod((0.0, 0.563, 0.0), (0.0, 0.917 if k % 2 == 0 else 0.824, 0.0), 0.047, "bronze", 5)
        if k % 2 == 0:
            u.disc((0.0, 0.845, 0.009), 0.086, 0.135, paint, n=7)
    loop(g, 0.0, 0.0, 0.0, 0.63, 0.065, "brass")
    for x in (-0.61, 0.61):
        g.rod((x, 0.0, 0.0), (x * 0.51, 0.0, 0.0), 0.068, "iron", 6)
    g.disc((0.0, 0.0, 0.0), 0.429, 0.193, "bronze", 20)
    g.disc((0.0, 0.0, 0.09), 0.358, 0.116, paint, 20)
    g.disc((0.0, 0.0, 0.155), 0.141, 0.083, "linen", 10)


def water(g, paint="lagoon"):
    drop(g, 0.0, 0.186, 0.0, 0.706, paint)
    drop(g, 0.0, 0.157, 0.105, 0.283, "linen", 0.0, "bronze")
    curve(g, ((-0.918, 0.056), (-0.69, -0.774), (0.69, -0.774), (0.918, 0.056)), -0.046, 0.078, "brass")
    for s in (-1.0, 1.0):
        rivet(g, s * 0.917, 0.033, -0.029, 0.112, paint, 10)
        curve(g, ((0.0, -0.492), (s * 0.515, -0.976), (s * 0.859, -0.519)), 0.02, 0.064, "bronze", 8, 6)
    rivet(g, 0.0, -0.52, 0.031, 0.126, "brass")


def cup(g, paint="lagoon"):
    curve(g, ((0.512, -0.123), (1.04, 0.187), (0.94, -0.56), (0.269, -0.441)), -0.046, 0.093, "brass")
    bowl = path((-0.683, -0.014), (-0.532, -0.843), (0.501, -0.843), (0.617, -0.014), n=13)
    jewel(g, bowl, paint)
    g.rod((-0.677, -0.079, 0.145), (0.619, -0.079, 0.145), 0.046, "brass", 6)
    g.rod((-0.31, -0.61, 0.034), (0.31, -0.61, 0.034), 0.065, "bronze", 6)
    curve(g, ((-0.824, -0.534), (-0.33, -0.982), (0.33, -0.982), (0.824, -0.534)), -0.034, 0.076, "brass")
    g.rod((0.0, -0.593, 0.0), (0.0, -0.857, 0.0), 0.084, "iron", 6)
    for s in (-1.0, 0.0, 1.0):
        x = s * 0.298
        curve(
            g,
            ((x, -0.018, 0.0)[:2], (x - 0.398, 0.329), (x + 0.356, 0.442), (x + 0.025, 0.849 - 0.227 * abs(s))),
            0.052,
            0.05,
            "linen" if s == 0.0 else "brass",
            10,
        )


def tea(g, paint="lagoon"):
    curve(g, ((-0.72, -0.066), (-0.234, -0.798), (0.454, -0.304), (0.594, 0.447)), -0.018, 0.083, "bronze")
    curve(g, ((-0.0, -0.834), (0.202, -0.137), (0.008, 0.427), (-0.332, 0.859)), 0.0, 0.063, "brass")
    drop(g, -0.292, 0.185, 0.015, 0.589, paint, 35.0)
    drop(g, 0.336, 0.124, 0.0, 0.503, "linen", -41.0)
    drop(g, -0.294, -0.502, 0.0, 0.392, paint, 75.0)
    curve(g, ((0.0, -0.815), (0.738, -0.737), (0.854, -0.354)), 0.0, 0.068, "brass", 9)


def oven(g, paint="clay"):
    curve(g, ((-0.879, -0.543), (-0.765, 0.892), (0.675, 0.892), (0.877, -0.543)), 0.0, 0.122, "bronze")
    curve(g, ((-0.891, -0.568), (0.0, -0.693), (0.898, -0.568)), 0.015, 0.108, "brass")
    for x in (-0.384, 0.388):
        drop(g, x, -0.241, 0.034, 0.355, paint, 25.0 * np.sign(x))
    drop(g, 0.0, -0.031, 0.1, 0.513, "linen", -9.0)
    g.rod((-0.183, 0.575, 0.0), (0.183, 0.575, 0.0), 0.097, "iron", 7)
    g.disc((0.0, 0.713, 0.04), 0.181, 0.146, "brass", 9)


def spindle(g, paint="lagoon"):
    for i in range(6):
        f = g.place(yaw=i * 60.0)
        f.rod((0.0, 0.24, 0.0), (0.0, 0.924, 0.0), 0.052, "brass", 6)
        rivet(f, 0.0, 0.883, 0.02, 0.128, "bronze", 7)
        if i % 2 == 0:
            rivet(f, 0.0, 0.552, 0.0, 0.143, paint, 8)
    loop(g, 0.0, 0.0, 0.0, 0.712, 0.068, "bronze")
    g.disc((0.0, 0.0, 0.0), 0.336, 0.212, "iron", 12)
    g.disc((0.0, 0.0, 0.118), 0.25, 0.093, paint, 10)
    rivet(g, 0.0, 0.0, 0.167, 0.108, "brass")
