"""Loft for weaving and tensioning a flexible solar skin above the harbour."""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_beacons.atelier import bench, hoop
from ..meridian_frontage.benches import rack
from ..meridian_frontage.cordage import bearing, winding
from ..meridian_frontage.joinery import bead, fit, hose
from ..meridian_frontage.rigging import foil
from . import premises, upper


def awning(p, c, left, right, tint):
    """Saddle between four pins. Cutouts in the edges pull toward the centre."""

    def cut(u, v):
        a, b = left
        d, e = right
        t, s = [np.asarray(w)[..., None] for w in np.broadcast_arrays(u, v)]
        q = (a + (b - a) * s) * (1.0 - t) + (d + (e - d) * s) * t
        x = 0.398 * np.sin(pi * v) * (1.0 - 2.0 * u)
        y = 0.531 * np.sin(pi * u) * (1.0 - 2.0 * v)
        z = 0.181 * np.sin(2 * pi * u) * np.sin(pi * v) - 0.213 * np.sin(pi * v)
        return q + point(x, y, z)

    u, v = np.meshgrid(
        np.linspace(0.0, 1.0, 5 if p.collision else 15), np.linspace(0.0, 1.0, 7 if p.collision else 19)
    )
    skin = cut(u, v)
    p.ribbon(skin, skin - [0.0, 0.0, 0.087], tint, c.body, c.pin)
    if p.collision:
        return
    for k, edge in enumerate((0, -1)):
        p.tube(skin[edge], 0.076, c.shoe, n=9)
        col = skin[:, edge]
        p.tube(col, 0.064, c.pin, 8)
        for v in (0.0, 1.0):
            a = p.place(cut(k, v))
            a.disc((0.0, 0.0, 0.0), 0.194, 0.211, c.heat, 14, 0.027)
            a.disc((0.0, 0.0, 0.096), 0.133, 0.084, c.lamp, 10, 0.016)
    for j in range(2, 13, 2):
        p.tube(skin[:, j], 0.027, c.shoe if j != 6 else c.lamp2, 7)
    for j in (1, 6, 11, 15):
        trim = skin[j : j + 2]
        p.ribbon(
            trim + [0.0, 0.0, 0.028],
            trim - [0.0, 0.0, 0.049],
            c.pin if j in (1, 15) else c.body,
            c.shoe,
            c.lining,
        )
    for line in skin[3:-1:3]:
        p.tube(line - [0.0, 0.0, 0.047], 0.046, c.heat, 8)


def masts(p, g, c):
    z = g.levels[-1]
    p = p.place((0.0, 0.0, z))
    pins = np.array(
        [
            [[-4.063, -3.806, 0.938], [-4.083, 3.791, 3.043]],
            [[-0.891, -3.736, 2.941], [-1.414, 3.68, 1.118]],
            [[0.571, -3.742, 2.669], [0.161, 3.623, 0.936]],
            [[3.061, -3.342, 0.996], [3.71, 3.674, 2.906]],
        ]
    )
    for j, (a, b) in enumerate(pins):
        for i, (x, y, h) in enumerate((a, b)):
            q = p.place((x, y, 0.0))
            top = g.height - z if (j, i) == (0, 1) else h + 0.313
            q.pot(
                (0.0, 0.0, 0.0),
                [
                    (-0.121, 0.379),
                    (0.131, 0.399),
                    (0.279, 0.277),
                    (0.451, 0.169),
                    (0.893 * h, 0.117),
                    (h + 0.21, 0.089),
                    (top, 0.083),
                ],
                [c.shoe, c.heat, c.pin, c.body, c.shoe, c.lamp2],
                n=8 if p.collision else 14,
            )
            if p.collision:
                continue
            q.disc((0.0, 0.0, 0.497), 0.23, 0.131, c.pin, 10, 0.014)
            for t in (-1.0, 1.0):
                q.brace((0.271 * t, 0.0, 0.0), (0.082 * t, 0.0, 0.729), 0.083, 0.097, c.heat, bevel=0.009)
    for a, b, shade in [(0, 1, c.accent), (2, 3, "cell")]:
        awning(p, c, pins[a], pins[b], shade)
    # A pair of weatherproof spool cassettes and the cable race under the gap.
    p.tile((-0.283, -0.067, 0.108), (0.976, 8.371, 0.282), c.shoe, 0.169, 0.0 if p.collision else 0.026, 2)
    if not p.collision:
        for j, y in enumerate((-2.643, 1.412)):
            q = p.place((-0.263, y, 0.228), pitch=0.0)
            q.tile((0.0, 0.0, 0.214), (0.861, 1.609, 0.456), c.lining, 0.123, 0.019)
            for i in range(8):
                q.tile(
                    (0.0, -0.673 + 0.19 * i, 0.441),
                    (0.711, 0.101, 0.096),
                    c.heat if i else c.lamp,
                    0.039,
                    0.016,
                )
        for k in (-1.0, 1.0):
            p.rod((-0.264 + 0.239 * k, -4.125, 0.279), (-0.264 + 0.239 * k, 4.029, 0.279), 0.061, c.pin, n=9)
        for a, b in zip(pins[1], pins[2], strict=True):
            hose(p, a, b, 0.047, c.shoe, c.pin)
            p.tube(path(a, (a + b) * 0.5 - [0.0, 0.0, 0.416], b), 0.026, c.lamp2, n=7)


def gantry(p, g, c):
    # Two capstans carry the paired lines across the corner, anchored to
    # the service floor. Wall returns protect the attachments from spray.
    q = next(a for j, a, _ in bench(p, upper.ring(g, 1)) if j == 1)
    for s in (-1.0, 1.0):
        a = q.place((0.481 * s, -0.449, 9.217 + 0.381 * s), roll=90.0)
        a.disc((0.0, 0.0, -0.161), 0.201, 0.669, c.shoe, 10, 0.0)
        if p.collision:
            a.disc((0.0, 0.0, 0.041), 0.596, 0.263, c.pin, 12, 0.0)
        else:
            bearing(a, c, 0.586)
            hoop(a, (0.0, 0.0, 0.031), 0.571, 0.571, 0.041, c.lamp2 if s < 0 else c.lamp, n=32)
            q.tube(
                path(
                    (0.473 * s, -0.448, 9.21 + 0.381 * s),
                    (0.77 * s, -0.632, 8.292),
                    (0.61 * s, -0.691, 6.981),
                    (0.681 * s, -0.086, 7.623),
                ),
                0.054,
                c.shoe,
                9,
            )
    if p.collision:
        return
    for angle in (0.0, 90.0):
        a = p.place(yaw=angle, mirror=angle > 0)
        y = np.array([4.68, 4.68, 4.27, 4.27, 4.571, 4.571])
        z = np.array([4.166, 7.363, 7.909, 10.438, 11.073, 14.08])
        for j in range(3):
            run = point(-4.183 + j * 0.311, -y, z)
            a.tube(run, 0.086 if j == 1 else 0.121, c.pin if j == 1 else c.heat, 9)
            for i, v in enumerate(run):
                a.disc(v, 0.131 if j == 1 else 0.151, 0.219, c.shoe, 10, 0.016)
                a.brace(v, v + [0.0, 0.43, 0.0], 0.136, 0.077, c.lining, bevel=0.006)
        q = a.place((-2.04, -4.281, 8.267))
        q.tile((0.0, 0.0, 0.0), (2.717, 0.443, 0.973), c.shoe, 0.123, 0.044)
        q.tile((0.0, -0.231, 0.0), (2.539, 0.161, 0.792), c.body, 0.058, 0.019)
        for i in range(12):
            b = q.place((-1.127 + 0.207 * i, -0.311, 0.0), pitch=11.0)
            b.tile((0.0, 0.0, 0.0), (0.154, 0.129, 0.619), c.lining, 0.057, 0.018)
            b.block((0.0, -0.069, 0.0), (0.073, 0.032, 0.421), c.lamp if i in (1, 2, 3) else c.pin)
        for i in (0, 2):
            wall = g.a - upper.SECTIONS[g.family][i][0]
            q = a.place((-0.144, -wall, g.levels[i] + 0.309))
            q.tile((0.0, -0.127, 0.0), (4.436, 0.539, 0.212), c.lining, 0.119, 0.033)
            q.block((0.0, -0.379, 0.0), (4.044, 0.078, 0.094), c.lamp2)
            for x in np.linspace(-2.116, 2.116, 6):
                q.brace((x, 0.0, -0.292), (x, -0.381, 0.0), 0.127, 0.086, c.pin, bevel=0.009)


def rollers(a, w, c, *, cloth):
    """Ends of the cloth roll are independent bearings."""
    q = a.place(pitch=90.0)
    q.disc((0.0, 0.0, 0.0), 0.168, w, c.shoe, n=16, b=0.013)
    q.disc((0.0, 0.0, 0.0), 0.238, w - 0.224, cloth, n=20, b=0.019)
    for s in (-1.0, 1.0):
        b = q.place((0.0, 0.0, s * (w * 0.5 - 0.109)))
        b.disc((0.0, 0.0, 0.0), 0.281, 0.113, c.body, n=20, b=0.019)
        b.disc((0.0, 0.0, 0.0), 0.289, 0.054, c.pin, n=20, b=0.012)
    for j, t in enumerate(np.linspace(-0.312, 0.312, 7)):
        hoop(q, (0.0, 0.0, t * w), 0.24, 0.24, 0.014, c.heat if j % 3 else c.pin, n=18, lathe=6)


def loom(p, g, c):
    """Feed the cloth between rollers. The hanging face follows the guides."""
    q = premises.against_side(p, g).place((-1.387, 0.0, 0.0))
    for s in (-1.0, 1.0):
        a = q.place((1.611 * s, -0.364, 0.0))
        a.tile((0.0, 0.0, 1.632), (0.238, 0.657, 3.242), c.shoe, 0.087, 0.0 if p.collision else 0.021)
        a.tile((0.0, 0.0, 0.293), (0.371, 0.812, 0.579), c.body, 0.094, 0.0 if p.collision else 0.036)
        if p.collision:
            continue
        a.rod((0.0, -0.289, 0.578), (0.0, -0.289, 3.031), 0.083, c.pin, n=8)
        for z in (0.621, 1.74, 2.513, 3.116):
            b = a.place((0.0, -0.337, z))
            b.tile((0.0, 0.0, 0.0), (0.266, 0.216, 0.176), c.lining, 0.067, 0.023)
            fit(b, (0.0, -0.099, 0.0), 0.066, c.pin, edge=c.lamp2)
    for i, z in enumerate((0.809, 2.777)):
        a = q.place((0.0, -0.308, z))
        if p.collision:
            a.rod((-1.663, 0.0, 0.0), (1.663, 0.0, 0.0), 0.269, c.lining, 10)
        else:
            rollers(a, 3.442, c, cloth=c.accent if i else c.body)
    if p.collision:
        q.block((0.0, -0.353, 1.749), (2.937, 0.384, 1.947), c.shoe)
        return
    u, v = np.meshgrid(np.linspace(-1.0, 1.0, 31), np.linspace(0.0, 1.0, 17))
    x = 1.379 * u
    y = -0.427 - 0.138 * np.sin(6 * pi * u + 0.66 * v) * np.sin(pi * v) - 0.131 * np.sin(pi * v)
    face = point(x, y, 0.819 + 1.913 * v)
    q.ribbon(face, face + [0.0, 0.061, 0.0], c.accent, c.body, c.pin)
    for k in range(1, 30, 2):
        q.tube(face[:, k], 0.023, c.lamp2 if k % 11 == 1 else c.pin, 7)
    for k in (3, 4, 11):
        q.tube(face[k], 0.019, c.heat, 7)
    q.tile((0.0, -0.731, 1.169), (3.402, 0.208, 0.189), c.lining, 0.063, 0.013)
    a = q.place((0.277, -0.742, 1.171))
    a.tile((0.0, 0.0, 0.0), (0.841, 0.278, 0.349), c.shoe, 0.093, 0.027)
    a.block((0.0, -0.131, 0.0), (0.663, 0.066, 0.207), c.pin)
    for x in np.linspace(-0.245, 0.245, 6):
        fit(a, (x, -0.154, 0.0), 0.029, c.heat, edge=c.lamp)
    a.tube(
        path((0.0, 0.0, 0.167), (-0.171, 0.0, 0.498), (0.891, 0.0, 0.121), (1.309, 0.0, 0.465)),
        0.041,
        c.shoe,
        n=9,
    )


def model_sail(p, g, c):
    """One standing display behind the two shop windows."""
    a = p.place((2.932, -2.951, 0.0), yaw=214.0)
    a.tile((0.0, 0.0, 0.277), (1.933, 1.043, 0.513), c.shoe, 0.209, 0.0 if p.collision else 0.049)
    a.tile((0.0, 0.0, 0.537), (2.104, 1.164, 0.202), c.body, 0.211, 0.0 if p.collision else 0.042)
    a.rod((-0.642, 0.057, 0.471), (-0.642, 0.057, 3.103), 0.071, c.pin, n=8)
    a.rod((-0.861, 0.054, 0.801), (0.901, 0.054, 0.801), 0.063, c.pin, n=7)
    a.rod((-0.818, 0.053, 2.829), (-0.129, 0.053, 3.047), 0.061, c.pin, n=8)
    foil(
        a,
        c,
        [(-0.634, 0.0, 0.806), (0.867, 0.0, 0.806), (-0.622, 0.0, 2.873), (-0.144, 0.0, 3.068)],
        c.body,
        0.224,
        short=True,
    )
    if p.collision:
        return
    for i in range(2):
        q = a.place((0.476 + i * 0.224, 0.069, 0.618))
        q.disc((0.0, 0.0, 0.131), 0.104, 0.278, c.lining, n=10, b=0.017)
        q.disc((0.0, 0.0, 0.218), 0.121, 0.082, c.pin, n=10, b=0.008)
    a.tube(path((-0.608, 0.057, 2.953), (0.073, 0.246, 1.112), (0.946, 0.024, 0.834)), 0.031, c.lamp2, n=7)
    a.block((0.0, -0.481, 0.339), (1.572, 0.101, 0.137), c.heat)
    a.block((0.0, -0.533, 0.339), (1.461, 0.039, 0.071), c.lamp)
    q = premises.sign(p, g)
    # A folded relief repeats the triplet of guide seams in the loom.
    for i in range(3):
        b = q.place((0.351 * (i - 1), 0.0, 0.036))
        line = path(
            (-0.147, -0.51, 0.0), (0.227, -0.204, 0.0), (-0.257, 0.35, 0.0), (0.139, 0.651, 0.0), n=17
        )
        b.tube(line, 0.041, c.lamp2 if i == 1 else c.lamp, 8)
    for s in (-1.0, 1.0):
        q.tube(
            path((-0.637, 0.574 * s, 0.041), (0.0, 1.134 * s, 0.041), (0.637, 0.574 * s, 0.041)),
            0.038,
            c.pin,
            9,
        )


def reels(p, g, c, back):
    q = premises.against_back(p, g).place((-2.276, 0.0, 0.0))
    if p.collision:
        q.block((0.0, -0.116, 2.104), (4.465, 0.644, 2.396), c.shoe)
        return
    for i, x in enumerate(np.linspace(-2.117, 2.117, 4)):
        q.tile((x, -0.249, 2.021), (0.149, 0.473, 2.233), c.shoe, 0.064, 0.026)
    for i, z in enumerate((1.709, 2.39, 3.091)):
        rack(q, 4.433, 0.694, z, c, lamps=i == 2)
        for j, x in enumerate((-1.422, 0.0, 1.422)):
            if i == 2:
                continue
            coat = (c.body, c.pin, c.lining, c.accent, c.counter, c.heat)[3 * i + j]
            a = q.place((x, -0.273, z + 0.291))
            rollers(a, 1.281, c, cloth=coat)
    for i in range(6):
        a = back.place((-1.928 + 0.761 * i, -0.093, 0.0))
        b = a.place((0.0, 0.0, 0.25))
        b.disc((0.0, 0.0, 0.0), 0.151, 0.521, c.body, n=14, b=0.014)
        if i % 2:
            winding(b, 0.161, 0.287, 0.039, 4, c.lining if i == 3 else c.accent)
        else:
            b.disc((0.0, 0.0, 0.0), 0.211, 0.344, c.pin, n=16, b=0.021)
        for s in (-1.0, 1.0):
            b.disc((0.0, 0.0, 0.203 * s), 0.241, 0.078, c.heat, 12, 0.013)
    # Linked line samples hang on a single wave above the customer bench.
    a = premises.against_back(p, g).place((2.216, 0.0, 2.611))
    line = point(np.linspace(-1.722, 1.722, 25), -0.102, 0.236 * np.sin(np.linspace(0.0, 2 * pi, 25)))
    a.tube(line, 0.079, c.pin, n=8)
    for j, start in enumerate(line[2:-1:4]):
        q = a.place(start)
        q.rod((0.0, 0.0, 0.123), (0.0, 0.0, -0.761), 0.047, c.shoe, n=8)
        q.place(roll=90.0).disc((0.0, 0.0, -0.017), 0.214, 0.187, c.body, 16, 0.017)
        q.tube(
            path((0.0, 0.0, -0.116), (0.271, -0.171, -0.391), (0.314, -0.11, -1.08), (0.0, 0.0, -0.753)),
            0.037,
            c.lamp2 if j % 2 else c.heat,
            n=7,
        )
        bead(q, (0.0, 0.0, -0.744), 0.194, 0.218, c.lamp, n=10)


def benchwork(p, c):
    a = p.place((-0.466, 0.0, 0.0), yaw=-12.0)
    a.tile((0.0, 0.0, 0.071), (1.228, 0.684, 0.153), c.body, 0.093, 0.021)
    rollers(a.place((0.0, 0.0, 0.423)), 1.174, c, cloth=c.lining)
    for x in (-0.512, 0.512):
        a.tile((x, 0.0, 0.239), (0.127, 0.488, 0.346), c.shoe, 0.061, 0.018)
    b = p.place((0.75, 0.0, 0.0), yaw=12.0)
    b.tile((0.0, 0.0, 0.018), (0.761, 0.626, 0.073), c.lining, 0.066, 0.021)
    for i, x in enumerate((-0.22, 0.0, 0.221)):
        a = b.place((x, -0.116, 0.185))
        a.disc((0.0, 0.0, 0.0), 0.069, 0.287, c.shoe, n=10, b=0.013)
        winding(a, 0.08, 0.166, 0.026, 3, (c.body, c.pin, c.heat)[i])
        for z in (-0.109, 0.109):
            a.disc((0.0, 0.0, z), 0.104, 0.056, c.heat, n=10, b=0.009)
    b.tile((0.0, 0.128, 0.09), (0.619, 0.143, 0.116), c.pin, 0.047, 0.018)
    for i in range(5):
        b.disc((0.107 * (i - 2), 0.119, 0.148), 0.038, 0.043, c.shoe if i > 0 else c.lamp, 10, 0.007)


def build(p, g, c, work, back):
    masts(p, g, c)
    gantry(p, g, c)
    loom(p, g, c)
    model_sail(p, g, c)
    reels(p, g, c, back)
    if not p.collision:
        benchwork(work, c)
