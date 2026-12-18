"""Party walls and the walkable roof support the two suspended galleries."""

from .plan import PITCH, FLOOR, ROOF
from .metal import course, button, spoke
from ..harbour.metal import plate


def slab(m):
    # No foundation penetrates the tram room below. A triangular section
    # brings the forty-millimetre threshold all the way down to pavement.
    plate(m.section(), [(0.0, 0.0), (22.0, 0.0), (21.24, FLOOR), (0.76, FLOOR)], -12.0, 12.0, m.deck, True)
    # All sheets bear on the perimeter and on the heads of the inner piers.
    m.box(0.0, 11.0, ROOF - 0.215, 24.0, 22.0, 0.43, m.graphite, True)
    m.box(-11.84, 11.0, 5.032, 0.32, 22.0, 10.064, m.slate, True)
    m.box(11.84, 11.0, 2.596, 0.32, 22.0, 5.192, m.slate, True)
    m.box(11.84, 11.0, 9.561, 0.32, 22.0, 0.985, m.slate, True)
    for y0, y1 in ((0.0, 6.594), (13.406, 22.0)):
        m.box(11.84, 0.5 * (y0 + y1), 7.114, 0.32, y1 - y0, 4.003, m.slate, True)
    for y in (7.337, 12.663):
        m.box(11.756, y, 7.114, 0.164, 1.486, 4.003, m.slate, True)
    # Both face walls are back from the lot edge. All of the marquetry and
    # canopy work returns into those recesses, including the projecting tips.
    for f, w, d, t in ((m, 2.233, 0.975, 0.353), (m.moved(-8.0, 22.0, yaw=180.0), 1.743, 0.245, 0.263)):
        left, right = (-11.725, 11.725) if d > 0.31 else (-19.725, 3.725)
        for a, b in ((left, -w), (w, right)):
            f.box(0.5 * (a + b), d, 1.982, b - a, t, 3.964, m.graphite, True)
        f.box((left + right) * 0.5, d, 6.977, right - left, t, 6.158, m.graphite, True)
    # Blank ends of the undercroft are thick enough to receive recessed
    # service fluting, and are repeated on the upper level only where solid.
    for side in (-1.0, 1.0):
        for x in range(3):
            f = m.moved(x=side * (3.35 + 2.916 * x), y=1.14)
            f.box(0.0, 0.0, 2.213, 1.931, 0.102, 3.863, m.cobalt, cut=0.044)
    for z in (FLOOR, PITCH):
        if z > 1.0:
            m.box(0.0, 1.162, z + 0.132, 23.38, 0.094, 0.264, m.bronze)
        m.box(-11.632, 11.18, z + 0.149, 0.114, 20.864, 0.303, m.graphite)


def figure(q):
    # A dark polished floor with brass voussoirs and isolated inlaid loops.
    # No luminous decal or transparent layer. All inserts finish within 25 mm.
    q.drum(0.0, 0.0, 0.035, 4.383, 4.383, 0.022, q.slip, 64)
    for r, t, slot in (
        (4.71, 0.089, q.bronze),
        (4.562, 0.021, q.brass),
        (4.189, 0.056, q.tire),
        (3.33, 0.024, q.bronze),
        (2.97, 0.018, q.steel),
        (1.96, 0.022, q.brass),
        (1.739, 0.046, q.tire),
        (0.947, 0.029, q.bronze),
    ):
        q.ring(0.0, 0.0, 0.041, r, r, t, 0.017, slot, 64 if r > 2.0 else 40)
    for i in range(16):
        x = i * 22.5
        course(q, 4.039, 4.117, 0.033, 0.017, x + 0.197, x + 21.19, 4, q.graphite)
        course(q, 4.451, 4.517, 0.031, 0.023, x + 0.314, x + 17.52, 4, q.rose if i % 4 == 3 else q.tire)
        p = spoke(q, x, 4.398)
        for j in range(3):
            p.box(-0.081 * j, 0.089, 0.038, 0.027, 0.21 - j * 0.046, 0.034, q.brass)
        if i % 2:
            continue
        # Chased crescents, rotated slightly from their supporting rings.
        a = q.moved(yaw=x + 11.25).moved(x=1.092)
        course(a, 2.291, 2.313, 0.041, 0.015, -37.0, 13.0, 9, q.bronze)
        f = q.moved(yaw=x).moved(x=2.353)
        course(f, 0.563, 0.603, 0.039, 0.014, 21.0, 116.0, 11, q.brass)
        f.box(0.174, -0.039, 0.046, 0.493, 0.026, 0.016, q.bronze)
    q.drum(0.0, 0.0, 0.046, 0.773, 0.773, 0.014, q.graphite, 32)
    for i in range(3):
        p = q.moved(yaw=120.0 * i + 29.0).moved(x=0.394)
        course(p, 0.311, 0.347, 0.049, 0.014, 47.0, 218.0, 15, q.brass)


def pier(f, h):
    # Forged leaf column with a wide foot and a reverse-tapering capital.
    f.taper(
        0.0,
        0.0,
        0.0,
        0.867,
        0.922,
        0.211,
        [(0.0, 0.014), (0.189, 0.0), (0.312, 0.066), (0.52, 0.141)],
        f.graphite,
        n=3,
    )
    f.box(0.0, 0.0, h * 0.5, 0.484, 0.529, h, f.cobalt, cut=0.117, segments=2)
    for sign in (-1.0, 1.0):
        top = f.moved(x=0.227 * sign)
        top.box(0.0, 0.0, h * 0.488, 0.077, 0.227, h * 0.87, f.steel, cut=0.018)
        top.box(0.031 * sign, 0.0, h * 0.49, 0.037, 0.052, h * 0.786, f.brass)
    for z in (0.393, h - 0.581):
        f.box(0.0, 0.0, z, 0.601, 0.616, 0.191, f.bronze, cut=0.122, segments=2)
    top = f.moved(z=h).pitched(180.0)
    top.taper(
        0.0,
        0.0,
        0.0,
        1.052,
        0.972,
        0.19,
        [(0.0, 0.0), (0.113, 0.0), (0.198, 0.051), (0.332, 0.143), (0.543, 0.201)],
        f.graphite,
        n=2,
    )
    for p in (f.elevation(y=-0.251), f.moved(yaw=180.0).elevation(y=-0.251)):
        p.box(0.0, 0.5 * h, 0.0, 0.133, h - 0.874, 0.088, f.tire, cut=0.034)
        p.box(0.0, 0.5 * h, 0.046, 0.052, h - 1.251, 0.021, f.honey, cut=0.015)
        button(p.moved(y=0.487, z=0.044), 0.094, f.steel)
    f.solid(0.0, 0.0, h * 0.5, 0.666, 0.679, h, cut=0.081)


def cornice(p, w, h):
    # An acoustic fabric return behind a pair of bronze slats.
    p.box(0.0, 0.0, h * 0.5, w, 0.137, h, p.indigo, cut=0.046)
    p.box(x=0.0, y=-0.065, z=h - 0.186, w=w, d=0.106, h=0.188, mat=p.tire)
    for j in (-1, 1):
        p.box(0.441 * w * j, -0.093, h * 0.5, 0.072, 0.098, h, p.bronze, cut=0.027)
    p.box(0.0, -0.081, 0.154, w, 0.174, 0.303, p.graphite)


def build(m):
    slab(m)
    figure(m.moved(y=9.431))
    # The rear pair flank the stage. Keep the west return open between the
    # stair landing and the rear entrance. The turn itself takes the stair.
    for x, y, angle in ((-4.65, 4.27, -42.0), (4.55, 4.401, 42.0), (-4.914, 17.71, 0.0), (4.914, 17.71, 0.0)):
        pier(m.moved(x, y, yaw=angle), 4.949)
    for side in (-1.0, 1.0):
        f = m.moved(x=side * 11.675, y=11.0, yaw=-90.0 * side)
        for j in range(10):
            along = (j - 4.5) * 1.982
            for z in (0.0, PITCH):
                if side > 0 and z > 1.0 and -1.0 < along < 3.0:
                    continue
                # The exit is on the right. Its reveals stay free.
                if side > 0 and z > 1.0 and abs((11.0 - along) - 10.0) < 3.0:
                    continue
                cornice(f.moved(x=along, z=z), 1.934, 4.827)
    # Carved panel seam and a suspended trunk just below both edge girders.
    for x in (-11.42, 11.42):
        for level in (0.0, PITCH):
            p = m.moved(x, 11.42, level + 4.558)
            p.box(0.0, 0.0, 0.0, 0.498, 20.414, 0.387, m.graphite, cut=0.041)
            p.box(0.0, 0.0, -0.191, 0.272, 20.367, 0.073, m.bronze)
            for i in range(6):
                p.box(0.0, (i - 2.5) * 3.491, -0.222, 0.154, 2.397, 0.042, m.arc if i % 3 else m.honey)
        p = m.moved(x, 11.42, PITCH + 4.76)
        p.box(0.0, 0.0, 0.0, 0.542, 20.421, 0.286, m.tire, cut=0.062)
