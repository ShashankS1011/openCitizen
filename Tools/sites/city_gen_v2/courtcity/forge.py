"""Aerospace workshops, rows of lofts and the textile power houses.

Structure is deliberately expressed. A deep transfer beam steps from one
grid to the next. The asymmetry of a full-height hoist bay, external power
bus and louvered roof house give the workshops a legible working side.
"""

from __future__ import annotations

import math
from .catalog import PIANO
from . import ridges, terraces
from .fabric import SOLAR, pair, bend, turn
from .levels import Block, vision, split, loggia, louver, ventbank, plant, mast
from ..harbour.metal import skin


PROFILES = {
    "forge_08": ((2, 0.76, 1.184, 1.56, 0.731, 0.529), (2, 1.356, 0.663, 0.773, 1.05, 0.703)),
    "forge_10": ((3, 1.55, 0.687, 1.36, 0.667, 0.817), (2, 0.732, 0.774, 0.711, 1.623, 0.623)),
    "forge_14": ((2, 0.736, 0.821, 1.371, 0.681, 0.611), (2, 3.923, 0.866, 0.748, 1.143, 0.703)),
    "forge_16": (
        (3, 0.817, 1.936, 1.946, 0.979, 1.491),
        (3, 0.722, 0.752, 1.43, 1.609, 0.836),
        (2, 0.736, 3.876, 1.091, 1.585, 0.951),
    ),
    "forge_20": ((2, 1.45, 1.571, 0.917, 0.713, 0.823), (2, 0.791, 0.782, 1.533, 1.131, 1.114)),
    "forge_22": (
        (3, 0.941, 3.896, 1.716, 1.325, 1.297),
        (2, 1.621, 0.818, 0.731, 1.721, 1.573),
        (1, 4.317, 0.893, 0.736, 1.263, 1.17),
    ),
    "forge_28": (
        (3, 0.681, 0.714, 1.69, 1.211, 1.323),
        (4, 1.647, 8.51, 2.719, 1.74, 1.979),
        (3, 2.139, 6.48, 1.753, 4.866, 1.684),
    ),
    "forge_32": (
        (3, 0.689, 1.751, 1.263, 1.358, 1.177),
        (6, 1.412, 1.141, 2.337, 4.912, 2.136),
        (3, 3.198, 2.136, 1.743, 5.761, 1.642),
    ),
    "loom_08": ((2, 1.158, 0.677, 1.338, 0.682, 0.651), (4, 0.681, 1.446, 0.932, 0.907, 0.886)),
    "loom_10": (
        (2, 1.211, 0.636, 1.479, 0.618, 0.811),
        (3, 0.69, 0.859, 1.359, 0.976, 1.194),
        (2, 1.408, 1.562, 1.888, 1.544, 1.034),
    ),
    "loom_14": ((2, 0.687, 0.826, 1.582, 0.729, 0.778), (3, 1.136, 3.466, 1.296, 0.869, 0.928)),
}


def crossbrace(p, w, h, sign, alloy, thin=False):
    """A crossing strut is attached to a pair of reinforced gussets."""
    thickness = 0.166 if thin else 0.289
    a = (-0.463 * w * sign, -0.396, 0.195)
    b = (0.463 * w * sign, -0.396, h - 0.195)
    p.beam(a, b, thickness, p.graphite, thickness * 0.782)
    ledge = 0.39 if thin else 0.671
    p.beam(
        (a[0], -0.396 - thickness * 0.471, a[2]),
        (b[0], -0.396 - thickness * 0.471, b[2]),
        0.067 if thin else 0.123,
        alloy,
        0.071,
    )
    for u, _, z in (a, b):
        p.box(u, -0.171, z, ledge, 0.641, 0.467, p.armour, cut=0.059)
        p.elevation(u, -0.498, z).drum(0.0, 0.0, 0.0, 0.113, 0.113, 0.146, p.steel, 8)


def trunk(p, width, height, step, alloy):
    """A stack of service landings on a common outward-facing riser."""
    w = min(width - 0.083, 2.128)
    p.box(0.0, -0.123, height * 0.5, w, 0.309, height, p.armour, cut=0.073)
    if w > 0.95:
        for k in range(2):
            x = (k - 0.5) * w * 0.364
            p.drum(x, -0.328, height * 0.5, 0.092, 0.092, height - 0.119, p.steel if k else alloy, 8)
            for z in (0.159, height - 0.162):
                p.box(x, -0.315, z, 0.235, 0.227, 0.176, p.graphite)
    for j in range(step):
        q = p.moved(z=(j + 0.5) * height / step)
        q.box(0.0, -0.174, 0.426, w + 0.023, 0.579, 0.435, p.graphite, cut=0.074)
        q.box(0.0, -0.459, 0.472, w * 0.762, 0.092, 0.083, p.steel)
        if j % 2 == 0:
            q.box(-0.197 * w, -0.506, 0.48, w * 0.304, 0.049, 0.054, p.cyan)
        for f in pair(q, x=w * 0.409):
            f.box(0.0, -0.321, 0.02, 0.086, 0.197, height / step - 0.624, p.steel)


def cutback(p, w, h, index):
    """Tensioned sun fabric between two slightly splayed outboard spars."""
    span = min(w - 0.181, 3.289)
    tilt = 19.7
    q = turn(p, 0.0, -0.344, h - 0.634, tilt)
    q.box(0.0, 0.0, 0.0, span, 0.633, 0.047, p.sage if index % 3 == 0 else p.indigo)
    for r in pair(q, x=span * 0.5 - 0.054):
        r.box(0.0, 0.0, 0.021, 0.091, 0.787, 0.109, p.steel)
    q.box(0.0, -0.321, -0.064, span - 0.123, 0.058, 0.165, p.timber)


def opening(p, w, pitch, seed, loom, veranda):
    foot = 0.717 if loom else 1.172
    if veranda:
        foot = 0.291
    glass = seed % 9 != 4 or veranda or w < 1.59
    if glass:
        vision(p, w, pitch, seed, bar=p.graphite, floor=foot, lintel=0.543, slim=not loom)
        if w > 2.126 and not loom:
            p.box(0.0, -0.142, pitch - 0.957, w - 0.196, 0.153, 0.072, p.steel)
    else:
        louver(p, w, pitch, p.blue if loom else p.steel, 5)
    if not veranda:
        skin = p.armour if seed % 3 else p.blue if loom else p.orange
        p.box(0.0, -0.112, foot * 0.49, w - 0.109, 0.231, foot - 0.229, skin)
        if not loom:
            p.box(0.0, -0.176, foot * 0.67, w - 0.381, 0.147, 0.143, p.graphite)
            if seed % 3 == 0:
                p.box(w * 0.239, -0.239, foot * 0.687, w * 0.134, 0.079, 0.055, p.lit)


def wall(p, b, volume, first, n, i, seed):
    loom = b.secondary
    lo = PIANO + first * b.pitch
    pitch = b.pitch
    h = n * pitch
    alloy = p.blue if loom else p.orange
    q, span = volume.face(p, i, lo)
    m, bevel = volume.mitre(p, i, lo)
    reach = volume.length(p, i)
    count = split(span, 3.243 if loom else 4.113, seed + i)
    # One edge carries the outward ducts; broad faces have their own shaft.
    shaft = (i == 3 and len(count) > 1) or (i == 2 and span > 7.23)
    external = (i == 1 or i == 2 and b.width <= 10) and not loom
    for j, (x, w) in enumerate(count):
        k = q.moved(x=x)
        if j == 0 and shaft:
            k.box(0.0, -0.041, h * 0.5, w - 0.113, 0.181, h - 0.033, p.steel)
            trunk(k, w, h, n, alloy)
        else:
            for level in range(n):
                r = k.moved(z=level * pitch)
                key = seed * 7 + level + 5 * j + i * 17
                veranda = reach > 1.141 and not external and i % 3 == 0 and key % 3 == 2
                opening(r, w, pitch, key, loom, veranda)
                if veranda:
                    loggia(
                        r,
                        w - 0.162,
                        min(reach - 0.124, 1.54),
                        p.blue if loom else p.armour,
                        cut=0.181,
                        seed=key,
                        lamp=key % 2 == 0,
                    )
                elif loom and reach > 0.811 and (key % 5 == 0 or key % 4 == 2) and w > 1.73:
                    cutback(r, w, pitch, key)
                elif not external:
                    r.box(0.0, -0.128, pitch - 0.467, w - 0.063, 0.344, 0.107, p.graphite)
    for x, w in count:
        q.box(x - w * 0.5 + 0.037, -0.121, h * 0.5, 0.192, 0.418, h + 0.033, p.steel if loom else p.armour)
    q.box(span * 0.5 - 0.032, -0.11, h * 0.5, 0.184, 0.406, h + 0.074, p.armour)
    if external:
        # A diagonal frames the double-height machine floor.
        ntruss = max(1, n // 2)
        dx = max(1, round(span / 6.891))
        for j in range(ntruss):
            for u in range(dx):
                x = ((u + 0.5) / dx - 0.5) * span
                sign = -1 if (j + u + seed) % 2 else 1
                crossbrace(
                    q.moved(x=x, z=j * h / ntruss),
                    span / dx * 0.868,
                    h / ntruss,
                    sign,
                    alloy if j % 2 == 0 else p.steel,
                    thin=span < 3.28,
                )
    else:
        for j in range(n):
            z = (j + 1) * pitch - 0.324
            bar = p.blue if loom else p.graphite
            q.box(0.0, -0.131, z, span + 0.061, 0.371, 0.148, bar)
            if (seed + i + j) % 3 == 0:
                q.box(span * 0.169, -0.309, z, span * 0.419, 0.103, 0.058, p.cyan)
    # The textile variant holds a different raking loom at the corner.
    if loom:
        m.box(0.0, -0.081, h * 0.5, bevel + 0.061, 0.219, h, p.blue)
        for x in (-0.29, 0.0, 0.29):
            m.box(x * bevel, -0.174, h * 0.5, 0.092, 0.241, h - 0.186, p.steel)
        for j in range(n):
            r = m.moved(z=(j + 0.5) * pitch)
            r.box(0.0, -0.221, 0.0, bevel * 0.797, 0.25, 2.946, p.sage if j % 3 == 1 else p.indigo)
            r.box(0.0, -0.342, 1.218, bevel * 0.663, 0.071, 0.048, p.cyan if i == 0 else p.steel)
    else:
        m.box(0.0, -0.067, h * 0.5, bevel + 0.068, 0.29, h, p.graphite)
        x = (-1) ** i * bevel * 0.19
        m.box(x, -0.183, h * 0.5, bevel * 0.347, 0.297, h - 0.067, alloy)
        m.box(-0.116 * bevel, -0.241, h * 0.5, 0.106, 0.163, h - 0.118, p.steel)
        for z in (0.513, h - 0.521):
            m.box(0.0, -0.154, z, bevel + 0.047, 0.449, 0.246, p.armour, cut=0.074)


def section(p, b, chunk, j, count, seed):
    start = PIANO + b.pitch * j
    end = start + b.pitch * count
    chunk.shell(p, start - 0.019, end - 0.056)
    for k in range(count + 1):
        z = start + k * b.pitch
        main = k in (0, count)
        if main:
            chunk.slab(p, z - 0.095, 0.464, 0.429, p.steel if b.secondary else p.armour, True)
            chunk.slab(p, z + 0.133, 0.311, 0.142, p.graphite, True)
            chunk.slab(p, z - 0.187, 0.487, 0.072, p.blue if b.secondary else p.graphite)
        else:
            chunk.slab(p, z - 0.033, 0.312, 0.216, p.armour)
    for i in range(4):
        wall(p, b, chunk, j, count, i, seed + 7 * j + i * 3)
    return end


def heatpipe(p, height, width, accent):
    """Exposed thermal flutes. The upper edge is the roof survey height."""
    h = height
    p.box(0.0, 0.0, h * 0.5, width, 0.683, h, p.graphite, True, cut=0.089)
    n = max(2, round(width / 0.293))
    for j in range(n):
        x = (j + 0.5 - n * 0.5) * width / n
        p.box(x, -0.313, 0.541 * h, width / n * 0.731, 0.331, h * 0.768, p.armour)
    p.box(0.0, -0.197, 0.116 * h, width + 0.074, 0.551, 0.173 * h, accent)
    p.box(0.0, -0.231, h - 0.261, width + 0.086, 0.513, 0.144, accent)
    p.box(0.0, -0.456, h - 0.241, width * 0.774, 0.112, 0.063, p.cyan)
    p.box(0.0, 0.352, h * 0.472, width - 0.106, 0.217, 0.297 * h, p.steel)


def machine(p, b, w, z, top, offset=0):
    terraces.toe(p, w, z + 0.202, b.design)
    q = w.place(p, z)
    h = top - z
    size = w.d
    # The lower stage is a recessed louvered power room.
    dw = min(4.134, size - 0.471)
    sw = max(2.037, min(w.w * 0.493, 5.871))
    center = (w.w - sw - 0.316) * 0.472
    block = Block(-center, 0.0, sw, dw, 0.283)
    ridgeline = 0.498 * h
    block.shell(q, 0.114, ridgeline, p.armour)
    block.slab(q, ridgeline, 0.163, 0.21, p.graphite, True)
    block.slab(q, 0.437, 0.171, 0.154, p.steel)
    for i in range(4):
        s, span = block.face(q, i)
        n = max(1, round(span / 2.036))
        for j in range(n):
            louver(s.moved(x=(j + 0.5 - 0.5 * n) * span / n), span / n, ridgeline, p.orange, 6)
    reserve = w.w * 0.5 + center - sw * 0.5
    ventbank(
        q.moved(x=w.w * 0.5 - 0.5 * reserve, z=0.19), reserve - 0.311, min(dw, 2.47), 0.34 * h, b.ordinal
    )
    # Two very different upper profiles. A heat-exchanger stack and gantry
    # for the freight workshops. The compact windward courts have a hood.
    if b.width == 16:
        ridges.condenser(block.place(q), block, ridgeline, h)
    elif b.width in (10, 22, 28) and not offset:
        hgt = h - ridgeline - 0.075
        x = -center - sw * 0.224
        for j in range(2):
            f = q.moved(x=x + j * sw * 0.42, y=0.157, z=ridgeline + 0.075)
            heatpipe(f, hgt * (1.0 - 0.266 * j), min(1.173, sw * 0.297), p.orange)
        f = block.place(q, ridgeline + 0.077)
        f.box(0.0, 0.268, 0.361, sw * 0.816, 1.066, 0.664, p.armour, True)
        f.box(0.0, 0.178, 0.709, sw * 0.87, 1.137, 0.196, p.orange)
        for s in (-1, 1):
            f.beam((s * (sw * 0.56), -0.31, 0.0), (s * sw * 0.297, 0.31, hgt * 0.644), 0.116, p.steel)
    elif b.width == 14 or offset:
        # Shipped in two lengths. Both are carried on one diagonal armature.
        rr = block.place(q, ridgeline + 0.084)
        hgt = h - ridgeline - 0.084
        heatpipe(rr.moved(x=sw * 0.287), hgt, 0.236 * sw, p.steel)
        rr.beam((-0.414 * sw, 0.0, 0.053), (0.284 * sw, 0.0, 0.762 * hgt), 0.363, p.orange)
        rr.box(-sw * 0.343, 0.0, 0.513, 0.361 * sw, dw * 0.717, 1.083, p.steel, True, cut=0.132)
    else:
        # Long angled roof hood with an upper emitter at its leeward foot.
        x, y = w.w * 0.891, w.d * 0.636
        t = 0.81 * h
        low = ridgeline + 0.368
        for s in (-1.0, 1.0):
            k = q.moved(y=0.432 * y * s)
            k.beam((-0.5 * x, 0.0, low), (0.5 * x, 0.0, t), 0.158, p.orange, 0.316)
            k.beam((-0.402 * x, 0.0, 0.193), (-0.402 * x, 0.0, low + 0.266), 0.14, p.armour)
            k.beam((0.356 * x, 0.0, 0.202), (0.495 * x, 0.0, t), 0.168, p.steel)
        q.beam((-0.5 * x, 0.0, low), (0.5 * x, 0.0, t), y, p.graphite, 0.184, True)
        q.beam((-0.485 * x, 0.0, low + 0.107), (0.487 * x, 0.0, t + 0.107), y - 0.254, SOLAR, 0.051)
        mast(q.moved(0.423 * x, 0.244 * y, 0.196), h - 0.196, False)
    if w.d > 7.279:
        extent = min(2.362, (w.d - dw) * 0.423)
        plant(q.moved(x=-w.w * 0.213, y=(w.d + dw) * 0.25, z=0.194), sw, extent, 1.533)
        plant(q.moved(x=0.223 * w.w, y=-(w.d + dw) * 0.25, z=0.198), sw * 0.742, extent, 0.766)


def dryer(p, b, w, z):
    terraces.toe(p, w, z + 0.202, b.design)
    q = w.place(p, z)
    h = b.height - z
    base = Block(0.091, 0.157, w.w * 0.687, w.d * 0.617, 0.26)
    rise = 0.528 * h
    base.shell(q, 0.16, rise, p.blue)
    base.slab(q, rise, 0.122, 0.269, p.armour, True)
    for i in range(4):
        f, span = base.face(q, i)
        for j, (x, v) in enumerate(split(span, 2.929, 4 * i)):
            vision(f.moved(x=x), v, rise, 3 + i * 9 + j, floor=0.419, lintel=0.428, bar=p.blue)
    # Louvered textile lofts, alternating slack and tensioned sails.
    if b.width == 10:
        m = base.place(q, rise + 0.126)
        heatpipe(m.moved(x=base.w * 0.226), h - rise - 0.126, base.w * 0.329, p.blue)
        m.box(-base.w * 0.19, 0.0, 0.648, base.w * 0.41, base.d * 0.81, 1.391, p.armour, True, cut=0.151)
        m.box(-base.w * 0.19, 0.0, 1.208, base.w * 0.432, base.d * 0.86, 0.117, p.blue)
        return
    for j in (-1, 1):
        x = j * w.w * 0.462
        a = h if j == 1 else h - 0.416
        q.box(x, 0.0, a * 0.5, 0.195, 0.275, a, p.steel, True, cut=0.066)
        q.box(x, 0.0, a - 0.29, 0.208, 0.338, 0.179, p.blue)
    for j in range(3):
        pts = []
        extent = w.w * 0.154
        for k in range(8):
            t = k / 7.0
            y = (t - 0.5) * w.d * 0.863
            row = []
            for u in (-1, 1):
                x = (j - 1) * w.w * 0.311 + extent * u
                top = h - 0.462 + 0.448 * (x / w.w) - (0.338 + 0.044 * j) * math.sin(t * math.pi)
                row.append((x, y, top))
            pts.append(row)
        skin(q, pts, 0.051, p.indigo if j == 1 else p.sage)
        for i in (0, 1):
            bend(q, [r[i] for r in pts], 0.059, 0.108, p.steel, along=(1.0, 0.0, 0.0))
    q.beam((-0.47 * w.w, 0.0, h - 1.076), (0.47 * w.w, 0.0, h - 0.632), 0.146, p.armour)


def build(p, b):
    if b.low:
        from . import yards

        return yards.build(p, b)
    steps = PROFILES[b.id[5:]]
    first = 0
    for j, (n, left, r, f, d, k) in enumerate(steps):
        w = Block.setbacks(b, left, r, f, d, k)
        # The freight exchange has an open slot above the podium between
        # its separate service and office towers.
        if b.width == 32 and j:
            large = (
                Block(-6.576, 0.37, 14.585, 13.142, 1.626)
                if j == 1
                else Block(-6.804, -0.112, 10.793, 11.983, 1.468)
            )
            section(p, b, large, first, n, b.ordinal + j)
            if j == 1:
                side = Block(9.267, 1.174, 9.987, 12.754, 1.591)
                z = section(p, b, side, first, 5, b.ordinal + 9)
                machine(p, b, side, z, z + 5.739, 1)
            w = large
        else:
            section(p, b, w, first, n, b.ordinal + j)
        first += n
    if first != b.floors - 1:
        raise ValueError(b.id)
    ridges.industrial_terraces(p, b)
    if b.secondary:
        dryer(p, b, w, b.roof)
    else:
        machine(p, b, w, b.roof, b.height)
