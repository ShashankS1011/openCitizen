"""Rain service and the cable winder. Two four-metre businesses."""

from __future__ import annotations

from math import sin
from random import Random

from . import front, plant
from .metal import COOL, BULB, cubic, louvres, radial, strip


def _drum(q, r, slot, tube, *, dial=False, phase=0.0):
    # A recessed rubber boot and three nested turned lips. The strong
    # diagonal reflected vane reads as the depth of the hatch, not a decal.
    q.lathe(((-0.01, r * 0.958), (0.021, r), (0.054, r), (0.098, r * 0.894)), slot, 28)
    q.ring(0.0, 0.0, 0.088, r * 0.917, r * 0.917, r * 0.117, 0.037, q.steel, 32)
    q.drum(0.0, 0.0, 0.105, r * 0.813, r * 0.813, 0.049, q.tire, 24)
    q.ring(0.0, 0.0, 0.111, r * 0.842, r * 0.842, r * 0.061, 0.036, q.graphite, 28)
    q.ring(0.0, 0.0, 0.123, r * 0.677, r * 0.677, r * 0.123, 0.031, q.cobalt, 24)
    q.ring(0.0, 0.0, 0.103, r * 0.886, r * 0.886, 0.011, 0.014, tube, 32)
    for i in range(3):
        g = q.moved(yaw=120.0 * i + phase)
        a = radial(-27.0, 17.0, r * 0.589, 7, 0.124)
        b = radial(-54.0, -9.0, r * 0.388, 7, 0.169)
        for j in range(7):
            g.face([a[j], a[j + 1], b[j + 1], b[j]], slot)
    q.drum(0.0, 0.0, 0.133, r * 0.19, r * 0.19, 0.012, q.graphite, 14)
    q.ring(0.0, 0.0, 0.138, r * 0.371, r * 0.371, 0.014, 0.021, q.steel, 22)
    for i in range(14):
        g = q.moved(yaw=360.0 * i / 14.0 + 7.0)
        g.box(0.749 * r, 0.0, 0.131, 0.039, 0.011, 0.014, q.steel if i % 3 == 0 else q.graphite)
        g.drum(0.912 * r, 0.0, 0.101, 0.011, 0.011, 0.021, q.tire, 6)
    q.cable(radial(138.0, 214.0, r * 0.936, 10, 0.147), 0.047, q.steel, 8)
    for angle in (138.0, 214.0):
        u = q.moved(yaw=angle)
        u.drum(r * 0.936, 0.0, 0.081, 0.048, 0.048, 0.129, q.graphite, 9)
    q.box(0.957 * r, 0.0, 0.066, 0.145, 0.264, 0.144, q.graphite, cut=0.039)
    q.box(0.964 * r, 0.0, 0.124, 0.096, 0.193, 0.051, q.steel, cut=0.016)
    q.box(0.977 * r, 0.0, 0.153, 0.028, 0.137, 0.029, q.graphite, cut=0.011)
    if dial:
        for s in (-1.0, 1.0):
            q.box(s * r * 0.843, -r * 0.819, 0.013, 0.093, 0.063, 0.034, q.graphite, cut=0.017)
            q.box(s * r * 0.843, -r * 0.819, 0.031, 0.064, 0.031, 0.021, q.white)


def _console(q, w, h, skin, tube, detail=False):
    q.plate(w, h, 0.061, skin, 0.064, n=2)
    q = q.moved(z=0.055)
    q.moved(-0.104 * w).plate(0.491 * w, 0.724 * h, 0.023, q.tire, 0.029)
    for i in range(4):
        g = q.moved(-0.097 * w - 0.048 * i, 0.011, 0.027)
        g.box(0.0, 0.0, 0.0, 0.029, 0.322 * h, 0.016, tube if i < 2 else q.steel)
    q.drum(0.311 * w, 0.0, 0.038, 0.288 * h, 0.288 * h, 0.078, q.tire, 14)
    q.drum(0.311 * w, 0.0, 0.077, 0.248 * h, 0.248 * h, 0.041, q.steel, 14)
    q.box(0.307 * w, 0.086 * h, 0.099, 0.021, 0.206 * h, 0.014, q.graphite)
    if detail:
        for j in (-1.0, 1.0):
            q.drum(-0.422 * w, 0.187 * h * j, 0.019, 0.049, 0.049, 0.033, q.graphite, 12)
            q.drum(-0.422 * w, 0.187 * h * j, 0.04, 0.033, 0.033, 0.014, q.white if j < 0 else tube, 10)


def _washer(g, skin, tube):
    g.box(0.0, 0.549, 1.496, 1.286, 0.791, 2.891, g.graphite, cut=0.076, segments=2)
    g.solid(0.0, 0.476, 1.473, 1.284, 0.941, 2.909, cut=0.045)
    g.box(0.0, 0.499, 0.116, 1.329, 0.817, 0.16, g.tire, cut=0.069)
    g.box(0.0, 0.446, 0.189, 1.329, 0.743, 0.068, g.steel, cut=0.037)
    for i in range(2):
        b = g.elevation(0.0, 0.194, 0.815 + i * 1.356)
        b.plate(1.262, 1.176, 0.126, g.hull, 0.152, 0.012, 4)
        _drum(b.moved(z=0.116), 0.479, skin, tube, dial=i == 0, phase=22 + i * 61.0)
        b.moved(z=0.124).studs(1.106, 1.016, 0.038, g.graphite)
    _console(g.elevation(0.0, 0.082, 1.491), 1.141, 0.212, skin, tube, True)
    for s in (-1.0, 1.0):
        g.box(0.651 * s, 0.547, 1.561, 0.061, 0.674, 2.641, skin, cut=0.021)
        for h in (0.222, 1.439, 2.704):
            b = g.elevation(0.582 * s, 0.147, h)
            b.plate(0.137, 0.074, 0.096, g.steel, 0.022, 0.009, n=1)
            b.drum(0.0, 0.0, 0.094, 0.023, 0.023, 0.031, g.tire, 6)
    louvres(g.elevation(0.0, 0.17, 2.844), 1.168, 0.14, skin, count=3)
    g.box(0.0, 0.53, 2.952, 1.306, 0.817, 0.083, g.steel, cut=0.042)
    for i in range(2):
        x = 0.363 * (1.0 - 2.0 * i)
        g.beam((x, 0.61, 2.962), (x, 0.61, 3.868), 0.276, g.graphite, n=12)
        for h in (3.046, 3.165, 3.629):
            g.drum(x, 0.61, h, 0.154, 0.154, 0.048, g.steel, 12)


def _cloth(q, c, r, slot, phase):
    """Two sloping panels with rolled outward hems, draped over a real hook."""
    q.cable(
        cubic((0.0, 0.0, -0.139), (-0.153, 0.0, -0.018), (-0.027, 0.0, 0.116), (0.044, 0.0, 0.012), 8),
        0.016,
        q.steel,
        5,
    )
    for s in (-1.0, 1.0):
        q.beam((0.0, 0.0, -0.106), (0.246 * s, 0.0, -0.235), 0.021, q.steel, n=6)
    q.beam((-0.226, 0.0, -0.23), (0.226, 0.0, -0.23), 0.02, q.steel)
    depth = 0.162 + 0.503 * r
    strips = []
    for i, z in enumerate((-0.217, -0.292, -0.454, -0.564 - depth * 0.39, -0.579 - depth * 0.39)):
        row = []
        for j in range(9):
            x = (j - 4) * 0.056
            f = sin(j * 1.98 + phase) * 0.027
            y = -0.006 if i == 0 else f * (0.23 + 0.161 * i)
            row.append((x * (1.0 + 0.02 * sin(i * 0.81)), y, z + 0.013 * i * 0.25 * sin(j * 2.141 + phase)))
        strips.append(row)
    for i, (left, right) in enumerate(zip(strips, strips[1:])):
        for j in range(8):
            a = left[j], left[j + 1], right[j + 1], right[j]
            slot0 = q.linen if i == 3 else slot
            q.face(a, slot0)
            # A separate return fold keeps the winding visible on the reverse.
            q.face([(x, y + 0.018, z) for x, y, z in a[::-1]], slot0)
            if i == 0 or i == 3:
                edge = left if i == 0 else right
                p, t = edge[j : j + 2]
                q.face([p, (p[0], p[1] + 0.018, p[2]), (t[0], t[1] + 0.018, t[2]), t], slot0)
        for j in (0, 8):
            p, t = left[j], right[j]
            q.face([p, (p[0], p[1] + 0.018, p[2]), (t[0], t[1] + 0.018, t[2]), t], slot)


def dye(m, skin, hue):
    _washer(m.moved(0.932), skin, hue)
    # A drum machine under repair occupies the inner wall. Keep 1.34 m
    # for the entrance and an extra return to the service bench.
    back = m.moved(y=2.584)
    back.box(0.0, -0.036, 1.789, 3.556, 0.116, 3.517, skin, cut=0.041)
    back.solid(0.0, -0.188, 0.508, 3.453, 0.488, 0.943)
    bench = back.moved(y=-0.568)
    front.counter(bench, 3.457, 0.547, 0.919, m.graphite, ribbed=False, top=m.hull)
    for k in (-1.0, 1.0):
        plant.lock(bench.elevation(k * 0.822, 0.025, 0.527), 1.493, 0.56, m.graphite, vents=k > 0)
    # Open slots with loosely folded laundry. The depth and band placement
    # vary from one delivery to the next.
    q = back.moved(-0.741, -0.083, 1.606)
    front.cubby(q, 1.898, 1.201, m.steel, cols=3, depth=0.41)
    q.solid(0.0, -0.206, 0.0, 1.9, 0.411, 1.2)
    q.box(0.0, -0.536, 0.604, 1.871, 0.296, 0.047, m.graphite, cut=0.013)
    strip(q.moved(y=-0.614, z=0.589).pitched(187.0), "rack", 1.679, m.white, COOL, 666, 2.164)
    rng = Random(462)
    for column in range(3):
        for row in range(2):
            x = (column - 1) * 0.621
            z = (row - 1) * 0.5785 + 0.024
            g = q.moved(x, -0.252, z, yaw=rng.uniform(-3.0, 3.0))
            if column == 2 and row == 0:
                for j in (-1.0, 0.0, 1.0):
                    front.bottle(g.moved(j * 0.147), 0.059, 0.297, skin, hue if j == 0 else m.steel)
                continue
            for i in range(rng.randint(3, 5)):
                folded = g.moved(
                    rng.uniform(-0.035, 0.022),
                    rng.uniform(-0.011, 0.023),
                    0.052 + i * 0.098,
                    yaw=rng.uniform(-4.0, 4.0),
                )
                folded.box(
                    0.0,
                    0.0,
                    0.0,
                    0.49,
                    0.353,
                    0.114,
                    rng.choice((m.linen, m.indigo, m.hull, m.wine)),
                    cut=0.047,
                    segments=2,
                )
                folded.box(0.0, -0.168, -0.018, 0.351, 0.029, 0.024, m.graphite, cut=0.008)
    # The servicing hatch and two supply valves above the worktop.
    lock = back.elevation(0.93, -0.07, 1.667)
    lock.plate(1.166, 1.287, 0.055, m.graphite, 0.097)
    _drum(lock.moved(z=0.046), 0.479, m.steel, hue, phase=66.0)
    louvres(lock.moved(y=0.544, z=0.044), 0.956, 0.107, skin, count=2)
    # A drying rail around the corner with coats on displaced hooks.
    a, b = (-1.221, 2.269, 3.194), (1.263, 2.269, 3.194)
    m.beam(a, b, 0.042, m.steel, n=8)
    for x in (a[0], b[0]):
        m.beam((x, 2.269, 3.189), (x, 2.269, 3.947), 0.036, m.graphite)
    for j in range(4):
        _cloth(
            m.moved(-0.814 + j * 0.512, 2.269, 3.194, yaw=rng.uniform(-18.0, 24.0)),
            0.0,
            rng.random(),
            (m.linen, m.wine, m.indigo, skin)[j],
            j * 0.811,
        )
    # Slatted wall panels beside the entrance. An actual hose connects
    # the coin point to the header, beyond the route shoulder.
    left = m.moved(-1.772, 1.182, 1.674, yaw=90.0).elevation()
    plant.ribs(left, 1.61, 2.954, m.graphite, steps=14, thick=0.092, offset=0.042)
    _console(left.moved(0.0, -0.191, 0.04), 0.652, 0.246, skin, hue)
    m.cable(
        cubic((-1.725, 1.069, 1.587), (-1.42, 1.058, 2.494), (-1.702, 1.46, 2.74), (-1.594, 1.544, 3.79), 12),
        0.049,
        m.tire,
        7,
    )


def _reel(q, r, length, slot, tube):
    q.drum(0.0, 0.0, 0.5 * length, 0.779 * r, 0.779 * r, length, slot, 16)
    for end in (0.0, length):
        q.drum(0.0, 0.0, end, r, r, 0.027, q.graphite, 16)
        q.ring(0.0, 0.0, end, 0.941 * r, 0.941 * r, 0.022, 0.049, q.steel, 16)
    for i in range(7):
        q.drum(0.0, 0.0, length * (i + 0.5) / 7.0, r * 0.827, r * 0.827, length * 0.096, slot, 16)
    q.drum(0.0, 0.0, length + 0.019, 0.334 * r, 0.334 * r, 0.038, q.steel, 10)
    q.drum(0.0, 0.0, length + 0.041, 0.202 * r, 0.202 * r, 0.038, tube, 10)


def _winder(q, skin, hue):
    # Staggered paired reels on a machined yoke.
    q.box(0.0, 0.0, 0.111, 1.09, 0.472, 0.216, skin, cut=0.054)
    q.box(0.0, 0.0, 0.245, 0.937, 0.431, 0.074, q.tire, cut=0.034)
    for s in (-1.0, 1.0):
        p = q.moved(s * 0.317)
        p.box(0.0, 0.149, 0.529, 0.124, 0.094, 0.631, q.steel, cut=0.032)
        p.drum(0.0, 0.0, 0.283, 0.112, 0.112, 0.078, q.tire, 10)
        _reel(p.elevation(0.0, 0.152, 0.723), 0.211, 0.296, q.bronze, hue)
    q.cable(
        cubic(
            (-0.318, -0.034, 0.88),
            (-0.046, -0.081, 1.157),
            (0.019, -0.074, 1.053),
            (0.381, -0.046, 0.861),
            10,
        ),
        0.036,
        q.bronze,
    )
    _console(q.elevation(0.0, -0.223, 0.108), 0.609, 0.139, q.graphite, hue)


def splice(m, skin, hue):
    bench = m.moved(-0.945, 0.151)
    front.counter(bench, 1.399, 0.708, 1.013, skin)
    _winder(bench.moved(0.0, 0.316, 1.008), skin, hue)
    # Cable exits over the fascia. The metal guides sit in the counter
    # jamb and the centre pulley, visible through the working aperture.
    for i in range(3):
        x = -1.542 + i * 0.108
        a = (x, 0.4, 3.723)
        b = (-1.396 + 0.065 * i, 0.477, 1.684)
        m.cable(
            cubic(a, (x + 0.4, 0.471, 2.704), (x - 0.126, 0.483, 2.471), b, 16),
            0.033,
            (m.steel, m.bronze, m.tire)[i],
        )
    # Rack of parts on the rear wall.
    back = m.moved(y=2.562)
    q = back.moved(y=-0.554)
    front.counter(q, 3.482, 0.56, 0.984, m.graphite, ribbed=False)
    for z in (1.028, 1.743, 2.402):
        back.box(0.0, -0.213, z, 3.463, 0.453, 0.058, m.steel, cut=0.027)
    for x in (-1.619, -0.814, 0.791, 1.614):
        back.box(x, -0.024, 1.847, 0.073, 0.094, 1.8, skin)
    for i in range(5):
        for j in range(2):
            g = back.elevation(-1.292 + i * 0.644, -0.012, 1.369 + j * 0.681)
            if (i + j) % 3 == 1:
                g.box(0.0, 0.192, -0.021, 0.082, 0.123, 0.084, m.graphite, cut=0.021)
                plant.spiral(g, 0.239, 0.044, 4, m.tire if i else m.bronze, m.steel)
            else:
                _reel(g, 0.234 - i * 0.014, 0.207, (m.red, m.tire, m.bronze)[(i + j) % 3], hue)
            g.drum(0.0, 0.0, -0.019, 0.061, 0.061, 0.082, m.steel, 8)
    strip(back.moved(-0.893, -0.435, 2.373).pitched(188.0), "rack", 1.346, m.warm, BULB, 486, 2.164)
    g = back.elevation(-0.287, -0.003, 2.971)
    plant.ribs(g, 1.832, 0.613, m.steel, steps=8, offset=0.071)
    _console(g.moved(z=0.07), 0.759, 0.272, skin, hue, True)
    plant.lock(back.elevation(1.014, 0.0, 2.954), 0.617, 0.753, skin, vents=True, tag=m.steel)
    # The last two reels on the counter end are being packed for delivery.
    for i in (0, 1):
        _reel(m.moved(-1.393, 1.313 + 0.407 * i, 0.049), 0.201, 0.481, m.tire if i else m.bronze, m.steel)
    m.solid(-1.4, 1.512, 0.298, 0.418, 0.814, 0.515, cut=0.047)
    right = m.moved(1.764, 1.23, 1.569, yaw=-90.0).elevation()
    right.plate(1.696, 2.836, 0.049, m.graphite)
    for x in (-0.57, 0.0, 0.57):
        plant.lock(right.moved(x, 0.287, 0.043), 0.472, 1.694, skin, vents=True, tag=m.steel)
    for side in (-1.0, 1.0):
        plant.downspout(right.moved(side * 0.476, -1.267, 0.046), 0.902, 0.076, m.bronze)
