"""Serving taps, brass fittings and standing tables in the hot infusion bar."""

from __future__ import annotations

from math import cos, sin

from .ferment import height
from .forms import (
    BERRY,
    CLAY,
    HONEY,
    JADE,
    TEAL,
    TILE,
    WHITE,
    deck,
    loop,
    pair,
    panel,
    plate,
    polar,
    radial,
    revolved,
    sector,
    tube,
    turn,
)
from .market import rose
from .wares import basket, can, coil, flagon, gauge, lampwork, mug, table


def booth(p, x, y, a, b, r):
    q = p.moved(x, y)
    # Open pocket for a tasting pair. A thin brass hand rail curls
    # around the high back of the bench, well clear of the main walk.
    sector(q, r - 0.321, r + 0.066, a + 0.283, b - 0.283, 0.037, 0.424, p.timber, 14)
    sector(q, r - 0.422, r + 0.089, a, b, 0.295, 0.457, p.slate, 14)
    sector(q, r - 0.396, r + 0.075, a, b, 0.041, 0.493, -1, 9, True)
    sector(q, r - 0.431, r + 0.101, a - 0.431, b + 0.431, 0.423, 0.479, p.brass, 17)
    sector(q, r - 0.01, r + 0.095, a + 0.847, b - 0.847, 0.407, 1.067, TILE, 14)
    sector(q, r - 0.039, r + 0.091, a, b, 0.454, 1.09, -1, 9, True)
    for j in range(6):
        t = a + 0.617 + j * (b - a - 1.234) / 6.0
        u = t + (b - a - 1.234) / 6.0 - 0.846
        sector(q, r - 0.389, r + 0.045, t, u, 0.455, 0.567, BERRY, 4)
        sector(q, r - 0.081, r + 0.018, t + 0.668, u - 0.487, 0.558, 0.982, BERRY, 4)
        p0 = polar(r + 0.092, t, 0.479)
        p1 = polar(r + 0.092, t, 1.013)
        q.beam(p0, p1, 0.075, p.timber, 0.047)
    sector(q, r - 0.068, r + 0.108, a - 0.283, b + 0.283, 0.986, 1.046, p.brass, 18)
    sector(q, r - 0.081, r + 0.103, a - 0.817, b + 0.817, 1.036, 1.116, p.timber, 18)
    # Turned centre leg. The rim can carry a pair of small cups.
    revolved(
        q, [(0.017, 0.231), (0.083, 0.224), (0.153, 0.103), (0.746, 0.081), (0.829, 0.256)], p.bronze, 12
    )
    q.drum(0, 0, 0.411, 0.103, 0.103, 0.772, -1, 9, True)
    q.drum(0, 0, 0.834, 0.349, 0.349, 0.065, WHITE, 18, True)
    loop(q, 0.342, 0.831, 0.042, 0.041, p.brass, 18)
    for i in range(2):
        c = q.moved(x=(-1) ** i * 0.176, y=0.023 + 0.056 * i, z=0.865, yaw=i * 156.0 + 34.0)
        c.drum(0.0, 0.0, 0.009, 0.112, 0.112, 0.024, p.blue, 12)
        mug(c.moved(z=0.019), 0.069, 0.091)
    can(q.moved(0.0, -0.146, 0.865), 0.076, 0.143, CLAY, p.timber)


def iris(p, r, variant):
    """A chased citrus flower cast on opposite sides of the valve plate."""
    loop(p, r, 0.018, 0.073, 0.136, p.brass, 40)
    loop(p, 0.843 * r, 0.025, 0.032, 0.115, p.steel, 36)
    p.drum(0.0, 0.0, 0.036, 0.701 * r, 0.701 * r, 0.048, p.slate, 28)
    for j in range(9):
        a = 40.0 * j + variant * 12.0
        g = radial(p, 0.0, 0.0, a)
        plate(
            g,
            [(-0.113, -0.251), (-0.239, -0.586), (-0.149, -r * 0.842), (0.113, -r * 0.675), (0.085, -0.472)],
            0.044,
            0.107,
            p.brass if j % 3 else CLAY,
        )
        g.beam((0.0, -0.263, 0.102), (-0.116, -0.945, 0.104), 0.039, p.timber)
        g.drum(0.0, -0.926 * r, 0.058, 0.038, 0.038, 0.099, HONEY if j % 3 else p.bronze, 8)
    p.drum(0.0, 0.0, 0.108, 0.331, 0.331, 0.096, p.bronze, 20)
    loop(p, 0.286, 0.162, 0.044, 0.057, p.brass, 20)
    p.drum(0.0, 0.0, 0.158, 0.19, 0.19, 0.076, TILE, 18)
    p.drum(0.0, 0.0, 0.199, 0.134, 0.134, 0.053, TEAL, 12)


def apothecary(p):
    q = p.moved(7.061, 6.593)
    plate(
        q.elevation(),
        [
            (-3.492, 0.042),
            (3.492, 0.042),
            (3.492, 2.161),
            (2.617, 3.052),
            (0.826, 3.699),
            (-0.866, 3.699),
            (-2.792, 2.997),
            (-3.492, 2.188),
        ],
        -0.124,
        0.121,
        p.blue,
        True,
    )
    for g in pair(q):
        g.box(3.491, 0.0, 1.191, 0.179, 0.352, 2.311, p.bronze, True, 0.041)
        g.beam((3.491, 0.0, 2.174), (2.746, 0.0, 2.971), 0.368, p.brass, 0.138)
        g.beam((2.752, 0.0, 2.958), (0.771, 0.0, 3.683), 0.371, p.timber, 0.126)
        g.box(1.348, 0.0, 1.469, 0.152, 0.312, 2.878, p.timber, False, 0.026)
        g.drum(3.491, 0.0, 2.235, 0.146, 0.146, 0.158, p.brass, 10)
        tube(
            g,
            [
                (1.345, 0.0, 2.892),
                (1.447, 0, 3.118),
                (1.694, 0, 3.371),
                (1.791, 0, height(1, 7.061, 6.593) - 0.128),
            ],
            0.073,
            p.bronze,
            8,
        )
    q.box(0.0, 0.0, 3.675, 1.696, 0.363, 0.139, p.brass, False, 0.067)
    for j in range(2):
        side = q.moved(yaw=180.0 * j)
        iris(side.elevation(0.0, -0.094, 2.194), 1.252, j)
        for idx, g in enumerate(pair(side)):
            panel(g, 2.426, -0.122, 1.479, 1.634, 1.816, 0.065, TILE, 0.226, n=3)
            if j:
                weather_plate(g, idx)
            else:
                for z in (1.079, 1.741, 2.412):
                    g.box(2.413, -0.282, z, 1.714, 0.388, 0.084, p.timber, False, 0.044)
                for x in (1.723, 3.124):
                    g.box(x, -0.294, 1.768, 0.05, 0.27, 1.46, p.steel)
        panel(side, 0.0, -0.138, 0.514, 6.787, 0.491, 0.063, p.timber, 0.159)
        side.box(0.0, -0.183, 0.271, 6.751, 0.103, 0.097, p.brass)
        if j:
            # Platework on the toe of the still. The high return from
            # each service panel enters a single flanged copper channel.
            panel(side, 0.0, -0.176, 0.539, 2.162, 0.269, 0.103, TILE, 0.071)
            for dx in (-2.392, 2.392):
                panel(side, dx, -0.171, 0.566, 1.542, 0.209, 0.077, p.bronze, 0.052)
                panel(side, dx, -0.21, 0.568, 1.237, 0.088, 0.073, p.black, 0.026)
                for k in range(7):
                    side.box(dx + 0.172 * (k - 3), -0.244, 0.572, 0.054, 0.054, 0.122, p.steel)
            for s in (-1.0, 1.0):
                d = side.moved(side=s)
                tube(
                    d,
                    [
                        (1.371, -0.077, 1.088),
                        (1.371, -0.253, 0.981),
                        (1.371, -0.284, 0.682),
                        (1.315, -0.284, 0.593),
                        (1.187, -0.283, 0.544),
                        (0.87, -0.143, 0.537),
                    ],
                    0.058,
                    p.brass,
                    7,
                )
                d.drum(1.371, -0.277, 0.807, 0.091, 0.091, 0.077, p.slate, 10)
                d.box(0.847, -0.253, 0.529, 0.239, 0.156, 0.193, p.slate, False, 0.037)
                d.elevation(0.847, -0.33, 0.527).drum(0.0, 0.0, 0.0, 0.053, 0.053, 0.028, p.brass, 8)
            side.box(0.0, -0.225, 0.537, 1.529, 0.101, 0.144, p.steel, False, 0.041)
    # The two sides offer different stock among the empties.
    for j in range(2):
        for i in range(9):
            if i in ((0, 7) if j else (3, 5, 6)):
                continue
            x = (2.386 + 0.279 * (i % 5 - 2)) * (-1 if not j else 1)
            z = 1.119 if i < 5 else 1.781
            if j:
                can(
                    q.moved(x, -0.317, z),
                    0.106,
                    0.426 + 0.035 * cos(i * 1.19),
                    JADE if i < 5 else BERRY,
                    WHITE,
                )
            else:
                flagon(q.moved(x, -0.317, z), 0.082, 0.433 + 0.047 * sin(i), CLAY if i == 4 else p.timber)


def pressure_tap(p):
    """A coil is immersed behind an armoured baffle with glassless sight ports."""
    deck(p, 0, 0, -0.018, 0.831, 0.497, 0.118, p.slate, 0.181)
    for x in (-0.269, 0.269):
        u = p.moved(x)
        u.drum(0, 0, 0.426, 0.074, 0.074, 0.731, p.steel, 10)
        u.drum(0, 0, 0.168, 0.14, 0.14, 0.227, p.bronze, 12)
        tube(
            u,
            [
                (0.0, 0.0, 0.741),
                (0.0, -0.056, 0.817),
                (0.0, -0.174, 0.817),
                (0.0, -0.227, 0.748),
                (0.0, -0.227, 0.66),
            ],
            0.057,
            p.brass,
        )
        u.beam((0.0, -0.167, 0.798), (0.0, -0.213, 1.033), 0.066, BERRY, n=7)
        u.drum(0, 0, 0.523, 0.118, 0.118, 0.064, p.blue, 12)
        u.drum(0, 0, 0.307, 0.116, 0.116, 0.061, TEAL, 12)
    p.box(0.0, 0.0, 0.839, 0.601, 0.127, 0.158, p.slate, False, 0.053)
    gauge(p.elevation(0.0, -0.032, 0.879), 0.18, HONEY)
    coil(p.moved(z=0.14), 0.152, 0.534, 4, p.brass)
    p.drum(0.0, 0.0, 0.4, 0.12, 0.12, 0.702, p.timber, 12)


def windbreak(p):
    """Radial windbreak around the open end of the tasting room."""
    for a, b in ((-82.0, 87.0),):
        sector(p, 0.997, 1.083, a, b, 1.087, 1.181, p.steel, 14)
        sector(p, 1.0, 1.101, a, b, 2.501, 2.614, p.brass, 14)
        sector(p, 1.033, 1.076, a, b, 2.436, 2.472, p.blue, 14)
        for j in range(13):
            t = a + (b - a) * j / 12.0
            q = radial(p, 0.0, 0.0, t, 1.041)
            q.box(0.0, 0.0, 1.827, 0.043, 0.049, 1.389, p.bronze)
            shade = q.moved(yaw=29.0)
            rise = 0.349 + 0.572 * (0.512 + 0.482 * cos(t * 0.059)) + 0.224 * sin(t * 0.029)
            plate(
                shade.elevation(),
                [(-0.089, 2.524 - rise), (0.086, 2.612 - rise), (0.086, 2.581), (-0.089, 2.581)],
                -0.019,
                0.019,
                p.blue if j % 3 else BERRY,
            )
            q.box(0.0, 0.0, 1.33, 0.182, 0.081, 0.194, p.timber, False, 0.021)
        for t in (-82.0, 87.0):
            x, y, z = polar(1.037, t, 2.573)
            p.beam((x, y, z), (x, y, height(1, x + 10.853, y + 4.587) - 0.094), 0.068, p.steel)
            p.beam((x, y, 1.104), (x, y, 2.573), 0.089, p.slate, n=7)
    # Rear brace follows the high side of the barrel roof.
    p.beam((0.287, 1.424, 2.264), (0.044, 1.044, 2.513), 0.098, p.timber)


def weather_plate(p, index):
    """On one wing, a regulator. On the other, a working intake grille."""
    q = p.moved(2.423, -0.145)
    q.box(0.0, -0.021, 1.511, 1.568, 0.115, 1.611, -1, True, 0.12)
    for side in (-1.0, 1.0):
        q.box(0.719 * side, -0.014, 1.484, 0.055, 0.057, 1.398, p.brass, False, 0.018)
        for z in (0.842, 1.593, 2.073):
            eye = q.elevation(0.718 * side, -0.039, z)
            eye.drum(0.0, 0.0, 0.0, 0.053, 0.053, 0.057, p.steel, 9)
            eye.drum(0.0, 0.0, 0.032, 0.028, 0.028, 0.034, p.slate, 7)
    panel(q, 0.0, -0.017, 2.158, 1.116, 0.199, 0.062, p.bronze, 0.074)
    panel(q, 0.0, -0.057, 2.162, 0.698, 0.049, 0.041, HONEY, 0.019)
    for dx in (-0.471, 0.471):
        q.elevation(dx, -0.052, 2.164).drum(0.0, 0.0, 0.017, 0.047, 0.047, 0.051, p.slate, 10)
    if not index:
        # A recess behind the flaps lends a different shadow at every angle.
        panel(q, 0.0, -0.006, 1.38, 1.291, 1.199, 0.038, p.black, 0.122)
        for j in range(7):
            z = 0.878 + 0.158 * j
            angle = 13.0 + 24.0 * sin(j * 0.434)
            s = turn(q, 0.0, -0.096, z, angle)
            s.box(0.0, 0.0, 0.0, 1.18 - 0.029 * abs(j - 3), 0.161, 0.049, p.timber, False, 0.061)
            s.box(0.0, -0.071, 0.0, 1.126 - 0.036 * abs(j - 3), 0.033, 0.061, p.brass, False, 0.009)
            s.section(0.0, 0.037).drum(0.0, 0.0, 0.0, 0.044, 0.044, 1.224, p.steel, 9)
        for sign in (-1.0, 1.0):
            q.box(0.623 * sign, -0.046, 1.366, 0.059, 0.077, 1.174, p.steel, False, 0.027)
        return
    # A hand-cut distribution manifold. The broad dial is mechanical and
    # holds its white face below the opaque ceramic hood.
    panel(q, 0.0, -0.037, 0.861, 1.157, 0.166, 0.103, p.bronze, 0.071)
    for s in (-1.0, 1.0):
        rail = [
            (0.14 * s, -0.056, 1.548),
            (0.351 * s, -0.067, 1.469),
            (0.457 * s, -0.107, 1.285),
            (0.457 * s, -0.105, 0.956),
            (0.364 * s, -0.076, 0.887),
        ]
        tube(q, rail, 0.065, p.brass, 8)
        g = q.moved(0.437 * s, -0.082)
        g.drum(0.0, 0.0, 1.487, 0.113, 0.113, 0.981, p.slate, 11)
        for z in (0.999, 1.69, 1.983):
            g.drum(0.0, 0.0, z, 0.144, 0.144, 0.061, p.brass, 12)
        g.drum(0.0, 0.0, 1.401, 0.128, 0.128, 0.312, p.bronze, 11)
        panel(g, 0.0, -0.127, 1.391, 0.053, 0.193, 0.027, TEAL if s > 0 else HONEY, 0.024)
        for z in (1.789, 1.904):
            g.drum(0.0, 0.0, z, 0.124, 0.124, 0.044, p.steel, 11)
    gauge(q.elevation(0.0, -0.121, 1.619), 0.296, HONEY, -39.0)
    tube(
        q,
        [(0.0, -0.105, 1.347), (0.0, -0.106, 1.221), (0.058, -0.088, 1.074), (0.07, -0.041, 0.871)],
        0.062,
        p.steel,
        8,
    )
    q.box(0.0, -0.011, 1.472, 0.451, 0.063, 0.719, p.blue, False, 0.031)
    q.elevation(0.0, -0.063, 1.114).drum(0.0, 0.0, 0.0, 0.191, 0.191, 0.106, p.slate, 16)
    loop(q.elevation(0.0, -0.129, 1.114), 0.151, 0.004, 0.041, 0.057, p.brass, 16)
    lever = q.elevation(0.0, -0.107, 1.114).moved(yaw=27.0)
    lever.box(0.061, 0.0, 0.077, 0.288, 0.049, 0.052, BERRY, False, 0.019)
    lever.drum(0.0, 0.0, 0.056, 0.048, 0.048, 0.153, p.steel, 9)


def tasting(p, r):
    apothecary(p)
    booth(p, 3.152, 4.557, 86.0, 239.0, 1.032)
    booth(p, 10.853, 4.587, -86.0, 98.0, 0.937)
    windbreak(p.moved(10.853, 4.587))
    q = p.moved(7.029, 4.834)
    table(q, 5.862, 0.831, 1.031, p.blue, WHITE, 0.34)
    for i in range(3):
        x = (i - 1.0) * 1.651
        panel(q, x, -0.341, 0.539, 1.557, 0.522, 0.084, p.slate, 0.219, n=3)
        for j in range(6):
            panel(
                q,
                x + (j - 2.5) * 0.196,
                -0.385,
                0.534,
                0.113,
                0.439 - 0.014 * (j - 2.5) ** 2,
                0.071,
                p.timber,
                0.039,
            )
    q.box(0.0, -0.416, 0.861, 5.217, 0.066, 0.073, p.brass)
    pressure_tap(q.moved(-1.107, 0.029, 1.031))
    for i in range(4):
        mug(
            q.moved(-0.298 + 0.294 * i, -0.122 + 0.048 * sin(i * 1.722), 1.027, 83 - 39 * i),
            0.085,
            0.151,
            BERRY if i == 2 else WHITE,
        )
    a = q.moved(1.894, 0.0, 1.03)
    deck(a, 0.0, 0.0, -0.01, 1.331, 0.522, 0.053, p.timber, 0.163)
    for j in range(4):
        flagon(
            a.moved(-0.443 + 0.293 * j, 0.044 * cos(j * 2.357), 0.041),
            0.113,
            0.481 + sin(j * 1.827) * 0.107,
            CLAY if j == 2 else JADE,
        )
    basket(q.moved(-2.265, 0.011, 1.03), 0.284, 0, 273)
    # A curved public rail with two low swivel seats. No chairs in a lane.
    rail = p.moved(7.139, 1.974)
    deck(rail, 0.0, 0.0, 0.924, 2.915, 0.276, 0.153, p.timber, 0.118)
    rail.box(0.0, 0.0, 0.526, 2.848, 0.171, 1.027, -1, True, 0.058)
    for s in (-1, 1):
        a = rail.moved(0.836 * s)
        a.box(0.0, 0.0, 0.49, 0.135, 0.145, 0.942, p.slate, False, 0.023)
        a.drum(0.0, 0.0, 0.111, 0.151, 0.151, 0.156, p.brass, 12)
        g = rail.moved(0.602 * s, 0.409)
        revolved(
            g, [(0.02, 0.201), (0.081, 0.224), (0.188, 0.071), (0.524, 0.071), (0.574, 0.223)], p.slate, 12
        )
        g.drum(0.0, 0.0, 0.572, 0.26, 0.26, 0.107, p.brass, 16)
        g.drum(0.0, 0.0, 0.674, 0.248, 0.248, 0.11, BERRY, 16)
        g.drum(0.0, 0.0, 0.382, 0.214, 0.214, 0.68, -1, 10, True)
        loop(g, 0.176, 0.303, 0.043, 0.055, p.brass, 12)
        g.box(0.0, 0.0, 0.304, 0.347, 0.04, 0.045, p.slate)
        a.beam((0.0, 0.0, 0.258), (0.0, 0.396, 0.26), 0.071, p.slate)
    rail.box(0.0, 0.0, 0.765, 1.779, 0.116, 0.249, p.timber)
    for j in (-1, 0, 1):
        rail.box(0.447 * j, -0.071, 0.76, 0.307, 0.061, 0.144, p.blue)
    # A used tasting flight. The left-hand place has been cleared.
    # Both ends of the rail turn back beneath the counter.
    for s in (-1.0, 1.0):
        a = rail.moved(1.371 * s)
        a.box(0.0, 0.0, 0.967, 0.109, 0.277, 0.113, p.brass, False, 0.034)
        a.elevation(0.0, -0.127, 0.966).drum(0.0, 0.0, 0.01, 0.041, 0.041, 0.047, p.slate, 9)
    rail.box(0.0, -0.129, 1.015, 2.553, 0.049, 0.031, p.brass)
    for x in (-0.57, 0.603):
        rail.drum(x, 0.0, 1.086, 0.103, 0.103, 0.026, p.slate, 12)
    mug(rail.moved(0.6, -0.003, 1.101, 9.0), 0.079, 0.153)
    deck(rail, 0.049, 0.0, 1.067, 0.472, 0.192, 0.055, TILE, 0.039)
    flagon(rail.moved(-0.061, 0.0, 1.119), 0.076, 0.296, JADE)
    for j in (-1.0, 1.0):
        can(rail.moved(0.147, 0.048 * j, 1.12), 0.042, 0.107, p.timber, CLAY)
    # A constellation of tangerine votives on a linked distribution tube.
    path = []
    for j in range(11):
        t = (j - 5) * 0.32
        x, y = 7.04 + 3.244 * sin(t), 4.704 - 2.514 * cos(t)
        z = 3.572 + 0.184 * cos(t)
        path.append((x, y, z))
        if j in (0, 2, 5, 8, 10):
            p.beam((x, y, z), (x, y, height(1, x, y) - 0.081), 0.056, p.brass, n=5)
            rose(p, 1, x, y)
        if j in (1, 2, 4, 5, 6, 8, 9):
            lampwork(p.moved(x, y, z), 0.623 + 0.226 * cos(j * 2.0), 0.183, HONEY)
    tube(p, path, 0.083, p.bronze, 9)
    tube(p, [(x, y, z - 0.084) for x, y, z in path], 0.036, p.steel, 6)
