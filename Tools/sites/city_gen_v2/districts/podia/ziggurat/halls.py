"""Four through rooms sit between the exchange and the covered perimeter."""

from __future__ import annotations

import shapely as s

from ....urban_blocks.fabrication import plate
from ....windward import panes
from ...crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    COPPER,
    DARK,
    HONEY,
    ICE,
    INK,
    IRON,
    PEARL,
    SLATE,
    SPAR,
)
from .stones import IVORY, JADE, LOW, ROOM, WALK, WOOD

X = 38.5
HALF = 25.5
COATS = (PEARL, WOOD, BLUE, SLATE)
BANDS = (BRASS, COPPER, ALLOY, BRASS)
LAMPS = (IVORY, HONEY, JADE, ICE)


def lintel(q, program):
    """Opposing hall entrances. First 4.7 m of each aperture are clear."""
    trim, coat = BANDS[program], COATS[program]
    q.box(0.0, 0.595, 9.256, 21.27, 1.274, 3.432, coat, True)
    q.box(0.0, -0.088, 8.021, 19.82, 0.461, 0.426, trim, True)
    q.box(0.0, -0.336, 7.992, 10.9, 0.092, 0.136, LAMPS[program])
    for sign in (-1.0, 1.0):
        p = q.moved(side=sign)
        p.box(8.29, 0.594, 3.968, 4.68, 1.28, 7.566, SPAR, True)
        p.box(6.155, 0.162, 3.949, 0.925, 1.684, 7.927, coat, True, cut=0.262)
        p.box(6.162, -0.702, 3.744, 0.256, 0.139, 6.166, trim)
        p.box(6.162, -0.777, 4.253, 0.114, 0.053, 4.263, LAMPS[program])
        panes.window(p, 8.436, -0.181, 4.067, 3.273, 5.739, program * 4 + int(sign > 0.0), 1)
        p.box(8.486, -0.127, 1.01, 4.403, 0.664, 1.515, coat, True, cut=0.182)
        p.box(8.486, -0.347, 1.856, 4.457, 0.949, 0.236, trim, True, cut=0.101)
        p.beam((6.114, -0.089, 5.85), (4.225, -0.089, 7.828), 0.557, trim, depth=0.561, solid=True)
        for z in (2.41, 6.17):
            p.box(8.32, -0.305, z, 3.693, 0.346, 0.135, ALLOY)
    # Each program has a different number and colour of hollow light fins.
    pitch = 1.543
    for j in range(program + 2):
        x = (j - 0.5 * (program + 1)) * pitch
        q.box(x, -0.091, 9.443, 0.866, 0.44, 1.683, DARK, cut=0.116)
        q.box(x, -0.332, 9.371, 0.441, 0.109, 1.207, LAMPS[program])


def facade(q, width, program, *, display=False, spans=()):
    """Alternating closed archives and recessed galleries between rooms."""
    facing = COATS[program]
    trim = BANDS[program]
    q.box(0.0, -0.014, WALK + 0.432, width + 0.081, 0.652, 0.972, IRON, True)
    q.box(0.0, -0.301, WALK + 1.08, width + 0.083, 0.533, 0.266, trim)
    q.box(0.0, -0.08, 10.074, width + 0.021, 1.012, 1.374, SPAR, True)
    if not spans:
        count = max(1, round(width / 5.731))
        spans = [(width / count, display)] * count
    edge = -width * 0.5
    for i, (pitch, glazed) in enumerate(spans):
        p = q.moved(edge + 0.5 * pitch)
        edge += pitch
        if glazed:
            p.box(0.0, -0.204, 5.36, pitch - 0.103, 0.521, 7.805, INK)
            panes.window(
                p,
                0.0,
                -0.494,
                5.35,
                pitch - 0.342,
                6.889,
                (7 * program + 3 * i) % 16,
                2 if i % 2 else 0,
            )
            p.box(0.0, -0.446, 1.79, pitch - 0.121, 0.717, 0.461, facing, True)
            for z in (2.19, 7.71):
                p.box(0.0, -0.521, z, pitch - 0.081, 0.296, 0.162, trim)
        else:
            p.box(0.0, -0.138, 5.16, pitch - 0.191, 0.571, 8.051, facing, True, cut=0.167)
            for k in range(4):
                u = (k - 1.5) * pitch * 0.171
                # Laminated ribs step down over a recessed soffit.
                p.box(
                    u,
                    -0.509,
                    5.363 + 0.237 * (k % 3),
                    0.37,
                    0.409,
                    6.98 - 0.483 * (k % 3),
                    trim if (i + k) % 5 else SPAR,
                    cut=0.111,
                )
        p.box(-pitch * 0.5, -0.277, 5.483, 0.291, 0.824, 9.691, SLATE, True)
    q.box(width * 0.5, -0.28, 5.579, 0.312, 0.837, 9.559, SLATE, True)
    q.box(0.0, -0.663, 9.147, width, 1.463, 0.381, trim, True)
    for sign in (-1.0, 1.0):
        q.box(width * 0.246 * sign, -0.721, 8.919, width * 0.372, 0.337, 0.143, LAMPS[program])


def canopy(m, program):
    """An interrupted train of roof panels runs from lobby to street."""
    coat, trim, lamp = COATS[program], BANDS[program], LAMPS[program]
    for i in range(-3, 4):
        x = i * 6.942
        m.box(x, 0.0, 10.662, 6.754, 20.225, 0.714, DARK, True, cut=0.727)
        m.box(x, 0.0, 10.172, 5.696, 12.717, 0.374, coat, cut=1.61)
        for side in (1.0, -1.0):
            m.box(x, side * 5.119, 9.955, 4.271, 0.646, 0.203, BRASS, cut=0.169)
            m.box(x, side * 5.119, 9.812, 3.854, 0.345, 0.09, lamp)
        for k in range(4):
            y = (k - 1.5) * 1.476
            m.box(x, y, 9.953, 5.211, 0.423, 0.211, trim, cut=0.136)
        # Vents run in a real recess above both sides of the public room.
        for sign in (-1, 1):
            m.box(x, 7.93 * sign, 10.161, 5.59, 2.421, 0.448, SLATE, cut=0.216)
            m.box(x, 7.93 * sign, 9.908, 4.982, 1.821, 0.14, INK, cut=0.295)
    for side in (1.0, -1.0):
        for i in (-3, -1, 1, 3):
            x = i * 6.648
            m.box(x, side * 9.82, 5.394, 0.673, 1.58, 10.218, SPAR, True, cut=0.123)
            m.beam(
                (x, side * 9.869, 7.365),
                (x, side * 7.745, 9.952),
                0.426,
                trim,
                depth=0.467,
                solid=True,
            )
            m.box(x, side * 9.012, 4.626, 0.214, 0.185, 6.856, trim)
            m.box(x, side * 8.899, 5.418, 0.09, 0.117, 4.64, lamp)


def room(q, program):
    # Each wing follows the two real diagonal clearances. One turns
    # around the public atrium. The other leaves a continuous promenade
    # inside the old inclined foundation instead of a blind corner.
    for poly in (
        [(13.0, -64.0), (44.0, -64.0), (63.5, -44.5), (13.0, -44.5)],
        [(13.0, -23.5), (64.0, -23.5), (64.0, -13.0), (25.0, -13.0), (13.0, -21.963)],
    ):
        plate(q, s.Polygon(poly), WALK - 0.036, LOW + 0.072, SLATE, SPAR, SLATE, True)
    facade(q.moved(28.5, -64.0), 31.0, program, display=True)
    facade(q.moved(53.75, -54.25, yaw=45.0), 27.571, program)
    # Leave metal piers at the feet of the transverse arches.
    facade(
        q.moved(44.5, -13.0, yaw=180.0),
        39.0,
        program,
        spans=(
            (3.0, False),
            (5.0, True),
            (5.0, True),
            (2.8, False),
            (6.2, True),
            (6.2, True),
            (6.2, True),
            (4.6, False),
        ),
    )
    facade(q.moved(19.0, -17.4815, yaw=-143.246), 14.982, program)
    facade(q.moved(13.0, -54.25, yaw=-90.0), 19.5, program)
    facade(q.moved(64.0, -18.25, yaw=90.0), 10.47, program)
    for x, angle in ((13.0, -90.0), (64.0, 90.0)):
        lintel(q.moved(x, -ROOM, yaw=angle), program)
    m = q.moved(X, -ROOM)
    canopy(m, program)
    return m
