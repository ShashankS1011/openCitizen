"""The new lintel and lamp brackets span the original freight opening."""

from __future__ import annotations
from .craft import plate, face, span, flood, fan, vent
from .wall import boot


def cheek(f, p, side):
    # Both actual portal edges remain exposed. This returns into the
    # existing 4.4 m cast piers without narrowing the 16.4 m opening.
    boot(f, 3.344, p, 2 if side < 0 else 0)
    plate(f, 0.0, 7.163, 3.391, 7.599, 0.294, -0.12, 0.165, p.casing, 0.058)
    face(
        f,
        [(-1.628, 4.16), (-1.03, 3.776), (-0.183, 3.776), (-0.437, 8.212), (-1.622, 9.976)],
        0.126,
        0.27,
        p.rib,
    )
    f.box(1.257, 7.007, 0.212, 0.453, 6.919, 0.293, p.trim, cut=0.172)
    for k in range(3):
        f.box(0.321 + k * 0.252, 7.309, 0.207, 0.147, 6.243, 0.213, f.graphite, cut=0.061)
    for z in (4.771, 7.21, 9.79):
        f.box(0.167, z, 0.285, 1.859, 0.417, 0.192, f.graphite, cut=0.135)
        f.box(0.246, z, 0.391, 1.346, 0.169, 0.049, p.stripe)
    for k in range(3):
        f.box(-1.154, 5.724 + k * 0.52, 0.277, 0.247, 0.426, 0.081, f.tire, cut=0.073)
        f.box(-1.154, 5.75 + k * 0.52, 0.333, 0.081, 0.316, 0.072, p.light)
    # Side bearings of the lintel's lifting gear.
    f.ring(0.0, 9.061, 0.321, 1.241, 1.241, 0.218, 0.264, p.rib, 24)
    fan(f.moved(0.0, 9.061, 0.366), 1.064, p, thin=True)
    flood(f.moved(0.0, 4.03, 0.21), p, real=True, source="gate", level=7403)


def drive(q, p):
    """The bridge shop gets a deep truss. The cold store uses flanged ducts."""
    if p.variant == "gantry":
        for z in (12.389, 15.238):
            q.box(0.0, z, 0.301, 10.979, 0.367, 0.148, p.casing)
            q.box(0.0, z, 0.371, 10.431, 0.133, 0.073, p.rib)
        points = [(1.763 * i, 15.132 if i % 2 else 12.53) for i in range(-3, 4)]
        for a, b in zip(points, points[1:]):
            span(q, a, b, 0.474, 0.214, 0.36, p.casing, 0.083)
            span(q, a, b, 0.159, 0.341, 0.39, p.trim, 0.05)
        for x, y in points:
            q.drum(x, y, 0.347, 0.238, 0.238, 0.113, p.casing, 8)
            q.drum(x, y, 0.404, 0.119, 0.119, 0.044, p.trim, 6)
        for i in (-3.514, 0.0, 3.514):
            q.box(i, 14.861, 0.306, 1.197, 0.572, 0.132, p.wall, cut=0.069)
            q.box(i, 14.873, 0.363, 0.814, 0.103, 0.084, p.light)
    elif p.variant == "chill":
        plate(q, 0.0, 13.872, 10.713, 2.919, 0.51, 0.171, 0.318, p.casing, 0.066, 2)
        for j in range(3):
            y = 13.627 + 0.419 * j
            q.beam((-5.227, y, 0.328), (5.227, y, 0.328), 0.18, p.trim if j == 1 else p.stripe, n=8)
        for s in (-1.0, 1.0):
            f = q.moved(side=s)
            for x in (1.142, 3.868):
                plate(f, x, 13.988, 0.638, 2.342, 0.229, 0.251, 0.424, p.wall, 0.064)
                f.box(x, 14.382, 0.417, 0.511, 0.317, 0.036, p.rib, cut=0.072)
            span(f, (0.061, 12.764), (4.673, 12.764), 0.359, 0.213, 0.357, p.wall, 0.131)
            f.box(2.983, 12.761, 0.352, 2.213, 0.087, 0.093, p.light)
        q.box(0.0, 14.043, 0.311, 0.682, 2.82, 0.204, p.rib, cut=0.136)
        q.drum(0.0, 14.038, 0.384, 0.619, 0.619, 0.084, p.wall, 14)
        q.drum(0.0, 14.038, 0.422, 0.437, 0.437, 0.021, q.tire, 12)
        q.drum(0.0, 14.038, 0.429, 0.261, 0.261, 0.018, p.trim, 8)
    else:
        vent(q.moved(0.0, 13.948, 0.233), 10.981, 2.616, p, n=7)
        for x in (-4.638, -1.57, 1.57, 4.638):
            q.box(x, 13.882, 0.319, 0.239, 3.621, 0.168, p.trim, cut=0.086)
            for z in (12.407, 15.112):
                q.box(x, z, 0.397, 0.416, 0.169, 0.054, p.casing, cut=0.046)


def crown(q, p):
    # Cover the exterior atlas panel with 74 mm to spare. It remains in the host
    # scene along with its separate interior counterpart.
    plate(q, 0.0, 13.57, 23.972, 5.376, 0.372, -0.104, 0.174, q.graphite, 0.065)
    plate(q, 0.0, 11.499, 22.365, 1.328, 0.318, 0.119, 0.26, p.casing)
    q.box(0.0, 11.313, 0.309, 17.55, 0.399, 0.187, q.tire, cut=0.087)
    for j in range(13):
        q.box(j * 1.247 - 7.482, 11.345, 0.394, 1.029, 0.089, 0.037, p.light, cut=0.018)
    for side in (-1.0, 1.0):
        f = q.moved(side=side)
        face(
            f,
            [
                (5.106, 12.137),
                (7.026, 11.269),
                (11.861, 11.269),
                (11.861, 15.983),
                (6.531, 15.983),
                (5.106, 14.898),
            ],
            0.126,
            0.239,
            p.rib,
        )
        f.box(9.77, 13.412, 0.21, 3.267, 4.49, 0.199, p.wall, cut=0.328)
        for x in (6.397, 7.037):
            f.box(x, 13.441, 0.272, 0.427, 3.192, 0.106, q.graphite, cut=0.135)
            f.box(x, 13.56, 0.322, 0.129, 2.497, 0.052, p.trim)
        span(f, (7.461, 11.927), (7.461, 15.397), 0.236, 0.188, 0.311, p.stripe)
        f.box(9.656, 13.651, 0.291, 2.713, 3.554, 0.167, q.graphite, cut=0.374)
        for i in range(7):
            f.box(9.7, 12.539 + i * 0.373, 0.362, 2.306, 0.163, 0.082, p.casing, cut=0.039)
    plate(q, 0.0, 13.818, 11.49, 3.611, 0.421, 0.134, 0.242, q.tire)
    drive(q, p)
    q.box(0.0, 16.198, 0.123, 23.681, 0.77, 0.498, p.casing, cut=0.231)
    q.box(0.0, 16.315, 0.38, 21.697, 0.119, 0.101, p.trim)


def build(m, p):
    front = m.moved(y=22.9, yaw=180.0)
    for s in (-1.0, 1.0):
        cheek(front.moved(10.351 * s, side=s).elevation(), p, s)
    crown(m.moved(y=23.1, yaw=180.0).elevation(), p)
