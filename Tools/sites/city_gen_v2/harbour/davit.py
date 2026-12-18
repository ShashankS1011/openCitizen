"""Old west cable recovery berth.

A pair of press-bent ribs carries the sheaves out over the water. The
return line can be followed all the way from the coiled drum through
the head to a closed snatch block. Everything is fixed at rest.
"""

from __future__ import annotations

import numpy as np

from .metal import bend, pin, flank, shell, plate, CONCRETE, GRATE


def shoe(m):
    # The front of the socket is wider than its root. Retain daylight
    # between the columns and the old shop walls on the opposite side.
    shell(
        m,
        [
            (0.0, -2.69, -14.92, 6.642, 5.166, 0.63),
            (0.0, -2.859, -4.227, 6.933, 5.435, 0.77),
            (0.0, -2.887, -1.681, 7.433, 5.64, 0.97),
            (0.0, -2.826, -0.49, 7.462, 5.706, 1.118),
            (0.0, -2.787, 0.057, 7.141, 5.402, 0.871),
        ],
        CONCRETE,
        True,
    )
    m.box(0, -2.909, -0.356, 7.529, 5.883, 0.443, m.slate, cut=1.15)
    m.box(0, -2.952, -0.403, 7.54, 5.922, 0.098, m.brass, cut=1.16)
    m.box(0, -2.944, 0.019, 7.216, 5.636, 0.193, m.graphite, cut=1.09)
    m.box(0.0, -2.901, 0.109, 7.032, 5.472, 0.121, GRATE, cut=1.04)
    m.box(0.0, -5.698, -1.061, 4.097, 0.473, 0.987, m.slate, cut=0.192)
    m.box(0.0, -5.928, -1.068, 3.827, 0.348, 0.617, m.graphite, cut=0.147)
    m.box(0.0, -6.097, -1.169, 3.439, 0.094, 0.073, m.lit)
    for k in range(9):
        x = (k - 4) * 0.376
        m.box(x, -6.116, -0.976, 0.312, 0.087, 0.171, m.steel, cut=0.031)
    for z0 in (-1.638, -4.118):
        m.box(0.0, -2.643, z0, 7.452, 5.643, 0.21, m.graphite, cut=0.926)
    for side in flank(m):
        p = side.moved(2.517, -4.919)
        p.drum(0, 0, -5.066, 0.729, 0.729, 10.317, m.slate, n=12, solid=True)
        p.drum(0.0, 0.0, 0.146, 0.617, 0.617, 0.348, m.bronze, n=12)
        p.drum(0.0, 0.0, 0.477, 0.456, 0.456, 0.385, m.graphite, n=12)
        p.box(0.0, 0.0, 0.703, 1.372, 0.333, 0.189, m.steel, cut=0.058)
        p.drum(0, 0, 0.721, 0.343, 0.343, 0.282, m.bronze, n=12)
        for h in (-1.17, -2.11, -3.05, -3.99, -4.93):
            p.drum(0.0, 0.0, h, 0.937, 0.937, 0.723, m.tire, n=12)
            p.drum(0.0, 0.0, h + 0.347, 0.918, 0.918, 0.109, m.steel, n=12)
        f = side.moved(3.329, -2.118)
        f.box(0.0, 0.0, 0.292, 0.359, 1.995, 0.433, m.slate, cut=0.078)
        for k in (-0.714, 0.731):
            f.box(0.0, k, 0.762, 0.124, 0.121, 0.923, m.steel, cut=0.027)
            f.box(0.0, k, 1.232, 0.214, 0.246, 0.134, m.graphite, cut=0.045)
        for h in (0.71, 1.309):
            f.beam((0.0, -0.861, h), (0.0, 0.846, h), 0.111, m.brass, n=8)


def collar(m):
    # Bolted revolving bed, the outer race, and the canted cable chutes.
    for z, r, h, slot in [
        (0.305, 2.412, 0.349, m.graphite),
        (0.472, 2.322, 0.173, m.steel),
        (0.571, 2.339, 0.103, m.bronze),
        (0.78, 2.049, 0.361, m.slate),
        (0.902, 1.991, 0.238, m.graphite),
    ]:
        m.drum(0.0, 0.0, z, r, r, h, slot, n=28)
    m.drum(0.0, 0.0, 0.587, 2.174, 2.174, 0.874, -1, n=14, solid=True)
    for i in range(22):
        q = m.moved(yaw=i * 360 / 22.0)
        q.drum(2.17, 0.0, 0.658, 0.096, 0.096, 0.139, m.steel, n=6)
    for side in flank(m):
        shell(
            side,
            [
                (0.941, -0.036, 0.914, 1.471, 2.538, 0.283),
                (1.14, 0.094, 1.254, 1.131, 2.212, 0.211),
                (1.179, 0.24, 1.603, 0.85, 1.642, 0.116),
                (1.178, 0.702, 3.468, 0.754, 0.882, 0.111),
            ],
            m.graphite,
            True,
        )
        side.box(1.248, -0.034, 1.226, 0.983, 2.389, 0.271, m.bronze, cut=0.104)
        panel = side.section()
        plate(panel, [(-0.779, 1.332), (0.573, 1.366), (1.106, 2.911), (0.507, 3.273)], 1.412, 1.653, m.hull)
        for j in range(5):
            panel.box(-0.276 + j * 0.162, 1.652, 1.671, 0.073, 0.283, 0.079, m.slate, cut=0.024)


# Axis Y, elevation, distance from centreplane, fabrication width and depth.
SPINE = np.asarray(
    (
        (0.064, 0.943, 1.071, 0.64, 0.868),
        (0.431, 1.744, 1.084, 0.727, 0.931),
        (1.033, 3.135, 1.115, 0.838, 1.084),
        (1.227, 4.846, 1.003, 0.756, 1.023),
        (0.989, 6.529, 0.972, 0.693, 0.966),
        (0.234, 8.244, 0.898, 0.673, 0.89),
        (-0.944, 9.613, 0.762, 0.62, 0.834),
        (-2.415, 10.518, 0.646, 0.594, 0.712),
        (-4.245, 10.846, 0.561, 0.536, 0.681),
        (-6.277, 10.616, 0.527, 0.511, 0.586),
        (-8.171, 9.993, 0.459, 0.473, 0.557),
        (-10.078, 8.941, 0.428, 0.492, 0.544),
        (-11.264, 7.926, 0.431, 0.491, 0.741),
    )
)


def jib(m):
    """Dark structural section with two discrete enamel fairings and a bronze heel."""
    p = SPINE[:, (2, 0, 1)]
    width, depth = SPINE[:, 3:].T
    bend(m, p, width, depth, m.graphite, cut=0.104)
    bend(m, p, width * 0.99, depth * 0.99, -1, solid=True)
    for k, (i, j) in enumerate(((1, 5), (5, 9), (9, 12))):
        seats = p[i : j + 1].copy()
        seats[0] += 0.018 * (seats[1] - seats[0])
        seats[-1] += 0.018 * (seats[-2] - seats[-1])
        w, d = width[i : j + 1], depth[i : j + 1]
        seats[:, 0] += w * 0.513
        bend(m, seats, w * 0.293, d * 0.806, m.hull, cut=0.052)
        seats[:, 0] += w * 0.148
        bend(m, seats, w * 0.097, d * 0.216, m.slate)
        if k == 2:
            seats[:, 0] += w * 0.056
            seats[0] += 0.017 * (seats[1] - seats[0])
            seats[-1] += 0.017 * (seats[-2] - seats[-1])
            bend(m, seats, w * 0.041, d * 0.102, m.lit)
    liner = p[3:12].copy()
    liner[:, 0] -= width[3:12] * 0.429
    bend(m, liner, width[3:12] * 0.314, depth[3:12] * 0.782, m.bronze, cut=0.045)
    for k in (4, 6, 8, 10):
        y, z, x, w, d = SPINE[k]
        pin(m.section(), y, z, x + 0.692 * w, 0.123)
    # Chord underneath the upper arch. The light describes its curvature.
    edge = np.array(
        [
            (1.148, 0.341, 1.18),
            (1.106, -0.377, 3.917),
            (0.911, -1.133, 6.476),
            (0.693, -2.297, 8.093),
            (0.581, -3.946, 9.179),
            (0.50, -5.94, 9.874),
            (0.449, -8.263, 9.932),
        ]
    )
    bend(m, edge, 0.313, 0.417, m.slate, cut=0.064)
    bend(m, edge, 0.308, 0.401, -1, solid=True)
    fascia = edge.copy()
    fascia[:, 0] += 0.149
    bend(m, fascia, 0.121, 0.137, m.brass, cut=0.026)
    for i, j in ((2, 4), (3, 5), (4, 6), (5, 8)):
        m.beam(edge[i], p[j], 0.20, m.steel, depth=0.26)
    # Pivoted hydraulic lift cylinders. Upper polished rod, lower body
    # with a seal and two separate bearing caps.
    a = np.array((1.437, -0.439, 1.489))
    b = np.array((1.204, -2.216, 8.053))
    m.beam(a + 0.001 * (b - a), b, 0.173, m.steel, n=12)
    m.beam(a, a + 0.51 * (b - a), 0.308, m.bronze, n=12)
    m.beam(a + 0.488 * (b - a), a + 0.534 * (b - a), 0.337, m.graphite, n=12)
    for x, y, z in (a, b):
        m.beam((0.688, y, z), (x + 0.21, y, z), 0.344, m.graphite, n=12)
        pin(m.section(), y, z, x + 0.24, 0.224)


def sheave(m, y, z, r, half, cap):
    axis = m.section()
    axis.drum(y, z, 0.0, r * 0.65, r * 0.65, 2.0 * half, m.graphite, n=16, solid=True)
    for sign in (-1.0, 1.0):
        d = sign * (half + 0.06)
        axis.drum(y, z, d, r, r, 0.18, m.slate, n=20)
        axis.drum(y, z, d + sign * 0.094, r * 0.882, r * 0.882, 0.114, m.bronze, n=20)
    for side in flank(m):
        pin(side.section(), y, z, half + 0.185, cap)


def drum(m):
    m.section().drum(0.944, 3.316, 0.0, 0.719, 0.719, 3.228, m.steel, n=24)
    for i in range(14):
        m.section().drum(0.944, 3.316, -0.717 + i * 0.107, 0.772, 0.772, 0.094, m.tire, n=20)
    for side in flank(m):
        axis = side.section()
        axis.drum(0.944, 3.316, 1.677, 1.077, 1.077, 0.552, m.slate, n=24)
        axis.drum(0.944, 3.316, 1.927, 0.91, 0.91, 0.216, m.graphite, n=24)
        axis.ring(0.944, 3.316, 2.026, 0.741, 0.741, 0.156, 0.176, m.hull, 22)
        axis.ring(0.944, 3.316, 2.08, 0.546, 0.546, 0.041, 0.149, m.brass, 22)
        pin(axis, 0.944, 3.316, 2.067, 0.408)
        for i in range(9):
            disc = axis.moved(0.944, 3.316, 2.11, 40.0 * i)
            disc.drum(0.0, 0.651, 0.0, 0.039, 0.039, 0.087, m.graphite, n=6)


def line(m):
    # Fan the live line through a saddle above the drum and return from
    # the lower block to a proper trunnion on the opposite cheek.
    centre = -11.239
    sheave(m, -2.456, 10.608, 0.592, 0.781, 0.354)
    sheave(m, centre, 7.926, 0.629, 0.586, 0.327)
    sheave(m, centre, 3.916, 0.381, 0.332, 0.174)
    p = [
        (0.0, 0.512, 3.897),
        (0.0, -2.032, 10.721),
        (0.0, -2.265, 10.976),
        (0.0, -2.619, 11.008),
        (0.0, centre - 0.262, 8.313),
        (0.0, centre - 0.437, 8.014),
        (0.0, centre - 0.385, 7.642),
        (0.0, centre - 0.235, 3.90),
        (0.0, centre - 0.121, 3.744),
        (0.0, centre + 0.131, 3.711),
        (0.0, centre + 0.236, 3.965),
        (0.0, centre + 0.356, 7.832),
    ]
    bend(m, p, 0.089, 0.089, m.tire, sides=7)
    for i in (-1.0, 1.0):
        m.box(0.0, centre + 0.29 * i, 6.865, 0.159, 0.149, 0.251, m.steel, cut=0.039)
    m.box(0.0, centre, 3.411, 0.552, 0.569, 0.726, m.slate, cut=0.119)
    m.box(0.0, centre, 3.411, 0.664, 0.677, 0.217, m.bronze, cut=0.126)
    m.box(0.0, centre, 3.378, 0.684, 0.688, 0.058, m.lit, cut=0.146)
    # Closed capture eye with twin cheek plates, no swinging hook.
    m.section().ring(centre, 2.721, 0.0, 0.557, 0.536, 0.166, 0.232, m.steel, 18)
    m.box(0.0, centre, 3.309, 0.541, 0.611, 1.572, -1, True)
    for i in (-1.0, 1.0):
        m.box(0.0, centre + 0.296 * i, 5.886, 0.084, 0.098, 4.09, -1, True)


def build(m):
    shoe(m)
    p = m.moved(0.0, -3.17, 0.012, -8.6)
    collar(p)
    for side in flank(p):
        jib(side)
    # Inspection strip on the lower chord. Keep clear of the lead wire.
    p.box(0.0, -5.209, 9.536, 1.369, 0.421, 0.378, m.graphite, cut=0.109)
    p.box(0.0, -5.209, 9.38, 1.053, 0.438, 0.17, m.steel, cut=0.051)
    p.box(0.0, -5.181, 9.287, 0.879, 0.241, 0.094, m.lit, cut=0.036)
    line(p)
    drum(p)
