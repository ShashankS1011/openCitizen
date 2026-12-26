"""Low ceramic castings. The frame coordinates describe parallel waterlines.

Counterclockwise surface rings turn inward from the outer wall. The
simulation uses the actual liquid level and a separate raised coping.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sin, cos, tau


@dataclass(frozen=True)
class Vessel:
    x: float
    y: float
    a: float
    b: float
    facet: float = 0.165
    offset: float = 0.0

    def at(self, t, d, z):
        u, v = cos(t), sin(t)
        return (
            self.x + (self.a - d) * u * (1.0 + self.facet * v * v),
            self.y + (self.b - d) * v * (1.0 + self.facet * u * u) + self.offset * u,
            z,
        )

    def ring(self, d, z, n):
        return [self.at(tau * i / n, d, z) for i in range(n)]

    def form(self, m, profile, n=52, solid=False):
        last = None
        for d, z, coat in profile:
            rim = self.ring(d, z, n)
            if last is None:
                m.face(rim[::-1], coat, solid)
            else:
                m.band(last, rim, coat, solid)
            last = rim
        m.face(last, coat, solid)

    def strip(self, m, a, b, profile, n, coat):
        """A segment of the surface with a real return at both ends."""
        # X runs radially inward, Y vertically upwards and Z along the arc.
        m.loft([[self.at(a + (b - a) * j / n, d, z) for d, z in profile] for j in range(n + 1)], coat)

    def line(self, m, near, far, low, high, n, coat):
        # Complete unbroken rolled lip.
        rings = [self.ring(d, z, n) for d, z in ((near, low), (near, high), (far, high), (far, low))]
        m.loft(rings + rings[:1], coat, caps=False)


def water(m, vessel, coat, depth, z, n, eye, radius):
    """Keep most of the basin still. One small return vent breaks the surface.

    The wavelet rings are continuous surface slopes, without translucent
    second faces, floating contour lines, or a suspended waterfall.
    """
    x, y = eye
    last = vessel.ring(depth - 0.006, z, n)
    for distance, mm in (
        (1.0, 0.0),
        (0.879, 0.7),
        (0.814, -0.7),
        (0.755, 0.0),
        (0.637, 0.25),
        (0.565, 1.42),
        (0.518, -1.43),
        (0.434, 0.41),
        (0.329, 2.15),
        (0.269, -2.3),
        (0.183, 0.0),
        (0.138, 1.8),
    ):
        r = distance * radius
        if r < 0.106:
            break
        rim = [(x + r * cos(tau * i / n), y + r * sin(tau * i / n), z + 0.001 * mm) for i in range(n)]
        m.band(last, rim, coat)
        last = rim
    # End inside the actual feed nozzle. This avoids a very thin polygon
    # fan under the brass plug and leaves the sheet physically connected.
    rim = [(x + 0.079 * cos(tau * i / n), y + 0.079 * sin(tau * i / n), z + 0.001) for i in range(n)]
    m.band(last, rim, coat)
    # The feed is part of the recirculation line, sitting on the basin floor.
    b = m.moved(x, y, z)
    b.drum(0.0, 0.0, -0.032, 0.088, 0.088, 0.071, b.graphite, 20)
    b.ring(0.0, 0.0, 0.004, 0.084, 0.084, 0.023, 0.018, b.bronze, 20)
    b.drum(0.0, 0.0, 0.004, 0.043, 0.043, 0.009, b.jade, 13)


def _junctions(m, v, finish, marker, n):
    """Compressible joints and short service tracks along the outer wall."""
    for k in (0, 2, 4, 7, 10, 12, 14, 17, 20, 22):
        t = tau * k / n
        for a in (t, t + tau * 0.5):
            v.strip(
                m,
                a - 0.008,
                a + 0.008,
                [(-0.024, 0.229), (0.045, 0.229), (0.045, 0.434), (-0.024, 0.434)],
                2,
                m.slip,
            )
    for k in (0, 16, 32, 48):
        t = k * tau / n
        # Align the root and end exactly with vertices of the ceramic wall.
        a, b = t - 3.0 * tau / n, t + 3.0 * tau / n
        v.strip(m, a, b, [(-0.040, 0.221), (0.051, 0.221), (0.051, 0.381), (-0.04, 0.381)], 6, m.tire)
        v.strip(
            m,
            a + 0.008,
            b - 0.008,
            [(-0.051, 0.292), (-0.029, 0.292), (-0.029, 0.342), (-0.051, 0.342)],
            6,
            finish,
        )
        v.strip(
            m,
            a + 0.018,
            a + tau / n,
            [(-0.056, 0.299), (-0.044, 0.299), (-0.044, 0.331), (-0.056, 0.331)],
            1,
            marker,
        )


def mirror(m, wet, style):
    bank = style == "wake"
    b = (
        Vessel(0.0, 1.034, 5.41, 2.419, 0.206, -0.066)
        if bank
        else Vessel(0.0, 1.084, 5.284, 2.355, 0.353, 0.162)
    )
    coat = m.enamel if bank else m.stone
    metal = m.bronze if bank else m.steel
    line = m.warm if bank else m.jade
    n = 64
    b.form(
        m,
        [
            (0.125, -0.018, m.graphite),
            (0.122, 0.079, m.tire),
            (0.089, 0.129, m.bronze),
            (0.089, 0.152, m.graphite),
            (0.024, 0.199, m.slip),
            (0.0, 0.362, m.slip),
            (0.009, 0.419, metal),
            (0.033, 0.441, metal),
            (0.035, 0.498, m.tire),
            (0.0, 0.527, coat),
            (0.0, 0.574, coat),
            (0.024, 0.597, coat),
            (0.181, 0.597, coat),
            (0.204, 0.597, metal),
            (0.241, 0.588, coat),
            (0.253, 0.554, m.graphite),
            (0.254, 0.452, m.slip),
        ],
        n,
    )
    b.line(m, 0.027, 0.049, 0.466, 0.481, n, line)
    water(m, b, wet, 0.254, 0.514, n, (0.273, -0.225), 0.593)
    _junctions(m, b, metal, line, n)
    b.form(
        m,
        [
            (0.12, -0.018, -1),
            (0.11, 0.13, -1),
            (0.005, 0.212, -1),
            (0.005, 0.589, -1),
            (0.243, 0.589, -1),
            (0.26, 0.514, -1),
        ],
        32,
        True,
    )
