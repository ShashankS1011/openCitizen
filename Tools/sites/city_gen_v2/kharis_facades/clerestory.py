"""Finish the high-level openings without changing the amount of glazed area.

A lintel stands above the old steel visor. Its end stones carry a narrow
face of inlaid slips. Side intakes with a fluted reveal sit over the
sailcloth or shutter bays under the same clerestory.
"""

from math import pi

import numpy as np

from ..kharis_street.sections import boss, rim
from .bench import panel, point, rosette, spring, vent


def throat(work):
    """Low-profile intake with shaped vertical vanes and a central stop."""
    p = work.art.place((0.0, 0.0, 3.154))
    vent(p, 3.069, 0.057, 0.247, 0.851, 0.066, 0.127, "iron", 21)
    # Two broad stone rings and a return lip. The arch terminates in
    # short shoulders which run down into the recessed sill.
    for a, b, d, th, reach, coat in (
        (1.595, 0.872, 0.119, 0.246, 0.307, "sand"),
        (1.493, 0.806, 0.269, 0.131, 0.168, "lime"),
        (1.395, 0.732, 0.205, 0.085, 0.135, "blue"),
    ):
        t = np.linspace(-pi * 0.5, pi * 0.5, 27)
        arc = point(a * np.sin(t), d, 0.247 + b * np.cos(t))
        rail = np.vstack(([-a, d, 0.069], arc, [a, d, 0.069]))
        spring(p, rail, th, reach, coat, bevel=0.013)
    # Small changes in angle across the opening are visible in low sun.
    for x in np.linspace(-1.315, 1.315, 19):
        z = 0.25 + 0.764 * np.sqrt(1.0 - (x / 1.431) ** 2)
        q = p.place((x, 0.14, (z + 0.061) * 0.5), yaw=24.0 * x)
        panel(q, 0.0, 0.0, 0.0, 0.060, 0.187, z - 0.061, "bronze", 0.019, 0.008, 1)
    p.tile((0.0, 0.162, 0.056), (3.491, 0.491, 0.191), "sand", 0.064, 0.017, 3)
    p.tile((0.0, 0.203, 0.117), (3.437, 0.507, 0.111), "clay", 0.051, 0.014, 2)
    p.rod((-1.57, 0.244, 0.377), (1.57, 0.244, 0.377), 0.04, "bronze", 9)
    for s in (-1.0, 1.0):
        q = p.place((1.491 * s, 0.237, 0.256))
        panel(q, 0.0, 0.064, 0.0, 0.402, 0.273, 0.214, "lime", 0.049, 0.014, 2)
        rosette(q, 0.0, 0.195, 0.0, 0.082, "blue", 4)
        rosette(q, 0.0, 0.208, 0.0, 0.049, "brass", 4)
    # Spring-loaded centre latch. The two small bands hold either
    # end of its narrow rack and a curved keeper covers the top end.
    panel(p, 0.0, 0.223, 0.558, 0.184, 0.171, 0.912, "bronze", 0.061, 0.011, 2)
    for z in (0.221, 0.837):
        panel(p, 0.0, 0.322, z, 0.269, 0.108, 0.096, "clay", 0.039, 0.008, 2)
    q = p.front(0.0, 0.283, 0.537)
    q.disc((0.0, 0.0, 0.011), 0.271, 0.115, "iron", 18, 0.013)
    rim(q, 0.249, 0.036, 0.081, 0.108, "brass", 21)
    boss(q, (0.0, 0.0, 0.077), 0.159, "blue", 7)
    for j in (-3, -2, -1, 1, 2, 3):
        t = 0.311 * j
        x, z = 1.521 * np.sin(t), 0.247 + 0.818 * np.cos(t)
        rosette(p, x, 0.359, z, 0.059, "clay", 4)


def crest(work, broad=False):
    """A course of lapped tiles over one complete clerestory."""
    p = work.art
    a = 3.258 if broad else 2.481
    n = 19 if broad else 15

    # Sweep the lintel along a shallow parabolic crown. Stop short of
    # the eaves. A stepped clay course and the copper rain bead stand
    # proud of the high frame's interior cove.
    def row(t, d, z):
        return point(t * a, d, 0.294 * (1.0 - t * t) + z)

    t = np.linspace(-1.0, 1.0, n * 3 + 1)
    spring(p, row(t, 0.115, 0.197), 0.298, 0.362, "sand", bevel=0.039)
    spring(p, row(t, 0.251, 0.104), 0.072, 0.200, "clay", bevel=0.015)
    spring(p, row(t, 0.195, 0.358), 0.113, 0.523, "lime", bevel=0.022)
    spring(p, row(t, 0.402, 0.306), 0.045, 0.089, "bronze", bevel=0.008)
    glaze = "blue" if broad else "clay"
    for j in range(n):
        u = (j + 0.5) * 2.0 / n - 1.0
        col = "lime" if j % 2 else glaze
        t = np.linspace(u - 0.921 / n, u + 0.921 / n, 4)
        spring(p, row(t, 0.312, 0.223), 0.133, 0.076, col, bevel=0.011)
        if j % 2 == 0:
            x, y, z = row(u, 0.354, 0.223)
            rosette(p, x, y, z, 0.051, "lime", 4)
    for s in (-1.0, 1.0):
        q = p.place((s * (a - 0.062), 0.0, 0.242), mirror=s < 0.0)
        panel(q, 0.0, 0.105, 0.0, 0.347, 0.291, 0.465, "sand", 0.083, 0.018, 2)
        q.tile((0.0, 0.172, 0.144), (0.448, 0.489, 0.147), "lime", 0.043, 0.013, 3)
        panel(q, 0.034, 0.304, -0.034, 0.268, 0.19, 0.297, glaze, 0.065, 0.019, 3)
        boss(q.front(0.032, 0.384, -0.033), (0.0, 0.0, 0.0), 0.112, "bronze", 5)
    panel(p, 0.0, 0.237, 0.487, 0.469, 0.392, 0.343, "sand", 0.067, 0.023, 3)
    panel(p, 0.0, 0.297, 0.637, 0.577, 0.365, 0.114, glaze, 0.041, 0.011, 2)
    rosette(p, 0.0, 0.442, 0.467, 0.134, glaze, 4)
    rosette(p, 0.0, 0.477, 0.467, 0.066, "lime", 4)
