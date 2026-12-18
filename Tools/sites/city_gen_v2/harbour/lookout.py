"""The watch gallery. Its pitched bridge windows face the lifting line.

The awning shadows the bridge itself. The lift comes up off centre and
the roof instruments are offset to give the two sides different profiles
against the sky. These dry parts of the hoist are permanently closed.
"""

from __future__ import annotations

import numpy as np

from ..waterfront_mesh import rect
from .metal import shell, flank, pin, GRATE
from . import service


GLAZING = ((1.221, -0.217, 12.797, 16.816, 6.337, 1.622), (1.211, -0.688, 14.864, 17.111, 6.776, 1.862))


def lights(m):
    shell(m, GLAZING, m.cobalt, True)
    lower, upper = (np.array(rect(*row)) for row in GLAZING)

    def window(a, b, slot, width=0.111, depth=0.163):
        m.beam(a, b, width, slot, depth=depth)

    for k in range(8):
        pa, pb = lower[k - 1], lower[k]
        qa, qb = upper[k - 1], upper[k]
        count = 5 if k in (2, 6) else 1
        # Frame the recess with separate load bearing jambs at the turns.
        window(pa, qa, m.slate, 0.296, 0.204)
        for j in range(count):
            t, d = j / count, (j + 1) / count
            u = pa * (1.0 - t) + pb * t
            v = qa * (1.0 - t) + qb * t
            a = pa * (1.0 - d) + pb * d
            b = qa * (1.0 - d) + qb * d
            if j:
                window(u, v, m.steel, 0.183, 0.141)
            mid = 0.62 if k in (0, 2, 4, 6) else 0.284
            lhs = u + (v - u) * mid
            rhs = a + (b - a) * mid
            window(0.985 * lhs + 0.015 * rhs, 0.985 * rhs + 0.015 * lhs, m.graphite, 0.097, 0.15)
            if j % 2 or k in (3, 7):
                c = 0.2 * u + 0.8 * v
                r = 0.2 * a + 0.8 * b
                window(0.93 * c + 0.07 * r, 0.86 * r + 0.14 * c, m.lit, 0.073, 0.093)
    m.box(1.221, -0.231, 12.782, 17.012, 6.553, 0.261, m.graphite, cut=1.641)
    m.box(1.211, -0.584, 15.276, 17.751, 7.365, 1.147, m.hull, True, cut=1.743)
    m.box(1.211, -0.641, 14.786, 17.942, 7.387, 0.264, m.graphite, cut=1.734)
    m.box(1.211, -0.662, 15.541, 17.886, 7.476, 0.17, m.bronze, cut=1.719)
    m.box(1.212, -0.686, 15.891, 17.444, 7.16, 0.189, m.slate, cut=1.633)
    # Protective eyebrows on the southwest windows.
    for x in (-2.96, 1.213, 5.332):
        m.box(x, -4.246, 15.176, 4.08, 0.822, 0.51, m.hull, cut=0.204)
        m.box(x, -4.423, 15.136, 3.902, 0.559, 0.209, m.slate, cut=0.089)
        for s in (-0.761, 0.761):
            m.box(x + s, -4.674, 15.136, 1.194, 0.113, 0.114, m.steel, cut=0.054)


def bottom(m):
    m.box(0.0, 0.0, 10.566, 22.271, 4.272, 1.846, m.graphite, True, cut=0.781)
    m.box(0.0, 0.0, 11.211, 22.811, 4.571, 1.344, m.slate, True, cut=0.742)
    shell(
        m,
        [
            (1.211, 0.0, 11.344, 14.328, 4.945, 0.926),
            (1.214, 0.0, 11.939, 15.937, 6.323, 1.427),
            (1.221, -0.217, 12.883, 16.839, 6.324, 1.736),
        ],
        m.hull,
        True,
    )
    m.box(1.216, -0.118, 12.373, 16.523, 6.527, 0.163, m.bronze, cut=1.661)
    # Three service covers and rows of draining slots under the front lip.
    for i, x in enumerate((-2.858, 1.199, 5.256)):
        m.box(x, -2.541, 11.753, 3.914, 1.311, 1.376, m.graphite, cut=0.32)
        m.box(x, -3.074, 11.501, 3.818, 0.523, 0.912, m.slate, cut=0.218)
        m.box(x, -3.304, 11.427, 3.489, 0.244, 0.462, GRATE, cut=0.117)
        for k in range(5):
            m.box(x + (k - 2) * 0.644, -3.412, 11.566, 0.424, 0.207, 0.271, m.steel, cut=0.062)
        m.box(x, -3.326, 11.138, 2.562, 0.267, 0.073, m.lit, cut=0.094)
        m.box(x, 2.384, 11.774, 3.91, 0.927, 0.97, m.slate, cut=0.298)
        m.box(x, 2.664, 11.617, 3.339, 0.652, 0.486, m.graphite, cut=0.187)
        m.box(x, 2.982, 11.67, 2.739, 0.074, 0.119, m.lit, cut=0.032)
    for x in (-7.892, -4.223, -1.746, 1.633, 5.787, 8.126):
        m.box(x, 0.0, 10.249, 0.709, 4.784, 1.527, m.steel, cut=0.222)
        m.box(x, -0.011, 10.188, 0.451, 4.91, 1.116, m.slate, cut=0.161)


def instruments(m):
    p = m.moved(1.892, -1.216, 15.933)
    p.box(0.0, 0.0, 0.495, 4.671, 3.782, 1.423, m.graphite, cut=0.791, solid=True)
    p.box(0.0, 0.0, 1.111, 4.832, 3.921, 0.257, m.slate, cut=0.893)
    p.box(0.0, 0.0, 1.32, 4.167, 3.487, 0.251, m.steel, cut=0.692)
    p.drum(0.0, 0.0, 1.753, 1.678, 1.678, 0.739, m.slate, 16, True)
    p.drum(0.0, 0.0, 2.212, 1.227, 1.227, 0.586, m.tire, 16)
    p.drum(0.0, 0.0, 2.507, 1.316, 1.316, 0.288, m.bronze, 16)
    q = p.moved(yaw=-19.0)
    q.box(0.0, 0.0, 2.997, 1.337, 1.763, 0.819, m.slate, cut=0.283, solid=True)
    for side in flank(q):
        side.box(0.834, 0.0, 3.41, 0.557, 2.143, 1.927, m.graphite, cut=0.257)
        pin(side.section(), 0.0, 3.558, 1.122, 0.655)
        side.box(0.859, -0.003, 4.412, 0.746, 1.526, 0.413, m.steel, cut=0.116)
    # Slender wing receiver sitting on a trunnion.
    q.beam((-4.538, 0.0, 4.786), (4.538, 0.0, 4.786), 0.659, m.hull, depth=0.705, solid=True)
    q.box(0.0, -0.017, 4.643, 9.317, 0.894, 0.321, m.slate, cut=0.153)
    q.box(0.0, -0.033, 4.552, 9.158, 0.965, 0.162, m.bronze, cut=0.055)
    for side in flank(q):
        side.box(4.5, -0.026, 4.882, 0.648, 0.981, 0.858, m.graphite, cut=0.15)
        side.box(4.517, -0.084, 4.951, 0.723, 0.984, 0.172, m.lit, cut=0.049)
    # Far end has ample physical clearance from both rolled ribs.
    p = m.moved(-4.844, 0.041, 15.878)
    p.drum(0.0, 0.0, 0.362, 0.982, 0.982, 0.845, m.graphite, 14, True)
    p.drum(0.0, 0.0, 0.743, 0.577, 0.577, 0.563, m.bronze, 14)
    p.drum(0.0, 0.0, 2.396, 0.317, 0.317, 3.436, m.steel, 10, True)
    p.drum(0.0, 0.0, 4.112, 0.486, 0.486, 0.354, m.slate, 12)
    p.drum(0.0, 0.0, 5.636, 0.176, 0.176, 3.023, m.graphite, 10)
    p.drum(0.0, 0.0, 7.182, 0.267, 0.267, 0.363, m.lit, 10)
    p.drum(0.0, 0.0, 7.354, 0.296, 0.296, 0.139, m.hull, 10)
    for i in (-1.0, 1.0):
        p.box(i * 0.634, 0.0, 3.026, 0.361, 0.415, 3.575, m.hull, cut=0.082)
        for z in (1.55, 3.863):
            p.box(i * 0.377, 0.0, z, 0.572, 0.329, 0.212, m.slate, cut=0.048)


def build(m):
    p = m.moved(y=-8.781)
    bottom(p)
    lights(p)
    instruments(p)
    service.build(m)
