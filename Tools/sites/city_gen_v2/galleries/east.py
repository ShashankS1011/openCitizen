"""Crescent Quay, east. Helix clinic, terraced screens and the water watch."""

from __future__ import annotations

from math import pi, sin, cos

from ..harbour import metal
from .shapes import CELL, arc, drape, low, pod, roundel, slats


def helix(q):
    """A folded ceramic intake on the water side of the fresh-air ward."""
    # The ward is shorter than its neighbours. Keep the glazed roof lantern,
    # first-aid markers and spanner sign visible above this wall.
    low(q, 15.73, 7, q.hull, (1, 5))
    drape(q, 15.77, 2.782, 4.795, q.cobalt, 14, reach=0.143)
    for s in (-1.0, 1.0):
        wing = q.moved(x=3.823 * s, side=s)
        for j in range(3):
            v = pod(wing, j * 2.18 - 2.102, 3.745, 0.03, 2.153, 1.54, 0.167, q.blue, q.darkport)
            slats(v, 1.804, 1.061, 6, q.steel, throw=0.151, slope=0.052)
            v.box(0.0, -0.556, 0.016, 1.302, 0.048, 0.063, q.cyan)
        for x in (-3.251, 1.146, 3.32):
            u = (x + 3.804) / 7.683
            reach = 1.34 - 0.61 * u + 0.3 * sin(pi * u)
            rise = 4.72 - 0.14 * u - 0.834 * 0.41 * (0.5 + 0.5 * cos(2 * pi * u))
            wing.beam((x, 3.384, 0.041), (x, rise - 0.027, 0.834 * reach), 0.124, q.bronze)
            wing.box(x, 3.558, 0.228, 0.127, 1.395, 0.456, q.hull, cut=0.05)
            v = wing.moved(x=x)
            for y in (3.099, 4.097):
                roundel(v, 0.0, y, 0.461, 0.075)

        # A narrowing fold that is open between the two perforated shells.
        def p(t, f):
            a = t / 10
            return (
                -3.804 + 7.683 * a,
                4.72 - 0.14 * a - f * (0.41 * (0.5 + 0.5 * cos(a * pi * 2.0))),
                0.002 + f * (1.34 - 0.61 * a + 0.3 * sin(pi * a)),
            )

        line = [p(j, 1.0) for j in range(11)]
        # Overhead surface, thickness in Y.
        roof = wing.moved()
        for j in range(10):
            a, b, c, d = p(j, 0.0), p(j + 1, 0.0), p(j + 1, 1.0), p(j, 1.0)
            roof.loft(((a, d, c, b), [(x, y + 0.094, z) for x, y, z in (a, d, c, b)]), q.hull)
        metal.bend(wing, line, 0.116, 0.159, q.blue, along=(0.0, 0.0, 1.0))
        metal.bend(
            wing, [(x, y - 0.081, z) for x, y, z in line], 0.087, 0.038, q.brass, along=(0.0, 0.0, 1.0)
        )
        for k in range(4):
            v = wing.section(x=3.239 + k * 0.139)
            metal.plate(
                v,
                ((2.822, 0.018), (4.414, 0.017), (4.134, 0.693), (3.44, 0.637)),
                -0.046,
                0.046,
                q.blue if k % 2 else q.brass,
            )
    hub = q.moved(y=3.687)
    hub.drum(0.0, 0.0, 0.292, 0.707, 0.792, 0.438, q.tire, n=28)
    hub.ring(0.0, 0.0, 0.519, 0.677, 0.762, 0.104, 0.124, q.hull, 28)
    hub.drum(0.0, 0.0, 0.516, 0.529, 0.615, 0.088, q.blue, n=28)
    for i in range(7):
        a = hub.moved(yaw=i * 360.0 / 7)
        metal.bend(
            a,
            [(0.063, 0.146, 0.577), (0.296, 0.083, 0.571), (0.454, 0.146, 0.561)],
            [0.087, 0.119, 0.034],
            0.059,
            q.hull,
            along=(0.0, 1.0, 0.0),
        )
    hub.drum(0.0, 0.0, 0.59, 0.209, 0.209, 0.087, q.bronze, n=16)
    hub.drum(0.0, 0.0, 0.642, 0.146, 0.146, 0.052, q.cyan, n=16)


def _bay(v, width, height, offset, tint):
    """Warm backlight filters through vertical shutters on a multicentre curve."""
    r = width * 0.5
    length = height * 0.5
    count = 11

    def curve(i):
        a = i / count * 2.0 - 1.0
        return a * r, 0.47 + (1.0 - a * a) * offset

    rails = [curve(j) for j in range(count + 1)]
    for sign in (-1.0, 1.0):
        y = sign * (length - 0.119)
        metal.bend(v, [(x, y, z) for x, z in rails], 0.237, 0.252, tint, along=(0.0, 1.0, 0.0), cut=0.045)
        metal.bend(
            v,
            [(x, y - 0.039 * sign, z + 0.133) for x, z in rails],
            0.055,
            0.038,
            v.brass,
            along=(0.0, 1.0, 0.0),
        )
        # The two end frames are thick enough to hide the ends of each fin.
        v.box(r * sign, 0.0, 0.282, 0.208, height - 0.047, 0.609, tint, cut=0.041)
        for a in (-1.0, 1.0):
            roundel(v, r * sign, y * a, 0.591, 0.063)
    # The opaque inner screen hides the concrete, without faking an open door.
    v.box(0.0, 0.0, 0.119, width - 0.161, height - 0.142, 0.234, v.darkport, cut=0.23)
    for j in range(count):
        x0, d0 = rails[j]
        x1, d1 = rails[j + 1]
        for y in (-length + 0.104, length - 0.144):
            # Short returns close the shadow boxes back to the interior mullion.
            v.loft(
                [
                    [(x0, y, d0), (x1, y, d1), (x1, y, 0.138), (x0, y, 0.138)],
                    [
                        (x0, y + 0.094, d0),
                        (x1, y + 0.094, d1),
                        (x1, y + 0.094, 0.138),
                        (x0, y + 0.094, 0.138),
                    ],
                ],
                v.slate,
            )
        mid = 0.5 * (x1 + x0)
        span = x1 - x0
        if j not in (0, 1, 5, count - 1, count - 4):
            v.box(mid, 0.053 * sin(0.7 * j), 0.237, span * 0.18, 0.58 * height, 0.036, v.lit)
        # Raked teak fins, fixed between the two curved channels.
        depth = 0.115 + 0.029 * cos(0.739 * j)
        skew = 0.051 + 0.079 * sin(pi * j / count + 0.7)
        v.loft(
            [
                [
                    (x0 + 0.071, y, d0 - depth),
                    (x0 + 0.071 + skew, y, d0 + 0.091),
                    (x0 + 0.167 + skew, y, d0 + 0.091),
                    (x0 + 0.167, y, d0 - depth),
                ]
                for y in (-length + 0.163, length - 0.165)
            ],
            v.timber if j % 5 else v.bronze,
        )
        if j in (2, 7):
            v.box(mid, 0.0, d0 + 0.094, 0.046, height - 0.277, 0.025, v.brass)


def oriel(q):
    low(q, 17.74, 8, metal.STONE, (2, 7), mark="reed")
    drape(q, 17.72, 2.798, 8.394, q.cobalt, 21)
    # The two screens share a structural rhythm, with a different crown on each.
    for side in (-1.0, 1.0):
        v = q.moved(x=4.263 * side, side=side)
        y = 5.932 + 0.25 * side
        _bay(v.moved(y=y), 6.193, 3.423, 0.447 - 0.049 * side, v.hull)
        for dx in (-2.81, 2.81):
            a = v.moved(dx, 0.0, 0.043)
            a.beam((0.0, 3.213, 0.076), (0.0, y - 1.52, 0.649), 0.214, q.bronze)
            a.box(0.0, 3.313, 0.259, 0.32, 0.478, 0.367, q.graphite, cut=0.083)
            roundel(a, 0.0, 3.346, 0.437, 0.099)
        p = pod(v, -0.138, 3.269, 0.053, 4.963, 0.789, 0.347, q.hull, q.graphite)
        slats(p, 4.43, 0.44, 3, q.bronze, throw=0.168)
        # A hooked bracket follows the edge of each shutter, clear of the crown.
        metal.bend(
            v,
            [
                (3.349, 2.947, 0.073),
                (3.799, 3.644, 0.397),
                (3.793, 6.841, 0.59),
                (3.35, 7.613, 0.32),
                (2.92, 8.231, 0.094),
            ],
            0.283,
            0.321,
            q.hull,
            cut=0.062,
        )
        v.box(3.793, 5.619, 0.797, 0.167, 2.299, 0.115, q.bronze)
        v.box(3.793, 5.849, 0.865, 0.064, 1.769, 0.061, q.lit)
    p = pod(q, 0.0, 5.542, 0.051, 1.841, 5.321, 0.306, q.hull, CELL)
    for s in (-1.0, 1.0):
        p.beam((s * 0.393, -2.414, 0.016), (s * 0.393, 2.414, 0.016), 0.152, q.bronze, n=8)
    for j in range(6):
        p.box(0.0, (j - 2.5) * 0.79, 0.089, 1.073, 0.111, 0.137, q.steel)
    p.box(0.0, 0.0, 0.031, 0.082, 4.806, 0.048, q.white)


def _star(v):
    """A detached compass rose cast into the moon gate."""
    for j in range(8):
        p = v.moved(yaw=45.0 * j)
        radius = 0.449 if j % 2 else 0.747
        p.face([(0.031, -0.073, 0.0), (radius, 0.0, -0.02), (0.083, 0.0, 0.201)], v.brass)
        p.face([(0.083, 0.0, 0.201), (radius, 0.0, -0.02), (0.031, 0.073, 0.0)], v.brass if j % 2 else v.hull)
    v.drum(0.0, 0.0, 0.147, 0.137, 0.137, 0.224, v.bronze, n=8)
    v.drum(0.0, 0.0, 0.261, 0.089, 0.089, 0.057, v.white, n=12)


def _tide(v):
    """Half-lit moon in the fixed horizontal ring of a tide gauge."""
    v.drum(0.0, 0.0, 0.221, 2.221, 2.221, 0.454, v.graphite, n=48)
    v.ring(0.0, 0.0, 0.448, 2.176, 2.176, 0.137, 0.184, v.brass, 48)
    arc(v, -0.29, pi + 0.322, 2.419, 2.419, 0.679, 0.169, 0.331, v.hull, 36)
    arc(v, 0.171, pi - 0.171, 2.425, 2.425, 0.858, 0.047, 0.054, v.brass, 32)
    u = v.moved(yaw=-14.0)
    for j in range(15):
        t = j * 12.0
        q = v.moved(yaw=t + 6.0)
        a = 1.873 if j % 3 else 1.771
        q.box((a + 2.044) / 2.0, 0.0, 0.459, 2.056 - a, 0.036, 0.064, v.brass)
        if j % 3 == 1:
            q.box(2.252, 0.0, 0.511, 0.289, 0.114, 0.136, v.bronze)
            roundel(q, 2.437, 0.0, 0.853, 0.066)
    for s in (-1, 1):
        q = u.moved(side=s)
        q.beam((1.049, 0.08 * s, 0.433), (1.254, 0.719 * s, 0.841), 0.139, v.steel)
        q.beam((1.049, -0.08 * s, 0.433), (1.254, -0.719 * s, 0.841), 0.139, v.steel)
    v.drum(0.0, 0.0, 0.596, 1.546, 1.546, 0.319, v.blue, n=44)
    v.ring(0.0, 0.0, 0.764, 1.53, 1.53, 0.058, 0.071, v.brass, 44)

    # A crescent of sunlit ceramic with a darker gilt return on the inside.
    def pose(t):
        x = -1.414 * cos(t)
        y = -1.414 * sin(t)
        return x, y, 0.796

    for j in range(22):
        a = j * pi / 22
        b = (j + 1) * pi / 22
        A, B = pose(a), pose(b)
        C = (B[0], B[1] * 0.271, B[2])
        D = (A[0], A[1] * 0.271, A[2])
        u.loft([[(x, y, 0.735) for x, y, _ in (A, B, C, D)], (A, B, C, D)], v.hull)
    s = v.moved(x=-0.131, y=0.438, z=0.771)
    _star(s)
    for k in range(3):
        d = u.moved(0.917 - 0.319 * k, 0.491 + 0.224 * k, 0.779)
        d.drum(0.0, 0.0, 0.0, 0.059, 0.059, 0.081, v.lit, n=8)


def watch(q):
    """Six-metre ceramic waves on stepped outriggers rise to the tidal mark."""
    low(q, 19.601, 9, q.cobalt, (2, 3), mark="tier")
    q.box(0.0, 5.637, 0.022, 19.569, 5.676, 0.059, q.cobalt, cut=0.34)
    for j in range(23):
        x = (j - 11) * 0.833
        q.box(x, 5.639, 0.064, 0.054, 5.674, 0.042, q.bronze)
    cx = -2.476
    v = q.moved(x=cx, y=5.817)
    _tide(v)
    for sign, end, length in [(-1.0, 7.188, 11), (1.0, 12.09, 19)]:
        wing = q.moved(x=cx, side=sign)
        k = end - 2.052
        for j in range(length):
            t = (j + 0.5) / length
            x = 2.069 + t * k
            y = 4.428 + t * 2.963 + 0.53 * sin(1.6 * pi * t - 0.287 * sign)
            d = 0.346 + 0.441 * (0.5 + 0.5 * cos(t * 2.96 * pi))
            # Crests point away from the central moon. Each side casts a
            # different shadow from the other side of the pedestrian bridge.
            z = y + 0.326
            width = 0.094 if j % 4 else 0.152
            r = wing.moved(x=x)
            metal.bend(
                r,
                [(0.0, y, 0.026), (0.17, z, 0.272), (0.32, 8.177, d), (0.29, 8.418, 0.019)],
                width,
                [0.15, 0.16, 0.118, 0.091],
                q.hull if j % 4 else q.brass,
                cut=0.021,
            )
            if j % 4 == 0:
                r.box(0.0, y, 0.084, 0.257, 0.245, 0.166, q.bronze, cut=0.061)

        # The folded apron is fixed at one edge, its sweep fully clear of the walk.
        def curve(j):
            f = j / length
            u = end * f
            y = 4.743 - 1.083 * cos(f * pi) + 0.464 * sin(2.07 * pi * f + 0.623 * sign * f)
            z = 0.842 + 0.398 * cos(1.89 * pi * f + 0.65)
            return u, y, z

        run = [curve(j) for j in range(length + 1)]
        for j, (x, y, z) in enumerate(run):
            if j == length:
                break
            e, d, f = run[j + 1]
            # Outer edges overlap the upper crest but each base is keyed
            # into the wall, allowing a generous dark reveal from the quay.
            low_y = 2.922 + 0.137 * cos(x)
            if y <= low_y + 0.34:
                raise ValueError("Fascia too short")

            def edge(t, y, h):
                return [
                    (t, low_y, 0.032),
                    (t, low_y + 0.08, 0.324),
                    (t, y - 0.24, h),
                    (t, y, 0.227),
                    (t, y, 0.024),
                ]

            v0 = edge(x + 0.025, y, z)
            v1 = edge(e - 0.025, d, f)
            wing.loft((v0[::-1], v1[::-1]), q.blue if (j // 4) % 2 else q.darkport)
        metal.bend(
            wing,
            [(x, y - 0.194, z) for x, y, z in run],
            0.151,
            0.193,
            q.hull,
            along=(0.0, 0.0, 1.0),
            cut=0.042,
        )
        metal.bend(
            wing, [(x, y - 0.179, z + 0.096) for x, y, z in run], 0.035, 0.079, q.brass, along=(0.0, 0.0, 1.0)
        )
        metal.bend(
            wing,
            [(x, y - 0.47, max(0.199, z - 0.077)) for x, y, z in run],
            0.061,
            0.052,
            q.bronze,
            along=(0.0, 0.0, 1.0),
        )
        for j in range(1, len(run), 3):
            x, y, z = run[j]
            if j >= 3:
                wing.box(x, 3.157, 0.189, 0.129, 0.267, 0.385, q.bronze)
                wing.box(x, 3.157, 0.389, 0.073, 0.192, 0.039, q.lit)
