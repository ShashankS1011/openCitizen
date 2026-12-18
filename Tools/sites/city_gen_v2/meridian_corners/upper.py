"""Stepped rooms above a party wall with two public street elevations.

All charts lie on the three outward-looking faces. Both rear faces carry
services. The cap return can meet adjacent roofs along either party line.
"""

from __future__ import annotations

from math import ceil

import numpy as np

from ..meridian_beacons.atelier import BLINDS, bench, collar, ledge, louvers, window
from ..meridian_frontage.joinery import fit
from .corner import plan

ROOMS = {
    "optician": (0, 4, 15, 8, 6, 13, 3, 9, 5),
    "tea": (9, 1, 12, 2, 11, 4, 15, 7, 10),
    "observatory": (3, 5, 4, 14, 0, 9, 6, 8, 1, 10, 13, 11),
    "sailhouse": (13, 8, 0, 4, 6, 15, 11, 9, 3, 5),
}

# Setback and width cut from each side at the junction, bottom upwards.
SECTIONS = {
    "optician": ((0.508, 1.327), (0.713, 1.543)),
    "tea": ((0.861, 1.257), (0.722, 1.617), (1.023, 1.304)),
    "observatory": ((0.713, 2.844), (0.568, 2.749), (0.811, 2.371), (1.333, 1.951)),
    "sailhouse": ((0.481, 1.787), (0.953, 1.648), (0.659, 1.196)),
}


def ring(g, index):
    inset, cut = SECTIONS[g.family][index]
    return plan(g.a - inset, cut, g.a - 0.234)


def returns(q, g, c, w, z, top, j, i):
    """Service-side reveals in the narrow joint between the houses."""
    h = top - z
    mid = 0.5 * (top + z)
    n = 3 if g.small else 5
    pitch = (w - 0.226) / n
    for a, x in enumerate(np.linspace((1.0 - n) * pitch * 0.5, (n - 1.0) * pitch * 0.5, n)):
        b = q.place((x, -0.012, mid))
        b.front().tile((0.0, 0.0, 0.0), (pitch - 0.069, h - 0.467, 0.086), c.lining, 0.072, 0.017, 1)
        if (i + j + a) % 4 == 1:
            k = max(3, int(0.664 * pitch / 0.156))
            b.block((0.0, -0.031, 0.0), (0.719 * pitch, 0.146, 1.281), c.shoe)
            for pos in np.linspace(-0.267 * pitch, 0.267 * pitch, k):
                b.block((pos, -0.107, 0.0), (0.061, 0.091, 1.218), c.pin)
        else:
            b.block((0.0, -0.082, 0.0), (0.129, 0.127, h - 0.539), c.shoe)
            b.block((0.0, -0.141, 0.071), (0.049, 0.035, 0.387), c.body)


def floor(p, g, c, i):
    z, top = g.levels[i : i + 2]
    wall = ring(g, i)
    p.polygon(wall, z - 0.081, top - 0.181, c.shoe)
    if p.collision:
        collar(p, wall, top, 0.368, 0.16, c.body)
        return
    collar(p, wall, z + 0.194, 0.246, 0.117, c.body)
    collar(p, wall, z + 0.141, 0.081, 0.132, c.pin)
    ledge(
        p,
        wall,
        [
            (top - 0.427, 0.008),
            (top - 0.322, 0.137),
            (top - 0.214, 0.169),
            (top - 0.147, 0.178),
            (top - 0.097, 0.126),
            (top, 0.098),
        ],
        [c.lining, c.body, c.pin, c.shoe, c.heat],
    )
    for j, q, w in bench(p, wall):
        if j > 2:
            returns(q, g, c, w, z, top, j, i)
            continue
        # The room behind the corner bay is on the same collision plane
        # as the flanking walls. Lower revolving equipment gets a plenum.
        low = z + (0.329 if g.family != "tea" else 0.451)
        high = top - (0.646 if g.family == "observatory" else 0.531)
        mid = 0.5 * (low + high)
        if j == 1 and ((g.family == "optician" and i == 0) or (g.family == "sailhouse" and i == 1)):
            louvers(q, w - 0.152, mid, high - low, c.body, c.pin)
            continue
        n = max(1, ceil(w / 2.673))
        pitch = w / n
        for k in range(n):
            x = (k + 0.5 - 0.5 * n) * pitch
            a = q.place((x, 0.0, 0.0))
            choice = 7 * i + 3 * j + 11 * k
            rooms = ROOMS[g.family]
            style = (0, 2, 1, 0, 3, 0, 0, 1)[choice % 8]
            window(
                a,
                0.0,
                mid,
                pitch - 0.139,
                high - low,
                rooms[choice % len(rooms)],
                BLINDS[choice % len(BLINDS)],
                c.shoe,
                c.pin,
                style,
            )
            a.tile((0.0, -0.104, low - 0.066), (pitch - 0.096, 0.314, 0.084), c.body, 0.035, 0.009, 1)
            if g.family == "observatory" and i == 0:
                a.block((0.0, -0.174, high + 0.067), (pitch - 0.068, 0.431, 0.102), c.pin)
            if (choice + i) % 3 == 0:
                a.block((0.132 * pitch, -0.249, low - 0.071), (0.331 * pitch, 0.072, 0.043), c.lamp2)
        for k in range(n + 1):
            x = pitch * (k - n * 0.5)
            if k == 0:
                x += 0.069
            if k == n:
                x -= 0.069
            a = q.place((x, -0.086, 0.0))
            a.tile((0.0, -0.014, mid), (0.143, 0.184, high - low + 0.432), c.body, 0.035, 0.017, 2)
            if k in (0, n) and g.family in ("optician", "observatory"):
                a.tile((0.0, -0.096, mid), (0.071, 0.069, 0.833 * (high - low)), c.pin, 0.023, 0.007)
                fit(a, (0.0, -0.117, mid + 0.26), 0.037, c.heat)


def build(p, g, c):
    for j in range(len(g.levels) - 1):
        floor(p, g, c, j)
