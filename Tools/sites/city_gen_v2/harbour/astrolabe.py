"""Seaward tide staff at the pilot boats' old stair.

Face the instrument out across the approach instead of parallel to the
parapet. The open stirrup carries a replaceable sight and two luminous
bores. The lower staff and gradation of a port scale are
represented by the long and short physical ticks only.
"""

from __future__ import annotations


from .metal import shell, plate, pin, bend, flank, CONCRETE


def flood(m):
    """Tapered caisson keyed into the wall above and below the running course."""
    shell(
        m,
        [
            (0.0, -1.607, -13.47, 3.487, 3.003, 0.329),
            (0.0, -1.867, -4.932, 3.842, 3.277, 0.514),
            (0.0, -2.051, -1.667, 4.16, 3.684, 0.663),
            (0.0, -2.086, -0.376, 4.704, 3.736, 0.497),
            (0.0, -2.059, 0.092, 4.515, 3.645, 0.424),
        ],
        CONCRETE,
        True,
    )
    for z, width, length, depth, slot in [
        (-2.899, 4.14, 3.697, 0.141, m.graphite),
        (-1.667, 4.39, 3.792, 0.253, m.graphite),
        (-1.533, 4.422, 3.813, 0.067, m.steel),
        (-0.385, 4.791, 3.861, 0.235, m.bronze),
        (0.05, 4.719, 3.771, 0.267, m.graphite),
        (0.208, 4.378, 3.587, 0.118, m.slate),
    ]:
        m.box(0, -2.01, z, width, length, depth, slot, cut=0.472)
    # Roller housings run below lowest water. Their leading faces swell
    # gently out from the wall to keep lines clear of the pier.
    for side in flank(m):
        side.beam((1.063, -3.128, -6.304), (1.268, -3.818, -0.243), 0.373, m.steel)
        for i in range(6):
            t = (i + 1.0) / 7.0
            p = side.moved(1.063 + t * 0.205, -3.128 - t * 0.69, -6.304 + t * 6.061)
            p.drum(0.0, 0.0, 0.0, 0.311, 0.311, 0.761, m.tire, n=10)
            p.drum(0.0, 0.0, 0.359, 0.326, 0.326, 0.064, m.graphite, n=10)
        side.box(1.261, -3.769, -0.443, 0.581, 0.582, 0.487, m.graphite, cut=0.117)
        pin(side.elevation(), 1.261, -0.468, 4.062, 0.182)
    # The white staff is deliberately stepped into the base, never
    # floating with the changing level of the bay.
    stem = m.elevation()
    plate(
        m.section(), [(-4.01, -6.154), (-3.129, -6.119), (-3.557, -0.525), (-4.114, -0.528)], -0.427, 0.427, m.slate
    )
    stem.box(0, -3.147, 4.069, 0.389, 5.066, 0.142, m.hull, cut=0.062)
    for j in range(25):
        u = 0.092 if j % 5 else 0.187
        stem.box(-0.151 + u * 0.37, -5.529 + 0.198 * j, 4.15, u, 0.044, 0.036, m.graphite)
    m.box(0.0, -3.975, -0.817, 1.018, 0.473, 0.624, m.graphite, cut=0.128)
    stem.box(0.0, -0.78, 4.231, 0.634, 0.131, 0.099, m.lit, cut=0.049)


def stirrup(p):
    """Two scimitar flanges leave a clear centre at the level of the lens."""

    def blade(a, b, x, trim, material):
        rings = []
        for z, u, w, d in [
            (0.42, 0.583, 0.743, 1.385),
            (0.95, 0.817, 0.716, 1.289),
            (1.43, 1.091, 0.67, 1.146),
            (1.98, 1.34, 0.634, 1.068),
            (2.63, 1.551, 0.575, 0.948),
            (3.38, 1.731, 0.533, 0.888),
            (4.21, 1.816, 0.431, 0.83),
            (4.805, 1.754, 0.398, 0.81),
            (5.51, 1.598, 0.387, 0.722),
            (6.281, 1.353, 0.371, 0.634),
            (7.11, 0.974, 0.334, 0.526),
            (8.177, 0.535, 0.302, 0.445),
            (8.741, 0.388, 0.273, 0.37),
        ]:
            lo = u + w * (a - 0.5)
            hi = u + w * (b - 0.5)
            level = z + trim * (1.0 - 0.219 * (z - 0.42))
            y0, y1 = d * x[0], d * x[1]
            rings.append([(lo, y0, level), (hi, y0, level), (hi, y1, level), (lo, y1, level)])
        p.loft(rings, material)

    blade(0.0, 1.0, (-0.435, 0.435), 0.0, p.graphite)
    blade(0.516, 1.174, (-0.477, 0.477), 0.063, p.hull)
    for x in ((0.366, 0.509), (-0.509, -0.366)):
        blade(0.112, 0.34, x, 0.101, p.brass)
    # A service conduit runs under the toe to the sprung dial carrier.
    bend(
        p,
        [
            (0.8, 0.29, 0.641),
            (1.168, 0.377, 1.273),
            (1.622, 0.426, 1.896),
            (1.898, 0.369, 2.481),
            (2.067, 0.206, 3.26),
            (2.099, 0.156, 4.118),
            (2.046, 0.159, 4.441),
        ],
        0.114,
        0.123,
        p.bronze,
        along=(0.0, 1.0, 0.0),
        sides=7,
    )
    p.beam((0.691, 0.0, 0.41), (1.64, 0, 2.684), 0.634, -1, True)
    p.beam((1.64, 0, 2.684), (1.641, 0.0, 5.415), 0.527, -1, True)
    p.beam((1.641, 0.0, 5.415), (0.36, 0.0, 8.732), 0.438, -1, True)
    # External bearing covers also locate the optic's horizontal shaft.
    for side in (-1.0, 1.0):
        y = p if side < 0 else p.moved(yaw=180.0, side=-1.0)
        q = y.elevation(1.82, 0.0, 4.168)
        q.drum(0.0, 0.0, 0.353, 0.451, 0.451, 0.247, p.slate, n=16)
        pin(q, 0.0, 0.0, 0.501, 0.311)


def instrument(p):
    # Full-width trunnion with a free annulus and radial lamp shields.
    z = 4.168
    p.beam((-2.138, 0.0, z), (2.138, 0.0, z), 0.182, p.steel, n=10, solid=True)
    p.drum(0, 0, z, 0.354, 0.354, 1.019, p.lit, n=16)
    for h in (-0.5, 0.5):
        p.drum(0.0, 0.0, z + h, 0.409, 0.409, 0.151, p.bronze, n=16)
    m = p.elevation(0.0, 0.0, z)
    m.ring(0, 0, 0.0, 1.456, 1.456, 0.168, 0.457, m.slate, 48, True)
    for side in (-1.0, 1.0):
        q = p if side < 0 else p.moved(yaw=180.0, side=-1.0)
        f = q.elevation(0.0, 0.0, z)
        f.ring(0.0, 0.0, 0.213, 1.436, 1.436, 0.064, 0.113, m.bronze, 48)
        f.ring(0.0, 0.0, 0.226, 1.331, 1.331, 0.035, 0.082, m.lit, 48)
        for k in range(32):
            g = f.moved(yaw=11.25 * k)
            w = 0.197 if k % 4 == 0 else 0.079
            g.box(1.365 - w * 0.161, 0, 0.163, w, 0.047, 0.263, m.brass)
    lens = p.moved(yaw=-31.0).elevation(0.0, 0.0, z)
    lens.ring(0.0, 0.0, 0.0, 1.113, 1.113, 0.118, 0.223, m.steel, 40)
    # A second axis joins the central lamp, inner ring and the outer bezel.
    pointer = m.moved(yaw=90.0)
    pointer.box(0.0, 0.0, 0.0, 2.793, 0.078, 0.096, m.graphite)
    m.drum(0.0, 0.0, 0.277, 0.329, 0.329, 0.264, m.graphite, n=20)
    m.drum(0.0, 0.0, -0.281, 0.308, 0.308, 0.267, m.brass, n=20)
    pin(m, 0.0, 0.0, 0.419, 0.218)
    p.box(0.0, 0.0, z, 2.08, 0.519, 0.174, -1, True)
    # Upward tapered pointer and open high mark.
    plate(m, [(-0.163, 0.411), (0.178, 0.442), (0.0, 1.422)], 0.083, 0.249, m.brass)
    p.drum(0.0, 0.0, 6.068, 0.127, 0.127, 1.114, m.steel, n=10)
    p.drum(0.0, 0.0, 6.494, 0.272, 0.272, 0.451, m.hull, n=14)
    p.drum(0.0, 0.0, 6.81, 0.189, 0.189, 0.264, m.lit, n=14)
    p.drum(0.0, 0.0, 6.989, 0.219, 0.219, 0.108, m.graphite, n=14)


def vane(p):
    """Forked crest with the port lens raised slightly above the starboard lens."""
    p.box(0.0, 0.0, 8.369, 1.085, 0.295, 0.226, p.steel, cut=0.095)
    for hand in (1.0, -1.0):
        m = p.moved(0.379 * hand, 0.0, 8.329, side=hand)
        high = 1.44 if hand < 0.0 else 0.72
        plate(
            m.elevation(),
            [(-0.183, 0.06), (0.178, 0.043), (0.514, high + 0.665), (-0.131, high + 0.227)],
            -0.149,
            0.149,
            m.slate,
        )
        m.box(-0.037, 0.0, high + 0.129, 0.182, 0.364, 0.246, m.lit, cut=0.046)
        m.drum(0.104, 0.0, high + 0.211, 0.058, 0.058, 0.926, m.brass, n=8)
    p.drum(0.0, 0.0, 8.498, 0.146, 0.146, 0.266, p.bronze, n=14)


def build(m):
    flood(m)
    p = m.moved(0.0, -2.077, 0.188, -44.0)
    p.drum(0.0, 0.0, 0.088, 1.074, 1.074, 0.349, p.graphite, n=24, solid=True)
    p.drum(0.0, 0.0, 0.288, 1.193, 1.193, 0.259, p.bronze, n=24)
    p.drum(0.0, 0.0, 0.502, 0.972, 0.972, 0.276, p.steel, n=24, solid=True)
    for i in range(12):
        q = p.moved(yaw=30.0 * i)
        q.drum(1.064, 0.0, 0.422, 0.059, 0.059, 0.079, p.graphite, n=6)
    for side in flank(p):
        stirrup(side)
    instrument(p)
    vane(p)
