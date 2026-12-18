"""Cantilevered maisons. Each storey group follows a common diagonal.

The lift stack changes direction across the mechanical floor. Every pane,
screen and connecting balcony follows the same sheared frame. Floors stay
horizontal and the shadow gap at the change of direction is structural.
"""

from __future__ import annotations


from .catalog import PIANO
from . import ridges, terraces
from .fabric import SOLAR, Part, pair, bend
from .levels import Block, vision, split, loggia, louver, ventbank, plant
from ..harbour.metal import plate


# Storeys, base setbacks, lower mitre, top shift relative to that base.
PROFILES = {
    "crest_08": (
        (4, 1.42, 0.641, 1.667, 0.599, 0.771, -0.727, -0.529),
        (2, 0.71, 1.56, 1.278, 0.886, 0.926, 0.722, 0.213),
    ),
    "crest_10": (
        (2, 1.527, 0.722, 1.981, 0.677, 1.231, -0.828, -0.739),
        (4, 0.62, 1.853, 1.413, 1.184, 1.261, 1.087, 0.274),
    ),
    "crest_14": (
        (3, 0.648, 2.411, 1.464, 0.653, 0.624, 1.594, -0.458),
        (2, 2.677, 0.74, 0.826, 1.258, 0.966, -1.648, 0.582),
    ),
    "crest_16": (
        (3, 0.724, 2.016, 2.161, 1.041, 1.301, 1.027, -0.954),
        (2, 4.599, 0.677, 1.359, 1.514, 1.427, -0.771, 0.685),
    ),
    "crest_20": (
        (2, 1.397, 1.044, 1.559, 0.977, 1.163, -0.57, -0.49),
        (3, 4.102, 0.743, 1.744, 1.213, 0.953, -2.223, -0.731),
        (2, 2.166, 3.156, 1.177, 1.879, 1.443, 1.278, 0.477),
    ),
    "crest_22": (
        (3, 1.661, 0.934, 1.953, 1.411, 1.441, -0.519, 0.492),
        (5, 1.217, 4.366, 3.094, 1.144, 1.872, 2.171, -1.746),
        (2, 3.666, 2.736, 1.411, 3.062, 1.267, 0.981, 0.879),
    ),
    "crest_28": (
        (3, 1.163, 1.612, 2.327, 0.748, 1.973, 0.736, -1.137),
        (3, 3.742, 2.332, 1.544, 2.719, 2.154, 1.169, 1.519),
        (2, 10.024, 2.061, 2.43, 1.711, 1.855, -1.376, -0.673),
    ),
    "crest_32": ((3, 1.824, 0.661, 2.15, 1.359, 1.334, -0.919, -0.922),),
    "delta_08": (
        (3, 0.631, 1.911, 1.452, 0.704, 0.849, 1.153, -0.651),
        (2, 1.328, 0.672, 0.781, 1.341, 0.879, -0.626, 0.37),
    ),
    "delta_10": (
        (2, 1.227, 0.76, 1.827, 0.721, 0.976, -0.419, -0.698),
        (2, 0.706, 1.789, 1.087, 1.553, 1.207, 1.111, 0.677),
    ),
    "delta_14": (
        (3, 0.721, 3.084, 1.691, 0.737, 0.992, 1.971, -0.692),
        (2, 3.319, 0.893, 0.855, 1.202, 0.754, -1.576, 0.546),
        (2, 2.367, 3.657, 1.209, 0.973, 0.818, 1.269, -0.202),
    ),
}


def cant(p, offset, h, dx, dy):
    return Part(p.mesh, lambda x, y, z: p.pt(x + z * dx / h, y + z * dy / h, offset + z), p.flip)


def detail(p, w, h, trim):
    """A folded edge of glass and ceramic under pressure caps."""
    x = w * 0.306
    p.box(0.0, -0.067, 0.5 * h, w + 0.046, 0.178, h + 0.027, p.graphite)
    p.box(-x, -0.132, 0.5 * h, w * 0.326, 0.313, h + 0.056, trim)
    p.box(-x, -0.261, 0.537 * h, w * 0.149, 0.127, h * 0.817, p.cyan)
    p.box(x, -0.091, 0.5 * h, w * 0.352, 0.19, h, p.hull)
    for z in (0.214, h - 0.211):
        p.box(-0.161 * w, -0.179, z, w * 0.623, 0.412, 0.214, p.steel, cut=0.068)


def shades(p, w, h, side, delta):
    """The opaque core hides the ends of the paired light scoops."""
    count = max(1, round(w / 1.889))
    for j in range(count):
        x = ((j + 0.5) / count - 0.5) * w
        q = p.moved(x=x)
        sliver = 0.127 * side
        points = [
            (-sliver, 0.0, -0.163),
            (-sliver, -0.22, 0.07),
            (0.0, -0.363, 0.441),
            (0.0, -0.359, h - 0.616),
            (sliver, -0.231, h - 0.124),
            (sliver, 0.0, h + 0.021),
        ]
        bend(q, points, 0.132, 0.226, p.hull, along=(1.0, 0.0, 0.0))
        if j % 2 == 1 or delta:
            q.box(0.0, -0.194, 0.511 * h, 0.047, 0.392, 0.691 * h, p.steel)


def wall(p, b, v, i, height, n, reach, seed):
    delta = b.secondary
    trim = p.blue if delta else p.armour
    pitch = b.pitch
    q, u = v.face(p, i)
    t, cut = v.mitre(p, i)
    angle = i in (1, 3) or delta and i == 0
    if angle or cut < 1.01:
        detail(t, cut, height, trim)
    else:
        for k in range(n):
            vision(t.moved(z=k * pitch), cut, pitch, k + seed, bar=p.steel, slim=True)
        for r in pair(t, x=cut * 0.429):
            r.box(0.0, -0.166, height * 0.5, 0.157, 0.369, height, p.hull)
    # A glazed stair or corner gallery is the one full-height opening.
    cells = split(u, 3.281 if delta else 4.541, seed)
    tower = seed % len(cells)
    projecting = reach > 1.22 and (i == 0 or (i == 2 and reach > 1.68))
    for j, (x, w) in enumerate(cells):
        f = q.moved(x=x)
        f.box(w * 0.5 - 0.05, -0.146, height * 0.5, 0.181, 0.368, height + 0.059, trim)
        for k in range(n):
            code = seed * 5 + 13 * j + 3 * k
            r = f.moved(z=k * pitch)
            if i == 2 and j == 0 and (k + seed) % 3 == 2:
                louver(r, w, pitch, trim, 6)
                continue
            door = projecting and j == tower and (k + seed) % 2 == 0
            high = j == tower and (not door or i == 1)
            vision(
                r,
                w,
                pitch,
                code,
                bar=p.steel if delta else p.hull,
                floor=0.344 if high else 0.823,
                door=door,
                lintel=0.446,
                slim=not high,
            )
            if door:
                loggia(
                    r,
                    w - 0.176,
                    min(reach - 0.137, 1.668),
                    trim,
                    seed=code,
                    green=not delta and code % 2 == 0,
                    lamp=True,
                )
            elif not high:
                r.box(0.0, -0.051, 0.492, w - 0.104, 0.268, 0.566, p.hull if not delta else p.armour)
                if code % 3 == 0:
                    r.box(0.0, -0.171, 0.424, w - 0.372, 0.097, 0.077, trim)
            if k > 0 or high:
                r.box(0.0, -0.093, 0.086, w - 0.036, 0.258, 0.214, p.graphite if delta else p.hull)
        if not projecting and j == tower and i != 2:
            shades(f, w, height, (-1) ** i, delta)
        elif delta or i == 2:
            for k in range(1, n + 1):
                r = f.moved(z=k * pitch)
                r.box(0.0, -0.133, -0.421, w, 0.404, 0.166, p.hull)
                if k % 2:
                    r.box(w * 0.12, -0.321, -0.396, w * 0.566, 0.126, 0.063, p.cyan)
    q.box(-u * 0.5 + 0.048, -0.167, height * 0.5, 0.159, 0.381, height + 0.053, trim)
    if i == 1:
        # A full-height return, clad in heat shields behind a copper chase.
        for s in (-1, 1):
            x = (u * 0.5 - 0.142) * s
            q.box(x, -0.242, height * 0.5, 0.167, 0.398, height + 0.081, p.hull)
    if delta:
        # The flashing climbs between the two first bays at each projecting end.
        if i == 0 or i == 2:
            q.box(0.0, -0.177, 0.269, u + 0.224, 0.531, 0.304, trim)
    elif i % 2 == 0:
        for k in range(1, n):
            q.box(0.0, -0.157, k * pitch - 0.264, u + 0.182, 0.449, 0.101, p.brass)


def segment(p, b, v, z, n, shift_x, shift_y, seed):
    h = n * b.pitch
    body = cant(p, z, h, shift_x, shift_y)
    v.shell(body, -0.017, h - 0.04)
    up = Block(v.x + shift_x, v.y + shift_y, v.w, v.d, v.cut)
    v.slab(p, z - 0.039, 0.382, 0.481, p.graphite, True)
    v.slab(p, z + 0.154, 0.417, 0.194, p.hull)
    v.slab(p, z - 0.051, 0.391, 0.077, p.blue if b.secondary else p.armour)
    up.slab(p, z + h - 0.143, 0.434, 0.211, p.armour)
    up.slab(p, z + h - 0.031, 0.371, 0.232, p.hull, True)
    for k in range(1, n):
        v.slab(body, k * b.pitch - 0.071, 0.158, 0.298, p.armour)
    for i in range(4):
        reach = min(v.length(p, i), up.length(p, i))
        wall(body, b, v, i, h, n, reach, seed + i * 3)
    return up


def penthouse(p, w, h, delta):
    wall = Block(0.0, 0.0, w.w * 0.665, w.d * 0.584, 0.292)
    base = 0.46 * h
    wall.shell(p, 0.067, base, p.graphite)
    wall.slab(p, base + 0.078, 0.16, 0.238, p.steel, True)
    for i in range(4):
        f, span = wall.face(p, i)
        for j, (x, v) in enumerate(split(span, 3.654, i)):
            q = f.moved(x=x)
            if i == 2:
                louver(q, v, base, p.steel, 4)
            else:
                vision(q, v, base, i + 13 * j, bar=p.blue if delta else p.armour, floor=0.314, lintel=0.331)
    return wall, base


def visor(p, b, w, z, h):
    q = w.place(p, z)
    wall, r = penthouse(q, w, h, False)
    # The two long blade casings flank a glazed band. Their sharp leading
    # lips are parallel. The underside remains readable at pedestrian height.
    lean = 1 if b.width in (8, 14, 20, 28) else -1
    k = q.moved(side=lean)
    width = w.w * 0.933
    span = w.d * 0.671
    edges = (
        (-width * 0.54, r - 0.136),
        (width * 0.534, r + 0.99),
        (width * 0.496, h - 0.483),
        (-width * 0.371, r + 0.891),
    )
    for s in (-1, 1):
        y = span * 0.464 * s
        f = k.elevation(y=y)
        plate(f, edges, -0.128, 0.128, p.hull, True)
        k.beam((-0.487 * width, y - 0.124, r + 0.091), (0.477 * width, y - 0.124, r + 1.293), 0.071, p.armour)
        # A separate support under the leeward corner.
        k.beam((width * 0.218, y * 0.822, 0.044), (width * 0.497, y, h - 0.613), 0.161, p.steel)
    # The underside is dark and the glazed louvers follow the swept angle.
    lo = r + 0.462
    hi = h - 0.689
    k.beam((-0.276 * width, 0.0, lo), (0.443 * width, 0.0, hi), span * 0.951, p.graphite, 0.161, True)
    for j in range(3):
        k.beam(
            (-0.261 * width, (j - 1) * span * 0.301, lo + 0.11),
            (0.433 * width, (j - 1) * span * 0.301, hi + 0.138),
            span * 0.27,
            SOLAR,
            0.126,
        )
    k.box(width * 0.461, 0.0, h - 0.491, width * 0.063, span + 0.116, 0.31, p.armour, True)
    k.box(width * 0.461, 0.0, h - 0.264, width * 0.046, span * 0.877, 0.211, p.hull)
    k.box(width * 0.461, 0.0, h - 0.106, 0.103, span * 0.682, 0.212, p.cyan, True)
    if w.w > 8.382:
        plant(k.moved(x=-w.w * 0.415, y=0.0, z=0.08, yaw=-90), wall.d * 0.689, w.w * 0.108, 1.673)


def blade(p, b, w, z, h):
    q = w.place(p, z)
    wall, r = penthouse(q, w, h, True)
    # A triangular return encloses the cooling tower. Its shadow, rather
    # than an emissive decal, draws the fork from the side opposite the sun.
    for j, s in enumerate((1, -1)):
        height = h if j == b.width // 2 % 2 else h - 0.77
        k = q.moved(x=0.447 * w.w * s, z=0.03, side=s)
        hi = height - 0.03
        front = -w.d * (0.124 if j else 0.223)
        rear = w.d * 0.291
        k.box(0.0, 0.0, 0.49 * hi, 0.167, w.d * 0.139, 0.974 * hi, p.graphite, True)
        k.beam((0.0, front, 0.013), (0.0, 0.0, hi - 0.329), 0.173, p.hull)
        k.beam((0.0, rear, 0.042), (0.0, 0.0, hi - 0.407), 0.17, p.hull)
        f = k.section()
        plate(
            f, [(front, 0.0), (rear, 0.0), (0.112, hi - 0.214), (-0.044, hi - 0.086)], -0.085, 0.082, p.blue
        )
        k.box(0.0, -0.074, hi - 0.28, 0.216, 0.279, 0.56, p.steel, True, cut=0.047)
        k.box(0.084, -0.153, hi - 1.653, 0.087, 0.231, 2.838, p.cyan)
    top = q.moved(z=r + 0.178)
    ventbank(top, wall.w * 0.836, wall.d * 0.643, min(1.419, 0.33 * h))
    # One cross tie and a dropped central light connect the two fins.
    q.box(0.0, -0.099, r + 0.369, w.w * 0.958, 0.174, 0.274, p.armour)
    q.box(0.0, -0.189, r + 0.311, w.w * 0.667, 0.088, 0.109, p.hull)


def build(p, b):
    if b.low:
        from . import yards

        return yards.build(p, b)
    first = 0
    for j, (n, left, r, f, d, k, x, y) in enumerate(PROFILES[b.id[5:]]):
        frame = Block.setbacks(b, left, r, f, d, k)
        v = segment(p, b, frame, PIANO + b.pitch * first, n, x, y, j + b.ordinal)
        first += n
    if b.width == 32:
        low = PIANO + first * b.pitch
        for side in (-1, 1):
            a = Block(8.101 * side, 1.564 * side, 10.649, 14.21, 1.871)
            segment(p, b, a, low, 7, -0.997 * side, -0.412 * side, 11 + side)
        span = Block(0.0, 0.0, 25.758, 10.481, 1.831)
        v = segment(p, b, span, low + 7 * b.pitch, 3, -2.017, 0.462, 17)
        first += 10
    if first != b.floors - 1:
        raise ValueError(b.id)
    terraces.toe(p, v, b.roof + 0.084, b.design)
    ridges.high_courts(p, b)
    crown = v.place(p, b.roof)
    h = b.height - b.roof
    if b.family == "delta" and b.width == 14:
        ridges.beacon(crown, v, h)
    elif b.secondary:
        blade(p, b, v, b.roof, h)
    elif b.width in (10, 20):
        ridges.twin_stack(crown, v, h)
    elif b.width in (14, 28):
        ridges.observatory(crown, v, h)
    elif b.width in (16, 32):
        ridges.beacon(crown, v, h)
    else:
        visor(p, b, v, b.roof, h)
