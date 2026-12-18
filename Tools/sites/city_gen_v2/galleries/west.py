"""Crescent Quay, west. A hanging screen, the binding of the library and a foundry."""

from __future__ import annotations

from math import cos, sin, pi
from ..harbour import metal
from .shapes import CELL, arc, drape, low, pod, roundel, slats


def _shade(q, x, lamp):
    """A warm end lantern, shielded on the sea side by an ivory lobe."""
    v = q.moved(x, 5.126)
    v.box(0.0, 0.0, 0.168, 0.771, 3.512, 0.358, q.bronze, cut=0.289, segments=3)
    v.box(0.0, 0.0, 0.296, 0.499, 3.333, 0.288, q.tire, cut=0.233, segments=3)
    v.box(0.0, 0.0, 0.082 + 0.349, 0.189, 3.041, 0.142, lamp, cut=0.081)
    for s in (-1.0, 1.0):
        arc(
            v.moved(y=1.318 * s),
            0.0 if s > 0 else pi,
            pi if s > 0 else pi * 2.0,
            0.319,
            0.419,
            0.475,
            0.078,
            0.25,
            q.brass,
            12,
        )
    # Wing-shaped ceramic shell, small brass knuckles both at the head and foot.
    p = v.moved(x=-0.206)
    route = [
        (0.079, -1.58, 0.454),
        (-0.111, -1.086, 0.79),
        (-0.044, -0.041, 0.938),
        (-0.021, 0.834, 0.846),
        (0.045, 1.616, 0.478),
    ]
    metal.bend(p, route, [0.158, 0.236, 0.332, 0.184, 0.121], 0.155, q.hull, cut=0.034)
    for y in (-1.441, 1.44):
        v.box(-0.164, y, 0.419, 0.213, 0.198, 0.483, q.graphite, cut=0.038)
        roundel(v, -0.164, y, 0.668, 0.085)


def loft(q):
    """A high brass veil on the rear of the cantina and its service rooms."""
    low(q, 15.62, 7, metal.STONE, (0, 6), mark="court")
    drape(q, 15.65, 2.794, 7.914, q.timber, 12, reach=0.147)
    # The timber wall remains visible between the scalloped edges. Strands
    # twist through different elevations like bundles of woven copper wire.
    back = pod(q, 0.0, 5.451, 0.066, 12.282, 4.623, 0.203, q.bronze, q.darkport)
    for i in range(24):
        x = (i - 11.5) * 0.482
        height = 2.146 + 0.878 * (0.5 + 0.5 * sin(x * 0.738))
        u = back.moved(x=x, y=0.182 * cos(x * 2.139))
        u.box(0.0, 0.0, 0.047, 0.284, height, 0.112, q.timber)
        for val in (-1.0, 1.0):
            u.box(0.167 * val, 0.079, 0.043, 0.047, height - 0.361, 0.108, q.lit)
    for s in (-1.0, 1.0):
        _shade(q.moved(side=s), 6.83, q.warm)

    def edge(i, j):
        x = (i / 24.0 - 0.5) * 12.641
        y = 0.0 if j == 0 else 1.0
        depth = 0.816 + 0.42 * cos(x * 1.441) * (0.61 - y)
        a = 0.51 + 0.49 * sin(x * 0.913 - 0.175)
        return x, (3.164 + a * 0.79) * (1.0 - y) + (7.247 + 0.497 * a) * y, depth

    for j in (0, 1):
        row = [edge(i, j) for i in range(25)]
        metal.bend(q, row, 0.261, 0.166, q.hull, along=(0.0, 0.0, 1.0), cut=0.043)
        metal.bend(
            q, [(x, y + 0.066, z + 0.141) for x, y, z in row], 0.041, 0.069, q.brass, along=(0.0, 0.0, 1.0)
        )
        for k in (0, 4, 8, 12, 16, 20, 24):
            x, y, z = row[k]
            q.box(x, y, 0.493 * z, 0.116, 0.129, z + 0.054, q.bronze)
            roundel(q, x, y, z + 0.138, 0.067)
    for i in range(1, 24):
        x, y, z = edge(i, 0)
        _, y2, z2 = edge(i, 1)
        points = []
        for k in range(7):
            f = k / 6
            a = sin(pi * f)
            u = 0.251 * cos(x * 0.797) * a
            w = 0.289 + 0.148 * cos(x * 1.34)
            h = max(0.545, z + f * (z2 - z) + w * a)
            points.append((x + u, y + f * (y2 - y), h))
        metal.bend(
            q,
            points,
            [0.096, 0.144, 0.236, 0.269, 0.183, 0.123, 0.089],
            [0.106, 0.179, 0.197, 0.204, 0.175, 0.196, 0.116],
            q.brass if i % 3 else q.bronze,
        )
    # Windward lamellae close into a pair of free-spanning chord rails.
    for k in (0, 1):
        run = []
        for i in range(25):
            x = (i - 12) * 0.571
            y = 5.44 + 0.867 * cos(0.991 * x + k * 0.4) + k * 0.247
            run.append((x, y, 1.496 - 0.096 * k))
        metal.bend(q, run, 0.08, 0.092 if k == 0 else 0.065, q.brass, along=(0.0, 0.0, 1.0))
        for i in (0, 6, 12, 18, 24):
            x, y, z = run[i]
            q.box(x, y, 0.5 * z, 0.079, 0.123, z, q.bronze)
    for x in (-7.31, 7.31):
        q.beam((x, 3.157, 0.134), (x, 7.578, 0.346), 0.162, q.bronze, n=8)


def _pages(a):
    """Six long gilt pages hinged just outside the upper reading glass."""
    a.box(8.344, 6.659, 0.044, 4.608, 7.41, 0.129, a.cobalt, cut=0.388, segments=3)
    for k in range(6):
        x = 6.543 + 0.676 * k
        h = 9.617 + 0.632 * sin(1.784 * k)
        start = 3.411 + 0.299 * k
        depth = 0.959 + 0.142 * cos(0.89 * k)

        def path(t):
            return [
                (x + 0.313, start, 0.04),
                (x + 0.215, start + 0.349, 0.397),
                (x - 0.219, 6.932, depth + t),
                (x - 0.291, h - 0.466, depth * 0.717 + t),
                (x - 0.234, h, 0.084),
            ]

        metal.bend(a, path(0.0), (0.179, 0.259, 0.358, 0.299, 0.223), 0.368, a.hull, cut=0.068)
        metal.bend(a, path(0.189), 0.087, 0.069, a.brass)
        for y in (h, start):
            a.box(x, y, 0.101, 0.498, 0.183, 0.205, a.bronze, cut=0.041)
        a.box(x, 4.634, 0.13, 0.067, 2.41, 0.125, a.lit)
    # Rake the copper foot up to the highest page.
    pts = [(6.387, 3.113, 0.313), (8.796, 3.713, 0.491), (10.41, 4.777, 0.436)]
    metal.bend(a, pts, 0.311, 0.166, a.bronze, along=(0.0, 0.0, 1.0), cut=0.056)
    for x, y, z in pts:
        a.box(x, y, 0.51 * z, 0.227, 0.217, z, a.slate)
        roundel(a, x, y, z + 0.157, 0.057)


def folio(q):
    low(q, 21.52, 9, q.timber, (1, 3, 7), mark="reed")
    # The actual glazed library aperture at |x| <= 5.78, z=5.39..9.41
    # remains open. This band follows only its lintel.
    q.box(0.0, 9.973, 0.072, 21.339, 0.77, 0.176, q.darkport, cut=0.201)
    q.box(0.0, 10.276, 0.156, 20.959, 0.167, 0.148, q.brass, cut=0.057)
    q.box(0.0, 9.754, 0.167, 11.817, 0.092, 0.195, q.lit)
    for i in range(9):
        q.box((i - 4) * 1.28, 9.928, 0.224, 0.154, 0.487, 0.201, q.hull)
    for s in (-1.0, 1.0):
        _pages(q.moved(side=s))
    a = q.moved(y=3.941)
    a.box(0.0, 0.0, 0.049, 12.659, 2.324, 0.137, q.darkport, cut=0.224)
    for j in range(17):
        x = (j - 8) * 0.65
        a.box(x, 0.0, 0.124, 0.314, 1.879, 0.055, q.timber, cut=0.126)

    def fold(x, k):
        return 3.719 + 0.169 * k + 0.362 * sin(x * 1.327 - 0.306 * k)

    for i in range(3):
        span = [(0.476 * j, fold(0.476 * j, i), 0.202 + i * 0.086) for j in range(-12, 13)]
        metal.bend(
            q, span, 0.149, 0.138 if i != 1 else 0.079, (q.hull, q.lit, q.brass)[i], along=(0.0, 0.0, 1.0)
        )
        for x, y, z in span[1::4]:
            q.box(x, y, z * 0.494, 0.138, 0.092, z, q.bronze)


def _exchanger(v):
    """Annealed vanes in a double-skinned return. Upper lips follow one pitch."""
    for j in range(5):
        x = j * 0.681 - 1.326
        p = v.moved(x=x)
        a = 0.42 * sin(j * 0.96)
        tooth = ((-0.197, -1.867), (0.23, -1.713), (0.21, 1.294 + a), (-0.193, 1.674 + a))
        metal.plate(p, tooth, -0.02, 0.28, v.bronze)
        for y in (-1.31, -0.794, -0.231, 0.317, 0.861):
            p.box(0.0, y, 0.207, 0.492, 0.16, 0.255, v.tire, cut=0.04)
            p.box(0.0, y, 0.319, 0.418, 0.073, 0.081, v.oxide)
        p.box(0.0, -1.729, 0.179, 0.533, 0.099, 0.334, v.brass)
        p.box(0.0, 1.412 + a, 0.209, 0.452, 0.196, 0.377, v.steel, cut=0.055)
    for s in (-1.0, 1.0):
        v.box(1.627 * s, -0.065, 0.181, 0.096, 3.993, 0.642, v.graphite)
        v.box(1.627 * s, -0.151, 0.497, 0.117, 3.673, 0.082, v.brass)


def basin(q):
    low(q, 15.65, 7, q.graphite, (2, 4), mark="rail")
    drape(q, 15.681, 2.792, 7.646, q.darkport, 11)
    # Two flared snorkels push outward at the shoulders and fold back into
    # the service slot. The bronze arch supports the intermediate baffles.
    for s in (-1.0, 1.0):
        a = q.moved(side=s)
        v = pod(a, 4.644, 5.136, 0.073, 4.063, 4.386, 0.239, q.slate, q.darkport)
        _exchanger(v)
        start = 7.068
        points = [
            (start, 2.913, 0.183),
            (7.271, 3.444, 0.619),
            (7.144, 6.317, 0.932),
            (6.883, 7.067, 0.973),
            (6.187, 7.427, 0.957),
            (4.191, 7.436, 0.956),
            (3.293, 7.032, 0.77),
            (2.427, 5.813, 0.491),
            (1.43, 5.439, 0.074),
        ]
        metal.bend(a, points, 0.258, 0.258, q.oxide, sides=10)
        for p in points[1:-1]:
            x, y, z = p
            a.box(x, y, z * 0.51, 0.224, 0.264, z, q.bronze)
            roundel(a, x, y, z + 0.119, 0.078)
        # Removable outer armature. Rounded fork closes to the hub below.
        b = [
            (7.438, 2.811, 0.082),
            (6.94, 3.316, 0.346),
            (5.816, 3.593, 1.13),
            (3.836, 3.302, 1.221),
            (2.123, 4.119, 0.933),
            (1.228, 5.967, 0.316),
        ]
        metal.bend(
            a, b, [0.135, 0.272, 0.337, 0.363, 0.317, 0.191], 0.247, q.hull, along=(0.0, 0.0, 1.0), cut=0.039
        )
        arc_pts = [(x, y + 0.029, z + 0.113) for x, y, z in b]
        metal.bend(a, arc_pts, 0.078, 0.087, q.brass, along=(0.0, 0.0, 1.0))
        for x, y, z in b[2:5]:
            roundel(a, x, y - 0.012, z + 0.169, 0.101)
    screen = pod(q, 0.0, 5.294, 0.04, 3.793, 4.365, 0.319, q.bronze, CELL)
    slats(screen, 3.232, 3.819, 12, q.slate, throw=0.317, slope=0.113)
    for s in (-1.0, 1.0):
        v = screen.moved(side=s)
        v.box(0.981, 0.0, 0.251, 0.188, 4.237, 0.34, q.brass)
        v.box(0.981, 0.0, 0.436, 0.074, 3.931, 0.039, q.lit)
