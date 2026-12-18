"""Settling tanks, winding reels and insulated buried water mains."""

from __future__ import annotations

import random

import numpy as np

from ..kharis_street.sections import SIDES, boss, cable, rim
from ..kharis_windworks.clay import path
from .forms import ashlar, buttress, connector, fired, plate, roundel, simple
from .scree import spall


def pan(m):
    p, c = m.pair()
    # The solid ceramic waterline is interrupted where the feed enters.
    # A recessed cartridge keeps sand out of the buried settling tank.
    fired(
        p,
        [
            (-1.389, 6.284),
            (0.158, 5.922),
            (0.411, 5.726),
            (0.527, 5.641),
            (1.588, 5.357),
            (1.692, 5.354),
            (1.763, 5.218),
            (1.827, 5.041),
            (1.826, 4.857),
            (1.695, 4.719),
            (1.216, 4.644),
            (0.842, 4.373),
            (0.721, 4.179),
        ],
        [
            "adobe",
            "sand",
            "adobe",
            "sand",
            "adobe",
            "lagoon",
            "lime",
            "lime",
            "lagoon",
            "adobe",
            "adobe",
            "iron",
        ],
        n=48,
        irregular=0.043,
    )
    c.pot(
        (0.0, 0.0, 0.0),
        [
            (-1.387, 6.203),
            (0.314, 5.842),
            (1.76, 5.309),
            (1.811, 4.754),
            (1.37, 4.477),
            (1.162, 3.361),
            (1.017, 1.5),
        ],
        "iron",
        24,
    )
    for i, a in enumerate(np.arange(0.0, 360.0, 15.0)):
        if i in (3, 4, 8, 12, 16, 17):
            continue
        q = p.place(yaw=a)
        rim(q, 5.39, 0.743, 1.82, 0.19, "sand" if i % 4 else "adobe", n=3, start=0.372, end=14.725)
        if i % 3 == 2:
            q.disc((5.086, 0.328, 1.943), 0.194, 0.213, "bronze", n=9, b=0.068)
    rnd = random.Random(2833)
    for i in (0, 5, 8, 11, 16, 17, 22):
        q = p.place(yaw=i * 15.0 + 3.0)
        if i != 16:
            buttress(q, (5.423, 0.0, 0.0), 0.0, 1.606, 0.628, -1.137, 1.278, 0.354, "adobe", "sand")
            c.place(yaw=i * 15.0 + 3.0).brace(
                (5.994, 0.0, -0.913), (5.584, 0.0, 1.506), 0.891, 0.935, "iron", bevel=0.0
            )
        for k in range(5):
            spall(
                q,
                rnd,
                rnd.uniform(5.845, 6.523),
                rnd.uniform(-1.178, 1.438),
                rnd.uniform(0.217, 0.493),
                rnd.uniform(0.156, 0.382),
                rnd.uniform(0.134, 0.367),
                rnd.choice(("adobe", "sand")),
            )
    for i, r in enumerate((1.639, 2.746, 3.855, 4.221)):
        rim(p, r, 0.142, 1.121, 0.578, "iron", n=48)
        roundel(p, r - 0.068, 1.423, 0.073, "brass" if i == 1 else "bronze", 42)
    for j in range(42):
        q = p.place(yaw=j * (360.0 / 42))
        # Gradual change of rake round the filter. Three are missing.
        if j not in (6, 17, 18):
            q.brace(
                (1.371, -0.319, 1.144),
                (4.234, -0.019, 1.187),
                0.323,
                0.127,
                "bronze" if j % 7 else "lagoon",
                bevel=0.017,
            )
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (0.688, 1.459),
            (1.476, 1.487),
            (1.53, 1.362),
            (1.573, 1.224),
            (1.888, 1.101),
            (2.094, 0.846),
            (2.186, 0.384),
        ],
        ["iron", "brass", "iron", "lagoon", "lime", "lagoon"],
        n=28,
    )
    c.disc((0.0, 0.0, 1.548), 1.312, 1.072, "iron", 12, b=0.17)
    boss(p, (0.0, 0.0, 2.101), 0.521, "brass", 6)
    # A paired pipe climbs out of the grade alongside the main valve.
    q = p.place(yaw=54.0)
    qs = c.place(yaw=54.0)
    for side in SIDES:
        x = 0.316 * side
        line = path(
            (x, 0.317, 1.693),
            (x, 1.881, 1.757),
            (x, 3.861, 1.758),
            (x, 4.253, 1.981),
            (x, 4.886, 2.291),
            (x, 5.53, 2.216),
            (x, 6.315, 2.34),
            (x, 6.414, 1.766),
            (x, 6.433, 0.446),
            (x, 6.433, -1.118),
            n=24,
        )
        q.tube(line, 0.197, "bronze", n=11)
        for j in (5, 8, 12, 16, 20):
            connector(q, line[j - 1], line[j + 1], 0.193, "bronze", "brass", n=10)
        qs.tube(line[::3], 0.21, "iron", n=7)
    q.tile((0.0, 6.483, -0.237), (1.439, 1.147, 1.464), "adobe", 0.213, 0.054, 2, rim="sand")
    simple(qs, (0.0, 6.483, -0.236), (1.421, 1.107, 1.448))
    q.front(0.0, 6.495, 1.086).disc((0.0, 0.0, 0.0), 0.462, 0.478, "iron", 14, b=0.042)
    wheel = q.front(0.0, 6.494, 1.086)
    boss(wheel, (0.0, 0.0, 0.239), 0.312, "lagoon", 6)
    roundel(wheel, 0.569, 0.247, 0.065, "brass", 20)
    for phase in range(5):
        wheel.place(yaw=phase * 72.0).rod((0.22, 0.0, 0.247), (0.552, 0.0, 0.247), 0.043, "bronze", n=7)


def still(m):
    p, c = m.pair()
    # Porous clay tower on a fired collar, turning the local hot air
    # through a series of cooling screens above the service pipes.
    fired(
        p,
        [
            (-1.496, 3.116),
            (0.13, 3.064),
            (0.34, 2.818),
            (0.423, 2.763),
            (0.547, 2.716),
            (1.884, 2.473),
            (2.123, 2.643),
            (2.533, 2.634),
            (2.644, 2.493),
            (2.683, 2.284),
            (3.33, 1.871),
            (3.366, 1.748),
        ],
        ["adobe", "sand", "adobe", "sand", "sand", "bronze", "lime", "lagoon", "bronze", "adobe", "lime"],
        n=31,
    )
    c.pot(
        (0.0, 0.0, 0.0),
        [
            (-1.486, 3.114),
            (0.262, 2.918),
            (1.877, 2.488),
            (2.583, 2.611),
            (3.476, 1.823),
            (5.951, 2.148),
            (6.79, 2.363),
            (7.21, 2.008),
            (7.473, 1.077),
        ],
        "iron",
        16,
    )
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (3.236, 1.597),
            (4.553, 1.62),
            (5.925, 1.961),
            (6.093, 2.222),
            (6.549, 2.337),
            (6.807, 2.339),
            (6.906, 2.304),
            (6.977, 2.17),
            (7.282, 1.464),
            (7.469, 0.781),
        ],
        ["iron", "iron", "bronze", "lagoon", "sand", "adobe", "lime", "lime", "adobe"],
        n=33,
    )
    for z in np.linspace(3.533, 5.922, 7):
        r = 1.834 + 0.145 * (z - 3.37)
        rim(p, r, 0.299, z, 0.11, "bronze", n=23)
    for j in range(17):
        q = p.place(yaw=j * 360.0 / 17.0)
        q.brace(
            (1.666, 0.337, 3.347),
            (2.087, -0.136, 6.123),
            0.29,
            0.215,
            "lime" if j % 4 else "brass",
            bevel=0.019,
        )
    for i in range(5):
        q = p.place(yaw=11.0 + i * 72.0)
        plate(q, (0.0, 2.687, 1.294), 0.637, 0.477, "bronze", "brass", n=7)
        tube = path(
            (0.765, 2.954, -1.222),
            (0.765, 3.11, 1.756),
            (0.848, 2.78, 2.381),
            (0.724, 1.95, 3.184),
            (0.68, 1.32, 3.419),
            n=14,
        )
        q.tube(tube, 0.142, "bronze", n=8)
        c.place(yaw=11.0 + i * 72.0).tube(tube[::3], 0.179, "iron", n=6)
        q.disc((0.765, 2.957, 0.151), 0.292, 0.617, "adobe", n=9, b=0.093)
    for i, r in enumerate((0.695, 0.476, 0.352)):
        x = 0.313 * (i - 1.0)
        height = 1.563 - 0.317 * i
        q = p.place((x, i * 0.526 - 0.628, 7.126))
        q.pot(
            (0.0, 0.0, 0.0),
            [
                (0.0, 0.814 * r),
                (0.388, r),
                (0.469, r),
                (0.677, 0.64 * r),
                (height, 0.566 * r),
                (height + 0.108, 0.823 * r),
                (height + 0.244, 0.835 * r),
            ],
            ["bronze", "brass", "bronze", "iron", "brass", "bronze"],
            n=12,
        )
        q.disc((0.0, 0.0, height + 0.237), 0.642 * r, 0.039, "iron", n=13, b=0.0)


def header(m):
    p, c = m.pair()
    # Unequal lengths of pipe leave the bore on separate stone shoes,
    # descending below grade at both ends. The runner line is a handrail.
    for i, s in enumerate(SIDES):
        x = (5.974 - 0.987 * i) * s
        for y, r, z in ((-0.362, 0.392, 1.739), (0.44, 0.199, 1.268)):
            d = path(
                (0.0, y, z),
                (0.356 * x, y, z + 0.118 * s),
                (0.817 * x, y, z - 0.075 * s),
                (0.988 * x, y, z + 0.072),
                (x, y, 0.526),
                (x, y, -1.18),
                n=17,
            )
            p.tube(d, r, "bronze" if y > 0.0 else "iron", n=11)
            c.tube(d[::2], r * 0.971, "iron", n=7)
            for j in (6, 10, 14):
                connector(p, d[j - 1], d[j + 1], r * 0.986, "bronze", "brass", n=9)
            p.disc((x, y, -0.231), 1.63 * r, 1.08, "adobe", n=10, b=0.053)
        shoe = (x * 0.42, 0.0, 0.0)
        ashlar(
            p.place(shoe),
            [
                (-1.216, 0.564, 1.097, 0.149),
                (0.149, 0.512, 1.039, 0.142),
                (1.077, 0.411, 0.936, 0.143),
                (1.19, 0.513, 0.976, 0.136),
                (1.391, 0.516, 0.989, 0.141),
            ],
            ["adobe", "sand", "sand", "bronze"],
            hard=True,
            hand=0.034,
        )
        simple(c.place(shoe), (0.0, 0.0, 0.113), (0.892, 1.883, 2.459))
    q = p.front(0.0, 0.508, 1.664)
    q.disc((0.0, 0.0, -0.488), 0.617, 1.146, "bronze", n=17, b=0.073)
    boss(q, (0.0, 0.0, 0.09), 0.541, "lagoon", 8)
    q.disc((0.0, 0.0, 0.191), 0.153, 0.159, "brass", n=7)
    c.rod((0.0, -0.69, 1.672), (0.0, 0.653, 1.672), 0.587, "iron", n=8)
    for i, s in enumerate(SIDES):
        x = s * (4.116 - i * 0.536)
        connector(p, (x, -0.35, 1.63), (x, -0.348, 2.53), 0.128, "bronze", "brass", 8)
    cable(p, (-4.14, -0.35, 2.501), (3.593, -0.346, 2.501), 0.053, "bronze", taps=(0.112, 0.637))
