"""Outward-facing seats with a common 465 mm finished height."""

from __future__ import annotations

from math import cos, pi

import numpy as np

from ....harbour.metal import bend
from ....nightlane.metal import cubic

from .hardware import pin, shoe, service_patch


def pearl(m, f):
    # Centre-mounted, cantilevered shell. Seat seam is also a rain channel.
    shoe(m, f, 0.0, wide=True)
    m.lathe([(0.055, 0.114), (0.107, 0.156), (0.226, 0.103), (0.312, 0.141), (0.341, 0.181)], f.trim, 18)
    m.drum(0, 0, 0.201, 0.146, 0.146, 0.285, -1, 10, True)
    m.taper(
        0,
        0,
        0,
        1.292,
        0.478,
        0.169,
        [(0.278, 0.109), (0.33, 0.039), (0.379, 0), (0.397, 0.013)],
        f.shell,
        n=5,
    )
    m.rim(0, 0, 0.364, 1.289, 0.48, 0.017, 0.174, 0.019, f.light, 4)
    for i in (-1, 1):
        x = 0.309 * i
        p = m.moved(x)
        p.taper(
            0,
            -0.035,
            0,
            0.614,
            0.41,
            0.114,
            [(0.383, 0.021), (0.409, 0), (0.443, 0.009), (0.465, 0.041)],
            m.fabric,
            n=5,
        )
        p.rim(0, -0.035, 0.419, 0.619, 0.414, 0.009, 0.112, 0.011, f.trim, 4)
    for i in (-1.0, 1.0):
        path = cubic(
            (0.446 * i, 0.072, 0.301),
            (0.499 * i, 0.241, 0.335),
            (0.555 * i, 0.204, 0.596),
            (0.563 * i, 0.181, 0.804),
            11,
        )
        bend(m, path, 0.058, 0.047, f.trim, cut=0.008)
        pin(m.section(0.56 * i, 0.18, 0.767), f, 0.04)
    m.box(0, 0.196, 0.731, 1.17, 0.108, 0.263, f.shell, cut=0.047, segments=3)
    p = m.elevation(0, 0.146, 0.733)
    p.plate(1.079, 0.235, 0.056, m.fabric, 0.101, n=4, edge=0.019)
    p.moved(z=0.051).banding(1.013, 0.166, 0.011, 0.008, m.wood, 0.071, n=4)
    m.solid(0, 0.183, 0.62, 1.177, 0.117, 0.465, cut=0.032)


def wharf(m, f):
    # A cargo casing repurposed as a seat at the end of a shift.
    for x in (-0.41, 0.41):
        shoe(m, f, x)
        m.taper(x, 0, 0, 0.173, 0.327, 0.047, [(0.053, 0), (0.19, 0.04), (0.318, 0)], m.graphite)
        m.solid(x, 0, 0.188, 0.156, 0.284, 0.254, cut=0.038)
        m.box(x, 0, 0.228, 0.134, 0.326, 0.042, f.shell, cut=0.036)
    m.box(0, 0, 0.333, 1.309, 0.476, 0.134, f.shell, cut=0.075, segments=2)
    m.box(0, 0, 0.405, 1.274, 0.461, 0.028, f.center, cut=0.064, segments=2)
    for j in range(5):
        y = (j - 2) * 0.091
        m.box(0, y, 0.44, 1.263, 0.081, 0.05, f.insert if j != 2 else m.hide, cut=0.017)
        for i in (-1.0, 1.0):
            m.drum(0.545 * i, y, 0.462, 0.011, 0.011, 0.011, m.tire, 8)
    service_patch(m.elevation(0.101, -0.229, 0.335), f, 0.466)
    for side in (-1.0, 1.0):
        path = cubic(
            (0.477 * side, 0.162, 0.36),
            (0.719 * side, 0.22, 0.768),
            (0.531 * side, -0.234, 0.794),
            (0.521 * side, -0.186, 0.448),
            12,
        )
        m.cable(path, 0.046, f.center, 8)
        m.cable(path[4:8], 0.061, m.oxide, 10)
        m.solid(side * 0.557, 0, 0.548, 0.078, 0.297, 0.23, cut=0.032)
        pin(m.elevation(side * 0.454, -0.23, 0.332), f, 0.057)
        m.box(0.351 * side, -0.238, 0.329, 0.076, 0.015, 0.019, f.light)
    m.beam((-0.396, 0.067, 0.201), (0.395, 0.067, 0.166), 0.049, m.steel, n=8)


def dusk(m, f):
    # A winged backrest and three deep upholstered ribs. The two ends are
    # different heights so the lighting band climbs towards the kerb.
    for x in (-0.42, 0.42):
        shoe(m, f, x)
        m.beam((x, 0, 0.059), (0.56 * x, 0, 0.339), 0.116, f.trim, 0.208)
        m.beam((x, 0, 0.059), (0.56 * x, 0, 0.339), 0.113, -1, 0.201, True)
    m.taper(0, 0, 0, 1.288, 0.488, 0.137, [(0.255, 0.119), (0.327, 0.036), (0.365, 0)], f.center, n=4)
    for x in (-0.41, 0, 0.41):
        m.taper(
            x,
            -0.031,
            0,
            0.405,
            0.433,
            0.081,
            [(0.357, 0.033), (0.383, 0), (0.437, 0.004), (0.465, 0.041)],
            f.insert,
            n=3,
        )
    m.rim(0, 0, 0.325, 1.244, 0.436, 0.035, 0.117, 0.023, f.light, 4)
    xs = np.linspace(-0.633, 0.633, 19)
    for i in range(3):
        path = [(x, 0.138 + 0.026 * i, 0.412 + 0.143 * i + 0.064 * (1.0 + x) * i + 0.08 * x) for x in xs]
        bend(m, path, 0.092, 0.15, f.shell, along=(0, 1, 0), cut=0.012)
        bend(m, [(x, y - 0.052, z) for x, y, z in path], 0.032, 0.084, f.insert, along=(0, 1, 0), cut=0.012)
        bend(
            m,
            [(x, y + 0.045, z) for x, y, z in path],
            0.023,
            0.024,
            m.arc if i == 1 else f.light,
            along=(0, 1, 0),
        )
    for x in (-0.554, 0, 0.551):
        a = (x, 0.183, 0.317)
        b = (x, 0.208, 0.691 + 0.123 * (1.0 + x) + 0.079 * x)
        m.beam(a, b, 0.043, f.trim, 0.078)
    m.solid(0, 0.169, 0.61, 1.226, 0.119, 0.459, cut=0.048)
    m.solid(0.437, 0.182, 0.83, 0.363, 0.11, 0.23, cut=0.037)


def garden(m, f):
    # A line of steamed slats returns into an open lumbar rail.
    for x in (-0.384, 0.384):
        shoe(m, f, x, wide=True)
        for i in (-1.0, 1.0):
            path = cubic(
                (x, 0.051 * i, 0.06), (x, 0.036 * i, 0.208), (x, 0.168 * i, 0.236), (x, 0.161 * i, 0.417), 8
            )
            bend(m, path, 0.089, 0.074, f.shell, cut=0.012)
        m.solid(x, 0, 0.234, 0.106, 0.304, 0.347, cut=0.033)
        m.box(x, 0, 0.382, 0.114, 0.431, 0.077, f.center, cut=0.026)
        pin(m.elevation(x, -0.21, 0.381), f, 0.034)
    for k in range(14):
        x = (k - 6.5) * 0.092
        h = 0.664 + 0.197 * (0.5 + 0.5 * cos(x * pi / 0.651))
        path = [
            (x, -0.246, 0.416),
            (x, -0.184, 0.439),
            (x, 0.074, 0.437),
            (x, 0.144, 0.46),
            (x, 0.173, 0.524),
            (x, 0.19, h - 0.047),
            (x, 0.166, h),
        ]
        bend(m, path, 0.081, 0.049, f.insert, cut=0.007)
        m.drum(x, -0.168, 0.457, 0.012, 0.012, 0.019, f.trim, 8)
    m.beam((-0.624, 0.192, 0.594), (0.624, 0.192, 0.594), 0.05, f.trim, n=8)
    m.box(0, -0.191, 0.386, 1.28, 0.042, 0.041, f.trim, cut=0.014)
    m.box(0, -0.212, 0.386, 1.231, 0.016, 0.017, f.light)
    m.solid(0, 0.18, 0.593, 1.246, 0.074, 0.366, cut=0.024)


def perch(m, f):
    {"pearl": pearl, "garden": garden, "wharf": wharf, "dusk": dusk}[f.kind](m, f)
    m.solid(0, -0.015, 0.39, 1.245, 0.438, 0.15, cut=0.06)
