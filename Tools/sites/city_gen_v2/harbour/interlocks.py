"""Short trains of interlocking surge castings in front of the sill.

The pyramidal keys are anchored on a submerged saddle, never placed at
the mean height of the sea. Choose only wide runs between pressure ribs.
The casting at the turn of the sill is taller, with a heavy lift recess.
"""

from __future__ import annotations

import math
import numpy as np

from . import shallows as s
from .metal import CONCRETE, shell


def positions():
    for reach, x, variant in (
        (s.WEST, -225.0, 0),
        (s.WEST, -211.0, 1),
        (s.WEST, -179.0, 1),
        (s.WEST, -169.5, 0),
        (s.WEST, -130.7, 0),
        (s.WEST, -107.0, 1),
        (s.EAST, 471.7, 1),
        (s.EAST, 493.0, 0),
        (s.EAST, 519.0, 1),
        (s.EAST, 545.2, 0),
        (s.EAST, 558.2, 1),
        (s.EAST, 594.0, 0),
    ):
        start = s.row(reach, x - 2.91)[19]
        end = s.row(reach, x + 2.91)[19]
        t = end - start
        yaw = math.degrees(math.atan2(t[1], t[0]))
        pose = s.row(reach, x)[19] + reach.origin
        yield ("keys" if not variant else "crest"), (*pose, yaw)


def saddle(m):
    # Two caissons, stepped and bevelled where the current returns.
    shell(
        m,
        [
            (0.0, -1.036, -11.732, 5.372, 4.464, 0.733),
            (0.0, -1.247, -2.589, 6.314, 4.856, 0.669),
            (0.0, -0.859, -1.166, 6.24, 3.743, 0.464),
            (0.0, -0.461, -0.346, 5.988, 2.599, 0.219),
        ],
        CONCRETE,
        True,
    )
    shell(
        m,
        [
            (0.134, -3.354, -11.26, 4.958, 2.453, 0.511),
            (0.171, -3.666, -2.678, 5.708, 3.414, 0.775),
            (0.247, -3.282, -1.312, 5.677, 2.758, 0.677),
            (0.263, -3.184, -1.148, 5.613, 2.395, 0.519),
        ],
        m.tire,
        True,
    )
    m.box(0.286, -3.397, -1.219, 5.193, 2.386, 0.387, CONCRETE, True, cut=0.473)
    m.box(0.023, -0.824, -0.384, 5.873, 2.321, 0.392, m.tire, True, cut=0.327)


def mould(m, origin, scale, yaw, pitch, roll, turned):
    """A tapered four-legged casting with recessed socket on its upper leg."""
    a, b, c = np.deg2rad([yaw, pitch, roll])
    r1 = np.float64(((math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0), (0, 0, 1)))
    r2 = np.float64(((math.cos(b), 0, -math.sin(b)), (0, 1, 0), (math.sin(b), 0, math.cos(b))))
    r3 = np.float64(((1, 0, 0), (0, math.cos(c), math.sin(c)), (0, -math.sin(c), math.cos(c))))
    rot = r2 @ r3 @ r1
    legs = (
        np.array(
            (
                (0.942809, 0.0, -0.333333),
                (-0.471405, 0.816497, -0.333333),
                (-0.471405, -0.816497, -0.333333),
                (0.0, 0.0, 1.0),
            )
        )
        @ rot
    )
    for i, v in enumerate(legs):
        u = np.cross(legs[i - 1], v)
        u /= np.linalg.norm(u)
        w = np.cross(v, u)
        # Cast using an eight-facet taper, thicker on the curved edges
        # of the forward shoulder. The unpainted sides carry the salt.
        length = 1.597 if i == 3 and turned else 1.393

        def course(z, r):
            return [
                origin + scale * (z * v + r * (math.cos(q * math.pi * 0.25) * u + math.sin(q * math.pi * 0.25) * w))
                for q in range(8)
            ]

        sections = [
            course(-0.088, 0.667),
            course(0.562, 0.518),
            course(length - 0.126, 0.381),
            course(length - 0.054, 0.368),
            course(length, 0.313),
        ]
        m.loft(sections, CONCRETE)
        m.loft([course(0.015, 0.556), course(length, 0.324)], -1, True)
        if i == 3:
            m.loft([course(length - 0.058, 0.157), course(length + 0.033, 0.128)], m.tire)
            m.loft([course(length - 0.017, 0.071), course(length + 0.064, 0.071)], m.slate)
            if turned:
                m.loft([course(0.894, 0.487), course(0.976, 0.472)], m.bronze)


def build(m, turned=False):
    saddle(m)
    if turned:
        stones = (
            (-1.843, -0.926, 0.337, 1.118, -33.0, -23.0, -4.0),
            (1.305, -1.246, 0.206, 0.962, 86.0, 21.0, 11.0),
            (-1.026, -3.197, -0.667, 1.157, 43.0, -38.0, 7.0),
            (1.829, -3.793, -0.599, 0.947, -9.0, 18.0, 41.0),
        )
    else:
        stones = (
            (-1.677, -1.344, 0.167, 1.071, 22.0, 15.0, 14.0),
            (1.147, -0.984, 0.237, 1.212, -53.0, -12.0, -8.0),
            (-1.618, -3.97, -0.712, 0.869, 68.0, 27.0, -22.0),
            (1.208, -3.637, -0.436, 1.095, 42.0, -22.0, 10.0),
        )
    for x, y, z, *angles in stones:
        mould(m, np.array([x, y, z]), *angles, turned)
