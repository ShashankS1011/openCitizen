"""Cartography at street level. The map and the star finder are physical.

A tide chart cut in relief faces the selling edge of the table. A ring of
brass tabs on the inclined instrument matches the measuring arc on the roof.
"""

from __future__ import annotations

from math import pi
from random import Random

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_beacons.atelier import hoop, ringwall
from .benches import bench, counter, rack
from .joinery import METALS, bead
from .meridian import sphere


def volume(a, width, h, c, colour):
    """A real bound register with its spine towards the customer."""
    a.tile((0.0, 0.0, 0.5 * h), (width - 0.016, 0.178, h - 0.016), c.body, 0.006, 0.0, 1)
    for s in (-1.0, 1.0):
        a.block((s * (width - 0.011) * 0.5, 0.0, 0.5 * h), (0.011, 0.218, h), colour)
    a.tile((0.0, -0.097, h * 0.5), (width, 0.041, h), colour, 0.017, 0.0, 1)
    for z in (0.073 * h, 0.847 * h):
        a.block((0.0, -0.117, z), (width - 0.009, 0.014, 0.022), c.pin)


def bookcase(p, c, x, width, offset, count=3):
    q = p.place((x, 1.829, 0.0))
    rng = Random(offset)
    for side in (-1.0, 1.0):
        q.tile((0.5 * width * side, -0.119, 1.061), (0.086, 0.312, 2.101), c.shoe, 0.033, 0.009, 1)
    for i in range(count + 1):
        z = 2.171 - i * 0.517
        rack(q, width, 0.347, z, c, lamps=i == 0 or i == count)
        if i == 0:
            continue
        if (i + offset) % 4 == 0:
            # Chart tubes, secured by one hoop at each end.
            for k in (-1.0, 1.0):
                a = q.place((0.236 * width * k, -0.119, z + 0.139), pitch=90.0)
                a.disc((0.0, 0.0, 0.0), 0.132, 0.433 * width, c.counter, n=14, b=0.013)
                for s in (-1.0, 1.0):
                    a.disc((0.0, 0.0, 0.189 * width * s), 0.146, 0.042, c.pin, n=14)
            continue
        stack = round(width / 0.156)
        span = (width - 0.199) / stack
        for j in range(stack):
            h = rng.uniform(0.237, 0.425)
            q0 = q.place((span * (j - 0.5 * (stack - 1)), -0.164, z - 0.012))
            col = (c.accent, c.shoe, c.counter, c.lining, "wine")[rng.randrange(5)]
            volume(q0, span - 0.011, h, c, col)


def coastline(a, c):
    """A sequence of nested, swept terraces in an elliptical sounding bed."""
    r = np.linspace(0.0, 2 * pi, 37, endpoint=False)
    # Two contours displaced by an estuary, from broad shallow water
    # to small, steep ledges. The mouth looks out over the entry walk.
    a.pot(
        (0.0, 0.0, 0.0),
        [(-0.018, 0.949, 0.446), (0.071, 0.939, 0.439), (0.089, 0.913, 0.413)],
        [c.shoe, c.accent],
        32,
    )
    hoop(a, (0.0, 0.0, 0.086), 0.931, 0.437, 0.028, c.pin, n=32)
    for side in (-1.0, 1.0):
        q = a.place((0.346 * side, 0.072 * side, 0.079), yaw=side * 8, mirror=side < 0)
        base = 1.0 + 0.035 * np.sin(3 * r + side * 0.174) + 0.017 * np.cos(5 * r + side * 0.244)
        for j, coat in enumerate((c.lining, c.accent, c.body, c.shoe, c.pin)):
            k = 1.0 - 0.198 * j
            major = 0.367 * k
            minor = 0.227 * k
            x = major * np.cos(r) * base + 0.024 * j
            y = minor * np.sin(r) * base + 0.018 * j * side
            z = 0.052 * j
            grid = point(x, y, z)
            # Gentle swept contours leave both flat caps convex.
            q.loft([grid, grid + [0.0, 0.0, 0.069]], coat)
        q.rod((0.121, 0.0, 0.034), (0.121, 0.0, 0.421), 0.011, c.pin, 6)
        bead(q, (0.121, 0.0, 0.409), 0.049, 0.051, c.lamp2, n=9)
    w = path(
        (-0.102, -0.37, 0.097), (-0.113, -0.066, 0.109), (0.141, 0.179, 0.065), (0.114, 0.304, 0.119), n=13
    )
    a.tube(w, 0.013, c.lamp2, n=6)


def chart(a, c):
    a.tile((0.0, 0.0, 0.052), (1.036, 0.772, 0.12), c.shoe, 0.136, 0.019, 2)
    b = a.place((0.0, 0.0, 0.41), roll=51)
    ringwall(
        b,
        (0.0, 0.0, 0.0),
        [(0.492, -0.052), (0.629, -0.052), (0.647, 0.028), (0.612, 0.071), (0.517, 0.061)],
        [c.shoe, c.body, c.pin, c.lining, c.shoe],
        30,
    )
    b.disc((0.0, 0.0, 0.0), 0.526, 0.067, c.shoe, n=30)
    for i in range(4):
        r = 0.11 + i * 0.11
        hoop(b, (0.0, 0.0, 0.032), r, r, 0.012, c.pin if i else c.accent, n=26, lathe=6)
    for j in range(22):
        q = b.place(yaw=j * 360 / 22)
        q.block((0.0, 0.567, 0.061), (0.037, 0.112 if j % 2 else 0.074, 0.052), c.pin)
        if j % 4 == 0:
            q.rod((0.0, 0.0, 0.041), (0.0, 0.49, 0.041), 0.009, c.lamp, n=6)
    b.place(yaw=22).block((0.0, 0.094, 0.074), (0.027, 0.821, 0.046), c.pin)
    b.disc((0.0, 0.0, 0.072), 0.089, 0.167, c.body, n=12)
    for s in (-1.0, 1.0):
        a.brace((0.386 * s, 0.114, 0.04), (0.548 * s, 0.032, 0.457), 0.082, 0.147, c.pin, bevel=0.017)


def stacks(p, g, c):
    # Support through the broad wall. The free space in front of the
    # bench is kept clear even when the survey stops at the table corner.
    for i, x in enumerate((-4.201, -1.926, 0.376)):
        bookcase(p, c, x, 2.113, 321 + i * 7)
    bookcase(p, c, 2.417, 1.873, 169, 1)
    bookcase(p, c, 4.536, 1.774, 117)
    for x in (-5.491, -3.036, -0.731, 1.452, 3.512, 5.41):
        p.tile((x, 1.688, 1.192), (0.121, 0.297, 2.364), c.pin, 0.036, 0.011, 1)
        p.block((x, 1.531, 1.739), (0.053, 0.051, 1.147), c.lamp2)
    p.tile((-0.0, 1.685, 2.353), (10.918, 0.337, 0.129), c.counter, 0.04, 0.021, 2)
    for j in range(5):
        p.block((2.121 * (j - 2), 1.509, 2.353), (1.942, 0.047, 0.041), c.lamp)


def cabinet(p, g, c):
    """The instrument shelves step through the front window, never
    through the lot edge. A handwheel faces the reading bench."""
    a = p.place((4.544, 0.297, 0.0), yaw=-21)
    a.pot(
        (0.0, 0.0, 0.0),
        [(0.028, 0.654), (0.147, 0.663), (0.26, 0.43), (0.701, 0.374), (0.811, 0.607), (0.947, 0.676)],
        c.shoe if p.collision else [c.shoe, c.pin, c.body, c.lining, c.pin],
        n=14,
    )
    if p.collision:
        a.place((0.0, 0.0, 1.391), roll=51).disc((0.0, 0.0, 0.0), 0.643, 0.116, c.shoe, 18, 0.0)
        q = p.place((3.818, g.frontage, 1.839), roll=90.0)
        ringwall(
            q, (0.0, 0.0, 0.0), [(1.056, -0.059), (1.253, -0.059), (1.253, 0.059), (1.056, 0.059)], c.pin, 22
        )
        q.rod((0.0, -1.516, 0.0), (0.0, -1.147, 0.0), 0.092, c.shoe, 6)
        return
    a.disc((0.0, 0.0, 0.939), 0.693, 0.107, c.shoe, n=24)
    chart(a.place((0.0, 0.0, 0.981)), c)
    for j in range(12):
        q = a.place(yaw=j * 30.0)
        q.brace((0.413, 0.0, 0.177), (0.386, 0.0, 0.728), 0.054, 0.099, c.counter, bevel=0.0)
        q.block((0.659, 0.0, 0.941), (0.083, 0.091, 0.069), c.pin)
    # Daymark dials in open brackets, with real air between the rings.
    q = p.place((3.818, g.frontage, 1.839), roll=90.0)
    hoop(q, (0.0, 0.0, 0.0), 1.198, 1.198, 0.081, c.shoe, n=34)
    hoop(q, (0.0, 0.0, 0.0), 1.079, 1.079, 0.036, c.pin, n=34)
    for j in range(18):
        q.place(yaw=20 * j).block((0.0, 1.108, 0.0), (0.056, 0.237, 0.124), c.pin)
    for s in (-1.0, 1.0):
        q.brace((1.158 * s, 0.0, 0.0), (1.952 * s, 0.0, 0.0), 0.066, 0.109, c.shoe, bevel=0.0)
        q.brace((0.0, 1.178 * s, 0.0), (0.0, 1.553 * s, 0.0), 0.089, 0.098, c.shoe, bevel=0.0)
    q.place(yaw=42.0).rod((0.0, -1.091, 0.0), (0.0, 1.091, 0.0), 0.03, c.pin, 8)
    sphere(q, 0.236, c, small=True)


def build(p, g):
    c = METALS[g.family]
    desk = p.place((-3.291, 0.087, 0.0))
    counter(desk, 3.293, 1.169, 0.972, c)
    bench(p, g)
    cabinet(p, g, c)
    if p.collision:
        return
    stacks(p, g, c)
    coastline(desk.place((-0.148, 0.0, 0.971)), c)
    for j in range(3):
        q = desk.place((1.181, 0.0, 0.968 + 0.096 * j), yaw=j * 6.7 - 14)
        q.tile((0.0, 0.0, 0.032), (0.497, 0.759, 0.088), c.body, 0.041, 0.007, 1)
        q.tile((0.0, 0.0, 0.075), (0.538, 0.781, 0.033), c.shoe if j % 2 else c.lining, 0.023, 0.0, 1)
    for j in range(3):
        a = desk.place((-1.294 + 0.189 * j - 0.148, 0.0, 1.043), roll=90.0)
        a.disc((0.0, 0.0, 0.0), 0.083, 0.887, c.body, 14)
        for s in (-1.0, 1.0):
            a.disc((0.0, 0.0, 0.267 * s), 0.092, 0.043, c.pin, n=12)
    # Two successive hanging guide bars follow the upper instrument.
    q = p.place((-3.246, g.frontage, 0.0))
    for j in range(2):
        v = np.linspace(-1.0, 1.0, 20)
        line = point(1.882 * v, 0.0, 2.422 + 0.446 * v * v - 0.21 * j)
        q.tube(line, 0.044, c.pin if j else c.shoe, n=7)
        for t in (2, 6, 13, 17):
            q.rod(line[t], line[t] + [0.0, 0.0, 0.623 + 0.133 * j], 0.02, c.shoe, n=6)
    for i in range(7):
        a = q.place((0.446 * (i - 3), 0.0, 2.327 + 0.317 * ((i - 3) / 3) ** 2), roll=90.0)
        a.disc((0.0, 0.0, 0.0), 0.114, 0.095, c.pin, n=12)
        a.disc((0.0, 0.0, 0.056), 0.083, 0.081, c.lamp2 if i == 3 else c.accent, n=12)
