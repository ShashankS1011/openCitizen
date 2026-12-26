"""Sections in the vertical plane. Draw X across, height up and depth out."""

from __future__ import annotations

from math import cos, sin, pi, hypot


def spar(p, a, b, width, back, face, coat, solid=False):
    """A capped flat beam perpendicular to the glazing, including at a bend."""
    x, z = a
    u, v = b
    length = hypot(u - x, v - z)
    flat = (-0.5 * (v - z) * width / length, 0.5 * (u - x) * width / length)

    def section(t):
        dx, dz = flat
        return ((x - dx, z - dz, t), (u - dx, v - dz, t), (u + dx, v + dz, t), (x + dx, z + dz, t))

    p.loft([section(back), section(face)], coat, solid)


def strip(p, points, width, back, front, coat, solid=False):
    for a, b in zip(points, points[1:]):
        spar(p, a, b, width, back, front, coat, solid)


def sash(p, x, z, w, h, corner=0.21):
    """Deep shadow rebate, copper weatherseal and recessed blue-green glazing."""
    q = p.moved(x, z)
    c = min(corner, w * 0.24, h * 0.24)
    q.box(0.0, 0.0, 0.048, w, h, 0.138, p.graphite, True, cut=c)
    q.rim(0.0, 0.0, 0.09, w - 0.042, h - 0.042, 0.096, c - 0.019, 0.189, p.hull, 1)
    q.box(0.0, 0.0, 0.130, w - 0.228, h - 0.228, 0.077, p.pane, cut=max(0.031, c - 0.102))
    q.rim(0.0, 0.0, 0.142, w - 0.219, h - 0.219, 0.042, max(0.055, c - 0.096), 0.063, p.bronze, 1)
    # Form a single vertical span of reflected light without luminous glass.
    clear = w - 0.413
    cols = max(1, round(clear / 1.811))
    for j in range(1, cols):
        q.box(clear * (j / cols - 0.5), 0.0, 0.199, 0.067, h - 0.264, 0.088, p.graphite)
    n = max(1, round(h / 3.18))
    for j in range(1, n):
        q.box(0.0, (h - 0.224) * (j / n - 0.5), 0.204, w - 0.24, 0.101, 0.092, p.graphite)
    q.box(-0.5 * w + 0.188, 0.0, 0.177, 0.047, h - 0.35, 0.022, p.cobalt)


def vent(p, x, z, w, h, *, shade=False):
    """Dark inlets, alternating blades and the transverse actuator."""
    q = p.moved(x, z)
    q.box(0.0, 0.0, 0.062, w, h, 0.159, p.darkport, True, cut=0.112)
    q.rim(0.0, 0.0, 0.104, w - 0.08, h - 0.08, 0.086, 0.112, 0.134, p.slate, 1)
    count = max(3, int((h - 0.19) / (0.46 if shade else 0.256)))
    for j in range(count):
        offset = (j + 0.5) / count - 0.5
        at = offset * (h - 0.36)
        # blade lip slopes downwards toward the weather side
        m = q.moved(0.0, at, 0.14).pitched(24.0 if shade else 18.0)
        m.box(
            0.0,
            0.0,
            0.123,
            w - 0.30,
            0.07,
            0.36 if shade else 0.276,
            p.bronze if j % 4 == 1 else p.steel,
        )
    q.box(w * 0.27, 0.0, 0.31, 0.086, h - 0.19, 0.168, p.graphite)
    q.box(w * 0.27, 0.13 * h, 0.397, 0.048, 0.21 * h, 0.031, p.lit)


def bow(p, x, z, w, h, t, depth, coat):
    """Draw an inclined structural arch and the slim bronze front edge."""
    pts = []
    for j in range(13):
        a = j * pi / 12
        pts.append((x - 0.5 * w * cos(a), z + h * sin(a)))
    strip(p, pts, t, 0.042, depth, coat, True)
    strip(p, pts, 0.054, depth - 0.005, depth + 0.047, p.brass)


def hood(p, x, z, w, depth=1.561):
    """Taper a horizontal sunshade towards its drip edge."""
    q = p.moved(x, z)
    q.taper(
        0.0,
        0.0,
        0.038,
        w,
        0.386,
        0.132,
        [(0.0, 0.071), (0.184, 0.0), (depth - 0.078, 0.108), (depth - 0.038, 0.135)],
        p.hull,
        True,
        n=1,
    )
    q.box(0.0, 0.0, depth, w - 0.361, 0.068, 0.037, p.bronze)
    q.box(0.0, -0.167, 0.394, w * 0.74, 0.097, 0.067, p.lit)
    for dx in (-0.413 * w, 0.413 * w):
        q.beam((dx, -0.115, depth * 0.82), (dx, -0.706, 0.094), 0.146, p.graphite, 0.165, True)


def rail(p, x, z, w, h, coat, *, forward=0.50):
    q = p.moved(x, z)
    q.taper(
        0.0,
        0.0,
        -0.021,
        w,
        h,
        0.11,
        [(0.0, 0.043), (0.111, 0.0), (forward - 0.043, 0.046), (forward, 0.076)],
        coat,
        True,
        n=1,
    )
    q.box(0.0, 0.0, forward - 0.011, w * 0.17, h * 0.93, 0.032, p.bronze)
