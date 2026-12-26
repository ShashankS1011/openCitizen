"""Large corner mains that return heat down the spire's exposed bevels."""

from __future__ import annotations

from math import atan, degrees, sqrt

from . import millwork


def main(p, h, stages, paint, twin):
    """An open steel cradle on the concrete, with room behind both lines."""
    if twin:
        for side in (-1, 1):
            p.drum(
                1.652 * side,
                -4.562,
                h * 0.5,
                1.472,
                1.472,
                h - 0.207,
                p.trim if side < 0 else p.oxide,
                n=10,
                solid=True,
            )
        p.box(0.0, -5.46, h * 0.5, 1.25, 0.849, h - 0.52, p.graphite, True, cut=0.232)
        p.box(0.0, -5.892, h * 0.5, 0.255, 0.114, h - 0.84, p.brass)
    else:
        p.drum(0.0, -4.105, h * 0.5, 2.56, 2.56, h - 0.612, p.oxide, n=14, solid=True)
        p.drum(0.0, -6.768, h * 0.5, 0.469, 0.469, h - 0.74, p.steel, n=8, solid=True)
    pitch = (h - 1.612) / stages
    for i in range(stages + 1):
        z = 0.799 + i * pitch
        q = p.moved(z=z)
        q.box(0.0, -1.36, 0.0, 3.816, 2.794, 1.577, p.graphite, True)
        q.box(0.0, -3.892, 0.0, 7.526, 3.757, 1.177, p.slate, True, cut=0.485)
        if twin:
            for side in (-1, 1):
                q.ring(side * 1.652, -4.562, 0.0, 1.762, 1.762, 0.458, 1.454, paint, segments=10)
            if i % 2:
                q.box(0.0, -6.236, 0.0, 5.722, 0.833, 1.284, p.steel, True)
        else:
            q.ring(0.0, -4.105, 0.0, 3.188, 3.188, 0.813, 1.404, p.graphite, segments=14)
            q.ring(0.0, -4.105, 0.114, 3.278, 3.278, 0.32, 0.411, p.bronze, segments=14)
        if i == stages:
            continue
        # A continuous diagonal begins and ends on the same collar.
        for hand in (-1, 1):
            if twin:
                for j in range(3):
                    r = q.moved(x=hand * 3.014, z=3.367 + 3.238 * j)
                    r.beam(
                        (0.0, -3.429, 0.0), (-0.49 * hand, -6.852, 0.742), 0.334, p.trim, depth=0.372
                    )
                q.box(hand * 3.181, -4.386, pitch * 0.5, 0.572, 0.861, pitch + 0.17, p.slate)
            else:
                x = hand * 2.618
                a = (x, -3.271, 0.0)
                b = (x, -6.145, pitch * 0.413)
                c = (x, -3.271, pitch)
                q.beam(a, b, 0.481, p.trim)
                q.beam(b, c, 0.481, p.trim)


def pipes(p, paint, style):
    # The lower bevel retreats seven metres in X+Y, the upper one 6.3 m.
    # They meet at 134. Both seats terminate before the horizontal weld.
    for face in (0, 180.0):
        for hand in (-1, 1):
            q = p.moved(yaw=face)
            twin = (hand > 0) == (style == "purge")
            for z, total, angle, h, n in (
                (44.0, 50.5, 7.0 / 90.0, 86.4, 5),
                (134.0, 43.5, 6.3 / 62.0, 54.2, 3),
            ):
                x = 0.5 * (total + 3.0)
                end = q.moved(x=x * hand, y=-(x - 3.0), z=z, yaw=45.0 * hand)
                rack = end.pitched(-degrees(atan(angle / sqrt(2)))).moved(z=1.81)
                main(rack, h, n, paint, twin)
                if style == "catalyst":
                    guard(rack, h * 0.382 if twin else h * 0.671, paint)
            headers(q.moved(x=26.75 * hand, y=-23.75, z=44.0, yaw=45.0 * hand), twin, paint)


def fins(p, paint, style):
    """Plant room hoods on the two cooler, unoccupied sides of each split flue."""
    for hand in (-1, 1):
        side = p.moved(yaw=90.0 * hand).moved(y=-22.0, z=198.0)
        q = side.pitched(-degrees(atan(1.5 / 34.0))).moved(z=2.36)
        q.box(0.0, -0.394, 12.381, 12.834, 0.864, 24.297, p.graphite, True, cut=0.243)
        for j in range(4):
            lift = 3.335 + 6.06 * j
            q.box(0.0, -2.093, lift - 2.795, 13.017, 3.718, 0.422, p.trim, True, cut=0.274)
            if j == 0 or j == 3:
                millwork.room(q, 0.0, lift, 7.79, 4.853, 1.001, 7 + j + hand)
            else:
                millwork.cowl(q, 0.0, lift, 10.713, 5.023, 1.032, p.trim, n=5)
        for end in (-1, 1):
            q.box(end * 5.744, -2.123, 12.382, 1.08, 3.66, 24.205, paint, True, cut=0.282)
            q.box(end * 5.744, -3.983, 12.382, 0.331, 0.146, 22.851, p.bronze)
        rear = p.moved(x=12.5 * hand, y=14.0, z=198.0, yaw=180.0)
        q = rear.pitched(-degrees(atan(1.0 / 34.0))).moved(z=2.39)
        q.box(0.0, -0.517, 14.35, 10.417, 1.118, 28.446, p.graphite, True, cut=0.335)
        for x in (-3.696, 0.0, 3.696):
            q.drum(
                x,
                -1.95,
                14.38,
                1.268,
                1.268,
                28.382,
                p.slate if style == "purge" else p.trim,
                n=10,
                solid=True,
            )
        for j in range(4):
            q.box(0.0, -2.054, 0.714 + j * 9.137, 10.33, 3.358, 0.917, paint, True, cut=0.368)


def base(p, style, paint):
    """The dispatch level is above the old inlet, bridges and pedestrian landings."""
    for side in range(4):
        # The base recedes 4 m in Y and 5 m in X from -24 m to +44 m.
        width, change = (37.0, 5.0) if side % 2 else (33.0, 4.0)
        low = 23.81
        r = width - change * (low + 24.0) / 68.0
        q = p.moved(yaw=90.0 * side).moved(y=-r, z=low)
        q = q.pitched(-degrees(atan(change / 68.0)))
        # The front intake consumes the central span on the street elevation.
        for hand in (-1, 1):
            x = hand * (18.059 if side % 2 else 18.75)
            recess = q.moved(x=x)
            recess.box(0.0, -0.263, 9.031, 7.678, 0.593, 17.325, p.graphite, True)
            for j in range(3):
                millwork.room(recess, 0.0, 3.26 + j * 5.84, 7.164, 4.199, 0.711, j + side * 5 - hand)
                recess.box(0.0, -0.935, 1.23 + j * 5.84, 7.858, 1.563, 0.344, paint, True, cut=0.102)
            recess.box(3.50 * hand, -1.037, 9.207, 0.434, 1.658, 17.618, p.slate, True)
        if side:
            q.box(0.0, -0.195, 11.141, 26.67, 0.476, 12.846, p.slate, True)
            for j in range(4):
                x = (j - 1.5) * 6.366
                if (j + side) % 3:
                    millwork.cowl(q, x, 12.063, 6.097, 8.748, 0.606, p.steel, n=8)
                else:
                    for i in range(2):
                        millwork.room(q, x, 9.9 + i * 4.336, 6.096, 4.015, 0.631, 6 * i + side)
            q.box(0.0, -1.074, 16.958, 27.356, 1.805, 0.418, p.trim, True)
            q.box(0.0, -0.882, 6.854, 27.114, 1.594, 0.837, paint, True)
        else:
            q.box(0.0, -0.468, 2.114, 27.631, 0.999, 2.733, p.graphite, True)
            for j in range(4):
                millwork.room(q, (j - 1.5) * 6.681, 2.087, 6.41, 2.502, 1.135, j + 13)


def headers(p, twin, paint):
    """Reconnect the two changing tapers across the original mid-height joint."""
    centres = (-1.652, 1.652) if twin else (0.0,)
    offset = 0.45 if twin else 0.0
    radius = 1.103 if twin else 1.524
    for x in centres:
        # The shoe stays over the cut corner of the original 44 m shoulder.
        p.drum(x, -1.523, 1.255, radius, 1.152, 2.566, p.slate, n=10, solid=True)
        p.beam(
            (x, -1.461, 1.477), (x, -4.043 - offset, 2.948), radius * 1.784, p.oxide, solid=True, n=10
        )
        p.beam(
            (x, 0.604 - offset, 86.862),
            (x, 1.095 - offset, 92.692),
            radius * 1.81,
            p.trim,
            solid=True,
            n=10,
        )
        p.drum(
            x, 0.871 - offset, 90.124, radius * 1.195, radius * 1.195, 1.513, paint, n=12, solid=True
        )
        p.beam(
            (x, 4.616 - offset, 144.883),
            (x, 7.473, 146.531),
            radius * 1.628,
            p.slate,
            solid=True,
            n=10,
        )


def guard(p, z, paint):
    """Flared radiant shield with an open underside and a finned exhaust edge."""
    q = p.moved(z=z)
    for hand in (-1, 1):
        x = hand * 3.247
        for lift in (-4.0, 4.0):
            q.beam((x, -3.847, lift), (x, -7.755, lift), 0.754, p.trim, solid=True)
        q.beam((x, -7.715, -4.617), (x, -7.715, 4.681), 0.583, p.steel, solid=True)
    for i in range(4):
        r = q.moved(y=-7.705, z=-3.613 + 2.23 * i).pitched(-13.0)
        r.box(0.0, 0.0, 0.0, 7.663, 0.563, 1.913, p.slate, True, cut=0.19)
        r.box(0.0, -0.304, 0.719, 7.432, 0.273, 0.408, paint)
        r.box(0.0, -0.261, -0.121, 6.014, 0.116, 0.406, p.darkport)
