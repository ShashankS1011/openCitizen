"""Other households, other habits: further editions of the commonest fittings.

An edition keeps the footprint, the slots and the height limit of its role.
It is another set of objects and not only another paint.
"""

from __future__ import annotations

from math import cos, pi, sin, tau

from ...nightlane.metal import cubic
from ..streetgoods.hardware import rag
from ..verge.hardware import FOOT, cup, pot
from ..verge.plants import blossoms, bush, fringe, rosette, trail
from .social import _stool
from .trade import _crate, _hanging


def herbs(m):
    """Kitchen herbs on a two-step ladder, cut every morning, and a watering can."""
    q = m.moved(y=0.44)
    for x in (-0.69, 0.69):
        q.beam((x, -0.13, FOOT), (x, 0.36, 0.86), 0.041, q.timber)
        q.beam((x, 0.37, FOOT), (x, 0.37, 0.86), 0.041, q.timber)
        q.beam((x, 0.0, 0.232), (x, 0.38, 0.232), 0.031, q.timber)
    for z, y, d in ((0.27, 0.06, 0.25), (0.56, 0.235, 0.22), (0.85, 0.37, 0.18)):
        q.box(0, y, z, 1.46, d, 0.033, q.timber, cut=0.012)
        for i in range(5 if z < 0.8 else 4):
            x = -0.56 + i * (0.28 if z < 0.8 else 0.373) + 0.013 * sin(i * 2.7 + 9 * z)
            f = q.moved(x, y - 0.01, z + 0.021)
            coat = (q.oxide, q.enamel, q.oxide, q.slip, q.oxide)[(i + int(9 * z)) % 5]
            size = 0.077 + 0.009 * sin(i + z)
            root = pot(f, size, 0.118, coat, n=10)
            k = int(i * 3 + 20 * z)
            if k % 3 == 0:
                rosette(f, 0, 0, root, 0.105, 0.17, k, n=8, broad=True)
            elif k % 3 == 1:
                bush(f, 0, 0, root, 0.22, 0.1, k, stems=2, levels=3)
            else:
                rosette(f, 0, 0, root, 0.13, 0.25, k, n=11)
    q.solid(0, 0.18, 0.28, 1.46, 0.46, 0.6)
    q.solid(0, 0.34, 0.8, 1.46, 0.2, 0.46)
    can = q.moved(0.39, -0.28, yaw=24)
    can.lathe([(FOOT, 0.105), (0.01, 0.115), (0.19, 0.103), (0.206, 0.108), (0.203, 0.08), (0.17, 0.078)], q.enamel, 14)
    can.drum(0, 0, 0.171, 0.083, 0.083, 0.012, q.tire, 12)
    can.cable([(0.095, 0, 0.05), (0.19, 0, 0.12), (0.255, 0, 0.235)], 0.026, q.enamel, 7)
    can.cable(cubic((-0.1, 0, 0.17), (-0.21, 0, 0.23), (-0.19, 0, 0.05), (-0.105, 0, 0.055), 7), 0.016, q.brass, 6)
    can.drum(0, 0, 0.08, 0.112, 0.112, 0.25, -1, 8, True)


def reeds(m):
    """Tall reeds in cut-down fuel drums, with a creeper on a bent rod."""
    q = m.moved(y=0.47)
    rows = ((-0.48, 0.07, 0.232, 0.52, q.graphite, q.orange), (0.05, 0.13, 0.205, 0.40, q.hull, q.steel),
            (0.51, -0.03, 0.225, 0.31, q.oxide, q.steel))
    for i, (x, y, r, h, coat, band) in enumerate(rows):
        f = q.moved(x, y, yaw=20 * i)
        f.lathe([(FOOT, r * 0.97), (0.0, r), (h * 0.33, r), (h * 0.35, r + 0.012), (h * 0.38, r), (h - 0.02, r),
                 (h, r + 0.014), (h + 0.004, r - 0.012), (h - 0.05, r - 0.016)], coat, 18)
        f.ring(0, 0, h * 0.66, r + 0.001, r + 0.001, 0.016, 0.052, band, 18)
        f.drum(0, 0, h - 0.047, r - 0.013, r - 0.013, 0.014, q.tire, 16)
        f.drum(0, 0, h * 0.47, r, r, h + 0.07, -1, 9, True)
        root = h - 0.043
        if i == 0:
            for j in range(3):
                bush(f, 0.09 * cos(2.1 * j), 0.09 * sin(2.1 * j), root, 0.63 - 0.09 * j, 0.15, j + 3, stems=2, levels=4)
        elif i == 1:
            hoop = cubic((-0.13, 0, root - 0.02), (-0.18, 0, root + 0.9), (0.18, 0, root + 0.9), (0.13, 0, root - 0.02), 12)
            f.cable(hoop, 0.014, q.brass, 6)
            for j in (2, 4, 6, 8, 10):
                f.moved(*hoop[j]).drum(0, 0, 0, 0.041, 0.041, 0.06, q.sage, 8)
                rosette(f, *hoop[j], 0.115, 0.12, j, n=7)
            blossoms(f, 0, 0, root, 0.56, 4, q.wine, n=3)
            rosette(f, 0, 0, root, 0.17, 0.2, 5, n=9, broad=True)
        else:
            fringe(f, 0, 0, root, 0.24, 0.43, 6, n=15)
            rosette(f, 0, 0, root, 0.2, 0.4, 8, n=11)


def quilts(m):
    """Two heavy quilts turned over a trestle, and the beater hung beside them."""
    q = m.moved(y=0.42)
    for x in (-0.73, 0.73):
        for y in (-0.27, 0.27):
            q.beam((x, y, FOOT), (x, y * 0.09, 1.09), 0.039, q.timber)
        q.beam((x, -0.17, 0.42), (x, 0.17, 0.42), 0.027, q.timber)
        q.solid(x, 0, 0.53, 0.06, 0.52, 1.14)
    q.beam((-0.79, 0, 1.097), (0.79, 0, 1.097), 0.049, q.timber)
    for i, (x, w, h, coat, trim) in enumerate(((-0.36, 0.63, 0.71, q.indigo, q.linen), (0.33, 0.58, 0.60, q.wine, q.honey))):
        f = q.moved(x, 0, 1.129, yaw=1.5 - 3 * i)
        rows = []
        # Padded channels run across, over the beam and down both sides.
        path = [(-0.078, -h), (-0.083, -h * 0.72), (-0.079, -h * 0.44), (-0.069, -h * 0.17), (-0.044, 0.004),
                (0.0, 0.028), (0.044, 0.004), (0.069, -h * 0.17), (0.079, -h * 0.41), (0.083, -h * 0.66), (0.078, -h * 0.87)]
        n = 13
        for k in range(n + 1):
            u = w * (k / n - 0.5)
            puff = 0.017 * abs(sin(pi * k * 0.5))
            out = [(u, y + puff * (y / 0.083), z + (puff if abs(y) < 0.05 else 0)) for y, z in path]
            inn = [(u, y * 0.52, z - (0.026 if abs(y) < 0.05 else 0)) for y, z in reversed(path)]
            rows.append(out + inn)
        f.loft(rows, coat)
        for s, low in ((-1, -h), (1, -h * 0.87)):
            f.box(0, s * 0.07, low + 0.021, w + 0.012, 0.073, 0.052, trim, cut=0.012)
        f.solid(0, 0, -h * 0.48, w, 0.2, h)
    b = q.moved(0.755, -0.12, 0.62)
    b.cable([(0, 0, 0.31), (0, 0, 0.0)], 0.014, q.timber, 6)
    b.section(0, 0, -0.09).ring(0, 0, 0, 0.09, 0.09, 0.013, 0.013, q.timber, 14)
    b.cable([(-0.0, -0.06, -0.15), (0, 0.06, -0.03)], 0.011, q.timber, 5)
    b.cable([(-0.0, 0.06, -0.15), (0, -0.06, -0.03)], 0.011, q.timber, 5)
    b.beam((0, 0.0, 0.3), (-0.02, 0.06, 0.32), 0.013, q.brass)


def workwear(m):
    """Shift clothes drying on their hangers over a drip tray."""
    q = m.moved(y=0.42)
    for x in (-0.74, 0.74):
        q.beam((x, 0, FOOT), (x, 0, 1.19), 0.033, q.graphite, n=8)
        q.box(x, 0, -0.012, 0.075, 0.67, 0.052, q.graphite, cut=0.018)
        q.solid(x, 0, 0.56, 0.075, 0.6, 1.2)
    q.beam((-0.76, 0, 1.178), (0.76, 0, 1.178), 0.029, q.steel, n=8)
    kit = ((-0.55, 0.72, q.orange, q.graphite), (-0.33, 0.77, q.orange, q.graphite), (-0.07, 0.62, q.indigo, q.steel),
           (0.16, 0.66, q.indigo, q.steel), (0.41, 0.81, q.hide, q.graphite), (0.6, 0.55, q.linen, q.graphite))
    for i, (x, h, coat, hem) in enumerate(kit):
        _hanging(q.moved(x, 0, 1.151, yaw=11 * sin(2.3 * i + 1)), 0.49 + 0.03 * cos(3 * i), h, coat, hem, i + 5)
    q.solid(0, 0, 0.79, 1.34, 0.4, 0.72)
    q.taper(0, 0, 0, 1.36, 0.5, 0.07, [(FOOT, 0.03), (0.01, 0.01), (0.072, 0), (0.076, 0.012), (0.03, 0.022)], q.steel, n=2)
    q.solid(0, 0, 0.02, 1.36, 0.5, 0.1)
    for x, y, a in ((-0.43, -0.06, 8), (-0.29, -0.03, -7), (0.35, 0.02, 14)):
        g = q.moved(x, y, 0.027, yaw=a)
        g.taper(0, 0, 0, 0.105, 0.271, 0.045, [(-0.01, 0.006), (0.031, 0), (0.044, 0.01)], q.tire, n=2)
        g.taper(0, 0.05, 0, 0.099, 0.142, 0.042, [(0.03, 0.004), (0.13, 0.012), (0.218, 0.009), (0.213, 0.021)], q.hide, n=2)


def parcels(m):
    """A lidded delivery chest, today's parcels on it and a rolled mat."""
    q = m.moved(y=0.37)
    q.box(-0.17, 0.05, 0.236, 0.88, 0.49, 0.44, q.hull, cut=0.045, segments=2)
    for x in (-0.53, 0.19):
        q.box(x, 0.05, -0.004, 0.085, 0.43, 0.077, q.tire, cut=0.015)
    q.box(-0.17, 0.046, 0.469, 0.92, 0.525, 0.045, q.blue, cut=0.05, segments=2)
    q.box(-0.17, -0.205, 0.352, 0.17, 0.028, 0.062, q.graphite, cut=0.013)
    q.box(-0.17, -0.217, 0.361, 0.085, 0.014, 0.012, q.jade, cut=0.003)
    for x in (-0.47, 0.13):
        q.box(x, -0.2, 0.446, 0.055, 0.031, 0.075, q.steel, cut=0.01)
    q.solid(-0.17, 0.05, 0.22, 0.92, 0.525, 0.54)
    goods = ((-0.38, 0.07, 0.35, 0.29, 0.19, q.hide, 7), (0.05, 0.05, 0.29, 0.26, 0.13, q.linen, -9),
             (-0.41, 0.06, 0.22, 0.2, 0.12, q.wine, -14))
    z = {0: 0.487, 1: 0.487, 2: 0.673}
    for i, (x, y, w, d, h, coat, a) in enumerate(goods):
        f = q.moved(x, y, z[i], yaw=a)
        f.box(0, 0, h * 0.5, w, d, h + 0.007, coat, cut=0.014)
        f.box(0, 0, h * 0.5 + 0.001, w + 0.006, 0.026, h + 0.013, q.graphite)
        if i != 1:
            f.box(0.02, 0, h * 0.5 + 0.001, 0.026, d + 0.006, h + 0.013, q.graphite)
        f.solid(0, 0, h * 0.5, w, d, h)
    # A tall parcel does not fit and leans in its own stand.
    t = q.moved(0.52, 0.09)
    t.ring(0, 0, 0.0, 0.129, 0.129, 0.03, 0.084, q.graphite, 14)
    t.drum(0, 0, 0.0, 0.127, 0.127, 0.06, q.tire, 14)
    for x, y, r, h, coat in ((-0.034, 0.02, 0.055, 0.83, q.hide), (0.055, -0.02, 0.043, 0.67, q.linen)):
        g = t.moved(x, y, 0.01)
        g.drum(0, 0, h * 0.5, r, r, h, coat, 12)
        for k in (0.07, 0.93):
            g.drum(0, 0, h * k, r + 0.006, r + 0.006, 0.045, q.graphite, 12)
    t.solid(0, 0, 0.4, 0.26, 0.26, 0.86)


def bottles(m):
    """Empties back in their crate, a broom and garden clogs by the step."""
    q = m.moved(y=0.37)
    f = q.moved(-0.4, 0.04, FOOT + 0.004)
    _crate(f, 0.5, 0.4, 0.27, q.sage)
    f.solid(0, 0, 0.13, 0.5, 0.4, 0.27)
    for i in range(4):
        for j in range(3):
            if (i, j) in ((1, 0), (3, 2)):
                continue
            b = f.moved(-0.171 + i * 0.114, -0.12 + j * 0.12, 0.031)
            b.lathe([(-0.006, 0.036), (0.008, 0.043), (0.19, 0.043), (0.235, 0.019), (0.291, 0.018), (0.298, 0.022), (0.312, 0.021)],
                    (q.enamel, q.jade, q.enamel)[(i * 2 + j) % 3], 9)
    # A drained slab with three pairs. The nearest pair was kicked off.
    q.box(0.27, 0.02, -0.004, 0.72, 0.6, 0.053, q.slip, cut=0.04, segments=2)
    q.solid(0.27, 0.02, -0.004, 0.72, 0.6, 0.053)
    for i, (x, y, a, coat) in enumerate(((0.05, 0.13, 180, q.sage), (0.17, 0.14, 176, q.sage), (0.31, 0.14, 183, q.honey),
                                          (0.42, 0.13, 180, q.honey), (0.12, -0.17, 31, q.hide), (0.29, -0.13, -18, q.hide))):
        g = q.moved(x, y, 0.024, yaw=a)
        g.taper(0, 0, 0, 0.1, 0.261, 0.045, [(-0.006, 0.006), (0.027, 0), (0.037, 0.008)], q.timber, n=2)
        g.taper(0, -0.046, 0, 0.102, 0.15, 0.044, [(0.02, 0), (0.063, 0.012), (0.082, 0.032)], coat, n=2)
    s = q.moved(0.6, 0.19)
    s.beam((0, 0, 0.23), (-0.05, 0.1, 1.09), 0.023, q.timber, n=8)
    s.taper(0, 0, 0, 0.17, 0.065, 0.02, [(0.2, 0.013), (0.23, 0), (0.275, 0.021)], q.graphite, n=2)
    for i in range(6):
        x = -0.063 + i * 0.025
        s.beam((x, 0, 0.215), (x * 1.55, -0.03, 0.021), 0.027, q.honey, 0.043)
    s.box(-0.052, 0.113, 0.52, 0.09, 0.04, 1.13, q.graphite, cut=0.012)
    s.solid(-0.02, 0.05, 0.54, 0.17, 0.17, 1.12)


def tank(m):
    """A slim steel store on legs with a sight glass and a filling ledge."""
    q = m.moved(y=0.44)
    body = q.moved(-0.1, 0.1)
    for a in (45, 135, 225, 315):
        c, s = cos(a * pi / 180), sin(a * pi / 180)
        body.beam((0.235 * c, 0.235 * s, FOOT), (0.235 * c, 0.235 * s, 0.55), 0.036, q.graphite)
        body.drum(0.235 * c, 0.235 * s, -0.006, 0.043, 0.043, 0.05, q.tire, 9)
    body.lathe([(0.437, 0.03), (0.452, 0.17), (0.505, 0.252), (0.56, 0.272), (1.33, 0.272), (1.39, 0.247), (1.439, 0.16), (1.453, 0.03)],
               q.steel, 24)
    for z in (0.585, 0.94, 1.305):
        body.ring(0, 0, z, 0.275, 0.275, 0.013, 0.031, q.graphite, 24)
    body.drum(0, 0, 0.94, 0.274, 0.274, 1.03, -1, 10, True)
    body.solid(0, 0, 0.2, 0.42, 0.42, 0.5)
    body.lathe([(1.44, 0.075), (1.49, 0.075), (1.494, 0.096), (1.532, 0.09), (1.54, 0.03)], q.orange, 16)
    g = body.moved(0.17, -0.232)
    g.beam((0, 0, 0.62), (0, 0, 1.26), 0.031, q.enamel, n=8)
    g.beam((0, -0.004, 0.63), (0, -0.004, 1.03), 0.036, q.blue, n=8)
    for z in (0.62, 1.265):
        g.box(0, 0.011, z, 0.052, 0.067, 0.052, q.brass, cut=0.013)
    tap = body.elevation(-0.05, -0.262, 0.67)
    tap.drum(0, 0, 0.0, 0.037, 0.037, 0.05, q.brass, 10)
    tap.cable([(0, 0, 0), (0, 0, 0.075), (0, -0.02, 0.1), (0, -0.062, 0.102)], 0.027, q.brass, 7)
    tap.box(0, 0.017, 0.056, 0.09, 0.016, 0.019, q.orange, cut=0.005)
    # Ledge under the tap with a filled can and one cup.
    q.box(-0.12, -0.262, 0.297, 0.55, 0.25, 0.031, q.graphite, cut=0.03, segments=2)
    for x in (-0.33, 0.09):
        q.beam((x, -0.17, 0.29), (x, 0.02, 0.09), 0.025, q.graphite)
    q.solid(-0.12, -0.262, 0.297, 0.55, 0.25, 0.04)
    c = q.moved(-0.16, -0.262, 0.312)
    c.lathe([(-0.003, 0.07), (0.02, 0.083), (0.14, 0.075), (0.19, 0.041), (0.216, 0.043), (0.213, 0.03)], q.enamel, 12)
    c.cable(cubic((-0.05, 0, 0.18), (-0.06, 0, 0.29), (0.06, 0, 0.29), (0.05, 0, 0.18), 7), 0.011, q.graphite, 5)
    cup(q.moved(0.05, -0.27, 0.313, yaw=50), q.orange)
    # Down pipe from the roof side.
    q.cable([(0.36, 0.23, FOOT), (0.36, 0.23, 1.36), (0.33, 0.21, 1.45), (0.23, 0.18, 1.485), (-0.03, 0.12, 1.487)], 0.045, q.graphite, 8)
    q.solid(0.36, 0.23, 0.7, 0.06, 0.06, 1.46)


def pump(m):
    """A cast lever pump over a stone basin, rubbed bright at the handle."""
    q = m.moved(y=0.43)
    q.taper(-0.1, -0.02, 0, 0.8, 0.7, 0.16, [(FOOT, 0.03), (0.03, 0.03), (0.1, 0.055), (0.33, 0.02), (0.39, 0), (0.425, 0.014),
                                        (0.42, 0.07), (0.22, 0.1)], q.slip, n=3)
    q.taper(-0.1, -0.02, 0, 0.61, 0.51, 0.11, [(0.21, 0), (0.33, 0)], q.blue, n=3)
    q.solid(-0.1, -0.02, 0.2, 0.8, 0.7, 0.46)
    p = q.moved(0.3, 0.17)
    p.lathe([(FOOT, 0.111), (0.03, 0.115), (0.06, 0.082), (0.5, 0.068), (0.53, 0.086), (0.57, 0.086), (0.6, 0.071), (1.04, 0.071),
             (1.07, 0.096), (1.12, 0.093), (1.15, 0.055), (1.2, 0.024)], q.oxide, 16)
    p.drum(0, 0, 0.55, 0.1, 0.1, 1.2, -1, 8, True)
    p.cable([(-0.03, -0.02, 0.86), (-0.17, -0.09, 0.88), (-0.25, -0.13, 0.84), (-0.267, -0.139, 0.74)], 0.056, q.oxide, 9)
    p.moved(-0.267, -0.139, 0.735).ring(0, 0, 0, 0.034, 0.034, 0.013, 0.03, q.brass, 10)
    p.beam((0, 0, 1.16), (0, 0, 1.31), 0.025, q.steel, n=7)
    p.cable(cubic((-0.06, 0.02, 1.27), (0.05, 0, 1.36), (0.12, -0.05, 1.26), (0.13, -0.1, 0.79), 9), 0.026, q.graphite, 7)
    p.moved(0.13, -0.1, 0.785).lathe([(-0.05, 0.01), (-0.03, 0.026), (0.01, 0.019), (0.05, 0.015)], q.brass, 9)
    p.solid(0.09, -0.06, 1.06, 0.12, 0.13, 0.55)
    # Bucket waiting on the wide rim and moss at the splashed foot.
    b = q.moved(-0.36, 0.13, 0.413)
    b.lathe([(-0.004, 0.077), (0.012, 0.081), (0.165, 0.107), (0.176, 0.113), (0.172, 0.099), (0.11, 0.092)], q.timber, 14)
    b.drum(0, 0, 0.113, 0.092, 0.092, 0.01, q.tire, 12)
    b.cable(cubic((-0.103, 0, 0.16), (-0.12, 0, 0.29), (0.12, 0, 0.29), (0.103, 0, 0.16), 8), 0.009, q.steel, 5)
    b.ring(0, 0, 0.05, 0.09, 0.09, 0.009, 0.017, q.brass, 14)
    fringe(q, 0.37, -0.16, 0.0, 0.12, 0.14, 12, n=9)
    q.box(0.36, -0.13, -0.014, 0.21, 0.24, 0.041, q.slip, cut=0.05, segments=2)


def tiles(m):
    """The long afternoon game: a tray of tiles, a score rail and warm cushions."""
    q = m.moved(y=0.49)
    for x, cloth in ((-0.68, q.indigo), (0.68, q.honey)):
        _stool(q.moved(x), cloth, q.graphite)
    for x in (-0.21, 0.21):
        for y in (-0.24, 0.24):
            q.beam((x * 1.15, y * 1.1, FOOT), (x, y, 0.68), 0.043, q.timber)
    q.box(0, 0, 0.17, 0.44, 0.5, 0.024, q.timber, cut=0.02)
    q.solid(0, 0, 0.33, 0.46, 0.55, 0.74)
    q.box(0, 0, 0.69, 0.69, 0.74, 0.045, q.timber, cut=0.045, segments=2)
    q.solid(0, 0, 0.697, 0.69, 0.74, 0.044)
    q.box(0, 0, 0.7135, 0.58, 0.62, 0.011, q.fabric, cut=0.03, segments=2)
    for s in (-1, 1):
        q.box(s * 0.312, 0, 0.722, 0.024, 0.6, 0.03, q.brass, cut=0.007)
        # Hidden hands stand on edge before each player.
        for k in range(9):
            q.moved(s * 0.232, -0.2 + k * 0.05, 0.718).box(0, 0, 0.026, 0.021, 0.043, 0.056, q.linen, cut=0.005)
            q.moved(s * 0.219, -0.2 + k * 0.05, 0.718).box(0, 0, 0.026, 0.009, 0.041, 0.054, q.wine if s < 0 else q.indigo, cut=0.003)
    for k, (x, y, a) in enumerate(((-0.08, -0.12, 9), (-0.03, -0.05, 3), (0.02, 0.02, -5), (0.05, 0.1, 80), (-0.07, 0.14, 40),
                                    (0.1, -0.16, 64), (-0.12, 0.04, 21), (0.12, 0.17, 12))):
        t = q.moved(x, y, 0.718, yaw=a)
        t.box(0, 0, 0.008, 0.041, 0.056, 0.021, q.linen, cut=0.005)
        t.drum(0, 0, 0.0195, 0.009, 0.009, 0.004, q.wine if k % 2 else q.indigo, 7)
    pot_ = q.moved(0.03, 0.271, 0.7135, yaw=30)
    pot_.lathe([(-0.002, 0.045), (0.02, 0.064), (0.07, 0.066), (0.105, 0.036), (0.112, 0.04), (0.126, 0.018), (0.144, 0.014)], q.oxide, 12)
    pot_.cable([(0.055, 0, 0.05), (0.091, 0, 0.07), (0.106, 0, 0.105)], 0.014, q.oxide, 6)


def boards(m):
    """Folding scooters stood up in a hooped rack, one charging, one with a basket."""
    q = m.moved(y=0.44)
    q.box(0, 0.17, -0.006, 1.76, 0.38, 0.066, q.graphite, cut=0.05, segments=2)
    q.solid(0, 0.17, -0.006, 1.76, 0.38, 0.066)
    for i, (x, coat, h) in enumerate(((-0.6, q.wine, 0.93), (-0.02, q.hull, 0.97), (0.57, q.indigo, 0.91))):
        f = q.moved(x, 0, yaw=(3, -4, 5)[i])
        hoop = f.moved(0.13, 0.19)
        hoop.cable([(0, -0.15, 0.01), (0, -0.15, 0.42), (0, -0.09, 0.505), (0, 0.09, 0.505), (0, 0.15, 0.42), (0, 0.15, 0.01)],
                   0.028, q.steel, 8)
        for y, r in ((-0.265, 0.092), (0.29, 0.092)):
            w = f.section(0, y, 0.052)
            w.drum(0, 0, 0, r, r, 0.043, q.tire, 18)
            w.drum(0, 0, 0, r * 0.62, r * 0.62, 0.055, q.steel, 12)
        f.box(0, 0.03, 0.116, 0.135, 0.47, 0.042, coat, cut=0.03, segments=2)
        f.box(0, 0.03, 0.1385, 0.108, 0.39, 0.009, q.tire, cut=0.02)
        f.beam((0, 0.2, 0.12), (0, 0.29, 0.054), 0.043, q.graphite)
        f.beam((0, -0.265, 0.052), (0, -0.205, 0.26), 0.041, q.graphite)
        f.beam((0, -0.19, 0.12), (0, -0.212, 0.23), 0.057, coat)
        f.beam((0, -0.216, 0.2), (0, -0.09, h - 0.07), 0.036, q.steel, n=8)
        f.beam((-0.2, -0.083, h - 0.05), (0.2, -0.083, h - 0.05), 0.026, q.graphite, n=8)
        for s in (-1, 1):
            f.beam((s * 0.12, -0.083, h - 0.05), (s * 0.225, -0.083, h - 0.05), 0.038, q.tire, n=8)
        f.box(0, -0.1, h - 0.05, 0.07, 0.05, 0.05, q.graphite, cut=0.013)
        f.solid(0, 0.01, 0.1, 0.14, 0.7, 0.2)
        f.solid(0, -0.14, h * 0.55, 0.3, 0.17, h * 0.85)
        if i == 1:
            b = f.moved(0, -0.255, 0.55)
            b.taper(0, 0, 0, 0.29, 0.19, 0.05, [(0.0, 0.03), (0.018, 0.02), (0.17, 0), (0.187, 0), (0.183, 0.013), (0.05, 0.026)], q.honey, n=2)
            b.taper(0, 0, 0, 0.24, 0.14, 0.04, [(0.03, 0.0), (0.12, 0.01), (0.2, 0.05)], q.linen, n=2)
            f.beam((0, -0.15, 0.61), (0, -0.2, 0.61), 0.032, q.graphite)
        if i == 2:
            f.cable(cubic((0.0, 0.1, 0.13), (0.03, 0.16, 0.36), (0.1, 0.05, 0.4), (0.13, 0.04, 0.43), 7), 0.014, q.orange, 6)


def jars(m):
    """Pickles and preserved fruit under cloth caps, with the brine still warm."""
    for i, (x, y, r, h, coat, cap) in enumerate(((-0.5, 0.36, 0.197, 0.55, m.oxide, m.linen), (-0.02, 0.41, 0.229, 0.63, m.slip, m.wine),
                                                 (0.49, 0.37, 0.206, 0.50, m.oxide, m.indigo))):
        q = m.moved(x, y)
        q.lathe([(FOOT, r * 0.63), (0.0, r * 0.68), (h * 0.35, r * 0.97), (h * 0.58, r), (h * 0.82, r * 0.79), (h * 0.9, r * 0.71),
                 (h * 0.96, r * 0.75)], coat, 20)
        q.ring(0, 0, h * 0.66, r * 0.975, r * 0.975, 0.012, 0.018, m.brass, 20)
        q.drum(0, 0, h * 0.5, r * 0.96, r * 0.96, h * 1.1, -1, 9, True)
        # The cloth is gathered under a cord.
        rings = [[(k * r * (1 + w * sin(8 * a)) * cos(a), k * r * (1 + w * sin(8 * a)) * sin(a), z) for a in (tau * j / 24 for j in range(24))]
                 for z, k, w in ((h * 0.79, 0.96, 0.05), (h * 0.9, 0.78, 0.012), (h * 0.985, 0.79, 0.0), (h * 1.03, 0.62, 0.0), (h * 1.045, 0.1, 0.0))]
        q.loft(rings, cap)
        q.ring(0, 0, h * 0.905, r * 0.795, r * 0.795, 0.011, 0.014, m.brass, 20)
    q = m.moved(y=0.70)
    for x in (-0.69, 0.69):
        q.beam((x, 0.05, FOOT), (x, 0.05, 0.86), 0.045, q.timber)
        q.solid(x, 0.05, 0.41, 0.045, 0.045, 0.9)
    q.box(0, 0.01, 0.856, 1.47, 0.2, 0.031, q.timber, cut=0.012)
    q.solid(0, 0.01, 0.856, 1.47, 0.2, 0.04)
    for i in range(8):
        f = q.moved(-0.61 + i * 0.174, 0.004 + 0.012 * sin(2.2 * i), 0.871)
        h = (0.105, 0.128, 0.093)[i % 3]
        f.lathe([(-0.002, 0.041), (0.01, 0.052), (h * 0.8, 0.052), (h * 0.93, 0.04), (h, 0.041)],
                (q.honey, q.sage, q.wine, q.honey, q.enamel)[i % 5], 11)
        f.lathe([(h - 0.006, 0.046), (h + 0.012, 0.047), (h + 0.018, 0.03)], q.brass, 11)


def rolls(m, w=1.4, d=0.86):
    """Cloth on tubes, a coil of hose and one strapped case, waiting for the cart."""
    q = m.moved(y=d * 0.5)
    for y in (-0.26, 0.0, 0.26):
        q.box(0, y * d / 0.8, -0.002, w * 0.92, 0.085, 0.08, q.timber, cut=0.008)
    for k in range(6):
        q.box(w * (-0.41 + 0.164 * k), 0, 0.047, 0.127, d * 0.88, 0.026, q.timber, cut=0.006)
    q.solid(0, 0, 0.01, w * 0.94, d * 0.88, 0.1)
    rows = ((-0.2, 0.17, q.wine), (0.0, 0.17, q.linen), (0.2, 0.17, q.indigo), (-0.1, 0.33, q.honey), (0.1, 0.33, q.sage))
    for i, (y, z, coat) in enumerate(rows):
        f = q.moved(-w * 0.13, y * d / 0.8, z - 0.012).section(0, 0, 0)
        n = w * 0.58 - 0.03 * (i % 3)
        f.drum(0, 0, 0, 0.099, 0.099, n, coat, 16)
        f.drum(0, 0, 0, 0.034, 0.034, n + 0.05, q.hide, 10)
    q.solid(-w * 0.13, 0, 0.25, w * 0.6, d * 0.72, 0.42)
    c = q.moved(w * 0.33, -0.12, 0.055)
    c.box(0, 0, 0.13, 0.25, 0.34, 0.26, q.hull, cut=0.03, segments=2)
    c.box(0, 0, 0.13, 0.257, 0.04, 0.267, q.graphite, cut=0.01)
    c.solid(0, 0, 0.13, 0.25, 0.34, 0.26)
    for k in range(4):
        r = 0.118 - 0.004 * (k % 2)
        c.ring(0, 0, 0.277 + k * 0.027, r, r, 0.029, 0.029, q.orange, 18)
    c.solid(0, 0, 0.32, 0.23, 0.23, 0.12)


EDITIONS = {
    "pots": dict(herbs=herbs, reeds=reeds),
    "airer": dict(quilts=quilts, workwear=workwear),
    "doorstep": dict(parcels=parcels, bottles=bottles),
    "cistern": dict(tank=tank, pump=pump),
    "gameboard": dict(tiles=tiles),
    "wheels": dict(boards=boards),
    "sacks": dict(jars=jars),
    "bundles": dict(rolls=rolls),
}
