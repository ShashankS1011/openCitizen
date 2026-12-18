"""Walk-in broth counter, roadside ice stand and water seller."""

from __future__ import annotations

from math import sin, cos
from random import Random

from . import front, plant
from .metal import BULB, radial, strip


def _crock(q, r, h, slot, *, full=False):
    q.lathe(
        (
            (-0.003, 0.486 * r),
            (0.06 * h, 0.491 * r),
            (0.231 * h, 0.658 * r),
            (0.43 * h, 0.873 * r),
            (0.934 * h, 0.982 * r),
            (h, r),
            (h, r - 0.011),
            (0.416 * h, 0.701 * r),
            (0.198 * h, 0.455 * r),
        ),
        slot,
        16,
    )
    if full:
        q.drum(0.0, 0.0, h * 0.777, r * 0.935, r * 0.935, 0.009, q.bronze, 16)
        for i in range(3):
            a = i * 126.0
            q.moved(yaw=a).box(
                0.192 * r, 0.219 * r, 0.834 * h, 0.194 * r, 0.729 * r, 0.012, q.linen, cut=0.008
            )
        for s in (-1.0, 1.0):
            q.beam(
                (-1.094 * r, s * 0.056 * r, h - 0.004),
                (1.285 * r, s * 0.201 * r, h + 0.004),
                0.013,
                q.wood,
                n=5,
            )


def _pot(q, r, h, slot, *, open_lid=False):
    q.lathe(
        (
            (-0.007, 0.873 * r),
            (0.125 * h, r),
            (0.884 * h, 0.975 * r),
            (h, r * 1.039),
            (h, 0.976 * r),
            (0.131 * h, 0.891 * r),
        ),
        slot,
        20,
    )
    q.ring(0.0, 0.0, h * 0.967, r * 1.056, r * 1.056, 0.034, h * 0.087, q.steel, 20)
    for s in (-1.0, 1.0):
        q.beam((s * 0.889 * r, 0.0, 0.799 * h), (s * 1.295 * r, 0.0, 0.799 * h), 0.037, q.graphite)
        q.box(1.24 * r * s, 0.0, 0.786 * h, 0.067, 0.78 * r, 0.064, q.tire, cut=0.032)
    if open_lid:
        q.drum(0.0, 0.0, 0.804 * h, 0.971 * r, 0.971 * r, 0.016, q.bronze, 20)
        q.beam((0.269 * r, -0.388 * r, 0.802 * h), (0.574 * r, -0.786 * r, h + 0.293), 0.031, q.steel, n=7)
    else:
        q.lathe(
            (
                (h - 0.02, 1.029 * r),
                (h + 0.01, 0.98 * r),
                (h + 0.117 * r, 0.74 * r),
                (h + 0.141 * r, 0.241 * r),
            ),
            q.steel,
            20,
        )
        q.drum(0.0, 0.0, h + 0.183 * r, r * 0.16, r * 0.16, 0.183 * r, q.tire, 12)


def _stool(g, slot):
    g.solid(0.0, 0.0, 0.422, 0.401, 0.401, 0.775, cut=0.098)
    g.lathe(((0.036, 0.192), (0.088, 0.192), (0.129, 0.056), (0.517, 0.053), (0.662, 0.104)), g.steel, 12)
    g.ring(0.0, 0.0, 0.28, 0.177, 0.177, 0.025, 0.027, g.graphite, 16)
    for i in range(3):
        q = g.moved(yaw=120.0 * i)
        q.beam((0.0, 0.0, 0.269), (0.169, 0.0, 0.279), 0.022, g.steel)
    g.drum(0.0, 0.0, 0.677, 0.228, 0.228, 0.063, g.graphite, 20)
    g.lathe(((0.681, 0.209), (0.719, 0.235), (0.776, 0.223), (0.795, 0.189)), slot, 20)
    g.ring(0.0, 0.0, 0.728, 0.236, 0.236, 0.014, 0.017, g.bronze, 20)
    g.cable(radial(-134.0, -46.0, 0.244, 9, 0.846), 0.033, g.steel, 7)
    for s in (-1.0, 1.0):
        g.beam((0.167 * s, -0.167, 0.864), (0.167 * s, -0.156, 0.668), 0.026, g.steel, n=6)


def _lamp(g, hanger, slot):
    g.beam((0.0, 0.0, 0.374), (0.0, 0.0, hanger), 0.026, g.tire, n=6)
    # Porcelain shade, red rolled edges and a split bamboo lower cage.
    g.lathe(((-0.198, 0.101), (-0.133, 0.178), (0.151, 0.197), (0.264, 0.158), (0.317, 0.064)), g.warm, 14)
    for z, r in ((-0.182, 0.146), (-0.098, 0.192), (0.086, 0.206), (0.206, 0.197), (0.302, 0.112)):
        g.ring(0.0, 0.0, z, r, r, 0.033, 0.023, slot, 16)
    g.drum(0.0, 0.0, 0.349, 0.073, 0.073, 0.111, g.bronze, 12)
    for i in range(9):
        q = g.moved(yaw=i * 40.0)
        q.beam((0.138, 0.0, -0.19), (0.182, 0.0, 0.223), 0.014, g.bronze)
    g.drum(0.0, 0.0, -0.208, 0.126, 0.126, 0.057, g.graphite, 12)
    g.drum(0.0, 0.0, -0.237, 0.099, 0.099, 0.016, g.white, 12)


def _shade(q, w, h, phase, slot):
    # A short hanging cloth drawn in folded sections around the top rail.
    rows = []
    for i, v in enumerate((0.0, 0.081, 0.39, 0.827, 0.902, 1.0)):
        row = []
        for j in range(11):
            u = j * 0.1
            row.append(
                (
                    (u - 0.5) * w,
                    0.02 + v * 0.014 + 0.026 * sin(phase + 13.0 * u + 0.86 * v),
                    -h * v + 0.018 * v * sin(phase + 7.0 * u),
                )
            )
        rows.append(row)
    for i in range(len(rows) - 1):
        for j in range(10):
            colour = q.linen if i == 3 else slot
            a, b, c, d = rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]
            q.face((a, b, c, d), colour)
            q.face([(x, y + 0.012, z) for x, y, z in (d, c, b, a)], colour)
            if i == 4:
                q.face((b, (b[0], b[1] + 0.012, b[2]), (c[0], c[1] + 0.012, c[2]), c), colour)


def _hearth(m):
    hood = m.moved(0.819, 3.076, 2.243)
    hood.taper(
        0.0,
        0.0,
        0.0,
        3.03,
        0.993,
        0.091,
        ((0.0, 0.0), (0.146, 0.0), (0.208, 0.049), (0.652, 0.349)),
        m.steel,
        n=2,
    )
    hood.box(0.0, -0.498, 0.121, 2.945, 0.044, 0.063, m.graphite, cut=0.016)
    for x in (-0.643, 0.643):
        hood.drum(x, 0.034, 1.095, 0.234, 0.234, 0.975, m.graphite, 16)
        for z in (0.67, 0.824, 1.336):
            hood.drum(x, 0.034, z, 0.252, 0.252, 0.061, m.steel, 16)
    strip(hood.moved(0.0, -0.413, 0.006).pitched(180.0), "hob", 2.398, m.warm)
    # Four radiant hobs and three differently dressed copper cooking pots.
    for i in range(4):
        q = m.moved(-0.241 + i * 0.69, 3.203, 0.979)
        q.drum(0.0, 0.0, 0.018, 0.269, 0.269, 0.047, m.tire, 16)
        q.ring(0.0, 0.0, 0.044, 0.219, 0.219, 0.034, 0.015, m.honey, 16)
        if i != 1:
            _pot(
                q.moved(z=0.045), 0.218, 0.362 + 0.087 * (i % 2), m.bronze if i else m.steel, open_lid=i == 2
            )
    # Hanging pans on the tiled return at head height.
    rail = hood.moved(y=0.276, z=-0.137)
    rail.beam((-1.425, 0.0, 0.0), (1.426, 0.0, 0.0), 0.042, m.graphite, n=7)
    for s in (-1.0, 1.0):
        rail.beam((1.317 * s, 0.0, 0.0), (1.317 * s, 0.0, 0.207), 0.032, m.steel, n=6)
    for i in range(6):
        g = rail.moved((i - 2.5) * 0.396, 0.0, -0.396 - 0.053 * (i % 2))
        g.beam((0.0, 0.0, 0.046), (0.0, 0.0, 0.413 + 0.053 * (i % 2)), 0.043, m.tire)
        p = g.elevation()
        r = 0.107 + 0.03 * (i % 3)
        p.lathe(
            ((-0.014, 0.66 * r), (0.019, 0.938 * r), (0.056, r), (0.068, r - 0.021), (0.014, 0.76 * r)),
            m.bronze,
            12,
        )


def broth(m, skin, hue):
    # Three stools, each bolted into the service deck. No stool occupies
    # the clear route beside the counter or the lane outside.
    q = m.moved(0.982, 0.768)
    front.counter(q, 3.393, 0.819, 1.076, m.wood, top=m.bronze)
    for i in range(3):
        x = -0.273 + i * 1.12
        _stool(m.moved(x, 0.317, yaw=(4.0, -16.0, 7.0)[i]), skin)
        g = m.moved(x, 0.981, 1.077, yaw=(-8.0, 6.0, -11.0)[i])
        g.box(0.0, 0.0, 0.009, 0.51, 0.339, 0.024, m.graphite, cut=0.023)
        _crock(g.moved(-0.058, 0.0, 0.02), 0.148, 0.124, m.enamel, full=i != 1)
        _crock(g.moved(0.151, 0.047, 0.02), 0.052, 0.109, m.bronze if i == 1 else m.enamel)
        front.bottle(g.moved(0.344, 0.246), 0.042, 0.186, (skin, m.tire, skin)[i], m.linen)
    p = m.moved(-0.431, 1.387, 1.073)
    for i in range(4):
        _crock(p.moved(z=0.037 * i), 0.119, 0.107, m.enamel)
    caddy = m.moved(0.481, 1.392, 1.074, yaw=13.0)
    caddy.box(0.0, 0.0, 0.034, 0.367, 0.247, 0.078, m.wood, cut=0.023)
    for i in (-1.0, 1.0):
        g = caddy.moved(i * 0.083, 0.0, 0.056)
        g.drum(0.0, 0.0, 0.085, 0.079, 0.079, 0.169, m.enamel, 12)
        for j in range(8):
            a = j * 2.393
            g.beam(
                (0.023 * cos(a), 0.034 * sin(a), 0.137),
                (0.073 * cos(a), 0.07 * sin(a), 0.317 + 0.042 * sin(5.0 * a)),
                0.018,
                m.bronze if j % 4 else m.wood,
                n=5,
            )
    # Upright payment terminal, angled out across the service side.
    terminal = m.moved(2.446, 1.277, 1.073, yaw=-28.0)
    terminal.drum(0.0, 0.0, 0.019, 0.162, 0.162, 0.046, m.graphite, 16)
    terminal.beam((0.0, 0.0, 0.017), (0.0, 0.077, 0.323), 0.084, m.steel)
    pad = terminal.moved(0.0, 0.043, 0.307).pitched(62.0)
    pad.plate(0.364, 0.422, 0.08, m.graphite, 0.064, 0.02)
    pad.moved(z=0.077).plate(0.291, 0.341, 0.016, m.tire, 0.056)
    pad.ring(0.0, 0.067, 0.092, 0.079, 0.079, 0.011, 0.013, hue, 16)
    for j in range(3):
        pad.box((j - 1) * 0.079, -0.073, 0.095, 0.063, 0.044, 0.019, m.steel, cut=0.012)
    # Large two-piece arch over the service island and a cloth valance.
    m.beam((-0.779, 0.362, 3.116), (2.765, 0.362, 3.116), 0.047, m.bronze, n=8)
    for x in (-0.779, 2.458):
        m.beam((x, 0.362, 3.091), (x, 0.362, 3.893), 0.041, m.steel, n=6)
    for i in range(5):
        _shade(m.moved(-0.374 + i * 0.614, 0.349, 3.124), 0.588, 0.484 + 0.107 * (i % 2), i * 0.87, skin)
    for x, j in ((-0.318, 0), (0.947, 1), (2.248, 2)):
        lantern = m.moved(x, 1.169, 2.192 + 0.128 * j)
        _lamp(lantern, 1.75 - 0.128 * j, skin)
        if j == 1:
            lantern.fixture("serving", (0.0, 0.0, -0.277), (0.0, 0.0, -1.0), (0.174, 0.16), 674, 2.62, BULB)
    # The back counter protects the cookline, with a clear aisle in front.
    back = m.moved(y=2.938)
    front.counter(back, 5.483, 0.687, 0.981, m.graphite, ribbed=False)
    for j in range(5):
        plant.lock(
            back.elevation((j - 2) * 1.062, 0.031, 0.546), 0.982, 0.554, m.tire, vents=j in (3, 4), tag=skin
        )
    m.box(0.0, 3.584, 1.761, 5.481, 0.071, 1.55, m.tire)
    for row in range(4):
        for i in range(13):
            m.box(
                (i - 6) * 0.413,
                3.543,
                1.178 + row * 0.363,
                0.404,
                0.025,
                0.353,
                m.enamel if row % 3 else skin,
                cut=0.006,
            )
    _hearth(m)
    # The larder, slotted cash rail and two utensil bins.
    side = m.moved(-1.641, 3.541, 1.943)
    front.cubby(side, 1.646, 1.779, m.wood, rows=3, cols=2, depth=0.434)
    rng = Random(302)
    for i in range(3):
        for j in range(8):
            g = side.moved((j - 3.5) * 0.189, -0.277, -0.846 + 0.578 * i)
            if i == 2 and j > 3:
                _crock(g, 0.083, 0.125, m.enamel)
            else:
                front.bottle(
                    g,
                    0.063,
                    rng.uniform(0.244, 0.412),
                    rng.choice((m.graphite, m.bronze, skin)),
                    m.linen,
                    n=8,
                )
    # Warm inset panelling on the narrow left return.
    left = m.moved(-2.769, 1.366, 1.637, yaw=90.0).elevation()
    left.plate(2.171, 2.967, 0.052, m.wood)
    for j in range(7):
        left.box((j - 3) * 0.286, 0.0, 0.051, 0.041, 2.838, 0.037, m.tire)
    right = m.moved(2.769, 1.659, 1.716, yaw=-90.0).elevation()
    plant.ribs(right, 2.53, 3.146, m.wood, steps=17, thick=0.141, offset=0.052)
    for i in range(2):
        g = right.moved((-0.674, 0.636)[i], 0.651, 0.057)
        g.ring(0.0, 0.0, 0.0, 0.41, 0.41, 0.049, 0.052, m.bronze, 24)
        g.drum(0.0, 0.0, 0.023, 0.233, 0.233, 0.063, m.graphite, 18)
        g.ring(0.0, 0.0, 0.051, 0.183, 0.183, 0.019, 0.018, hue, 20)
