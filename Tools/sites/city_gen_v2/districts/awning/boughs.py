"""Fluted foot castings and branching ribs that carry the two roof edges."""

from __future__ import annotations

from math import cos, sin

import numpy as np

from Tools.sites.city_gen_v2.harbour.metal import bend
from Tools.sites.city_gen_v2.nightlane.metal import cubic
from .canopy import X, Y, point


def foot(m):
    """Pearl ceramic sleeve, spiral brass shoes and a luminous throat."""
    m.lathe(
        [
            (0.0, 0.351),
            (0.047, 0.411),
            (0.132, 0.411),
            (0.158, 0.371),
            (0.255, 0.334),
            (0.331, 0.284),
            (0.404, 0.283),
        ],
        m.graphite,
        18,
    )
    m.ring(0.0, 0.0, 0.128, 0.421, 0.421, 0.074, 0.036, m.brass, 18)
    m.ring(0.0, 0.0, 0.282, 0.334, 0.334, 0.062, 0.047, m.jade, 18)
    m.lathe(
        [
            (0.306, 0.304),
            (0.428, 0.331),
            (0.629, 0.263),
            (0.872, 0.217),
            (1.615, 0.166),
            (2.238, 0.184),
            (2.72, 0.216),
            (3.13, 0.192),
        ],
        m.hull,
        18,
    )
    for i in range(5):
        p = m.moved(yaw=i * 72.0)
        p.box(0.324, 0.0, 0.121, 0.174, 0.114, 0.191, m.slate, cut=0.022)
        p.drum(0.36, 0.0, 0.229, 0.034, 0.034, 0.046, m.steel, 6)
        path = [
            (r * cos(0.47 * (h - 0.336)), r * sin(0.47 * (h - 0.336)), h)
            for h, r in (
                (0.336, 0.301),
                (0.461, 0.332),
                (0.688, 0.255),
                (1.139, 0.206),
                (1.649, 0.157),
                (2.273, 0.181),
                (2.724, 0.203),
                (2.954, 0.199),
            )
        ]
        width = [0.107, 0.143, 0.101, 0.088, 0.068, 0.078, 0.109, 0.126]
        bend(p, path, width, 0.06, m.bronze, along=Y)
        bend(p, path[1:-1], np.array(width[1:-1]) * 0.432, 0.071, m.warm if i % 3 == 0 else m.blue, along=Y)
    m.ring(0.0, 0.0, 0.453, 0.359, 0.359, 0.053, 0.074, m.slate, 18)
    m.ring(0.0, 0.0, 2.813, 0.265, 0.265, 0.089, 0.094, m.graphite, 18)
    m.ring(0.0, 0.0, 2.848, 0.271, 0.271, 0.043, 0.027, m.brass, 18)
    m.drum(0.0, 0.0, 0.208, 0.398, 0.398, 0.416, -1, 10, True)
    m.drum(0.0, 0.0, 1.677, 0.244, 0.244, 2.642, -1, 10, True)


def branch(m, path, axis, signal, width):
    """Swept load path with proud edge flanges and a recessed luminous web."""
    spine = np.array(path)
    t = np.linspace(0.0, 1.0, len(path))
    depth = 0.263 + 0.131 * np.sin(np.pi * t) + 0.136 * t
    beam = width * (1.0 - 0.33 * t)
    vector = np.array(axis)
    bend(m, spine, beam, depth, m.slate, along=axis)
    # Width measured along the cross-section, depth along its inward normal.
    for sign in (-1.0, 1.0):
        outside = spine + vector * (sign * beam * 0.463)[:, None]
        bend(m, outside, 0.068, depth * 0.92, m.hull, along=axis)
        bend(m, outside + vector * (sign * 0.037), 0.031, depth * 0.352, m.graphite, along=axis)
        if sign == -1.0:
            bend(m, outside - vector * 0.057, 0.026, 0.036, signal, along=axis)
    bend(m, spine[::3], beam[::3], depth[::3], -1, along=axis, solid=True)


def tree(m):
    """One right-hand post, drawn from the front of the promenade."""
    foot(m.moved(5.06, -2.18))
    ankle = (5.06, -2.18, 2.638)
    high = point(0.36, -1.0)
    long = cubic(ankle, (5.13, -2.202, 5.32), (4.362, -2.57, 5.862), high - [0.0, 0.0, 0.099], 12)
    branch(m, long, Y, m.warm, 0.393)
    short = cubic(ankle, (5.069, -2.178, 4.431), (5.213, -1.716, 6.059), (5.064, -0.068, 6.458), 12)
    branch(m, short, X, m.jade, 0.364)
    # A narrower arch below the flaring ribs frames an open lancet.
    outer = cubic(
        long[1], (5.412, -2.39, 4.817), (5.641, -2.584, 5.858), point(0.89, -1.0) - [0.0, 0.0, 0.087], 12
    )
    bend(m, outer, 0.171, 0.18, m.bronze, along=Y)
    stay = cubic(
        long[2], (5.296, -2.431, 5.083), (5.362, -2.501, 5.563), point(0.66, -1.0) - [0.0, 0.0, 0.094], 12
    )
    bend(m, stay, 0.173, 0.171, m.hull, along=Y)
    bend(m, np.array(stay) - [0.0, 0.084, 0.0], 0.031, 0.091, m.brass, along=Y)
    brace = point(0.89, -0.771) - [0.0, 0.0, 0.111]
    m.beam(short[5], brace, 0.094, m.slate, n=8)
    m.beam(outer[4], point(0.66, -0.923) - [0.0, 0.0, 0.073], 0.052, m.steel, n=8)
    # A bowed secondary stay follows the umbrella out to the raised corner.
    tip = point(1.0, -1.0) - [0.0, 0.0, 0.112]
    leaf = cubic(outer[5], (5.688, -2.47, 5.287), (5.773, -2.53, 6.18), tip, 8)
    bend(m, leaf, 0.082, 0.099, m.slate, along=Y)
    for i in (2, 4, 6):
        m.beam(outer[5 + i], leaf[i], 0.038, m.brass, n=6)


def build(m):
    for half in (m, m.moved(yaw=180.0)):
        tree(half)
        tree(half.moved(side=-1))
