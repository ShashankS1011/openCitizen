"""Link observation gear and wind screens to a common deck power and drain line."""

from __future__ import annotations

from math import cos, sin, tau

from ..roadside.fittings.hardware import shoe


def _disk(m, f, x, y, r):
    # A non-collision inlay is built into the host plate, within the sole
    # allowance on the signed floor. Avoid broad surfaces at the same height.
    m.drum(x, y, 0.002, r, r, 0.018, m.graphite, 36)
    m.ring(x, y, 0.012, r - 0.014, r - 0.014, 0.044, 0.005, f.trim, 36)
    m.ring(x, y, 0.013, r - 0.091, r - 0.091, 0.032, 0.004, m.steel, 36)
    m.drum(x, y, 0.005, r - 0.153, r - 0.153, 0.017, m.slate, 36)
    for j in range(24):
        a = tau * j / 24
        p = m.moved(x + cos(a) * (r - 0.103), y + sin(a) * (r - 0.103), yaw=15 * j)
        p.box(
            0,
            0,
            0.016,
            0.078 if j % 3 == 0 else 0.026,
            0.018,
            0.006,
            f.light if j % 6 == 0 else m.tire,
        )


def keyline(m, f, layout):
    """Two feet per chair and a bolted recess for the drainage grille."""
    w, d = layout.width, layout.depth
    a = layout.place
    wide = w > 6.0
    x, y = a.x, -0.053 if layout.use == "tea" else (-0.807 if wide else 0.036)
    u = min(3.07, w*.46) if layout.use == "tea" else 2.81 if wide else w - 0.317
    v = 2.49 if layout.use == "tea" else 1.322
    # Broken slats, a leading nosing and two shared recessed supply strips.
    m.box(x, y, 0.001, u, v, 0.018, m.tire, cut=0.194, segments=4)
    m.rim(x, y, 0.012, u - 0.029, v - 0.029, 0.042, 0.182, 0.006, f.trim, segs=4)
    strips = round(u / 0.17)
    step = (u - 0.17) / strips
    for i in range(strips):
        p = m.moved(x + (i - (strips - 1) * 0.5) * step, y)
        size = v - (0.249 if i in (0, strips - 1) else 0.166)
        p.box(
            0.0,
            0.0,
            0.011,
            step - 0.019,
            size,
            0.008,
            f.insert if i % 5 else f.center,
            cut=0.017,
        )
        for side in (-1.0, 1.0):
            p.box(0.0, side * (size * 0.5 - 0.036), 0.016, 0.037, 0.016, 0.006, f.trim)
    if not wide:
        return
    radius = 0.769 if layout.use == "navigation" else 0.668
    s = layout.mirror
    if layout.use in ("lens", "navigation"):
        _disk(m, f, layout.device_x, 0.678, radius)
    else:
        # The same coaming carries the greywater manifold below a growing bed.
        m.box(
            layout.device_x,
            0.678,
            0.001,
            w * 0.382 + 0.166,
            1.142,
            0.018,
            m.tire,
            cut=0.206,
            segments=4,
        )
        m.rim(
            layout.device_x,
            0.678,
            0.012,
            w * 0.382 + 0.13,
            1.12,
            0.035,
            0.193,
            0.007,
            f.trim,
            segs=4,
        )
    rear = 0.5 * d - 0.156
    # The grate returns to the two solar collectors along the outer edge.
    m.box(0, rear, 0.002, w - 0.33, 0.231, 0.018, f.center, cut=0.078, segments=3)
    for sign in (-1, 1):
        m.box(0, rear + sign * 0.09, 0.013, w - 0.444, 0.021, 0.006, f.trim)
    for i in range(int((w - 0.641) / 0.127)):
        m.box(-w * 0.5 + 0.354 + i * 0.127, rear, 0.013, 0.061, 0.127, 0.005, m.tire)
    if layout.use != "tea":
        # Return along the sheltered seat. Keep the central turn open.
        u = -s * (w * 0.265)
        m.box(u, 0.675, 0.001, 0.144, rear + 0.071, 0.019, f.center, cut=0.025)
        m.box(u, 0.675, 0.012, 0.037, rear, 0.006, f.trim)


def screen(m, f, layout):
    """A wind rail supports the control head and the viewfinder sight line.

    The low rail and both ends stay inside the measured pocket. Never add
    a web across either the controlled standing position or the view itself.
    """
    if layout.width < 6:
        return
    w, d, s = layout.width, layout.depth, layout.mirror
    reach = w * 0.5 - 0.31
    rear = d * 0.5 - 0.188
    left = -0.542 if layout.use != "tea" else -0.16
    gap = reach - left
    for x in (left, reach):
        p = m.moved(x * s, rear)
        shoe(p, f, 0.0)
        height = (
            1.118
            if x == left
            else 1.493
            if layout.use in ("lens", "navigation")
            else 1.19
        )
        p.taper(
            0,
            0,
            0,
            0.172,
            0.191,
            0.044,
            [
                (0.0, 0.017),
                (0.132, 0.0),
                (height - 0.249, 0.022),
                (height - 0.195, 0.0),
                (height - 0.088, 0.0),
                (height, 0.03),
            ],
            f.center,
            True,
            n=3,
        )
        p.box(0.0, -0.093, height - 0.168, 0.115, 0.028, 0.116, f.light, cut=0.009)
        p.box(0.0, 0.0, height - 0.071, 0.193, 0.215, 0.064, f.shell, cut=0.029)
    for level in (0.277, 0.428, 0.937):
        p = m.moved((left + reach) * 0.5 * s, rear)
        p.box(
            0,
            0,
            level,
            gap,
            0.098,
            0.074,
            f.shell if level < 0.5 else f.insert,
            True,
            cut=0.033,
        )
    m.box((left + reach) * 0.5 * s, rear - 0.031, 0.88, gap, 0.039, 0.026, f.light)
    for i in range(1, round(gap / 0.148)):
        q = m.moved((left + i * gap / round(gap / 0.148)) * s, rear)
        q.box(0.0, 0.0, 0.354, 0.086, 0.078, 0.167, f.center, cut=0.014)
        if i % 4 == 1:
            q.box(0.0, -0.042, 0.36, 0.052, 0.012, 0.065, f.trim)
    # Shelter return over the instrument. The arm bends away from the
    # eyepiece so the viewer looks between two posts into open air.
    if layout.use in ("lens", "navigation"):
        x = reach * s
        base = m.moved(x=x, y=rear)
        base.beam((0, 0, 1.39), (0.071 * s, -0.05, 2.325), 0.107, f.trim, 0.139, True)
        base.beam(
            (0.071 * s, -0.05, 2.325),
            (-0.275 * s, -0.693, 2.416),
            0.15,
            f.shell,
            0.125,
            True,
        )
        base.beam(
            (-0.275 * s, -0.693, 2.416),
            (-0.791 * s, -1.422, 2.36),
            0.131,
            f.shell,
            0.094,
            True,
        )
        base.beam(
            (-0.275 * s, -0.695, 2.355),
            (-0.783 * s, -1.41, 2.293),
            0.036,
            f.light,
            0.037,
        )
        for j in range(5):
            t = (j + 0.5) / 5.0
            a = (-0.275 - 0.516 * t) * s
            b = -0.693 - 0.729 * t
            m.beam(
                (x + a, rear + b, 2.471 - 0.056 * t),
                (x + a - s * (0.534 + 0.289 * t), rear + b + 0.247, 2.374 - 0.02 * t),
                0.119,
                f.shell if j % 2 else f.trim,
                0.039,
            )
