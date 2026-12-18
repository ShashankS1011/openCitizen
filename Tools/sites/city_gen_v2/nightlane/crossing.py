"""Independent passage structures in lengths of six to twelve metres.

In this drawing frame X goes across the lane and Y follows the walk.
We rotate into the kit frame exactly once, at the root. Every bearing
touches the ground and occupies no more than .40 m at the lane edge.
"""

from __future__ import annotations


from . import plant
from .metal import AMBER, COOL, MINT, PETAL, cubic, louvres, strip


def pier(m, w, slot, hue, active):
    p = m.moved(w * 0.5 - 0.202)
    # A weathered pier made of two rolled uprights set into a common
    # plate, with a sheltered service opening between the uprights.
    p.box(0.0, 0.0, -0.096, 0.358, 2.518, 0.762, p.tire, cut=0.063, segments=2)
    p.box(0.0, 0.0, 0.183, 0.389, 2.59, 0.142, slot, cut=0.039)
    p.solid(0.0, 0.0, -0.083, 0.389, 2.574, 0.794)
    for s in (-1.0, 1.0):
        a = p.moved(y=0.981 * s)
        a.box(0.0, 0.0, 2.066, 0.268, 0.367, 4.077, p.graphite, cut=0.053)
        a.solid(0.0, 0.0, 2.062, 0.354, 0.46, 4.089)
        for z, h in ((0.525, 0.533), (2.851, 0.176), (3.341, 0.21), (3.708, 0.372)):
            a.box(0.0, 0.0, z, 0.342, 0.48, h, slot, cut=0.052)
            a.box(0.0, 0.0, z + h * 0.27, 0.36, 0.498, 0.061, p.steel, cut=0.047)
        # A protected light guide on each traffic side. It never projects
        # sideways into the advertised clearance envelope.
        a.box(0.0, 0.194 * s, 1.786, 0.169, 0.05, 1.957, p.tire, cut=0.014)
        a.box(0.0, 0.218 * s, 1.814, 0.073, 0.027, 1.698, hue, cut=0.009)
        for z in (0.989, 1.081, 2.497):
            a.box(0.0, 0.224 * s, z, 0.219, 0.079, 0.041, p.steel, cut=0.012)
        a.box(0.0, -0.164 * s, 1.739, 0.119, 0.14, 1.627, p.steel, cut=0.031)
        # Swept corner bracing starts above the entire 3.52 m route.
        a.beam((0.0, 0.0, 3.641), (-0.891, 0.0, 3.983), 0.173, p.graphite, 0.177)
        a.beam((-0.073, 0.103 * s, 3.682), (-0.841, 0.103 * s, 3.973), 0.051, slot)
    # Different maintenance functions on the two piers. Relief and cable
    # saddles show all the way around the back of the pier.
    p.box(0.0, 0.0, 1.977, 0.076, 1.741, 3.612, p.graphite)
    p.solid(0.0, 0.0, 1.962, 0.334, 1.779, 3.562)
    left = p.moved(-0.037, 0.0, 1.957, yaw=-90.0).elevation()
    if active:
        louvres(left.moved(y=0.652), 1.432, 1.36, slot, depth=0.088, count=9, cut=0.071)
        plant.lock(left.moved(y=-0.782), 1.365, 1.228, slot, vents=True, tag=hue)
        left.box(0.0, -0.078, 0.051, 1.417, 0.109, 0.126, p.graphite, cut=0.023)
    else:
        plant.ribs(left, 1.561, 2.993, slot, steps=14, thick=0.066, offset=0.072)
        for j in (-0.53, 0.0, 0.53):
            plant.downspout(left.moved(j, -1.477, 0.058), 2.942, 0.069, p.bronze, kick=0.086)
    back = p.moved(0.034, 0.0, 1.867, yaw=90.0).elevation()
    back.plate(1.631, 3.211, 0.049, p.graphite, 0.072)
    for i in range(6):
        back.box((i - 2.5) * 0.248, 0.0, 0.067, 0.107, 3.14, 0.079, slot, cut=0.027)
    for z in (-1.23, 1.23):
        back.box(0.0, z, 0.089, 1.613, 0.081, 0.111, p.steel)
    # Twin ties and line returns sit in the recess up to the entablature.
    for z in (3.371, 3.557):
        p.beam((-0.087, -0.897, z), (-0.087, 0.897, z), 0.083, p.steel, n=7)
    p.box(0.0, 0.0, 3.911, 0.39, 2.453, 0.351, p.graphite, cut=0.054)


def girder(m, w, slot, hue, tint):
    # Four box flanges, separated webs and a service hatch. Slotted
    # beams under the soffit leave the actual lamps unobscured.
    half = 0.5 * w - 0.153
    n = int(w / 1.4) + 1
    for s in (-1.0, 1.0):
        y = s * 0.927
        m.box(0.0, y, 3.934, w - 0.114, 0.139, 0.414, m.graphite)
        for z in (3.747, 4.119):
            m.box(0.0, y, z, w - 0.164, 0.241, 0.084, slot, cut=0.04)
        for i in range(n + 1):
            x = half * (2.0 * i / n - 1.0)
            m.box(x, y, 3.945, 0.116, 0.267, 0.418, m.steel, cut=0.023)
            m.elevation(x, y + 0.126 * s, 3.973).drum(0.0, 0.0, 0.0, 0.058, 0.058, 0.054, m.tire, 8)
        for i in range(n):
            a = half * (2.0 * i / n - 1.0)
            b = half * (2.0 * (i + 1) / n - 1.0)
            m.beam((a, y + s * 0.077, 3.771), (b, y + s * 0.077, 4.108), 0.086, slot)
            if i % 2 == 0:
                m.box((a + b) * 0.5, y + s * 0.071, 3.858, (b - a) * 0.411, 0.08, 0.05, hue, cut=0.016)
    for x in (-half, -half * 0.51, 0.0, half * 0.51, half):
        m.box(x, 0.0, 3.982, 0.161, 2.082, 0.274, m.graphite)
        m.box(x, 0.0, 3.876, 0.206, 2.096, 0.096, slot)
    for i in range(3):
        y = (i - 1) * 0.396
        d = (0.163, 0.116, 0.103)[i]
        m.beam((-half, y, 3.798), (half, y, 3.798), d, (m.steel, m.graphite, m.bronze)[i], n=9)
        for g in (-1.0, 1.0):
            m.beam((half * 0.61 * g, y, 3.798), (half * 0.688 * g, y, 3.798), d + 0.036, m.tire, n=9)
    # The conduit passes *above* the diffuser. Standing eye and roof
    # approaches see actual suspension points rather than a glowing box.
    lens = min(w * 0.441, 3.118)
    for x in (-0.39 * lens, 0.39 * lens):
        m.box(x, 0.0, 3.792, 0.104, 0.247, 0.329, m.steel, cut=0.016)
        m.box(x, 0.0, 3.674, 0.15, 0.256, 0.131, m.graphite)
    strip(m.moved(0.0, 0.0, 3.664).pitched(180.0), "cross", lens, hue, tint, 1480 + 81 * w, 4.496)
    # One slack strand family between the junctions, visible against the
    # sky from a grazing view and still above the passage clearance.
    for s in (-1.0, 1.0):
        y = s * 1.101
        path = cubic(
            (-half * 0.923, y - 0.138 * s, 3.91),
            (-0.28 * w, 1.39 * s, 3.624),
            (0.01 * w, 1.15 * s, 3.382),
            (0.31 * w, y, 3.937),
            21,
        )
        path += cubic(
            path[-1], (0.346 * w, 1.261 * s, 3.671), (0.375 * w, y, 3.846), (half, y - 0.183 * s, 3.971), 9
        )[1:]
        m.cable(path, 0.044, m.tire, 7)
        m.box(0.31 * w, y, 3.933, 0.076, 0.227, 0.114, m.steel)
        for offset in (0.233, 0.723):
            point = path[round(offset * 20)]
            m.drum(*point, 0.046, 0.046, 0.049, slot, 8)
    m.solid(0.0, 0.0, 3.918, w - 0.15, 2.071, 0.494)


def _deck(m, w, skin, lens):
    # Landing and guard heights are functional. The ends are closed
    # because an adjoining roof is not guaranteed at either bearing.
    m.box(0.0, 0.0, 4.173, w - 0.021, 2.231, 0.192, m.tire, cut=0.106)
    m.solid(0.0, 0.0, 4.192, w - 0.044, 2.198, 0.256)
    count = int(w / 0.81)
    pitch = (w - 0.103) / count
    for i in range(count):
        x = (i + 0.5 - 0.5 * count) * pitch
        m.box(x, 0.0, 4.281, pitch - 0.012, 2.076, 0.078, m.deck, cut=0.04)
        for s in (-1.0, 1.0):
            m.box(x, s * 0.851, 4.321, pitch - 0.064, 0.037, 0.007, skin)
    for s in (-1.0, 1.0):
        y = 0.997 * s
        m.box(0.0, y, 4.305, w - 0.034, 0.101, 0.196, m.graphite)
        plant.rails(
            m, -w * 0.5 + 0.122, w * 0.5 - 0.122, y, 4.276, 1.15, m.steel, rod=0.048, count=int(w * 0.91)
        )
        m.solid(0.0, y, 4.869, w - 0.193, 0.129, 1.181)
        end = m.moved(s * (w * 0.5 - 0.125), yaw=90.0)
        plant.rails(end, -0.95, 0.95, 0.0, 4.278, 1.148, m.steel, rod=0.048, count=2)
        end.solid(0.0, 0.0, 4.877, 1.914, 0.108, 1.21)
        for j in range(2):
            x = s * (w * 0.5 - 0.709 - j * 0.84)
            m.box(x, y, 4.843, 0.714, 0.074, 0.647, skin, cut=0.034)
            m.box(x, y + s * 0.032, 4.884, 0.556, 0.043, 0.036, lens)


def _sling(m, w, skin, lens):
    # Raised cable saddle. Unlike a generic bridge sign it is open to the sky.
    length = w * 0.5 - 0.388
    for s in (-1.0, 1.0):
        q = m.moved(y=s * 1.105)
        for j in (-1.0, 1.0):
            q.box(j * length, 0.0, 5.223, 0.163, 0.169, 2.181, m.graphite, cut=0.043)
            q.box(j * length, 0.0, 6.082, 0.215, 0.211, 0.146, skin, cut=0.046)
            q.box(j * length, 0.0, 5.962, 0.224, 0.218, 0.044, lens, cut=0.047)
        for line in (0, 1):
            z = 6.116 - 0.158 * line
            t = cubic(
                (-length, 0.0, z),
                (-0.09 * w, 0.0, z - 1.467),
                (0.111 * w, 0.0, z - 1.399),
                (length, 0.0, z),
                31,
            )
            q.cable(t, 0.069 if line == 0 else 0.031, skin if line == 0 else m.steel)
            if not line:
                for i in range(2, 30, 3):
                    x, y, high = t[i]
                    q.beam((x, 0.0, high), (x, 0.0, 4.167), 0.037, m.steel, n=6)
                    q.drum(x, 0.0, high, 0.041, 0.041, 0.074, m.graphite, 10)
    for s in (-1.0, 1.0):
        q = m.moved(x=s * length)
        q.box(0.0, 0.0, 6.346, 0.129, 2.36, 0.114, m.steel)
        for k in range(6):
            q.box(0.0, 0.446 * k - 1.115, 6.395, 0.179, 0.077, 0.122, m.graphite)
    # A two-sided witness lamp, outside the walkable deck.
    for side in (-1.0, 1.0):
        m.elevation(0.0, 1.037 * side, 4.876).drum(0.0, 0.0, 0.0, 0.077, 0.077, 0.181, lens, 10)


def _lattice(m, w, skin, lens):
    divisions = round(w / 1.691)
    pitch = (w - 0.337) / divisions
    for side in (-1.0, 1.0):
        y = 1.122 * side
        for i in range(divisions):
            x0 = (i - divisions * 0.5) * pitch
            x1 = x0 + pitch
            a, b, c = (x0, y, 4.167), ((x0 + x1) * 0.5, y, 5.744), (x1, y, 4.167)
            m.beam(a, b, 0.102, skin)
            m.beam(b, c, 0.102, skin)
            m.beam((x0, y, 4.821), (x1, y, 4.821), 0.079, m.steel)
            m.beam((x0 + 0.048, y + 0.056 * side, 4.209), (b[0], y + 0.056 * side, 5.642), 0.027, lens, n=6)
            m.box(x0, y, 4.213, 0.252, 0.139, 0.212, m.graphite, cut=0.023)
            if i % 2 != 0:
                m.box(b[0], y, 5.744, 0.19, 0.158, 0.161, m.graphite, cut=0.019)
        m.box(0.0, y, 5.748, w - 0.394, 0.091, 0.12, m.graphite)
        m.box(0.0, y, 5.786, w - 0.372, 0.143, 0.059, skin)
    # Elevated interlocked header ribs with an open strip down the middle.
    # Raised corners stay outside of the headroom of the upper walkway.
    for i in range(divisions):
        x = (i + 0.5 - 0.5 * divisions) * pitch
        top = m.moved(x)
        for side in (-1.0, 1.0):
            top.beam((0.0, side * 1.123, 5.683), (0.0, side * 0.972, 6.387), 0.094, m.steel)
        if i in (0, divisions - 1):
            top.box(0.0, 0.0, 6.381, 0.161, 2.122, 0.101, m.graphite)
            top.box(0.0, 0.0, 6.321, 0.103, 1.852, 0.044, lens)


def bridge(m, w, skin, hue):
    _deck(m, w, skin, hue)
    if w in (6, 10):
        _sling(m, w, skin, hue)
    else:
        _lattice(m, w, skin, hue)
    # Break up the sustained horizontal rhythm with a work ladder at
    # one bearing and a cable cabinet on the approach face.
    u = m.moved(-w * 0.5 + 0.592, -1.161)
    for x in (-0.286, 0.286):
        u.box(x, 0.0, 4.623, 0.052, 0.061, 1.998, m.steel)
        u.beam((x, 0.0, 4.097), (x, 0.179, 4.097), 0.059, m.graphite)
        u.beam((x, 0.0, 5.353), (x, 0.192, 5.353), 0.041, m.graphite)
    for j in range(7):
        u.beam((-0.286, 0.0, 3.771 + j * 0.286), (0.286, 0.0, 3.771 + j * 0.286), 0.039, skin, n=7)
    cabinet = m.elevation(w * 0.5 - 0.956, -1.03, 4.715)
    plant.lock(cabinet, 1.006, 1.01, skin, vents=True, tag=hue)
    cabinet.box(0.0, 0.0, -0.014, 0.868, 0.935, 0.086, m.graphite)


def _pipe(m, half, y, z, d, coat, slot, n, offset=0.0):
    # Straight stock with two drawn collars and a central reducer.
    r = 0.5 * d
    a = (-half, y, z)
    b = (half, y, z)
    m.beam(a, b, d, coat, n=n)
    for j in (-1.0, 1.0):
        for k, size in ((0.936, 0.057), (0.441 + offset, 0.131)):
            x = j * k * half
            m.beam((x - size, y, z), (x + size, y, z), d + 0.061, slot, n=n)
            m.beam((x - size * 0.33, y, z), (x + size * 0.33, y, z), d + 0.081, m.graphite, n=n)
    # Exposed seams and axial registration marks, in the rain shadow
    # just below the raised rings.
    for s in (-1.0, 1.0):
        m.beam((-0.318 * half, y + s * r * 0.951, z), (0.328 * half, y + s * r * 0.951, z), 0.047, slot, n=6)


def duct(m, w, skin, hue):
    half = w * 0.5 - 0.149
    m.box(0.0, 0.0, 4.123, w - 0.149, 1.946, 0.134, m.graphite)
    for s in (-1.0, 1.0):
        a = m.moved(s * (w * 0.5 - 0.204))
        a.box(0.0, 0.0, 4.69, 0.354, 2.293, 1.418, m.graphite, cut=0.041)
        a.box(0.0, 0.0, 5.397, 0.38, 2.351, 0.129, skin, cut=0.042)
        a.solid(0.0, 0.0, 4.858, 0.393, 2.324, 1.551)
    _pipe(m, half, -0.386, 4.667, 0.837, skin, m.steel, 24)
    _pipe(m, half, 0.547, 4.467, 0.421, m.graphite, m.bronze, 16, 0.059)
    _pipe(m, half, 0.598, 4.993, 0.289, m.steel, skin, 14, -0.091)
    _pipe(m, half, -0.438, 5.282, 0.232, m.bronze, m.graphite, 12, 0.132)
    # Cowl bridges connect front and rear runs. Observe these from a
    # higher walkway or an arriving ship, as well as from underneath.
    c = max(2, int(w / 2.43))
    pitch = (w - 1.148) / (c - 1)
    for i in range(c):
        x = (i + 0.5 - c * 0.5) * pitch
        g = m.moved(x)
        g.box(0.0, 0.0, 5.499, 0.212, 2.18, 0.132, m.graphite, cut=0.046)
        for s in (-1.0, 1.0):
            g.box(0.0, s * 1.013, 4.891, 0.139, 0.138, 1.433, m.steel, cut=0.027)
            g.box(0.0, s * 1.03, 5.04, 0.195, 0.149, 0.196, skin, cut=0.034)
            g.box(0.0, s * 1.078, 4.607, 0.089, 0.069, 0.412, hue)
        g.box(0.0, 0.0, 5.579, 0.166, 1.847, 0.058, skin)
    # An offset condenser discharges to one of the side chambers. The
    # rear is a separate louvered shroud, not the flat back of the fans.
    x = (0.109 if w in (6, 12) else -0.136) * w
    vent = m.moved(x)
    vent.box(0.0, 0.0, 4.731, 1.996, 1.953, 1.119, m.graphite, cut=0.087)
    plant.cooler(vent.elevation(0.0, -0.956, 4.687), 1.829, 0.912, m.steel, pair=True, tell=hue)
    louvres(vent.moved(y=0.956, yaw=180.0).elevation(z=4.714), 1.841, 0.943, skin, depth=0.133, count=8)
    vent.box(0.0, 0.0, 5.242, 2.09, 2.128, 0.186, skin, cut=0.089)
    vent.box(0.0, 0.0, 5.353, 1.849, 1.801, 0.191, m.graphite, cut=0.111)
    vent.solid(0.0, 0.0, 4.814, 2.014, 2.083, 1.271, cut=0.156)
    # Simplified collision follows the pipe mass, with separate landings
    # over the closed cowl. Do not turn the air underneath into a solid.
    m.solid(0.0, 0.0, 4.467, w - 0.216, 1.621, 0.692)
    m.solid(0.0, -0.387, 4.942, w - 0.226, 0.803, 0.72)
    m.solid(0.0, 0.587, 4.812, w - 0.221, 0.277, 0.617)
    # Bundles loop on the outer surface, leaving the underside clear.
    for k in range(3):
        y = -0.858 - 0.088 * k
        run = cubic(
            (-half + 0.08, y, 5.184),
            (-0.118 * w, y - 0.26, 3.422),
            (0.083 * w, y - 0.147, 4.421),
            (half - 0.106, y, 5.244 - 0.106 * k),
            21,
        )
        m.cable(run, 0.077 - 0.011 * k, m.tire if k != 1 else m.bronze, 7)


def build(model, key):
    # Kit +X is along the pedestrian route. Model X measures the span.
    m = model.moved(yaw=90.0)
    width = int(key[-2:])
    typ = key[:-2]
    tone = {
        6: (m.bronze, m.honey, AMBER),
        8: (m.cobalt, m.arc, COOL),
        10: (m.sage, m.jade, MINT),
        12: (m.red, m.rose, PETAL),
    }
    skin, hue, tint = tone[width]
    if typ == "duct":
        skin = m.graphite if width % 4 == 2 else m.orange
    for side in (-1.0, 1.0):
        pier(m.moved(side=side), width, skin, hue, side > 0.0)
    girder(m, width, skin, hue, tint)
    (bridge if typ == "bridge" else duct)(m, width, skin, hue)
