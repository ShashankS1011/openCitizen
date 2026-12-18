"""Heat exchange on a courtyard wall.

A double skin of clay around a cold neck sheds the heat of the recirculator.
The lower fins and two side returns run to a covered service valve. All
three are carried by a continuous stone plinth. No extra sound or lights.
"""

from math import pi

import numpy as np

from ..kharis_street.sections import boss, ferrule
from ..kharis_windworks.clay import path, point
from .bench import panel, plank, rosette, stone


def half(p, profile, slots, steps=28, back=-0.047):
    """Elliptical half-turning with a flat back let into the wall."""
    a = np.linspace(0.0, pi, steps + 1)
    rings = np.asarray([point(r * np.cos(a), d * np.sin(a) + back, z) for z, r, d in profile])
    if isinstance(slots, str):
        slots = [slots] * (len(rings) - 1)
    if len(slots) != len(rings) - 1:
        raise ValueError("Mismatch between courses and finishes")
    # Keep the rim normals independent from the back closure.
    for i, mat in enumerate(slots):
        p.skin(rings[i : i + 2], mat)
    p.skin(rings[:, [-1, 0]], slots[0])
    p.lid(rings[0], slots[0], flip=True)
    p.lid(rings[-1], slots[-1])


def collar(p, z, r, d, h, coat, steps=28):
    b = min(0.026, h * 0.27)
    half(
        p,
        [
            (z - 0.5 * h, r - b, d - b),
            (z - 0.5 * h + b, r, d),
            (z + 0.5 * h - b, r, d),
            (z + 0.5 * h, r - b, d - b),
        ],
        coat,
        steps,
        back=-0.021,
    )


def _feeds(p, glaze):
    # The collector runs into a wall socket between the two return pipes.
    for s in (-1.0, 1.0):
        q = p.place(mirror=s < 0.0)
        panel(q, 1.384, 0.082, 1.32, 0.482, 0.238, 1.59, "sand", 0.126, 0.032, 3)
        panel(q, 1.373, 0.206, 1.33, 0.39, 0.089, 1.31, "clay", 0.073, 0.021, 2)
        q.tube(
            np.concatenate(
                (
                    path(
                        (0.778, 0.35, 5.927),
                        (1.502, 0.35, 5.927),
                        (1.39, 0.389, 5.46),
                        (1.39, 0.464, 5.082),
                        n=12,
                    ),
                    path(
                        (1.39, 0.464, 1.821),
                        (1.39, 0.45, 1.583),
                        (1.391, 0.391, 1.307),
                        (1.391, -0.041, 1.307),
                        n=12,
                    ),
                )
            ),
            0.108,
            "bronze",
            13,
        )
        for z in (1.926, 3.269, 4.934):
            q.tile((1.387, 0.204, z), (0.264, 0.471, 0.18), "bronze", 0.048, 0.013, 2)
            ferrule(q, (1.39, 0.464, z - 0.096), (1.39, 0.464, z + 0.096), 0.151, "bronze", "brass")
        # A thinner liquid trap has its own pressure return.
        tube = np.concatenate(
            (
                path(
                    (0.606, 0.279, 6.45),
                    (1.567, 0.279, 6.396),
                    (1.671, 0.289, 5.728),
                    (1.671, 0.291, 5.012),
                    n=15,
                ),
                path(
                    (1.671, 0.291, 4.11), (1.671, 0.291, 3.828), (1.491, 0.328, 3.692), (1.397, 0.46, 3.687), n=9
                ),
            )
        )
        q.tube(tube, 0.049, "brass", 9)
        q.tile((1.552, 0.206, 4.939), (0.311, 0.282, 0.094), "bronze", 0.032, 0.006, 1)
        # A raised biscuit catches the edge below the low service fins.
        rosette(q, 1.39, 0.249, 0.889, 0.107, glaze, 6)


def hydria(work):
    """Wall cistern and split return for the busiest courts."""
    p, c = work.art, work.body
    glaze = "lagoon"
    stone(
        p,
        0.0,
        -0.058,
        3.268,
        0.899,
        [
            (0.061, 0.963, 0.913, 0.09),
            (0.151, 1.0, 1.0, 0.094),
            (0.442, 0.989, 0.988, 0.104),
            (0.538, 0.902, 0.887, 0.093),
        ],
        ["sand", "sand", "clay"],
    )
    stone(
        p,
        0.0,
        -0.043,
        3.108,
        0.819,
        [
            (-1.702, 1.06, 1.056, 0.109),
            (-0.22, 1.0, 1.0, 0.102),
            (-0.117, 0.987, 0.961, 0.119),
            (0.17, 0.985, 0.973, 0.114),
        ],
        ["sand", "bronze", "sand"],
    )
    half(p, [(0.486, 0.896, 0.791), (0.64, 1.011, 0.909), (1.608, 0.919, 0.833), (1.765, 0.888, 0.768)], "sand")
    collar(p, 0.638, 1.018, 0.928, 0.163, "bronze")
    half(
        p,
        [(1.664, 0.846, 0.752), (1.763, 1.018, 0.968), (2.676, 1.016, 0.976), (2.767, 0.961, 0.886)],
        ["bronze", "iron", "bronze"],
    )
    for z in (1.792, 1.89, 2.013, 2.136, 2.26, 2.384, 2.507, 2.63):
        collar(p, z, 1.083, 1.027, 0.051, "bronze" if z in (1.792, 2.63) else "brass")
    # Service hubs, vertical locks and a recessed outlet on the foot.
    for a in (29.0, 58.0, 122.0, 151.0):
        rad = np.radians(a)
        q = p.place((1.024 * np.cos(rad), 0.953 * np.sin(rad) - 0.014, 2.192), yaw=a - 90.0)
        panel(q, 0.0, 0.056, 0.0, 0.105, 0.118, 0.984, "bronze", 0.037, 0.008, 1)
        for t in (-0.398, 0.398):
            rosette(q, 0.0, 0.111, t, 0.045, "brass", 6)
    panel(p, 0.0, 0.731, 1.175, 0.865, 0.284, 0.725, "clay", 0.119, 0.041, 4)
    panel(p, 0.0, 0.89, 1.175, 0.727, 0.071, 0.596, "iron", 0.11, 0.014, 3)
    boss(p.front(0.0, 0.935, 1.164), (0.0, 0.0, 0.0), 0.303, glaze, 6)
    for s in (-1.0, 1.0):
        for h in (0.971, 1.366):
            rosette(p, s * 0.294, 0.927, h, 0.027, "brass", 6)
    _feeds(p, glaze)
    # Shouldered porcelain shroud and shadow line. Fine rails follow the
    # swelling of the vessel, maintaining a stand-off from its glazed face.
    half(
        p,
        [
            (2.639, 0.88, 0.812),
            (2.891, 1.017, 1.037),
            (3.269, 1.167, 1.199),
            (3.585, 1.205, 1.223),
            (4.681, 1.137, 1.198),
            (4.918, 1.053, 1.134),
            (5.205, 0.831, 0.953),
            (5.426, 0.79, 0.821),
        ],
        ["clay", "lime", "lime", "lime", "lime", "lime", glaze],
        36,
    )
    collar(p, 2.972, 1.108, 1.135, 0.204, glaze, 36)
    collar(p, 3.506, 1.248, 1.25, 0.089, "bronze", 36)
    collar(p, 4.719, 1.181, 1.212, 0.087, "bronze", 36)
    for a in np.deg2rad(np.arange(15.0, 176.0, 30.0)):
        line = np.array(
            [
                [r * np.cos(a), d * np.sin(a) - 0.034, z]
                for z, r, d in [
                    (2.957, 1.05, 1.083),
                    (3.237, 1.184, 1.202),
                    (3.517, 1.253, 1.263),
                    (4.735, 1.188, 1.242),
                    (4.934, 1.068, 1.145),
                    (5.231, 0.833, 0.952),
                ]
            ]
        )
        p.tube(line, 0.038, "bronze", 8)
        for x, y, z in line[2:4]:
            q = p.place((x, y, z), yaw=np.degrees(a) - 90.0)
            panel(q, 0.0, 0.033, 0.0, 0.138, 0.085, 0.204, "bronze", 0.029, 0.009, 2)
            rosette(q, 0.0, 0.081, 0.0, 0.038, "brass", 6)
    # A thermometer under a separate weather brow. Its copper index
    # descends from the dial into the neck inside a protective rail.
    panel(p, 0.0, 1.173, 4.094, 0.389, 0.093, 0.714, "bronze", 0.119, 0.017, 3)
    panel(p, 0.0, 1.221, 4.094, 0.234, 0.049, 0.626, "iron", 0.077, 0.012, 2)
    for j, z in enumerate(np.linspace(3.89, 4.30, 7)):
        plank(p, 0.0, 1.245, z, 0.17 if j % 3 == 0 else 0.104, 0.037, 0.017, "brass" if j < 4 else glaze)
    p.tile((0.0, 1.207, 4.469), (0.514, 0.233, 0.078), "bronze", 0.046, 0.019, 3)
    half(p, [(5.327, 0.769, 0.859), (6.083, 0.754, 0.767)], "iron", 24)
    collar(p, 5.36, 0.892, 0.939, 0.17, "bronze")
    for a in np.linspace(-1.38, 1.38, 13):
        q = p.place((0.784 * np.sin(a), 0.819 * np.cos(a) - 0.037, 5.701), yaw=-np.degrees(a))
        panel(q, 0.0, 0.019, 0.0, 0.086, 0.139, 0.554, "brass", 0.012, 0.005, 1)
    collar(p, 6.034, 0.967, 1.031, 0.215, glaze)
    half(
        p,
        [
            (6.094, 0.892, 0.9),
            (6.231, 0.953, 0.967),
            (6.373, 0.882, 0.913),
            (6.538, 0.726, 0.759),
            (6.73, 0.414, 0.419),
            (6.986, 0.328, 0.35),
        ],
        ["bronze", "clay", "lime", "lime", "clay"],
    )
    collar(p, 6.924, 0.418, 0.429, 0.106, "bronze", 20)
    half(p, [(6.934, 0.316, 0.305), (7.16, 0.209, 0.249), (7.215, 0.095, 0.108)], "brass", 12)
    # Keep the projecting lower fins, casing and feed pipes solid. The
    # hull is independent of the swept metalwork and includes no walk plane.
    stone(c, 0.0, -0.028, 3.205, 0.84, [(-1.67, 1.0, 0.963, 0.101), (0.503, 0.953, 0.925, 0.089)], "iron", 0.0)
    half(
        c,
        [
            (0.48, 0.947, 0.859),
            (1.731, 0.942, 0.847),
            (1.79, 1.07, 0.97),
            (2.686, 1.07, 0.97),
            (3.506, 1.227, 1.221),
            (4.743, 1.143, 1.189),
            (5.25, 0.84, 0.907),
            (6.326, 0.887, 0.92),
            (7.16, 0.195, 0.217),
        ],
        "iron",
        11,
    )
    for s in (-1.0, 1.0):
        plank(c, s * 1.391, 0.27, 3.207, 0.341, 0.588, 5.473, "iron")
