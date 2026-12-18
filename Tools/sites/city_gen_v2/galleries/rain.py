"""Sun catchers on the two western foot islands beside the Navigator.

A pair of interleaved baffles and two curved water returns. The shaded
floor and gates of each original bus shelter remain undisturbed, including
its zinc solar panes. Each pair of feet grips the upper rail over its posts.
"""

from math import cos, sin, pi
from ..harbour import metal
from .exchange import NORTH, SOUTH
from .shapes import CELL


LENGTH = NORTH[1] - SOUTH[1]
INSET = 1.106
SPAN = LENGTH - 2.0 * INSET
GRADE = NORTH[2] - SOUTH[2]


def rail(t):
    """Longitudinal radius, fore-aft station and height of the collector."""
    bow = max(0.0, sin(t * pi)) ** 0.617
    radius = 2.449 + bow * (1.529 + 0.262 * sin(pi * 2 * t + 0.077))
    y = INSET + t * SPAN
    z = 3.718 + t * GRADE + bow * (5.577 + 0.382 * sin(pi * 2 * t))
    return radius, y, z


def outer(t, span):
    # The central hollow widens towards the street. Return the corners to
    # the support at either end rather than cutting the first and last fins.
    r, y, z = rail(t)
    shape = sin(t * pi)
    width = 0.623 + shape * (1.685 + 0.214 * cos(pi * t * 4.0))
    k = shape * 0.844
    return (
        r + 0.048 + span * width,
        y + 0.464 * span * sin(2.0 * pi * t),
        z + 0.114 + span * (0.307 + 1.228 * k) - 0.119 * sin(span * pi),
    )


def inner(t, span):
    r, y, z = rail(t)
    shape = sin(t * pi)
    x = r - 0.063 - span * (0.872 + 1.39 * shape)
    return (
        x,
        y + 0.239 * span * cos(pi * t),
        z + 0.124 - span * (0.329 + 0.815 * shape) + 0.147 * sin(pi * span),
    )


def seat(v):
    """Captive saddle on the 3.6 m top rail. Duplicate on the other post."""
    x = rail(0.0)[0]
    v.box(x, 0.0, 3.591, 0.655, 0.405, 0.128, v.graphite, cut=0.062)
    v.box(x, 0.0, 3.693, 0.791, 0.561, 0.163, v.hull, cut=0.105, segments=2)
    v.rim(x, 0.0, 3.734, 0.759, 0.547, 0.074, 0.096, 0.102, v.bronze, 2)
    for s in (-1.0, 1.0):
        metal.pin(v, x + s * 0.283, -0.147, 3.838, 0.044)
        metal.pin(v, x + s * 0.283, 0.147, 3.838, 0.044)
    # The low side of the ramp is supported from the rigid front and rear
    # headers, not by unsupported sheet metal at the centre of the old roof.
    v.box(2.948, -1.073, 3.385, 0.158, 0.784, 0.131, v.slate, cut=0.044)
    metal.bend(
        v,
        [(2.941, -1.253, 3.393), (2.957, -0.741, 4.123), (2.906, -0.185, 4.819), (2.779, 0.49, 5.213)],
        [0.131, 0.243, 0.311, 0.219],
        [0.168, 0.255, 0.261, 0.239],
        v.hull,
        cut=0.039,
    )
    v.beam((2.938, -1.16, 3.405), (2.449, 0.0, 3.74), 0.142, v.bronze, n=8)
    v.beam((2.838, 0.002, 3.782), (2.878, 0.117, 4.931), 0.154, v.bronze, n=8)


def ducts(v, t, tail):
    """Hollow undertray and the warm line behind its outer edge."""
    steps = 5
    pts = [rail(t + (tail - t) * i / steps) for i in range(steps + 1)]
    metal.bend(v, [(x - 0.011, y, z - 0.281) for x, y, z in pts], 0.316, 0.158, v.cobalt, cut=0.039)
    metal.bend(v, [(x + 0.071, y, z - 0.361) for x, y, z in pts], 0.089, 0.053, v.lit)
    for j in (0, steps):
        x, y, z = pts[j]
        v.box(x - 0.034, y, z - 0.172, 0.41, 0.114, 0.346, v.bronze, cut=0.033)


def _wing(v, t, e):
    """Sweep each fin individually to leave light and rain between panels."""
    delta = e - t

    # Open saw tooth at the outboard tips. The long edges are separately
    # flashed. A tilted solar inset catches the sky from a low approach.
    def at(i, j, dz=0.0):
        span = i / 4.0
        a = t + delta * (j * (0.939 - 0.119 * span) + 0.009 + 0.214 * span)
        x, y, z = outer(a, span)
        return x, y, z + dz - 0.124 * sin(pi * j)

    def sheet(i0, i1, f, g, rise):
        return [[at(i0 + (i1 - i0) * i / 4.0, j, rise) for i in range(5)] for j in (f, 0.5 * (f + g), g)]

    metal.skin(v, sheet(0.0, 4.0, 0.0, 1.0, 0.0), 0.147, v.hull)
    metal.skin(v, sheet(0.289, 3.74, 0.072, 0.931, 0.027), 0.064, CELL)
    for j in (0.0, 0.998):
        metal.bend(
            v, [at(i, j, -0.076) for i in range(5)], 0.116, 0.222, v.bronze, along=(0.0, 1.0, 0.0), cut=0.027
        )
    edge = [at(4, j, -0.049) for j in (0.0, 0.5, 1.0)]
    metal.bend(v, edge, 0.158, 0.229, v.hull, cut=0.043)
    metal.bend(v, [(x + 0.083, y, z) for x, y, z in edge], 0.043, 0.073, v.brass)
    for a in (0.53, 1.86, 3.49):
        v.beam(at(a, 0.046, 0.044), at(a, 0.955, 0.044), 0.054, v.steel)
    # Folded lower plate and its short outward light.
    metal.bend(v, [at(i, 0.353, -0.142) for i in range(5)], 0.207, 0.092, v.slate, along=(0.0, 1.0, 0.0))
    v.beam(at(1.866, 0.353, -0.191), at(3.766, 0.353, -0.191), 0.063, v.white)


def _inner(v, t, e, section):
    def point(j, k):
        x, y, z = inner(t + (e - t) * k, j)
        return x, y, z - 0.133 * sin(k * pi)

    # The x order within each strip runs from the aperture to the edge.
    metal.skin(v, [[point(j, k) for j in (1.0, 0.66, 0.33, 0.0)] for k in (0.0, 0.49, 0.948)], 0.124, v.slate)
    railpoints = [point(1.0, k) for k in (0.0, 0.49, 0.968)]
    metal.bend(v, railpoints, 0.175, 0.218, v.hull, cut=0.037)
    metal.bend(v, [(x - 0.091, y, z + 0.013) for x, y, z in railpoints], 0.063, 0.094, v.brass)
    for k in (0.19, 0.513, 0.816) if section % 3 else (0.117, 0.341, 0.543, 0.809):
        metal.bend(
            v, [point(j, k) for j in (0.0, 0.33, 0.66, 1.0)], 0.079, 0.194, v.brass, along=(0.0, 0.0, 1.0)
        )
    metal.bend(
        v,
        [point(j, 0.014) for j in (0.0, 0.33, 0.66, 1.0)],
        0.237,
        0.214,
        v.hull,
        along=(0.0, 0.0, 1.0),
        cut=0.039,
    )


def _anchor(v, t):
    x, y, z = rail(t)
    # Bronze diaphragms come in under the collector. Their chord wraps the
    # main member and overhangs the retaining pins on the outside.
    v.box(x, y, z - 0.015, 0.624, 0.286, 0.606, v.slate, cut=0.052)
    v.box(x, y, z + 0.235, 0.583, 0.319, 0.158, v.brass, cut=0.048)
    metal.pin(v, x, y, z + 0.316, 0.112)
    u = v.section(x + 0.309, y, z)
    u.drum(0.0, 0.0, 0.039, 0.165, 0.165, 0.112, v.bronze, n=12)
    u.drum(0.0, 0.0, 0.078, 0.092, 0.092, 0.061, v.steel, n=8)


def grip(q):
    """Post jackets from the original travertine feet to the rain rail.

    All surfaces below the swept heads sit over the previously occupied
    width of a post and within its existing flared stone base.
    """
    x = 2.468
    a = q.moved(x, 1.126)
    # Run the post through the travertine. It keeps a four-point bearing
    # even where only the 27 m solar arch resolves on the skyline.
    a.box(-0.098, -0.019, 0.130, 0.442, 0.602, 0.283, a.slate, cut=0.052)
    metal.shell(
        a,
        [
            (0.0, 0.0, 0.252, 0.483, 0.803, 0.103),
            (0.005, 0.0, 0.43, 0.517, 0.775, 0.121),
            (0.024, 0.0, 0.798, 0.362, 0.713, 0.091),
            (0.007, 0.0, 2.49, 0.332, 0.674, 0.082),
            (0.047, -0.049, 2.831, 0.484, 0.769, 0.096),
            (0.056, -0.074, 3.29, 0.526, 0.914, 0.088),
        ],
        a.hull,
    )
    a.rim(0.011, 0.0, 0.362, 0.537, 0.835, 0.063, 0.114, 0.116, a.bronze)
    a.box(0.173, 0.006, 1.671, 0.086, 0.372, 1.773, a.darkport, cut=0.031)
    a.box(0.227, 0.009, 1.732, 0.042, 0.061, 1.27, a.lit, cut=0.008)
    for s in (-1.0, 1.0):
        metal.bend(
            a,
            [
                (0.174, 0.277 * s, 0.415),
                (0.101, 0.327 * s, 0.871),
                (0.121, 0.294 * s, 2.427),
                (0.22, 0.33 * s - 0.028, 2.871),
                (0.271, 0.359 * s - 0.081, 3.206),
            ],
            0.077,
            0.095,
            a.brass,
        )
    for z in (0.621, 2.791):
        a.section(0.207, 0.0, z).drum(0.0, 0.0, 0.0, 0.094, 0.094, 0.079, a.bronze, 12)
    r = a.moved(x=0.078)
    # Pair of exposed ribs carrying the cantilever at the front edge.
    r.beam((0.0, 0.08, 2.525), (0.394, -2.393, 3.224), 0.162, a.bronze, 0.174)
    metal.bend(
        r, [(0.062, -0.011, 2.577), (0.171, -0.922, 2.756), (0.312, -2.56, 3.157)], 0.159, 0.114, a.hull
    )
    r.box(0.36, -2.547, 3.119, 0.196, 0.206, 0.126, a.slate, cut=0.046)
    q.box(2.831, -0.091, 3.142, 0.244, 2.906, 0.103, a.bronze, cut=0.036)
    q.box(2.86, -0.613, 3.081, 0.147, 1.396, 0.031, a.white)
    q.box(2.98, -0.054, 3.255, 0.208, 3.182, 0.246, a.hull, cut=0.073)
    # Blunt shoe at each end with a clear bronze drain.
    for y in (-1.422, 1.178):
        q.box(3.08, y, 3.267, 0.111, 0.251, 0.163, a.bronze, cut=0.041)
        q.section(3.139, y, 3.272).drum(0.0, 0.0, 0.0, 0.057, 0.057, 0.044, q.steel, 10)


def _heel(v, foot):
    pts = []
    for t in (0.0, 0.033, 0.071, 0.107, 0.151, 0.207):
        x, y, z = rail(t if not foot else 1.0 - t)
        pts.append((x + 0.181 + 0.231 * sin(t * pi * 4.17), y, z + 0.033))
    metal.bend(
        v,
        pts,
        [0.272, 0.633, 0.607, 0.54, 0.383, 0.149],
        [0.485, 0.64, 0.691, 0.536, 0.357, 0.142],
        v.hull,
        cut=0.044,
    )
    metal.bend(v, [(x + 0.26, y, z) for x, y, z in pts[1:4]], 0.216, 0.414, v.cobalt, cut=0.06)
    metal.bend(v, [(x + 0.377, y, z - 0.022) for x, y, z in pts[1:4]], 0.046, 0.076, v.brass)
    for i in (1, 3):
        x, y, z = pts[i]
        u = v.section(x + 0.365, y, z)
        u.drum(0.0, 0.0, 0.028, 0.122, 0.122, 0.061, v.bronze, n=12)
        metal.pin(u, 0.0, 0.0, 0.066, 0.083)


def _crown(m):
    # An open torus along the length of the street. Supported on the two
    # short chords, with a lantern behind the lower ring at each junction.
    y = INSET + 0.5 * SPAN
    z = rail(0.5)[2] - 1.53
    r = m.moved(y=y, z=z)
    r.ring(0.0, 0.0, 0.034, 1.89, 3.161, 0.196, 0.192, m.bronze, 48)
    r.ring(0.0, 0.0, -0.031, 1.772, 3.043, 0.187, 0.228, m.hull, 48)
    r.ring(0.0, 0.0, -0.14, 1.728, 3.007, 0.076, 0.059, m.lit, 48)
    r.ring(0.0, 0.0, 0.107, 1.944, 3.231, 0.079, 0.083, m.brass, 48)
    for j in range(14):
        t = 2.0 * pi * (j + 0.5) / 14.0
        x, u = 1.778 * cos(t), 3.081 * sin(t)
        q = r.moved(x, u, 0.0, j * 360.0 / 14.0 + 180.0 / 14.0)
        q.box(0.0, 0.0, 0.0, 0.38, 0.101, 0.316, m.slate, cut=0.024)
        metal.pin(q, 0.048, 0.0, 0.16, 0.057)
    for side in (-1.0, 1.0):
        for k in (-1.0, 1.0):
            dx = side * 1.134
            dy = k * 2.431
            a, b, c = rail(0.5 + k * 0.126)
            q = side * (a - 0.092), b - y, c - z - 0.116
            metal.bend(
                r,
                [(dx, dy, 0.047), (dx * 1.474, dy * 1.103, 0.163), q],
                [0.202, 0.377, 0.249],
                [0.243, 0.312, 0.183],
                m.hull,
                along=(0.0, 0.0, 1.0),
                cut=0.052,
            )
            r.beam((dx, dy, 0.064), q, 0.128, m.brass, n=8)
        m.beam((side * 1.836, y, z + 0.038), (side * 3.8, y, rail(0.5)[2] - 0.07), 0.149, m.slate)


def build(m):
    for side in (-1.0, 1.0):
        v = m.moved(side=side)
        grip(v)
        grip(m.moved(y=LENGTH, z=GRADE, yaw=180.0, side=-side))
        _heel(v, False)
        _heel(v, True)
        seat(v.moved(y=INSET))
        seat(m.moved(y=LENGTH - INSET, z=GRADE, yaw=180.0, side=-side))
        # A continuous waterway from top plate to the original shelter gutter.
        route = [rail(i / 32.0) for i in range(33)]
        metal.bend(v, route, 0.503, 0.512, m.hull, cut=0.119)
        metal.bend(v, [(x + 0.233, y, z + 0.003) for x, y, z in route], 0.053, 0.148, v.brass)
        metal.bend(v, [(x, y, z + 0.224) for x, y, z in route], 0.168, 0.096, v.slate)
        for t in (0.09, 0.29, 0.5, 0.71, 0.91):
            ducts(v, t - 0.071, t + 0.071)
            _anchor(v, t)
        for i in range(14):
            a = 0.097 + 0.806 * i / 14.0
            b = a + 0.806 / 14.0
            _wing(v, a, b)
            _inner(v, a, b, i)
    _crown(m)
