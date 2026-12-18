"""Ploughed ice spoil at Frosthold and pushed fines at Tycho.

Both are airless. Piles follow the excavator passes, gate clearances and
ground anchors rather than a wind vector or an evenly extruded slab edge.
All distances are in the same site frame as the shafts, pads and roads.
"""

from __future__ import annotations
import math
import numpy as np
from .stock import deposit, smooth, tessellate

# F, R, long and short radii, crest above grade, angle in degrees.
# Shorter returns and intersecting lobes suggest successive pushes. Leave
# room for the four original flood feet and both loading gates.
ICE = (
    # Long transfer face. First gate centred on F=132.
    (97.5, 40.35, 6.4, 3.55, 0.77, 34),
    (103.1, 41.6, 9.2, 4.34, 1.18, -7),
    (106.6, 39.25, 5.44, 2.04, 0.44, -4),
    (107.6, 43.44, 5.3, 2.75, 0.49, 15),
    (116.9, 40.44, 6.3, 3.23, 0.87, -18),
    (121.4, 41.75, 8.66, 4.52, 1.37, 16),
    (122.8, 39.3, 6.73, 2.04, 0.45, 6),
    (126.3, 43.6, 5.22, 2.1, 0.56, 26),
    (140.5, 41.4, 7.55, 3.31, 0.93, -13),
    (144.0, 40.1, 6.12, 2.71, 0.69, 11),
    (149.7, 41.12, 5.48, 3.96, 1.08, -31),
    (153.0, 39.0, 4.24, 2.73, 0.62, -41),
    # Across the headframe return, retaining the central launch of the ramp.
    (149.47, 36.43, 7.09, 3.57, 0.89, 79),
    (150.05, 27.98, 8.25, 4.33, 1.24, 104),
    (148.10, 23.77, 7.91, 2.88, 0.66, 88),
    (151.1, 22.55, 5.05, 2.31, 0.54, 66),
    (148.72, 7.81, 7.73, 2.65, 0.62, 94),
    (150.1, 2.55, 6.97, 4.44, 1.16, 107),
    (153.61, -1.7, 4.18, 2.56, 0.6, 151),
    (148.9, -3.5, 6.24, 3.51, 0.91, 73),
    (148.84, -8.55, 7.17, 2.66, 0.55, 91),
    (149.25, -25.6, 6.45, 3.22, 0.76, 88),
    (150.31, -32.15, 9.1, 4.96, 1.43, 98),
    (151.1, -39.4, 6.53, 3.60, 0.81, 56),
    # Storage and service sides. Keep the pallet forks clear.
    (147.2, -41.38, 6.4, 3.8, 1.03, 12),
    (139.83, -41.41, 8.9, 4.03, 1.09, -4),
    (127.6, -41.1, 7.1, 2.95, 0.69, 6),
    (123.86, -42.73, 7.01, 4.73, 1.08, 23),
    (118.3, -40.03, 5.53, 2.91, 0.77, -12),
    (107.7, -41.04, 8.23, 4.07, 1.13, 4),
    (99.2, -40.61, 7.8, 3.11, 0.78, -11),
    (95.01, -37.6, 6.43, 3.12, 0.69, 113),
    (94.54, -32.57, 6.7, 4.01, 0.99, 85),
    (94.12, 20.61, 7.33, 3.25, 0.77, 93),
    (93.41, 24.99, 5.86, 3.56, 0.71, 119),
    (95.40, 31.9, 7.89, 3.35, 0.92, 96),
    (94.22, 36.0, 6.39, 3.82, 1.26, 69),
)

FINES = (
    # Sinter turned back at the pressure-lock apron. Keep the inner
    # sliding cassette, grated threshold and both lock approaches open.
    (-27.91, 47.45, 4.95, 2.45, 0.58, -21),
    (-29.37, 50.6, 5.89, 3.37, 0.86, 98),
    (-27.82, 54.8, 3.67, 2.17, 0.44, 62),
    (-14.17, 47.29, 4.11, 3.08, 0.82, 32),
    (-13.33, 51.23, 5.66, 2.38, 0.63, 83),
    (-14.81, 55.05, 4.4, 2.27, 0.39, 127),
    # The parallel transport road has clear loading breaks on both sides.
    (-41.91, 59.98, 7.83, 3.41, 0.81, -8),
    (-49.67, 60.71, 7.25, 2.49, 0.49, 12),
    (-66.5, 60.62, 8.82, 2.38, 0.63, -4),
    (-74.6, 59.3, 6.0, 3.9, 0.83, -12),
    (-74.2, 68.65, 9.37, 3.65, 1.09, -6),
    (-66.0, 67.91, 6.14, 2.52, 0.61, 5),
    (-54.1, 68.7, 8.11, 3.74, 0.78, 7),
    (-45.1, 67.94, 6.5, 2.85, 0.69, -5),
    (-41.2, 69.12, 7.7, 4.5, 0.91, 5),
    (-32.38, 68.85, 6.1, 2.7, 0.51, -12),
    (-14.8, 68.46, 6.16, 3.1, 0.61, 10),
    (-12.3, 70.34, 4.71, 2.74, 0.44, -9),
    (-13.15, 60.68, 5.7, 2.23, 0.54, -2),
    (-6.2, 59.59, 8.76, 3.94, 0.96, -7),
    (-0.4, 60.38, 5.42, 2.67, 0.56, 11),
    (11.76, 60.02, 5.2, 2.8, 0.78, 8),
    (17.63, 59.39, 7.4, 3.33, 0.81, 1),
    (21.33, 60.53, 4.75, 2.26, 0.48, -9),
    (39.26, 60.36, 8.14, 2.81, 0.76, -5),
    (47.93, 59.97, 8.11, 3.41, 0.96, 8),
    (55.81, 60.37, 4.9, 2.92, 0.53, 15),
)


def layer(x, y, dust):
    # The tools compact a pushed crest and leave small chips on the toe.
    # Distortion is in ground metres; the scan supplies all sub-centimetre normals.
    s, c = np.sin, np.cos
    u = x + 0.31 * s(0.91 * y + 0.19 * x) + 0.089 * c(2.75 * x - 0.63 * y)
    v = y + 0.24 * c(1.43 * x - 0.16 * y) + 0.095 * s(2.23 * y + 0.52 * x)
    base = np.zeros_like(x)
    for cx, cy, a, b, peak, angle in FINES if dust else ICE:
        theta = math.radians(angle)
        X = ((u - cx) * c(theta) + (v - cy) * s(theta)) / a
        Y = ((v - cy) * c(theta) - (u - cx) * s(theta)) / b
        t = np.maximum(0.0, 1.0 - X * X - Y * Y)
        h = (peak + 0.075) * t**1.38
        # Rounded upper envelope; separate spoil tips must still read individually.
        base = np.maximum(base, h) + np.minimum(base, h) * 0.051
    chips = (
        0.021 * s(0.92 * x - 2.41 * y)
        + 0.031 * s(1.63 * x + 0.44 * y)
        + 0.017 * c(3.77 * x - 1.16 * y)
        - 0.031 * abs(s(1.51 * y + 0.14 * x))
    )
    base += chips * smooth(0.022, 0.26, base)
    if dust:
        # Airlock pilots, field road and service channel. Preserve actual
        # reserved widths, including vehicle turn radii and the landing foot.
        base *= smooth(3.05, 4.95, abs(y - 64.25))
        base *= smooth(2.6, 5.0, abs(x + 22))
        base *= 1.0 - smooth(-37.0, -38.4, x) * smooth(58.9, 56.1, y)
        base *= 1.0 - smooth(39.3, 37.6, y)
        base *= smooth(2.7, 5.65, abs(x - 29.05))
    else:
        # Protect both gate leaves, storage legs and the surveyed pylon soles.
        base *= 1.0 - smooth(4.65, 2.55, abs(x - 132.0)) * smooth(34.5, 37.0, y)
        base *= 1.0 - smooth(5.1, 2.8, abs(y + 17.5)) * smooth(142.0, 145.5, x)
        base *= 1.0 - smooth(34.7, 32.9, y) * smooth(26.0, 28.0, y) * smooth(121.0, 124.0, x) * smooth(
            144.0, 141.0, x
        )
        for f in (98.0, 146.0):
            for r in (-38.0, 38.0):
                base *= smooth(0.77, 2.28, np.hypot(x - f, y - r))
    return base - 0.075


def grade(dust):
    # A jittered machine-step lattice keeps both the physical mesh and
    # artist refinements in one frame. Only cells touching the piles survive.
    lo, hi = ((-86, 42), (66, 77)) if dust else ((87, -51), (160, 51))
    step = 0.61 if dust else 0.62
    x, y = np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step))
    rng = np.random.default_rng(39626 if dust else 39177)
    x += rng.uniform(-0.087, 0.087, x.shape)
    y += rng.uniform(-0.087, 0.087, y.shape)
    z = layer(x, y, dust)
    # Limit slopes near gateways and the soles of flood masts. This only
    # lowers banks; it cannot intrude on walk and parking clearances.
    for _ in range(5):
        for i, j in ((1, 0), (0, 1), (1, 1), (-1, 1), (-1, 0), (0, -1), (1, -1), (-1, -1)):
            d = np.hypot(x - np.roll(x, (i, j), (0, 1)), y - np.roll(y, (i, j), (0, 1)))
            z = np.minimum(z, np.roll(z, (i, j), (0, 1)) + 0.479 * d)
    return tessellate(x, y, z)


def fine_mesh(v, f, dust):
    # Exactly one midpoint per undirected edge: no T-junctions or
    # discontinuities. Clamp the render detail to a finger's breadth of
    # the same triangulated profile used for contact and walk tests.
    edges = np.sort(f[:, [[0, 1], [1, 2], [2, 0]]], axis=2)
    edges, local = np.unique(edges.reshape(-1, 2), axis=0, return_inverse=True)
    m = v[edges].mean(axis=1)
    x, y, z = m.T
    wear = 0.006 * np.sin(x * 8.1 - y * 5.47) + 0.006 * np.cos(y * 7.71 - x * 6.19)
    dz = layer(x, y, dust) - z
    m[:, 2] += np.clip(0.75 * dz + wear, -0.014, 0.019) * smooth(0.004, 0.078, z)
    pts = np.vstack((v, m))
    a, b, c = f.T
    d, e, g = (local.reshape(-1, 3) + len(v)).T
    refined = np.stack((a, d, g, d, b, e, g, e, c, d, e, g), axis=1).reshape(-1, 3)
    return pts, refined


def banks(p, c, dust, centre):
    v, f = grade(dust)

    def uv(q):
        return (q[:, :2] - centre[:2]) * [0.5, -0.5]

    deposit(c, v - centre, f, uv(v), "gun")
    pts, faces = fine_mesh(v, f, dust)
    deposit(p, pts - centre, faces, uv(pts), "dust" if dust else "firn")
