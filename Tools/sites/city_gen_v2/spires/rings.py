"""Low waterfront terraces and the round commercial plots behind Parliament."""

from __future__ import annotations

import math

from ..waterfront_mesh import oval, rect
from .forms import collar, instrument, rail, section, tower


def lantern(m, x, y, z, count=12):
    """Ribbed weather cap set inside a segmented storm shutter."""
    chalk = m.slots["hull"]
    m.drum(x, y, z + 0.54, 10.0, 10.0, 1.18, m.slate, 32, True)
    collar(m, (x, y, z + 0.7), 1.14, 8.6, 1.59, (m.gold, chalk), 32, solid=True)
    collar(m, (x, y, z + 1.31), 0.28, 9.96, 0.52, (m.gold, m.cyan), 32)
    dome = [
        oval(x, y, z + h, r, r, 3 * count) for h, r in ((1.0, 8.9), (2.0, 8.2), (4.4, 6.3), (5.38, 4.5), (5.73, 2.5))
    ]
    m.loft(dome, m.ink, True)
    for i in range(count):
        theta = 360.0 * i / count
        frame = m.moved(x, y, z, theta)
        sections = [
            section(r, 0.0, h, w, d, 0.17, sides=1)
            for h, r, w, d in (
                (1.26, 8.89, 0.83, 1.28),
                (3.47, 7.73, 0.59, 1.45),
                (5.1, 6.1, 0.72, 1.05),
                (5.82, 3.81, 0.48, 0.61),
            )
        ]
        rail(frame, sections, (m.gold, chalk) * 4)
        frame.box(10.31, 0.0, 1.24, 0.71, 0.84, 1.36, m.gold, False, 0.16)
        frame.box(10.68, 0.0, 1.26, 0.12, 0.56, 0.54, m.window)
        f = m.moved(x, y, z, theta + 360.0 / (count * 3.0))
        rail(
            f,
            [
                rect(r, 0.0, h, 0.27, 0.18)
                for h, r in ((1.21, 8.83), (2.0, 8.21), (4.4, 6.34), (5.38, 4.53), (5.91, 2.56))
            ],
            (m.gold,) * 4,
            solid=False,
        )
    collar(m, (x, y, z + 5.38), 0.91, 1.61, 2.76, (m.gold, m.steel), 32, solid=True)
    m.drum(x, y, z + 6.1, 2.0, 2.0, 0.19, m.window, 20)
    m.drum(x, y, z + 6.18, 1.46, 1.46, 1.07, m.steel, 20, True)


def lagoon(m):
    """Three displaced residential tiers below the tide observatory."""
    chalk = m.slots["hull"]
    start = 8.13
    for k, (n, x, y, w, d) in enumerate(
        ((9, -0.48, 0.0, 33.1, 34.0), (7, 0.12, 0.85, 29.31, 28.35), (5, -0.57, 2.15, 23.94, 23.14))
    ):
        end = tower(
            m,
            start,
            n,
            3.62,
            701 + 37 * k,
            lambda t: (x + 0.36 * t, y + 0.31 * t, w - 0.51 * t, d - 0.21 * t, 0.78, -3.0 - 3.87 * k),
            sides=20,
            skin=chalk,
            trim=m.titanium,
            glow=0.46,
            cycle=4,
            reach=0.81,
            ribs=(1, 5, 11, 15),
            breadth=0.89,
            rib_material=m.gold,
        )
        if k != 2:
            m.drum(x, y, end + 0.25, w * 0.479, d * 0.476, 0.95, m.slate, 24, True)
        start = end + 0.56
    lantern(m, -0.22, 2.46, end - 0.06)
    for i in range(8):
        f = m.moved(-0.22, 2.46, end, i * 45.0)
        f.box(11.34, 0.0, 0.49, 1.16, 2.72, 1.0, m.slate, True, 0.22)
        for j in range(4):
            f.box(11.34, (j - 1.5) * 0.55, 1.04, 1.1, 0.23, 0.11, m.titanium)
    for s in (-1.0, 1.0):
        p = m.moved(0.0, 0.0, 0.0, 0.0 if s == 1.0 else 180.0)
        rings = [
            section(a, b, z, w, 5.6, 0.76, turn, sides=1)
            for a, b, z, w, turn in (
                (16.1, -2.0, 8.1, 2.28, 0.0),
                (16.45, -1.0, 40.0, 2.62, 1.0),
                (14.28, 0.92, 70.0, 2.52, 9.0),
                (11.32, 1.21, end - 0.88, 2.22, 12.0),
            )
        ]
        rail(p, rings, (m.gold, chalk) * 4, rails=((3, 0.15, 0.46, 0.071, m.gold),))


def headland(m):
    """Tapered habitat on a sheltered corner lot with two nested lookout galleries."""
    chalk = m.slots["hull"]

    def form(t):
        return 2.5 * math.sin(4.0 * t), 3.0 * t, 32.0 - 12.0 * t, 33.2 - 13.2 * t, 0.84

    roof = tower(
        m,
        8.13,
        22,
        4.12,
        691,
        form,
        sides=16,
        skin=m.titanium,
        trim=m.slate,
        glow=0.38,
        cycle=5,
        reach=0.81,
        ribs=(1, 5, 9, 13),
        breadth=1.3,
        rib_material=chalk,
    )
    cap = m.moved(-0.68, 1.23, roof - 0.4)
    cap.loft(
        [oval(0.0, 0.0, h, r, r, 32) for h, r in ((0.0, 9.81), (2.0, 11.51), (7.0, 16.51), (8.4, 17.41))],
        m.steel,
        True,
    )
    collar(cap, (0.0, 0.0, 7.41), 1.5, 16.2, 2.5, (m.gold, chalk), 32, solid=True)
    tower(
        cap,
        8.3,
        2,
        4.3,
        437,
        lambda t: (0.0, 0.0, 34.0 - t, 34.0 - t, 1.0),
        sides=24,
        skin=m.gold,
        trim=m.titanium,
        reach=0.79,
        glow=0.74,
    )
    collar(cap, (0.0, 0.0, 16.21), 2.1, 14.19, 4.81, (m.gold, chalk), 32, solid=True)
    collar(cap, (0.0, 0.0, 17.41), 0.38, 18.51, 0.65, (m.cyan, m.cyan), 32)
    cap.drum(0.0, 0.0, 18.17, 14.3, 14.3, 1.01, m.slate, 32, True)
    tower(
        cap,
        18.61,
        2,
        3.82,
        68,
        lambda t: (0.0, 0.0, 25.0 - 6.0 * t, 25.0 - 6.0 * t, 0.91),
        sides=18,
        skin=m.pearl,
        trim=m.gold,
        reach=0.78,
        glow=0.69,
    )
    collar(cap, (0.0, 0.0, 26.21), 1.52, 5.76, 3.9, (m.gold, chalk), 24, solid=True)
    cap.drum(0.0, 0.0, 27.29, 6.25, 6.25, 1.71, m.steel, 24, True)
    instrument(cap, 0.0, 0.0, 28.0, 24.0)
    for i in range(0, 8):
        frame = cap.moved(0.0, 0.0, 0.0, i * 45.0)
        frame.beam((17.3, 0.0, 17.81), (9.45, 0.0, 27.37), 0.96, chalk, 1.39, True)
        frame.beam((9.9, 0.0, 0.41), (17.74, 0.0, 7.63), 1.18, m.titanium, 1.46, True)
        frame.box(18.25, 0.0, 13.15, 1.36, 1.61, 10.08, chalk, True, 0.31)


def crescent(m):
    """A low summer house. Split service spine shelters the upper glasshouse."""
    chalk = m.slots["hull"]
    z = 8.13
    for i, (x, y, n, w, d) in enumerate(
        ((0.0, 0.0, 6, 35.8, 36.0), (2.0, 1.69, 4, 31.6, 30.2), (4.0, 3.3, 4, 25.8, 24.8))
    ):
        cap = tower(
            m,
            z,
            n,
            4.0,
            179 + 10 * i,
            lambda t: (x, y, w - 1.5 * t, d - 1.3 * t, 6.5),
            sides=3,
            skin=chalk,
            trim=m.steel,
            reach=0.79,
            glow=0.45,
            cycle=3,
        )
        z = cap - 0.08
    m.loft(
        [
            section(4.0, 3.3, z + h, 23.0 - u, 22.0 - u, 4.0, sides=2)
            for h, u in ((0.0, 0.0), (1.0, 0.9), (6.0, 7.0), (7.5, 11.1))
        ],
        m.slots["curtain"],
        True,
    )
    for i in range(7):
        x = 4.0 + (i - 3) * 2.2
        m.beam((x, -7.6, z + 0.01), (x, -1.72, z + 7.71), 0.43, m.gold, 0.71, True)
        m.beam((x, -1.72, z + 7.71), (x, 8.64, z + 7.71), 0.57, chalk, 0.62, True)
        m.beam((x, 8.64, z + 7.71), (x, 14.4, z + 0.01), 0.43, m.titanium, 0.71, True)
    for s in (-1.0, 1.0):
        local = m.moved(0.0, 0.0, 0.0, 0.0, s)
        rail(
            local,
            [
                section(x, y, h, w, d, 0.61, sides=1)
                for x, y, h, w, d in (
                    (17.3, -2.0, 8.04, 3.8, 9.3),
                    (16.9, 0.0, 28.0, 4.2, 6.71),
                    (15.61, 2.0, 50.0, 3.6, 5.41),
                    (13.5, 5.0, z + 3.0, 2.6, 4.1),
                    (9.0, 8.0, z + 8.0, 2.0, 2.8),
                )
            ],
            (m.gold, chalk) * 4,
            rails=((3, 0.23, 0.63, 0.08, m.titanium),),
        )
