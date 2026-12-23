"""A double-height passage with a visible load path into the central vault."""

from ....waterfront_mesh import rect
from ...crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    DARK,
    HONEY,
    ICE,
    INK,
    IRON,
    PEARL,
    SLATE,
    SPAR,
)
from .stones import IVORY, JADE, WOOD


def rib(m, guide, size, depth, coat, *, solid=False):
    """Sweep an unbroken horizontal section through a rising spine."""
    m.loft(
        [
            rect(x, y, z, size * scale, depth, min(size * 0.18, depth * 0.17))
            for x, y, z, scale in guide
        ],
        coat,
        solid,
    )


def portal(q):
    """Four ceremonial entrances. The inside leaf forks over the public path."""
    for side in (1.0, -1.0):
        p = q.moved(side=side)
        p.taper(
            14.12,
            -89.427,
            0.288,
            5.78,
            6.41,
            1.28,
            [(0.0, 0.0), (0.381, 0.0), (0.824, 0.318), (1.273, 0.502), (1.493, 0.783)],
            IRON,
            True,
        )
        p.box(14.12, -89.427, 1.305, 4.97, 5.51, 0.217, BRASS, cut=0.83)
        spines = [
            (14.02, -89.76, 1.65, 1.0),
            (13.754, -90.341, 6.383, 0.699),
            (13.12, -90.833, 10.53, 0.746),
            (11.532, -90.78, 14.14, 0.907),
            (8.63, -90.317, 17.41, 0.844),
            (4.17, -89.64, 20.265, 1.427),
            (3.79, -89.082, 21.883, 1.713),
        ]
        rib(p, spines, 3.034, 3.735, PEARL, solid=True)
        rib(p, [(x - 0.047, y - 1.805, z, k) for x, y, z, k in spines], 1.936, 0.322, BLUE)
        rib(p, [(x - 0.053, y - 1.992, z, k) for x, y, z, k in spines], 0.533, 0.113, BRASS)
        rib(p, [(x - 0.048, y - 2.064, z, k) for x, y, z, k in spines], 0.172, 0.081, JADE)
        lower = [
            (11.794, -88.399, 0.302, 1.147),
            (11.643, -88.282, 2.194, 1.0),
            (11.223, -88.25, 8.213, 0.883),
            (9.975, -88.29, 11.385, 0.842),
            (7.44, -88.38, 14.373, 0.889),
            (4.817, -88.599, 15.819, 1.507),
        ]
        rib(p, lower, 1.314, 3.453, BRASS, solid=True)
        rib(p, [(x - 0.364, y - 1.798, z, k) for x, y, z, k in lower], 0.289, 0.213, HONEY)
        for z in (3.2, 3.7, 4.2, 4.7, 5.2):
            p.box(14.04, -91.042, z, 3.063, 1.839, 0.114, DARK, cut=0.28)
        # The splayed arch ribs bridge the gap to the two real upper floors.
        p.beam(
            (8.785, -89.827, 17.319), (13.98, -86.77, 20.363), 1.313, SLATE, depth=1.347, solid=True
        )
        p.beam((7.879, -89.147, 14.196), (13.44, -85.423, 17.592), 0.541, ALLOY, solid=True)
        p.beam(
            (8.713, -87.41, 14.807), (7.694, -91.217, 10.286), 0.381, BRASS, depth=0.623, solid=True
        )
    # Projecting split canopy with the same narrow ridge as the shaft.
    for i in range(-5, 6):
        x = i * 1.846
        bottom = 10.208 + 0.086 * (5 - abs(i)) ** 1.54
        reach = 8.34 - abs(i) * 0.714
        q.box(x, -86.244 - 0.5 * reach, bottom, 1.793, reach, 0.467, BLUE, True, cut=0.221)
        q.box(x, -86.244 - reach, bottom, 1.745, 0.297, 0.567, BRASS, True, cut=0.091)
        q.box(x, -85.959 - reach, bottom - 0.307, 1.344, 0.499, 0.125, ICE if not i % 2 else ALLOY)
        q.box(x, -85.944 - 0.5 * reach, bottom - 0.263, 0.296, reach - 0.534, 0.208, DARK, True)
    for side in (-1.0, 1.0):
        q.beam(
            (side * 10.088, -87.51, 10.109),
            (0.0, -87.51, 11.118),
            0.522,
            ALLOY,
            depth=0.535,
            solid=True,
        )
        q.beam(
            (side * 9.586, -91.049, 10.232),
            (0.0, -91.049, 11.116),
            0.358,
            SPAR,
            depth=0.676,
            solid=True,
        )
    # Crown vents span between fork heads. The cut below them remains open.
    for z, width, coat in (
        (15.743, 12.17, SPAR),
        (16.292, 13.195, ALLOY),
        (16.859, 14.49, SPAR),
        (17.201, 15.16, DARK),
        (17.541, 15.772, BRASS),
        (18.102, 16.25, SPAR),
    ):
        q.box(0.0, -88.901, z, width, 3.441, 0.424, coat, True, cut=0.13)
    q.box(0.0, -90.678, 15.758, 8.42, 0.117, 0.167, IVORY)
    q.box(0.0, -87.862, 19.968, 10.041, 4.664, 3.45, DARK, True, cut=0.497)
    for i in range(-5, 6):
        q.box(i * 0.753, -90.183, 19.915, 0.249, 0.493, 2.94 - 0.344 * abs(i), ALLOY)
    q.box(0.0, -90.425, 19.91, 0.418, 0.176, 3.102, HONEY)


def vault(q):
    # Each transverse arch grows out of two structural cores. These bays
    # leave a deep through-view into the public rooms and to the far street.
    for y in (-81.1, -62.33, -49.6, -28.29):
        for side in (1.0, -1.0):
            p = q.moved(y=y, side=side)
            heavy = y == -81.1
            x = 12.756 if not heavy else 14.29
            if not heavy:
                p.taper(
                    x,
                    0.0,
                    0.333,
                    3.377,
                    2.474,
                    0.48,
                    [(0.0, 0.0), (0.385, 0.0), (0.547, 0.13), (1.181, 0.21), (1.42, 0.442)],
                    SLATE,
                    True,
                )
            body = [
                (x, 0.0, 0.318, 1.53),
                (x - 0.194, 0.0, 2.107, 0.863),
                (x - 0.329, 0.0, 8.455, 0.752),
                (x - 0.945, 0.0, 12.396, 0.884),
                (x - 2.276, 0.0, 15.85, 1.059),
                (6.61, 0.0, 18.918, 1.893),
                (2.736, 0.0, 20.749, 2.72),
            ]
            rib(p, body, 1.539, 1.422, SLATE, solid=True)
            rib(p, [(a - 0.478 * b, c - 0.745, h, b) for a, c, h, b in body], 0.449, 0.228, BRASS)
            p.box(x - 0.738, 0.0, 5.57, 0.272, 0.965, 5.87, SPAR, True)
            p.box(x - 0.901, 0.0, 5.841, 0.137, 0.452, 4.449, JADE if heavy else IVORY)
            p.beam((x - 0.616, 0.0, 11.41), (x + 0.538, 0.0, 13.381), 0.428, PEARL, depth=0.713)
        q.box(0.0, y, 20.951, 12.26, 1.786, 1.463, BLUE, True, cut=0.31)
        q.box(0.0, y, 20.177, 8.641, 1.295, 0.276, BRASS, cut=0.31)
        q.box(0.0, y, 19.992, 6.881, 0.326, 0.149, HONEY)
    # Narrow long brass rebates and a succession of overhead ceiling ports.
    for x in (-9.11, 9.11):
        q.box(x, -52.67, 21.15, 0.646, 68.38, 1.184, ALLOY, True)
        q.box(x, -52.67, 20.516, 0.368, 68.21, 0.179, BRASS)
    for i in range(8):
        y = -23.98 - i * 7.671
        q.box(0.0, y, 21.418, 15.776, 7.412, 0.423, INK, cut=0.955)
        q.box(0.0, y, 21.163, 13.77, 6.211, 0.211, SPAR, cut=1.465)
        for x in (-5.42, 5.42):
            q.box(x, y, 20.977, 0.586, 5.26, 0.37, WOOD, cut=0.254)
            q.box(x, y, 20.767, 0.263, 4.773, 0.163, IVORY)
