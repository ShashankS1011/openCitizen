"""Public returns. The corner pillar belongs to both storefronts."""

from __future__ import annotations

from math import pi, sqrt

import numpy as np

from ..meridian_frontage.joinery import fit, fold
from .corner import cut, diagonal, reveal


def crown(p, g, c, x0, x1, start, *, entry=False, corner=False):
    # Follow the corner ornament into the two-sided soffit. Different
    # spans have independent arches, never a thin mask across a doorway.
    t = np.linspace(-1.0, 1.0, 15 if p.collision else 23)
    if g.family == "sailhouse":
        t = np.array([-1.0, -0.861, -0.574, 0.523, 0.741, 0.893, 1.0])
        s = np.array([0.0, 0.48, 0.836, 1.0, 0.838, 0.665, 0.017])
    elif g.family == "optician":
        t = np.array([-1.0, -0.91, -0.81, -0.52, -0.18, 0.18, 0.52, 0.81, 0.91, 1.0])
        s = np.array([0.0, 0.417, 0.539, 0.852, 1.0, 1.0, 0.852, 0.539, 0.417, 0.0])
    elif g.family == "tea":
        s = (1.0 - t * t) ** 0.714 * (0.692 + 0.287 * (1.0 - np.cos(3 * pi * t)) * 0.5)
    else:
        s = (1.0 - t * t) ** 0.576
    x = x0 + (1.0 + t) * 0.5 * (x1 - x0)
    z = start + s * (g.landing - start - 0.837)
    top = g.landing - 0.289
    if p.collision:
        fold(p, x, z, top, -0.118, 0.115, c.shoe)
        return
    fold(p, x, z + 0.088, top, -0.091, 0.111, c.body, c.lining, c.shoe)
    fold(p, x, z, z + 0.124, -0.142, 0.145, c.shoe, c.shoe, c.pin)
    for sign in (-1.0, 1.0):
        q = p.place((0.0, 0.0, 0.0))
        lip = -0.164 if sign < 0 else 0.17
        fold(q, x, z + 0.07, z + 0.144, lip - 0.043, lip + 0.022, c.pin)
        if entry or corner:
            fold(q, x, z + 0.022, z + 0.064, lip - 0.018, lip + 0.053, c.lamp)
    if entry:
        fold(p, x, z + 0.134, z + 0.237, -0.118, -0.057, c.heat)
        for u in (-1.0, 1.0):
            p.rod(
                (0.43 * u * (x1 - x0), -0.066, start + 0.385),
                (0.43 * u * (x1 - x0), -0.189, start + 0.385),
                0.061,
                c.pin,
                n=8,
            )


def post(p, g, c, *, entrance=False):
    full = g.landing - 0.295
    radius = 0.151 if entrance else 0.216
    if p.collision:
        p.tile((0.0, 0.0, 0.5 * full), (radius * 2, radius * 2.024, full), c.shoe, 0.067, 0.0, 1)
        return
    # The narrowest part is near the visitor's shoulder. The bell at
    # the top bears directly against the arch's rising offset.
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (0.0, radius),
            (0.296, radius),
            (0.392, radius * 0.937),
            (0.486, radius * 0.796),
            (2.242, radius * 0.774),
            (2.518, radius),
            (full - 0.328, radius * 1.075),
            (full, radius * 1.061),
        ],
        [c.shoe, c.pin, c.lining, c.body, c.shoe, c.body, c.pin],
        n=12 if g.family in ("tea", "observatory") else 8,
        smooth=g.family != "sailhouse",
    )
    for h in (0.346, 0.529, 2.217, full - 0.78):
        p.disc((0.0, 0.0, h), radius * 1.084, 0.096, c.pin, 10, 0.011)
    count = 6 if g.family != "sailhouse" else 4
    for k in range(count):
        q = p.place(yaw=360 * k / count)
        r = 0.762 * radius
        q.tile((0.0, -r, 1.307), (0.071, 0.077, 1.746), c.lining, 0.024, 0.011)
        length = 1.283 if not entrance else 0.834
        q.block((0.0, -r - 0.033, 1.547), (0.037, 0.031, length), c.lamp2 if k % 3 == 0 else c.pin)
        if k == 0:
            q.tile((0.0, -r - 0.066, 0.857), (0.131, 0.064, 0.233), c.shoe, 0.031, 0.012)
            fit(q, (0.0, -r - 0.091, 0.857), 0.051, c.pin, edge=c.lamp)


def bottom(p, g, c, x0, x1, top, *, front=True):
    width = x1 - x0
    b = p.place(((x0 + x1) * 0.5, 0.0, 0.0))
    if p.collision:
        b.block((0.0, 0.0, 0.5 * top), (width, 0.276, top), c.body)
        return
    b.block((0.0, 0.0, top * 0.5 - 0.032), (width, 0.228, top - 0.064), c.lining)
    b.tile((0.0, 0.0, top - 0.054), (width + 0.074, 0.388, 0.108), c.pin, 0.047, 0.019)
    b.tile((0.0, 0.0, 0.137), (width + 0.059, 0.283, 0.231), c.shoe, 0.046, 0.018)
    b.block((0.0, -0.13, 0.177), (width, 0.051, 0.061), c.pin)
    if top < 0.511:
        return
    b.block((0.0, 0.104, top - 0.148), (width, 0.086, 0.127), c.shoe)
    b.block((0.0, 0.15, top - 0.167), (width - 0.122, 0.061, 0.048), c.lamp2)
    # The fins are sized per visible opening, clipped between the two
    # column beads rather than tiling across a doorway.
    count = max(2, int((width - 0.227) / 0.164))
    for j, x in enumerate(np.linspace(0.171 - width * 0.5, width * 0.5 - 0.171, count)):
        h = top - 0.336
        a = b.place((x, -0.114, 0.212 + h * 0.5))
        y = 0.038 if j % 2 else -0.022
        if g.family == "sailhouse":
            a.brace((y, 0.0, -h * 0.52), (-y, 0.0, h * 0.52), 0.066, 0.087, c.body, bevel=0.006)
        else:
            a.tile(
                (0.0, -0.021, 0.0),
                (0.084, 0.112, h + 0.043),
                c.pin if j % 5 == 2 else c.body,
                0.027,
                0.008,
                1,
            )


def street(p, g, c, second):
    jamb = 0.5 * g.door + 0.164
    end = g.wall - cut(g)
    low = -g.a + 0.244
    door_z = 2.596 if g.small else 2.841
    crown(p, g, c, -jamb, jamb, door_z, entry=True)
    for s in (-1.0, 1.0):
        post(p.place((s * jamb, 0.0, 0.0)), g, c, entrance=True)
    post(p.place((end, 0.0, 0.0)), g, c)
    post(p.place((low, 0.018, 0.0)), g, c)
    # Outside openings on the chamfer are shallower than the workbench
    # displays. Counter returns, lamps and products all fit in this bay.
    for i, (a, b) in enumerate(((low, -jamb), (jamb, end))):
        upper = 2.286 if g.small else 2.643
        h = 0.772 if i == 0 else 0.844
        if g.family == "observatory":
            h = 0.609 if i else 0.734
        if g.family == "tea":
            h = 0.654 if i else 0.922
        if second and not i:
            h += 0.089
        bottom(p, g, c, a, b, h)
        crown(p, g, c, a, b, upper)
        if b - a > 2.49:
            # Split broad display openings on the larger establishments.
            x = 0.541 * a + 0.459 * b
            q = p.place((x, 0.0, h))
            q.block((0.0, 0.0, 1.16), (0.11, 0.176, 2.441), c.shoe)
            if not p.collision:
                q.block((0.0, -0.082, 1.177), (0.069, 0.043, 2.39), c.pin)
                q.block((0.0, -0.107, 1.34), (0.041, 0.036, 0.472), c.lamp)
        if not p.collision:
            for x in (a + 0.128, b - 0.128):
                q = p.place((x, 0.0, h))
                q.block((0.0, 0.0, (upper - h) * 0.5), (0.077, 0.166, upper - h + 0.176), c.shoe)
                q.block((0.0, -0.088, 0.414), (0.053, 0.031, 0.731), c.pin)


def build(p, g, c):
    for i, wall in enumerate(reveal(p, g.wall)):
        street(wall, g, c, bool(i))
    w = sqrt(2) * cut(g)
    a = diagonal(p, g)
    z = g.landing - 0.197
    a.block((0.0, 0.0, z * 0.5), (w, 0.216, z), c.shoe)
    if p.collision:
        return
    a.tile((0.0, -0.06, 0.308), (w + 0.024, 0.246, 0.57), c.body, 0.082, 0.023)
    a.block((0.0, -0.131, 0.601), (w + 0.029, 0.138, 0.097), c.pin)
    a.front(0.0, -0.112, 1.636).tile((0.0, 0.0, 0.0), (w - 0.139, 1.994, 0.099), c.lining, 0.124, 0.019)
    for k in (-1.0, 1.0):
        q = a.place((k * (w * 0.5 - 0.106), -0.141, 0.0))
        q.rod((0.0, 0.0, 0.47), (0.0, 0.0, z - 0.136), 0.066, c.pin, 10)
        q.block((0.0, -0.047, 1.481), (0.042, 0.053, 1.523), c.lamp)
        t = 0.107 if g.small else 0.362
        q.brace((0.0, 0.0, 2.517), (-k * t, 0.0, 2.776), 0.121, 0.146, c.body, bevel=0.012)
    crown(a, g, c, -w * 0.5, w * 0.5, 2.576, corner=True)
    a.block((0.0, 0.107, 1.531), (w - 0.127, 0.169, 2.784), c.lining)
