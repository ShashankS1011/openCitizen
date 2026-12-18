"""A two-stage salt glaze kiln separated by a shaded through passage."""

from __future__ import annotations

from math import pi
import numpy as np
from ..kharis_street.sections import SIDES, boss, cable, rim
from ..kharis_windworks.clay import path, point
from .forms import connector, fired, roundel, simple


def mouth(p, c, r, phase):
    """The heat exchanger and radial trimming valves around the green band."""
    for deg in (-42.0, 38.0, 119.0, 208.0):
        q = p.place((0.0, 0.0, 0.0), yaw=deg + phase)
        d = c.place((0.0, 0.0, 0.0), yaw=deg + phase)
        q = q.front(0.0, r - 0.021, 1.134)
        q.disc((0.0, 0.0, 0.0), 0.816, 0.531, "bronze", n=19, b=0.073)
        q.disc((0.0, 0.0, 0.235), 0.724, 0.112, "iron", n=19, b=0.029)
        rim(q, 0.744, 0.087, 0.347, 0.228, "brass", n=22)
        for x in np.linspace(-0.543, 0.543, 7):
            length = 2.0 * np.sqrt(0.647**2 - x * x)
            q.place((0.0, x, 0.349), roll=23.0).tile(
                (0.0, 0.0, 0.0), (length, 0.092, 0.149), "bronze", 0.014, 0.009, 1
            )
        d.front(0.0, r, 1.159).disc((0.0, 0.0, 0.069), 0.789, 0.632, "iron", n=10)
    for deg in (0.0, 96.0, 162.0, 253.0):
        q = p.place((0.0, 0.0, 0.0), yaw=deg + phase).front(0.0, r - 0.137, 2.828)
        q.disc((0.0, 0.0, 0.0), 0.397, 0.471, "bronze", n=15, b=0.049)
        boss(q, (0.0, 0.0, 0.259), 0.343, "sand", 7)
        q.rod((0.0, -0.449, 0.224), (0.0, 0.391, 0.259), 0.052, "timber", n=8)


def dome(p, c, hand):
    r = 2.416 if hand < 0 else 1.917
    h = 6.636 if hand < 0 else 4.54
    mid = r * 0.612
    roof = h - 0.628
    fired(
        p,
        [
            (-1.414, r + 0.386),
            (0.296, r + 0.273),
            (0.449, r + 0.261),
            (0.568, r + 0.112),
            (1.422, r),
            (1.913, r - 0.038),
            (2.052, r + 0.011),
            (2.288, r + 0.027),
            (2.376, r - 0.058),
            (3.052, r - 0.067),
            (3.164, r - 0.022),
            (3.27, r - 0.09),
            (roof - 0.274, mid + 0.203),
            (roof - 0.171, mid + 0.129),
            (roof, mid),
            (h, mid - 0.163),
        ],
        [
            "adobe",
            "sand",
            "adobe",
            "sand",
            "adobe",
            "sand",
            "clay",
            "bronze",
            "lagoon",
            "brass",
            "adobe",
            "clay",
            "sand",
            "adobe",
            "clay",
        ],
        n=37,
        phase=hand,
    )
    c.pot(
        (0.0, 0.0, 0.0),
        [
            (-1.383, r + 0.267),
            (0.426, r + 0.205),
            (0.6, r),
            (3.214, r - 0.042),
            (roof, mid + 0.024),
            (h, mid - 0.15),
        ],
        "iron",
        n=14,
    )
    for i, z in enumerate((0.33, 1.986, 2.23, 3.124, roof - 0.079)):
        b = [r + 0.25, r + 0.038, r + 0.049, r - 0.016, mid + 0.058][i]
        roundel(p, b, z, 0.074, "bronze" if i % 2 else "sand", n=31, sides=7)
    for deg in np.arange(0.0, 360.0, 40.0):
        q = p.place((0.0, 0.0, 0.0), yaw=deg + hand * 6.0)
        q.brace((0.0, r - 0.027, 3.167), (0.0, mid + 0.186, roof - 0.218), 0.176, 0.237, "adobe", bevel=0.033)
        q.tile((0.0, r - 0.01, 3.124), (0.216, 0.211, 0.234), "sand", 0.046, 0.022, 1)
    # Slotted, baffle-capped flue. Bright glaze lies low at hand height.
    q = p.place((0.0, 0.0, h - 0.183))
    old = mid - 0.196
    v = 0.9 if hand > 0 else 1.156
    rim(q, old, 0.233, 0.248, 0.651, "bronze", n=27)
    q.disc((0.0, 0.0, 0.309), old - 0.048, 0.189, "iron", n=24, b=0.046)
    for i in range(10):
        a = q.place((0.0, 0.0, 0.0), yaw=36.0 * i)
        a.brace((0.0, old - 0.079, 0.486), (0.0, old - 0.245, v + 0.781), 0.17, 0.206, "brass", bevel=0.036)
    for lift in (0.656, 0.89, v + 0.244):
        rim(q, old - 0.063, 0.214, lift, 0.081, "iron", n=23)
    q.pot(
        (0.0, 0.0, v + 0.524),
        [
            (0.0, old + 0.233),
            (0.136, old + 0.203),
            (0.201, old + 0.127),
            (0.279, old - 0.036),
            (0.462, 0.488),
            (0.587, 0.256),
        ],
        ["iron", "brass", "bronze", "bronze", "brass"],
        n=27,
    )
    boss(q, (0.0, 0.0, v + 1.121), 0.276, "bronze", 5)
    c.pot((0.0, 0.0, h - 0.148), [(0.0, old), (v + 0.481, old + 0.126), (v + 0.944, 0.346)], "iron", n=10)
    mouth(p, c, r, 6.0 * hand)


def kiln(m):
    p, c = m.pair()
    for side in SIDES:
        centre = (-5.177, 0.027, 0.0) if side < 0 else (4.437, -0.391, 0.0)
        dome(p.place(centre), c.place(centre), side)
    # Four corbelled saddles over the arcaded crossway.
    for u in SIDES:
        for v in SIDES:
            x = u * 2.573
            y = v * 2.223
            q = p.place((x, y, 0.0))
            q.pot(
                (0.0, 0.0, 0.0),
                [
                    (-1.201, 0.581),
                    (0.211, 0.529),
                    (0.387, 0.484),
                    (0.498, 0.403),
                    (2.527, 0.328),
                    (2.718, 0.453),
                    (2.911, 0.523),
                    (3.19, 0.524),
                ],
                ["adobe", "sand", "bronze", "sand", "bronze", "clay", "sand"],
                n=9,
            )
            c.pot((x, y, 0.0), [(-1.211, 0.539), (0.491, 0.491), (2.74, 0.387), (3.27, 0.524)], "iron", n=9)
            for j in range(4):
                xx = x - u * 0.167 * j
                z = 3.282 + 0.201 * j
                p.tile(
                    (xx, y, z),
                    (1.241 + 0.116 * j, 1.233 - j * 0.048, 0.225),
                    "clay" if j == 1 else "adobe",
                    0.115,
                    0.041,
                    2,
                    rim="sand",
                )
                simple(c, (xx, y, z), (1.126 + 0.133 * j, 1.166, 0.237))
            # Hooped copper terminal pipes disappear into the haunch.
            for k in (-0.227, 0.173):
                tube = path(
                    (x + k, y, v * 0.041 + 3.67),
                    (x + k, y + v * 1.01, 3.932),
                    (x + k, y + v * 0.791, 4.472),
                    (x + k, y, 4.606),
                    n=12,
                )
                p.tube(tube, 0.088, "brass" if k < 0 else "bronze", n=8)
    p.tile((-0.313, 0.0, 4.181), (8.231, 5.978, 0.431), "adobe", 0.343, 0.096, 3, rim="sand")
    p.tile((-0.337, 0.0, 4.429), (8.094, 5.711, 0.197), "sand", 0.266, 0.053, 2)
    simple(c, (-0.318, 0.0, 4.225), (8.041, 5.819, 0.513))
    # Slotted copper condenser. Two scrolls over the portal meet the
    # central pressure valve. The outer return feeds each chamber.
    for v in SIDES:
        x0 = -3.878
        wire = np.linspace(0.0, 2.0 * pi * 9.0, 154)
        turn = point(
            x0 + 0.399 + (wire / wire[-1]) * 5.842,
            v * 1.572 + 0.352 * np.sin(wire),
            5.023 + 0.374 * np.cos(wire),
        )
        p.tube(turn, 0.094, "brass", n=8)
        connector(p, (-4.426, v * 1.582, 5.011), (3.184, v * 1.582, 5.011), 0.257, "bronze", "brass")
        for x in (-3.479, 2.363):
            q = p.place((x, v * 1.582, 5.017), pitch=90.0)
            q.disc((0.0, 0.0, 0.0), 0.497, 0.186, "bronze", n=15, b=0.044)
            rim(q, 0.498, 0.079, 0.0, 0.078, "brass", n=19)
        for x in (-3.512, -1.418, 0.761, 2.418):
            p.tile((x, v * 1.583, 4.871), (0.17, 1.127, 0.802), "bronze", 0.029, 0.018, 1, rim="brass")
        simple(c, (-0.49, v * 1.583, 4.857), (6.33, 1.13, 0.891))
        bend = path(
            (2.269, v * 1.581, 5.041),
            (3.853, v * 1.561, 5.127),
            (3.734, v * 1.113, 4.192),
            (4.314, v * 0.819, 3.537),
            n=13,
        )
        p.tube(bend, 0.238, "bronze", n=11)
        cable(p, (-4.251, v * 1.657, 5.119), (-4.237, v * 0.83, 5.824), 0.172, "brass", taps=(0.08, 0.906))
        for i in range(7):
            x = -1.864 + 0.579 * i
            q = p.place((x, v * 3.007, 4.237), roll=-90.0 * v)
            q.tile(
                (0.0, 0.0, 0.0),
                (0.376, 0.358, 0.107),
                "lagoon" if i % 2 else "clay",
                0.079,
                0.024,
                1,
                rim="bronze",
            )
