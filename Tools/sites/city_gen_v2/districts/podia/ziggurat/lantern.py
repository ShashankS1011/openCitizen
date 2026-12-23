"""Stone wayfinding and a suspended bronze iris over the public rotunda."""

from math import cos, pi, sin

from ....waterfront_mesh import rect
from ...crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    COPPER,
    DARK,
    HONEY,
    ICE,
    INK,
    PEARL,
    SLATE,
    SPAR,
)
from .stones import INKSTONE, IVORY, JADE, TILE, WALK, sides


def inset(q, x, y, w, d, coat, height=0.013, cut=0.0):
    # Fine inlaid floor finishes sit on top of the one continuous slab.
    q.face(rect(x, y, WALK + height, w, d, cut), coat)


def borders(q):
    """Travertine bands guide visitors into each office from either side."""
    for side in (-1, 1):
        p = q.moved(side=side)
        inset(p, 6.92, -54.0, 0.623, 77.0, INKSTONE)
        inset(p, 6.65, -54.0, 0.137, 77.0, BRASS, 0.021)
        inset(p, 7.96, -54.0, 0.21, 77.0, DARK)
        inset(p, 8.376, -54.0, 0.144, 77.0, BRASS)
        for i in range(15):
            y = -90.362 + 5.0 * i
            inset(p, 5.91, y, 0.589, 1.164, COPPER, 0.014, 0.193)
            inset(p, 6.951, y, 0.15, 2.441, IVORY if i % 3 == 0 else ALLOY, 0.025)
    for i in range(13):
        y = -87.252 + 5.269 * i
        inset(q, 0.0, y, 10.63, 5.114, INKSTONE, 0.016, 0.351)
        inset(q, 0.0, y, 9.984, 4.597, TILE, 0.024, 0.291)
    # Turn on the inside of the retained diagonal foundation.
    for side in (-1.0, 1.0):
        p = q.moved(side=side)
        for start, thick, coat in (
            (-79.0, 0.292, BRASS),
            (-78.421, 0.785, INKSTONE),
            (-72.0, 0.179, BRASS),
            (-71.67, 0.317, INKSTONE),
        ):
            inset(p, 22.025, start, 25.114, thick, coat)
        for i in range(5):
            x = 12.168 + 4.826 * i
            inset(p, x, -75.26, 4.514, 4.559, SLATE, 0.013, 0.344)
            inset(p, x, -75.26, 4.217, 4.329, TILE, 0.021, 0.456)
        for i in range(5):
            inset(p, 9.492 + i * 11.0, -90.217, 0.133, 3.794, INKSTONE)
    p = q.moved(56.5, -56.5, yaw=45.0)
    for i in range(-3, 4):
        x = 5.18 * i
        inset(p, x, 0.0, 4.947, 4.753, INKSTONE, 0.014, 0.474)
        inset(p, x, 0.0, 4.616, 4.379, TILE, 0.023, 0.419)
        # A turn in the coffers above the orbital dial. The two soffit
        # panels end before the original foot of the tower.
        p.box(x, 0.026, 10.716, 4.925, 8.799, 0.514, SLATE, True, cut=0.57)
        p.box(x, 0.026, 10.423, 4.557, 6.851, 0.294, SPAR, cut=0.542)
        for y in (-2.698, 2.698):
            p.box(x, y, 10.232, 3.385, 0.676, 0.238, BRASS, cut=0.19)
            p.box(x, y, 10.084, 2.68, 0.298, 0.103, HONEY)
    for sign in (1.0, -1.0):
        inset(p, 0.0, sign * 2.654, 56.0 + sign * 2.0, 0.43, INKSTONE)
        inset(p, 0.0, sign * 2.65, 56.0 + sign * 2.0, 0.153, BRASS, 0.022)


def rotunda(m):
    for q, _ in sides(m):
        borders(q)
    m.drum(0.0, 0.0, WALK + 0.012, 19.61, 19.61, 0.016, INKSTONE, 64)
    m.drum(0.0, 0.0, WALK + 0.02, 16.33, 16.33, 0.021, TILE, 64)
    for r, thick, coat in (
        (19.32, 0.271, ALLOY),
        (18.19, 0.35, BRASS),
        (16.91, 0.15, IVORY),
        (14.34, 0.25, BRASS),
        (8.462, 0.744, SLATE),
        (8.266, 0.335, BRASS),
    ):
        m.ring(0.0, 0.0, WALK + (0.034 if r == 8.266 else 0.029), r, r, thick, 0.009, coat, 64)
    for j in range(24):
        q = m.moved(yaw=j * 15.0)
        # Broad compass points overlaid with fine brass needles.
        if not j % 3:
            q.face(
                [
                    (u, v, WALK + 0.034)
                    for u, v in ((5.0, 0.0), (8.5, -1.173), (14.0, 0.0), (8.5, 1.173))
                ],
                INK,
            )
            q.face(
                [
                    (u, v, WALK + 0.038)
                    for u, v in ((6.0, 0.0), (8.5, -0.543), (13.0, 0.0), (8.5, 0.543))
                ],
                BRASS,
            )
        inset(q, 17.481, 0.0, 1.47, 0.243, IVORY if not j % 3 else BRASS, 0.035)
    m.drum(0.0, 0.0, WALK + 0.022, 4.86, 4.86, 0.03, SLATE, 32)
    m.ring(0.0, 0.0, WALK + 0.034, 4.37, 4.37, 0.494, 0.01, BRASS, 32)


def iris(m):
    """Five suspended laminations gather above a clear, daylit rotunda."""
    m.drum(0.0, 0.0, 21.443, 18.78, 18.78, 0.544, SPAR, 48, True)
    for r, w, z, h, coat in (
        (17.88, 1.69, 21.071, 0.616, SLATE),
        (16.848, 0.608, 20.704, 0.248, BRASS),
        (14.849, 0.616, 20.702, 0.382, ICE),
        (12.13, 0.837, 18.23, 0.924, DARK),
        (11.36, 0.289, 17.926, 0.186, COPPER),
        (6.2, 0.32, 14.47, 0.812, BRASS),
        (5.929, 0.497, 14.325, 0.237, IVORY),
        (4.39, 0.68, 12.106, 0.837, SPAR),
        (4.082, 0.297, 11.638, 0.192, BRASS),
    ):
        m.ring(0.0, 0.0, z, r, r, w, h, coat, 48, h > 0.5)
    # A closed faceted drum carries a pinwheel of hanging ceramic blades.
    m.loft(
        [
            [(r * cos(j * pi / 8.0), r * sin(j * pi / 8.0), z) for j in range(16)]
            for z, r in ((9.117, 1.41), (11.27, 3.162), (17.128, 2.228), (21.436, 3.52))
        ],
        BLUE,
        True,
    )
    for j in range(16):
        q = m.moved(yaw=j * 22.5)
        q.beam((15.87, 0.0, 21.393), (11.58, 0.0, 18.289), 0.552, ALLOY, depth=0.599, solid=True)
        q.beam((11.72, 0.0, 18.334), (5.931, 0.0, 14.639), 0.327, BRASS, depth=0.412, solid=True)
        q.beam((5.928, 0.0, 14.572), (3.651, 0.0, 12.334), 0.272, ALLOY, depth=0.372)
        q.beam((4.319, 0.0, 12.174), (2.717, 0.0, 11.213), 0.357, COPPER, depth=0.391, solid=True)
        q.beam((2.946, 0.0, 11.094), (1.522, 0.0, 9.231), 0.187, HONEY)
        # The ruled blade twists as its lower end approaches the eye.
        leaf = [
            (4.471, -0.401, 12.21, 1.22, 0.45),
            (6.804, -0.774, 13.653, 2.26, 0.697),
            (10.271, -0.519, 15.707, 3.38, 0.811),
            (11.521, -0.157, 17.531, 1.519, 0.761),
            (11.72, 0.0, 18.549, 1.221, 0.776),
        ]
        q.loft(
            [rect(x, y, h, w, d, 0.14) for x, y, h, w, d in leaf], PEARL if j % 2 else BRASS, True
        )
        q.loft(
            [rect(x + w * 0.498, y, h, 0.142, d * 0.594) for x, y, h, w, d in leaf],
            HONEY if j % 2 else JADE,
        )
        q.box(11.696, 0.0, 17.562, 0.442, 1.116, 0.657, BRASS, cut=0.126)
    m.drum(0.0, 0.0, 9.139, 1.485, 1.485, 0.314, HONEY, 32, True)
    m.drum(0.0, 0.0, 8.982, 0.97, 0.97, 0.26, IVORY, 32, True)
