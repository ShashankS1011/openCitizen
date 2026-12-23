"""Viewing instruments on Meridian's upper walks. Local +Y points out to sea."""

from __future__ import annotations

from math import cos, pi, sin

from ..roadside.fittings.hardware import shoe


def optics(m, f):
    """Coinocular with two rear eyepieces and a weather hood over the objective."""
    # A floor spindle and cross pin carry the rotation. Leave the viewer's
    # feet room under the oculars and return both handgrips to the moving head.
    shoe(m, f, 0.0, wide=True)
    m.drum(0, 0, 0.066, 0.257, 0.257, 0.09, f.shell, 24)
    m.drum(0, 0, 0.124, 0.221, 0.221, 0.027, f.trim, 24)
    m.drum(0, 0, 0.622, 0.096, 0.096, 0.965, f.center, 16)
    m.drum(0, 0, 0.655, 0.122, 0.122, 0.948, m.black, 12, True)
    for j in range(8):
        p = m.moved(yaw=45 * j)
        p.box(0, 0.121, 0.647, 0.089, 0.027, 0.809, f.shell, cut=0.009)
        p.box(0, 0.135, 0.249, 0.045, 0.013, 0.035, f.light)
    for z in (0.165, 0.273, 0.926, 1.042, 1.115):
        m.drum(0, 0, z, 0.158, 0.158, 0.048, f.trim, 20)
    m.box(0, 0, 1.151, 0.583, 0.208, 0.122, f.center, True, cut=0.043, segments=3)
    for side in (-1.0, 1.0):
        p = m.moved(x=side * 0.254)
        p.beam((0, 0, 1.133), (0, -0.052, 1.51), 0.091, f.shell, 0.163, True)
        p.beam((-0.052, -0.05, 1.487), (0.057, -0.05, 1.487), 0.197, f.trim, n=18)
        p.beam((-0.064, -0.05, 1.487), (0.066, -0.05, 1.487), 0.143, f.center, n=14)
        p.beam((-0.069, -0.05, 1.487), (0.071, -0.05, 1.487), 0.043, f.light, n=12)
        a = (-0.056 * side, -0.159, 1.382)
        b = (0.081 * side, -0.245, 1.378)
        c = (0.081 * side, -0.297, 1.595)
        e = (-0.056 * side, -0.173, 1.578)
        p.cable([a, b, c, e], 0.036, f.trim)
        p.beam(b, c, 0.054, m.tire, n=10)
    m.box(0, 0, 1.523, 0.448, 0.513, 0.32, f.shell, True, cut=0.121, segments=5)
    m.rim(0, 0, 1.594, 0.464, 0.519, 0.024, 0.124, 0.016, f.trim)
    m.box(0, -0.265, 1.522, 0.298, 0.094, 0.178, f.center, cut=0.033, segments=3)
    for x in (-0.044, 0.044):
        for y, r, slot in (
            (-0.289, 0.083, f.trim),
            (-0.32, 0.09, m.tire),
            (-0.348, 0.066, m.black),
            (-0.356, 0.043, m.indigo),
        ):
            m.beam((x, y, 1.52), (x, y - 0.037, 1.52), r, slot, n=18)
    for y, diameter, style in (
        (0.173, 0.288, f.center),
        (0.262, 0.265, f.trim),
        (0.325, 0.292, f.shell),
        (0.38, 0.316, f.trim),
        (0.392, 0.262, m.black),
        (0.397, 0.216, m.indigo),
    ):
        m.beam((0, y, 1.527), (0, y + 0.106, 1.527), diameter, style, n=24)
    m.beam((-0.06, 0.499, 1.561), (-0.06, 0.505, 1.561), 0.031, f.light, n=10)
    m.solid(0, 0.064, 1.522, 0.452, 0.854, 0.292, cut=0.106)


def instrument(m, f):
    """Tide computer. Bent brass orbits around a navigable skiff display."""
    m.taper(
        0,
        0,
        0,
        1.18,
        0.865,
        0.31,
        [(-0.068, 0.075), (0.123, 0), (0.251, 0.094), (0.74, 0.136), (0.83, 0.057)],
        f.center,
        True,
        n=5,
    )
    m.rim(0, 0, 0.147, 1.163, 0.842, 0.069, 0.303, 0.059, f.trim, segs=5)
    m.drum(0, 0, 0.865, 0.637, 0.525, 0.126, f.shell, 32, True)
    m.ring(0, 0, 0.948, 0.625, 0.508, 0.063, 0.059, f.trim, 32)
    m.drum(0, 0, 0.934, 0.556, 0.437, 0.023, m.indigo, 32)
    for r in (0.159, 0.237, 0.285, 0.396):
        m.ring(0, 0, 0.953, r, r * 0.9, 0.008, 0.011, f.light, 36)
    for j in range(24):
        t = 2.0 * pi * j / 24
        k = m.moved(0.472 * cos(t), 0.399 * sin(t), yaw=j * 15)
        k.box(0, 0, 0.953, 0.063 if j % 3 == 0 else 0.028, 0.012, 0.017, f.trim)
        if j % 8 == 0:
            k.box(-0.139, 0, 0.965, 0.042, 0.068, 0.029, f.light, cut=0.012)
    m.drum(0, 0, 1.207, 0.034, 0.034, 0.53, f.trim, 12)
    m.drum(0, 0, 1.437, 0.122, 0.122, 0.144, f.light, 24)
    m.drum(0, 0, 1.447, 0.129, 0.129, 0.031, f.shell, 24)
    for index in range(3):
        r = 0.239 + 0.076 * index
        p = m.moved(yaw=-23 + index * 48)
        path = [
            (
                r * cos(i * pi / 24),
                0.56 * r * sin(i * pi / 24),
                1.455 + 0.85 * r * sin(i * pi / 24),
            )
            for i in range(49)
        ]
        p.cable(path, 0.025, f.trim)
        p.beam(path[0], path[24], 0.012, f.trim, n=7)
        q = p.moved(*path[(index * 17 + 3) % 48])
        q.drum(0, 0, 0, 0.049, 0.049, 0.088, f.light, 12)
        q.drum(0, 0, 0, 0.066, 0.066, 0.028, f.shell, 16)
    m.solid(0, 0, 1.372, 0.811, 0.767, 0.877, cut=0.245)
    for s in (-1, 1):
        for j in range(3):
            m.box(
                s * 0.124,
                -0.356,
                0.578 - j * 0.085,
                0.189,
                0.149,
                0.042,
                f.shell,
                cut=0.011,
            )
