"""Fitted plant, transfer galleries and the sails on the sheared houses.

Each occupied step has a corresponding architectural member, even where
it cannot be seen from the pavement. Roof details sit on the real slopes
and change with the footprint, never on the neighbour's right of way.
"""

from __future__ import annotations

import math
from . import terraces
from .catalog import PIANO
from .fabric import SOLAR, deck, pair, rack, bend
from .levels import vision, plant, ventbank, beds
from ..harbour.metal import skin, plate
from ..waterfront_mesh import oval


def cooling(p, length, width, skin):
    """A horizontal buffer vessel between two chases. X is its long axis."""
    r = width * 0.337
    h = 0.376 + r
    deck(p, 0.0, 0.0, -0.013, length, width, 0.169, p.armour, 0.117, solid=True)
    half = length * 0.317
    for a in pair(p, x=half):
        a.box(0.0, 0.0, 0.279, 0.293, width * 0.91, 0.374, skin, True, cut=0.071)
        a.box(0.0, 0.0, 0.451, 0.217, width * 0.876, 0.121, p.graphite)
        t = a.section()
        t.ring(0.0, h, 0.0, r + 0.041, r + 0.041, 0.073, 0.146, p.steel, 14)
    tube = p.section(z=h)
    u = 0.383 * length
    tube.drum(0.0, 0.0, 0.0, r, r, 2 * u, p.steel, 14, True)
    for j in (-1.0, 1.0):
        t = p.section(x=u * j, z=h)
        t.drum(0.0, 0.0, 0.0, r + 0.023, r + 0.023, 0.071, p.armour, 12)
        t.drum(0.0, 0.0, 0.071 * j, 0.781 * r, 0.781 * r, 0.092, p.graphite, 12)
        t.drum(0.0, 0.0, 0.133 * j, 0.491 * r, 0.491 * r, 0.119, skin, 10)
    for j in (-1, 1):
        x = length * 0.457 * j
        y = r * 1.126
        p.drum(x, 0.0, h * 0.577, 0.081, 0.081, h * 1.076, p.steel, 10, True)
        p.box(x, 0.0, 0.266, 0.186, width * 0.729, 0.205, p.graphite, cut=0.047)
        p.beam((u * j, 0.0, h), (x, 0.0, h), 0.15, p.steel, n=8)
        p.beam((-half, y * j, h * 0.681), (half, y * j, h * 0.681), 0.067, skin, n=8)
        for t in (-half, half):
            p.box(t, 0.749 * y * j, h * 0.681, 0.112, 0.644 * y, 0.132, p.graphite, cut=0.036)
    p.box(-length * 0.142, -r, h, 0.316 * length, 0.179, 0.354, skin, cut=0.071)
    p.box(-length * 0.142, -r - 0.084, h, 0.197 * length, 0.087, 0.107, p.graphite)
    p.box(-length * 0.19, -r - 0.137, h, 0.077 * length, 0.037, 0.058, p.lit)


def receiver(p):
    """Twin inductors held by a lifting truss, facing over the east terrace."""
    deck(p, 0.0, 0.0, 0.0, 4.411, 10.852, 0.138, p.armour, 0.428, solid=True)
    q = p.moved(z=0.131)
    for x in (-1.71, 1.71):
        q.box(x, 0.0, 0.027, 0.217, 10.346, 0.121, p.steel, True)
    for j in range(5):
        y = 2.01 * (j - 2)
        q.box(0.0, y, 0.028, 3.446, 0.147, 0.137, p.graphite)
        for s in (-1, 1):
            q.box(1.693 * s, y, 0.112, 0.417, 0.336, 0.191, p.orange, cut=0.041)
    for s in (-1.0, 1.0):
        unit = q.moved(y=1.939 * s, z=0.06)
        r = 0.918
        unit.drum(0.0, 0.0, 0.264, 1.179, 1.179, 0.573, p.graphite, 14, True)
        unit.drum(0.0, 0.0, 0.648, r, r, 0.853, p.steel, 14, True)
        unit.drum(0.0, 0.0, 1.081, 1.031, 1.031, 0.157, p.armour, 14, True)
        unit.drum(0.0, 0.0, 1.173, r, r, 0.091, p.black, 14)
        unit.ring(0.0, 0.0, 1.241, r * 0.73, r * 0.73, 0.064, 0.116, p.orange, 14)
        unit.drum(0.0, 0.0, 1.223, 0.184, 0.184, 0.19, p.steel, 10)
        for j in range(8):
            a = unit.moved(yaw=j * 45.0)
            a.beam((0.123, 0.0, 1.266), (0.869, 0.219, 1.226), 0.057, p.steel)
            a.box(0.984, 0.0, 0.648, 0.176, 0.157, 0.822, p.armour)
        for sign in (-1.0, 1.0):
            q0 = unit.moved(x=1.598 * sign)
            q0.box(0.0, 0.0, 0.308, 0.426, 1.142, 0.677, p.steel, True, cut=0.12)
            q0.beam((0.0, 0.0, 0.363), (-0.481 * sign, 0.0, 0.364), 0.247, p.orange, n=10)
        for side in (-1.0, 1.0):
            x = side * 1.659
            a = (x, s * 3.707, 0.0)
            b = (1.18 * side, s * 2.349, 4.23)
            q.beam(a, b, 0.251, p.steel, 0.298, True)
            q.beam((x, s * 0.444, 0.0), b, 0.116, p.armour, 0.167)
            q.box(x, s * 3.61, 0.314, 0.414, 0.512, 0.64, p.graphite, True)
            q.box(x, s * 3.544, 0.51, 0.451, 0.549, 0.111, p.orange)
            q.box(side * 1.171, s * 2.381, 4.241, 0.357, 0.441, 0.462, p.armour, True)
        q.box(0.0, s * 2.374, 4.231, 2.579, 0.285, 0.263, p.graphite, True)
        q.box(0.0, s * 2.419, 4.252, 2.326, 0.277, 0.119, p.orange)
    for side in (-1.0, 1.0):
        x = side * 1.177
        q.box(x, 0.0, 4.31, 0.217, 6.086, 0.329, p.steel, True)
        q.box(x + side * 0.041, 0.0, 4.274, 0.186, 5.894, 0.172, p.orange)
    cart = q.moved(y=-0.854)
    cart.box(0.0, 0.0, 4.487, 2.729, 0.871, 0.376, p.armour, True, cut=0.141)
    cart.box(0.0, 0.0, 4.719, 2.548, 0.616, 0.273, p.orange, True, cut=0.173)
    cart.box(0.0, 0.0, 4.046, 0.846, 0.466, 0.616, p.graphite)
    cart.drum(0.0, 0.0, 3.729, 0.291, 0.291, 0.194, p.steel, 10)
    cart.drum(0.0, 0.0, 3.654, 0.174, 0.174, 0.134, p.lit, 10)
    for sign in (-1.0, 1.0):
        q.box(0.0, sign * 4.652, 0.497, 2.338, 0.852, 1.011, p.armour, True, cut=0.136)
        q.box(0.0, sign * 4.652, 1.029, 2.458, 0.938, 0.151, p.steel, True, cut=0.151)
        q0 = q.moved(y=sign * 5.04, z=0.561, yaw=180 if sign > 0 else 0)
        rack(q0, 1.92, 0.573, 4)


def crossover(p, w, depth, key):
    """A pressurised corridor crossing the slot between two distinct towers."""
    p.box(0.0, 0.0, 1.347, w, depth, 2.786, p.graphite, True, cut=0.127)
    for q in (p, p.moved(yaw=180.0)):
        a = q.moved(y=-depth * 0.5)
        span = w - 0.638
        vision(a, span, 2.733, key, bar=p.armour, floor=0.521, lintel=0.429)
        a.box(0.0, -0.066, 0.231, w - 0.179, 0.267, 0.347, p.steel)
        a.box(0.0, -0.134, 2.543, w - 0.183, 0.411, 0.198, p.armour)
        a.box(0.0, -0.336, 2.52, w - 0.983, 0.086, 0.074, p.lit)
        for r in pair(a, x=w * 0.442):
            r.beam((0.0, 0.015, -0.893), (-0.769, -0.159, 0.077), 0.121, p.steel)
            r.box(0.0, 0.0, -0.09, 0.361, 0.329, 0.282, p.graphite)
    p.box(0.0, 0.0, -0.04, w + 0.164, depth + 0.413, 0.449, p.armour, True, cut=0.176)
    p.box(0.0, 0.0, 2.781, w + 0.176, depth + 0.366, 0.293, p.steel, True, cut=0.228)
    for j in range(4):
        p.box(0.0, (j - 1.5) * 0.223 * depth, 2.971, w - 0.344, 0.185 * depth, 0.097, SOLAR)


def industrial_terraces(p, b):
    """Keep machinery clear of the operating radii of the freight balconies."""
    if b.width == 14:
        z = PIANO + 2 * b.pitch + 0.199
        x = 5.357 if b.secondary else -5.624
        cooling(
            p.moved(x, 0.177, z, 90 if b.secondary else -90),
            2.607,
            1.122,
            p.blue if b.secondary else p.orange,
        )
    elif b.width == 16:
        z = PIANO + 6 * b.pitch + 0.198
        cooling(p.moved(5.889, 0.034, z, 90), 4.78, 1.532, p.orange)
    elif b.width == 22:
        z = PIANO + 5 * b.pitch + 0.198
        # The lift projection is offset towards the front. The pipe rack
        # follows the long exposed edge next to it.
        cooling(p.moved(-8.873, 0.06, z, -90), 6.922, 0.994, p.orange)
    elif b.width == 28:
        receiver(p.moved(10.423, 0.118, PIANO + 3 * b.pitch + 0.196))
    elif b.width == 32:
        z = PIANO + 3 * b.pitch
        cooling(p.moved(-5.21, -8.963, z + 0.196), 8.961, 1.181, p.orange)
        cooling(p.moved(8.616, -8.451, z + 0.196), 6.713, 1.662, p.orange)
        crossover(p.moved(2.493, 0.62, z + 3 * b.pitch), 4.821, 2.701, b.ordinal)


def condenser(p, w, r, h):
    """Tapering turbine suspended above the mechanical floor."""
    top = h - r
    x = -w.w * 0.059
    size = min(w.d * 0.371, w.w * 0.194)
    q = p.moved(x=x, z=r)
    q.drum(0.0, 0.0, 0.417 * top, size * 0.661, size * 0.661, top * 0.739, p.steel, 12, True)
    q.drum(0.0, 0.0, 0.211 * top, size * 0.798, size * 0.798, top * 0.197, p.graphite, 12, True)
    q.ring(0.0, 0.0, 0.761 * top, size * 0.69, size * 0.69, 0.087, 0.186, p.orange, 12)
    for j in range(8):
        f = q.moved(yaw=45 * j)
        f.beam((0.771 * size, 0.0, 0.143), (0.469 * size, 0.0, 0.787 * top), 0.174, p.armour)
        f.beam((0.874 * size, 0.0, 0.146), (0.937 * size, 0.0, 0.611 * top), 0.082, p.orange)
    a = 0.776 * top
    q.loft(
        [
            oval(0.0, 0.0, height * top, v * size, v * size, 14)
            for height, v in ((0.691, 0.576), (0.801, 0.612), (0.947, 0.976))
        ],
        p.armour,
        True,
    )
    q.drum(0.0, 0.0, 0.946 * top, size * 0.871, size * 0.871, 0.269, p.graphite, 14, True)
    q.ring(0.0, 0.0, top - 0.087, size, size, 0.167, 0.174, p.steel, 14, True)
    q.drum(0.0, 0.0, a, 0.132, 0.132, top - a, p.steel, 10)
    for j in range(5):
        t = (j - 2) * 0.337
        q.box(t * size, 0.0, top - 0.068, 0.067, 1.858 * size * math.sqrt(1.0 - t * t), 0.083, p.orange)
    for side in (-1.0, 1.0):
        a = (side * size * 0.631, 0.0, 0.326 * top)
        b = (side * w.w * 0.392, 0.0, 0.076)
        q.beam(a, b, 0.177, p.graphite)
        q.box(b[0], 0.0, 0.137, 0.281, 0.588, 0.311, p.armour)


def twin_stack(p, w, h):
    """A widely spaced V-brace rising above a glazed apartment loggia."""
    from .crest import penthouse

    wall, r = penthouse(p, w, h, True)
    height = h - r - 0.193
    q = p.moved(z=r + 0.164)
    for s in (-1, 1):
        x = 0.316 * w.w * s
        d = 0.496 * wall.d
        a = q.moved(x=x, side=s)
        peak = height - 0.2855 - 0.468 * (s > 0)
        cover = a.section()
        plate(
            cover,
            [(-d, 0.0), (d, 0.0), (0.388 * d, peak), (-0.116 * d, peak + 0.091)],
            -0.147,
            0.147,
            p.armour,
            True,
        )
        a.beam((0.0, d, 0.067), (0.0, 0.388 * d, peak), 0.214, p.hull, 0.343)
        a.beam((0.0, -d, 0.046), (0.0, -0.116 * d, peak), 0.317, p.hull, 0.43)
        a.box(0.0, 0.127 * d, peak + 0.151, 0.468, 0.645 * d, 0.327, p.steel, True, cut=0.116)
        a.box(0.0, 0.127 * d, peak + 0.179, 0.482, 0.411 * d, 0.173, p.cyan)
        a.beam((-0.211 * w.w, 0.0, 0.064), (0.0, 0.0, 0.92 * peak), 0.103, p.brass)
        for y in (-0.231, 0.291):
            a.beam((0.064, d * y, peak - 0.193), (-0.17 * w.w, d * y, 0.17), 0.076, p.steel)
    ventbank(q, wall.w * 0.447, wall.d * 0.726, min(0.731, 0.37 * height))


def beacon(p, w, h):
    """A lightwell under a swept roof of curved, offset collector vanes."""
    from .crest import penthouse

    wall, r = penthouse(p, w, h, False)
    width = w.w * 0.87
    span = w.d * 0.717
    for i in (0, 1):
        sign = (-1.0) ** i
        depth = 0.229 * span
        y = sign * 0.261 * span
        height = h - 0.293 - 0.307 * i
        support = p.moved(y=y)
        x0 = -width * 0.433
        x1 = width * 0.471
        profile = []
        for j in range(10):
            k = j / 9.0
            x = x0 + (x1 - x0) * k
            z = r + 0.165 + (height - r - 0.165) * k**1.521
            profile.append((x, 0.0, z))
        skin(support, [[(x, depth, z), (x, -depth, z)] for x, _, z in profile], 0.139, SOLAR, True)
        for side in (-1.0, 1.0):
            f = support.moved(y=depth * side)
            bend(f, profile, 0.131, 0.159, p.hull, along=(0.0, 1.0, 0.0))
            for index in (3, 6, 8):
                x, _, z = profile[index]
                f.beam((x, 0.0, z), (x * 0.7, -side * 0.227, r + 0.081), 0.121, p.steel)
            f.box(x1 - 0.027, 0.0, height - 0.047, 0.237, 0.197, 0.32, p.steel)
        for j in (3, 6):
            x, _, z = profile[j]
            support.box(x, 0.0, z, 0.117, 2 * depth + 0.119, 0.169, p.armour)
        if i == 0:
            support.box(x1 - 0.094, 0.0, h - 0.196, 0.306, 2.0 * depth + 0.232, 0.392, p.hull, True)
            support.box(x1 + 0.061, 0.0, h - 0.156, 0.073, 2.0 * depth + 0.174, 0.136, p.cyan)
    # Tall enclosure under the root of the overhang.
    span = min(w.w * 0.132, 2.61)
    plant(p.moved(x=w.w * 0.389, z=0.076, yaw=90), w.d * 0.469, span, h * 0.67)


def observatory(p, w, h):
    """An open oculus tipped towards the sun over a narrow lantern room."""
    from .crest import penthouse

    body, r = penthouse(p, w, h, False)
    rise = h - r - 0.07
    x = min(0.387 * body.w, 4.778)
    y = 0.439 * body.d
    rim = p.moved(z=r + 0.101)
    # The elliptical aperture is held by a pair of side wings. The three
    # rings are separated by a recessed, continuous cyan band.
    for side in (-1, 1):
        for i in (-1, 1):
            a = (side * x * 0.638, 0.617 * y * i, 0.0)
            b = (side * x * 0.852, 0.471 * y * i, 0.774 * rise)
            rim.beam(a, b, 0.193, p.steel, 0.176, True)
            rim.beam((0.0, b[1], 0.0), b, 0.157, p.armour)
    rim.drum(0.0, 0.0, rise * 0.288, x * 0.337, y * 0.491, 0.513 * rise, p.armour, 14, True)
    rim.drum(0.0, 0.0, rise * 0.546, x * 0.281, y * 0.311, 0.089, p.cyan, 16)
    lo = 0.628 * rise
    top = rise - 0.031
    rim.ring(0.0, 0.0, lo + 0.128, x, y, 0.132, 0.281, p.steel, 20, True)
    rim.ring(0.0, 0.0, lo + 0.301, x - 0.041, y - 0.069, 0.109, 0.158, p.cyan, 20)
    rim.ring(0.0, 0.0, lo + 0.421, x + 0.063, y + 0.018, 0.191, 0.168, p.hull, 20, True)
    rim.ring(0.0, 0.0, top - 0.069, x * 0.914, y * 0.906, 0.137, 0.138, p.hull, 20, True)
    for j in range(20):
        t = j * 2 * math.pi / 20
        strike = t + 0.123
        a = ((x - 0.061) * math.cos(t), (y - 0.093) * math.sin(t), lo + 0.436)
        b = ((0.914 * x - 0.067) * math.cos(strike), (0.906 * y - 0.068) * math.sin(strike), top - 0.083)
        rim.beam(a, b, 0.086, p.armour, 0.142)


def high_courts(p, b):
    if b.width == 28:
        q = p.moved(-7.471, 0.863, PIANO + 6 * b.pitch + 0.078, -90.0)
        terraces.porch(q, 8.601, 2.102, p.blue, 13)
    if b.width == 32:
        z = PIANO + 3 * b.pitch
        q = p.moved(0.0, 0.0, z + 0.08)
        # Below the upper link the two inset shafts are tapered. Their
        # actual minimum separation at the springing is 3.559 m.
        for y in (-4.317, 3.591):
            plant(q.moved(y=y), 2.137, 1.37, 1.441)
        for x in (-1.087, 1.087):
            beds(q.moved(x=x, yaw=90.0), 3.104, 7 + int(x > 0))
        # Two pairs of diagonal knees carry the overhang of the bridge.
        upper = q.moved(z=7 * b.pitch - 0.08)
        for sign in (-1.0, 1.0):
            for y in (-3.717, 3.717):
                upper.beam((1.927 * sign, y, -4.187), (0.17 * sign, y, -0.147), 0.276, p.steel, 0.391, True)
                upper.beam(
                    (2.111 * sign, y + 0.138, -4.217), (0.136 * sign, y + 0.138, -0.147), 0.083, p.cyan
                )
