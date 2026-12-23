"""Tensioned sailcloth, gill-like solar shutters, and a swept double keel."""

from __future__ import annotations

from itertools import pairwise
from math import cos, pi, sin

import numpy as np

from Tools.sites.city_gen_v2.harbour.metal import bend, skin


NODES = (-1.0, -0.89, -0.66, -0.36, 0.0, 0.36, 0.66, 0.89, 1.0)
X, Y = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)


def point(u, v):
    """From head to tail along the ridge, then from the ridge to either eave."""
    t = abs(v)
    spine = 7.16 - 0.11 * u * u - 0.67 * u**6
    edge = 6.31 - 0.226 * sin(pi * u) ** 2 + 0.734 * u**6
    # In plan each rib bends towards the end of the roof, as on a broad leaf.
    x = 5.685 * u + 0.588 * sin(pi * u) * v * v
    y = v * (2.691 + 0.074 * cos(2.0 * pi * u) - 0.16 * u**10)
    height = spine + (edge - spine) * t * t - 0.114 * sin(pi * t)
    return np.array([x, y, height])


def sail(m, a, b, cloth):
    """A rolled, cut-back hem is higher than the belly of the cloth."""

    def knot(q, v):
        t = sin(pi * q)
        p = point(a + (b - a) * q, -v)
        p[1] += t * (0.035 + 0.197 * v**3)
        p[2] -= 0.146 * t * sin(pi * (v - 0.054) / 0.964)
        return p

    grid = [[knot(q, v) for q in np.linspace(0.012, 0.988, 7)] for v in np.linspace(0.977, 0.042, 8)]
    skin(m, grid, 0.031, cloth)
    # The binding folds around the lower edge, so the underside seen at
    # the counter is as deliberate as the surface seen from across the bay.
    hem = np.array(grid[0])
    bend(m, hem - [0.0, 0.0, 0.011], 0.081, 0.063, m.blue, along=Y)
    bend(m, hem - [0.0, 0.033, 0.04], 0.031, 0.029, m.brass, along=Y)
    for q in (0.25, 0.75):
        run = [knot(q, v) - [0.0, 0.0, 0.039] for v in np.linspace(0.967, 0.055, 7)]
        bend(m, run, 0.023, 0.027, m.steel, along=X)


def shutters(m, a, b):
    """Dark photovoltaic leaves in a bronze frame, with real slots for sun."""
    # Both pivot ends meet a continuous support. Leave the lip of each
    # shutter fractionally above its neighbour rather than closing the gap.
    for v in (0.094, 0.939):
        rail = [point(u, -v) - [0.0, 0.0, 0.057] for u in np.linspace(a, b, 6)]
        bend(m, rail, 0.103, 0.159, m.slate, along=Y)
    for j in range(6):
        u = a + (b - a) * (j + 0.5) / 6.0
        step = (b - a) / 6.0
        rows = []
        band = []
        for v in np.linspace(0.945, 0.083, 7):
            left = point(u - 0.437 * step, -v)
            right = point(u + 0.437 * step, -v)
            lift = np.array([0.0, 0.0, 0.044 - 0.018 * v])
            rows.append([left - lift, right + lift])
            band.append(right + lift)
        skin(m, rows, 0.036, m.darkport)
        bend(m, band, 0.031, 0.049, m.bronze, along=X)
        m.beam(rows[2][0], rows[2][1], 0.024, m.blue)


def eave(m):
    p = np.array([point(u, -1.0) for u in np.linspace(-1.0, 1.0, 33)])
    bend(m, p - [0.0, 0.0, 0.113], 0.177, 0.286, m.graphite, along=Y)
    bend(m, p - [0.0, 0.063, 0.064], 0.129, 0.192, m.hull, along=Y)
    bend(m, p - [0.0, 0.031, 0.196], 0.155, 0.041, m.brass, along=Y)
    bend(m, p - [0.0, 0.061, 0.249], 0.083, 0.031, m.warm, along=Y)
    # A second, lower bow ties both shoulders to the middle clevis.
    # Leave the narrow crescent between the two sweeps open to the sky.
    datum = np.linspace(-0.356, 0.356, 19)
    a = np.array([point(u, -1.0) for u in datum])
    arch = a.copy()
    arch[:, 2] -= 0.172 + 0.321 * (1.0 - (datum / 0.356) ** 2) ** 1.3
    arch[:, 1] -= 0.018
    bend(m, arch, 0.086, 0.079, m.bronze, along=Y)
    for j in (4, 9, 14):
        m.beam(a[j] - [0.0, 0.0, 0.193], arch[j], 0.038, m.steel, n=6)
    # Below the continuous eave, fine bronze tension rods pass through
    # clevis pins where each projecting rib reaches the lower spar.
    for u in NODES:
        a = point(u, -1.0)
        p = m.elevation(*a)
        p.box(0.0, -0.076, 0.002, 0.163, 0.384, 0.298, m.slate, cut=0.038)
        p.drum(0.0, -0.114, 0.154, 0.061, 0.061, 0.053, m.brass, 10)


def ridge(m):
    x = np.linspace(-1.0, 1.0, 27)
    axis = np.array([point(u, 0.0) for u in x])
    width = 0.217 + 0.31 * (1.0 - x * x)
    bend(m, axis - [0.0, 0.0, 0.128], width, 0.467, m.graphite, along=Y)
    bend(m, axis + [0.0, 0.0, 0.12], width + 0.089, 0.139, m.hull, along=Y)
    bend(m, axis + [0.0, 0.0, 0.201], width * 0.72, 0.06, m.blue, along=Y)
    for u in (-0.67, -0.38, 0.0, 0.38, 0.67):
        a = point(u, 0.0) + [0.0, 0.0, 0.226]
        m.box(*a, 0.081, 0.471 - 0.26 * u * u, 0.047, m.brass, cut=0.022)
    for side in (-1.0, 1.0):
        p = axis.copy()
        p[:, 1] = side * width * 0.5
        bend(m, p + [0.0, 0.0, 0.061], 0.073, 0.077, m.bronze, along=Y)
        p[:, 1] *= 0.662
        bend(m, p - [0.0, 0.0, 0.361], 0.062, 0.036, m.jade, along=Y)
    # Petal-shaped reading lights cast into the keel. No dynamic light actors.
    for u in (-0.48, 0.0, 0.48):
        p = m.moved(*point(u, 0.0))
        p.drum(0.0, 0.0, -0.373, 0.624, 0.265, 0.156, m.slate, 16)
        p.drum(0.0, 0.0, -0.456, 0.586, 0.233, 0.052, m.brass, 16)
        p.drum(0.0, 0.0, -0.482, 0.484, 0.17, 0.05, m.warm, 16)
        for x in (-0.23, 0.0, 0.23):
            p.box(x, 0.0, -0.5, 0.039, 0.345, 0.039, m.graphite)


def build(m):
    for side in (m, m.moved(yaw=180.0)):
        eave(side)
        for i, (a, b) in enumerate(pairwise(NODES)):
            if i in (1, 6):
                shutters(side, a, b)
            else:
                sail(side, a, b, m.linen if i not in (0, 7) else m.blue)
    for i, u in enumerate(NODES):
        rail = np.array([point(u, v) for v in np.linspace(-1.0, 1.0, 17)])
        width = 0.172 if i in (0, 4, 8) else 0.127
        bend(m, rail - [0.0, 0.0, 0.102], width, 0.28, m.slate, along=X)
        bend(m, rail + [0.0, 0.0, 0.038], width + 0.065, 0.083, m.hull, along=X)
        bend(m, rail - [0.0, 0.0, 0.239], width + 0.061, 0.044, m.bronze, along=X)
        if i % 2:
            bend(m, rail - [0.0, 0.0, 0.26], 0.053, 0.029, m.warm, along=X)
    ridge(m)
    # A coarse two-sided structural proxy follows the rise and section.
    # It has no caps down to grade and never closes the dining space.
    shell = [[point(u, v) + [0.0, 0.0, 0.062] for u in NODES] for v in np.linspace(-1.0, 1.0, 9)]
    skin(m, shell, 0.284, -1, True)
