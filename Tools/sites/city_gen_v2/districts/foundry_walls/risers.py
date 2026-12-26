"""Tall service chases tying the two equipment courses back to the casting."""

from __future__ import annotations

from ..footings.relief import rib
from .plant import coupling, gauge


def shoulder(q, finish, second):
    """Pair of replaceable fairings over a fluted load-transfer web."""
    rib(
        q,
        [
            (0.043, -0.16, 1.134, 0.332),
            (0.372, -0.16, 1.134, 0.394),
            (1.813, -0.168, 0.921, 0.344),
            (3.341, -0.106, 0.672, 0.179),
            (4.118, -0.085, 0.578, 0.194),
            (5.346, 0.104, 0.894, 0.346),
            (6.397, 0.231, 1.231, 0.402),
            (6.59, 0.231, 1.231, 0.402),
        ],
        q.graphite,
        solid=True,
    )
    rib(
        q,
        [
            (0.299, -0.16, 0.977, 0.418),
            (0.617, -0.16, 0.977, 0.417),
            (1.664, -0.161, 0.831, 0.395),
            (3.044, -0.123, 0.552, 0.247),
            (3.18, -0.117, 0.466, 0.201),
        ],
        finish,
    )
    rib(
        q,
        [
            (3.258, -0.11, 0.451, 0.205),
            (4.136, -0.084, 0.493, 0.227),
            (5.336, 0.102, 0.738, 0.391),
            (6.223, 0.213, 1.034, 0.431),
            (6.526, 0.227, 1.022, 0.431),
        ],
        q.slate if second else finish,
    )
    q.beam((-0.157, 0.686, 0.41), (-0.16, 1.527, 0.399), 0.107, q.graphite, depth=0.067)
    q.beam((-0.157, 0.762, 0.445), (-0.16, 1.37, 0.436), 0.039, q.warm if second else q.bronze, depth=0.027)
    q.beam((-0.082, 4.119, 0.224), (0.096, 5.329, 0.398), 0.047, q.bronze, n=6)
    for y, x in ((0.451, -0.16), (6.358, 0.209)):
        for side in (-1.0, 1.0):
            q.drum(x + side * 0.332, y, 0.428, 0.058, 0.058, 0.041, q.steel, 6)
            q.drum(x + side * 0.332, y, 0.45, 0.033, 0.033, 0.022, q.black, 6)
    # The small repair clips are sunk into the casting along one side.
    for i in range(3):
        q.box(
            -0.461 + 0.003 * i,
            1.901 + 0.127 * i,
            0.327 - 0.014 * i,
            0.11,
            0.041,
            0.061,
            q.bronze if i == 1 else q.armour,
        )


def chase(q):
    """Sealed circulation loop with lower service dials and pipe shoes."""
    q.box(0.0, 3.3, 0.035, 2.466, 6.41, 0.087, q.graphite, True, cut=0.194)
    for side in (-1.0, 1.0):
        q.box(0.624 * side, 3.388, 0.074, 1.167, 5.716, 0.066, q.slate, cut=0.156)
        p = q.moved(0.716 * side, side=-int(side))
        z = 0.265
        p.cable(
            [
                (0.0, 0.681, 0.095),
                (0.0, 0.813, z),
                (0.0, 2.83, z),
                (0.081, 3.059, z),
                (0.381, 3.431, z),
                (0.447, 3.635, z),
                (0.447, 5.749, z),
                (0.447, 5.883, 0.095),
            ],
            0.234,
            p.bronze if side < 0 else p.weathered,
            12,
        )
        for y, x in ((1.014, 0.0), (2.604, 0.0), (3.937, 0.447), (5.474, 0.447)):
            coupling(p, (x, y - 0.075, z), (x, y + 0.075, z), 0.234, p.steel)
        p.box(0.036, 1.489, 0.218, 0.28, 0.341, 0.389, q.graphite, cut=0.056)
        gauge(p.moved(0.036, 1.489, 0.399), 13.0 + side * 32.0)
    for y in (0.617, 2.253, 4.287, 5.983):
        q.box(0.0, y, 0.189, 2.551, 0.167, 0.389, q.slate, True, cut=0.046)
        q.box(0.0, y, 0.407, 2.226, 0.051, 0.067, q.bronze)
    q.solid(0.0, 3.295, 0.187, 1.853, 5.382, 0.397, cut=0.184)
    for j in range(3):
        q.box(0.0, 1.328 + j * 0.121, 0.153, 0.522, 0.059, 0.194, q.black)


def blades(q):
    """A row of structural ceramic fins casts a shifting shadow over the skin."""
    q.box(0.0, 3.31, 0.041, 2.481, 6.391, 0.096, q.slate, True, cut=0.112)
    for i in (-2, -1, 0, 1, 2):
        x = i * 0.45
        m = q.moved(x)
        k = abs(i) * 0.336
        rib(
            m,
            [
                (0.43 + k, 0.028, 0.297, 0.144),
                (0.847 + k, 0.0, 0.218, 0.322),
                (2.227 + k, -0.032, 0.303, 0.402),
                (3.77 + 0.3 * i, -0.016, 0.134, 0.37),
                (5.822 - k, 0.021, 0.262, 0.278),
                (6.236 - k, 0.029, 0.306, 0.126),
            ],
            q.armour if i in (-2, 2) else q.weathered,
            solid=True,
        )
        m.beam(
            (-0.031, 2.341 + k, 0.401),
            (-0.017, 3.642 + 0.3 * i, 0.373),
            0.046,
            q.bronze if i else q.warm,
            depth=0.036,
        )
    for side in (-1.0, 1.0):
        q.box(side * 0.913, 0.468, 0.143, 0.397, 0.117, 0.201, q.graphite, cut=0.027)
        q.box(side * 0.913, 0.466, 0.24, 0.188, 0.053, 0.032, q.honey)


def riser(p, kind):
    # Leave original cast concrete exposed between mechanical sections.
    for side in (-1, 1):
        shoulder(p.moved(2.116 * side, side=side), p.armour if kind else p.oxide, side < 0)
    (chase if kind else blades)(p)
    for y in (0.129, 6.52):
        p.box(0.0, y, 0.128, 6.107, 0.208, 0.272, p.graphite, True, cut=0.047)
        p.box(0.0, y, 0.273, 3.01, 0.104, 0.049, p.steel)
