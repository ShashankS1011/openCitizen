"""Closed retaining-wall panels with lamps, strainers or ventilation banks."""

from math import pi, sin

from ...waterfront_mesh import rect
from ..crowns.saddle import ALLOY, INK, SPAR


def blade(m, a, b, w, y, d, coat):
    # Keep the section normal to the masonry as the rake angle changes.
    m.loft([rect(x, y, z, w, d) for x, z in (a, b)], coat)


def slats(m, c, w, h, seed):
    """A ripple of angular ribs under a brass or ceramic cap."""
    count = min(14, round(w / 0.34))
    spacing = (w - 0.225) / count
    phase = seed.uniform(0.0, 2.0 * pi)
    for j in range(count):
        x = (j + 0.5 - 0.5 * count) * spacing
        length = h * (0.622 + 0.274 * sin(phase + j * 0.543))
        z = (h - length) * 0.364
        base = 0.5 * length
        blade(
            m,
            (x - spacing * 0.117, z - base),
            (x + spacing * 0.097, z + base),
            0.498 * spacing,
            -0.248,
            0.212,
            c.trim if j % 4 else c.shell,
        )
        if j % 5 == 2:
            blade(
                m,
                (x - spacing * 0.096, z - base * 0.762),
                (x + spacing * 0.055, z + base * 0.577),
                0.159 * spacing,
                -0.365,
                0.052,
                c.light,
            )
    m.box(0.0, -0.286, 0.449 * h, w - 0.083, 0.307, 0.077, c.trim, True)
    m.box(0.0, -0.316, -0.38 * h, w - 0.103, 0.079, 0.091, ALLOY)
    m.box(0.0, -0.228, -0.38 * h, w - 0.121, 0.166, 0.149, c.field, True)


def sun(m, c, w, h, seed):
    """A recessed daylight collector in a fluted stone or chalk surround."""
    radius = min(0.652, h * 0.392)
    r = m.elevation(0.0, -0.181, 0.0)
    r.drum(0.0, 0.0, 0.026, radius, radius, 0.119, INK, 12, True)
    r.ring(0.0, 0.0, 0.089, radius * 0.973, radius * 0.973, radius * 0.153, 0.128, c.trim, 12)
    r.drum(0.0, 0.0, 0.108, radius * 0.539, radius * 0.539, 0.086, c.shell, 10)
    r.drum(0.0, 0.0, 0.153, radius * 0.31, radius * 0.31, 0.033, c.light, 8)
    for i in range(8):
        q = r.moved(yaw=45.0 * i)
        q.box(
            radius * 0.684,
            0.0,
            0.097,
            radius * 0.343,
            radius * 0.112,
            0.046,
            c.shell if i % 2 else c.light,
        )
    # Sloping flutes turn towards the centre of the bank.
    count = 3 + seed.randrange(2)
    for side in (-1.0, 1.0):
        p = m.moved(side=side)
        span = w * 0.5 - radius - 0.152
        for j in range(count):
            x = radius + (j + 0.57) * span / count
            dx = min(span / count * 0.38, h * 0.15)
            blade(
                p,
                (x - dx, -0.438 * h),
                (x + dx, 0.431 * h),
                min(0.181, 0.45 * span / count),
                -0.251,
                0.228,
                c.shell if j else c.trim,
            )
        p.box(w * 0.5 - 0.074, -0.222, 0.0, 0.099, 0.149, h * 0.913, c.trim)


def intake(m, c, w, h, seed):
    """An eccentric blower with protective crossbars and return pipes."""
    r = min(0.558, h * 0.352)
    x = -w * 0.5 + r + 0.369
    p = m.elevation(x, -0.192, 0.0)
    p.drum(0.0, 0.0, 0.018, r, r, 0.121, INK, 12, True)
    p.ring(0.0, 0.0, 0.073, r * 0.973, r * 0.973, r * 0.176, 0.164, c.trim, 12)
    for i in range(5):
        y = (i - 2) * r * 0.28
        p.box(0.0, y, 0.132, (1.843 - 0.191 * abs(i)) * r, min(0.089, r * 0.21), 0.119, ALLOY)
    for j in range(3):
        p.box(
            (j - 1) * r * 0.347, r * 1.191, 0.023, 0.22 * r, 0.051, 0.093, c.light if j else c.trim
        )
    start = x + r + 0.257
    length = w * 0.5 - start - 0.163
    # Thin horizontal pipes join two actual return headers.
    for end in (start, start + length):
        m.box(end, -0.252, 0.0, 0.182, 0.254, h * 0.831, c.trim, True)
    n = 3 + seed.randrange(2)
    for i in range(n):
        z = (i + 0.5 - n * 0.5) * 0.719 * h / n
        m.beam(
            (start, -0.295, z),
            (start + length, -0.295, z),
            min(0.135, h * 0.456 / n),
            SPAR if i % 2 else c.shell,
            n=6,
        )
    for u in (0.264, 0.683):
        m.box(start + u * length, -0.307, 0.0, 0.125, 0.211, h * 0.775, ALLOY)


def fins(m, c, w, h, seed):
    """Opposed banks of raked heat sinks with an inset light between them."""
    n = seed.choice((3, 4))
    u = (w * 0.5 - 0.37) / n
    m.box(0.0, -0.222, 0.0, 0.483, 0.203, 0.933 * h, SPAR, True)
    for side in (1.0, -1.0):
        p = m.moved(side=side)
        p.box(0.084, -0.332, 0.046 * h, 0.082, 0.051, h * 0.67, c.light)
        for i in range(n):
            x = 0.318 + (i + 0.5) * u
            low = x - 0.292 * u
            high = x + 0.287 * u
            d = 0.494 * h - 0.065 * i
            blade(p, (low, -d), (high, d), u * 0.348, -0.251, 0.226, c.shell)
            if not i or i == n - 1:
                blade(p, (low, -d), (high, d), 0.046, -0.371, 0.054, c.light if not i else c.trim)
        p.box(w * 0.418, -0.232, 0.425 * h, w * 0.15, 0.202, 0.107, c.trim)
        for i in range(4):
            p.box(w * 0.367 + i * w * 0.033, -0.352, 0.425 * h, 0.041, 0.063, 0.092, ALLOY)


def panel(m, c, w, height, seed):
    # This frame starts just under the coping and descends to the higher
    # of the planter rims. Low drops leave room only for a wash light.
    if height < 0.64:
        m.box(0.0, -0.181, -0.151, w, 0.151, 0.089, c.trim, True)
        for side in (-1.0, 1.0):
            m.box(side * w * 0.317, -0.252, -0.154, w * 0.197, 0.045, 0.036, c.light)
        return
    q = m.moved(z=-0.134 - 0.5 * height, side=seed.choice((-1.0, 1.0)))
    q.box(0.0, -0.123, 0.0, w, 0.134, height, c.field, True)
    pattern = seed.choice(c.panels)
    pattern(q, c, w, height, seed)
