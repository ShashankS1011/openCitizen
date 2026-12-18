"""Sealed workrooms over the public shops.

The 51 mm depth from the Windward panes to the wall is measured along
the perpendicular to each polygon edge, including the raked corner rooms.
No coloured chart, slab or solid backing reaches down into a doorway.
"""

from __future__ import annotations

from math import ceil

import numpy as np

from ..kharis_windworks.clay import point
from ..meridian_beacons.atelier import bench, collar, ledge, louvers, window
from ..meridian_conservatory.casting import edge
from .joinery import METALS, fit

ROOMS = {
    "tideglaze": (13, 14, 11, 8, 10),
    "saltstill": (0, 8, 13, 6, 14),
    "leaftea": (11, 9, 2, 1, 9, 15),
    "rainfruit": (2, 9, 7, 8, 13),
    "chartroom": (3, 5, 4, 15, 1, 14),
    "loftworks": (7, 6, 8, 7, 13, 0),
    "clockwork": (14, 10, 0, 4, 8),
    "ropeyard": (7, 12, 1, 11, 13),
    "seedbank": (9, 2, 13, 8, 0),
    "soundings": (10, 0, 5, 14, 8),
}


def shoulders(width, depth, cut):
    """Curved shoulders with four long, planar axes of glazing."""
    a = width * 0.5
    b = depth * 0.5
    if isinstance(cut, (tuple, list)):
        right, left = cut
    else:
        right = left = cut
    return np.array(
        [
            [-a + left, -b],
            [a - right, -b],
            [a, -b + right],
            [a, b - right],
            [a - right, b],
            [-a + left, b],
            [-a, b - left],
            [-a, -b + left],
        ]
    )


def sill(q, width, z, c, shape):
    """Scupper or a folded visor, with a lip and individual supports."""
    if width < 1.14:
        return
    t = np.linspace(-1, 1, 11)
    h = 1.0 - t * t
    rise = 0.047 * h if shape == 0 else 0.101 * h if shape == 1 else 0.051 * t
    outside = point((0.5 * width - 0.039) * t, -0.124 - 0.159 * h, z + rise)
    root = point((0.5 * width - 0.047) * t, 0.031, z + 0.032)
    top = np.stack([outside, root])
    q.ribbon(top, top - [0.0, 0.0, 0.068], c.body, c.shoe, c.pin)
    q.tube(outside - [0.0, 0.0, 0.031], 0.036, c.pin, n=6)
    for s in (-1.0, 1.0):
        x = width * 0.31 * s
        q.brace((x, 0.0, z - 0.187), (x, -0.178, z - 0.021), 0.063, 0.051, c.shoe, bevel=0.0)


def room(p, g, ring, z, top, index=0, *, lip=0.149, hidden=(), visor=False, decor=()):
    c = METALS[g.family]
    rooms = ROOMS[g.family]
    p.polygon(ring, z - 0.087, top - 0.204, c.shoe)
    if p.collision:
        collar(p, ring, top, 0.266, lip, c.body)
        return
    collar(p, ring, z + 0.202, 0.229, 0.091, c.body)
    collar(p, ring, z + 0.118, 0.044, 0.111, c.pin)
    ledge(
        p,
        ring,
        [
            (top - 0.34, 0.018),
            (top - 0.259, lip * 0.628),
            (top - 0.217, lip),
            (top - 0.117, lip),
            (top - 0.094, lip - 0.019),
            (top, lip - 0.062),
        ],
        [c.lining, c.shoe, c.pin, c.heat, c.body],
    )
    z1 = z + 0.271
    z2 = top - 0.469
    mid = 0.5 * (z1 + z2)
    for j, q, width in bench(p, ring):
        if j in hidden or width < 0.741:
            if j not in hidden and width > 0.293:
                q.tile((0.0, -0.009, mid), (width - 0.054, 0.086, z2 - z1 + 0.134), c.body, 0.028, 0.008, 1)
                q.block((0.0, -0.057, mid), (0.057, 0.048, z2 - z1 - 0.143), c.pin)
                if j % 3 == 0:
                    q.block((0.0, -0.074, mid + 0.132), (0.026, 0.039, 0.597), c.lamp2)
            continue
        if j in decor:
            louvers(q, width - 0.052, mid, z2 - z1, c.lining, c.pin)
            continue
        count = max(1, ceil(width / 3.268))
        w = width / count
        for i in range(count):
            at = (i - 0.5 * (count - 1)) * w
            slot = j + 3 * index + i * 7
            chart = rooms[slot % len(rooms)]
            blind = (0, 0, 2, 0, 3, 1, 0, 1, 2, 0, 1, 1, 3)[slot % 13]
            style = (1, 0, 3, 2, 2, 1, 0, 3)[slot % 8] if w > 1.63 else 0
            window(q, at, mid, w - 0.087, z2 - z1, chart, blind, c.shoe, c.pin, style)
            if w > 1.84:
                for s in (-1.0, 1.0):
                    root = at + s * (w * 0.5 - 0.127)
                    q.tile((root, -0.045, z1 + 0.13), (0.136, 0.159, 0.37), c.body, 0.013, 0.005, 1)
                    fit(q, (root, -0.109, z1 + 0.215), 0.042, c.pin)
            if visor:
                sill(q.place((at, 0.0, 0.0)), w, z2 - 0.192, c, (j + i) % 3)


def vent(q, w, d, c, *, slots=7):
    """Top-facing louvre, flush in the returning deck flange."""
    q.tile((0.0, 0.0, 0.023), (w, d, 0.107), c.shoe, 0.077, 0.011, 1)
    if q.collision:
        return
    for k in np.linspace(-0.381 * d, 0.381 * d, slots):
        q.place((0.0, k, 0.084), roll=-19.0).block(
            (0.0, 0.0, 0.0), (w - 0.078, 0.701 * d / slots, 0.047), c.pin
        )
    for s in (-1.0, 1.0):
        q.block((s * (w * 0.5 - 0.036), 0.0, 0.084), (0.044, d - 0.045, 0.106), c.body)


def trough(p, line, c, *, r=0.227):
    """Cast planting channel following the provided horizontal axis."""
    from ..meridian_conservatory.casting import sweep

    sec = (
        np.array(
            [
                [-0.791, -0.659],
                [0.61, -0.659],
                [0.986, -0.387],
                [1.0, 0.586],
                [0.821, 0.816],
                [-0.781, 0.816],
                [-1.0, 0.651],
                [-1.0, -0.461],
            ]
        )
        * r
    )
    p.loft(sweep(line, sec), c.body, smooth=False)
    if p.collision:
        return
    p.loft(sweep(line + [0.0, 0.0, 0.772 * r], edge(1.609 * r, 0.27 * r, 0.038 * r)), "shadow", smooth=False)
    for side in (-1.0, 1.0):
        pos = sweep(line, np.array([[r * side * 0.983, r * 0.449]]))[:, 0]
        p.tube(pos, 0.041, c.pin, n=6)


def colonnade(p, line, r, c, *, hand=True):
    """A continuous rolled handrail with feet at alternating stations."""
    h = 1.096 if hand else 0.711
    top = line + [0.0, 0.0, h]
    p.tube(top, r, c.pin, 8)
    for i in range(0, len(line), 2):
        p.rod(line[i] - [0.0, 0.0, 0.083], top[i], r * 0.906, c.shoe, 7)
    if p.collision:
        return
    p.tube(line + [0.0, 0.0, 0.418 * h], r * 0.609, c.lining, 7)
    for i in range(0, len(line), 2):
        p.disc(top[i], 1.682 * r, 2.321 * r, c.body, 8, 0.0)


def panel(p, root, tip, c, *, n=6, depth=0.108):
    """A full-depth extension from the edge of a floor, with a pair
    of underside braces. Lines run from left to right facing outward."""
    v = np.linspace(0.0, 1.0, n)[:, None, None]
    face = (1.0 - v) * np.asarray(tip) + v * np.asarray(root)
    p.ribbon(face, face - [0.0, 0.0, depth], c.counter, c.lining, c.shoe)
    if p.collision:
        return
    p.tube(np.asarray(tip) - [0.0, 0.0, depth * 0.5], 0.619 * depth, c.pin, n=7)
    for i in (1, -2):
        p.brace(root[i] - [0.0, 0.0, 0.416], tip[i] - [0.0, 0.0, 0.071], 0.111, 0.136, c.shoe, bevel=0.011)
