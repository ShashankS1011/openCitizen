"""Broken ashlar against the retaining course, and an exposed ceramic return.

Bedding on a finished wall leaves a narrow, deliberate change of depth.
Vary the length of each course under the plaster and ease the weathered
edges. The lowest blocks continue down to the surveyed terrace grade.
"""

from math import cos

import numpy as np

from ..kharis_fringe.forms import ashlar
from ..kharis_street.sections import ferrule
from ..kharis_windworks.clay import path
from .bench import panel, rosette, stone


def _course(p, joints, z, h, d, seed):
    for k, (left, right) in enumerate(zip(joints, joints[1:])):
        f = seed + k * 5.17
        t = 0.007 * cos(2.0 * f)
        y = d + 0.005 * cos(f + 0.127)
        width = (right - left) * 0.5 - 0.006
        x = (left + right) * 0.5
        s = 0.017 + 0.008 * cos(f * 0.37)
        # Height z is measured to the top of this course.
        a = [
            (z - h, width - 0.004, y * 0.449, s, x + 0.007, y * 0.5 - 0.022),
            (z - h + 0.027, width, y * 0.5, s, x, y * 0.5 - 0.021),
            (z - 0.023 + t, width - 0.005, y * 0.49, s + 0.007, x + t, y * 0.5 - 0.022),
            (z + t, width - 0.018, y * 0.426, s, x + t, y * 0.5 - 0.018),
        ]
        coat = ("sand", "sand", "ochre", "sand", "adobe", "ochre")[(seed + k) % 6]
        ashlar(p, a, coat, hand=0.006)


def coping(work):
    p = work.art
    # A worn lime wash over rectangular basal courses. The ends slope
    # back into the wall, leaving bare plaster at the next corbel.
    _course(p, (-1.627, -0.991, -0.515, 0.216, 1.026, 1.562), -0.084, 1.674, 0.17, 4)
    _course(p, (-1.626, -1.237, -0.637, 0.081, 0.608, 1.222, 1.636), 0.178, 0.266, 0.164, 7)
    _course(p, (-1.478, -0.914, -0.23, 0.581, 1.031, 1.446), 0.417, 0.228, 0.153, 8)
    # Unequal lengths of retained plaster reveal the old end stones.
    panel(p, 0.212, 0.071, 0.286, 1.353, 0.142, 0.347, "sand", 0.104, 0.021, 3)
    panel(p, 0.542, 0.083, 0.169, 0.711, 0.143, 0.264, "sand", 0.112, 0.014, 3)
    stone(
        p,
        -0.107,
        -0.038,
        2.562,
        0.189,
        [
            (0.364, 1.043, 0.816, 0.047),
            (0.454, 1.0, 0.946, 0.048),
            (0.536, 0.821, 0.991, 0.036),
            (0.548, 0.747, 0.889, 0.043),
        ],
        ["sand", "lime", "sand"],
    )
    for x, z, w in ((0.683, 0.386, 0.211), (0.468, 0.387, 0.179), (0.528, 0.314, 0.218)):
        panel(p, x, 0.139, z, w, 0.047, 0.058, "clay", 0.018, 0.006, 2)


def drain(work):
    p = work.art
    _course(p, (-1.392, -0.761, -0.441, 0.168, 0.631, 1.237, 1.535), 0.143, 1.883, 0.169, 6)
    # An exposed hot-water loop. Leave a hand's width between the
    # feed and the return. A clay sleeve covers the older vertical run.
    pipe = np.vstack(
        (
            path((-1.251, 0.054, 0.0), (-1.243, 0.077, 0.311), (-1.081, 0.078, 0.296), n=8),
            path((0.653, 0.078, 0.296), (0.918, 0.078, 0.326), (0.887, 0.067, 0.024), n=10),
        )
    )
    p.tube(pipe, 0.045, "bronze", 9)
    for x in (-0.857, 0.463):
        panel(p, x, 0.011, 0.29, 0.228, 0.119, 0.244, "sand", 0.041, 0.011, 2)
        ferrule(p, (x - 0.085, 0.073, 0.296), (x + 0.085, 0.073, 0.296), 0.079, "brass", band="clay", n=10)
    panel(p, -0.162, 0.03, 0.292, 0.502, 0.136, 0.281, "bronze", 0.079, 0.012, 2)
    for x in (-0.287, -0.18, -0.073):
        panel(p, x, 0.106, 0.29, 0.057, 0.049, 0.19, "slip", 0.028, 0.009, 2)
    for x in (-1.253, 0.89):
        p.disc((x, 0.064, 0.129), 0.076, 0.128, "clay", 11, 0.017)
    stone(
        p,
        1.281,
        -0.051,
        0.279,
        0.212,
        [
            (0.11, 1.088, 1.0, 0.037),
            (0.278, 0.943, 0.943, 0.036),
            (0.386, 0.839, 0.794, 0.042),
            (0.434, 0.611, 0.532, 0.022),
        ],
        ["sand", "sand", "clay"],
    )
    rosette(p, 1.268, 0.151, 0.219, 0.053, "bronze", 6)
