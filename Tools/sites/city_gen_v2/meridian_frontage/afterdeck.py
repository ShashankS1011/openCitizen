"""The service elevation of each trade.

Fit within a shallow 180 mm rebate in the back of the structural line.
Loops are tied directly to the backing. Nothing claims the adjacent path.
"""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_beacons.atelier import hoop
from .joinery import METALS, fit, fold, hose, vane


def grate(p, x, z, w, h, c, *, warm=False):
    a = p.place((x, -0.097, z))
    a.tile((0.0, 0.0, 0.0), (w, 0.084, h), c.shoe, 0.039, 0.015, 1)
    a.block((0.0, -0.041, 0.0), (w - 0.127, 0.025, h - 0.084), "shadow")
    for s in (-1.0, 1.0):
        a.block((s * (w * 0.5 - 0.032), -0.039, 0.0), (0.063, 0.063, h - 0.026), c.pin)
    for j, d in enumerate(np.linspace(-h * 0.398, h * 0.398, max(4, int(h / 0.115)))):
        a.place((0.0, -0.072, d), roll=21).block(
            (0.0, 0.0, 0.0), (w - 0.093, 0.079, 0.057), c.heat if j == 1 and warm else c.body
        )


def fire(p, g, c):
    q = p.place((-0.784, -0.127, 1.117), roll=90.0)
    vane(q, (0.0, 0.0, 0.0), 0.631, 13, c.shoe, c.pin, "shadow")
    t = np.linspace(-0.019, pi + 0.13, 28)
    for r, coat in ((0.711, c.body), (0.758, c.pin)):
        q.tube(point(r * np.cos(t), r * np.sin(t), 0.019), 0.054 if coat == c.body else 0.032, coat)
    for i in range(19):
        # Glazed firing scales turn from warm ivory through amber to blue.
        r = q.place(yaw=180 * i / 18)
        r.tile(
            (0.884, 0.0, -0.029),
            (0.242, 0.136, 0.109),
            (c.heat, c.body, c.body, c.pin, c.body, "blue", "blue")[i % 7],
            0.026,
            0.007,
            1,
        )
    for i in (0, 1):
        x = 1.09 + i * 0.809
        grate(p, x, 1.516, 0.62, 0.678, c, warm=i == 1)
        for dx in (-0.136, 0.136):
            hose(p, (x + dx, -0.123, 0.338), (x + dx, -0.123, 1.29), 0.059, c.shoe, c.pin)
        p.block((x, -0.093, 0.872), (0.561, 0.132, 0.141), c.body)
    grate(p, -2.106, 1.101, 0.439, 1.261, c, warm=True)


def condenser(p, g, c):
    for i in range(3):
        x = (i - 1) * 1.415
        h = 1.148 if i != 1 else 1.288
        a = p.place((x, -0.109, h))
        a.front().tile((0.0, 0.0, 0.0), (1.208, 1.311, 0.114), c.body, 0.235, 0.026, 3)
        v = a.place((0.0, -0.051, 0.043), roll=90.0)
        vane(v, (0.0, 0.0, 0.0), 0.46, 9, c.shoe, c.pin, "shadow", ellipse=0.84)
        for s in (-1.0, 1.0):
            fit(a, (s * 0.461, -0.038, -0.438), 0.062, c.shoe, edge=c.pin)
            a.block((0.48 * s, -0.052, 0.36), (0.041, 0.026, 0.275), c.lamp)
        a.block((0.0, -0.016, -0.57), (0.853, 0.163, 0.083), c.lining)
    for s in (-1.0, 1.0):
        a = p.place(mirror=s < 0)
        line = path(
            (0.35, -0.139, 0.726),
            (0.41, -0.148, 0.304),
            (2.384, -0.126, 0.384),
            (2.349, -0.133, 0.725),
            (2.388, -0.135, 1.842),
            n=19,
        )
        a.tube(line, 0.067, c.pin, n=8)
        for z in (0.899, 1.331, 1.723):
            a.block((2.359, -0.116, z), (0.253, 0.168, 0.091), c.shoe)


def tendril(p, g, c):
    # A compressed leaf trellis in bent laminated teak. Its raised leaves
    # can sit against another parcel without crossing the lease line.
    for s in (-1.0, 1.0):
        a = p.place(mirror=s < 0)
        t = np.linspace(0.0, 1.0, 33)

        def at(v):
            return point(0.036 + v * 3.29, -0.097, 1.048 + 0.336 * np.sin(1.47 * pi * v - 0.367))

        branch = at(t)
        a.tube(branch, np.linspace(0.073, 0.033, len(t)), c.shoe, 8)
        for i in range(8):
            f = 0.082 + 0.12 * i
            for j in (-1.0, 1.0):
                reach = 0.311 + j * 0.052
                rise = 0.464 * j - 0.194 * np.sin(1.47 * pi * f - 0.367)
                u = np.linspace(0.0, 1.0, 8)[:, None]
                w = np.array([-1.0, 0.0, 1.0])
                h = np.sin(pi * u) * 0.141 + 0.009
                shape = at(f) + point(
                    reach * u - w * h * rise, -0.031 * u - 0.037 * (1.0 - w * w), rise * u + w * h * reach
                )
                a.ribbon(
                    shape,
                    shape + [0.0, 0.063, 0.0],
                    c.pin if (i + j) % 3 else c.lining,
                    c.body,
                    c.pin,
                    flip=True,
                )
        for i in range(6):
            x = 0.361 + 0.527 * i
            a.block((x, -0.081, 1.15), (0.03, 0.084, 1.702), c.counter)
        a.block((1.723, -0.123, 0.527), (3.428, 0.149, 0.108), c.shoe)
        a.block((1.723, -0.168, 0.574), (3.31, 0.108, 0.064), c.lamp)
    p.block((0.0, -0.096, 1.13), (0.117, 0.127, 1.81), c.shoe)


def store(p, g, c):
    """Cooler jackets under three double-loop liquid returns."""
    for i in range(3):
        x = (i - 1) * 2.21
        center = 1.061 + 0.204 * (i % 2)
        b = p.place((x, -0.098, center))
        b.front().tile((0.0, 0.0, 0.0), (1.909, 1.248, 0.091), c.shoe, 0.302, 0.017, 3)
        for r in (0.0, 0.118):
            v = np.linspace(-pi * 0.4, pi * 1.42, 24)
            line = point((0.549 + r) * np.cos(v), -0.058, (0.322 + r) * np.sin(v))
            b.tube(line, 0.057, c.pin if r else c.heat, 8)
        for s in (-1.0, 1.0):
            b.block((s * 0.676, -0.052, -0.02), (0.101, 0.086, 0.924), c.body)
            b.disc((s * 0.344, -0.059, -0.522), 0.076, 0.177, c.pin, n=8)
        vane(
            b.place((0.0, -0.064, 0.0), roll=90.0),
            (0.0, 0.0, 0.0),
            0.293,
            7,
            c.pin,
            c.body,
            "shadow",
            ellipse=0.84,
        )
    for x in (-3.263, -1.111, 1.111, 3.263):
        p.tile((x, -0.116, 1.078), (0.124, 0.134, 1.56), c.pin, 0.029, 0.008, 1)
        p.block((x, -0.169, 1.396), (0.047, 0.051, 0.771), c.lamp2)


def currents(p, g, c):
    """Nested contours over a chart maker's sighting meridian."""
    a = p.place((0.0, -0.129, 1.317), roll=90.0)
    t = np.linspace(-1.0, 1.0, 42)
    for i in range(-3, 4):
        y = (
            0.252 * np.sin(pi * t * 1.929 + i * 0.207)
            + 0.054 * np.sin(pi * t * 4.571 + i * 0.157)
            + 0.157 * i
        )
        x = 4.42 * t
        a.tube(point(x, y, 0.0), 0.046 if not i else 0.024, c.lamp2 if not i else c.pin, 6)
    for d, r in ((0.637, 0.06), (0.781, 0.025)):
        hoop(a, (0.0, 0.0, 0.014), d, d, r, c.pin, n=40, lathe=7)
    for i in range(20):
        a.place(yaw=i * 18).block(
            (0.0, 0.771, 0.021), (0.039, 0.224 if i % 5 == 0 else 0.101, 0.117), c.body
        )
    for s in (-1.0, 1.0):
        a.block((4.312 * s, 0.0, -0.01), (0.135, 1.79, 0.166), c.shoe)
        grate(p, s * 4.966, 1.374, 0.841, 1.648, c)
        for i in (1, 2, 3):
            a.block((i * 1.14 * s, 0.0, -0.041), (0.039, 1.712, 0.091), c.body)


def battens(p, g, c):
    for i in range(6):
        x = (i - 2.5) * 1.83
        a = p.place((x, -0.117, 1.467))
        r = (-1) ** (i // 2)
        w = np.linspace(-0.79, 0.79, 9)
        y = 0.231 * r * w + 0.121 * np.sin(2.03 * w)
        fold(a, w, y - 0.612, y + 0.628, -0.027, 0.088, c.body, c.shoe, c.shoe)
        for f in np.linspace(-0.511, 0.514, 7):
            a.tube(point(w, -0.049, y + f), 0.034, c.counter if abs(f) < 0.3 else c.pin, 6)
        for s in (-1.0, 1.0):
            a.tile((s * 0.801, -0.017, 0.0), (0.109, 0.168, 1.974), c.shoe, 0.027, 0.012, 1)
            for k in (-0.647, 0.172, 0.681):
                fit(a, (s * 0.801, -0.093, k), 0.058, c.pin, edge=c.accent)


def build(p, g, *, back=None):
    c = METALS[g.family]
    q = p.place((0.0, -g.frontage, 0.0), yaw=180.0)
    w = g.width - 0.981
    h = g.landing - 1.729
    # One continuous backing over the cast wall. No separate physical
    # proxies for copper, fan blades, fasteners or piping.
    if p.collision:
        q.block((0.0, -0.121, h * 0.5 + 0.072), (w, 0.129, h), c.lining)
        return
    q.tile((0.0, -0.081, 0.197), (w + 0.185, 0.171, 0.337), c.shoe, 0.068, 0.016, 1)
    q.block((0.0, -0.162, 0.211), (w + 0.155, 0.078, 0.084), c.pin)
    q.block((0.0, -0.108, h + 0.062), (w + 0.155, 0.103, 0.054), c.pin)
    for s in (-1.0, 1.0):
        x = s * w * 0.5
        q.tile((x, -0.101, h * 0.5 + 0.073), (0.166, 0.182, h + 0.189), c.shoe, 0.043, 0.015, 2)
        q.block((x, -0.183, h * 0.5 + 0.071), (0.062, 0.058, 0.61 * h), c.lamp2)
        for z in (0.39, h - 0.119):
            fit(q, (x, -0.175, z), 0.063, c.pin, edge=c.accent)
    draw = {
        "tideglaze": fire,
        "saltstill": condenser,
        "leaftea": tendril,
        "rainfruit": store,
        "chartroom": currents,
        "loftworks": battens,
    }
    (back or draw[g.family])(q, g, c)
