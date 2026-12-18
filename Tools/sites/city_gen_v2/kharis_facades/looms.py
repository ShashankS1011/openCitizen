"""The dyed sashes dry together at the outer cedar rail.

An older indigo runner lies over the main bar. Three half-width lengths
hang behind beside two wound bolts. The cloth follows the load of each
strip, with a stitched seam, unequal fringe and a little inward curl.
"""

from math import pi

import numpy as np

from ..kharis_windworks.canopy import cloth
from ..kharis_windworks.clay import path, point
from .bench import panel, plank, rosette


def _bar(p, x, side):
    q = p.place((x, 0.0, 0.0))
    panel(q, 0.0, 0.046, 1.731, 0.217, 0.183, 2.283, "timber", 0.066, 0.016, 3)
    for z in (0.81, 1.947, 2.697):
        panel(q, 0.0, 0.144, z, 0.267, 0.081, 0.163, "bronze", 0.052, 0.009, 2)
        rosette(q, 0.0, 0.189, z, 0.057, "brass", 6)
    q.brace((0.0, 0.026, 2.57), (0.0, 1.126, 2.46), 0.119, 0.117, "timber", bevel=0.017)
    q.brace((0.0, 0.067, 2.61), (0.0, 0.873, 2.588), 0.12, 0.087, "timber", bevel=0.011)
    q.tube(
        path((0.0, 0.072, 1.797), (0.0, 0.437, 2.218), (0.0, 0.546, 2.44), (0.0, 1.042, 2.447), n=14),
        0.061,
        "bronze",
        10,
    )
    q.brace((0.0, 0.101, 0.741), (0.0, 0.407, 0.579), 0.112, 0.137, "timber", bevel=0.013)
    q.rod((0.0, 0.456, 0.482), (0.0, 0.425, 0.795), 0.081, "bronze", 13)
    q.tile((0.0, 0.256, 0.481), (0.171, 0.728, 0.128), "timber", 0.032, 0.008, 2)
    for y in (0.214, 0.713, 1.061):
        q.tile((0.0, y, 2.557 - 0.084 * y), (0.143, 0.083, 0.179), "bronze", 0.024, 0.006, 1)
        s = q.place((0.0, y, 2.557 - 0.084 * y), pitch=90.0)
        s.disc((0.0, 0.0, side * 0.071), 0.047, 0.026, "brass", 8, 0.004)


def _bend(x, y, z, w, length, phase, front=True):
    """Map row parameter t=0 onto the hanger. The negative part rolls behind."""

    def hang(u, t):
        t = np.asarray(t)
        p = phase
        side = np.maximum(0.0, t)
        ang = np.minimum(0.0, t) * pi
        a = np.sin(8.0 * u + p + side * 1.57) * 0.024 + np.sin(17.0 * u + p) * 0.009
        reach = 0.081 * np.cos(ang) + a * 0.28 + 0.025 * side * np.cos(12.0 * u + side + 0.34 * p)
        reach += 0.037 * side * np.sin(u * 3.0 + t * 2.0 + p) + 0.04 * side * np.cos(3.1 * side + 0.74 * p)
        if front:
            reach += 0.064 * np.sin(side * 2.6)
        offset = 0.093 * np.sin(ang) - side * length * (1.0 + 0.025 * u + 0.015 * np.sin(3.0 * u + 0.3 * p))
        offset += 0.044 * side * u * u + 0.014 * side * np.sin(21.0 * u + p)
        return point(
            x + u * w * 0.5 * (1.0 - 0.03 * side) + 0.053 * side * np.cos(p + side), y + reach, z + offset
        )

    return hang


def _drape(p, x, y, z, w, length, base, hem, phase, n=16, front=True):
    q = _bend(x, y, z, w, length, phase, front)
    for lo, hi, count, coat in (
        (-1.0, 0.0, 10, base),
        (0.0, 0.68, 10, base),
        (0.68, 0.706, 2, hem),
        (0.706, 0.812, 3, base),
        (0.812, 0.869, 2, "linen"),
        (0.869, 0.912, 2, hem),
        (0.912, 0.953, 2, base),
        (0.953, 1.0, 2, "linen"),
    ):
        u, t = np.meshgrid(np.linspace(-1.0, 1.0, n + 1), np.linspace(lo, hi, count))
        cloth(p, q(u, t), coat, 0.013)
    us = np.linspace(-1.0, 1.0, n + 1)
    for t in (-1.0, 0.0, 1.0):
        p.tube(q(us, t), 0.013, "reed", 6)
    if front:
        # Warp the embroidered chevrons through the same hanging surface.
        # The two side wefts follow each fold without floating in front.
        for sign in (-1.0, 1.0):
            u = np.linspace(-1.0, 1.0, 27)
            for height, colour in ((0.351, "linen"), (0.398, "madder"), (0.445, "linen")):
                t = height + sign * 0.106 * (1.0 - np.abs(u))
                p.tube(q(u, t) + [0.0, 0.008, 0.0], 0.013, colour, 6)
    for j, u in enumerate(us):
        if j % 2:
            continue
        a = q(u, 1.0)
        p.rod(a, a + np.array([0.014 * np.sin(j + phase), 0.007, -0.084 - 0.026 * np.cos(j)]), 0.012, hem, 5)


def _bolt(p, x, y, z, r, lean, coat):
    q = p.place((x, y, z), pitch=lean)
    q.disc((0.0, 0.0, 0.322), r, 0.704, coat, 17, 0.016)
    q.disc((0.0, 0.0, 0.327), r * 0.38, 0.776, "timber", 11, 0.006)
    for z in (0.104, 0.536):
        q.disc((0.0, 0.0, z), r * 1.057, 0.043, "linen", 15, 0.003)
        q.disc((0.0, 0.0, z + 0.028), r * 1.046, 0.012, "reed", 15, 0.001)
    # Visible turn of the cloth at the top edge.
    a = np.linspace(0.0, 4.0 * pi, 31)
    r = np.linspace(r * 0.414, r * 0.921, len(a))
    q.tube(point(r * np.cos(a), r * np.sin(a), 0.671), 0.006, "linen", 5)


def looms(work, *, sailcloth=False):
    p, c = work.art, work.body
    for s in (-1.0, 1.0):
        _bar(p, 1.476 * s, s)
    p.tile((0.0, 0.213, 0.616), (3.237, 0.637, 0.114), "timber", 0.056, 0.009, 2)
    p.rod((-1.579, 0.427, 2.494), (1.579, 0.427, 2.494), 0.066, "timber", 14)
    p.rod((-1.588, 0.973, 2.47), (1.588, 0.973, 2.47), 0.073, "timber", 14)
    p.rod((-1.571, 0.427, 0.974), (1.571, 0.427, 0.974), 0.032, "bronze", 12)
    for s in (-1.0, 1.0):
        p.rod((1.472 * s, 0.421, 0.72), (1.47 * s, 0.427, 1.06), 0.039, "bronze", 8)
        p.rod((1.458 * s, 0.973, 2.47), (1.639 * s, 0.973, 2.47), 0.084, "brass", 10)
    for j, x in enumerate(np.linspace(-1.594, 1.594, 19)):
        y = 1.049 + 0.064 * np.sin(3.0 * j)
        p.brace((x, -0.02, 2.931), (x, y, 2.663), 0.155, 0.094, "timber", bevel=0.014)
    for y, z in ((0.141, 2.835), (0.476, 2.743), (0.95, 2.622)):
        p.tile((0.0, y, z), (3.369, 0.142, 0.14), "timber", 0.023, 0.007, 2)
    if sailcloth:
        _drape(p, -0.994, 0.427, 2.494, 0.65, 0.899, "reed", "indigo", 3.337, 16, False)
        _drape(p, 0.385, 0.427, 2.494, 0.547, 0.771, "madder", "linen", 3.379, 14, False)
        _drape(p, 1.011, 0.427, 2.494, 0.459, 1.106, "indigo", "linen", 2.154, 14, False)
        _drape(p, -0.798, 0.973, 2.47, 1.112, 1.502, "canvas", "madder", 3.223, 22, True)
    else:
        _drape(p, -0.912, 0.427, 2.494, 0.772, 1.231, "madder", "reed", 0.537, 16, False)
        _drape(p, 0.324, 0.427, 2.494, 0.516, 1.028, "linen", "madder", 2.38, 14, False)
        _drape(p, 0.967, 0.427, 2.494, 0.499, 0.834, "reed", "indigo", 3.796, 12, False)
        _drape(p, -0.176, 0.973, 2.47, 0.747, 1.638, "indigo", "reed", 0.884, 21, True)
    for j, (x, y, lean, r) in enumerate(
        (
            (0.37, 0.205, 4.0, 0.15),
            (0.716, 0.228, 4.8, 0.163),
            (0.093, 0.188, -3.4, 0.107),
            (1.072, 0.211, 5.2, 0.161),
            (-0.927, 0.184, -3.1, 0.117),
        )
    ):
        _bolt(p, x, y, 0.695, r, lean, ("linen", "madder", "reed", "indigo", "linen")[j])
    # Do not turn the waist-high rail into overhead collision. Follow the
    # drawn cloth and shelf, leaving the air underneath free.
    plank(c, 0.0, 0.239, 0.583, 3.153, 0.549, 0.145, "iron")
    plank(c, 0.0, 0.243, 1.524, 2.999, 0.487, 1.791, "iron")
    if sailcloth:
        plank(c, -0.789, 0.839, 1.595, 1.12, 0.492, 1.571, "iron")
    else:
        plank(c, -0.176, 0.823, 1.524, 0.771, 0.454, 1.625, "iron")
