"""A shared board game, a warm hearth and the neighbourhood notices."""

from __future__ import annotations

from math import cos, pi, sin, tau

from ..verge.hardware import FOOT, cup

SEAT = 0.455
BOARD_SLOTS = (
    ("seat", (-0.68, 0.49), SEAT, (-0.68, -0.98), -90.0, "perch"),
    ("seat", (0.68, 0.49), SEAT, (0.68, -0.98), 90.0, "perch"),
)
FIRE_SLOTS = (
    ("seat", (-0.72, 0.50), SEAT, (-0.72, -0.98), -90.0, "perch"),
    ("seat", (0.72, 0.50), SEAT, (0.72, -0.98), 90.0, "perch"),
)


def _stool(q, cloth, frame):
    """A turned drum stool with a soft top, worn pale around the foot ring."""
    q.lathe([(FOOT, 0.196), (0.035, 0.203), (0.071, 0.176), (0.225, 0.127), (0.356, 0.158), (0.394, 0.201)],
            frame, 16)
    q.ring(0, 0, 0.052, 0.211, 0.211, 0.021, 0.024, q.brass, 16)
    q.lathe([(0.381, 0.186), (0.401, 0.217), (0.433, 0.216), (SEAT - 0.004, 0.187), (SEAT, 0.09)], cloth, 16)
    q.drum(0, 0, 0.206, 0.197, 0.197, 0.496, -1, 9, True)


def gameboard(m):
    """Two neighbours left a game half played, with their cups at the edge."""
    q = m.moved(y=0.49)
    for x, cloth in ((-0.68, q.wine), (0.68, q.fabric)):
        _stool(q.moved(x), cloth, q.timber)
    q.lathe([(FOOT, 0.214), (0.032, 0.221), (0.058, 0.186), (0.094, 0.071), (0.61, 0.052), (0.671, 0.146)],
            q.graphite, 16)
    q.drum(0, 0, 0.322, 0.104, 0.104, 0.728, -1, 8, True)
    q.box(0, 0, 0.692, 0.71, 0.71, 0.052, q.timber, cut=0.12, segments=3)
    q.rim(0, 0, 0.671, 0.724, 0.724, 0.018, 0.127, 0.043, q.brass, 3)
    q.solid(0, 0, 0.697, 0.71, 0.71, 0.044, cut=0.12)
    # Seven concentric points on a round inlaid field, not an Earth chess board.
    q.drum(0, 0, 0.719, 0.236, 0.236, 0.009, q.slip, 24)
    for r in (0.079, 0.152, 0.224):
        q.ring(0, 0, 0.7225, r, r, 0.006, 0.007, q.brass, 24)
    for i in range(6):
        a = tau * i / 6
        q.beam((0.06 * cos(a), 0.06 * sin(a), 0.7235), (0.226 * cos(a), 0.226 * sin(a), 0.7235),
               0.005, q.brass, 0.004)
    stones = [(0.152, 10, 0), (0.152, 72, 1), (0.152, 131, 0), (0.079, 190, 1), (0.079, 304, 0),
              (0.224, 250, 1), (0.224, 330, 0), (0.224, 42, 1), (0.152, 212, 1)]
    for r, a, side in stones:
        a = a * pi / 180
        g = q.moved(r * cos(a), r * sin(a), 0.722)
        g.lathe([(-0.003, 0.021), (0.008, 0.024), (0.018, 0.019), (0.043 if side else 0.024, 0.007)],
                q.linen if side else q.wine, 8)
    for x, y, tint in ((-0.27, -0.21, q.enamel), (0.265, 0.223, q.enamel)):
        cup(q.moved(x, y, 0.7185, yaw=37), tint)
    # Captured pieces in a shallow dish beside one player.
    dish = q.moved(0.25, -0.236, 0.7185)
    dish.lathe([(-0.002, 0.041), (0.009, 0.064), (0.026, 0.071), (0.024, 0.062), (0.011, 0.046)], q.brass, 12)
    for i in range(4):
        dish.drum(0.021 * cos(i * 1.7), 0.021 * sin(i * 1.7), 0.018, 0.017, 0.017, 0.019, q.linen, 7)


def brazier(m):
    """A ceramic heater ring where people wait out the cool hours."""
    q = m.moved(y=0.50)
    for x, cloth in ((-0.72, q.hide), (0.72, q.indigo)):
        _stool(q.moved(x), cloth, q.graphite)
    q.lathe([(FOOT, 0.243), (0.029, 0.251), (0.061, 0.229), (0.098, 0.136), (0.224, 0.113), (0.309, 0.196),
             (0.438, 0.281), (0.503, 0.293), (0.507, 0.262), (0.448, 0.238), (0.391, 0.151)], q.oxide, 20)
    q.drum(0, 0, 0.411, 0.231, 0.231, 0.028, q.tire, 18)
    for i in range(9):
        a = tau * i / 9 + 0.2
        r = 0.077 + 0.088 * (i % 2)
        g = q.moved(r * cos(a), r * sin(a), 0.421, yaw=53 * i)
        g.taper(0, 0, 0, 0.089, 0.067, 0.021, [(-0.012, 0.01), (0.021, 0), (0.049, 0.017)],
                q.honey if i % 3 else q.tire)
    q.ring(0, 0, 0.497, 0.302, 0.302, 0.031, 0.024, q.brass, 20)
    # Three bent stays carry a kettle ring and a conical draught hood.
    for i in range(3):
        a = tau * i / 3 + 0.5
        c, s = cos(a), sin(a)
        q.cable([(0.285 * c, 0.285 * s, 0.482), (0.311 * c, 0.311 * s, 0.722), (0.248 * c, 0.248 * s, 0.961),
                 (0.104 * c, 0.104 * s, 1.092)], 0.023, q.graphite, 6)
    q.lathe([(1.006, 0.247), (1.031, 0.238), (1.142, 0.088), (1.243, 0.066), (1.261, 0.079), (1.281, 0.047)],
            q.graphite, 18)
    q.ring(0, 0, 1.009, 0.252, 0.252, 0.017, 0.021, q.brass, 18)
    q.drum(0, 0, 0.237, 0.276, 0.276, 0.558, -1, 10, True)
    q.drum(0, 0, 0.873, 0.284, 0.284, 0.79, -1, 8, True)


def notices(m):
    """A covered community board. Slips, swatches and small lit tiles, no lettering."""
    q = m.moved(y=0.27)
    for x in (-0.74, 0.74):
        f = q.moved(x)
        f.taper(0, 0, 0, 0.176, 0.364, 0.049, [(FOOT, 0.0), (0.043, 0.0), (0.069, 0.027)], q.graphite)
        f.box(0, 0, 1.013, 0.071, 0.093, 1.968, q.timber, cut=0.021, segments=2)
        f.beam((0, 0.0, 1.841), (0, -0.19, 2.113), 0.041, q.brass, 0.028)
        f.solid(0, 0, 1.0, 0.12, 0.16, 2.08)
        f.solid(0, 0, 0.018, 0.17, 0.36, 0.1)
    q.box(0, 0.006, 1.341, 1.432, 0.047, 0.984, q.graphite, cut=0.012)
    q.box(0, -0.019, 1.341, 1.371, 0.021, 0.921, q.hide, cut=0.006)
    q.solid(0, 0.0, 1.341, 1.43, 0.07, 0.99)
    slips = [(-0.55, 1.62, 0.17, 0.23, -4, q.linen), (-0.33, 1.66, 0.21, 0.15, 3, q.enamel),
             (-0.37, 1.44, 0.14, 0.19, -2, q.linen), (-0.57, 1.28, 0.19, 0.26, 2, q.enamel),
             (-0.11, 1.58, 0.16, 0.24, 1, q.orange), (0.12, 1.65, 0.19, 0.14, -5, q.linen),
             (-0.21, 1.15, 0.25, 0.17, -1, q.linen), (0.08, 1.38, 0.17, 0.22, 4, q.enamel),
             (0.55, 1.13, 0.17, 0.22, -3, q.linen), (0.09, 1.09, 0.15, 0.19, 6, q.orange)]
    for i, (x, z, w, h, turn, coat) in enumerate(slips):
        f = q.elevation(x, -0.028, z).moved(yaw=turn)
        f.box(0, 0, 0.002 + 0.0014 * (i % 3), w, h, 0.007, coat)
        f.drum(0, h * 0.42, 0.008, 0.011, 0.011, 0.013, q.brass, 6)
        for k in range(3):
            f.box(-w * 0.07 * (k % 2), h * (0.19 - k * 0.17), 0.0062 + 0.0014 * (i % 3), w * (0.68 - 0.14 * k), 0.008,
                  0.003, q.graphite)
    # One slim live tile shows the district's lane map as a few soft lines.
    f = q.elevation(0.47, -0.028, 1.52)
    f.plate(0.341, 0.452, 0.024, q.graphite, 0.031)
    f.box(0, 0, 0.0235, 0.297, 0.403, 0.006, q.tire, cut=0.014)
    for a, b in (((-0.12, -0.15), (-0.03, 0.03)), ((-0.03, 0.03), (-0.05, 0.16)), ((-0.03, 0.03), (0.11, 0.07)),
                 ((0.11, 0.07), (0.09, -0.14)), ((-0.12, -0.15), (0.09, -0.14))):
        f.beam((*a, 0.0265), (*b, 0.0265), 0.008, q.arc, 0.008)
    # Thin curved cover and a ledge with things handed in as lost.
    rings = []
    for i in range(9):
        t = i / 8
        y = 0.16 - 0.41 * t
        z = 2.021 + 0.095 * sin(pi * (0.18 + 0.62 * t))
        rings.append([(-0.836, y, z), (0.836, y, z), (0.836, y, z + 0.021), (-0.836, y, z + 0.021)])
    q.loft(rings, q.timber)
    q.solid(0, -0.045, 2.075, 1.67, 0.41, 0.1)
    q.box(0, -0.058, 0.829, 1.446, 0.166, 0.031, q.timber, cut=0.012)
    q.solid(0, -0.058, 0.829, 1.446, 0.166, 0.031)
    q.box(-0.12, -0.066, 0.861, 0.191, 0.088, 0.036, q.orange, cut=0.026, segments=2)
