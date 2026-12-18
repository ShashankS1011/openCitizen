"""Bound goods, hose reels and dry-weave screens in the leeward bays."""

from __future__ import annotations

from math import pi
import numpy as np

from ..kharis_street.sections import SIDES, boss, cable, rim
from ..kharis_windworks.canopy import cloth
from ..kharis_windworks.clay import path, point
from .forms import ashlar, roundel, simple


def dunnage(p, c):
    for x in (-1.987, 0.0, 1.987):
        q = p.place((x, 0.0, 0.0))
        ashlar(
            q,
            [
                (-0.961, 0.473, 1.41, 0.127),
                (0.107, 0.442, 1.382, 0.115),
                (0.162, 0.398, 1.336, 0.128),
                (0.219, 0.382, 1.331, 0.103),
            ],
            ["adobe", "sand", "sand"],
            hand=0.015,
            hard=True,
        )
        simple(c, (x, 0.0, -0.304), (0.881, 2.719, 1.171))
    for s in SIDES:
        p.tile((0.0, s * 0.917, 0.23), (4.911, 0.384, 0.213), "bronze", 0.047, 0.021, 1)
    for i in range(11):
        p.tile(
            ((i - 5) * 0.447, 0.0, 0.387), (0.431, 2.533 + 0.063 * np.sin(i), 0.149), "timber", 0.027, 0.011, 1
        )
    simple(c, (0.0, 0.0, 0.341), (4.879, 2.513, 0.222))


def shipment(m):
    p, c = m.pair()
    dunnage(p, c)
    # Folded filter rolls in a low strapped bale. Different end lengths
    # show against the rigid press frames, worn by repeated loading.
    q = p.place((-0.937, 0.0, 0.392))
    q.tile((0.0, 0.0, 0.495), (2.767, 2.211, 0.958), "canvas", 0.138, 0.066, 2, rim="sand")
    for j in range(4):
        for i in range(2):
            hood = q.place(((j - 1.51) * 0.622, 0.0, 1.266 + 0.526 * i), roll=-90.0)
            length = 2.049 + 0.209 * np.cos(i + 0.728 * j)
            hood.disc((0.0, 0.0, 0.0), 0.302, length, "linen" if i + j in (1, 2) else "canvas", n=13, b=0.036)
            for s in SIDES:
                hood.disc(
                    (0.0, 0.0, 0.5 * length * s),
                    0.198,
                    0.028,
                    "canvas" if i + j in (1, 2) else "linen",
                    13,
                    b=0.013,
                )
                hood.disc((0.0, 0.0, (0.5 * length + 0.015) * s), 0.082, 0.027, "iron", 10, b=0.0)
    for x in (-1.096, 0.437, 1.069):
        q.tile((x, 0.0, 1.966), (0.213, 2.384, 0.183), "timber", 0.037, 0.024, 1)
        q.tile((x, 0.0, 2.061), (0.128, 2.193, 0.081), "bronze", 0.026, 0.011, 1)
        for s in SIDES:
            q.brace((x, s * 1.123, 0.063), (x, s * 1.11, 1.978), 0.153, 0.155, "bronze", bevel=0.017)
            q.tile((x, s * 1.132, 0.894), (0.29, 0.207, 0.444), "brass", 0.04, 0.022, 1)
    # Hand-cut tarp follows the upper pressure straps and falls over the
    # exposed ends. Wind catches one side before the forward knot.
    u, v = np.meshgrid(np.linspace(0.0, 1.0, 25), np.linspace(-pi * 0.5, pi * 0.5, 23))
    t = (1.0 - np.cos(pi * u * 2.0)) * 0.5
    edge = np.abs(np.sin(v)) ** 16
    cover = point(
        (u - 0.5) * (2.716 - 0.201 * edge) - 0.044,
        1.478 * np.sin(v) + 0.046 * edge * np.sin(8.0 * pi * u + 0.71 * v),
        2.396
        - 0.117 * np.sin(v) ** 2
        - edge * (0.417 + (0.947 - 0.336 * u) * t + 0.237 * np.sin(7.0 * pi * u))
        + 0.046 * np.sin(12.0 * pi * u + 0.66 * v),
    )
    cloth(q, cover, "canvas", 0.026)
    for edge in (cover[0], cover[-1], cover[:, 0], cover[:, -1]):
        q.tube(edge, 0.024, "linen", n=6)
    for j in (1, 12, 22):
        points = cover[:, j]
        rope = np.vstack([(points[0, 0], -1.232, 0.0), points + [0.0, 0.0, 0.019], (points[-1, 0], 1.239, 0.0)])
        q.tube(rope, 0.039, "bronze", n=6)
    # Air-tight ceramic shipping jars on the remaining deck.
    for i, y in enumerate((-0.62, 0.62)):
        v = p.place((1.506, y, 0.43))
        h = 1.674 if i else 1.482
        v.pot(
            (0.0, 0.0, 0.0),
            [
                (0.0, 0.452),
                (0.179, 0.553),
                (0.211, 0.54),
                (0.317, 0.484),
                (h - 0.216, 0.489),
                (h - 0.193, 0.551),
                (h - 0.079, 0.548),
                (h, 0.434),
            ],
            ["bronze", "brass", "iron", "linen", "bronze", "brass", "bronze"],
            n=18,
        )
        for z in (0.45, h - 0.418):
            roundel(v, 0.489, z, 0.047, "timber", n=19)
        boss(v, (0.0, 0.0, h), 0.265, "bronze", 5, tip="sand")
        for s in SIDES:
            v.tile((s * 0.472, 0.0, h * 0.5), (0.156, 0.241, h * 0.791), "bronze", 0.039, 0.025, 1)
        c.pot((1.506, y, 0.422), [(0.0, 0.518), (h, 0.526)], "iron", n=9)
    simple(c, (-1.0, 0.0, 1.461), (2.788, 2.406, 2.151))


def reel(m):
    p, c = m.pair()
    dunnage(p, c)
    for i, (x, w) in enumerate(((-1.164, 1.118), (1.134, 0.896))):
        # Original cast wheels around a helix of ribbed hose.
        a = p.front(x, 0.0, w + 0.559)
        a.disc((0.0, 0.0, 0.0), w * 0.316, 2.413, "iron", n=11, b=0.071)
        turns = np.linspace(0.0, pi * (14.0 - 2.0 * i), 180)
        for j in range(3):
            offset = 0.411 * w + 0.209 * j
            winding = point(np.cos(turns) * offset, np.sin(turns) * offset, (turns / turns[-1] - 0.5) * 1.691)
            a.tube(winding, 0.121, "bronze" if i else "canvas", n=7)
        for s in SIDES:
            rim(a, 1.021 * w, 0.152 * w, 0.981 * s, 0.143, "iron", n=26)
            rim(a, 1.055 * w, 0.117 * w, 1.036 * s, 0.094, "brass", n=26)
            for phase in range(9):
                q = a.place((0.0, 0.0, s * 0.971), yaw=40.0 * phase)
                q.brace((w * 0.241, 0.0, 0.0), (w * 0.927, 0.152, 0.0), 0.113, 0.159, "timber", bevel=0.017)
            v = a.place((0.0, 0.0, 1.19 * s), pitch=0.0 if s > 0 else 180.0)
            boss(v, (0.0, 0.0, 0.0), 0.496 * w, "bronze", 6, tip="sand")
            v.disc((0.0, 0.0, 0.139), 0.213, 0.133, "iron", n=9, b=0.014)
            for z in SIDES:
                side = p.place((x + z * 0.621 * w, s * 1.083, 0.599), pitch=z * 31.0)
                side.tile((0.0, 0.0, 0.0), (0.329, 0.31, 0.473), "timber", 0.046, 0.017, 1)
        simple(c, (x, 0.0, 0.586), (0.633, 2.292, 0.388))
        c.front(x, 0.0, w + 0.559).disc((0.0, 0.0, 0.0), w * 1.026, 2.349, "iron", n=14, b=0.067)


def screen(m):
    p, c = m.pair()
    # A long, irregular sun-sift on taller broken stonework. The rising
    # end follows a raked post. A rolled panel exposes the old bench.
    old = None
    for i, x in enumerate((-3.854, -1.13, 1.646, 4.312)):
        z = (4.685, 4.099, 3.672, 3.903)[i]
        tip = (x + 0.186 * np.sin(i * 2.36), 0.0, z)
        q = p.place((x, 0.0, 0.0))
        ashlar(
            q,
            [
                (-1.266, 0.531, 0.783, 0.154),
                (0.204, 0.482, 0.726, 0.136),
                (0.373, 0.431, 0.614, 0.149),
                (0.612, 0.364, 0.522, 0.137),
                (1.16, 0.249, 0.376, 0.12),
            ],
            ["adobe", "sand", "adobe", "sand"],
            hand=0.021,
            hard=True,
        )
        simple(c, (x, 0.0, -0.278), (0.692, 1.16, 1.944))
        p.brace((x, 0.0, 0.941), tip, 0.211, 0.28, "timber", bevel=0.023)
        c.rod((x, 0.0, 0.599), tip, 0.154, "iron", n=6)
        p.disc(tip, 0.196, 0.16, "bronze", n=9, b=0.024)
        if old is not None:
            cable(p, old, tip, 0.082, "bronze", taps=(0.063, 0.937))
            cable(p, (old[0], 0.0, 0.935), (tip[0], 0.0, 0.956), 0.057, "timber", taps=(0.064, 0.943))
            u, v = np.meshgrid(np.linspace(0.0, 1.0, 14), np.linspace(0.0, 1.0, 10))
            h = (1.0 - u) * old[2] + u * tip[2]
            z = h - 0.109 - v * (h - (1.016 if i != 2 else 2.917)) - 0.133 * (1.0 - v) * np.sin(pi * u)
            veil = point(
                (1.0 - u) * old[0] + u * tip[0] + 0.058 * np.sin(3.74 * v),
                0.211 * np.sin(3.173 * v) * np.sin(pi * u) + 0.062 * np.sin(9.0 * pi * u + 0.72 * v),
                z,
            )
            cloth(p, veil, "linen" if i == 3 else "canvas", 0.025)
            for edge in (veil[0], veil[-1]):
                p.tube(edge, 0.042, "bronze", n=6)
            for station in (1, 6, 11):
                x0 = veil[0, station, 0]
                p.rod(veil[0, station], (x0, 0.0, veil[0, station, 2] + 0.235), 0.031, "bronze", n=7)
            if i != 2:
                simple(c, ((x + old[0]) * 0.5, 0.0, 1.826), (2.612, 0.148, 3.516))
                for j in (2, 6):
                    p.tube(veil[j], 0.036, "indigo", n=6)
            else:
                p.tube(veil[-1], 0.161, "indigo", n=9)
        old = tip
    # Settled woven baskets and the cooling bench under the high opening.
    p.tile((0.24, 0.284, -0.167), (2.292, 0.819, 1.299), "adobe", 0.194, 0.071, 2, rim="sand")
    p.tile((0.24, 0.284, 0.494), (2.383, 0.917, 0.128), "timber", 0.137, 0.042, 2)
    simple(c, (0.24, 0.285, -0.047), (2.326, 0.894, 1.178))
    for i, (x, y, r) in enumerate(((-2.667, 0.631, 0.492), (-2.015, 0.89, 0.339), (2.414, 0.756, 0.43))):
        q = p.place((x, y, 0.0))
        h = r * 1.883
        q.pot(
            (0.0, 0.0, 0.0),
            [
                (-0.691, r * 0.706),
                (0.148, r * 0.977),
                (0.41 * h, r),
                (h - 0.127, r * 0.871),
                (h - 0.041, r * 0.862),
                (h, r * 0.796),
            ],
            ["adobe", "canvas", "canvas", "timber", "linen"],
            n=13,
        )
        for z in (0.155, 0.68 * h):
            roundel(q, r - 0.02, z, 0.042, "timber", n=13, sides=6)
        c.pot((x, y, 0.0), [(-0.644, r), (h, r * 0.816)], "iron", n=8)


def casks(m):
    """A return skid carrying salt-glazed ceramic water flasks.

    The handles share a casting at the shoulder. There is one missing
    flask, with an empty low retaining cup and a loose strap in its place.
    """
    p, c = m.pair()
    dunnage(p, c)
    for i, x in enumerate((-1.55, -0.01, 1.514)):
        for j, y in enumerate((-0.615, 0.61)):
            q = p.place((x, y, 0.421), yaw=[3.0, 11.0, -16.0, -23.0, 27.0, 0.0][i * 2 + j])
            foot = (x, y, 0.417)
            q.disc((0.0, 0.0, 0.013), 0.503, 0.102, "timber", 13, b=0.023)
            rim(q, 0.553, 0.089, 0.133, 0.188, "bronze", n=15)
            if (i, j) == (0, 1):
                q.tube(
                    path(
                        (-0.478, 0.0, 0.191),
                        (0.141, 0.354, 0.112),
                        (0.284, -0.491, 0.069),
                        (0.492, -0.247, 0.17),
                        n=12,
                    ),
                    0.041,
                    "brass",
                    n=7,
                )
                c.disc(foot, 0.518, 0.344, "iron", n=10)
                continue
            h = 1.618 + (0.349 if i == 1 else 0.113 * j)
            coat = "lagoon" if i == 1 or (i == 0 and j == 0) else "clay"
            q.pot(
                (0.0, 0.0, 0.0),
                [
                    (0.0, 0.36),
                    (0.177, 0.449),
                    (0.24, 0.477),
                    (0.373, 0.465),
                    (h - 0.481, 0.472),
                    (h - 0.362, 0.49),
                    (h - 0.327, 0.476),
                    (h - 0.112, 0.331),
                    (h - 0.032, 0.242),
                    (h, 0.244),
                ],
                ["clay", "bronze", "sand", coat, "bronze", "brass", coat, "sand", "bronze"],
                n=19,
            )
            for h0, coat0 in ((0.459, "timber"), (h - 0.593, "sand")):
                roundel(q, 0.474, h0, 0.038, coat0, n=16, sides=6)
            boss(q, (0.0, 0.0, h), 0.292, "bronze", 5, tip="brass", n=10)
            for s in SIDES:
                rail = path(
                    (s * 0.424, 0.0, h - 0.583),
                    (s * 0.741, 0.0, h - 0.413),
                    (s * 0.679, 0.0, h + 0.118),
                    (s * 0.241, 0.0, h - 0.052),
                    n=10,
                )
                q.tube(rail, 0.057, "brass", n=7)
            c.pot(foot, [(0.0, 0.481), (h - 0.361, 0.506), (h, 0.301)], "iron", n=10)
    for y in (-1.174, 1.149):
        for x in (-2.172, -0.785, 0.786, 2.184):
            height = 1.638 if abs(x) > 1.0 else 1.96
            q = p.place((x, y, 0.0))
            q.tile((0.0, 0.0, 0.5 * height), (0.154, 0.165, height), "timber", 0.025, 0.018, 1)
            q.tile((0.0, 0.0, height - 0.125), (0.176, 0.183, 0.189), "bronze", 0.036, 0.021, 2, rim="brass")
        for z in (0.764, 1.361):
            p.tile((0.0, y, z), (4.581, 0.09, 0.158), "timber", 0.039, 0.024, 1)
        simple(c, (0.0, y, 0.96), (4.496, 0.127, 1.155))
    # Two low rails brace the bundle and keep the vessels level.
    for x in (-0.785, 0.786):
        cable(p, (x, -1.192, 1.914), (x, 1.181, 1.914), 0.073, "bronze", taps=(0.03, 0.114, 0.846, 0.958))
