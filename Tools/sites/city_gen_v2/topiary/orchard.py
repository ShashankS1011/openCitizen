"""Laced olive, broad-leafed avenue tree and low windswept plaza specimen."""

from __future__ import annotations

from math import cos, pi, sin

import numpy as np

from ..nursery.branches import pick
from ..nursery.marsh import flat, Z
from .stems import Crown


def trunk(tree, kind):
    u = tree.u
    root, top, r, knuckle = {
        "olive": (0.848, 2.671, 0.137, 0.084),
        "grate": (0.217, 2.944, 0.116, 0.042),
        "bonsai": (0.682, 2.723, 0.122, 0.164),
    }[kind]
    phase = u(0.0, 2 * pi)
    t = np.linspace(0.0, 1.0, 26)
    v = t[:, None]
    wind = tree.variant - 1
    p = Z * (root + v * (top - root))
    p += flat(phase) * knuckle * (np.sin(v * 6.911) + v * 0.46 * wind) + flat(
        phase + pi * 0.5
    ) * knuckle * 0.57 * np.sin(v * 10.638)
    thickness = r * (1.0 - 0.61 * t + 0.095 * np.sin(13.0 * t) + 0.52 * np.exp(-t * 14))
    thickness *= (1.0 + 0.027 * np.sin(t * 51.0)) * (1.0 - 0.52 * t**12)
    tree.twig(p, thickness, sides=24, flute=0.153)
    # Exposed root flares stop within the container. Older olive trees
    # have raised, twisting grain around the main scaffold.
    for i in range(7):
        angle = phase + i * 2.399
        run = u(0.184, 0.237) if kind == "grate" else u(0.261, 0.354)
        rootpoint = p[0] + flat(angle) * run
        rootpoint[2] += 0.016
        end = pick(p, u(0.145, 0.231))
        tree.branch(rootpoint, end, flat(angle + 0.3) * -0.059 - Z * 0.054, 0.042, 0.082, 7, 8)
    if kind == "olive":
        for i in range(4):
            angle = phase + i * pi * 0.5
            rib = np.array([flat(angle + 2.64 * s) for s in t])
            tree.twig(p + rib * thickness[:, None] * 0.802, thickness * 0.309, sides=8)
    return p


def orchard(tree: Crown, kind):
    u = tree.u
    bonsai = kind == "bonsai"
    olive = kind == "olive"
    stem = trunk(tree, kind)
    phase = u(0.0, pi * 2.0)
    # Old central avenues have raised, form-pruned scaffolds. Lower
    # plaza specimens keep more separate, tiered lateral branches.
    forks = []
    if not bonsai:
        leaders = (4, 3, 5)[tree.variant]
        for j in range(leaders):
            a = phase + j * 2 * pi / leaders
            along, across = flat(a), flat(a + pi * 0.5)
            jh = (j + 0.6) / leaders
            foot = pick(stem, 0.465 + 0.269 * jh)
            tip = along * u(0.354, 0.488) + Z * ((2.494 if olive else 2.736) + u(-0.13, 0.105))
            t = np.linspace(0.0, 1.0, 15)[:, None]
            axis = (
                foot
                + (tip - foot) * t
                + (np.sin(t * pi) * u(-0.118, 0.093) + np.sin(t * 2 * pi) * 0.023) * across
            )
            axis += along * (np.sin(t * pi) * u(-0.063, 0.032))
            forks.append(tree.twig(axis, np.linspace(0.086 - 0.018 * jh, 0.023, 15), sides=12, flute=0.084))
    # Dome, windblown, then tall tiers. Every limb grows from a real
    # branch and leaves a gap to the ground within the old canopy.
    count = 9 if bonsai else 14
    if forks:
        heads = [round(i * 2.39996 * leaders / (pi * 2)) % leaders for i in range(11)]
    for i in range(count):
        s = (i + 0.5) / count
        angle = phase + i * 2.39996 + u(-0.136, 0.136)
        d, side = flat(angle), flat(angle + pi * 0.5)
        height = 1.967 + 1.123 * s if bonsai else 2.857 + 0.409 * s if olive else 3.154 + 0.682 * s
        reach = (0.96 if bonsai else 1.08 if olive else 1.19) * (1.0 - s**2 * 0.76)
        at = pick(stem, 0.328 + 0.66 * s if bonsai else 0.538 + 0.451 * s)
        if i == count - 1:
            at = pick(stem, 0.998)
        if forks:
            if i < len(heads):
                j = heads[i]
                order = heads[: i + 1].count(j) / heads.count(j)
                at = pick(forks[j], 0.338 + 0.66 * order)
            if tree.variant == 1:
                height += 0.131 * cos(angle - phase) - 0.088 * sin(3 * angle)
                reach *= 1 + 0.18 * cos(angle - phase)
            elif tree.variant == 2:
                height += 0.119 * (i % 3 - 1)
                reach *= 1.0 - 0.29 * s
            else:
                height += 0.051 * sin(angle * 3.0)
        tip = d * reach * u(0.8, 1.126) + side * u(-0.125, 0.125) + Z * (height + u(-0.077, 0.076))
        bow = side * u(-0.139, 0.139) + d * (0.033 if bonsai else -0.095) + Z * (0.086 if bonsai else 0.057)
        r = 0.062 * (1.0 - 0.38 * s) if bonsai else 0.048 * (1.0 - 0.38 * s)
        bend = min(np.linalg.norm(tip - at) * 0.202, 0.158)
        bow *= min(1.0, bend / np.linalg.norm(bow))
        limb = tree.branch(at, tip, bow, r, 0.014, 9, 8)
        for j in range(5 if not bonsai else 6):
            t = (j + 1) / 5.97
            start = pick(limb, 0.531 + 0.445 * t)
            heading = angle + (-1 if j % 2 else 1) * u(0.35, 1.83)
            direct = flat(heading)
            turn = flat(heading + pi * 0.5)
            end = tip + direct * u(0.088, 0.339) + Z * u(-0.129, 0.092)
            if bonsai:
                end[2] = tip[2] + u(-0.081, 0.069)
            little = tree.branch(
                start, end, Z * u(0.034, 0.118) + turn * u(-0.054, 0.047), 0.017, 0.006, 5, 5
            )
            for k in range(3):
                f = heading + (k - 1) * u(0.55, 1.21)
                base = pick(little, 0.624 + 0.171 * k)
                crown = end + flat(f) * u(0.11, 0.269) + Z * u(-0.083, 0.137)
                if bonsai:
                    crown[2] = end[2] + u(-0.056, 0.063)
                shoot = tree.branch(base, crown, Z * 0.026, 0.0065, 0.0027, 4, 4)
                colour = 0 if olive or tree.rng.random() < 0.68 else 1
                tree.spray(
                    shoot,
                    f,
                    0.146 if olive else (0.163 if bonsai else 0.184),
                    0.208 if olive else (0.335 if bonsai else 0.387),
                    pairs=(6 if olive else 5),
                    colour=colour,
                    broad=(kind == "grate" and colour == 0 or bonsai and colour == 1),
                )
