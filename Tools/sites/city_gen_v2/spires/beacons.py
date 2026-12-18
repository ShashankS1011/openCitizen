"""Maritime superstructures of the two long waterfront lots."""

from __future__ import annotations

import math

from ..waterfront_mesh import rect
from .forms import collar, instrument, rail, section, tower


def arc(m, z, rx, rz, start, sweep, breadth, width, fore, materials, solid=False):
    """A profiled girder rolled in the vertical plane, with a true opening."""

    def rib(angle):
        u = math.cos(angle)
        v = math.sin(angle)
        return [
            ((rx + dx) * u, fore + dy, z + (rz + dx) * v)
            for dx, dy, _ in rect(0.0, 0.0, 0.0, breadth, width, min(0.52, 0.18 * min(breadth, width)))
        ]

    n = max(3, round(sweep / 5.0))
    loop = [rib(math.radians(start + sweep * k / n)) for k in range(n + 1)]
    if sweep < 360.0:
        m.face(loop[0][::-1], materials[0], solid)
        m.face(loop[-1], materials[0], solid)
    for a, b in zip(loop, loop[1:]):
        for i in range(8):
            j = (i + 1) % 8
            m.face((a[i], a[j], b[j], b[i]), materials[i // 2], solid)


def gallery(m, x, y, z, span, width, *, turn=0.0, double=False):
    # Dark underside and forward, recessed bridge promenade between the shafts.
    local = m.moved(x, y, z, turn)
    top = tower(
        local,
        0.0,
        2 if double else 1,
        4.46,
        int(z * 31),
        lambda h: (0.0, 0.0, span, width, 2.2),
        skin=m.slots["hull"],
        trim=m.titanium,
        glow=0.68,
        reach=0.71,
    )
    for s in (-1.0, 1.0):
        local.box(0.0, s * (width * 0.5 + 1.23), 0.47, span - 4.54, 0.28, 0.21, m.gold)
        local.box(0.0, s * (width * 0.5 + 1.14), top - 0.49, span - 4.72, 0.32, 0.22, m.window)


def runner(m, axis, slot, *, inlay=True):
    """Rising return flanges on the load spine."""
    rails = (
        (
            (1, 0.13, 0.34, 0.102, m.gold),
            (3, 0.49, 0.74, 0.11, m.slate),
            (5, 0.62, 0.85, 0.108, m.gold),
            (7, 0.24, 0.51, 0.119, m.slate),
        )
        if inlay
        else ()
    )
    rail(
        m,
        [section(x, y, z, w, d, 0.71, turn, sides=1) for x, y, z, w, d, turn in axis],
        (m.titanium, slot, m.steel, slot, m.titanium, slot, m.steel, slot),
        rails=rails,
    )


def lens(m):
    """The western arm carries the tracking loop, leaving the sky visible through it."""
    chalk = m.slots["hull"]
    for side, count in ((-1, 42), (1, 36)):

        def profile(t):
            lean = math.sin(math.pi * t)
            return (
                side * (22.6 + 3.2 * lean + 0.68 * t),
                -side * (3.45 + 3.15 * t),
                29.0 - 8.9 * t,
                24.4 - 8.55 * t,
                4.0,
                -7.0 - 11.0 * t,
            )

        roof = tower(
            m,
            8.13,
            count,
            4.07,
            61 + side,
            profile,
            skin=chalk,
            trim=m.titanium,
            cycle=7,
            reach=0.54,
            glow=0.39,
            ribs=(0, 3, 4, 7),
            breadth=1.06,
        )
        runner(
            m,
            [
                (side * x, -side * y, z, w, d, -15.0)
                for z, x, y, w, d in (
                    (8.12, 35.75, 3.1, 4.0, 8.2),
                    (40.0, 37.42, 4.63, 4.23, 8.6),
                    (86.0, 37.15, 6.81, 3.41, 7.49),
                    (roof - 16.0, 33.7, 8.2, 4.9, 5.85),
                    (roof + 3.8, 32.0, 8.55, 3.9, 5.51),
                )
            ],
            chalk,
        )
    for h in (35.7, 102.8):
        gallery(m, 0.0, 0.0, h - 2.45, 41.0, 9.15, turn=-12.0)
    gallery(m, 0.0, 0.0, 148.0, 50.0, 13.2, turn=-15.0, double=True)
    local = m.moved(0.0, 0.0, 0.0, -17.0)
    # Two working collars hold up the tracking loop. One ring is broken
    # into individual shield sectors, revealing the brass bearing behind.
    axis = 202.6
    arc(local, axis, 30.5, 49.7, 0.0, 360.0, 5.8, 7.7, 0.0, (m.slate, m.titanium, m.slate, m.gold), True)
    for side in (-1.0, 1.0):
        arc(local, axis, 29.1, 48.3, 0.0, 360.0, 0.92, 1.03, side * 4.03, (m.gold,) * 4)
        arc(local, axis, 29.1, 48.3, 16.0, 128.0, 0.44, 0.49, side * 4.59, (m.cyan,) * 4)
        arc(local, axis, 29.1, 48.3, 194.0, 139.0, 0.44, 0.49, side * 4.59, (m.cyan,) * 4)
    for a, b, w in (
        (-36.0, 73.0, 6.4),
        (41.0, 21.0, 4.3),
        (65.0, 10.0, 2.6),
        (83.0, 7.0, 2.5),
        (106.0, 69.0, 5.3),
        (178.0, 26.0, 4.7),
        (249.0, 19.0, 4.1),
        (271.0, 26.0, 4.2),
    ):
        arc(local, axis, 33.0, 52.2, a, b, w, 9.9, 0.0, (chalk, m.pearl, chalk, m.steel), True)
    # Spaced radial shoes, with a channel and an illuminated inner rail
    # between the front and back races of the vertical bearing.
    for side in (-1.0, 1.0):
        for angle, length in ((-28.0, 54.0), (113.0, 50.0)):
            arc(
                local, axis, 32.0, 51.2, angle, length, 2.34, 0.82, side * 5.1, (m.steel, m.titanium, m.steel, m.gold)
            )
            arc(local, axis, 32.0, 51.2, angle + 1.0, length - 2.0, 0.47, 0.44, side * 5.52, (m.window,) * 4)
            for j in range(1, 6):
                a = angle + length * j / 6.0
                arc(local, axis, 32.0, 51.2, a, 1.83, 3.7, 1.5, side * 5.14, (m.gold, m.titanium, chalk, m.gold))
        # Braced corbels under the observation bridge tie it to the main towers.
        local.beam((-17.3, side * 4.81, 136.4), (-2.51, side * 4.81, 149.25), 1.38, chalk, 1.9, True)
        local.beam((17.3, side * 4.81, 136.4), (2.51, side * 4.81, 149.25), 1.38, chalk, 1.9, True)
    # The cantilevered observatory bears on the western junction. The
    # planetarium on the other side of the bay retains its unbroken dome.
    local.box(30.0, 0.0, 166.6, 9.1, 8.8, 23.0, m.slate, True, 1.43)
    tower(
        local,
        176.4,
        3,
        4.34,
        205,
        lambda t: (30.6, 0.94, 18.4 - t, 18.0 - 4.0 * t, 4.85),
        skin=chalk,
        trim=m.gold,
        glow=0.76,
        reach=0.8,
    )
    instrument(local, 31.0, 0.3, 190.0, 10.7)
    local.drum(-30.0, 0.0, 180.0, 7.55, 7.55, 6.0, m.slate, 16, True)
    collar(local, (-30.0, 0.0, 180.8), 1.52, 6.6, 1.88, (m.gold, chalk), 24, solid=True)
    local.drum(1.76, 0.0, 256.17, 0.63, 0.63, 1.06, m.beacon, 10)


def tern(m):
    """A paired house of unequal swept blades and an inset upper concourse."""
    chalk = m.slots["hull"]

    def rise(t):
        return 17.5 + 8.0 * t * t, -1.0 + 6.25 * t, 33.0 - 16.0 * t, 34.0 - 16.0 * t, 4.1, 8.0 * t

    end = tower(
        m,
        8.13,
        43,
        4.02,
        805,
        rise,
        skin=m.steel,
        trim=m.titanium,
        cycle=4,
        reach=0.65,
        glow=0.35,
        ribs=(0, 3, 4, 7),
        breadth=1.57,
        rib_material=chalk,
    )
    runner(
        m,
        [
            (32.9, 0.0, 8.08, 6.3, 13.0, 5.0),
            (34.2, 1.0, 62.0, 5.2, 14.7, 5.0),
            (32.0, 3.0, 150.0, 5.2, 11.9, 7.0),
            (33.0, 6.0, 183.0, 6.3, 12.65, 7.0),
            (29.0, 7.0, 208.0, 4.1, 7.6, 7.0),
            (27.0, 7.0, 212.0, 3.3, 5.0, 7.0),
        ],
        chalk,
    )
    runner(
        m,
        [
            (26.0, 3.0, end - 0.69, 12.0, 15.0, 8.0),
            (27.0, 5.0, end + 7.0, 10.5, 10.0, 8.0),
            (29.0, 7.0, 199.0, 5.4, 8.0, 8.0),
        ],
        m.slate,
    )
    instrument(m, 27.1, 5.8, 197.0, 18.0)
    tower(
        m,
        8.13,
        29,
        4.18,
        932,
        lambda t: (-17.5 - 6.0 * t, -3.0 * t, 31.0 - 10.0 * t, 31.0 - 6.0 * t, 5.0, -8 * t),
        skin=chalk,
        trim=m.pearl,
        glow=0.38,
        cycle=7,
        reach=0.74,
        ribs=(1, 2, 5, 6),
        rib_material=m.steel,
    )
    runner(
        m,
        [
            (-33.0, 0.0, 8.12, 5.0, 8.2, 0.0),
            (-35.0, -3.0, 79.0, 4.63, 8.61, -7.0),
            (-32.0, -5.0, 121.0, 5.2, 9.0, -11.0),
            (-27.0, -5.0, 139.0, 3.8, 6.9, -11.0),
        ],
        m.titanium,
    )
    m.box(-23.0, -3.0, 133.13, 14.0, 15.0, 6.51, m.slate, True, 2.4)
    gallery(m, 0.0, 0.0, 32.4, 38.0, 9.3)
    gallery(m, 0.0, 0.0, 86.0, 42.0, 10.0, turn=7.0)
    gallery(m, -3.0, 0.0, 114.67, 51.0, 12.5, turn=6.0, double=True)
    instrument(m, -20.0, -1.1, 136.33, 8.86)


def wind(m, shape):
    """The airfoil parcels share a tapering gallery. The fins are lot specific."""
    chalk = m.slots["hull"]
    if shape == "leeward":

        def sail(t):
            arc = math.sin(math.pi * t * 0.5)
            return (
                5.3 * arc - 8.0 * t**3,
                0.6 - 4.0 * t + 3.25 * math.sin(math.pi * t),
                67.0 - 20.0 * t - 24.0 * t**2,
                32.0 - 15.0 * t * t,
                6.0 - 2.0 * t,
            )

        h = tower(
            m,
            8.13,
            43,
            4.18,
            559,
            sail,
            skin=chalk,
            trim=m.slate,
            reach=0.73,
            glow=0.45,
            sides=2,
            cycle=5,
            ribs=(2, 3, 8, 9),
            breadth=1.08,
            rib_material=chalk,
        )
        runner(
            m,
            [
                (-32.2, -4.0, 8.12, 5.4, 9.0, -2.0),
                (-27.0, -6.0, 52.0, 6.4, 10.0, 8.0),
                (-22.0, -8.0, 95.0, 6.3, 11.4, 17.0),
                (-18.0, -9.0, 130.0, 5.3, 11.2, 24.0),
                (-15.0, -5.0, 173.0, 7.0, 11.2, 24.0),
                (-10.0, -0.5, 186.0, 6.5, 10.8, 24.0),
                (-4.0, 5.5, 194.0, 5.4, 10.0, 24.0),
                (12.0, 11.0, 207.0, 4.6, 7.5, 24.0),
                (28.0, 13.0, 219.0, 2.8, 4.4, 24.0),
            ],
            chalk,
        )
        for j in range(4):
            runner(
                m,
                [
                    (2.0 - j * 2.7, 10.4 - j, 62.0 + 4.1 * j, 2.4, 4.6, 0.0),
                    (1.0 - j * 2.8, 10.0 - j, 141.0, 2.39, 4.0, 0.0),
                    (3.0 - j * 2.8, 7.4 - j, 188.0, 2.36, 3.9, 0.0),
                    (8.0 - j * 3.0, 10.3 - j * 1.45, 201.0 - 4.0 * j, 1.9, 2.9, 0.0),
                ],
                m.steel if j else m.gold,
                inlay=False,
            )
        tower(
            m,
            h - 0.1,
            2,
            4.1,
            190,
            lambda t: (-1.81, -2.5 + t * 1.75, 18.0 - 3.56 * t, 12.0 - 2.0 * t, 4.0),
            skin=m.gold,
            trim=m.titanium,
            glow=0.74,
        )
        instrument(m, -3.0, -3.0, h + 8.86, 9.1)
    elif shape == "trade":

        def keel(t):
            return 7.63 * math.sin(math.pi * 1.13 * t), 1.25 * t, 65.0 - 23.0 * t, 32.0 - 8.0 * t, 6.0, 3.2 * t

        h = tower(
            m,
            8.13,
            34,
            4.12,
            253,
            keel,
            skin=m.titanium,
            trim=m.steel,
            reach=0.83,
            glow=0.33,
            sides=2,
            ribs=(1, 4, 7, 10),
            breadth=1.15,
            rib_material=chalk,
        )
        u = tower(
            m,
            h - 0.13,
            5,
            4.0,
            908,
            lambda t: (-8.0 - 4.0 * t, 0.0, 29.0 - 9.0 * t, 22.0 - 7.0 * t, 4.0, 4.0 * t),
            skin=chalk,
            trim=m.titanium,
            reach=0.84,
            glow=0.52,
        )
        runner(
            m,
            [
                (-32.0, -5.0, 8.11, 5.1, 9.0, 0.0),
                (-18.14, -6.0, 75.0, 3.7, 9.0, 0.0),
                (-23.0, -3.0, 132.0, 5.6, 6.6, 4.0),
                (-23.0, -2.0, u - 7.0, 4.0, 6.3, 4.0),
                (-18.0, -0.8, u + 7.0, 3.6, 5.6, 4.0),
            ],
            m.gold,
        )
        for j in range(2):
            x = 1.0 - j * 7.0
            runner(
                m,
                [
                    (x, 4.0, h - 0.75, 7.0, 10.25, 0.0),
                    (x - 4.0, 4.0, 178.0 - 4.0 * j, 5.0, 8.4, 0.0),
                    (x - 14.0, 3.0, 191.0 - 8.0 * j, 3.45, 6.0, 0.0),
                ],
                chalk,
            )
        instrument(m, -15.0, 4.0, 189.0, 6.2)
    elif shape == "shoal":

        def flank(t):
            return 8.0 * t, 2.3 * t, 61.0 - 32.0 * t, 31.0 - 12.0 * t, 5.2, 5.0 * t

        h = tower(
            m,
            8.13,
            46,
            4.15,
            753,
            flank,
            skin=chalk,
            trim=m.titanium,
            cycle=6,
            glow=0.37,
            reach=0.76,
            sides=2,
            ribs=(2, 3, 8, 9),
            breadth=1.25,
            rib_material=m.steel,
        )
        runner(
            m,
            [
                (-31.0, 9.65, 8.1, 6.1, 11.8, 0.0),
                (-30.0, 13.0, 81.0, 5.82, 9.41, 0.0),
                (-26.0, 14.25, 145.0, 7.2, 9.2, 6.0),
                (-23.0, 13.32, 181.0, 5.1, 7.1, 9.0),
                (-17.0, 12.25, 192.0, 3.7, 5.0, 9.0),
            ],
            chalk,
        )
        for i in range(3):
            z = 46.72 + 58.1 * i
            gallery(m, -15.6, 9.36, z, 35.0, 7.6, turn=-13.0, double=i == 2)
        tower(
            m,
            160.0,
            4,
            4.33,
            774,
            lambda t: (-26.0 + t, 13.0, 12.0 - 2.0 * t, 11.0 - 1.5 * t, 3.0),
            skin=m.titanium,
            trim=m.gold,
            glow=0.63,
            reach=0.62,
        )
        tower(
            m,
            h - 0.2,
            2,
            4.26,
            145,
            lambda t: (7.1, 2.0, 23.0 - 6.0 * t, 14.0 - 3.0 * t, 5.0),
            skin=m.steel,
            trim=m.gold,
            reach=0.84,
            glow=0.81,
        )
        instrument(m, 7.0, 3.2, h + 9.0, 12.0)
    else:
        raise ValueError(shape)


def exchange(m):
    """Trading floors north of the library. Long inhabited terraces frame the viaduct."""
    chalk = m.slots["hull"]
    # The continuous sunbreak kinks at the principal exchanges between
    # 10-storey leases. Both edges are set into the structural belt course.
    z = 8.13
    for i, (x, y, w, d, count) in enumerate(
        ((0.0, 0.0, 68.0, 30.0, 10), (-2.0, 0.35, 58.0, 29.0, 10), (-6.0, 1.0, 49.0, 26.0, 11))
    ):
        roof = tower(
            m,
            z,
            count,
            4.12,
            635 + 61 * i,
            lambda t: (x - 0.86 * t, y, w - 2.0 * t, d - t, 5.76),
            skin=chalk,
            trim=m.titanium,
            glow=0.39,
            reach=0.72,
            sides=2,
            cycle=5,
            ribs=(0, 5, 6, 11),
        )
        for sign in (-1.0, 1.0):
            f = m.moved(x, y, z, 0.0 if sign > 0 else 180.0)
            step = (w - 14.0) * 0.25
            for j in range(4):
                s = 1.0 if j % 2 == 0 else -1.0
                a = (j - 1.5) * step
                h = roof - z
                # A fluted tie spans the double-height truss. The deep
                # reveal is a continuous part of the pressure facade.
                rail(
                    f,
                    [
                        rect(a + s * delta, t, h0, b, 1.62, 0.26)
                        for h0, delta, t, b in (
                            (0.073, -step * 0.34, d * 0.5 + 0.43, 1.29),
                            (h * 0.23, step * 0.19, d * 0.5 + 0.89, 1.1),
                            (h * 0.47, step * 0.41, d * 0.5 + 0.45, 0.91),
                            (h * 0.73, step * 0.19, d * 0.5 + 0.75, 1.04),
                            (h - 0.27, -step * 0.31, d * 0.5 + 0.42, 1.22),
                        )
                    ],
                    (m.titanium, chalk) * 4,
                    rails=((5, 0.25, 0.75, 0.086, m.gold),),
                )
            for t in (0.104, h - 1.29):
                f.box(0.0, d * 0.5 + 0.74, t + 0.5, w - 9.4, 2.89, 1.0, m.steel, True, 0.62, 2)
                f.box(0.0, d * 0.5 + 2.01, t + 0.72, w - 10.48, 0.71, 0.3, m.gold, False, 0.21)
                for j in range(6):
                    f.box(
                        (j - 2.5) * (w - 11.42) / 6.0,
                        d * 0.5 + 2.217,
                        t + 0.37,
                        (w - 13.2) / 6.0,
                        0.19,
                        0.2,
                        m.window,
                    )
        z = roof - 0.04
    h = tower(
        m,
        z,
        3,
        4.16,
        422,
        lambda t: (-9.8, 1.0, 29.0 - 6.0 * t, 20.0 - 3.0 * t, 5.0),
        skin=m.titanium,
        trim=m.slate,
        glow=0.51,
        reach=0.89,
        sides=2,
        cycle=4,
    )
    runner(
        m,
        [
            (16.0, 2.0, z - 2.0, 5.74, 12.0, 0.0),
            (15.0, 4.0, h + 1.0, 5.0, 9.5, 0.0),
            (4.0, 3.0, h + 9.0, 3.7, 6.13, 0.0),
        ],
        chalk,
    )
    instrument(m, -11.0, -1.0, h - 0.08, 11.73)


def gnomon(m):
    """Western station block. A splayed lightwell runs up the stepped western face."""
    chalk = m.slots["hull"]
    for s in (-1.0, 1.0):
        h = 8.13
        for k, (floors, span, depth) in enumerate(((15, 30.61, 32.0), (13, 28.0, 27.0), (10, 24.0, 24.0))):
            if k == 2 and s > 0.0:
                break
            x = s * (21.8 + k * 0.32)
            h = tower(
                m,
                h,
                floors,
                4.25,
                190 + 47 * k + int(s),
                lambda t: (x, -1.14 * s * k, span - 1.5 * t, depth - 0.8 * t, 4.1),
                skin=m.titanium if k == 0 else chalk,
                trim=m.gold if k == 1 else m.steel,
                glow=0.325,
                cycle=6,
                reach=0.81,
                ribs=(1, 2, 5, 6),
                breadth=0.94,
                rib_material=m.pearl,
            )
            h -= 0.055
        runner(
            m,
            [
                (s * 35.76, -0.1, 8.06, 5.91, 13.0, 0.0),
                (s * 36.35, -3.0, 68.0, 5.41, 11.0, 0.0),
                (s * 35.5, -2.0, 109.0, 3.4, 8.0, 0.0),
                (s * 32.0, 0.0, h + 4.0, 5.1, 7.0, 0.0),
                (s * 27.0, 1.0, h + 15.0, 2.88, 5.0, 0.0),
            ],
            chalk,
        )
        end = tower(
            m,
            h,
            2 if s > 0.0 else 5,
            4.11,
            771,
            lambda t: (x, 1.0, 21.0 - 3.0 * t, 19.0 - 2.0 * t, 4.1),
            skin=chalk,
            trim=m.slate,
            glow=0.52,
            reach=0.69,
            cycle=3,
        )
        if s < 0.0:
            for side in (-1.0, 1.0):
                runner(
                    m,
                    [
                        (-24.0, side * 6.0, end - 0.77, 6.3, 6.24, -11.0),
                        (-17.0, side * 5.5, end + 14.0, 5.67, 5.6, -7.0),
                        (-14.0, side * 4.0, end + 25.0, 3.1, 4.22, -5.0),
                    ],
                    m.titanium,
                )
            instrument(m, -19.0, 0.0, end - 0.13, 29.8)
        else:
            instrument(m, x, -1.0, end - 0.16, 10.7)
    for z in (27.0, 67.0, 112.1):
        gallery(m, 0.0, 0.0, z, 38.0, 10.6, double=z > 100.0)
