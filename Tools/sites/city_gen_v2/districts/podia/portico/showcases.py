"""Real depth shop returns. Signs use bent light tubes and pressed metalwork."""

from __future__ import annotations

from random import Random

from ...crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    COPPER,
    DARK,
    HONEY,
    ICE,
    INK,
    IRON,
    PAINT,
    PEARL,
    SLATE,
    SPAR,
    WHITE,
)
from ...streetgoods.hardware import eye
from . import nursery
from .plan import ROSE


def frame(m, s, w):
    q = m.moved(z=2.163)
    q.box(0.0, 0.021, 0.0, w - 0.037, 0.176, 4.319, s.rim, True, cut=0.048)
    q.box(0.0, -0.131, 0.0, w - 0.313, 0.183, 3.364, INK, True, cut=0.091, segments=3)
    q.box(0.0, -0.241, 0.0, w - 0.808, 0.067, 2.934, DARK, cut=0.031)
    for side in (-1.0, 1.0):
        x = side * (w - 0.423) * 0.5
        q.box(
            x,
            -0.278,
            0.031,
            0.345,
            0.492,
            4.247,
            s.cladding,
            True,
            cut=0.144,
            segments=4,
        )
        q.box(x, -0.529, 0.03, 0.177, 0.045, 3.827, s.trim, cut=0.022)
        q.box(x, -0.553, -0.35, 0.071, 0.032, 2.316, s.lamp, cut=0.016)
        q.box(x, -0.26, -1.468, 0.424, 0.669, 0.747, IRON, True, cut=0.166, segments=3)
    q.box(
        0.0,
        -0.359,
        1.696,
        w - 0.234,
        0.786,
        0.456,
        s.cladding,
        True,
        cut=0.213,
        segments=3,
    )
    q.box(0.0, -0.414, 1.533, w - 0.276, 0.869, 0.103, s.trim, cut=0.282, segments=3)
    q.box(0.0, -0.62, 1.437, w - 0.686, 0.324, 0.131, ALLOY, cut=0.106, segments=2)
    q.box(0.0, -0.636, 1.374, w - 0.947, 0.218, 0.057, HONEY, cut=0.084)
    q.box(
        0.0, -0.411, -1.522, w - 0.15, 0.868, 0.926, s.rim, True, cut=0.184, segments=4
    )
    q.box(
        0.0,
        -0.447,
        -1.137,
        w - 0.083,
        0.901,
        0.178,
        s.trim,
        True,
        cut=0.207,
        segments=3,
    )
    q.box(
        0.0, -0.447, -1.044, w - 0.163, 0.836, 0.073, ROSE, True, cut=0.207, segments=3
    )
    q.box(0.0, -0.85, -1.291, w - 0.861, 0.039, 0.044, s.lamp)
    for j in range(3):
        q.box(0.0, -0.821, -1.601 + j * 0.082, w - 0.771, 0.134, 0.031, SPAR)
    # Only reach into the display up to its forward face. A continuous
    # backing prevents interpenetration of the tiny pieces and a visitor.
    q.solid(0.0, -0.432, 0.146, w - 0.517, 0.704, 2.478, cut=0.099)


def instrument(m, s, w, seed):
    """An orrery with an engraved scale and a separate clutch in each axis."""
    frame(m, s, w)
    q = m.moved(0.0, -0.597, 2.326)
    face = q.pitched(90.0)
    r = min(0.953, w * 0.253)
    face.drum(0.0, 0.0, -0.163, r, r, 0.174, SPAR, 36)
    face.drum(0.0, 0.0, -0.062, r - 0.054, r - 0.054, 0.079, INK, 36)
    for radius, z, mat, t in (
        (r - 0.033, 0.0, s.trim, 0.056),
        (0.89 * r, 0.014, s.lamp, 0.024),
        (0.706 * r, 0.021, SLATE, 0.036),
    ):
        face.ring(0.0, 0.0, z, radius, radius, t, 0.086, mat, 48)
    for j in range(24):
        u = face.moved(yaw=15.0 * j)
        u.box(
            0.793 * r,
            0.0,
            0.062,
            0.14 * r if not j % 3 else 0.047,
            0.02,
            0.028,
            WHITE if j % 6 else HONEY,
        )
    for j in range(3):
        b = face.moved(yaw=(48, 183, 306)[j] + seed % 24)
        b.box(0.267 * r, 0.0, 0.113 + j * 0.037, 0.626 * r, 0.047, 0.061, COPPER)
        b.drum(
            (0.462 + j * 0.141) * r,
            0.0,
            0.161 + j * 0.042,
            0.112,
            0.112,
            0.129,
            PEARL if j % 2 else s.trim,
            14,
        )
    face.drum(0.0, 0.0, 0.177, 0.229, 0.229, 0.221, ALLOY, 16)
    face.ring(0.0, 0.0, 0.286, 0.195, 0.195, 0.036, 0.04, s.lamp, 18)
    for side in (-1.0, 1.0):
        u = q.moved(x=side * (w * 0.5 - 0.72), z=-0.681)
        u.drum(0.0, 0.0, 0.053, 0.183, 0.183, 1.12, s.trim, 12)
        for z in (-0.44, -0.28, 0.445, 0.677):
            u.drum(0.0, 0.0, z, 0.226, 0.226, 0.098, SPAR, 16)
        u.box(0.0, -0.203, 0.082, 0.071, 0.091, 0.488, s.lamp)
        u.cable(
            [
                (0.0, 0.0, 0.651),
                (0.0, 0.0, 1.27),
                (-0.127 * side, 0.0, 1.384),
                (-0.31 * side, 0.0, 1.384),
            ],
            0.078,
            ALLOY,
        )


def glassware(m, s, w, seed):
    """Tinted flasks, tea canisters and individual shop samples on deep shelves."""
    frame(m, s, w)
    rng = Random(seed)
    span = w - 0.901
    for j in range(3):
        q = m.moved(0.0, -0.584, 1.139 + 0.715 * j)
        if j:
            q.box(
                0.0, 0.0, 0.0, span + 0.183, 0.639, 0.067, ROSE, cut=0.064, segments=2
            )
            q.box(0.0, -0.338, -0.008, span, 0.073, 0.057, s.trim, cut=0.032)
            q.box(0.0, -0.105, -0.043, span * 0.857, 0.047, 0.026, HONEY)
        n = max(3, int(span * rng.uniform(1.79, 2.967)))
        colour = rng.choice((PEARL, COPPER, BLUE, s.cladding))
        for i in range(n):
            a = q.moved(
                x=(i + 0.5 - n * 0.5) * span / n, y=rng.uniform(-0.134, 0.051), z=0.036
            )
            radius = min(span / n * 0.34, rng.uniform(0.102, 0.151))
            h = rng.uniform(0.214, 0.486)
            mat = colour if rng.random() > 0.29 else BRASS
            if (j + seed) % 3 == 1:
                a.lathe(
                    [
                        (0.0, radius * 0.816),
                        (0.074, radius),
                        (h * 0.596, radius),
                        (h * 0.816, radius * 0.43),
                        (h, radius * 0.38),
                    ],
                    mat,
                    10,
                )
                a.drum(0.0, 0.0, h, radius * 0.516, radius * 0.516, 0.067, DARK, 10)
                a.ring(
                    0.0,
                    0.0,
                    h * 0.371,
                    radius + 0.007,
                    radius + 0.007,
                    0.011,
                    0.035,
                    ICE if i == 1 else ALLOY,
                    10,
                )
            else:
                a.box(0.0, 0.0, h * 0.5, radius * 2, radius * 1.64, h, mat, cut=0.029)
                a.box(
                    0.0,
                    -0.812 * radius,
                    h * 0.644,
                    radius * 1.45,
                    0.021,
                    h * 0.306,
                    ROSE if i % 2 else ALLOY,
                )
                a.box(0.0, -0.893 * radius, h * 0.661, radius, 0.018, 0.012, HONEY)
                a.box(
                    0.0, 0.0, h, radius * 2.11, radius * 1.77, 0.046, s.trim, cut=0.032
                )
    for d in (-1.0, 1.0):
        m.box(span * 0.5 * d, -0.684, 2.327, 0.076, 0.225, 2.379, SPAR)
        for h in (1.84, 2.55):
            m.beam(
                (d * span * 0.5, -0.576, h - 0.239),
                (d * span * 0.5, -0.823, h - 0.031),
                0.057,
                s.trim,
                0.045,
            )


def machine(m, s, w, seed):
    """Dual filter bank with cylinder access, yokes and a coiled return hose."""
    frame(m, s, w)
    for sign in (-1.0, 1.0):
        q = m.moved(x=sign * (w - 1.154) * 0.238, y=-0.533)
        q.drum(0.0, 0.0, 2.143, 0.272, 0.272, 1.91, SPAR, 12)
        q.drum(0.0, 0.0, 2.29, 0.281, 0.281, 1.458, ALLOY, 12)
        for h in (1.394, 1.588, 2.946, 3.142):
            q.drum(0.0, 0.0, h, 0.316, 0.316, 0.092, s.trim if h < 2.0 else DARK, 12)
        for j in range(5):
            r = q.moved(yaw=j * 72.0)
            r.box(0.0, -0.279, 2.221, 0.163, 0.164, 1.228, SLATE, cut=0.078, segments=2)
            r.box(
                0.0, -0.363, 2.268, 0.051, 0.048, 0.878, s.lamp if j % 2 == 0 else INK
            )
        eye(q.moved(z=3.167), 0.314, 0.276, ALLOY, 0.033)
        q.box(0.315 * sign, -0.019, 1.948, 0.271, 0.351, 1.309, PAINT, cut=0.093)
        q.cable(
            [
                (0.315 * sign, -0.101, 2.55),
                (0.315 * sign, -0.314, 2.644),
                (0.129 * sign, -0.397, 2.737),
                (-0.31 * sign, -0.309, 2.659),
                (-0.316 * sign, -0.307, 1.91),
            ],
            0.062,
            IRON,
        )
    m.box(0.0, -0.623, 1.527, 0.278, 0.449, 0.787, SPAR, cut=0.057)
    m.box(0.0, -0.853, 1.662, 0.236, 0.034, 0.184, ICE)


def blade(m, s, seed):
    """Double-sided wayfinding seal, perpendicular to the shopfront."""
    q = m.moved(y=-0.742, z=3.587)
    q.box(0.0, 0.0, 0.127, 0.122, 1.67, 0.134, ALLOY, cut=0.027)
    q.beam((0.0, 0.307, 0.531), (0.0, -0.687, 0.123), 0.064, s.trim)
    for y in (-0.841, -0.462):
        q.drum(0.0, y, -0.06, 0.044, 0.044, 0.438, BRASS, 10)
    disc = q.moved(0.0, -0.689, -0.449, 90.0).pitched(90.0)
    disc.drum(0.0, 0.0, 0.0, 0.496, 0.496, 0.121, INK, 24)
    disc.ring(0.0, 0.0, 0.0, 0.509, 0.509, 0.052, 0.186, s.trim, 30)
    for side in (-1.0, 1.0):
        d = disc.moved(z=side * 0.077, yaw=(seed % 3) * 45.0)
        d.ring(0.0, 0.0, 0.0, 0.427, 0.427, 0.027, 0.05, s.lamp, 30)
        d.ring(0.0, 0.0, 0.0, 0.225, 0.225, 0.039, 0.053, HONEY, 24)
        for i in range(2 + seed % 3):
            u = d.moved(yaw=i * 360 / (2 + seed % 3))
            u.box(0.238, 0.0, side * 0.018, 0.262, 0.045, 0.037, s.lamp, cut=0.02)
        d.drum(0.0, 0.0, 0.0, 0.09, 0.09, 0.061, WHITE, 12)


def returns(m, s, r, w, outer, ducts):
    """Change both sides and the rhythm of each walk with the tower family."""
    seed = 29 * sum(ord(c) for c in s.name) + r.index * 11 + int(outer) * 19
    if outer and r.index < 4:
        # Leave at least a metre of access between the stair stringers
        # and the equipment. The inner street receives all the wide bays.
        ducts(m, s, w)
        return
    split = 0.44 + (seed % 5) * 0.03
    if r.index >= 4 and outer and seed % 2:
        split = 1.0 - split
    rich = s.name in ("laguna", "consulate", "solarium")
    bays = (nursery.wall, glassware, instrument, nursery.wall if rich else machine)
    for j, (start, end) in enumerate(
        ((-w * 0.5, w * (split - 0.5)), (w * (split - 0.5), w * 0.5))
    ):
        q = m.moved(x=(start + end) * 0.5)
        name = bays[(seed + 1 + j) % 4]
        name(q, s, end - start, seed + j)
    if r.index < 4:
        blade(m.moved(x=w * (split - 0.5)), s, seed)
