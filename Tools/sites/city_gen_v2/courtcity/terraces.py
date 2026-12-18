"""Rooftop courts, planted awnings and wind instruments.

Setbacks are measured from the actual roof, not the outer lot. Profiles
return to a continuous curb before the next shift of structure. A shaded
gallery and the retained edge of the floor can both be seen from flight.
"""

from __future__ import annotations

import math
from .fabric import SOLAR, CLAY, deck, edge, rail, bend, pair, panel
from .levels import Block, vision, beds, louver, plant
from ..waterfront_mesh import oval
from ..homes.forms import fern


def toe(p, block, z, style):
    """Shallow upstands follow the true chamfer, with raised scuppers."""
    coat = p.armour if style == "forge" else p.steel if style == "crest" else p.hull
    r = 0.257
    block.rim(p, z - 0.02, r, 0.173, 0.196, coat, True)
    block.rim(p, z + 0.112, r + 0.013, 0.167, 0.066, p.graphite)
    for i in range(4):
        f, span = block.face(p, i, z)
        n = max(1, round(span / 3.567))
        size = (span - 0.106) / n
        for j in range(n):
            q = f.moved(x=(j + 0.5 - 0.5 * n) * size)
            q.box(0.0, -0.102, 0.122, size - 0.031, 0.377, 0.133, coat, cut=0.029)
            q.box(0.0, -0.113, 0.096, 0.186, 0.516, 0.22, p.armour)
            if (j + 2 * i) % 3 == 1:
                q.box(0.0, -0.323, 0.194, 0.105, 0.069, 0.058, p.lit)


def perimeter(p, w, d, slot):
    """Fitted cap with metal pins over a raised-bed shell."""
    p.box(0.0, 0.0, 0.297, w, d, 0.63, p.hull, True, cut=0.264, segments=2)
    p.box(0.0, 0.0, 0.561, w + 0.071, d + 0.067, 0.131, slot, cut=0.252, segments=2)
    p.box(0.0, 0.0, 0.608, w - 0.156, d - 0.144, 0.044, p.graphite, cut=0.219)
    for side in (-1.0, 1.0):
        x = 0.5 * (w - 0.394) * side
        p.box(x, 0.0, 0.316, 0.091, d + 0.138, 0.62, p.brass)


def planting(p, w, d, seed):
    perimeter(p, w, d, p.armour)
    n = max(2, round(w / 0.811))
    for j in range(n):
        h = 0.852 + 0.38 * math.cos(2.398 * j + seed)
        x = ((j + 0.5) / n - 0.5) * (w - 0.37)
        fern(p, x, 0.16 * math.sin(2.0 * j), h, j + seed, p.hull, base=0.42)


def porch(p, length, width, accent, seed, *, shade=True):
    """Perimeter walk under a bi-level louver canopy.

    x runs along the parapet. Front edge is towards -Y. Everything
    including the projecting blade remains inside the given rectangle.
    """
    q = p
    q.box(0.0, 0.0, 0.007, length, width, 0.078, p.timber if shade else p.armour, True, cut=0.166)
    n = max(2, math.ceil(length / 3.761))
    dx = (length - 0.421) / n
    front = width * 0.5 - 0.172
    for j in range(n + 1):
        x = (j - n * 0.5) * dx
        q.box(x, 0.0, 0.06, 0.066, width - 0.161, 0.059, p.steel)
        if shade:
            q.box(x, -front, 1.347, 0.116, 0.139, 2.673, p.steel, True)
            q.box(x, front, 1.454, 0.116, 0.139, 2.891, p.steel, True)
            q.beam((x, -front, 2.641), (x, front, 2.891), 0.114, p.brass, 0.179)
            q.beam((x, -front, 2.198), (x, -0.291 * front, 2.719), 0.071, p.brass)
    rail(q.moved(y=-front, z=0.057), length - 0.346, 1.096, warm=True)
    if shade:
        for k in range(7):
            t = (k + 0.5) / 7.0 - 0.5
            q.box(
                0.0,
                t * (width - 0.227),
                2.783 + 0.288 * t,
                length - 0.11,
                (width - 0.323) / 8.75,
                0.141,
                accent if k in (0, 6) else p.hull,
            )
        q.box(0.0, -0.41 * width, 2.585, length * 0.711, 0.097, 0.067, p.lit)
    if width > 1.942:
        for j in range(n):
            x = (j + 0.5 - n * 0.5) * dx
            r = q.moved(x=x)
            if j % 2 == seed % 2:
                planting(r.moved(y=width * 0.5 - 0.82, z=0.039), dx - 0.35, 1.093, j + seed)
            else:
                deck(r, 0.0, 0.18, 0.281, dx - 0.584, 0.609, 0.243, p.hull, 0.191, solid=True)
                for a in pair(r, x=0.29 * dx, y=0.18):
                    a.box(0.0, 0.0, 0.186, 0.117, 0.443, 0.341, p.steel, True)
    else:
        beds(q.moved(y=-front + 0.234, z=0.04), length - 0.882, seed)


def orb(p, b, w, z, h):
    """A faceted astronomical pavilion with sheltered observation deck."""
    q = w.place(p, z)
    radius = min(w.d * 0.418, w.w * 0.316, 3.811)
    x0 = (w.w * 0.5 - radius - 0.226) * (-1 if b.width in (10, 22, 32) else 1)
    room = q.moved(x=x0)
    rise = min(3.501, h * 0.554)
    sides = 12 if radius > 2.371 else 10
    points = oval(0.0, 0.0, 0.0, radius, radius, sides)
    room.drum(0.0, 0.0, (rise + 0.097) * 0.5, radius, radius, rise - 0.097, p.graphite, sides, True)
    for i in range(sides):
        face, span = edge(room, points[i - 1], points[i])
        if i % 6 == 3:
            louver(face, span, rise, p.brass, 4)
        else:
            vision(face, span, rise, 17 * i + b.ordinal, bar=p.brass, floor=0.381, lintel=0.317)
    room.drum(0.0, 0.0, 0.282, radius + 0.15, radius + 0.15, 0.293, p.hull, sides, True)
    room.drum(0.0, 0.0, rise, radius + 0.239, radius + 0.239, 0.267, p.hull, sides, True)
    room.ring(0.0, 0.0, rise - 0.093, radius + 0.284, radius + 0.284, 0.103, 0.069, p.brass, sides)
    cap = room.moved(z=rise + 0.086)
    height = h - rise - 0.413
    hvals = (0.0, 0.247, 0.517, 0.734, 0.864, 0.941)
    rvals = (0.976, 0.942, 0.851, 0.674, 0.486, 0.25)
    rings = [
        oval(0.0, 0.0, level * height, radius * frac, radius * frac, sides)
        for level, frac in zip(hvals, rvals)
    ]
    cap.loft(rings, SOLAR, True)
    for i in range(sides):
        a = 2.0 * math.pi * i / sides
        bend(
            cap,
            [circle[i] for circle in rings],
            0.086,
            0.144,
            p.brass,
            along=(-math.sin(a), math.cos(a), 0.0),
        )
    cap.ring(0.0, 0.0, height * 0.518, radius * 0.881, radius * 0.881, 0.079, 0.082, p.hull, sides)
    room.drum(0.0, 0.0, h - 0.398, 0.294 * radius, 0.294 * radius, 0.344, p.armour, sides, True)
    room.drum(0.0, 0.0, h - 0.161, 0.227 * radius, 0.227 * radius, 0.186, p.lit, sides)
    # Radial mullions continue through the lantern to the cap so its
    # collision shell is supported by metal rather than its emissive lens.
    for i in range(0, sides, 2):
        t = i * 2 * math.pi / sides
        room.box(
            0.226 * radius * math.cos(t),
            0.226 * radius * math.sin(t),
            h - 0.161,
            0.053,
            0.053,
            0.201,
            p.brass,
        )
    room.drum(0.0, 0.0, h - 0.052, 0.243 * radius, 0.243 * radius, 0.104, p.hull, sides, True)
    # The table always faces out to the side that has a longer setback.
    span = w.w * 0.5 + abs(x0) - radius
    away = -1 if x0 > 0 else 1
    if span > 2.783:
        apron = q.moved(x=away * (w.w * 0.5 - span * 0.5), z=0.184, yaw=-90.0 * away)
        porch(
            apron, w.d - 2.016 * min(w.cut, 0.213 * w.d), span - 0.731, p.brass, b.ordinal, shade=span > 4.88
        )
    if w.d > radius * 2 + 3.842:
        room_width = min(w.w * 0.52, 2 * radius)
        y = w.d * 0.5 - (0.5 * w.d - radius) * 0.5
        plant(q.moved(x=x0, y=y, z=0.175), room_width, 0.975, 1.435)
        porch(
            q.moved(x=x0, y=-y, z=0.179),
            room_width - 0.37,
            (0.5 * w.d - radius) - 0.319,
            p.armour,
            7,
            shade=False,
        )


def lean_to(p, b, w, z, h):
    """A stepped collector, well away from the standing seam on each side."""
    q = w.place(p, z)
    width = min(w.w * 0.441, 5.6)
    d = min(w.d * 0.7, 3.711)
    x = (w.w - width) * -0.39
    body = Block(x, 0.023, width, d, 0.381)
    rise = 0.598 * h
    body.shell(q, 0.137, rise, p.graphite)
    body.slab(q, rise, 0.154, 0.297, CLAY, True)
    body.slab(q, 0.378, 0.116, 0.158, p.hull)
    for i in range(4):
        f, span = body.face(q, i)
        if i == 3:
            louver(f, span, rise, p.brass, 5)
        else:
            vision(f, span, rise, 7 + i * 5, floor=0.509, lintel=0.293, bar=p.brass)
    reserve = w.w * 0.5 - x - width * 0.5
    f = q.moved(x=w.w * 0.5 - reserve * 0.5, z=0.178)
    porch(f, reserve - 0.667, w.d - 0.382, CLAY, 13)
    # One raking solar panel above each roof saw-tooth. Their edges
    # are pressed over dark return plates to provide wind protection.
    roof = body.place(q)
    for i in (0, 1):
        x = (i - 0.5) * 0.479 * width
        t = h - 0.269 - 0.389 * i
        a = (x - width * 0.211, 0.0, rise + 0.127)
        c = (x + width * 0.177, 0.0, t)
        roof.beam(a, c, d * 0.897, SOLAR, 0.137, True)
        for s in (-1, 1):
            y = d * 0.443 * s
            roof.beam((a[0], y, a[2]), (c[0], y, t), 0.087, p.brass, 0.238)
            roof.box(c[0] - 0.017, y, (rise + t) * 0.5, 0.104, 0.116, t - rise, p.steel)
        roof.box(c[0], 0.0, t + 0.118, width * 0.061, d * 0.977, 0.302, CLAY, True)
    roof.box(-width * 0.063, 0.0, h - 0.312, 0.056, d * 0.661, 0.072, p.lit)


def lift(p, span, height, seed, skin):
    """Copper screw-jacks and a two-part weather shutter form a stair head."""
    p.box(0.0, 0.0, 0.5 * height, span, 1.673, height, skin, True, cut=0.26)
    p.box(0.0, 0.0, height - 0.156, span + 0.228, 1.771, 0.198, p.armour, cut=0.221)
    panel(p, 0.0, -0.821, 1.215, min(1.63, span - 0.383), 2.391, 0.138, p.graphite, 0.201)
    for q in pair(p):
        panel(q, 0.353, -0.917, 1.176, 0.667, 2.129, 0.093, p.steel, 0.091)
        q.box(0.077, -0.962, 0.991, 0.037, 0.046, 0.416, p.brass)
    p.box(0.0, -0.87, 2.371, 0.984, 0.162, 0.073, p.lit)


def parasol(p, r, material):
    """Six-point tension fabric. Its centre ferrule seats on a bronze mast."""
    h = 2.711
    p.drum(0.0, 0.0, 0.092, 0.217, 0.217, 0.189, p.steel, 10, True)
    p.drum(0.0, 0.0, 1.517, 0.05, 0.05, 3.022, p.brass, 10, True)
    p.drum(0.0, 0.0, h + 0.263, 0.066, 0.066, 0.201, p.armour, 10)
    for j in range(6):
        q = p.moved(yaw=60.0 * j)
        a = (0.0, 0.0, h + 0.278)
        c = (r * 0.866, -r * 0.5, h - 0.046)
        d = (r * 0.866, r * 0.5, h - 0.046)
        f = (r * 0.773, 0.0, h - 0.173)
        for tri in ((a, c, f), (a, f, d)):
            q.face(tri, material)
            q.face(tri[::-1], p.hull)
        q.beam(a, c, 0.044, p.brass)
        q.beam((0.0, 0.0, h - 0.163), (0.653 * r, 0.376 * r, h + 0.056), 0.041, p.armour)


def bridgegarden(p, z):
    # Sky court between the two light wells in Cove 32.
    q = p.moved(z=z + 0.177)
    for j in (-1, 1):
        planting(q.moved(y=7.731 * j), 2.791, 1.183, 28 + j)
    for j in (-1, 1):
        t = q.moved(x=0.344 * j, y=4.367 * j)
        parasol(t, 1.179, p.blue)
        t.drum(0.0, 0.0, 0.778, 0.574, 0.574, 0.116, p.timber, 14, True)
        for side in (-1, 1):
            t.drum(0.0, 0.898 * side, 0.248, 0.274, 0.274, 0.511, p.hull, 10, True)
    for i in range(4):
        p.box(0.0, (i - 1.5) * 0.716, z + 0.22, 3.389, 0.566, 0.089, p.timber)
