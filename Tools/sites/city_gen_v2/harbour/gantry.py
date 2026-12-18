"""The east repair cradle, laid out around a clear water slot.

The mirrored arches carry a pair of deep runners. Along them the two
transverse carriages support slack recovery slings. A watch gallery and
off-centre service tower sit at the landward end, behind the lifting line.
"""

from __future__ import annotations

import numpy as np

from .metal import flank, bend, shell, CONCRETE
from . import slings, lookout, stoplogs, pressings


# X, Y, Z and the width and depth of the primary arch.
GIRDER = np.array(
    (
        (11.736, -6.927, 0.673, 3.356, 4.518),
        (11.528, -5.568, 4.221, 3.142, 3.979),
        (11.336, -4.971, 8.583, 2.897, 4.107),
        (11.037, -5.372, 12.692, 2.652, 3.915),
        (10.832, -6.627, 16.446, 2.648, 3.716),
        (10.639, -9.756, 20.809, 2.61, 3.342),
        (10.589, -14.311, 24.416, 2.342, 3.557),
        (10.471, -19.127, 26.159, 2.215, 3.179),
        (10.479, -24.215, 26.98, 2.167, 2.543),
        (10.496, -30.18, 27.287, 2.089, 2.167),
        (10.362, -35.881, 27.817, 1.978, 2.819),
        (10.176, -39.927, 29.164, 1.896, 2.289),
        (9.927, -43.676, 31.716, 1.338, 1.086),
        (9.759, -45.367, 33.184, 0.995, 0.398),
    )
)

HEEL = np.array(
    (
        (11.306, -23.476, 0.797, 3.186, 3.983),
        (11.607, -22.682, 3.961, 2.733, 3.47),
        (11.631, -21.301, 7.443, 2.606, 2.947),
        (11.512, -19.346, 10.659, 2.476, 2.627),
        (11.381, -16.329, 13.607, 2.156, 2.607),
        (11.118, -13.05, 15.597, 1.911, 2.517),
        (10.796, -6.893, 17.412, 1.741, 1.945),
    )
)

BRACE = np.array(
    (
        (11.686, -22.087, 5.671, 1.891, 2.689),
        (11.534, -22.531, 10.243, 1.853, 2.103),
        (11.39, -24.169, 14.495, 1.782, 2.013),
        (11.124, -27.931, 18.858, 1.606, 1.641),
        (10.862, -30.459, 21.082, 1.439, 1.394),
    )
)


def caissons(m):
    # Drive the two individual footings through the surveyed bed.
    for x, y, delta in ((11.732, -8.118, 2.0), (11.406, -23.721, 0.0)):
        p = m.moved(x, y)
        shell(
            p,
            [
                (0.0, -0.12, -18.811, 6.342, 8.472 + delta, 1.232),
                (0.0, -0.11, -5.702, 6.807, 9.221 + delta, 1.746),
                (0.0, -0.026, -2.211, 6.628, 9.543 + delta, 1.921),
                (0.0, 0.0, -1.242, 6.185, 8.839 + delta, 1.614),
            ],
            CONCRETE,
            True,
        )
        p.box(0.0, 0.0, -0.896, 6.537, 9.121 + delta, 0.862, m.slate, True, cut=1.845)
        p.box(0.0, 0.0, -0.257, 5.88, 8.777 + delta, 0.811, m.graphite, True, cut=1.579)
        p.box(0.0, 0.0, 0.198, 6.374, 8.428 + delta, 0.374, m.steel, True, cut=1.78)
        p.box(0.0, 0.0, 0.829, 5.817, 7.937 + delta, 1.319, m.graphite, True, cut=1.38)
        p.box(0.0, 0.0, 1.59, 5.173, 6.893 + delta, 0.622, m.slate, True, cut=1.476)
        p.box(0.0, 0.0, 1.813, 4.987, 6.997 + delta, 0.165, m.bronze, cut=1.433)
    # Clear sight through the two rows of feet.
    shell(
        m,
        [
            (11.63, -15.519, -1.757, 3.916, 6.741, 0.722),
            (11.557, -15.678, -1.106, 4.598, 9.046, 0.792),
            (11.519, -15.656, 0.323, 4.866, 10.717, 0.729),
        ],
        m.slate,
        True,
    )
    m.box(11.525, -15.559, 0.032, 4.97, 9.93, 0.614, m.graphite, cut=0.414)


def track(m):
    # Head, longitudinal runner, return crown and wallward stiffener.
    m.box(10.698, -27.114, 21.217, 2.371, 26.477, 2.697, m.graphite, True, cut=0.683)
    m.box(10.696, -27.011, 21.876, 2.694, 26.761, 1.641, m.slate, cut=0.657)
    m.box(10.698, -27.161, 19.847, 2.714, 26.333, 0.563, m.steel, True, cut=0.407)
    m.box(10.704, -27.268, 22.734, 2.928, 26.707, 0.576, m.steel, True, cut=0.571)
    m.box(10.812, -27.102, 20.808, 2.634, 26.721, 0.108, m.lit, cut=0.774)
    bent = np.array(
        [
            [10.604, -31.04, 22.348],
            [10.413, -35.448, 23.613],
            [10.159, -39.785, 26.276],
            [10.066, -43.227, 30.647],
            [9.89, -44.199, 32.146],
        ]
    )
    bend(
        m,
        bent,
        [1.754, 1.747, 1.628, 1.116, 0.719],
        [1.466, 1.422, 1.834, 0.881, 0.447],
        m.hull,
        cut=0.194,
        solid=True,
    )
    # Cap the back end against the other rib, preserving the arch's eye.
    m.beam((10.668, -14.262, 21.169), (10.885, -14.804, 14.167), 1.393, m.slate, depth=1.687, solid=True)
    m.beam((10.317, -14.127, 21.651), (11.261, -9.564, 15.275), 1.236, m.graphite, depth=1.418, solid=True)


def build(m):
    for side in flank(m):
        caissons(side)
        stoplogs.breast(side)
        stoplogs.ledge(side)
        for i, curve in enumerate((GIRDER, HEEL, BRACE)):
            pressings.rib(side, curve, i)
        pressings.cap(side)
        track(side)
    slings.build(m)
    lookout.build(m)
