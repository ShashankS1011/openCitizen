"""Tie the equipment into continuous pedestrian-scale architecture.
The same carrying section can serve a single cabinet or two process bays.
"""

from __future__ import annotations

from ..footings.relief import rib
from .joints import duct


def _lintel(p, w):
    # Continuous folded lower return. Brackets carry the outboard rain channel.
    p.loft(
        [
            [
                (x, y, z)
                for y, z in (
                    (0.217, -0.008),
                    (0.481, -0.008),
                    (0.49, 1.192),
                    (0.361, 1.292),
                    (0.197, 1.291),
                    (0.121, 0.707),
                )
            ]
            for x in (-w * 0.5, w * 0.5)
        ],
        p.slate,
        True,
    )
    p.box(0.0, 0.288, 1.288, w - 0.036, 0.204, 0.076, p.graphite)
    p.box(0.0, 0.337, 1.325, w - 0.035, 0.052, 0.038, p.brass)
    p.box(0.0, 0.196, 1.284, w - 0.126, 0.075, 0.049, p.tire)
    p.box(0.0, 0.203, 1.311, w * 0.894, 0.027, 0.021, p.amber)
    for j in range(9):
        x = w * (j - 4) / 9.0
        p.beam((x, 0.089, 0.14), (x, 0.195, 1.084), 0.069, p.tire, depth=0.131)
    for sign in (-1.0, 1.0):
        u = p.moved(sign * (w * 0.5 - 0.385))
        u.taper(
            0.0,
            0.25,
            0.0,
            0.411,
            0.478,
            0.042,
            [(-0.009, 0.0), (0.375, 0.0), (0.474, 0.057), (1.163, 0.093), (1.286, 0.105)],
            p.graphite,
            True,
            1,
        )
        # Strip fixtures recessed into the soffit, shielded at street height.
        p.box(sign * 0.228 * w, 0.132, 0.928, 0.29 * w, 0.068, 0.157, p.tire)
        p.box(sign * 0.228 * w, 0.099, 0.93, 0.26 * w, 0.034, 0.099, p.warm)


def lip(p):
    _lintel(p, 5.472)


def tie(p):
    _lintel(p, 6.298)


def _toe(p, w):
    p.taper(
        0.0, 0.086, 0.0, w, 0.166, 0.033, [(-0.011, 0.0), (0.513, 0.0), (0.542, 0.028)], p.tire, True, 1
    )
    p.box(0.0, 0.088, 0.536, w - 0.058, 0.061, 0.026, p.weathered)
    for i in (-1.0, 1.0):
        p.box(i * (0.5 * w - 0.294), 0.088, 0.534, 0.345, 0.09, 0.031, p.bronze)


def shoe(p):
    _toe(p, 5.448)


def plinth(p):
    _toe(p, 6.289)


def joint(p):
    # Sacrificial nose at the foot of a cast steel elbow.
    rib(
        p,
        [
            (0.014, 0.0, 0.747, 0.487),
            (0.374, 0.0, 0.633, 0.686),
            (0.71, 0.0, 0.491, 0.532),
            (1.694, 0.0, 0.5, 0.537),
            (2.111, 0.0, 0.717, 0.992),
            (2.289, 0.0, 0.736, 0.99),
        ],
        p.slate,
        solid=True,
    )
    p.box(0.0, 1.187, 0.545, 0.308, 0.961, 0.069, p.darkport, cut=0.092)
    p.box(0.0, 1.178, 0.592, 0.099, 0.765, 0.047, p.weathered, cut=0.042)
    p.box(0.0, 1.178, 0.617, 0.033, 0.642, 0.021, p.brass)
    p.box(0.0, 0.373, 0.634, 0.697, 0.186, 0.149, p.graphite, True, cut=0.038)
    p.box(0.0, 0.373, 0.713, 0.334, 0.063, 0.039, p.orange)
    p.drum(0.0, 2.17, 0.978, 0.109, 0.109, 0.087, p.tire, 12)
    p.drum(0.0, 2.17, 1.017, 0.062, 0.062, 0.036, p.steel, 6)


def upright(p):
    # A deep haunch over each break in the gantry. Its inclined working chord
    # tapers at the upper joint to receive the rolled service channels.
    rib(
        p,
        [
            (0.019, 0.0, 0.72, 1.399),
            (0.874, 0.0, 0.632, 1.505),
            (2.77, 0.0, 0.411, 1.051),
            (7.258, 0.0, 0.569, 0.73),
            (8.38, 0.0, 0.699, 0.865),
            (9.701, 0.0, 0.359, 0.462),
            (10.19, 0.0, 0.131, 0.225),
        ],
        p.graphite,
        solid=True,
    )
    rib(
        p,
        [
            (0.046, 0.0, 0.35, 1.422),
            (0.82, 0.0, 0.347, 1.532),
            (2.71, 0.0, 0.201, 1.079),
            (7.227, 0.0, 0.226, 0.776),
            (8.42, 0.0, 0.298, 0.893),
        ],
        p.steel,
        back=0.686,
    )
    p.beam((0.0, 2.72, 1.093), (0.0, 7.195, 0.785), 0.079, p.brass)
    for hand in (-1.0, 1.0):
        q = p.moved(x=0.281 * hand)
        duct(q, (0.0, 1.24, 0.647), (0.0, 8.26, 0.647), 0.068, p.oxide)
    for h, d in ((1.057, 1.389), (8.379, 0.811)):
        p.box(0.0, h, d, 0.699, 0.293, 0.253, p.slate, cut=0.064)
        p.box(0.0, h, d + 0.126, 0.369, 0.078, 0.037, p.amber)


def jacket(p):
    """Two welded radiator banks and their insulated collector lines."""
    p.box(0.0, 1.133, 0.094, 11.782, 2.237, 0.21, p.tire, True, cut=0.261)
    for i in range(5):
        y = 0.403 + i * 0.365
        r = 0.112 if i % 2 else 0.147
        duct(p, (-5.703, y, 0.369), (5.703, y, 0.369), r, p.slate if i % 2 else p.bronze)
    p.solid(0.0, 1.118, 0.315, 11.423, 1.865, 0.395, cut=0.108)
    for i in range(-7, 8):
        x = 0.742 * i
        lean = 0.106 if i > 0 else -0.106
        u = p.moved(x=x)
        rib(
            u,
            [
                (0.079, 0.0, 0.291, 0.351),
                (0.297, 0.021, 0.216, 0.615),
                (1.746, lean, 0.157, 0.64),
                (2.146, 0.0, 0.33, 0.42),
            ],
            p.graphite,
            back=0.17,
        )
        u.beam((0.021, 0.315, 0.613), (lean, 1.741, 0.648), 0.057, p.weathered)
        if i % 5 == 0:
            u.box(0.0, 1.124, 0.568, 0.514, 1.996, 0.201, p.cobalt, True, cut=0.11)
            for j in range(4):
                u.box(0.0, 0.549 + 0.36 * j, 0.676, 0.331, 0.061, 0.036, p.amber if i == 0 else p.steel)
    for sign in (-1.0, 1.0):
        p.box(0.0, 1.13 + sign * 1.007, 0.384, 11.636, 0.176, 0.374, p.slate, True, cut=0.051)
        p.box(5.704 * sign, 1.114, 0.385, 0.369, 1.966, 0.423, p.graphite, True, cut=0.069)


def brake(p):
    """Dock bumper under the retained stainless outlet line."""
    p.taper(
        0.0,
        0.278,
        0.0,
        5.453,
        0.519,
        0.113,
        [(-0.007, 0.0), (0.316, 0.014), (0.524, 0.073)],
        p.graphite,
        True,
        2,
    )
    p.box(0.0, 0.32, 0.518, 4.951, 0.174, 0.073, p.tire)
    for j in range(-4, 5):
        p.box(0.516 * j, 0.322, 0.556, 0.377, 0.056, 0.023, p.weathered if j % 3 else p.bronze)


def yoke(p):
    """Short tension leg beside a high air intake."""
    rib(
        p,
        [
            (0.027, 0.0, 0.718, 1.266),
            (0.702, 0.0, 0.607, 0.932),
            (2.51, 0.0, 0.317, 0.642),
            (5.54, 0.0, 0.511, 0.772),
            (6.49, 0.0, 0.718, 1.091),
            (6.98, 0.0, 0.491, 0.359),
        ],
        p.weathered,
        solid=True,
    )
    p.beam((0.0, 2.53, 0.653), (0.0, 5.55, 0.781), 0.093, p.oxide)
    p.box(0.0, 6.431, 1.08, 0.471, 0.145, 0.085, p.graphite)
    p.box(0.0, 6.438, 1.121, 0.252, 0.068, 0.032, p.amber)


def cowl(p):
    """A pressure recovery hood placed above the existing heat discharge."""
    p.taper(
        0.0, 1.833, 0.0, 5.53, 3.576, 0.304, [(-0.01, 0.0), (0.21, 0.0), (0.26, 0.05)], p.slate, True
    )
    p.box(0.0, 1.728, 0.238, 4.945, 2.824, 0.151, p.darkport, True, cut=0.246)
    for sign in (-1.0, 1.0):
        u = p.moved(sign * 1.237, side=sign)
        for j in range(4):
            v = u.moved(x=0.537 * (j - 1.5))
            rib(
                v,
                [
                    (0.472, 0.0, 0.38, 0.438),
                    (0.968, 0.024, 0.195, 0.962),
                    (2.355, 0.072, 0.124, 0.589),
                    (2.94, 0.1, 0.282, 0.511),
                ],
                p.weathered,
                back=0.28,
                solid=True,
            )
            v.box(0.095, 2.891, 0.514, 0.181, 0.069, 0.084, p.amber if j in (0, 2) else p.trim)
    p.taper(
        0.0,
        0.291,
        0.0,
        5.528,
        0.558,
        0.111,
        [(0.0, 0.0), (0.535, 0.0), (1.407, 0.099)],
        p.cobalt,
        True,
        2,
    )
    p.box(0.0, 0.187, 1.384, 4.949, 0.112, 0.147, p.bronze)
    p.box(0.0, 0.19, 1.456, 4.418, 0.068, 0.039, p.warm)
    p.taper(
        0.0,
        3.293,
        0.0,
        5.198,
        0.669,
        0.19,
        [(0.051, 0.0), (0.378, 0.0), (0.689, 0.119)],
        p.graphite,
        True,
    )
    p.box(0.0, 3.296, 0.678, 4.571, 0.194, 0.091, p.slate)
