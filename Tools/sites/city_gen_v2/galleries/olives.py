"""Grounded infill for the existing marble pots and the west street benches.

The grate and trunk are left open. Low side trays occupy only the two
otherwise unoccupied cast returns between the seats. Their standing solid
belongs to the new tray alone. Positions retain the original city yaw.
"""

from __future__ import annotations

from math import cos, sin, tau, radians
from random import Random

from ..harbour import metal
from .shapes import CEDAR, SCREE, SOIL, roundel
from .ripples import cell
from .exchange import REFIT

ROUND = (13323, 49796, 25314, 13329, 50405, 50406, 50409)
SQUARE = (20633, 20638, 20648, 25933)
LETTER_OLIVE = (-60.12, 337.262, 3.64, -31.0)


def soil_height(t, r):
    return 1.063 - 0.035 * r * r + 0.016 * sin(7 * t + 1.78) * r + 0.017 * cos(4 * t + 0.11) * r


def root(m):
    """A new wash of material at the root flare, keyed into the old flat soil."""

    def rim(r, h=None):
        return [
            (r * cos(t), r * sin(t), h if h is not None else soil_height(t, r))
            for t in (k * tau / 48 for k in range(48))
        ]

    levels = (
        [rim(1.135, 0.973)]
        + [rim(a) for a in (1.132, 1.062, 0.92, 0.737, 0.523, 0.411, 0.256, 0.222)]
        + [rim(0.222, 0.974)]
    )
    m.loft([*levels, levels[0]], SOIL, caps=False)
    # A porous stone liner bears the soil down to the paving, entirely
    # inside the old tub. Keep the space around the trunk open.
    m.ring(0.0, 0.0, 0.476, 0.838, 0.838, 0.243, 1.015, metal.GRIT, 16)
    rng = Random(3542)
    u = rng.uniform
    for i in range(139):
        t = u(0.0, tau)
        d = u(0.31, 1.048)
        r = u(0.026, 0.067)
        mat = metal.GRIT if i % 2 else (CEDAR if i % 5 != 0 else SCREE)
        cell(
            m,
            d * cos(t),
            d * sin(t),
            soil_height(t, d) - 0.009,
            r,
            r * u(0.421, 0.884),
            r * u(0.477, 0.921),
            mat,
            rng,
            5,
            yaw=u(-171.0, 178.0),
        )


def tray(m):
    """Two shallow drip-fed basins. Leave the eight lights and seat fronts intact."""
    for side in (-1.0, 1.0):
        p = m.moved(x=1.538 * side, z=0.475, yaw=0.0 if side > 0 else 180.0)
        # Recessed load block within the old bench foot. Like the stone
        # liner, it keeps the new fitting grounded on a distant approach.
        p.box(0.0, 0.0, -0.245, 0.328, 1.271, 0.480, m.graphite, cut=0.083)
        p.taper(
            0.0,
            0.0,
            -0.013,
            0.531,
            1.753,
            0.114,
            ((0.0, 0.039), (0.046, 0.018), (0.113, 0.0)),
            m.graphite,
            n=4,
        )
        p.taper(0.0, 0.0, -0.009, 0.529, 1.747, 0.113, ((0.0, 0.028), (0.137, 0.0)), -1, True, 4)
        p.rim(0.0, 0.0, 0.088, 0.544, 1.769, 0.034, 0.118, 0.044, m.brass, 4)
        p.box(0.0, 0.0, 0.089, 0.501, 1.723, 0.053, SOIL, cut=0.097, segments=4)
        for sign in (-1.0, 1.0):
            q = p.moved(y=sign * 0.677)
            q.box(0.0, 0.0, 0.079, 0.555, 0.082, 0.128, m.bronze, cut=0.024)
            for k in (-1, 1):
                roundel(q, k * 0.182, 0.0, 0.143, 0.022)
        rng = Random(721 if side < 0.0 else 912)
        for j in range(25):
            r = rng.uniform(0.024, 0.046)
            cell(
                p,
                rng.uniform(-0.146, 0.143),
                rng.uniform(-0.586, 0.55),
                0.107,
                r,
                r * 0.781,
                0.836 * r,
                metal.GRIT if j % 5 else CEDAR,
                rng,
                5,
                yaw=rng.uniform(-87.0, 86.0),
            )


def replant(at, seed, square):
    cx, cy, z, theta = at
    r = Random(8373 + seed * 817)
    u = r.uniform
    if square:
        yield "tray", at, 1.0
        c, s = cos(radians(theta)), sin(radians(theta))
        for side in (-1.0, 1.0):
            for k, name in enumerate(("mat", "clover", "mallow", "maiden", "mat")):
                if k == 3 and (seed + int(side)) % 2 == 0:
                    name = "clover"
                x = side * 1.538 + u(-0.067, 0.064)
                y = side * (k - 2) * 0.251
                yield (
                    name,
                    (cx + x * c - y * s, cy + x * s + y * c, z + 0.563, u(-178.0, 178.0)),
                    u(0.452, 0.651),
                )
    else:
        yaw = theta + r.uniform(-144.0, 148.0)
        yield "root", (cx, cy, z, yaw), 1.0
        names = (
            ("mallow", "maiden", "mat", "clover", "mat", "maiden", "mat", "clover", "mallow"),
            ("maiden", "mat", "clover", "mat", "clover", "mat", "maiden", "clover", "mat"),
        )[seed % 2]
        for k, name in enumerate(names):
            t = (k + u(-0.19, 0.24)) * tau / len(names)
            d = u(0.558, 0.843)
            a = t + radians(yaw)
            # In this shallower soil the short spreading patches need less
            # burial to keep every root of the clump below the surface.
            depth = 0.020 if name in ("mat", "clover") else 0.035
            yield (
                name,
                (cx + d * cos(a), cy + d * sin(a), z + soil_height(t, d) - depth, u(-177.0, 179.0)),
                u(0.531, 0.822),
            )


def positions(raw):
    for k in (*ROUND, *SQUARE):
        pose = REFIT.get(k, raw[k][2:6])
        yield from replant(pose, k, k in SQUARE)
    yield from replant(LETTER_OLIVE, 13, False)
