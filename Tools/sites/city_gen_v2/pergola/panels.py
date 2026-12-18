"""Three shading mechanisms mounted on the common transfer rails.

The cloth is pulled into deep opposing saddles. The reed panels are folded
around raised spines. The PV leaves turn about transverse torque bearings.
All stay on the local frame of the street.
"""

from __future__ import annotations

from math import cos, sin, pi
from .sections import count, datum, lateral, points, anodized, signal


def sheet(m, grid, dz, finish, rim, solid=True):
    """Join top and underside at a real return. The same skin stops a falling pawn."""
    bottom = [[(x, y, z - dz) for x, y, z in row] for row in grid]
    for j, (a, b, c, d) in enumerate(zip(grid, grid[1:], bottom, bottom[1:])):
        for i in range(len(a) - 1):
            top, under = finish(i, j)
            m.face((a[i], a[i + 1], b[i + 1], b[i]), top, solid)
            # Use the SAME diagonal so the two triangulations never intersect.
            m.face((c[i], d[i + 1], c[i + 1]), under, solid)
            m.face((c[i], d[i], d[i + 1]), under, solid)

    def perimeter(g):
        return g[0][:-1] + [r[-1] for r in g[:-1]] + g[-1][:0:-1] + [r[0] for r in g[:0:-1]]

    m.band(perimeter(bottom), perimeter(grid), rim, solid)


def lock(m, p, x, t, r, top, slot):
    """Small cylindrical clamps seat each moving part on its rolled edge."""
    y = lateral(p, t)
    z = datum(p, x, t)
    lo = z - 0.022
    n = count(p, 6, 8, 12)
    m.drum(x, y, (lo + top) * 0.5, r, r, top - lo, slot, n=n)
    m.beam((x, y, lo), (x, y, top), 1.47 * r, -1, solid=True)
    if p.detail == "hero":
        m.drum(x, y, top + 0.004, r * 0.72, r * 0.72, 0.02, m.darkport, n=n)
        m.drum(x, y, top + 0.016, r * 0.43, r * 0.43, 0.014, m.brass, n=6)


def cable(m, curve, d, slot, n=5):
    m.cable([(x, y, z - d * 0.22) for x, y, z in curve], d, slot, n=n)


def sail(m, p, j, a, b):
    """Four tension clews. The sewn taper is broad at the anchors, fine at midspan."""
    sign = 1 if (j + p.seed) % 2 else -1
    # Keep the width of the selvage close to constant even on short bays.
    hem = min(0.064, 0.158 / (b - a))
    us = [0.0, hem, 0.23, 0.5, 0.77, 1.0 - hem, 1.0]
    if p.detail == "hero":
        us = [
            0.0,
            hem * 0.45,
            hem,
            0.137,
            0.25,
            0.365,
            0.5,
            0.635,
            0.75,
            0.863,
            1.0 - hem,
            1.0 - hem * 0.45,
            1.0,
        ]
    if p.detail == "lite":
        us = [0.0, 0.24, 0.5, 0.76, 1.0]
    n = count(p, 4, 7, 13)

    def cloth(u, t):
        pinch = sin(pi * t)
        seam = sin(pi * u)
        inset = 0.087 + min(0.39, 0.108 * (b - a)) * pinch
        x = a + inset + u * (b - a - 2 * inset) + sign * 0.173 * pinch
        t1 = t + (0.093 * (1.0 - t) - 0.161 * t) * seam
        y = lateral(p, t1)
        lift = seam * (0.194 + sign * 0.356 * (2.0 * t - 1.0))
        torsion = pinch * (0.108 + 0.292 * (2 * u - 1) * sign)
        z = datum(p, x, t1) + 0.103 + lift + torsion
        return (x, y, z)

    def finish(i, j):
        if p.detail == "lite":
            return m.linen, m.linen
        if i in (0, len(us) - 2):
            return m.bronze, m.bronze
        if p.detail == "hero" and i in (1, len(us) - 3):
            return m.brass, m.brass
        return m.linen, m.linen

    grid = [[cloth(u, t) for u in us] for t in points(0.0, 1.0, n)]
    sheet(m, grid, 0.026, finish, m.bronze)
    for k in (0, -1):
        cable(m, grid[k], 0.069, m.bronze, n=count(p, 4, 6, 8))
        cable(m, [row[k] for row in grid], 0.062, m.darkport, n=count(p, 4, 6, 8))
        # Tension links are seated over bronze bearing plates on the lower rail.
        for i in (0, -1):
            x, _, z = grid[k][i]
            lock(m, p, x, 0 if k == 0 else 1, 0.084, z + 0.047, m.bronze)
            if p.detail != "lite":
                m.drum(
                    x, lateral(p, 0 if k == 0 else 1), z + 0.047, 0.052, 0.052, 0.026, m.brass, n=6
                )
    if p.detail != "lite":
        for k in (1, -2):
            cable(m, [row[k] for row in grid], 0.034, m.brass, n=4)
    if p.detail == "hero":
        # The seams and rolled welt follow the same points as the cloth.
        for j in (4, 8):
            cable(m, [row[j] for row in grid], 0.028, m.hull)
        for row in (grid[2], grid[-3]):
            cable(m, row, 0.020, m.hull)


def reed(m, p, j, a, b):
    """An asymmetric fan, broader in the middle, held by a curved hollow spine."""
    phase = (a + b) * 0.34 + (p.seed % 89) * 0.754
    wave = sin(phase)

    def leaf(u, t):
        camber = sin(pi * t)
        curve = 0.26 * (t - 0.5) + wave * 0.069 * camber
        width = min(0.941 - 2 * abs(curve), 0.091 + 0.748 * camber**0.84)
        x = a + (b - a) * (0.5 + curve + (u - 0.5) * width)
        y = lateral(p, t)
        z = (
            datum(p, x, t)
            + 0.106
            + camber
            * (
                0.141
                + 0.146 * wave
                + 0.231 * (1.0 - abs(2.0 * u - 1.0))
                + 0.241 * (2.0 * u - 1.0) * cos(phase)
            )
        )
        return (x, y, z)

    us = [0.0, 0.169, 0.5, 0.831, 1.0]
    if p.detail == "hero":
        us = [0.0, 0.057, 0.236, 0.434, 0.5, 0.566, 0.764, 0.943, 1.0]
    if p.detail == "lite":
        us = [0.0, 0.5, 1.0]
    n = count(p, 4, 7, 12)
    grid = [[leaf(u, t) for u in us] for t in points(0.0, 1.0, n)]
    pale = (j + p.seed) % 5 in (0, 1, 3)

    def finish(i, j):
        if i == 0 or i == len(us) - 2:
            return (m.hull, m.hull) if pale else (m.blue, m.blue)
        return (m.blue, m.hull) if pale else (m.cobalt, m.blue)

    sheet(m, grid, 0.046, finish, m.brass)
    cable(m, [row[len(us) // 2] for row in grid], 0.088, m.brass, n=count(p, 4, 6, 8))
    for k, t in ((0, 0), (-1, 1)):
        x, _, z = grid[k][len(us) // 2]
        lock(m, p, x, t, 0.094, z + 0.041, m.darkport)
    if p.detail != "lite":
        cable(m, [row[0] for row in grid], 0.051, anodized(m, p), n=5)
    if p.detail == "hero":
        for k in range(2, n - 1, 2):
            cable(m, grid[k], 0.035, m.brass, n=6)
        for col in (3, 5):
            m.cable(
                [(row[col][0], row[col][1], row[col][2] - 0.046) for row in grid],
                0.025,
                signal(m, p),
                n=5,
            )


def prism(m, p, j, a, b):
    """A bank of clipped solar flaps, each on its own progressively tilted bearing."""
    phase = 0.76 * (a + b) * 0.5 + (p.seed % 317) * 0.35
    pitch = b - a
    mid = (a + b) * 0.5
    ts = [0.024, 0.092, 0.31, 0.5, 0.69, 0.908, 0.976]
    us = [0.0, 0.058, 0.107, 0.484, 0.506, 0.893, 0.949, 1.0]
    if p.detail == "hero":
        ts = [0.024, 0.088, *points(0.16, 0.84, 8), 0.912, 0.976]
        us = [
            0.0,
            0.029,
            0.063,
            0.107,
            0.296,
            0.309,
            0.484,
            0.503,
            0.697,
            0.711,
            0.893,
            0.944,
            0.962,
            1.0,
        ]
    if p.detail == "lite":
        ts = points(0.024, 0.976, 4)
        us = [0.0, 0.54, 1.0]

    def flap(u, t):
        theta = 0.41 + 0.372 * sin(phase + 0.93 * t)
        d = pitch * (u - 0.5) * (0.93 - 0.24 * max(0.0, 1.0 - 11.4 * min(t, 1.0 - t)))
        x = mid + d * cos(theta)
        y = lateral(p, t)
        z = datum(p, mid, t) + 0.126 + 0.068 * sin(pi * t) + (d + 0.50 * pitch) * sin(theta)
        return (x, y, z)

    def finish(i, k):
        if p.detail == "lite":
            return m.cobalt, m.slate
        if i in (0, len(us) - 2):
            return m.steel, m.steel
        if k in (0, len(ts) - 2):
            return m.darkport, m.darkport
        if i in (1, len(us) - 3):
            return m.darkport, signal(m, p) if (j + p.seed) % 3 == 0 else m.darkport
        if i == len(us) // 2 - 1:
            return m.brass, m.darkport
        if p.detail == "hero" and i in (4, 8):
            return m.steel, m.slate
        return m.cobalt, m.slate if (j + p.seed) % 4 else m.cobalt

    grid = [[flap(u, t) for u in us] for t in ts]
    sheet(m, grid, 0.068, finish, m.steel, False)
    # Keep the actual tilt and clipped corners in the proxy without retaining
    # the narrow paint and conductor strips across the middle.
    sheet(m, [[row[0], row[-1]] for row in grid], 0.068, lambda *_: (-1, -1), -1)
    for k, t in ((0, 0), (-1, 1)):
        x, y, z = flap(0.5, ts[k])
        h = datum(p, x, t)
        low = x, lateral(p, t), h + 0.031
        high = x, y, z - 0.024
        m.beam(low, high, 0.116, m.darkport, n=count(p, 4, 4, 8), solid=True)
        lock(m, p, mid, t, 0.081, h + 0.069, m.steel)
        if p.detail == "hero":
            m.drum(x, y, z - 0.060, 0.079, 0.079, 0.048, m.brass, n=8)
    if p.detail == "hero":
        cable(m, [r[-1] for r in grid], 0.059, m.steel)
        cable(m, [r[0] for r in grid], 0.061, m.darkport)
        for k in (2, 4, 6, 8, 10):
            cable(m, grid[k], 0.023, m.brass, n=4)
        cable(m, [r[2] for r in grid], 0.021, m.brass, n=4)


def skin(m, p):
    span = p.length - 0.27
    pitch = {"sail": 4.192, "reed": 1.47, "prism": 1.15}[p.family]
    parts = max(1, round(span / pitch))
    xs = points(0.135, p.length - 0.135, parts)
    # Small changes of pitch prevent a factory-perfect strobe on long runs.
    for i, x in enumerate(xs[1:-1], 1):
        xs[i] = x + pitch * 0.081 * sin(i * 1.357 + (p.seed % 439) * 0.563)
    panel = {"sail": sail, "reed": reed, "prism": prism}[p.family]
    for j, (a, b) in enumerate(zip(xs, xs[1:])):
        panel(m, p, j, a, b)
