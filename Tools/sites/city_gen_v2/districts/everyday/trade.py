"""Stock put out in front of a shop, a loading bed and an open service panel."""

from __future__ import annotations

from math import cos, pi, sin, tau

from ...nightlane.metal import cubic
from ...waterfront_mesh import oval
from ..streetgoods.carts import _wheel
from ..streetgoods.hardware import eye
from ..verge.hardware import FOOT

LOAD = (-0.50, 0.40)  # Centre of the empty end of the bed.
BED = 0.52
PLATE = 0.31


def _hanging(q, w, h, coat, hem, seed):
    """A garment on a hanger, pleated and closed on both faces. Rail at z=0."""
    q.cable([(0, 0, -0.012), (0, 0, 0.026), (0.013, 0, 0.041), (0.026, 0, 0.026)], 0.007, q.brass, 5)
    q.cable([(0, -w * 0.44, -0.072), (0, 0, -0.008), (0, w * 0.44, -0.072)], 0.017, q.timber, 5)
    rows = []
    for j, (z, half) in enumerate(((-0.022, 0.11), (-0.066, 0.45), (-0.13, 0.5), (-0.24, 0.41), (-0.55, 0.45), (-1, 0.55))):
        z = z if j < 3 else -0.13 + (h - 0.13) * (z + 0.13) / 0.87
        ring = []
        for i in range(12):
            a = tau * i / 12
            wave = 0.006 * sin(5 * a + seed + j) * (j > 2)
            ring.append(((0.024 + wave) * cos(a), w * half * sin(a), z + 0.009 * (j == 5) * sin(3 * a + seed)))
        rows.append(ring[::-1])
    q.loft(rows, coat)
    q.loft([[(x * k, y * k, z + d) for x, y, z in rows[-1]] for k, d in ((0.9, 0.012), (1.1, 0.017), (1.1, 0.049), (0.9, 0.054))],
           hem, caps=False)


def garments(m):
    """Jackets and work tunics on a bent rail, folded scarves below."""
    q = m.moved(y=0.37)
    for x in (-0.79, 0.79):
        f = q.moved(x)
        f.cable([(0, -0.29, 0.024), (0, 0.29, 0.024)], 0.049, q.graphite, 8)
        for y in (-0.27, 0.27):
            f.drum(0, y, -0.004, 0.034, 0.034, 0.074, q.tire, 9)
        f.solid(0, 0, 0.018, 0.066, 0.62, 0.09)
        f.solid(0, 0, 0.92, 0.05, 0.05, 1.83)
    q.cable([(-0.79, 0, 0.02), (-0.79, 0, 1.62), (-0.76, 0, 1.75), (-0.66, 0, 1.812), (0.66, 0, 1.812),
             (0.76, 0, 1.75), (0.79, 0, 1.62), (0.79, 0, 0.02)], 0.036, q.brass, 9)
    coats = [q.indigo, q.oxide, q.sage, q.linen, q.wine, q.indigo, q.sage, q.oxide, q.linen, q.wine]
    for i, coat in enumerate(coats):
        x = -0.63 + i * 0.128 + 0.021 * sin(i * 2.3) + (0.06 if i > 5 else 0)
        f = q.moved(x, 0, 1.79, yaw=9 * sin(i * 1.9))
        _hanging(f, 0.51 + 0.05 * cos(i), 0.83 + 0.23 * abs(sin(i * 1.27)), coat, q.brass, i)
    q.solid(0.03, 0, 1.29, 1.36, 0.47, 0.98)
    q.box(0, 0, 0.263, 1.571, 0.451, 0.034, q.timber, cut=0.026)
    q.solid(0, 0, 0.263, 1.571, 0.451, 0.05)
    for i, (x, n) in enumerate(((-0.55, 4), (-0.19, 2), (0.16, 5), (0.54, 3))):
        for j in range(n):
            f = q.moved(x + 0.008 * sin(3 * i + j), -0.02, 0.276 + j * 0.044, yaw=3 * sin(i + 2 * j))
            f.taper(0, 0, 0, 0.283, 0.349, 0.047, [(-0.003, 0.014), (0.021, 0), (0.043, 0.0), (0.049, 0.013)],
                    coats[(i * 3 + j) % 5], n=2)


def _crate(q, w, d, h, body):
    """An open slatted returnable crate, moulded foot nesting on the one below."""
    q.box(0, 0, 0.018, w - 0.03, d - 0.03, 0.031, q.tire, cut=0.02)
    for s in (-1, 1):
        for k in range(3):
            z = 0.047 + (h - 0.055) * (k + 0.5) / 3
            hh = (h - 0.055) / 3 * 0.82
            q.box(0, s * (d * 0.5 - 0.011), z, w, 0.02, hh, body)
            q.box(s * (w * 0.5 - 0.011), 0, z, 0.02, d - 0.016, hh, body)
        for t in (-1, 1):
            q.box(s * (w * 0.5 - 0.026), t * (d * 0.5 - 0.026), h * 0.5, 0.044, 0.044, h, q.graphite, cut=0.01)


def _fruit(q, w, d, z, r, coat, seed, stretch=1.0):
    nx, ny = max(2, int(w / (1.86 * r))), max(2, int(d / (1.86 * r * stretch)))
    for i in range(nx):
        for j in range(ny):
            x = w * ((i + 0.5) / nx - 0.5) + 0.006 * sin(seed + 7 * i + j)
            y = d * ((j + 0.5) / ny - 0.5) + 0.006 * cos(seed + 3 * i + 5 * j)
            f = q.moved(x, y, z + 0.011 * sin(seed + i * 2.1 + j * 3.7))
            f.loft([oval(0, 0, u * r, r * v, r * v * stretch, 6) for u, v in
                    ((-0.7, 0.7), (0.1, 1.03), (0.9, 0.4))], coat)


def crates(m):
    """Fruit and greens tilted towards the pavement, empties stacked behind."""
    q = m.moved(y=0.47)
    for x in (-0.71, 0.71):
        f = q.moved(x)
        f.beam((0, -0.39, FOOT), (0, -0.33, 0.45), 0.047, q.timber)
        f.beam((0, 0.35, FOOT), (0, 0.31, 0.83), 0.047, q.timber)
        f.beam((0, -0.37, 0.415), (0, 0.33, 0.767), 0.051, q.timber)
    q.beam((-0.71, 0.33, 0.24), (0.71, 0.33, 0.24), 0.037, q.timber)
    lid = q.moved(z=0.612).pitched(26.7)
    lid.box(0, -0.008, -0.004, 1.476, 0.785, 0.026, q.timber, cut=0.01)
    goods = ((-0.485, q.red, 0.042, 1.0), (0.0, q.sage, 0.034, 1.7), (0.485, q.orange, 0.037, 1.0))
    for i, (x, coat, r, stretch) in enumerate(goods):
        f = lid.moved(x, 0, 0.004)
        _crate(f, 0.456, 0.736, 0.146, q.blue if i == 1 else q.hull)
        f.box(0, 0, 0.079, 0.411, 0.69, 0.034, q.tire)
        _fruit(f, 0.402, 0.68, 0.107, r, coat, i, stretch)
    for i, turn in ((0, 3), (1, -4)):
        _crate(q.moved(-0.36, 0.06, FOOT + 0.004 + i * 0.197, yaw=turn), 0.47, 0.38, 0.202, q.hull)
    q.solid(0, -0.02, 0.29, 1.46, 0.72, 0.65)
    q.solid(0, 0.16, 0.66, 1.46, 0.42, 0.36)
    # A brass weighing hook on its own spring arm.
    q.cable([(0.71, 0.33, 0.77), (0.71, 0.33, 0.98), (0.69, 0.25, 1.052), (0.66, 0.11, 1.061)], 0.019, q.graphite, 6)
    q.solid(0.69, 0.2, 0.93, 0.07, 0.3, 0.26)
    q.moved(0.66, 0.11, 0.939).lathe([(0, 0.071), (0.007, 0.094), (0.032, 0.101), (0.029, 0.092), (0.009, 0.066)],
                                     q.steel, 14)
    q.cable([(0.563, 0.11, 0.962), (0.66, 0.11, 1.057), (0.757, 0.11, 0.962)], 0.006, q.steel, 5)


def _sack(q, r, h, coat, fill, seed):
    """An open grain sack with a soft rolled cuff and a heap of dry goods."""
    rings = []
    for z, k in ((FOOT, 0.86), (0.03, 0.98), (h * 0.36, 1.06), (h * 0.74, 0.99), (h * 0.93, 0.97), (h, 1.06),
                 (h - 0.048, 1.12), (h - 0.071, 1.04)):
        rings.append([((r * k + 0.011 * sin(4 * a + seed + 5 * z)) * cos(a), (r * k + 0.011 * cos(3 * a + seed)) * sin(a), z)
                      for a in (tau * i / 16 for i in range(16))])
    q.loft(rings, coat)
    q.lathe([(h - 0.083, r * 0.92), (h - 0.022, r * 0.88), (h + 0.031, r * 0.49), (h + 0.046, 0.02)], fill, 16)
    q.drum(0, 0, h * 0.48, r * 1.0, r * 1.0, h * 1.1, -1, 8, True)


def sacks(m):
    """Three open sacks of dry goods, a scoop and a low spice tray."""
    rows = ((-0.49, 0.36, 0.223, 0.52, m.linen, m.orange), (0.02, 0.40, 0.247, 0.61, m.hide, m.linen),
            (0.51, 0.35, 0.208, 0.47, m.linen, m.oxide))
    for i, (x, y, r, h, coat, fill) in enumerate(rows):
        _sack(m.moved(x, y, yaw=31 * i), r, h, coat, fill, i * 2.1)
    # A plank resting on the back rail joins the display.
    q = m.moved(y=0.70)
    for x in (-0.62, 0.62):
        q.box(x, 0, 0.403, 0.051, 0.047, 0.89, q.timber, cut=0.012)
        q.beam((x, 0, 0.17), (x * 0.9, -0.21, 0.17), 0.036, q.timber)
        q.solid(x, 0, 0.403, 0.06, 0.06, 0.89)
    q.box(0, -0.012, 0.853, 1.426, 0.214, 0.031, q.timber, cut=0.015)
    q.solid(0, -0.012, 0.853, 1.426, 0.214, 0.031)
    for i in range(6):
        f = q.moved(-0.56 + 0.224 * i, -0.012, 0.866)
        f.lathe([(-0.003, 0.053), (0.034, 0.081), (0.069, 0.086), (0.066, 0.074), (0.04, 0.066)], q.graphite, 12)
        f.lathe([(0.034, 0.072), (0.057, 0.066), (0.101, 0.009)], (q.orange, q.oxide, q.sage, q.linen, q.hide, q.orange)[i], 10)
    f = m.moved(0.02, 0.36, 0.626, yaw=24)
    f.beam((0.03, -0.05, 0.02), (0.21, -0.17, 0.118), 0.023, m.timber, n=6)
    f.box(0, -0.03, 0.013, 0.098, 0.079, 0.041, m.steel, cut=0.026, segments=2)


def drying(m):
    """Split fish and kelp drying on a light frame, a brine tub at the foot."""
    q = m.moved(y=0.40)
    for x in (-0.93, 0.93):
        for s in (-1, 1):
            q.beam((x, s * 0.34, FOOT), (x, s * 0.026, 1.93), 0.044, q.timber)
        q.beam((x, -0.27, 0.42), (x, 0.27, 0.42), 0.031, q.timber)
        q.solid(x, 0, 0.94, 0.07, 0.3, 1.94)
        q.solid(x, 0, 0.12, 0.07, 0.7, 0.33)
    for y, z in ((0, 1.886), (-0.095, 1.512), (0.095, 1.512)):
        q.beam((-0.969, y, z), (0.969, y, z), 0.031, q.timber, n=7)
    for i in range(9):
        x = -0.78 + 0.195 * i
        f = q.moved(x, 0, 1.884, yaw=11 * sin(i * 2.2))
        if i % 3 == 1:
            # Long translucent kelp blades folded over the rail.
            for side in (-1, 1):
                pts = [(0.012 * sin(2.4 * k + i), side * (0.021 + 0.004 * k), -0.075 * k - 0.0 * i) for k in range(9)]
                f.loft([[(px - w, py - 0.003, pz), (px + w, py - 0.003, pz), (px + w, py + 0.003, pz), (px - w, py + 0.003, pz)]
                        for (px, py, pz), w in zip(pts, (0.03, 0.05, 0.054, 0.05, 0.056, 0.051, 0.047, 0.032, 0.012))][::1],
                       q.sage)
            f.box(0, 0, 0.004, 0.075, 0.056, 0.026, q.sage)
        else:
            f.cable([(0, -0.013, -0.09), (0, 0, 0.02), (0, 0.013, -0.09)], 0.008, q.steel, 5)
            body = [(-0.075, 0.012, 0.01), (-0.11, 0.041, 0.017), (-0.23, 0.067, 0.021), (-0.36, 0.049, 0.015),
                    (-0.43, 0.017, 0.008), (-0.485, 0.049, 0.004)]
            f.loft([oval(0, 0, z, a, b, 9) for z, a, b in body], q.silver if i % 2 else q.linen)
    q.solid(0, 0, 1.63, 1.84, 0.23, 0.56)
    tub = q.moved(0.41, 0.0)
    tub.lathe([(FOOT, 0.249), (0.045, 0.263), (0.302, 0.298), (0.329, 0.314), (0.342, 0.305), (0.316, 0.281),
               (0.253, 0.273)], q.blue, 20)
    tub.drum(0, 0, 0.259, 0.279, 0.279, 0.019, q.slip, 20)
    tub.drum(0, 0, 0.151, 0.291, 0.291, 0.384, -1, 10, True)
    basket = q.moved(-0.42, 0.02, yaw=17)
    basket.taper(0, 0, 0, 0.55, 0.41, 0.13, [(FOOT, 0.04), (0.03, 0.03), (0.23, 0.0), (0.261, 0.0), (0.257, 0.019), (0.15, 0.03)],
                 q.hide, n=3)
    for z in (0.05, 0.11, 0.17):
        basket.rim(0, 0, z, 0.496 + 0.3 * (z - 0.03), 0.356 + 0.3 * (z - 0.03), 0.017, 0.13, 0.027, q.timber, 3)
    basket.box(0, 0, 0.172, 0.486, 0.35, 0.03, q.silver, cut=0.1, segments=2)
    basket.solid(0, 0, 0.11, 0.54, 0.4, 0.3, cut=0.1)


def flatcart(m):
    """Half-unloaded lifter with a level clear end where a box can be set down."""
    q = m.moved(y=0.51)
    for yaw in (0, 180):
        side = q.moved(yaw=yaw)
        for x in (-0.70, 0.70):
            tire = side.moved(x, -0.365)
            _wheel(tire, 0.188, q.blue, 12)
            tire.solid(0, 0.046, 0.153, 0.341, 0.216, 0.334, cut=0.059)
        side.box(0, -0.443, 0.426, 1.806, 0.084, 0.103, q.blue, cut=0.031)
        side.box(0, -0.483, 0.424, 0.46, 0.016, 0.021, q.arc)
    q.taper(0, 0, 0, 1.93, 0.931, 0.111, [(0.289, 0.081), (0.381, 0.021), (0.487, 0), (BED, 0.021)], q.graphite, n=3)
    # The deck itself is one plane. The edge strips stand clear of the load.
    q.solid(0, 0, 0.5 * (BED + 0.31), 1.93, 0.931, BED - 0.31)
    for x, y, w, d, h, coat, turn in ((0.53, 0.14, 0.61, 0.46, 0.37, q.hull, 2), (0.49, -0.24, 0.47, 0.26, 0.22, q.orange, -5)):
        c = q.moved(x, y, BED, yaw=turn)
        c.taper(0, 0, 0, w, d, 0.045, [(-0.006, 0.016), (0.027, 0), (h - 0.07, 0), (h - 0.06, 0.009)], coat, n=2)
        c.taper(0, 0, 0, w + 0.008, d + 0.008, 0.049, [(h - 0.067, 0), (h - 0.012, 0), (h, 0.014)], q.graphite, n=2)
        for s in (-1, 1):
            c.box(s * w * 0.29, 0, h * 0.5, 0.041, d + 0.021, h + 0.008, q.tire, cut=0.004)
        c.solid(0, 0, h * 0.5, w, d, h)
    roll = q.moved(0.52, 0.14, BED + 0.456).section()
    roll.drum(0, 0, 0, 0.093, 0.093, 0.51, q.hide, 14)
    for s in (-0.16, 0.16):
        roll.drum(0, 0, s, 0.098, 0.098, 0.031, q.tire, 14)
    side = [(0.91, 0.27, 0.49), (0.945, 0.27, 1.09), (0.945, 0.24, 1.206), (0.945, 0.17, 1.236)]
    q.cable(side + [(x, -y, z) for x, y, z in reversed(side)], 0.035, q.steel, 8)
    q.beam((0.945, -0.11, 1.236), (0.945, 0.11, 1.236), 0.054, q.tire, n=9)
    q.solid(0.94, 0, 0.9, 0.06, 0.58, 0.74)


def cabinet(m):
    """A street junction standing open with its loom drawn out for a repair."""
    q = m.moved(y=0.33)
    q.taper(0, 0, 0, 0.93, 0.43, 0.04, [(FOOT, 0), (0.083, 0), (0.097, 0.017)], q.graphite)
    q.solid(0, 0, 0.03, 0.93, 0.43, 0.144)
    face = PLATE - 0.33
    q.box(0, 0.186, 1.055, 0.887, 0.041, 1.95, q.hull, cut=0.008)
    for s in (-1, 1):
        q.box(s * 0.431, 0.03, 1.055, 0.037, 0.35, 1.95, q.hull, cut=0.01)
    q.box(0, 0.02, 2.017, 0.921, 0.401, 0.047, q.hull, cut=0.024, segments=2)
    q.box(0, 0.0, 0.119, 0.857, 0.35, 0.061, q.graphite)
    # The equipment back is one clear flat plate for the engine's reach probe.
    q.box(0, 0.5 * (face + 0.17), 1.06, 0.834, 0.17 - face, 1.79, q.graphite)
    q.solid(0, 0.5 * (face + 0.206), 1.055, 0.90, 0.206 - face, 1.95)
    f = q.elevation(0, face, 0)
    for j in range(4):
        z = 1.79 - 0.105 * j - (0.44 if j > 1 else 0)
        f.moved(0, z).plate(0.705, 0.079, 0.035, q.steel, 0.011)
        for i in range(8):
            f.box(-0.301 + i * 0.086, z, 0.037, 0.051, 0.041, 0.021, q.orange if (i * 3 + j) % 7 == 0 else q.tire, cut=0.007)
    f.moved(0, 0.79).plate(0.62, 0.35, 0.042, q.hull, 0.029)
    for i in range(3):
        f.drum(-0.19 + i * 0.19, 0.83, 0.049, 0.058, 0.058, 0.023, q.graphite, 14)
        f.box(-0.19 + i * 0.19, 0.83, 0.064, 0.012, 0.071, 0.017, q.orange)
    f.box(0, 0.69, 0.043, 0.38, 0.021, 0.009, q.arc)
    for i in range(7):
        x = -0.27 + 0.085 * i
        coat = (q.orange, q.blue, q.tire)[i % 3]
        f.cable(cubic((x, 1.665, 0.012), (x + 0.05, 1.55, 0.05), (x * 0.5 - 0.09, 1.51, 0.043), (x * 0.4 - 0.1, 1.335, 0.024), 6),
                0.014, coat, 5)
    drop = cubic((-0.17, 1.33, 0.018), (-0.21, 1.1, 0.12), (-0.33, 0.77, 0.2), (-0.31, 0.02, 0.19), 9)
    for i in range(3):
        f.cable([(x + 0.017 * i, y, z + 0.012 * i) for x, y, z in drop], 0.017, (q.orange, q.blue, q.tire)[i], 5)
    # One leaf is folded right back along the pavement.
    leaf = q.moved(0.449, -0.13, 0, yaw=-38)
    leaf = q.moved(0.44, -0.14)
    leaf.box(0.021, -0.03, 1.055, 0.031, 0.29, 1.86, q.blue, cut=0.008)
    for z in (0.38, 1.05, 1.72):
        leaf.drum(0.0, 0.115, z, 0.021, 0.021, 0.111, q.steel, 8)
    for i in range(9):
        leaf.box(0.041, -0.03, 0.31 + 0.043 * i, 0.013, 0.198, 0.017, q.graphite)
    q.solid(0.461, -0.03, 1.055, 0.036, 0.44, 1.9)
    tool = q.moved(-0.42, -0.215, 0, yaw=8)
    tool.box(0, 0, 0.081, 0.29, 0.17, 0.244, q.orange, cut=0.03, segments=2)
    eye(tool.moved(z=0.198), 0.19, 0.093, q.tire)
    tool.solid(0, 0, 0.081, 0.29, 0.17, 0.244)
