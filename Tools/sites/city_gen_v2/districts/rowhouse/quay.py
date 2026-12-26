"""Harbor packet exchange. A vaulted freight court keeps the water in view.

Three-storey glazed offices span the old alley. The two arch ribs follow the
rim of an open loading deck, returning to a long boarding house on one side
and the raised signal room on the other.
"""

from __future__ import annotations

from math import cos, pi, sin

from ...waterfront_mesh import rect
from ..crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    DARK,
    HONEY,
    ICE,
    PEARL,
    SLATE,
    SPAR,
)
from .joinery import FLOOR, Cell, breather, guards, splice


def vault(p):
    """Two real cast box arches, supported by transverse tie plates."""
    middle, half = 2.37, 7.65
    for side in (-1, 1):
        q = p.moved(y=1.37 + side * 5.403)
        ribs = []
        inlay = []
        for j in range(19):
            a = pi * j / 18.0
            c, s = cos(a), sin(a)
            x, z = middle - c * half, 10.03 + s * 8.47

            def joint(s0, s1, w):
                x0, z0 = x - c * s0, z + s * s0
                x1, z1 = x - c * s1, z + s * s1
                return [(x0, -w, z0), (x0, w, z0), (x1, w, z1), (x1, -w, z1)]

            ribs.append(joint(-0.419, 0.737, 0.507))
            inlay.append(joint(-0.127, 0.114, 0.573))
            if j in (3, 5, 7, 11, 13, 15):
                # Bearing blocks spring from the arch to the transfer floor.
                q.box(x, 0, (z + 19.16) * 0.5, 0.437, 0.751, 19.16 - z, BLUE, True, cut=0.086)
                q.box(x, 0.39 * side, (z + 19.0) * 0.5, 0.151, 0.096, 19.0 - z, BRASS)
            if j in (2, 4, 6, 12, 14, 16):
                q.elevation(x, side * 0.503, z).drum(0, 0, 0, 0.208, 0.208, 0.25, ALLOY, 12)
        q.loft(ribs, PEARL, True)
        q.loft(inlay, BRASS)
        for sign in (-1, 1):
            x = middle + sign * half
            q.taper(
                x,
                0,
                FLOOR - 0.056,
                2.132,
                2.514,
                0.302,
                ((0, 0), (0.52, 0), (1.02, 0.304), (3.12, 0.321)),
                BLUE,
                True,
                n=3,
            )
            for z in (FLOOR + 0.4, 9.593):
                w = 2.203 if z < 8 else 1.597
                q.box(x, 0, z, w, w + 0.367, 0.259, BRASS, cut=0.21)
        q.box(middle, 0, 18.84, 16.343, 1.535, 0.833, BLUE, True, cut=0.202)
        q.box(middle, 0, 18.739, 15.633, 1.67, 0.158, ALLOY, cut=0.195)
    for s in (-1, 1):
        x = middle + s * half
        for z in (8.02, 17.833):
            p.box(x, 1.37, z, 0.63, 12.313, 0.423, BLUE, True, cut=0.205)
        for j in range(4):
            p.drum(x - 0.011, 1.37 + (j - 1.5) * 2.09, 13.74, 0.167, 0.167, 11.41, BRASS, 10)
    for sign in (-1, 1):
        q = p.moved(middle, 1.36, FLOOR, yaw=90 * (1 - sign))
        guards(q, 16.3, -10.935, skin=SLATE, rail=BRASS)
        q.box(0, -10.868, 0.25, 11.08, 0.273, 0.193, PEARL)
        q.box(0, -11.014, 0.253, 6.382, 0.047, 0.065, HONEY)


def loft(p):
    """Offices wrapping the west end and the gallery above the arch."""
    west = Cell(-13.95, 1.41, 16.88, 17.92, 3.08, 4)
    z = west.band(p, FLOOR, 3, 4.0, PEARL, BRASS, seed=21, ribs=True, service=(2,))
    west.edge(p, z - 0.216, 0.354, 1.222, BLUE, True)
    west.parapet(p, z + 0.129, 1.063, 1.005, PEARL)
    # Deeper west balconies return to these faces, clear of the gallery bridge.
    for side in (-1, 1):
        front = p.moved(-13.95, 1.41, FLOOR, yaw=(1 - side) * 90).moved(y=-8.96)
        for j in (1, 2):
            q = front.moved(x=(1 - j % 2 * 2) * 0.548, z=4.0 * j)
            q.taper(
                0,
                -0.795,
                -0.396,
                9.36,
                2.082,
                0.52,
                ((0.0, 0.191), (0.154, 0.053), (0.319, 0), (0.395, 0)),
                PEARL,
                True,
                n=3,
            )
            guards(q, 8.622, -1.626, rail=BRASS)
            for vx in (-1, 1):
                guards(q.moved(vx * 4.311, -0.826, yaw=vx * 90), 1.651, rail=BRASS)
                q.beam((vx * 3.467, 0.281, -1.98), (vx * 3.467, -1.351, -0.306), 0.194, BLUE, 0.239)
        front.box(0.0, -0.587, 11.772, 10.249, 1.534, 0.137, BRASS, cut=0.241)
    span = Cell(0.402, 1.37, 24.32, 13.773, 2.16, 3)
    span.edge(p, 18.716, 0.754, 0.455, BLUE, True)
    span.slab(p, 19.198, 0.103, 0.611, BRASS)
    shelf = span.band(p, 19.464, 2, 3.82, SLATE, ALLOY, seed=806, pan=True, step=3.027, lip=0.433)
    span.edge(p, shelf - 0.341, 0.521, 0.876, PEARL, True)
    span.parapet(p, shelf + 0.144, 0.719, 0.907, BLUE)
    for side in (-1, 1):
        q = p.moved(0.402, 1.37, 19.464, yaw=(1 - side) * 90).moved(y=-6.876)
        for k in range(-5, 6):
            x = k * 1.767
            q.box(x, -0.535, 3.726, 0.142, 1.384, 7.742, PEARL, True, cut=0.061)
            q.box(x, -1.216, 5.981, 0.083, 0.136, 2.503, BRASS)
        q.box(0, -0.779, 3.806, 19.003, 1.741, 0.323, BLUE, True, cut=0.41)
        q.box(0, -1.639, 3.764, 17.956, 0.114, 0.082, ICE)
        q.box(0, -0.673, -0.152, 20.925, 1.71, 0.39, ALLOY, True, cut=0.49)
    # The leading edge of the deck carries a long sun-shade over the outdoor room.
    garden = Cell(-5.14, 1.39, 10.83, 9.42, 2.72, 4)
    top = garden.band(p, 27.235, 1, 4.48, BLUE, BRASS, seed=124, pan=True, ribs=True)
    garden.edge(p, top - 0.179, 0.439, 0.739, PEARL, True)
    garden.edge(p, top + 0.232, 0.262, 0.951, BRASS)
    for side in (-1, 1):
        x = -5.14 + side * 2.56
        p.box(x, 1.38, top + 0.691, 3.743, 5.892, 0.43, SLATE, True, cut=0.563)
        p.box(x, 1.38, top + 0.984, 3.207, 5.477, 0.239, SPAR, True, cut=0.32)
        for j in range(10):
            p.box(x, 1.38 + (j - 4.5) * 0.476, top + 1.126, 2.956, 0.28, 0.109, ALLOY)
    for j in range(6):
        x = 1.823 + j * 1.76
        p.beam((x, -3.156, 27.237), (x, -1.88, 29.36 - 0.187 * j), 0.157, BRASS, n=6)
        p.beam((x, 5.922, 27.237), (x, 4.762, 29.36 - 0.187 * j), 0.157, BRASS, n=6)
        p.box(x, 1.409, 29.354 - 0.187 * j, 1.776, 8.038, 0.22, SLATE, True, cut=0.274)
        p.box(x, 1.41, 29.479 - 0.187 * j, 1.469, 7.752, 0.135, BLUE, cut=0.144)
    # Inset light wells on the lower roof, seen while flying over.
    for y in (-2.58, 5.456):
        q = p.moved(-17.907, y, 19.252)
        q.taper(
            0, 0, 0.0, 5.478, 4.72, 0.492, ((0, 0), (0.48, 0), (0.732, 0.223)), PEARL, True, n=3
        )
        q.box(0, 0, 0.79, 4.729, 4.002, 0.211, DARK, True, cut=0.387)
        for j in range(7):
            q.box((j - 3) * 0.602, 0.0, 0.964, 0.28, 3.633, 0.184, ALLOY)


def pilot(p):
    """A continuous ceramic lift return inside a swept metal wind break."""
    room = Cell(17.42, 1.39, 10.41, 17.72, 2.54, 4)
    roof = room.band(p, FLOOR, 3, 4.1, BLUE, ALLOY, seed=342, service=(3,), ribs=True)
    high = Cell(18.014, 1.49, 9.35, 16.62, 2.065, 3)
    roof = high.band(p, roof, 4, 4.197, PEARL, BRASS, seed=113, pan=True, ribs=True, blind=(3,))
    # The transfer from the office floor spans both returns at level four.
    p.box(12.803, 1.399, 23.906, 2.164, 7.116, 8.953, BLUE, True, cut=0.31)
    for s in (-1, 1):
        q = p.moved(12.804, 1.399, 19.443, yaw=(1 - s) * 90).moved(y=-3.558)
        for j in range(2):
            breather(q.moved(z=2.178 + j * 4.19), 1.93, 3.053, BRASS, 8)
        q.box(0, -0.091, 5.0, 1.554, 0.192, 0.113, ICE)
    high.edge(p, roof - 0.183, 0.463, 0.889, BLUE, True)
    cap = Cell(17.752, 1.408, 9.749, 13.933, 2.883, 4)
    cap.band(p, roof + 0.255, 1, 4.09, SLATE, ALLOY, seed=12, pan=True, ribs=True)
    cap.edge(p, roof + 4.214, 0.668, 0.846, BLUE, True)
    cap.slab(p, roof + 4.728, 0.097, 0.945, BRASS)
    cap.parapet(p, roof + 4.81, 0.234, 0.523, PEARL)
    # Curved shield on the vertical service bay rises into a narrow open hoop.
    levels = (
        (7.08, 12.531, 8.22),
        (14.65, 12.334, 8.91),
        (23.8, 12.172, 9.627),
        (29.55, 12.421, 9.768),
        (37.94, 12.69, 8.27),
        (42.91, 13.002, 6.24),
        (45.39, 13.795, 5.09),
        (46.96, 15.016, 4.82),
        (47.71, 16.852, 4.48),
    )
    for sign in (-1, 1):

        def rib(trip, x0, thick, deep):
            z, x, w = trip
            return rect(x + x0, 1.399 + sign * w * 0.5, z, thick, deep, 0.14, 2)

        p.loft([rib(t, 0, 1.334, 1.533) for t in levels], PEARL, True)
        p.loft([rib(t, -0.683, 0.184, 0.864) for t in levels], BRASS)
        p.loft([rib(t, 0.628, 0.498, 0.523) for t in levels], SLATE, True)
        for z, x, w in levels[1:-3]:
            p.box(x + 0.972, 1.399 + sign * w * 0.5, z, 2.169, 1.944, 0.519, BLUE, True, cut=0.184)
    p.box(16.519, 1.398, 47.598, 1.648, 5.65, 0.496, PEARL, True, cut=0.245)
    p.box(16.637, 1.398, 47.91, 1.027, 5.193, 0.218, BRASS)
    p.box(17.862, 1.397, 41.604, 6.303, 6.782, 1.031, SPAR, True, cut=0.88)
    p.drum(17.873, 1.397, 42.41, 2.564, 2.564, 0.998, PEARL, 20, True)
    p.drum(17.873, 1.397, 43.007, 2.126, 2.126, 0.27, BRASS, 20, True)
    p.drum(17.873, 1.397, 43.576, 1.38, 1.38, 0.961, BLUE, 20, True)
    p.drum(17.873, 1.397, 44.173, 1.631, 1.631, 0.311, ALLOY, 20)
    for j in range(14):
        a = j * pi / 7
        p.box(17.873 + 1.016 * cos(a), 1.397 + 1.016 * sin(a), 44.35, 0.219, 0.221, 0.207, SPAR)
    for x, y in ((19.88, -1.31), (19.88, 4.07)):
        p.drum(x, y, 42.42, 0.266, 0.266, 1.68, SPAR, 12, True)
        p.drum(x, y, 44.09, 0.106, 0.106, 3.226, ALLOY, 10)
        p.drum(x, y, 45.709, 0.132, 0.132, 0.206, HONEY, 10)


def hoists(p):
    """Weather heads above the loading court and exposed vertical service hatches."""
    for sign in (-1, 1):
        q = p.moved(2.36, 1.36, FLOOR, yaw=90 * (1 - sign))
        # The inlaid rail track has a plain, continuous centre passage.
        q.box(0, -6.966, 0.011, 10.944, 6.667, 0.046, SLATE, True, cut=0.734)
        for end in (-1, 1):
            x = end * 4.217
            q.box(x, -6.76, 0.052, 0.207, 6.231, 0.053, BRASS, True)
            q.box(x, -8.51, 0.222, 1.335, 2.031, 0.381, SPAR, True, cut=0.167)
            q.box(x, -8.51, 0.448, 1.169, 1.91, 0.127, ALLOY, True, cut=0.134)
            for j in (-1, 1):
                q.drum(x, -8.51 + j * 0.537, 0.654, 0.308, 0.308, 0.336, BLUE, 12, True)
                q.drum(x, -8.51 + j * 0.537, 0.843, 0.366, 0.366, 0.099, BRASS, 12)
            q.beam(
                (end * 7.433, -5.146, 6.19), (end * 5.074, -8.13, 10.886), 0.381, SLATE, 0.401, True
            )
            q.beam((end * 6.893, -6.08, 6.54), (end * 3.695, -8.218, 10.921), 0.153, BRASS, 0.243)
        # A pressure gantry running below the upper trusses.
        q.box(0, -8.029, 11.067, 10.665, 0.638, 0.654, SPAR, True, cut=0.169)
        q.box(0, -8.174, 10.821, 11.235, 0.621, 0.184, ALLOY, True, cut=0.121)
        for x in (-4.061, -2.198, 2.198, 4.061):
            q.box(x, -6.395, 11.188, 0.285, 3.892, 0.423, BLUE, True, cut=0.061)
        q.box(-1.721, -8.184, 10.51, 2.163, 0.991, 0.718, BRASS, True, cut=0.131)
        q.box(-1.721, -8.219, 10.049, 1.368, 0.942, 0.287, SPAR, True, cut=0.104)
        q.box(-1.721, -8.714, 10.51, 1.31, 0.073, 0.181, ICE)
        # Slim wind shields turn to the side of the pilot house, interrupted
        # at the access floor. The fins return into the original sill frame.
        a = p.moved(17.418, 1.39, FLOOR, yaw=90 * (1 - sign))
        for level in (0, 1, 2):
            seat = a.moved(y=-8.866, z=level * 4.1)
            for k in range(5):
                seat.moved(x=sign * (k * 0.369 - 1.778), y=-0.329, yaw=38 * sign).box(
                    0, 0, 1.972, 0.202, 0.816, 3.557, ALLOY if k else BRASS
                )
            seat.box(-0.986 * sign, -0.305, 0.402, 2.569, 0.889, 0.176, PEARL, True, cut=0.046)
        arm = p.moved(18.014, 1.49, 19.46, yaw=90 * (1 - sign)).moved(y=-8.327)
        arm.box(1.58 * sign, -0.277, 8.21, 0.731, 0.785, 16.594, BLUE, True, cut=0.101)
        for y in (-0.22, 0.225):
            arm.drum((1.58 + y) * sign, -0.659, 8.21, 0.094, 0.094, 16.285, BRASS, 8)
        for level in (0, 1, 2, 3):
            q = arm.moved(1.58 * sign, 0, level * 4.197)
            q.box(0, -0.412, 0.163, 1.014, 0.929, 0.449, SPAR, True, cut=0.074)
            q.box(0, -0.868, 0.163, 0.642, 0.096, 0.112, HONEY)


def build(p):
    splice(p, BLUE, BRASS)
    vault(p)
    loft(p)
    pilot(p)
    hoists(p)
