"""Public display furniture, postures and fitted circular bases.

The rotation of the reception table is deliberate. A visitor coming through
the exterior doors sees the models on it. The inner edge remains outside the
cross aisle leading through both galleries.
"""

from __future__ import annotations

import numpy as np

from .atelier import hoop, ringwall
from .catalog import DOOR_X

CY = 3.431
SEAT_X = 3.257
SEAT_Y = 3.329
SEAT_Z = 0.488


def seats():
    """Seat datum at the centre of each slatted surface."""
    for side in (-1.0, 1.0):
        for index in range(3):
            x = round(side * (SEAT_X + DOOR_X - 0.115), 5)
            y = round(SEAT_Y + 0.739 * (index - 1), 5)
            yield dict(
                point=[x, y, SEAT_Z], facing=[-side, 0.0, 0.0], approach=[round(x - 0.764 * side, 5), y, 0.04]
            )


def lounge(p, g, col):
    """Three seats face the collection. The outer arm carries its own tray."""
    a = p.place((SEAT_X, SEAT_Y, 0.0), yaw=-90.0)
    seat = "pale" if g.family == "crucible" else "timber"
    under = col.edge if g.family != "orchard" else "blue"
    if p.collision:
        a.block((0.0, 0.0, 0.357), (2.371, 0.68, 0.262), under)
        a.block((0.0, 0.377, 0.767), (2.417, 0.202, 0.829), col.casing)
    else:
        a.tile((0.0, -0.016, 0.322), (2.451, 0.717, 0.174), col.casing, 0.091, 0.039, 2)
        a.tile((0.0, -0.011, 0.391), (2.402, 0.714, 0.074), under, 0.073, 0.016, 1)
        for i in range(3):
            x = 0.739 * (i - 1)
            q = a.place((x, 0.0, 0.0))
            for j in range(5):
                q.tile((0.0, -0.284 + 0.134 * j, 0.452), (0.722, 0.127, 0.072), seat, 0.019, 0.009, 1)
            back = q.place((0.0, 0.369, 0.802), roll=-10.0)
            back.tile((0.0, 0.0, 0.0), (0.733, 0.177, 0.688), col.casing, 0.068, 0.028, 1)
            back.front(0.0, -0.101, 0.0).tile((0.0, 0.0, 0.0), (0.67, 0.543, 0.069), seat, 0.073, 0.014, 2)
            for z in (-0.133, 0.152):
                back.block((0.0, -0.124, z), (0.612, 0.027, 0.027), under)
        a.rod((-1.187, 0.439, 1.147), (1.187, 0.439, 1.147), 0.051, col.trim)
        a.block((0.0, -0.322, 0.317), (2.351, 0.093, 0.063), under)
        a.block((0.0, -0.373, 0.317), (1.689, 0.037, 0.028), col.lamps)
    for sign in (-1.0, 1.0):
        x = sign * 1.168
        a.tile((x, 0.041, 0.516), (0.166, 0.807, 0.992), col.structural, 0.061, 0.0 if p.collision else 0.013, 1)
        a.tile((x, -0.013, 0.925), (0.194, 0.896, 0.183), col.casing, 0.061, 0.0 if p.collision else 0.018, 1)
        a.block((sign * 0.869, 0.0, 0.166), (0.187, 0.534, 0.309), under)
        if p.collision:
            continue
        a.tile((x, -0.071, 1.017), (0.161, 0.642, 0.061), col.trim, 0.046, 0.012, 1)
        a.block((sign * 0.872, 0.0, 0.103), (0.233, 0.566, 0.131), col.trim)
        a.rod((x, 0.373, 0.912), (x, 0.439, 1.143), 0.056, col.structural, 7)
    a.pot(
        (-1.581, 0.0, 0.016),
        [(0.0, 0.262), (0.086, 0.266), (0.213, 0.136), (0.556, 0.092), (0.68, 0.264), (0.72, 0.317)],
        col.casing,
        12,
    )
    a.disc((-1.581, 0.0, 0.767), 0.332, 0.097, seat, 16, b=0.0 if p.collision else 0.021)
    if not p.collision:
        a.disc((-1.581, 0.0, 0.813), 0.272, 0.028, col.trim, 16)


def table(p, g, col):
    a = p.place((3.164, -1.046, 0.0), yaw=-69.0)
    cut = 0.251 if g.family == "crucible" else 0.38
    if p.collision:
        a.tile((0.0, 0.0, 0.493), (1.942, 0.874, 0.976), col.casing, cut, 0.0, 1)
        a.tile((0.0, 0.0, 1.017), (2.189, 1.039, 0.166), col.casing, cut, 0.0, 1)
        return
    a.tile((0.0, 0.0, 0.122), (1.983, 0.829, 0.204), col.structural, cut, 0.037, 3)
    a.tile((0.0, 0.0, 0.207), (1.961, 0.81, 0.083), col.lamps, cut, 0.015, 2)
    a.tile((0.0, 0.0, 0.586), (1.979, 0.867, 0.742), col.casing, cut, 0.083, 3)
    a.tile((0.0, 0.0, 0.914), (2.052, 0.921, 0.167), col.structural, cut, 0.051, 3)
    a.tile((0.0, 0.0, 1.012), (2.189, 1.036, 0.136), col.trim, cut, 0.036, 3)
    a.tile(
        (0.0, 0.0, 1.076), (2.131, 0.989, 0.048), "timber" if g.family == "orchard" else col.lining, cut, 0.013, 3
    )
    # Fluted console face and integrated task bar.
    for x in np.linspace(-0.471, 0.471, 9):
        a.brace(
            (x, -0.431, 0.29),
            (x * 1.146, -0.437, 0.866),
            0.085,
            0.073,
            col.structural if abs(x) > 0.41 else col.trim,
            bevel=0.0,
        )
    for x in (-0.782, 0.782):
        a.place((x, 0.173, 1.124), yaw=x * 35.0).tile(
            (0.0, 0.0, 0.0), (0.47, 0.251, 0.097), col.structural, 0.063, 0.012, 1
        )
    for i in range(7):
        a.block((-0.37 + 0.091 * i, -0.244, 1.107), (0.055, 0.133, 0.041), col.accent if i % 3 else col.lamps)
    b = a.place((0.059, 0.13, 1.088))
    if g.family == "sound":
        b.disc((0.0, 0.0, 0.063), 0.299, 0.138, "cobalt", n=18, b=0.027)
        for r in (0.103, 0.177, 0.247):
            hoop(b, (0.0, 0.0, 0.133), r, r, 0.011, "cyan" if r > 0.15 else "steel", 20, 5)
        for i in range(6):
            q = b.place(yaw=60 * i)
            q.block((0.233, 0.0, 0.147), (0.096, 0.033, 0.052), "brass")
        b.brace((0.0, 0.0, 0.138), (0.229, 0.081, 0.153), 0.023, 0.031, col.trim, bevel=0.0)
    elif g.family == "crucible":
        for x, sz, m in ((-0.311, 0.198, "brass"), (0.091, 0.239, "steel"), (0.449, 0.157, "orange")):
            q = b.place((x, 0.0, 0.0))
            q.disc((0.0, 0.0, 0.029), sz, 0.052, "shadow", 12)
            ringwall(
                q,
                (0.0, 0.0, 0.0),
                [(sz * 0.71, 0.043), (sz * 0.859, 0.043), (sz * 0.795, 0.183), (sz * 0.5, 0.183)],
                m,
                n=10,
                smooth=False,
            )
            q.disc((0.0, 0.0, 0.141), sz * 0.343, 0.217, "cobalt", n=8)
    else:
        from .graft import Graft

        plant = Graft(b, 309, close=True)
        for j in range(3):
            x = 0.291 * (j - 1)
            b.pot(
                (x, 0.0, 0.013), [(-0.023, 0.068), (0.091, 0.119), (0.186, 0.111), (0.192, 0.089)], "blue", n=10
            )
            b.disc((x, 0.0, 0.213), 0.098, 0.034, "shadow", 10)
            plant.rosette(np.array([x, 0.0, 0.211]), j * 1.64, 0.212 + 0.043 * j, quantity=8)
        plant.finish()


def roundel(p, col, r, h, *, n=32, pattern=False):
    """Locked turning table on a low stepped platform with service band."""
    if p.collision:
        p.pot((0.0, 0.0, 0.0), [(0.022, r), (0.157, r), (h - 0.078, r - 0.119), (h, r - 0.113)], "steel", 18)
        return
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (0.014, 0.914 * r),
            (0.072, 0.991 * r),
            (0.134, r),
            (0.163, 0.979 * r),
            (0.208, 0.89 * r),
            (h - 0.143, 0.853 * r),
            (h - 0.107, 0.927 * r),
            (h - 0.068, 0.936 * r),
            (h - 0.032, 0.937 * r),
            (h, 0.906 * r),
        ],
        [
            col.structural,
            col.casing,
            col.trim,
            col.casing,
            col.structural,
            col.lamps,
            col.trim,
            col.casing,
            col.lining,
        ],
        n,
    )
    if pattern:
        for j in range(18):
            q = p.place(yaw=20 * j)
            q.brace(
                (0.908 * r, 0.0, 0.146),
                (0.928 * r, 0.0, h - 0.096),
                0.146,
                0.102,
                col.accent if j % 3 else col.trim,
                bevel=0.012,
            )
    else:
        hoop(p, (0.0, 0.0, 0.181), 0.946 * r, 0.946 * r, 0.033, col.trim, n=32)
    p.disc((0.0, 0.0, h - 0.014), 0.818 * r, 0.048, col.structural, n=28, b=0.014)


def room(p, g, col, side):
    from . import bathy, botanic, mill

    lounge(p, g, col)
    table(p, g, col)
    house = {"sound": bathy, "crucible": mill, "orchard": botanic}[g.family]
    house.exhibit(p.place((0.0, CY, 0.0)), col, side)
