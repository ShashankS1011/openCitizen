"""Open-street retaining details under the existing 19 cm cornice.

Draw in elevation. X follows the wall, positive drawing depth faces the
street. A shared line at the head and a gutter following the actual fall
keep independent bays connected across changes in pitch.
"""

from __future__ import annotations

from math import cos, pi


def _wall(p, width, a, b, finish, lens):
    # The only physical addition is a shallow, closed steel shell. Leave
    # the original load-bearing surface untouched behind its mounting lugs.
    x = width * 0.5 - 0.007
    outline = [(-x, -a), (x, -b), (x, -0.123), (-x, -0.123)]
    p.loft([[(u, v, z) for u, v in outline] for z in (-0.002, 0.050)], p.tire, True)
    p.box(0.0, -0.180, 0.092, 2 * x, 0.111, 0.104, p.graphite)
    p.box(0.0, -0.157, 0.145, 2 * x, 0.024, 0.016, finish)
    for y, w, z, d, ink in (
        (0.062, 0.102, 0.084, 0.078, p.graphite),
        (0.112, 0.023, 0.126, 0.028, finish),
    ):
        p.beam((-x + 0.011, -a + y, z), (x - 0.011, -b + y, z), w, ink, d)
    for side, drop in [(-1, a), (1, b)]:
        u = (x - 0.049) * side
        p.box(u, -0.5 * (drop + 0.124), 0.093, 0.082, drop - 0.168, 0.112, p.slate)
        p.box(u, -0.354, 0.151, 0.09, 0.193, 0.026, finish, cut=0.015)
        p.box(u, -drop + 0.189, 0.151, 0.09, 0.085, 0.026, p.steel)
        p.box(u, -0.362, 0.167, 0.034, 0.117, 0.012, lens)


def _flange(p, r, finish):
    """A quick-release wheel, with a central catch and an open outer ring."""
    p.drum(0.0, 0.0, 0.082, r, r, 0.079, p.graphite, 16)
    p.ring(0.0, 0.0, 0.125, r * 0.93, r * 0.93, 0.029, 0.046, p.steel, 16)
    p.ring(0.0, 0.0, 0.151, r * 0.66, r * 0.66, 0.025, 0.027, finish, 16)
    p.drum(0.0, 0.0, 0.147, 0.052, 0.052, 0.062, p.steel, 8)
    for i in range(3):
        q = p.moved(yaw=120.0 * i)
        q.box(r * 0.32, 0.0, 0.147, r * 0.61, 0.039, 0.025, finish)


def _works(p, w, h, finish, lens, phase):
    # Returned pipework and inspection hatches alternate along a continuous
    # service trunk. The service wheel sits on an occasional branch only.
    x = 0.297 * w
    full = phase % 3 != 1
    y = 0.113 * h
    p.moved(-x, 0.0, 0.045).plate(0.353 * w, 0.928 * h, 0.036, p.weathered, cut=0.065, n=1)
    p.moved(-x, 0.0, 0.077).plate(
        0.353 * w - 0.101, 0.928 * h - 0.098, 0.015, p.graphite, cut=0.034, n=1
    )
    if full:
        _flange(p.moved(-x, 0.0), min(0.381, 0.37 * h), finish)
    else:
        for i in range(6):
            p.box(-x, (i - 2.5) * h * 0.116, 0.119, 0.256 * w, 0.040, 0.057, p.slate)
    # Pipes stand forward of the drains and terminate inside the coupling.
    p.box(-0.072 * w, 0.0, 0.085, 0.178, 0.763 * h, 0.082, finish, cut=0.026)
    p.box(0.388 * w, y, 0.078, 0.179, 0.615 * h, 0.071, p.slate)
    for i in range(3):
        level = (i - 1) * min(0.139, h * 0.16)
        p.cable(
            [
                (-0.072 * w, level, 0.127),
                (0.097 * w, level, 0.127),
                (0.157 * w, level + y, 0.127),
                (0.443 * w, level + y, 0.127),
            ],
            0.073 if i == 0 else 0.054,
            p.bronze if i == 1 else p.steel,
            n=7,
        )
    p.box(0.387 * w, y, 0.162, 0.071, 0.43, 0.037, finish)
    p.box(0.461 * w, y, 0.118, 0.089, 0.447, 0.097, p.graphite, cut=0.014)
    p.box(0.145 * w, -0.362 * h, 0.086, 0.34 * w, 0.102, 0.09, p.slate)
    p.box(0.133 * w, -0.362 * h, 0.137, 0.252 * w, 0.022, 0.016, lens)


def _fanlight(p, w, h, finish, lens, phase):
    """Slanted heat fins widen and close down across an architectural lightwell."""
    p.moved(z=0.046).plate(w - 0.042, h - 0.033, 0.012, p.black, cut=0.073, n=1)
    for side in (-1, 1):
        p.box(0.0, side * h * 0.384, 0.072, w - 0.15, 0.046, 0.044, finish)
    count = max(10, round(w / 0.159))
    step = (w - 0.225) / count
    for j in range(count):
        t = (j + 0.5) / count
        x = (t - 0.5) * (w - 0.225)
        wave = 0.5 + 0.5 * cos((1.5 * t + 0.13 * phase) * pi)
        foot = -h * (0.346 - 0.233 * wave)
        head = h * (0.354 - 0.220 * (1.0 - wave))
        # The folded return has a warm highlight on just one edge.
        u = x + step * 0.29
        p.beam((x, foot, 0.103), (u, head, 0.103), 0.071, p.bronze if j % 4 else finish, 0.109)
        p.beam((x, foot, 0.161), (u, head, 0.161), 0.018, finish, 0.013)
    y = h * (0.435 if phase % 2 else -0.435)
    p.box(0.0, y, 0.092, w - 0.33, 0.046, 0.07, p.graphite)
    p.box(-w * 0.139, y, 0.131, w * 0.542, 0.016, 0.017, lens)


def _channel(p, w, h, finish, lens, phase):
    """Armoured light guide on the lower market streets."""
    p.moved(z=0.046).plate(w - 0.066, h - 0.04, 0.037, p.darkport, cut=0.147, n=2)
    p.moved(z=0.073).banding(w - 0.112, h - 0.10, 0.029, 0.028, finish, cut=0.121, n=2)
    # A continuous horizontal offset snakes between recessed ribs. A dark
    # central cut and tightly held light veins keep it legible in daylight.
    h0 = min(0.21, h * 0.138)
    for i in (-1, 0, 1):
        y = i * h0
        points = [
            (-w * 0.426, y - 0.125 * h, 0.123),
            (-w * 0.251, y - 0.125 * h, 0.123),
            (-w * 0.13, y + 0.073 * h, 0.123),
            (0.125 * w, y + 0.073 * h, 0.123),
            (0.206 * w, y - 0.031 * h, 0.123),
            (0.425 * w, y - 0.031 * h, 0.123),
        ]
        p.cable(points, 0.078 if i == 0 else 0.055, p.slate if i == 0 else p.steel, n=6)
        if i == 0 or (i == 1 and phase % 3 == 0):
            p.cable([(x, y, 0.165) for x, y, _ in points], 0.025, lens, n=6)
    for side in (-1, 1):
        x = side * w * 0.435
        p.box(x, 0.0, 0.133, 0.131, 0.621 * h, 0.097, finish, cut=0.038)
        p.box(x, 0.015, 0.184, 0.052, h * 0.426, 0.008, p.black)


def _airfoil(p, w, h, finish, lens, phase):
    """Canted sealed vanes over a dark, louvred landing-bay intake."""
    p.moved(z=0.043).plate(0.951 * w, 0.959 * h, 0.019, p.black, cut=0.102, n=1)
    for j in range(6):
        p.box(0.178 * w, (j - 2.5) * h * 0.112, 0.092, 0.532 * w, 0.036, 0.066, p.slate)
    for s in (-1, 1):
        # Lower and upper vanes are wound outwards, independently of hand.
        xy = [
            (-0.476 * w, -0.423 * h),
            (-0.061 * w, -0.423 * h),
            (0.063 * w, -0.146 * h),
            (-0.476 * w, -0.031 * h),
        ]
        if s > 0:
            xy = [(x, -y) for x, y in xy[::-1]]
        p.loft(
            [[(u, v, z) for u, v in xy] for z in (0.062, 0.137)],
            p.hull if (phase + s) % 3 else p.armour,
        )
        p.beam(
            (-0.412 * w, s * 0.25 * h, 0.145), (-0.08 * w, s * 0.28 * h, 0.145), 0.024, finish, 0.02
        )
    x = 0.312 * w
    p.box(x, 0.0, 0.123, 0.085, h - 0.189, 0.105, p.armour, cut=0.021)
    p.box(x, 0.063 * h, 0.179, 0.038, 0.441 * h, 0.012, lens)
    p.box(-0.315 * w, 0.0, 0.094, 0.233 * w, 0.029, 0.03, lens)


def bay(m, w, a, b, zone, phase):
    """Width and end drops are true surveyed dimensions in metres."""
    if w < 2.7 or min(a, b) < 1.03 or abs(a - b) > 0.105 * w:
        raise ValueError(("Quay panel outside the measured grade", w, a, b))
    p = m.elevation()
    if zone == "neon_underworld":
        finish, lens, draw = p.bronze, p.rose if phase % 3 else p.jade, _channel
    elif zone in ("east_foundry", "industrial", "maritime_harbor"):
        finish, lens, draw = (
            (p.cobalt, p.arc, _works) if zone == "maritime_harbor" else (p.orange, p.honey, _works)
        )
    elif zone == "grand_starport":
        finish, lens, draw = p.cobalt, p.arc, _airfoil
    else:
        finish, lens, draw = p.brass, p.warm, _fanlight
    _wall(p, w, a, b, finish, lens)
    h = min(a, b) - 0.48
    field = p.moved(y=-0.279 - h * 0.5, side=-1 if phase % 4 == 1 else 1)
    draw(field, w - 0.316, h, finish, lens, phase)
