"""Aquatic plant nursery with an exterior carousel.

A solar calyx over the lab feeds four rotating trays around a hollow
irrigation riser. On the walk, the first clump can be inspected at eye
height. The serving counter offers young plants on removable grow discs.
"""

from __future__ import annotations

from math import pi
from random import Random

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_beacons.atelier import hoop
from ..meridian_beacons.graft import Graft
from ..meridian_conservatory.nursery import heading
from .benches import counter, rack
from .espalier import box, topiary, tray, vine
from .joinery import METALS, bead, casing, fit, vane
from .lofts import room, shoulders


def pod(p, c, r, seed, *, plants=9):
    """One spreading tier. Nominal Z is the horizontal growing surface."""
    a = p.place(axes=np.eye(3) * r)
    a.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.496, 0.271),
            (-0.416, 0.382),
            (-0.287, 0.841),
            (-0.181, 0.964),
            (-0.113, 0.929),
            (-0.052, 1.0),
            (0.038, 0.996),
            (0.042, 0.84),
            (-0.047, 0.805),
        ],
        c.shoe if p.collision else [c.shoe, c.body, c.pin, c.lamp2, c.shoe, c.body, c.accent, c.shoe],
        n=12 if p.collision else 20,
    )
    if p.collision:
        return
    a.disc((0.0, 0.0, -0.041), 0.864, 0.091, "shadow", n=18, b=0.011)
    hoop(a, (0.0, 0.0, 0.036), 0.959, 0.959, 0.03, c.pin, 24, 6)
    for j in range(6):
        q = a.place(yaw=j * 60.0)
        q.brace((0.265, 0.0, -0.427), (0.911, 0.0, -0.241), 0.089, 0.079, c.shoe, bevel=0.0)
        fit(q, (0.943, 0.0, -0.166), 0.069, c.pin, edge=c.accent, side=(1.0, 0.0, 0.0))
    group = Graft(a, seed, close=r < 0.7)
    rng = Random(seed + 71)
    for j in range(plants):
        f = (j + 0.13) * (2 * pi / plants)
        q = a.place(yaw=f * 180 / pi)
        x = 0.618 + rng.uniform(-0.034, 0.091)
        at = x * heading(f)
        q.pot(
            (x, 0.0, 0.0),
            [(-0.047, 0.11), (0.024, 0.158), (0.117, 0.126), (0.139, 0.144)],
            [c.pin, c.body, c.shoe],
            n=9,
        )
        group.rosette(at + [0.0, 0.0, 0.092], rng.random() + f, 0.22 + 0.211 * rng.random(), 9)
        if j % 3 == 0:
            rise = rng.uniform(0.466, 0.739)
            tip = (x - 0.088, 0.064, rise)
            q.tube(path((x, 0.0, 0.092), (x - 0.15, 0.0, 0.437), tip, n=7), 0.023, "stem", 6)
            group.cluster(
                at + heading(f) * (-0.088) + heading(f + pi * 0.5) * 0.064 + [0.0, 0.0, rise],
                f + 0.267,
                0.293,
                7,
            )
            bead(q, tip, 0.103, 0.146, c.heat, n=9)
    group.finish()


def collector(p, c, h):
    """The double-curved underside sheds rain to the ventilated hub."""
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.089, 0.456),
            (0.154, 0.493),
            (0.37, 0.384),
            (0.778, 0.224),
            (h - 0.418, 0.168),
            (h - 0.267, 0.294),
            (h - 0.127, 0.214),
            (h, 0.091),
        ],
        c.pin if p.collision else [c.shoe, c.pin, c.body, c.accent, c.shoe, c.lamp, c.body],
        n=16,
    )
    for j in range(8):
        a = p.place(yaw=45.0 * j + 18.0)
        rise = 0.928 + 0.393 * np.cos(1.698 * j)
        scale = 1.343 + 0.066 * np.sin(1.314 * j)

        def section(t, v, rise=rise, scale=scale):
            width = 0.043 + 0.297 * np.sin(pi * t) ** 0.79
            x = 0.21 + t * (scale - 0.21)
            z = 0.114 + rise * t**1.881 + 0.176 * (1.0 - v * v) * np.sin(pi * t)
            y = width * v + 0.062 * np.sin(2 * pi * t)
            return point(x, y, z)

        t = np.linspace(0.0, 1.0, 8 if p.collision else 17)
        grid = section(t, np.linspace(-1.0, 1.0, 3 if p.collision else 7)[:, None])
        a.ribbon(grid, grid - [0.0, 0.0, 0.103], c.shoe, c.body, c.pin)
        if p.collision:
            continue
        # A secondary curved outer rib carries the fragile face laminates.
        for s in (-1.0, 1.0):
            a.tube(section(t, s) - [0.0, 0.0, 0.021], 0.039, c.pin if j % 2 else c.accent, n=7)
        a.tube(section(t, 0.0) - [0.0, 0.0, 0.087], 0.047, c.shoe, n=7)
        face = section(
            np.linspace(0.197, 0.879, 11), np.array([[-0.871], [-0.419], [0.0], [0.419], [0.871]])
        )
        a.ribbon(face + [0.0, 0.0, 0.029], face - [0.0, 0.0, 0.037], "cell", c.shoe, c.pin)
        for f in (0.297, 0.514, 0.751):
            a.tube(section(f, np.linspace(-0.871, 0.871, 7)) + [0.0, 0.0, 0.029], 0.017, c.pin, n=6)
        a.rod((0.318, 0.0, 0.141), grid[3, -1] - [0.0, 0.0, 0.067], 0.038, c.body, n=6)
        bead(a, grid[3, -1], 0.123, 0.146, c.lamp if j % 2 else c.accent, n=10)


def carousel(p, c, g):
    """A planted column supported independently of the glazed rooms."""
    z = g.landing
    top = g.height - 0.721
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (z - 0.073, 0.619),
            (z + 0.153, 0.699),
            (z + 0.487, 0.493),
            (z + 0.651, 0.327),
            (top - 0.67, 0.209),
            (top - 0.214, 0.28),
            (top - 0.069, 0.196),
            (top, 0.077),
        ],
        c.pin if p.collision else [c.shoe, c.body, c.pin, c.shoe, c.pin, c.lamp2, c.body],
        n=14,
    )
    for i in range(4):
        h = z + 0.583 + 1.396 * i
        a = p.place((0.0, 0.0, h), yaw=27.16 * i)
        pod(a, c, 1.079 - 0.061 * i, 1687 + i * 211)
    # Three tall rails wind round the trays and turn into a rain cap.
    n = 14 if p.collision else 37
    t = np.linspace(0.0, 1.0, n)
    r = 0.352 + 0.883 * np.sin(pi * (0.046 + 0.934 * t)) ** 0.582 + 0.062 * (1.0 - t)
    for j in range(3):
        a = p.place(yaw=120 * j + 31.0)

        def at(u):
            angle = 0.733 * pi * t + u
            return point(r * np.cos(angle), r * np.sin(angle), z - 0.026 + (top - z - 0.222) * t)

        a.tube(at(0.0), 0.089, c.body, n=7 if p.collision else 10)
        if p.collision:
            continue
        a.tube(at(0.067), 0.041, c.shoe, n=7)
        for i in range(4, len(t) - 2, 6):
            v = at(0.0)[i]
            a.disc(v, 0.127, 0.124, c.pin, n=9, b=0.014)
        q = a.place((0.0, 0.0, top - 0.349))
        q.rod((0.0, 0.0, 0.0), at(0.0)[-1] - [0.0, 0.0, top - 0.349], 0.051, c.pin, 8)
    p.disc((0.0, 0.0, top - 0.278), 0.692, 0.129, c.body, 18, 0.0 if p.collision else 0.033)
    if not p.collision:
        hoop(p, (0.0, 0.0, top - 0.332), 0.543, 0.543, 0.047, c.lamp2, 24, 7)
        p.disc((0.0, 0.0, top - 0.212), 0.481, 0.077, c.pin, 18, 0.017)


def roof(p, g, c):
    a, b, h = g.levels
    low = p.place((-0.867, 0.0, 0.0), yaw=-2.878)
    room(low, g, shoulders(3.988, 2.127, (0.548, 0.713)), a, b, visor=True)
    upper = p.place((-1.291, -0.018, 0.0), yaw=4.792)
    room(upper, g, shoulders(3.517, 1.891, (0.751, 0.439)), b, h, 1, visor=True)
    q = upper.place((0.0, 0.0, h))
    collector(q, c, g.height - h)
    carousel(p.place((2.411, 0.0, 0.0)), c, g)
    # Two short hoses return from the central riser. The connection
    # always lands on the flange and leaves the room charts untouched.
    for s in (-1.0, 1.0):
        q = p.place(yaw=0.0 if s < 0 else 180.0, mirror=s > 0)
        line = path(
            (-0.884, -0.112, h + 0.218),
            (0.037, -0.317, h + 0.143),
            (1.611, -0.441, h + 0.634),
            (2.414, -0.246, h + 0.421),
            n=10 if p.collision else 21,
        )
        q.tube(line, 0.127, c.shoe, n=7)
        bracket = path(
            (-3.527, -0.693, a - 0.063),
            (-3.821, -1.107, a + 2.211),
            (-3.793, -0.927, b + 0.617),
            (-3.335, -0.798, h + 0.319),
            (-1.316, -0.168, h + 0.244),
            n=12 if p.collision else 22,
        )
        casing(q, bracket, 0.219, 0.173, c.shoe, cut=0.029, smooth=True)
        if p.collision:
            continue
        q.tube(line - [0.0, 0.091, 0.0], 0.047, c.lamp2, n=7)
        q.tube(bracket - [0.0, 0.076, 0.0], 0.049, c.pin, n=7)
        for i in (3, 8, 13, 16, 19):
            v = bracket[i]
            fit(q, v - [0.0, 0.076, 0.0], 0.087, c.accent, edge=c.pin)
        for v, anchor in (
            (bracket[2], (-2.624, -0.353, a + 0.122)),
            (bracket[9], (-2.667, -0.293, b + 0.078)),
            (bracket[15], (-2.791, -0.314, h - 0.212)),
        ):
            q.brace(v, anchor, 0.147, 0.131, c.shoe, bevel=0.0)
    # Plant shelf with through fasteners above a framed winter trellis.
    line = point(np.linspace(-2.181, 0.692, 9), -1.135, b - 0.026)
    box(p, c, line, 1751, radius=0.148)
    for u, i in ((0.0, 2), (0.1, 6)):
        vine(p, line[i] + [0.0, -0.099, 0.0], 1.641 + u, 138 + i, width=0.123)
    topiary(p.place((-3.292, 0.0, 0.0)), c, a, 1246, r=0.369, stem=1.791, width=0.521)


def tray_seed(a, c, r, plant, seed):
    """Single squat propagation cassette supporting a rooted plant."""
    a.pot(
        (0.0, 0.0, 0.0),
        [(-0.007, 0.74 * r), (0.047, r), (0.141, 0.84 * r), (0.175, r), (0.208, 0.94 * r)],
        [c.shoe, c.body, c.pin, c.shoe],
        n=12,
    )
    a.disc((0.0, 0.0, 0.214), r * 0.786, 0.032, "shadow", 12, 0.006)
    q = Graft(a, seed, close=plant)
    q.rosette((0.0, 0.0, 0.211), 0.036 * seed, r * 1.209, 9)
    if plant:
        lead = path((0.0, 0.0, 0.157), (0.094, 0.059, 0.411), (-0.103, -0.096, 0.46), (0.0, 0.0, 0.634), n=7)
        a.tube(lead, 0.013, "stem", n=6)
        q.cluster(lead[-1], 1.327, r * 1.377, 7)
        bead(a, lead[-1], 0.074, 0.124, c.heat, n=10)
    q.finish()


def lobby(p, g, c):
    desk = p.place((2.441, 0.411, 0.0), yaw=-7.431)
    counter(desk, 2.227, 0.932, 0.984, c)
    q = p.place((-2.343, 0.166, 0.0), yaw=6.344)
    q.pot(
        (0.0, 0.0, 0.0),
        [(0.027, 0.573), (0.179, 0.684), (0.266, 0.568), (0.613, 0.377), (0.732, 0.391)],
        c.lining if p.collision else [c.shoe, c.pin, c.body, c.shoe],
        16,
    )
    q.rod((0.0, 0.0, 0.419), (0.0, 0.0, 2.421), 0.113, c.pin, n=9)
    pod(q.place((0.0, 0.0, 0.902)), c, 0.781, 6187, plants=8)
    pod(q.place((0.0, 0.0, 1.654)), c, 0.533, 6256, plants=6)
    arm = path(
        (-0.511, 0.0, 0.141),
        (-1.009, -0.017, 0.696),
        (-0.982, 0.0, 1.882),
        (-0.769, 0.0, 2.671),
        (0.0, 0.0, 2.457),
        n=9 if p.collision else 18,
    )
    casing(q, arm, 0.128, 0.141, c.shoe, cut=0.026, smooth=True)
    q.disc((0.0, 0.0, 2.446), 0.466, 0.12, c.body, 18, 0.0 if p.collision else 0.021)
    if p.collision:
        return
    q.tube(arm - [0.0, 0.077, 0.0], 0.033, c.accent, 7)
    for r in (0.179, 0.391):
        hoop(q, (0.0, 0.0, 2.389), r, r, 0.037, c.lamp, n=18, lathe=7)
    t = tray(desk, (0.0, 0.0, 0.977), 1.918, 0.716, c)
    for j in range(5):
        tray_seed(t.place((0.349 * (j - 2), 0.122 * (-1) ** j, 0.0)), c, 0.149, j in (1, 4), 857 + j)
    a = p.place((0.0, 1.224, 0.0))
    for x in (-3.367, -1.263, 1.263, 3.367):
        a.tile((x, 0.0, 1.078), (0.117, 0.179, 2.153), c.body, 0.041, 0.021, 2)
        a.block((x, -0.082, 1.233), (0.056, 0.049, 1.684), c.lamp2)
    # Trapezoidal growing lights over the central cassettes. Shelves
    # are staggered away from the guest's clear headroom.
    for side in (-1.0, 1.0):
        q = a.place((side * 2.291, 0.0, 0.0))
        for j in range(3):
            z = 0.661 + j * 0.532
            rack(q, 2.026, 0.314, z, c, lamps=True)
            for i in range(5):
                x = 0.362 * (i - 2)
                q0 = q.place((x, -0.119, z))
                q0.pot(
                    (0.0, 0.0, 0.0),
                    [(-0.011, 0.131), (0.051, 0.153), (0.176, 0.124), (0.194, 0.142)],
                    [c.shoe, c.body, c.pin],
                    10,
                )
                tip = Graft(q0, 491 + i + j * 5)
                q0.rod((0.0, 0.0, 0.151), (0.0, 0.0, 0.281), 0.023, "stem", n=6)
                tip.cluster((0.0, 0.0, 0.26), 0.126, 0.177, 7)
                tip.finish()
    # A shallow propagation wall. The silver arcuate drains return
    # to two culture pumps. Keep all shoot tips clear of the aisle.
    for s in (-1.0, 1.0):
        q = a.place((s * 0.998, -0.041, 0.0))
        q.rod((0.0, 0.0, 0.239), (0.0, 0.0, 2.066), 0.043, c.lining, 7)
        q.pot(
            (0.0, 0.0, 1.034),
            [
                (-0.831, 0.111),
                (-0.723, 0.143),
                (-0.497, 0.123),
                (-0.312, 0.083),
                (0.513, 0.084),
                (0.552, 0.124),
                (0.919, 0.083),
            ],
            [c.shoe, c.pin, c.body, c.shoe, c.accent, c.body],
            10,
        )
        q.disc((0.0, 0.0, 1.183), 0.089, 0.571, c.lamp2, n=10)
    x = np.linspace(-1.044, 1.044, 24)
    for i in range(3):
        raise_m = 0.423 + 0.514 * i
        line = point(x, -0.076, raise_m + 0.186 * np.cos(x * 2.341))
        a.tube(line, 0.061, c.shoe, n=7)
        a.tube(line - [0.0, 0.0, 0.051], 0.034, c.pin, n=6)
        for j in range(6 - i):
            x0 = 0.289 * (j - 0.5 * (5 - i))
            y = raise_m + 0.186 * np.cos(x0 * 2.341)
            q = a.place((x0, -0.049, y), roll=4.0)
            q.pot(
                (0.0, 0.0, 0.0),
                [(-0.039, 0.084), (0.007, 0.127), (0.156, 0.089), (0.189, 0.113)],
                [c.shoe, c.body, c.pin],
                n=9,
            )
            q.disc((0.0, 0.0, 0.137), 0.101, 0.027, c.accent if j % 3 else c.lamp, n=9, b=0.0)
            shoots = Graft(q, 476 + i * 17 + j)
            q.rod((0.0, 0.0, 0.14), (0.0, 0.0, 0.221), 0.013, "stem", n=6)
            shoots.rosette((0.0, 0.0, 0.216), 0.517 * j, 0.125, 7)
            shoots.finish()
    # Focussed luminaires aimed at each edge of the growing tray.
    for x in (1.642, 2.128, 2.614, 3.1):
        b = p.place((x, g.frontage, 2.142))
        b.rod((0.0, 0.0, 0.0), (0.0, 0.0, 0.972), 0.032, c.pin, 7)
        b.pot(
            (0.0, 0.0, 0.0),
            [(-0.043, 0.104), (0.011, 0.147), (0.109, 0.109), (0.146, 0.087)],
            [c.lamp, c.body, c.shoe],
            12,
        )


def back(p, g, c):
    """Herringbone rain screens beneath a pair of extractor fans."""
    for x in (-2.849, 2.849):
        q = p.place((x, -0.103, 1.147), roll=90.0)
        vane(q, (0.0, 0.0, 0.0), 0.633, 10, c.shoe, c.pin, c.lining, ellipse=1.051)
        hoop(q, (0.0, 0.0, 0.042), 0.659, 0.694, 0.066, c.body, n=31, lathe=6)
    for sign in (-1.0, 1.0):
        a = p.place(mirror=sign < 0)
        for j in range(7):
            z = 0.496 + 0.186 * j
            line = path((0.0, -0.121, z), (1.579, -0.083, z + 0.019), (2.136, -0.131, z + 0.324), n=12)
            casing(a, line, 0.093, 0.141, c.body if j % 3 else c.shoe, smooth=True)
        a.block((2.069, -0.079, 1.17), (0.104, 0.142, 1.749), c.pin)
    p.tile((0.0, -0.113, 1.169), (0.146, 0.17, 1.842), c.pin, 0.044, 0.016, 1)
    p.block((0.0, -0.183, 1.322), (0.047, 0.057, 1.423), c.lamp)


def build(p, g):
    c = METALS[g.family]
    roof(p, g, c)
    lobby(p, g, c)
