"""A walk-through house of filters with a vented barrel vault."""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import point, path
from ..kharis_windworks.canopy import cloth
from ..kharis_street.sections import SIDES, cable, boss
from .forms import ashlar, connector, fired, roundel, simple, spring


ROW = (-8.4, -2.8, 2.8, 8.4)
STAND = 4.37
LIFT = 3.24
BAY = 5.6
VAULT = 3.68


def pier(p, c, end):
    # Twice fired. The darker clay is exposed below the splash line.
    ashlar(
        p,
        [
            (-1.49, 1.0, 1.19, 0.19),
            (0.13, 0.961, 1.05, 0.167),
            (0.26, 0.904, 0.987, 0.15),
            (0.47, 0.791, 0.826, 0.155),
            (0.53, 0.761, 0.786, 0.139),
            (2.71, 0.568, 0.641, 0.14),
            (2.796, 0.58, 0.665, 0.14),
            (2.947, 0.596, 0.68, 0.109),
            (3.14, 0.698, 0.808, 0.12),
            (3.33, 0.691, 0.807, 0.12),
            (3.49, 0.604, 0.736, 0.105),
        ],
        ["adobe", "adobe", "sand", "lime", "sand", "lime", "lagoon", "lime", "sand", "lime"],
        hard=True,
        hand=0.022,
    )
    c.pot(
        (0.0, 0.0, 0.0),
        [
            (-1.41, 1.0, 1.26),
            (0.31, 0.996, 1.036),
            (0.49, 0.88, 0.911),
            (2.78, 0.691, 0.757),
            (3.38, 0.835, 0.919),
        ],
        "iron",
        8,
    )
    # Carved water run on the road face. Its return disappears into the plinth.
    if end:
        p.tube(
            path(
                (0.0, 0.349, 3.482),
                (0.0, 1.116, 2.958),
                (0.0, 0.734, 2.843),
                (0.0, 1.004, 0.212),
                (0.0, 0.92, 0.162),
            ),
            0.114,
            "bronze",
            n=9,
        )
        for z, y in ((0.784, 0.911), (2.451, 0.879)):
            p.disc((0.0, y, z), 0.188, 0.169, "brass", n=10, b=0.022)
            p.tile((0.0, y - 0.173, z), (0.508, 0.379, 0.118), "bronze", 0.056, 0.02, 1)
    else:
        # Thin incised clay relief either side of the spout shadow.
        for side in SIDES:
            p.brace((0.45 * side, 0.659, 2.67), (0.561 * side, 0.767, 0.688), 0.13, 0.115, "lime", bevel=0.021)
        hub = p.front(0.0, 0.717, 1.745)
        boss(hub, (0.0, 0.0, 0.0), 0.34, "lagoon", 5, n=12)
        connector(p, (0.0, 0.719, 0.422), (0.0, 0.696, 1.722), 0.107, "iron", "brass", 8)


def rib(t, r=0.0):
    return point(0.0, -(STAND + r) * np.cos(t), LIFT + (VAULT + r) * np.sin(t))


def springer(p, c):
    ts = np.linspace(0.0, pi, 29)
    bow = rib(ts)
    spring(p, bow, 1.075, 0.941, "lime", bevel=0.093, forward=(1.0, 0.0, 0.0))
    spring(c, bow[::2], 1.036, 0.922, "iron", bevel=0.0, forward=(1.0, 0.0, 0.0))
    gate = rib(ts, 0.521)
    p.tube(gate, 0.149, "bronze", n=9)
    for t in ts[2:-2:4]:
        q = rib(t, 0.52)
        p.rod((-0.59, *q[1:]), (0.59, *q[1:]), 0.127, "brass", n=8)
    for hand in SIDES:
        p.tube(rib(ts, -0.489) + (hand * 0.455, 0.0, 0.0), 0.091, "lagoon", n=7)
        for t in (0.436, 0.739, 2.38, 2.695):
            a = rib(t)
            p.place((hand * 0.117, *a[1:]), pitch=90.0).disc(
                (0.0, 0.0, hand * 0.357), 0.172, 0.073, "lagoon" if t < 0.6 or t > 2.5 else "adobe", 8, b=0.016
            )
    # The centre chord is high above a clear route through both ends.
    cable(p, (0.0, -4.28, 3.648), (0.0, 4.28, 3.648), 0.095, "bronze", taps=(0.17, 0.43, 0.57, 0.83))
    for y in (-1.37, 1.37):
        connector(p, (0.0, y, 3.62), (0.0, y, 6.33), 0.063, "bronze", "brass", 8)
        p.rod((0.0, y, 4.75), (0.0, 0.0, 6.48), 0.058, "bronze", 7)


def roof(p, c, k):
    # Shelves stop before the crown. A hinged ceramic cowl spans the
    # opening but remains high enough to let sun reach the workbench.
    wide = BAY - 0.77
    for s in SIDES:
        q = p.place(yaw=0.0 if s < 0 else 180.0)
        r = c.place(yaw=0.0 if s < 0 else 180.0)
        t = np.linspace(-0.026, 1.145, 13)
        spring(q, rib(t), 0.494, wide, "sand", bevel=0.053, forward=(1.0, 0.0, 0.0))
        spring(r, rib(t[::2]), 0.465, wide, "iron", bevel=0.0, forward=(1.0, 0.0, 0.0))
        for x in (-1.65, 0.0, 1.65):
            q.tube(rib(t, 0.224) + (x, 0.0, 0.0), 0.074, "lime", n=7)
        for a, b in ((0.384, 0.448), (1.044, 1.126)):
            spring(
                q, rib(np.linspace(a, b, 4), 0.258), 0.113, wide, "adobe", bevel=0.022, forward=(1.0, 0.0, 0.0)
            )
        edge = rib(1.13)
        q.brace((-0.5 * wide, *edge[1:]), (0.5 * wide, *edge[1:]), 0.394, 0.82, "bronze", bevel=0.046)
        # The front and rear edge over deep, arched open bays.
        curve = np.linspace(-1.0, 1.0, 19)
        header = point((BAY * 0.5 - 0.207) * curve, -STAND, 2.827 + 0.604 * np.sqrt(1.0 - curve**2))
        spring(q, header, 0.683, 0.737, "sand", bevel=0.076)
        spring(r, header[::3], 0.674, 0.69, "iron", bevel=0.0)
        q.tube(header + (0.0, -0.318, 0.196), 0.084, "lime", n=7)
        q.tube(header + (0.0, -0.322, -0.234), 0.076, "lagoon", n=7)
        # Rain gutter catches runoff from the edge.
        cable(
            q, (-2.51, -4.741, 3.329), (2.51, -4.741, 3.329), 0.142, "bronze", taps=(0.095, 0.282, 0.718, 0.905)
        )
        q.tile((0.0, -4.775, 3.431), (0.338, 0.326, 0.574), "lime", 0.014, 0.051, 1, rim="lagoon")
        # Hat outriggers sit on the bronze sides, above the ventilation slot.
        for x in (-1.86, 1.86):
            q.brace((x, edge[1], edge[2]), (x, -1.16, 7.581), 0.236, 0.236, "bronze", bevel=0.043)
            q.rod((x, edge[1], edge[2]), (x, -2.478, 7.006), 0.096, "brass", n=7)
        # Four trapezoidal tiles over each side of the ridge.
        colour = "lagoon" if k == 1 else "lime"
        for j in range(4):
            x = (j - 1.5) * 1.18
            shade = q.place((x, -1.256, 7.483), roll=21.0)
            shade.tile(
                (0.0, 0.0, 0.0),
                (1.146, 2.781, 0.163),
                colour,
                0.121,
                0.047,
                2,
                rim=colour if k == 1 or j == 3 else "sand",
            )
            shade.rod((0.0, -1.49, -0.107), (0.0, 1.37, -0.107), 0.082, "bronze", n=7)
            shade.disc((0.0, -1.194, 0.079), 0.099, 0.122, "brass", 7, b=0.023)
        for x in (-1.65, 1.65):
            r.rod((x, edge[1], edge[2]), (x, -2.478, 7.006), 0.1, "iron", 7)
        simple(r.place((0.0, -1.256, 7.483), roll=21.0), (0.0, 0.0, 0.0), (4.743, 2.781, 0.192))
        q.brace((-2.461, -1.966, 7.069), (2.461, -1.966, 7.069), 0.184, 0.192, "bronze", bevel=0.026)
    connector(p, (-2.86, 0.0, 7.969), (2.86, 0.0, 7.969), 0.174, "bronze", "brass", 12)


def vessels(p, c, reverse):
    # Each battery is set inboard of an open bay. The centre
    # passage and the main longitudinal aisle stay entirely open.
    p.tile((0.0, 0.0, -0.442), (4.148, 1.727, 1.527), "adobe", 0.318, 0.091, 3, rim="sand")
    p.tile((0.0, 0.0, 0.342), (4.22, 1.806, 0.236), "lime", 0.291, 0.077, 3, rim="lagoon")
    simple(c, (0.0, 0.0, -0.42), (4.086, 1.689, 1.681))
    for i, (x, h) in enumerate(((-1.334, 2.428), (0.0, 1.838), (1.386, 2.211))):
        q = p.place((x, 0.0, 0.0))
        t = (i + reverse) % 2 == 1
        grade = "lagoon" if t else "adobe"
        fired(
            q,
            [
                (0.4, 0.421),
                (0.589, 0.518),
                (0.681, 0.514),
                (0.776, 0.381),
                (0.92, 0.439),
                (h - 0.496, 0.612),
                (h - 0.339, 0.608),
                (h - 0.242, 0.526),
                (h - 0.061, 0.361),
                (h, 0.282),
            ],
            ["bronze", "brass", "bronze", "lime", grade, grade, "lime", "sand", "bronze"],
            n=22,
            irregular=0.016,
        )
        q.disc((0.0, 0.0, h), 0.311, 0.19, "bronze", 14, b=0.046)
        connector(q, (0.0, 0.0, h), (0.0, 0.0, 2.776), 0.106, "iron", "brass")
        for z, r in ((h - 0.497, 0.618), (h - 0.328, 0.593)):
            roundel(q, r, z, 0.048, "bronze", 22)
        boss(q.front(0.0, 0.513, 1.134), (0.0, 0.0, 0.0), 0.174, "brass", 5)
        c.pot((x, 0.0, 0.0), [(0.34, 0.454), (0.91, 0.444), (h - 0.452, 0.594), (h, 0.341)], "iron", 10)
    cable(p, (-2.594, 0.0, 2.754), (2.594, 0.0, 2.754), 0.134, "bronze", taps=(0.224, 0.47, 0.777))
    for s in SIDES:
        p.rod((s * 2.39, 0.0, 2.75), (s * 2.81, -1.816, 2.71), 0.123, "bronze", 7)
        p.tube(
            path(
                (s * 1.356, 0.378, 0.89),
                (s * 1.18, 0.898, 0.788),
                (s * 0.489, 0.732, 0.695),
                (s * 0.39, 0.397, 0.598),
            ),
            0.076,
            "bronze",
            8,
        )


def drape(p, c, hand):
    # Salt-bleached canvas behind the jars, belayed at one corner.
    # Keep it inside the pier faces and out of the central crossing.
    top = (0.0, -4.17, 2.713)
    cable(p, (-2.376, top[1], top[2]), (2.376, top[1], top[2]), 0.062, "bronze", taps=(0.17, 0.82))
    u, v = np.meshgrid(np.linspace(0.0, 1.0, 30), np.linspace(0.0, 1.0, 13))
    tug = np.exp(-(((u - (0.13 if hand < 0.0 else 0.81)) / 0.215) ** 2))
    scooped = 1.0 - (2.0 * u - 1.0) ** 2
    crease = 0.043 * np.sin(2.0 * pi * (9.35 * u + 0.314 * v)) + 0.026 * np.cos(17.0 * pi * u - 1.52 * v)
    x = (u - 0.5) * (3.974 - 0.41 * v + 0.21 * tug * v) + hand * 0.088 * v * v
    y = top[1] + crease + 0.246 * scooped * np.sin(3.41 * v) + 0.046 * tug
    z = (
        top[2]
        - 0.065
        - 0.131 * scooped
        - v * (2.385 - 0.936 * tug - 0.114 * hand)
        + 0.029 * np.sin(14.2 * u + 0.711 * v)
    )
    curtain = point(x, y, z)
    cloth(p, curtain, "canvas", 0.024)
    p.tube(curtain[-1], 0.053, "bronze", n=6)
    p.tube(curtain[-2], 0.037, "lagoon", n=7)
    for i in range(1, 30, 4):
        p.tube(
            path(
                curtain[1, i],
                (curtain[0, i, 0], -3.917, 2.895),
                (curtain[0, i, 0], -4.417, 2.816),
                curtain[0, i],
                n=8,
            ),
            0.032,
            "brass",
            n=6,
        )
    stand = curtain[-1, 1 if hand < 0 else -2]
    p.rod(stand, (hand * 2.44, -4.17, 1.83), 0.044, "bronze", n=7)
    # A thin approximation at seated eye level, behind the row of filters.
    c.rod((-2.461, -4.17, 2.682), (2.461, -4.17, 2.682), 0.073, "iron", 7)
    simple(c, (0.0, -4.132, 1.739), (3.823, 0.143, 1.888))


def readout(p, q):
    # Shared pressure drum behind a small sloping hood.
    panel = p.front(0.0, 0.824, 1.058)
    panel.tile((0.0, 0.0, 0.0), (1.023, 0.523, 0.143), "bronze", 0.083, 0.034, 2, rim="brass")
    panel.tile((0.0, 0.0, 0.076), (0.961, 0.456, 0.048), "iron", 0.061, 0.013, 2)
    for i in range(3):
        drum = panel.place(((i - 1.0) * 0.301, 0.0, 0.087))
        drum.disc((0.0, 0.0, 0.0), 0.134, 0.094, "bronze", n=16, b=0.018)
        drum.disc((0.0, 0.0, 0.051), 0.107, 0.037, "lime", n=16, b=0.011)
        drum.place((0.0, 0.0, 0.068), yaw=q * (73 + 17 * i)).brace(
            (-0.027, 0.0, 0.0), (0.095, 0.0, 0.0), 0.024, 0.032, "iron", bevel=0.003
        )
        drum.disc((0.0, 0.0, 0.074), 0.023, 0.042, "brass", n=8)
    for i in SIDES:
        p.rod((0.389 * i, 0.778, 0.414), (0.389 * i, 0.789, 1.06), 0.039, "bronze", n=8)
        p.disc((0.389 * i, 0.778, 0.47), 0.061, 0.082, "brass", n=8)
    p.place((0.0, 0.749, 1.348), roll=-8.0).tile(
        (0.0, 0.07, 0.0), (1.16, 0.264, 0.061), "lagoon", 0.033, 0.013, 1
    )


def gallery(m):
    p, c = m.pair()
    for i, x in enumerate(ROW):
        for hand in SIDES:
            pose = (x, hand * STAND, 0.0)
            yaw = 180.0 if hand < 0 else 0.0
            pier(p.place(pose, yaw=yaw), c.place(pose, yaw=yaw), i in (0, 3))
        springer(p.place((x, 0.0, 0.0)), c.place((x, 0.0, 0.0)))
    for i, x in enumerate((-BAY, 0.0, BAY)):
        roof(p.place((x, 0.0, 0.0)), c.place((x, 0.0, 0.0)), i)
    for s in SIDES:
        pose = (BAY * s, -2.677, 0.0)
        vessels(p.place(pose), c.place(pose), int(s > 0))
        readout(p.place(pose), s)
        drape(p.place((BAY * s, 0.0, 0.0)), c.place((BAY * s, 0.0, 0.0)), s)
