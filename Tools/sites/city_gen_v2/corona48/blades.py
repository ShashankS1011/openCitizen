"""Swept titanium heat recuperator. The outer rolled edge carries hot return lines."""

from __future__ import annotations

from math import cos, radians, sin

from ..nightlane.metal import cubic
from ..waterfront_mesh import rect
from .catalogue import CROWN
from .forming import arc, bolt, stations

# Vertical fraction, centre radius, chord length, twist, fraction of the root width.
# One continuous bent profile is swept upward for each cast section.
FOIL = (
    (0.0, 4.081, 0.712, -0.4, 0.904),
    (0.05, 4.213, 0.79, 0.0, 1.0),
    (0.112, 4.476, 0.951, 0.33, 1.0),
    (0.189, 4.531, 1.171, 1.23, 1.0),
    (0.27, 4.386, 1.278, 3.0, 1.0),
    (0.344, 4.08, 1.342, 5.43, 0.958),
    (0.422, 3.798, 1.344, 8.41, 0.899),
    (0.526, 3.455, 1.277, 12.36, 0.813),
    (0.619, 3.227, 1.131, 15.62, 0.792),
    (0.684, 3.146, 0.974, 18.117, 0.783),
    (0.745, 3.13, 0.802, 20.134, 0.771),
    (0.826, 3.215, 0.732, 22.22, 0.77),
    (0.904, 3.384, 0.634, 23.731, 0.774),
    (0.961, 3.592, 0.521, 24.719, 0.815),
    (0.995, 3.738, 0.408, 24.992, 0.819),
    (1.0, 3.755, 0.368, 25.0, 0.645),
)


def cross_section(r, a, z, d, w, cut, rake, slope=0.0, offset=0.0):
    # Rake is tangential displacement per metre of the radial chord.
    c, s = cos(radians(a)), sin(radians(a))
    return [
        (
            (r + x) * c - (offset + y + x * rake) * s,
            (r + x) * s + (offset + y + x * rake) * c,
            z + slope * (x - d * 0.5),
        )
        for x, y, _ in rect(0.0, 0.0, 0.0, d, w, cut)
    ]


def leaf(q, i, height):
    """Rolled leading edge and return fin share the twist of the blade."""
    sk = i - 3
    root = 9.973 + 0.143 * abs(sk)
    span = height - root
    skins, lead, heel, collision = [], [], [], []
    seam, cap, stripe = [], [], []
    for t, r, length, theta, width in FOIL:
        a = theta + sk * 4.877
        y = root + span * t
        r -= 0.119 * abs(sk) / 3
        d = length * (1.0 - abs(sk) * 0.027)
        w = width * 0.208
        rake = 0.087 + 0.176 * t
        slope = max(0.0, (t - 0.819) * 3.93)
        skins.append(cross_section(r, a, y, d, w, 0.036, rake, slope))
        # Both narrow edges run back into the casting at the end of each fin.
        lead.append(
            cross_section(
                r + 0.473 * d,
                a + 0.46 * d * rake * 57.296 / (r + 0.47 * d),
                y - 0.032,
                0.098,
                w * 0.878,
                0.029,
                rake,
                slope,
            )
        )
        heel.append(
            cross_section(
                r - 0.476 * d,
                a - 0.465 * d * rake * 57.296 / (r - 0.47 * d),
                y - 0.023 - slope * (d - 0.081),
                0.081,
                w * 1.031,
                0.024,
                rake,
                slope,
            )
        )
        if i in (0, 6) and 0.05 <= t < 1.0:
            # The two exposed outer cheeks have a folded web and a heel seam.
            sign = -1 if i == 0 else 1
            for store, advance, breadth, depth in (
                (seam, -0.196, 0.049, 0.043),
                (stripe, 0.183, 0.155, 0.054),
            ):
                off = sign * w * 0.5 + advance * d * rake
                plane = y - 0.051 - slope * (d * (0.5 - advance) - d * breadth * 0.5)
                store.append(
                    cross_section(r + d * advance, a, plane, d * breadth, depth, 0.006, rake, slope, off)
                )
        if t >= 0.961:
            cap.append(cross_section(r, a, y - 0.044, d + 0.037, w + 0.046, 0.026, rake, slope))
        if len(skins) % 2 or t == 1.0:
            collision.append(cross_section(r, a, y, d + 0.039, w, 0.0, rake, slope))
    q.loft(skins, q.steel if i % 3 else q.slate)
    q.loft(lead, q.brass if i in (1, 4, 6) else q.bronze)
    q.loft(heel, q.graphite)
    q.loft(cap, q.trim if i % 2 else q.bronze)
    if seam:
        q.loft(seam, q.brass)
        q.loft(stripe, q.trim)
    q.loft(collision, -1, True)


def feed(q):
    # Shear plate and two arc-shaped bearings tie the lower ends into the
    # bowed upright. Bearing pads meet the returned flanges at either edge.
    arc(q, -17.211, 17.211, 3.397, 4.522, 10.221, 10.497, q.graphite, n=12)
    arc(q, -17.413, 17.413, 4.433, 4.643, 10.318, 10.406, q.brass, n=12)
    arc(q, -18.005, 18.005, 3.114, 3.891, 10.783, 11.268, q.slate, n=12)
    arc(q, -16.8, 16.8, 3.198, 4.449, 10.279, 11.263, -1, n=6, solid=True)
    for i in range(7):
        p = q.moved(yaw=(i - 3) * 4.877)
        p.box(4.368, 0.0, 10.516, 0.592, 0.239, 0.287, q.trim, cut=0.046)
        bolt(p.section(4.663, 0.0, 10.537), r=0.077, slot=q.graphite)
    # Twin cold-water feeds climb from the bell to half-height pressure
    # headers, separating flow from the upper, hotter return piping.
    for side in (-1, 1):
        f = q.moved(yaw=10 + 7 * side)
        feed = cubic(
            (1.82, 0.0, 13.41),
            (2.333, side * 0.091, 13.17),
            (2.499, side * 0.096, 13.529),
            (2.571, 0.0, 14.399),
            12,
        )
        f.cable(feed, 0.249, q.brass, 12)
        for k in (4, 8):
            f.along(feed[k], feed[k + 1]).lathe(
                [(-0.059, 0.137), (-0.048, 0.179), (0.099, 0.179), (0.11, 0.137)], q.graphite, 12
            )
        f.drum(2.571, 0.0, 14.218, 0.217, 0.217, 0.21, q.bronze, 14)
    arc(q, 0.274, 21.762, 2.102, 3.217, 14.248, 14.562, q.graphite, n=12)
    arc(q, 1.061, 21.164, 2.419, 2.863, 14.483, 14.641, q.slate, n=12)
    # Five exposed U returns terminate at the binding collar. Their uneven
    # rise follows each blade bank instead of drawing a second level cylinder.
    for k in range(5):
        f = q.moved(yaw=19.34 + (k - 2) * 7.114)
        high = 17.987 + 0.088 * k
        tube = cubic(
            (1.126, 0.0, 17.258), (1.793, -0.014, 17.296), (1.698, -0.064, high), (2.201, -0.123, high), 7
        )
        tube += cubic(
            tube[-1], (2.482, -0.148, high), (2.533, -0.221, 17.476), (2.847, -0.267, 17.05), 8
        )[1:]
        f.cable(tube, 0.154, q.brass if k % 2 else q.bronze, 10)
    arc(q, 3.602, 34.097, 2.371, 3.043, 16.963, 17.197, q.graphite, n=14)
    arc(q, 4.167, 33.761, 2.961, 3.104, 17.06, 17.173, q.bronze, n=14)
    # Inner upright ties the header into the flue rather than bridging air.
    q.moved(yaw=18.764).beam((1.208, 0.0, 16.418), (2.716, 0.0, 17.063), 0.391, q.slate, 0.244)


def build(q):
    for j, p in enumerate(stations(q, 90, 45)):
        feed(p)
        for i, delta in enumerate((3.02, 2.01, 1.251, 0.592, 0.0, 0.863, 2.534)):
            leaf(p, i, CROWN - delta - (0.0, 0.639, 1.782, 1.129)[j])
