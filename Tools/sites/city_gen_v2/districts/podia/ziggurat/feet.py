"""Cast shoes, fluted spines and four mechanical medallions above the return aisles."""

from math import cos, radians, sin

import numpy as np

from ....waterfront_mesh import rect
from ...crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    DARK,
    HONEY,
    ICE,
    INK,
    IRON,
    PEARL,
    SLATE,
    SPAR,
)
from .stones import IVORY, JADE


def collar(q, facets):
    """Intersect neighbouring side planes so that the shoe closes at each turn."""
    normals = np.array([(-sin(radians(i * 45.0)), cos(radians(i * 45.0))) for i in range(8)])

    def section(z, depth):
        y = [p.section(z)[1] - depth for p in facets]
        return [(*np.linalg.solve(normals[[i - 1, i]], [y[i - 1], y[i]]), z) for i in range(8)]

    # The first band bites into the municipal paving even where the leg
    # sweeps outside the clipped corner of the tower's own floor.
    for profile, coat, solid in (
        (
            ((0.154, 0.77), (0.657, 0.803), (1.021, 0.667), (1.41, 0.312), (1.813, -0.059)),
            IRON,
            True,
        ),
        (((0.55, 0.846), (0.683, 0.838), (0.824, 0.735)), BRASS, False),
        (((1.288, 0.459), (1.448, 0.426), (1.792, 0.228), (2.02, -0.07)), ALLOY, True),
        (
            ((9.425, -0.02), (9.736, 0.474), (10.17, 0.535), (10.854, 0.24), (11.041, -0.031)),
            SPAR,
            True,
        ),
        (((9.871, 0.557), (10.037, 0.571)), BRASS, False),
    ):
        q.loft([section(z, d) for z, d in profile], coat, solid)


def strip(q, p, profile, y, depth, coat, solid=False):
    """Follow an arbitrary fractional width across the sloping stock."""
    levels = []
    for z, u, w in profile:
        x, b, d = p.section(z)
        levels.append(rect(x + d * u, b - y, z, d * w, depth))
    q.moved(yaw=45.0 * p.index).loft(levels, coat, solid)


def spine(q, p, high):
    """Swept double ribs gather into a single narrow ridge at each setback."""
    a, b = (184.4, 331.7) if high else (1.347, 179.9)

    def line(offset, width):
        return [(a, offset, width), (b, offset, width)]

    strip(q, p, line(0.0, 0.682), 0.115, 0.353, SLATE if high else INK, True)
    for sign in (-1.0, 1.0):
        inward = [
            (a, 0.308, 0.147),
            (a + 6.0, 0.294, 0.187),
            (a + 13.0, 0.228, 0.184),
            (b - 15.0, 0.219, 0.168),
            (b - 6.0, 0.173, 0.224),
            (b, 0.085, 0.154),
        ]
        curve = [(z, x * sign, w) for z, x, w in inward]
        strip(q, p, curve, 0.487, 0.964, BLUE if high else PEARL, True)
        strip(q, p, [(z, x, 0.062) for z, x, _ in curve], 1.019, 0.157, BRASS)
        strip(q, p, [(z, x, 0.019) for z, x, _ in curve], 1.112, 0.061, IVORY if high else JADE)
    count = 9 if high else 10
    step = (b - a - 18.0) / count
    for i in range(count):
        lo = a + 9.0 + i * step
        hi = lo + step
        strip(
            q,
            p,
            [
                (lo, 0.0, 0.166),
                (lo + 1.35, 0.0, 0.242),
                (hi - 1.58, 0.0, 0.22),
                (hi - 0.258, 0.0, 0.083),
            ],
            0.322,
            0.243,
            SPAR,
            True,
        )
        # Light and shadow alternate between structural bands.
        if i % 3 == 1:
            for j in range(4):
                v = lo + 3.502 + j * 2.185
                strip(q, p, [(v, 0.0, 0.226), (v + 0.717, 0.0, 0.188)], 0.539, 0.283, ALLOY, True)
        else:
            strip(
                q,
                p,
                [(lo + 1.7, 0.0, 0.045), (hi - 1.61, 0.0, 0.022)],
                0.463,
                0.069,
                HONEY if not i % 3 else BRASS,
            )
    if not high:
        r = p.frame(q, 5.77)
        for i in range(-3, 4):
            r.box(
                0.0, -0.427, 0.913 * i, 3.286 - 0.273 * abs(i), 0.623, 0.359, ALLOY, True, cut=0.134
            )
            r.box(
                0.0,
                -0.747,
                0.913 * i,
                1.751 - 0.191 * abs(i),
                0.081,
                0.134,
                HONEY if i % 2 else BRASS,
            )


def flank(q, p):
    # Three recessed banks with a flared upper edge along the broad flank.
    for k in (-1, 0, 1):
        u = k * 0.284
        strip(
            q,
            p,
            [(1.389, u, 0.234), (8.44, u, 0.234), (10.715, u, 0.194)],
            0.131,
            0.491,
            SLATE,
            True,
        )
        for side in (-1.0, 1.0):
            strip(
                q,
                p,
                [
                    (1.626, u + side * 0.094, 0.028),
                    (8.321, u + side * 0.094, 0.028),
                    (9.953, u + side * 0.068, 0.038),
                ],
                0.538,
                0.448,
                BRASS if not k else ALLOY,
                True,
            )
        for i in range(6):
            z = 2.772 + i * 1.056
            x, b, w = p.section(z)
            t = q.moved(yaw=45.0 * p.index).moved(x + u * w, b - 0.482, z)
            t.box(0.0, 0.0, 0.0, w * 0.16, 0.463, 0.325, SPAR, True)
            t.box(
                0.0,
                -0.239,
                0.0,
                w * 0.092,
                0.073,
                0.153,
                (IVORY if k else JADE) if i == 4 else DARK,
            )
    # The two lines of reinforcement continue up the exposed edge.
    sign = -1.0 if p.index == 2 else 1.0
    for u, coat in ((0.409, PEARL), (0.312, SPAR)):
        strip(q, p, [(10.229, u * sign, 0.059), (179.3, u * sign, 0.067)], 0.211, 0.607, coat, True)


def rose(q, p, number):
    """A cast orbital dial. Each faces the pedestrian turn inside its foot."""
    wall = p.frame(q, 5.789)
    m = wall.elevation()
    coat = (IVORY, HONEY, JADE, ICE)[number]
    m.drum(0.0, 0.0, 0.164, 3.934, 3.934, 0.561, DARK, 32, True)
    m.ring(0.0, 0.0, 0.426, 3.811, 3.811, 0.445, 0.593, ALLOY, 32, True)
    m.ring(0.0, 0.0, 0.723, 3.734, 3.734, 0.164, 0.125, BRASS, 32)
    m.ring(0.0, 0.0, 0.452, 2.985, 2.985, 0.112, 0.112, coat, 36)
    m.ring(0.0, 0.0, 0.498, 1.942, 1.942, 0.296, 0.227, SLATE, 24, True)
    m.drum(0.0, 0.0, 0.582, 0.908, 0.908, 0.482, BRASS, 16, True)
    m.drum(0.0, 0.0, 0.846, 0.663, 0.663, 0.114, coat, 16)
    for i in range(12):
        b = m.moved(yaw=30.0 * i)
        b.box(3.193, 0.0, 0.606, 0.486, 0.176, 0.248, BRASS)
        if not i % 3:
            b.box(2.337, 0.0, 0.55, 0.719, 0.154, 0.265, ALLOY)
    for i, angle in enumerate((49.0 + number * 86.0, -157.0 + number * 126.0)):
        b = m.moved(yaw=angle)
        r = 2.837 - 0.957 * i
        b.box(0.5 * r, 0.0, 0.719, r, 0.241, 0.188, BRASS, True)
        b.drum(r, 0.0, 0.745, 0.388, 0.388, 0.331, ALLOY, 12, True)
        b.drum(r, 0.0, 0.928, 0.237, 0.237, 0.067, coat, 12)
    for x in (-5.266, 5.266):
        wall.box(x, -0.203, 0.0, 0.741, 0.572, 7.956, SPAR, True, cut=0.134)
        wall.box(x, -0.498, 0.0, 0.264, 0.09, 6.662, BRASS)


def fit(q, facets, upper, number):
    collar(q, facets)
    spine(q, facets[0], False)
    spine(q, upper, True)
    for p in facets[1::2]:
        strip(
            q,
            p,
            [(1.39, 0.0, 0.649), (7.842, 0.0, 0.534), (10.2, 0.0, 0.627)],
            0.117,
            0.511,
            SPAR,
            True,
        )
        strip(
            q, p, [(1.39, 0.0, 0.231), (7.842, 0.0, 0.153), (10.2, 0.0, 0.278)], 0.39, 0.156, BRASS
        )
        strip(q, p, [(2.3, 0.0, 0.071), (7.643, 0.0, 0.053)], 0.466, 0.091, HONEY)
    for p in (facets[2], facets[6]):
        flank(q, p)
    rose(q, facets[4], number)
