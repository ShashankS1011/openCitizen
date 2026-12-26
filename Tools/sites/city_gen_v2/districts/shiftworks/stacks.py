"""Open recuperators, inspection decks and inclined cowls on the hot stacks.

The buried cooling equipment sits *inside* four unbroken 140 m curtain
strips. Pick up loads on their front faces. Preserve the octagonal flues,
mast, split between stacks and the original bevelled hood silhouettes.
"""

from __future__ import annotations

from math import atan, degrees, sin, tau

from . import millwork, downcomers


def intake(p, paint):
    """Fold the blank lower plate into a hooded intake, between two wall cleats."""
    q = p.moved(y=-30.5, z=34.0)
    for hand in (-1, 1):
        # Inclination 1:17. Keep both returns outside the plate at x = +/-11.
        q.box(hand * 12.054, 0.252, 0.0, 1.111, 1.862, 6.693, p.slate, True, cut=0.14)
        q.box(hand * 12.054, -0.986, 0.0, 0.836, 1.682, 7.156, paint, True, cut=0.204)
        q.box(hand * 11.942, -1.822, 0.0, 0.184, 0.173, 5.286, p.trim)
    q.box(0.0, -0.502, 0.0, 24.316, 0.765, 6.745, p.graphite, True)
    for x in (-8.0, 0.0, 8.0):
        millwork.cowl(q, x, 0.0, 7.61, 5.786, 1.065, p.steel, n=8)
        for hand in (-1, 1):
            q.beam(
                (x + hand * 3.336, -1.196, -2.877),
                (x + hand * 2.071, -1.692, 2.884),
                0.206,
                p.slate,
                depth=0.343,
            )
    q.box(0.0, -1.0, 3.284, 25.712, 1.81, 0.653, paint, True, cut=0.24)
    q.box(0.0, -1.444, -3.116, 25.168, 1.463, 0.596, p.steel, True, cut=0.225)


def control(p, paint, seed):
    """A long, insulated watch room on the 6.5 metre header between flues."""
    q = p.moved(y=-22.0, z=196.0)
    for hand in (-1, 1):
        q.box(hand * 10.433, -1.153, 0.0, 1.511, 2.391, 5.972, p.slate, True, cut=0.207)
        q.beam((hand * 10.566, -1.993, -2.627), (hand * 10.33, -3.564, 2.642), 0.6, paint, solid=True)
    q.box(0.0, -1.356, 0.006, 20.847, 2.031, 5.373, p.darkport, True)
    for i in range(3):
        millwork.room(q, (i - 1) * 6.334, 0.249, 6.167, 3.862, 2.565, seed + i, trim=p.steel)
    q.box(0.0, -2.357, 2.607, 22.155, 3.851, 0.645, paint, True, cut=0.316)
    q.box(0.0, -2.526, -2.272, 21.283, 3.812, 0.507, p.slate, True, cut=0.365)
    millwork.rail(q, 0.0, -2.036, 20.62, 4.19, p.trim)
    for i in (-2, -1, 0, 1, 2):
        q.box(i * 3.908, -4.138, 2.176, 2.841, 0.258, 0.232, p.graphite)
        q.box(i * 3.908, -4.267, 2.188, 1.861, 0.142, 0.077, p.lit)


def deck(p, z, seed, paint):
    """Sealed instrument room over a sloped return, and its maintenance balcony."""
    q = p.moved(z=z)
    q.box(0.0, -1.646, 0.0, 13.362, 3.362, 4.91, p.slate, True, cut=0.721)
    for hand in (-1, 1):
        millwork.room(q, hand * 2.677, 0.183, 5.257, 3.511, 3.526, seed + hand)
        q.beam(
            (hand * 5.464, -0.45, -4.917), (hand * 5.326, -4.142, -1.964), 0.588, p.trim, solid=True
        )
    q.box(0.0, -2.517, -2.134, 13.811, 4.467, 0.491, p.graphite, True, cut=0.285)
    q.box(0.0, -2.058, 2.216, 13.859, 4.166, 0.473, paint, True, cut=0.426)
    millwork.rail(q, 0.0, -1.921, 12.846, 4.418, p.trim)


def pier(p, paint, high):
    """Hang a pair of battens far enough out for the old grilles to breathe."""
    for hand in (-1, 1):
        x = 6.434 * hand
        p.box(x, -2.728, 118.0, 0.654, 0.628, 138.0, p.slate, True, cut=0.094)
        p.box(x, -3.041, 118.0, 0.343, 0.181, 137.283, paint)
        if high:
            p.drum(x, -3.363, 118.0, 0.354, 0.354, 136.71, p.oxide, n=10, solid=True)
        for i in range(8):
            z = 51.876 + i * 18.66
            p.box(x, -3.09, z, 1.021, 1.478, 0.537, p.steel, True, cut=0.129)
    for z in (49.024, 187.017):
        p.box(0.0, -1.771, z, 13.846, 3.621, 1.332, p.graphite, True, cut=0.382)


def exchanger(p, low, high, paint, hand):
    """Finned hot face. Each jacket has its own shutoff and return spout."""
    h = high - low
    q = p.moved(z=(low + high) * 0.5)
    q.box(0.0, -0.627, 0.0, 10.782, 1.323, h, p.graphite, True)
    q.box(0.0, -1.358, 0.0, 9.604, 0.514, h - 1.218, p.black, True)
    for j in range(7):
        x = (j - 3) * 1.277
        q.box(x, -1.627, 0.0, 0.162, 0.169, h - 2.197, p.amber if j % 3 == 0 else p.bronze)
    count = max(7, round(h / 1.81))
    for j in range(count):
        z = (j + 0.5 - count * 0.5) * (h - 1.614) / count
        q.moved(y=-1.972, z=z).pitched(21.0).box(0.0, 0.0, 0.0, 9.941, 1.036, 0.292, p.steel)
    for end in (-1, 1):
        q.box(0.0, -1.835, end * (h * 0.5 - 0.548), 11.72, 2.22, 1.04, paint, True, cut=0.302)
    side = hand * 4.535
    q.drum(side, -2.794, 0.0, 0.58, 0.58, h - 0.445, p.bronze, n=10, solid=True)
    for i in range(4):
        z = (i - 1.5) * h * 0.252
        q.ring(side, -2.794, z, 0.764, 0.764, 0.246, 0.396, p.trim, segments=10)
    p.cable(
        [
            (side, -2.794, low + 1.624),
            (side, -3.967, low + 1.624),
            (side - hand * 0.773, -3.967, low + 1.053),
            (-side, -3.967, low + 1.053),
            (-side, -2.119, low + 1.053),
        ],
        0.586,
        p.oxide,
        n=10,
    )
    q.beam((-hand * 5.293, -1.182, -h * 0.5), (-hand * 5.293, -2.963, h * 0.5), 0.592, p.slate)


def reactor(p, low, high, paint, hand):
    """A narrow condensation column with a laced shield and pressure bands."""
    h = high - low
    q = p.moved(z=(low + high) * 0.5)
    q.box(0.0, -0.552, 0.0, 10.984, 1.172, h, p.darkport, True, cut=0.351)
    q.drum(0.0, -2.048, 0.0, 4.309, 1.845, h - 0.651, p.trim, n=14, solid=True)
    for i in range(5):
        z = (i - 2) * h * 0.218
        q.ring(
            0.0,
            -2.048,
            z,
            4.656,
            1.999,
            0.493,
            0.891,
            paint if i in (0, 4) else p.graphite,
            segments=14,
            solid=True,
        )
        if i % 2:
            q.ring(0.0, -2.048, z + 0.704, 4.351, 1.912, 0.228, 0.141, p.amber, segments=14)
    for x in (-2.366, 2.366):
        q.drum(x, -3.526, 0.0, 0.186, 0.186, h - 0.53, p.brass, n=8)
    for side in (-1, 1):
        q.box(side * 5.304, -1.559, 0.0, 0.893, 2.09, h - 0.513, p.slate, True)
        q.drum(side * 5.304, -2.758, 0.0, 0.515, 0.515, h - 0.497, p.oxide, n=8, solid=True)
        for end in (-1, 1):
            q.box(
                side * 3.055,
                -1.993,
                end * (h * 0.5 - 0.444),
                5.807,
                3.877,
                0.823,
                p.graphite,
                True,
                cut=0.211,
            )
    for i in range(2):
        s = hand if i else -hand
        a = (s * 5.29, -2.875, (i - 1) * h * 0.48)
        b = (-s * 5.29, -2.875, i * h * 0.48)
        mid = (0.0, -4.426, (i - 0.5) * h * 0.48)
        q.beam(a, mid, 0.436, p.slate)
        q.beam(mid, b, 0.436, p.slate)


def column(p, style, side, paint):
    # The east and west curtain strips recede by 8.20 m in 140; the other
    # two recede by 7.20 m. Anchor on that batter, never on their AABB.
    radius, retreat = (30.8, 8.2) if side % 2 else (27.8, 7.2)
    q = p.moved(yaw=90.0 * side).moved(y=-radius, z=48.0)
    q = q.pitched(-degrees(atan(retreat / 140.0))).moved(z=-48.0)
    pressure = (style == "purge") == (side % 2 == 0)
    pier(q, paint, pressure)
    # Leave open each 11 m slot containing a real vent and hot intake.
    for i, (low, high) in enumerate(
        ((50.2, 69.35), (82.0, 111.42), (124.14, 153.47), (166.17, 186.0))
    ):
        if i in (1, 2):
            if (i == 1) == pressure:
                deck(q, low + 5.25, 8 * side + 3 * i, paint)
                low += 8.271
            else:
                deck(q, high - 2.72, 8 * side + 3 * i, paint)
                high -= 8.041
        unit = (
            reactor
            if (pressure and i != (side + 1) % 4) or (not pressure and i == side)
            else exchanger
        )
        unit(q, low, high, paint, 1 if i % 2 else -1)


def hood(p, style, paint, hand):
    """Follow the real 16° split cap at each bearing. Leave the central mast open."""
    q = p.moved(12.5 * hand, 2.5, 234.5).pitched(16.0).moved(y=-2.25, z=3.75)
    if style == "purge":
        q.drum(0.0, 0.0, 0.193, 7.374, 7.374, 0.476, p.black, n=28, solid=True)
        q.ring(0.0, 0.0, 0.761, 7.677, 7.677, 0.615, 1.044, p.trim, 28, True)
        q.ring(0.0, 0.0, 0.491, 6.602, 6.602, 0.372, 0.218, p.amber, 28)
        q.drum(0.0, 0.0, 0.912, 2.117, 2.117, 1.304, p.slate, n=14, solid=True)
        q.drum(0.0, 0.0, 1.636, 1.113, 1.113, 0.601, paint, n=12)
        for j in range(18):
            a = j * tau / 18
            v = q.moved(yaw=360.0 * j / 18.0)
            v.beam((1.751, 0.0, 0.953), (5.932, 1.642, 0.742), 0.386, p.steel, depth=0.608)
            z = 0.77 - 0.549 * sin(a)
            v.box(7.224, 0.0, 1.182 + z * 0.5, 1.344, 0.324, z + 0.263, paint)
    else:
        q.box(0.0, 0.15, 0.23, 15.691, 14.114, 0.514, p.slate, True, cut=1.982)
        for end in (-1, 1):
            v = q.moved(x=end * 3.727)
            v.box(0.0, 0.0, 0.516, 6.562, 13.13, 0.422, p.darkport, True, cut=1.361)
            v.rim(0.0, 0.0, 0.558, 6.674, 13.35, 0.439, 1.512, 0.529, p.trim)
            for j in range(9):
                height = 0.582 + 0.108 * (8 - j)
                v.moved(y=(j - 4) * 1.301, z=0.743 + height * 0.355).pitched(-24.0).box(
                    0.0, 0.0, 0.0, 6.103, 1.081, height, p.steel if j % 3 else paint
                )
    for z in (5.921, 7.318):
        q.box(0.0, z + 2.846, 0.445, 12.921, 1.251, 0.966, p.graphite, True, cut=0.254)
        q.box(0.0, z + 2.846, 0.894, 12.831, 0.373, 0.204, paint)


def build(p, style):
    paint = p.oxide if style == "purge" else p.blue
    intake(p, paint)
    downcomers.pipes(p, paint, style)
    downcomers.fins(p, paint, style)
    downcomers.base(p, style, paint)
    control(p, paint, 2 if style == "purge" else 7)
    for side in range(4):
        column(p, style, side, paint)
    for hand in (-1, 1):
        hood(p, style, paint, hand)
