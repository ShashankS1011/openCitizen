"""Service bays on the narrow ledges of the lower city."""

from __future__ import annotations

from .metal import BULB, COOL, DAY, cubic, louvres, strip
from . import plant


def _core(m, depth, skin, face):
    """Concrete behind a recessed machine bank with a drained toe recess."""
    m.solid(0.0, (depth - 0.301) * 0.5, 1.936, 3.533, depth - 0.323, 3.824)
    m.box(0.0, (depth - 0.31 + face) * 0.5, 1.939, 3.566, depth - 0.31 - face, 3.836, m.graphite)
    m.box(0.0, 0.305, 0.119, 3.403, 0.569, 0.177, m.graphite, cut=0.037)
    m.box(0.0, 0.049, 0.149, 3.357, 0.046, 0.042, m.steel, cut=0.017)
    for s in (-1.0, 1.0):
        x = s * 1.612
        m.box(x, 0.299, 1.791, 0.193, 0.578, 3.536, skin, cut=0.031)
        m.box(x, 0.023, 1.748, 0.121, 0.104, 2.884, m.graphite, cut=0.028)
        for h in (0.332, 1.574, 3.120):
            m.box(x, 0.029, h, 0.172, 0.143, 0.101, m.bronze, cut=0.014)
            m.elevation(x, -0.035, h).drum(0.0, 0.0, 0.006, 0.026, 0.026, 0.027, m.steel, 6)
    m.box(0.0, 0.412, 3.496, 3.533, 0.756, 0.202, m.tire, cut=0.023)


def _gasket(q, w, h, skin):
    q.banding(w, h, 0.143, 0.098, skin, 0.16)
    q.moved(z=0.082).banding(w - 0.178, h - 0.178, 0.045, 0.034, q.steel, 0.103)
    for u in (-1.0, 1.0):
        for v in (-1.0, 1.0):
            q.moved(u * (w * 0.5 - 0.112), v * (h * 0.5 - 0.096), 0.096).studs(0.039, 0.022, 0.021)


def iris(m, skin, hue):
    """A partly closed pair of rolled shutters reveals an active drying rack."""
    _core(m, 1.2, skin, 0.55)
    m.box(0.0, 0.251, 0.534, 3.124, 0.447, 0.676, skin, cut=0.046)
    q = m.elevation(0.0, 0.031, 0.527)
    for sign in (-1.0, 1.0):
        p = q.moved(0.733 * sign)
        plant.lock(p, 1.454, 0.551, skin, vents=True, tag=p.bronze)
    m.box(0.0, 0.287, 0.892, 3.167, 0.681, 0.108, m.steel, cut=0.069)
    m.box(0.0, 0.052, 0.891, 2.853, 0.241, 0.063, m.bronze, cut=0.016)
    m.box(0.0, 0.279, 3.142, 3.143, 0.577, 0.536, skin, cut=0.071)
    q = m.elevation(0.0, 0.015, 3.155)
    for sign in (-1.0, 1.0):
        p = q.moved(0.746 * sign)
        plant.ribs(p, 1.417, 0.419, m.steel, steps=6, offset=0.059)
    m.box(0.0, 0.191, 2.846, 3.153, 0.279, 0.117, m.graphite, cut=0.038)
    for i in (-1.0, 1.0):
        x = 0.758 * i
        c = m.moved(x)
        # The horizontal pivot tube and brake are separate from the
        # shutter, which is a folded double skin with a dark rubber lip.
        c.section(0.0, 0.179, 2.818).drum(0.0, 0.0, 0.0, 0.126, 0.126, 1.427, m.bronze, 14)
        c.elevation(0.0, 0.135, 1.858).banding(1.563, 2.021, 0.062, 0.083, m.graphite)
        end = 1.567 if i > 0 else 0.938
        n = 11 if i > 0 else 16
        pitch = (2.768 - end) / n
        for j in range(n):
            slat = c.moved(y=0.173, z=end + (j + 0.5) * pitch).pitched(7.0)
            slat.box(0.0, 0.0, 0.0, 1.419, 0.069, pitch + 0.008, m.graphite)
            slat.box(
                0.0,
                -0.025,
                0.012,
                1.404,
                0.072,
                pitch * 0.681,
                m.bronze if j % 8 == 0 else m.steel,
                cut=0.016,
            )
        c.box(0.0, 0.139, end + 0.017, 1.472, 0.176, 0.098, m.graphite, cut=0.021)
        c.box(0.0, 0.071, end - 0.017, 0.595, 0.079, 0.104, m.steel, cut=0.017)
        c.box(0.0, 0.038, end + 0.009, 0.454, 0.043, 0.036, m.tire)
        for xoff in (-0.592, 0.592):
            c.box(xoff, 0.092, end + 0.018, 0.167, 0.139, 0.144, skin, cut=0.019)
            c.box(xoff, 0.032, end + 0.012, 0.077, 0.027, 0.021, hue)
    # Recessed drum of draw-through ampoules, no walk-through suggestion.
    p = m.moved(0.755, 0.412, 0.94)
    p.box(0.0, 0.053, 0.04, 1.389, 0.35, 0.097, m.tire, cut=0.029)
    for j in range(5):
        x = (j - 2) * 0.237
        v = p.moved(x)
        v.drum(0.0, 0.0, 0.246, 0.097, 0.097, 0.379, m.steel, 12)
        for z in (0.134, 0.379):
            v.ring(0.0, 0.0, z, 0.11, 0.11, 0.032, 0.044, m.graphite, 12)
        v.drum(0.0, 0.0, 0.467, 0.067, 0.067, 0.121, m.bronze, 10)
        v.box(0.0, -0.088, 0.249, 0.034, 0.036, 0.156, m.warm)
    m.box(0.755, 0.112, 1.214, 1.555, 0.037, 0.032, m.bronze)
    m.box(0.0, 0.164, 2.626, 0.127, 0.311, 0.676, m.graphite)
    m.box(0.0, 0.055, 1.777, 0.102, 0.179, 1.794, skin, cut=0.017)
    # High window wash on the outer apron, cut back from the corner posts.
    m.box(0.0, -0.012, 2.784, 2.611, 0.217, 0.163, m.graphite, cut=0.029)
    strip(m.moved(0.0, -0.072, 2.707).pitched(180.0), "lintel", 2.477, m.warm, BULB, 1276, 3.581)


def _handwheel(c, r, paint):
    c.drum(0.0, 0.0, -0.058, 0.049, 0.049, 0.173, c.steel, 10)
    c.ring(0.0, 0.0, 0.023, r, r, 0.029, 0.028, paint, 20)
    for j in range(5):
        q = c.moved(yaw=72 * j)
        q.beam((0.0, 0.0, 0.002), (0.966 * r, 0.0, 0.019), 0.021, paint, n=6)
    c.drum(0.0, 0.0, 0.021, 0.043, 0.043, 0.061, paint, 10)
    c.drum(0.0, 0.0, 0.053, 0.027, 0.027, 0.032, c.bronze, 6)


def valve(m, skin, hue):
    """Pressure-reduction station on the return side of the condenser loop."""
    _core(m, 1.2, skin, 0.601)
    q = m.elevation(0.0, 0.598, 1.934)
    for row in range(4):
        p = q.moved(y=(row - 1.5) * 0.726)
        p.plate(2.982, 0.708, 0.071, m.cobalt, 0.027, n=1)
        p.moved(z=0.067).banding(2.904, 0.604, 0.047, 0.024, m.graphite)
    for n in range(3):
        y = 0.243 + 0.088 * (n % 2)
        z = 0.833 + 0.814 * n
        r = (0.189, 0.117, 0.141)[n]
        coat = (m.tire, m.bronze, m.steel)[n]
        # Bell ends locate in the edge channels. Every flange, bolt and
        # handwheel belongs to a real transfer pipe through the block.
        q = m.section(0.0, y, z)
        q.drum(0.0, 0.0, 0.0, r, r, 3.243, coat, 14)
        for j in (-1.0, 1.0):
            for x in (1.381 * j, 0.554 * j):
                q.drum(0.0, 0.0, x, r + 0.054, r + 0.054, 0.122, m.graphite, 14)
                q.drum(0.0, 0.0, x, r + 0.061, r + 0.061, 0.048, m.bronze, 14)
            m.box(j * 0.553, 0.431, z, 0.108, 0.414, r * 1.157, m.graphite)
        c = m.moved((-0.633, 0.793, -0.562)[n], y, z)
        c.section().drum(0.0, 0.0, 0.0, r + 0.037, r + 0.037, 0.388, m.steel, 16)
        c.elevation().drum(0.0, 0.0, 0.131, 0.099, 0.099, 0.172, m.bronze, 10)
        if n == 2:
            plant.pressure(c.elevation(y=-0.191), 0.203, m.tire)
        else:
            p = c.elevation(y=-y - 0.003)
            _handwheel(p, 0.199 if n == 0 else 0.144, m.red if n == 0 else m.blue)
    for j in (0, 1):
        x = 0.428 + 0.471 * j
        v = m.moved(x, 0.254, 0.049)
        v.lathe(((0.0, 0.113), (0.205, 0.141), (0.281, 0.086), (0.788, 0.086)), m.steel, 12)
        v.ring(0.0, 0.0, 0.451, 0.127, 0.127, 0.046, 0.069, m.graphite, 12)
        v.drum(0.0, 0.0, 0.374, 0.094, 0.094, 0.494, m.tire, 10)
    for j in (0, 1, 2):
        c = m.moved(1.133 + 0.131 * j, 0.118)
        c.cable(
            cubic((0.0, 0.0, 0.04), (0.0, -0.1, 0.531), (-0.756, 0.0, 0.394), (-0.176, 0.133, 0.852)),
            0.058,
            (m.graphite, m.bronze, m.steel)[j],
        )
    b = m.moved(0.0, 0.278, 3.099)
    b.box(0.0, 0.0, 0.0, 3.117, 0.518, 0.501, m.graphite, cut=0.073)
    for i in (-1.0, 1.0):
        louvres(b.elevation(0.695 * i, -0.249), 1.292, 0.368, m.steel, count=6)
    b.box(0.0, -0.284, -0.142, 0.536, 0.171, 0.187, m.bronze, cut=0.028)
    strip(b.moved(0.0, -0.296, -0.229).pitched(180.0), "plenum", 0.397, m.white, COOL, 947, 2.846)
    for x in (-1.416, 1.416):
        v = m.elevation(x, 0.058, 2.452)
        v.box(0.0, 0.0, 0.0, 0.092, 0.616, 0.108, m.graphite, cut=0.021)
        v.box(0.0, 0.0, 0.051, 0.044, 0.407, 0.04, hue, cut=0.008)


def hatch(m, skin, hue):
    """An impounded freight bay with broad coupling rails and a dog clutch."""
    _core(m, 1.6, skin, 0.938)
    q = m.elevation(0.0, 0.286, 1.771)
    q.box(0.0, 0.0, -0.311, 3.164, 3.305, 0.676, m.tire, cut=0.112, segments=2)
    _gasket(q, 3.242, 3.301, m.graphite)
    for sign in (-1.0, 1.0):
        c = q.moved(side=sign)
        c.box(0.732, 0.0, 0.049, 1.442, 2.971, 0.241, m.graphite, cut=0.067)
        p = c.moved(0.741, 0.0, 0.167)
        p.plate(1.416, 2.887, 0.047, skin, 0.145, 0.017)
        p.moved(z=0.038).banding(1.269, 2.771, 0.042, 0.031, m.steel, 0.12)
        for i in (-1.0, 1.0):
            v = p.moved(0.022, 0.703 * i, 0.044)
            v.plate(1.118, 1.202, 0.054, m.graphite, 0.168, 0.022)
            v.moved(z=0.049).banding(0.995, 1.094, 0.069, 0.047, m.steel, 0.156)
            v.moved(z=0.053).plate(0.756, 0.903, 0.018, skin, 0.149)
            p.beam((-0.422, 0.447 * i, 0.121), (0.558, 1.14 * i, 0.124), 0.086, m.graphite)
            p.beam((-0.374, 0.474 * i, 0.122), (0.519, 1.11 * i, 0.121), 0.029, m.steel)
        for h in (-1.211, 0.0, 1.211):
            c.box(1.382, h, 0.194, 0.211, 0.371, 0.212, m.tire, cut=0.031)
            c.box(1.383, h, 0.305, 0.144, 0.211, 0.061, m.steel, cut=0.018)
        c.box(0.056, 0.0, 0.208, 0.082, 2.64, 0.096, m.tire, cut=0.011)
    # The lock is clearly across the split seam, avoiding an apparent
    # pedestrian entrance. Two worn grip loops couple it to both leaves.
    q.box(0.0, 0.0, 0.248, 2.701, 0.312, 0.111, m.graphite, cut=0.058)
    b = q.moved(z=0.286)
    b.drum(0.0, 0.0, 0.018, 0.29, 0.29, 0.116, m.bronze, 16)
    b.ring(0.0, 0.0, 0.088, 0.276, 0.276, 0.069, 0.041, m.tire, 16)
    b.drum(0.0, 0.0, 0.078, 0.174, 0.174, 0.063, m.steel, 12)
    b.box(0.0, 0.0, 0.133, 0.228, 0.074, 0.065, m.tire, cut=0.024)
    for sign in (-1.0, 1.0):
        c = b.moved(0.773 * sign)
        c.cable(
            [(-0.171, 0.0, 0.0), (-0.117, 0.0, 0.093), (0.117, 0.0, 0.093), (0.171, 0.0, 0.0)], 0.042, m.steel
        )
        plant.stripe(c.moved(z=0.017), 0.609, 0.149, 6, m.orange)
        q.box(1.274 * sign, 0.0, 0.322, 0.054, 0.197, 0.044, hue)
    m.box(0.0, 0.056, 3.369, 2.146, 0.262, 0.219, m.tire, cut=0.047)
    strip(m.moved(0.0, -0.024, 3.271).pitched(180.0), "bay", 1.897, m.warm, BULB, 864, 3.291)


def _compartment(q, w, h, skin, hue, ajar=False):
    q.plate(w, h, 0.033, q.tire, 0.022, n=1)
    q = q.moved(z=0.026)
    if ajar:
        # A thin padded envelope under the hinged lid. A narrow gap
        # behind the seal keeps the half-latched box readable at distance.
        q.banding(w - 0.021, h - 0.036, 0.039, 0.114, q.steel, 0.031)
        q.box(0.0, -0.244 * h, 0.061, w - 0.161, 0.083, 0.122, q.linen, cut=0.013)
        q = q.moved(y=0.456 * h, z=0.091).pitched(-19.0).moved(y=-0.456 * h)
    q.plate(w - 0.019, h - 0.019, 0.069, skin, 0.039, 0.012, n=1)
    q = q.moved(z=0.064)
    q.box(0.0, -0.321 * h, 0.011, w - 0.092, 0.034, 0.026, q.graphite, cut=0.009)
    q.box(0.0, -0.323 * h, 0.019, w - 0.231, 0.016, 0.019, q.steel)
    q.box(-w * 0.324, h * 0.287, 0.008, 0.077, 0.039, 0.023, q.graphite, cut=0.009)
    q.box(-w * 0.324, h * 0.287, 0.018, 0.036, 0.021, 0.018, hue, cut=0.006)


def drop(m, skin, hue):
    """Brief stop on a mail route. Low baskets, mixed-size lockers, a seal scale."""
    _core(m, 1.6, skin, 1.079)
    p = m.elevation(0.0, 0.322, 1.758)
    p.box(0.0, 0.0, -0.369, 3.217, 3.211, 0.789, m.graphite, cut=0.037)
    _gasket(p, 3.188, 3.193, m.bronze)
    for j in range(5):
        x = (j - 2) * 0.577
        n = (4, 6, 5, 6, 3)[j]
        if j == 2:
            p.box(x, 0.0, 0.052, 0.553, 2.971, 0.109, skin)
            louvres(p.moved(0.0, 1.062, 0.103), 0.461, 0.592, m.graphite, depth=0.066, count=9)
            for t in range(3):
                p.box(0.0, 0.611 + t * 0.036, 0.113, 0.261, 0.021, 0.022, hue if t else m.warm)
            v = p.moved(0.0, 0.143, 0.103)
            v.plate(0.466, 0.682, 0.061, m.steel, 0.031)
            v.moved(z=0.053).plate(0.406, 0.624, 0.037, m.graphite, 0.023)
            for i in range(5):
                v.box(
                    -0.076 + 0.021 * i,
                    0.246 - i * 0.056,
                    0.092,
                    0.167 + i * 0.032,
                    0.033,
                    0.019,
                    m.white if i == 2 else hue,
                )
            for k in range(3):
                for t in range(4):
                    v.box(
                        (t - 1.5) * 0.083, -0.083 - k * 0.078, 0.095, 0.052, 0.037, 0.028, m.steel, cut=0.011
                    )
            p.box(0.0, -0.706, 0.244, 0.53, 0.071, 0.394, m.steel, cut=0.024)
            p.box(0.0, -0.668, 0.243, 0.476, 0.022, 0.315, m.graphite, cut=0.01)
            p.box(0.0, -0.91, 0.093, 0.394, 0.147, 0.078, m.tire, cut=0.024)
            p.box(0.0, -0.915, 0.128, 0.277, 0.048, 0.021, m.bronze)
            continue
        pitch = 2.87 / n
        for i in range(n):
            col = (skin, m.steel, m.hull, m.cobalt)[(3 * i + j + j // 2) % 4]
            _compartment(
                p.moved(x, (i + 0.5 - n * 0.5) * pitch, 0.019),
                0.57,
                pitch - 0.008,
                col,
                hue if (i + j) % 3 else m.graphite,
                (i, j) == (1, 1),
            )
    # Recessed enamel bar above the bank. Cool locator behind a warm lip.
    m.box(0.0, 0.131, 3.428, 3.076, 0.399, 0.176, m.hull, cut=0.05)
    m.box(0.0, -0.043, 3.419, 2.862, 0.091, 0.056, m.graphite, cut=0.009)
    strip(m.moved(0.0, 0.003, 3.354).pitched(180.0), "sort", 2.719, m.white, DAY, 1160, 3.621)


TRADES = {"iris": iris, "valve": valve, "hatch": hatch, "drop": drop}
