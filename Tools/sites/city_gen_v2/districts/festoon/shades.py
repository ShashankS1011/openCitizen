"""Four hand-sized luminaire families. Recesses and cages are silhouette geometry."""

from __future__ import annotations

from math import cos, sin, tau


def reed(m, light, coat):
    """A translucent-looking ribbed teahouse shade and a wrapped braid."""
    m.lathe(
        [(-0.398, 0.088), (-0.35, 0.153), (-0.293, 0.177), (-0.15, 0.167), (-0.106, 0.13), (-0.052, 0.071)],
        light,
        n=14,
    )
    m.lathe([(-0.106, 0.161), (-0.096, 0.164), (-0.073, 0.111), (-0.038, 0.078), (-0.03, 0.047)], coat, n=14)
    m.ring(0.0, 0.0, -0.101, 0.169, 0.169, 0.013, 0.014, m.brass, 14)
    for i in range(6):
        a = i * tau / 6.0
        wire = [
            (r * cos(a + t), r * sin(a + t), z)
            for t, r, z in (
                (0.0, 0.117, -0.081),
                (0.14, 0.168, -0.15),
                (0.43, 0.178, -0.292),
                (0.53, 0.155, -0.349),
                (0.57, 0.109, -0.393),
            )
        ]
        m.cable(wire, 0.014, m.bronze, 5)
    m.drum(0.0, 0.0, -0.394, 0.11, 0.11, 0.046, coat, 12)
    m.drum(0.0, 0.0, -0.422, 0.074, 0.074, 0.022, m.brass, 10)
    m.ring(0.0, 0.0, -0.357, 0.158, 0.158, 0.017, 0.016, m.bronze, 14)
    m.drum(0.0, 0.0, -0.466, 0.024, 0.024, 0.09, m.brass, 7)
    for i in range(3):
        q = m.moved(yaw=120.0 * i + 21.0)
        q.beam((0.091, 0.0, -0.406), (0.039, 0.0, -0.501), 0.016, coat, n=5)
    m.drum(0.0, 0.0, -0.509, 0.034, 0.034, 0.027, light, 8)


def prism(m, light, coat):
    """Slender cutting-room opal inside a copper frame."""
    m.lathe([(-0.443, 0.046), (-0.315, 0.081), (-0.162, 0.121), (-0.089, 0.091), (-0.047, 0.052)], light, n=8)
    m.lathe([(-0.103, 0.134), (-0.089, 0.13), (-0.053, 0.098), (-0.038, 0.044)], coat, n=12)
    m.ring(0.0, 0.0, -0.214, 0.207, 0.207, 0.034, 0.023, m.brass, 20)
    for i in range(3):
        q = m.moved(yaw=120 * i)
        q.beam((0.091, 0.0, -0.067), (0.191, 0.0, -0.212), 0.026, coat, depth=0.016)
        q.beam((0.191, 0.0, -0.212), (0.056, 0.0, -0.435), 0.026, coat, depth=0.016)
    m.lathe([(-0.496, 0.016), (-0.433, 0.074), (-0.417, 0.074)], m.bronze, n=8)


def cage(m, light, coat):
    """A replaceable arc cell, visor, four bent protection bars and a twist lock."""
    m.lathe([(-0.139, 0.194), (-0.114, 0.194), (-0.092, 0.141), (-0.041, 0.098), (-0.04, 0.043)], coat, n=12)
    m.drum(0.0, 0.0, -0.142, 0.174, 0.174, 0.021, m.tire, 12)
    m.ring(0.0, 0.0, -0.112, 0.192, 0.192, 0.014, 0.021, m.steel, 12)
    m.drum(0.0, 0.0, -0.259, 0.087, 0.087, 0.231, light, 10)
    m.ring(0.0, 0.0, -0.276, 0.131, 0.131, 0.019, 0.02, m.steel, 12)
    m.drum(0.0, 0.0, -0.382, 0.115, 0.115, 0.043, m.graphite, 10)
    m.drum(0.0, 0.0, -0.416, 0.07, 0.07, 0.03, coat, 8)
    m.drum(0.0, 0.0, -0.433, 0.045, 0.045, 0.02, m.steel, 8)
    for i in range(4):
        q = m.moved(yaw=i * 90.0 + 23.0)
        q.cable(
            [(0.134, 0.0, -0.13), (0.121, 0.0, -0.281), (0.105, 0.0, -0.367), (0.083, 0.0, -0.391)],
            0.017,
            m.steel,
            5,
        )
    for i in range(4):
        m.box(0.0, (i - 1.5) * 0.031, -0.053, 0.137, 0.014, 0.067, m.tire)


def coil(m, light, coat):
    """A salvaged beacon folded around a ceramic spine."""
    m.lathe(
        [(-0.426, 0.065), (-0.36, 0.089), (-0.269, 0.064), (-0.116, 0.068), (-0.054, 0.103), (-0.04, 0.054)],
        coat,
        n=10,
    )
    m.drum(0.0, 0.0, -0.232, 0.076, 0.076, 0.205, m.enamel, 10)
    for i in range(3):
        m.drum(0.0, 0.0, -0.227 + (i - 1) * 0.042, 0.079, 0.079, 0.016, m.bronze, 10)
    m.drum(0.0, 0.0, -0.406, 0.071, 0.071, 0.084, light, 10)
    # One continuous tube. Both ends enter the sockets on the spine.
    path = []
    for i in range(33):
        t = i / 32.0
        a = 2.0 * tau * t
        r = 0.077 + 0.113 * (sin(t * tau * 0.5) ** 0.6)
        path.append((r * cos(a), r * sin(a), -0.092 - t * 0.269))
    m.cable(path, 0.039, light, 7)
    for p in (path[0], path[-1]):
        m.drum(*p, 0.039, 0.039, 0.054, m.brass, 8)
    for i in range(3):
        q = m.moved(yaw=120 * i)
        q.beam((0.066, 0.0, -0.407), (0.091, 0.0, -0.064), 0.016, m.steel, n=5)


def bead(m, light, coat):
    """A small socket and screw-in bulb."""
    m.drum(0.0, 0.0, -0.067, 0.053, 0.053, 0.077, coat, 8)
    m.lathe([(-0.207, 0.022), (-0.185, 0.062), (-0.142, 0.069), (-0.088, 0.044)], light, n=10)


MODELS = {"reed": reed, "prism": prism, "cage": cage, "coil": coil, "bead": bead}
