"""Thin ceramic straps lapping the rectangular steel shop-window stops.

Each end is a single unbroken physical assembly, seated over the old steel
bead and extending above or outside the aperture only. Recessed bolts on
the light side allow a pane to be removed from inside the building.
"""

import numpy as np

from ..kharis_windworks.clay import point
from .bench import panel, rosette


def bead(work, right=False):
    # Origin 83 mm outboard of the clear opening, at head height.
    # Work from left end to right, mirror the whole relief for the far end.
    p = work.art.place(mirror=right)

    def cheek(y, a, b):
        return point([-0.052, a, 0.067, 0.047, b, -0.052], y, [0.179, 0.172, 0.039, 0.014, -0.132, -0.132])

    p.loft(
        [cheek(y, a, b) for y, a, b in ((-0.054, 0.926, 0.021), (0.078, 0.926, 0.021), (0.105, 0.841, 0.018))],
        "sand",
        smooth=False,
    )
    # A low contact bed along the steel. Seal the lower return and
    # build up the upper heel with a second angular inlay.
    panel(p, 0.0, 0.024, -0.891, 0.098, 0.142, 1.894, "sand", 0.026, 0.009, 2)
    panel(p, 0.0, 0.082, -0.098, 0.107, 0.115, 0.514, "clay", 0.032, 0.014, 2)
    panel(p, 0.0, 0.074, -1.791, 0.106, 0.104, 0.264, "clay", 0.038, 0.009, 3)
    for j, z in enumerate(np.linspace(-1.569, -0.413, 7)):
        glaze = "blue" if j % 2 else "lime"
        panel(p, 0.0, 0.111, z, 0.091, 0.091, 0.194 if j % 2 else 0.157, glaze, 0.043, 0.007, 3)
        rosette(p, 0.0, 0.158, z, 0.038, "lime" if j % 2 else "blue", 4)
    # A straight weather cap fitted over the arched lower return.
    # 53 mm of projection above the light stops leaves the pane clear.
    panel(p, 0.493, 0.022, 0.118, 1.064, 0.186, 0.123, "lime", 0.034, 0.008, 2)
    panel(p, 0.481, 0.099, 0.136, 0.982, 0.091, 0.056, "clay", 0.024, 0.007, 3)
    for x in (0.147, 0.371, 0.595, 0.819):
        rosette(p, x, 0.149, 0.129, 0.029, "brass", 6)
    for z in (0.092, -0.211, -1.797):
        rosette(p, 0.0, 0.133 if z < 0.0 else 0.151, z, 0.046, "lime", 4)
        rosette(p, 0.0, 0.145 if z < 0.0 else 0.164, z, 0.023, "bronze", 6)
