"""A windlass for lifting running gear and the old cowls taken off the hull."""

from __future__ import annotations

import numpy as np

from ..kharis_street.sections import SIDES, boss, cable, rim
from ..kharis_windworks.clay import path
from .forms import ashlar, connector, fired, plate, roundel, simple, spring


def pedestal(p, c):
    fired(
        p,
        [
            (-1.751, 3.613),
            (-0.066, 3.387),
            (0.261, 3.263),
            (0.417, 3.102),
            (0.506, 3.032),
            (1.419, 2.771),
            (1.507, 2.727),
            (1.631, 2.733),
            (1.736, 2.521),
        ],
        ["adobe", "adobe", "sand", "sand", "adobe", "sand", "iron", "sand"],
        n=36,
    )
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (1.537, 2.417),
            (1.881, 2.443),
            (2.003, 2.261),
            (2.132, 2.274),
            (2.232, 2.391),
            (2.426, 2.312),
            (2.512, 1.935),
        ],
        ["iron", "bronze", "iron", "brass", "bronze", "sand"],
        n=24,
    )
    c.pot((0.0, 0.0, 0.0), [(-1.626, 3.564), (0.344, 3.184), (1.557, 2.724), (2.423, 2.244)], "iron", 18)
    for i in range(14):
        q = p.place(yaw=360.0 * i / 14.0)
        # Alternating jack bolts and braces catch the rotating table.
        if i % 2:
            q.brace((2.682, 0.0, 1.459), (3.236, 0.0, -0.119), 0.268, 0.261, "bronze", bevel=0.058)
            q.disc((2.616, 0.0, 1.763), 0.114, 0.267, "brass", n=6, b=0.0)
        elif i in (2, 6, 10):
            plate(q.place(yaw=-90.0), (0.0, 2.977, 0.931), 0.437, 0.431, "bronze", "brass", n=5)
        q.tile((2.281, 0.0, 2.081), (0.281, 0.179, 0.339), "iron", 0.058, 0.021, 2)
    # Hand pump under the two release paddles.
    for v in SIDES:
        q = p.place((v * 0.91, 2.411, 0.0))
        q.brace((0.0, 0.61, 0.13), (0.0, 0.0, 2.12), 0.288, 0.26, "iron", bevel=0.039)
        connector(q, (0.0, 0.34, 0.988), (0.0, 0.129, 1.765), 0.183, "brass", "bronze", n=9)
    lid = p.place((0.0, 2.716, 1.376), roll=-21.0)
    lid.tile((0.0, 0.0, 0.0), (1.692, 0.871, 0.337), "bronze", 0.093, 0.047, 2, rim="sand")
    for i in (-0.408, 0.408):
        q = lid.place((i, 0.0, 0.142))
        q.tile((0.0, 0.0, 0.0), (0.581, 0.531, 0.098), "iron", 0.087, 0.027, 1)
        for u in SIDES:
            q.rod((u * 0.196, 0.0, 0.0), (u * 0.195, -0.071, 0.242), 0.044, "brass", n=7)
        q.rod((-0.22, -0.071, 0.242), (0.22, -0.071, 0.242), 0.089, "blue", n=10)


def sheave(p, c, at, r, span, paint, n=9):
    """Serviceable open spokes, double rope flange and a housed axle."""
    q = p.front(*at)
    q.disc((0.0, 0.0, 0.0), r * 0.281, span + 0.451, "iron", n=14, b=0.039)
    rim(q, r, 0.169 * r, 0.0, span, "bronze", n=24)
    for s in SIDES:
        rim(q, r * 1.0, 0.083 * r, s * 0.486 * span, 0.141, paint, n=24)
        wheel = q.place((0.0, 0.0, s * 0.324 * span), pitch=180.0 if s < 0 else 0.0)
        boss(wheel, (0.0, 0.0, span * 0.206), 0.44 * r, "bronze", 6, tip="sand")
        for i in range(n):
            spoke = wheel.place(yaw=360.0 * (i + 0.5) / n)
            spoke.brace((0.209 * r, 0.062, 0.0), (0.861 * r, -0.071, 0.0), 0.126 * r, 0.093, paint, bevel=0.012)
    c.front(*at).disc((0.0, 0.0, 0.0), r, span + 0.136, "iron", n=12, b=0.036)


def derrick(m):
    p, c = m.pair()
    pedestal(p, c)
    pivot = (-1.04, 0.0, 8.482)
    tip = (9.487, 0.0, 15.748)
    crown = (-3.392, 0.0, 18.456)
    end = (-6.612, 0.0, 9.526)
    # Winding drum at the lower fork, and independent block at each bearing.
    sheave(p, c, (-0.116, 0.0, 3.759), 1.216, 2.519, "iron")
    sheave(p, c, pivot, 1.487, 2.793, "blue", n=10)
    sheave(p, c, crown, 0.973, 1.197, "brass")
    sheave(p, c, tip, 0.919, 1.124, "blue", n=8)
    for s in SIDES:
        bow = path(
            (1.419, s * 0.867, 2.264),
            (1.004, s * 1.294, 5.396),
            (-0.577, s * 1.24, 6.62),
            (-1.109, s * 1.118, 8.395),
            n=10,
        )
        spring(p, bow, np.linspace(1.233, 0.744, 10), 0.611, "sand", bevel=0.098)
        spring(c, bow[[0, 3, 6, 9]], np.linspace(1.178, 0.733, 4), 0.579, "iron", bevel=0.0)
        p.tube(bow + (0.14, s * 0.309, 0.0), 0.113, "bronze", n=8)
        p.brace((-1.53, s * 0.946, 2.298), (-1.424, s * 1.198, 8.11), 0.644, 0.892, "bronze", bevel=0.09)
        c.brace((-1.53, s * 0.946, 2.298), (-1.424, s * 1.198, 8.11), 0.636, 0.846, "iron", bevel=0.0)
        for i in range(3):
            q = np.array([-0.267, s * 1.413, 4.04 + i * 1.047])
            a = (-1.42, q[1] - 0.234 * s, q[2] - 0.441)
            b = bow[i + 3]
            p.brace(a, b, 0.192, 0.218, "brass", bevel=0.029)
    # Two longitudinal leaves and a lower tie, lightening towards the tip.
    high = path(pivot, (1.835, 0.0, 11.37), (4.66, 0.0, 14.24), (8.942, 0.0, 15.712), n=16)
    low = path(pivot, (1.84, 0.0, 8.833), (5.467, 0.0, 12.613), tip, n=16)
    for s in SIDES:
        q = high.copy()
        q[:, 1] = s * np.linspace(0.917, 0.302, len(q))
        spring(p, q, np.linspace(0.892, 0.439, len(q)), 0.479, "blue", bevel=0.063)
        spring(c, q[::3], np.linspace(0.836, 0.404, len(q[::3])), 0.409, "iron", bevel=0.0)
        p.tube(q + (0.0, s * 0.243, 0.132), 0.094, "brass", n=8)
        for i in range(1, 14, 2):
            p.brace(low[i], q[i + 1], 0.155, 0.189, "bronze", bevel=0.031)
            p.brace(q[i + 1], low[i + 2], 0.139, 0.175, "sand", bevel=0.018)
    spring(p, low, 0.468, 0.654, "iron", bevel=0.061)
    spring(c, low[::3], 0.463, 0.622, "iron", bevel=0.0)
    # Backstay and counter-weight, built up from sand-filled cartridges.
    for s in SIDES:
        cap = np.add(crown, [0.0, s * 0.427, 0.0])
        tail = np.add(end, [0.0, s * 0.787, 0.0])
        p.brace(np.add(pivot, [0.0, s * 0.846, 0.0]), cap, 0.426, 0.549, "bronze", bevel=0.066)
        p.brace(np.add(pivot, [0.0, s * 0.896, 0.0]), tail, 0.57, 0.678, "blue", bevel=0.066)
        cable(p, cap, tail, 0.115, "iron", taps=(0.081, 0.149, 0.872))
        cable(p, cap, np.add(tip, [0.0, s * 0.47, 0.0]), 0.067, "iron", taps=(0.113, 0.196, 0.879, 0.913))
        connector(p, (tail[0], tail[1], 6.642), tail, 0.181, "bronze", "brass")
    c.brace(pivot, crown, 1.042, 0.636, "iron", bevel=0.0)
    c.brace(pivot, end, 1.54, 0.757, "iron", bevel=0.0)
    for i in range(4):
        p.tile((-6.627, 0.0, 6.791 + i * 0.31), (2.422, 2.264, 0.291), "sand", 0.167, 0.058, 2, rim="adobe")
    p.tile((-6.627, 0.0, 6.598), (2.617, 2.394, 0.162), "iron", 0.128, 0.044, 2)
    for y in SIDES:
        p.brace((-6.622, 1.132 * y, 6.483), (-6.621, 0.83 * y, 9.458), 0.316, 0.228, "bronze", bevel=0.021)
        c.rod((-6.622, 0.985 * y, 6.764), (-6.621, 0.251 * y, 9.458), 0.161, "iron", n=6)
    simple(c, (-6.627, 0.0, 7.172), (2.422, 2.331, 1.347))
    # Working cable on the outside of the leaves. A free, unladen spreader
    # hangs well above walking height, pointing along the aisle.
    for i in range(-3, 4):
        q = p.front(-0.116, 0.0, 3.759)
        roundel(q, 1.217, 0.139 * i, 0.082, "adobe", n=24)
    p.tube(
        path((0.984, 0.0, 3.59), (0.164, 0.0, 8.482), (-2.44, 0.0, 17.671), (-3.108, 0.0, 19.382), n=18),
        0.081,
        "iron",
        8,
    )
    p.rod((-3.465, 0.0, 19.34), (9.777, 0.0, 16.633), 0.089, "adobe", 8)
    for s in SIDES:
        p.rod((tip[0] + s * 0.811, 0.0, 15.845), (tip[0] + s * 0.273, 0.0, 8.253), 0.063, "iron", n=8)
    q = p.place((tip[0], 0.0, 8.186), yaw=18.0)
    r = c.place((tip[0], 0.0, 8.186), yaw=18.0)
    sheave(q, r, (0.0, 0.0, 0.0), 0.421, 0.513, "bronze", n=6)
    q.tile((0.0, 0.0, -0.715), (0.836, 3.643, 0.268), "blue", 0.114, 0.047, 2, rim="sand")
    for s in SIDES:
        q.rod((0.0, 0.0, 0.0), (0.0, s * 1.473, -0.653), 0.083, "bronze", n=7)
        r.rod((0.0, 0.0, 0.0), (0.0, s * 1.473, -0.653), 0.097, "iron", 6)
        rim(q.place((0.0, 1.372 * s, -0.963), pitch=90.0), 0.33, 0.075, 0.0, 0.158, "brass", n=15)
    simple(r, (0.0, 0.0, -0.739), (0.78, 3.578, 0.433))
    c.rod(tip, (tip[0], 0.0, 8.186), 0.137, "iron", 6)


def cowl(m):
    p, c = m.pair()
    # A half-stripped guide channel with the pressure faces resting in
    # two timber cradles. Leave the older cuts half buried in drift sand.
    for s in SIDES:
        x = 3.157 * s
        ashlar(
            p.place((x, 0.0, 0.0)),
            [
                (-1.241, 0.829, 2.163, 0.217),
                (0.317, 0.691, 2.016, 0.197),
                (0.434, 0.667, 1.959, 0.124),
                (0.608, 0.618, 1.835, 0.191),
            ],
            ["adobe", "bronze", "timber"],
            hard=True,
        )
        simple(c, (x, 0.0, -0.271), (1.396, 4.027, 1.717))
    q = p.place((0.0, 0.0, 2.378), pitch=90.0)
    r = c.place((0.0, 0.0, 2.378), pitch=90.0)
    rim(q, 2.267, 0.171, 0.0, 8.441, "blue", n=19, start=-86.0, end=105.0)
    rim(r, 2.282, 0.461, 0.0, 8.612, "iron", n=10, start=-86.0, end=105.0)
    for i, z in enumerate((-4.226, -3.174, -1.179, 0.66, 2.636, 4.203)):
        rim(q, 2.393, 0.573, z, 0.132, "iron" if i < 3 else "bronze", n=18, start=-83.0, end=96.0)
        rim(q, 1.924, 0.117, z, 0.219, "brass", n=16, start=-83.0, end=96.0)
    for i in range(7):
        a = -73.083 + 22.7 * i
        t = q.place(yaw=a)
        t.tile((1.983, 0.0, 0.0), (0.264, 0.114, 8.594), "bronze", 0.03, 0.011, 1)
        if i in (0, 4, 6):
            continue
        for side in SIDES:
            t.tile((1.883, 0.0, side * 2.137), (0.222, 0.417, 3.43), "slate", 0.065, 0.014, 2, rim="bronze")
            t.brace(
                (1.879, -0.08, side * 2.214), (1.394, 0.02, side * 2.187), 0.11, 0.184, "brass", bevel=0.016
            )
    for k in range(4):
        z = 1.012 + 0.064 * k
        p.tube(
            path(
                (-3.31, 1.724, z), (-4.168, 1.412, z + 1.161), (-5.011, -2.238, z + 0.831), (-2.869, -1.49, z)
            ),
            0.059,
            "iron",
            n=7,
        )
