"""Thread drying at the quay.

Two inclined sheaves dewater the line above the steep end of a twisting
drum. A set of small coiling heads, a bath and a rack of finished splices
below use the same sleeve and guide construction.
"""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_beacons.atelier import hoop, ringwall
from .benches import counter, rack
from .joinery import METALS, casing, fit
from .lofts import room, shoulders, vent
from .workshop import bobbin


def winding(p, r, h, d, turns, coat, *, phase=0.0):
    """A single true continuous winding with rounded section."""
    u = np.linspace(0.0, 1.0, 14 * turns + 1)
    k = phase + u * turns * (2 * pi)
    p.tube(point(r * np.cos(k), r * np.sin(k), h * (u - 0.5)), d, coat, n=7)


def drying(p, c):
    """Four small runs are dyed separately on a common vertical mandrel."""
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.081, 0.723),
            (0.166, 0.772),
            (0.28, 0.651),
            (0.496, 0.574),
            (0.606, 0.706),
            (2.279, 0.727),
            (2.396, 0.587),
            (2.722, 0.486),
            (2.854, 0.38),
            (2.925, 0.312),
        ],
        c.shoe if p.collision else [c.shoe, c.body, c.lining, c.pin, c.body, c.pin, c.shoe, c.heat, c.pin],
        n=12 if p.collision else 24,
    )
    if p.collision:
        return
    for k in range(10):
        q = p.place(yaw=36 * k)
        q.brace((0.694, 0.0, 0.047), (0.621, 0.0, 0.547), 0.082, 0.122, c.shoe, bevel=0.012)
        q.brace((0.595, 0.0, 2.237), (0.432, 0.0, 2.789), 0.079, 0.089, c.pin, bevel=0.016)
    for i, col in enumerate((c.shoe, c.accent, c.lining, c.heat)):
        z = 0.846 + 0.413 * i
        a = p.place((0.0, 0.0, z))
        winding(a, 0.719, 0.316, 0.061, 4, col, phase=0.541 * i)
        hoop(a, (0.0, 0.0, -0.199), 0.711, 0.711, 0.04, c.pin, 24, 7)
    hoop(p, (0.0, 0.0, 2.412), 0.595, 0.595, 0.047, c.lamp, 24, 7)
    for j in range(6):
        q = p.place(yaw=60 * j)
        q.tube(
            path((0.584, 0.0, 2.721), (0.612, 0.0, 3.104), (0.136, 0.0, 2.874), (0.019, 0.0, 3.213), n=11),
            0.046,
            c.lining,
            7,
        )
        q.rod((0.58, 0.0, 2.431), (0.58, 0.0, 2.761), 0.074, c.pin, 8)
    p.disc((0.0, 0.0, 3.087), 0.151, 0.424, c.pin, 14, 0.021)


def bearing(q, c, r):
    """Slot for a return cord, visible through eight open webs."""
    ringwall(
        q,
        (0.0, 0.0, 0.0),
        [(r * 0.801, -0.079), (r, -0.079), (r, 0.079), (r * 0.801, 0.079)],
        c.shoe if q.collision else [c.pin, c.body, c.pin, c.shoe],
        n=14 if q.collision else 25,
    )
    if q.collision:
        q.rod((-r, 0.0, 0.0), (r, 0.0, 0.0), 0.083, c.pin, 7)
        return
    q.disc((0.0, 0.0, 0.0), 0.319 * r, 0.243, c.shoe, 14, 0.017)
    q.disc((0.0, 0.0, 0.113), 0.211 * r, 0.081, c.lining, 12, 0.009)
    for j in range(8):
        a = q.place(yaw=j * 45.0)
        a.brace((-0.038, 0.19 * r, 0.0), (0.067, 0.916 * r, 0.0), 0.123 * r, 0.104, c.body, bevel=0.012)
        a.disc((0.0, 0.874 * r, 0.084), 0.039, 0.038, c.shoe, 8, 0.0)


def sheaves(p, g, c):
    high = (-1.863, 0.0, 8.397)
    low = (1.836, 0.0, 7.469)
    left, right = np.array(high), np.array(low)
    l_radius = 0.604
    r_radius = 0.473
    # The same wheels carry a wide roll between their end bearings.
    for pos, r in ((left, l_radius), (right, r_radius)):
        a = p.place(pos, roll=90.0)
        a.rod((0.0, 0.0, -1.226), (0.0, 0.0, 1.226), 0.087, c.shoe, 8)
        a.disc((0.0, 0.0, 0.0), r - 0.083, 1.476, c.lining, 18, 0.0 if p.collision else 0.044)
        for side in (-1.0, 1.0):
            bearing(a.place((0.0, 0.0, side * 0.862), roll=180.0 if side < 0 else 0.0), c, r)
            if p.collision:
                continue
            a.disc((0.0, 0.0, 0.729 * side), r + 0.017, 0.09, c.pin, 18, 0.013)
            a.disc((0.0, 0.0, 0.645 * side), r - 0.031, 0.047, c.shoe, 18, 0.0)
    # One side of each line runs down a fairlead to the capstan. The
    # upward runs feed the larger roll through the left deck.
    center = (0.083, 0.0, 6.816)
    p.rod((center[0], -0.694, center[2]), (center[0], 0.693, center[2]), 0.178, c.pin, 12)
    for y in (-0.631, 0.628):
        p.brace((0.083, y, g.roof - 0.059), (0.083, y, 6.864), 0.141, 0.099, c.shoe, bevel=0.0)
    u = np.linspace(0.0, 1.0, 9 if p.collision else 29)
    x = left[0] + (right[0] - left[0]) * u
    z = (left[2] + 0.491) * (1.0 - u) + (right[2] + 0.36) * u
    hem = z - 0.271 * np.sin(pi * u)
    if p.collision:
        grid = point(x, np.array([[-0.59], [0.59]]), hem)
        p.ribbon(grid, grid - [0.0, 0.0, 0.141], c.lining)
    else:
        for j in range(10):
            y = 0.132 * (j - 4.5)
            col = [c.lining, c.heat, c.accent, c.accent, c.lining][j % 5]
            line = point(x, y, hem - 0.031 * np.sin(pi * u) * np.sin(j))
            p.tube(line, 0.071, col, 8)
            lowline = path(
                left - [0.0, -y, 0.49],
                [-1.477, y, 6.819],
                [0.172, y, 6.683],
                [1.197, y, 6.471],
                right - [0.0, -y, 0.373],
                n=25,
            )
            p.tube(lowline, 0.054, col, 7)
            if j % 2:
                p.tube(
                    path(
                        right + [-0.384, y, 0.0],
                        [1.36, y, 6.742],
                        [1.932, 0.247 * y, 6.817],
                        [1.89, 0.163 * y, 6.688],
                        n=13,
                    ),
                    0.033,
                    c.pin if j == 3 else c.accent,
                    n=6,
                )
    # The two return frames lean out clear of the end rooms. A crest
    # on the cross pin gives an exact upper limit for a placement.
    for s in (-1.0, 1.0):
        a = p.place((0.0, 0.0, 0.0), yaw=180.0 if s > 0 else 0.0, mirror=s > 0)
        arm = path(
            (-2.591, -1.117, g.landing - 0.057),
            (-2.776, -1.311, 5.83),
            (-2.791, -1.147, 8.003),
            (-2.573, -1.091, 8.42),
            (-1.811, -1.108, 8.392),
            n=9 if p.collision else 21,
        )
        casing(a, arm, 0.227, 0.246, c.shoe, cut=0.044, smooth=True)
        arm2 = path(
            (2.661, -0.779, g.landing - 0.079),
            (2.769, -0.949, 5.948),
            (2.526, -1.117, 7.484),
            (1.821, -1.102, 7.471),
            n=8 if p.collision else 18,
        )
        casing(a, arm2, 0.229, 0.231, c.body, cut=0.038, smooth=True)
        a.brace((-1.839, -1.106, 8.393), (-0.991, -0.942, 6.417), 0.153, 0.167, c.lining, bevel=0.0)
        a.brace((1.889, -1.138, 7.483), (1.411, -0.976, g.landing + 0.086), 0.118, 0.136, c.pin, bevel=0.0)
        a.tile((1.422, -0.971, g.landing + 0.088), (0.373, 0.396, 0.258), c.shoe, 0.062, 0.0, 1)
        crest = a.place((-1.879, -1.118, g.height))
        crest.pot(
            (0.0, 0.0, 0.0),
            [(-0.867, 0.136), (-0.327, 0.097), (-0.223, 0.158), (-0.072, 0.119), (0.0, 0.097)],
            c.body if p.collision else [c.body, c.shoe, c.lamp, c.body],
            12,
        )
        if p.collision:
            continue
        for ar in (arm, arm2):
            a.tube(ar - [0.0, 0.114, 0.0], 0.051, c.pin, n=7)
            a.tube(ar - [0.0, 0.155, 0.0], 0.021, c.lamp2 if ar is arm2 else c.lining, n=7)
            for index in (1, 6, 11, 16):
                v = ar[index]
                fit(a, v - [0.0, 0.118, 0.0], 0.102, c.body, edge=c.lining)
                a.rod(v, [v[0], 0.019, v[2]], 0.054, c.pin, 8)
        a.tube(
            path(
                (-1.881, -1.115, 8.369),
                (-1.846, -1.12, 6.734),
                (1.652, -1.126, 6.751),
                (1.834, -1.098, 7.465),
                n=18,
            ),
            0.071,
            c.shoe,
            n=8,
        )
        x1, x2 = arm[-1], arm2[-1]
        for v in (x1, x2):
            b = a.place(v, roll=90.0)
            b.disc((0.0, 0.0, 0.0), 0.232, 0.285, c.body, 14, 0.031)
            b.disc((0.0, 0.0, 0.141), 0.153, 0.129, c.pin, 14, 0.011)
            b.disc((0.0, 0.0, 0.214), 0.091, 0.029, c.lamp, 12, 0.0)
    p.rod((-1.874, -1.116, 9.059), (-1.874, 1.113, 9.059), 0.076, c.body, 8)


def roof(p, g, c):
    a, b = g.levels
    q = p.place((-0.948, 0.0, 0.0), yaw=3.77)
    room(q, g, shoulders(3.395, 1.917, (0.391, 0.571)), a, b, visor=True)
    vent(q.place((-0.723, 0.0, b)), 1.341, 1.069, c, slots=6)
    drying(p.place((1.868, 0.0, a)), c)
    sheaves(p, g, c)


def sample(p, c, width, length, colour):
    """Paired eye splices around a hanging cleat."""
    v = np.arange(24) * (2 * pi / 24)
    for i in range(3):
        withers = width * (0.351 + 0.057 * i)
        end = length * 0.477 + 0.009 * i
        lay = point(
            np.cos(v) * withers, -0.019 * i + 0.021 * np.sin(v * 2.0), -length * 0.5 + end * np.sin(v)
        )
        p.tube(lay, 0.019, colour if i < 2 else c.lining, n=6, loop=True)
    p.rod((0.0, 0.128, 0.0), (0.0, -0.09, 0.0), 0.044, c.pin, n=7)
    for z in (-0.146, -length + 0.114):
        a = p.place((0.0, -0.018, z))
        a.tile((0.0, 0.0, 0.0), (0.697 * width, 0.087, 0.08), c.body, 0.041, 0.0, 1)
        hoop(a, (0.0, 0.0, 0.0), 0.316 * width, 0.047, 0.019, c.pin, 12, 6)
        a.front(0.0, -0.044, 0.0).disc((0.0, 0.0, 0.0), 0.053, 0.049, c.accent, 8, 0.0)


def twister(p, c):
    """A capstan in the window, feeding a braided cord through a collar."""
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (0.019, 0.502),
            (0.113, 0.517),
            (0.21, 0.397),
            (0.382, 0.311),
            (0.521, 0.411),
            (0.611, 0.511),
            (0.684, 0.514),
        ],
        c.shoe if p.collision else [c.shoe, c.pin, c.body, c.shoe, c.pin, c.counter],
        14,
    )
    if p.collision:
        p.disc((0.0, 0.0, 1.057), 0.411, 0.818, c.lining, 10, 0.0)
        p.rod((0.0, 0.0, 1.391), (0.0, 0.0, 2.247), 0.117, c.shoe, 6)
        return
    for j in range(5):
        a = p.place(yaw=72 * j)
        a.brace((0.354, 0.0, 0.171), (0.346, 0.0, 0.517), 0.096, 0.084, c.lining, bevel=0.0)
        b = a.place((0.316, 0.0, 0.989))
        bobbin(b, 0.457, 0.116, c, (c.accent, c.lining, c.shoe, c.heat, c.accent)[j])
        b.rod((0.0, 0.0, -0.374), (0.0, 0.0, 0.357), 0.037, c.pin, 6)
        th = np.linspace(0.0, 1.0, 21)
        r = 0.355 - 0.324 * th
        a.tube(
            point(r * np.cos(th * 3.923), r * np.sin(th * 3.923), 1.213 + 0.659 * th),
            0.023,
            c.lining if j % 2 else c.accent,
            n=6,
        )
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (0.547, 0.119),
            (1.239, 0.097),
            (1.777, 0.063),
            (1.823, 0.136),
            (1.966, 0.153),
            (2.024, 0.074),
            (2.212, 0.091),
        ],
        [c.shoe, c.body, c.pin, c.lamp, c.shoe, c.body],
        12,
    )
    p.place((0.0, 0.0, 2.222), roll=90.0).disc((0.0, 0.0, 0.0), 0.178, 0.141, c.shoe, 14)
    hoop(p.place((0.0, 0.0, 2.217), roll=90.0), (0.0, 0.0, 0.072), 0.126, 0.126, 0.024, c.pin, 16, 7)
    p.tube(
        path((0.0, 0.0, 2.291), (0.327, 0.0, 2.611), (0.162, 0.681, 2.576), (0.142, 1.324, 2.632), n=15),
        0.031,
        c.accent,
        n=6,
    )


def dye(p, c):
    for i in (-1.0, 1.0):
        q = p.place((0.319 * i, 0.0, 0.0))
        q.pot(
            (0.0, 0.0, 0.0),
            [
                (-0.007, 0.187),
                (0.037, 0.241),
                (0.214, 0.188),
                (0.241, 0.227),
                (0.293, 0.222),
                (0.297, 0.172),
                (0.084, 0.138),
            ],
            [c.pin, c.shoe, c.pin, c.body, c.pin, c.lining],
            16,
        )
        q.disc((0.0, 0.0, 0.231), 0.173, 0.117, c.accent if i < 0 else c.heat, 16)
        t = np.linspace(-pi * 0.43, pi * 1.427, 25)
        q.tube(
            point(0.144 * np.cos(t), -0.018 + 0.036 * np.sin(t * 2.41), 0.526 + 0.299 * np.sin(t)),
            0.043,
            c.lining if i < 0 else c.accent,
            7,
        )
        q.rod((0.0, 0.331, 0.017), (0.0, 0.331, 0.861), 0.041, c.pin, 7)
        b = q.place((0.0, 0.126, 0.774), roll=90.0)
        b.disc((0.0, 0.0, 0.0), 0.086, 0.531, c.pin, 12, 0.014)
        b.disc((0.0, 0.0, 0.096), 0.144, 0.159, c.shoe, 12, 0.014)
        b.disc((0.0, 0.0, 0.205), 0.081, 0.064, c.body, 12)
    p.rod((-0.488, 0.333, 0.698), (0.488, 0.333, 0.698), 0.042, c.shoe, n=8)


def shop(p, g, c):
    a = p.place((-1.91, 0.466, 0.0), yaw=7.0)
    counter(a, 1.447, 0.913, 1.03, c, folded=True)
    twister(p.place((1.951, 0.061, 0.0), yaw=-12.0), c)
    if p.collision:
        return
    dye(a.place((0.0, 0.0, 1.029)), c)
    q = p.place((0.0, 1.222, 0.0))
    rack(q, 4.758, 0.184, 0.394, c)
    rack(q, 4.744, 0.178, 1.867, c)
    for j in range(-3, 4):
        x = 0.391 * j
        a = q.place((x, -0.066, 1.749))
        pick = (c.accent, c.body, c.shoe, c.heat, c.shoe, c.lining)[j % 6]
        sample(a, c, 0.32, 1.236 - 0.403 * np.cos(j * 0.644) ** 2, pick)
    for s in (-1.0, 1.0):
        q0 = q.place((s * 1.922, -0.047, 1.047))
        for j in range(4):
            a = q0.place((0.0, 0.0, 0.326 * (j - 1.5)), pitch=90.0)
            a.rod((0.0, 0.0, -0.523), (0.0, 0.0, 0.523), 0.052, c.shoe, 7)
            bobbin(a, 0.737, 0.117, c, (c.shoe, c.lining, c.accent, c.heat)[j if s > 0 else 3 - j])
        for x in (-0.484, 0.484):
            q0.rod((x, 0.0, -0.738), (x, 0.0, 0.819), 0.047, c.pin, 7)
    for side in (-1.0, 1.0):
        p.rod((1.184 * side, g.frontage, 2.559), (2.66 * side, g.frontage, 2.559), 0.058, c.body, n=7)
    for j in range(4):
        a = p.place((-0.388 * j - 1.323, g.frontage, 2.521))
        sample(a, c, 0.248, 0.628 - 0.131 * np.cos(1.617 * j), c.accent if j % 2 else c.shoe)


def back(p, g, c):
    for j in range(4):
        x = 1.137 * (j - 1.5)
        q = p.place((x, -0.117, 1.078), roll=90.0)
        q.disc((0.0, 0.0, 0.0), 0.487, 0.067, c.shoe, 22, 0.011)
        hoop(q, (0.0, 0.0, 0.061), 0.433, 0.433, 0.047, c.pin, n=24, lathe=7)
        for i in range(8):
            q.place(yaw=45 * i).block((0.0, 0.261, 0.046), (0.083, 0.429, 0.108), c.body)
        q.disc((0.0, 0.0, 0.058), 0.157, 0.126, c.lining, 14, 0.013)
        q.disc((0.0, 0.0, 0.106), 0.091, 0.053, c.pin, 12)
        a = p.place((x, -0.087, 0.0))
        for z in (0.47, 1.733):
            a.block((0.0, 0.0, z), (1.139, 0.107, 0.127), c.body)
            a.block((0.0, -0.066, z), (1.059, 0.059, 0.033), c.lamp2)
    u = np.linspace(-1.0, 1.0, 51)
    for k in (-1.0, 1.0):
        p.tube(
            point(2.21 * u, -0.208, 1.082 + 0.299 * np.cos(u * 1.907 * pi + 0.493 * k)),
            0.039,
            c.accent if k < 0 else c.shoe,
            n=7,
        )


def build(p, g):
    c = METALS[g.family]
    roof(p, g, c)
    shop(p, g, c)
