"""Street-level equipment on the pressure wall, built in its sloping frame.

Positive X follows the street, Y climbs the concrete, Z points outwards.
The shoulder webs, cabinets and pipe guards seat independently on the
original wall. Material transitions follow the joints of the cast pieces.
"""

from __future__ import annotations

from math import sqrt
from ...urban_blocks.fabrication import GRATE
from ..footings.relief import rib


def coupling(p, a, b, d, metal):
    """A compression joint with captive shoulders at both ends."""
    q = p.along(a, b)
    h = sum((u - v) ** 2 for u, v in zip(a, b)) ** 0.5
    q.lathe([(0.0, 0.56 * d), (0.18 * h, 0.62 * d), (0.82 * h, 0.62 * d), (h, 0.56 * d)], metal, 10)
    q.drum(0.0, 0.0, 0.41 * h, 0.65 * d, 0.65 * d, 0.25 * h, q.black, 10)


def handle(p, h, metal):
    p.cable(
        [
            (0.0, -h * 0.5, 0.0),
            (0.0, -h * 0.5, 0.058),
            (0.0, -0.5 * h + 0.037, 0.086),
            (0.0, 0.5 * h - 0.037, 0.086),
            (0.0, 0.5 * h, 0.058),
            (0.0, 0.5 * h, 0.0),
        ],
        0.036,
        metal,
        7,
    )
    for sign in (-1.0, 1.0):
        p.box(0.0, sign * 0.5 * h, 0.004, 0.077, 0.073, 0.038, p.tire, cut=0.013)


def gauge(q, angle):
    """Sealed mechanical telltale on a recessed service panel."""
    q.lathe([(-0.01, 0.137), (0.017, 0.137), (0.039, 0.119)], q.slate, 18)
    q.drum(0.0, 0.0, 0.039, 0.096, 0.096, 0.009, q.hull, 20)
    q.ring(0.0, 0.0, 0.042, 0.119, 0.119, 0.019, 0.023, q.bronze, 20)
    for i in range(7):
        q.moved(yaw=i * 42.0 - 126.0).box(0.0, 0.079, 0.046, 0.008, 0.019, 0.006, q.black)
    q.moved(yaw=angle).box(0.0, 0.024, 0.05, 0.013, 0.102, 0.008, q.red)
    q.drum(0.0, 0.0, 0.056, 0.016, 0.016, 0.015, q.graphite, 8)


def meter(p, w, h, ink, lit, phase):
    """A removable breaker enclosure with a hooded gauge and a handle."""
    q = p.moved(side=-1 if phase % 2 else 1)
    q.plate(w, h, 0.168, q.graphite, cut=0.098, n=1)
    q.solid(0.0, 0.0, 0.135, w - 0.012, h - 0.012, 0.278, cut=0.08)
    q.moved(z=0.166).plate(w - 0.068, h - 0.089, 0.067, ink, cut=0.076, n=1)
    panel = q.moved(x=-0.094 * w, y=0.103 * h, z=0.226)
    panel.box(0.0, 0.0, 0.017, 0.535 * w, 0.586 * h, 0.047, q.black, cut=0.047)
    gauge(panel.moved(y=0.097 * h, z=0.032), phase * 38.0 - 83.0)
    for i in range(5):
        panel.box(
            (i - 2) * 0.066, -0.098 * h, 0.039, 0.041, 0.031, 0.015, lit if i < 1 + phase % 4 else q.slate
        )
    panel.box(0.0, -0.201 * h, 0.046, 0.354 * w, 0.068, 0.031, q.steel, cut=0.01)
    handle(q.moved(0.335 * w, -0.018, 0.229), 0.29, q.steel)
    for side in (-1, 1):
        q.box(-w * 0.479, side * 0.272 * h, 0.211, 0.054, 0.172, 0.105, q.slate, cut=0.015)
        q.box(-w * 0.478, side * 0.272 * h, 0.263, 0.033, 0.089, 0.014, q.steel)
    for i in range(3):
        q.box(0.0, -0.293 * h - i * 0.056, 0.237, 0.594 * w, 0.029, 0.031, q.tire)


def housing(p, w, h, ink):
    p.box(0.0, 0.0, 0.032, w, h, 0.084, p.graphite, cut=0.127)
    p.rim(0.0, 0.0, 0.063, w - 0.033, h - 0.033, 0.095, 0.117, 0.144, ink, 1)
    p.rim(0.0, 0.0, 0.203, w - 0.157, h - 0.157, 0.025, 0.061, 0.028, p.steel, 1)
    p.solid(0.0, 0.0, 0.112, w - 0.045, h - 0.045, 0.244, cut=0.106)


def louvres(p, w, h, ink, lit):
    """Pressed overlapping blades behind full height locking cleats."""
    housing(p, w, h, ink)
    p.box(0.0, 0.0, 0.086, w - 0.22, h - 0.22, 0.038, GRATE)
    n = max(4, round((h - 0.25) / 0.164))
    dy = (h - 0.233) / n
    for i in range(n):
        vane = p.moved(y=(i + 0.5 - 0.5 * n) * dy, z=0.15).pitched(-29.0)
        vane.box(0.0, 0.0, 0.0, w - 0.207, 0.064, 0.128, p.slate)
        if i == 1 or (i == n - 2 and h > 1.85):
            vane.box(0.0, -0.028, 0.064, w - 0.393, 0.017, 0.014, p.bronze)
    for side in (-1.0, 1.0):
        q = p.moved(0.318 * w * side)
        q.box(0.0, 0.0, 0.199, 0.103, h - 0.067, 0.143, p.graphite, cut=0.019)
        q.box(0.0, 0.09 * h, 0.274, 0.035, h * 0.519, 0.018, ink)
        q.box(0.0, -0.285 * h, 0.277, 0.037, h * 0.084, 0.019, lit)


def rotor(p, r, metal, lit):
    """A deep lip, offset swept vanes and a welded guard outboard of them."""
    p.drum(0.0, 0.0, 0.109, r, r, 0.236, p.black, 28)
    p.drum(0.0, 0.0, 0.193, r, r, 0.404, -1, 16, True)
    p.lathe(
        [(0.136, r), (0.24, r), (0.319, 0.962 * r), (0.353, 0.902 * r), (0.32, 0.823 * r), (0.21, 0.778 * r)],
        metal,
        32,
        False,
    )
    p.ring(0.0, 0.0, 0.349, r * 0.914, r * 0.914, r * 0.052, 0.027, p.bronze, 32)
    for i in range(11):
        q = p.moved(yaw=i * 360.0 / 11)
        # The curved edge and lifted trailing tip are visible between the bars.
        edge = [
            (0.129, -0.052),
            (0.45, -0.106),
            (0.791, -0.039),
            (0.742, 0.159),
            (0.449, 0.066),
            (0.125, 0.058),
        ]
        for j in range(2):
            a = (0, 1, 4, 5) if j == 0 else (1, 2, 3, 4)
            q.loft(
                [
                    [(edge[k][0] * r, edge[k][1] * r, z + 0.142 * edge[k][1]) for k in a]
                    for z in (0.236, 0.259)
                ],
                p.slate,
            )
    p.lathe([(0.204, 0.196 * r), (0.292, 0.218 * r), (0.323, 0.161 * r)], p.graphite, 16)
    p.drum(0.0, 0.0, 0.325, 0.08 * r, 0.08 * r, 0.023, p.bronze, 16)
    for side in (-1.0, 1.0):
        for i in (0.32, 0.60):
            x = side * i * r
            limit = r * sqrt(0.897**2 - i * i)
            p.beam((x, -limit, 0.352), (x, limit, 0.352), 0.030, p.steel, n=6)
    p.ring(0.0, 0.0, 0.37, 0.694 * r, 0.694 * r, 0.027, 0.043, p.graphite, 24)
    p.ring(0.0, 0.0, 0.382, 0.664 * r, 0.664 * r, 0.014, 0.029, p.steel, 24)
    # A small angular speed pickup, mounted on a post outside the swept volume.
    for i in range(6):
        q = p.moved(yaw=17.0 + 60 * i)
        q.drum(0.0, r * 0.947, 0.323, 0.027, 0.027, 0.046, p.tire, 6)
        if i == 1:
            q.box(0.0, r * 0.921, 0.355, 0.143, 0.089, 0.054, p.graphite, cut=0.026)
            q.box(0.0, r * 0.921, 0.383, 0.072, 0.028, 0.017, lit)


def hoses(p, w, h, metal, lit):
    """Service couplers over staggered return lines. Ends enter the sockets."""
    q = p.moved(y=-0.461 * h)
    q.box(0.0, 0.461 * h, 0.041, w, h, 0.095, p.graphite, cut=0.071)
    q.solid(0.0, 0.461 * h, 0.158, w - 0.019, h - 0.026, 0.322, cut=0.066)
    for i in range(3):
        x = (i - 1) * w * 0.264
        u = x + 0.072
        z = 0.228
        q.cable(
            [
                (x - 0.072, 0.068, 0.135),
                (x - 0.072, 0.17, z),
                (x - 0.072, h * 0.37, z),
                (x - 0.054, h * 0.409, z),
                (u - 0.012, h * 0.504, z),
                (u, h * 0.542, z),
                (u, 0.848 * h, z),
                (u, 0.899 * h, 0.132),
            ],
            0.091,
            p.bronze if i == 1 else metal,
            8,
        )
        for t, xs in ((0.23, x - 0.072), (0.74, u)):
            coupling(q, (xs, h * t - 0.055, z), (xs, h * t + 0.055, z), 0.091, p.steel)
    for y in (0.036 * h, 0.881 * h):
        q.box(0.0, y, 0.147, w - 0.025, 0.128, 0.308, p.tire, cut=0.034)
        q.box(-0.247 * w, y, 0.303, 0.273 * w, 0.036, 0.018, lit if y > 0.5 * h else metal)


def cylinders(p, w, h, metal, lit):
    """A bank of separable canisters with a common guard and two feed bars."""
    p.box(0.0, 0.0, 0.028, w, h, 0.079, p.graphite, cut=0.074)
    p.solid(0.0, 0.0, 0.193, w - 0.052, h - 0.029, 0.401, cut=0.07)
    # Neck sockets share a bronze liner under a cast channel.
    for side in (-1, 1):
        q = p.moved(y=side * (0.5 * h - 0.106))
        q.box(0.0, 0.0, 0.162, w + 0.015, 0.183, 0.331, p.slate, cut=0.058)
        q.box(0.0, 0.0, 0.323, w - 0.078, 0.051, 0.041, p.bronze)
    n = round((w - 0.167) / 0.385)
    pitch = (w - 0.167) / n
    for j in range(n):
        q = p.moved(x=(j - (n - 1) * 0.5) * pitch)
        a = q.along((0.0, -0.5 * h, 0.207), (0.0, 0.5 * h, 0.207))
        a.lathe(
            [
                (0.127, 0.072),
                (0.266, 0.072),
                (0.305, 0.138),
                (0.345, 0.15),
                (h - 0.423, 0.15),
                (h - 0.361, 0.115),
                (h - 0.334, 0.081),
                (h - 0.179, 0.081),
            ],
            metal if j % 3 else p.steel,
            12,
        )
        for y in (0.351, h - 0.437):
            a.drum(0.0, 0.0, y, 0.159, 0.159, 0.084, p.graphite, 12)
        a.drum(0.0, 0.0, h - 0.286, 0.104, 0.104, 0.060, p.bronze, 10)
        q.box(0.0, 0.041, 0.358, 0.039, h * 0.33, 0.014, p.black)
        q.box(0.0, 0.104, 0.368, 0.020, 0.091, 0.011, lit if j % 4 == 0 else p.bronze)
    for y in (-0.182 * h, 0.092 * h):
        p.box(0.0, y, 0.386, w - 0.01, 0.087, 0.053, p.graphite, cut=0.018)
        p.box(0.0, y, 0.413, w * 0.936, 0.026, 0.019, p.steel)
    for sign in (-1, 1):
        p.box((0.5 * w - 0.045) * sign, 0.0, 0.219, 0.096, h * 0.876, 0.399, p.slate, cut=0.024)


def exchange(p, k):
    """Human-height plant rooms alternate between supply and return."""
    q = p.moved(side=-1 if k in (1, 3) else 1)
    material = (p.armour, p.slate, p.weathered, p.armour, p.oxide)[k]
    ink = (p.bronze, p.steel, p.armour, p.slate, p.steel)[k]
    light = p.warm if k % 3 else p.honey
    # The replaceable equipment sits on a continuous upstand. Cast webs
    # carry the same vertical load line up to the tall heat recovery hoods.
    q.box(0.0, 0.085, 0.104, 6.096, 0.152, 0.227, p.graphite, True, cut=0.036)
    q.box(0.0, 0.101, 0.218, 5.993, 0.054, 0.048, p.bronze)
    q.box(0.0, 2.217, 0.111, 6.091, 0.157, 0.237, p.slate, True, cut=0.028)
    q.box(0.31, 2.21, 0.236, 4.132, 0.048, 0.042, p.tire)
    for side in (-1.0, 1.0):
        x = side * 2.838
        t = q.moved(x)
        rib(
            t,
            [
                (0.128, 0.0, 0.42, 0.273),
                (0.551, 0.0, 0.34, 0.35),
                (1.89, 0.0, 0.207, 0.268),
                (2.223, 0.0, 0.379, 0.213),
            ],
            material,
            solid=True,
        )
        t.box(0.0, 0.362, 0.301, 0.196, 0.258, 0.087, p.graphite, cut=0.027)
        t.box(0.0, 0.364, 0.341, 0.141, 0.084, 0.027, ink)
        t.beam((0.0, 0.573, 0.332), (0.0, 1.867, 0.255), 0.041, p.bronze, n=6)
        t.drum(0.0, 0.355, 0.353, 0.039, 0.039, 0.022, p.tire, 6)
    q = q.moved(y=1.166)
    if k == 0:
        rotor(q.moved(-1.607), 0.912, material, light)
        meter(q.moved(-0.012), 1.07, 1.765, p.armour, p.arc, k)
        louvres(q.moved(1.612), 1.913, 1.737, p.slate, light)
    elif k == 1:
        cylinders(q.moved(-1.13), 2.876, 1.831, material, light)
        meter(q.moved(0.984), 1.057, 1.68, p.weathered, light, k)
        hoses(q.moved(2.133), 0.874, 1.778, ink, light)
    elif k == 2:
        louvres(q.moved(-0.823), 3.49, 1.808, p.armour, light)
        hoses(q.moved(1.792), 1.54, 1.74, p.bronze, light)
    elif k == 3:
        meter(q.moved(-1.954), 1.182, 1.641, material, p.honey, k)
        rotor(q.moved(-0.438), 0.748, p.armour, p.warm)
        cylinders(q.moved(1.53), 2.04, 1.704, p.weathered, light)
    else:
        hoses(q.moved(-2.125), 0.896, 1.694, ink, p.honey)
        louvres(q.moved(-0.346), 2.464, 1.788, material, light)
        meter(q.moved(1.805), 1.485, 1.753, p.armour, light, k)
