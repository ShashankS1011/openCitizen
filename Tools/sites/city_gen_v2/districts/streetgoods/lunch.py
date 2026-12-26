"""Street cooking rigs sharing the cold box, rails and folded tow handle."""

from math import sin, cos, tau

from . import carts
from .hardware import eye, rag

ROLE = "trolley"
CATALOGUE = ("roaster", "steam", "soda")


def _bowls(q, count):
    for j in range(count):
        q.moved(z=0.024 * j).lathe(
            [
                (-0.005, 0.045),
                (0.008, 0.05),
                (0.053, 0.078),
                (0.072, 0.079),
                (0.072, 0.065),
                (0.035, 0.053),
            ],
            q.hull if j % 2 == 0 else q.brass,
            10,
        )
    q.drum(0, 0, 0.024 * (count - 1) + 0.038, 0.052, 0.052, 0.012, q.timber, 10)


def steam(m):
    """Banded steamer baskets, lidded rice pots and a pile of waiting bowls."""
    q = carts.catering(m, m.red).moved(z=0.85)
    vessel = q.moved(-0.255, 0.02)
    vessel.lathe(
        [(-0.015, 0.207), (0.037, 0.236), (0.078, 0.235), (0.093, 0.204)],
        q.graphite,
        16,
    )
    vessel.drum(0, 0, 0.257, 0.2, 0.2, 0.359, q.timber, 18)
    for z in (0.105, 0.201, 0.292, 0.387):
        vessel.ring(0, 0, z, 0.214, 0.214, 0.02, 0.019, q.brass, 16)
        for j in range(3):
            vessel.moved(yaw=120 * j).box(
                0, -0.202, z + 0.038, 0.032, 0.012, 0.074, q.red, cut=0.005
            )
    vessel.lathe(
        [(0.413, 0.19), (0.443, 0.211), (0.472, 0.202), (0.494, 0.124), (0.511, 0.07)],
        q.red,
        18,
    )
    vessel.drum(0, 0, 0.508, 0.065, 0.065, 0.019, q.graphite, 14)
    eye(vessel.moved(z=0.514), 0.108, 0.042, q.brass, 0.019)
    vessel.drum(0, 0, 0.23, 0.218, 0.218, 0.487, -1, 12, True)
    for x in (0.123, 0.367):
        pot = q.moved(x, 0.117)
        pot.lathe(
            [
                (-0.01, 0.067),
                (0.034, 0.098),
                (0.169, 0.104),
                (0.194, 0.098),
                (0.202, 0.089),
            ],
            q.hull,
            12,
        )
        pot.lathe(
            [(0.185, 0.101), (0.205, 0.113), (0.232, 0.082), (0.235, 0.043)], q.red, 12
        )
        pot.drum(0, 0, 0.244, 0.029, 0.029, 0.044, q.brass, 8)
        _bowls(q.moved(x, -0.162), 3 if x < 0.25 else 2)
    q.solid(0.238, 0.105, 0.117, 0.448, 0.197, 0.24, cut=0.033)
    rag(q.moved(-0.288, -0.376, -0.049), 0.223, 0.307, q.hull, q.red, 0.006)


def roaster(m):
    """Two brass brew heads and a pair of shot cups below a curved enamel cover."""
    q = carts.catering(m, m.orange).moved(z=0.851)
    unit = q.moved(-0.095, 0.041)
    unit.box(0, 0, 0.039, 0.767, 0.467, 0.103, q.graphite, cut=0.069, segments=3)
    unit.box(0, -0.04, 0.083, 0.671, 0.327, 0.029, q.brass, cut=0.037)
    for j in range(-5, 6):
        unit.box(0.052 * j, -0.077, 0.1, 0.016, 0.211, 0.007, q.graphite, cut=0.006)
    unit.box(0, 0.127, 0.267, 0.638, 0.201, 0.468, q.graphite, cut=0.039)
    unit.taper(
        0,
        0,
        0,
        0.756,
        0.5,
        0.105,
        [(0.306, 0.056), (0.351, 0), (0.476, 0), (0.526, 0.064)],
        q.graphite,
        n=4,
    )
    unit.rim(0, 0, 0.452, 0.768, 0.513, 0.017, 0.106, 0.02, q.brass, 3)
    for x in (-0.028, 0.028):
        unit.elevation(x, -0.248, 0.395).drum(0, 0, 0, 0.012, 0.012, 0.015, q.jade, 8)
    for x in (-0.145, 0.145):
        s = unit.moved(x, -0.131)
        s.lathe(
            [(0.259, 0.029), (0.267, 0.057), (0.311, 0.074), (0.329, 0.063)],
            q.brass,
            12,
        )
        s.beam((0, -0.02, 0.291), (0.039, -0.185, 0.284), 0.033, q.graphite, n=7)
        s.lathe(
            [
                (0.092, 0.039),
                (0.12, 0.05),
                (0.196, 0.054),
                (0.198, 0.044),
                (0.139, 0.04),
            ],
            q.hull,
            12,
        )
        s.drum(0, 0, 0.159, 0.044, 0.044, 0.012, q.timber, 10)
        panel = s.elevation(0, -0.11, 0.394)
        panel.drum(0, 0, 0.017, 0.047, 0.047, 0.039, q.brass, 14)
        panel.drum(0, 0, 0.039, 0.039, 0.039, 0.011, q.hull, 14)
        panel.beam((0, -0.01, 0.046), (-0.019, 0.018, 0.046), 0.007, q.graphite, n=6)
    unit.solid(0, 0, 0.253, 0.722, 0.442, 0.521, cut=0.073)
    bean = q.moved(0.414, 0.113)
    bean.lathe(
        [(-0.005, 0.083), (0.032, 0.109), (0.242, 0.104), (0.265, 0.081)], q.timber, 12
    )
    bean.drum(0, 0, 0.259, 0.111, 0.111, 0.051, q.brass, 12)
    _bowls(q.moved(0.414, -0.132), 3)
    q.solid(0.417, 0.113, 0.125, 0.192, 0.187, 0.278, cut=0.039)


def soda(m):
    """Three pressure flasks feed a swept dispenser with a removable drip screen."""
    q = carts.catering(m, m.hull).moved(z=0.852)
    for i, x in enumerate((-0.374, -0.151, 0.072)):
        s = q.moved(x, 0.133)
        s.lathe(
            [
                (-0.01, 0.072),
                (0.035, 0.095),
                (0.343, 0.095),
                (0.377, 0.084),
                (0.409, 0.046),
                (0.423, 0.034),
            ],
            q.red if i == 1 else q.hull,
            12,
        )
        for z in (0.061, 0.287):
            s.ring(0, 0, z, 0.099, 0.099, 0.012, 0.025, q.brass, 12)
        s.drum(0, 0, 0.423, 0.051, 0.051, 0.049, q.graphite, 8)
        s.cable(
            [
                (0, 0, 0.438),
                (0, -0.006, 0.512),
                (0.024, -0.05, 0.545),
                (0.025, -0.15, 0.542),
                (0.02, -0.236, 0.462),
            ],
            0.031,
            q.graphite,
            7,
        )
    q.box(-0.129, -0.191, 0.056, 0.801, 0.203, 0.121, q.brass, cut=0.043, segments=2)
    q.box(-0.129, -0.191, 0.106, 0.762, 0.174, 0.037, q.graphite, cut=0.036)
    q.box(-0.128, -0.046, 0.245, 0.79, 0.089, 0.401, q.hull, cut=0.04)
    q.box(-0.128, -0.097, 0.394, 0.803, 0.201, 0.139, q.red, cut=0.062, segments=3)
    for x in (-0.359, -0.136, 0.087):
        q.drum(x, -0.148, 0.309, 0.026, 0.026, 0.099, q.brass, 9)
        q.beam((x, -0.179, 0.391), (x, -0.218, 0.454), 0.027, q.graphite, n=7)
    _bowls(q.moved(0.376, 0.13), 4)
    _bowls(q.moved(0.411, -0.123), 3)
    q.solid(-0.132, -0.018, 0.22, 0.79, 0.451, 0.463, cut=0.044)
    q.solid(0.4, 0.002, 0.07, 0.156, 0.391, 0.15, cut=0.034)
