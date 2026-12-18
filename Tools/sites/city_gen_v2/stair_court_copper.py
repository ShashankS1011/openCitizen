"""The bath court serves the shift change at East Foundry.

Downstairs a copper still and a small seed shop serve the alley directly.
Upstairs there are two different warm rooms to visit after crossing.
"""

from __future__ import annotations

import math
from .courtcity import atelier
from .courtcity.fabric import panel, deck, bend
from .homes.forms import fern
from .shops import stock
from .stair_court_bench import counter, far, board, shelf, daybed
from .stair_court_rig import STONE, TILE, CLAY, lamp, duct
from .waterfront_mesh import oval


def petal(p, r, mat):
    """Hammered flower leaves with a common centre."""
    p.drum(0.0, 0.0, 0.0, r, r, 0.061, p.timber, 18)
    p.ring(0.0, 0.0, 0.036, 0.94 * r, 0.94 * r, 0.035, 0.057, p.brass, 18)
    for k in range(7):
        a = p.moved(yaw=k * 360.0 / 7.0)
        a.loft(
            [
                oval(0.0, 0.442 * r, z, w * r, d * r, 8)
                for z, w, d in ((0.019, 0.113, 0.376), (0.061, 0.151, 0.413), (0.095, 0.051, 0.285))
            ],
            mat if k % 3 else STONE,
        )
    p.drum(0.0, 0.0, 0.064, 0.217 * r, 0.217 * r, 0.118, p.brass, 12)


def still(p):
    """Copper boiler and condenser rolled around the column of a cooling tank."""
    a = p.moved(x=-0.495)
    a.drum(0.0, 0.0, 0.064, 0.219, 0.219, 0.137, p.graphite, 16)
    a.drum(0.0, 0.0, 0.134, 0.214, 0.214, 0.043, p.lit, 16)
    a.loft(
        [
            oval(0.0, 0.0, h, r, r, 18)
            for h, r in (
                (0.148, 0.171),
                (0.232, 0.207),
                (0.547, 0.236),
                (0.793, 0.221),
                (0.934, 0.181),
                (1.056, 0.091),
                (1.141, 0.067),
                (1.256, 0.069),
            )
        ],
        p.brass,
    )
    for h, r in ((0.257, 0.219), (0.673, 0.235), (0.841, 0.207), (1.162, 0.073)):
        a.ring(0.0, 0.0, h, r + 0.014, r + 0.014, 0.029, 0.042, p.bronze, 17)
    a.elevation(y=-0.21, z=0.468).drum(0.0, 0.0, 0.0, 0.131, 0.131, 0.086, p.graphite, 14)
    a.elevation(y=-0.229, z=0.468).ring(0.0, 0.0, 0.017, 0.127, 0.127, 0.033, 0.063, p.brass, 14)
    a.box(0.0, -0.26, 0.461, 0.023, 0.037, 0.193, p.cyan)
    # Insulated jacket under the coil. The inlet and return terminate
    # in real fittings rather than disappearing behind the worktop.
    q = p.moved(x=0.246)
    q.drum(0.0, 0.0, 0.076, 0.193, 0.193, 0.153, p.graphite, 13)
    q.drum(0.0, 0.0, 0.459, 0.131, 0.131, 0.814, p.blue, 14)
    q.drum(0.0, 0.0, 0.889, 0.159, 0.159, 0.246, p.timber, 13)
    coil = []
    for j in range(73):
        t = math.tau * j / 12.0
        coil.append((-0.161 * math.cos(t), 0.161 * math.sin(t), 0.863 - 0.0084 * j))
    bend(q, coil, 0.035, 0.035, p.brass, along=(0.0, 0.0, 1.0), sides=6)
    duct(
        p,
        [
            (-0.495, 0.0, 1.193),
            (-0.495, 0.0, 1.314),
            (-0.378, 0.0, 1.421),
            (-0.039, 0.0, 1.421),
            (0.085, 0.0, 1.331),
            (0.085, 0.0, 0.85),
        ],
        0.029,
        p.brass,
    )
    duct(
        p,
        [
            (0.085, 0.0, 0.265),
            (0.085, 0.0, 0.146),
            (0.561, 0.0, 0.146),
            (0.601, 0.0, 0.253),
            (0.601, 0.0, 0.396),
            (0.687, 0.0, 0.431),
            (0.734, 0.0, 0.408),
            (0.734, 0.0, 0.348),
        ],
        0.019,
        p.brass,
    )
    stock.vessel(p, 0.735, 0.0, -0.004, 0.316, 0.101, p.hull, 3)
    # A manual bleed valve and a separate glass thermometer.
    q.box(0.0, -0.154, 0.971, 0.079, 0.137, 0.089, p.brass)
    q.elevation(y=-0.202, z=0.977).ring(0.0, 0.0, 0.0, 0.113, 0.113, 0.023, 0.033, p.timber, 12)
    q.box(0.0, -0.203, 0.977, 0.218, 0.034, 0.029, p.timber)
    q.box(0.0, -0.203, 0.977, 0.029, 0.034, 0.218, p.timber)
    a.box(0.0, 0.0, 1.09, 0.221, 0.136, 0.104, p.bronze)
    a.drum(-0.077, 0.0, 1.001, 0.012, 0.012, 0.53, p.steel, 8)


def stillroom(p, ledge):
    bench = counter(p, 1.586, 4.434, h=0.961, mat=p.timber, drawers=4)
    a = board(p, 3.114, 2.521, 1.877, 1.734, TILE, p.lit)
    # Linen hooks give scale to the plant and show the day in progress.
    for j in (-1, 1):
        q = a.moved(x=j * 1.118, y=-0.037, z=0.371)
        q.drum(0.0, 0.0, -0.36, 0.047, 0.047, 0.847, p.brass, 9)
        q.elevation().drum(0.0, 0.0, 0.0, 0.089, 0.084, 0.103, p.timber, 10)
    still(bench.moved(y=-0.087))
    a = counter(p, 4.592, 7.192, h=0.878, mat=p.blue, drawers=2)
    q = board(p, 5.911, 2.317, 1.73, 1.599, p.timber)
    for j in range(2):
        rack = shelf(q.moved(z=-0.261 + j * 0.493), 2.109, p.brass, 0.21)
        for k in range(6):
            if (j * 5 + k) % 4 == 1:
                continue
            stock.vessel(
                rack,
                0.333 * (k - 2.5),
                0.0,
                -0.001,
                0.214 + 0.057 * ((j + k) % 3),
                0.091,
                p.blue if k % 2 else STONE,
                k,
            )
    for k in range(3):
        t = a.moved(x=0.633 * (k - 1))
        t.drum(0.0, 0.0, 0.051, 0.244, 0.244, 0.11, p.brass if k == 2 else p.timber, 13)
        t.drum(0.0, 0.0, 0.102, 0.222, 0.222, 0.042, STONE, 13)
    end = far(p, 0.929, p.timber)
    stock.tea(end.moved(x=0.321))
    atelier.brewer(end.moved(x=-0.322, y=-0.264, z=-0.006, yaw=-5.0))
    petal(p.moved(x=8.601, y=3.185, yaw=-90.0).elevation(z=1.829), 0.532, STONE)
    petal(p.elevation(x=1.65, y=4.209, z=1.779), 0.198, p.blue)
    # Ceramic bottles on a lower serving sill. A clean fold is kept free
    # between the turned samples for a glass arriving from across the alley.
    for k in range(4):
        stock.vessel(
            ledge,
            -1.962 + 0.326 * k,
            0.0,
            -0.005,
            0.231 + 0.045 * k,
            0.114,
            p.blue if k != 1 else p.timber,
            k,
        )
    for j in (0, 1):
        q = ledge.moved(x=-0.211 + 0.569 * j)
        atelier.cup(q, p.hull if j else p.blue)


def cabinet(p):
    """A bank of little drawers, a sample book and a measuring balance."""
    q = board(p, 3.114, 2.781, 1.839, 1.579, p.blue, p.lit)
    for row in range(4):
        for j in range(7):
            a = q.moved(x=(j - 3) * 0.354, z=0.447 - row * 0.301)
            pull = 0.09 if (row, j) == (1, 5) else 0.0
            a.box(
                0.0,
                -0.041 - pull * 0.5,
                0.0,
                0.342,
                0.119 + pull,
                0.252,
                p.timber if j != 3 else STONE,
                cut=0.021,
            )
            a.box(0.0, -0.104 - pull, 0.021, 0.148, 0.033, 0.068, p.brass)
            a.elevation(y=-0.132 - pull, z=-0.033).drum(0.0, 0.0, 0.0, 0.029, 0.029, 0.067, p.brass, 7)
    base = counter(p, 1.651, 4.586, 0.991, p.timber, drawers=3)
    # A thin pedestal with a pivoting balance beam and twin hanging pans.
    a = base.moved(x=-0.437)
    a.drum(0.0, 0.0, 0.036, 0.188, 0.188, 0.079, STONE, 11)
    a.drum(0.0, 0.0, 0.342, 0.021, 0.021, 0.652, p.brass, 8)
    a.elevation(z=0.627).drum(0.0, 0.0, 0.0, 0.058, 0.057, 0.124, p.timber, 10)
    a.beam((-0.381, 0.0, 0.584), (0.381, 0.0, 0.679), 0.029, p.brass, n=7)
    for j in (-1, 1):
        q = a.moved(x=0.366 * j, z=0.634 + 0.047 * j)
        for k in range(3):
            t = q.moved(yaw=120.0 * k + 18)
            t.beam((0.0, 0.0, 0.0), (0.132, 0.0, -0.344), 0.013, p.brass, n=5)
        q.loft(
            [oval(0.0, 0.0, z, r, r, 11) for z, r in ((-0.409, 0.062), (-0.387, 0.113), (-0.339, 0.151))],
            p.brass,
        )
    atelier.field_book(base.moved(x=0.517, y=-0.05, yaw=4.0), p.timber)
    atelier.jar(base.moved(x=1.073), p.blue, 0.213)


def apothecary(p, ledge):
    cabinet(p)
    top = counter(p, 4.682, 7.263, 1.038, p.blue, drawers=3)
    q = board(p, 5.94, 2.269, 1.845, 1.531, p.timber)
    petal(q.elevation(z=0.091, y=-0.011), 0.486, p.blue)
    for j in (-1, 1):
        for k in range(2):
            a = shelf(q.moved(x=j * 0.806, z=0.263 - 0.496 * k), 0.53, p.brass, d=0.318)
            atelier.jar(a.moved(x=-0.135), STONE, 0.231 + 0.039 * k)
            atelier.jar(a.moved(x=0.131), p.blue, 0.327 - 0.094 * k)
    atelier.seed_bank(top.moved(x=0.189, y=-0.044))
    for i in range(3):
        stock.vessel(
            top,
            -1.087 + i * 0.349,
            0.0,
            -0.001,
            (0.222, 0.299, 0.483)[i],
            0.125,
            CLAY if i != 2 else p.hull,
            2,
        )
    a = far(p, 0.731, p.timber, open_frame=True)
    fern(a, -0.027, 0.089, 1.119, 91, p.blue, base=-0.003)
    for k in range(3):
        stock.vessel(a, -0.517 + 0.493 * k, -0.406, -0.002, 0.229 + 0.099 * (k % 2), 0.129, p.hull, k + 1)
    a = p.moved(x=8.591, y=3.201, yaw=-90.0)
    for k in range(5):
        t = a.moved(x=(k - 2) * 0.28, z=1.672)
        t.box(0.0, 0.0, 0.0, 0.081, 0.122, 1.586 - 0.199 * abs(k - 2), p.brass)
        t.elevation(y=-0.044).drum(0.0, 0.0, 0.0, 0.104, 0.119, 0.063, p.timber, 11)
    # Each side of the serving window is used differently.
    for j in (0, 1):
        q = ledge.moved(x=0.531 + j * 0.474)
        stock.vessel(q, 0.0, 0.0, -0.002, 0.324 + 0.096 * j, 0.132, p.hull if j else p.blue, j)
    fern(ledge, -1.574, 0.0, 0.407, 69, p.brass, base=-0.003)


def mural(p):
    """A little sand-cast port scene, with the ring picked out in brass."""
    panel(p, 0.0, 0.0, 0.0, 1.473, 1.168, 0.129, p.timber, 0.181)
    panel(p, 0.0, -0.054, 0.0, 1.353, 1.047, 0.061, TILE, 0.151)
    q = p.elevation(y=-0.082)
    q.drum(0.166, 0.193, 0.009, 0.153, 0.153, 0.056, p.brass, 19)
    q.ring(0.166, 0.193, 0.019, 0.219, 0.219, 0.019, 0.044, p.hull, 22)
    for j in range(13):
        x = 0.088 * (j - 6)
        h = 0.093 + 0.088 * math.cos(13.17 * x)
        q.box(x, -0.147 + h * 0.51, 0.023, 0.091, h + 0.021, 0.073, p.timber if j % 2 else p.blue)
        if j % 4 == 1:
            q.box(x, -0.154 + h, 0.047, 0.049, 0.093, 0.051, p.brass)
    q.box(-0.32, 0.023, 0.047, 0.071, 0.34, 0.081, p.hull)
    q.box(-0.314, 0.184, 0.056, 0.119, 0.059, 0.071, p.timber)
    q.box(-0.2, 0.127, 0.039, 0.261, 0.041, 0.062, p.brass)
    q.beam((-0.117, 0.116, 0.039), (-0.304, 0.037, 0.039), 0.021, p.steel)
    for j in range(4):
        path = [
            ((k - 6) * 0.096, -0.157 - 0.071 * j + 0.021 * math.sin(k * 1.173 + 0.91 * j), 0.024)
            for k in range(1 + j % 2, 12)
        ]
        bend(q, path, 0.055, 0.043, p.hull if j % 2 else p.brass, along=(0.0, 0.0, 1.0))


def winter_tea(p, ledge):
    q = counter(p, 2.197, 4.651, h=0.929, mat=p.blue, drawers=3)
    board0 = board(p, 4.066, 1.227, 1.766, 1.357, p.timber)
    atelier.relief(board0.moved(y=-0.027, z=0.031), 0.47, 13)
    stock.tea(q.moved(x=-0.543, y=-0.031))
    atelier.brewer(q.moved(x=0.413, y=-0.004, z=-0.013))
    # The maple slats above the short bench are open to warm daylight.
    daybed(p.moved(5.979, 3.939), 2.316, 0.537, p.blue)
    for k in range(12):
        x = 5.002 + 0.176 * k
        rise = 1.707 + 0.347 * math.sin(k * 0.591)
        p.box(x, 4.186, 1.065 + 0.5 * rise, 0.093, 0.147, rise, p.timber if k % 3 else p.brass, cut=0.026)
    # Folded brass petals wind around the lamp on the back screen.
    petal(p.elevation(x=5.99, y=4.112, z=1.839), 0.557, STONE)
    q = far(p, 0.842, p.timber, open_frame=True)
    # Place a fine-rimmed serving dish on the low table.
    q.loft(
        [
            oval(0.0, 0.0, z, x, y, 17)
            for z, x, y in ((-0.001, 0.279, 0.141), (0.043, 0.372, 0.211), (0.079, 0.397, 0.242))
        ],
        p.brass,
    )
    q.drum(0.0, 0.0, 0.07, 0.368, 0.222, 0.043, p.hull, 17)
    for i in range(3):
        a = q.moved(x=-0.217 + 0.217 * i, z=0.089, yaw=7.0 - i * 9.0)
        for k in range(3):
            a.box(0.0, 0.0, 0.048 * k + 0.024, 0.169, 0.176, 0.051, CLAY if k % 2 else STONE, cut=0.029)
            a.box(0.0, 0.0, 0.048 * k + 0.047, 0.167, 0.168, 0.012, p.timber, cut=0.033)
        a.drum(0.0, 0.0, 0.159, 0.049, 0.047, 0.023, p.hull, 10)
    # A shallow harbour relief is visible beyond the tea tray on entry.
    mural(p.moved(x=8.577, y=3.182, z=1.814, yaw=-90.0))
    atelier.lamp(q.moved(x=-0.522, y=0.286), 0.174, 2)
    stock.vessel(q, 0.498, 0.033, -0.003, 0.382, 0.113, p.blue, 1)
    # A tea cup sits next to the reading place across the small loggia.
    for x in (-0.613, 0.391):
        atelier.cup(ledge.moved(x=x, y=0.008), p.hull)
    fern(ledge, 1.173, 0.0, 0.434, 18, p.blue, base=-0.004)


def lantern_loggia(p, ledge):
    # A raised reading bench and a cabinet with a few bound ledgers.
    daybed(p.moved(3.36, 3.929), 2.383, 0.562, CLAY)
    a = board(p, 3.418, 2.426, 1.833, 1.308, TILE)
    atelier.fixed_stars(a.moved(y=-0.027), 1.997, 5)
    top = counter(p, 4.761, 7.079, h=0.823, mat=p.timber, open_frame=True)
    q = board(p, 5.989, 2.169, 1.741, 1.574, p.timber)
    t = shelf(q.moved(z=-0.147), 1.98, p.blue, 0.31)
    stock.bookrow(t.moved(x=-0.18), 735, 1.131, 0.514)
    atelier.jar(t.moved(x=0.583), STONE, 0.31)
    atelier.field_book(top.moved(x=-0.326, y=-0.021), p.blue)
    atelier.lamp(top.moved(x=0.655, y=0.007), 0.221, 2)
    # Angled seating plinth and an illuminated trio of lineage lanterns.
    q = far(p, 0.531, p.blue)
    deck(q, 0.0, 0.0, 0.0, 1.379, 0.852, 0.167, CLAY, 0.12, 0.054, 2)
    petal(p.moved(x=8.597, y=3.182, yaw=-90.0).elevation(z=1.813), 0.734, p.blue)
    for j in range(3):
        x = 7.959 + (0.163 if j == 1 else -0.073)
        y = 3.084 + (j - 1) * 0.481
        lamp(
            p.moved(x=x, y=y, z=2.982),
            (0.929, 1.252, 0.862)[j],
            (0.151, 0.221, 0.144)[j],
            p.cyan if j == 2 else p.lit,
        )
    stock.vessel(ledge, -2.817, 0.0, -0.002, 0.536, 0.132, p.hull, 1)
    stock.vessel(ledge, -2.465, 0.0, -0.002, 0.37, 0.113, p.blue, 0)
    fern(ledge, 1.238, 0.0, 0.43, 9, p.brass, base=-0.003)


def furnish(name, p, ledge):
    {
        "stillroom": stillroom,
        "apothecary": apothecary,
        "winter_tea": winter_tea,
        "lantern_loggia": lantern_loggia,
    }[name](p, ledge)
