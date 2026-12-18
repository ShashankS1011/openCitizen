"""Shade over the upper steel shutters, visible against the original flat fascia.

Two recessed vaults open into a shared cedar drip ledge. The split folding
frame carries a scooped sun veil over the left side and slats on the right.
A longer worked edge projects into late afternoon light.
"""

from math import pi

import numpy as np

from ..kharis_fringe.forms import spring
from ..kharis_windworks.canopy import cloth
from ..kharis_windworks.clay import point
from .bench import hood, panel, plank, rail, rosette, vent


def _cheek(p, x):
    q = p.place((x, 0.0, 0.0))
    panel(q, 0.0, 0.089, 1.093, 0.242, 0.278, 1.477, "sand", 0.073, 0.022, 3)
    panel(q, 0.0, 0.237, 0.987, 0.173, 0.141, 1.222, "clay", 0.049, 0.019, 3)
    for z in (0.549, 1.511):
        q.tile((0.0, 0.116, z), (0.266, 0.343, 0.119), "bronze", 0.032, 0.011, 2)
        rosette(q, 0.0, 0.298, z, 0.069, "brass", 6)
    q.pot(
        (0.0, 0.308, 0.61),
        [
            (0.0, 0.049),
            (0.026, 0.086),
            (0.079, 0.096),
            (0.172, 0.063),
            (0.679, 0.059),
            (0.736, 0.099),
            (0.776, 0.095),
            (0.804, 0.066),
        ],
        "timber",
        9,
        smooth=False,
    )
    cap = q.place((0.0, 0.0, 1.639))
    cap.tile((0.0, 0.201, 0.0), (0.311, 0.573, 0.122), "sand", 0.067, 0.018, 2)
    cap.tile((0.0, 0.219, 0.082), (0.213, 0.615, 0.076), "timber", 0.036, 0.017, 2)


def _flap(p):
    def shape(u, t):
        x = 0.727 * u * (1.0 + 0.061 * t)
        d = 0.279 + 0.832 * t + 0.034 * np.sin(u * 3.0 + 1.856) * t + 0.014 * t * np.sin(13.0 * u)
        z = 1.723 - 0.414 * t + 0.056 * u * t - 0.096 * np.sin(pi * t) * (1.0 - u * u)
        z += 0.031 * np.sin(pi * u * 3.0) * np.sin(pi * t)
        return point(x, d, z)

    for a, b, m in (
        (-1.0, -0.82, "indigo"),
        (-0.82, -0.764, "canvas"),
        (-0.764, -0.69, "indigo"),
        (-0.69, 0.648, "canvas"),
        (0.648, 0.727, "indigo"),
        (0.727, 0.824, "canvas"),
        (0.824, 1.0, "indigo"),
    ):
        u, t = np.meshgrid(np.linspace(a, b, 22 if b - a > 0.34 else 4), np.linspace(0.0, 1.0, 9))
        cloth(p, shape(u, t), m, 0.011)
    p.tube(shape(np.linspace(-1.0, 1.0, 22), 1.0), 0.041, "timber", 9)
    p.rod((-0.777, 0.297, 1.717), (0.777, 0.297, 1.717), 0.07, "timber", 11)
    for s in (-1.0, 1.0):
        x = 0.709 * s
        e = shape(s, 1.0)
        p.brace((x, 0.157, 0.721), e, 0.052, 0.059, "bronze", bevel=0.007)
        p.rod((x, 0.138, 1.713), e, 0.022, "brass", 8)
        p.rod((x, 0.218, 0.74), (x, 0.371, 0.69), 0.043, "timber", 7)


def _shutter(p):
    # Five heavy inclined blades set proud of the inner screen.
    for j in range(5):
        q = p.place((0.0, 0.382, 0.698 + 0.202 * j), roll=-35.0 + (j % 3) * 2.7)
        q.tile((0.0, 0.0, 0.0), (1.398, 0.304, 0.061), "timber", 0.03, 0.009, 1)
        plank(q, 0.0, 0.139, 0.0, 1.357, 0.043, 0.056, "clay" if j in (0, 4) else "bronze")
    for x in (-0.61, 0.61):
        panel(p, x, 0.289, 1.09, 0.079, 0.236, 1.207, "timber", 0.017, 0.006, 2)
        for z in (0.642, 1.498):
            rosette(p, x, 0.415, z, 0.053, "brass", 6)
    # The reed mat is pulled half way down the outer end.
    q = p.place((0.0, 0.461, 1.652))
    q.rod((-0.773, 0.0, 0.0), (0.773, 0.0, 0.0), 0.091, "canvas", 14)
    for x in (-0.594, -0.438, 0.439, 0.597):
        q.rod((x - 0.033, 0.0, 0.0), (x + 0.033, 0.0, 0.0), 0.102, "indigo", 14)
    for s in (-1.0, 1.0):
        q.brace((s * 0.717, -0.293, 0.0), (s * 0.717, 0.04, 0.0), 0.068, 0.082, "bronze")


def shroud(work):
    p = work.art
    for x in (-1.737, 0.0, 1.737):
        _cheek(p, x)
        p.tile((x, 0.223, 0.159), (0.238, 0.559, 0.268), "timber", 0.052, 0.018, 2)
        p.brace((x, 0.025, 0.031), (x, 0.581, 0.268), 0.168, 0.111, "sand", bevel=0.023)
        rosette(p, x, 0.501, 0.151, 0.066, "brass", 6)
    for s in (-1.0, 1.0):
        q = p.place((s * 0.862, 0.0, 0.0))
        vent(q, 1.603, 0.293, 1.656, 0.526, 0.158, 0.234, "coal")
        rail(q, 1.738, 0.292, 1.657, 0.619, 0.089, 0.243, 0.284, "sand", 0.037)
        rail(q, 1.529, 0.351, 1.656, 0.502, 0.195, 0.113, 0.165, "clay", 0.017)
        for a in np.linspace(-1.278, 1.278, 9):
            q.brace(
                (0.0, 0.211, 1.594),
                (0.786 * np.sin(a), 0.217, 1.657 + 0.526 * np.cos(a)),
                0.043,
                0.049,
                "timber",
                bevel=0.007,
            )
        rosette(q, 0.0, 0.237, 1.652, 0.211, "bronze", 15)
        h = hood(1.817, 0.281, 1.661, 0.671, 21)
        spring(q, h, 0.112, 0.129, "timber", bevel=0.019)
        for a in np.linspace(-1.362, 1.362, 9):
            rosette(q, 0.917 * np.sin(a), 0.344, 1.658 + 0.669 * np.cos(a), 0.041, "brass", 6)
        if s < 0.0:
            for t in np.linspace(-1.864, 1.865, 14):
                left = max(-0.699, t - 0.587)
                right = min(0.699, t + 0.587)
                if right - left < 0.04:
                    continue
                for sign in (-1.0, 1.0):
                    y = 0.197 + 0.013 * sign
                    plank_depth = 0.026
                    q.brace(
                        (left, y, 1.024 + sign * (left - t)),
                        (right, y, 1.024 + sign * (right - t)),
                        0.037,
                        plank_depth,
                        "timber",
                        bevel=0.004,
                        up=(0.0, 1.0, 0.0),
                    )
            for x in (-0.394, 0.394):
                panel(q, x, 0.237, 0.976, 0.079, 0.056, 1.117, "bronze", 0.023, 0.006, 2)
                for zz in (0.492, 1.447):
                    rosette(q, x, 0.269, zz, 0.043, "brass", 6)
            _flap(q)
        else:
            _shutter(q)
    p.tile((0.0, 0.229, 0.291), (3.894, 0.62, 0.149), "sand", 0.049, 0.019, 2)
    p.tile((0.0, 0.31, 0.401), (3.918, 0.706, 0.089), "timber", 0.063, 0.015, 2)
    panel(p, 0.0, 0.518, 0.276, 3.451, 0.088, 0.119, "clay", 0.041, 0.011, 2)
    for j in range(-8, 9):
        rosette(p, 0.196 * j, 0.558, 0.276, 0.041, "brass" if j % 2 else "sand", 4)
