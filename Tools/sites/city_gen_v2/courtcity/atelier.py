"""Stock, lights and instruments for open ground-floor studios.

The back board is 194 mm proud of the wall. All display coordinates
are relative to the top of the workbench, 1.073 m above the lot pivot.
Even on the narrow lots a customer can get up to the work surface.
"""

from __future__ import annotations

import math

from .fabric import bend, deck, pair, panel, turn
from ..homes.forms import fern
from ..shops import stock
from ..waterfront_mesh import oval


def lamp(p, r, k):
    """A light guard connects the shade directly to the stem."""
    stock.lantern(p, r, k)
    for q in pair(p):
        q.beam((0.066 * r, 0.0, 1.012 * r), (0.974 * r, 0.0, 1.543 * r), 0.021, p.brass)


def tuner(p):
    stock.radio(p, 1.0, 2)
    p.box(0.207, -0.176, 0.392, 0.33, 0.028, 0.104, p.armour)
    p.beam((0.267, 0.0, 0.602), (0.484, 0.0, 1.321), 0.017, p.steel)


def field_book(p, skin):
    """A pair of inclined leaves, seam, book ribbon and two pencilled arcs."""
    p.box(0.0, 0.0, 0.017, 0.419, 0.284, 0.047, skin)
    p.box(0.0, 0.0, 0.064, 0.027, 0.281, 0.069, p.timber)
    for q in pair(p):
        # Folds along Y, at the spine. Both leaves slope down away from it.
        page = q.moved(x=0.101, z=0.083)
        page = turn(page.moved(yaw=90), 0.0, 0.0, 0.0, 9.0).moved(yaw=-90)
        page.box(0.0, 0.0, -0.016, 0.194, 0.257, 0.046, p.linen)
        page.box(0.0, 0.0, 0.009, 0.191, 0.251, 0.014, p.hull)
        for j in range(3):
            page.box(
                -0.014 + 0.002 * j,
                0.081 - 0.019 * j,
                0.017,
                0.113 + 0.024 * (j % 2),
                0.007,
                0.007,
                p.graphite,
            )
        page.ring(0.009, -0.041, 0.014, 0.061, 0.046, 0.008, 0.012, p.timber, 12)
    p.box(0.042, -0.115, 0.099, 0.018, 0.148, 0.014, p.blue)
    p.box(0.042, -0.186, 0.036, 0.019, 0.017, 0.12, p.blue)


def cup(p, material):
    p.drum(0.0, 0.0, 0.013, 0.094, 0.094, 0.029, p.wood, 11)
    p.loft(
        [oval(0.0, 0.0, z, r, r, 11) for z, r in ((0.024, 0.039), (0.066, 0.071), (0.131, 0.067))], material
    )
    p.drum(0.0, 0.0, 0.13, 0.054, 0.054, 0.007, p.graphite, 11)
    p.ring(0.0, 0.0, 0.134, 0.068, 0.068, 0.011, 0.017, p.brass, 11)
    p.elevation(x=0.077, z=0.087).ring(0.0, 0.0, 0.0, 0.04, 0.037, 0.012, 0.017, material, 9)


def brewer(p):
    """A carved service tray and a pair of cups in repose."""
    deck(p, 0.0, 0.0, -0.003, 0.556, 0.359, 0.041, p.timber, 0.055, 0.008)
    for q in pair(p, x=0.252):
        q.box(0.0, 0.0, 0.056, 0.033, 0.293, 0.053, p.brass)
    cup(p.moved(x=0.113, y=0.02, z=0.035, yaw=16.0), p.hull)
    cup(p.moved(x=-0.108, y=-0.027, z=0.035, yaw=159.0), p.blue)
    p.box(0.0, 0.111, 0.048, 0.302, 0.013, 0.022, p.steel)


def bobbins(p):
    for j in range(3):
        q = p.moved(x=0.0, y=0.0, z=j * 0.094, yaw=(4, 0, -11)[j])
        q.box(0.0, 0.0, 0.047, 0.521 - 0.025 * j, 0.341, 0.097, (p.linen, p.sage, p.wine)[j], cut=0.038)
        q.box(0.107, 0.0, 0.049, 0.068, 0.363, 0.102, p.timber)
        q.box(0.107, -0.182, 0.053, 0.033, 0.013, 0.053, p.hull)
    for j in range(2):
        q = p.moved(x=-0.103 + 0.149 * j, z=0.281)
        q.drum(0.0, 0.0, 0.079, 0.048, 0.048, 0.163, p.timber, 10)
        q.drum(0.0, 0.0, 0.073, 0.063, 0.063, 0.115, p.sage if j else p.indigo, 10)


def vice(p):
    """A compressor core held between two machined vee blocks."""
    deck(p, 0.0, 0.0, -0.003, 0.55, 0.361, 0.112, p.steel, 0.05, 0.013)
    for q in pair(p, x=0.192):
        q.box(0.0, 0.0, 0.164, 0.131, 0.33, 0.122, p.armour)
        q.box(0.0, 0.0, 0.238, 0.159, 0.337, 0.063, p.orange)
        q.box(0.048, 0.0, 0.323, 0.053, 0.294, 0.159, p.steel)
        q.elevation(y=-0.163, z=0.146).drum(0.0, 0.0, 0.0, 0.061, 0.061, 0.051, p.graphite, 8)
    q = p.elevation(z=0.313)
    q.drum(0.0, 0.0, 0.0, 0.206, 0.206, 0.257, p.timber, 14)
    q.drum(0.0, 0.0, 0.117, 0.174, 0.174, 0.038, p.armour, 14)
    q.ring(0.0, 0.0, 0.152, 0.167, 0.167, 0.046, 0.069, p.steel, 14)
    q.drum(0.0, 0.0, 0.146, 0.086, 0.086, 0.046, p.blue, 12)
    q.ring(0.0, 0.0, 0.169, 0.067, 0.067, 0.017, 0.019, p.hull, 12)
    p.beam((-0.235, 0.0, 0.213), (0.23, 0.0, 0.213), 0.057, p.steel, n=8)


def calibration(p):
    """A pair of collimators on a common rail."""
    p.box(0.0, 0.0, 0.029, 0.515, 0.304, 0.062, p.armour, cut=0.034)
    p.box(-0.041, 0.0, 0.078, 0.427, 0.077, 0.059, p.brass)
    for j in (0, 1):
        q = p.moved(x=-0.131 + 0.233 * j)
        q.drum(0.0, 0.0, 0.197, 0.041, 0.041, 0.217, p.steel, 10)
        a = q.elevation(z=0.364)
        a.drum(0.0, 0.0, 0.0, 0.132, 0.132, 0.099, p.bronze, 14)
        a.drum(0.0, 0.0, 0.061, 0.097, 0.097, 0.047, p.graphite, 14)
        a.ring(0.0, 0.0, 0.084, 0.088, 0.088, 0.014, 0.021, p.blue if j else p.hull, 12)
        a.drum(0.029, 0.037, 0.087, 0.017, 0.017, 0.017, p.lit, 6)


def seed_bank(p):
    """A little propagation rack. The leaves return to the moss at each node."""
    p.box(0.0, 0.0, 0.03, 0.547, 0.316, 0.066, p.timber, cut=0.051)
    for j in range(3):
        q = p.moved(x=(j - 1) * 0.168)
        h = (0.16, 0.258, 0.209)[j]
        q.drum(0.0, 0.0, 0.057 + 0.5 * h, 0.071, 0.071, h, p.hull if j != 1 else p.blue, 10)
        q.drum(0.0, 0.0, 0.054 + h, 0.061, 0.061, 0.024, p.graphite, 10)
        q.box(0.0, -0.068, h * 0.5 + 0.072, 0.092, 0.024, 0.044, p.brass)
        a = q.moved(z=0.06 + h)
        a.drum(0.0, 0.0, 0.094, 0.009, 0.009, 0.211, p.timber, 5)
        for k in range(3 + j):
            b = a.moved(z=0.027 + 0.172 * k / (2 + j), yaw=138.0 * k + 35.0 * j)
            edge = 0.097 + 0.024 * math.sin(3 * j + k)
            v = [
                (0.0, 0.0, 0.0),
                (edge * 0.53, -0.041, 0.042),
                (edge * 0.59, 0.0, 0.066),
                (edge * 0.53, 0.041, 0.042),
                (edge, 0.0, 0.084),
            ]
            for tri in ((0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3)):
                pts = [v[i] for i in tri]
                b.face(pts, p.leaf)
                b.face(pts[::-1], p.sage)


def relief(q, r, seed):
    """An inset of a low sun and two folded reliefs across the harbour."""
    w = 2.19 * r
    panel(q, 0.0, 0.0, 0.0, w, 2 * r, 0.083, panel_slot(q, seed), 0.132)
    a = q.elevation(y=-0.038)
    a.drum(0.216 * r, 0.229 * r, 0.019, r * 0.362, r * 0.362, 0.047, q.brass, 16)
    a.ring(0.216 * r, 0.229 * r, 0.041, r * 0.496, r * 0.496, 0.027, 0.044, q.timber, 20)
    for j in range(2):
        points = []
        for i in range(11):
            v = 0.206 * (i - 5)
            z = math.sin(seed * 0.883 + 3.91 * v + j) * 0.174 - 0.104 - j * 0.199
            points.append((v * r, z * r, 0.029 + j * 0.022))
        # Solid metal inlay captures its own shadows at grazing angles.
        bend(a, points, 0.068, 0.057 if not j else 0.035, q.hull if j else q.timber, along=(0.0, 0.0, 1.0))
    for j in range(3):
        a.box(-0.12 * r, 0.0 - r * (0.579 + j * 0.123), 0.026, r * (1.316 - 0.223 * j), 0.022, 0.062, q.hull)
    a.box(0.0, 0.866 * r, 0.018, r * 1.472, 0.012, 0.052, q.brass)


def panel_slot(q, seed):
    return q.blue if seed % 2 else q.armour


def panel_lamp(p, w, seed):
    """A jointed inspection light, clamped to the left cheek of the board."""
    q = p.moved(x=-0.379 * w, y=-0.209, z=1.072)
    q.box(0.0, 0.0, 0.0, 0.144, 0.134, 0.227, p.armour, cut=0.024)
    q.beam((0.0, -0.044, 0.0), (0.197, -0.351, 0.085), 0.043, p.steel, n=7)
    q.beam((0.197, -0.351, 0.085), (0.395, -0.422, -0.026), 0.031, p.steel, n=7)
    for x, y, z in ((0.197, -0.351, 0.085), (0.405, -0.422, -0.026)):
        q.elevation(x, y, z).drum(0.0, 0.0, 0.0, 0.049, 0.049, 0.068, p.brass, 8)
    lamp = q.moved(0.414, -0.425, -0.034)
    lamp.loft(
        [
            oval(0.0, 0.0, z, r, r, 12)
            for z, r in ((-0.18, 0.17), (-0.116, 0.153), (-0.053, 0.063), (0.0, 0.047))
        ],
        p.hull,
    )
    lamp.drum(0.0, 0.0, -0.179, 0.129, 0.129, 0.031, p.lit, 12)


def rail(p, w, theme, seed):
    """Store tools and references behind the bench, clear of the work."""
    h = 0.621
    x = -0.238 * w
    span = min(1.047, w * 0.421)
    if theme in ("gallery", "lounge", "conservatory", "tea"):
        a = p.moved(x, -0.202, h)
        if theme == "conservatory":
            botanical(a, span * 0.449)
        elif theme == "gallery":
            fixed_stars(a, span, seed)
        else:
            relief(a, span * 0.443, seed)
        if theme == "tea":
            u = p.moved(x=0.193 * w, y=-0.23, z=1.301)
            for j in range(6):
                a = u.moved(x=(j - 2.5) * w * 0.079)
                d = 0.294 + 0.181 * (j % 3)
                a.box(0.0, 0.0, -d * 0.47, 0.036, 0.089, d, p.timber)
                a.elevation(z=-d).drum(0.0, 0.0, 0.0, 0.045, 0.045, 0.088, p.brass, 8)
    elif theme == "draper":
        # Pinned samples share common hooks but hand-cut lengths.
        for j in range(6):
            q = p.moved(x=(j - 2.5) * w * 0.138, y=-0.256, z=1.338)
            height = 0.41 + 0.047 * ((j + seed * 3) % 5)
            shade = (p.sage, p.linen, p.indigo, p.wine)[(j + 1) % 4]
            q.box(0.0, 0.0, -height * 0.5, w * 0.126, 0.032, height, shade)
            q.box(0.0, 0.0, -height + 0.062, w * 0.131, 0.051, 0.023, p.brass)
            q.drum(0.0, 0.0, 0.0, 0.038, 0.038, 0.123, p.steel, 7)
            q.box(0.0, 0.029, 0.0, 0.066, 0.048, 0.056, p.graphite)
    else:
        panel(p, x, -0.222, h, span, 1.037, 0.097, p.armour, 0.073)
        hub = p.elevation(x, -0.291, h + 0.123)
        stock.dial(hub, 0.223, 0.733 + seed * 0.72, p.hull, True)
        hub.drum(0.0, 0.0, 0.078, 0.186, 0.186, 0.017, p.hull, 24)
        hub.drum(0.0, 0.0, 0.103, 0.017, 0.017, 0.066, p.steel, 8)
        for j in range(3):
            s = p.moved(x + (j - 1) * 0.162, -0.309, h - 0.231)
            s.box(0.0, 0.0, 0.0, 0.136, 0.081, 0.219, p.graphite)
            s.box(0.0, -0.043, 0.016, 0.047, 0.035, 0.078, p.lit if j == 1 else p.steel)
        panel_lamp(p, w, seed)


def tabletop(p, w, theme, seed):
    """Two pieces of a trade, with a clear pay area and an asymmetric backdrop."""
    from . import workshop

    q = p.moved(z=1.073, side=-1 if seed % 2 else 1)
    rail(q, w, theme, seed)
    main = q.moved(x=w * 0.168, y=-0.557)
    small = q.moved(x=-0.223 * w, y=-0.579, yaw=(seed % 9 - 4) * 2.6)
    if theme == "optician":
        stock.lens(main, 0.0, 0.0, 0.0, -12.0 + (seed % 5) * 6.0)
        calibration(small)
    elif theme == "workshop":
        tuner(main.moved(z=-0.002))
        vice(small)
    elif theme == "gallery":
        angle = (seed % 6 - 3) * 4.3
        stock.planets(main, angle, 1.0)
        main.moved(yaw=angle).beam((-0.441, 0.0, 0.78), (0.441, 0.0, 0.78), 0.026, p.brass)
        stock.vessel(small, -0.086, 0.023, 0.0, 0.4, 0.128, p.hull, seed)
        stock.vessel(small, 0.124, -0.053, 0.0, 0.246, 0.081, p.brass, seed + 1)
    elif theme == "tea":
        stock.tea(main)
        brewer(small)
    elif theme == "conservatory":
        fern(main, 0.0, 0.011, 0.729 if p.mesh.lot.depth == 6 else 0.897, 17 + seed, p.hull)
        seed_bank(small)
    elif theme == "lounge":
        lamp(main, 0.258, seed)
        field_book(small, p.timber)
        q.moved(x=-0.276 * w, y=-0.497, z=0.0).box(
            0.197, 0.113, 0.082, 0.149, 0.155, 0.168, p.blue, cut=0.037
        )
    elif theme == "draper":
        workshop.bolts(main, min(w * 0.663, 2.792), seed)
        bobbins(small)

    for j in range(2):
        x = w * (0.069 + 0.077 * j)
        q.box(x, -0.868, -0.103, 0.116, 0.077, 0.059, p.lit if j == 0 and seed % 3 == 1 else p.steel)
    # Grip insets and fluted lower kick plates. Drawer joints remain legible
    # between the individual carcasses even on the wider fronts.
    n = max(2, round(w / 0.994))
    for j in range(n):
        x = (j - 0.5 * (n - 1)) * w / n
        q.box(
            x,
            -0.81,
            -0.74,
            w / n - 0.136,
            0.042,
            0.391,
            p.armour if theme in ("workshop", "optician") else p.timber,
        )
        q.box(x, -0.834, -0.643, w / n * 0.497, 0.035, 0.047, p.graphite)
        q.box(x, -0.824, -0.93, w / n - 0.116, 0.038, 0.053, p.brass)
        if (j + seed) % 3 == 1:
            q.box(x + 0.29 * w / n, -0.842, -0.741, 0.098, 0.041, 0.089, p.steel)


def sill(p, d, width, theme):
    """A stepped inlay and two short brass floor keys at the door."""
    w = min(2.972, width * 0.729)
    edge = p.armour if theme in ("workshop", "optician") else p.timber
    deck(p, 0.0, 0.216, 0.032, w, 0.388, 0.015, edge, 0.051, 0.004)
    for j in (-1.0, 1.0):
        p.box(j * w * 0.351, 0.23, 0.047, w * 0.191, 0.042, 0.011, p.brass)
    p.box(0.0, 0.213, 0.045, w * 0.479, 0.017, 0.012, p.hull)
    if d < 3.41:
        return
    for s in (-1, 1):
        x = s * (width * 0.5 - 0.947)
        p.box(x, d * 0.447, 0.043, 0.054, d * 0.616, 0.011, p.brass)
        p.box(x - s * 0.053, d * 0.447, 0.042, 0.037, d * 0.615, 0.011, edge)


def botanical(p, r):
    """A pierced bronze vine over a dark nursery wall panel."""
    q = p.elevation()
    q.drum(0.0, 0.0, 0.0, r, r, 0.084, p.blue, 16)
    q.ring(0.0, 0.0, 0.048, r, r, 0.056, 0.071, p.brass, 16)
    for j in range(2):
        s = q.moved(x=(2 * j - 1) * r * 0.163, yaw=-21 + 57 * j)
        s.box(0.0, 0.0, 0.047, 0.04, 1.453 * r, 0.053, p.timber)
        for k in range(6):
            a = s.moved(y=(k - 2.5) * r * 0.233, z=0.053, yaw=(-1) ** k * 49.0)
            d = r * (0.368 + 0.181 * math.sin((k + 0.3) * 0.612))
            a.loft(
                [
                    oval(0.0, 0.417 * d, z, v * 0.137 * d, v * 0.587 * d, 7)
                    for z, v in ((-0.022, 0.672), (0.006, 1.0), (0.038, 0.312))
                ],
                p.sage if k % 3 else p.hull,
            )


def fixed_stars(p, w, seed):
    """Brass armature for a set of exhibition medallions."""
    q = p.elevation()
    panel(p, 0.0, 0.0, 0.0, w, 0.998, 0.081, p.timber, 0.082)
    for j in range(3):
        x = (j - 1) * w * 0.289
        h = (0.061, -0.073, 0.174)[(seed + j) % 3]
        radius = w * (0.128 + 0.029 * ((seed + j) % 2))
        q.box(x, (0.43 + h) * 0.5, 0.049, 0.044, 0.43 - h, 0.069, p.brass)
        q.drum(x, h, 0.057, radius, radius, 0.077, p.hull if j else p.armour, 11)
        q.ring(x, h, 0.092, radius, radius, 0.034, 0.043, p.brass, 11)
        q.drum(x, h, 0.104, radius * 0.358, radius * 0.358, 0.051, p.timber, 10)


def jar(p, hue, h):
    p.drum(0.0, 0.0, h * 0.5, 0.108, 0.108, h, hue, 9)
    p.drum(0.0, 0.0, h - 0.022, 0.116, 0.116, 0.041, p.brass, 9)
    p.box(0.0, -0.103, h * 0.48, 0.112, 0.039, h * 0.33, p.steel)
    p.box(0.0, -0.128, h * 0.47, 0.069, 0.026, h * 0.139, p.hull)


def stock_row(p, w, theme, seed):
    """Leave working space on every second shelf. The upper shelves carry light goods."""
    fitter = theme in ("workshop", "optician")
    if theme == "lounge" and seed % 3 and w > 0.733:
        stock.bookrow(p.moved(x=w * 0.106), seed + 0.323, min(w * 0.713, 0.972), 0.481)
        return
    n = max(1, round(w / 0.481))
    pitch = w / n
    for j in range(n):
        kind = (seed + j * 5) % 7
        if kind == 1 and n > 1:
            continue
        x = pitch * (j + 0.5 - 0.5 * n)
        q = p.moved(x=x, yaw=(seed + j * 5) % 5 - 2.0)
        h = 0.253 + 0.057 * ((seed + j * 7) % 4)
        if fitter:
            if kind < 3:
                q.drum(0.0, 0.0, h * 0.5, 0.096, 0.096, h, p.steel, 8)
                for z in (h - 0.044, 0.071):
                    q.drum(0.0, 0.0, z, 0.114, 0.114, 0.063, p.graphite, 8)
                q.box(0.0, -0.093, h * 0.533, 0.062, 0.041, 0.104, p.orange)
            else:
                q.box(0.0, 0.0, h * 0.5, pitch * 0.829, 0.248, h, p.armour if j % 2 else p.steel, cut=0.026)
                q.box(0.0, -0.111, h * 0.659, pitch * 0.866, 0.074, 0.077, p.timber)
                q.box(-0.166 * pitch, -0.149, h * 0.659, 0.083, 0.031, 0.036, p.hull)
        elif theme == "gallery" or theme == "tea" and kind < 3:
            stock.vessel(q, 0.0, 0.0, 0.0, h, 0.111, (p.hull, p.timber, p.blue)[kind % 3], seed + j)
        elif theme == "draper":
            count = 2 + kind % 3
            for k in range(count):
                u = q.moved(yaw=6 * math.sin(seed + k * 2.7))
                u.box(
                    0.0,
                    0.0,
                    (k + 0.5) * 0.106,
                    pitch * 0.831,
                    0.242,
                    0.111,
                    (p.wine, p.indigo, p.linen, p.sage)[(k + seed) % 4],
                    cut=0.044,
                )
        elif theme == "conservatory" and kind > 4:
            fern(q, 0.0, 0.0, 0.379, seed + j, p.armour)
        else:
            jar(q, (p.hull, p.timber, p.blue)[(j + seed) % 3], h)


def cabinets(p, room_width, w, theme, seed, slot):
    """Independent side cupboards. One end of each wing has a lit recess."""
    rest = room_width * 0.5 - w * 0.5 - 0.089
    if rest <= 0.59:
        return
    for s in (-1, 1):
        side = p.moved(x=s * (w * 0.5 + 0.052), side=s)
        count = math.ceil(rest / 2.73)
        bay = rest / count
        for j in range(count):
            cell = seed + 5 * s + 3 * j
            a = side.moved(x=(j + 0.5) * bay)
            a.box(0.0, -0.072, 1.942, bay - 0.044, 0.21, 3.713, p.hull)
            a.box(0.0, -0.201, 1.509, bay - 0.141, 0.264, 2.813, slot)
            a.box(0.0, -0.478, 0.543, bay - 0.019, 0.85, 1.021, p.timber if s < 0 else p.armour, True)
            a.box(0.0, -0.469, 1.033, bay - 0.025, 0.926, 0.088, p.armour)
            bins = max(1, round(bay / 0.767))
            for k in range(bins):
                b = a.moved(x=bay * ((k + 0.5) / bins - 0.5))
                b.box(0.0, -0.899, 0.547, bay / bins - 0.042, 0.043, 0.766, p.steel if s < 0 else p.timber)
                b.box(0.0, -0.928, 0.663, bay / bins * 0.333, 0.046, 0.063, p.brass)
            a.box(0.0, -0.161, 3.743, bay - 0.029, 0.267, 0.111, p.graphite)
            for t in pair(a, x=bay * 0.5 - 0.057):
                t.box(0.0, -0.389, 2.131, 0.066, 0.422, 2.246, p.timber)
                t.box(0.0, -0.614, 2.562, 0.049, 0.055, 0.83, p.brass)
            feature = (cell % 3 == 1 or (s == 1 and j == 0)) and bay >= 1.016
            heights = [1.075, 2.29, 3.01] if feature else [1.075, 1.659, 2.381, 3.01]
            for k, z in enumerate(heights[1:]):
                a.box(0.0, -0.333, z - 0.027, bay - 0.109, 0.599, 0.061, p.timber)
                if k == 0 and feature:
                    q = a.moved(y=-0.636, z=1.074)
                    if theme in ("workshop", "optician"):
                        calibration(q)
                    elif theme == "tea":
                        brewer(q)
                    elif theme == "gallery":
                        stock.vessel(q, 0.0, 0.0, 0.0, 0.855, 0.226, p.hull, cell)
                    elif theme == "conservatory":
                        fern(q, 0.0, 0.0, 0.819, cell + 7, p.steel)
                    else:
                        lamp(q, 0.234, cell + 1)
                    a.box(0.0, -0.574, z - 0.058, bay - 0.253, 0.112, 0.047, p.lit)
                else:
                    base = heights[k]
                    stock_row(a.moved(y=-0.486, z=base), bay - 0.209, theme, cell + k * 7 + s * k)
            a.box(0.0, -0.201, 3.19, bay - 0.227, 0.188, 0.157, p.armour)
            a.box(0.0, -0.297, 3.188, bay - 0.414, 0.057, 0.058, p.brass)


def light(p, width, theme, seed):
    """Hanging lanterns or an articulated linear diffuser, clear of the head jamb."""
    span = min(2.866, width * 0.632)
    if theme not in ("tea", "gallery", "lounge"):
        for q in pair(p, x=span * 0.411):
            q.box(0.0, 0.0, 4.134, 0.046, 0.044, 1.394, p.brass)
        p.box(0.0, 0.0, 3.489, span, 0.631, 0.169, p.armour, cut=0.171)
        p.box(0.0, 0.0, 3.416, span - 0.19, 0.502, 0.104, p.lit, cut=0.143)
        return
    cap = 2 if width < 4.91 else 3
    for j in range(cap):
        q = p.moved(x=(j + 0.5 - 0.5 * cap) * span / cap)
        z = 3.489 + 0.109 * ((j + seed) % 3)
        q.drum(0.0, 0.0, (z + 4.8) * 0.5, 0.026, 0.026, 4.8 - z, p.brass, 6)
        q.drum(0.0, 0.0, z + 0.118, 0.123, 0.123, 0.193, p.armour, 10)
        q.loft(
            [oval(0.0, 0.0, z + h, r, r, 12) for h, r in ((-0.148, 0.289), (-0.061, 0.279), (0.137, 0.128))],
            p.timber,
        )
        q.drum(0.0, 0.0, z - 0.161, 0.245, 0.245, 0.078, p.lit, 12)
        q.ring(0.0, 0.0, z - 0.106, 0.302, 0.302, 0.045, 0.057, p.brass, 12)


def dado(p, w, theme, seed, side):
    """Fitted half-height wainscot. No objects sit on the walking plane."""
    if w < 0.431:
        return
    timber = p.armour if theme in ("optician", "workshop") else p.timber
    p.box(0.0, -0.062, 0.362, w, 0.143, 0.62, timber)
    p.box(0.0, -0.077, 0.224, w + 0.013, 0.163, 0.091, p.brass)
    p.box(0.0, -0.097, 0.667, w, 0.115, 0.087, p.graphite)
    if w < 1.075:
        q = p.moved(y=-0.107, z=1.941)
        # A wide storage strap on one side. Keep the opposite side quiet
        # enough that the single piece on the display board is legible.
        if side > 0:
            panel(q, 0.0, 0.0, 0.0, w - 0.029, 1.329, 0.119, timber, 0.051)
            q.box(0.0, -0.053, 0.417, w - 0.102, 0.113, 0.053, p.brass)
            for k in range(4):
                x = (k - 1.5) * w * 0.184
                h = 0.826 - (seed + 2 * k) % 5 * 0.073
                a = q.moved(x=x, y=-0.093, z=0.396)
                tone = (p.wine, p.sage, p.linen, p.indigo)[(seed + k) % 4] if theme == "draper" else p.hull
                a.box(0.0, 0.0, -h * 0.5, w * 0.143, 0.037, h, tone)
                a.box(0.0, -0.026, -h + 0.103, w * 0.142, 0.027, 0.072, p.brass)
        elif theme not in ("workshop", "optician"):
            # Shallow fluted lining, darker around the single side light.
            panel(q, 0.0, 0.0, 0.0, w - 0.104, 1.971, 0.113, timber, 0.12)
            for k in range(4):
                x = (k - 1.5) * w * 0.176
                q.box(x, -0.054, -0.16, 0.067, 0.092, 1.504, p.armour)
            q.box(0.0, -0.111, 0.577, w - 0.238, 0.147, 0.312, p.graphite, cut=0.057)
            q.box(0.0, -0.18, 0.514, w - 0.371, 0.074, 0.139, p.lit)
            q.box(0.0, -0.187, 0.586, w - 0.214, 0.132, 0.048, p.brass)
    elif w > 1.39 and theme in ("workshop", "optician"):
        n = max(2, int(w / 0.52))
        for j in range(n):
            x = ((j + 0.5) / n - 0.5) * (w - 0.082)
            p.box(x, -0.098, 1.003, w / n - 0.068, 0.201, 0.563, p.armour)
            p.box(x, -0.204, 1.008, w / n * 0.636, 0.037, 0.264, p.graphite)
            p.box(x, -0.231, 1.071, w / n * 0.319, 0.048, 0.044, p.steel)
