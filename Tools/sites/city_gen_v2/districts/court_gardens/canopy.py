"""Solid folded leaves, a forked water palm and staggered rosettes.

Canes are physical. Individual leaves and the flowers bend out over the
water, clear of boots and seating. No floating cards or alpha materials.
"""

from __future__ import annotations

from math import atan2, cos, sin, tau, pi, sqrt
from random import Random


def _leaf(m, root, angle, reach, lift, hang, breadth, bend, paint, tall=False):
    # Cup the blade around the direction it grows, including the turn back
    # down at the tips. The wider fronds have a deep rib along the centre.
    x, y, z = root
    c, s = cos(angle), sin(angle)
    edge = (
        ((1.0, 0.29), (0.04, 0.073), (-0.072, 0.122), (-1.0, 0.271), (-0.08, -0.136))
        if tall
        else ((1.0, 0.31), (-1.0, 0.37), (0.0, -0.129))
    )
    widths = (
        ((0.095, 0.196), (0.302, 0.721), (0.517, 1.0), (0.719, 0.904), (0.923, 0.419))
        if tall
        else ((0.187, 0.516), (0.456, 0.959), (0.812, 0.61))
    )

    def section(t, w):
        q = t * t
        r = reach * (0.442 * t + 0.558 * q)
        h = hang * t + lift * 4.0 * t * (1.0 - t)
        vr = reach * (0.442 + 1.116 * t)
        vh = hang + 4.0 * lift * (1.0 - 2.0 * t)
        norm = sqrt(vr * vr + vh * vh)
        for u, v in edge:
            a = r - breadth * w * v * vh / norm
            b = t * q * bend + breadth * w * u
            yield x + c * a - s * b, y + s * a + c * b, z + h + breadth * w * v * vr / norm

    rings = [list(section(t, w)) for t, w in widths]
    tip = next(section(1.0, 0.0))
    for a, b in zip(rings, rings[1:]):
        m.band(a, b, paint)
    for j in range(len(edge)):
        m.face((root, rings[0][j], rings[0][j - 1]), paint)
        m.face((tip, rings[-1][j - 1], rings[-1][j]), paint)


def _feather(m, root, angle, reach, lift, hang, breadth, bend, paint):
    x, y, z = root
    c, s = cos(angle), sin(angle)

    def pt(t, side=0.0, fold=0.0):
        r = reach * t * (0.471 + 0.529 * t)
        w = bend * t * t + side
        h = hang * t + 4.0 * lift * t * (1.0 - t)
        return x + c * r - s * w, y + s * r + c * w, z + h + fold

    stops = (0.0, 0.129, 0.272, 0.419, 0.553, 0.696, 0.823, 0.923, 1.0)
    # Central rib ending in a long pointed tip.
    rings = []
    for t in stops:
        w = breadth * (0.307 - 0.214 * t)
        rings.append([pt(t, w, 0.0), pt(t, 0.0, w * 0.69), pt(t, -w, 0.0)])
    m.loft(rings, paint)
    for i, (a, b) in enumerate(zip(stops, stops[1:])):
        if i == 0:
            continue
        t = 0.5 * (a + b)
        spread = breadth * (0.193 + sin(pi * t))
        for hand in (-1, 1):
            # The inner edge of each leaflet pierces the contiguous rib.
            # The dipped outer point is drawn downwind as the stem curls.
            run = 0.138 if hand > 0 else 0.172
            delta = run * (1.0 - t**3)
            scale = 1.0 if i % 2 == 0 else 0.847
            turn = hand * scale * spread
            foot = pt(a, 0.0, 0.009)
            head = pt(b, 0.0, 0.006)
            tip = pt(t + delta, turn, -0.52 * spread)
            ridge = pt(t + 0.59 * delta, 0.61 * turn, -0.079 * spread)
            footside = pt(t + 0.6 * delta, 0.61 * turn, -0.307 * spread)
            rim = (foot, head, tip) if hand == 1 else (head, foot, tip)
            for k in range(3):
                m.face((rim[k - 1], rim[k], ridge), paint)
                m.face((rim[k], rim[k - 1], footside), paint)


def _spray(m, rng, root, scale, phase, tall):
    n = 24 if tall else rng.randrange(5, 9)
    for i in range(n):
        u = i / (n - 1.0)
        a = phase + i * 2.399963 + rng.uniform(-0.19, 0.19)
        if tall:
            reach = scale * (1.083 - 0.432 * u - 0.216 * u**4) * rng.uniform(0.856, 1.132)
            lift = scale * (0.401 + 0.208 * sin(pi * u)) * rng.uniform(0.831, 1.079)
            end = scale * (-0.503 + 1.634 * u) * rng.uniform(0.863, 1.16)
            bend = scale * rng.uniform(-0.264, 0.264)
            colour = m.fabric if i % 4 == 1 else (m.sage if i % 7 == 4 else m.leaf)
            if i % 4 != 0 and i < 19:
                width = scale * rng.uniform(0.136, 0.219)
                _feather(m, root, a, reach, lift, end, width, bend, colour)
                continue
            width = scale * rng.uniform(0.053, 0.094)
        else:
            reach = scale * (0.427 - 0.27 * u) * rng.uniform(0.886, 1.273)
            lift = scale * (0.244 - 0.119 * u)
            end = scale * (0.029 + 0.557 * u) * rng.uniform(0.79, 1.192)
            width = scale * rng.uniform(0.024, 0.063)
            bend = scale * rng.uniform(-0.152, 0.141)
            colour = m.sage if i % 6 == 0 else (m.leaf if i % 2 else m.fabric)
        _leaf(m, root, a, reach, lift, end, width, bend, colour, tall)


def _cane(m, points, roots):
    # The nodal collars are part of the tapered stem rather than separate
    # cylinders. A single swept eight-sided proxy follows the same splits.
    def ring(pos, r, n):
        x, y, z = pos
        return [(x + r * cos(tau * j / n), y + r * sin(tau * j / n), z) for j in range(n)]

    m.loft([ring(p, r, 8) for p, r in zip(points, roots)], -1, True)
    last = ring(points[0], roots[0], 11)
    m.face(last[::-1], m.woodgrain)
    for a, b, r0, r1 in zip(points, points[1:], roots, roots[1:]):
        for t, f, mat in (
            (0.217, 1.15, m.woodgrain),
            (0.279, 1.07, m.wood),
            (0.328, 1.0, m.woodgrain),
            (0.729, 0.942, m.woodgrain),
            (0.791, 1.051, m.wood),
            (0.847, 1.02, m.woodgrain),
            (1.0, 1.0, m.woodgrain),
        ):
            p = tuple(u + (v - u) * t for u, v in zip(a, b))
            rim = ring(p, (r0 + (r1 - r0) * t) * f, 11)
            m.band(last, rim, mat)
            last = rim
    m.face(last, m.woodgrain)


def _palm(m, rng, service):
    if service:
        stalk = (
            (2.266, 1.698, 1.333),
            (2.537, 1.632, 2.04),
            (2.916, 1.411, 2.798),
            (2.998, 1.391, 3.439),
        )
        fork = ((2.531, 1.637, 2.012), (1.918, 1.557, 2.356), (1.344, 1.471, 2.619))
        scale = 1.568
    else:
        stalk = (
            (-0.164, 1.629, 1.369),
            (0.043, 1.422, 2.291),
            (-0.377, 1.492, 3.23),
            (-0.843, 1.478, 3.886),
        )
        fork = ((0.018, 1.438, 2.213), (0.816, 1.596, 2.812), (1.064, 1.522, 3.107))
        scale = 1.632
    _cane(m, stalk, (0.192, 0.147, 0.099, 0.088))
    _cane(m, fork, (0.119, 0.093, 0.071))
    for p, reach in ((stalk[-1], scale), (fork[-1], scale * 0.697)):
        root = (p[0], p[1], p[2] - 0.037)
        _spray(m, rng, root, reach, rng.uniform(0.0, tau), True)


def _bloom(m, rng, root, angle, size, coat):
    x, y, z = root
    bloom = (x + 0.15 * cos(angle), y + 0.15 * sin(angle), z + size * 0.611)
    m.beam(root, bloom, 0.023, m.leaf, n=5)
    # Collars of flared waxy bracts on a common flowering stem.
    for i in range(6):
        a = angle + 2.399963 * i
        start = tuple(u + (v - u) * (0.808 + 0.036 * i) for u, v in zip(root, bloom))
        _leaf(
            m,
            start,
            a,
            size * (0.152 - 0.014 * i),
            0.018,
            size * rng.uniform(0.083, 0.188),
            size * 0.053,
            0.024,
            coat if i != 4 else m.hull,
        )


def _contains(rim, x, y):
    # The real convex polygon is a better inset than its bounding ellipse.
    for (x0, y0, _), (x1, y1, _) in zip(rim, rim[1:] + rim[:1]):
        if (x0 - x) * (y1 - y) < (y0 - y) * (x1 - x):
            return False
    return True


def _roots(rng, v, h, beds):
    # A staggered drift across the real, uncovered earth. No root can
    # grow through the side of another cassette, even on the low step.
    soil = v.ring(0.16, h, 28)
    taller = [other.ring(-0.016, h, 28) for other, z in beds if z > h]
    pitch = 0.381
    for i in range(-int(v.b / (0.855 * pitch)), int(v.b / (0.855 * pitch)) + 1):
        for j in range(-int(v.a / pitch) - 1, int(v.a / pitch) + 1):
            x = v.x + (j + 0.5 * (i % 2) + rng.uniform(-0.196, 0.196)) * pitch
            y = v.y + (i + rng.uniform(-0.215, 0.215)) * pitch * 0.855
            if _contains(soil, x, y) and not any(_contains(w, x, y) for w in taller):
                yield x, y, h - 0.044


def _trail(m, v, h, t, k):
    # Short runners cross the lip above its crown. Each folded leaf is
    # rooted in its own shoot, well above the liquid and behind the pads.
    points = [
        v.at(t + offset, d, h + z)
        for offset, d, z in (
            (0.0, 0.193, -0.044),
            (0.022, 0.114, 0.121),
            (0.031, -0.038, 0.103),
            (0.007, -0.106, -0.006),
            (-0.019, -0.146, -0.105 - k * 0.02),
        )
    ]
    a = atan2(points[3][1] - points[0][1], points[3][0] - points[0][0])
    m.cable(points, 0.022, m.fabric, n=4)
    for j, root in enumerate(points[1:]):
        sign = 1.0 if (j + k) % 2 else -1.0
        _leaf(
            m,
            root,
            a + sign * 1.094,
            0.187 - j * 0.027,
            0.082 - j * 0.014,
            0.036 - j * 0.028,
            0.067 - j * 0.006,
            sign * 0.036,
            m.leaf if (j + k) % 3 else m.fabric,
        )
        if j in (1, 2):
            _leaf(
                m,
                root,
                a - sign * 1.239,
                0.161,
                0.054,
                -0.029,
                0.05,
                0.036,
                m.sage if j == k else m.leaf,
            )


def plant(m, beds, service):
    rng = Random(372 if service else 619)
    _palm(m, rng, service)
    for j, (v, h) in enumerate(beds):
        for i, p in enumerate(_roots(rng, v, h, beds)):
            a = rng.uniform(0.0, tau)
            scale = rng.uniform(0.721, 1.093) if j != 1 else rng.uniform(1.0, 1.488)
            _spray(m, rng, p, scale, a, False)
            if rng.random() < 0.20:
                _bloom(m, rng, p, a, scale * 1.173, m.orange if service else m.red)
    for j, (v, h) in enumerate((beds[-1], beds[1])):
        offset = (1.5 if j == 0 else 0.5) * pi
        spread = (-0.633, -0.317, 0.184, 0.561) if service else (-0.557, -0.003, 0.478)
        for k, t in enumerate(spread):
            _trail(m, v, h, t + offset, k)
