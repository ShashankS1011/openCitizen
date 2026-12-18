"""Conservatory courts and the smaller sail lofts of the old waterfront.

A low, outward-opening living room is interleaved with sheltered upper
gardens. There is always a service stair against a less public elevation.
Larger versions split the upper storeys above a common ground structure.
"""

from __future__ import annotations

import math

from .catalog import PIANO
from . import terraces
from .fabric import CLAY, CLOTH, SOLAR, STONE, turn, pair, bend
from .levels import Block, split, vision, loggia, beds, louver, ventbank
from ..harbour.metal import skin


# Number of floors, then setbacks from the lot line and chamfer radius.
PROFILES = {
    "cove_08": ((3, 0.66, 0.82, 1.55, 0.637, 0.77), (2, 1.771, 0.804, 1.409, 1.11, 0.861)),
    "cove_10": ((3, 1.425, 0.62, 1.878, 0.615, 1.13), (1, 1.609, 0.816, 2.806, 0.73, 0.85)),
    "cove_14": (
        (2, 0.66, 0.679, 1.58, 0.68, 0.915),
        (3, 1.077, 1.553, 1.388, 0.85, 1.031),
        (1, 2.611, 1.668, 1.69, 1.097, 0.988),
    ),
    "cove_16": ((4, 0.716, 1.562, 1.844, 0.828, 1.281), (3, 0.82, 3.294, 1.447, 1.953, 1.565)),
    "cove_20": ((3, 1.49, 0.69, 1.384, 1.719, 0.955), (2, 2.958, 0.828, 1.732, 0.809, 0.815)),
    "cove_22": (
        (4, 1.682, 1.352, 1.964, 0.677, 1.612),
        (3, 1.333, 3.665, 2.022, 2.612, 1.904),
        (1, 2.288, 6.532, 3.0, 2.634, 1.783),
    ),
    "cove_28": (
        (3, 1.0, 1.583, 1.348, 1.586, 1.694),
        (4, 3.144, 1.611, 2.174, 1.968, 2.56),
        (2, 4.961, 1.082, 2.749, 2.116, 2.171),
        (2, 8.114, 1.423, 4.889, 2.576, 2.097),
    ),
    "cove_32": ((3, 0.76, 0.768, 1.612, 1.771, 1.487), (7, 1.642, 1.653, 1.972, 1.692, 2.126)),
    "keel_08": ((2, 0.723, 0.746, 1.296, 0.74, 0.944), (2, 0.816, 1.487, 1.582, 0.727, 1.044)),
    "keel_10": (
        (2, 0.723, 0.6, 1.806, 1.541, 1.017),
        (3, 0.742, 0.874, 0.939, 1.671, 1.347),
        (1, 1.253, 2.664, 1.136, 1.728, 1.027),
    ),
    "keel_14": ((2, 1.723, 0.713, 1.541, 0.711, 0.788), (2, 2.306, 1.248, 1.382, 0.778, 0.926)),
}


def portico(p, height, side, span, skin, accent, sail):
    """Corner casings, light grooves and the occasional rain leader."""
    if span < 1.362 or side in (1, 3) and not sail:
        p.box(0.0, -0.085, height * 0.5, span + 0.066, 0.217, height + 0.043, skin)
        x = 0.169 * span if side % 2 == 0 else -0.114 * span
        p.box(x, -0.124, height * 0.5, 0.204, 0.298, height + 0.18, accent)
        p.box(
            x,
            -0.256,
            height * 0.513,
            0.107,
            0.092,
            height * 0.689,
            p.lit if side == 1 and not sail else p.brass,
        )
        if span > 1.424:
            p.box(-0.251 * span, -0.172, height * 0.5, 0.176, 0.149, height - 0.075, p.hull)
        if side == 3:
            for z in (1.132, height - 1.133):
                p.box(0.0, -0.171, z, span * 0.846, 0.146, 0.131, p.steel)
    else:
        for x in (-0.5 * span, 0.5 * span):
            p.box(x, -0.058, 0.5 * height, 0.154, 0.217, height, p.brass)


def elevation(p, b, wall, first, count, side, seed):
    sail = b.secondary
    skin = CLAY if sail else p.hull
    accent = p.timber if sail else p.brass
    volume = p.moved(z=PIANO + first * b.pitch)
    q, span = wall.face(volume, side)
    m, rise = wall.mitre(volume, side)
    outset = wall.length(p, side)
    height = count * b.pitch
    portico(m, height, side, rise, skin, accent, sail)
    rhythm = 2.722 if sail else 3.891
    cells = split(span, rhythm, seed + side * 4)
    # Place shared timber or alloy jambs before setting the individual bays.
    for x, w in cells[:-1]:
        q.box(x + 0.5 * w, -0.091, height * 0.5, 0.193, 0.298, height + 0.038, accent)
    for x in (-0.5 * span, 0.5 * span):
        q.box(x, -0.087, 0.5 * height, 0.117, 0.202, height + 0.022, skin)
    porch = side in (0, 3) or (side == 2 and b.width >= 20)
    for j in range(count):
        lo = j * b.pitch
        k = seed + side * 17 + first + j
        frame = q.moved(z=lo)
        if rise >= 1.362 and (side % 2 == 0 or sail):
            vision(m.moved(z=lo), rise - 0.034, b.pitch, k + 24, bar=p.brass, slim=True)
        select = (k // 2 + first) % len(cells)
        for num, (x, w) in enumerate(cells):
            tag = k * 31 + num * 13
            f = frame.moved(x=x)
            services = side in (2, 3) and num == len(cells) - 1 and (j + seed) % 4 == 0
            veranda = (
                porch
                and outset > 1.226
                and w >= 1.99
                and (num == select or num == select - 2 or num == select + 3)
                and (j + side + seed) % 3 != 1
            )
            if services:
                louver(f, w, b.pitch, accent, 5)
            else:
                vision(
                    f,
                    w,
                    b.pitch,
                    tag,
                    floor=0.744 if not sail else 0.87,
                    bar=accent,
                    slim=side % 2 == 1,
                    door=veranda,
                )
            if veranda:
                width = w - 0.157
                r = min(outset - 0.157, 1.769)
                loggia(
                    f,
                    width,
                    r,
                    skin,
                    cut=0.359,
                    seed=tag,
                    green=(tag % 2 == 0 or j == 0),
                    lamp=(j + side) % 2 == 0,
                    fillet=True,
                )
            elif not services and w > 1.589:
                extent = 0.275 if not sail else 0.413
                f.box(0.0, -0.169, b.pitch - 0.393, w - 0.104, extent, 0.092, skin)
                if tag % 4 == 0:
                    f.box(0.0, -extent * 0.5 - 0.149, b.pitch - 0.428, w * 0.614, 0.119, 0.073, p.timber)
                if not sail and tag % 5 == 2:
                    f.box(0.0, -0.105, 0.409, w - 0.188, 0.127, 0.299, STONE)
            if sail and not veranda and tag % 6 < 2 and w >= 1.86 and not services:
                # Fabric rain shades on a pair of real steel knees.
                r = min(w - 0.251, 3.76)
                f.beam(
                    (-0.43 * r, -0.224, b.pitch - 0.35), (0.43 * r, -0.224, b.pitch - 0.35), 0.11, p.armour
                )
                reach = min(0.818, outset - 0.109)
                for a in pair(f, x=0.433 * r):
                    a.beam((0.0, -0.072, b.pitch - 1.218), (0.0, -reach, b.pitch - 0.789), 0.047, p.brass)
                tilt = math.degrees(math.atan2(0.47, reach - 0.171))
                g = turn(f, 0.0, -0.5 * (reach + 0.171), b.pitch - 0.578, tilt)
                g.box(0.0, 0.0, 0.0, r, math.hypot(0.47, reach - 0.171) + 0.083, 0.064, CLOTH)
                g.box(0.0, -0.5 * math.hypot(0.47, reach - 0.171), -0.029, r + 0.029, 0.062, 0.132, p.brass)


def quarter(p, b, w, first, count, seed):
    low = PIANO + first * b.pitch
    high = low + count * b.pitch
    sail = b.secondary
    head = CLAY if sail else p.hull
    w.shell(p, low - 0.011, high - 0.042)
    for j in range(count + 1):
        z = low + j * b.pitch
        crown = j == count
        r = 0.348 if crown else 0.276
        lip = 0.396 if crown else 0.238
        # A brighter outer edge follows the chamfer, even round the back.
        w.slab(p, z - 0.036, r, lip, head, solid=crown)
        w.slab(p, z - 0.153, r + 0.041, 0.048, p.brass)
        if not crown:
            w.slab(p, z + 0.223, 0.136, 0.362, p.timber if sail else STONE)
        else:
            w.slab(p, z + 0.108, r - 0.066, 0.154, p.armour, True)
    for i in range(4):
        elevation(p, b, w, first, count, i, seed)


def atrium(p, b, w, z, h, seed):
    """Curved upper reading room with a solar lantern on sprung ribs."""
    centre = (w.w - max(4.0, w.w * 0.673)) * 0.388 * (-1) ** seed
    d = min(w.d - 0.748, max(2.861, w.d * 0.563))
    sw = min(w.w - 0.621, max(3.95, w.w * 0.674))
    a = Block(centre, 0.014, sw, d, min(0.949, d * 0.227))
    q = w.place(p, z)
    rise = min(3.316, h * 0.618)
    a.shell(q, 0.107, rise, p.armour)
    for i in range(4):
        m, span = a.face(q, i)
        for j, (u, v) in enumerate(split(span, 4.333, seed + i)):
            f = m.moved(x=u)
            if i == 1:
                louver(f, v, rise, p.brass, 4)
                continue
            vision(f, v, rise, i + 27 * j + seed, floor=0.374, lintel=0.318, bar=p.brass)
        m.box(0.0, -0.123, 0.413, span + 0.11, 0.356, 0.132, p.hull)
        m.box(0.0, -0.141, rise - 0.117, span + 0.215, 0.437, 0.136, p.brass)
    a.slab(q, rise + 0.105, 0.296, 0.317, p.hull, True)
    a.slab(q, rise + 0.184, 0.331, 0.076, p.brass)
    # A veined glasshouse roof. Sweep cross-sections from front to rear.
    # The central rib and the roof proxy share their true highest point.
    u = a.place(q, rise + 0.194)
    crown = h - rise - 0.194
    span = sw - 0.381
    length = d - 0.254
    front = length * 0.5
    path = [
        (math.cos(math.pi * (1 - j / 8.0)) * front, 0.018 + (crown - 0.117) * math.sin(math.pi * j / 8.0))
        for j in range(9)
    ]
    for k in range(len(path) - 1):
        y0, z0 = path[k]
        y1, z1 = path[k + 1]
        roof = [(x, y, z) for y, z in ((y0, z0), (y1, z1)) for x in (-span * 0.5, span * 0.5)]
        u.face([roof[i] for i in (0, 1, 3, 2)], SOLAR, True)
    for x in (-span * 0.5, span * 0.5):
        group = [(x, y, z) for y, z in path]
        u.face(group[::-1] if x > 0.0 else group, p.blue, True)
        for y, z in path[1:-1:2]:
            u.beam((x, 0.0, 0.0), (x, y, z), 0.068, p.steel)
    n = max(2, round(span / 1.754))
    for j in range(n + 1):
        x = (j / n - 0.5) * span
        bend(u, [(x, y, z) for y, z in path], 0.136, 0.187, p.brass, along=(1.0, 0.0, 0.0))
    u.box(0.0, 0.0, crown - 0.071, span + 0.056, 0.233, 0.142, p.hull, True, cut=0.058)
    if w.w > 8.53:
        gap = (w.w - sw) * 0.5 + abs(centre)
        if gap > 1.769:
            r = q.moved(x=(w.w * 0.5 - gap * 0.5) * (-1) ** (seed + 1), y=0.109, z=0.183, yaw=90.0)
            ventbank(r, min(d, 3.487), gap - 0.674, 1.211, seed)
    spare = 0.5 * (w.d - d)
    if spare > 2.692:
        for sign in (-1, 1):
            terraces.porch(
                q.moved(x=centre, y=sign * (w.d + d) * 0.25, z=0.177, yaw=180 if sign == 1 else 0),
                sw - 0.591,
                spare - 1.147,
                p.armour,
                seed + sign,
                shade=sign > 0,
            )


def sailroom(p, b, w, z, h):
    """A canted, open sun array over an occupiable roof terrace."""
    q = w.place(p, z)
    stand = 0.61 * w.w
    shift = -w.w * 0.126
    wall = Block(shift, 0.088, stand, w.d * 0.559, 0.367)
    rise = h * 0.497
    wall.shell(q, 0.093, rise, p.timber)
    for i in range(4):
        f, span = wall.face(q, i)
        for j, (x, dx) in enumerate(split(span, 3.788, b.ordinal + i)):
            if i in (1, 2):
                louver(f.moved(x=x), dx, rise, p.brass, 4)
            else:
                vision(f.moved(x=x), dx, rise, j + i + 17, floor=0.363, lintel=0.286, bar=p.steel)
    wall.slab(q, rise + 0.092, 0.233, 0.224, CLAY, True)
    # Three corners are tucked lower than the leeward ear. Centre ripple
    # tightens the two short edges to a curved bronze nose.
    width = w.w + 0.164
    depth = w.d - 0.274

    def peak(x, y):
        return rise + 0.259 + (h - rise - 0.581) * (0.56 * x + 0.44 * y) + 0.081 * math.sin(math.pi * x)

    points = []
    for j in range(4):
        y = j / 3.0
        strip = [((k / 6.0 - 0.5) * width, (y - 0.5) * depth, peak(k / 6.0, y)) for k in range(7)]
        points.append(strip)
    skin(q, points, 0.126, SOLAR)
    for k in (0, 2, 4, 6):
        rib = [row[k] for row in points]
        bend(q, rib, 0.128, 0.117, p.brass, along=(1.0, 0.0, 0.0))
        if k in (0, 6):
            for x, y, top in (rib[0], rib[-1]):
                q.beam((x * 0.884, y * 0.886, 0.115), (x, y, top), 0.124, p.steel, solid=True)
    q.box(width * 0.5, depth * 0.5, h - 0.231, 0.177, 0.15, 0.462, p.lit, True)
    for row in (points[0], points[-1]):
        bend(q, row, 0.107, 0.18, CLAY, along=(0.0, 1.0, 0.0))
    wall.rim(q, rise + 0.188, 0.123, 0.119, 0.086, p.brass)
    if b.width == 10:
        bed = q.moved(x=w.w * 0.342, y=0.019, z=0.186, yaw=90.0)
        beds(bed, w.d - 0.821, 14, terra=True)
        for j in range(3):
            bed.box((j - 1) * 0.461, 0.334, 0.372, 0.382, 0.211, 0.791, p.steel)
    for a in pair(q, x=width * 0.357, y=-depth * 0.437):
        a.box(0.0, 0.0, 0.421, 0.337, 0.338, 0.579, p.brass, cut=0.087)


def build(p, b):
    if b.low:
        from . import yards

        return yards.build(p, b)
    tiers = PROFILES[b.id[5:]]
    first = 0
    podium = Block.setbacks(b, *tiers[0][1:])
    for j, (n, left, right, front, rear, cut) in enumerate(tiers):
        layer = Block.setbacks(b, left, right, front, rear, cut)
        if b.width == 32 and j:
            # Two separate towers, looking out over a roof garden between them.
            first_top = first
            for s in (-1, 1):
                a = Block(x=7.992 * s, y=1.543 * s, w=11.693, d=11.437 if s < 0 else 14.23, cut=1.839)
                height = n if s > 0 else 4
                quarter(p, b, a, first_top, height, b.ordinal + j + (s > 0))
                top = PIANO + b.pitch * (first_top + height)
                terraces.toe(p, a, top + 0.186, b.design)
                if s > 0:
                    atrium(p, b, a, top, b.height - b.roof, b.ordinal + j)
                else:
                    terraces.orb(p, b, a, top, 4.491)
            terraces.toe(p, podium, PIANO + first_top * b.pitch + 0.182, b.design)
            terraces.bridgegarden(p, PIANO + first_top * b.pitch)
        else:
            quarter(p, b, layer, first, n, j + b.ordinal)
        first += n
    if first != b.floors - 1:
        raise ValueError(b.id)
    if b.width == 32:
        return
    terraces.toe(p, layer, b.roof + 0.182, b.design)
    if b.secondary:
        if b.width == 14:
            terraces.lean_to(p, b, layer, b.roof, b.height - b.roof)
        else:
            sailroom(p, b, layer, b.roof, b.height - b.roof)
    elif b.width in (10, 16, 22):
        terraces.orb(p, b, layer, b.roof, b.height - b.roof)
    else:
        atrium(p, b, layer, b.roof, b.height - b.roof, b.ordinal)
