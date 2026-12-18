"""The celestial atlas. Sliding roof, public instrument and star charts."""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_beacons.atelier import bench, hoop, ringwall
from ..meridian_frontage.archive import bookcase
from ..meridian_frontage.joinery import bead
from . import premises, upper


def roof(p, g, c):
    """Shallow metal dome with inset guide rails and a folded shutter."""
    z = g.levels[-1]
    p = p.place((-0.572, 0.587, z), yaw=37.0)
    t = np.linspace(0.0, 1.517, 8 if p.collision else 16)
    unit = np.array([[0.615 + 2.101 * np.sin(a), 3.617 * np.cos(a)] for a in t])
    joints = np.r_[
        np.array([[-0.112, 3.431], [0.208, 3.736], [0.284, 3.846], [0.463, 3.862], [0.544, 3.621]]), unit
    ]
    p.pot(
        (0.0, 0.0, 0.0),
        joints,
        [c.body, c.lining, c.pin, c.body, c.shoe] + [c.lining] * (len(t) - 1),
        n=20 if p.collision else 64,
    )
    h = g.height - z
    p.pot(
        (0.0, 0.0, 0.0),
        [(2.532, 0.581), (2.816, 0.527), (2.916, 0.425), (3.029, 0.417), (h, 0.142)],
        [c.shoe, c.body, c.pin, c.lamp2],
        n=10 if p.collision else 24,
    )
    if p.collision:
        return
    hoop(p, (0.0, 0.0, 0.274), 3.788, 3.788, 0.065, c.lamp2, n=64)
    for k in range(24):
        a = p.place(yaw=15 * k)
        a.tile((0.0, -3.669, 0.377), (0.166, 0.361, 0.454), c.shoe, 0.061, 0.026)
        if k % 12 == 0:
            continue
        extent = 1.31 if k % 12 not in (1, 11) else 0.573
        t = np.linspace(0.036, extent, 17 if extent > 1.0 else 9)
        line = point(0.0, -3.619 * np.cos(t), 0.615 + 2.101 * np.sin(t))
        a.tube(line, 0.061, c.pin, n=8)
        a.brace((0.0, -3.584, 0.714), (0.0, -3.718, 0.398), 0.123, 0.124, c.pin, bevel=0.018)
        if k % 2 == 1:
            continue
        a.tube(line[1:7] + [0.0, -0.039, 0.034], 0.029, c.lamp, n=8)
        a.tile((0.0, -3.592, 0.919), (0.251, 0.192, 0.312), c.body, 0.073, 0.027)
    for k in (4, 7, 10):
        z, r = unit[k]
        hoop(p, (0.0, 0.0, z), r, r, 0.027, c.body if k == 7 else c.shoe, n=56, lathe=6)

    def shutter(u, a, r=1.0):
        return point(u, -3.697 * r * np.cos(a), 0.627 + 2.164 * r * np.sin(a))

    t = np.linspace(0.0, pi, 47)
    u, a = np.meshgrid([-0.761, 0.761], t)
    face = shutter(u, a)
    p.ribbon(face, shutter(u, a, 0.873), c.shoe, c.body, c.lining, flip=False)
    for x in (-0.737, 0.737):
        p.tube(shutter(x, t), 0.114, c.body, n=10)
        p.tube(shutter(x, t, 1.039), 0.046, c.pin, n=8)
    for i, (a, b) in enumerate(
        ((0.014, 0.313), (0.321, 0.484), (0.495, 0.651), (1.298, 1.594), (1.602, 2.11), (2.12, 3.137))
    ):
        u, angle = np.meshgrid([-0.622, 0.622], np.linspace(a, b, 11))
        p.ribbon(
            shutter(u, angle, 1.049), shutter(u, angle, 0.969), c.body if i % 2 else c.pin, c.shoe, c.shoe
        )
        p.tube(shutter(np.linspace(-0.671, 0.671, 3), a, 1.048), 0.039, c.lamp2, n=8)
    q = p.place(shutter(0.0, 0.917, 0.981), roll=26.0)
    q.pot(
        (0.0, 0.0, 0.0),
        [(-0.267, 0.383), (0.091, 0.574), (0.232, 0.573), (0.307, 0.409), (0.333, 0.374)],
        [c.shoe, c.pin, c.lamp, c.accent],
        n=32,
    )
    q.disc((0.0, 0.0, 0.34), 0.331, 0.056, c.shoe, n=24, b=0.013)
    q.disc((0.0, 0.0, 0.369), 0.248, 0.054, c.lining, n=24, b=0.012)
    hoop(q, (0.0, 0.0, 0.39), 0.18, 0.18, 0.026, "jade", n=20)


def streets(p, g, c):
    # The two outer buttresses follow each setback in the tower. Their
    # inward hips are load paths continuous to the ground-floor cornice.
    for angle in (0.0, 90.0):
        a = p.place(yaw=angle, mirror=angle > 0)
        top = g.levels[-1]
        line = np.array(
            [
                [-3.842, -4.436, g.landing - 0.21],
                [-3.842, -4.498, 7.684],
                [-3.842, -4.581, 8.341],
                [-3.842, -4.589, 10.981],
                [-3.842, -4.343, 11.621],
                [-3.842, -4.296, 14.031],
                [-3.842, -3.916, 14.937],
                [-3.842, -3.879, top - 0.277],
            ]
        )
        a.tube(line, 0.328, c.body, n=6 if p.collision else 10)
        if p.collision:
            continue
        for j, s in enumerate((-1.0, 1.0)):
            a.tube(line + [0.217 * s, -0.198, 0.0], 0.113, c.pin, 8)
        a.tube(line + [0.0, -0.308, 0.0], 0.054, c.lamp2, 8)
        chambers = a.place((-3.842, -4.586, 10.441))
        chambers.tile((0.0, 0.0, 0.0), (0.903, 0.657, 1.226), c.body, 0.176, 0.043)
        chambers.tile((0.0, -0.31, 0.0), (0.703, 0.149, 0.911), c.lining, 0.074, 0.027)
        for h in np.linspace(-0.352, 0.352, 6):
            chambers.block((0.0, -0.373, h), (0.511, 0.069, 0.076), c.pin)
    if p.collision:
        return
    for j in range(4):
        z = g.levels[j]
        q = next(a for k, a, _ in bench(p, upper.ring(g, j)) if k == 1).place((0.0, 0.0, z))
        w = upper.SECTIONS[g.family][j][1] * 0.671
        # Splayed corner rails wrap ornamental star rosettes.
        theta = np.linspace(-1.0, 1.0, 25)
        arc = point(w * theta, -0.176 - 0.611 * (1.0 - theta**2), 0.334 + 0.294 * (1 - theta**2))
        e = arc - [0.0, 0.0, 0.469]
        top = np.stack([e, point(w * theta, 0.043, e[:, 2])])
        q.ribbon(top, top - [0.0, 0.0, 0.146], c.body, c.shoe, c.pin)
        q.tube(arc, 0.056, c.pin, 8)
        q.tube(e, 0.063, c.shoe, 10)
        for i in range(0, len(arc), 2):
            q.rod(e[i], arc[i], 0.037, c.lamp2 if i % 6 == 0 else c.pin, 8)
        for t in (-1.0, 1.0):
            q.brace((w * t, -0.197, 0.39), (w * t, 0.017, 0.519), 0.073, 0.081, c.pin, bevel=0.007)
        for i, t in enumerate(np.linspace(-0.797, 0.793, 5)):
            x = w * t
            y = -0.204 - 0.617 * (1.0 - t * t)
            h = 0.111 + 0.294 * (1.0 - t * t)
            b = q.place((x, y, h), yaw=t * 29.0, roll=90.0)
            hoop(b, (0.0, 0.0, 0.0), 0.213, 0.216, 0.029, c.body, 16)
            b.rod((0.0, -0.218, 0.0), (0.0, 0.221, 0.0), 0.016, c.pin, 7)
            b.rod((-0.214, 0.0, 0.0), (0.216, 0.0, 0.0), 0.017, c.pin, 7)
            bead(b, (0.0, 0.0, 0.0), 0.094, 0.117, "jade" if j % 2 == 1 else c.lamp, n=10)


def globe(a, r, c, coat):
    t = np.linspace(-1.441, 1.441, 16)
    a.pot((0.0, 0.0, 0.0), np.array([np.sin(t), np.cos(t)]).T * r, coat, n=26)
    hoop(a, (0.0, 0.0, 0.0), r, r, 0.043 * r, c.pin, 32, 6)
    for i in (3, 6, 12):
        h, span = r * np.sin(t[i]), r * np.cos(t[i])
        hoop(a, (0.0, 0.0, h), span, span, 0.031 * r, c.lamp if i == 6 else c.shoe, 28, 6)


def instrument(p, g, c):
    """An armillary over a disk table in the hollow at the street corner."""
    q = p.place((2.827, -2.827, 0.0), yaw=223.0)
    if p.collision:
        q.pot(
            (0.0, 0.0, 0.0),
            [(0.013, 0.753), (0.756, 0.989), (0.907, 0.827), (1.991, 0.934), (2.732, 0.476)],
            c.body,
            n=12,
        )
        return
    q.pot(
        (0.0, 0.0, 0.0),
        [
            (0.014, 0.641),
            (0.149, 0.833),
            (0.264, 0.821),
            (0.481, 0.577),
            (0.55, 0.587),
            (0.748, 0.978),
            (0.802, 0.989),
            (0.851, 0.939),
            (0.914, 0.893),
        ],
        [c.body, c.shoe, c.lining, c.pin, c.body, c.pin, c.shoe, c.lining],
        n=32,
    )
    hoop(q, (0.0, 0.0, 0.314), 0.757, 0.757, 0.043, c.lamp2, n=36)
    q.disc((0.0, 0.0, 0.92), 0.633, 0.063, c.shoe, 24, 0.013)
    for k in range(20):
        b = q.place(yaw=18 * k)
        b.tile((0.739, 0.0, 0.914), (0.182, 0.058, 0.049), c.pin, 0.021, 0.007)
        if k % 2:
            continue
        b.brace((0.71, 0.0, 0.126), (0.611, 0.0, 0.599), 0.109, 0.148, c.pin, bevel=0.017)
    a = q.place((0.0, 0.0, 1.932))
    globe(a.place(pitch=47.0), 0.371, c, c.accent)
    a.rod((0.0, 0.0, -1.048), (0.0, 0.0, 0.392), 0.041, c.pin, 9)
    for j, (r, yaw, pitch) in enumerate(((0.617, 0.0, -21.0), (0.822, 47.0, 24.0), (1.018, 0.0, 0.0))):
        b = a.place(yaw=yaw, pitch=pitch, roll=90.0)
        ringwall(
            b,
            (0.0, 0.0, 0.0),
            [(r - 0.034, -0.048), (r + 0.026, -0.048), (r + 0.026, 0.034), (r - 0.034, 0.034)],
            [c.pin, c.body, c.pin, c.shoe],
            n=48,
        )
        b.rod((0.0, -r, 0.0), (0.0, r, 0.0), 0.031, c.pin, 7)
        theta = 1.571 * j + 1.192
        x, y = np.cos(theta) * r, np.sin(theta) * r
        globe(b.place((x, y, 0.0)), 0.096 + 0.026 * j, c, c.lamp2 if j == 0 else c.lining)
        for k in range(9):
            b.place(yaw=40.0 * k).disc(
                (r, 0.0, 0.027), 0.041, 0.094, "jade" if (k + j) % 4 else c.lamp, n=8, b=0.0
            )
    for u in (-1.0, 1.0):
        a.brace((0.767 * u, 0.0, -1.061), (0.987 * u, 0.0, -0.106), 0.096, 0.113, c.body, bevel=0.014)
        a.rod((0.831 * u, 0.0, -0.097), (1.105 * u, 0.0, -0.097), 0.087, c.pin, 10)
        a.rod((0.307 * u, 0.0, -1.071), (0.943 * u, 0.0, -0.356), 0.047, c.pin, 9)


def planets(a, c, r):
    """A compressed projection of the sky. Orbits have actual thickness."""
    q = a.place(axes=np.diag([r, r, r]))
    q.disc((0.0, 0.0, -0.044), 1.0, 0.221, c.shoe, n=40, b=0.024)
    if q.collision:
        return
    hoop(q, (0.0, 0.0, 0.056), 0.979, 0.979, 0.027, c.pin, 48)
    for j in range(18):
        b = q.place(yaw=20 * j)
        b.tile((0.904, 0.0, 0.073), (0.123, 0.024, 0.036), c.lamp if j % 3 == 0 else c.pin, 0.009, 0.0)
    for i in range(3):
        b = q.place(yaw=-29.0 * i)
        scale = 0.407 + 0.179 * i
        hoop(b, (0.0, 0.0, 0.079), scale, 0.729 * scale, 0.018, c.accent if i == 1 else c.pin, 32, 6)
        b.rod((-scale, 0.0, 0.071), (scale, 0.0, 0.071), 0.012, c.pin, 7)
        bead(b, (scale, 0.0, 0.092), 0.129, 0.123, c.lamp if i % 2 else "jade", n=12)
        if not i:
            b.disc((0.0, 0.0, 0.101), 0.184, 0.153, c.lining, 16, 0.019)
            hoop(b, (0.0, 0.0, 0.176), 0.116, 0.116, 0.019, c.lamp2, 24)
    for k in range(33):
        t = k * 2.4
        v = 0.239 + 0.577 * (k / 33.0) ** 0.612
        q.disc((v * np.cos(t), v * np.sin(t), 0.068), 0.021 if k % 5 else 0.037, 0.044, c.lamp2, n=6, b=0.0)


def library(p, g, c):
    a = premises.against_side(p, g)
    planets(a.place((-1.214, -0.17, 1.866), roll=90.0), c, 1.417)
    books = premises.against_back(p, g)
    for x in (-3.455, -1.021):
        if p.collision:
            books.block((x, -0.127, 1.949), (2.337, 0.387, 1.956), c.lining)
        else:
            bookcase(books.place((0.0, -1.829, 0.877)), c, x, 2.297, int((x + 5) * 113), 3)
    if p.collision:
        return
    planets(premises.sign(p, g), c, 0.831)
    q = books.place((2.342, -0.138, 2.057))
    q.front().tile((0.0, 0.0, 0.0), (3.57, 1.759, 0.227), c.shoe, 0.334, 0.045, 5)
    t = np.linspace(-1.0, 1.0, 33)
    for k in range(9):
        r = 1.0 - (k - 4) ** 2 * 0.031
        z = 0.131 * (k - 4) + 0.183 * np.sin(4.775 * t + 0.283 * k)
        line = point(1.507 * t * r, -0.121, z)
        q.tube(line, 0.021, "jade" if k == 4 else c.pin, 7)
        for i in range(3):
            bead(q, line[(i * 7 + 23 * k) % 32], 0.097, 0.099, c.lamp2, n=8)
    # Writing recess with a trio of continuous low reading lamps.
    for j in range(3):
        x = 0.973 + 1.35 * j
        b = books.place((x, -0.113, 2.969))
        b.tube(
            path((0.0, 0.211, 0.0), (0.0, -0.41, 0.123), (0.0, -0.66, -0.041), (0.0, -0.703, -0.326)),
            0.049,
            c.pin,
            8,
        )
        b.pot(
            (0.0, -0.694, -0.339),
            [(-0.24, 0.342), (-0.196, 0.331), (0.006, 0.193), (0.084, 0.117)],
            [c.lamp, c.body, c.pin],
            n=20,
        )
    for i, xx in enumerate((-3.657, 1.201, 2.633)):
        q = a.place((xx, 0.0, 1.624), roll=90.0)
        planets(q, c, 0.623 if i != 2 else 0.491)
        b = a.place((xx, -0.133, 0.637))
        b.tile((0.0, 0.0, 0.0), (0.823, 0.361, 0.133), c.body, 0.09, 0.026)
        for h in (-0.276, 0.279):
            b.brace((h, 0.123, -0.029), (h, -0.037, 0.593), 0.084, 0.102, c.pin, bevel=0.011)


def charts(work, back, c):
    # Constant centre of the drawing machine. The brass arms carry the
    # sight and the hinged ruler over the slate drawing surface.
    a = work.place((0.329, 0.0, 0.0), yaw=-6.0)
    a.tile((0.0, 0.0, 0.083), (1.426, 0.77, 0.189), c.body, 0.148, 0.029)
    a.tile((0.0, 0.0, 0.172), (1.373, 0.741, 0.051), c.lining, 0.132, 0.013)
    for k in range(4):
        q = a.place((-0.2, 0.0, 0.194), yaw=12 * k)
        hoop(q, (0.0, 0.0, 0.0), 0.389, 0.187, 0.014, c.pin if k else "jade", n=26, lathe=6)
    a.rod((0.474, 0.264, 0.161), (0.474, 0.264, 0.487), 0.044, c.pin, 8)
    a.rod((0.474, 0.264, 0.447), (0.084, -0.01, 0.347), 0.033, c.shoe, 7)
    a.rod((0.084, -0.01, 0.347), (-0.204, 0.051, 0.302), 0.043, c.pin, 8)
    a.disc((-0.204, 0.051, 0.284), 0.089, 0.09, c.body, 10, 0.012)
    for i in range(6):
        a.disc((0.478, 0.132 - 0.052 * i, 0.201), 0.022, 0.048, c.lamp if i < 2 else c.shoe, n=8, b=0.0)
    for idx, (q, x, layers) in enumerate(((work, -0.87, 3), (back, -1.316, 2), (back, 0.92, 3))):
        a = q.place((x, -0.133, 0.0))
        for i in range(layers):
            v = a.place((0.0, 0.0, 0.087 * i + 0.018), yaw=22 * np.sin(3.12 * i + idx), pitch=90.0)
            v.tile((0.0, 0.0, 0.0), (0.091, 0.377, 0.456), c.lining if i % 2 else c.shoe, 0.036, 0.012)
            v.tile((0.0, -0.181, 0.0), (0.073, 0.031, 0.393), c.pin, 0.014, 0.006)
    for i in range(5):
        q = back.place((-0.621 + i * 0.238, -0.103, 0.0))
        q.disc((0.0, 0.0, 0.244), 0.103, 0.52, c.body, n=12, b=0.008)
        q.disc((0.0, 0.0, 0.475), 0.117, 0.093, c.pin, n=12, b=0.013)
        q.disc((0.0, 0.0, 0.194), 0.11, 0.109, c.shoe, n=12, b=0.0)


def build(p, g, c, work, back):
    roof(p, g, c)
    streets(p, g, c)
    instrument(p, g, c)
    library(p, g, c)
    if not p.collision:
        charts(work, back, c)
