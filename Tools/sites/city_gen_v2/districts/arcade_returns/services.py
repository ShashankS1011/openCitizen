"""Open feedwater manifolds on flank walls. The old stone is the back of the bay."""

from ...nightlane.metal import cubic
from ...harbour.metal import bend
from .metal import rib, adjuster, shutter, ring


def capsule(p):
    """Replaceable filter with screwed end caps and a small level window."""
    g = p.pitched(-90.0)
    g.lathe(
        [
            (0.379, 0.064),
            (0.461, 0.099),
            (0.488, 0.1),
            (0.547, 0.123),
            (1.772, 0.123),
            (1.854, 0.095),
            (1.877, 0.061),
        ],
        p.slate,
        n=14,
    )
    for h in (0.714, 1.644):
        g.drum(0.0, 0.0, h, 0.137, 0.137, 0.059, p.graphite, n=14)
        g.drum(0.0, 0.0, h + 0.038, 0.127, 0.127, 0.021, p.steel, n=14)
    p.box(0.0, 1.164, 0.119, 0.09, 0.689, 0.026, p.darkport, cut=0.041, segments=2)
    p.box(0.0, 1.07, 0.133, 0.031, 0.411, 0.017, p.arc, cut=0.012)


def riser(p, w, h, style):
    """Wall cleats and perforated sill with full arcs at both valve heads."""
    hot = style == "brass"
    cover = p.bronze if hot else p.cobalt
    line = p.warm if hot else p.arc
    stock = p.steel
    for y in (0.211, h - 0.216):
        p.box(0.0, y, 0.061, w - 0.119, 0.286, 0.131, p.graphite, True, cut=0.076, segments=2)
        p.box(0.0, y, 0.094, w - 0.205, 0.21, 0.188, cover, True, cut=0.067, segments=2)
        p.box(0.0, y, 0.184, w - 0.446, 0.06, 0.033, p.darkport, cut=0.026)
    x0 = -w * 0.5 + 0.46
    # Exposed square frame held against the rear surface through the cross rails.
    p.box(x0 + 0.375, h * 0.5, 0.012, 1.095, h - 0.207, 0.038, p.graphite, cut=0.098, segments=2)
    p.solid(x0 + 0.375, h * 0.5, 0.128, 1.099, h - 0.374, 0.269, cut=0.094)
    for x in (x0, x0 + 0.378, x0 + 0.755):
        q = p.moved(x=x)
        capsule(q.moved(z=0.128))
        q.box(0.0, 0.321, 0.119, 0.088, 0.318, 0.091, stock, cut=0.035)
        q.box(0.0, h * 0.5 + 0.798, 0.113, 0.107, h - 1.814, 0.123, cover, cut=0.045)
    edge = x0 + 1.326
    for i in range(3):
        x = edge + i * 0.122
        fit = p.moved(x)
        pts = cubic(
            (-1.206 + 0.263 * i, h - 0.379, 0.083),
            (-1.206 + 0.263 * i, h - 0.875, 0.098),
            (0.0, h - 0.459 - i * 0.166, 0.107),
            (0.0, h - 1.11 - i * 0.09, 0.107),
            7,
        )
        rib(fit, pts, 0.09, 0.111, cover if i == 1 else stock)
        fit.box(
            0.0,
            0.918,
            0.104,
            0.091,
            1.404,
            0.121,
            cover if i == 1 else stock,
            cut=0.027,
            segments=2,
        )
    shutter(p, edge + 0.19, 0.467, 0.685, 0.462, cover, 5)
    pivot = p.moved(edge + 0.166, 1.245)
    pivot.drum(0.0, 0.0, 0.122, 0.306, 0.306, 0.13, p.graphite, n=24)
    ring(pivot, 0.252, 0.045, 0.15, 0.069, stock, n=24)
    pivot.drum(0.0, 0.0, 0.205, 0.197, 0.197, 0.045, p.darkport, n=24)
    pivot.moved(yaw=-32.0).box(-0.046, 0.0, 0.232, 0.249, 0.025, 0.021, line, cut=0.01)
    adjuster(pivot, 0.0, 0.0, 0.239, 0.064, cover, p.graphite)
    p.solid(edge + 0.166, 0.936, 0.119, 0.663, 1.478, 0.258, cut=0.096)


def vault(p, style):
    """Carry the acoustic canopy on the gallery side of the intermediate landing."""
    civic = style == "palm"
    collar, finish, lamp = (p.bronze, p.wood, p.warm) if civic else (p.slate, p.cobalt, p.arc)
    # The stone sill is uninterrupted. All the projecting springers pick
    # up the same upper wall rail, with no supports in the walking lane.
    p.box(0.0, 0.16, 0.076, 5.52, 0.241, 0.164, p.graphite, cut=0.086, segments=2)
    p.box(0.0, 0.189, 0.15, 5.464, 0.108, 0.103, finish, cut=0.045)
    p.box(0.0, 1.524, 0.031, 5.36, 2.57, 0.079, p.darkport, cut=0.318, segments=4)
    p.box(0.0, 3.203, 0.081, 5.451, 1.061, 0.177, finish, cut=0.103, segments=2)
    p.solid(0.0, 1.915, 0.12, 5.47, 3.744, 0.259, cut=0.119)
    p.box(0.0, 3.703, 0.942, 5.529, 0.138, 1.892, p.graphite, cut=0.052, segments=2)
    p.box(0.0, 3.619, 1.796, 5.369, 0.132, 0.401, collar, cut=0.064, segments=2)
    p.box(0.0, 3.59, 1.98, 4.892, 0.04, 0.051, p.graphite, cut=0.018)
    p.solid(0.0, 3.622, 0.99, 5.536, 0.29, 2.015, cut=0.068)
    for i in range(7):
        p.box(
            0.0,
            3.568,
            0.285 + 0.183 * i,
            5.032,
            0.171,
            0.091,
            finish if i % 3 else collar,
            cut=0.034,
        )
    for side in (-1.0, 1.0):
        f = p.moved(side=side)
        # The lit wash points down onto the existing walk.
        f.box(1.386, 3.498, 1.713, 1.946, 0.168, 0.268, p.graphite, cut=0.063, segments=2)
        f.box(1.386, 3.418, 1.731, 1.763, 0.061, 0.079, lamp, cut=0.023)
        for x in (0.27, 1.49, 2.524):
            f.box(x, 1.535, 0.103, 0.218, 2.789, 0.184, collar, cut=0.063, segments=2)
            f.box(x, 1.604, 0.197, 0.144, 2.464, 0.068, finish, cut=0.052, segments=2)
            f.box(x, 0.807, 0.219, 0.068, 0.737, 0.029, collar, cut=0.026)
            f.box(x, 1.919, 0.237, 0.024, 1.182, 0.019, lamp, cut=0.009)
            a = cubic((x, 2.727, 0.109), (x, 3.449, 0.24), (x, 3.06, 1.537), (x, 3.631, 1.827), 9)
            bend(f, a, 0.208, 0.207, collar)
            bend(f, [(u, y - 0.095, z + 0.028) for u, y, z in a], 0.078, 0.045, finish)
            f.solid(x, 3.163, 0.791, 0.222, 0.921, 1.51, cut=0.082)
        # A family of rolled return fins, each end held in a continuous slot.
        for j in range(6):
            u = 0.464 + 0.161 * j
            x0 = 0.711 + 0.091 * j
            nodes = cubic(
                (x0, 0.19, 0.139), (x0, 0.86, 0.171), (u, 1.753, 0.172), (u, 2.872, 0.083), 9
            )
            rib(f, nodes, 0.089, 0.113, collar if j in (1, 4) else finish)
        f.box(1.99, 1.447, 0.094, 0.708, 2.112, 0.066, finish, cut=0.223, segments=4)
        f.box(1.99, 1.432, 0.133, 0.589, 1.893, 0.035, p.darkport, cut=0.164, segments=3)
        for j in range(11):
            f.moved(1.991, 0.749 + 0.133 * j, 0.161).pitched(-24.0).box(
                0.0, 0.0, 0.0, 0.459, 0.065, 0.09, collar, cut=0.019
            )
        f.box(1.987, 0.544, 0.128, 0.543, 0.158, 0.086, p.graphite, cut=0.062)
        for x in (1.806, 2.169):
            adjuster(f, x, 0.544, 0.171, 0.025, collar, p.darkport)


def soffit(m, style):
    """The two spring lines share a suspended acoustic ceiling, short of the escalator."""
    civic = style == "palm"
    trim, timber, lamp = (m.bronze, m.wood, m.warm) if civic else (m.steel, m.cobalt, m.arc)
    # The seven rails are fixed through the old slab. A narrow, visible
    # expansion joint separates this insert from each sidewall support.
    m.solid(0.0, -3.05, 0.461, 7.197, 5.976, 0.463, cut=0.116)
    for j in range(7):
        y = -0.261 - j * 0.935
        m.box(0.0, y, 0.632, 7.24, 0.183, 0.139, m.graphite, cut=0.032)
        for side in (-1.0, 1.0):
            # Returning from a keystone to the sides, with a shadow line.
            p = m.moved(y=y, side=side)
            curve = cubic(
                (0.0, 0.0, 0.347),
                (1.087, 0.0, 0.563),
                (2.76, 0.0, 0.576),
                (3.644, 0.0, 0.268),
                n=10,
            )
            bend(p, curve, 0.144, 0.149, trim, along=(0.0, 1.0, 0.0))
            bend(
                p,
                [(x, v, z - 0.074) for x, v, z in curve],
                0.054,
                0.032,
                timber,
                along=(0.0, 1.0, 0.0),
            )
    for side in (-1.0, 1.0):
        p = m.moved(side=side)
        for i in range(6):
            x = 0.441 + 0.492 * i
            p.box(x, -3.069, 0.558, 0.214, 5.968, 0.117, timber, cut=0.068, segments=2)
        p.box(3.462, -3.069, 0.358, 0.316, 5.969, 0.171, m.graphite, cut=0.061)
        p.box(3.464, -3.069, 0.286, 0.227, 5.92, 0.104, trim, cut=0.052)
        for i in range(3):
            p.box(3.468, -1.134 - i * 1.92, 0.229, 0.052, 1.74, 0.04, lamp, cut=0.023)
    m.box(0.0, -3.076, 0.454, 0.413, 6.01, 0.463, m.graphite, cut=0.121, segments=3)
    m.box(0.0, -3.076, 0.238, 0.339, 5.966, 0.098, trim, cut=0.107, segments=2)
    for j in range(4):
        y = -0.877 - j * 1.473
        m.box(0.0, y, 0.186, 0.235, 1.326, 0.098, m.graphite, cut=0.099, segments=3)
        m.box(0.0, y, 0.139, 0.151, 1.184, 0.052, lamp, cut=0.073, segments=3)
    m.solid(0.0, -3.08, 0.204, 0.397, 5.95, 0.194, cut=0.108)
