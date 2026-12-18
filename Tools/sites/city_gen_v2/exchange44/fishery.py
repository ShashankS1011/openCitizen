"""Cold stands, delicacies, curing racks and salt separation wheel in the brine hall."""

from __future__ import annotations

from math import cos, pi, sin, tau
from random import Random

from .ferment import height
from .forms import (
    AWNING,
    BERRY,
    CLAY,
    HONEY,
    JADE,
    TEAL,
    TILE,
    WET,
    WHITE,
    bend,
    deck,
    loop,
    oval,
    panel,
    plate,
    polar,
    radial,
    revolved,
    tube,
)
from .market import shade
from .wares import basket, bunch, can, flywheel, lampwork, locker, seed, table


def reef_fish(q, length, tint, bend):
    """A silver-finned lagoon fish at commercial lengths of 45–76 cm."""

    def at(t):
        return bend * (t - 0.276) ** 2 * length

    def point(t, y, z):
        return t * length, at(t) + y * length, z * length

    spine = [
        (-0.369, 0.031, 0.036),
        (-0.244, 0.094, 0.063),
        (-0.131, 0.127, 0.094),
        (0.038, 0.165, 0.116),
        (0.219, 0.148, 0.102),
        (0.333, 0.114, 0.086),
        (0.411, 0.079, 0.061),
        (0.458, 0.036, 0.044),
    ]

    def ring(t, w, h):
        return [point(t, w * cos(j * tau / 12.0), h * sin(j * tau / 12.0)) for j in range(12)]

    # Each flank faces upwards on the ice. Carry the hue under the
    # stripe. The projecting gill cover wraps around, rather than
    # sitting on a tangent plane above the fish.
    q.loft([ring(*row) for row in spine], tint)
    for s in (-1.0, 1.0):
        lobes = []
        for t, y, w, h in (
            (-0.548, 0.153, 0.018, 0.009),
            (-0.468, 0.104, 0.073, 0.018),
            (-0.399, 0.061, 0.058, 0.021),
            (-0.33, 0.026, 0.021, 0.029),
        ):
            lobes.append([point(t, y * s + w * cos(j * tau / 6.0), h * sin(j * tau / 6.0)) for j in range(6)])
        q.loft(lobes, q.blue if tint != q.blue else q.steel)
    # Paired tips on the dorsal crest slope away from the customer.
    for j in (0, 1):
        plate(
            q,
            [
                (x, y)
                for x, y, z in (
                    point(-0.21 + 0.161 * j, 0.073, 0.0),
                    point(-0.174 + 0.161 * j, 0.172, 0.0),
                    point(-0.031 + 0.161 * j, 0.203 + 0.02 * j, 0.0),
                    point(-0.053 + 0.161 * j, 0.087, 0.0),
                )
            ],
            -0.016,
            0.013,
            q.blue,
        )
    # Glossy operculum and a narrow lateral line.
    arc = [
        point(0.267 - 0.042 * sin(t * pi / 7.0), 0.142 * cos(t * pi / 7.0), 0.101 * sin(t * pi / 7.0))
        for t in range(8)
    ]
    tube(q, arc, 0.009, q.steel, 6)
    tube(
        q,
        [point(t, 0.043, h * 0.928) for t, w, h in spine[1:-1]],
        0.009,
        q.blue if tint != q.blue else WHITE,
        6,
    )
    fin = [
        point(t, w, h)
        for t, w, h in (
            (0.223, -0.043, 0.099),
            (0.171, -0.096, 0.088),
            (0.052, -0.116, 0.096),
            (-0.03, -0.101, 0.095),
        )
    ]
    tube(q, fin, [0.012, 0.019, 0.016, 0.006], WHITE, 6)
    x, y, z = point(0.334, -0.028, 0.085)
    q.drum(x, y, z, 0.048 * length, 0.048 * length, 0.019, q.brass, 10)
    q.drum(x, y, z + 0.009, 0.027 * length, 0.027 * length, 0.016, q.black, 9)


def shellfish(p, w, d, seed_id):
    """Three rows of salt bulbs. Split lips show the pearl in the shell."""
    rng = Random(922 + seed_id)
    for j in range(3):
        for k in range(4):
            x = (k - 1.5) * 0.201 * w + rng.uniform(-0.005, 0.005)
            y = (j - 1) * 0.241 * d + rng.uniform(-0.005, 0.005)
            q = p.moved(x, y, 0.164, rng.uniform(-11.0, 22.0))
            outer = AWNING if (j * 2 + k + seed_id) % 4 else BERRY
            q.loft(
                [
                    oval(0.0, 0.0, h, s * 0.069, d * 0.104 * s, 8)
                    for h, s in ((-0.04, 0.331), (0.023, 1.0), (0.043, 0.936), (0.059, 0.399))
                ],
                outer,
            )
            q.drum(0.0, 0.0, 0.041, 0.052, 0.046, 0.022, q.timber, 8)
            seed(q, 0.017, -0.004, 0.064, 0.031, 0.033, 0.032, WHITE if j else q.orange)


def tray(p, w, d, n, seed_id, goods):
    """Rolled enamel ice bed. Keep the colder water at the back."""
    rng = Random(seed_id * 3483 + 91)
    deck(p, 0, 0, -0.019, w, d, 0.103, p.steel, 0.132, 0.016, 2)
    p.rim(0, 0, 0.044, w - 0.029, d - 0.026, 0.049, 0.106, 0.123, 2)
    p.box(0.0, 0.0, 0.101, w - 0.103, d - 0.102, 0.091, WET if goods == 1 else WHITE, False, 0.082, 2)
    if goods == 2:
        shellfish(p, w, d, seed_id)
        return
    for j in range(n):
        span = (w - 0.108) / n
        x = (j - (n - 1) * 0.5) * span
        g = p.moved(x, 0.022 + rng.uniform(-0.021, 0.027), 0.174, yaw=rng.uniform(79.0, 98.0))
        reef_fish(
            g,
            rng.uniform(0.667, 0.754) * d,
            (p.steel, p.blue, p.orange, CLAY, p.steel)[(j + seed_id) % 5],
            rng.uniform(0.047, 0.112),
        )
    for i in range(n * 4):
        x = rng.uniform(-0.391, 0.391) * w
        y = rng.uniform(-0.359, 0.359) * d
        if abs(y) > 0.246 * d:
            seed(p.moved(x, y, 0.151, rng.uniform(0.0, 90.0)), 0.0, 0.0, 0.0, 0.038, 0.049, 0.043, WHITE)


def tide_press(p):
    """An open-topped marine culture receiver with a butterfly gate."""
    q = p.moved(11.047, 4.376)
    revolved(
        q,
        [
            (0.024, 0.659),
            (0.195, 0.696),
            (0.291, 0.623),
            (0.691, 0.427),
            (0.887, 0.437),
            (1.293, 0.719),
            (1.728, 0.842),
            (1.993, 0.848),
        ],
        q.blue,
        18,
    )
    revolved(q, [(0.039, 0.664), (0.226, 0.68), (0.827, 0.452), (1.866, 0.859), (2.014, 0.869)], -1, 12, True)
    for z, r, w, mat in (
        (0.267, 0.674, 0.107, TILE),
        (0.695, 0.483, 0.089, p.steel),
        (0.868, 0.49, 0.059, TEAL),
        (1.022, 0.623, 0.084, p.steel),
        (1.697, 0.842, 0.089, p.brass),
        (1.877, 0.865, 0.111, WHITE),
        (2.017, 0.877, 0.086, TILE),
    ):
        loop(q, r, z, 0.135, w, mat, 18)
    q.drum(0.0, 0.0, 1.987, 0.811, 0.811, 0.086, WET, 18)
    for j in range(8):
        g = radial(q, 0.0, 0.0, 45.0 * j)
        g.beam((0.0, -0.435, 0.779), (0.0, -0.881, 1.707), 0.126, p.steel, 0.082)
        g.beam((0.0, -0.621, 1.12), (0.0, -0.837, 1.578), 0.141, p.black, 0.042)
        g.box(0.0, -0.853, 1.794, 0.171, 0.112, 0.229, p.slate, False, 0.052)
        g.box(0.0, -0.909, 1.848, 0.084, 0.032, 0.082, TEAL)
    for k in (-1.0, 1.0):
        g = q.moved(y=k * 0.754)
        g.box(0.0, 0.0, 2.168, 0.119, 0.132, 0.651, p.bronze, False, 0.041)
        g.section(0.0, 0.0, 2.451).drum(0.0, 0.0, 0.0, 0.147, 0.147, 0.218, p.steel, 14)
        g.beam((0.0, 0.0, 2.489), (0.0, -0.367 * k, 2.763), 0.127, p.steel)
    q.beam((0.0, -0.44, 2.708), (0.0, 0.44, 2.708), 0.173, p.slate, 0.148)
    q.drum(0.0, 0.0, 2.538, 0.087, 0.087, 0.987, p.steel, 10)
    flywheel(q.moved(z=2.999), 0.382)
    q.drum(0.0, 0.0, 2.118, 0.341, 0.341, 0.095, p.bronze, 16)
    for j in range(6):
        g = radial(q, 0.0, 0.0, j * 60.0, 0.62, z=2.017)
        seed(g, 0, 0, 0, 0.172, 0.173, 0.132, JADE if j % 2 else WHITE)


def curing_rack(p):
    q = p.moved(5.512, 6.524)
    w = 4.552
    deck(q, 0.0, 0.0, 0.031, w, 0.535, 0.202, TILE, 0.097, solid=True)
    q.box(0.0, 0.0, 0.481, w - 0.044, 0.219, 0.597, p.blue, True)
    q.box(0.0, 0.0, 0.826, w, 0.677, 0.157, p.steel, True, 0.126)
    # A deep finned clam shell shelters the trays from the sun.
    for j in range(11):
        x = (j - 5) * 0.428
        g = q.moved(x)
        k = 1.0 + 0.378 * sin((j + 1) * pi / 12.0)
        g.box(0.0, 0.0, 0.48, 0.347, 0.327, 0.473, p.timber, False, 0.046)
        g.box(0.0, 0.128, 0.419, 0.166, 0.145, 0.063, p.brass)
        spine = [
            (0.0, 0.217, 2.037),
            (0.0, 0.18, 1.227 * k + 0.863),
            (0.0, -0.032, 1.632 * k + 0.863),
            (0.0, -0.557, 1.921 * k + 0.863),
            (0.0, -1.033, 2.028 * k + 0.863),
            (0.0, -1.727, 2.0 * k + 0.823),
        ]
        bend(g, spine, 0.411, 0.096, WHITE if j % 3 else p.blue)
        bend(g, [(a, b, z - 0.055) for a, b, z in spine], 0.096, 0.061, p.slate)
        if j % 3 == 2:
            x, y, z = spine[-1]
            lampwork(g.moved(x, y, z), 0.454, 0.151, TEAL if j == 5 else HONEY)
        if j in (0, 10):
            g.box(0.0, 0.162, 1.516, 0.145, 0.152, 1.584, p.bronze, True)
        if j == 5:
            g.box(0.0, 0.162, 2.612, 0.169, 0.152, 1.307, p.bronze)
            for side in (-1.0, 1.0):
                g.beam((0.0, 0.162, 2.142), (0.923 * side, 0.177, 2.656), 0.073, p.steel, n=7)
    q.box(0.0, 0.174, 2.123, w - 0.143, 0.179, 0.136, p.brass)
    q.box(0.0, 0.166, 1.96, w - 0.179, 0.141, 0.087, p.slate)
    for j in range(5):
        a = q.moved(-1.672 + j * 0.809, 0.0, 0.902)
        if j in (0, 2, 3):
            tray(a, 0.749, 0.579, 4, j + 19, 2)
        elif j == 1:
            deck(a, 0.0, 0.0, -0.012, 0.759, 0.555, 0.107, p.timber, 0.081)
            for side in (-1.0, 1.0):
                g = a.moved(0.159 * side, 0.0, 0.094)
                basket(g, 0.144, 4, 21 + j, filled=False)
                for k in range(4):
                    x, y, z = polar(0.074, k * 90.0 + side * 73.0, 0.132)
                    g.drum(x, y, z, 0.046, 0.046, 0.072, JADE if k % 2 else CLAY, 9)
        else:
            for k in range(4):
                can(
                    a.moved(0.276 * (k % 2 - 0.5), 0.252 * (k // 2 - 0.5), 0.0),
                    0.112,
                    0.21 + 0.086 * k,
                    BERRY if k % 2 else p.blue,
                    WHITE,
                )
        # Strings of cured reef peppers and salt bulbs, hung from the
        # header above the trays and pulled clear of the service side.
        if j in (1, 3, 4):
            bunch(
                a.moved(0.0, 0.137, 1.179),
                6 + (j % 3),
                p.orange if j != 3 else BERRY,
                0.087 + 0.011 * j,
                311 + j,
            )


def brine(p, r):
    tide_press(p)
    curing_rack(p)
    shade(p, 3, 3.337, 10.486)
    q = p.moved(7.286, 2.357)
    table(q, 2.979, 0.956, 0.881, TILE, p.blue)
    tray(q.moved(-0.651, 0.0, 0.878), 1.498, 0.882, 4, 31, 1)
    tray(q.moved(0.833, 0.0, 0.878), 1.264, 0.875, 3, 22, 0)
    for j in (-1, 1):
        panel(q, j * 0.676, -0.413, 0.526, 1.229, 0.302, 0.081, p.steel, 0.104)
        panel(q, j * 0.676, -0.439, 0.537, 1.049, 0.164, 0.084, p.slate, 0.076)
        for i in range(4):
            panel(
                q,
                j * 0.676 + (i - 1.5) * 0.209,
                -0.48,
                0.531,
                0.156,
                0.038,
                0.051,
                TEAL if i else p.blue,
                0.012,
            )
    # A press-forward cutter and an insulated pad share a raised bench.
    q = p.moved(5.756, 5.201)
    table(q, 4.167, 1.124, 0.913, p.blue, TILE)
    for k in range(2):
        tray(q.moved((-0.091 + k * 1.524), 0.0, 0.911), 1.252, 0.997, 3, 113 + k, k)
        locker(q.moved(-0.091 + k * 1.386, -0.456, 0.241), 1.257, 0.478, p.timber)
    for k in range(3):
        can(q.moved(-1.683 + 0.295 * k, 0.281, 0.911), 0.137, 0.382 + 0.071 * cos(k * 1.29), WHITE, p.blue)
    deck(q, -1.337, -0.229, 0.911, 1.183, 0.454, 0.128, p.timber, 0.087)
    reef_fish(q.moved(-1.359, -0.204, 1.061, yaw=-16.0), 0.767, p.steel, 0.174)
    q.box(-1.337, -0.481, 0.46, 0.811, 0.091, 0.441, p.black, False, 0.072)
    for i in range(4):
        q.box(-1.334, -0.527, 0.325 + 0.077 * i, 0.664, 0.039, 0.036, p.steel)
    g = p.moved(2.823, 4.504, -0.0, yaw=-90.0)
    table(g, 1.594, 1.049, 0.838, p.timber, WHITE)
    for i, k in enumerate((3, 4)):
        basket(g.moved(-0.341 + 0.71 * i, -0.084, 0.834), 0.314, k, 181 + i)
    for x in (-0.626, 0.626):
        g.box(x, 0.317, 1.432, 0.097, 0.134, 1.653, p.brass)
    g.box(0.0, 0.317, 2.208, 1.486, 0.172, 0.136, p.timber)
    for j in range(3):
        bunch(g.moved((j - 1) * 0.283, 0.31, 2.182), 7, JADE if j == 1 else p.leaf, 0.22, 163 + j)
    # At the north opening a curved lintel braces both sides of the door.
    arch = [
        (7.913, 6.588, 0.042),
        (7.913, 6.588, 2.076),
        (7.993, 6.588, 2.863),
        (8.317, 6.588, 3.15),
        (8.919, 6.588, 3.32),
        (9.515, 6.588, 3.204),
        (9.899, 6.588, 2.889),
        (10.016, 6.588, 2.134),
        (10.016, 6.588, 0.042),
    ]
    bend(p, arch, 0.243, 0.213, p.slate, along=(0.0, 1.0, 0.0), solid=True)
    bend(p, [(x, y + 0.121, z) for x, y, z in arch], 0.087, 0.081, p.steel, along=(0.0, 1.0, 0.0))
    for x in (7.913, 10.016):
        deck(p, x, 6.588, 0.021, 0.419, 0.451, 0.358, p.timber, 0.095)
        p.beam((x, 6.588, 2.173), (x, 6.34, height(3, x, 6.34) - 0.192), 0.089, p.steel, n=7)
    a = p.moved(10.939, 6.663)
    deck(a, 0.0, 0.0, 0.033, 1.324, 0.603, 0.683, p.timber, 0.076, solid=True)
    for j in (-1.0, 1.0):
        basket(a.moved(x=0.329 * j, z=0.712), 0.286, 4, 427, filled=False)
