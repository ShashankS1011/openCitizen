"""Folded weather sail above the tasting hall.

A side camber and real bearings give the high intake the same civic
character as the small field of cups and valves on the street below.
"""

from __future__ import annotations

from .forms import (
    HONEY,
    WHITE,
    bend,
    loop,
    oval,
    sector,
    skin,
    tube,
)

# Pier abscissa, top of intake, half-chord. The rising edge catches a
# breeze across the roofs. The return falls steeply into the wing.
STATIONS = (
    (3.498, 5.788, 0.203),
    (4.056, 5.924, 0.253),
    (4.914, 6.156, 0.447),
    (5.834, 6.498, 0.519),
    (6.856, 7.017, 0.601),
    (7.799, 7.619, 0.632),
    (8.507, 8.016, 0.636),
    (9.011, 8.234, 0.577),
    (9.692, 8.357, 0.412),
    (10.126, 8.347, 0.324),
    (10.476, 8.176, 0.264),
    (10.779, 7.811, 0.208),
    (10.917, 7.248, 0.155),
    (11.016, 6.646, 0.138),
    (11.126, 5.587, 0.098),
)


def root(p, i):
    """Raise each copper feed through a sealed cast socket on its own wing."""
    from .ferment import height

    x, y = 2.901, 2.162
    q = p.moved(x, y)
    foot = [(u, v, height(i, x + u, y + v) - 0.083) for u, v, _ in oval(0.0, 0.0, 0.0, 0.239, 0.239, 12)]
    top = max(5.653, height(i, x, y) + 0.259)
    q.loft([foot, oval(0.0, 0.0, top - 0.048, 0.218, 0.218, 12)], p.slate)
    q.drum(0.0, 0.0, top - 0.088, 0.257, 0.257, 0.101, p.brass, 12)
    q.drum(0.0, 0.0, top - 0.004, 0.197, 0.197, 0.112, p.bronze, 12)
    q.drum(0.0, 0.0, top + 0.053, 0.096, 0.096, 0.046, p.steel, 7)


def face(i, f, t):
    """One evaluated contour for both ribs and their folding leaves."""
    from .ferment import height

    x, h, w = STATIONS[i]
    m = height(1, x, 5.781) + 0.126
    y = 5.623 + 0.277 * f + t * w
    z = (1.0 - f) * m + f * h - 0.241 * w * t
    return x, y, z


def leaf(p, i, j, top, stock):
    # Surface width tapers as the inlet rolls back to the bearing.
    width = 1.0 if top == 1.0 else 0.844

    def at(u, k):
        x, y, z = face(k, top, u * width)
        return x, y, z - (0.0 if top == 1.0 else 0.077 * u) + 0.046 * (1.0 - u * u)

    cuts = [[at(s, k) for k in range(i, j + 1)] for s in (-1.0, 0.0, 1.0)]
    skin(p, cuts, 0.096 if top == 1.0 else 0.081, stock)
    tube(p, cuts[-1], 0.069 if top == 1.0 else 0.054, p.brass, 7)
    tube(p, cuts[0], 0.044, p.steel, 7)
    if top == 1.0:
        tube(p, [(x, y, z - 0.119) for x, y, z in cuts[-1]], 0.072, p.blue, 8)
        # The visible cap carries a rolled eave to either side.
        path = [(x, y, z + 0.031) for x, y, z in cuts[1]]
        bend(p, path, 0.191, 0.101, p.slate, along=(0.0, 1.0, 0.0))
        skin(p, cuts, 0.146, -1, True)


def shoe(q, x, y, z, r, cap):
    from .ferment import height

    # A bed of variable thickness leaves the indoor skin intact.
    base = [(u, v, height(1, x + u, y + v) - z - 0.067) for u, v, _ in oval(0.0, 0.0, 0.0, r, r, 12)]
    q.loft([base] + [oval(0.0, 0.0, t, d, d, 12) for t, d in cap], q.slate)


def pivot(p, i):
    from .ferment import height

    x = STATIONS[i][0]
    y = 5.717
    z = height(1, x, y)
    q = p.moved(x, y, z)
    shoe(q, x, y, z, 0.24, [(0.209, 0.218), (0.403, 0.127)])
    loop(q, 0.203, 0.109, 0.074, 0.066, p.brass, 14)
    path = [face(i, f, 0.0) for f in (0.0, 0.369, 0.759, 1.0)]
    bend(p, path, 0.154, 0.198, p.bronze, solid=True)
    for t in (-1.0, 1.0):
        bend(p, [face(i, f, 0.883 * t) for f in (0.0, 0.376, 0.748, 1.0)], 0.107, 0.153, p.slate)
        p.beam(path[0], face(i, 0.095, 0.929 * t), 0.126, p.steel, n=7)
        p.beam(path[-1], face(i, 1.0, 0.922 * t), 0.102, p.steel, n=7)
    if i in (4, 7, 9):
        # Bronze side pins exposed to the street.
        for f in (0.384, 0.719):
            x, y, z = face(i, f, 0.949)
            g = p.elevation(x, y, z)
            g.drum(0.0, 0.0, -0.019, 0.149, 0.149, 0.177, p.steel, 10)
            g.drum(0.0, 0.0, -0.109, 0.092, 0.092, 0.084, p.brass, 8)
            g.drum(0.0, 0.0, -0.149, 0.041, 0.041, 0.031, HONEY, 8)


def build(p):
    from .ferment import height

    for i in (1, 3, 4, 7, 9, 11, 14):
        pivot(p, i)
    leaf(p, 0, len(STATIONS) - 1, 1.0, p.blue)
    leaf(p, 2, 11, 0.693, WHITE)
    leaf(p, 4, 12, 0.381, p.bronze)
    # A preloaded diagonal strut holds the front spar above the return.
    for s in (-1.0, 1.0):
        a = face(4, 0.096, 0.644 * s)
        b = face(7, 0.923, 0.743 * s)
        c = tuple((x + y) * 0.5 for x, y in zip(a, b))
        p.beam(a, b, 0.104, p.steel, n=7)
        p.beam(tuple(0.955 * x + 0.045 * y for x, y in zip(a, c)), c, 0.151, p.brass, n=8)
        p.beam(face(11, 0.112, 0.867 * s), face(9, 0.917, 0.828 * s), 0.107, p.steel, n=8)
    # A fan spindle and chained adjustment cam protrude into the open end.
    x = 10.585
    y = 5.953
    z = height(1, x, y)
    q = p.moved(x, y, z)
    shoe(q, x, y, z, 0.291, [(0.221, 0.312), (0.311, 0.244), (1.054, 0.215)])
    loop(q, 0.297, 0.173, 0.074, 0.077, p.brass, 16)
    for j in range(4):
        loop(q, 0.218, 0.473 + 0.147 * j, 0.098, 0.072, WHITE, 16)
    g = q.elevation(0.0, 0.117, 0.997)
    g.drum(0.0, 0.0, 0.0, 0.374, 0.374, 0.711, p.bronze, 16)
    loop(g, 0.353, -0.332, 0.091, 0.108, p.steel, 16)
    sector(g, 0.176, 0.281, 53.0, 289.0, -0.399, -0.324, p.blue, 12)
    g.drum(0.0, 0.0, -0.403, 0.119, 0.119, 0.107, p.brass, 10)
    p.beam((x, y, z + 0.921), face(11, 0.399, 0.176), 0.176, p.steel, n=8)


def vents(p):
    """Two low drying vents fitted inside different bays of the fruit hall."""
    from .ferment import height

    for k, x in enumerate((4.511, 6.113)):
        plane = height(0, x, 5.073)
        tilt = 0.281 if k == 0 else 0.147
        # Chamfer at the front, returned lead flashing where the sill
        # follows the roof. Keep the corners within the pressed ribs.
        a = p.moved(x)

        def rib(y, x0, x1, top):
            # The lower edge follows the pressed skin rather than
            # dropping a rectangular housing through the public ceiling.
            return [
                (x0, y, height(0, x + x0, y) - 0.064),
                (x0, y, top),
                (x1, y, top),
                (x1, y, height(0, x + x1, y) - 0.064),
            ]

        for s in (-1.0, 1.0):
            a.loft(
                [
                    rib(y, 0.509 * s - 0.057, 0.509 * s + 0.057, z)
                    for y, z in (
                        (5.041, plane + 0.132),
                        (5.343, plane + tilt * 0.697),
                        (5.794, plane + tilt),
                        (6.182, plane + 0.034),
                        (6.283, plane - 0.067),
                    )
                ],
                p.timber,
            )
        a.loft([rib(y, -0.488, 0.488, plane + 0.079) for y in (5.823, 6.036)], p.black)
        a.loft(
            [
                rib(y, -0.552, 0.552, z)
                for y, z in ((5.082, plane + 0.167), (5.745, plane + tilt), (6.226, plane + 0.018))
            ],
            -1,
            True,
        )
        paths = [
            [(dx, v, plane + d) for dx in (-0.603, -0.281, 0.0, 0.281, 0.603)]
            for v, d in (
                (4.99, 0.141),
                (5.31, tilt + 0.065),
                (5.819, tilt + 0.076),
                (6.174, 0.104),
                (6.313, 0.019),
            )
        ]
        skin(a, paths, 0.105, p.bronze)
        for u in (0, 4):
            tube(a, [row[u] for row in paths], 0.047, p.brass, 7)
        for k2 in range(4):
            a.box(0.0, 6.102, plane - 0.128 - k2 * 0.13, 0.963, 0.159, 0.077, p.blue if k else p.slate)
            a.box(0.0, 6.162, plane - 0.119 - k2 * 0.13, 0.998, 0.136, 0.033, p.brass)
        a.box(0.0, 6.004, plane - 0.012, 1.065, 0.279, 0.106, p.steel)
