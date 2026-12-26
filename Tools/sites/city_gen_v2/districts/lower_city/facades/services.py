"""Pressure plant and air handling embedded in closed streetside abutments."""

from __future__ import annotations


from ...crowns.saddle import ALLOY, INK, IRON, SPAR
from .frame import arc, lines, panel, ribbon, shell


def intake(b):
    """Splayed turbine vanes turning into a side intake with inspection shutters."""
    q, w, h = b.q, b.w, b.h
    drift = b.rng.uniform(0.092, 0.173) * w
    start = -0.5 * w + 0.041
    gate = b.rng.uniform(0.19, 0.26) * w
    span = gate - start
    panel(q, 0, h * 0.5, w - 0.037, h - 0.086, b.liner, 0.037, 0.098)
    side = 0.5 * w - 0.054 - gate
    rack = q.moved(gate + side * 0.5)
    panel(rack, 0, h * 0.5, side - 0.018, h - 0.18, b.coat, 0.092, 0.093, n=2, solid=True)
    # Deep vertical slot and guides. Slats underneath use a true tilted section.
    opening = min(h * 0.53, 2.22)
    panel(rack, 0, h * 0.61, 0.71 * side, opening, INK, 0.106, 0.082, 0.082)
    count = max(5, round(opening / 0.172))
    for j in range(count):
        y = 0.61 * h + opening * ((j + 0.5) / count - 0.5) * 0.91
        rack.moved(0, y, 0.126).pitched(-22.0).box(0, 0, 0, 0.69 * side, 0.077, 0.027, b.trim)
    # Inspection ports and captive levers are always at reachable height.
    y = min(1.05, h * 0.218)
    panel(rack, 0, y, side * 0.741, 0.392, b.liner, 0.117, 0.068, 0.081)
    panel(rack, 0, y + 0.051, side * 0.624, 0.158, INK, 0.136, 0.042, 0.109)
    for j in (-1, 1):
        panel(rack, j * side * 0.162, y + 0.051, 0.145 * side, 0.112, b.accent, 0.166, 0.023, 0.129)
        panel(rack, j * side * 0.162, y + 0.054, 0.102 * side, 0.016, b.trim, 0.178, 0, 0.149)
    panel(rack, 0, y - 0.118, side * 0.431, 0.017, b.light, 0.134, 0, 0.109)
    if h > 4.47:
        low = y + 0.291
        high = 0.61 * h - opening * 0.5 - 0.083
        panel(rack, 0, (low + high) * 0.5, side * 0.64, high - low, SPAR, 0.116, 0.062, 0.064)
        for j in (-1, 0, 1):
            panel(
                rack,
                j * side * 0.153,
                (low + high) * 0.5,
                0.052 * side,
                high - low - 0.102,
                b.trim,
                0.133,
                0,
                0.104,
            )
    # The blades sweep in two planes and feather into the skin. Narrow castings
    # at their roots leave a band of visible fins even at grazing angles.
    n = int(min(10, max(5, round(span / b.rng.uniform(0.34, 0.5)))))
    step = (span - drift) / n
    for j in range(n):
        x = start + step * (j + 0.5)
        ratio = j / (n - 1)
        offset = drift * (0.5 + 0.50 * ratio)
        lineset = [
            (0.029, 0, 0.17, 0.116),
            (h * (0.12 + 0.08 * ratio), 0.102, 0.54, 0.185),
            (h * (0.53 + 0.13 * ratio), 0.92, 0.31, 0.166),
            (h * 0.88, 0.99, 0.18, 0.122),
            (h - 0.026, 1.0, 0.083, 0.088),
        ]
        faces = []
        for y, shift, spread, out in lineset:
            left = x + offset * shift - step * spread * 0.5
            right = left + step * spread
            faces.append(
                [
                    (left, y, 0.031),
                    (left + 0.11 * step * spread, y, out - 0.016),
                    (right - 0.24 * step * spread, y, out),
                    (right, y, 0.031),
                ]
            )
        q.loft(faces, b.accent if j == n - 2 else b.coat)
        # A slim wear strip on some leading edges.
        if j in (0, n - 1) or j % 3 == 1:
            xy = [(x + offset * m, y, 0.173) for y, m, _, _ in lineset[1:3]]
            q.beam(*xy, 0.017, b.trim, 0.029)
    # Shared plenum and heel with a narrow illuminated reveal.
    for y, k in ((0.076, 0), (h - 0.079, drift)):
        panel(
            q,
            (start + gate - drift) * 0.5 + k,
            y,
            span - drift + 0.046,
            0.13,
            SPAR,
            0.104,
            0.024,
            0.029,
        )
    panel(
        q,
        start + (span - drift) * 0.49,
        0.073,
        (span - drift) * 0.79,
        0.021,
        b.light,
        0.117,
        0.008,
        0.093,
    )


def manifold(b):
    """Pressure isolator, heavy segmented locking ring and paired return conduits."""
    q, w, h = b.q, b.w, b.h
    panel(q, 0, h * 0.5, w - 0.042, h - 0.056, b.liner, 0.035, 0.15, n=2)
    r = min(1.18, w * 0.299, h * 0.303)
    cx = b.rng.uniform(-0.122, -0.074) * w
    cy = b.rng.uniform(0.41, 0.53) * min(h, 5.5)
    # Nested cowlings sweep into the pressure face. The circular seal remains
    # visibly separated from its collar by a dark annulus.
    disk = q.moved(cx, cy)
    disk.drum(0, 0, 0.061, 1.072 * r, 1.072 * r, 0.074, INK, 24)
    disk.ring(0, 0, 0.102, r, r, 0.142 * r, 0.072, b.coat, 24)
    disk.drum(0, 0, 0.070, 0.786 * r, 0.786 * r, 0.118, b.liner, 14, True)
    phase = b.rng.choice((0.0, 22.5, 45.0))
    for j in range(4):
        angle = j * 90 + phase
        arc(disk, 0, 0, 0.887 * r, angle + 6, angle + 67, 0.056 * r, b.trim, 0.129, 0.154, 6)
        dog = disk.moved(yaw=angle - 7)
        panel(dog, 0.925 * r, 0, 0.285 * r, 0.149 * r, b.accent, 0.181, 0.025, 0.111)
    # Recessed stepped seal inside the ring with quarter-turn catches at the ears.
    for i in range(4):
        a = disk.moved(yaw=phase + 90 * i - 7)
        a.drum(0.924 * r, 0, 0.185, 0.038, 0.038, 0.016, IRON, 6)
        a.drum(0.670 * r, 0, 0.141, 0.038, 0.038, 0.034, b.trim, 6)
    face = disk.moved(yaw=b.rng.choice((-26.0, 0.0, 27.0, 63.0)))
    panel(face, 0, 0, r * 1.243, r * 0.612, b.coat, 0.139, r * 0.211, 0.117)
    panel(face, 0, 0, r * 1.191, r * 0.48, INK, 0.146, r * 0.206, 0.132, n=2)
    for i in range(-2, 3):
        panel(face, i * r * 0.157, 0, r * 0.044, r * 0.31, b.trim, 0.163, 0, 0.139)
    for i in (-1, 1):
        panel(face, 0, i * r * 0.493, r * 0.37, 0.031, b.light, 0.143, 0.015, 0.118)
    # Service risers terminate at an embedded expansion joint above the collar.
    riser = 0.392 * w
    lo = cx - 0.52 * r
    for i in (-1, 1):
        x = riser + 0.059 * w * i
        end = lo + 0.073 * i
        thickness = 0.061 if i < 0 else 0.102
        y = cy + 1.12 * r + (0.107 if i > 0 else 0)
        q.cable(
            [
                (x, 0.044, 0.076),
                (x, y - 0.16, 0.076),
                (x - 0.04, y - 0.043, 0.076),
                (x - 0.155, y, 0.076),
                (end + 0.06, y, 0.076),
                (end, y + 0.068, 0.076),
                (end, h - 0.052, 0.076),
            ],
            thickness,
            b.trim if i < 0 else ALLOY,
            n=7,
        )
    # A raised clamp attaches both conduit runs to the casing at each join.
    for y in (0.104, cy * 0.82, cy + 0.82 * r):
        panel(q, riser, y, 0.19 * w, 0.10, b.coat, 0.156, 0.017)
    panel(q, lo, h - 0.102, r * 0.59, 0.154, b.accent, 0.143, 0.034)
    # On high walls the clamp rail incorporates a separate return grille.
    gap = h - (cy + 1.12 * r)
    if gap > 1.28:
        y = h - 0.52 * gap
        panel(q, 0.102 * w, y, w * 0.626, gap * 0.646, SPAR, 0.072, 0.104)
        for j in range(7):
            x = (j * 0.079 - 0.143) * w
            panel(q, x, y, 0.039 * w, gap * 0.501, b.coat, 0.129, 0, 0.047)
    # Tubular leads terminate in a raised service foot along the pavement.
    panel(q, cx, 0.081, 1.41 * r, 0.121, b.coat, 0.119, 0.042)
    for sign in (-1, 1):
        x = cx + sign * 0.52 * r
        q.beam((x, 0.107, 0.077), (x, cy - 0.879 * r, 0.077), 0.091, SPAR, n=7)


def outrigger(b):
    """Forked flying brace framing a recessed heat exchanger."""
    q, w, h = b.q, b.w, b.h
    panel(q, 0, h * 0.5, w - 0.042, h - 0.072, b.liner, 0.034, 0.16)
    neck = 0.5 * w * b.rng.uniform(-0.29, 0.29)
    joint = b.rng.uniform(0.26, 0.43) * h
    flare = 0.25 * w
    # Each heat sink blade gets a different chord as the throat opens out.
    panel(q, 0, h * 0.78, flare * 2, 0.39 * h, INK, 0.051, 0.13)
    n = min(17, round(0.47 * w / 0.124))
    for i in range(n):
        offset = (i + 0.5) / n - 0.5
        y = joint + (h - joint) * (0.13 + 0.69 * abs(offset))
        panel(
            q,
            offset * flare * 1.87,
            (y + h) * 0.5 - 0.055,
            0.031,
            h - 0.11 - y,
            b.trim,
            0.093,
            0.009,
            0.042,
        )
    for s in (-1, 1):
        root = neck + s * 0.035
        x = 0.459 * w * s
        mid = neck + (x - neck) * 0.62
        blade = [
            (0.026, root + s * 0.068 * w, 0.065 * w),
            (joint, root + s * 0.078 * w, 0.059 * w),
            (joint + (h - joint) * 0.64, mid, 0.048 * w),
            (h - 0.038, x, 0.032 * w),
        ]
        ribbon(q, [(y, a - k, a + k) for y, a, k in blade], 0.012, 0.169, b.coat, True)
        ribbon(q, [(y, a - 0.45 * k, a + 0.21 * k) for y, a, k in blade], 0.161, 0.182, b.liner)
        lines(q, [(a, y) for y, a, k in blade[1:4]], 0.028, b.light, 0.019, z=0.181)
        # Folded wind baffle on the outside, diminishing up the span.
        a = q.moved(side=s)
        shell(
            a,
            [
                (0.236 * w, 0.036),
                (0.484 * w, 0.036),
                (0.484 * w, 0.794 * h),
                (0.274 * w, 0.328 * h),
            ],
            0.024,
            0.087,
            SPAR,
        )
        trim = [(0.249 * w, 0.053), (0.288 * w, 0.307 * h), (0.475 * w, 0.724 * h)]
        lines(a, trim, 0.041, b.accent, 0.032, z=0.095)
        field = [
            (0.281 * w, 0.055),
            (0.470 * w, 0.055),
            (0.470 * w, 0.61 * h),
            (0.314 * w, 0.255 * h),
        ]
        shell(a, field, 0.082, 0.112, b.coat)
        shell(
            a,
            [(0.395 * w, 0.061), (0.475 * w, 0.061), (0.475 * w, 0.552 * h), (0.395 * w, 0.36 * h)],
            0.108,
            0.139,
            b.liner,
        )
        panel(a, 0.446 * w, 0.224 * h, 0.018 * w, 0.26 * h, b.trim, 0.149, 0.011, 0.127)
        for i in range(3):
            y = 0.086 * h + 0.091 * i
            panel(a, 0.343 * w, y, 0.083 * w, 0.027, b.liner, 0.124, 0, 0.100)
    panel(q, neck, 0.173 * h, 0.116 * w, 0.286 * h, INK, 0.129, 0.086)
    panel(q, neck, 0.171 * h, 0.072 * w, 0.211 * h, b.trim, 0.151, 0.059, 0.112)
    panel(q, 0, h - 0.093, flare * 2.25, 0.136, b.accent, 0.128, 0.039)


def flue(b):
    """Armoured flues converge from staggered basement joints into the heat hood."""
    q, w, h = b.q, b.w, b.h
    panel(q, 0, h * 0.5, w - 0.055, h - 0.071, SPAR, 0.033, 0.14)
    n = min(5, max(3, round(w / b.rng.uniform(0.79, 1.24))))
    bend = b.rng.uniform(0.21, 0.39)
    for s in (-1, 1):
        panel(q, 0.397 * w * s, h * 0.5, 0.151 * w, h - 0.12, b.liner, 0.074, 0.099)
        for f in (0.099, 0.901):
            panel(
                q,
                0.396 * w * s,
                h * f,
                0.128 * w,
                min(0.409, 0.111 * h),
                b.coat,
                0.143,
                0.044,
                0.069,
            )
            panel(q, 0.396 * w * s, h * f, 0.072 * w, 0.031, b.accent, 0.158, 0, 0.139)
        for a in (-0.025, 0.025):
            x = (0.398 + a) * w * s
            panel(q, x, h * 0.5, 0.035 * w, h * 0.631, INK, 0.086, 0, 0.069)
            panel(q, x, h * 0.5, 0.018 * w, h * 0.56, b.trim, 0.110, 0, 0.077)
    for i in range(n):
        t = (i + 0.5) / n
        x = (0.61 * t - 0.31) * w
        dx = 0.093 * w * (0.23 + 0.77 * t)
        y = h * (bend + 0.21 * t)
        # Bent supply with two cast brass sleeves and an independent tracer.
        curve = [
            (x - dx, 0.140),
            (x - dx, y - 0.16),
            (x - dx * 0.84, y - 0.068),
            (x - 0.16 * dx, y + 0.086),
            (x, y + 0.19),
            (x, h - 0.142),
        ]
        q.cable([(a, c, 0.092) for a, c in curve], 0.134, b.trim if i % 3 else ALLOY, n=7)
        if i in (0, n - 1):
            q.cable([(a + 0.105, c, 0.070) for a, c in curve], 0.044, b.accent, n=6)
        for f, sign in ((0.119, -1), (0.859, 1)):
            cx = x - (dx if sign < 0 else 0)
            panel(q, cx + 0.029, h * f, 0.278, 0.122, b.coat, 0.168, 0)
            panel(q, cx + 0.007, h * f, 0.095, 0.045, b.accent, 0.180, 0, 0.155)
    for f in (0.047, 0.953):
        panel(q, 0, f * h, 0.612 * w, min(0.43, 0.088 * h), b.coat, 0.172, 0.059, solid=True)
        panel(q, 0, f * h, 0.468 * w, 0.036, b.liner, 0.181, 0.013, 0.159)
        panel(q, 0.113 * w, f * h, 0.222 * w, 0.017, b.light, 0.190, 0, 0.172)
