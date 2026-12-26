"""Planted returns with hydroponic basins, waxy fronds and climbing stems."""

from __future__ import annotations

from math import sin, tau
from random import Random

from ...crowns.saddle import ALLOY, BRASS, DARK, HONEY, INK, IRON, SLATE, SPAR
from ...street_edges import garden_plants as garden
from .plan import ROSE


def cycad(m, seed, height):
    """A slender tree with a leaning stem and split radial crown."""
    a = seed.uniform(0.02, 0.093)
    root = (0.0, 0.0, -0.08)
    crown = (a, 0.047, height)
    m.beam(root, crown, 0.061, ROSE, 0.098, n=7)
    for j in range(11):
        t = j / 11.0
        x = sin(j * 2.39996)
        stem = (a * t, 0.047 * t, t * height)
        m.beam(
            stem,
            (a * t + 0.006 * x, 0.047 * t, 0.077 + t * height),
            0.083,
            DARK if j % 4 == 1 else ROSE,
            n=7,
        )
    for i in range(18):
        u = i / 17.0
        phase = tau * i * 0.3819
        r = seed.uniform(0.41, 0.617) * (0.81 + u * 0.27)
        colour = garden.EMERALD if i % 4 == 0 else garden.LEAF
        garden.leaf(
            m,
            crown,
            phase,
            r,
            seed.uniform(-0.294, -0.115) + u * 0.866,
            0.077,
            0.129,
            0.185,
            colour,
        )
    garden.bloom(
        m, crown[0], crown[1], height - 0.06, seed.uniform(0, tau), 0.676, garden.CREAM
    )


def bed(m, s, width, seed, *, trees=False, rich=True):
    """A draining double-skin trough. The top is open around the leaf bases."""
    rng = Random(seed)
    h = 0.649 if trees else 0.51
    m.box(0.0, 0.0, 0.108, width - 0.08, 0.674, 0.219, IRON, True, cut=0.21, segments=3)
    m.box(
        0.0,
        0.0,
        h * 0.5 + 0.098,
        width,
        0.79,
        h - 0.085,
        s.cladding,
        True,
        cut=0.237,
        segments=4,
    )
    m.box(
        0.0,
        0.0,
        h - 0.038,
        width + 0.067,
        0.856,
        0.101,
        s.trim,
        True,
        cut=0.263,
        segments=4,
    )
    m.box(0.0, 0.0, h + 0.016, width - 0.101, 0.71, 0.045, INK, cut=0.204, segments=3)
    m.box(0.0, -0.399, h * 0.52, width - 0.511, 0.037, 0.066, SPAR)
    if rich:
        m.box(0.0, -0.418, h * 0.52, width - 0.747, 0.026, 0.022, HONEY)
    for i in range(max(3, int(width * 1.832))):
        x = width * (i + 0.5) / int(width * 1.832) - width * 0.5
        y = rng.uniform(-0.136, 0.136)
        for j in range(8):
            phase = j * 2.39996 + i
            garden.leaf(
                m,
                (x, y, h),
                phase,
                rng.uniform(0.205, 0.393),
                rng.uniform(0.009, 0.44) + 0.046 * j,
                rng.uniform(0.052, 0.117),
                rng.uniform(-0.11, 0.11),
                0.039,
                garden.LEAF if (j + i * 2) % 5 else garden.EMERALD,
            )
        if (i + seed) % 3 != 1:
            garden.bloom(
                m,
                x + 0.037,
                y,
                h,
                rng.random() * tau,
                rng.uniform(0.49, 0.805),
                garden.CARMINE if (seed + i) % 2 else garden.CREAM,
            )
    if trees:
        for side in (-1.0, 1.0):
            cycad(
                m.moved(side * width * 0.31, 0.077, h),
                rng,
                1.07 + rng.uniform(0.0, 0.703),
            )


def wall(m, s, width, seed):
    """Vertical nursery pockets, each supplied by the two outside risers."""
    rng = Random(seed)
    span = width - 0.061
    x = span * 0.5
    m.box(0.0, -0.029, 2.145, span, 0.264, 4.199, s.rim, True, cut=0.113)
    for sign in (-1, 1):
        stem = (x - 0.153) * sign
        m.drum(stem, -0.274, 2.289, 0.091, 0.091, 4.117, ALLOY, 10, True)
        for z in (0.69, 2.87, 3.647):
            m.drum(stem, -0.274, z, 0.133, 0.133, 0.116, BRASS, 12)
    m.box(0.0, -0.131, 2.275, width - 0.692, 0.161, 3.469, INK, cut=0.063)
    columns = max(3, round((width - 0.852) / 0.393))
    for i in range(columns):
        x = (i - (columns - 1) * 0.5) * (width - 0.852) / columns
        m.box(
            x,
            -0.223,
            2.377,
            0.115,
            0.136,
            3.119,
            ROSE if i % 3 else SLATE,
            cut=0.052,
            segments=2,
        )
    for j in range(3):
        z = 2.017 + 0.502 * j
        m.box(0.0, -0.304, z, width - 1.009, 0.18, 0.075, s.trim, cut=0.028)
        for i in range(columns):
            x = (i - (columns - 1) * 0.5) * (width - 1.42) / columns
            if rng.random() < 0.31:
                continue
            m.box(x, -0.378, z, 0.348, 0.201, 0.25, DARK, cut=0.079, segments=3)
            for k in range(6):
                garden.leaf(
                    m,
                    (x, -0.392, z + 0.087),
                    -2.77 + 0.393 * k,
                    0.242,
                    0.139 + rng.uniform(-0.267, 0.148),
                    0.078,
                    0.046,
                    0.09,
                    garden.EMERALD if k % 3 else garden.LEAF,
                )
    m.box(0.0, -0.399, 3.886, span - 0.26, 0.643, 0.207, s.rim, cut=0.154, segments=3)
    m.box(0.0, -0.497, 3.767, span - 0.683, 0.2, 0.092, s.lamp, cut=0.088)
    bed(m.moved(y=-0.655, z=0.156), s, width - 0.27, seed, trees=width > 4.9)
