"""Paving, gathering nooks and planted pedestal bowls."""

from __future__ import annotations
from math import pi
import numpy as np

from .casting import edge, UP
from .catalog import ROOT, PAVING, SEAT
from ..kharis_windworks.clay import path, point


def inlay(p, inner, width, start, end, coat, n=32):
    a = np.radians(np.linspace(start, end, n))[:, None]
    radius = np.array([inner, inner + width])
    strip = point(np.cos(a) * radius, np.sin(a) * radius, 0.04)
    p.ribbon(strip, strip - UP * 0.009, coat)


def pavement(p, g):
    top = PAVING if p.collision else 0.024
    p.tile((0.0, 0.0, 0.5 * (ROOT + top)), (g.width, g.depth, top - ROOT), "pave", radius=0.0, bevel=0.0)
    if p.collision:
        return
    # Keep the dark mortar inboard of the exposed stone sill.
    p.tile((0.0, 0.0, 0.023), (g.width - 0.048, g.depth - 0.048, 0.007), "shadow", radius=0.0, bevel=0.0)
    # Inlaid compass arcs share the horizon plane of the adjacent arcade.
    # The paving tucks 3 mm below the bronze, with a thin, deep mortar bed.
    nx = int(round(g.width / 1.38))
    ny = int(round(g.depth / 1.49))
    x, y = g.width / nx, g.depth / ny
    for j in range(ny):
        for i in range(nx):
            a = -g.a + (i + 0.5) * x
            b = -g.b + (j + 0.5) * y
            material = "pale" if (g.warm and 0 < i < nx - 1 and 0 < j < ny - 1) else "pave"
            p.tile((a, b, 0.027), (x - 0.008, y - 0.008, 0.02), material, radius=0.009, bevel=0.003, n=1)
    for a in g.arbors:
        v = p.place((a.x, a.y, 0.0), yaw=a.yaw)
        r = a.offset + (0.49 if a.curve > 0 else 0.806)
        inlay(v, r, 0.036, -129.0, -51.0, "bronze")
        inlay(v, r + 0.065, 0.017, -134.0, -46.0, "brass")
        if g.width > 8:
            inlay(v, r + 0.122, 0.063, -127.0, -95.0, "slate")
            inlay(v, r + 0.122, 0.063, -85.0, -53.0, "slate")
    if g.width >= 14:
        r = {14: 1.189, 22: 1.719}[g.width]
        for k in range(4):
            v = p.place(yaw=k * 90.0)
            inlay(v, r, 0.041, 4.0, 86.0, "bronze")
            inlay(v, r + 0.06, 0.023, 9.0, 81.0, "brass")
            inlay(v, r - 0.087, 0.056, 13.0, 77.0, "slate")
            inlay(v, r - 0.041, 0.136, -1.23, 1.23, "bronze", n=3)


def bowl(a):
    """Ellipsoid body dimensions, substrate level, lip height."""
    if a.curve > 0:
        rx = ry = a.offset - 0.397
        centre = 0.0
    else:
        centre = {3: 0.222, 4: 0.4, 5: 0.512}[a.count]
        ry = a.offset + centre - 0.408
        rx = {3: 0.958, 4: 1.562, 5: 2.262}[a.count]
    lip = 0.636 + 0.072 * (a.count - 3)
    return rx, ry, centre, lip - 0.064, lip


def planter(p, g, a):
    rx, ry, y, soil, lip = bowl(a)
    v = p.place((0.0, y, 0.0))
    if p.collision:
        v.pot(
            (0.0, 0.0, 0.0),
            [
                (0.02, rx * 0.827, ry * 0.827),
                (0.15, rx * 0.864, ry * 0.864),
                (lip - 0.08, rx, ry),
                (lip, rx, ry),
                (soil, rx - 0.09, ry - 0.09),
            ],
            "pale",
            n=24,
        )
        return
    # Seat-height undercut, slow flare, hard shoulder and lip returning
    # inside. Close the dry aggregate as part of the same casting.
    n = a.count * 16
    profile = [
        (0.018, 0.746),
        (0.069, 0.749),
        (0.082, 0.785),
        (0.116, 0.785),
        (0.121, 0.774),
        (0.138, 0.774),
        (0.148, 0.803),
        (0.223, 0.85),
        (lip - 0.16, 0.97),
        (lip - 0.128, 0.987),
        (lip - 0.1, 0.987),
        (lip - 0.094, 0.97),
        (lip - 0.067, 0.97),
        (lip - 0.062, 0.991),
        (lip - 0.02, 1.0),
        (lip, 0.985),
        (lip, 0.943),
        (lip - 0.019, 0.932),
        (soil, 0.922),
    ]
    coat = "cobalt" if not g.warm else "bronze"
    body = "hull" if not g.warm else "pale"
    bands = [
        "shadow",
        "steel",
        coat,
        "shadow",
        "warm",
        "shadow",
        coat,
        body,
        body,
        "bronze",
        "steel",
        "shadow",
        "brass",
        coat,
        "brass",
        "steel",
        "shadow",
        "shadow",
    ]
    phi = np.arange(n) * (2 * pi / n)
    sections = np.array([point(rx * s * np.cos(phi), ry * s * np.sin(phi), z) for z, s in profile])
    v.loft(sections, bands, bottom=True, top=False)
    v.lid(sections[-1], "shadow")

    # Split glazed return on the stroke of the bowl, lifted above the
    # ground shadow. The bottom and upper flashing are conical.
    segments = a.count * 5
    for i in range(segments):
        th = np.linspace((i + 0.055) * 2 * pi / segments, (i + 0.945) * 2 * pi / segments, 5)
        q = []
        for z, t in ((0.213, 0.862), (0.252, 0.898), (lip - 0.176, 0.977)):
            q.append(point(np.cos(th) * rx * t, np.sin(th) * ry * t, z))
        base = np.array(q)
        step = base.copy()
        step[:, :, :2] *= 0.942
        v.ribbon(base, step, coat if i % 3 == 0 else "steel" if i % 3 == 2 else "blue", returning="shadow")


def seat_arc(p, a, middle, span, profile, coat, steps, *, smooth=False):
    """Sweep a convex profile around either side of the garden.

    The profile is [back distance, absolute height]. Back is positive
    toward the planter, irrespective of the sign of the horizontal arc.
    """
    q = np.asarray(profile)
    u = np.linspace(middle - 0.5 * span, middle + 0.5 * span, steps + 1)[:, None]
    theta = u / a.radius
    x = np.sin(theta) * (a.radius - a.curve * q[:, 0])
    y = a.curve * a.radius * (1.0 - np.cos(theta)) + np.cos(theta) * q[:, 0] - a.offset
    p.loft(point(x, y, q[:, 1]), coat, smooth=smooth)


def rib(a, u):
    x, y, dx, dy = a.station(u)
    return (x, y, 0.0), np.array([[-dy, -dx, 0.0], [dx, -dy, 0.0], [0.0, 0.0, 1.0]])


def frame(p, a, u):
    return p.place(*rib(a, u))


def line(p, a, middle, span, back, z, w, h, coat, steps, cut=0.0):
    seat_arc(p, a, middle, span, edge(w, h, cut) + [back, z], coat, steps)


def sole(p, a, t):
    """A bent load path, drain space below the seat and replaceable feet."""
    v = frame(p, a, t)
    if p.collision:
        v.tile((0.0, 0.013, 0.191), (0.13, 0.411, 0.334), "shadow", radius=0.0, bevel=0.0)
        return
    v.tile((0.0, 0.0, 0.064), (0.158, 0.452, 0.085), "shadow", 0.052, 0.009, n=2)
    v.tile((0.0, 0.0, 0.106), (0.134, 0.419, 0.062), "bronze", 0.051, 0.009, n=2)
    curve = path((0.0, -0.124, 0.11), (0.0, -0.122, 0.259), (0.0, 0.161, 0.206), (0.0, 0.174, 0.374), n=11)
    v.oval_bar(curve, 0.093, 0.096, "steel", n=9, guide=(0.0, 1.0, 0.0))
    v.rod((0.0, 0.126, 0.116), (0.0, -0.117, 0.361), 0.026, "bronze", n=8)
    v.tile((0.0, 0.0, 0.336), (0.128, 0.45, 0.075), "shadow", 0.056, 0.011, n=2)


def arm(p, a, t, coat):
    v = frame(p, a, t)
    if p.collision:
        v.tile((0.0, 0.041, 0.56), (0.074, 0.391, 0.256), "steel", radius=0.0, bevel=0.0)
        return
    curve = path((0.0, -0.156, 0.429), (0.0, -0.207, 0.604), (0.0, -0.179, 0.674), (0.0, 0.288, 0.648), n=13)
    v.oval_bar(curve, 0.077, 0.061, coat, guide=(0.0, 1.0, 0.0))
    v.tile((0.0, 0.055, 0.678), (0.094, 0.322, 0.054), "timber", 0.044, 0.011, n=3)
    v.rod((0.0, 0.173, 0.426), (0.0, 0.141, 0.665), 0.022, "steel", n=9)
    for y in (-0.057, 0.174):
        v.disc((0.0, y, 0.704), 0.009, 0.007, "brass", 8, b=0.0)


def table(p, g, a):
    """Small cantilever side tray, resting at the end of the arm rail."""
    if a.count <= 3:
        return
    side = -1 if g.family == "gyre" or a.x * a.y > 0.0 else 1
    v = frame(p, a, side * 0.5 * a.span).place(mirror=side < 0)
    if p.collision:
        v.disc((0.322, -0.012, 0.612), 0.224, 0.087, "shadow", n=16, b=0.0)
        v.brace((0.0, 0.0, 0.406), (0.322, -0.012, 0.604), 0.102, 0.081, "steel", bevel=0.0)
        return
    support = path((-0.039, 0.0, 0.391), (0.126, 0.0, 0.397), (0.281, 0.0, 0.386), (0.332, -0.012, 0.612), n=11)
    v.oval_bar(support, 0.103, 0.072, "bronze" if g.warm else "steel", n=10, guide=(0.0, 1.0, 0.0))
    v.rod((0.0, 0.066, 0.491), (0.27, -0.012, 0.602), 0.022, "steel", n=9)
    v.pot(
        (0.322, -0.012, 0.0),
        [
            (0.542, 0.061),
            (0.571, 0.129),
            (0.585, 0.208),
            (0.597, 0.222),
            (0.612, 0.219),
            (0.62, 0.227),
            (0.635, 0.226),
            (0.652, 0.212),
            (0.653, 0.195),
            (0.641, 0.193),
        ],
        ["steel", "shadow", "cobalt", "warm", "brass", "steel", "bronze", "brass", "shadow"],
        n=32,
    )
    v.disc((0.322, -0.012, 0.644), 0.192, 0.012, "timber" if g.warm else "slate", n=32, b=0.003)
    for x in (0.187, 0.457):
        v.disc((x, -0.012, 0.649), 0.006, 0.005, "brass", n=8, b=0.001)


def bench(p, g, a):
    table(p, g, a)
    warm = g.warm
    shell = "hull" if not warm else "steel"
    trim = "bronze" if not warm else "steel"
    n = a.count
    for t in np.linspace(-0.407 * a.span, 0.407 * a.span, n - 1):
        sole(p, a, t)
    for i in range(n + 1):
        if i == 0 or i == n or (i == 2 and n == 4):
            arm(p, a, (i - 0.5 * n) * a.pitch, trim)
    if p.collision:
        line(p, a, 0.0, a.span, 0.0, 0.409, 0.51, 2.0 * (SEAT - 0.409), "shadow", n * 3)
        seat_arc(
            p, a, 0.0, a.span, [(0.208, 0.428), (0.306, 0.428), (0.397, 0.944), (0.314, 0.944)], "steel", n * 3
        )
        return
    line(p, a, 0.0, a.span, 0.0, 0.381, 0.429, 0.103, "shadow", n * 5, 0.027)
    line(p, a, 0.0, a.span, -0.21, 0.371, 0.043, 0.034, trim, n * 5, 0.007)
    line(p, a, 0.0, a.span, -0.227, 0.387, 0.022, 0.015, "warm", n * 5)
    for i in range(n):
        m = (i - 0.5 * (n - 1)) * a.pitch
        v = frame(p, a, m)
        # Back shell with a floating visual reveal and a lamped lower edge.
        seat_arc(
            p,
            a,
            m,
            a.pitch - 0.029,
            [
                (0.233, 0.374),
                (0.278, 0.363),
                (0.347, 0.512),
                (0.413, 0.895),
                (0.397, 0.948),
                (0.336, 0.948),
                (0.318, 0.935),
                (0.236, 0.513),
            ],
            shell,
            6,
        )
        for j in range(5):
            line(p, a, m, a.pitch - 0.027, 0.098 * (j - 2), SEAT - 0.03, 0.091, 0.06, "timber", 6, 0.009)
        for k in range(3):
            z = 0.618 + 0.122 * k
            b = 0.246 + 0.194 * (z - 0.61)
            back = edge(0.061, 0.106, 0.009)
            back[:, 0] += 0.194 * back[:, 1]
            seat_arc(p, a, m, a.pitch - 0.063, back + [b, z], "timber" if k != 1 or warm else "cobalt", 6)
        # Tapered keeper at the waist, visible between the slats and sole.
        v.tile((0.0, 0.257, 0.471), (0.181, 0.096, 0.137), trim, 0.032, 0.011)
        # The rear is visible through an open passage. A ceramic service
        # strip turns with the back casting instead of ending in a flat lid.
        line(p, a, m, a.pitch - 0.091, 0.403, 0.813, 0.053, 0.116, "blue" if warm else "cobalt", 6, 0.009)
        line(p, a, m, a.pitch - 0.153, 0.431, 0.826, 0.017, 0.027, "bronze" if warm else "steel", 6, 0.004)
        line(p, a, m, a.pitch - 0.308, 0.435, 0.783, 0.012, 0.011, "warm", 5)
        for dx in (-0.311, 0.311):
            w = frame(p, a, m + dx).place((0.0, 0.287, 0.846), roll=-11.0)
            w.front(0.0, -0.027, 0.0).disc((0.0, 0.0, 0.0), 0.014, 0.015, "brass", 8, b=0.001)


def build(p, g):
    pavement(p, g)
    for j, a in enumerate(g.arbors):
        v = p.place((a.x, a.y, 0.0), yaw=a.yaw)
        planter(v, g, a)
        bench(v, g, a)
        if not p.collision:
            from .nursery import Garden

            Garden(v, a, 41279 + g.width * 517 + int(g.warm) * 441 + j * 79, g.warm).build()
