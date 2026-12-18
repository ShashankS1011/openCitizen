"""Merchandise in selected outward facing bays, all carried by the real sill."""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import point
from ..meridian_beacons.atelier import hoop
from ..meridian_frontage.joinery import bead, fit
from ..meridian_frontage.pottery import vase
from . import corner


def rail(q, w, c):
    q.tile((0.0, 0.0, 0.042), (w, 0.394, 0.101), c.shoe, 0.091, 0.019)
    q.tile((0.0, 0.0, 0.094), (w - 0.047, 0.359, 0.061), c.body, 0.096, 0.013)
    q.block((0.0, -0.191, 0.047), (w * 0.693, 0.027, 0.041), c.lamp)
    for s in (-1.0, 1.0):
        fit(q, (0.422 * w * s, -0.174, 0.048), 0.031, c.pin)
    return q.place((0.0, 0.0, 0.12))


def optics(q, c, second):
    from .optics import frames, ocular

    a = rail(q, 1.191, c)
    if second:
        for i in range(4):
            b = a.place((0.263 * (i - 1.5), 0.0, 0.0))
            h = 0.264 + 0.216 * np.sin(i * 1.14) ** 2
            b.tile((0.0, 0.0, 0.086), (0.236, 0.274, 0.192), c.lining, 0.051, 0.019)
            b.rod((0.0, 0.0, 0.121), (0.0, 0.0, h), 0.021, c.pin, 7)
            b.tile((0.0, -0.019, h), (0.129, 0.181, 0.067), c.body, 0.019, 0.009)
            frames(b.place((0.0, -0.089, h + 0.031), roll=81.0), c.pin if i % 2 else c.heat, c.shoe, 0.226)
    else:
        # An articulated optical range standard. Three rings nest in the
        # frame and the upper pivots look across the street.
        q.tile((0.0, 0.0, 0.201), (0.811, 0.317, 0.194), c.pin, 0.117, 0.027)
        for k, x in enumerate((-0.362, 0.0, 0.362)):
            b = a.place((x, 0.0, 0.0))
            h = 0.687 if k == 1 else 0.401
            b.rod((0.0, 0.0, 0.081), (0.0, 0.0, h), 0.039, c.shoe, 8)
            ocular(b.place((0.0, -0.046, h), roll=87.0), 0.179 if k != 1 else 0.216, c)
            b.disc((0.0, 0.0, 0.211), 0.087, 0.113, "rose" if k == 1 else c.lamp, 10, 0.017)
        b = a.place((0.0, 0.0, 0.41), roll=90.0)
        t = np.linspace(-0.01, pi + 0.01, 28)
        b.tube(point(0.545 * np.cos(t), 0.631 * np.sin(t), 0.0), 0.029, c.pin, n=8)
        for x in (-0.544, 0.544):
            b.rod((x, -0.424, 0.0), (x, 0.018, 0.0), 0.026, c.pin, n=7)


def tea(q, c, second):
    from .tea import lantern, vessel

    a = rail(q, 1.241, c)
    if second:
        for j, x in enumerate((-0.368, 0.016, 0.389)):
            b = a.place((x, 0.0, 0.0))
            h = 0.471 if j == 1 else 0.347
            lantern(b, c, h, -0.029, silk=j == 0)
            b.rod((0.0, 0.0, -0.011), (0.0, 0.0, 0.633), 0.024, c.pin, 7)
        a.rod((-0.524, 0.0, 0.611), (0.517, 0.0, 0.611), 0.035, c.body, n=9)
    else:
        vessel(a.place((0.0, 0.0, 0.0), yaw=11.0), c, 0.147, coat=c.heat)
        for s in (-1.0, 1.0):
            b = a.place((s * 0.399, 0.0, 0.0))
            vase(b, 0.126, 0.239, c.lining, c.pin, 1, n=13)
            for j in range(3):
                t = np.linspace(0.0, 1.0, 7)
                line = point(
                    0.093 * np.cos(j * 3.0) * t,
                    0.087 * np.sin(j * 3.0) * t,
                    0.167 + 0.379 * t + 0.147 * t * j,
                )
                b.tube(line, 0.013, c.body, 7)
                bead(b, line[-1], 0.093, 0.171, "jade" if j != 1 else c.lamp, n=9)
        t = np.linspace(0.0, pi, 31)
        a.tube(point(0.537 * np.cos(t), 0.042, 0.619 * np.sin(t)), 0.041, c.pin, n=8)
        a.tube(point(0.554 * np.cos(t), 0.053, 0.652 * np.sin(t)), 0.023, "jade", n=7)


def observatory(q, c, second):
    a = rail(q, 1.376, c)
    a.disc((0.0, 0.0, 0.052), 0.208, 0.141, c.pin, n=14, b=0.017)
    a.rod((0.0, 0.0, 0.071), (0.0, 0.0, 0.942), 0.031, c.pin, n=8)
    for i in range(3):
        tilt = (-14 + 14 * i) * (-1.0 if second else 1.0)
        b = a.place((0.0, 0.0, 0.714), yaw=tilt, roll=90.0)
        hoop(b, (0.0, 0.0, 0.0), 0.493 - 0.102 * i, 0.509, 0.027, c.body if i != 1 else c.pin, n=24, lathe=6)
    q = a.place((0.0, 0.0, 0.711), roll=90.0)
    q.rod((-0.516, 0.0, 0.0), (0.516, 0.0, 0.0), 0.019, c.shoe, 8)
    q.disc((0.0, 0.0, 0.0), 0.126, 0.143, c.lamp2 if second else "jade", n=16, b=0.019)
    for i, u in enumerate((-0.409, 0.279, 0.478)):
        bead(q, (u, 0.0, 0.0), 0.083 + 0.041 * i, 0.133, c.lamp if i == 2 else c.lining, n=8)


def sail(q, c, second):
    a = rail(q, 1.326, c)
    if second:
        for i, x in enumerate((-0.447, -0.147, 0.147, 0.447)):
            h = (0.491, 0.726, 0.52, 0.319)[i]
            q = a.place((x, 0.0, 0.0))
            q.disc((0.0, 0.0, 0.5 * h), 0.099, h + 0.041, c.body if i % 2 else c.accent, 12, 0.013)
            for z in (0.049, h - 0.048):
                q.disc((0.0, 0.0, z), 0.141, 0.103, c.pin, 12, 0.017)
    else:
        # Tension test for a photoreactive sail mounted between spindles.
        for x in (-0.59, 0.59):
            a.rod((x, 0.0, -0.017), (x, 0.0, 0.921), 0.047, c.heat, n=8)
            for z in (0.112, 0.806):
                a.disc((x, 0.0, z), 0.071, 0.091, c.lamp, 10, 0.012)
        x = np.linspace(-0.584, 0.584, 22)
        y = 0.111 * np.sin(x * 10.774)
        panel = np.stack([point(x, y, 0.181), point(x, y, 0.758)])
        a.ribbon(panel, panel + [0.0, 0.043, 0.0], "cell", c.body, c.pin)
        for z in (0.171, 0.771):
            a.tube(point(x, y, z), 0.036, c.pin, n=7)
        for i in range(3, 21, 4):
            a.rod((x[i], y[i], 0.18), (x[i], y[i], 0.75), 0.018, c.lamp2, 7)


def build(p, g, c):
    if p.collision:
        return
    product = {"optician": optics, "tea": tea, "observatory": observatory, "sailhouse": sail}[g.family]
    for j, q in enumerate(corner.reveal(p, g.wall)):
        h = 0.922 if g.family == "tea" else 0.734 if g.family == "observatory" else 0.772
        x = -1.918 if g.small else -2.322
        product(q.place((x, 0.0, h + 0.089 * j)), c, j)
