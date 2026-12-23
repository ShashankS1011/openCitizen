"""Staggered horticultural drifts, seated planting and three lifted soil wells."""

from __future__ import annotations

from math import pi, sin, tau

import numpy as np

from ..nursery import charts
from ..nursery.branches import pick
from ..nursery.marsh import flat, Z


def rosette(tree, center, size, width=1.0, spikes=12):
    u = tree.u
    phase = u(0.0, tau)
    for i in range(spikes):
        age = (i + 0.52) / spikes
        a = phase + 2.4 * i
        d = flat(a)
        root = center + d * size * u(0.01, 0.18)
        knee = root + size * (d * u(0.025, 0.286) + Z * (0.494 - 0.173 * age))
        stem = tree.stem(root, knee, Z * 0.0039, 0.006, 0.003, 4, 4, "stalk")
        length = size * u(0.64, 0.912) * (0.722 + 0.385 * age)
        tree.blade(
            pick(stem, 0.971),
            a,
            length,
            width * length * u(0.294, 0.467),
            0.792 - 0.869 * age,
            u(0.74, 1.182),
            u(-0.364, 0.364),
            tree.rng.choice(charts.ORB),
            steps=6,
            roll=u(-0.24, 0.24),
            part="blade",
        )


def cluster(tree, center, length):
    u = tree.u
    phase = u(0.0, 2 * pi)
    for i in range(5):
        a = phase + i * 2.399
        end = center + length * (Z * u(0.51, 1.04) + flat(a) * u(0.17, 0.74))
        if tree.host.wood is not None:
            shoot = tree.branch(center, end, Z * 0.022, 0.011, 0.0038, 6, 5)
        else:
            shoot = tree.stem(center, end, Z * 0.022, 0.007, 0.0036, 6, 5, "stalk")
        tree.spray(shoot, a, length * 0.481, 0.339, pairs=4, colour=i % 2, broad=(i % 3 == 0))


# Soil-side roots keep their local coordinates. Bend only the tips
# past the last roots. This also preserves the three different soil
# levels in a terraced planter and the bare strip along each seat.
WELLS = {
    "civic": (1.459, 0.32, 0.742, 0.65),
    "atrium": (1.668, -0.194, 0.194, 0.75),
    "divider": (2.837, -0.298, 0.298, 0.917),
}


def fit(points, normals, low, high, limits, kind):
    x, front, back, z = WELLS[kind]
    scale = np.ones_like(points)
    moved = points.copy()
    for side, fixed, edge, target in (
        (-1, (-x, front, low[2]), low, limits[0]),
        (1, (x, back, z), high, limits[1]),
    ):
        for axis, anchor in enumerate(fixed):
            if side < 0 and axis == 2:
                continue
            mask = side * (points[:, axis] - anchor) > 0.0
            run = target[axis] - anchor
            ratio = (points[mask, axis] - anchor) / (edge[axis] - anchor)
            stretch = run / (run + ratio * (edge[axis] - target[axis]))
            moved[mask, axis] = anchor + (points[mask, axis] - anchor) * stretch
            scale[mask, axis] = stretch * stretch
    return moved, normals / scale


def garden(tree, kind):
    u = tree.u
    if kind == "divider":
        rows = ((-2.06, 0.67, 1.396, 7), (0.0, 0.91, 1.777, 9), (2.06, 0.75, 1.396, 7))
    elif kind == "civic":
        rows = ((0.0, 0.637, 2.715, 11),)
    else:
        rows = ((0.0, 0.745, 3.149, 13),)
    for x, z, run, n in rows:
        for i, station in enumerate(np.linspace(-run * 0.5, run * 0.5, n)):
            band = sin(i * 2.55 + 0.61 * tree.variant)
            y = (0.53 if kind == "civic" else 0.0) + band * (0.18 if kind == "divider" else 0.097)
            center = np.array([x + station, y, z - 0.018])
            tree.slot = tree.host.crowns[i % 2]
            if kind == "civic":
                cluster(tree, center, u(0.213, 0.406))
                rosette(tree, center + np.array([0.0, -0.111 * band, 0.0]), u(0.235, 0.323))
            elif kind == "atrium":
                rosette(tree, center, u(0.215, 0.304), 0.955, 16)
                if i % 2 == tree.variant:
                    cluster(tree, center, u(0.201, 0.291))
            else:
                tree.slot = tree.host.crowns[(i + 1) % 2]
                rosette(tree, center, u(0.361, 0.48))
                if i % 2 == tree.variant:
                    cluster(tree, center, u(0.327, 0.425))
                # Individual heads emerge from the actual raised soil levels.
                tree.slot = tree.host.crowns[2]
                for j in range(3):
                    axis = flat(i * 2.399 + j * 2.13)
                    at = center + axis * u(0.048, 0.18) + Z * (u(0.383, 0.657) + 0.035 * band)
                    tree.sun(at, center, u(0.047, 0.091), 13)
