"""Rolled off-white armour skins for the three dock arches.

Profiles are cut from the same local frame as the underlying box girder.
Recessed flanges, copper seams and bearings interrupt the highlights.
"""

from __future__ import annotations

import numpy as np

from .metal import bend, pin, plate


class Roll:
    def __init__(self, curve):
        self.path = curve[:, :3]
        self.length = len(curve) - 1
        self.at = np.arange(len(curve))
        d = np.gradient(self.path, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        side = np.cross(d, [1.0, 0.0, 0.0])
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        self.w = np.cross(side, d) * curve[:, 3, None]
        self.h = side * curve[:, 4, None]

    def point(self, t, a, b):
        j = min(self.length - 1, int(t))
        v = t - j

        def core(i):
            return self.path[i] + self.w[i] * a + self.h[i] * b

        return (1.0 - v) * core(j) + v * core(j + 1)

    def strip(self, m, left, right, u, v, w, h, mat, cut=0.0):
        a, b = u - w * 0.5, u + w * 0.5
        c, d = v - h * 0.5, v + h * 0.5
        cross = [(a, c), (b, c), (b, d), (a, d)]
        if cut > 0.0:
            k = min(cut, 0.48 * w, 0.48 * h)
            cross = [(a + k, c), (b - k, c), (b, c + k), (b, d - k), (b - k, d), (a + k, d), (a, d - k), (a, c + k)]
        table = [left, *[float(i) for i in self.at if left < i < right], right]
        m.loft([[self.point(t, x, y) for x, y in cross] for t in table], mat)


def rib(m, curve, number):
    p = curve[:, :3]
    w, d = curve[:, 3:].T
    bend(m, p, w, d, m.graphite, cut=0.266)
    bend(m, p, w * 0.987, d * 0.983, -1, solid=True)
    roll = Roll(curve)
    end = roll.length
    # Inner band, brushed top clip and the shadow gasket.
    roll.strip(m, 0.04, end - 0.08, -0.473, 0.001, 0.146, 0.681, m.slate, 0.039)
    roll.strip(m, 0.06, end - 0.19, 0.011, 0.476, 0.673, 0.108, m.bronze, 0.023)
    roll.strip(m, 0.07, end - 0.01, 0.487, 0.00, 0.16, 0.833, m.tire, 0.027)
    # One panel is longer than one rolled section. Offset the butts on
    # opposite sides of the arch to keep the returns and splices visible.
    stations = (
        (0.022, 0.997, 1.807, 2.67, 3.57, 4.539, 5.68, 6.529, 7.613, 8.496, 9.324, 10.17, 11.449, 12.127, 12.953),
        (0.051, 1.372, 2.849, 3.977, 4.985, 5.95),
        (0.062, 1.541, 2.736, 3.939),
    )[number]
    for i, (left, right) in enumerate(zip(stations, stations[1:])):
        a, b = left + 0.012, right - 0.012
        material = m.steel if i in (1, 7, 10) and number != 1 else m.hull
        roll.strip(m, a, b, 0.525, 0.046, 0.181, 0.801, material, 0.039)
        roll.strip(m, a + 0.008, b - 0.007, 0.543, -0.303, 0.159, 0.316, m.slate, 0.021)
        roll.strip(m, a + 0.014, b - 0.013, 0.602, -0.088, 0.124, 0.304, m.graphite, 0.035)
        roll.strip(m, a + 0.023, b - 0.021, 0.661, -0.069, 0.053, 0.154, m.bronze, 0.011)
        roll.strip(m, a + 0.038, b - 0.043, 0.662, 0.034, 0.044, 0.036, m.steel)
        if i % 4 in (1, 2) and number == 0:
            roll.strip(m, a + 0.055, b - 0.061, 0.619, 0.261, 0.037, 0.049, m.lit, 0.008)
        if i % 3 == 1 and number != 2:
            for j in range(3):
                c = a + 0.071 + j * 0.085
                roll.strip(m, c, c + 0.049, 0.61, 0.299, 0.031, 0.177, m.graphite)
    # The end of the upper arm is one streamlined casting. The small
    # window is recessed on the outboard cheek, facing the channel.
    if number == 0:
        roll.strip(m, 11.625, 12.786, 0.69, -0.075, 0.078, 0.091, m.lit)
        roll.strip(m, 8.982, 11.517, -0.526, 0.018, 0.129, 0.241, m.bronze)
        roll.strip(m, 3.239, 5.356, -0.516, -0.283, 0.157, 0.092, m.lit)
        for i in (1.365, 4.079, 6.622, 9.571):
            x, y, z = roll.point(i, 0.653, -0.097)
            r = 0.833 if i < 6.0 else 0.612
            disc = m.section()
            disc.drum(y, z, x - 0.089, r, r, 0.341, m.slate, n=18)
            disc.ring(y, z, x + 0.113, r * 0.867, r * 0.867, 0.083, 0.095, m.bronze, 18)
            pin(disc, y, z, x + 0.099, r * 0.569)
    if number == 1:
        # A fore and aft tie at the scarf joint.
        x, y, z = roll.point(1.472, 0.634, -0.082)
        m.section().drum(y, z, x - 0.104, 0.81, 0.81, 0.448, m.slate, n=20)
        pin(m.section(), y, z, x + 0.187, 0.642)
        roll.strip(m, 1.985, 3.579, -0.523, 0.089, 0.122, 0.198, m.bronze)


def cap(m):
    # Wrapped return and the pressed gusset between the two runners.
    m.box(10.73, -39.919, 21.106, 2.957, 1.899, 3.418, m.hull, True, cut=0.383)
    m.box(10.704, -39.95, 20.028, 3.055, 2.181, 1.073, m.graphite, cut=0.526)
    m.box(10.701, -40.144, 20.214, 3.099, 2.021, 0.166, m.lit, cut=0.514)
    m.box(10.697, -40.812, 21.611, 1.245, 0.693, 1.788, m.slate, cut=0.149)
    for z in (21.144, 21.682, 22.22):
        m.box(10.699, -41.063, z, 0.864, 0.461, 0.273, m.graphite, cut=0.076)
    side = m.section()
    plate(
        side,
        [(-40.53, 22.536), (-38.17, 22.523), (-39.358, 25.279), (-40.47, 26.094)],
        9.782,
        11.521,
        m.slate,
        True,
    )
    pin(side, -39.626, 23.953, 11.648, 0.732)
    # X struts transfer the raised chord to the longitudinal rail.
    for i, (y, z) in enumerate(((-18.21, 25.671), (-25.497, 26.817), (-31.162, 27.026))):
        m.beam((10.557, y, z), (10.675, y - 3.337, 22.274), 0.504, m.bronze, depth=0.665)
        m.beam((10.428, y - 0.401, z), (10.696, y + 2.883, 22.341), 0.419, m.steel, depth=0.588)
        m.box(10.713, y - 2.697, 23.194, 1.461, 1.663, 0.674, m.graphite, cut=0.249)
    for i in range(7):
        y = -16.206 - i * 3.462
        m.box(12.029, y, 21.733, 0.159, 3.266, 1.245, m.tire, cut=0.062)
        m.box(12.058, y, 21.583, 0.172, 3.156, 0.66, m.slate, cut=0.047)
        m.box(12.064, y, 22.034, 0.194, 2.997, 0.094, m.bronze)
        for y0 in (-1.412, 1.412):
            m.box(12.059, y + y0, 21.706, 0.247, 0.131, 0.801, m.steel, cut=0.045)
