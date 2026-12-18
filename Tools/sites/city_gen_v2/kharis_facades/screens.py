"""Shallow screens for lane edges. The upper stone is the drip or air outlet.

The working part under a passenger's shoulder stays within the depth of an
existing shutter frame. Every outer frame is set into the original plaster.
"""

import numpy as np

from ..kharis_street.sections import rim
from ..kharis_windworks.clay import path
from .bench import panel, plank, rail, rosette, stone, vent


def _lines(p, sign, depth):
    # Intersect both families of cedar slats against the actual arc.
    # Uneven pitches at the side seats keep the corner joints substantial.
    r = 1.354
    z0 = 1.052
    z1 = 1.987
    rise = 0.628
    slope = 0.769 * sign
    for offset in np.linspace(0.108, 3.463, 15):
        lower = (z0 - offset) / slope
        lo = lower if sign == 1 else -r
        hi = r if sign == 1 else lower
        lo = max(lo, -r)
        hi = min(hi, r)
        a = (slope / rise) ** 2 + 1.0 / (r * r)
        b = 2.0 * slope * (offset - z1) / (rise * rise)
        c = ((offset - z1) / rise) ** 2 - 1.0
        delta = b * b - 4.0 * a * c
        # A line wholly below the springline does not reach the ellipse.
        if delta < 0.0 and offset > z1:
            continue
        length = np.sqrt(max(0.0, delta))
        roots = np.array([-b - length, -b + length]) / (2.0 * a)
        if slope * hi + offset > z1 and sign == 1:
            hi = min(hi, roots[1])
        if slope * lo + offset > z1 and sign == -1:
            lo = max(lo, roots[0])
        if hi - lo < 0.11:
            continue
        p.brace(
            (lo, depth, slope * lo + offset),
            (hi, depth, slope * hi + offset),
            0.042,
            0.024,
            "timber",
            up=(0.0, 1.0, 0.0),
            bevel=0.004,
        )


def lattice(work):
    p = work.art
    vent(p, 2.869, 1.0, 1.989, 0.651, 0.043, 0.087, "coal")
    rail(p, 3.014, 0.93, 1.987, 0.765, 0.031, 0.262, 0.164, "sand", 0.019)
    rail(p, 2.756, 1.013, 1.987, 0.641, 0.082, 0.109, 0.104, "clay", 0.013)
    _lines(p, -1, 0.054)
    _lines(p, 1, 0.077)
    for s in (-1.0, 1.0):
        x = s * 0.718
        panel(p, x, 0.11, 1.276, 0.139, 0.077, 0.656, "bronze", 0.035, 0.009, 2)
        for z in (1.052, 1.532):
            rosette(p, x, 0.152, z, 0.047, "brass", 6)
    for y, x, z in ((0.067, 0.0, 1.003), (0.059, 0.0, 1.888)):
        panel(p, x, y, z, 2.82, 0.119, 0.087, "timber", 0.018, 0.005, 1)
    for s in (-1.0, 1.0):
        panel(p, s * 1.443, 0.087, 1.861, 0.325, 0.135, 0.174, "lime", 0.049, 0.011, 2)
        panel(p, s * 1.463, 0.071, 1.071, 0.291, 0.148, 0.279, "sand", 0.033, 0.008, 2)
    p.tile((0.0, 0.052, 0.923), (3.309, 0.215, 0.129), "lime", 0.043, 0.013, 2)
    p.tile((0.0, 0.051, 0.838), (2.997, 0.142, 0.049), "clay", 0.032, 0.01, 1)
    rosette(p, 0.0, 0.091, 1.887, 0.223, "timber", 12)
    rosette(p, 0.0, 0.115, 1.887, 0.145, "clay", 8)
    rosette(p, 0.0, 0.146, 1.887, 0.096, "brass", 8)
    for a in np.linspace(-1.312, 1.312, 17):
        x = 1.507 * np.sin(a)
        z = 1.987 + 0.774 * np.cos(a)
        rosette(p, x, 0.115, z, 0.063 if abs(a) < 0.9 else 0.048, "lime", 4)


def filterbank(work):
    """Shallow plates over a twin slant intake. Twin X-returns feed the filter."""
    p = work.art
    for hand in (-1.0, 1.0):
        q = p.place((hand * 0.634, 0.0, 0.0), mirror=hand < 0.0)
        panel(q, 0.0, 0.033, 1.621, 1.078, 0.126, 1.342, "clay", 0.167, 0.012, 3)
        panel(q, 0.0, 0.079, 1.628, 0.913, 0.069, 1.148, "iron", 0.077, 0.013, 2)
        panel(q, 0.0, 0.084, 1.64, 0.779, 0.068, 1.023, "coal", 0.067, 0.015, 2)
        for j, z in enumerate(np.linspace(1.256, 2.017, 6)):
            plank(
                q.place((0.0, 0.137, z), pitch=-7.0),
                0.0,
                0.0,
                0.0,
                0.78,
                0.057,
                0.053,
                "brass" if j == 1 or j == 5 else "bronze",
            )
        for s in (-1.0, 1.0):
            panel(q, 0.0, 0.109, 1.622 + 0.572 * s, 0.679, 0.063, 0.072, "bronze", 0.027, 0.009, 2)
        for x in (-0.417, 0.417):
            for z in (1.112, 2.177):
                rosette(q, x, 0.107, z, 0.047, "brass", 6)
        # Drop to the low outlet through two ceramic weather collars.
        run = path(
            (0.31, 0.047, 2.189), (0.509, 0.054, 2.501), (0.741, 0.061, 2.402), (0.747, 0.058, 2.171), n=10
        )
        base = path(
            (0.746, 0.057, 1.036), (0.748, 0.079, 0.758), (0.613, 0.076, 0.702), (0.418, 0.066, 0.693), n=9
        )
        q.tube(np.concatenate((run, base)), 0.046, "bronze", 10)
        for z in (1.231, 1.964):
            panel(q, 0.746, 0.043, z, 0.216, 0.13, 0.127, "sand", 0.026, 0.017, 2)
            q.disc((0.746, 0.081, z), 0.079, 0.092, "brass", 10, 0.008)
        panel(q, 0.226, 0.003, 0.706, 0.462, 0.211, 0.24, "bronze", 0.059, 0.011, 3)
        rosette(q, 0.223, 0.106, 0.705, 0.081, "clay", 6)
    p.tile((0.0, 0.035, 2.392), (2.085, 0.194, 0.119), "sand", 0.044, 0.014, 2)
    p.tile((0.0, 0.042, 2.466), (1.962, 0.208, 0.058), "clay", 0.031, 0.006, 2)
    # The vent weather lip only projects above the walking volume.
    p.place((0.0, 0.213, 2.727), roll=-16.0).tile((0.0, 0.0, 0.0), (2.893, 0.591, 0.128), "sand", 0.043, 0.023, 3)
    p.tile((0.0, 0.201, 2.656), (2.643, 0.553, 0.103), "bronze", 0.017, 0.008, 2)
    for x in (-1.121, -0.617, 0.617, 1.121):
        p.tile((x, 0.191, 2.673), (0.099, 0.612, 0.126), "clay", 0.024, 0.011, 2)


def windpots(work):
    """Hooded through-wall breather pots. One is re-fired with a red glaze."""
    p = work.art
    for j, x in enumerate((-1.09, 0.0, 1.09)):
        q = p.place((x, 0.0, 3.759))
        glaze = "blue" if j != 2 else "clay"
        # Each fluted cylinder lies along the air passage.
        panel(q, 0.0, 0.059, 0.0, 1.012, 0.242, 1.127, "sand", 0.216, 0.032, 3)
        f = q.front(0.0, 0.191, 0.01)
        f.disc((0.0, 0.0, 0.038), 0.435, 0.253, "iron", 20, 0.02)
        rim(f, 0.442, 0.087, 0.143, 0.182, "bronze", 24)
        rim(f, 0.471, 0.056, 0.252, 0.082, glaze, 24)
        rim(f, 0.428, 0.047, 0.293, 0.045, "brass", 20)
        for a in np.linspace(0.0, 144.0, 5):
            plank(f.place(yaw=a), 0.0, 0.0, 0.244, 0.856, 0.044, 0.062, "bronze")
        f.pot(
            (0.0, 0.0, 0.235),
            [(0.0, 0.161), (0.094, 0.172), (0.142, 0.131), (0.207, 0.091)],
            ["bronze", glaze, "brass"],
            12,
        )
        for s in (-1.0, 1.0):
            rosette(q, s * 0.363, 0.189, -0.411, 0.051, glaze, 6)
        # One suspended tile shades the intake, with a rounded drip edge.
        q.place((0.0, 0.201, 0.554), roll=-12.0).tile(
            (0.0, 0.0, 0.0), (0.993, 0.519, 0.091), "clay", 0.081, 0.016, 3
        )
    p.tile((0.0, 0.099, 3.166), (3.37, 0.31, 0.153), "sand", 0.061, 0.021, 3)


def _ear(p, h, glaze):
    q = p.place((0.0, 0.0, h))
    stone(
        q,
        0.0,
        -0.037,
        0.627,
        0.549,
        [
            (-0.472, 0.594, 0.31, 0.031),
            (-0.291, 0.719, 0.516, 0.047),
            (-0.191, 0.974, 0.783, 0.056),
            (-0.114, 1.0, 1.0, 0.067),
            (-0.026, 0.971, 0.998, 0.059),
        ],
        ["sand", "lime", "sand", glaze],
    )
    eye = q.front(0.0, 0.139, 0.294)
    eye.disc((0.0, 0.0, 0.0), 0.308, 0.351, "sand", 16, 0.027)
    eye.disc((0.0, 0.0, 0.161), 0.244, 0.085, "bronze", 16, 0.021)
    eye.disc((0.0, 0.0, 0.207), 0.174, 0.062, "timber", 15, 0.006)
    eye.disc((0.0, 0.0, 0.233), 0.132, 0.072, glaze, 14, 0.009)
    eye.disc((0.0, 0.0, 0.278), 0.073, 0.033, "brass", 9, 0.007)
    q.tile((0.0, 0.219, 0.605), (0.733, 0.543, 0.133), "lime", 0.061, 0.023, 2)


def splint(work, *, tall=False):
    """Repaired strips of glazed tile beside the ear of a roof beam."""
    p = work.art
    glaze = "blue" if tall else "clay"
    high = 7.287 if tall else 4.613
    stone(
        p,
        0.0,
        -0.038,
        0.621,
        0.154,
        [
            (-1.719, 1.0, 1.0, 0.047),
            (0.243, 1.0, 0.991, 0.051),
            (0.459, 0.953, 0.944, 0.048),
            (0.564, 0.839, 0.918, 0.036),
            (0.679, 0.831, 0.907, 0.044),
            (2.725, 0.57, 0.733, 0.029),
            (high - 1.12, 0.62, 0.778, 0.037),
            (high - 0.806, 0.57, 0.833, 0.035),
        ],
        ["sand", "sand", "lime", glaze, "sand", "sand", "sand"],
    )
    for s in (-1.0, 1.0):
        x = 0.14 * s
        p.tube(
            path((x, 0.04, 0.617), (0.102 * s, 0.075, 1.831), (0.099 * s, 0.063, 2.664), n=14), 0.039, "bronze", 9
        )
    for j in range(8):
        z = 0.793 + 0.233 * j
        panel(p, 0.0, 0.091, z, 0.166, 0.052, 0.201, "lime" if j % 3 == 0 else glaze, 0.036, 0.007, 2)
        rosette(p, 0.0, 0.117, z, 0.052, "bronze" if j % 3 == 0 else "brass", 4)
    if tall:
        for j in range(4):
            z = 3.089 + 0.817 * j
            p.tile((0.0, 0.041, z), (0.458, 0.136, 0.138), glaze, 0.047, 0.014, 2)
            p.tile((0.0, 0.048, z - 0.084), (0.374, 0.166, 0.052), "lime", 0.024, 0.008, 2)
        panel(p, 0.0, 0.074, 4.187, 0.194, 0.103, 2.491, "timber", 0.064, 0.012, 2)
        for z in np.linspace(3.19, 5.2, 8):
            rosette(p, 0.0, 0.126, z, 0.063, "brass", 6)
    _ear(p, high - 0.678, glaze)
