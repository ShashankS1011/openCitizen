"""Cantilevers to the wet side and the street. Positive X points away from the span."""

from __future__ import annotations
from math import pi, sin

from ...nightlane.metal import COOL, cubic
from ...waterfront_mesh import rect
from .canopy import outward, sweep, PLATFORM, LOWER
from .inlays import plates, compass


def _shape(x, street):
    if street:
        t = (x - 4.33) / 6.31
        return 3.83 - 1.31 * t + 0.475 * sin(t * pi), 4.95 - 0.52 * t - 0.342 * sin(t * pi)
    t = (x - 4.64) / 12.86
    return 3.61 - 0.716 * sin(t * pi) + 0.292 * t, 4.996 + 0.26 * t - 1.047 * sin(t * pi)


def _soffit(x, f, street):
    w, h = _shape(x, street)
    return w * f, h - 0.427 * f * f


def _panel(m, street):
    x0, x1 = (4.33, 10.64) if street else (4.64, 17.50)
    n = 14 if street else 19

    def field(a, b, low, high, slot, segments=n, solid=False):
        def profile(x):
            y, z = _soffit(x, a, street)
            u, v = _soffit(x, b, street)
            return [(y, z + low), (u, v + low), (u, v + high), (y, z + high)]

        sweep(
            m,
            ((x, profile(x)) for x in (x0 + (x1 - x0) * i / segments for i in range(segments + 1))),
            slot,
            solid,
        )

    for i in range(4):
        a = i * 0.25
        field(a, a + 0.25, 0.0, 0.286, m.hull if i else m.slate)
        if i:
            field(a + 0.014, a + 0.235, -0.037, 0.006, m.cobalt if i == 2 else m.graphite)
            field(a - 0.009, a + 0.009, 0.276, 0.318, m.slate)
    for j in range(2):
        field(j * 0.5, (j + 1) * 0.5, 0.0, 0.286, -1, segments=6, solid=True)
    for a, b, low, high, slot in (
        (0.105, 0.171, -0.121, 0.019, m.graphite),
        (0.123, 0.152, -0.139, -0.117, m.warm),
        (0.288, 0.315, -0.059, -0.032, m.brass),
        (0.344, 0.377, -0.059, -0.032, m.brass),
        (0.401, 0.439, -0.059, -0.032, m.brass),
        (0.675, 0.729, -0.096, 0.0, m.slate),
        (0.902, 0.927, -0.062, -0.032, m.steel),
        (0.776, 0.813, -0.056, -0.035, m.arc),
    ):
        field(a, b, low, high, slot)

    # Vary the roll along the outer chine. A deep fascia returns to the
    # anti-glare strip under the canopy and masks the forward work light.
    def rim(x):
        y, z = _soffit(x, 1.0, street)
        return [
            (y + u, z + v)
            for u, v in (
                (-0.154, -0.047),
                (0.001, -0.089),
                (0.186, 0.048),
                (0.239, 0.193),
                (0.161, 0.384),
                (-0.165, 0.391),
            )
        ]

    sweep(m, ((x, rim(x)) for x in (x0 + (x1 - x0) * i / n for i in range(n + 1))), m.hull)
    for h, t, d, w, k in ((0.177, 0.119, 0.211, 0.044, m.slate), (0.168, 0.035, 0.248, 0.016, m.brass)):

        def seam(x):
            y, z = _soffit(x, 1.0, street)
            return [(y + d + u, z + h + v) for u, v in ((0.0, 0.0), (w, 0.0), (w, t), (0.0, t))]

        sweep(m, ((x, seam(x)) for x in (x0 + (x1 - x0) * i / n for i in range(n + 1))), k)
    for i in range(5 if street else 7):
        x = x0 + 0.126 + (x1 - x0 - 0.252) * i / (4 if street else 6)
        for h, dim, k in ((0.307, 0.075, m.steel), (-0.109, 0.15, m.slate)):
            rings = []
            for j in range(7):
                y, z = _soffit(x, j / 6.0, street)
                rings.append(
                    [
                        (x + p, y, z + h + q)
                        for p, q in (
                            (-0.116, -dim / 2),
                            (-0.116, dim / 2),
                            (0.116, dim / 2),
                            (0.116, -dim / 2),
                        )
                    ]
                )
            m.loft(rings, k)


def _hanger(m, street):
    # The outboard nose is hung from the eave, while a cranked torsion
    # arm carries the street-side cantilever back to the next pier.
    for y in (0.937, 2.603):
        x = 4.83
        start = _soffit(x, y / _shape(x, street)[0], street)[1]
        m.box(x, y, (start + 6.13) * 0.5, 0.376, 0.344, 6.13 - start, m.slate, cut=0.072)
        m.box(x, y, start + 0.389, 0.442, 0.419, 0.079, m.brass, cut=0.092)
        m.beam((x + 0.019, y, 5.696), (x + 1.592, y, _shape(x + 1.592, street)[1]), 0.198, m.hull, 0.29)
    if street:
        path = cubic(
            (4.952, 4.718, 5.82), (5.295, 4.616, 4.8), (6.829, 3.398, 3.631), (9.24, 2.281, 3.874), 12
        )
        m.cable(path, 0.323, m.hull, 10)
        m.cable([(x, y + 0.158, z) for x, y, z in path], 0.072, m.brass)
        for x, y, z in path[3::4]:
            m.drum(x, y, z, 0.198, 0.221, 0.243, m.graphite, 12)
        m.box(9.173, 2.283, 3.911, 0.66, 0.48, 0.364, m.slate, cut=0.125)


def _shoe(m):
    # Flight-line shoe is outside the footprint of the existing illuminated
    # taxi strip. The contact face is flush with the 80 mm terrazzo plate.
    foot = m.moved(12.59, 3.142, PLATFORM)
    foot.taper(
        0.0,
        0.0,
        0.0,
        1.53,
        0.83,
        0.315,
        [(-0.023, 0.052), (0.012, 0.0), (0.137, 0.007), (0.2, 0.062)],
        m.slate,
        n=3,
    )
    foot.taper(
        0.0, 0.0, 0.0, 1.34, 0.722, 0.286, [(0.169, 0.021), (0.268, 0.0), (0.332, 0.012)], m.graphite, n=3
    )
    foot.rim(0.0, 0.0, 0.251, 1.386, 0.758, 0.034, 0.271, 0.063, m.brass, 3)
    foot.solid(0.0, 0.0, 0.152, 1.46, 0.819, 0.322, cut=0.234)
    for side in (-1.0, 1.0):
        q = foot.moved(side=side)
        spine = cubic(
            (0.163, 0.0, 0.284), (0.249, 0.051, 2.627), (0.514, 0.027, 2.73), (2.661, -0.246, 4.009), 15
        )

        def band(w, d, u, coat):
            q.loft([rect(x, y + u, z, w, d, min(w, d) * 0.271, 2) for x, y, z in spine], coat)

        band(0.571, 0.512, 0.0, m.hull)
        band(0.396, 0.093, -0.245, m.cobalt)
        band(0.226, 0.018, -0.298, m.brass)
        band(0.071, 0.029, -0.312, m.arc)
        q.loft([rect(x, y, z, 0.562, 0.55, 0.081, 1) for x, y, z in spine[::3]], -1, True)
        q.drum(0.591, 0.0, 0.203, 0.075, 0.075, 0.126, m.steel, 8)
    # Split arch saddle, guide hoop and two-shade boarding lights.
    for x in (9.948, 15.237):
        end = _soffit(x, 2.899 / _shape(x, False)[0], False)[1]
        bottom = min(end - 0.12, 3.656)
        m.box(x, 2.891, (bottom + end + 0.165) / 2, 0.74, 0.476, end + 0.165 - bottom, m.slate, cut=0.111)
        m.box(x, 2.891, bottom, 0.759, 0.493, 0.08, m.brass, cut=0.113)
    m.beam((10.0, 2.9, 3.804), (15.2, 2.9, 3.804), 0.173, m.graphite, depth=0.184)
    panel = foot.elevation(0.0, -0.228, 1.608)
    panel.plate(0.542, 0.894, 0.178, m.graphite, 0.084)
    panel.moved(z=0.174).plate(0.46, 0.789, 0.034, m.steel, 0.067)
    panel.moved(z=0.203).plate(0.371, 0.612, 0.03, m.black, 0.079)
    for i in range(3):
        panel.box(
            0.0, -0.1 + i * 0.107, 0.235, 0.251, 0.031, 0.014, m.arc if i == 1 else m.slate, cut=0.006
        )
    panel.drum(0.0, -0.227, 0.237, 0.042, 0.042, 0.015, m.jade, 16)
    foot.solid(0.0, -0.316, 1.61, 0.536, 0.289, 0.929, cut=0.065)


def reach(m):
    for side in (-1.0, 1.0):
        q = outward(m, side)
        _panel(q, False)
        _hanger(q, False)
        _shoe(q)
    plates(m, 2.137, 13.879, 5, PLATFORM, True)
    m.fixture("gate", (11.54, 0.0, 3.676), (0.0, 0.0, -1.0), (1.653, 0.286), 3490, 5.9, COOL)
    m.box(11.54, 0.0, 3.856, 1.866, 0.43, 0.224, m.slate, cut=0.082)
    m.box(11.54, 0.0, 3.73, 1.606, 0.297, 0.039, m.white, cut=0.074)


def porch(m):
    plates(m, 2.137, 3.778, 1, PLATFORM, True)
    plates(m, 4.779, 12.411, 4, LOWER, True)
    for side in (-1.0, 1.0):
        q = outward(m, side)
        _panel(q, True)
        _hanger(q, True)


def lamps(m, count):
    """A pilot sees the number of luminous lenses and a distinct approach colour."""
    ink = (m.arc, m.honey, m.jade)[count - 1]
    compass(m, ink)
    q = m.section(17.455, 0.0, 5.265)
    q.taper(
        0.0,
        0.0,
        0.0,
        2.87,
        0.638,
        0.289,
        [(-0.212, 0.051), (-0.128, 0.0), (0.109, 0.018), (0.16, 0.051)],
        m.slate,
        n=4,
    )
    q.moved(z=0.156).plate(2.499, 0.494, 0.078, m.graphite, 0.225, n=5)
    for x in (-0.955, 0.955):
        q.box(x, 0.0, 0.259, 0.301, 0.069, 0.074, ink, cut=0.032)
    for i in range(count):
        lens = q.moved(0.41 * (i - (count - 1) * 0.5), 0.0, 0.218)
        lens.ring(0.0, 0.0, 0.038, 0.183, 0.183, 0.021, 0.076, m.brass, 20)
        lens.drum(0.0, 0.0, 0.041, 0.152, 0.152, 0.085, m.black, 20)
        lens.lathe([(0.067, 0.132), (0.096, 0.122), (0.111, 0.086), (0.121, 0.048)], ink, 20)
    q.solid(0.0, 0.0, 0.052, 2.63, 0.608, 0.418, cut=0.177)
