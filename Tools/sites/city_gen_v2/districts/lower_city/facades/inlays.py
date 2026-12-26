"""Continuous formed reflectors, orbital light guides and civic reliefs."""

from __future__ import annotations

from math import cos, sin, tau

from ...crowns.saddle import INK
from .frame import arc, panel, ribbon


def eclipse(b):
    """Calibrated solar disk in a fan of tilted reflecting fins."""
    q, w, h = b.q, b.w, b.h
    panel(q, 0, h * 0.5, w - 0.03, h - 0.049, b.liner, 0.035, 0.17, n=2)
    # The ellipse occupies the lower two storeys on tall faces.
    radius = min(1.48, 0.307 * w, 0.314 * h)
    cy = min(h * 0.484, 2.89)
    x = b.rng.uniform(-0.083, 0.083) * w
    axis = q.moved(x, cy, yaw=b.rng.uniform(-45.0, 32.0))
    n = min(19, max(9, int(w / 0.226)))
    step = (w - 0.12) / n
    for j in range(n):
        a = (j + 0.5 - 0.5 * n) * step
        # Set a slight facet across every blade, following the reflected sun.
        tip = a + step * 0.09
        blade = [
            (a - 0.389 * step, 0.052),
            (a + 0.388 * step, 0.052),
            (tip + 0.27 * step, h - 0.062),
            (tip - 0.407 * step, h - 0.062),
        ]
        q.loft(
            [
                [(p, y, 0.024) for p, y in blade],
                [(p, y, 0.044 + 0.016 * (i in (0, 3))) for i, (p, y) in enumerate(blade)],
            ],
            b.coat,
        )
    axis.drum(0, 0, 0.072, radius, radius, 0.069, b.liner, 28)
    axis.drum(0, 0, 0.067, 0.677 * radius, 0.677 * radius, 0.111, INK, 16, True)
    gold = axis.moved(0.156 * radius, 0.06 * radius)
    gold.lathe(
        (
            (0.102, 0.47 * radius),
            (0.128, 0.47 * radius),
            (0.149, 0.392 * radius),
            (0.166, 0.151 * radius),
            (0.167, 0.088 * radius),
        ),
        b.trim,
        20,
    )
    # Different inner and outer radii carry the illuminated and returned arcs.
    for r, start, end, thick, mat, d in (
        (1.036, -89, 122, 0.044, b.trim, 0.121),
        (0.822, 96, 277, 0.022, b.light, 0.126),
        (0.765, 22, 191, 0.073, b.trim, 0.128),
        (0.601, 113, 263, 0.026, b.light, 0.139),
    ):
        arc(
            axis,
            0,
            0,
            r * radius,
            start,
            end,
            thick * radius,
            mat,
            0.031,
            d,
            round((end - start) / 10),
        )
    for angle in (-76.0, -11.0, 75.0, 119.0):
        a = axis.moved(yaw=angle)
        panel(a, 0.947 * radius, 0, 0.361 * radius, 0.035, b.accent, 0.144, 0)
        panel(a, 1.06 * radius, 0, 0.086 * radius, 0.049, b.trim, 0.169, 0.015, 0.134)
    # Optical datum continues up the taller retaining cuts, never past the soffit.
    for y0, y1 in ((0.116, cy - 1.142 * radius), (cy + 1.142 * radius, h - 0.116)):
        if y1 > y0 + 0.14:
            panel(q, x, 0.5 * (y0 + y1), 0.092, y1 - y0, b.trim, 0.087, 0)
            panel(q, x, 0.5 * (y0 + y1), 0.024, y1 - y0 - 0.092, b.light, 0.102, 0, 0.071)


def resonator(b):
    """Sinuous, mechanically clamped light guides crossing an acoustic baffle."""
    q, w, h = b.q, b.w, b.h
    panel(q, 0, h * 0.5, w - 0.042, h - 0.057, b.liner, 0.037, 0.146, n=2)
    n = min(15, max(9, round(w / 0.297)))
    pitch = (w - 0.164) / n
    phase = b.rng.uniform(0, tau)
    height = min(1.16, 0.217 * h)
    centre = min(h * 0.467, 2.43)
    waves = b.rng.uniform(0.69, 1.23)

    def wave(t):
        return centre + height * (
            0.75 * sin(t * waves * tau + phase) + 0.223 * sin(t * tau * 2 + phase)
        )

    # Double-curvature ceramic fins rise from the skirt and descend from the crown.
    for i in range(n):
        t = (i + 0.5) / n
        y = wave(t)
        x = (t - 0.5) * (w - 0.164)
        edge = pitch * (0.264 + 0.071 * cos(t * tau * 2 + phase))
        gap = min(0.295, 0.084 * h)
        for lo, hi in ((0.066, y - gap), (y + gap, h - 0.066)):
            d = 0.094 + 0.026 * cos(t * tau * 1.61 + phase)
            ribbon(
                q,
                [
                    (lo, x - edge * 0.61, x + edge * 0.61),
                    (0.47 * lo + 0.53 * hi, x - 0.417 * pitch, x + 0.417 * pitch),
                    (hi, x - edge * 0.76, x + edge * 0.76),
                ],
                0.022,
                d,
                b.coat if i % 5 else b.accent,
            )
    # Every conductor has a physical clamp at the ends and the centreline.
    for i in (-1, 0, 1):
        count = 17
        guide = [
            ((w - 0.191) * (j / count - 0.5), wave(j / count) + i * 0.109, 0.144)
            for j in range(count + 1)
        ]
        q.cable(guide, 0.046 if i else 0.069, b.trim if i else b.light, n=6)
    for t in (0.0, 0.5, 1.0):
        x = (w - 0.191) * (t - 0.5)
        y = wave(t)
        panel(q, x, y, 0.131, 0.553, b.liner, 0.166, 0.047)
        panel(q, x, y, 0.085, 0.369, b.trim, 0.186, 0.042, 0.150)
        panel(q, x, y, 0.038, 0.195, b.accent, 0.193, 0, 0.179)
    # Slim uplights in the exposed creases either side of the main wave.
    for i in range(2, n, 4):
        t = i / n
        x = (t - 0.5) * (w - 0.164)
        y = (0.23 if i % 3 else 0.80) * h
        panel(q, x, y, 0.022, 0.297 * h, b.light, 0.071, 0)
