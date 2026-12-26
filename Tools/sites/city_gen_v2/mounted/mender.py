"""Pressing trolley beside the dye workers. Clothing is real folded fabric."""

from math import cos, exp, pi, sin
from ..nightlane.metal import cubic
from .bench import foot, pin
from .sewn import fold, runner


def bobbin(p, thread, r=0.041):
    p.drum(0.0, 0.0, 0.079, r, r, 0.143, thread, 12)
    for z in (0.009, 0.151):
        p.drum(0.0, 0.0, z, r + 0.011, r + 0.011, 0.019, p.woodgrain, 11)
    p.drum(0.0, 0.0, 0.161, 0.018, 0.018, 0.019, p.steel, 8)


def bolt(p, fabric, selvedge, h):
    # A slightly oval roll slipped off the core with hand-tied linen bands.
    p.drum(0.0, 0.0, h * 0.5, 0.102, 0.098, h, fabric, 28)
    for z in (0.111, h - 0.132):
        p.ring(0.0, 0.0, z, 0.107, 0.107, 0.019, 0.05, selvedge, 28)
        p.box(0.0, -0.102, z, 0.052, 0.035, 0.062, selvedge, cut=0.013)
    for i in range(2):
        r = 0.068 + 0.018 * i
        p.ring(0.0, 0.0, h, r, r, 0.004, 0.012, selvedge, 24)
    p.ring(0.0, 0.0, h, 0.046, 0.046, 0.019, 0.087, p.woodgrain, 12)


def hang(p, width, length, cloth, edge, seed):
    """A length of cloth on two rings: upright folds that begin at the rings and open downwards, a sagging top
    edge between them, a thin double skin. Many columns and few rows, because the folds run down the cloth."""
    ring, thick, columns = 0.129, 0.0025, 46
    pleats = 3.6 + 0.45 * (seed % 3)
    us = [0.0, 0.022] + [0.022 + 0.956 * i / columns for i in range(1, columns)] + [0.978, 1.0]
    vs = (0.0, 0.03, 0.09, 0.2, 0.38, 0.6, 0.8, 0.905, 0.94, 1.0)

    def point(u, v):
        s = 2.0 * u - 1.0
        x = 0.5 * width * s * (0.8 + 0.17 * v**0.7) + 0.034 * v * v * sin(1.7 + 2.1 * seed)
        # Taut at the rings, slack between them and at the free corners.
        near = exp(-(((abs(x) - ring) / 0.035) ** 2)) * (1.0 - v) ** 6
        turn = 2.0 * pi * pleats * (u + 0.05 * sin(2.4 * u + 1.7 * seed) * (0.4 + v)) + 1.9 * seed + 0.7 * v
        deep = (0.0075 + 0.0165 * min(1.0, v / 0.3) - 0.004 * v) * (1.0 - 0.7 * near)
        calm = 0.62 + 0.38 * sin(5.1 * u + 2.3 * seed + 1.4 * v)  # some folds run out on the way down
        fold = calm * sin(turn + 0.42 * sin(turn)) + (0.24 + 0.34 * v) * sin(0.47 * turn + 0.9 + 2.0 * seed)
        y = -0.047 + deep * fold + 0.013 * sin(pi * 0.85 * v + 0.6 * seed)
        inner = max(0.0, 1.0 - (x / ring) ** 2)
        outer = max(0.0, abs(x) - ring) / 0.05
        top = -0.091 - 0.047 * inner - 0.043 * outer * outer
        low = -0.05 - length + 0.011 * fold + 0.02 * sin(2.1 * s + 1.3 * seed)
        return x, y, top + (low - top) * v

    front, back = [], []
    for v in vs:
        near, far = [], []
        for u in us:
            x, y, z = point(u, v)
            x0, y0, _ = point(max(0.0, u - 0.004), v)
            x1, y1, _ = point(min(1.0, u + 0.004), v)
            size = 0.5 * thick / ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
            ox, oy = (y1 - y0) * size, -(x1 - x0) * size
            near.append((x + ox, y + oy, z))
            far.append((x - ox, y - oy, z))
        front.append(near)
        back.append(far)
    last, end = len(vs) - 2, len(us) - 1
    for j in range(last + 1):
        for i in range(end):
            slot = edge if i in (0, end - 1) or j == last - 1 else cloth
            a, b = front[j], front[j + 1]
            p.face((a[i], b[i], b[i + 1], a[i + 1]), slot)
            a, b = back[j], back[j + 1]
            p.face((a[i + 1], b[i + 1], b[i], a[i]), slot)
        for i in (0, end):
            pts = (front[j][i], back[j][i], back[j + 1][i], front[j + 1][i])
            p.face(pts if i == 0 else pts[::-1], edge)
    for i in range(end):
        p.face((front[0][i], front[0][i + 1], back[0][i + 1], back[0][i]), edge)
        p.face((back[-1][i], back[-1][i + 1], front[-1][i + 1], front[-1][i]), edge)
    for i in range(1, 27):
        x, y, z = point(i / 27.0, 1.0)
        drop = 0.048 + 0.009 * cos(2.3 * i + seed)
        p.cable(
            [(x, y, z + 0.004), (x + 0.002 * sin(i), y, z - 0.5 * drop), (x + 0.007 * sin(1.7 * i), y + 0.004 * cos(i), z - drop)],
            0.0028,
            edge if i % 3 else cloth,
            4,
        )


def samples(p, index, cloth, edge, length):
    # The left ring carries the weight. Low tension at the other clip lets
    # the drape shoulder downwards with a different fold at each station.
    for s in (-1.0, 1.0):
        a = p.moved(0.129 * s)
        a.section().ring(0.0, 0.0, 0.0, 0.049, 0.049, 0.016, 0.017, a.brass, 12)
        a.box(0.0, -0.039, -0.054, 0.044, 0.041, 0.107, a.steel, cut=0.011)
        pin(a.elevation(0.0, -0.057, -0.079), 0.026)
    hang(p, 0.357, length, cloth, edge, index)


def build(m):
    q = m.moved(-0.016, -0.595, yaw=-1.3)
    # Slender upright frame and the stepped extension for the longer roll.
    for sign in (-1.0, 1.0):
        p = q.moved(0.594 * sign)
        for t in (-1.0, 1.0):
            foot(p.moved(y=0.278 * t), 0.066)
        p.box(0.0, 0.0, 0.092, 0.104, 0.651, 0.097, m.graphite, cut=0.023)
        p.beam((0.0, 0.0, 0.061), (0.0, 0.0, 2.092), 0.069, m.bronze, n=8)
        for z in (0.158, 0.428, 1.866, 2.043):
            p.drum(0.0, 0.0, z, 0.054, 0.054, 0.096, m.steel, 11)
        p.beam((0.0, 0.284, 0.091), (0.0, 0.0, 0.524), 0.041, m.steel, n=7)
        p.box(0.0, -0.027, 0.427, 0.156, 0.247, 0.104, m.tire, cut=0.024)
        pin(p.elevation(0.0, -0.141, 0.43), 0.069)
    q.beam((-0.629, 0.0, 2.014), (0.644, 0.0, 2.014), 0.071, m.graphite, n=9)
    q.beam((-0.645, 0.0, 0.203), (0.619, 0.0, 0.203), 0.062, m.graphite, n=8)
    q.beam((-0.616, 0.137, 1.863), (0.612, 0.137, 1.863), 0.046, m.steel, n=7)
    for sign in (-1.0, 1.0):
        q.box(0.594 * sign, 0.067, 1.862, 0.092, 0.217, 0.089, m.graphite, cut=0.021)
    for i in range(3):
        p = q.moved((i - 1) * 0.354, 0.0, 2.013)
        samples(
            p, i, [m.indigo, m.wine, m.fabric][i], [m.linen, m.linen, m.linen][i], [1.09, 0.871, 1.401][i]
        )
    q.solid(0.0, 0.0, 1.021, 1.244, 0.258, 2.042)
    # Flanged platform and irregular stock. A smaller retractable stitching
    # table juts forward and the current order runs over the apron.
    q.box(-0.309, -0.169, 0.412, 0.761, 0.719, 0.086, m.woodgrain, cut=0.048)
    q.box(-0.306, -0.153, 0.365, 0.693, 0.697, 0.038, m.steel, cut=0.042)
    q.box(0.377, 0.063, 0.411, 0.677, 0.246, 0.082, m.woodgrain, cut=0.031)
    q.solid(-0.323, -0.179, 0.461, 0.674, 0.673, 0.922)
    for i in range(5):
        p = q.moved(-0.329, -0.231 + 0.012 * i, 0.454 + 0.086 * i, yaw=8.0 * sin(i * 1.731))
        fold(p, 0.517 - 0.024 * i, 0.314, [m.wine, m.indigo, m.linen, m.sage, m.cobalt][i], m.hide)
    p = q.moved(-0.335, -0.237, 0.899, yaw=3.0)
    p.box(0.0, 0.0, 0.0, 0.596, 0.373, 0.067, m.woodgrain, cut=0.024)
    for s in (-1.0, 1.0):
        p.box(0.261 * s, 0.0, -0.214, 0.035, 0.246, 0.482, m.bronze)
    runner(p.moved(-0.021, -0.187, 0.039), 0.256, 0.333, 0.458, m.sage, m.linen, 0.071)
    # Cantilever head with a scuffed foot, feed wheel and thread guide.
    p.box(-0.173, 0.028, 0.174, 0.143, 0.14, 0.279, m.enamel, cut=0.04, segments=2)
    p.box(-0.041, 0.028, 0.312, 0.386, 0.146, 0.118, m.enamel, cut=0.034)
    p.box(-0.042, -0.037, 0.313, 0.324, 0.029, 0.032, m.cobalt)
    p.box(0.108, 0.028, 0.241, 0.073, 0.101, 0.208, m.cobalt, cut=0.024)
    p.drum(0.107, 0.031, 0.151, 0.017, 0.017, 0.214, m.steel, 9)
    p.drum(0.106, 0.031, 0.046, 0.029, 0.029, 0.018, m.steel, 9)
    p.section(-0.268, 0.028, 0.284).drum(0.0, 0.0, 0.0, 0.071, 0.071, 0.057, m.bronze, 11)
    bobbin(p.moved(-0.121, 0.047, 0.368), m.wine, 0.034)
    p.cable(
        cubic((-0.112, 0.027, 0.483), (0.177, 0.157, 0.573), (0.068, 0.069, 0.372), (0.102, 0.062, 0.184), 9),
        0.009,
        m.linen,
        5,
    )
    # Group of partly used rolls on a second stand, some caught under a belt.
    b = m.moved(0.362, -0.966, yaw=-8.0)
    b.box(0.0, 0.0, 0.041, 0.614, 0.421, 0.082, m.woodgrain, cut=0.049)
    b.rim(0.0, 0.0, 0.057, 0.631, 0.423, 0.031, 0.068, 0.157, m.woodgrain)
    b.rim(0.0, 0.0, 0.111, 0.644, 0.436, 0.036, 0.069, 0.029, m.brass)
    b.solid(0.0, 0.0, 0.443, 0.581, 0.391, 0.886)
    for j in range(3):
        a = b.moved((j - 1) * 0.193, -0.019, 0.082, yaw=j * 27.0)
        bolt(a, [m.wine, m.linen, m.indigo][j], m.hide, (0.89, 1.197, 1.064)[j])
    b.box(0.0, -0.137, 0.778, 0.592, 0.047, 0.036, m.bronze, cut=0.017)
    for s in (-1.0, 1.0):
        b.beam((0.278 * s, -0.139, 0.774), (0.278 * s, -0.137, 0.069), 0.032, m.graphite, n=6)
        pin(b.elevation(0.277 * s, -0.157, 0.776), 0.041)
    # A single worklight fixed to an articulated crook above the sewing head.
    f = q.moved(-0.594, 0.0, 1.511)
    f.beam((0.0, 0.0, 0.0), (0.167, -0.287, 0.184), 0.034, m.steel, n=8)
    f.beam((0.167, -0.287, 0.184), (0.372, -0.332, 0.106), 0.039, m.bronze, n=7)
    f.elevation(0.167, -0.287, 0.184).drum(0.0, 0.0, 0.0, 0.054, 0.054, 0.047, m.graphite, 10)
    a = f.moved(0.372, -0.332, 0.115).pitched(21.0)
    a.lathe([(-0.103, 0.143), (-0.078, 0.152), (-0.031, 0.119), (0.012, 0.054), (0.041, 0.033)], m.cobalt, 14)
    a.drum(0.0, 0.0, -0.106, 0.129, 0.129, 0.029, m.warm, 13)
