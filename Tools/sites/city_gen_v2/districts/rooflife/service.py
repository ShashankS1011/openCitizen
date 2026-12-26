"""Roofs that work: water, air, light, signals, stores and the way up."""

from __future__ import annotations

from math import cos, pi, sin, tau


def tank(m):
    """A banded rain tank on a braced stand, with its ladder and gauge."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box(sx * 1.02, sy * 1.02, 0.045, 0.42, 0.42, 0.11, m.stone, cut=0.05)
            m.beam((sx * 1.02, sy * 1.02, 0.09), (sx * 0.9, sy * 0.9, 1.62), 0.12, m.graphite)
    for a in range(4):
        q = m.moved(yaw=90 * a)
        q.beam((-0.99, -0.99, 0.35), (0.92, -0.92, 1.45), 0.042, q.steel, n=6)
        q.box(0, -0.9, 1.6, 1.94, 0.12, 0.17, q.graphite, cut=0.02)
    m.drum(0, 0, 1.7, 1.26, 1.26, 0.09, m.timber, 24)
    m.lathe([(1.735, 1.13), (1.78, 1.17), (2.4, 1.2), (3.45, 1.18), (3.55, 1.15)], m.oxide, 28)
    for z in (1.93, 2.35, 2.83, 3.35):
        m.ring(0, 0, z, 1.205, 1.205, 0.03, 0.055, m.steel, 28)
    m.lathe([(3.5, 1.24), (3.56, 1.25), (3.98, 0.42), (4.05, 0.3), (4.12, 0.28)], m.graphite, 24)
    m.lathe([(4.09, 0.17), (4.2, 0.17), (4.24, 0.25), (4.3, 0.23), (4.38, 0.05)], m.brass, 14)
    m.solid(0, 0, 0.8, 2.2, 2.2, 1.6)
    m.drum(0, 0, 2.75, 1.2, 1.2, 2.3, -1, 12, True)
    for x in (-0.2, 0.2):
        m.beam((x, -1.36, 0.0), (x, -1.3, 3.72), 0.036, m.steel, n=6)
    for i in range(12):
        z = 0.3 + 0.29 * i
        y = -1.36 + 0.06 * z / 3.72
        m.beam((-0.2, y, z), (0.2, y, z), 0.026, m.steel, n=6)
    for z in (1.7, 3.4):
        for x in (-0.2, 0.2):
            m.beam((x, -1.33, z), (x, -1.15, z), 0.03, m.steel, n=5)
    m.cable([(0.75, 0.3, 1.75), (0.75, 0.3, 1.2), (0.75, 0.55, 1.05), (0.75, 1.28, 1.0), (0.75, 1.36, 0.85), (0.75, 1.36, 0.0)], 0.09, m.blue, 9)
    g = m.elevation(0.55, -1.085, 2.6)
    g.drum(0, 0, 0.02, 0.09, 0.09, 0.09, m.brass, 14)
    g.drum(0, 0, 0.066, 0.075, 0.075, 0.012, m.enamel, 14)


def _fan(q, r, coat):
    q.ring(0, 0, 0.05, r, r, 0.05, 0.14, coat, 20)
    q.drum(0, 0, 0.0, r * 0.95, r * 0.95, 0.03, q.black, 18)
    q.drum(0, 0, 0.055, r * 0.24, r * 0.24, 0.1, q.steel, 10)
    for i in range(6):
        p = q.moved(yaw=60 * i)
        p.beam((r * 0.2, -0.02, 0.045), (r * 0.9, 0.06, 0.075), r * 0.27, q.slate, 0.018)
    for k in (0.42, 0.68):
        q.ring(0, 0, 0.118, r * k, r * k, 0.014, 0.014, q.steel, 18)
    for i in range(4):
        q.moved(yaw=45 * i).beam((-r, 0, 0.122), (r, 0, 0.122), 0.016, q.steel)


def plant(m):
    """Two mismatched coolers and the duct that a later tenant added."""
    for y in (-0.75, 0.75):
        m.box(0, y, 0.05, 4.6, 0.13, 0.13, m.graphite)
    a = m.moved(-1.35, 0)
    a.box(0, 0, 0.72, 1.55, 2.2, 1.22, a.sand, cut=0.07, segments=2)
    a.solid(0, 0, 0.7, 1.55, 2.2, 1.32)
    for y in (-0.53, 0.53):
        _fan(a.moved(0, y, 1.33), 0.45, a.graphite)
    for s in (-1, 1):
        f = a.moved(yaw=90 + 90 * s).elevation(0, -1.1, 0.72)
        for k in range(8):
            f.box(0, -0.4 + 0.114 * k, 0.012, 1.22, 0.05, 0.05, a.slate, cut=0.012)
    b = m.moved(0.42, -0.42)
    b.box(0, 0, 0.55, 1.15, 1.1, 0.9, b.blue, cut=0.05, segments=2)
    b.solid(0, 0, 0.52, 1.15, 1.1, 1.0)
    f = b.elevation(0, -0.55, 0.56)
    _fan(f, 0.36, b.steel)
    b.box(0.35, 0.2, 1.01, 0.24, 0.35, 0.05, b.brass, cut=0.02)
    # The duct leaves the big unit, steps over a pipe and goes down.
    duct = [(-0.62, 0.62, 0.8), (0.1, 0.62, 0.8), (0.55, 0.62, 1.25), (1.5, 0.62, 1.25), (1.88, 0.62, 0.95), (1.88, 0.62, -0.01)]
    m.cable(duct, 0.52, m.silver, 14)
    for (x, _, z), (u, _, v) in zip(duct, duct[1:]):
        p = m.moved((x + u) / 2, 0.62, (z + v) / 2)
        if z == v:
            p.section().ring(0, 0, 0, 0.275, 0.275, 0.025, 0.06, m.steel, 14)
    m.ring(1.88, 0.62, 0.05, 0.34, 0.34, 0.1, 0.13, m.graphite, 16)
    m.solid(1.88, 0.62, 0.7, 0.56, 0.56, 1.4)
    m.solid(0.6, 0.62, 1.1, 2.4, 0.52, 0.7)
    for y in (-1.22, -1.33):
        m.cable([(-2.3, y, 0.16), (0.4, y, 0.16), (1.2, y, 0.16), (1.5, y + 0.2, 0.16), (2.3, y + 0.2, 0.16)], 0.062, m.brass if y < -1.3 else m.steel, 7)
    for x in (-1.9, -0.5, 0.9, 2.1):
        m.box(x, -1.18, 0.06, 0.14, 0.46, 0.15, m.tire, cut=0.02)


def skylights(m):
    """A row of north lights over the workshop below."""
    m.box(0, 0, 0.12, 4.8, 2.4, 0.28, m.hull, cut=0.04, segments=2)
    m.solid(0, 0, 0.6, 4.8, 2.4, 1.24)
    n = 4
    w = 4.6 / n
    for i in range(n):
        x = -2.3 + i * w
        # Saw tooth: steep pane on one side, insulated back on the other.
        back = [(x + 0.31, 1.16, 1.28), (x + w - 0.02, 1.16, 0.25)]
        m.loft([[(p[0], s * 1.14, p[2]) for p in (back[0], back[1])] + [(back[1][0], s * 1.14, back[1][2] - 0.05), (back[0][0], s * 1.14, back[0][2] - 0.06)] for s in (-1, 1)], m.silver)
        for s in (-1, 1):
            m.loft([[(x + 0.06, y, 0.25), (x + w - 0.06, y, 0.25), (x + 0.31, y, 1.22)] for y in (s * 1.09, s * 1.12)], m.hull)
        for k in range(3):
            y = -0.74 + 0.74 * k
            m.loft([[(x + 0.05, y + s * 0.34, 0.26), (x + 0.3, y + s * 0.34, 1.23), (x + 0.32, y + s * 0.34, 1.22), (x + 0.07, y + s * 0.34, 0.25)] for s in (-1, 1)], m.warm if (i + k) % 3 == 0 else m.pane)
        for k in range(4):
            y = -1.11 + 0.74 * k
            m.beam((x + 0.035, y, 0.24), (x + 0.295, y, 1.255), 0.045, m.graphite, n=5)
        m.beam((x + 0.3, -1.17, 1.275), (x + 0.3, 1.17, 1.275), 0.07, m.graphite, n=6)


def hut(m):
    """The stair head: a crooked little house with its lean-to."""
    q = m.moved(-0.4, 0.15)
    q.box(0, 0, 1.2, 2.1, 2.1, 2.46, q.plaster, cut=0.05, segments=2)
    q.solid(0, 0, 1.2, 2.1, 2.1, 2.46)
    q.box(0, 0, 0.17, 2.18, 2.18, 0.4, q.graphite, cut=0.05)
    roof = [(-1.3, 2.36), (1.3, 2.72), (1.3, 2.8), (-1.3, 2.44)]
    q.loft([[(s * 1.24, y, z) for y, z in roof] for s in (-1, 1)], q.oxide)
    for i in range(7):
        x = -1.17 + 0.39 * i
        q.beam((x, -1.3, 2.455), (x, 1.3, 2.815), 0.042, q.oxide, n=5)
    d = q.elevation(-0.35, -1.05, 1.08)
    d.box(0, 0, 0.012, 0.96, 2.06, 0.07, q.steel, cut=0.03)
    d.box(0, 0, 0.035, 0.84, 1.95, 0.05, q.blue, cut=0.04, segments=2)
    for v in (-0.52, 0.0, 0.5):
        d.box(0, v, 0.062, 0.66, 0.4, 0.024, q.blue, cut=0.05, segments=2)
    d.box(0.33, -0.05, 0.085, 0.04, 0.2, 0.05, q.steel, cut=0.012)
    w = q.elevation(0.62, -1.05, 1.5)
    w.box(0, 0, 0.01, 0.52, 0.62, 0.08, q.steel, cut=0.05, segments=2)
    w.box(0, 0, 0.045, 0.4, 0.5, 0.03, q.warm, cut=0.03)
    w.box(0, 0, 0.066, 0.03, 0.5, 0.03, q.steel)
    q.moved(-0.35, -1.12, 2.24).box(0, 0, 0, 0.26, 0.2, 0.05, q.steel, cut=0.02)
    q.moved(-0.35, -1.14, 2.2).drum(0, 0, 0, 0.07, 0.07, 0.07, q.warm, 10)
    # Step and mat at the door.
    q.box(-0.35, -1.2, 0.06, 1.1, 0.4, 0.15, q.steel, cut=0.04)
    q.box(-0.35, -1.2, 0.139, 0.75, 0.3, 0.022, q.graphite, cut=0.03)
    q.solid(-0.35, -1.2, 0.06, 1.1, 0.4, 0.15)
    # Lean-to with tools, buckets and a rolled shade.
    s = m.moved(1.1, 0.25)
    for y in (-0.78, 0.78):
        s.beam((0.46, y, 0.0), (0.46, y, 1.55), 0.06, s.timber, n=6)
    s.loft([[(-0.46, u, 1.92), (0.56, u, 1.56), (0.56, u, 1.6), (-0.46, u, 1.96)] for u in (-0.92, 0.92)], s.oxide)
    for z in (0.42, 0.95):
        s.box(0.12, 0, z, 0.66, 1.62, 0.04, s.timber, cut=0.012)
    for y in (-0.76, 0.76):
        s.box(-0.17, y, 0.5, 0.05, 0.05, 1.03, s.timber)
    for y, r, h, coat, z in ((-0.5, 0.15, 0.3, s.blue, 0.435), (-0.1, 0.13, 0.26, s.oxide, 0.435), (0.45, 0.17, 0.33, s.blue, 0.435), (-0.4, 0.12, 0.22, s.blue, 0.965), (0.3, 0.14, 0.2, s.oxide, 0.965)):
        s.moved(0.12, y, z).lathe([(-0.005, 0.8 * r), (0.05, r), (h - 0.03, r * 1.05), (h, r)], coat, 12)
    s.section(0.12, 0.0, 0.14).drum(0, 0, 0, 0.13, 0.13, 1.4, s.graphite, 12)
    s.solid(0.12, 0, 0.75, 0.75, 1.7, 1.5)
    q.beam((0.7, 0.75, 2.6), (0.7, 0.75, 3.0), 0.16, q.steel, n=10)
    q.moved(0.7, 0.75, 2.98).lathe([(0, 0.13), (0.03, 0.17), (0.13, 0.1), (0.16, 0.02)], q.oxide, 12)


def _dish(q, r, coat):
    n = 5
    pts = [(0.0 + 0.32 * r * (i / n) ** 2, max(0.02, r * i / n)) for i in range(n + 1)]
    q.lathe([*pts, (0.32 * r + 0.012, r * 1.01), *[(z - 0.022, max(0.018, k * 0.985)) for z, k in reversed(pts)]], coat, 20)
    for i in range(3):
        a = tau * i / 3
        q.beam((0.8 * r * cos(a), 0.8 * r * sin(a), 0.2 * r), (0.03 * cos(a), 0.03 * sin(a), 0.72 * r), 0.016, q.steel, n=5)
    q.drum(0, 0, 0.73 * r, 0.05, 0.05, 0.1, q.orange, 9)


def mast(m):
    """Neighbours' aerials sharing one lattice mast."""
    for i in range(3):
        a = tau * i / 3 + pi / 6
        x, y = cos(a), sin(a)
        m.box(0.92 * x, 0.92 * y, 0.06, 0.36, 0.36, 0.15, m.stone, cut=0.05)
        m.beam((0.92 * x, 0.92 * y, 0.1), (0.13 * x, 0.13 * y, 2.6), 0.055, m.steel, n=6)
        for z in (0.8, 1.6):
            k = 0.92 - 0.79 * (z - 0.1) / 2.5
            b = a + tau / 3
            m.beam((k * x, k * y, z), (k * cos(b), k * sin(b), z), 0.034, m.steel, n=5)
    m.solid(0, 0, 1.2, 1.5, 1.5, 2.4)
    m.beam((0, 0, 2.3), (0, 0, 5.35), 0.075, m.steel, n=8)
    m.drum(0, 0, 2.55, 0.19, 0.19, 0.12, m.graphite, 12)
    m.drum(0, 0, 5.4, 0.045, 0.045, 0.14, m.red, 8)
    for z, yaw, r, coat, up in ((3.0, 20, 0.46, m.hull, 32), (3.55, 150, 0.34, m.sand, 24), (4.05, 265, 0.28, m.hull, 40)):
        q = m.moved(z=z, yaw=yaw)
        q.beam((0, 0, 0), (0, -0.26, 0.02), 0.045, q.graphite, n=6)
        _dish(q.moved(0, -0.24, 0.03).pitched(90 - up), r, coat)
    for z, yaw, n in ((4.6, 40, 6), (5.0, -35, 5)):
        q = m.moved(z=z, yaw=yaw)
        q.beam((0, 0, 0), (0, -0.92, 0), 0.03, q.steel, n=5)
        for i in range(n):
            q.beam((-0.26 + 0.025 * i, -0.18 - 0.14 * i, 0.012), (0.26 - 0.025 * i, -0.18 - 0.14 * i, 0.012), 0.014, q.steel, n=5)
    b = m.moved(0, -0.62, 0)
    b.box(0, 0, 0.5, 0.5, 0.3, 0.7, b.hull, cut=0.04, segments=2)
    b.box(0, 0, 0.09, 0.42, 0.24, 0.2, b.graphite)
    b.solid(0, 0, 0.42, 0.5, 0.3, 0.86)
    b.elevation(0.15, -0.15, 0.7).drum(0, 0, 0.004, 0.02, 0.02, 0.02, b.jade, 8)
    b.cable([(0.1, 0.0, 0.84), (0.1, 0.1, 1.2), (0.05, 0.5, 2.1), (0.03, 0.6, 2.5)], 0.034, b.tire, 6)


def stores(m):
    """Whatever nobody carried down again, roped under a cloth."""
    for y in (-0.55, 0.55):
        m.box(-0.75, y, 0.045, 2.1, 0.14, 0.11, m.timber)
    m.box(-0.75, 0, 0.45, 1.9, 1.35, 0.74, m.sand, cut=0.05)
    m.solid(-0.75, 0, 0.44, 2.0, 1.5, 0.94)
    m.taper(-0.75, 0, 0, 2.04, 1.5, 0.16, [(0.3, -0.02), (0.36, 0.012), (0.78, 0.03), (0.86, 0.09), (0.93, 0.3)], m.blue, n=3)
    for x in (-1.3, -0.25):
        m.cable([(x, -0.79, 0.24), (x, -0.735, 0.76), (x, -0.62, 0.868), (x, 0.0, 0.95), (x, 0.62, 0.868), (x, 0.735, 0.76), (x, 0.79, 0.24)], 0.026, m.linen, 6)
    # Cable drum on its side and a stack of roof tiles.
    q = m.moved(0.95, 0.38)
    for z in (0.02, 0.56):
        q.drum(0, 0, z, 0.52, 0.52, 0.055, q.timber, 22)
    q.drum(0, 0, 0.29, 0.29, 0.29, 0.53, q.tire, 18)
    for z in (0.15, 0.23, 0.31, 0.39):
        q.ring(0, 0, z, 0.335, 0.335, 0.05, 0.068, q.orange, 18)
    q.drum(0, 0, 0.29, 0.52, 0.52, 0.6, -1, 10, True)
    t = m.moved(1.15, -0.62, yaw=6)
    t.box(0, 0, 0.03, 1.1, 0.12, 0.08, t.timber)
    for k in range(7):
        t.box(0.012 * (-1) ** k, 0.01 * (k % 3), 0.095 + 0.055 * k, 1.0, 0.46, 0.045, t.oxide, cut=0.02)
        if k:
            t.box(0, 0, 0.068 + 0.055 * k, 0.9, 0.36, 0.014, t.graphite)
    t.box(0, 0, 0.066, 0.9, 0.36, 0.014, t.graphite)
    t.solid(0, 0, 0.24, 1.06, 0.52, 0.5)
