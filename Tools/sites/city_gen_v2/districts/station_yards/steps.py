"""Structure and guard lines, in the frame of a measured station edge."""

from math import ceil, dist

from .datum import DOCK, LOGGIA, QUAY


def guard(m, a, b, *, thin=False, first=True):
    # A low toe, an open view at eye level and a continuous grasp rail.
    # One raked collider spans the whole assembly including the openings.
    w = 0.052 if thin else 0.10
    n = max(1, ceil(dist(a, b) / 1.54))

    def at(t, h):
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t + h)

    # Keep the end planes vertical. A rectangular beam on the slope
    # would put invisible wedges past both ends of every handrail.
    scale = 0.5 * w / dist(a[:2], b[:2])
    nx, ny = (a[1] - b[1]) * scale, (b[0] - a[0]) * scale
    m.loft(
        [
            [
                (x + t * nx, y + t * ny, z + h)
                for t, h in ((-1.0, -0.103), (1.0, -0.103), (1.0, 1.062), (-1.0, 1.062))
            ]
            for x, y, z in (a, b)
        ],
        -1,
        True,
    )
    for z, gauge, depth, slot in (
        (0.056, w, 0.11, m.graphite),
        (0.355, 0.026, 0.028, m.steel),
        (0.588, 0.022, 0.022, m.steel),
        (0.818, 0.034, 0.03, m.brass),
        (1.011, w, 0.06, m.graphite),
        (1.05, 0.042, 0.022, m.brass),
    ):
        m.beam(at(0.0, z), at(1.0, z), gauge, slot, depth=depth)
    for j in range(0 if first else 1, n + 1):
        p = m.moved(*at(j / n, 0.0))
        p.box(0.0, 0.0, 0.544, w, w, 1.012, p.graphite)
        p.box(0.0, 0.0, 0.902, w + 0.005, w + 0.005, 0.052, p.warm)
        p.box(0.0, 0.0, 0.95, w + 0.007, w + 0.007, 0.044, p.brass)


def pier(m, x, y, foot, top):
    p = m.moved(x, y, foot)
    h = top - foot
    p.drum(0.0, 0.0, h * 0.5, 0.225, 0.225, h, p.graphite, 10, True)
    for z, r, gauge, slot in (
        (0.063, 0.375, 0.152, p.slate),
        (0.207, 0.292, 0.16, p.steel),
        (0.309, 0.263, 0.034, p.brass),
        (h - 0.3, 0.248, 0.094, p.brass),
        (h - 0.19, 0.31, 0.148, p.steel),
        (h - 0.075, 0.384, 0.17, p.slate),
    ):
        p.drum(0.0, 0.0, z, r, r, gauge, slot, 10, True)


def descent(m, site):
    s = site.stair
    p = m.moved(s.x, s.y, 0.0, s.yaw)
    half = s.width * 0.5
    for i, (x, z, landing) in enumerate(s.flights()):
        # Each cheek bears on the surveyed plinth below the flight. Close
        # the wedge under low treads rather than leave a false underpass.
        base = 7.5 if site is LOGGIA and i == 0 else s.foot
        for j in range(s.rise_count):
            lip = x + j * s.going
            high = z - j * s.rise
            coat = p.slate if site is DOCK else p.stone
            if j + 1 < s.rise_count:
                y = high - s.rise
                p.box(
                    lip + s.going * 0.5,
                    0.0,
                    (y + base) * 0.5 - 0.007,
                    s.going,
                    s.width,
                    y - base + 0.014,
                    coat,
                    True,
                )
            p.box(lip + 0.001, 0.0, high - 0.044, 0.024, s.width - 0.02, 0.071, p.bronze)
            p.box(lip - 0.009, 0.0, high - 0.013, 0.017, s.width - 0.12, 0.009, p.brass)
            for side in (-1.0, 1.0):
                p.box(lip + 0.016, side * (half - 0.281), high - 0.075, 0.012, 0.298, 0.022, p.warm)
        end = x + s.span
        low = z - s.rise_count * s.rise
        if landing:
            p.box(
                end + landing * 0.5,
                0.0,
                (low + base) * 0.5 - 0.007,
                landing,
                s.width,
                low - base + 0.014,
                p.stone,
                True,
            )
        for side in (-1.0, 1.0):
            y = side * (half - 0.031)
            guard(p, (x, y, z), (end, y, low), first=not i and side < 0 and site is QUAY)
            if landing:
                guard(p, (end, y, low), (end + landing, y, low), first=False)
            # Windward stringer. Track the pitched noses between risers.
            p.beam((x, y, z - 0.051), (end, y, low - 0.051), 0.152, p.graphite, depth=0.214)
            p.beam((x, y, z + 0.012), (end, y, low + 0.012), 0.16, p.brass, depth=0.036)
