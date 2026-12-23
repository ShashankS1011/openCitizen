"""Three clumping palm habits with paired pinnae on arching rachises."""

from __future__ import annotations

from math import sin, pi, tau

import numpy as np

from ..nursery import charts
from ..nursery.branches import pick
from ..nursery.marsh import Z, flat


def pinna(tree, at, angle, reach, age):
    # Shadowed lower fronds droop; the young centre leaves are still erect.
    u = tree.u
    direct, side = flat(angle), flat(angle + pi * 0.5)
    endpoint = at + direct * reach + Z * reach * (0.81 - 0.958 * age)
    line = tree.stem(at, endpoint, Z * reach * 0.252 + side * u(-0.071, 0.071), 0.013, 0.003, 11, 6, "stalk")
    count = 14 if age > 0.45 else 11
    for i in range(count):
        t = (i + 0.37) / count
        for sign in (-1.0, 1.0):
            origin = pick(line, 0.129 + 0.846 * t + 0.011 * sign)
            forward = angle + sign * (1.29 - 0.85 * t + u(-0.075, 0.075))
            length = reach * (0.228 + 0.29 * sin(t * pi)) * (1.0 - 0.43 * t) * u(0.88, 1.15)
            tree.blade(
                origin,
                forward,
                length,
                u(0.025, 0.037) * (1.0 - 0.36 * t),
                0.12 + 0.671 * (1.0 - age) - t * 0.85 + u(-0.25, 0.09),
                u(0.461, 1.11),
                sign * u(-0.192, 0.236),
                tree.rng.choice(charts.BAY),
                steps=5,
                roll=0.29 * sign,
                crest=0.34,
                part="pinna",
            )
    tree.blade(pick(line, 0.952), angle, 0.148, 0.02, 0.39 - age, 0.743, 0.17, "b2", steps=5)


def palms(tree):
    u = tree.u
    root = Z * 0.645
    arms = ((2.306, 1.889, 1.633), (1.86, 1.614, 2.316, 1.798), (2.371, 1.697, 1.967))[tree.variant]
    phase = u(0.0, tau)
    for i, z in enumerate(arms):
        angle = phase + i * 2.4
        d = flat(angle)
        t = np.linspace(0.0, 1.0, 37)
        stem = (
            root
            + np.outer(t * (z - root[2]), Z)
            + np.outer(0.042 + 0.231 * t + 0.036 * np.sin(t * pi * 1.27), d)
        )
        radius = 0.039 + 0.017 * (1.0 - t) ** 2 + 0.037 * np.exp(-t * 18) + 0.026 * np.exp((t - 1.0) * 13)
        tree.twig(stem, radius, sides=12, flute=0.039, collars=12)
        top = stem[-1]
        for j in range(9):
            age = (j + 0.5) / 9.0
            heading = angle + j * 2.4 + u(-0.191, 0.191)
            tree.slot = tree.host.crowns[int(i == 1 or j % 5 == 0)]
            pinna(
                tree,
                top - 0.079 * age * Z,
                heading,
                u(0.625, 0.795) * (0.72 + 0.33 * age) * (0.566 + 0.48 * (z - 1.596) / 0.774),
                age,
            )
        # A small upright spear of unfurling new leaf.
        for j in range(3):
            tree.blade(
                top,
                angle + 2.15 * j,
                0.26,
                0.038,
                u(1.31, 1.93),
                0.53,
                0.59,
                tree.rng.choice(charts.BAY),
                steps=7,
                roll=0.18,
            )
    # Interplanted calathea at the root catches cool skylight.
    tree.slot = tree.host.crowns[1]
    for j in range(24):
        a = phase + j * 2.399
        d = flat(a)
        base = root + d * u(0.035, 0.125)
        at = base + d * u(0.017, 0.066) + Z * u(0.106, 0.288)
        stem = tree.stem(base, at, Z * 0.017, 0.011, 0.006, 4, 5, "stalk")
        tree.blade(
            pick(stem, 0.97),
            a,
            u(0.094, 0.158),
            u(0.053, 0.084),
            u(0.19, 1.37),
            0.84,
            u(-0.29, 0.29),
            tree.rng.choice(charts.ORB),
            steps=7,
            roll=u(-0.308, 0.308),
        )
