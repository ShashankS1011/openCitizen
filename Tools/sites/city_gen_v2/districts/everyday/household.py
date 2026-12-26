"""What a home leaves at its own front: boots, a wash, pots, water, wheels."""

from __future__ import annotations

from math import cos, pi, sin, tau

from ...nightlane.metal import cubic
from ..streetgoods.hardware import rag
from ..verge.hardware import FOOT, cup, pot
from ..verge.plants import blossoms, bush, fringe, rosette, trail


def wheels(m):
    """Personal gyro wheels nosed into a shared charging rail."""
    q = m.moved(y=0.44)
    q.taper(0, 0.19, 0, 1.78, 0.33, 0.06, [(FOOT, 0), (0.061, 0), (0.082, 0.021)], q.graphite)
    q.solid(0, 0.19, 0.02, 1.78, 0.33, 0.124)
    for i, (x, coat, lean) in enumerate(((-0.61, q.orange, 5), (-0.03, q.blue, -4), (0.58, q.hull, 6))):
        # Each cradle continues below its tyre, so an empty bay still reads.
        stand = q.moved(x)
        stand.beam((0, 0.21, 0.05), (0, 0.255, 0.79), 0.071, q.steel, 0.046)
        stand.box(0, 0.226, 0.807, 0.129, 0.081, 0.094, q.graphite, cut=0.024, segments=2)
        stand.elevation(0, 0.187, 0.816).drum(0, 0, 0, 0.017, 0.017, 0.009, q.jade, 8)
        f = stand.moved(0, -0.08, 0, yaw=lean).section(0, 0, 0.327)
        f.ring(0, 0, 0, 0.342, 0.342, 0.066, 0.083, q.tire, 28)
        f.ring(0, 0, 0, 0.281, 0.281, 0.027, 0.101, coat, 28)
        for s in (-1, 1):
            f.ring(0, 0, s * 0.047, 0.254, 0.254, 0.012, 0.013, q.steel, 28)
        # Shell over the hub and folded footrests, open in the middle.
        f.box(0, -0.193, 0, 0.231, 0.15, 0.143, coat, cut=0.038, segments=2)
        f.box(0, 0.219, 0, 0.21, 0.106, 0.127, q.graphite, cut=0.031, segments=2)
        for s in (-1, 1):
            f.box(0, -0.171, s * 0.079, 0.199, 0.083, 0.023, q.tire, cut=0.019)
        stand.cable(cubic((0, 0.207, 0.79), (0.05, 0.09, 0.79), (0.02, 0.06, 0.68), (0, 0.02, 0.6), 6), 0.017, q.tire, 6)
        stand.solid(0, -0.08, 0.32, 0.18, 0.67, 0.72)
        stand.solid(0, 0.235, 0.44, 0.11, 0.09, 0.84)


def _boot(q, coat, h):
    q.taper(0, -0.035, 0, 0.097, 0.262, 0.045, [(-0.006, 0.006), (0.023, 0), (0.031, 0.007)], q.tire, n=2)
    rings = []
    for z, y, a, b in ((0.022, -0.037, 0.044, 0.124), (0.062, -0.029, 0.044, 0.114), (0.099, 0.021, 0.042, 0.068),
                       (0.17, 0.034, 0.042, 0.053), (h, 0.036, 0.051, 0.061), (h - 0.003, 0.036, 0.043, 0.053),
                       (h - 0.05, 0.036, 0.04, 0.05)):
        rings.append([(a * cos(tau * i / 12), y + b * sin(tau * i / 12), z) for i in range(12)])
    q.loft(rings, coat)
    q.ring(0, 0.036, h - 0.021, 0.055, 0.065, 0.011, 0.024, q.brass, 12)


def doorstep(m):
    """Deck boots, house slippers, a child's pair and two rain parasols."""
    q = m.moved(y=0.37)
    q.box(0, -0.02, -0.007, 1.37, 0.611, 0.047, q.carpet, cut=0.04, segments=2)
    q.rim(0, -0.02, -0.011, 1.376, 0.617, 0.031, 0.043, 0.033, q.brass, 2)
    q.solid(0, -0.02, -0.007, 1.37, 0.611, 0.05)
    for x in (-0.62, 0.27):
        q.box(x, 0.16, 0.2, 0.037, 0.247, 0.401, q.timber, cut=0.01)
    for z in (0.146, 0.367):
        for k in range(4):
            q.box(-0.175, 0.066 + k * 0.061, z, 0.913, 0.044, 0.021, q.timber, cut=0.006)
    q.solid(-0.175, 0.16, 0.19, 0.93, 0.25, 0.4)
    top = q.moved(-0.44, 0.158, 0.38)
    for x, y in ((-0.056, 0), (0.063, 0.007)):
        _boot(top.moved(x, y, yaw=5 * x / 0.06), q.hide, 0.29)
    kid = q.moved(-0.075, 0.151, 0.38)
    for x in (-0.043, 0.046):
        _boot(kid.moved(x), q.orange, 0.173)
    for i, x in enumerate((-0.47, -0.36, -0.13, -0.02)):
        f = q.moved(x, 0.146, 0.16, yaw=180)
        f.taper(0, 0, 0, 0.089, 0.252, 0.041, [(-0.006, 0.005), (0.016, 0), (0.022, 0.006)], q.linen, n=2)
        f.taper(0, -0.051, 0, 0.091, 0.128, 0.04, [(0.008, 0), (0.046, 0.011), (0.059, 0.027)], q.wine if i < 2 else q.fabric, n=2)
    f = q.moved(-0.36, -0.171, 0.021, yaw=14)
    _boot(f, q.hide, 0.24)
    f = q.moved(-0.231, -0.13, 0.021, yaw=-11)
    _boot(f, q.hide, 0.24)
    # Tall glazed jar with two folded parasols leaning together.
    jar = q.moved(0.503, 0.132)
    jar.lathe([(-0.01, 0.103), (0.043, 0.121), (0.271, 0.139), (0.441, 0.112), (0.478, 0.126), (0.474, 0.108), (0.39, 0.097)],
              q.slip, 16)
    jar.drum(0, 0, 0.401, 0.099, 0.099, 0.015, q.tire, 14)
    jar.drum(0, 0, 0.23, 0.139, 0.139, 0.5, -1, 9, True)
    for x, lean, coat in ((-0.029, -6, q.wine), (0.031, 7, q.fabric)):
        p = jar.moved(x, 0.01, 0.386, yaw=lean * 8).pitched(lean)
        p.lathe([(0.0, 0.017), (0.09, 0.041), (0.43, 0.022), (0.51, 0.012)], coat, 9)
        p.drum(0, 0, 0.587, 0.013, 0.013, 0.171, q.timber, 7)
        p.moved(z=0.671).lathe([(-0.01, 0.012), (0.012, 0.021), (0.031, 0.013)], q.brass, 8)
    jar.solid(0, 0.01, 0.76, 0.16, 0.16, 0.62)


def airer(m):
    """A folding drying frame that has been carried out to catch the sun."""
    q = m.moved(y=0.42)
    for x in (-0.72, 0.72):
        q.beam((x, -0.36, FOOT), (x, 0.31, 1.093), 0.027, q.steel, n=7)
        q.beam((x, 0.36, FOOT), (x, -0.31, 1.093), 0.027, q.steel, n=7)
        q.section(x, 0, 0.525).drum(0, 0, 0, 0.026, 0.026, 0.049, q.orange, 9)
        for s in (-1, 1):
            q.drum(x, s * 0.355, -0.01, 0.022, 0.022, 0.055, q.tire, 7)
        q.solid(x, 0, 0.54, 0.05, 0.6, 1.14)
    rails = [(-0.31, 1.093), (0.31, 1.093), (0.0, 1.121), (-0.17, 0.843), (0.17, 0.843)]
    for y, z in ((-0.31, 1.093), (0.31, 1.093), (-0.157, 0.838), (0.157, 0.838)):
        q.beam((-0.739, y, z), (0.739, y, z), 0.017, q.steel, n=6)
    cloths = ((-0.41, -0.31, 1.102, 0.46, 0.53, q.linen, q.blue), (0.21, -0.31, 1.102, 0.57, 0.44, q.oxide, q.linen),
              (-0.22, 0.31, 1.102, 0.71, 0.62, q.enamel, q.blue), (0.43, 0.31, 1.102, 0.38, 0.35, q.linen, q.oxide),
              (0.36, -0.157, 0.847, 0.41, 0.37, q.indigo, q.linen))
    for x, y, z, w, h, coat, hem in cloths:
        rag(q.moved(x, y, z), w, h, coat, hem, 0.011)
        q.solid(x, y, z - h * 0.48, w, 0.08, h)
    # A basket with the remainder, close to the front rail.
    b = q.moved(-0.27, 0.0)
    b.taper(0, 0, 0, 0.55, 0.39, 0.13, [(FOOT, 0.031), (0.03, 0.021), (0.22, 0), (0.247, 0), (0.241, 0.018), (0.13, 0.028)], q.hide, n=3)
    b.taper(0, 0, 0, 0.49, 0.33, 0.12, [(0.12, 0.02), (0.221, 0.017), (0.276, 0.081), (0.297, 0.129)], q.linen, n=3)
    b.solid(0, 0, 0.1, 0.55, 0.39, 0.29, cut=0.1)


def pots(m):
    """A resident's odd collection: glazed pots and two cut-down canisters."""
    q = m.moved(y=0.48)
    step = q.moved(0.0, 0.215)
    step.box(0, 0, 0.271, 1.47, 0.281, 0.039, q.timber, cut=0.014)
    for x in (-0.63, 0.63):
        step.box(x, 0, 0.115, 0.045, 0.24, 0.316, q.timber, cut=0.01)
    step.solid(0, 0, 0.12, 1.47, 0.281, 0.33)
    rows = ((-0.52, 0.0, 0.129, 0.241, q.slip, 0), (-0.13, 0.013, 0.112, 0.214, q.oxide, 1), (0.21, -0.007, 0.121, 0.262, q.blue, 2),
            (0.55, 0.009, 0.113, 0.199, q.oxide, 3))
    for x, y, r, h, coat, i in rows:
        f = step.moved(x, y, 0.29)
        root = pot(f, r, h, coat, n=14, solid=True)
        if i == 0:
            bush(f, 0, 0, root, 0.57, 0.29, 4, stems=3, levels=4)
        elif i == 1:
            rosette(f, 0, 0, root, 0.21, 0.23, 7, n=13, broad=True)
        elif i == 2:
            bush(f, 0, 0, root, 0.46, 0.22, 9, stems=2, levels=4)
            blossoms(f, 0, 0, root, 0.44, 5, q.wine, n=3)
        else:
            fringe(f, 0, 0, root, 0.21, 0.28, 3, n=11)
            trail(f, 0.09, -0.1, root, 0.35, 2, n=7)
    for x, y, r, h, coat, i in ((-0.43, -0.17, 0.161, 0.271, q.oxide, 0), (0.03, -0.206, 0.128, 0.231, q.slip, 1),
                                (0.45, -0.161, 0.171, 0.292, q.blue, 2)):
        f = q.moved(x, y)
        f.drum(0, 0, -0.011, r * 0.83, r * 0.83, 0.053, q.tire, 12)
        root = pot(f, r, h, coat, n=14, solid=True)
        if i == 0:
            rosette(f, 0, 0, root, 0.22, 0.37, 2, n=15)
        elif i == 1:
            fringe(f, 0, 0, root, 0.15, 0.2, 8, n=11)
        else:
            bush(f, 0, 0, root, 0.41, 0.22, 11, stems=3, levels=3)
    q.solid(0, 0.12, 0.72, 1.3, 0.34, 0.5)


def cistern(m):
    """A roof-rain jar with a shared tap, two cups and an overflow bed."""
    q = m.moved(y=0.44)
    q.box(0, 0.05, 0.09, 0.93, 0.66, 0.264, q.slip, cut=0.06, segments=2)
    q.solid(0, 0.05, 0.09, 0.93, 0.66, 0.264, cut=0.06)
    jar = q.moved(-0.12, 0.09, 0.21)
    jar.lathe([(-0.01, 0.221), (0.06, 0.262), (0.38, 0.297), (0.72, 0.287), (0.93, 0.211), (0.981, 0.192), (1.016, 0.206)],
              q.blue, 24)
    for z, r in ((0.21, 0.291), (0.71, 0.298)):
        jar.ring(0, 0, z, r, r, 0.021, 0.034, q.brass, 24)
    jar.lathe([(0.998, 0.221), (1.027, 0.216), (1.061, 0.131), (1.083, 0.043)], q.timber, 20)
    jar.drum(0, 0, 0.52, 0.294, 0.294, 1.1, -1, 10, True)
    # Rain chain funnel at the back, bent into the lid.
    jar.cable([(0.05, 0.12, 1.03), (0.05, 0.13, 1.24), (0.08, 0.15, 1.36), (0.08, 0.15, 1.41)], 0.039, q.brass, 8)
    jar.moved(0.08, 0.15, 1.39).lathe([(0, 0.029), (0.06, 0.094), (0.082, 0.102), (0.077, 0.088), (0.02, 0.022)], q.brass, 14)
    jar.solid(0.07, 0.14, 1.26, 0.18, 0.18, 0.42)
    tap = jar.elevation(0, -0.281, 0.306)
    tap.drum(0, 0, 0.0, 0.041, 0.041, 0.042, q.brass, 10)
    tap.cable([(0, 0, 0), (0, 0, 0.091), (0, -0.019, 0.113), (0, -0.056, 0.115)], 0.029, q.brass, 7)
    tap.box(0, 0.02, 0.063, 0.083, 0.017, 0.019, q.tire, cut=0.006)
    q.moved(-0.12, -0.196, 0.2125).ring(0, 0, 0.006, 0.107, 0.107, 0.021, 0.029, q.brass, 16)
    cup(q.moved(0.23, -0.18, 0.2205), q.enamel)
    cup(q.moved(0.335, -0.122, 0.2205, yaw=80), q.enamel)
    bed = q.moved(0.325, 0.16, 0.21)
    root = pot(bed, 0.126, 0.223, q.oxide, solid=True)
    fringe(bed, 0, 0, root, 0.13, 0.27, 5, n=13)
    rosette(bed, 0, 0, root, 0.14, 0.35, 3, n=11)
