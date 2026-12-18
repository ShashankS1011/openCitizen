"""Pressing trolley beside the dye workers. Clothing is real folded fabric."""

from math import sin
from ..nightlane.metal import cubic
from .bench import foot, pin
from .sewn import fold, panel, runner


def bobbin(p, thread, r=0.041):
    p.drum(0.0, 0.0, 0.079, r, r, 0.143, thread, 12)
    for z in (0.009, 0.151):
        p.drum(0.0, 0.0, z, r + 0.011, r + 0.011, 0.019, p.woodgrain, 11)
    p.drum(0.0, 0.0, 0.161, 0.018, 0.018, 0.019, p.steel, 8)


def bolt(p, fabric, selvedge, h):
    # A slightly oval roll slipped off the core with hand-tied linen bands.
    p.drum(0.0, 0.0, h * 0.5, 0.102, 0.098, h, fabric, 16)
    for z in (0.111, h - 0.132):
        p.ring(0.0, 0.0, z, 0.107, 0.107, 0.019, 0.05, selvedge, 16)
        p.box(0.0, -0.102, z, 0.052, 0.035, 0.062, selvedge, cut=0.013)
    for i in range(2):
        r = 0.068 + 0.018 * i
        p.ring(0.0, 0.0, h, r, r, 0.008, 0.015, selvedge, 14)
    p.ring(0.0, 0.0, h, 0.046, 0.046, 0.019, 0.087, p.woodgrain, 12)


def samples(p, index, cloth, edge, length):
    # The left ring carries the weight. Low tension at the other clip lets
    # the drape shoulder downwards with a different fold at each station.
    for s in (-1.0, 1.0):
        a = p.moved(0.129 * s)
        a.section().ring(0.0, 0.0, 0.0, 0.049, 0.049, 0.016, 0.017, a.brass, 12)
        a.box(0.0, -0.039, -0.054, 0.044, 0.041, 0.107, a.steel, cut=0.011)
        pin(a.elevation(0.0, -0.057, -0.079), 0.026)
    path = [(-0.041 - 0.039 * sin(1.312 * j + index), -0.056 - length * j / 14) for j in range(15)]
    panel(
        p,
        0.357,
        path,
        cloth,
        edge,
        bias=0.067 if index == 1 else -0.041,
        phase=1.132 * index,
        amplitude=0.041,
        fringe=0.074,
    )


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
