"""Spectacle maker, optometer, adjustable paired lenses and a folded collector."""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_beacons.atelier import bench, hoop, ringwall
from ..meridian_frontage.joinery import fit
from . import premises, upper


def ocular(p, r, c, *, crown=False):
    """Spiral iris vanes around a nested, convex lens in the local XY plane."""
    n = 40 if crown else 18
    if p.collision:
        p.disc((0.0, 0.0, 0.097 * r), r, 0.437 * r, c.body, 12, 0.0)
        return
    profile = [
        (-0.216, 0.833),
        (-0.168, 0.984),
        (-0.031, 1.0),
        (0.056, 0.914),
        (0.095, 0.916),
        (0.118, 0.967),
        (0.192, 0.967),
        (0.27, 0.821),
        (0.27, 0.742),
        (0.133, 0.671),
    ]
    p.pot(
        (0.0, 0.0, 0.0),
        np.array(profile) * r,
        [c.shoe, c.body, c.pin, c.shoe, "rose", c.pin, c.body, c.shoe, c.pin],
        n,
    )
    p.pot(
        (0.0, 0.0, 0.0),
        np.array(
            [
                (0.117, 0.651),
                (0.19, 0.597),
                (0.227, 0.437),
                (0.302, 0.303),
                (0.327, 0.233),
                (0.342, 0.201),
                (0.347, 0.134),
            ]
        )
        * r,
        [c.lining, c.pin, c.lining, c.heat, c.lamp, c.shoe],
        n,
    )
    if not crown:
        return
    for k in range(12):
        a = p.place(yaw=30 * k)
        a.polygon(
            np.array([(0.403, 0.198), (0.586, -0.273), (0.661, -0.121), (0.552, 0.236)]) * r,
            0.161 * r,
            0.223 * r,
            c.pin if k % 4 == 3 else c.shoe,
        )
        a.tile(
            (0.787 * r, 0.0, 0.267 * r),
            (0.112 * r, 0.064 * r, 0.056 * r),
            c.lamp if k % 3 == 1 else c.body,
            radius=0.024 * r,
            bevel=0.011 * r,
            n=1,
        )
        for t in (-1.0, 1.0):
            a.disc((0.879 * r, 0.091 * t * r, 0.218 * r), 0.024 * r, 0.063 * r, c.shoe, n=6, b=0.0)
    hoop(p, (0.0, 0.0, 0.291 * r), 0.327 * r, 0.327 * r, 0.019 * r, "rose", n=32)


def way(p, g, c):
    q = premises.sign(p, g)
    ocular(q, 0.266, c)
    for side in (-1.0, 1.0):
        for k in range(3):
            t = np.linspace(-1.0, 1.0, 13)
            r = 0.331 - 0.055 * k
            line = point(t * r, side * (0.236 + 0.091 * k + 0.183 * (1.0 - t * t)), 0.035)
            q.tube(line, 0.027, c.pin if k == 1 else "rose", 7)
        q.disc((0.0, 0.699 * side, 0.024), 0.037, 0.078, c.pin, n=8, b=0.0)
    q.rod((0.0, 0.65, 0.025), (0.0, 0.882, 0.025), 0.019, c.lamp, 7)
    q.rod((0.0, -0.65, 0.025), (0.0, -0.882, 0.025), 0.019, c.lamp, 7)


def collector(p, g, c):
    """Two tilted annuli on a gimbal. A tripod and lead hold the secondary."""
    z = g.levels[-1]
    a = p.place((-0.323, 0.297, z), yaw=33.0)
    a.pot(
        (0.0, 0.0, 0.0),
        [(-0.117, 1.474), (0.133, 1.448), (0.274, 1.12), (0.418, 0.708), (0.712, 0.537)],
        [c.body, c.pin, c.shoe, c.heat],
        n=16 if p.collision else 40,
    )
    q = a.place((0.0, 0.0, 0.739), roll=27.0)
    if p.collision:
        q.pot((0.0, 0.0, 0.0), [(-0.153, 0.819), (0.232, 1.862), (0.413, 1.917)], c.body, 16)
    else:
        ringwall(
            q,
            (0.0, 0.0, 0.0),
            [
                (0.382, -0.163),
                (0.872, -0.133),
                (1.373, 0.023),
                (1.997, 0.277),
                (1.983, 0.419),
                (1.258, 0.142),
                (0.666, 0.034),
                (0.336, 0.024),
            ],
            [c.shoe, c.lining, c.body, c.pin, c.heat, c.body, c.lining, c.pin],
            n=48,
        )
        q.disc((0.0, 0.0, 0.007), 0.549, 0.284, c.lining, 28, 0.041)
        hoop(q, (0.0, 0.0, 0.366), 1.98, 1.98, 0.041, "rose", n=52)
        hoop(q, (0.0, 0.0, 0.173), 1.31, 1.31, 0.027, c.pin, n=36)
        q.pot(
            (0.0, 0.0, 1.014),
            [(-0.114, 0.219), (-0.046, 0.361), (0.057, 0.388), (0.12, 0.261), (0.158, 0.231)],
            [c.shoe, c.body, c.pin, c.lamp],
            24,
        )
        for k in range(15):
            b = q.place(yaw=24 * k)
            b.tube(np.array([[0.491, 0.0, 0.033], [1.28, 0.0, 0.147], [1.941, 0.0, 0.411]]), 0.033, c.pin, 7)
            if k % 5 == 0:
                b.brace((1.81, 0.0, 0.358), (0.254, 0.0, 1.042), 0.101, 0.078, c.shoe, bevel=0.012)
                b.tube(
                    path((1.792, 0.0, 0.31), (1.107, 0.0, 1.02), (0.6, 0.0, 0.816), (0.264, 0.0, 0.942)),
                    0.025,
                    c.lamp,
                    7,
                )
            b.tile((1.971, 0.0, 0.344), (0.142, 0.113, 0.194), c.shoe, 0.044, 0.017)
    # Power taps run down the exposed service edge of the upper storey.
    h = g.height - z
    for i, x in enumerate((-2.337, -1.526)):
        a = p.place((x, 2.194, z))
        top = h - 0.531 * i
        a.tile((0.0, 0.0, 0.162), (0.767, 0.821, 0.449), c.shoe, 0.151, 0.0 if p.collision else 0.039, 1)
        a.pot(
            (0.0, 0.0, 0.0),
            [(0.372, 0.31), (top - 0.631, 0.283), (top - 0.533, 0.137), (top - 0.221, 0.081), (top, 0.079)],
            [c.body, c.pin, c.shoe, c.lamp],
            n=8 if p.collision else 14,
        )
        if p.collision:
            continue
        for j in range(5):
            a.disc((0.0, 0.0, 0.539 + 0.091 * j), 0.337, 0.062, c.pin if j == 0 else c.heat, n=16, b=0.009)
        a.disc((0.0, 0.0, top - 0.208), 0.152, 0.074, "rose", n=16, b=0.014)
    if not p.collision:
        p.tube(
            path(
                (-2.307, 2.081, z + 0.99),
                (-2.397, 1.256, z + 1.383),
                (-1.554, 0.331, z + 0.751),
                (-0.429, 0.362, z + 0.598),
            ),
            0.038,
            c.shoe,
            n=7,
        )


def street(p, g, c):
    q = next(a for j, a, _ in bench(p, upper.ring(g, 0)) if j == 1).place((0.0, -0.247, 5.244), roll=90.0)
    if p.collision:
        q.disc((0.0, 0.0, -0.195), 0.695, 0.289, c.body, 12, 0.0)
    ocular(q, 0.939, c, crown=True)
    if p.collision:
        return
    way(p, g, c)
    for i, level in enumerate((0, 1)):
        # Different service risers shelter the two ends of the glass run.
        for j, pane, w in bench(p, upper.ring(g, level)):
            if j not in (0, 2):
                continue
            x = (-1 if j == 0 else 1) * (0.5 * w - 0.32)
            h = g.levels[level + 1] - g.levels[level]
            a = pane.place((x, -0.16, g.levels[level]))
            a.tile((0.0, 0.0, 0.5 * h), (0.528, 0.343, h - 0.312), c.shoe, 0.146, 0.033)
            colour = c.lamp if j == 2 else "rose"
            a.block((0.0, -0.158, 0.43 * h), (0.363, 0.084, 0.673 * h), c.heat)
            for s in (-1.0, 1.0):
                a.rod((0.204 * s, -0.136, 0.229), (0.204 * s, -0.136, h - 0.33), 0.056, c.pin, 10)
                a.rod((0.119 * s, -0.207, 0.177 * h), (0.119 * s, -0.207, 0.636 * h), 0.031, colour, 9)
            a.tile((0.0, -0.167, h - 0.589), (0.479, 0.157, 0.584), c.body, 0.068, 0.027)
            for dz in np.linspace(0.0, 0.31, 5):
                a.block(
                    (0.0, -0.244, h - 0.786 + dz), (0.293, 0.039, 0.041), colour if dz == 0.0 else c.shoe
                )
            if i:
                # Each pane has a continuous rain visor with a curved end.
                t = np.linspace(-0.487, 0.487, 16)
                outer = -0.452 - 0.145 * np.cos(2 * pi * t)
                edge = point(w * t, outer, -0.082 + 0.108 * np.cos(2 * pi * t))
                top = np.stack([edge, point(t * w, 0.06, 0.176)], axis=0)
                q = pane.place((0.0, 0.0, g.levels[level + 1] - 0.48))
                q.ribbon(top, top - [0.0, 0.0, 0.083], c.heat, c.shoe, c.pin)
                q.tube(edge, 0.037, colour, 7)


def frames(p, colour, lenses, w=0.172):
    """The bridge and both temples touch the same compound frame."""
    for s in (-1.0, 1.0):
        a = p.place((s * 0.229 * w, 0.0, 0.0), mirror=s < 0)
        a.pot(
            (0.0, 0.0, 0.0),
            np.array([(-0.047, 0.194, 0.158), (0.039, 0.185, 0.147), (0.059, 0.115, 0.091)]) * w,
            [colour, lenses],
            n=12,
        )
        a.rod((0.167 * w, 0.031 * w, 0.0), (0.271 * w, 0.066 * w, 0.0), 0.035 * w, colour, 6)
        a.rod((0.262 * w, 0.066 * w, 0.0), (0.177 * w, 0.0, -0.519 * w), 0.031 * w, colour, 6)
    p.tube(
        path((-0.113 * w, 0.0, 0.0), (0.0, 0.117 * w, 0.0), (0.113 * w, 0.0, 0.0), n=6),
        0.036 * w,
        colour,
        n=6,
    )


def selection(p, g, c):
    """A curved rack of goggles opposite a wall-mounted optometer."""
    a = premises.against_back(p, g).place((-1.371, -0.021, 1.153))
    a.front().tile(
        (0.0, 0.676, 0.033), (2.443, 1.881, 0.127), c.shoe, 0.184, 0.0 if p.collision else 0.033, 2
    )
    if p.collision:
        a.block((0.0, -0.159, 0.616), (2.367, 0.352, 1.593), c.body)
    else:
        for k in range(4):
            z = 0.418 * k
            t = np.linspace(-1.0, 1.0, 23)
            line = point(1.116 * t, -0.172 + 0.112 * t * t, z)
            a.tube(line, 0.052, c.heat, n=8)
            a.tube(line + [0.0, -0.026, 0.04], 0.023, c.pin if k else c.lamp, n=7)
            for i, x in enumerate(np.linspace(-0.977, 0.977, 7)):
                if (i + 8 * k) % 9 == 4:
                    continue
                q = a.place((x, -0.171 + 0.112 * (x / 1.116) ** 2, z), yaw=10.0 * x)
                q.tile((0.0, -0.046, 0.0), (0.166, 0.277, 0.081), c.pin, 0.032, 0.016, 1)
                tint = (c.body, c.heat, "bronze", "hull", "brass")[(k * 2 + i) % 5]
                shade = (c.lining, c.shoe, "blue")[k % 3]
                frames(q.place((0.0, -0.189, 0.031), roll=76.0), tint, shade, w=0.187 + 0.021 * k)
        for i in (-1.0, 1.0):
            a.rod(
                (1.121 * i, -0.071, -0.154), (1.121 * i, -0.071, 1.391), 0.043, "rose" if i > 0 else c.lamp
            )
        a.tile((0.0, -0.134, 1.527), (2.359, 0.358, 0.128), c.body, 0.091, 0.026)
        a.tile((0.0, -0.248, 1.476), (2.062, 0.124, 0.054), c.lamp2, 0.041, 0.013)
        for step, x in enumerate(np.linspace(0.576, 2.131, 4)):
            r = premises.against_back(p, g).place(
                (x, -0.024, 2.031 + 0.128 * np.sin(2.39 * step)), roll=90.0
            )
            ocular(r, 0.174, c)
            hoop(r, (0.0, 0.0, -0.011), 0.236, 0.236, 0.026, c.lamp if step % 2 else c.pin, n=24, lathe=6)
    a = premises.against_side(p, g).place((-1.028, -0.21, 1.623), roll=90.0)
    a.disc((0.0, 0.0, -0.107), 0.984, 0.284, c.shoe, n=12 if p.collision else 32, b=0.0)
    if p.collision:
        a.disc((0.0, 0.0, 0.081), 1.115, 0.214, c.body, 16, 0.0)
        return
    for k in range(12):
        b = a.place(yaw=30 * k)
        b.brace((0.131, 0.0, 0.056), (1.114, 0.0, 0.064), 0.077, 0.107, c.pin, bevel=0.007)
        b.disc((1.123, 0.0, 0.064), 0.096, 0.097, c.body, 10, 0.012)
        b.disc((1.123, 0.0, 0.117), 0.061, 0.053, "rose" if k % 2 else c.lamp, 10, 0.006)
        ocular(b.place((0.812, 0.0, 0.121)), 0.159, c)
    hoop(a, (0.0, 0.0, 0.058), 1.151, 1.151, 0.036, c.pin, 44)
    hoop(a, (0.0, 0.0, 0.072), 0.991, 0.991, 0.019, c.lamp, 48)
    ocular(a.place((0.0, 0.0, 0.132)), 0.549, c, crown=True)


def table(p, c):
    q = p.place((-0.233, 0.032, 0.0), yaw=-12.0)
    q.tile((0.0, 0.0, 0.048), (0.419, 0.478, 0.132), c.shoe, 0.064, 0.021)
    q.tile((0.0, 0.0, 0.101), (0.409, 0.462, 0.054), c.pin, 0.041, 0.011)
    a = q.place((0.0, 0.142, 0.0))
    a.disc((0.0, 0.0, 0.241), 0.064, 0.371, c.body, 14, 0.0)
    a.disc((0.0, 0.0, 0.397), 0.088, 0.083, c.pin, 16, 0.009)
    a.rod((0.0, 0.0, 0.401), (0.0, -0.218, 0.449), 0.037, c.body, n=8)
    a.rod((-0.121, -0.21, 0.431), (0.12, -0.21, 0.431), 0.031, c.body, 8)
    for s in (-1.0, 1.0):
        ocular(a.place((0.1 * s, -0.2, 0.412), roll=83.0), 0.088, c)
        a.pot(
            (0.073 * s, -0.21, 0.109),
            [(0.0, 0.063), (0.034, 0.056), (0.063, 0.044), (0.117, 0.041)],
            [c.pin, c.lining, c.lamp],
            n=12,
        )
    for i in range(6):
        q.disc((0.151, -0.14 + 0.053 * i, 0.14), 0.019, 0.039, c.heat if i < 4 else c.lamp, n=8, b=0.0)
    b = p.place((0.208, -0.043, 0.0), yaw=17.0)
    b.tile((0.0, 0.0, 0.021), (0.293, 0.418, 0.054), c.lining, 0.062, 0.009)
    for i in (-1.0, 1.0):
        frames(b.place((0.0, 0.077 * i, 0.061), roll=7.0 if i > 0 else 24.0), c.pin, c.shoe)
    b.tile((0.0, 0.147, 0.108), (0.257, 0.126, 0.154), c.heat, 0.053, 0.019)
    b.tile((0.0, 0.149, 0.178), (0.241, 0.117, 0.046), c.lamp2, 0.047, 0.011)


def lathe(p, g, c):
    """Cylindrical strongbox under a pair of adjustable cutting wheels."""
    a = p.place((1.821, -1.821, 0.0), yaw=219.0)
    if p.collision:
        a.disc((0.0, 0.0, 0.804), 0.426, 1.581, c.shoe, 10, 0.0)
        return
    a.pot(
        (0.0, 0.0, 0.0),
        [
            (0.023, 0.331),
            (0.116, 0.434),
            (0.19, 0.402),
            (0.237, 0.298),
            (0.69, 0.296),
            (0.813, 0.416),
            (0.918, 0.41),
            (0.989, 0.352),
        ],
        [c.body, c.pin, c.shoe, c.body, c.shoe, c.pin, c.heat],
        n=24,
    )
    hoop(a, (0.0, 0.0, 0.227), 0.342, 0.342, 0.027, "rose", n=24)
    for i in range(9):
        q = a.place(yaw=40.0 * i)
        q.tile((0.0, -0.286, 0.491), (0.094, 0.109, 0.397), c.lining, 0.026, 0.01)
        q.block((0.0, -0.341, 0.586), (0.031, 0.026, 0.114), c.lamp)
    for side in (-1.0, 1.0):
        q = a.place((0.17 * side, 0.166, 0.961), pitch=-13.0 * side)
        q.pot(
            (0.0, 0.0, 0.0),
            [(-0.064, 0.091), (0.274, 0.073), (0.491, 0.099), (0.516, 0.071)],
            [c.heat, c.pin, c.lining],
            16,
        )
        ocular(q.place((0.0, -0.091, 0.437), roll=75.0), 0.152, c)
        q.tube(
            path((0.0, 0.0, 0.419), (0.0, -0.239, 0.648), (0.0, -0.304, 0.254), (0.0, -0.33, 0.032)),
            0.023,
            c.shoe,
            n=8,
        )
    ocular(a.place((0.0, -0.166, 0.983)), 0.128, c)


def build(p, g, c, work, back):
    street(p, g, c)
    collector(p, g, c)
    selection(p, g, c)
    lathe(p, g, c)
    if p.collision:
        return
    table(work, c)
    for k, x in enumerate((-0.811, -0.423, 0.0, 0.871)):
        q = back.place((x, -0.026, 0.0), yaw=15.0 * np.sin(1.73 * k))
        q.tile((0.0, 0.0, 0.083), (0.316, 0.238, 0.181), c.body, 0.052, 0.021)
        q.tile((0.0, 0.0, 0.191), (0.323, 0.244, 0.046), c.pin if k == 1 else c.heat, 0.054, 0.013)
        fit(q, (0.0, -0.119, 0.091), 0.047, c.lining, edge=c.lamp)
