"""Optical bench and a fully glazed aperture, with the iris open for inspection."""

from __future__ import annotations

from random import Random

from . import front, plant
from ..waterfront_mesh import rect
from .metal import COOL, louvres, radial, strip


def _iris(q, r, light):
    # Front view along the bore. Three rings of turned metal, stepped
    # against each other rather than coplanar. The swept leaves twist
    # toward the centre and leave a clear, circular opening.
    q.ring(0.0, 0.0, -0.024, r, r, 0.071 * r, 0.168, q.steel, 40)
    q.ring(0.0, 0.0, 0.058, 0.947 * r, 0.947 * r, 0.174 * r, 0.057, q.graphite, 40)
    q.ring(0.0, 0.0, 0.086, 0.882 * r, 0.882 * r, 0.055 * r, 0.027, q.bronze, 40)
    q.ring(0.0, 0.0, 0.101, 0.831 * r, 0.831 * r, 0.019 * r, 0.016, light, 40)
    for i in range(12):
        side = q.moved(yaw=30.0 * i)
        edge = radial(-1.0, 33.0, 0.817 * r, 4, 0.048)
        ctr = radial(31.0, 65.0, 0.318 * r, 4, 0.09)
        for k in range(4):
            # Offset the leading edge where the blades overlap.
            a, b, c, d = edge[k], edge[k + 1], ctr[k + 1], ctr[k]
            points = [(x, y, z - 0.038 * (k + s) / 4.0) for (x, y, z), s in zip((a, b, c, d), (0, 1, 1, 0))]
            side.face(points, q.steel if i % 3 else q.bronze)
        side.drum(0.893 * r, 0.0, 0.09, 0.019, 0.019, 0.027, q.tire, 7)
        if i % 3 == 0:
            side.box(0.981 * r, 0.0, 0.037, 0.118 * r, 0.059, 0.071, q.graphite, cut=0.011)
            side.box(0.981 * r, 0.0, 0.076, 0.067 * r, 0.029, 0.011, q.white)
    q.ring(0.0, 0.0, 0.064, 0.33 * r, 0.33 * r, 0.024, 0.077, q.graphite, 32)
    q.ring(0.0, 0.0, 0.1, 0.314 * r, 0.314 * r, 0.013, 0.013, light, 32)
    # Polished field lens behind the iris, separate from the shop glazing.
    q.drum(0.0, 0.0, -0.113, 0.934 * r, 0.934 * r, 0.057, q.tire, 32)
    q.lathe(((-0.107, 0.378 * r), (-0.021, 0.327 * r), (0.024, 0.229 * r), (0.047, 0.124 * r)), q.cobalt, 32)
    q.cable(radial(51.0, 123.0, 0.218 * r, 9, 0.025), 0.011, q.white, 6)
    q.drum(0.0, 0.0, 0.053, 0.057 * r, 0.057 * r, 0.023, light, 16)


def mount(m, skin, hue):
    # Wide, swept display reveals, fluted heel and real transparent pane.
    q = m.moved(-0.986, 0.111, 1.525)
    g = q.elevation()
    g.banding(3.384, 2.991, 0.143, 0.097, skin, 0.437, 5)
    g.moved(z=0.093).banding(3.176, 2.786, 0.033, 0.028, m.steel, 0.337, 4)
    g.moved(z=0.074).banding(3.128, 2.735, 0.029, 0.032, hue, 0.311, 4)
    g.face(rect(0.0, 0.0, -0.028, 3.265, 2.847, 0.331, 5), m.glass)
    g.solid(0.0, 0.0, -0.031, 3.273, 2.857, 0.066)
    for s in (-1.0, 1.0):
        g.box(s * 1.653, 0.0, -0.072, 0.119, 2.961, 0.236, m.graphite, cut=0.034)
        for i in range(9):
            g.box(s * 1.618, (i - 4) * 0.265, 0.099, 0.067, 0.041, 0.039, m.tire, cut=0.009)
    base = m.moved(-0.986, 0.254)
    front.counter(base, 3.372, 1.146, 0.658, m.graphite, ribbed=False, top=skin)
    for j in range(11):
        x = (j - 5) * 0.286
        base.box(x, 0.036, 0.368, 0.197, 0.073, 0.362, m.tire, cut=0.031)
        base.box(x, 0.016, 0.363, 0.089, 0.063, 0.267, m.steel, cut=0.023)
    # A forked axis carries the barrel. The forks bolt into a saddle on
    # the display plinth and two coaxial shafts run through the faces.
    p = m.moved(-1.006, 0.837, 1.64, yaw=4.0)
    p.drum(0.0, 0.0, -0.947, 0.476, 0.476, 0.107, m.steel, 28)
    p.drum(0.0, 0.0, -0.872, 0.416, 0.416, 0.093, m.graphite, 24)
    for s in (-1.0, 1.0):
        a, b = (s * 0.155, 0.026, -0.874), (s * 0.972, 0.0, 0.0)
        p.beam(a, b, 0.099, skin, 0.172)
        p.beam((s * 0.264, 0.0, -0.881), (s * 0.953, 0.0, -0.687), 0.083, m.graphite)
        p.beam((s * 0.947, 0.0, -0.711), (s * 0.947, 0.0, 0.034), 0.093, m.graphite)
        p.beam((s * 0.703, 0.0, 0.0), (s * 1.087, 0.0, 0.0), 0.164, m.steel, n=12)
        p.elevation(s * 0.951, 0.0, 0.0).drum(0.0, 0.0, 0.076, 0.153, 0.153, 0.174, m.bronze, 18)
        p.elevation(s * 0.951, -0.161, 0.0).drum(0.0, 0.0, 0.009, 0.068, 0.068, 0.042, hue, 12)
    _iris(p.elevation().pitched(-7.0), 0.788, hue)
    # Pairs of small optical standards. Different calibrated witness
    # marks and elevations keep the reflections from lining up.
    for s in (-1.0, 1.0):
        g = m.moved(-0.986 + s * 1.321, 0.632, 0.651)
        g.drum(0.0, 0.0, 0.073, 0.191, 0.191, 0.153, m.tire, 16)
        g.drum(0.0, 0.0, 0.374, 0.033, 0.033, 0.489, m.steel, 8)
        for j in range(3):
            d = g.elevation(0.0, 0.0, 0.289 + 0.169 * j)
            d.drum(0.0, 0.0, 0.063, 0.105, 0.105, 0.146, skin, 16)
            d.ring(0.0, 0.0, 0.137, 0.11, 0.11, 0.017, 0.018, m.white if j == 1 else m.steel, 16)
            d.drum(0.0, 0.0, 0.146, 0.057, 0.057, 0.027, m.cobalt, 14)
    # Roll back half the shutter, leaving alternate lath ends exposed.
    for i in range(5):
        m.box(-1.016, 0.239, 2.936 + 0.124 * i, 3.414, 0.129, 0.106, m.graphite, cut=0.026)
        m.box(-1.016, 0.181, 2.956 + 0.124 * i, 3.332, 0.028, 0.041, m.steel, cut=0.007)


def _rack(q, rows, rand):
    front.cubby(q, 1.279, 1.443, q.bronze, rows=rows, cols=2, depth=0.239)
    for col in (-1.0, 1.0):
        for level in range(rows):
            p = q.moved(col * 0.312, -0.144, -0.7 + level * (1.399 / rows))
            for n in range(2):
                g = p.moved((n - 0.5) * 0.256)
                height = rand.uniform(0.168, 0.311)
                g.drum(0.0, 0.0, height * 0.5, 0.096, 0.096, height + 0.011, q.graphite, 10)
                g.drum(0.0, 0.0, height * 0.722, 0.106, 0.106, height * 0.233, q.steel, 10)
                g.drum(0.0, 0.0, height, 0.085, 0.085, 0.072, q.cobalt, 10)


def optic(m, skin, hue):
    mount(m, skin, hue)
    # Bench with a working gap behind the display. Nothing is mirrored
    # into the walkable right aisle.
    q = m.moved(y=2.983)
    front.counter(q, 5.409, 0.624, 0.899, m.graphite, ribbed=False)
    for i in range(6):
        g = q.elevation((i - 2.5) * 0.855, 0.032, 0.513)
        plant.lock(g, 0.787, 0.473, m.graphite, vents=i % 3 == 0, tag=skin)
    back = m.moved(y=3.588)
    rng = Random(823)
    for side in (-1.0, 1.0):
        g = back.moved(side * 1.889, 0.0, 1.785)
        _rack(g, 3, rng)
    g = back.elevation(0.0, 0.0, 1.825)
    g.plate(2.362, 1.762, 0.089, m.graphite, 0.083)
    for i in (-1.0, 1.0):
        u = g.moved(i * 0.579, 0.164, 0.083)
        plant.pressure(u, 0.344, skin)
        for k in range(6):
            u.box((k - 2.5) * 0.119, -0.641, 0.014, 0.087, 0.148, 0.061, m.steel, cut=0.017)
            u.box((k - 2.5) * 0.119, -0.62, 0.047, 0.048, 0.041, 0.016, hue if k % 3 == 0 else m.tire)
    for i in range(2):
        q = back.moved(x=-1.235 + i * 2.433, y=-0.327, z=0.896)
        q.drum(0.0, 0.0, 0.056, 0.17, 0.17, 0.125, skin, 16)
        q.drum(0.0, 0.0, 0.233, 0.028, 0.028, 0.426, m.steel, 10)
        q = q.elevation(0.0, 0.0, 0.407).pitched(-16.0)
        q.ring(0.0, 0.0, 0.094, 0.211, 0.211, 0.037, 0.116, m.bronze, 18)
        q.drum(0.0, 0.0, 0.059, 0.182, 0.182, 0.047, m.cobalt, 18)
        q.drum(0.0, 0.0, 0.094, 0.089, 0.089, 0.039, hue, 16)
    strip(back.moved(0.0, -0.126, 2.96).pitched(180.0), "bench", 1.919, m.white, COOL, 1035, 2.724)
    for side in (-1.0, 1.0):
        back.box(side * 0.803, -0.081, 2.989, 0.095, 0.191, 0.142, m.graphite)
    right = m.moved(2.765, 1.507, 1.706, yaw=-90.0).elevation()
    right.plate(2.691, 3.164, 0.061, m.graphite, 0.126)
    for j in range(8):
        g = right.moved((j - 3.5) * 0.312, 0.0, 0.05)
        g.box(0.0, 0.0, 0.0, 0.081, 2.826, 0.091, skin, cut=0.022)
        g.box(0.0, 0.0, 0.036, 0.041, 0.727 + 0.134 * j, 0.052, hue if j in (1, 5) else m.steel)
    left = m.moved(-2.768, 2.234, 1.629, yaw=90.0).elevation()
    louvres(left, 1.114, 2.531, m.steel, vertical=True, count=17)
