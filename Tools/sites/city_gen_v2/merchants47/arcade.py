"""Window-scale instruments and the open courier depot."""

from __future__ import annotations

from ..nightlane.metal import radial
from .maintenance import braid
from .spanners import test_rack, ticket
from .tenter import carton


def eyepiece(q, r, coat):
    q.lathe(
        [
            (-1.412 * r, 0.71 * r),
            (-0.677 * r, 0.662 * r),
            (-0.528 * r, 0.901 * r),
            (-0.061 * r, 0.988 * r),
            (0.124 * r, r),
        ],
        coat,
        18,
    )
    q.ring(0.0, 0.0, 0.149 * r, r, r, 0.079 * r, 0.291 * r, q.brass, 20)
    q.drum(0.0, 0.0, 0.176 * r, 0.955 * r, 0.955 * r, 0.102 * r, q.tire, 18)
    q.lathe([(0.204 * r, 0.833 * r), (0.273 * r, 0.629 * r), (0.303 * r, 0.323 * r)], q.cobalt, 16)
    q.ring(0.0, 0.0, 0.279 * r, 0.593 * r, 0.593 * r, 0.091 * r, 0.057 * r, q.blue, 16)
    for u, v in ((-0.178, 0.337), (-0.373, 0.147)):
        q.drum(u * r, v * r, 0.297 * r, 0.089 * r, 0.089 * r, 0.033 * r, q.steel, 7)
    for i in range(10):
        a = q.moved(yaw=36 * i)
        a.box(0.933 * r, 0.0, -0.289 * r, 0.183 * r, 0.091 * r, 0.313 * r, q.graphite)


def optics(m):
    """Bronze astronomical survey camera in twin cradles and its inspection
    standards, behind the actual pane at Y=0.139 m."""
    a = m.moved(-1.811, 0.422, 0.657, yaw=6.0)
    a.box(0.0, 0.0, 0.037, 0.674, 0.36, 0.081, m.woodgrain, cut=0.042)
    a.box(0.0, 0.0, 0.086, 0.591, 0.311, 0.028, m.brass, cut=0.013)
    for i in (-1.0, 1.0):
        q = a.moved(x=i * 0.207)
        q.box(0.0, 0.044, 0.184, 0.034, 0.061, 0.241, m.graphite, cut=0.012)
        q.section(0.0, 0.042, 0.312).drum(0.0, 0.0, 0.0, 0.058, 0.058, 0.084, m.brass, 12)
    p = a.moved(0.0, 0.027, 0.314).pitched(13.0)
    p.box(0.0, 0.0, 0.0, 0.374, 0.229, 0.24, m.graphite, cut=0.033, segments=2)
    p.box(0.0, 0.037, 0.0, 0.401, 0.062, 0.211, m.brass, cut=0.017)
    for i in (-1.0, 1.0):
        q = p.elevation(0.084 * i, -0.167, 0.0)
        eyepiece(q, 0.087, m.graphite)
    p.drum(0.0, 0.0, 0.131, 0.064, 0.064, 0.031, m.brass, 13)
    p.drum(0.0, 0.0, 0.158, 0.047, 0.047, 0.029, m.graphite, 11)
    # Magnifying eyepiece on a brass concertina. A thin hanging cable
    # untucks on the side opposite the thermal vent.
    a = m.moved(-0.202, 0.463, 0.654, yaw=-9.0)
    a.box(0.0, 0.0, 0.024, 0.473, 0.336, 0.054, a.graphite, cut=0.023)
    for i in range(4):
        p = a.moved(-0.169 + 0.113 * i, -0.092, 0.049)
        p.drum(0.0, 0.0, 0.043, 0.049, 0.049, 0.1, m.brass, 10)
        p.drum(0.0, 0.0, 0.101, 0.043, 0.043, 0.034, m.tire, 10)
    for i in (-1.0, 1.0):
        b = a.moved(0.148 * i, 0.049, 0.026)
        b.beam((0.0, 0.0, 0.0), (-0.046, 0.017, 0.344), 0.028, m.steel, n=7)
        b.box(-0.046, 0.0, 0.342, 0.071, 0.069, 0.071, m.brass, cut=0.014)
    p = a.elevation(-0.044, 0.059, 0.367).pitched(-19.0)
    eyepiece(p, 0.136, m.graphite)
    a.beam((-0.202, 0.049, 0.367), (0.083, 0.049, 0.367), 0.047, m.brass, n=7)
    # Etched focus marks around the main glass. These surround the
    # display's real aperture and stay well behind the street pane.
    p = m.moved(-1.006, 0.837, 1.64, yaw=4.0).elevation().pitched(-7.0)
    for i in range(3):
        a = p.moved(yaw=120 * i + 11.0)
        a.cable(radial(4.0, 61.0, 0.858, 20, 0.099), 0.025, m.brass, 7)
        for j in range(13):
            t = a.moved(yaw=5.0 + j * 4.623)
            end = 0.911 if j % 4 == 0 else 0.875
            t.beam((0.762, 0.0, 0.097), (end, 0.0, 0.097), 0.014, m.brass if j % 4 else m.hull, n=6)
        for angle in (5.0, 59.0):
            t = a.moved(yaw=angle)
            t.drum(0.806, 0.0, 0.044, 0.027, 0.027, 0.131, m.graphite, 8)
    braid(
        p,
        [
            (-0.873, 0.013, 0.106),
            (-1.169, 0.266, 0.164),
            (-1.247, 0.238, 0.041),
            (-1.331, 0.621, 0.026),
            (-1.489, 0.879, 0.027),
            (-1.182, 1.011, 0.294),
            (-1.171, 1.307, 0.571),
        ],
        0.024,
        m.graphite,
        n=8,
    )
    p.drum(-1.171, 1.296, 0.534, 0.039, 0.039, 0.147, m.brass, 8)


def mail(m):
    """The depot's load is halfway through sorting. The lane between the
    two skids and both 2.20 m exits remain unaltered."""
    p = m.moved(2.49, 0.613, 0.281)
    p.box(0.0, 0.0, 0.076, 1.704, 0.461, 0.116, m.timber, cut=0.026)
    for x in (-0.711, 0.0, 0.724):
        p.box(x, 0.0, 0.032, 0.241, 0.421, 0.081, m.woodgrain, cut=0.023)
    # Single sealed cargo, a loosely landed box and an open inventory pack.
    for i, (x, w, h, mat, phi) in enumerate(
        (
            (-0.526, 0.551, 0.467, m.hide, -4.0),
            (0.037, 0.478, 0.251, m.indigo, 7.0),
            (0.544, 0.376, 0.454, m.woodgrain, -3.0),
        )
    ):
        q = p.moved(x, 0.007, 0.129, yaw=phi)
        carton(q, w, 0.328, h, mat)
        if i == 1:
            carton(q.moved(0.016, 0.031, h - 0.001, yaw=-24.0), 0.316, 0.247, 0.28, m.timber)
        if i == 2:
            ticket(q.moved(0.024, -0.017, h - 0.001, yaw=13.0), q.red)
    p = m.moved(-2.92, 0.114, 0.184)
    p.box(0.0, 0.139, 0.0, 1.133, 0.593, 0.061, m.woodgrain, cut=0.021)
    for x in (-0.367, 0.414):
        p.beam((x, 0.34, -0.119), (x, -0.081, -0.018), 0.061, m.graphite, n=6)
    test_rack(p.moved(0.241, 0.029, 0.028, yaw=-16.0))
    carton(p.moved(-0.236, 0.031, 0.029, yaw=9.0), 0.419, 0.321, 0.463, m.indigo)
    a = p.moved(-0.236, 0.031, 0.487, yaw=-14.0)
    a.box(0.0, 0.0, 0.048, 0.391, 0.258, 0.116, m.hide, cut=0.038)
    a.box(-0.106, 0.0, 0.061, 0.03, 0.274, 0.107, m.woodgrain, cut=0.012)
    # Slung mail straps remain on the steel upright rather than draping
    # across the access path or the service light above.
    p = m.elevation(1.508, 0.288, 1.694)
    p.box(-0.097, 0.0, -0.041, 0.074, 0.074, 0.223, p.brass, cut=0.017)
    for j in range(3):
        a = p.moved(y=-0.332 - 0.067 * j, z=0.016 * j, yaw=(-6, 12, 3)[j])
        a.cable(
            radial(15.0, 375.0, 0.109, 24, ry=0.362 + 0.073 * j),
            0.031,
            m.graphite if j != 2 else m.hide,
            6,
            False,
        )
        a.box(0.109, 0.0, 0.0, 0.053, 0.081, 0.047, p.brass, cut=0.011)
    p.beam((-0.121, 0.0, 0.041), (0.053, 0.039, 0.041), 0.05, p.brass, n=7)
