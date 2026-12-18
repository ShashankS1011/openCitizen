"""Open shop knees, counters, turn-through upper studio and sheltered outlook.

The street door faces -Y. The head of the stair turns right at the bridge
into a second doorway facing -X. Both are real apertures. Nothing opaque
or collidable covers a way in, even at the lowest fanlight.
"""

from __future__ import annotations

import math
from .courtcity.fabric import pair, panel, rack, deck, bend
from .stair_court import COURT, GATE, UPPER, ROOM
from .stair_court_rig import STONE, TILE, housing, lamp, tasklight


def ribs(q, w, base, h, side):
    """Bent arches over the clear head, cut from two metals."""
    top = base + h
    half = w * 0.5
    pts = [
        (-half * math.cos(math.pi * i / 14), 0.0, base + h * math.sin(math.pi * i / 14)) for i in range(15)
    ]
    bend(q, pts, 0.096, 0.093, q.timber, along=(0.0, -1.0, 0.0))
    bend(q.moved(y=-0.049), pts, 0.044, 0.052, q.brass, along=(0.0, -1.0, 0.0))
    fin = 2 if side > 0 else 3
    for j in range(-fin, fin + 1):
        t = (j + 0.0) / (fin + 1)
        z = base + h * math.sqrt(1 - t * t)
        q.box(half * t, 0.015, 0.5 * (z + top) + 0.104, 0.04, 0.063, top - z + 0.238, q.timber)
    q.elevation(y=-0.056, z=top + 0.071).drum(0.0, 0.0, 0.0, 0.105, 0.118, 0.082, q.brass, 12)


def doorway(q, c, side, z, upper):
    """Shoulders stop clear of the opening. The longer door sill lies flush."""
    h = 0.78 if upper else 0.938
    w = h * 2.0
    metal = q.brass if c.bath else q.steel
    skin = q.timber if c.bath else q.oxide if side > 0 else q.blue
    depth = 0.214 if upper else 0.334
    lintel = 2.76 if c.bath else 2.601
    for a in pair(q, x=h + 0.042):
        a.box(0.0, 0.0, z * 0.5, 0.194, depth, z, skin, True, cut=0.041)
        a.box(-0.056, -depth * 0.438, 1.303, 0.077, 0.099, 2.587, metal)
        a.box(0.047, -depth * 0.442, 1.462, 0.073, 0.098, 2.198, q.graphite)
        a.box(0.047, -depth * 0.541, 1.531, 0.041, 0.057, 1.522, q.lit if c.bath or side < 0 else q.cyan)
        a.box(0.0, -0.009, 0.23, 0.234, depth + 0.118, 0.496, q.armour, True, cut=0.036)
        a.box(0.0, -0.015, 0.422, 0.237, depth + 0.115, 0.104, metal, cut=0.03)
        a.box(0.0, 0.0, 2.389, 0.217, depth + 0.063, 0.207, q.brass if c.bath else q.weathered)
    q.box(0.0, 0.0, z * 0.5 + lintel * 0.5, w + 0.303, depth, z - lintel, skin, True)
    panel(q, 0.0, -0.047, lintel + 0.23, w + 0.261, 0.568, depth, q.armour, 0.126, True)
    if c.bath:
        ribs(q.moved(y=-depth * 0.471), w + 0.084, 2.352, 0.459, side)
        q.box(0.0, -0.013, 2.972, w + 0.406, depth + 0.163, 0.137, q.timber)
        q.box(0.0, -0.014, 2.993, w + 0.437, depth + 0.169, 0.043, q.brass)
    else:
        # A raised tambour with inset light and a manual stop.
        q.box(0.0, 0.02, lintel - 0.058, w + 0.089, depth, 0.262, q.graphite)
        q.box(0.0, -depth * 0.398, lintel - 0.122, w - 0.038, depth * 0.252, 0.044, q.white)
        for s in (-1, 1):
            a = q.moved(x=(h - 0.116) * s)
            a.beam((s * 0.151, 0.0, lintel - 0.238), (-s * 0.117, 0.0, lintel + 0.078), 0.079, q.steel, 0.119)
        rack(q.moved(y=-depth * 0.5, z=lintel + 0.248), w + 0.123, 0.417, 4, depth=0.086)
    # Smooth hardware recessed in the doorway sole.
    for a in pair(q, x=0.378 * w):
        a.box(0.0, 0.0, -0.009, 0.139, depth + 0.039, 0.043, metal)
        a.box(0.0, 0.0, 0.009, 0.047, depth - 0.008, 0.011, q.graphite)


def sill(q, c, side, h, w, upper):
    """A leaning ledge on the street side and a continuous waist-high guard."""
    r = (1.082 if upper else 0.921) if side > 0 else (1.021 if upper else 1.033)
    skin = q.timber if c.bath else q.weathered if side > 0 else q.blue
    trim = q.brass if c.bath else q.steel
    q.box(0.0, 0.0, 0.5 * r, w, 0.219, r, q.graphite, True)
    q.box(0.0, 0.0, 0.118, w + 0.026, 0.292, 0.214, trim)
    q.box(0.0, -0.009, 0.429 * r, w + 0.031, 0.302, 0.052, trim)
    deck(q, 0.0, 0.0, r - 0.099, w + 0.083, 0.374, 0.102, skin, 0.053, 0.018)
    q.box(0.0, 0.0, r - 0.083, w + 0.028, 0.379, 0.041, trim, True)
    q.box(0.0, 0.197, r - 0.101, w - 0.089, 0.027, 0.021, q.lit if c.bath else q.cyan if upper else q.orange)
    count = (4 if upper else 3) if c.bath else (3 if upper else 2)
    dx = w / count
    for j in range(count):
        a = q.moved(x=(j + 0.5 - 0.5 * count) * dx)
        # Front and back inscriptions are raised profile metal, no lettering.
        for b in (a, a.moved(yaw=180.0)):
            panel(
                b, 0.0, -0.098, 0.509 * r, dx - 0.051, r - 0.307, 0.104, skin if c.bath else q.armour, 0.093
            )
            if c.bath:
                panel(
                    b,
                    0.0,
                    -0.157,
                    0.519 * r,
                    dx - 0.191,
                    r - 0.456,
                    0.033,
                    q.blue if (j + side) % 3 else STONE,
                    0.103,
                )
                b.box(0.0, -0.171, 0.52 * r, dx - 0.386, 0.033, 0.035, trim)
            else:
                b.box(0.0, -0.137, 0.597 * r, dx - 0.27, 0.062, 0.179, q.graphite)
                for k in (-1, 1):
                    b.box(k * 0.352 * dx, -0.156, 0.583 * r, 0.035, 0.031, r - 0.551, trim)
                b.box(0.0, -0.166, 0.602 * r, dx - 0.679, 0.019, 0.054, q.orange if (j + side) % 3 else q.lit)
        if j > 0:
            # Typical posts start behind the brass leading edge.
            t = a.moved(x=-0.5 * dx)
            t.box(0.0, 0.0, 0.5 * h, 0.137, 0.213, h, skin, True, cut=0.042)
            t.box(0.0, -0.106, r * 0.5 + h * 0.5, 0.041, 0.069, h - r, trim)
            t.box(0.0, 0.0, r + 0.047, 0.151, 0.299, 0.157, q.armour)
    # An open serving window. Leave room at the upper lookout to see over.
    z = h - 0.381
    q.box(0.0, 0.0, z + 0.123, w + 0.082, 0.263, 0.528, q.timber if c.bath else q.graphite, True)
    q.box(0.0, 0.0, z - 0.097, w + 0.061, 0.377, 0.109, trim)
    for j in range(count):
        a = q.moved(x=(j + 0.5 - 0.5 * count) * dx)
        if c.bath:
            ribs(a.moved(y=-0.071), dx - 0.029, z - 0.493, 0.243, side)
            for b in pair(a, x=0.5 * dx - 0.183):
                b.box(0.0, 0.0, z - 0.307, 0.034, 0.177, 0.472, q.timber)
                b.box(0.0, 0.0, z - 0.51, 0.057, 0.217, 0.099, q.brass)
        else:
            for a0 in pair(a, x=0.5 * dx - 0.086):
                a0.beam((0.0, 0.0, z - 0.385), (-0.31, 0.0, z - 0.101), 0.071, q.steel, 0.069)
            t = a.moved(z=z + 0.027)
            for k in range(3):
                t.box(0.0, 0.0, k * 0.084, dx - 0.098, 0.311, 0.046, skin)
            if j % 2 == 1:
                tasklight(
                    t.moved(y=0.064, yaw=180.0, z=-0.148),
                    dx - 0.189,
                    q.lit if side < 0 else q.white,
                    q.graphite,
                )
    return r


def street(p, c, side, h):
    """Edge lane, wide street gate and the adjacent service window."""
    q = p.moved(x=GATE, y=2.185)
    doorway(q, c, side, h, False)
    # A solid leaf against the service core, with the mechanism in relief.
    q = p.moved(x=1.786, y=2.154)
    q.box(0.0, 0.0, h * 0.5, 0.829, 0.309, h, p.blue if c.bath else p.oxide, True)
    for j in range(3):
        a = q.moved(z=1.017 + 0.617 * j, y=-0.169)
        if c.bath:
            a.elevation().ring(0.0, 0.0, 0.0, 0.221, 0.187, 0.057, 0.115, p.brass, 14)
            a.elevation().drum(0.0, 0.0, 0.027, 0.139, 0.136, 0.116, p.timber if j != 1 else STONE, 14)
        else:
            housing(a, 0.537, 0.541, 0.093, p.graphite, p.weathered, p.cyan if j == 2 else None)
    q.box(0.0, -0.083, 0.347, 0.618, 0.269, 0.409, p.armour, cut=0.039)
    if not c.bath:
        q.box(0.0, -0.163, 2.876, 0.578, 0.134, 0.042, p.orange)
    # Centre and far end of the show window share support with the loft frame.
    w = 4.559
    u = p.moved(x=6.503, y=2.108)
    z = sill(u, c, side, h, w, False)
    return u.moved(z=z)


def balcony(p, c, side, h):
    # Walk in from the head of the stair with a clear line through the gallery.
    door = p.moved(x=UPPER, y=ROOM, yaw=-90.0)
    doorway(door, c, side, h, True)
    for sign in (-1, 1):
        v = sign * (0.946 if sign > 0 else 1.111)
        w = 0.307 if sign > 0 else 0.61
        door.box(v, 0.0, 0.5 * h, w, 0.213, h, p.timber if c.bath else p.steel, True)
        if sign < 0:
            door.box(v, -0.076, 1.213, 0.331, 0.181, 1.626, p.blue if c.bath else p.graphite, cut=0.062)
            for j in range(3):
                door.box(v, -0.163, 1.323 + j * 0.198, 0.126, 0.033, 0.053, p.brass if c.bath else p.orange)
    u = p.moved(x=5.064, y=2.111)
    z = sill(u, c, side, h, 7.473, True)
    return u.moved(z=z)


def lining(p, c, side, h, upper):
    """The serving wall groups its furniture around three framed bays."""
    wood = p.timber if c.bath else p.weathered
    trim = p.brass if c.bath else p.steel
    color = p.blue if c.bath or side < 0 else p.oxide
    # A header runs full length. The wall lining continues down behind counters.
    p.box(5.023, 4.255, h - 0.399, 7.464, 0.282, 0.626, wood)
    p.box(5.044, 4.139, h - 0.641, 7.456, 0.138, 0.116, trim)
    p.box(5.036, 4.255, 0.187, 7.411, 0.213, 0.301, p.armour)
    n = 4 if c.bath else 3
    pitch = 7.43 / n
    for i in range(n):
        q = p.moved(x=1.336 + (i + 0.5) * pitch)
        a = q.moved(y=4.329)
        skin = STONE if c.bath else p.armour if (side > 0 or upper) else p.hull
        panel(a, 0.0, -0.021, 0.5 * h, pitch - 0.036, h - 0.071, 0.14, skin, 0.172)
        if c.bath:
            for k in range(3):
                a.box(0.0, -0.084, 0.857 + 0.523 * k, pitch - 0.036, 0.047, 0.031, p.timber)
        else:
            a.box(0.0, -0.091, 2.044, pitch - 0.261, 0.044, 0.051, p.steel)
            a.box(0.0, -0.081, 0.483, pitch - 0.453, 0.064, 0.31, p.graphite)
        a.box(0.5 * pitch - 0.047, -0.091, h * 0.5, 0.104, 0.191, h - 0.089, color)
        a.box(0.5 * pitch - 0.041, -0.184, h * 0.5, 0.031, 0.033, h - 0.452, trim)
        # Fluted, two-faced beams at alternate levels.
        q.box(0.0, 3.158, h - 0.213, 0.126, 2.561, 0.493, wood)
        q.box(0.0, 3.111, h - 0.39, 0.142, 2.437, 0.126, trim)
        if i % 2 == 0 or (upper and not c.bath):
            q.box(0.0, 3.134, h - 0.466, 0.047, 1.699, 0.043, p.lit if c.bath or side < 0 else p.white)
        if not c.bath:
            q.beam((0.0, 3.851, h - 0.397), (0.0, 4.283, h - 0.816), 0.135, p.graphite, 0.11)
        if i == 0:
            continue
        a.box(-0.334 * pitch, -0.219, h - 0.412, 0.209 * pitch, 0.056, 0.087, color)
    # Braced end wall with a tall display reveal and a high shelf across it.
    a = p.moved(x=8.772, y=3.188, yaw=-90.0)
    a.box(0.0, -0.061, h * 0.5, 2.151, 0.14, h - 0.05, wood, True)
    panel(a, 0.0, -0.129, 1.581, 1.796, 2.316, 0.089, color, 0.197)
    for s in (-1, 1):
        a.box(s * 0.899, -0.13, 1.423, 0.087, 0.184, 2.581, trim)
    a.box(0.0, -0.136, 0.191, 2.187, 0.229, 0.179, p.armour)
    a.box(0.0, -0.145, 2.701, 2.187, 0.282, 0.197, p.armour)
    tasklight(a.moved(y=-0.169, z=2.54), 1.398, p.lit if c.bath else p.white, trim)
    # Light coves are mounted to the soffit. Recess the luminous face.
    q = p.moved(x=5.019, y=3.291, z=h - 0.196)
    q.box(0.0, 0.0, 0.0, 7.304, 1.621, 0.29, p.graphite if not c.bath else TILE)
    count = 5 if c.bath else 4
    for j in range(count):
        k = q.moved(x=(j + 0.5 - 0.5 * count) * 7.239 / count)
        k.box(0.0, 0.0, -0.141, 7.231 / count - 0.067, 1.571, 0.054, wood)
        k.box(0.0, -0.687, -0.137, 7.237 / count - 0.057, 0.135, 0.134, p.armour)
        k.box(0.0, 0.673, -0.137, 7.237 / count - 0.057, 0.135, 0.134, p.armour)
    if c.bath:
        for k, x in enumerate(((2.917, 7.114) if upper else (3.251, 5.993))):
            lamp(
                p.moved(x, 3.26, h - 0.334),
                min(0.396 if upper else 0.643, h - 2.965),
                0.151 - 0.023 * k,
                p.lit if k != 1 else p.cyan,
            )
    else:
        # A tray carrying insulated services, visible from the alley.
        for j in (0, 1):
            y = 3.823 + j * 0.126
            a = p.moved(y=y, z=h - 0.443)
            a.beam((1.586, 0.0, 0.0), (8.722, 0.0, 0.0), 0.111, p.oxide if j else p.armour, n=7)
            for k in range(5):
                a.box(1.714 + 1.64 * k, 0.0, 0.004, 0.097, 0.176, 0.221, p.steel)


def build(p, c, side):
    name0, name1 = c.services[0 if side > 0 else 1]
    for upper, name in enumerate((name0, name1)):
        z = c.bridge if upper else COURT
        h = 3.316 if upper else c.bridge - 0.193 - COURT
        q = p.moved(z=z)
        ledge = balcony(q, c, side, h) if upper else street(q, c, side, h)
        lining(q, c, side, h, upper)

        if not c.bath:
            from . import stair_court_steel as steel

            steel.furnish(name, q, ledge)
        else:
            from . import stair_court_copper as copper

            copper.furnish(name, q, ledge)
