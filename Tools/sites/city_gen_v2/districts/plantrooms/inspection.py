"""Human-scale pressure controls, water separators and cooling shutters.

The inspection lip and recessed instruments sit on a cast backplate.
"""

from __future__ import annotations

from ..foundry_walls.plant import gauge, handle
from .joints import channels, duct, sheathed


def _mount(p, ink, lit):
    """Channel base and overhead inspection light. The concrete shows between cabinets."""
    p.taper(
        0.0,
        1.134,
        0.0,
        5.234,
        2.16,
        0.235,
        [(-0.011, 0.0), (0.121, 0.0), (0.157, 0.033)],
        p.graphite,
        True,
    )
    p.box(0.0, 1.128, 0.152, 4.76, 1.992, 0.099, p.black, True, cut=0.213)
    channels(p, 2.26, 5.34, 0.29, 0.403, ink)
    p.box(0.0, 0.157, 0.195, 4.936, 0.224, 0.366, p.darkport, True, cut=0.067)
    for i in range(-5, 6):
        p.box(i * 0.421, 0.162, 0.378, 0.359, 0.086, 0.026, p.tire)
    p.taper(
        0.0, 2.102, 0.0, 4.921, 0.217, 0.071, [(0.119, 0.0), (0.414, 0.0), (0.448, 0.031)], ink, True
    )
    p.box(0.0, 2.019, 0.45, 4.361, 0.061, 0.049, p.bronze)
    for side in (-1.0, 1.0):
        p.box(side * 1.56, 1.978, 0.353, 0.926, 0.068, 0.129, p.tire, True)
        p.box(side * 1.56, 1.946, 0.387, 0.798, 0.041, 0.051, lit)


def _valve(p):
    """Pressed handwheel, through-spindle, captive stop and rotation marker."""
    p.drum(0.0, 0.0, 0.0, 0.101, 0.101, 0.224, p.tire, 10)
    p.ring(0.0, 0.0, 0.097, 0.209, 0.209, 0.041, 0.046, p.red, 21)
    for j in range(3):
        q = p.moved(yaw=j * 120.0)
        q.beam((0.0, 0.05, 0.08), (0.0, 0.184, 0.121), 0.035, p.red, depth=0.029)
    p.drum(0.0, 0.0, 0.125, 0.072, 0.072, 0.061, p.weathered, 12)
    p.box(0.0, 0.023, 0.157, 0.012, 0.061, 0.01, p.hull)


def controls(p):
    _mount(p, p.cobalt, p.warm)
    for sign in (-1.0, 1.0):
        q = p.moved(1.817 * sign, side=sign)
        duct(q, (0.179, 0.28, 0.32), (0.179, 1.937, 0.32), 0.115, p.steel)
        for h in (0.56, 1.66):
            q.box(0.147, h, 0.351, 0.397, 0.095, 0.309, p.graphite, True, cut=0.039)
        sheathed(
            q,
            [
                (-0.25, 0.47, 0.208),
                (-0.25, 0.47, 0.34),
                (-0.21, 0.61, 0.401),
                (0.34, 0.811, 0.401),
                (0.396, 1.0, 0.396),
                (0.396, 1.67, 0.396),
                (0.396, 1.78, 0.32),
                (0.396, 1.78, 0.197),
            ],
            0.055,
            p.oxide,
            7,
        )
        q.taper(
            -0.37,
            1.134,
            0.0,
            0.759,
            1.31,
            0.097,
            [(0.177, 0.0), (0.396, 0.0), (0.45, 0.047)],
            p.weathered,
            True,
        )
        q.box(-0.37, 1.211, 0.447, 0.583, 0.932, 0.046, p.slate, cut=0.036)
        for j in range(5):
            q.box(-0.369, 0.908 + j * 0.071, 0.47, 0.425, 0.033, 0.035, p.black)
        gauge(q.moved(-0.365, 1.466, 0.477), sign * 61.0)
        q.drum(-0.365, 1.466, 0.52, 0.011, 0.011, 0.019, p.graphite, 8)
        handle(q.moved(-0.381, 0.588, 0.443).moved(yaw=90.0), 0.387, p.brass)
    # A cast porcelain instrument arch inside the older flanged shoulder.
    p.taper(
        0.0, 1.24, 0.0, 2.172, 1.537, 0.355, [(0.182, 0.0), (0.33, 0.0), (0.389, 0.048)], p.hull, True, 4
    )
    p.box(0.0, 1.279, 0.383, 1.97, 1.217, 0.071, p.darkport, True, cut=0.245, segments=3)
    dial = p.moved(-0.456, 1.275, 0.414)
    dial.ring(0.0, 0.0, 0.029, 0.417, 0.417, 0.069, 0.071, p.slate, 32)
    dial.ring(0.0, 0.0, 0.076, 0.386, 0.386, 0.014, 0.037, p.brass, 32)
    dial.drum(0.0, 0.0, 0.022, 0.369, 0.369, 0.046, p.black, 28)
    for j in range(23):
        q = dial.moved(yaw=132.0 - 12.0 * j)
        q.box(
            0.0,
            0.303,
            0.054,
            0.013,
            0.081 if j % 4 == 3 else 0.042,
            0.023,
            p.orange if j < 4 else p.steel,
        )
    dial.moved(yaw=-32.0).box(0.0, 0.095, 0.078, 0.022, 0.354, 0.027, p.amber)
    dial.drum(0.0, 0.0, 0.078, 0.079, 0.079, 0.066, p.bronze, 12)
    # Section isolate, adjacent telltale rack and its guard handle.
    _valve(p.moved(0.272, 1.128, 0.444))
    p.box(0.262, 1.549, 0.437, 0.387, 0.179, 0.063, p.tire, cut=0.048)
    for j in range(4):
        p.box(0.262 + (j - 1.5) * 0.074, 1.549, 0.471, 0.047, 0.088, 0.013, p.cyan if j < 2 else p.slate)
    p.box(0.718, 1.273, 0.438, 0.305, 0.759, 0.064, p.slate, cut=0.046)
    p.box(0.664, 1.274, 0.476, 0.105, 0.636, 0.029, p.tire)
    for j in range(9):
        p.box(0.664, 1.04 + j * 0.059, 0.495, 0.058, 0.03, 0.013, p.amber if j < 5 else p.slate)
    handle(p.moved(0.784, 1.275, 0.469), 0.507, p.bronze)
    # The lower inspection lip doubles as a rigid stop for a service trolley.
    p.box(0.0, 0.48, 0.413, 2.282, 0.43, 0.431, p.graphite, True, cut=0.078)
    p.box(0.0, 0.475, 0.625, 2.136, 0.296, 0.052, p.steel, True, cut=0.058)
    p.box(0.0, 0.489, 0.648, 1.66, 0.152, 0.026, p.tire)
    for j in range(7):
        p.box((j - 3) * 0.215, 0.493, 0.659, 0.139, 0.047, 0.013, p.blue if j < 3 else p.slate)
    p.solid(0.0, 1.194, 0.43, 3.664, 1.129, 0.318, cut=0.119)


def feed(p):
    """Paired copper cyclone separators. Capped feeders converge at a common knockout pot."""
    _mount(p, p.oxide, p.amber)
    duct(p, (-2.264, 1.77, 0.365), (2.264, 1.77, 0.365), 0.128, p.graphite)
    for hand in (-1.0, 1.0):
        q = p.moved(hand * 1.368, side=hand)
        q.along((0.0, 0.254, 0.462), (0.0, 1.769, 0.462)).lathe(
            [
                (0.0, 0.129),
                (0.18, 0.133),
                (0.267, 0.183),
                (0.611, 0.302),
                (1.134, 0.302),
                (1.224, 0.278),
                (1.32, 0.212),
                (1.406, 0.097),
                (1.512, 0.092),
            ],
            p.bronze,
            18,
        )
        for h, rad in ((0.454, 0.17), (0.918, 0.329), (1.354, 0.331), (1.655, 0.148)):
            q.along((0.0, h - 0.043, 0.462), (0.0, h + 0.043, 0.462)).drum(
                0.0, 0.0, 0.043, rad, rad, 0.086, p.steel, 16
            )
            q.box(0.0, h, 0.316, rad * 1.983, 0.128, 0.307, p.graphite, True, cut=0.023)
        for i in range(2):
            x = 0.483 + i * 0.192
            sheathed(
                q,
                [
                    (x, 0.305, 0.184),
                    (x, 0.305, 0.464),
                    (x + 0.088, 0.47, 0.533),
                    (x + 0.088, 1.34, 0.535),
                    (x, 1.5, 0.447),
                    (x, 1.5, 0.206),
                ],
                0.074,
                p.graphite if i else p.cobalt,
                8,
            )
        link = q.moved(-0.66, 1.054)
        duct(link, (0.0, -0.688, 0.422), (0.0, 0.692, 0.422), 0.085, p.oxide)
        _valve(link.moved(z=0.51))
        q.solid(0.23, 1.043, 0.441, 1.187, 1.3, 0.616, cut=0.122)
        q.solid(-0.665, 1.04, 0.411, 0.338, 1.296, 0.419)
    p.taper(
        0.0,
        0.996,
        0.0,
        0.719,
        1.419,
        0.127,
        [(0.192, 0.0), (0.474, 0.0), (0.52, 0.035)],
        p.graphite,
        True,
    )
    p.box(0.0, 1.068, 0.516, 0.547, 1.105, 0.066, p.weathered, cut=0.087)
    for h in (0.887, 1.297):
        gauge(p.moved(0.0, h, 0.555), -135.0 + h * 109.0)
    p.box(0.0, 0.607, 0.557, 0.235, 0.114, 0.04, p.black)
    p.box(0.0, 0.607, 0.583, 0.127, 0.043, 0.016, p.amber)


def dampers(p):
    """Two banks of swept weather blades split by a bolted vertical drive."""
    _mount(p, p.slate, p.cyan)
    for side in (-1.0, 1.0):
        q = p.moved(side * 1.233)
        q.box(0.0, 1.117, 0.237, 1.959, 1.549, 0.073, p.tire, cut=0.127)
        for j in range(9):
            u = q.moved(y=0.476 + 0.166 * j, z=0.343).pitched(36.0)
            u.box(0.0, 0.0, 0.0, 1.928, 0.151, 0.12, p.graphite if j % 3 else p.slate, cut=0.051)
        q.solid(0.0, 1.125, 0.299, 1.9, 1.52, 0.229, cut=0.123)
        for j in (-1.0, 1.0):
            q.box(0.617 * j, 1.103, 0.422, 0.055, 1.552, 0.054, p.bronze)
    p.taper(
        0.0,
        1.118,
        0.0,
        0.487,
        1.744,
        0.171,
        [(0.182, 0.0), (0.364, 0.0), (0.41, 0.045)],
        p.weathered,
        True,
    )
    p.box(0.0, 1.119, 0.415, 0.156, 1.481, 0.051, p.black)
    p.box(0.0, 1.317, 0.44, 0.053, 0.706, 0.021, p.warm)
