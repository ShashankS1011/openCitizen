"""The plinth, vaulted porticoes and customer-level cross passages."""

import shapely as s

from ....urban_blocks.fabrication import plate
from ....waterfront_mesh import rect
from ....windward import panes
from ...crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    DARK,
    HONEY,
    INK,
    IRON,
    PEARL,
    SLATE,
    SPAR,
)
from .stones import IVORY, LOW, TILE, VAULT, WALK, sides


def foundation(m):
    # The original buried skirt meets the chamfered bearing plinth.
    m.loft(
        [
            rect(0.0, 0.0, z, 2 * w, 2 * w, r)
            for z, w, r in (
                (-28.0, 97.9352, 22.0),
                (-0.27, 93.278, 21.39),
                (0.238, 93.19, 21.32),
                (WALK, 93.04, 21.26),
            )
        ],
        TILE,
        True,
    )
    # One structural transfer over the open public halls. The eight
    # lower shoulders of the retained upper body penetrate this cap.
    m.loft(
        [
            rect(0.0, 0.0, z, 2 * w, 2 * w, r)
            for z, w, r in (
                (VAULT, 88.952, 20.42),
                (22.116, 89.515, 20.72),
                (23.526, 89.28, 20.72),
                (24.139, 88.95, 20.4),
            )
        ],
        DARK,
        True,
    )
    for z, w, thick, coat in ((22.318, 89.715, 0.326, BRASS), (23.277, 89.44, 0.616, PEARL)):
        m.box(0.0, 0.0, z, 2 * w, 2 * w, thick, coat, cut=20.9)
    # The upper club floors sit behind an outside colonnade and overlook
    # the exchange hall through a second, inward-facing clerestory.
    upper = s.Polygon(
        [(13.0, -86.5), (66.0, -86.5), (86.5, -66.0), (86.5, -13.0), (25.0, -13.0), (13.0, -25.0)]
    )
    for q, _ in sides(m):
        plate(q, upper, LOW, VAULT + 0.05, INK, SPAR, SLATE, True)


def shroud(p, a, b, depth, width, coat, solid=False):
    """Horizontal rectangular sections joined by ruled, raked faces."""
    p.loft([rect(*xyz, width, depth) for xyz in (a, b)], coat, solid)


def pier(m, station):
    # The leg is narrow at eye height. Cast-shoe shoulders flare where
    # the inclined stock of the upper facade meets its horizontal sill.
    span = 4.46 if station == 0 else 3.77
    m.taper(
        0.0,
        0.0,
        0.25,
        span + 1.84,
        6.67,
        1.052,
        [(0.0, 0.0), (0.418, 0.0), (0.49, 0.129), (1.061, 0.285), (1.498, 0.815)],
        IRON,
        True,
    )
    m.box(0.0, 0.0, 1.114, span + 1.43, 6.09, 0.192, BRASS, cut=0.824)
    m.taper(
        0.0,
        0.0,
        1.62,
        span,
        4.96,
        0.931,
        [(0.0, 0.0), (1.1, 0.185), (5.2, 0.265), (6.465, 0.112), (8.432, -0.637), (9.434, -1.19)],
        SPAR,
        True,
        n=3,
    )
    for side in (-1.0, 1.0):
        x = side * (span * 0.5 - 0.22)
        # The silver blade and its light return around the shoulder.
        m.loft(
            [
                rect(side * u, y, z, 0.83, d, 0.145)
                for u, y, z, d in (
                    (abs(x) + 0.172, -0.129, 1.435, 4.863),
                    (abs(x) - 0.127, -0.638, 6.31, 4.263),
                    (abs(x) + 0.57, -1.14, 9.21, 5.44),
                    (abs(x) + 1.05, -1.46, 10.994, 5.95),
                )
            ],
            PEARL,
            True,
        )
        shroud(m, (x, -2.509, 1.562), (x * 0.912, -2.829, 6.44), 0.175, 0.317, BRASS)
        shroud(
            m,
            (x * 0.904, -2.787, 6.463),
            (side * (abs(x) + 0.84), -4.575, 10.98),
            0.263,
            0.495,
            BRASS,
        )
        a = (side * (span * 0.44), -0.15, 6.643)
        b = (side * 6.27, -0.353, 10.71)
        m.beam(a, b, 0.635, ALLOY, depth=0.793, solid=True)
    m.box(0.0, -2.32, 4.053, 1.842, 0.494, 5.23, INK, cut=0.167)
    # Luminous vanes read as individual parts up close.
    for k in range(-1, 2):
        m.box(0.464 * k, -2.622, 4.417, 0.147, 0.168, 3.848 - 0.746 * abs(k), HONEY)
        m.box(0.464 * k, -2.631, 2.267, 0.341, 0.133, 0.288, BRASS)
    m.box(0.0, 2.307, 4.197, 0.675, 0.331, 4.04, BRASS, cut=0.108)
    m.box(0.0, 2.468, 4.08, 0.326, 0.117, 3.31, IVORY)


def lightwell(q, width, tag, spans):
    """Set closed offices between structural bays on two storeys.

    Each span gives its centre, width and the number of panes on the two
    floors. Outside, the upper lights straddle the apex of each brace.
    """
    q.box(0.0, 0.014, 5.407, width, 0.347, 10.726, INK)
    for i, (centre, span, *counts) in enumerate(spans):
        for j, columns in enumerate(counts):
            pitch = span / columns
            z = 3.993 + 4.503 * j
            for k in range(columns):
                x = centre + (k + 0.5 - columns * 0.5) * pitch
                panes.window(
                    q,
                    x,
                    -0.196,
                    z,
                    pitch - 0.18,
                    3.95,
                    (5 * tag + 3 * k + 7 * j + i) % 16,
                    (tag + k + 2 * j) % 4,
                )
                if k:
                    q.box(x - 0.5 * pitch, -0.26, z, 0.113, 0.413, 4.251, ALLOY)
        for u in (-0.5, 0.5):
            q.box(centre + u * span, -0.221, 6.214, 0.238, 0.601, 8.584, SLATE, True)
    for z, depth, h, coat in (
        (0.548, 2.16, 1.067, SPAR),
        (0.762, 2.442, 0.177, BRASS),
        (1.426, 1.51, 0.82, SLATE),
        (6.2, 1.01, 0.305, BRASS),
        (10.491, 1.36, 0.461, PEARL),
    ):
        q.box(0.0, -depth * 0.426, z, width + 0.04, depth, h, coat, h > 0.4)


def wing(q, sector):
    for sign in (-1.0, 1.0):
        p = q.moved(side=sign)
        for i, x in enumerate((16.0, 40.0, 64.0)):
            pier(p.moved(x, -85.649), i)
        lightwell(
            p.moved(39.5, -86.5, LOW),
            52.98,
            sector + 2 * (sign > 0),
            [(-11.5, 20.782, 4, 3), (12.5, 20.782, 4, 3)],
        )
        for x in (16.0, 40.0, 64.0):
            # A load path from the rib through the curb storeys.
            p.box(x, -87.19, 15.849, 2.346, 2.773, 11.532, SLATE, True, cut=0.583)
            for u in (-0.746, 0.746):
                p.box(x + u, -88.612, 16.333, 0.226, 0.42, 10.251, BRASS)
        for x in (28.0, 52.0):
            # Deep spline running across the glazed frontage. Small
            # horizontal screens alternate with the larger shoulder fins.
            for side in (-1.0, 1.0):
                a = (x + side * 9.59, -88.17, 11.039)
                b = (x + side * 0.401, -88.41, 21.627)
                p.beam(a, b, 0.723, PEARL, depth=0.823, solid=True)
                p.beam(
                    (a[0] + side * 0.277, -88.642, 11.039),
                    (b[0] + side * 0.277, -88.882, 21.627),
                    0.216,
                    BRASS,
                )
            for j in range(3):
                p.box(x, -87.596, 13.41 + j * 0.473, 9.16 - j * 0.618, 2.36, 0.148, ALLOY)
        # This beam carries the end of the corner arcade past the last post.
        p.box(39.5, -86.042, 10.791, 52.978, 5.716, 1.166, BLUE, True)
        p.box(39.5, -88.874, 10.561, 52.811, 0.258, 0.292, BRASS)
        p.box(39.5, -86.06, 10.143, 52.558, 0.41, 0.174, IVORY)
        for i in range(6):
            p.box(20.0 + 8 * i, -78.28, 10.476, 7.06, 9.04, 0.608, DARK, cut=0.893)
            p.box(20.0 + 8 * i, -77.4, 10.108, 4.137, 0.385, 0.236, ALLOY, cut=0.116)
            p.box(20.0 + 8 * i, -77.4, 9.969, 3.76, 0.19, 0.103, HONEY)
        # Public lounge light over the enclosed upper club.
        lightwell(
            p.moved(13.0, -55.75, LOW, yaw=-90.0),
            61.474,
            sector + 3,
            [(-16.80, 18.163, 3, 3), (0.21, 9.621, 2, 2), (15.965, 15.593, 2, 2)],
        )
        p.box(12.684, -55.62, 12.445, 0.654, 60.39, 0.244, BRASS)
    # Frame one corner per quadrant. The angled face turns around the atrium.
    lightwell(q.moved(19.0, -19.0, LOW, yaw=-135.0), 16.966, sector, [(0.0, 16.304, 3, 3)])
