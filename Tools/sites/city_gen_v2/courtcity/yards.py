"""Low industrial backlots, brick courts and starport depot fronts.

These reuse the street thresholds of the smaller lots. They have their
own structural grid, shallow roof, ventilation and window proportions.
All clear heights and passages are in the same coordinate system.
"""

from __future__ import annotations

from math import pi, sin, cos

from .catalog import PIANO
from .levels import Block, vision, split, louver, loggia
from .fabric import CLAY, SOLAR, AGED, pair, bend, rack
from . import terraces
from ..harbour.metal import plate


def kiln(p, w, h, key):
    """A warm reveal and inlaid upper fan between masonry shoulders."""
    width = w - 0.137
    x = width * 0.5 - 0.062
    vision(p, width, h, key, floor=0.691, lintel=1.263, bar=p.brass, slim=True)
    for q in pair(p, x=x):
        q.box(0.0, -0.147, 0.5 * h, 0.178, 0.383, h + 0.038, CLAY)
        q.box(0.0, -0.279, 1.426, 0.117, 0.181, 2.472, p.timber)
        q.box(0.0, -0.23, 2.128, 0.242, 0.357, 0.151, p.hull)
        q.box(0.0, -0.261, 2.279, 0.278, 0.366, 0.142, p.brass)
    q = p.moved(z=2.198)
    cap = h - 2.6
    curve = [(x * cos(i * pi / 10), -0.187, cap * sin(i * pi / 10)) for i in range(11)]
    bend(q, curve, 0.187, 0.147, p.hull, along=(0.0, 1.0, 0.0))
    bend(q, [(a, -0.26, z + 0.04) for a, _, z in curve], 0.053, 0.083, p.brass, along=(0.0, 1.0, 0.0))
    for j in range(1, 10):
        t = j * pi / 10
        q.beam((0.0, -0.123, 0.041), (x * cos(t), -0.169, cap * sin(t)), 0.043, p.timber)
    q.elevation(y=-0.176).drum(0.0, 0.0, 0.0, 0.192, 0.192, 0.146, p.brass, 13)
    q.box(0.0, -0.068, 0.567, 0.114, 0.226, 0.883, p.armour)
    p.box(0.0, -0.106, 0.421, width - 0.145, 0.282, 0.389, CLAY)
    p.box(0.0, -0.249, 0.578, width - 0.18, 0.106, 0.114, p.hull)


def mill(p, w, h, key):
    vision(p, w, h, key, floor=1.213, lintel=0.921, bar=p.steel, slim=True)
    p.box(0.0, -0.089, 0.716, w - 0.182, 0.267, 0.719, p.oxide)
    p.box(0.0, -0.191, 0.456, w - 0.317, 0.161, 0.097, p.armour)
    p.box(0.0, -0.093, h - 0.646, w - 0.065, 0.371, 0.446, p.armour)
    for j in range(3):
        p.box(0.0, -0.273, h - 0.761 + 0.129 * j, w - 0.316, 0.233, 0.073, p.graphite)
    if key % 3 == 1:
        p.box(0.267 * w, -0.127, 1.504, 0.061, 0.162, 1.227, p.orange)
    p.box(0.0, -0.046, h * 0.597, w - 0.111, 0.226, 0.059, p.steel)


def hangar(p, w, h, key, deck):
    vision(p, w, h, key, floor=0.886, lintel=0.604, bar=p.hull, door=deck)
    if deck:
        loggia(p, w - 0.166, 1.127, p.graphite, cut=0.216, lamp=True)
    else:
        p.box(0.0, -0.087, 0.554, w - 0.19, 0.263, 0.446, p.steel, cut=0.063)
        p.box(0.0, -0.181, 0.764, w - 0.418, 0.166, 0.119, p.hull)
        if w > 3.34:
            rack(p.moved(x=-0.238 * w, y=-0.243, z=0.556), 0.271 * w, 0.322, 3, depth=0.063)
    p.box(0.0, -0.123, h - 0.516, w - 0.134, 0.381, 0.183, p.blue)
    p.box(0.126 * w, -0.277, h - 0.556, w * 0.611, 0.178, 0.078, p.cyan)


def bays(p, b, w, face):
    kind = b.family
    q, span = w.face(p, face, PIANO)
    c, corner = w.mitre(p, face, PIANO)
    high = b.roof - PIANO
    h = b.pitch
    trim = CLAY if kind == "hall" else p.blue if kind == "yard" else p.armour
    cells = split(span, 2.724 if kind == "hall" else 4.311, b.ordinal + face)
    if kind == "hall":
        # Herringbone side joints are modelled at the scale of the piers.
        c.box(0.0, -0.068, 0.5 * high, corner + 0.046, 0.176, high, AGED)
        n = (b.floors - 1) * 6
        pitch = high / n
        for j in range(n):
            x = corner * 0.073 * (-1) ** j
            c.box(x, -0.126, (j + 0.5) * pitch, corner * 0.819, 0.191, pitch - 0.036, CLAY)
    else:
        c.box(0.0, -0.134, 0.5 * high, corner + 0.091, 0.35, high, p.graphite)
        c.box(0.0, -0.297, 0.5 * high, corner * 0.628, 0.262, high - 0.236, trim)
        c.box(-0.219 * corner, -0.401, 0.5 * high, 0.099, 0.105, high - 0.196, p.steel)
        for j in range(b.floors):
            z = 0.413 if j == 0 else h * j - 0.341
            c.box(0.0, -0.16, z, corner + 0.087, 0.657, 0.217, p.steel, cut=0.098)
        if kind == "works":
            for x in (-0.147, 0.143):
                c.drum(x, -0.412, high * 0.473, 0.067, 0.067, high * 0.761, p.orange, 8)
    for j, (x, a) in enumerate(cells):
        r = q.moved(x=x)
        secret = face == 2 and j == len(cells) - 1
        for k in range(b.floors - 1):
            f = r.moved(z=h * k)
            key = j * 9 + k + face * 5
            if secret and k % 2 == 0 or face == 1 and k == 0 and kind == "works":
                louver(f, a, h, trim, 6)
            elif kind == "hall":
                kiln(f, a, h, key)
                if face == 0 and (k + j + (b.width // 4)) % 2 == 0:
                    herb_tubs(f, a, key)
                if face == 2 and k == 1 and j == 0:
                    # Shallower return on the service side of the lot.
                    herb_tubs(f.moved(y=0.108), a, key)
            elif kind == "works":
                mill(f, a, h, key)
            else:
                deck = k == 0 and face == 0 and j == 0
                hangar(f, a, h, key, deck)
                if face in (0, 2) and not deck and (k * 2 + j + face) % 3 != 1:
                    heat_screen(f, a, h, 1 if (k + j) % 2 else -1)
        if kind == "works":
            r.box(-0.5 * a + 0.038, -0.121, 0.5 * high, 0.133, 0.393, high, p.steel)
            for k in range(b.floors - 1):
                r.box(-0.5 * a + 0.011, -0.204, 0.41 + k * h, 0.351, 0.397, 0.181, p.orange)
    if kind == "works" and face == 0:
        x = span * 0.379 if b.width == 8 else cells[0][0] + cells[0][1] * 0.5
        pipe_stack(q.moved(x=x), high, b.floors - 1)
    if kind == "works" and face in (1, 3):
        for j in range(b.floors - 1):
            r = q.moved(z=h * j)
            for s in (-1, 1):
                r.beam(
                    (0.42 * span * s, -0.437, 0.168),
                    (-0.429 * span * s, -0.437, h - 0.177),
                    0.147,
                    p.armour,
                    0.161,
                )
                r.box(0.42 * span * s, -0.223, 0.221, 0.366, 0.624, 0.481, p.steel)
                r.box(0.42 * span * s, -0.241, h - 0.291, 0.276, 0.536, 0.369, p.graphite)
    if kind == "yard":
        for q0 in pair(q, x=span * 0.5):
            q0.box(0.0, -0.143, 0.5 * high, 0.222, 0.338, high, p.blue)
        for k in range(b.floors - 1):
            r = q.moved(z=k * h)
            r.box(0.0, -0.27, h - 0.154, span + 0.031, 0.633, 0.329, p.hull)
            r.box(0.0, -0.527, h - 0.274, span + 0.117, 0.162, 0.103, p.armour)


def sawtooth(p, b, w, h):
    """South lights on short, blackened steel clerestories."""
    q = w.place(p, b.roof)
    width = w.w - 1.273
    d = w.d - 1.217
    n = 2 if b.width == 8 else 3
    dx = width / n
    for j in range(n):
        t = q.moved(x=(j + 0.5 - n * 0.5) * dx)
        # A formed shell and its collision share the same slope.
        span = dx - 0.126
        u = span * 0.5
        a = h - 0.51 - 0.146 * ((j + 1) % 2)
        plate(
            t.elevation(), [(-u, 0.113), (u, 0.113), (u, a), (-u, 0.637)], -0.5 * d, 0.5 * d, p.armour, True
        )
        t.beam((-u + 0.016, 0.0, 0.671), (u, 0.0, a + 0.037), d + 0.139, SOLAR, 0.13)
        t.box(u - 0.034, 0.0, a + 0.091, 0.179, d + 0.211, 0.18, p.orange)
        for s in (-1.0, 1.0):
            y = s * d * 0.5
            t.beam((-u, y, 0.664), (u, y, a + 0.073), 0.126, p.steel, 0.233)
            t.box(0.147 * dx, y, 0.641, 0.342 * dx, 0.144, 0.381, p.graphite)
    q.box(0.0, 0.0, 0.312, width + 0.259, d + 0.346, 0.406, p.graphite, cut=0.106)
    q.moved(x=-width * 0.5).drum(0.0, 0.0, 0.5 * h, 0.156, 0.156, h, p.steel, 10, True)
    q.drum(-width * 0.5, 0.0, h - 0.2, 0.207, 0.207, 0.193, p.orange, 10)


def clerestory(p, b, w, h):
    q = w.place(p, b.roof)
    width = w.w - 0.877
    d = w.d - 0.937
    cnt = 2 if b.width == 14 else 1
    size = width / cnt
    for i in range(cnt):
        q0 = q.moved(x=(i + 0.5 - 0.5 * cnt) * size)
        q0.box(0.0, 0.0, 0.193, size - 0.138, d, 0.341, p.hull, True, cut=0.238)
        q0.box(0.0, 0.0, 0.361, size - 0.241, d - 0.237, 0.273, CLAY)
        a = size * 0.416
        y = 0.37 * d
        # The two end lights have different curvatures.
        rise = h - 0.119 - 0.467 - 0.406 * i
        path = [(0.0, -y * cos(pi * j / 8), 0.447 + rise * sin(pi * j / 8)) for j in range(9)]
        for k in range(8):
            t1, t2 = path[k], path[k + 1]
            q0.face(
                [(-a, t1[1], t1[2]), (a, t1[1], t1[2]), (a, t2[1], t2[2]), (-a, t2[1], t2[2])], SOLAR, True
            )
        for s in (-1, 1):
            end = [(s * a, v, z) for _, v, z in path]
            q0.face(end[::-1] if s > 0 else end, p.armour, True)
        for x in (-a, 0.0, a):
            bend(q0.moved(x=x), path, 0.113, 0.136, p.brass, along=(1.0, 0.0, 0.0))
        q0.box(0.0, 0.0, h - 0.093 - 0.406 * i, 2.0 * a + 0.127, 0.351, 0.186, CLAY, True, cut=0.073)


def exchange(p, b, w, h):
    q = w.place(p, b.roof)
    rail = min(4.308, w.w * 0.573)
    x = (w.w - rail) * 0.349
    q.box(x, 0.0, 0.818, rail, w.d * 0.625, 1.443, p.armour, True, cut=0.189)
    q.box(x, 0.0, 1.527, rail + 0.134, w.d * 0.686, 0.183, p.steel, cut=0.198)
    rack(q.moved(x=x, y=-w.d * 0.314, z=0.854), rail - 0.34, 0.942, 5)
    q.box(x, 0.0, 1.632, rail - 0.148, w.d * 0.613, 0.176, p.blue, cut=0.076)
    for j in range(2):
        q.box(x, (-0.173 + 0.341 * j) * w.d, 1.711, rail - 0.374, 0.479, 0.176, p.graphite)
    gap = 0.5 * w.w + x - 0.5 * rail
    k = q.moved(x=0.5 * (gap - w.w))
    r = min(0.328 * gap, 0.81)
    k.drum(0.0, 0.0, 0.531, r * 0.514, r * 0.514, 0.867, p.steel, 12, True)
    k.drum(0.0, 0.0, 0.937, r, r, 0.283, p.graphite, 16, True)
    k.drum(0.0, 0.0, 1.079, r * 0.961, r * 0.961, 0.121, p.hull, 16)
    k.ring(0.0, 0.0, 1.136, r * 0.728, r * 0.728, 0.146, 0.188, p.blue, 15)
    k.drum(0.0, 0.0, 0.5 * h, 0.072, 0.072, h, p.steel, 10, True)
    k.drum(0.0, 0.0, h - 0.151, 0.109, 0.109, 0.214, p.cyan, 10)
    if b.width == 14:
        for s in (-1, 1):
            transfer(k.moved(y=s * 0.336 * w.d, z=0.104), gap * 0.604, h)
        for t in (-1.0, 1.0):
            k.box(t * gap * 0.295, 0.0, 0.246, 0.206, w.d * 0.651, 0.273, p.graphite)
        k.box(0.0, 0.0, 0.191, gap + 0.239, 0.262, 0.161, p.graphite)


def build(p, b):
    kind = b.family
    w = Block.setbacks(
        b, 0.714, 0.883, 1.326 if kind == "yard" else 0.763, 0.657, 0.793 if kind == "hall" else 0.57
    )
    h = b.height - b.roof
    w.shell(p, PIANO - 0.063, b.roof - 0.046)
    for k in range(b.floors):
        z = PIANO + b.pitch * k
        skin = p.hull if kind == "hall" else p.armour
        w.slab(p, z - 0.062, 0.321, 0.358, skin, True)
        w.slab(p, z - 0.17, 0.369, 0.072, p.steel if kind != "works" else p.orange)
    for i in range(4):
        bays(p, b, w, i)
    terraces.toe(p, w, b.roof + 0.118, b.design)
    {"works": sawtooth, "hall": clerestory, "yard": exchange}[kind](p, b, w, h)


def goods_hoist(p, w):
    """A shutter seated in its own loading frame below the working hoist.

    The crane projects over the walk above. This return and the covered
    motor on the left stay behind the published arcade clearance.
    """
    x = w * 0.5 - 0.152
    p.box(0.0, 0.0, 2.449, w, 0.19, 4.872, p.graphite, True)
    p.box(0.0, -0.176, 1.942, w - 0.462, 0.114, 3.883, p.armour, True)
    for k in range(12):
        z = 0.279 + 0.273 * k
        p.box(0.0, -0.246, z, w - 0.541, 0.117, 0.209, p.steel if k in (2, 9) else p.graphite)
        p.box(0.0, -0.224, z + 0.113, w - 0.538, 0.134, 0.045, p.armour)
    p.box(0.0, -0.227, 0.164, w - 0.42, 0.273, 0.153, p.timber)
    for a in pair(p, x):
        a.box(0.0, -0.182, 1.846, 0.229, 0.332, 3.593, p.steel, True, cut=0.027)
        for z in (0.314, 1.324, 2.968):
            a.box(0.0, -0.267, z, 0.273, 0.261, 0.181, p.armour)
        a.box(0.031, -0.341, 2.048, 0.079, 0.071, 1.092, p.orange)
    p.box(0.0, -0.213, 3.69, w, 0.367, 0.411, p.steel, cut=0.067)
    p.box(0.0, -0.331, 3.511, w - 0.441, 0.156, 0.174, p.graphite)
    p.box(0.0, -0.388, 3.475, w - 0.746, 0.071, 0.052, p.lit)
    for j in range(2):
        x = (j - 0.5) * w * 0.445
        p.box(x, -0.144, 4.313, 0.239, 0.297, 0.993, p.steel)
        p.box(x, -0.297, 4.317, 0.127, 0.353, 0.793, p.armour)
        p.elevation(x, -0.461, 4.367).drum(0.0, 0.0, 0.0, 0.138, 0.138, 0.072, p.orange, 10)
        p.elevation(x, -0.52, 4.367).drum(0.0, 0.0, 0.0, 0.079, 0.079, 0.079, p.graphite, 10)
    rack(p.moved(y=-0.145, z=4.327), w - 0.193, 0.799, 6)
    # The handwheel and line draw directly onto the retractable housing.
    q = p.elevation(x=-w * 0.271, y=-0.31, z=0.998)
    q.drum(0.0, 0.0, 0.0, 0.311, 0.311, 0.076, p.black, 12)
    q.drum(0.0, 0.0, 0.046, 0.077, 0.077, 0.127, p.armour, 8)
    for a in (0.0, 60.0, 120.0):
        q.moved(yaw=a).box(0.0, 0.0, 0.071, 0.521, 0.041, 0.029, p.steel)
    q.ring(0.0, 0.0, 0.073, 0.278, 0.278, 0.04, 0.047, p.orange, 14)
    for s in (-1, 1):
        p.box(s * w * 0.241, -0.312, 2.447, w * 0.382, 0.129, 0.257, p.timber, cut=0.057)
        p.box(s * w * 0.241, -0.371, 2.462, w * 0.288, 0.031, 0.136, p.black)
        p.box(s * w * 0.244, -0.386, 2.447, w * 0.223, 0.024, 0.036, p.steel)


def herb_tubs(p, w, seed):
    """Lime and brass drain into a pair of downpipes along the front."""
    from .levels import beds

    span = min(2.339, w - 0.559)
    beds(p.moved(y=-0.462, z=0.321), span, seed, terra=True)
    p.box(0.0, -0.335, 0.299, span + 0.177, 0.64, 0.172, p.armour, True, cut=0.054)
    for q in pair(p, x=span * 0.363):
        q.beam((0.0, -0.27, 0.031), (0.0, -0.568, 0.293), 0.083, p.brass)
        q.box(0.0, -0.491, 0.491, 0.091, 0.391, 0.427, p.brass)
    p.box(0.0, -0.664, 0.553, span + 0.141, 0.069, 0.081, p.armour)
    p.box(0.0, -0.681, 0.546, span * 0.57, 0.077, 0.039, p.brass)


def pipe_stack(p, height, n):
    """An insulated flue, service shutoffs and flanges on concealed supports."""
    p.box(0.0, -0.276, height * 0.5, 0.476, 0.23, height + 0.072, p.armour)
    for x, d, t in ((-0.122, 0.119, p.steel), (0.128, 0.076, p.orange)):
        p.drum(x, -0.459, 0.5 * height, d, d, height, t, 9)
        for j in range(n + 1):
            k = (j / n) * (height - 0.307) + 0.153
            p.drum(x, -0.459, k, d + 0.037, d + 0.037, 0.148, p.graphite, 10)
            p.box(x, -0.351, k, 0.171, 0.343, 0.23, p.armour)
    for j in range(n):
        z = (j + 0.342) * height / n
        p.box(0.0, -0.413, z, 0.498, 0.405, 0.461, p.steel, cut=0.078)
        p.box(0.0, -0.601, z, 0.276, 0.093, 0.261, p.graphite, cut=0.028)
        p.box(0.0, -0.648, z, 0.204, 0.059, 0.061, p.lit)


def heat_screen(p, w, h, sign):
    """Directional cooling slats below the orbital depot's blue cornice."""
    q = p.moved(x=w * 0.296 * sign, y=-0.391, z=h * 0.476, side=sign)
    for k in (-1.0, 1.0):
        q.box(0.0, 0.084, k * h * 0.281, w * 0.344, 0.384, 0.122, p.steel, cut=0.041)
        q.box(0.0, -0.079, k * h * 0.281, w * 0.318, 0.173, 0.071, p.blue)
    for k in range(5):
        px = (k - 2) * 0.059 * w
        f = q.moved(x=px, yaw=27.0)
        f.box(0.0, 0.0, 0.0, 0.058, 0.278, h * 0.561, p.armour)
        f.box(0.0, -0.117, 0.034, 0.073, 0.074, 0.336 * h, p.hull if k == 0 else p.steel)


def transfer(p, span, h):
    """A compact external plant rail over the sloping roof of a six-metre lot."""
    p.box(0.0, 0.0, 0.071, span, 0.697, 0.15, p.steel, True, cut=0.083)
    for s in (-1.0, 1.0):
        p.box(0.0, 0.263 * s, 0.294, span - 0.19, 0.087, 0.541, p.armour)
        p.box(0.0, 0.281 * s, 0.587, span - 0.153, 0.123, 0.146, p.blue)
    for j in range(3):
        p.drum((j - 1) * 0.274 * span, 0.0, 0.675, 0.177, 0.177, 1.086, p.steel, 10, True)
        p.drum((j - 1) * 0.274 * span, 0.0, 1.217, 0.204, 0.204, 0.116, p.armour, 10)
        p.drum((j - 1) * 0.274 * span, 0.0, 1.278, 0.137, 0.137, 0.077, p.cyan, 10)
    p.box(0.0, 0.0, 1.059, span * 0.876, 0.176, 0.173, p.steel)
