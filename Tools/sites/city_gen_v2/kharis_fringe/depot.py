"""A through-passage workshop, its glazed flue and the crews' open bench."""

from __future__ import annotations

from math import pi
import numpy as np

from ..kharis_street.sections import SIDES, boss, cable
from ..kharis_windworks.canopy import cloth
from ..kharis_windworks.clay import path, point
from .forms import ashlar, fired, connector, plate, simple, roundel, spring


def stack(p, c):
    # This is a closed process vessel. The occupied working recess is to
    # the east, reached from either end of the shaded through-passage.
    fired(
        p,
        [
            (-1.368, 3.416),
            (0.106, 3.232),
            (0.381, 3.054),
            (0.491, 2.962),
            (0.704, 2.937),
            (3.676, 2.664),
            (4.187, 3.048),
            (4.353, 3.054),
            (4.397, 2.995),
            (4.52, 2.538),
            (4.56, 2.435),
            (5.741, 2.381),
            (5.925, 2.574),
            (6.138, 2.511),
            (6.307, 2.243),
        ],
        [
            "adobe",
            "adobe",
            "sand",
            "adobe",
            "sand",
            "sand",
            "bronze",
            "blue",
            "lime",
            "bronze",
            "sand",
            "adobe",
            "adobe",
            "lime",
        ],
        n=36,
        phase=2.13,
    )
    c.pot(
        (0.0, 0.0, 0.0),
        [
            (-1.332, 3.297),
            (0.427, 3.043),
            (3.671, 2.672),
            (4.26, 3.012),
            (4.539, 2.489),
            (6.148, 2.441),
            (7.022, 1.892),
            (7.31, 0.628),
        ],
        "iron",
        16,
    )
    cap = [(6.152 + 1.192 * np.sin(t), 2.389 * np.cos(t)) for t in np.linspace(0.0, 1.426, 12)]
    p.pot((0.0, 0.0, 0.0), cap, "lime", 28)
    roundel(p, 2.267, 6.536, 0.074, "bronze", n=32)
    for j in range(10):
        q = p.place(yaw=36.0 * j + 7.0)
        # Port sight lines open through a bank of heated louvers.
        q.front(0.0, 2.39, 5.18).tile(
            (0.0, 0.0, 0.0), (0.973, 0.78, 0.156), "bronze", 0.126, 0.042, 2, rim="iron"
        )
        for i in range(4):
            q.place((0.0, 2.542, 4.891 + 0.173 * i), roll=-27.0).tile(
                (0.0, 0.0, 0.0), (1.046, 0.31, 0.084), "blue" if (j + i) % 6 == 0 else "sand", 0.036, 0.019, 1
            )
        if j in (5, 6, 9):
            plate(q, (0.0, 2.853, 1.652), 0.789, 0.529, "bronze", "brass", n=8)
        elif j not in (7, 8):
            rise = path((0.0, 3.21, -1.229), (0.0, 3.162, 1.491), (0.182, 3.087, 2.54), (0.113, 2.86, 4.08))
            q.tube(rise, 0.165, "bronze", n=9)
            for k in (2, 4, 6):
                q.disc(rise[k], 0.207, 0.133, "brass", n=9, b=0.021)
            c.place(yaw=36.0 * j + 7.0).tube(rise[::2], 0.166, "iron", n=7)
        for i in (0, 1):
            a = (0.826 if i else -0.826, 2.836, 3.69)
            q.brace(a, (a[0] * 0.69, 2.352, 2.744), 0.176, 0.36, "adobe", bevel=0.047)
    # A burnished flue rests to one side of an older blocked hood.
    for k, x in enumerate((-0.752, 0.612)):
        q = p.place((x, -0.429, 6.65))
        h = 2.464 if k else 1.784
        q.pot(
            (0.0, 0.0, 0.0),
            [
                (0.0, 0.629),
                (0.812, 0.643),
                (0.936, 0.447),
                (1.037, 0.409),
                (h - 0.268, 0.298),
                (h - 0.217, 0.481),
                (h, 0.423),
            ],
            ["adobe", "adobe", "brass", "bronze", "blue", "bronze"],
            n=14,
        )
        q.disc((0.0, 0.0, h - 0.008), 0.328, 0.087, "iron", n=16, b=0.031)
        c.rod((x, -0.429, 6.672), (x, -0.429, h + 6.61), 0.473, "iron", 8)


def booth(p, c):
    # Three free pillars, a shoulder wall and one reinforced rear wall.
    for x, y in ((1.969, -2.889), (1.968, 2.607), (6.447, 2.62), (6.444, -2.879)):
        q = p.place((x, y, 0.0))
        ashlar(
            q,
            [
                (-1.397, 0.584, 0.682, 0.151),
                (0.217, 0.533, 0.602, 0.152),
                (0.316, 0.521, 0.581, 0.148),
                (0.479, 0.464, 0.517, 0.116),
                (2.917, 0.367, 0.452, 0.087),
                (3.133, 0.471, 0.504, 0.116),
                (3.29, 0.486, 0.526, 0.137),
                (3.383, 0.435, 0.478, 0.116),
            ],
            ["adobe", "adobe", "sand", "sand", "sand", "blue", "adobe"],
            hard=True,
            hand=0.019,
        )
        simple(c, (x, y, 1.016), (0.886, 1.032, 4.68))
    p.tile((4.188, -2.952, 1.046), (4.631, 0.684, 4.596), "adobe", 0.149, 0.111, 3, rim="sand")
    simple(c, (4.188, -2.952, 1.046), (4.586, 0.653, 4.552))
    p.tile((4.207, -0.111, 3.543), (5.851, 6.644, 0.562), "sand", 0.31, 0.122, 3, rim="adobe")
    p.tile((4.209, -0.144, 3.917), (5.136, 5.929, 0.434), "adobe", 0.41, 0.113, 3, rim="sand")
    simple(c, (4.206, -0.119, 3.678), (5.723, 6.541, 0.829))
    for s in SIDES:
        r = p.place((4.211 + 2.452 * s, -0.173, 3.243))
        r.brace((0.0, -3.095, 0.0), (0.0, 3.137, 0.0), 0.285, 0.283, "bronze", bevel=0.043)
        for y in (-2.438, -1.072, 0.0, 1.102, 2.447):
            r.rod((-0.374, y, 0.0), (0.374, y, 0.0), 0.144, "bronze", n=9)
    # Upper draw hood with the visible side of a flywheel and exhaust.
    q = p.place((4.001, -0.997, 4.091), yaw=-13.0)
    q.tile((0.0, 0.0, 0.48), (2.918, 2.526, 1.314), "lime", 0.147, 0.061, 2, rim="sand")
    q.tile((0.0, 0.0, 1.167), (3.127, 2.72, 0.229), "bronze", 0.114, 0.047, 2, rim="blue")
    for k in range(3):
        z = 0.332 + 0.252 * k
        q.tile((0.0, 1.324, z), (2.531, 0.163, 0.149), "iron", 0.059, 0.024, 2)
        q.place((0.0, 1.377, z + 0.076), roll=-12.0).tile(
            (0.0, 0.0, 0.0), (2.687, 0.42, 0.087), "adobe", 0.039, 0.023, 1
        )
    plate(q.place(yaw=90.0), (0.0, 1.386, 0.513), 0.574, 0.571, "bronze", "brass", n=7)
    simple(c.place((4.001, -0.997, 4.091), yaw=-13.0), (0.0, 0.0, 0.593), (2.986, 2.648, 1.326))
    p.tube(
        path(
            (2.821, -1.224, 4.72),
            (1.643, -0.941, 5.053),
            (-0.745, -1.356, 4.592),
            (-1.662, -1.316, 4.13),
            (-2.996, -1.152, 4.811),
        ),
        0.196,
        "bronze",
        n=11,
    )
    # The workbench is visible around three sides. Keep the front open.
    p.tile((4.271, -1.931, -0.211), (3.379, 1.162, 2.011), "sand", 0.146, 0.061, 2, rim="adobe")
    p.tile((4.268, -1.947, 0.848), (3.582, 1.264, 0.219), "bronze", 0.084, 0.031, 2, rim="brass")
    simple(c, (4.268, -1.947, -0.092), (3.541, 1.217, 2.112))
    q = p.front(4.156, -2.622, 2.088)
    q.tile((0.0, 0.0, 0.047), (2.976, 1.162, 0.183), "bronze", 0.136, 0.044, 2, rim="iron")
    for i in range(7):
        r = q.place(((i - 3.0) * 0.387, 0.138, 0.137))
        boss(r, (0.0, 0.0, 0.0), 0.143, "brass", 4, n=9)
        r.tile((0.0, -0.369, 0.024), (0.127, 0.238, 0.067), "blue" if i in (2, 3) else "sand", 0.033, 0.017, 2)
    for i in range(3):
        x = 3.13 + 0.501 * i
        cable(p, (x, -2.471, 1.728), (x, -2.358, 0.907), 0.061, "brass", taps=(0.113, 0.69), n=7)
    # A hand-driven press beside the row of fired clay flasks.
    for j in range(3):
        v = p.place((2.967 + 0.493 * j, -1.802, 0.916))
        h = 0.593 - 0.089 * j
        v.pot(
            (0.0, 0.0, 0.0),
            [(0.0, 0.196), (0.126, 0.23), (0.736 * h, 0.194), (0.886 * h, 0.102), (h, 0.11)],
            ["adobe", "lime", "sand", "blue" if j == 1 else "adobe"],
            n=14,
        )
    p.disc((5.128, -1.883, 0.972), 0.42, 0.103, "iron", n=18, b=0.037)
    connector(p, (5.148, -1.883, 1.012), (5.148, -1.883, 1.718), 0.174, "bronze", "brass")
    p.rod((4.686, -1.875, 1.686), (5.636, -1.875, 1.712), 0.057, "brass", n=8)
    p.rod((5.623, -1.879, 1.712), (5.633, -1.883, 1.875), 0.074, "iron", n=8)


def crossing(p, c):
    # Horseshoe ribs between the vessel and the bench support the
    # swept woven roof. Quarters open at both ends to a 2.6 m aisle.
    for i, y in enumerate((-2.718, 0.0, 2.486)):
        pts = path((-3.381, y, 2.475), (-2.191, y, 4.674), (1.026, y, 4.142), (2.316, y, 2.737), n=14)
        spring(p, pts, 0.489, 0.44, "bronze", bevel=0.053)
        spring(c, pts[::2], 0.442, 0.417, "iron", bevel=0.0)
        p.tube(pts + [0.0, 0.214, 0.0], 0.078, "brass", n=7)
        if i == 1:
            # The centre rib springs from the eave beam between pillars.
            p.brace((2.165, y, 2.758), (2.954, y, 3.458), 0.441, 0.438, "bronze", bevel=0.071)
        p.brace((-3.515, y, 2.788), (-3.724, y * 0.69, 3.672), 0.436, 0.372, "lime", bevel=0.071)
        for u in (0.379, 0.677):
            a = pts[round(u * 13)]
            p.rod(a, (-3.176 + u * 5.447, y, 4.217 - 0.42 * u + 0.291 * np.sin(pi * u)), 0.077, "brass", 7)
    u, v = np.meshgrid(np.linspace(0.0, 1.0, 17), np.linspace(0.0, 1.0, 18))
    x = -3.588 + u * 5.812
    y = -3.49 + 6.926 * v
    rise = 0.213 * np.sin(2.0 * pi * u) * np.sin(pi * v)
    z = (
        4.341
        - 0.547 * u
        + 0.526 * np.sin(pi * u)
        - 0.29 * np.sin(pi * v)
        + rise
        + 0.053 * np.sin(8.0 * pi * u + 0.71 * v)
    )
    canopy = point(x, y, z)
    cloth(p, canopy, "canvas", 0.038)
    cloth(c, canopy[::3, ::4], "iron", 0.124)
    for i in range(0, 17, 4):
        p.tube(canopy[:, i], 0.074, "bronze", 7)
    for edge in (canopy[0], canopy[-1]):
        p.tube(edge, 0.082, "blue", n=7)
        for i in range(2, 16, 3):
            p.rod(edge[i], edge[i] - (0.0, 0.0, 0.324), 0.039, "bronze", 6)
            p.disc(edge[i] - (0.0, 0.0, 0.353), 0.092, 0.127, "brass", 8, b=0.023)
    # Shaded fore-edge of the open shop, tied back to each pillar.
    u, v = np.meshgrid(np.linspace(-1.0, 1.0, 19), np.linspace(0.0, 1.0, 9))
    shuttle = point(
        4.22 + 2.672 * u,
        2.836 + 1.126 * v + 0.117 * v * u * u,
        3.664 - 0.893 * v - 0.145 * (1.0 - u * u) + 0.077 * np.cos(5.0 * pi * u + 0.56 * v),
    )
    cloth(p, shuttle, "canvas", 0.036)
    p.tube(shuttle[-2], 0.045, "blue", n=7)
    for edge in (shuttle[0], shuttle[-1]):
        p.tube(edge, 0.064, "bronze", n=7)
    for s in SIDES:
        p.rod((4.227 + 2.283 * s, 2.781, 2.116), (4.22 + 2.62 * s, 4.068, 2.751), 0.104, "bronze", 7)


def hall(m):
    p, c = m.pair()
    stack(p.place((-5.021, 0.0, 0.0)), c.place((-5.021, 0.0, 0.0)))
    booth(p, c)
    crossing(p, c)
