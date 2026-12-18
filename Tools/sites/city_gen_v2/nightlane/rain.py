"""Folding shades. The cloth follows the fall to the drip rod, then
returns under the outside edge. The pivots are those of the host gibs.
"""

from __future__ import annotations

from math import sin, pi

from .metal import AMBER, BULB, COOL, DAY, MINT, PETAL, cubic, lerp


def _rib(m, x, hue):
    # Day-to-day load goes into the pair of bronze shoes on each of
    # the end posts. Upper and lower rails straddle the folded elbow.
    q = m.moved(x)
    for z in (3.392, 3.756):
        q.box(0.0, -0.149, z, 0.161, 0.151, 0.109, q.bronze, cut=0.031)
        q.section(0.0, -0.209, z).drum(0.0, 0.0, 0.0, 0.051, 0.051, 0.203, q.steel, 10)
    a = (0.0, -0.209, 3.756)
    b = (0.0, -1.327, 3.423)
    c = (0.0, -0.713, 3.318)
    q.beam(a, b, 0.063, m.graphite, 0.091)
    q.beam((0.0, -0.209, 3.392), c, 0.067, m.steel)
    q.beam(c, b, 0.053, m.steel)
    q.section(*c).drum(0.0, 0.0, 0.0, 0.066, 0.066, 0.119, m.bronze, 10)
    q.section(*b).drum(0.0, 0.0, 0.0, 0.053, 0.053, 0.144, hue, 10)
    q.beam((0.0, -0.386, 3.687), (0.0, -0.702, 3.307), 0.031, m.graphite, n=7)


def _drape(m, grid, paint, normal):
    """Parallel cloth plies and turned hems. One grid per sail."""
    rows, cols = len(grid), len(grid[0])

    def under(p):
        return p[0] + normal[0], p[1] + normal[1], p[2] + normal[2]

    for i in range(rows - 1):
        for j in range(cols - 1):
            a = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
            mat = paint(i, j)
            m.face(a, mat)
            m.face(tuple(under(p) for p in a[::-1]), mat)
            for edge, close in enumerate((j == 0, i + 2 == rows, j + 2 == cols, i == 0)):
                if close:
                    b, c = a[edge], a[(edge + 1) % 4]
                    m.face([c, b, under(b), under(c)], mat)


def _cloth(q, span, count, base, under, facing):
    step = span / count
    for j in range(count):
        # A sewn pitch has a rolled leading hem and a relieved cut at
        # each side. Width and warp alternate to catch different light.
        left = -0.5 * span + j * step
        cloth = base if j % 4 in (0, 1, 3) else under

        def at(u, t):
            wave = sin(pi * u)
            y = -0.145 - 1.242 * t + 0.017 * wave * t + 0.008 * sin(t * 8.1 + u * 4.0)
            sag = (0.073 + 0.016 * ((j + 2) % 3)) * wave
            z = 3.803 - 0.347 * t - 0.078 * sin(pi * t) - sag * (0.419 + 0.583 * sin(pi * t))
            return left + u * step, y, z

        grid = [[at(i / 6.0, k / 8.0) for k in range(9)] for i in range(7)]
        # q faces the lane, so the transverse-first grid faces down.
        _drape(q, grid, lambda i, k: q.linen if i == 0 and j % 3 == 0 else cloth, (0.0, 0.0, 0.011))
        # A folded pendant follows the scalloped edge and has a separate
        # hem. Keep the centre high for the shop legends at standing eye.
        drop = 0.224 if j in (0, count - 1) else 0.083
        rows = []
        for u in range(7):
            x, y, z = at(u / 6.0, 1.0)
            trail = drop * (0.8 + 0.359 * sin(u * pi / 6.0))
            row = []
            for t in (0.0, 0.22, 0.71, 0.813, 1.0):
                row.append((x, y - 0.022 * sin(t * pi) + 0.013 * sin(u * pi / 3.0) * t, z - trail * t))
            rows.append(row)
        _drape(q, rows, lambda i, k: q.linen if k == 2 else cloth, (0.0, -0.008, 0.0))
        if j in (0, count - 1):
            for k in (1, 3, 5):
                x, y, z = rows[k][-1]
                q.beam((x, y - 0.004, z + 0.013), (x + 0.013, y - 0.011, z - 0.132), 0.012, facing, n=5)
                q.drum(x + 0.013, y - 0.011, z - 0.127, 0.023, 0.023, 0.049, q.bronze, 8)
    for j in range(count + 1):
        x = -0.5 * span + j * step
        q.beam((x, -0.17, 3.788), (x, -1.361, 3.418), 0.029, q.graphite, n=6)
        if j % 3 == 0:
            q.cable(
                cubic((x, -0.218, 3.746), (x, -0.539, 3.472), (x, -1.115, 3.614), (x, -1.32, 3.397), 7),
                0.019,
                q.bronze,
                6,
            )


def _butterfly(m, w):
    """Split inverted pleats over the heavy workshop fronts."""
    for s in (-1.0, 1.0):
        q = m.moved(side=s)
        skin = q.cobalt if s < 0 else q.sage
        count = 7
        for i in range(count):
            start = (w * 0.5 - 0.184) / count * i
            stop = (w * 0.5 - 0.184) / count * (i + 1)
            rows = []
            for j in range(5):
                f = j * 0.25
                x = lerp((start,), (stop,), f)[0]
                amt = max(0.32, 1.0 - 0.694 * max(0.0, 1.0 - x * 0.966))
                z2 = 3.419 - 0.048 * sin(pi * f) + 0.21 * (1.0 - amt)
                rows.append(
                    [
                        (x, -0.208, 3.781),
                        (x, -0.208 - 0.397 * amt, 3.641 - 0.061 * sin(pi * f)),
                        (x, -0.259 - 0.79 * amt, z2 + 0.047),
                        (x, -0.301 - 1.05 * amt, z2),
                    ]
                )
            _drape(q, rows, lambda j, k: q.linen if i in (1, 4) and k == 1 else skin, (0.0, 0.0, 0.012))
            for j in (0, 4):
                if j == 0 and (i or s < 0.0):
                    continue
                p = rows[j][-1]
                q.beam(rows[j][0], p, 0.048, q.bronze)
                q.beam(p, (p[0], -1.316, 3.382), 0.042, q.graphite)
            a = rows[0][-1]
            b = rows[-1][-1]
            q.beam(a, b, 0.049, q.steel, n=6)
            if i % 3 == 1:
                q.beam(a, (b[0], b[1], b[2] - 0.19), 0.039, q.graphite)
                q.beam(b, (b[0], b[1], b[2] - 0.19), 0.026, q.honey)


def caged(q, lens, kind):
    """An offset marker light hanging underneath one rail end."""
    if kind == 0:
        q.lathe(((-0.211, 0.052), (-0.14, 0.116), (0.133, 0.116), (0.214, 0.051)), lens, 14)
        for h in (-0.176, 0.0, 0.176):
            q.ring(0.0, 0.0, h, 0.131, 0.131, 0.044, 0.024, q.graphite, 16)
        for j in range(6):
            g = q.moved(yaw=j * 60.0)
            g.beam((0.113, 0.0, -0.152), (0.113, 0.0, 0.158), 0.011, q.bronze)
    elif kind == 1:
        q.drum(0.0, 0.0, 0.0, 0.081, 0.081, 0.466, lens, 10)
        for i in range(5):
            q.ring(0.0, 0.0, (i - 2.0) * 0.096, 0.127, 0.127, 0.058, 0.023, q.bronze, 12)
        q.drum(0.0, 0.0, -0.221, 0.124, 0.124, 0.061, q.graphite, 12)
    else:
        q.box(0.0, 0.0, 0.0, 0.141, 0.131, 0.492, q.steel, cut=0.044)
        for s in (-1.0, 1.0):
            q.box(0.062 * s, 0.0, 0.0, 0.042, 0.101, 0.384, lens, cut=0.016)
        q.box(0.0, -0.057, 0.0, 0.068, 0.044, 0.396, lens, cut=0.011)
    q.drum(0.0, 0.0, 0.221, 0.089, 0.089, 0.076, q.graphite, 12)
    q.drum(0.0, 0.0, 0.304, 0.038, 0.038, 0.192, q.bronze, 8)


def _visor(q, span, skin, lines):
    """Interlocking shallow trays discharge over an external gutter."""
    count = round(span / 0.512)
    pitch = span / count
    slope = q.moved(y=-0.772, z=3.606).pitched(15.0)
    for i in range(count):
        x = (i + 0.5 - count * 0.5) * pitch
        f = slope.moved(x)
        f.box(0.0, 0.0, 0.0, pitch - 0.014, 1.212, 0.034, skin, cut=0.037)
        for sign in (-1.0, 1.0):
            pos = (pitch * 0.5 - 0.067) * sign
            f.box(pos, 0.0, 0.012, 0.053, 1.123, 0.042, q.graphite, cut=0.021)
        for j in range(4):
            f.box(0.0, -0.363 + 0.236 * j, -0.023, pitch - 0.221, 0.047, 0.033, lines)
    for i in range(count + 1):
        x = (i - count * 0.5) * pitch
        slope.box(x, 0.0, -0.009, 0.041, 1.246, 0.068, q.steel)
    for j in (-1.0, 1.0):
        q.box(j * span * 0.5, -1.339, 3.392, 0.094, 0.196, 0.098, q.graphite, cut=0.029)
    q.box(0.0, -1.394, 3.393, span, 0.051, 0.096, skin, cut=0.019)


def _mantle(g, hue, shade):
    """Spun reflector, hanging loop and lamp with a porcelain neck."""
    g.drum(0.0, 0.0, -0.131, 0.019, 0.019, 0.316, g.graphite, 8)
    g.lathe(
        ((-0.468, 0.031), (-0.449, 0.061), (-0.39, 0.077), (-0.356, 0.049), (-0.328, 0.037), (-0.301, 0.039)),
        hue,
        14,
    )
    g.lathe(((-0.379, 0.163), (-0.363, 0.145), (-0.298, 0.063), (-0.251, 0.045)), shade, 16)
    g.ring(0.0, 0.0, -0.38, 0.171, 0.171, 0.042, 0.021, g.bronze, 16)
    g.drum(0.0, 0.0, -0.288, 0.057, 0.057, 0.034, g.graphite, 12)


def _gas(g, hue):
    """Amber bell lantern with a perforated hood and clay-weighted tassel."""
    g.beam((0.0, 0.0, 0.027), (0.0, 0.0, -0.152), 0.027, g.bronze, n=7)
    g.lathe(((-0.237, 0.124), (-0.223, 0.131), (-0.141, 0.051), (-0.109, 0.032)), g.graphite, 12)
    g.lathe(
        (
            (-0.604, 0.046),
            (-0.557, 0.087),
            (-0.481, 0.126),
            (-0.331, 0.126),
            (-0.254, 0.088),
            (-0.211, 0.047),
        ),
        hue,
        16,
    )
    for z, r in ((-0.589, 0.069), (-0.493, 0.131), (-0.324, 0.133), (-0.249, 0.101)):
        g.ring(0.0, 0.0, z, r, r, 0.023, 0.024, g.bronze, 16)
    for j in range(6):
        g.moved(yaw=60.0 * j).cable(
            [(0.064, 0.0, -0.582), (0.123, 0.0, -0.483), (0.123, 0.0, -0.331), (0.075, 0.0, -0.216)],
            0.015,
            g.graphite,
            5,
        )
    g.drum(0.0, 0.0, -0.591, 0.065, 0.065, 0.049, g.graphite, 10)
    g.beam((0.0, 0.0, -0.601), (0.0, 0.0, -0.723), 0.019, g.bronze, n=6)
    g.lathe(((-0.791, 0.026), (-0.739, 0.021), (-0.706, 0.036)), g.wine, 10)


def _batten(q, length, hue, cage=True):
    """Straight tube in a folded reflector on two short pendant stays."""
    for sign in (-1.0, 1.0):
        q.beam(
            (sign * 0.405 * length, 0.0, 0.017), (sign * 0.385 * length, 0.0, -0.194), 0.025, q.bronze, n=6
        )
        q.box(sign * 0.5 * length, 0.0, -0.213, 0.042, 0.14, 0.168, q.graphite, cut=0.017)
    q.box(0.0, 0.0, -0.178, length, 0.104, 0.061, q.steel)
    q.section(0.0, 0.0, -0.242).drum(0.0, 0.0, 0.0, 0.044, 0.044, length, hue, 10)
    if cage:
        count = max(4, round(length / 0.171))
        for j in range(count):
            x = (j + 0.5 - 0.5 * count) * length / count
            q.section(x, 0.0, -0.234).ring(0.0, 0.0, 0.0, 0.074, 0.074, 0.016, 0.024, q.graphite, 9)
        for sign in (-1.0, 1.0):
            q.box(0.0, sign * 0.059, -0.252, length, 0.023, 0.018, q.graphite)


def _line(q, span):
    """Festoon cable in a shallow catenary. Lamp holders follow the cable."""

    def at(t):
        return (t * span * 0.46, -1.281 - 0.022 * t, 3.14 + 0.303 * t * t)

    q.cable([at(i * 0.125) for i in range(-8, 9)], 0.027, q.graphite, 8)
    for j in (-8, 8):
        x, y, z = at(j * 0.125)
        q.box(x, y, z, 0.117, 0.177, 0.073, q.bronze, cut=0.026)
    for j in range(-3, 4):
        m = q.moved(*at(j * 0.25))
        m.lathe(((-0.093, 0.039), (-0.035, 0.037), (-0.016, 0.029), (0.014, 0.019)), q.bronze, 8)
        m.lathe(
            ((-0.201, 0.024), (-0.174, 0.053), (-0.137, 0.058), (-0.094, 0.032), (-0.078, 0.024)),
            q.honey if j % 3 else q.warm,
            10,
        )


def _point(m, x, y, z, colour, size, power):
    m.fixture("shade", (x, y, z), (0.0, 0.0, -1.0), (size, 0.108), power, 3.61, colour)


def build(m, w, host):
    span = w - 0.368
    tone = {
        "dye": m.rose,
        "broth": m.honey,
        "splice": m.arc,
        "tap": m.honey,
        "optic": m.white,
        "garden": m.jade,
        "overhaul": m.arc,
        "ice": m.arc,
        "dispatch": m.bronze,
        "lung": m.steel,
    }[host]
    for side in (-1.0, 1.0):
        _rib(m, 0.5 * span * side, tone)
    m.beam((-span * 0.5, -0.187, 3.753), (span * 0.5, -0.187, 3.753), 0.114, m.graphite, n=10)
    m.beam((-span * 0.5, -1.341, 3.414), (span * 0.5, -1.341, 3.414), 0.086, m.steel, n=10)
    if host == "overhaul":
        _butterfly(m, w)
    elif host in ("lung", "dispatch"):
        _visor(m, span, m.cobalt if host == "dispatch" else m.graphite, m.steel)
    else:
        n, fabric, accent = {
            "dye": (7, m.indigo, m.fabric),
            "tap": (5, m.wine, m.linen),
            "splice": (9, m.indigo, m.indigo),
            "broth": (11, m.wine, m.indigo),
            "optic": (8, m.linen, m.indigo),
            "garden": (9, m.fabric, m.linen),
            "ice": (13, m.indigo, m.fabric),
        }[host]
        _cloth(m, span, n, fabric, accent, tone)
    edge = 0.5 * span - 0.26

    def rail(x):
        return m.moved(x, -1.321, 3.423)

    if host == "dye":
        caged(m.moved(edge, -1.317, 3.049), tone, 0)
        _point(m, edge, -1.32, 2.799, PETAL, 0.17, 482)
    elif host == "splice":
        _batten(rail(-0.718), 1.274, m.arc)
        _point(m, -0.718, -1.32, 3.082, COOL, 1.274, 760)
    elif host == "tap":
        _line(m, span)
        _point(m, 0.0, -1.26, 2.897, BULB, 2.563, 634)
    elif host == "broth":
        _gas(rail(-edge), tone)
        _mantle(rail(-edge + 0.412), m.warm, m.bronze)
        m.fixture("shade", (-edge, -1.478, 3.014), (0.0, -0.469, -0.883), (0.217, 0.124), 812, 3.61, AMBER)
    elif host == "garden":
        for x in (-edge, edge - 0.132):
            _mantle(rail(x), tone, m.blue)
        _point(m, edge - 0.132, -1.321, 2.917, MINT, 0.185, 654)
    elif host == "optic":
        _batten(rail(0.0), 3.101, tone, False)
        _point(m, 0.0, -1.32, 3.097, DAY, 3.101, 1236)
    elif host == "ice":
        for x in (-edge, edge):
            caged(m.moved(x, -1.317, 3.049), tone, 1)
        _point(m, -edge, -1.322, 2.773, COOL, 0.175, 795)
    elif host == "overhaul":
        for x in (-edge, edge):
            caged(m.moved(x, -1.317, 3.049), tone, 2)
        _batten(rail(0.0), 1.183, m.white)
        _point(m, 0.0, -1.32, 3.084, DAY, 1.183, 1223)
