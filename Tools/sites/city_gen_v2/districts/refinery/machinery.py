"""Sections used on the pressure side of the foundry.

All heights here are metres above the bearing on the retained core. The
bearing is a surveyed joint. Round shells have their own matching collision
skin. Rails, banding and cap screws stay on the visual mesh.
"""

from __future__ import annotations

from ...waterfront_mesh import oval
from ..crowns.saddle import ALLOY, BRASS, INK, IRON, SLATE, SPAR, RED, WHITE
from .core import DECK, STEEL

SEAT = 78.42


def radial(m, n, phase=0.0):
    for i in range(n):
        yield i, m.moved(yaw=phase + 360.0 * i / n)


def shell(m, profile, coat, segments=32, solid=True):
    m.loft([oval(0.0, 0.0, z, r, r, segments) for z, r in profile], coat, solid)


def seam(m, z, r, coat=ALLOY, h=0.16):
    m.ring(0.0, 0.0, z, r + 0.095, r + 0.095, 0.16, h, coat, 32)


def bolt_circle(m, z, r, n, coat=ALLOY):
    for _, b in radial(m, n):
        b.drum(r, 0.0, z, 0.079, 0.079, 0.125, coat, 6)


def collar(m, z, r, coat=BRASS, size=0.29, n=18):
    """Two mating flanges, a dark gasket and a bolt circle."""
    for sign in (-1, 1):
        m.ring(
            0.0,
            0.0,
            z + sign * 0.3 * size,
            r + size,
            r + size,
            size + 0.075,
            0.415 * size,
            coat,
            36,
        )
    m.ring(0.0, 0.0, z, r + 0.74 * size, r + 0.74 * size, size, 0.23 * size, INK, 36)
    if n:
        bolt_circle(m, z + size * 0.51, r + size * 0.51, n)


def markers(m, x, y, z, h=0.86):
    m.drum(x, y, z + 0.5 * h, 0.085, 0.085, h, SPAR, 8)
    m.drum(x, y, z + h, 0.128, 0.128, 0.32, RED, 8)
    m.drum(x, y, z + h + 0.176, 0.136, 0.136, 0.07, STEEL, 8)


def balcony(m, z, r, w, n, coat=SPAR):
    """Outboard walking catwalk with deck knees seated against a round shell."""
    outer = r + w
    m.ring(0.0, 0.0, z - 0.17, outer, outer, w + 0.12, 0.34, DECK, 40, True)
    m.ring(0.0, 0.0, z - 0.2, outer + 0.042, outer + 0.042, 0.14, 0.27, coat, 40)
    for i, b in radial(m, n):
        if i % 2 == 0:
            b.beam(
                (r - 0.075, 0.0, z - 1.42),
                (outer - 0.26, 0.0, z - 0.28),
                0.24,
                coat,
                0.195,
            )
        b.box(outer - 0.155, 0.0, z + 0.51, 0.064, 0.065, 1.12, ALLOY)
    for rise in (0.49, 1.05):
        m.ring(
            0.0, 0.0, z + rise, outer - 0.125, outer - 0.125, 0.062, 0.062, ALLOY, 40
        )


def manifold(m, r, z, top, coat, phase=0.0, width=0.33):
    """Offset riser with swept elbows, paired insulation bands and tied shoes."""
    c = m.moved(yaw=phase)
    x = r + 1.03
    c.cable(
        [
            (r - 0.19, 0.0, z),
            (r + 0.58, 0.0, z),
            (x - 0.128, 0.0, z + 0.142),
            (x, 0.0, z + 0.48),
            (x, 0.0, top - 0.48),
            (x - 0.128, 0.0, top - 0.142),
            (r + 0.58, 0.0, top),
            (r - 0.19, 0.0, top),
        ],
        width,
        coat,
        10,
    )
    count = max(1, int((top - z) / 6.0))
    for k in range(count):
        h = z + (top - z) * (k + 0.5) / count
        c.box(r + 0.49, 0.0, h, 1.2, width + 0.076, 0.136, SPAR, cut=0.033)
        c.drum(x, 0.0, h + 0.09, 0.65 * width, 0.65 * width, 0.244, IRON, 10)
        c.drum(x, 0.0, h + 0.199, 0.67 * width, 0.67 * width, 0.064, ALLOY, 10)


def locker(m, x, y, z, d=1.0, coat=SLATE):
    m.box(x, y, z + 1.14, d, 1.88, 2.28, coat, True, cut=0.138, segments=2)
    front = x + d * 0.5
    m.box(front, y, z + 1.15, 0.14, 1.58, 1.99, INK)
    for j in range(7):
        m.box(front + 0.076, y, z + 0.37 + j * 0.189, 0.12, 1.48, 0.098, STEEL)
    m.box(front + 0.09, y + 0.41, z + 1.93, 0.089, 0.54, 0.088, WHITE)
    m.box(front + 0.09, y - 0.45, z + 1.93, 0.089, 0.42, 0.088, BRASS)


def track(m, z, w, y, x=0.0):
    """Parallel service rails above a short straight catwalk."""
    for s in (-1, 1):
        for h in (0.52, 1.077):
            m.box(x, s * y, z + h, w, 0.056, 0.061, ALLOY)
        for k in range(7):
            m.box(
                x + (k / 6.0 - 0.5) * (w - 0.05),
                s * y,
                z + 0.54,
                0.07,
                0.07,
                1.10,
                STEEL,
            )


def shoulder(m, r, coat, n=16):
    shell(m, [(-0.046, 17.09), (0.36, 17.09), (0.73, 16.73), (0.93, 16.73)], SLATE, 48)
    seam(m, 0.283, 17.08, STEEL, 0.19)
    m.ring(0.0, 0.0, 0.993, 16.42, 16.42, 16.49 - r, 0.19, DECK, 48, True)
    for i, b in radial(m, n):
        b.box(16.27, 0.0, 1.03, 1.017, 1.31, 0.45, SPAR, cut=0.14, segments=3)
        b.box(16.359, 0.0, 1.26, 0.61, 1.25, 0.13, coat)
        if i % 4 == 0:
            markers(b, 16.36, 0.0, 1.28)
    for i, b in radial(m, 32):
        b.box(16.392, 0.0, 1.603, 0.091, 0.091, 1.205, STEEL)
    for z in (1.65, 2.156):
        m.ring(0.0, 0.0, z, 16.425, 16.425, 0.072, 0.067, ALLOY, 32)
