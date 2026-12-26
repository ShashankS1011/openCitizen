"""Roofs that people live on: growing, sitting, drying."""

from __future__ import annotations

from math import cos, pi, sin

from ..streetgoods.hardware import rag
from ..verge.hardware import cup, cushion, light, pot, trough
from ..verge.plants import blossoms, bush, fringe, palm, rosette, trail


def deck(m, w, d, *, boards=None, frame=None):
    """Loose boards on bearers. The roof stays dry and the load is spread."""
    boards = m.timber if boards is None else boards
    frame = m.graphite if frame is None else frame
    n = max(3, round(w / 1.4))
    for i in range(n):
        m.box((i / (n - 1) - 0.5) * (w - 0.22), 0, 0.035, 0.11, d - 0.06, 0.11, frame)
    k = max(4, round(d / 0.215))
    for i in range(k):
        m.box(0, (i - (k - 1) / 2) * d / k, 0.103, w - 0.02 * (i % 3), d / k - 0.018, 0.034, boards, cut=0.008)
    m.solid(0, 0, 0.05, w, d, 0.14)
    return 0.118


def _bed(m, x, y, w, d, seed, crop):
    q = m.moved(x, y)
    top = trough(q, w, d, 0.52, q.hull if seed % 2 else q.oxide, trim=q.brass)
    n = max(2, round(w / 0.42))
    for i in range(n):
        u = (i - (n - 1) / 2) * (w - 0.3) / n
        v = 0.09 * (-1) ** i
        if crop == "leaf":
            rosette(q, u, v, top, 0.21, 0.27, seed + i, n=11, broad=True)
        elif crop == "vine":
            q.beam((u, v, top - 0.03), (u, v, top + 1.32), 0.022, q.timber, n=5)
            bush(q, u, v, top, 1.12, 0.2, seed + i, stems=2, levels=5)
            if i % 2:
                blossoms(q, u, v, top, 0.98, seed + i, q.oxide, n=4)
        else:
            fringe(q, u, v, top, 0.19, 0.36, seed + i, n=9)
    return top


def garden(m):
    """Vegetable beds around a small clearing with a stool and a can."""
    z = deck(m, 5.1, 3.5)
    q = m.moved(z=z)
    _bed(q, -1.35, 1.27, 2.2, 0.72, 1, "vine")
    _bed(q, 1.18, 1.27, 2.5, 0.72, 4, "leaf")
    _bed(q.moved(-2.1, -0.32, yaw=90), 0, 0, 1.9, 0.62, 7, "grass")
    # Net over the leafy bed on three light hoops.
    for x in (0.08, 1.18, 2.28):
        q.cable([(x, 1.27 + 0.33 * cos(pi * i / 8), 0.5 + 0.86 * sin(pi * i / 8)) for i in range(9)], 0.021, q.brass, 6)
    q.beam((0.05, 1.27, 1.36), (2.31, 1.27, 1.36), 0.019, q.brass, n=5)
    s = q.moved(0.35, -0.55, yaw=20)
    s.box(0, 0, 0.435, 0.42, 0.33, 0.05, s.timber, cut=0.03, segments=2)
    for x in (-0.15, 0.15):
        s.box(x, 0, 0.205, 0.045, 0.27, 0.43, s.timber, cut=0.01)
    s.solid(0, 0, 0.23, 0.42, 0.33, 0.46)
    c = q.moved(1.02, -0.75)
    c.lathe([(-0.01, 0.105), (0.03, 0.125), (0.25, 0.115), (0.27, 0.09)], c.blue, 14)
    c.beam((0.09, 0, 0.08), (0.34, 0, 0.31), 0.034, c.blue, n=7)
    c.cable([(-0.1, 0, 0.09), (-0.21, 0, 0.17), (-0.18, 0, 0.29), (-0.06, 0, 0.26)], 0.022, c.brass, 6)
    p = q.moved(2.02, -1.05)
    root = pot(p, 0.29, 0.46, p.blue, solid=True)
    palm(p, 0, 0, root, 1.5, 0.62, 5)
    p = q.moved(1.62, -1.38)
    root = pot(p, 0.17, 0.27, p.oxide, solid=True)
    trail(p, 0, 0, root, 0.4, 6, n=9)


def pergola(m):
    """A slatted shade over a low table; the evening place of the house."""
    z = deck(m, 4.3, 3.7)
    q = m.moved(z=z)
    for x in (-1.95, 1.95):
        for y in (-1.6, 1.6):
            q.box(x, y, 1.18, 0.11, 0.11, 2.39, q.timber, cut=0.02)
            q.solid(x, y, 1.18, 0.12, 0.12, 2.39)
        q.box(x, 0, 2.33, 0.09, 3.55, 0.15, q.timber, cut=0.02)
    for i in range(12):
        q.box(0, -1.6 + i * 3.2 / 11, 2.43, 4.2, 0.045, 0.115, q.timber, cut=0.012)
    # A woven sail over half of the slats, slack between them.
    for i in range(5):
        x = 0.25 + i * 0.36
        q.box(x, 0, 2.487 + 0.004 * (i % 2), 0.35, 3.0, 0.014, (q.linen, q.oxide)[i % 2], cut=0.03)
    # L-shaped bench with cushions and a low table.
    for x, y, w, d in ((0, 1.27, 3.3, 0.66), (-1.36, 0.12, 0.62, 1.62)):
        q.box(x, y, 0.36, w, d, 0.06, q.timber, cut=0.03)
        q.box(x, y, 0.165, w - 0.16, d - 0.14, 0.35, q.graphite, cut=0.03)
        q.solid(x, y, 0.2, w, d, 0.4)
    q.box(0, 1.565, 0.62, 3.3, 0.05, 0.5, q.timber, cut=0.02)
    for i in range(4):
        cushion(q.moved(-1.2 + i * 0.8, 1.25, 0.388), 0.76, 0.58, 0.12, (q.oxide, q.linen, q.blue, q.linen)[i])
    for i in range(2):
        cushion(q.moved(-1.36, -0.3 + i * 0.77, 0.388, yaw=90), 0.73, 0.56, 0.12, (q.linen, q.oxide)[i])
    t = q.moved(0.35, 0.1)
    t.taper(0, 0, 0, 1.15, 0.72, 0.2, [(0.31, 0.03), (0.345, 0), (0.365, 0.008)], t.timber, n=3)
    for x in (-0.4, 0.4):
        t.box(x, 0, 0.155, 0.06, 0.5, 0.33, t.graphite, cut=0.02)
    t.solid(0, 0, 0.18, 1.1, 0.7, 0.37)
    t.moved(-0.12, 0.05, 0.363).lathe([(-0.004, 0.07), (0.05, 0.095), (0.12, 0.075), (0.15, 0.03)], t.blue, 14)
    cup(t.moved(0.2, -0.12, 0.363), t.linen)
    cup(t.moved(-0.36, -0.14, 0.363, yaw=120), t.linen)
    # Three shaded lamps on a slack cable.
    pts = [(-1.94, -1.0, 2.31), (-0.9, -0.55, 2.24), (0.2, -0.1, 2.2), (1.1, 0.25, 2.24), (1.94, 0.5, 2.31)]
    q.cable(pts, 0.016, q.tire, 5)
    for x, y, h in pts[1:4]:
        light(q.moved(x, y, h - 0.02), 0.12, real=False)
    for x, s in ((1.62, 3), (-1.6, 8)):
        p = q.moved(x, -1.28)
        root = pot(p, 0.2, 0.34, p.oxide if s == 3 else p.blue, solid=True)
        bush(p, 0, 0, root, 0.72, 0.3, s, stems=3, levels=4)


def washing(m):
    """Two posts, four lines, the week's sheets and a basket."""
    for x in (-2.12, 2.12):
        q = m.moved(x)
        q.box(0, 0, 0.09, 0.36, 1.5, 0.22, q.stone, cut=0.05, segments=2)
        q.solid(0, 0, 0.1, 0.36, 1.5, 0.22)
        q.beam((0, 0, 0.1), (0, 0, 2.1), 0.075, q.steel, n=9)
        q.solid(0, 0, 1.1, 0.1, 0.1, 2.1)
        q.beam((0, -1.05, 2.08), (0, 1.05, 2.08), 0.056, q.steel, n=8)
    ys = (-0.96, -0.33, 0.33, 0.96)
    for y in ys:
        q = m.moved(0, y)
        q.cable([(-2.12, 0, 2.08), (-1.06, 0, 2.036), (0, 0, 2.021), (1.06, 0, 2.036), (2.12, 0, 2.08)], 0.012, q.linen, 5)
    cloth = ((-1.25, 0, 1.45, 1.25, m.linen, m.blue), (0.45, 0, 1.55, 1.1, m.enamel, m.wine), (1.62, 0, 0.55, 0.62, m.oxide, m.linen),
             (-1.45, 1, 0.62, 0.8, m.blue, m.linen), (-0.62, 1, 0.55, 0.72, m.linen, m.oxide), (0.95, 1, 1.45, 1.3, m.blue, m.linen),
             (-0.75, 2, 1.7, 1.2, m.linen, m.oxide), (1.2, 2, 0.8, 0.95, m.wine, m.linen),
             (-1.35, 3, 0.6, 0.7, m.oxide, m.linen), (0.2, 3, 1.4, 1.15, m.enamel, m.blue))
    for x, line, w, h, coat, hem in cloth:
        z = 2.021 + 0.013 * (abs(x) / 1.06) ** 2
        rag(m.moved(x, ys[line], z), w, h, coat, hem, 0.024)
    b = m.moved(-0.1, 0.62)
    b.taper(0, 0, 0, 0.62, 0.42, 0.13, [(-0.01, 0.03), (0.03, 0.02), (0.25, 0), (0.28, 0), (0.274, 0.018), (0.15, 0.03)], b.hide, n=3)
    b.taper(0, 0, 0, 0.55, 0.36, 0.12, [(0.14, 0.02), (0.25, 0.017), (0.31, 0.08), (0.33, 0.13)], b.linen, n=3)
    b.solid(0, 0, 0.14, 0.62, 0.42, 0.3, cut=0.1)


def greenhouse(m):
    """An arched glasshouse made from salvaged ribs, vents open at the ridge."""
    m.box(0, 0, 0.17, 4.2, 2.5, 0.38, m.oxide, cut=0.05, segments=2)
    w, r = 4.06, 1.17

    def rib(a, k=1.0):
        return k * r * cos(a), 0.9 + k * 1.52 * sin(a)

    n = 10
    for i in range(7):
        x = (i / 6 - 0.5) * w
        arc = [(x, *rib(pi * j / n)) for j in range(n + 1)]
        m.cable([(x, r, 0.3), *arc, (x, -r, 0.3)], 0.052, m.hull, 7)
    for i in range(6):
        x = (i + 0.5) / 6 * w - w / 2
        half = w / 12 - 0.03
        lines = [(r, 0.34), *[rib(pi * j / n, 0.985) for j in range(n + 1)], (-r, 0.34)]
        for j, (a, b) in enumerate(zip(lines, lines[1:])):
            if i in (1, 4) and j == 5:
                continue
            (y0, z0), (y1, z1) = a, b
            d = 0.007
            m.loft([[(x + s * half, y0, z0), (x + s * half, y1, z1), (x + s * half, y1 * (1 - d), z1 - d), (x + s * half, y0 * (1 - d), z0 - d)]
                    for s in (-1, 1)], m.pane)
    for y, z in ((r, 0.93), (-r, 0.93), rib(pi * 0.3), rib(pi * 0.7)):
        m.beam((-w / 2, y, z), (w / 2, y, z), 0.036, m.hull, n=6)
    for s in (-1, 1):
        e = m.moved(s * w / 2)
        for y in (-0.62, 0.0, 0.62):
            e.beam((0, y, 0.33), (0, y, 0.9 + 1.52 * (1 - (y / r) ** 2) ** 0.5), 0.036, e.hull, n=6)
        e.beam((0, -r, 1.35), (0, r, 1.35), 0.036, e.hull, n=6)
    for y, seed, crop in ((0.72, 2, "vine"), (-0.72, 9, "leaf")):
        q = m.moved(0, y, 0.34)
        q.box(0, 0, 0.17, 3.7, 0.6, 0.36, q.timber, cut=0.02)
        q.box(0, 0, 0.352, 3.62, 0.52, 0.022, q.tire)
        for i in range(7):
            u = -1.55 + i * 0.515
            if crop == "vine":
                bush(q, u, 0, 0.35, 0.98, 0.21, seed + i, stems=2, levels=4)
            else:
                rosette(q, u, 0.05 * (-1) ** i, 0.35, 0.23, 0.33, seed + i, n=10, broad=True)
    m.solid(0, 0, 1.2, 4.2, 2.5, 2.44, cut=0.05)


def beds(m):
    """Three deep troughs in a row, one gone to seed."""
    for i, (x, crop) in enumerate(((-1.4, "grass"), (0.0, "vine"), (1.4, "leaf"))):
        _bed(m.moved(x, 0, yaw=90), 0, 0, 2.05, 0.8, 3 * i + 2, crop)
    m.cable([(-2.02, 0.98, 0.02), (-0.8, 1.02, 0.021), (0.6, 1.0, 0.02), (2.0, 1.03, 0.021)], 0.034, m.blue, 6)


def corner(m):
    """Someone's own corner: a slung chair, a crate for a table, one plant."""
    z = deck(m, 2.9, 2.5, boards=m.timber)
    q = m.moved(z=z)
    c = q.moved(-0.55, 0.1, yaw=-24)
    for x in (-0.33, 0.33):
        c.beam((x, -0.42, 0.0), (x, 0.42, 1.02), 0.038, c.timber, n=6)
        c.beam((x * 0.93, 0.5, 0.0), (x * 0.93, -0.38, 0.47), 0.038, c.timber, n=6)
    c.beam((-0.35, 0.42, 1.0), (0.35, 0.42, 1.0), 0.04, c.timber, n=6)
    c.beam((-0.33, -0.36, 0.46), (0.33, -0.36, 0.46), 0.04, c.timber, n=6)
    line = [(-0.37, 0.475), (-0.18, 0.31), (0.03, 0.29), (0.2, 0.47), (0.33, 0.76), (0.42, 1.012)]
    c.loft([[(s * 0.29, y, h), (-s * 0.29, y, h), (-s * 0.29, y + 0.012, h - 0.016), (s * 0.29, y + 0.012, h - 0.016)] for y, h in line for s in (1,)], c.oxide)
    c.solid(0, 0.05, 0.4, 0.7, 0.85, 0.8)
    t = q.moved(0.42, 0.24, yaw=8)
    for k in range(3):
        for s in (-1, 1):
            t.box(0, s * 0.19, 0.08 + 0.13 * k, 0.5, 0.022, 0.1, t.timber, cut=0.006)
            t.box(s * 0.24, 0, 0.08 + 0.13 * k, 0.022, 0.4, 0.1, t.timber, cut=0.006)
    t.box(0, 0, 0.408, 0.53, 0.43, 0.028, t.timber, cut=0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            t.box(sx * 0.215, sy * 0.166, 0.2, 0.04, 0.04, 0.41, t.timber)
    t.solid(0, 0, 0.21, 0.53, 0.43, 0.42)
    cup(t.moved(0.1, -0.05, 0.42), t.blue)
    t.moved(-0.11, 0.05, 0.42).lathe([(-0.004, 0.06), (0.09, 0.066), (0.2, 0.05), (0.26, 0.022)], t.blue, 12)
    p = q.moved(0.98, -0.62)
    root = pot(p, 0.22, 0.4, p.oxide, solid=True)
    palm(p, 0, 0, root, 1.12, 0.5, 11)
    p = q.moved(-1.14, 0.88)
    root = pot(p, 0.19, 0.3, p.blue, solid=True)
    fringe(p, 0, 0, root, 0.2, 0.42, 4, n=13)
