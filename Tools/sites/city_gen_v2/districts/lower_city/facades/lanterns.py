"""Privacy screens, extractor canopies and illuminated ceramic returns."""

from __future__ import annotations

from math import ceil

from ...crowns.saddle import INK, SPAR
from .frame import TEAK, TILE, WARM, WOOD, arc, lines, panel, ribbon, shell


def clerestory(b):
    """Back-of-house elevation with a continuous high transom and stepped sunbreaks."""
    q, w, h = b.q, b.w, b.h
    lower = b.rng.uniform(0.97, 1.24)
    upper = min(lower + b.rng.uniform(1.14, 1.58), h - 0.32)
    panel(q, 0, h * 0.5, w - 0.028, h - 0.062, b.coat, 0.043, 0.117, n=2)
    mid = (lower + upper) * 0.5
    rise = upper - lower
    panel(q, 0, mid, w - 0.124, rise + 0.11, b.trim, 0.074, 0.127)
    panel(q, 0, mid, w - 0.192, rise, INK, 0.086, 0.095, 0.057, n=2)
    # Each field of the transom carries its own off-axis privacy louvres.
    n = max(3, round(w / b.rng.uniform(0.74, 1.10)))
    pitch = (w - 0.31) / n
    for i in range(n):
        x = pitch * (i + 0.5 - 0.5 * n)
        panel(q, x, mid, pitch - 0.064, rise - 0.098, b.liner, 0.102, 0.076, 0.063)
        panel(
            q,
            x,
            mid + 0.23 * rise,
            pitch - 0.137,
            0.313 * rise,
            WARM if i % 3 else b.light,
            0.111,
            0.076,
            0.084,
        )
        for k in range(4):
            y = mid + rise * (0.023 + 0.115 * k)
            q.moved(x, y, 0.121).pitched(-19.0 if i % 3 else -54.0).box(
                0, 0, 0, pitch - 0.107, 0.094, 0.026, b.accent if i % 2 else b.trim
            )
        panel(q, x, mid - 0.24 * rise, pitch - 0.177, 0.308 * rise, SPAR, 0.123, 0, 0.089)
        panel(q, x, mid - 0.128 * rise, pitch - 0.274, 0.020, b.trim, 0.136, 0, 0.104)
    # Projecting hood and a return at the bottom of the duct bank.
    for y in (lower - 0.049, upper + 0.054):
        q.loft(
            [
                [(-x, y - a, d), (x, y - a, d), (x, y + a, d), (-x, y + a, d)]
                for x, a, d in ((0.5 * w - 0.047, 0.083, 0.011), (0.5 * w - 0.163, 0.027, 0.191))
            ],
            b.trim,
            True,
        )
    # Articulated dado with worktop-height folds. The skin is closed to the street.
    pitch = (w - 0.19) / (n + 1)
    for i in range(n + 1):
        x = (i - 0.5 * n) * pitch
        a = lower - 0.194
        panel(q, x, 0.522 * a, pitch - 0.033, a - 0.081, b.liner, 0.096, 0.065)
        for s in (-1, 1):
            blade = q.moved(x, 0.523 * a, side=s)
            shell(
                blade,
                [
                    (0.026, -0.394 * a),
                    (0.438 * pitch, -0.25 * a),
                    (0.438 * pitch, 0.378 * a),
                    (0.026, 0.204 * a),
                ],
                0.077,
                0.126,
                TEAK if i % 3 == 1 else b.coat,
            )
    # High cuts expose a separate ventilated attic, with a pronounced kicked edge.
    if h - upper > 0.61:
        height = h - upper - 0.273
        cy = h - 0.086 - height * 0.5
        panel(q, 0, cy, w - 0.184, height, b.liner, 0.061, 0.108)
        count = min(18, max(6, int(w / 0.274)))
        for j in range(count):
            x = (j + 0.5 - count * 0.5) * (w - 0.306) / count
            span = height * 0.94
            q.beam(
                (x - 0.024, cy - 0.49 * span, 0.074),
                (x + 0.024, cy + 0.49 * span, 0.074),
                0.064,
                b.trim,
                0.067,
            )


def kiln(b):
    """Copper-jacketed extraction flues with fan-shaped ceramic flutes and light slits."""
    q, w, h = b.q, b.w, b.h
    n = max(2, min(3, round(w / b.rng.uniform(1.37, 1.75))))
    pitch = (w - 0.129) / n
    panel(q, 0, h * 0.5, w - 0.028, h - 0.043, b.liner, 0.039, 0.12)
    # A pair of offset bronze collars grounds each rising fan of ornamental brick.
    burner = min(1.64, 0.45 * h)
    for i in range(n):
        x = (i + 0.5 - 0.5 * n) * pitch
        a = q.moved(x)
        radius = 0.329 * pitch
        throat = 0.19 * pitch
        y = burner + (i % 2) * 0.135
        panel(a, 0, y * 0.5 + 0.032, 0.887 * pitch, y - 0.086, b.coat, 0.082, 0.197, 0.022, n=2)
        panel(a, 0, y * 0.51 + 0.05, 0.623 * pitch, y - 0.29, TILE, 0.097, 0.22, 0.068, n=2)
        # Hot inner slits flank a dark removable screen.
        for s in (-1, 1):
            panel(a, s * throat, 0.54 * y, 0.042, 0.48 * y, b.light, 0.113, 0.018, 0.074)
        ribbon(
            a,
            [
                (0.18 * y, -0.142 * pitch, 0.142 * pitch),
                (0.39 * y, -0.168 * pitch, 0.168 * pitch),
                (0.846 * y, -0.047 * pitch, 0.047 * pitch),
            ],
            0.080,
            0.125,
            WOOD,
        )
        for k in range(4):
            yy = (0.264 + k * 0.118) * y
            panel(a, 0, yy, (0.324 - 0.026 * k) * pitch, 0.034, b.trim, 0.143, 0, 0.113)
        arc(a, 0, y, radius * 0.84, 4.0, 176.0, 0.069 * pitch, b.trim, 0.026, 0.127, 10)
        for k in (-1, 0, 1):
            a.beam(
                (k * throat * 0.76, y - 0.144, 0.072),
                (k * 0.187 * pitch, y + 0.23 * pitch, 0.072),
                0.061,
                b.accent,
                0.083,
            )
        panel(a, 0, y - 0.09, pitch * 0.77, 0.133, b.trim, 0.153, 0.036, 0.058)
        # The leaves lift from a narrow bundled throat into a shallow scalloped soffit.
        start = y + 0.173 * pitch
        for k in (-1, 0, 1):
            x0 = 0.139 * pitch * k
            x1 = 0.307 * pitch * k
            mid = start + 0.58 * (h - start)
            shape = [
                (start, x0 - 0.033 * pitch, x0 + 0.033 * pitch),
                (mid, x0 * 0.58 + x1 * 0.42 - 0.085 * pitch, x0 * 0.58 + x1 * 0.42 + 0.085 * pitch),
                (h - 0.09, x1 - 0.137 * pitch, x1 + 0.137 * pitch),
            ]
            ribbon(a, shape, 0.031, 0.107, b.coat if k else b.accent)
        panel(a, 0, h - 0.096, pitch * 0.95, 0.098, b.trim, 0.127, 0)
    # Continuous toe rail, integrating the bases across the whole bay.
    panel(q, 0, 0.092, w - 0.066, 0.142, SPAR, 0.157, 0.022, solid=True)
    panel(q, 0, 0.099, w - 0.292, 0.031, b.trim, 0.172, 0, 0.138)


def arcade(b):
    """Cusped limestone screens with an overlaid bronze tracery and luminous reveals."""
    q, w, h = b.q, b.w, b.h
    panel(q, 0, h * 0.5, w - 0.03, h - 0.061, b.coat, 0.041, 0.15)
    n = max(2, min(4, round(w / b.rng.uniform(1.21, 1.56))))
    pitch = (w - 0.11) / n
    # Pointed Oldtown arches become broad-shouldered shades in the apartments.
    cap_width, elbow, depth = {
        "midtown_residential": (0.152, 0.306, 0.552),
        "capitol_civic": (0.089, 0.175, 0.92),
    }.get(b.zone, (0.018, 0.212, 0.88))
    for i in range(n):
        x = (i + 0.5 - n * 0.5) * pitch
        a = q.moved(x)
        cap = h - 0.18 - (i % 2) * 0.081
        sill = 0.291 + 0.10 * (i % 2)
        size = cap - sill
        haunch = cap - min(0.42 * size, depth * pitch)
        # Deep eyebrow and the vertical folds at its spring line.
        crown = cap_width + 0.026
        waist = elbow + 0.051
        ribbon(
            a,
            [
                (sill, -0.24 * pitch, 0.24 * pitch),
                (sill + 0.149, -0.376 * pitch, 0.376 * pitch),
                (haunch, -0.376 * pitch, 0.376 * pitch),
                (haunch + 0.51 * (cap - haunch), -waist * pitch, waist * pitch),
                (cap, -crown * pitch, crown * pitch),
            ],
            0.025,
            0.067,
            b.liner,
        )
        for s in (-1, 1):
            side = a.moved(side=s)
            stations = [
                (0.055, 0.354, 0.432),
                (sill + 0.169, 0.317, 0.428),
                (haunch, 0.317, 0.424),
                (0.5 * (haunch + cap), elbow, elbow + 0.093),
                (cap, cap_width, cap_width + 0.084),
            ]
            ribbon(side, [(y, v * pitch, j * pitch) for y, v, j in stations], 0.035, 0.169, b.coat)
            trace = [(0.5 * (v + j) * pitch, y) for y, v, j in stations]
            lines(side, trace, 0.029, b.trim, 0.021, z=0.169)
            panel(
                side,
                0.26 * pitch,
                0.5 * (haunch + sill),
                0.032,
                haunch - sill - 0.145,
                b.light,
                0.084,
                0,
                0.052,
            )
        # Braided wooden infill in the lower part, with a metal tie at the impost.
        count = min(9, max(4, ceil((haunch - sill) / 0.352)))
        for j in range(count):
            y = sill + (j + 0.5) * (haunch - sill) / count
            a.moved(0, y, 0.080).pitched(26.0).box(0, 0, 0, 0.448 * pitch, 0.076, 0.049, TEAK)
        panel(a, 0, haunch, 0.807 * pitch, 0.092, b.trim, 0.178, 0.032)
        height = cap - haunch
        panel(
            a,
            0,
            haunch + 0.38 * height,
            0.042 + cap_width * pitch,
            0.425 * height,
            b.accent,
            0.113,
            0.021,
        )
        panel(a, 0, cap, 2 * crown * pitch + 0.057, 0.074, b.trim, 0.182, 0, 0.035)
        panel(a, 0, sill - 0.042, pitch * 0.86, 0.124, b.liner, 0.178, 0.034)
