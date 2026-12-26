"""Folded, pierced ribbons on magnetic bearings.

Each foil follows a cubic spine. Both skins turn back into the aperture.
Outside the aperture they share a seam so there are no buried end walls.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import radians, pi, sin, cos
import numpy as np


@dataclass(frozen=True)
class Foil:
    spine: tuple
    width: float
    bank: tuple
    bend: float
    slit: float
    lining: int


# Section of one roll. (distance from seam, out-of-plane depth)
ROLL = (
    (0.0, -0.48),
    (0.068, -0.76),
    (0.144, -1.0),
    (0.215, -0.974),
    (0.838, -0.40),
    (0.978, -0.17),
    (1.0, 0.0),
    (0.946, 0.294),
    (0.468, 0.968),
    (0.173, 0.910),
    (0.047, 0.628),
    (0.0, 0.48),
)
STEPS = 32
START = 6
STOP = 26


def _unit(v):
    return v / np.linalg.norm(v)


def _sections(foil):
    a, b, c, d = np.asarray(foil.spine)
    for j in range(STEPS + 1):
        t = j / STEPS
        h = 1.0 - t
        center = h**3 * a + 3.0 * h * h * t * b + 3.0 * h * t * t * c + t**3 * d
        axis = _unit(h * h * (b - a) + 2.0 * h * t * (c - b) + t * t * (d - c))
        u = _unit(np.cross([0.0, 1.0, 0.0], axis))
        v = np.cross(axis, u)
        turn = radians(foil.bank[0] * h + foil.bank[1] * t + foil.bend * sin(pi * t))
        w = foil.width * (0.259 + 0.115 * h + 0.768 * sin(pi * t) ** 0.87) * (1.0 - 0.818 * t**3)
        width = (u * cos(turn) + v * sin(turn)) * w
        depth = (v * cos(turn) - u * sin(turn)) * (0.018 + 0.117 * h + 0.078 * w)
        bias = 0.07 * sin(2.0 * pi * t)
        opening = foil.slit * sin(pi * (j - START) / (STOP - START)) ** 0.86 if START < j < STOP else 0.0
        yield center, width, depth, bias, opening


def _side(m, sections, coats, hand, solid):
    section = ROLL if not solid else (ROLL[0], ROLL[2], ROLL[6], ROLL[8], ROLL[-1])
    step = 2 if solid else 1

    def face(pts, coat):
        m.face(pts if hand == 1 else pts[::-1], -1 if solid else coat, solid)

    last, last_g = None, 0.0
    for j in range(0, len(sections), step):
        p, u, v, bias, g = sections[j]
        start = bias + hand * g
        row = [tuple(p + u * (start + x * (hand - start)) + v * y) for x, y in section]
        if j == 0:
            face(row[::-1], m.steel)
        else:
            for k in range(len(row)):
                if k == 0 and (j <= START or j > STOP or g == last_g == 0.0):
                    continue
                a, b = last[k - 1], last[k]
                c, d = row[k], row[k - 1]
                if not solid and j == STOP + 1:
                    # A graphite joint seats the solid tip on the forked
                    # shell. This also gives the fine edge its own local
                    # UV chart so the last bevel survives half precision.
                    e = tuple(x + 0.118 * (y - x) for x, y in zip(a, d))
                    f = tuple(x + 0.118 * (y - x) for x, y in zip(b, c))
                    face([a, b, f, e], m.graphite)
                    a, b = e, f
                face([a, b, c, d], coats[k])
        last, last_g = row, g
    face(last, m.steel)


def _heel(p, r, cap, light):
    p.lathe(
        [
            (-0.106, 0.917 * r),
            (0.006, r),
            (0.051, 0.938 * r),
            (0.057, 0.752 * r),
            (0.183, 0.702 * r),
            (0.254, 0.633 * r),
        ],
        p.slip,
        24,
    )
    p.ring(0.0, 0.0, 0.158, 0.739 * r, 0.739 * r, 0.072, 0.107, cap, 24)
    p.ring(0.0, 0.0, 0.078, 0.787 * r, 0.787 * r, 0.041, 0.026, light, 24)
    p.drum(0.0, 0.0, 0.081, r * 0.91, r * 0.91, 0.338, -1, 16, True)
    for j in range(11):
        a = p.moved(yaw=360.0 * j / 11.0)
        a.drum(0.829 * r, 0.0, 0.056, 0.023, 0.023, 0.024, p.steel, 6)


def _cast(m, foil, skin, second, lit):
    sections = list(_sections(foil))
    x, y, z = foil.spine[0]
    _heel(m.moved(x, y, z), 0.267 + foil.width * 0.371, second, lit)
    for hand in (-1, 1):
        main = skin if hand == 1 else second
        lining = second if hand == 1 else skin
        coats = (
            m.darkport,
            m.steel,
            lining,
            lit if hand == 1 else m.steel,
            main,
            m.silver,
            m.darkport,
            m.steel,
            main,
            main,
            lining,
            m.slip,
        )
        for solid in (False, True):
            _side(m, sections, coats, hand, solid)
    if foil.slit > 0.0:
        # The opposed vanes are tied by through-pins at the shoulders.
        for j in (START + 2, STOP - 2):
            p, u, v, bias, g = sections[j]
            m.beam(
                tuple(p + (bias - g - 0.068) * u),
                tuple(p + (bias + g + 0.068) * u),
                0.037,
                foil.lining,
                n=7,
            )


def build(m, style):
    if style == "wake":
        features = (
            (
                Foil(
                    (
                        (-2.22, 0.48, 0.516),
                        (-3.55, 0.19, 2.594),
                        (-1.249, 0.417, 5.116),
                        (1.132, 0.973, 6.114),
                    ),
                    0.965,
                    (18.0, 71.0),
                    -37.0,
                    0.261,
                    m.bronze,
                ),
                m.steel,
                m.bronze,
                m.warm,
            ),
            (
                Foil(
                    (
                        (2.479, 1.10, 0.516),
                        (3.62, 1.44, 2.49),
                        (2.466, 1.626, 4.382),
                        (0.068, 1.717, 5.232),
                    ),
                    0.818,
                    (-42.0, 23.0),
                    44.0,
                    0.29,
                    m.steel,
                ),
                m.bronze,
                m.silver,
                m.warm,
            ),
            (
                Foil(
                    (
                        (-0.593, 1.011, 0.516),
                        (-0.141, 0.503, 1.419),
                        (1.362, 0.179, 2.28),
                        (0.768, 0.20, 3.856),
                    ),
                    0.548,
                    (-34.0, 74.0),
                    -17.0,
                    0.0,
                    m.steel,
                ),
                m.steel,
                m.bronze,
                m.cyan,
            ),
        )
    else:
        features = (
            (
                Foil(
                    (
                        (-3.084, 0.64, 0.516),
                        (-3.272, -0.152, 3.384),
                        (1.991, -0.413, 1.967),
                        (4.263, 0.291, 4.472),
                    ),
                    0.882,
                    (38.0, -37.0),
                    -19.0,
                    0.26,
                    m.bronze,
                ),
                m.silver,
                m.cobalt,
                m.cyan,
            ),
            (
                Foil(
                    (
                        (1.889, 1.80, 0.516),
                        (0.932, 2.185, 2.608),
                        (-1.67, 2.011, 2.913),
                        (-3.494, 2.181, 4.771),
                    ),
                    0.643,
                    (-37.0, 26.0),
                    23.0,
                    0.18,
                    m.steel,
                ),
                m.cobalt,
                m.steel,
                m.warm,
            ),
            (
                Foil(
                    (
                        (-0.991, 0.879, 0.516),
                        (-1.128, 0.849, 2.44),
                        (0.656, 0.913, 4.689),
                        (2.012, 0.802, 5.988),
                    ),
                    0.784,
                    (47.0, -78.0),
                    4.0,
                    0.34,
                    m.bronze,
                ),
                m.steel,
                m.bronze,
                m.cyan,
            ),
        )
    for group in features:
        _cast(m, *group)
