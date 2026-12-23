"""Short pairs protecting a surveyed grade break. No glass or screen graphics."""

from __future__ import annotations

from math import cos, pi

import numpy as np

from ....harbour.metal import bend
from ....nightlane.metal import cubic

from .hardware import shoe, pin, service_patch, shell


def posts(m, f, h):
    for side in (-1.0, 1.0):
        # Both posts terminate in an inset metal clevis.
        x = 0.557 * side
        shoe(m, f, x)
        m.taper(x, 0, 0, 0.138, 0.203, 0.046, [(0.056, 0.0), (0.174, 0.008), (0.274, 0.023)], f.center)
        m.box(x, 0, 0.134, 0.145, 0.209, 0.023, f.trim, cut=0.041, segments=2)
        m.solid(x, 0, h * 0.5, 0.143, 0.185, h, cut=0.032)
        if f.kind == "wharf":
            m.box(x, 0, h * 0.5, 0.106, 0.136, h - 0.02, f.shell, cut=0.025)
            for a in (0.214, 0.851):
                m.box(x, 0, a, 0.14, 0.176, 0.061, m.graphite, cut=0.028)
                m.box(x, 0, a, 0.145, 0.181, 0.018, f.trim, cut=0.028)
        else:
            path = cubic(
                (x, 0, 0.204), (x - side * 0.081, 0.018, 0.42), (x + side * 0.054, 0, h - 0.247), (x, 0, h), 9
            )
            shell(m, f, path, 0.121, np.linspace(0.106, 0.065, 10), light=False)
        m.taper(
            x, 0, h, 0.137, 0.17, 0.043, [(-0.11, 0.012), (-0.088, 0), (0.042, 0.0), (0.058, 0.014)], f.center
        )
        for s in (0.0, 180.0):
            q = m.moved(x, 0, h - 0.036, s).elevation(0, -0.079, 0)
            pin(q, f, 0.046)
    m.beam((-0.69, 0, h), (0.69, 0, h), 0.095, f.trim, n=12)
    m.beam((-0.476, 0, h), (0.476, 0, h), 0.11, f.insert if f.kind == "garden" else f.center, n=12)
    for s in (-1.0, 1.0):
        m.section(0.641 * s, 0.0, h).ring(0, 0, 0, 0.052, 0.052, 0.009, 0.027, f.light, 12)
    m.solid(0, 0, (h + 0.284) * 0.5, 1.15, 0.089, h - 0.194)
    m.solid(0, 0, h, 1.377, 0.104, 0.095)


def guard(m, f):
    h = {"pearl": 1.085, "garden": 1.00, "dusk": 1.12, "wharf": 0.98}[f.kind]
    posts(m, f, h)
    m.box(0, 0, 0.28, 1.086, 0.078, 0.084, f.center, cut=0.018)
    m.box(0, 0, 0.319, 1.058, 0.088, 0.018, f.trim)
    if f.kind == "pearl":
        # Bowed spindle fan with a bronze throat.
        for i in range(-4, 5):
            x = 0.108 * i
            spine = cubic((x * 0.34, 0, 0.293), (x * 0.34, 0, 0.575), (x, 0, 0.643), (x, 0, h - 0.036), 7)
            bend(m, spine, 0.047, np.linspace(0.043, 0.027, 8), f.trim, along=(0, 1, 0))
            m.beam((x, 0, h - 0.154), (x, 0, h - 0.048), 0.048, f.shell, n=8)
        for side in (-1.0, 1.0):
            path = cubic(
                (side * 0.108, 0, 0.32),
                (side * 0.18, 0, 0.446),
                (side * 0.388, 0, 0.411),
                (side * 0.505, 0, 0.813),
                8,
            )
            shell(m, f, path, 0.071, 0.048)
    elif f.kind == "wharf":
        # Cross braces return to the captive pivot; one top sleeve is a repair.
        for side in (-1.0, 1.0):
            for i in (-1.0, 1.0):
                m.beam(
                    (0.024 * side, 0.019 * i, 0.62),
                    (0.53 * side, 0.019 * i, 0.60 + 0.302 * i),
                    0.044,
                    m.steel,
                    0.057,
                )
            m.box(side * 0.489, 0, 0.329, 0.103, 0.121, 0.152, f.shell, cut=0.016)
        for i in range(3):
            z = 0.434 + i * 0.17
            m.beam((-0.533, 0.039, z), (0.533, 0.039, z), 0.019, m.darkport, n=8)
        for side in (0.0, 180.0):
            pin(m.moved(yaw=side).elevation(0, -0.019, 0.61), f, 0.087)
        service_patch(m.elevation(0.176, -0.038, 0.279), f, 0.315)
        m.section(-0.269, 0, h).ring(0, 0, 0, 0.061, 0.061, 0.009, 0.121, m.oxide, 12)
    elif f.kind == "dusk":
        # Concentric floating-ray effect, carried by tangential yokes.
        p = m.elevation(0, 0, 0.676)
        for i in range(3):
            r = 0.329 - 0.081 * i
            p.ring(0, 0, 0, r * 1.47, r, 0.034, 0.096 if not i else 0.056, f.trim if i == 0 else f.shell, 32)
            for j in (-1, 1):
                p.ring(
                    0,
                    0,
                    j * (0.048 if not i else 0.028),
                    r * 1.47 - 0.009,
                    r - 0.009,
                    0.012,
                    0.008,
                    f.light if i != 1 else m.steel,
                    32,
                )
        for sign in (-1.0, 1.0):
            m.beam((0, 0, 0.674), (0.559 * sign, 0, 0.674), 0.052, f.center, 0.077)
            m.beam((0, 0, 0.674), (0, 0, 0.674 + 0.415 * sign), 0.062, f.center, 0.059)
        for yaw in (0.0, 180.0):
            pin(m.moved(yaw=yaw).elevation(0, -0.017, 0.676), f, 0.087)
    else:
        # Steamed laminate wave, thin support rods catching the high points.
        for k in range(3):
            path = [
                (x, 0, 0.425 + 0.199 * k + 0.057 * cos(3 * pi * x + 0.75 * k))
                for x in np.linspace(-0.553, 0.553, 19)
            ]
            bend(m, path, 0.071, 0.091, f.insert, along=(0, 1, 0), cut=0.009)
            if k == 1:
                m.cable([(x, -0.036, z) for x, _, z in path], 0.017, f.light, 6)
        for i in (-1.0, 0.0, 1.0):
            m.beam((0.357 * i, 0, 0.303), (0.357 * i, 0, h), 0.035, f.trim, n=8)
