"""The party walls and bridge carry the next layer of rooms or street."""

import shapely as geom
from ..harbour.metal import plate
from ..urban_blocks.fabrication import plate as deck
from .plan import FLOOR, PITCH, ROOF, EDGE, START, END, BEARING
from .craft import hand


def floor(q, night):
    plate(q.section(), [(0.0, 0.0), (10.0, 0.0), (10.0, FLOOR), (0.76, FLOOR)], -6.0, 6.0, q.stone, True)
    q.box(0.0, 5.0, ROOF - 0.16, 12.0, 10.0, 0.32, q.slate, True)
    for sign in (-1.0, 1.0):
        q.box(5.88 * sign, 5.0, 5.087, 0.24, 10.0, 10.174, q.slate, True)
        q.box(5.751 * sign, 5.472, 5.091, 0.071, 8.881, 10.153, q.plaster)
    q.box(0.0, 9.875, 5.101, 11.567, 0.25, 10.15, q.slate, True)
    q.box(0.0, 9.76, 5.106, 11.472, 0.124, 10.112, q.plaster)
    outline = geom.box(-5.807, 0.0, 5.807, 9.801)
    well = geom.box(-EDGE, START, EDGE, END + 0.063)
    deck(q, outline.difference(well), PITCH - BEARING, PITCH, q.deck, q.graphite, q.plaster, True)
    # A lower door on the left. The upper door faces the same alley on
    # the right. The deep wall leaves space for blinds and real plant boxes.
    for i in range(2):
        f = q.moved(z=PITCH * i, side=(-1.0 if i else 1.0))
        cladding, joinery, tint, bulb = hand(f, night)
        for x, u, z0, z1 in (
            (-5.821, -4.067, 0.024, 4.94),
            (-1.533, -0.86, 0.018, 4.94),
            (4.882, 5.786, 0.023, 4.937),
            (-4.067, -1.533, 3.482, 4.951),
            (-0.86, 4.882, 0.0, 0.956),
            (-0.86, 4.882, 3.913, 4.938),
        ):
            f.box((x + u) * 0.5, 0.974, (z0 + z1) * 0.5, u - x, 0.249, z1 - z0, cladding, True)
        f.box(0.0, 0.625, 4.697, 11.603, 0.608, 0.438, f.graphite, cut=0.098)
        f.box(0.0, 0.407, 4.641, 11.501, 0.434, 0.243, f.bronze, cut=0.095)
        for j in (-1.0, 1.0):
            f.box(j * 5.637, 0.624, 2.353, 0.287, 0.89, 4.667, f.tire, cut=0.049)
            f.box(j * 5.528, 0.307, 2.411, 0.186, 0.281, 4.216, tint, cut=0.041)
        for j in range(9):
            x = (j - 4) * 1.218
            f.box(x, 0.464, 4.872, 1.202, 0.821, 0.322, f.slate, cut=0.039)
            f.box(x, 0.086, 4.887, 1.036, 0.106, 0.114, f.graphite, cut=0.033)
            f.box(x, 0.033, 4.873, 0.631, 0.026, 0.039, f.brass)
        # Permanent interior wall base. Two metal reveals enter the window.
        for side in (-1.0, 1.0):
            f.box(side * 5.704, 5.468, 0.121, 0.093, 8.621, 0.232, joinery)
            f.box(side * 5.666, 5.524, 0.187, 0.046, 8.484, 0.039, f.brass)
        f.box(0.0, 9.677, 0.159, 11.398, 0.132, 0.281, joinery)
        f.box(0.0, 9.612, 0.213, 11.36, 0.034, 0.041, f.brass)


def piers(m, night):
    cladding, joinery, tint, _ = hand(m, night)
    for side in (-1.0, 1.0):
        for y in (3.424, 7.958):
            f = m.moved(2.094 * side, y)
            f.box(0.0, 0.0, 5.093, 0.262, 0.297, 10.177, m.tire, cut=0.059)
            f.box(0.027 * side, 0.0, 5.102, 0.298, 0.241, 10.147, joinery, cut=0.031)
            f.solid(0.0, 0.0, 5.086, 0.326, 0.312, 10.137, cut=0.047)
            for z in (FLOOR, PITCH):
                p = f.moved(z=z)
                p.box(0.0, 0.0, 0.196, 0.378, 0.448, 0.419, m.slate, cut=0.061)
                p.box(0.0, 0.0, 0.412, 0.309, 0.341, 0.119, m.bronze, cut=0.033)
                q = p.moved(z=4.843).pitched(180.0)
                q.taper(
                    0.0, 0.0, 0.0, 0.547, 0.592, 0.051, [(0.0, 0.0), (0.157, 0.0), (0.388, 0.101)], m.slate
                )
                p.box(0.0, 0.0, 4.479, 0.368, 0.401, 0.083, m.bronze, cut=0.034)
                p.box(0.0, 0.0, 3.527, 0.319, 0.308, 0.146, tint, cut=0.028)
                p.box(0.0, -0.139, 2.062, 0.082, 0.059, 2.803, cladding, cut=0.026)
                p.box(0.0, -0.161, 2.529, 0.026, 0.037, 1.714, m.brass)
        # Counter-braced ceiling ribs. No downstand across the headroom
        # between the stair turn and the bridge overhead.
        for z in (4.942, 10.166):
            for y in (3.421, 7.962):
                p = m.moved(side * 3.974, y, z)
                p.box(0.0, 0.0, -0.114, 3.58, 0.299, 0.251, m.slate)
                p.box(0.0, 0.0, -0.209, 3.55, 0.351, 0.087, m.bronze)
                p.box(0.0, 0.0, -0.269, 2.891, 0.194, 0.062, joinery)
                p.beam((-1.842 * side, 0.0, -0.852), (-0.949 * side, 0.0, -0.119), 0.163, m.slate, 0.141)
            p = m.moved(side * 2.11, 5.676, z)
            p.box(0.0, 0.0, -0.092, 0.242, 4.499, 0.217, m.graphite)
            p.box(0.0, 0.0, -0.186, 0.294, 4.473, 0.071, m.bronze)
            p.beam((0.0, -1.274, -0.088), (0.0, -2.238, -0.938), 0.128, m.slate)
    for h in (4.934, 10.171):
        f = m.moved(0.0, 1.519, h)
        f.box(0.0, 0.0, -0.061, 11.579, 0.236, 0.173, m.slate)
        f.box(0.0, 0.0, -0.171, 11.578, 0.294, 0.062, m.bronze)
        for x in range(-4, 5):
            f.box(x * 1.256, 0.0, -0.176, 0.173, 0.326, 0.148, m.graphite, cut=0.034)
    # The lower ceiling plates actually return into the short side of
    # the upper slab. Two parallel strips remain clear over the stair foot.
    for side in (-1.0, 1.0):
        for z in (4.946, 10.168):
            p = m.moved(4.993 * side, 5.645, z)
            p.box(0.0, 0.0, -0.067, 0.51, 8.144, 0.141, m.tire)
            for i in range(6):
                q = p.moved(y=(i - 2.5) * 1.322)
                q.box(0.0, 0.0, -0.112, 0.547, 1.276, 0.166, m.slate, cut=0.041)
                q.box(0.0, 0.0, -0.181, 0.359, 1.123, 0.051, m.graphite)
                q.box(0.0, -0.411, -0.207, 0.213, 0.107, 0.044, m.brass)


def build(m, night):
    floor(m, night)
    piers(m, night)
