"""Pressure galleries and paired rudders for the retained tapered airfoil.

Coordinates follow the original MC6 airfoil in metres. Its hull is a 56-sided
loft of 24 sections at 12 m intervals. The 51 ribs, two observation trunks,
mast, docking beam and access facilities at the street remain exposed.
"""

from __future__ import annotations

from math import atan2, cos, degrees, floor, hypot, sin, tau

from ...waterfront_mesh import rect
from ...windward import panes
from ...windward.frames import battered

KEY = "mc6_airfoil_blade_310m"


def profile(i, z):
    """Point on one longitudinal crease of the actual piecewise linear shell."""
    angle = i * tau / 56.0
    c = cos(angle)
    s = sin(angle) * (1.0 - 0.38 * max(0.0, c) ** 1.3)
    row = (z - 16.0) / 12.0
    index = floor(row)

    def point(j):
        q = j / 23.0
        return 26.0 * c * (1.0 - 0.44 * q**1.3) - 6.0 * q**1.45, 18.0 * s * (1.0 - 0.36 * q**1.22)

    a, b = point(index), point(index + 1)
    return tuple(u + (v - u) * (row - index) for u, v in zip(a, b))


def rib(k):
    return 22.0 + k * 256.0 / 52.0


def frame(p, i, j, z):
    # A straight panel crosses two closely-spaced facets. Shift glazing
    # outward past their common crease. The mounting boot beds into both.
    def centre(h):
        (x0, y0), (x1, y1) = profile(i, h), profile(j, h)
        return ((x1 + x0) * 0.5, (y1 + y0) * 0.5, x1 - x0, y1 - y0)

    x, y, u, v = centre(z)
    width = hypot(u, v)
    q = p.moved(x, y, z, yaw=degrees(atan2(v, u)))
    x0, y0, *_ = centre(z - 1.5)
    x1, y1, *_ = centre(z + 1.5)
    slope = ((y1 - y0) * u - (x1 - x0) * v) / (3.0 * width)
    return battered(q, 0.0, slope), width


def cabin(q, w, h, seed, lip):
    """Thick bronze and ceramic returns, small setback above the sill."""
    room = (19 * seed + seed // 17) % 16
    blind = (seed * seed + seed // 3 + 1) % 5
    panes.window(q, 0.0, -0.316, 0.0, w - 0.332, h - 0.327, room, min(3, blind))
    q.box(0.0, -0.071, 0.0, w - 0.033, 0.447, h - 0.063, q.graphite)
    q.box(-0.5 * w + 0.094, -0.274, 0.0, 0.135, 0.348, h - 0.033, q.cobalt)
    q.box(0.0, -0.257, -0.5 * h + 0.131, w - 0.019, 0.388, 0.158, q.slate)
    if seed % 3 == 0:
        q.box((0.166 if seed % 2 else -0.157) * w, -0.331, 0.0, 0.083, 0.182, h - 0.24, q.steel)
    if lip:
        q.box(0.0, -0.519, h * 0.5 - 0.121, w - 0.063, 0.697, 0.199, q.hull if seed % 5 else q.bronze)


def gallery(p):
    """Sweep the original floor datums, keeping chases at both ends and the sides."""
    for k in range(1, 51):
        lo = rib(k) + (0.735 if k % 5 == 0 else 0.419)
        hi = rib(k + 1) - (0.735 if k % 5 == 4 else 0.419)
        z = (lo + hi) / 2.0
        for side in (-1, 1):
            for j in (1, 3, 5, 7, 9, 11, 18, 20, 22, 24):
                # Shorten the last pane against the fin as the body narrows.
                first = j + (0.49 if j == 1 else 0.0)
                a, b = (first, j + 2) if side > 0 else (-j - 2, -first)
                # The original elevated port stands clear of both galleries.
                if side < 0 and j in (11, 18) and hi > 261.0 and lo < 267.0:
                    continue
                q, w = frame(p, a, b, z)
                seed = 173 * k + 17 * j + 91 * side
                if k % 10 == 5 and j in (3, 5, 20, 22):
                    q.box(0.0, -0.078, 0.0, w - 0.143, 0.46, hi - lo - 0.24, q.slate)
                    for t in range(3):
                        q.box(
                            0.0,
                            -0.388,
                            (t - 1) * 0.585,
                            w - 0.476,
                            0.509,
                            0.227,
                            q.bronze if t == 1 else q.graphite,
                        )
                else:
                    cabin(q, w - 0.09, hi - lo, seed, k % 5 == 4 or (j in (7, 24) and k % 3 == 1))


def fins(p):
    """Flared structural returns at the sharp tail and rolled leading edge."""
    for end in (-1.0, 1.0):

        def nose(z):
            return profile(0 if end > 0 else 28, z)[0] * end

        q = p.moved(side=end)
        for side in (-1.0, 1.0):
            # Signed positions, no reflection of blade winding.
            sections = []
            for j in range(24):
                f = j / 23.0
                z = 22.5 + 248.5 * f
                x = nose(z)
                a = sin(f * tau * 0.5)
                d = (
                    1.26
                    + (2.06 if end > 0 else 2.77) * a
                    + (0.913 if end > 0 else 0.577) * sin(f * tau * 2.0) ** 2
                )
                y = (0.783 if end > 0 else 1.347) - 0.162 * f
                w = 0.42 if end > 0 else 0.837
                sections.append((z, x, d, side * y, w))
            q.loft(
                [rect(x + 0.5 * d - 0.17, y, z, d + 0.34, w, 0.132, 2) for z, x, d, y, w in sections],
                q.cobalt,
            )
            q.loft(
                [rect(x + d - 0.017, y, z, 0.347, w * 0.782, 0.066, 2) for z, x, d, y, w in sections],
                q.hull,
            )
            for t in range(1, 23):
                z, x, d, y, w = sections[t]
                if t % 4 == 0:
                    q.box(x + d + 0.145, y, z, 0.176, w * 0.372, 3.317, q.warm)
        for j in range(5, 51, 5):
            z = rib(j)
            x = nose(z)
            w = 3.981 if end < 0 else 2.168
            q.box(x + 0.161, 0.0, z, 2.03, w, 0.621, q.slate, cut=0.418, segments=3)
            q.box(x + 1.0, 0.0, z, 1.26, w * 0.876, 0.298, q.bronze, cut=0.121, segments=2)
    for side in (-1.0, 1.0):
        q = p.moved(yaw=180.0 if side > 0 else 0.0)
        facing = -side
        # The vertical observation trunk tapers with the body and travels
        # four metres aft. End below the original service port at +264.
        q = battered(q, 19.9, 6.9 / 244.0, 30.0)

        def section(z, edge):
            t = (z - 30.0) / 244.0
            x = (-4.0 - t * 4.0) * facing
            return x + edge * (4.403 - 2.106 * t)

        for edge in (-1.0, 1.0):
            for k in range(1, 10):
                z0 = max(30.6, rib(k * 5) - 1.7)
                z1 = min(rib((k + 1) * 5) - 1.84, 260.0)
                if z1 <= z0:
                    continue
                levels = [(z0, 0.902), (z0 + 2.92, 1.651), (z1 - 4.71, 1.217), (z1, 0.611)]
                q.loft(
                    [
                        rect(section(z, edge), 0.069 - d * 0.5, z, 0.745, d + 0.189, 0.122, 2)
                        for z, d in levels
                    ],
                    q.slate,
                )
                q.loft(
                    [rect(section(z, edge), -d + 0.084, z, 0.435, 0.302, 0.071, 2) for z, d in levels],
                    q.bronze,
                )
        for k in range(3, 48):
            z = rib(k)
            q.box(
                section(z, 0.0),
                -0.161,
                z,
                abs(section(z, 1.0) - section(z, -1.0)) * 0.942,
                0.566,
                0.274,
                q.steel,
            )
        # Project a transfer enclosure from the service return at every
        # second heavy datum. Its underside folds back against the core.
        for k in (10, 20, 30, 40):
            z = rib(k)
            aft = section(z, 0.0)
            width = abs(section(z, 1.0) - section(z, -1.0)) - 0.69
            d = 2.45 + 0.44 * sin(k * 0.179)
            foot = q.moved(x=aft, z=z)
            rows = [
                (-4.68, 0.48, 0.432),
                (-2.52, 0.83, d - 0.418),
                (-1.28, 1.0, d),
                (0.17, 1.067, d + 0.31),
            ]
            foot.loft(
                [
                    rect(0.0, 0.055 - length * 0.5, h, width * w, length + 0.132, 0.206, 3)
                    for h, w, length in rows
                ],
                q.cobalt,
            )
            foot.box(0.0, -d - 0.032, 0.117, width * 1.168, 0.772, 0.382, q.steel, cut=0.303)
            foot.box(0.0, -d - 0.417, 0.044, width * 0.72, 0.081, 0.091, q.warm)
            for j in range(4):
                reach = d - 0.097 + 0.106 * j
                foot.box(
                    0.0,
                    -reach,
                    -1.641 + j * 0.417,
                    width * (0.678 + 0.05 * j),
                    0.49,
                    0.187,
                    q.bronze if not j else q.slate,
                    cut=0.066,
                )
            for edge in (-1.0, 1.0):
                base = (edge * width * 0.247, -0.432, -5.808)
                elbow = (edge * width * 0.418, 0.352 - d, -2.509)
                tip = (edge * width * 0.511, -d - 0.034, -0.021)
                foot.beam(base, elbow, 0.289, q.hull, 0.327)
                foot.beam(elbow, tip, 0.289, q.hull, 0.327)
