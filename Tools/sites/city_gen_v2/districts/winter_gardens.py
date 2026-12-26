"""Public winter gardens cut into the service volumes of the hillside arcade.

The ordinary tenant solver leaves solid service volumes behind its shops.
A recess consumes only verified unleased material. It shares the arcade's
existing structural floor and roof and retains both sides of the entrance.
Coordinates of the two surveyed outlines are in horizontal site metres.
"""
from __future__ import annotations

from copy import copy
from dataclasses import dataclass
from math import ceil, dist

import shapely as s

from ..urban_blocks.fabrication import at, clean, edges
from ..urban_blocks.plans import CLEAR, union


@dataclass(frozen=True)
class Recess:
    mouth: tuple[float, float]
    width: float
    opening: float
    outline: tuple[tuple[float, float], ...]
    plants: tuple[tuple[float, float], ...]


GARDENS = {
    738: (
        Recess(
            (-140.57, 1626.14), 4.0, 2.82,
            ((-142.52, 1623.53), (-146.40, 1623.53), (-148.51, 1624.75),
             (-149.23, 1629.16), (-150.17, 1630.02), (-154.45, 1630.02),
             (-155.80, 1628.76), (-155.80, 1615.95), (-154.95, 1614.95),
             (-143.91, 1614.95), (-142.35, 1616.15), (-142.35, 1619.16),
             (-140.48, 1619.16), (-139.16, 1620.48), (-139.16, 1623.53)),
            ((-145.125, 1618.875), (-152.125, 1627.125)),
        ),
        Recess(
            (-119.59, 1724.562), 4.426, 2.78,
            ((-121.24, 1726.97), (-118.08, 1727.11), (-117.83, 1728.20),
             (-117.83, 1732.94), (-120.86, 1733.68), (-122.94, 1733.30),
             (-123.32, 1732.85), (-123.32, 1729.39), (-122.92, 1728.52)),
            ((-120.25, 1730.50),),
        ),
    ),
}


def cut(town, garden):
    """Return the exact wall and void without changing the tenant layout."""
    frame = town.basis
    walls = [
        (i, axis, length) for i, (axis, length) in enumerate(town.exposed[0])
        if abs(length - garden.width) < 0.01 and dist(frame.xy(axis.x, axis.y), garden.mouth) < 0.01
    ]
    if len(walls) != 1:
        raise ValueError(f"Expected one unleased garden entrance at {garden.mouth}")
    index, door, width = walls[0]
    half = garden.opening / 2.
    room = clean(frame.local_geometry(s.Polygon(garden.outline)))
    chamber = union([room, door.box(-half, -.24, half, 3.40)])
    frontage = door.box(-half - .002, -.25, half + .002, .003)
    support = town.footings[0]
    if (chamber.geom_type != "Polygon" or not chamber.is_valid or
            not support.covers(chamber.difference(frontage))):
        raise ValueError(f"Garden would intersect a lease at {garden.mouth}")
    return index, door, width, chamber


def open_rooms(town):
    """Prepare only the shell emitter. Keep lease, route and street inputs intact."""
    specs = GARDENS.get(town.bid, ())
    if not specs:
        return town, ()
    result = copy(town)
    result.footings = town.footings.copy()
    result.exposed = dict(town.exposed)
    result.exposed[0] = list(town.exposed[0])
    rooms = []
    for garden in specs:
        index, door, width, void = cut(result, garden)
        # The original indices seed every other panel along the block.
        result.exposed[0][index] = (door, 0.)
        result.footings[0] = clean(result.footings[0].difference(void))
        rooms.append((garden, door, width, void))
    return result, tuple(rooms)


def _arch(f, width, gap):
    """Bronze pressure collar and a pair of curved grow-light conduits."""
    from math import cos, pi, sin

    jamb = (width - gap) * .5
    half = gap / 2.
    f.box(0., -.045, 3.94, width, .26, .76, f.slate, True)
    f.box(0., -.119, 4.14, width + .008, .19, .24, f.graphite)
    f.box(0., -.204, 4.01, width - .07, .09, .043, f.brass)
    f.box(0., -.156, 3.78, gap + .18, .154, .255, f.black)
    f.box(0., -.239, 3.79, gap - .12, .031, .045, f.jade)
    f.box(0., -.241, 3.708, gap - .27, .025, .019, f.bronze)
    for side in (-1, 1):
        p = f.moved(side * (half + jamb * .5))
        p.box(0., -.06, 1.8, jamb, .238, 3.6, p.graphite, True)
        p.box(0., -.179, 1.93, jamb - .094, .088, 3.355, p.bronze, cut=.03)
        p.box(0., -.219, 1.91, jamb - .196, .094, 2.994, p.blue, cut=.027)
        p.box(0., -.266, 1.81, .058, .079, 2.54, p.black)
        p.box(0., -.302, 1.83, .028, .027, 2.34, p.warm)
        for z in (.21, 3.47):
            p.box(0., -.132, z, jamb - .033, .342, .341, p.slate, cut=.037)
            p.box(0., -.196, z + .04, jamb - .009, .257, .035, p.brass)
        rail = p.moved(-side * jamb * .5, .15)
        rail.box(0., 0., 1.48, .168, .38, 2.97, p.slate, True)
        rail.box(-side * .083, 0., 1.57, .053, .13, 2.7, p.bronze)
        rail.box(-side * .104, 0., 1.53, .025, .034, 2.57, p.jade)
    # A curved soffit bridges the structural jambs above capsule height.
    def points(y, inset):
        radius = .71 - inset
        for side in (-1, 1):
            angles = range(9) if side < 0 else reversed(range(9))
            for k in angles:
                a = k * pi / 16.
                yield (side * (half - .71 + radius * cos(a)), y, 2.80 + radius * sin(a))

    rim = list(points(-.183, .048))
    for p, q in zip(rim, rim[1:]):
        left = (p[0], p[1], 3.571)
        right = (q[0], q[1], 3.571)
        f.loft([[left, right, q, p], [(u, .306, v) for u, _, v in (left, right, q, p)]],
               f.armour, True)
    for y, size, material in ((-.182, .092, f.bronze), (-.065, .036, f.warm),
                              (.194, .046, f.jade), (.302, .092, f.bronze)):
        f.cable(list(points(y, .055)), size, material, n=6)


def _lining(m, wall, length, phase):
    """Enamel lamellae are fixed against the inside of the cut service wall."""
    if length < .285:
        return
    p = at(m, wall)
    p.box(0., .021, .197, length - .044, .089, .395, p.graphite)
    p.box(0., .065, .314, length - .067, .047, .036, p.brass)
    p.box(0., .022, 4.053, length - .035, .097, .53, p.bronze)
    p.box(0., .071, 3.838, length - .061, .036, .07, p.tire)
    n = max(1, ceil(length / 2.12))
    pitch = length / n
    for j in range(n):
        t = j + phase
        q = p.moved((j - (n - 1) * .5) * pitch)
        q.box(0., .022, 2.081, pitch - .062, .055, 3.358, q.enamel if t % 4 else q.blue)
        if pitch < .62:
            continue
        q.box(pitch * .5 - .055, .034, 2.11, .094, .099, 3.46, q.slate)
        q.box(pitch * .5 - .055, .084, 2.06, .044, .027, 2.85, q.brass)
        if t % 4 == 2:
            q.box(0., .052, 1.933, pitch - .33, .047, 2.519, q.graphite)
            for k in range(5):
                q.box((k - 2) * (pitch - .49) / 5., .078, 1.9, .034, .031,
                      2.27 - abs(k - 2) * .24, q.jade if k == 2 else q.bronze)
        else:
            q.box(0., .064, 3.748, pitch - .187, .089, .168, q.armour)
            q.box(0., .079, 3.658, pitch - .315, .053, .026, q.warm)
    if length > .8:
        # A flush grate collects runoff on the garden side of the boot rail.
        p.box(0., .169, .003, length - .37, .185, .011, p.tire)
        p.box(0., .156, .009, length - .48, .084, .008, p.bronze)


def _iris(m):
    """Shallow grow reflector. Keep the tallest tree tip clear of the shell."""
    from math import cos, sin, tau

    m.drum(0., 0., CLEAR - .006, 1.994, 1.994, .016, m.bronze, 32)
    m.ring(0., 0., CLEAR - .018, 1.957, 1.957, .083, .011, m.warm, 32)
    m.ring(0., 0., CLEAR - .018, .709, .709, .112, .011, m.jade, 24)
    m.drum(0., 0., CLEAR - .019, .464, .464, .015, m.warm, 24)
    def tip(radius, angle):
        return (radius * cos(angle), radius * sin(angle), CLEAR - .016)
    for k in range(16):
        angle = k * tau / 16
        pts = [tip(.795, angle), tip(1.454, angle + .192), tip(1.824, angle + .19),
               tip(1.393, angle + .047)]
        m.face(pts, m.enamel if k % 4 else m.warm)


def dress(m, town, rooms):
    for spec, door, width, void in rooms:
        _arch(at(m, door), width, spec.opening)
        # Stop the lining at the façade. The last short edge across the
        # mouth belongs to the negative space of the opening.
        for index, (wall, length) in enumerate(edges(void)):
            relative = door.local_geometry(wall.line(-length / 2., 0., length / 2., 0.))
            start, end = relative.coords
            if max(start[1], end[1]) < 0. and max(abs(start[0]), abs(end[0])) <= spec.opening / 2. + .002:
                continue
            _lining(m, wall, length, index)
        for x, y in spec.plants:
            p = town.basis.local_geometry(s.Point(x, y))
            _iris(m.moved(p.x, p.y))
