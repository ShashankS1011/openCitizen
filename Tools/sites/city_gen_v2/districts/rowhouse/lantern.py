"""Oldtown shrine courts converted into an uphill glassworks.

One swept copper lid shelters the factory. An open stair climbs two storeys
over the former alley, between the furnace return and the apprentices' wing.
No invitation to enter the closed upper rooms is placed on the street.
"""

from __future__ import annotations

from math import cos, pi, sin

from ...urban_blocks.fabrication import ASHLAR
from ...waterfront_mesh import rect
from ...windward.panes import window
from ..crowns.saddle import (
    ALLOY,
    BRASS,
    COPPER,
    DARK,
    HONEY,
    INK,
    IRON,
    PEARL,
    RED,
    SLATE,
    SPAR,
)
from .joinery import FLOOR, Cell, breather, guards, splice


def saw(p):
    """Splayed copper barrel roof over a high clerestory, with sun-breaks and gutters."""

    # The back of the barrel sits on the upper frame. Cross-sections run
    # from back to front, so the glazing at both gables has its own sill.
    def cap(x, y, z, w, d, h, slot, solid=False):
        q = p.elevation(x, y, z)
        arc = [(w * 0.5 * cos(j * pi / 20), h * sin(j * pi / 20)) for j in range(21)]
        q.loft([[(x, z, y) for x, z in arc] for y in (-0.5 * d, 0.5 * d)], slot, solid)

    cap(0, 0, -0.039, 13.109, 15.443, 4.987, SPAR, True)
    for s in (-1, 1):
        # Double-set return against the stair well. A hollow shadow groove
        # separates the metal rim from the inset light.
        q = p.moved(yaw=90 * (1 - s)).moved(y=-7.732)
        for j in range(-5, 6):
            x = j * 1.078
            roof = 4.738 * (1.0 - ((abs(x) + 0.445) / 6.431) ** 2) ** 0.5
            window(q, x, -0.06, roof * 0.5 + 0.023, 0.87, roof - 0.36, (5 * j + 57) % 16, j % 3)
            q.box(x, -0.103, 0.162, 0.962, 0.294, 0.176, BRASS)
            q.box(x, -0.115, roof - 0.115, 0.978, 0.284, 0.153, BRASS)
            for edge in (-1, 1):
                q.box(x + edge * 0.473, -0.067, roof * 0.5, 0.104, 0.243, roof, SLATE)
            for at in range(1, int(roof / 1.21) + 1):
                q.box(x, -0.139, at * 1.115, 0.91, 0.173, 0.065, DARK)
        for ring, material in ((0, COPPER), (1, PEARL)):
            last = None
            for k in range(21):
                a = k * pi / 20
                point = ((6.578 + 0.162 * ring) * cos(a), -0.122, (4.921 + 0.187 * ring) * sin(a))
                if last is not None:
                    q.beam(last, point, 0.322, material, 0.269, solid=bool(ring))
                last = point
        q.box(0, -0.141, 0.04, 13.903, 0.743, 0.239, BRASS, True, cut=0.135)
        for j in range(10):
            # Extruded copper flutes run front to back. Small staggered
            # raised seams on the windward side catch the setting sun.
            a = (j + 0.531) * pi / 20.0
            x, z = 6.51 * cos(a), 4.947 * sin(a)
            u = p.moved(s * x, 0, z, yaw=90).pitched(-s * (90.0 - a * 180 / pi))
            u.box(0, 0, 0.059, 15.433, 0.894, 0.189, COPPER if j % 4 else BRASS)
            u.box(0, -0.387, 0.176, 15.459, 0.078, 0.129, BRASS)
        p.box(s * 6.658, 0, 0.092, 0.371, 16.028, 0.489, IRON, True, cut=0.119)
    for j in range(-2, 3):
        y = 3.229 * j
        edge = [(6.77 * cos(k * pi / 16), y, 5.233 * sin(k * pi / 16)) for k in range(17)]
        for a, b in zip(edge, edge[1:]):
            p.beam(a, b, 0.114, SPAR, 0.244)
    p.box(0, 0, 5.246, 0.624, 15.477, 0.288, BRASS, True, cut=0.155)
    p.box(0, 0, 5.451, 0.271, 15.349, 0.207, ALLOY, cut=0.071)


def furnace(p):
    """The public face has long vertical reveals on the old pilaster grid."""
    base = Cell(-2.841, 1.317, 13.743, 18.653, 1.246, 1)
    roof = base.band(
        p, FLOOR, 6, 4.03, ASHLAR, BRASS, seed=291, ribs=True, step=3.41, service=(1, 3)
    )
    for sy in (-1, 1):
        q = p.moved(-2.841, 1.317, FLOOR, yaw=90 * (1 - sy)).moved(y=-9.31)
        for x in (-5.521, -2.827, 0, 2.827, 5.521):
            foot = q.moved(x=x)
            levels = (
                (-0.024, 1.184, 0.929),
                (0.987, 1.171, 0.924),
                (2.054, 0.782, 0.745),
                (19.375, 0.588, 0.545),
                (22.912, 0.533, 0.613),
                (23.86, 0.786, 1.022),
                (24.271, 0.819, 1.042),
            )
            foot.loft(
                [rect(0, -d * 0.5 + 0.093, z, w, d, 0.118, 2) for z, w, d in levels], PEARL, True
            )
            foot.box(0, -0.431, 11.629, 0.205, 0.246, 18.11, COPPER, cut=0.049)
            for j in range(1, 6):
                z = j * 4.03 - 0.228
                foot.box(0, -0.452, z, 0.697, 0.661, 0.403, BRASS, cut=0.122 if j == 1 else 0.0)
                foot.box(0, -0.811, z, 0.351, 0.128, 0.139, HONEY if j % 2 else DARK)
        for side in (-1, 1):
            q.box(5.982 * side, -0.309, 11.944, 0.391, 0.666, 24.013, SPAR, True, cut=0.074)
    base.edge(p, roof - 0.293, 0.766, 0.964, PEARL, True)
    base.edge(p, roof + 0.435, 0.256, 1.289, BRASS)
    upper = Cell(-2.841, 1.317, 12.43, 14.913, 1.082, 1)
    roof = upper.band(
        p, roof + 0.679, 1, 4.984, SPAR, COPPER, seed=37, step=2.13, ribs=True, pan=True
    )
    upper.edge(p, roof - 0.152, 0.464, 1.027, ASHLAR, True)
    upper.slab(p, roof + 0.243, 0.144, 1.136, COPPER)
    saw(p.moved(-2.841, 1.317, roof + 0.368))
    # A pair of masonry flues pick up the hot risers of the west return.
    for j, y in enumerate((-3.654, 5.854)):
        q = p.moved(-10.089, y, FLOOR)
        h = 39.64 - 2.818 * j
        q.taper(
            0,
            0,
            -0.042,
            2.308,
            2.871,
            0.384,
            ((0.0, 0.0), (7.756, 0.0), (31.19, 0.408), (h, 0.532)),
            SPAR,
            True,
            n=2,
        )
        q.drum(-0.645, -0.182, h * 0.5, 0.341, 0.341, h - 0.16, COPPER, 10, True)
        for z in (10.0, 20.0, 29.0, h - 0.52):
            q.box(0, 0, z, 2.386, 2.41, 0.384, ASHLAR, True, cut=0.35)
            q.box(0, 0, z + 0.199, 2.253, 2.244, 0.166, BRASS, cut=0.296)
        q.box(0, 0, h + 0.078, 1.239, 1.73, 0.71, COPPER, True, cut=0.211)
        q.box(0, 0, h + 0.361, 0.921, 1.272, 0.243, INK, True, cut=0.193)
        q.drum(0, 0, h + 0.512, 0.349, 0.349, 0.231, RED, 10)


def stair(p):
    """An actual return stair with 170 mm risers over a usable mid landing."""
    rise = 3.74
    n = 22
    # Clear inner edges are 140 mm apart. The deck is wide enough to turn.
    for j in range(4):
        side = (-1) ** j
        q = p.moved(7.728 - 1.207 * side, 1.177, FLOOR + j * rise, yaw=90 * (1 - side))
        length = 6.688
        half = length * 0.5
        for k in range(n):
            y = (k + 0.5 - n * 0.5) * length / n
            z = (k + 1) * rise / n
            q.box(0, y, z - 0.09, 2.183, length / n + 0.004, 0.18, SLATE, True)
            if k % 4 == 0:
                q.box(0, y - length / (2 * n) + 0.019, z - 0.013, 2.122, 0.061, 0.044, BRASS)
        for sign in (-1, 1):
            x = sign * 1.008
            q.beam((x, -half, -0.216), (x, half, rise - 0.216), 0.282, IRON, 0.429, True)
            for rail in (0.575, 1.074):
                q.beam((x, -half, rail), (x, half, rise + rail), 0.092, BRASS, 0.108, True)
            for k in range(5):
                q.box(
                    x,
                    (k * 0.25 - 0.5) * length,
                    k * rise * 0.25 + 0.405,
                    0.089,
                    0.109,
                    1.435,
                    DARK,
                    True,
                )
        landing = q.moved(x=1.207, y=half + 1.348, z=rise)
        landing.box(0, 0, -0.18, 7.951, 2.71, 0.36, ASHLAR, True, cut=0.116)
        landing.box(0, 0, -0.361, 7.674, 2.692, 0.168, COPPER, True, cut=0.108)
        guards(landing, 7.66, 1.282, rail=BRASS)
        for sign in (-1, 1):
            landing.beam(
                (3.838 * sign, 0, -3.557), (2.244 * sign, 0, -0.36), 0.273, IRON, 0.312, True
            )
        # Two-tier lantern housings sit directly in the bearing beam.
        landing.box(-0.45, -1.295, -0.326, 2.455, 0.195, 0.206, SLATE)
        landing.box(-0.45, -1.406, -0.326, 1.884, 0.084, 0.108, HONEY)
    for side in (-1, 1):
        for sy in (-1, 1):
            support = p.moved(7.728 + 3.383 * side, 1.177 + sy * 5.721, FLOOR)
            support.box(0, 0, 9.097, 0.349, 0.376, 18.252, SPAR, True, cut=0.071)
            support.drum(0.154 * side, 0.12 * sy, 9.06, 0.103, 0.103, 18.101, BRASS, 8)
            for j in range(5):
                support.box(0, 0, 0.526 + j * 3.74, 0.638, 0.648, 0.292, ASHLAR, True, cut=0.109)
        if side < 0:
            continue
        q = p.moved(7.728, 1.36, FLOOR, yaw=90 * (1 - side))
        guards(q, 9.446, -10.935, skin=SPAR, rail=BRASS)
        q.box(0, -10.986, 0.289, 7.316, 0.234, 0.157, COPPER)
    # A slatted cap shade; rain drains along the rims of the service core.
    for j in range(11):
        x = 7.728 + (j - 5) * 0.706
        p.moved(x, 1.177, FLOOR + 18.43, yaw=90).pitched(22).box(
            0, 0, 0, 12.916, 0.587, 0.118, COPPER
        )
    for end in (-5.673, 0.0, 5.673):
        p.box(7.728, 1.177 + end, FLOOR + 18.145, 7.948, 0.21, 0.417, SPAR, True)


def studios(p):
    """Brick-sized setbacks on the west, a deep projecting service balcony east."""
    west = Cell(-16.33, 1.277, 12.691, 17.32, 1.51, 2)
    z = west.band(p, FLOOR, 3, 3.77, SLATE, COPPER, seed=417, step=2.757, ribs=True)
    west.edge(p, z - 0.199, 0.434, 0.614, PEARL, True)
    west.parapet(p, z + 0.132, 0.351, 0.922, ASHLAR)
    loft = Cell(-15.491, 2.223, 9.75, 12.332, 1.937, 3)
    attic = loft.band(p, z + 0.168, 2, 3.756, ASHLAR, COPPER, seed=145, service=(3,))
    loft.edge(p, attic - 0.074, 0.28, 0.676, SPAR, True)
    loft.edge(p, attic + 0.146, 0.22, 0.474, COPPER)
    for j in range(4):
        q = p.moved(-15.53, 2.24 + (j - 1.5) * 2.794, attic + 0.319)
        q.box(0, 0, 0.198, 7.2, 2.512, 0.456, DARK, True, cut=0.225)
        q.pitched(15).box(0, 0.154, 0.689, 6.853, 2.249, 0.192, BRASS, True, cut=0.115)
        for sign in (-1, 1):
            q.box(sign * 3.262, 0.607, 0.61, 0.185, 0.176, 0.756, SPAR)
    for sign in (-1, 1):
        # Slatted timber shutters alongside the upper corner studios.
        q = p.moved(-16.33, 1.277, FLOOR, yaw=90 * (1 - sign)).moved(y=-8.66)
        for level in range(3):
            for j in range(5):
                x = (j - 2) * 0.35 + (1 if level % 2 else -1) * 2.477
                q.moved(x, -0.289, level * 3.77 + 1.946, yaw=31 * sign).box(
                    0, 0, 0, 0.145, 0.564, 2.98, p.wood
                )
            q.box(
                (1 if level % 2 else -1) * 2.477,
                -0.226,
                level * 3.77 + 0.476,
                1.953,
                0.619,
                0.144,
                BRASS,
            )
        q.box(0, -0.64, 11.153, 10.818, 1.851, 0.286, SPAR, True, cut=0.423)
    east = Cell(17.43, 1.292, 11.507, 17.716, 1.487, 2)
    high = east.band(p, FLOOR, 4, 3.74, ASHLAR, BRASS, seed=51, ribs=True, service=(3,))
    east.edge(p, high - 0.261, 0.456, 0.599, COPPER, True)
    # Outside handrail stops before the stair arrives at the lower-left
    # landing. The last flight opens onto a continuous deck.
    roof = p.moved(17.43, 1.292, high + 0.192)
    for end in (-1, 1):
        guards(roof, 9.23, end * 9.016, skin=SLATE, rail=COPPER)
        guards(roof.moved(5.225, 8.19 * end, yaw=-45 * end), 2.02, skin=SLATE, rail=COPPER)
        guards(roof.moved(-5.218, 8.201 * end, yaw=45 * end), 2.094, skin=SLATE, rail=COPPER)
    guards(roof.moved(5.937, 0, yaw=90), 15.11, rail=COPPER)
    guards(roof.moved(-5.853, 2.875, yaw=90), 9.183, rail=COPPER)
    p.box(10.832, -3.591, high + 0.006, 1.016, 2.462, 0.146, SLATE, True, cut=0.063)
    p.box(10.937, -3.591, high + 0.074, 0.796, 2.374, 0.046, BRASS, True, cut=0.053)
    watch = Cell(17.394, 0.716, 7.744, 11.524, 1.151, 1)
    cap = watch.band(p, high + 0.154, 1, 3.986, SLATE, PEARL, seed=183)
    watch.edge(p, cap - 0.197, 0.363, 0.626, ASHLAR, True)
    for j in (0, 1):
        q = p.moved(17.446, -1.543 + j * 4.73, cap + 0.104)
        q.box(0, 0, 0.541, 5.49, 3.459, 1.23, SPAR, True, cut=0.302)
        q.box(0, 0, 1.148, 5.721, 3.87, 0.247, ASHLAR, True, cut=0.369)
        breather(q.moved(y=-1.72, z=0.532), 4.99, 1.122, BRASS, 4)
        for k in (-1, 1):
            q.drum(k * 1.416, 0, 1.284, 1.061, 1.061, 0.322, DARK, 16, True)
            q.ring(k * 1.416, 0, 1.46, 1.132, 1.132, 0.133, 0.24, BRASS, 16, True)
            for blade in range(6):
                q.moved(k * 1.416, 0, 1.409, yaw=blade * 60).box(
                    0.449, 0, 0, 0.897, 0.198, 0.122, ALLOY
                )
    for side in (-1, 1):
        q = p.moved(17.43, 1.292, FLOOR, yaw=90 * (1 - side)).moved(y=-8.86)
        for i in (1, 3):
            f = q.moved(z=i * 3.74)
            f.box(0, -0.816, -0.224, 9.916, 2.026, 0.458, DARK, True, cut=0.364)
            f.box(0, -0.906, 0.031, 9.527, 1.749, 0.086, p.wood, True, cut=0.375)
            for s in (-1, 1):
                f.beam(
                    (s * 3.752, 0.216, -2.081),
                    (s * 3.752, -1.648, -0.192),
                    0.254,
                    COPPER,
                    0.313,
                    True,
                )
                guards(f.moved(x=s * 4.577, y=-0.831, yaw=s * 90), 1.733, 0.0, rail=COPPER)
            guards(f, 9.199, -1.643, rail=COPPER, pitch=1.328)
            for j in range(5):
                x = -3.011 + j * 1.513
                f.box(x, -1.707, 0.493, 1.345, 0.106, 0.418, PEARL, cut=0.051)


def build(p):
    from . import porch, return_wall

    splice(p, ASHLAR, COPPER, notch=porch.NOTCH)
    furnace(p)
    studios(p)
    stair(p)
    porch.entrance(p)
    return_wall.entrance(p)
