"""Folding bronze eaves, deep fluted columns and the open senate portal."""

from math import sin
from .carving import NIGHT, STONE, VEIN, SOLAR, TILE, bind, cap, plate


def crest(m):
    q = m.elevation(0.0, -17.24, 25.54)
    # A slow-setting sun between two outspread wave crests. Keep the
    # sculpted pinions open where they pass the edge of the pediment.
    cap(q, 0.0, 0.0, -0.565, 3.124, 1.102, NIGHT, 48, 0.0, 0.167)
    for r, w, h, depth, slot in (
        (3.101, 0.197, 0.382, 0.56, m.brass),
        (2.884, 0.113, 0.417, 0.36, m.hull),
        (2.427, 0.046, 0.52, 0.198, m.lit),
        (1.228, 0.187, 0.525, 0.451, m.bronze),
    ):
        q.ring(0.0, 0.0, h, r, r, w, depth, slot, 56)
    for j in range(36):
        s = q.moved(yaw=j * 10.0)
        b = 2.786 if j % 3 == 0 else 2.261
        s.loft(
            [
                [(a, -d, 0.431), (a, d, 0.431), (a, 0.37 * d, 0.683), (a, -0.41 * d, 0.769)]
                for a, d in ((1.304, 0.092), (b, 0.043))
            ],
            m.brass,
        )
    cap(q, 0.0, 0.0, 0.481, 0.943, 0.367, m.brass, 30, 0.0, 0.12)
    cap(q, 0.0, 0.0, 0.806, 0.774, 0.205, m.cobalt, 32)
    cap(q, 0.0, 0.0, 0.997, 0.449, 0.078, m.cyan, 20)
    for sign in (-1.0, 1.0):
        t = q.moved(side=sign)
        for i in range(3):
            y = 0.968 - i * 0.916
            wing = []
            for x, dy, d, h in (
                (2.30 + i * 0.037, 0.0, 0.451, 0.79),
                (4.8, 0.183, 0.413, 0.675),
                (8.91, 0.61, 0.207, 0.537),
                (12.8 - 1.42 * i, 0.819, 0.118, 0.417),
            ):
                wing.append(
                    [
                        (x, y + dy - d, -1.41 - i * 0.047),
                        (x, y + dy + d, -1.41 - i * 0.047),
                        (x, y + dy + d, h - 0.11),
                        (x, y + dy + d * 0.6, h),
                        (x, y + dy - d * 0.6, h),
                        (x, y + dy - d, h - 0.11),
                    ]
                )
            bind(t, wing, (m.bronze, m.steel, m.brass, m.hull if i == 1 else m.brass, m.brass, NIGHT))


def wing(m):
    # The cross-section is deep over the portico and becomes a thin
    # sloping blade projecting from each gallery. Glass stays uncovered.
    def coords(x, t, r):
        u = abs(x) / 31.0
        y = (1.0 - t) * (-16.82 + 1.91 * sin(3.14159 * u) - 1.92 * u**3) + t * (-6.49 + 1.871 * u)
        z = 23.56 + 7.785 * u**3.3 + 1.57 * t + 0.349 * sin(3.14159 * t)
        return x, y, z + r * (1.0 - 0.612 * u**2.64)

    def p(u, t, r):
        return coords(u * 31.0, t, r)

    def section(u):
        return [
            p(u, t, h)
            for t, h in (
                (-0.052, 0.507),
                (-0.021, 0.094),
                (0.118, 0.0),
                (0.98, 0.35),
                (1.032, 1.878),
                (0.906, 2.59),
                (0.179, 2.434),
                (-0.029, 1.76),
            )
        ]

    # The solid is a continuous folded box, closed through the root.
    bind(
        m,
        [section(i / 36.0) for i in range(-36, 37)],
        (m.steel, m.brass, NIGHT, STONE, STONE, SOLAR, m.hull, VEIN),
        True,
    )
    for j, (t0, t1, r0, r1, slot) in enumerate(
        (
            (-0.071, -0.029, 0.534, 0.713, m.brass),
            (-0.064, -0.042, 0.715, 0.984, m.lit),
            (-0.067, -0.026, 1.335, 1.504, m.steel),
            (0.137, 0.178, 2.294, 2.578, m.brass),
            (0.741, 0.84, 2.50, 2.688, TILE),
        )
    ):
        bind(
            m,
            [
                [p(i / 36.0 * (0.997 - j * 0.001), t, z) for t, z in ((t0, r0), (t1, r0), (t1, r1), (t0, r1))]
                for i in range(-36, 37)
            ],
            (slot,),
        )
    for i in range(-24, 25):
        # The geometry returns into the folded underside and becomes a
        # series of ribs that can be read from the ceremonial staircase.
        u = i / 24.0 * 0.991
        d = 0.007 if i % 4 == 0 else 0.0037
        bind(
            m,
            [
                [
                    p(x, tv, h + 0.41 * tv)
                    for x, h in ((u - d, 0.11), (u + d, 0.11), (u + d, -0.217), (u, -0.342), (u - d, -0.217))
                ]
                for tv in (0.014, 0.117, 0.317, 0.55, 0.836, 1.0)
            ],
            (m.steel, m.brass, m.timber if i % 4 else m.lit, m.timber, m.bronze),
        )
        if i < 24 and i % 4:
            x0, x1 = u + 0.007, u + 0.0326
            # Bronze mullions bridge the solar cells. Keep the leading
            # fairing free for the bearing's continuous illuminated track.
            shoulders = []
            for t, r in ((0.232, 2.503), (0.702, 2.615)):
                shoulders.append([p(x0, t, 2.186), p(x0, t, r), p(x1, t, r), p(x1, t, 2.186)])
            bind(m, shoulders, (m.steel, TILE, m.steel, TILE))
    for side in (-1.0, 1.0):
        q = m.moved(side=side)
        for x in (4.2, 9.0, 15.0, 21.0):
            s = q.moved(x, -5.5, 0.0)
            bracket = []
            rise = max(0.0, x / 21.0 - 0.39) * 3.87
            for y, z, w, d in (
                (-9.483, 24.04 + rise, 0.307, 0.391),
                (-7.51, 23.557 + rise, 0.551, 0.687),
                (-5.4, 22.758 + rise, 0.817, 0.908),
                (-3.914, 21.898 + rise * 0.8, 1.107, 1.425),
                (-2.31, 20.468 + rise * 0.49, 1.363, 1.537),
                (-0.72, 18.843, 1.449, 2.275),
            ):
                bracket.append(
                    [
                        (-w * 0.5, y, z - d * 0.5),
                        (-w * 0.5, y, z + 0.5 * d),
                        (w * 0.5, y, z + 0.5 * d),
                        (w * 0.5, y, z - 0.24 * d),
                        (0.295 * w, y, z - 0.5 * d),
                    ]
                )
            bind(s, bracket, (m.hull, m.bronze, m.hull, m.brass, TILE), True)
    crest(m)


def reeds(m):
    # The existing stone is a twelve-sided taper with axial and corner
    # faces. The narrow gold ribs settle inside the original vertical seams.
    for x in (-21.0, -15.0, -9.0, -4.2, 4.2, 9.0, 15.0, 21.0):
        q = m.moved(x, -5.5)
        for j in range(12):
            v = q.moved(yaw=j * 30.0)
            profile = []
            for z, r, w, h in (
                (6.74, 1.244, 0.236, 0.211),
                (7.68, 1.255, 0.169, 0.171),
                (8.412, 1.191, 0.118, 0.127),
                (18.21, 1.006, 0.131, 0.142),
                (20.143, 0.946, 0.209, 0.208),
                (21.912, 0.93, 0.261, 0.311),
                (22.47, 0.942, 0.245, 0.416),
            ):
                profile.append([(r, -w, z), (r + h, -0.519 * w, z), (r + h, 0.49 * w, z), (r, w, z)])
            bind(v, profile, (m.bronze, m.brass if j % 3 == 0 else VEIN, m.steel, NIGHT))
        for z, r, h, t, slot in (
            (6.29, 1.661, 0.104, 0.319, NIGHT),
            (6.73, 1.562, 0.082, 0.197, m.lit),
            (6.961, 1.515, 0.212, 0.366, m.bronze),
            (7.32, 1.448, 0.091, 0.218, m.brass),
            (7.471, 1.467, 0.136, 0.26, NIGHT),
            (19.341, 1.233, 0.122, 0.26, m.brass),
            (19.514, 1.231, 0.096, 0.224, m.lit),
            (21.328, 1.311, 0.204, 0.31, NIGHT),
            (21.571, 1.426, 0.131, 0.589, m.brass),
            (21.926, 1.537, 0.282, 0.528, m.hull),
        ):
            q.ring(0.0, 0.0, z, r, r, t, h, slot, 24)
        # A pair of south-facing column sconces sets a human scale.
        if abs(x) in (4.2, 15.0):
            q.box(0.0, -1.338, 9.79, 0.684, 0.354, 3.063, NIGHT, False, 0.132, 2)
            q.box(0.0, -1.521, 9.91, 0.382, 0.258, 2.123, m.lit, False, 0.096, 2)
            for h in (8.647, 11.172):
                plate(q, 0.0, -1.475, h - 0.109, 0.697, 0.634, 0.218, m.brass, False, 0.043, 0.119, 2)
            for t in (-1.0, 1.0):
                q.box(t * 0.277, -1.613, 9.938, 0.061, 0.121, 2.693, m.steel)


def columns(m):
    reeds(m)
    # A monumental opening with an actual 12 m clear central channel
    # between a series of recessed, polished bronze fold lines.
    for s in (-1.0, 1.0):
        q = m.moved(side=s)
        for x, y, z, h, d, slot in (
            (7.34, 0.42, 6.073, 9.582, 0.708, NIGHT),
            (6.945, 0.19, 6.106, 9.734, 0.594, m.brass),
            (6.673, 0.06, 6.11, 9.207, 0.37, m.steel),
            (6.583, 0.148, 6.14, 9.072, 0.163, m.lit),
        ):
            plate(q, x, y, z, d, 3.001, h, slot, d > 0.5, 0.083, 0.117)
        for z in (6.906, 14.69):
            q.box(6.911, -0.793, z, 1.066, 1.615, 0.199, m.brass, False, 0.063)
        for k in range(6):
            p = q.moved(9.31 + k * 1.683)
            p.box(0.0, 0.31, 13.193, 0.25, 0.724, 11.997, m.steel, False, 0.076)
            p.box(0.0, -0.019, 13.247, 0.098, 0.211, 10.498, m.brass)
        for z in (7.99, 14.31, 18.931):
            q.box(13.542, 0.131, z, 9.964, 0.773, 0.271, VEIN, False, 0.07)
            q.box(13.655, -0.236, z - 0.102, 9.78, 0.242, 0.081, m.lit)
    for j, (z, w, d, h, slot) in enumerate(
        (
            (15.531, 14.041, 2.683, 0.24, m.brass),
            (15.192, 13.585, 2.692, 0.171, NIGHT),
            (14.924, 13.397, 2.337, 0.376, m.steel),
            (14.726, 13.292, 2.158, 0.123, m.lit),
        )
    ):
        m.box(0.0, 0.51 - j * 0.007, z, w, d, h, slot, False, 0.164)
    for i in range(-13, 14):
        x = i * 0.524
        h = (1.0 - (i / 13.0) ** 2) * 3.66 + 1.151
        n = m.moved(x, 0.09, 16.196)
        n.box(0.0, -0.148, h * 0.5, 0.375, 0.684, h, VEIN, False, 0.087)
        n.box(0.0, -0.489, h * 0.473, 0.137, 0.211, 0.632 * h, m.brass if i % 3 else m.lit)
    m.box(0.0, -0.12, 16.293, 15.771, 0.931, 0.403, NIGHT, False, 0.083)
    m.box(0.0, -0.45, 16.013, 15.996, 0.426, 0.144, m.lit)
    # Recessed light strips in the existing cedar soffit.
    for j in range(-6, 7):
        q = m.moved(3.411 * j)
        q.box(0.0, -2.49, 22.423, 0.343, 10.869, 0.326, m.timber)
        q.box(0.0, -2.49, 22.21, 0.137, 10.332, 0.128, m.lit)
    for j in range(5):
        m.box(0.0, -7.563 + j * 2.413, 22.317, 45.63, 0.227, 0.314, m.bronze)
