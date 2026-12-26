"""Occupied terraces on the three battered factory shells.

The original sill strips are almost completely in front of their windows.
Seat the galleries on the face of the strips, leave the amber reveal below
the windows, and stop short of each rolled corrugated hood. Keep the
bottom storey clear of factory wall services and the two skywalks.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import atan, degrees, ceil

from . import millwork, rooftops, shafts


@dataclass(frozen=True)
class Step:
    foot: float
    height: float
    across: float
    depth: float
    belt: float
    half: float
    floors: tuple
    vents: float

    def wall(self, z):
        return self.depth - (z - self.foot) / self.height


STEPS = (
    Step(8.0, 30.0, 37.0, 27.0, 27.02, 28.11, (22.1, 33.1), 12.96),
    Step(38.0, 28.0, 31.0, 23.0, 23.18, 23.52, (41.1, 51.1, 61.1), 11.04),
    Step(66.0, 26.0, 25.0, 19.0, 19.34, 18.96, (69.1, 78.1, 87.1), 9.12),
)


def passage(p, width, seed, paint, style, hand):
    """Private gallery with a steel parapet, directly beneath the sun visor."""
    millwork.room(p, 0.0, 1.57, width - 0.32, 2.81, 0.739, seed)
    depth = 2.165 if style == "loom" else 2.04
    millwork.rail(p, 0.0, 0.166, width - 0.214, depth, paint)
    if style == "loom" and seed % 6 == 0:
        for side in (-1, 1):
            p.box(side * (width * 0.5 - 0.184), -depth, 1.579, 0.14, 0.133, 2.87, p.steel)
        millwork.linen(p, 0.0, 2.89, width - 0.34, depth, seed)
    elif seed % 5 == 1 or style == "cistern":
        millwork.grow(p, 0.065 * width * hand, -depth - 0.215, 0.164, width * 0.63, seed)
    else:
        # Stacking shutters. The hour a bay catches sun is legible in its angle.
        h = width * 0.5 - 0.422
        for i in range(4):
            p.moved((h - i * 0.342) * hand, -1.18, yaw=hand * (18 + seed % 21)).box(
                0.0, 0.0, 1.58, 0.149, 0.88, 2.86, p.bronze if i else paint
            )
    p.box(0.0, -1.477, 3.004, width - 0.085, 1.852, 0.145, p.slate)
    if seed % 2:
        p.box(0.0, -2.46, 2.917, width - 0.184, 0.19, 0.331, paint)


def prow(p, width, seed, paint, hand):
    """The kiln block alternates enclosed sawtooth bays with open balconies."""
    depth = 1.788
    p.box(0.0, -1.095, 1.55, width - 0.136, 1.37, 2.765, p.graphite, True)
    # Two cheeks of one prow. Keep the joint clear of the narrow pilaster.
    for side in (-1, 1):
        q = p.moved((width * 0.25 - 0.077) * side, -depth, yaw=side * 11.0)
        millwork.room(q, 0.0, 1.586, width * 0.5 - 0.12, 2.544, 0.21, seed + side, trim=p.brass)
        q.box(0.0, -0.09, 0.376, width * 0.5, 0.4, 0.421, p.slate)
        q.box(0.0, -0.174, 2.886, width * 0.5, 0.469, 0.318, paint if side == hand else p.slate)
    p.box(0.0, -1.952, 1.555, 0.163, 0.858, 2.746, p.trim, True)
    p.box(0.0, -2.369, 1.536, 0.066, 0.086, 1.861, paint)
    p.box(0.0, -1.353, 2.984, width - 0.058, 1.912, 0.162, p.graphite)


def winter(p, width, seed, paint):
    """Enclosed winter balcony with a shaded reservoir and a suspended bed."""
    p.box(0.0, -0.844, 1.548, width - 0.12, 0.878, 2.768, p.graphite, True)
    millwork.room(p, 0.0, 1.723, width - 0.23, 2.228, 1.499, seed, trim=p.hull)
    p.box(0.0, -1.678, 0.512, width - 0.16, 0.85, 0.705, p.trim, True, cut=0.138)
    millwork.grow(p, 0.0, -1.891, 0.83, width - 0.47, seed)
    for sign in (-1, 1):
        u = sign * (width * 0.5 - 0.243)
        p.beam((u, -2.004, 0.44), (u, -2.283, 2.981), 0.161, paint, depth=0.202)
        p.beam((u, -1.285, 2.559), (u, -2.268, 2.906), 0.108, p.trim)
    p.box(0.0, -1.432, 2.969, width - 0.05, 2.08, 0.236, paint, cut=0.081)
    p.box(0.0, -2.321, 2.807, width - 0.28, 0.199, 0.124, p.graphite)


def common(p, paint, style):
    """Cantilever the common room beyond the old 16 x 3.8 metre blank plate."""
    p.box(0.0, -0.998, 1.572, 17.71, 1.153, 2.826, p.graphite, True)
    p.box(0.0, -1.623, 2.207, 17.81, 0.597, 4.104, p.black, True)
    for hand in (-1, 1):
        millwork.room(p, hand * 4.112, 2.065, 7.864, 3.324, 2.15, 18 + hand, trim=paint)
        p.box(8.421 * hand, -2.087, 2.183, 0.674, 0.56, 4.05, p.slate, True, cut=0.111)
        p.box(8.418 * hand, -2.384, 2.311, 0.27, 0.11, 3.211, paint)
    p.box(0.0, -1.954, 4.254, 18.143, 1.074, 0.284, paint, True, cut=0.191)
    p.box(0.0, -2.287, 3.932, 17.052, 0.32, 0.267, p.graphite)
    p.box(0.0, -2.327, 0.341, 17.888, 0.912, 0.362, p.slate, True)
    p.box(0.0, -2.107, 2.088, 0.262, 0.501, 3.727, p.steel)
    h = 3.83 if style == "loom" else 3.021
    for i in range(-3, 4):
        x = i * 2.371
        p.beam((x - 0.581, -2.20, 3.993), (x + 0.137, -2.598, h - 0.922), 0.141, paint)
        p.beam((x + 0.137, -2.598, h - 0.922), (x + 0.137, -2.09, h - 0.922), 0.081, p.trim)


def storey(p, step, seed, style, paint, public):
    """Drawing origin on the flat back of a single measured belt."""
    if public:
        p.box(0.0, -1.314, 0.121, 18.38, 2.693, 0.118, p.slate, True)
        common(p, paint, style)
    for at, (start, end) in enumerate(shafts.wings(step, style, public)):
        length = end - start
        mid = (end + start) * 0.5
        p.box(mid, -1.314, 0.121, length + 0.128, 2.693, 0.118, p.slate, True)
        p.box(mid, -2.664, 0.09, length + 0.207, 0.187, 0.282, p.graphite)
        p.box(mid, -2.77, 0.088, length - 0.147, 0.07, 0.074, paint)
        count = ceil(length / 7.818)
        width = length / count
        for i in range(count):
            x = start + width * (i + 0.5)
            side = -1 if x < 0 else 1
            q = p.moved(x=x)
            s = seed + 11 * i + 19 * at
            if style == "kiln" and s % 4:
                prow(q, width, s, paint, side)
            elif style == "cistern" and s % 5 > 1:
                winter(q, width, s, paint)
            else:
                passage(q, width, s, paint, style, side)
            if i == count - 1 or (s % 3 == 0 and i > 0):
                p.box(
                    x + side * (width * 0.5 - 0.109),
                    -1.28,
                    1.553,
                    0.204,
                    1.742,
                    2.79,
                    p.graphite,
                    True,
                )
            if (s + i) % 4 == 1:
                p.box(x, -2.775, 0.086, width * 0.56, 0.078, 0.039, p.lit)


def infill(p, step, z, seed, style, paint):
    """Quiet recessed bays in selected stretches of the deeper spandrels."""
    q = p.moved(y=-step.wall(z), z=z).pitched(-degrees(atan(1.0 / step.height)))
    left = 1 if seed % 3 else -1
    count = 2 if style == "loom" else 3
    gap = (step.half * 2 - 1.29) / count
    for i in range(count):
        r = q.moved(x=(i + 0.5 - count * 0.5) * gap)
        if i == seed % count and style != "cistern":
            # Louvered return between the occupied rooms.
            width = min(11.611, gap - 1.0)
            r.box(0.0, -0.18, 1.401, width + 0.271, 0.412, 2.974, p.graphite, True)
            millwork.cowl(r, 0.0, 1.409, width, 2.753, 0.506, p.steel, n=6)
            continue
        n = round(gap / 6.55)
        w = (gap - 0.78) / n
        r.box(0.0, -0.036, 1.297, gap - 0.657, 0.125, 2.79, p.graphite, True)
        for j in range(n):
            x = (j + 0.5 - n * 0.5) * w
            millwork.room(r, x, 1.306, w - 0.143, 2.452, 0.27, seed + j * i + 1)
            if (j + i + seed) % 2 == 1:
                r.box(x + (w * 0.5 - 0.48) * left, -0.366, 1.295, 0.681, 0.235, 2.39, p.trim)
        r.box(0.0, -0.505, 2.662, gap - 0.6, 1.071, 0.174, p.steel if i % 2 else paint)
        for hand in (-1, 1):
            x = (gap * 0.5 - 0.622) * hand
            r.beam((x, -0.18, 1.822), (x, -0.963, 2.678), 0.104, p.graphite)


def flank(p, step, seed, style, paint):
    """Fill between the actual three pipe runs on the ends of each terrace."""
    bottom = max(step.foot + 2.0, 16.54)
    top = step.foot + step.height - 1.46
    height = top - bottom
    radius = step.across - 1.25 * (bottom - step.foot) / step.height
    width = step.vents - 2.87
    q = p.moved(y=-radius, z=bottom).pitched(-degrees(atan(1.25 / step.height)))
    n = round(height / 5.27)
    for hand in (-1, 1):
        r = q.moved(x=0.5 * step.vents * hand)
        r.box(0.0, -0.122, height * 0.5, width, 0.303, height, p.graphite, True)
        for end in (-1, 1):
            x = (width * 0.5 - 0.161) * end
            r.box(x, -1.118, height * 0.5, 0.39, 2.116, height, p.slate, True, cut=0.11)
            r.box(x, -2.201, height * 0.5, 0.198, 0.14, height - 0.22, paint)
        r.box(0.0, -0.56, height * 0.5, width - 0.5, 0.814, height - 0.158, p.darkport, True)
        for j in range(n):
            z = (j + 0.5) * height / n
            w = min(width - 0.78, 7.9)
            steel = paint if j % 2 else p.graphite
            if j == ((seed + hand) % n):
                millwork.cowl(r, 0.0, z, w, 3.39, 1.121, steel, n=7)
            else:
                millwork.room(r, 0.0, z, w, 3.42, 1.145, seed + j * 5 + hand)
            r.box(0.0, -1.124, z - 1.891, width - 0.306, 2.016, 0.365, p.steel, True)
            sign = hand if j % 2 else -hand
            if style == "loom" or (style == "kiln" and j % 2):
                r.beam(
                    (sign * (-width * 0.5 + 0.213), -2.015, z - height * 0.5 / n),
                    (sign * (width * 0.5 - 0.213), -2.015, z + height * 0.5 / n),
                    0.344,
                    steel,
                )
            else:
                for i in range(4):
                    x = (width * 0.5 - 0.692 - 0.562 * i) * sign
                    r.moved(x, -1.757, z, yaw=sign * 21.0).box(
                        0.0, 0.0, 0.0, 0.235, 1.16, 3.762, steel
                    )


def build(p, style):
    paint = {"loom": p.red, "kiln": p.orange, "cistern": p.blue}[style]
    for j, step in enumerate(STEPS):
        for side in (0, 1):
            seed = j * 19 + side * 13 + {"loom": 2, "kiln": 4, "cistern": 7}[style]
            q = p.moved(yaw=180.0 * side)
            for i, floor in enumerate(step.floors):
                storey(
                    q.moved(y=-step.belt, z=floor),
                    step,
                    seed + 5 * i,
                    style,
                    paint,
                    public=not side and j == 0 and i == 1,
                )
                if i or not j:
                    z = 16.688 if i == 0 else 0.5 * (floor + step.floors[i - 1]) + 1.004
                    infill(q, step, z, seed + i, style, paint)
            shafts.shoulder(q, step, style, paint, -1)
            if style != "loom":
                shafts.shoulder(q, step, style, paint, 1)
            shafts.mount(q, step, style, paint, seed, not side and j == 0)
            flank(q.moved(yaw=90.0), step, seed, style, paint)
    rooftops.build(p, style, paint)
