"""Rooftop plant and telescopic weather rack. No footprint overhang."""

from __future__ import annotations

from math import cos, sin, tau
from . import plant
from .catalogue import TOPS
from .metal import cubic, louvres, strip


def _bed(m, w, d):
    m.box(0.0, 0.0, 0.089, w - 0.083, d - 0.042, 0.213, m.graphite, cut=0.083)
    m.solid(0.0, 0.0, 0.137, w - 0.091, d - 0.053, 0.311, cut=0.076)
    for sign in (-1.0, 1.0):
        y = sign * (d * 0.5 - 0.126)
        m.box(0.0, y, 0.213, w - 0.174, 0.203, 0.161, m.steel, cut=0.042)
    for i in range(w):
        x = (i + 0.5 - 0.5 * w) * 0.914
        m.box(x, 0.0, 0.208, 0.196, d - 0.148, 0.176, m.graphite, cut=0.042)
        for sign in (-1.0, 1.0):
            m.drum(x, sign * (d * 0.5 - 0.114), 0.302, 0.043, 0.043, 0.039, m.tire, 6)


def _chimney(m, h, r, skin, marker):
    # Wide pedestal and draw band. Cross-section flares above the
    # refractory liner and again at the rain cowl.
    collar = h - 0.68
    m.lathe(
        (
            (0.141, r * 1.158),
            (0.683, r * 1.158),
            (0.768, r),
            (0.991, r),
            (1.051, 0.858 * r),
            (collar - 0.361, 0.784 * r),
            (collar - 0.274, r),
            (collar, r),
            (collar, 0.681 * r),
            (collar - 0.172, 0.641 * r),
        ),
        skin,
        20,
    )
    m.drum(0.0, 0.0, collar - 0.219, 0.731 * r, 0.731 * r, 0.131, m.tire, 16)
    for z, rad in (
        (0.386, 1.173),
        (0.694, 1.163),
        (0.886, 1.038),
        (1.071, 0.981),
        (0.5 * h, 0.941),
        (collar - 0.241, 1.11),
        (collar - 0.133, 1.11),
    ):
        m.ring(0.0, 0.0, z, r * rad, r * rad, r * 0.211, 0.071, m.graphite, 20)
    m.ring(0.0, 0.0, collar - 0.149, 1.111 * r, 1.111 * r, 0.056, 0.027, marker, 24)
    for i in range(6):
        p = m.moved(yaw=i * 60.0)
        p.box(0.839 * r, 0.0, collar + 0.156, 0.048, 0.048, 0.426, m.graphite)
        p.beam((r * 0.768, 0.0, collar + 0.229), (r * 1.072, 0.0, collar + 0.35), 0.053, m.steel)
        p.beam((r * 0.847, 0.0, 1.057), (r * 0.836, 0.0, collar - 0.246), 0.032, m.steel, n=6)
    m.lathe(
        (
            (collar + 0.319, 1.219 * r),
            (collar + 0.367, 1.277 * r),
            (collar + 0.556, 0.481 * r),
            (collar + 0.613, 0.21 * r),
        ),
        m.graphite,
        20,
    )
    m.drum(0.0, 0.0, collar + 0.621, 0.237 * r, 0.237 * r, 0.08, m.steel, 14)
    m.solid(0.0, 0.0, 0.5 * h, r * 1.85, r * 1.85, h - 0.04, cut=r * 0.458)
    m.solid(0.0, 0.0, collar + 0.476, 2.28 * r, 2.28 * r, 0.258, cut=r * 0.609)


def flue(m, w, d):
    for x, h, r, col, marker in (
        (-0.919, 5.761, 0.378, m.steel, m.honey),
        (0.223, 4.328, 0.292, m.graphite, m.honey),
        (1.271, 3.736, 0.211, m.bronze, m.arc),
    ):
        _chimney(m.moved(x), h, r, col, marker)
    # Ladder, coupling braces and stack stays. Cross ties are anchored
    # to the lower sections, below the flashings on both sides.
    for side in (-1.0, 1.0):
        x = -1.526 + side * 0.226
        m.beam((x, 0.0, 0.232), (x, 0.0, 4.654), 0.042, m.steel, n=7)
    for j in range(14):
        m.beam((-1.781, 0.0, 0.397 + 0.312 * j), (-1.263, 0.0, 0.397 + 0.312 * j), 0.038, m.graphite, n=6)
    for j in range(4):
        m.beam((-1.571, 0.0, 0.396 + 1.27 * j), (-1.136, 0.0, 0.391 + 1.27 * j), 0.061, m.graphite)
    for z in (0.577, 2.4):
        for s in (-1.0, 1.0):
            m.box(0.137, 0.231 * s, z, 2.711, 0.09, 0.108, m.graphite)
    for j in range(3):
        m.cable(
            cubic(
                (-0.863, -0.287, 2.377 + 0.101 * j),
                (-0.797, -0.567, 1.048),
                (0.351, -0.423, 1.018),
                (1.337, -0.159, 1.613 + 0.101 * j),
            ),
            0.046,
            (m.steel, m.tire, m.bronze)[j],
            7,
        )
    m.beam((-0.721, 0.0, 4.684), (0.189, 0.0, 3.181), 0.056, m.tire, n=8)
    m.beam((-0.77, 0.0, 4.548), (1.268, 0.0, 2.149), 0.039, m.tire, n=8)


def cooler(m, w, d):
    # Twin compressors with reversible intake grilles. The taller
    # bearing on one side carries a venturi with an actual open centre.
    m.box(0.0, 0.041, 1.186, 3.712, 0.744, 1.979, m.graphite, cut=0.107, segments=2)
    m.solid(0.0, 0.0, 1.164, 3.812, 1.057, 1.941, cut=0.113)
    for side in (-1.0, 1.0):
        q = m.moved(0.897 * side)
        # Keep the register and its vane tips within the available depth.
        a = q.elevation(y=-0.273, z=1.196)
        a.plate(1.716, 1.684, 0.069, m.sage, 0.126)
        plant.wheel(a.moved(z=0.044), 0.737, m.steel, blades=9, tell=m.jade)
        b = q.moved(y=0.401, yaw=180.0).elevation(z=1.191)
        louvres(b, 1.528, 1.402, m.sage, depth=0.123, count=12, vertical=side < 0)
        for s in (-1.0, 1.0):
            b.box(0.617 * s, 0.0, 0.117, 0.055, 1.559, 0.065, m.steel)
        q.box(0.0, 0.0, 2.191, 1.756, 1.068, 0.149, m.sage, cut=0.104)
    for j in range(4):
        x = (j - 1.5) * 0.781
        m.drum(x, 0.0, 2.42, 0.269, 0.269, 0.357, m.tire, 14)
        for z in (2.331, 2.543):
            m.ring(x, 0.0, z, 0.316, 0.316, 0.072, 0.047, m.steel, 18)
        m.ring(x, 0.0, 2.574, 0.314, 0.314, 0.072, 0.02, m.jade, 18)
        m.solid(x, 0.0, 2.373, 0.572, 0.582, 0.483, cut=0.139)
    m.box(0.0, -0.341, 1.178, 0.163, 0.201, 1.984, m.graphite, cut=0.037)
    strip(m.moved(y=0.411, yaw=180.0).elevation(z=1.88), "test", 0.516, m.jade)


def _dish(q, r, source):
    # A pressed parabolic collector with a split rim. The throat is
    # continuous with the actuator behind it. Neither side is blank.
    def row(radius, h):
        return [(r * radius * cos(t), r * radius * sin(t), r * h) for t in (k * tau / 24 for k in range(24))]

    q.loft(
        [
            row(a, b)
            for a, b in (
                (0.102, -0.079),
                (0.466, 0.011),
                (0.734, 0.196),
                (1.0, 0.443),
                (1.0, 0.503),
                (0.957, 0.501),
                (0.716, 0.257),
                (0.441, 0.091),
                (0.092, 0.0),
            )
        ],
        q.steel,
    )
    q.ring(0.0, 0.0, 0.487 * r, 1.023 * r, 1.023 * r, 0.082 * r, 0.061 * r, q.graphite, 24)
    for j in range(8):
        g = q.moved(yaw=45.0 * j)
        g.beam((0.164 * r, 0.0, -0.079 * r), (0.748 * r, 0.0, 0.211 * r), 0.041, q.graphite)
        if j % 2 == 0:
            g.beam((0.961 * r, 0.0, 0.478 * r), (0.0, 0.0, 0.928 * r), 0.022, q.bronze, n=6)
    q.drum(0.0, 0.0, 0.927 * r, 0.149 * r, 0.149 * r, 0.223 * r, q.graphite, 12)
    q.drum(0.0, 0.0, 1.027 * r, 0.11 * r, 0.11 * r, 0.094 * r, source, 12)
    q.drum(0.0, 0.0, -0.162 * r, 0.194 * r, 0.194 * r, 0.354 * r, q.graphite, 14)


def array(m, w, d):
    # Sensor sweep. A bearing and a counterweight tie the upper array
    # into the walkable load frame rather than hanging clear of it.
    for j in range(3):
        q = m.moved((j - 1) * 1.792, 0.0)
        top = (1.63, 2.436, 1.932)[j]
        q.drum(0.0, 0.0, 0.47, 0.439, 0.439, 0.422, m.graphite, 16)
        q.ring(0.0, 0.0, 0.629, 0.472, 0.472, 0.087, 0.046, m.arc, 20)
        q.drum(0.0, 0.0, 0.483 + 0.5 * (top - 0.459), 0.097, 0.097, top - 0.391, m.steel, 12)
        q.solid(0.0, 0.0, (top + 0.564) * 0.5, 0.366, 0.478, top + 0.014, cut=0.062)
        for s in (-1.0, 1.0):
            q.beam((s * 0.319, 0.0, 0.605), (0.0, 0.0, top - 0.196), 0.078, m.graphite)
        q.drum(0.0, 0.0, top - 0.336, 0.146, 0.146, 0.059, m.bronze, 10)
        q.drum(0.0, 0.0, top, 0.171, 0.171, 0.269, m.graphite, 12)
        p = q.moved(z=top, yaw=(12.0, -9.0, 18.0)[j]).pitched((29.0, 49.0, 34.0)[j])
        _dish(p, (0.638, 0.819, 0.681)[j], m.arc if j == 1 else m.honey)
        q.solid(0.0, -0.119, top + 0.223, 1.218, 1.019, 0.684, cut=0.281)
    for s in (-1.0, 1.0):
        m.box(0.0, s * 0.699, 0.358, 5.797, 0.069, 0.306, m.graphite)
    for j in range(5):
        q = m.moved((j - 2) * 1.093, 0.536, 0.706)
        q.box(0.0, 0.0, 0.0, 1.063, 0.317, 0.821, m.cobalt, cut=0.047)
        q.solid(0.0, 0.0, 0.0, 1.061, 0.437, 0.836)
        louvres(q.moved(y=0.137, yaw=180.0).elevation(), 0.927, 0.602, m.steel, count=6)
        q.cable(
            cubic(
                (-0.336, 0.0, 0.203), (-0.273, -0.393, 0.093), (0.054, -0.461, 0.334), (0.422, -0.138, 0.0)
            ),
            0.048,
            m.bronze,
        )


def build(m, key):
    w, d, h = TOPS[key]
    q = m.moved(y=0.5 * d)
    _bed(q, w, d)
    {"flue": flue, "cooler": cooler, "array": array}[key](q, w, d)
