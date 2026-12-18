"""Skirting and wear plates bonded to existing sealed concrete.

The stock wall face is +10 mm from each mounting plane. Every relief
finish below 3.25 m lies within 9 mm of a previously solid face. The
workshop's eight beam strips attach directly to the old outer flanges.
"""

from __future__ import annotations

from .metal import flat, panel, extrusion, slot


def panel_field(q, s, x0, x1, n):
    w = (x1 - x0) / n
    top = 3.754
    flat(q, (x0 + x1) * 0.5, top * 0.5 + 0.044, (x1 - x0), top - 0.088, 0.0123, q.graphite)
    for j in range(n):
        a = q.moved(x0 + (j + 0.5) * w, side=(-1 if j % 2 else 1))
        # A skirt of interlocked, pressed panels. The service seams turn
        # out at the foot rather than terminating in a row of blank signs.
        colour = q.slate if s.type != "tidal" else s.skin
        panel(a, 0, 1.991, w - 0.049, 2.597, -0.009, 0.0233, colour, 0.119)
        a.box(0, 0.438, 0.003, w - 0.047, 0.414, 0.0246, q.tire)
        k = w * 0.5 - 0.131
        # A folded plate returns the shadow line along the upper shoulder.
        h = 2.53 if (j // 2) % 2 else 2.808
        extrusion(
            a, [(-k, h - 0.49), (-k + 0.355, h), (k, h), (k, 3.201), (-k, 3.201)], 0.011, 0.0159, q.graphite
        )
        for off in (0.0, 0.119):
            flat(a, 0.033, h + 0.121 + off, w - 0.986, 0.048, 0.0182, q.steel)
        flat(a, 0, 0.319, w - 0.174, 0.04, 0.0187, q.steel)
        flat(a, 0, 0.88, w - 0.381, 0.022, 0.0169, s.lip)
        # Folded contact plate and flush ventilation slots. Keep all relief
        # inside the clearance of the steel flanges on the front elevation.
        if (j % 3 == 0 and n > 2) or (j == 1 and n == 2):
            x = -0.128
            width = w * 0.362
            for i in range(7):
                flat(a, x, 1.22 + 0.084 * i, width - 0.058 * i, 0.051, 0.0176, q.graphite)
            for side in (-1, 1):
                flat(a, x + side * (width * 0.5 + 0.061), 1.469, 0.033, 0.62, 0.0165, s.cheek)
        else:
            x = -k + 0.343
            extrusion(
                a,
                [
                    (x - 0.1, 1.043),
                    (x + 0.046, 1.043),
                    (x + 0.238, 1.83),
                    (x + 0.133, 2.243),
                    (x - 0.1, 2.147),
                ],
                0.011,
                0.0163,
                q.graphite,
            )
            for i in range(3):
                flat(a, x + 0.022, 1.932 - 0.186 * i, 0.093, 0.054, 0.0185, s.cheek)
            if s.type == "quench":
                for i in range(min(4, int((w * 0.5 - 0.256) / 0.134))):
                    b = i * 0.134
                    a.face(
                        [
                            (b, 0.99, 0.0177),
                            (b + 0.084, 0.99, 0.0177),
                            (b + 0.246, 1.241, 0.0177),
                            (b + 0.162, 1.241, 0.0177),
                        ],
                        s.lip,
                    )
        flat(a, 0, 0.487, w - 0.304, 0.139, 0.0178, q.graphite)
        for sign in (-1, 1):
            flat(a, k * sign, 1.005, 0.088, 0.048, 0.0187, q.steel)
            flat(a, k * sign, 2.346, 0.064, 0.049, 0.0187, q.steel)
    # The rolled header projects only overhead, into the base of the ribs.
    panel(q, (x0 + x1) * 0.5, 3.337, x1 - x0 - 0.021, 0.146, -0.014, 0.161, q.graphite, 0.033)
    q.box((x0 + x1) * 0.5, 3.29, 0.119, x1 - x0 - 0.061, 0.044, 0.088, s.lip)


def footing(q, s, ends, piers, width):
    """Alternate steel supports with courses of recessed service panels.

    Align each toe plate to the structural axis above it and terminate the
    neighbouring panels at its rebates. This avoids z-fighting on the
    extra-thin lower relief even at a millimetre of vertex quantisation.
    """
    left = -ends
    for x in (*piers, ends + width * 0.5):
        right = x - width * 0.5
        if right - left > 0.01:
            panel_field(q, s, left, right, max(1, round((right - left) / 2.213)))
        left = x + width * 0.5
    for x in piers:
        a = q.moved(x=x)
        k = width * 0.5
        panel(a, 0, 1.923, width - 0.03, 3.648, -0.009, 0.0233, q.graphite, 0.117)
        for side in (-1, 1):
            b = a.moved(side=side)
            b.face(
                [
                    (0.036, 0.433, 0.0167),
                    (0.5 * k, 0.433, 0.0167),
                    (0.748 * k, 0.573, 0.0167),
                    (0.748 * k, 3.308, 0.0167),
                    (0.036, 3.308, 0.0167),
                ],
                s.cheek,
            )
        for y in (0.355, 1.072, 2.975):
            flat(a, 0, y, 0.731 * width, 0.087, 0.0188, q.slate)
        for y in (1.333, 1.516, 1.699):
            flat(a, 0, y, 0.043, 0.086, 0.0188, s.lip)
        panel(a, 0, 3.427, width + 0.042, 0.327, -0.024, 0.285, q.graphite, 0.064, 0.041)
        a.box(0, 3.415, 0.265, width - 0.082, 0.168, 0.079, s.lip)


def piers(m, s):
    front = m.elevation(0, -12)
    for sign in (-1, 1):
        q = front.moved(side=sign)
        panel_field(q, s, 2.661, 6.952, 2)
        panel_field(q, s, 12.248, 15.804, 2)
        for x in (3.2, 6.4, 12.8, 15.8):
            p = q.moved(x=x, z=0.360)
            flat(p, 0, 2.221, 0.241, 4.167, 0.00384, s.cheek)
            flat(p, 0, 2.176, 0.113, 3.923, 0.0062, q.graphite)
            for y in (1.594, 2.49):
                flat(p, 0, y, 0.049, 0.733, 0.0089, s.signal)
            for y in (0.354, 0.472, 0.59):
                flat(p, 0, y, 0.232, 0.062, 0.0089, s.lip)
    for side in (-1, 1):
        q = m.moved(x=side * 16, yaw=90.0 * side).elevation()
        footing(q, s, 11.93, (-10.512, -3.25, 3.25, 10.512), 0.642)
    q = m.moved(y=12, yaw=180).elevation()
    footing(q, s, 15.93, (-15.617, -8.0, 0.0, 8.0, 15.617), 0.626)


def corners(m, s):
    """Continuous mitred corner guard, rolled into the side and end returns."""
    for x in (-1, 1):
        for y in (-1, 1):
            q = m.moved(x * 16, y * 12, yaw=(0.0 if y < 0 else 180.0), side=-x * y)
            p = [
                (-0.397, -0.518),
                (-0.077, -0.518),
                (0.513, -0.018),
                (0.513, 0.484),
                (0.048, 0.484),
                (-0.397, 0.039),
            ]
            extrusion(q, p, 3.305, 13.099, m.graphite)
            for z, h in ((4.156, 1.54), (8.45, 6.76), (12.467, 1.263)):
                panel(q, 0, 0, 0.956, 0.936, z - h * 0.5, h, s.skin, 0.369, 0.087)
            t = q.moved(0.217, -0.259, 0.0, yaw=42).elevation()
            for z, h in ((4.01, 0.721), (8.523, 5.641), (12.535, 0.883)):
                panel(t, 0, z, 0.296, h, 0.041, 0.126, s.cheek, 0.057)
            slot(t, 0, 8.507, 4.412, 0.072, 0.172, s.signal, True)
            for h in (4.834, 5.221, 11.626, 12.084):
                panel(q, 0, 0, 1.014, 1.019, h, 0.181, s.lip, 0.418, 0.037)
