"""Infuser and fermentation bar.

The tea room houses a folded brew stand on the shaded side. The fruit
bar has a reversible screw cage and a rack of counterweighted drying trays.
Both are open to customers and the neighbouring public walk.
"""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_beacons.atelier import hoop, ringwall
from ..meridian_beacons.graft import Graft
from .benches import bench, counter, pail, rack
from .espalier import pome, tray
from .joinery import METALS, bead, casing, hose
from .pottery import vase


def kettle(q, c):
    """A double-walled kettle in a trivet, in the local worktop plane."""
    q.disc((0.0, 0.0, 0.024), 0.289, 0.057, c.shoe, n=18)
    q.pot(
        (0.0, 0.0, 0.0),
        [
            (0.046, 0.17),
            (0.081, 0.188),
            (0.14, 0.226),
            (0.239, 0.202),
            (0.321, 0.139),
            (0.351, 0.121),
            (0.399, 0.119),
            (0.41, 0.082),
        ],
        [c.pin, c.lining, c.lining, c.lining, c.pin, c.body, c.pin],
        n=18,
    )
    q.pot(
        (0.0, 0.0, 0.0),
        [(0.392, 0.083), (0.434, 0.068), (0.454, 0.034), (0.477, 0.058), (0.51, 0.054)],
        [c.pin, c.body, c.shoe, c.pin],
        n=14,
    )
    spout = path((0.169, 0.0, 0.141), (0.34, 0.0, 0.193), (0.303, 0.0, 0.334), (0.429, 0.0, 0.378), n=9)
    q.tube(spout, np.linspace(0.073, 0.034, len(spout)), c.pin, 8)
    grip = path(
        (-0.162, 0.0, 0.141),
        (-0.352, 0.0, 0.108),
        (-0.379, 0.0, 0.406),
        (-0.235, 0.0, 0.483),
        (-0.083, 0.0, 0.29),
        n=12,
    )
    q.tube(grip, 0.027, c.counter, n=8)
    for z, r in ((0.128, 0.218), (0.238, 0.201)):
        hoop(q, (0.0, 0.0, z), r, r, 0.012, c.pin, n=18, lathe=6)


def cup(p, c, tone):
    p.disc((0.0, 0.0, 0.014), 0.122, 0.034, c.pin, n=14)
    vase(p.place((0.0, 0.0, 0.029)), 0.084, 0.102, tone, c.shoe, n=13)
    p.disc((0.0, 0.0, 0.111), 0.065, 0.014, "bronze", n=14)
    a = path((0.046, 0.0, 0.061), (0.166, 0.0, 0.062), (0.139, 0.0, 0.146), (0.062, 0.0, 0.116), n=7)
    p.tube(a, 0.011, c.body, 6)


def infuser(p, c):
    """A low stand supports a spherical boiler above a receiving pot."""
    p.disc((0.0, 0.0, 0.027), 0.387, 0.077, c.shoe, n=22)
    p.disc((0.0, 0.0, 0.081), 0.277, 0.049, "slate", n=22)
    vase(p.place((0.0, 0.0, 0.103), yaw=17.0), 0.114, 0.202, c.body, c.pin, 2)
    for s in (-1.0, 1.0):
        x = 0.291 * s
        arc = path(
            (x, 0.02, 0.03), (x * 1.554, 0.1, 0.397), (x * 0.717, 0.154, 0.734), (x, 0.0, 1.043), n=11
        )
        p.oval_bar(arc, 0.067, 0.088, c.counter, n=7)
        p.tube(arc + [0.0, -0.033, 0.0], 0.017, c.pin, n=6)
        q = p.place((x * 0.97, 0.016, 0.756), pitch=90.0)
        q.disc((0.0, 0.0, 0.0), 0.131, 0.137, c.shoe, n=14)
        q.disc((0.0, 0.0, s * 0.074), 0.089, 0.052, c.pin, n=14)
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (0.369, 0.039),
            (0.412, 0.074),
            (0.494, 0.092),
            (0.568, 0.224),
            (0.702, 0.283),
            (0.807, 0.284),
            (0.917, 0.214),
            (0.964, 0.158),
            (1.024, 0.172),
            (1.064, 0.113),
            (1.112, 0.069),
        ],
        [c.shoe, c.pin, c.pin, c.lining, c.lining, c.lining, c.lining, c.pin, c.body, c.shoe],
        n=24,
    )
    for r, h, m in (
        (0.074, 0.427, c.lamp),
        (0.273, 0.71, c.pin),
        (0.218, 0.921, c.pin),
        (0.148, 1.021, c.lamp),
    ):
        hoop(p, (0.0, 0.0, h), r, r, 0.019, m, n=22, lathe=7)
    handle = path((-0.147, 0.0, 1.023), (-0.386, 0.0, 1.274), (0.396, 0.0, 1.321), (0.147, 0.0, 1.023), n=13)
    p.tube(handle, 0.022, c.shoe, n=7)
    a = p.place((0.0, -0.226, 0.712), roll=90.0)
    a.disc((0.0, 0.0, 0.0), 0.139, 0.14, c.pin, n=16)
    a.disc((0.0, 0.0, 0.074), 0.111, 0.047, c.body, n=16)
    a.place(yaw=22.0).block((0.0, 0.047, 0.098), (0.027, 0.118, 0.021), c.shoe)


def rail(p, x, y, w, z, c):
    """Slatted rack above a transom. Short double catches meet the wall."""
    p.rod((x - 0.5 * w, y, z), (x + 0.5 * w, y, z), 0.038, c.pin, 8)
    for s in (-1.0, 1.0):
        p.rod((x + 0.449 * w * s, y, z), (x + 0.449 * w * s, y + 0.431, z + 0.09), 0.043, c.shoe, 8)


def spade(q, w, h, coat, trim):
    """Folding, veined lattice in local XZ. The veins take a downlight."""
    u = np.linspace(0.0, 1.0, 10)[:, None]
    v = np.array([-1.0, -0.42, 0.0, 0.42, 1.0])
    taper = 0.082 + 0.919 * np.sin(pi * u) ** 0.827
    surface = point(
        (v * taper + 0.19 * np.sin(pi * u * 1.8)) * 0.5 * w, -0.074 * (1.0 - v * v) * taper, h * u
    )
    q.ribbon(surface, surface + [0.0, 0.073, 0.0], coat, coat, trim)
    q.tube(surface[:, 2, :] - [0.0, 0.004, 0.0], 0.016, trim, n=6)


def tea_wall(p, c):
    """Glazed leaves form a fan screen against the drinking wall."""
    q = p.place((0.0, 1.178, 0.0))
    # The leaves mount to a curved comb, holding narrow shafts of
    # backlight between each blade. Ends return into the wall posts.
    x = np.linspace(-1.178, 1.178, 23)
    for h in (0.744, 0.858):
        cut = point(x, 0.024, h + 0.331 * np.cos(0.981 * x))
        q.tube(cut, 0.049 if h < 0.8 else 0.027, c.counter if h < 0.8 else c.pin, n=7)
    for i in range(-4, 5):
        u = 0.232 * i
        z = 1.944 - 0.092 * i * i * 0.63
        q.rod((u, 0.04, 0.327), (u, 0.04, z), 0.038, c.counter, n=7)
        q.rod((u, 0.042, z - 0.159), (u, 0.042, z + 0.031), 0.042, c.pin, n=7)
        q.rod((u, 0.049, z + 0.017), (u, 0.142, z + 0.029), 0.048, c.shoe, n=7)
    for i in range(-3, 4):
        k = i * 16.169
        a = q.place((0.068 * i, -0.049 + 0.016 * abs(i), 0.337), pitch=k)
        spade(a, 0.36 if i % 2 else 0.309, 1.54 - 0.213 * abs(i), c.lining if i % 2 else c.body, c.pin)
    q.tile((0.0, 0.0, 0.324), (1.79, 0.222, 0.227), c.counter, 0.098, 0.013, 2)
    q.tile((0.0, 0.0, 0.467), (1.268, 0.236, 0.079), c.pin, 0.062, 0.017, 2)
    for s in (-1.0, 1.0):
        x = 1.171 * s
        q.tile((x, 0.037, 1.017), (0.139, 0.178, 1.946), c.counter, 0.043, 0.012, 1)
        q.block((x, -0.046, 1.56), (0.039, 0.068, 0.829), c.lamp)
    a = q.place((-2.387, 0.053, 0.0))
    for z in (1.166, 1.637):
        rack(a, 2.046, 0.288, z, c)
    for j in range(6):
        x = -0.839 + j * 0.332
        a.pot(
            (x, -0.114, 1.635),
            [(-0.013, 0.082), (0.035, 0.103), (0.264, 0.104), (0.304, 0.114), (0.336, 0.087)],
            [c.pin, c.body if j % 2 else c.lining, c.shoe, c.pin],
            n=10,
        )
        a.block((x, -0.219, 1.824), (0.031, 0.023, 0.114), c.shoe)
    for j in range(4):
        x = -0.741 + 0.491 * j
        w = a.place((x, -0.113, 1.163))
        vase(w, 0.109, 0.113, c.body, c.shoe, n=12)
        tips = Graft(w, 913 + j)
        tips.rosette((0.0, 0.0, 0.044), j * 0.328, 0.126, 8)
        tips.finish()
    # A high ledge carries herb jars well above the bench.
    high = q.place((2.441, 0.048, 0.0))
    rack(high, 2.109, 0.249, 1.943, c)
    for j in range(5):
        x = 0.354 * (j - 2)
        vase(
            high.place((x, -0.094, 1.941)),
            0.103,
            0.201 if j % 2 else 0.157,
            c.lining if j % 2 else c.body,
            c.pin,
            1,
            n=12,
        )
    for z in (1.287, 1.694):
        high.tile((0.0, 0.027, z), (1.97, 0.094, 0.068), c.counter, 0.029, 0.009, 1)


def tea(p, g, c):
    q = p.place((-2.379, 0.419, 0.0), yaw=6.8)
    counter(q, 2.267, 0.932, 1.018, c)
    bench(p, g)
    a = p.place((3.249, 0.078, 0.0))
    a.pot(
        (0.0, 0.0, 0.0),
        [(0.017, 0.229), (0.112, 0.198), (0.218, 0.079), (0.64, 0.063), (0.684, 0.244), (0.738, 0.27)],
        c.pin if p.collision else [c.shoe, c.pin, c.counter, c.pin, c.counter],
        n=12,
    )
    if p.collision:
        return
    infuser(q.place((-0.576, 0.032, 1.016)), c)
    kettle(q.place((0.314, 0.071, 1.021), yaw=-21.0), c)
    cup(q.place((0.819, 0.013, 1.016), yaw=-31.0), c, c.body)
    cup(q.place((0.694, -0.236, 1.016), yaw=-27.0), c, c.lining)
    cup(a.place((0.0, 0.0, 0.737), yaw=17.0), c, c.body)
    tea_wall(p, c)
    # A turned folding screen and actual projected lamps frame the
    # seating area. Their pull cords turn into the side of the frame.
    v = p.place((2.423, g.frontage, 0.0))
    for j in range(6):
        x = 0.297 * (j - 2.5)
        h = 2.177 - 0.228 * np.sin(0.727 * j + 0.129)
        v.rod((x, 0.0, h + 0.164), (x, 0.0, 2.995), 0.013, c.pin, 6)
        v.pot(
            (x, 0.0, h),
            [(-0.033, 0.046), (0.019, 0.092), (0.103, 0.116), (0.201, 0.069), (0.244, 0.041)],
            [c.shoe, c.lamp, c.body, c.pin],
            n=10,
        )
        v.rod((x, 0.0, h - 0.03), (x, 0.0, h - 0.212), 0.011, c.pin, 6)
    v.rod((-0.993, 0.0, 2.957), (0.992, 0.0, 2.957), 0.049, c.shoe, 8)


def press(p, c):
    """A working-height juice press, open in the middle to show the screw."""
    p.tile((0.0, 0.0, 0.048), (0.803, 0.673, 0.126), c.shoe, 0.119, 0.026, 2)
    p.pot(
        (0.0, 0.0, 0.0),
        [(0.097, 0.276), (0.173, 0.318), (0.219, 0.249), (0.491, 0.266), (0.553, 0.317), (0.592, 0.298)],
        [c.pin, c.shoe, c.counter, c.pin, c.heat],
        18,
    )
    for j in range(14):
        q = p.place(yaw=360 * j / 14)
        q.brace((0.241, 0.0, 0.174), (0.276, 0.0, 0.541), 0.054, 0.069, c.shoe, bevel=0.0)
    p.disc((0.0, 0.0, 0.587), 0.291, 0.079, c.lining, n=19)
    hoop(p, (0.0, 0.0, 0.638), 0.254, 0.254, 0.027, c.pin, n=20)
    p.disc((0.0, 0.0, 0.879), 0.064, 0.623, c.shoe, n=12)
    t = np.linspace(0.0, 7.86 * pi, 53)
    p.tube(point(0.07 * np.cos(t), 0.07 * np.sin(t), 0.633 + 0.449 * t / t[-1]), 0.027, c.pin, n=6)
    for s in (-1.0, 1.0):
        x = 0.357 * s
        a = path((x, 0.0, 0.061), (1.27 * x, 0.034, 0.701), (x, 0.0, 1.019), (0.174 * s, 0.0, 1.038), n=11)
        casing(p, a, 0.079, 0.126, c.heat, 0.011)
        p.tube(a - [0.0, 0.065, 0.0], 0.021, c.pin, 7)
        p.place((x, 0.0, 0.176), roll=90.0).disc((0.0, 0.0, 0.0), 0.101, 0.247, c.pin, n=12, b=0.012)
    p.tile((0.0, 0.0, 1.041), (0.581, 0.217, 0.149), c.body, 0.063, 0.016, 2)
    p.disc((0.0, 0.0, 1.133), 0.144, 0.121, c.pin, n=12, b=0.011)
    p.rod((-0.419, 0.0, 1.167), (0.419, 0.0, 1.167), 0.031, c.shoe, n=8)
    for s in (-1.0, 1.0):
        bead(p, (0.391 * s, 0.0, 1.167), 0.109, 0.159, c.heat, n=10)
    spout = path(
        (0.23, -0.094, 0.342), (0.336, -0.192, 0.231), (0.331, -0.306, 0.291), (0.352, -0.391, 0.232), n=8
    )
    p.tube(spout, 0.047, c.pin, 8)


def fruit(a, c, w, seed, count, *, small=False):
    q = tray(a, (0.0, 0.0, 0.0), w, 0.353, c)
    x = np.linspace(0.138 - 0.5 * w, 0.5 * w - 0.119, count)
    for i, v in enumerate(x):
        for j in (-1.0, 1.0):
            k = 7 * i + int(j) + seed
            colour = (c.heat, c.accent, "wine", c.heat, c.pin)[k % 5]
            r = 0.063 if small else 0.074
            pome(
                q.place((v + 0.012 * np.sin(k * 0.68), j * 0.066, -0.004), yaw=37 * k),
                r,
                colour,
                tilt=k % 19 - 9,
            )


def fruit_wall(p, c):
    a = p.place((0.0, 1.237, 0.0))
    width = 1.921
    # Two drying drums in perforated metal catches. Their curved front
    # returns stop short of the advertised aisle and the seat back.
    for s in (-1.0, 1.0):
        q = a.place((0.416 * s, -0.022, 1.278), roll=90.0)
        q.disc((0.0, 0.0, 0.0), 0.396, 0.119, c.shoe, 20, 0.027)
        ringwall(
            q,
            (0.0, 0.0, 0.0),
            [(0.266, 0.026), (0.41, 0.026), (0.408, 0.113), (0.358, 0.166), (0.27, 0.149)],
            [c.shoe, c.body, c.pin, c.heat, c.shoe],
            n=20,
        )
        vase(q.place((0.0, 0.0, 0.056)), 0.281, 0.107, c.pin, c.shoe, n=16)
        t = np.linspace(-0.231, 0.231, 7)
        for y in t:
            reach = np.sqrt(0.264**2 - y * y)
            q.rod((-reach, y, 0.099), (reach, y, 0.099), 0.018, c.shoe, 6)
        hose(a, (s * 0.841, 0.0, 0.456), (s * 0.841, 0.0, 2.071), 0.057, c.pin, c.shoe)
    rack(a, width, 0.203, 0.682, c, lamps=False)
    for i in range(6):
        a.pot(
            (-0.789 + 0.312 * i, -0.08, 0.681),
            [(0.0, 0.072), (0.151, 0.073), (0.217, 0.048), (0.264, 0.051)],
            [c.heat if i % 2 else c.lining, c.shoe, c.pin],
            10,
        )
    b = a.place((2.351, 0.0, 0.0))
    for k in range(2):
        z = 1.26 + 0.453 * k
        rack(b, 2.249, 0.232, z, c)
        for i in range(6):
            q = b.place((0.371 * (i - 2.5), -0.091, z - 0.003), yaw=32 * i)
            vase(q, 0.087, 0.292 if i % 2 else 0.244, c.heat if i % 2 else c.shoe, c.pin, 1, n=10)
    # Copper ladder and a narrow counter-weighted screen over the bench.
    for s in (-1.0, 1.0):
        x = -2.401 + 0.989 * s
        hose(a, (x, 0.0, 0.164), (x, 0.0, 2.093), 0.068, c.pin, c.shoe)
    for i in range(5):
        z = 1.246 + 0.166 * i
        a.place((-2.401, 0.0, z), roll=-21).tile(
            (0.0, 0.0, 0.0), (1.987, 0.131, 0.082), c.counter, 0.036, 0.009, 1
        )
    a.block((-2.401, -0.062, 1.992), (1.999, 0.074, 0.033), c.lamp)


def fermentation(p, g, c):
    a = p.place((2.375, 0.458, 0.0), yaw=-7.1)
    counter(a, 2.183, 0.986, 1.004, c, folded=True)
    bench(p, g)
    q = p.place((-2.337, -1.208, 0.0))
    q.tile((0.0, 0.0, 0.714), (2.193, 0.586, 0.107), c.counter, 0.061, 0.0 if p.collision else 0.014, 1)
    if p.collision:
        return
    press(a.place((0.472, 0.0, 1.001)), c)
    fruit(a.place((-0.524, -0.134, 1.003)), c, 0.91, 84, 5)
    for j in range(2):
        w = a.place((-0.767 + 0.353 * j, 0.206, 1.002))
        pail(w, 0.362, 0.112, c, jacket=c.accent if j else c.body)
    fruit(q.place((0.0, 0.0, 0.765)), c, 2.017, 119, 11)
    fruit_wall(p, c)
    # Lifted fruit nets on the aperture frame alternate with dry rungs.
    r = p.place((-2.377, g.frontage, 0.0))
    for j in range(5):
        x = (j - 2) * 0.367
        z = 2.113 + 0.143 * np.cos(j * 2.011)
        v = r.place((x, 0.0, z))
        v.rod((0.0, 0.0, 0.09), (0.0, 0.0, 3.096 - z), 0.016, c.pin, 6)
        bead(v, (0.0, 0.0, 0.0), 0.208, 0.319, c.heat if j % 2 else "wine", n=9)
        for k in range(6):
            t = np.linspace(0.0, pi, 8)
            v.place(yaw=60 * k).tube(point(0.112 * np.sin(t), 0.0, 0.169 * np.cos(t)), 0.011, c.pin, n=6)
        v.disc((0.0, 0.0, 0.159), 0.066, 0.068, c.shoe, n=8, b=0.0)
    r.rod((-1.138, 0.0, 3.067), (1.138, 0.0, 3.067), 0.041, c.shoe, 8)
    # Work light is restrained beneath the counter lip.
    q.block((0.0, -0.277, 0.733), (1.977, 0.066, 0.034), c.lamp)


def build(p, g):
    {"leaftea": tea, "rainfruit": fermentation}[g.family](p, g, METALS[g.family])
