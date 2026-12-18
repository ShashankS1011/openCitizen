"""A maker of acoustic instruments for the survey fleet.

A large shallow reflector hangs above a tuned pipe rack. The assembly
bench has a gimbal, a pressure bath and a set of suspended hydrophones.
A standing visitor can pass between both installations and use the
listening chair. All cable returns have physical sockets in the wall.
"""

from __future__ import annotations

from math import cos, radians, sin

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_beacons.atelier import hoop, ringwall
from .benches import bench, counter, rack
from .joinery import METALS, bead, casing, fit
from .lofts import room, shoulders, vent


def reflector(p, c, r, *, small=False):
    """A shallow compound reflector. The working face points along +Z.

    The upper crest is the outer point of the rolled lip, so both the
    player shell and the fully ribbed reflector have the same extent.
    """
    a = p.place(axes=np.eye(3) * r)
    n = (12 if small else 16) if p.collision else (24 if small else 40)
    a.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.253, 0.184),
            (-0.189, 0.271),
            (-0.129, 0.397),
            (-0.043, 0.592),
            (0.082, 0.749),
            (0.241, 0.897),
            (0.326, 0.953),
            (0.361, 1.0),
            (0.411, 1.0),
            (0.411, 0.927),
            (0.331, 0.864),
            (0.196, 0.736),
            (0.117, 0.606),
            (0.056, 0.431),
            (0.023, 0.201),
            (0.024, 0.119),
        ],
        c.body
        if p.collision
        else [
            c.shoe,
            c.pin,
            c.lining,
            c.lining,
            c.body,
            c.lining,
            c.shoe,
            c.pin,
            c.body,
            c.shoe,
            c.lining,
            c.body,
            c.body,
            c.lining,
            c.heat,
        ],
        n=n,
    )
    if p.collision:
        return
    # A three-point suspension holds the sensing bead at the focus.
    for i in range(12):
        q = a.place(yaw=30.0 * i)
        curve = path(
            (0.206, 0.0, -0.214), (0.581, 0.036, -0.231), (0.825, 0.047, 0.082), (0.951, 0.0, 0.347), n=8
        )
        q.tube(curve, 0.033, c.pin if i % 3 else c.heat, n=7)
        q.disc((0.881, 0.0, 0.348), 0.037, 0.064, c.pin, n=8, b=0.0)
        if i % 4 == 0:
            q.rod((0.0, 0.0, 0.457), (0.881, 0.0, 0.318), 0.026, c.pin, 7)
            q.tube(
                path((0.934, 0.0, 0.361), (0.631, 0.0, 0.118), (0.212, 0.0, 0.017), n=11), 0.019, c.shoe, 7
            )
    for rad, z, finish in (
        (0.933, 0.396, c.lamp),
        (0.712, 0.181, c.pin),
        (0.524, 0.083, c.lining),
        (0.222, 0.026, c.lamp),
    ):
        hoop(a, (0.0, 0.0, z), rad, rad, 0.017, finish, 22 if small else 36, 7)
    bead(a, (0.0, 0.0, 0.446), 0.199, 0.223, c.shoe, n=12)
    hoop(a, (0.0, 0.0, 0.454), 0.097, 0.097, 0.021, c.heat, 16, 6)
    a.disc((0.0, 0.0, 0.539), 0.068, 0.047, c.lamp2, n=12, b=0.014)


def tuning(q, c, h, r):
    """A sealed hydrophone. Stem rises from a rounded immersion bulb."""
    a = q.place(axes=np.diag([r, r, h]))
    a.pot(
        (0.0, 0.0, 0.0),
        [
            (0.0, 0.319),
            (0.044, 0.827),
            (0.091, 1.0),
            (0.202, 0.983),
            (0.236, 0.814),
            (0.341, 0.616),
            (0.812, 0.704),
            (0.856, 0.981),
            (0.934, 0.937),
            (1.0, 0.536),
        ],
        [c.lining, c.pin, c.shoe, c.heat, c.shoe, c.body, c.pin, c.shoe, c.lining],
        n=12,
    )
    for j in range(5):
        b = a.place(yaw=72 * j)
        b.block((0.0, 0.678, 0.591), (0.184, 0.23, 0.374), c.lamp if j == 2 else c.shoe)
    hoop(q, (0.0, 0.0, h * 0.183), r, r, 0.114 * r, c.lamp2, n=14, lathe=6)


def pipes(p, g, c):
    """Upright calibration tubes hung between four crossover rails."""
    for sign in (-1.0, 1.0):
        a = p.place(yaw=180.0 if sign > 0 else 0.0, mirror=sign > 0)
        top = path(
            (-3.573, -0.851, g.landing - 0.069),
            (-3.769, -0.913, 6.069),
            (-3.503, -0.927, 8.731),
            (-2.797, -0.212, 9.177),
            (-2.204, 0.174, 9.403),
            n=10 if p.collision else 23,
        )
        casing(a, top, 0.217, 0.193, c.shoe, cut=0.042, smooth=True)
        for z in (4.277, 7.594):
            a.brace((-3.615, -0.876, z), (-1.056, -0.876, z), 0.161, 0.147, c.pin, bevel=0.0)
        if p.collision:
            continue
        a.tube(top - [0.0, 0.091, 0.0], 0.058, c.body, n=7)
        a.tube(top - [0.0, 0.153, 0.0], 0.031, c.lamp, n=7)
        for i in (2, 5, 12, 17, 20):
            v = top[i]
            a.rod(v, (v[0], 0.041, v[2]), 0.047, c.pin, 7)
            fit(a, v - [0.0, 0.072, 0.0], 0.103, c.pin, edge=c.body)
        for i, x in enumerate(np.linspace(-3.36, -1.881, 6)):
            u = 0.688 + 0.281 * np.sin(1.184 * i)
            z = 4.063 + 0.911 * (1.0 - u)
            height = 2.911 + 1.151 * u
            b = a.place((x, -1.003, z))
            tuning(b, c, height, 0.11 if i % 2 else 0.094)
            a.rod((x, -1.009, z + 0.256), (x, -1.011, 4.263), 0.043, c.pin, 6)
            a.rod((x, -1.005, z + height - 0.176), (x, -1.004, 7.591), 0.057, c.pin, 6)
            for mount in (4.277, 7.594):
                a.rod((x, -1.038, mount), (x, -0.827, mount), 0.069, c.body, 6)
    p.pot(
        (-2.401, 0.0, 0.0),
        [
            (g.landing - 0.078, 0.578),
            (0.287 + g.landing, 0.631),
            (4.491, 0.349),
            (8.226, 0.238),
            (8.47, 0.327),
            (8.591, 0.253),
        ],
        c.body if p.collision else [c.shoe, c.body, c.shoe, c.heat, c.pin],
        14,
    )


def roof(p, g, c):
    a, b, h = g.levels
    low = p.place((0.871, 0.0, 0.0), yaw=-2.283)
    room(low, g, shoulders(4.796, 2.024, (0.717, 0.41)), a, b, visor=True)
    top = p.place((1.353, -0.043, 0.0), yaw=4.161)
    room(top, g, shoulders(4.083, 1.936, (0.731, 0.712)), b, h, 1, visor=True)
    vent(top.place((-0.932, 0.099, h)), 1.294, 1.104, c)
    # One primary and one standing-wave reference face opposite coasts.
    angle = 63.5
    r = 1.391
    z = g.height - r * (sin(radians(angle)) + 0.411 * cos(radians(angle)))
    primary = np.array([-2.204, 0.113, z])
    back = np.array([2.016, -0.114, 10.139])
    reflector(p.place(primary, roll=angle), c, r)
    reflector(p.place(back, roll=-56.1), c, 0.934, small=True)
    pipes(p, g, c)
    p.brace((-2.402, 0.0, 8.316), primary, 0.399, 0.487, c.shoe, bevel=0.0)
    p.brace((1.993, 0.0, h - 0.082), back, 0.374, 0.36, c.pin, bevel=0.0)
    # Return under both horns. No auxiliary antenna is needed to
    # force the crest height. The acoustic lip alone defines the roof.
    arch = path(
        primary - [0.0, -0.163, 0.237],
        (-1.927, 0.31, 8.711),
        (-0.99, 0.72, 8.953),
        (0.216, 0.499, 10.12),
        (0.937, 0.074, 10.057),
        back - [0.0, 0.11, 0.133],
        n=15 if p.collision else 31,
    )
    casing(p, arch, 0.239, 0.331, c.shoe, cut=0.036, smooth=True)
    for s in (-1.0, 1.0):
        a = p.place(yaw=0.0 if s < 0 else 180.0, mirror=s > 0)
        post = path(
            (3.44, -0.604, g.landing - 0.078),
            (3.927, -0.856, 6.14),
            (3.847, -1.284, 8.742),
            (3.118, -0.759, 9.649),
            (2.043, -0.122, 10.001),
            n=11 if p.collision else 21,
        )
        casing(a, post, 0.227, 0.249, c.lining, cut=0.03, smooth=True)
        if p.collision:
            continue
        a.tube(post - [0.0, 0.111, 0.0], 0.049, c.heat, n=7)
        for i in (1, 4, 8, 12, 15):
            v = post[i]
            a.rod(v, (v[0], 0.031, v[2]), 0.071, c.shoe, 7)
            fit(a, v - [0.0, 0.136, 0.0], 0.111, c.pin, edge=c.shoe)
        q = a.place((0.677, -1.215, b))
        # Cushioned bumper around the submerged pickup service loft.
        q.rod((-2.031, 0.0, 0.0), (2.506, 0.0, 0.0), 0.102, c.heat, n=10)
        for x in (-1.784, -0.911, 0.628, 1.981, 2.371):
            q.place((x, 0.0, 0.0), pitch=90.0).disc((0.0, 0.0, 0.0), 0.143, 0.097, c.pin, n=10)
            q.rod((x, 0.0, 0.0), (x, 0.412, 0.0), 0.059, c.shoe, 7)
    if not p.collision:
        p.tube(arch + [0.0, 0.158, 0.0], 0.048, c.heat, 7)
        p.tube(arch - [0.0, 0.158, 0.0], 0.052, c.lamp2, 7)
        for x, y, z0, w in ((-2.331, 0.0, 8.721, 0.38), (1.991, 0.0, 9.669, 0.303)):
            p.disc((x, y, z0), w, 0.179, c.heat, n=14, b=0.023)


def cradle(p, c):
    """An instrument hangs freely in a gimbal over the pressure pot."""
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.017, 0.218),
            (0.041, 0.341),
            (0.183, 0.326),
            (0.281, 0.359),
            (0.326, 0.28),
            (0.277, 0.236),
            (0.084, 0.213),
        ],
        [c.shoe, c.body, c.pin, c.shoe, c.lining, c.body],
        n=18,
    )
    hoop(p, (0.0, 0.0, 0.289), 0.331, 0.331, 0.033, c.heat, n=23, lathe=7)
    q = p.place((0.0, 0.0, 0.764), roll=90.0)
    ringwall(
        q,
        (0.0, 0.0, 0.0),
        [(0.391, -0.063), (0.449, -0.063), (0.471, 0.0), (0.449, 0.063), (0.401, 0.063), (0.391, 0.029)],
        [c.pin, c.body, c.shoe, c.pin, c.lining, c.body],
        n=26,
    )
    for sign in (-1.0, 1.0):
        p.brace((0.218 * sign, 0.0, 0.044), (0.503 * sign, 0.0, 0.764), 0.073, 0.114, c.shoe, bevel=0.011)
        b = p.place((0.439 * sign, 0.0, 0.763), pitch=90.0)
        b.disc((0.0, 0.0, 0.0), 0.093, 0.254, c.pin, n=12, b=0.019)
        p.rod((0.0, 0.0, 1.053), (0.044 * sign, 0.0, 1.183), 0.028, c.body, 6)
    tuning(p.place((0.0, 0.0, 0.241)), c, 0.871, 0.148)


def shop(p, g, c):
    bench(p, g)
    desk = p.place((2.277, 0.479, 0.0), yaw=-4.191)
    counter(desk, 2.117, 0.949, 0.964, c, folded=True)
    if p.collision:
        return
    cradle(desk.place((0.211, 0.0, 0.962), yaw=-12.0), c)
    a = desk.place((-0.619, 0.0, 0.962), pitch=-9.0)
    a.tile((0.0, 0.0, 0.026), (0.52, 0.716, 0.097), c.shoe, 0.071, 0.011, 2)
    for i in range(3):
        b = a.place((0.141 * (i - 1), -0.26, 0.119), roll=-90.0)
        tuning(b, c, 0.524, 0.063)
    # A wide baffle behind the listening seat, with a segmented frame.
    q = p.place((-2.487, 1.208, 1.553), roll=90.0)
    q.pot(
        (0.0, 0.0, 0.0),
        [(-0.071, 0.304), (-0.028, 0.44), (0.062, 0.419), (0.087, 0.306), (0.039, 0.274)],
        [c.lining, c.shoe, c.pin, c.shoe],
        n=19,
    )
    for j in range(7):
        z = (j - 3) * 0.078
        length = 0.259 * np.sqrt(1.0 - (z / 0.302) ** 2)
        q.rod((-length, z, 0.039), (length, z, 0.039), 0.021, c.body, 6)
    for s in (-1.0, 1.0):
        for i in range(3):
            x = 0.513 + 0.104 * i
            v = np.linspace(-0.27, 0.28, 13)
            q.tube(
                point(s * x * np.cos(v), np.sin(v) * (x + 0.203), 0.0),
                0.042,
                c.heat if i == 0 else c.body,
                7,
            )
            for h in (-0.104, 0.104):
                q.rod((s * x, h, 0.0), (s * x, h, -0.097), 0.037, c.pin, n=6)
    wall = p.place((0.0, 1.222, 0.0))
    rack(wall, 2.924, 0.189, 0.346, c)
    rack(wall, 2.924, 0.196, 1.953, c)
    for i in range(-5, 6):
        x = i * 0.236
        height = 0.814 + 0.244 * np.sin(1.606 * i - 0.63) + 0.219 * np.cos(0.911 * i)
        z = 1.64 - height
        a = wall.place((x, -0.063, z))
        tuning(a, c, height, 0.083)
        a.rod((0.0, 0.0, height - 0.026), (0.0, 0.0, height + 0.327), 0.024, c.pin, n=6)
        a.disc((0.0, 0.0, height + 0.167), 0.061, 0.124, c.shoe, 10)
    for s in (-1.0, 1.0):
        a = wall.place((1.528 * s, -0.047, 1.148))
        a.rod((0.0, 0.0, -0.942), (0.0, 0.0, 0.87), 0.038, c.pin, n=7)
        a.block((0.0, 0.0, 0.0), (0.069, 0.127, 1.429), c.shoe)
    shelf = wall.place((2.562, 0.0, 0.0))
    for i in range(3):
        h = 0.773 + 0.497 * i
        rack(shelf, 1.651, 0.269, h, c)
        for j in range(3):
            a = shelf.place((0.503 * (j - 1), -0.112, h - 0.011))
            a.disc((0.0, 0.0, 0.138), 0.14, 0.277, c.body, 14, 0.023)
            a.disc((0.0, 0.0, 0.188), 0.172, 0.057, c.heat, 14)
            a.disc((0.0, 0.0, 0.314), 0.081, 0.139, c.pin, 12)
    # Three shaped apertures echo the calibrated rack upstairs.
    x = np.linspace(-0.927, 0.927, 31)
    for side in (-1.0, 1.0):
        a = p.place((side * 2.424, g.frontage, 2.536))
        for i in range(3):
            y = 0.119 * np.sin(5.876 * x + i * 0.517) + 0.054 * np.sin(13.717 * x + i) - 0.111 * i
            a.tube(point(x, 0.0, y), 0.037, c.pin if i != 1 else c.shoe, n=7)
        for x0 in (-0.897, 0.897):
            a.rod((x0, 0.0, -0.469), (x0, 0.0, 0.648), 0.051, c.shoe, 7)
        for j in range(5):
            a.rod((0.337 * (j - 2), 0.0, -0.279), (0.337 * (j - 2), 0.0, 0.602), 0.016, c.pin, 6)


def back(p, g, c):
    """Paired resonator grilles with independent return bars."""
    for x in (-2.139, 0.0, 2.139):
        q = p.place((x, -0.119, 1.161), roll=90.0)
        q.disc((0.0, 0.0, 0.0), 0.797, 0.103, c.shoe, 24, 0.013)
        for j in range(3):
            r = 0.267 + 0.171 * j
            hoop(q, (0.0, 0.0, 0.046), r, r, 0.061, c.pin if j != 1 else c.body, n=24, lathe=7)
        q.disc((0.0, 0.0, 0.046), 0.169, 0.114, c.heat, n=14)
        for i in range(11):
            h = 0.105 * (i - 5)
            w = 0.967 * np.sqrt(1.0 - h * h)
            q.rod((-w, h, 0.094), (w, h, 0.094), 0.026, c.shoe, n=7)
        for s in (-1.0, 1.0):
            a = q.place((s * 0.918, 0.0, 0.0))
            a.block((0.0, 0.0, 0.0), (0.108, 1.445, 0.163), c.body)
            a.block((0.0, 0.0, 0.091), (0.043, 1.264, 0.039), c.lamp2)


def build(p, g):
    c = METALS[g.family]
    roof(p, g, c)
    shop(p, g, c)
