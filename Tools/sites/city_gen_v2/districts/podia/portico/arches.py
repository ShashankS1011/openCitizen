"""Split piers, steel arches and insulated portal details at street scale."""

from __future__ import annotations

import math
from ....waterfront_mesh import rect
from ...crowns.saddle import ALLOY, DARK, INK, IRON, SLATE, SPAR
from ..aspire.arcade import bow
from . import plaza


def style(s):
    if s.name in ("laguna", "solarium", "consulate"):
        return "grove"
    if s.name in ("gatehouse", "mistral", "confluence"):
        return "truss"
    return "drum"


def pier(m, s, weight=1.0):
    kind = style(s)
    b = weight
    m.box(
        0.0, 0.0, 0.336, 1.183 * b, 1.215 * b, 0.443, IRON, True, cut=0.31, segments=3
    )
    m.box(0.0, 0.0, 0.493, 1.21 * b, 1.248 * b, 0.112, s.trim, cut=0.292, segments=3)
    if kind == "drum":
        q = m.moved(z=0.526)
        q.lathe(
            [
                (0.0, 0.557 * b),
                (0.238, 0.556 * b),
                (0.487, 0.445 * b),
                (2.34, 0.382 * b),
                (4.56, 0.387 * b),
                (5.623, 0.498 * b),
                (6.157, 0.823 * b),
                (6.794, 1.082 * b),
            ],
            s.cladding,
            22,
        )
        q.drum(0.0, 0.0, 3.09, 0.467 * b, 0.467 * b, 6.18, ALLOY, 13)
        q.solid(0.0, 0.0, 3.291, 0.819 * b, 0.819 * b, 6.584, cut=0.257)
        for z, r, h, mat in (
            (0.263, 0.573, 0.13, SLATE),
            (1.099, 0.471, 0.121, s.trim),
            (5.248, 0.501, 0.093, s.trim),
            (6.1, 0.852, 0.149, DARK),
            (6.188, 0.867, 0.046, s.lamp),
        ):
            q.drum(0.0, 0.0, z, r * b, r * b, h, mat, 18)
    else:
        sections = (
            (0.54, 1.103, 1.091, 0.238),
            (0.923, 0.886, 0.958, 0.206),
            (2.662, 0.761, 0.872, 0.207),
            (4.421, 0.818, 0.871, 0.211),
            (5.861, 1.244, 1.031, 0.265),
            (6.559, 1.677, 1.443, 0.376),
            (7.52, 2.254, 1.748, 0.456),
        )
        if kind == "truss":
            sections = (
                (0.52, 1.065, 1.086, 0.16),
                (0.966, 1.011, 1.043, 0.21),
                (1.437, 0.714, 0.84, 0.137),
                (5.064, 0.694, 0.846, 0.143),
                (6.126, 1.464, 1.243, 0.229),
                (7.46, 1.654, 1.534, 0.282),
            )
        m.loft(
            [rect(0.0, 0.0, z, w * b, d * b, r, 3) for z, w, d, r in sections],
            s.cladding,
            True,
        )
    for side in (-1, 1):
        f = m.moved(yaw=0.0 if side > 0 else 180.0)
        f.box(0.0, -0.424 * b, 2.889, 0.391, 0.191, 4.756, SPAR, cut=0.081, segments=3)
        f.box(0.0, -0.532 * b, 2.983, 0.267, 0.067, 4.202, INK, cut=0.031)
        f.box(0.0, -0.56 * b, 3.292, 0.057, 0.043, 3.254, s.lamp)
        f.box(0.0, -0.56 * b, 1.15, 0.139, 0.092, 0.582, s.trim, cut=0.037)
        x = 0.461 * b
        f.box(x, 0.0, 2.895, 0.158, 0.237, 4.68, s.trim, cut=0.065, segments=2)
        if kind == "truss":
            f.beam(
                (x, -0.16, 3.66), (x + 1.362, -0.16, 6.728), 0.223, s.rim, 0.323, True
            )
            f.beam((x, -0.23, 4.07), (x + 0.72, -0.23, 6.207), 0.129, s.trim, 0.199)
            f.drum(x, 0.0, 4.02, 0.293, 0.293, 0.157, s.rim, 8)
    m.box(
        0.0, 0.0, 7.362, 2.54 * b, 1.927 * b, 0.363, s.rim, True, cut=0.451, segments=3
    )
    m.box(0.0, 0.0, 7.159, 2.232 * b, 1.74 * b, 0.093, s.trim, cut=0.44, segments=3)


def arch(q, s, width, primary):
    """Spring the opening profile from the structural material of the district."""
    kind = style(s)
    span = width * 0.5
    if kind == "truss":
        raw = [
            (-1.0, 4.81),
            (-0.84, 5.909),
            (-0.551, 6.671),
            (-0.45, 6.792),
            (0.45, 6.792),
            (0.551, 6.671),
            (0.84, 5.909),
            (1.0, 4.81),
        ]
    elif kind == "grove":
        bottom = 4.59 if s.name == "laguna" else 3.741
        raw = [
            (
                -math.cos(k * math.pi / 18.0),
                bottom + (6.91 - bottom) * math.sin(k * math.pi / 18.0),
            )
            for k in range(19)
        ]
    else:
        raw = [
            (-1.0, 4.711),
            (-0.9, 5.391),
            (-0.68, 6.211),
            (-0.52, 6.481),
            (-0.37, 6.602),
            (-0.25, 6.634),
            (0.25, 6.634),
            (0.37, 6.602),
            (0.52, 6.481),
            (0.68, 6.211),
            (0.9, 5.391),
            (1.0, 4.711),
        ]
    curve = [(x * span, z if primary else 6.944 - (6.92 - z) * 0.611) for x, z in raw]

    def strip(y, d, h, z, mat, solid=False):
        bow(q, [(u, v + z) for u, v in curve], y, d, h, mat, solid=solid)

    strip(0.0, 1.102, 0.612, 0.147, s.rim, True)
    strip(-0.562, 0.347, 0.244, 0.312, s.cladding)
    strip(-0.625, 0.299, 0.098, 0.099, s.trim)
    strip(-0.424, 0.144, 0.078, -0.188, s.lamp)
    strip(0.509, 0.119, 0.118, -0.202, s.trim)
    if primary:
        if kind == "grove":
            # Break the layered arch into radial ribs, reaching back into the ceiling.
            for x, z in curve[2:-2:2]:
                q.beam(
                    (x, -0.581, z + 0.217), (x, 0.543, z + 0.217), 0.079, s.trim, 0.416
                )
                if abs(x) < span * 0.94:
                    q.beam(
                        (x, -0.466, z + 0.25),
                        (1.014 * x, -0.392, 7.582),
                        0.083,
                        s.trim,
                        0.161,
                    )
        else:
            q.box(
                0.0,
                -0.381,
                7.237,
                span * 0.78,
                0.694,
                0.664,
                s.cladding,
                cut=0.191,
                segments=2,
            )
            for i in range(-3, 4):
                q.box(
                    i * 0.367,
                    -0.723,
                    7.216,
                    0.218,
                    0.078,
                    0.398 - 0.037 * abs(i),
                    s.lamp if i == 0 else s.trim,
                    cut=0.036,
                )
    elif kind == "truss":
        q.box(0.0, -0.278, 7.103, width * 0.389, 0.741, 0.398, s.rim, cut=0.094)


def colonnade(m, s):
    q = m.moved(s.ox)
    for side in (-1.0, 1.0):
        for end in (-1.0, 1.0):
            # A common corner pier supports both entries. Each of the two
            # armatures terminates in its own bearing on the column head.
            r = q.moved(
                side * (s.width - 1.663),
                end * (s.depth - 1.663),
                yaw=-side * end * 45.0,
            )
            pier(r, s, 1.22)
    for axis, width, depth, angle in plaza.fronts(m, s):
        a = axis.moved(y=-depth + 1.106)
        x = 4.615 if angle % 180 == 0 else 5.566
        if style(s) == "grove":
            x += 0.52
        for side in (-1.0, 1.0):
            pier(a.moved(x=side * x), s)
        arch(a, s, x * 2, True)
        for side in (-1.0, 1.0):
            prev = x
            for stop in (18.37, width - 1.646) if width > 29.0 else (width - 1.646,):
                if stop < width - 2:
                    pier(a.moved(x=side * stop), s)
                arch(a.moved(x=side * (prev + stop) * 0.5), s, stop - prev, False)
                prev = stop
