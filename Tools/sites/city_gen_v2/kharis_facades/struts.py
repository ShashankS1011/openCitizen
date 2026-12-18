"""Load-bearing shade joints, joist sockets and repairs on the blind elevations."""

import numpy as np

from ..kharis_street.sections import ferrule
from ..kharis_windworks.clay import path
from .bench import panel, plank, rosette, stone


def _stones(p, lined, tall):
    # Staggered old courses where the lime coating has worn through.
    chips = (
        (0.463, 0.143, (-0.234, -0.074), 0.407),
        (0.46, 0.106, (-0.226, -0.109, 0.022), 0.49),
        (0.451, 0.126, (-0.151,), 0.576),
        (0.463, 0.17, (0.184,), 0.327),
    )
    if lined:
        chips = ((0.462, 0.107, (0.043, 0.16), 0.349), (0.446, 0.134, (0.115,), 0.431))
    if not tall:
        chips = chips[:-1] if lined else ((0.445, 0.182, (0.125,), 0.532), (0.454, 0.152, (0.035, 0.198), 0.473))
    for y, width, xs, z in chips:
        for i, x in enumerate(xs):
            panel(
                p,
                x,
                y - 0.018 - 0.003 * i,
                z,
                width,
                0.079,
                0.073,
                "clay" if i == 1 else "ochre",
                0.018,
                0.003,
                1,
            )


def _seat(p, h, colour):
    # The doorposts and the tapering shaft share this stone saddle.
    q = p.place((0.0, 0.0, h))
    stone(
        q,
        0.0,
        -0.062,
        0.749,
        0.626,
        [
            (-0.324, 0.774, 0.609, 0.083),
            (-0.218, 0.834, 0.765, 0.074),
            (-0.121, 0.947, 0.952, 0.102),
            (-0.077, 1.0, 1.0, 0.109),
            (0.041, 0.967, 0.956, 0.099),
        ],
        ["sand", "lime", colour, "lime"],
    )
    q.tile((0.0, 0.357, 0.091), (0.682, 0.84, 0.124), "timber", 0.043, 0.018, 2)
    for s in (-1.0, 1.0):
        q.tile((0.159 * s, 0.391, 0.218), (0.217, 0.884, 0.179), "timber", 0.026, 0.007, 1)
        q.tile((0.159 * s, 0.758, 0.212), (0.245, 0.074, 0.189), "bronze", 0.018, 0.002, 1)
        rosette(q, 0.159 * s, 0.827, 0.213, 0.054, colour, 6)


def shaft(work, *, height=7.44, lined=False):
    """A battered support with a spreading shoulder and two exposed tenons."""
    p, c = work.art, work.body
    tall = height > 6.0
    colour = "lagoon" if lined else "clay"
    stone(
        p,
        0.0,
        -0.062,
        0.733,
        0.526,
        [
            (-1.74, 1.14, 1.23, 0.098),
            (0.223, 1.025, 1.071, 0.083),
            (0.313, 1.0, 1.0, 0.093),
            (0.64, 0.995, 0.96, 0.102),
            (0.762, 0.91, 0.865, 0.097),
            (2.799, 0.715, 0.664, 0.067),
            (3.026, 0.733, 0.681, 0.069),
        ],
        ["ochre", "lime", "sand", "lime", "adobe", "adobe"],
    )
    _stones(p, lined, tall)
    if tall:
        stone(
            p,
            0.0,
            -0.047,
            0.594,
            0.434,
            [
                (2.934, 0.899, 0.786, 0.088),
                (3.553, 0.968, 0.922, 0.086),
                (3.74, 1.0, 1.0, 0.083),
                (4.057, 0.921, 0.937, 0.083),
                (height - 0.67, 0.757, 0.711, 0.077),
                (height - 0.252, 0.842, 0.818, 0.081),
            ],
            ["adobe", "adobe", "adobe", "adobe", "adobe"],
        )
        _seat(p, 3.686, colour)
        # A front-facing band tucked under the top console.
        for z, d, k in ((6.44, 0.68, "ochre"), (6.58, 0.73, colour), (6.714, 0.75, "lime")):
            p.tile((0.0, 0.106, z), (0.511, d * 0.473, 0.077), k, 0.044, 0.008, 2)
    else:
        stone(
            p,
            0.0,
            -0.04,
            0.616,
            0.427,
            [
                (2.914, 0.861, 0.779, 0.07),
                (height - 0.76, 0.84, 0.795, 0.07),
                (height - 0.252, 0.918, 0.81, 0.085),
            ],
            "adobe",
        )
    _seat(p, height - 0.348, colour)
    if lined:
        top = 3.05 if tall else 3.49
        p.tube(
            np.concatenate(
                (
                    path((0.0, 0.265, 1.033), (0.0, 0.44, 1.041), (0.0, 0.481, 1.26), n=6),
                    path((0.0, 0.38, top - 0.23), (0.0, 0.385, top), (0.0, 0.232, top), n=8),
                )
            ),
            0.051,
            "bronze",
            10,
        )
        for z, y in ((1.36, 0.477), (top - 0.298, 0.383)):
            p.tile((0.0, 0.318, z), (0.213, 0.286, 0.099), "timber", 0.019, 0.004, 2)
            ferrule(p, (0.0, y, z - 0.052), (0.0, y, z + 0.052), 0.087, "bronze", colour, 9)
    else:
        p.tile((0.0, 0.129, 0.984), (0.659, 0.504, 0.095), "clay", 0.085, 0.005, 2)
        panel(p, 0.0, 0.333, 1.387, 0.296, 0.103, 0.484, "sand", 0.039, 0.008, 2)
        for j, x in enumerate((-0.071, 0.0, 0.071)):
            y = 0.377
            panel(p, x, y, 1.37, 0.046, 0.052, 0.201 if j != 1 else 0.279, "timber", 0.022, 0.004, 2)
    stone(
        c,
        0.0,
        -0.024,
        0.716,
        0.513,
        [
            (-1.68, 1.092, 1.147, 0.078),
            (0.654, 0.954, 0.913, 0.092),
            (2.78, 0.721, 0.657, 0.078),
            (height - 0.257, 0.783, 0.712, 0.079),
        ],
        "iron",
        0.0,
    )


def riddle(work, *, salt=False):
    """Two removable wind screens in the shade of three keyed lintels."""
    p = work.art
    h = 2.009 if salt else 1.986
    frame = "blue" if salt else "clay"
    for s in (-1.0, 1.0):
        q = p.place((0.741 * s, 0.0, 0.0))
        panel(q, 0.0, 0.029, h, 1.42, 0.123, 1.304, "sand", 0.104, 0.024, 3)
        panel(q, 0.0, 0.087, h, 1.312, 0.061, 1.183, frame, 0.073, 0.01, 2)
        panel(q, 0.0, 0.135, h, 1.241, 0.066, 1.057, "coal", 0.042, 0.006, 2)
        # The two screens divide in different directions by trade.
        f = q.place((0.0, 0.0, h))
        if salt:
            for x in np.linspace(-0.553, 0.553, 9):
                plank(f.place((x, 0.177, 0.0), yaw=-23.0), 0.0, 0.0, 0.0, 0.036, 0.105, 1.105, "timber")
            for z in (-0.309, 0.312):
                plank(f, 0.0, 0.232, z, 1.301, 0.036, 0.042, "bronze")
        else:
            for z in np.linspace(-0.435, 0.439, 7):
                plank(f.place((0.0, 0.17, z), roll=-38.0), 0.0, 0.0, 0.0, 1.271, 0.102, 0.043, "timber")
            for x in (-0.41, 0.0, 0.41):
                plank(f, x, 0.224, 0.0, 0.043, 0.037, 1.122, "bronze")
        for z in (-0.555, 0.553):
            panel(f, 0.0, 0.168, z, 1.355, 0.12, 0.072, "sand", 0.016, 0.004, 1)
    for x in (-1.458, 0.0, 1.458):
        panel(p, x, 0.096, h, 0.125, 0.218, 1.295, "sand", 0.021, 0.007, 2)
        for z in (-0.525, 0.533):
            rosette(p, x, 0.211, h + z, 0.047, frame, 6)
    p.tile((0.0, 0.083, h - 0.698), (3.225, 0.257, 0.119), "sand", 0.052, 0.017, 2)
    p.tile((0.0, 0.122, h + 0.718), (3.211, 0.311, 0.159), "timber", 0.047, 0.016, 2)
    p.place((0.0, 0.313, h + 0.728), roll=-11.0).tile(
        (0.0, 0.0, 0.0), (3.386, 0.738, 0.109), "lime", 0.071, 0.021, 2
    )
    for x in (-1.441, 0.0, 1.441):
        p.brace((x, 0.113, h + 0.472), (x, 0.542, h + 0.689), 0.118, 0.11, "timber", bevel=0.012)
        p.tile((x, 0.362, h + 0.635), (0.13, 0.786, 0.118), "timber", 0.017, 0.006, 1)
        rosette(p, x, 0.755, h + 0.634, 0.036, frame, 6)
    # Body shape stops at the shallow grille. The eave, which is at
    # head height, has its own conservative volume.
    panel(work.body, 0.0, 0.107, h, 3.01, 0.241, 1.438, "iron", 0.0, 0.0)
    plank(work.body, 0.0, 0.34, h + 0.701, 3.31, 0.707, 0.196, "iron")
