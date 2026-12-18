"""Tea rooms with a sprung copper roof, hanging herb beds and a tasting table."""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_beacons.atelier import bench, hoop
from ..meridian_frontage import espalier
from ..meridian_frontage.benches import rack
from ..meridian_frontage.joinery import bead, fit
from ..meridian_frontage.pottery import vase
from . import premises, upper


def petal(p, c, k, n, r, h, *, upper):
    """A fluted copper sheet. Long seams lie on radial curved timbers."""
    u, v = np.meshgrid(
        np.linspace(-1.0, 1.0, 3 if p.collision else 7), np.linspace(0.0, 1.0, 6 if p.collision else 10)
    )
    t = (u + 2 * k + (0.91 if upper else 0.0)) * pi / n
    radius = 0.139 + (r - 0.139) * v * (1.0 - 0.103 * v**3 * u**2)
    z = h - (0.813 if upper else 0.697) * (v**0.754) + (0.448 if upper else 0.311) * v**4
    z += 0.139 * (1.0 - u * u) * v**1.4
    face = point(np.cos(t) * radius, np.sin(t) * radius, z)
    if p.collision:
        p.ribbon(face, face - [0.0, 0.0, 0.217], c.shoe, flip=True)
        return
    p.ribbon(face, face - [0.0, 0.0, 0.121], c.lining if upper else c.body, c.body, c.pin, flip=True)
    p.tube(face[:, -1] - [0.0, 0.0, 0.103], 0.059, c.pin, n=7)
    p.tube(face[-1] - [0.0, 0.0, 0.018], 0.037, "jade" if not upper else c.lamp, n=7)
    k0 = len(u[0]) // 2
    p.tube(face[:, k0], 0.034, c.pin, n=7)
    end = face[-1, k0]
    p.tube(
        path(end + [0.0, 0.0, -0.078], end + [0.0, 0.0, -0.204], end + [0.0, 0.0, -0.383]), 0.027, c.pin, n=6
    )
    bead(p, end + [0.0, 0.0, -0.323], 0.151, 0.169, c.lamp, n=10)


def crown(p, g, c):
    y = g.levels[-1]
    p = p.place((-0.226, 0.226, y))
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.121, 1.736),
            (0.238, 1.978),
            (0.276, 1.813),
            (0.48, 0.761),
            (0.923, 0.408),
            (1.087, 0.379),
            (1.276, 0.284),
            (1.417, 0.16),
            (1.656, 0.209),
            (g.height - y, 0.052),
        ],
        [c.body, c.pin, c.lining, c.shoe, c.pin, c.shoe, c.pin, c.lamp, c.pin],
        16 if p.collision else 30,
    )
    for j, (r, h) in enumerate(((2.673, 0.992), (1.651, 1.316))):
        for k in range(12):
            petal(p, c, k, 12, r, h, upper=bool(j))
    if not p.collision:
        hoop(p, (0.0, 0.0, 1.463), 0.171, 0.171, 0.031, "jade")
        hoop(p, (0.0, 0.0, 0.236), 1.971, 1.971, 0.061, c.pin)


def lantern(p, c, height, z=0.0, *, silk=False):
    """Skinned paper on bamboo ribs. Position at the bottom of the lamp."""
    q = p.place((0.0, 0.0, z))
    if not p.collision:
        rib = height * np.array(
            [[0.076, 0.203], [0.18, 0.316], [0.31, 0.359], [0.624, 0.359], [0.811, 0.326], [0.926, 0.219]]
        )
        q.pot((0.0, 0.0, 0.0), rib, c.lamp if not silk else "jade", n=16)
        for i in range(7):
            t = 2 * pi * i / 7.0
            q.tube(
                point(rib[:, 1] * np.cos(t), rib[:, 1] * np.sin(t), rib[:, 0]), 0.019 * height, c.body, n=6
            )
        for scale in (0.383, 0.554):
            q.disc((0.0, 0.0, height * scale), 0.383 * height, height * 0.043, c.pin, 14, 0.0)
    for v in (0.078, 0.916):
        q.disc((0.0, 0.0, v * height), 0.24 * height, 0.124 * height, c.pin, 12, 0.0)


def tray(p, c):
    """Three leaves wrap the leading edge of the balcony."""
    t = np.linspace(-1.0, 1.0, 15)
    outside = point(t * 0.5, -0.312 - 0.121 * np.cos(pi * t), 0.042 - 0.109 * (1 - t * t))
    face = np.stack([outside, point(t * 0.5, 0.049, 0.167)])
    p.ribbon(face, face - [0.0, 0.0, 0.137], c.lining, c.body, c.pin)
    if not p.collision:
        p.tube(outside, 0.037, c.lamp, n=8)
    for s in (-1.0, 1.0):
        p.brace((s * 0.419, 0.0, -0.361), (s * 0.419, -0.227, 0.091), 0.054, 0.102, c.body, bevel=0.009)


def streets(p, g, c):
    # The narrow beds branch above doors. The party faces remain unbroken.
    for i in range(3):
        h = g.levels[i + 1] - g.levels[i]
        for j, sill, w in bench(p, upper.ring(g, i)):
            if j >= 3:
                continue
            shift = g.levels[i]
            a = sill.place((0.0, 0.0, shift))
            if j == 1:
                b = a.place((0.0, 0.0, h - 0.472), axes=np.diag([w, 1.0, 1.0]))
                tray(b, c)
                if p.collision:
                    continue
                for k, x in enumerate(np.linspace(-w * 0.321, w * 0.32, 3)):
                    q = a.place((x, -0.238, 0.0))
                    z = h - (1.671 if k == 1 else 1.313)
                    q.rod((0.0, 0.0, h - 0.381), (0.0, 0.0, z + 0.271), 0.019, c.pin, n=6)
                    lantern(q, c, 0.53 if k == 1 else 0.384, z, silk=i == k)
                continue
            if (j == 2 and i == 1) or (j == 0 and i == 2):
                # The timber sun-screen has its own profile on each side.
                for index, t in enumerate(np.arange(-0.39, 0.43, 0.142)):
                    q = a.place((w * t, -0.143, 0.0), yaw=19 if j == 2 else -22.0)
                    q.tile(
                        (0.0, 0.0, 0.5 * h),
                        (0.129, 0.517, h - 0.424),
                        c.body,
                        0.047,
                        0.0 if p.collision else 0.017,
                        2,
                    )
                    if not p.collision:
                        q.block(
                            (0.0, -0.251, 0.58 * h),
                            (0.072, 0.048, 0.493 * h),
                            "jade" if index % 3 == 1 else c.pin,
                        )
                continue
            d = 0.493 if i == 0 else 0.398
            t = np.linspace(-1.0, 1.0, 13)
            outside = point((w - 0.123) * t * 0.5, -d + 0.139 * t**4, 0.0)
            face = np.stack([outside, point((w - 0.123) * t * 0.5, 0.081, 0.0)])
            a.ribbon(face, face - [0.0, 0.0, 0.144], c.body, c.lining, c.pin)
            u = outside[1:-1] + [0.0, 0.158, 0.124]
            seed = 321 + i * 17 + j * 4
            espalier.box(a, c, u, seed, radius=0.189)
            for s in (-1.0, 1.0):
                x = (w - 0.634) * s * 0.5
                a.brace((x, 0.049, -0.378), (x, -d + 0.117, 0.0), 0.107, 0.148, c.pin, bevel=0.013)
            if p.collision:
                continue
            a.tube(outside, 0.037, "jade", n=7)
            for k, root in enumerate(u[2::3]):
                espalier.vine(
                    a,
                    root + [0.0, -0.127, 0.116],
                    0.717 + 0.214 * np.sin(i + 2.11 * k + j),
                    seed + 41 + k,
                    width=0.148,
                    berries=bool(i == 0 and k == 1),
                )


def vessel(p, c, r, *, coat):
    """Form, spout and cane handle of a teapot."""
    p.pot(
        (0.0, 0.0, 0.0),
        r
        * np.array(
            [
                (-0.047, 0.571),
                (0.102, 0.682),
                (0.494, 0.969),
                (0.857, 1.0),
                (1.24, 0.783),
                (1.392, 0.457),
                (1.472, 0.543),
                (1.591, 0.34),
            ]
        ),
        [c.pin, coat, coat, coat, coat, c.pin, c.body],
        n=20,
    )
    p.disc((0.0, 0.0, 1.594 * r), 0.173 * r, 0.23 * r, c.pin, 10, 0.0)
    p.tube(
        r * path((0.714, 0.0, 0.713), (1.474, 0.0, 0.634), (1.387, 0.0, 1.432), (1.619, 0.0, 1.592)),
        np.linspace(0.247, 0.145, 9) * r,
        coat,
        n=8,
    )
    p.rod((1.611 * r, 0.0, 1.582 * r), (1.663 * r, 0.0, 1.637 * r), 0.172 * r, c.pin, n=8)
    p.tube(
        r * path((-0.771, 0.0, 0.606), (-1.737, 0.0, 0.63), (-1.51, 0.0, 1.77), (-0.681, 0.0, 1.248)),
        0.104 * r,
        c.pin,
        n=7,
    )


def service(p, c):
    for j, x in enumerate((-0.244, 0.26)):
        q = p.place((x, -0.014, 0.04), yaw=(11 if j else -16))
        q.tile((0.0, 0.0, -0.017), (0.449, 0.414, 0.067), c.pin, 0.127, 0.013)
        q.tile((0.0, 0.0, 0.0), (0.424, 0.391, 0.058), c.shoe, 0.124, 0.013)
        if j:
            vessel(q.place((0.0, 0.0, 0.027)), c, 0.113, coat=c.heat)
        else:
            for i in range(4):
                a = q.place((0.088 * (1 if i % 2 else -1), 0.088 * (1 if i > 1 else -1), 0.026))
                vase(a, 0.079, 0.104, c.lining if i % 2 else c.heat, c.pin, n=12)
                a.disc((0.0, 0.0, 0.073), 0.068, 0.013, c.body, 12, 0.0)


def press(p, g, c):
    q = premises.against_back(p, g).place((-1.312, 0.0, 0.0))
    for x in np.linspace(-1.16, 1.16, 5):
        q.tile((x, -0.072, 1.819), (0.074, 0.294, 2.196), c.body, 0.031, 0.0 if p.collision else 0.011)
    for k, z in enumerate((1.281, 1.81, 2.32, 2.821)):
        if p.collision:
            q.block((0.0, -0.193, z - 0.091), (2.492, 0.411, 0.191), c.shoe)
            continue
        rack(q, 2.482, 0.458, z, c, lamps=(k in (0, 3)))
        if k == 3:
            continue
        for j, x in enumerate(np.linspace(-0.858, 0.857, 4)):
            a = q.place((x, -0.224, z))
            if (k == 2 and j < 3) or (k == 1 and j == 3):
                vessel(a, c, 0.137, coat=c.lining if j % 2 else c.heat)
            else:
                # Condensed leaf tins. Their medallions repeat the leaf on
                # the corner post and double as mechanical seals.
                a.pot(
                    (0.0, 0.0, 0.0),
                    [(-0.009, 0.127), (0.034, 0.179), (0.291, 0.171), (0.329, 0.133), (0.369, 0.147)],
                    [c.pin, c.lining if k == 1 else c.body, c.pin, c.heat],
                    n=12,
                )
                a.disc((0.0, 0.0, 0.393), 0.084, 0.062, c.pin, n=10, b=0.0)
                fit(a, (0.0, -0.161, 0.166), 0.061, c.pin, edge=c.lamp if j % 3 else "jade")
    if p.collision:
        return
    a = premises.against_back(p, g).place((1.426, 0.0, 1.931))
    for k in range(7):
        x = (k - 3) * 0.228
        h = 0.723 - 0.467 * (x / 0.741) ** 2
        b = a.place((x, -0.031, 0.0), pitch=13.0)
        b.front().tile((0.0, 0.0, 0.0), (0.119, h * 2, 0.163), c.body, 0.053, 0.017)
        b.block((0.0, -0.076, 0.0), (0.067, 0.069, h * 2 - 0.171), c.lamp if k % 3 else "jade")
    hoop(a.place((0.0, -0.106, 0.0), roll=90.0), (0.0, 0.0, 0.0), 0.738, 0.761, 0.062, c.pin)
    a = premises.against_side(p, g).place((-0.893, 0.0, 1.286))
    rack(a, 2.491, 0.449, 0.0, c)
    rack(a, 2.491, 0.397, 1.281, c)
    for x in np.linspace(-1.153, 1.153, 7):
        q = a.place((x, -0.147, 0.0))
        q.rod((0.0, 0.0, -0.023), (0.0, 0.0, 1.283), 0.026, c.pin, 7)
        q.rod((0.0, 0.0, 0.132), (0.0, 0.0, 1.102), 0.078, c.body, 12)
        q.disc((0.0, 0.0, 0.097), 0.122, 0.207, c.lining, 14, 0.016)
        q.disc((0.0, 0.0, 1.126), 0.122, 0.168, c.lining, 14, 0.017)
        for i in range(5):
            q.disc((0.0, 0.0, 0.291 + 0.136 * i), 0.091, 0.064, c.pin if i < 4 else "jade", n=12, b=0.011)
    for k in range(3):
        lantern(a.place((0.773 * (k - 1), -0.3, 0.0)), c, 0.539, 1.267, silk=k == 0)


def arbor(p, g, c):
    q = p.place((1.793, -1.793, 0.0), yaw=215.0)
    espalier.topiary(q, c, 0.037, 817, r=0.377, stem=1.091, width=0.622)
    if p.collision:
        return
    for k in range(5):
        b = q.place(yaw=72 * k)
        b.brace((0.0, -0.274, 0.041), (0.0, -0.399, 0.486), 0.079, 0.063, c.pin, bevel=0.006)
    hoop(q, (0.0, 0.0, 0.454), 0.387, 0.387, 0.031, "jade")
    sign = premises.sign(p, g)
    t = np.linspace(-1.0, 1.0, 23)
    # Bent conduit forms an asymmetrical tea shoot and a pair of leaves.
    sign.tube(point(0.091 * np.sin(t * pi), t * 0.757, 0.033), 0.027, c.pin, n=9)
    theta = np.arange(22) * (2 * pi / 22.0)
    for j, z in enumerate((-0.413, -0.063, 0.214)):
        a = sign.place((0.091 * np.sin(z * pi / 0.757), z, 0.041), yaw=-21.0 if j != 1 else 32.0)
        a.tube(
            point(0.087 * np.sin(theta), 0.181 * (1.0 - np.cos(theta)), 0.0), 0.021, "jade", n=7, loop=True
        )
        a.rod((0.0, 0.0, 0.0), (0.0, 0.331, 0.0), 0.013, c.lamp, n=7)
    a = p.place((-1.318, 1.19, g.landing - 0.513))
    # Hand-wound basket pendant over the ends of the bench, outside all
    # three task lights. The attachment extends into the ceiling slab.
    for i, (x, y) in enumerate(((0.014, 0.94), (-0.637, 1.041), (0.464, 0.913))):
        b = a.place((x, y, 0.0))
        z = -0.797 - 0.416 * np.sin(i * 2.41) ** 2
        b.rod((0.0, 0.0, 0.062), (0.0, 0.0, z + 0.243), 0.018, c.pin, 8)
        lantern(b, c, 0.481, z, silk=i == 1)


def build(p, g, c, work, back):
    crown(p, g, c)
    streets(p, g, c)
    press(p, g, c)
    arbor(p, g, c)
    if p.collision:
        return
    service(work, c)
    for i, x in enumerate(np.linspace(-1.076, 1.124, 6)):
        q = back.place((x, -0.026, 0.0))
        if i == 2:
            vessel(q, c, 0.117, coat=c.heat)
        else:
            vase(
                q,
                0.115 + 0.027 * np.cos(i),
                0.213 + 0.094 * np.sin(i),
                c.lining if i % 2 else c.heat,
                c.pin,
                form=int(i % 2),
                n=13,
            )
