"""Continuous eaves seated on branching, tapered castings."""

from __future__ import annotations

from math import hypot, sin, pi

from ..nightlane.metal import BULB, DAY, MINT
from ..nightlane.metal import lerp
from ..harbour.metal import bend
from .layout import HEAD
from .sections import (
    anodized,
    body,
    count,
    crown,
    datum,
    lateral,
    loop,
    points,
    ribbon,
    signal,
    swing,
)


def eave(m, p, t):
    """Extruded caps and an inset light line share the survey's actual corners."""
    y = lateral(p, t)
    start, end = 0.073, p.length - 0.073
    xs = p.rail.stations(start, end, count(p, 6, 9, 13) * p.bays)
    if not t:
        ribbon(
            m,
            [(x, y - 0.06, y + 0.06, datum(p, x, t) - 0.083, datum(p, x, t) + 0.05) for x in xs],
            m.darkport,
            True,
        )
        if p.detail != "lite":
            ribbon(
                m,
                [
                    (x, y - 0.072, y - 0.054, datum(p, x, t) - 0.009, datum(p, x, t) + 0.038)
                    for x in xs
                ],
                anodized(m, p),
            )
        return
    # A rolled edge with a separate rail of dark rubber under the caps.
    shape = [
        (-0.073, -0.06),
        (0.018, -0.117),
        (0.059, -0.117),
        (0.088, -0.089),
        (0.088, -0.011),
        (0.083, 0.032),
        (0.028, 0.06),
        (-0.055, 0.056),
        (-0.073, 0.024),
    ]
    coats = [
        m.darkport,
        signal(m, p),
        m.darkport,
        m.darkport,
        anodized(m, p),
        body(m, p),
        body(m, p),
        body(m, p),
        m.darkport,
    ]
    if p.detail == "lite":
        shape = [(-0.072, -0.078), (0.071, -0.092), (0.071, 0.041), (-0.072, 0.053)]
        coats = [m.darkport, anodized(m, p), body(m, p), m.darkport]
    strips = [[(x, y + b, datum(p, x, t) + c) for b, c in shape] for x in xs]
    seam(m, strips, coats)
    ribbon(
        m,
        [(x, y - 0.076, y + 0.088, datum(p, x, t) - 0.11, datum(p, x, t) + 0.058) for x in xs],
        -1,
        True,
    )
    for x in (start + 0.05, end - 0.05):
        m.section(x, y, datum(p, x, t) - 0.025).drum(
            0.0, 0.0, 0.0, 0.115, 0.121, 0.126, anodized(m, p), n=count(p, 8, 10, 14)
        )


def seam(m, rings, coats):
    """The underside and edge coatings follow the same rolled profile without decals."""
    m.face(rings[0][::-1], coats[0])
    for a, b in zip(rings, rings[1:]):
        for i, key in enumerate(coats):
            j = (i + 1) % len(a)
            m.face((a[i], a[j], b[j], b[i]), key)
    m.face(rings[-1], coats[0])


def stem(m, p, i, x, a, y):
    """A cast harp at the top of the post carries the torque pin."""
    n = count(p, 8, 10, 16)
    anchor = x + a
    rows = [
        (HEAD, 0.196, 0.172),
        (HEAD + 0.06, 0.211, 0.186),
        (HEAD + 0.155, 0.181, 0.16),
        (HEAD + 0.31, 0.192, 0.148),
        (HEAD + 0.45, 0.136, 0.113),
    ]
    m.loft([loop(anchor, y, z, u, v, n, 0.85) for z, u, v in rows], body(m, p))
    m.loft([loop(anchor, y, z, u + 0.009, v + 0.009, 8, 0.82) for z, u, v in rows[::2]], -1, True)
    m.loft(
        [loop(anchor, y, z, 0.216, 0.191, n, 0.85) for z in (HEAD + 0.044, HEAD + 0.083)],
        anodized(m, p),
    )

    pin = m.section(anchor, y, HEAD + 0.297)
    pin.drum(0.0, 0.0, 0.0, 0.149, 0.149, 0.444, m.darkport, n=n)
    for side in (-1.0, 1.0):
        pin.drum(0.0, 0.0, 0.227 * side, 0.121, 0.121, 0.034, anodized(m, p), n=n)
        if p.detail != "lite":
            pin.drum(0.0, 0.0, 0.246 * side, 0.077, 0.077, 0.027, m.darkport, n=n)
            pin.drum(0.0, 0.0, 0.261 * side, 0.044, 0.044, 0.017, m.brass, n=6)
        if p.detail == "hero":
            pin.ring(0.0, 0.0, 0.244 * side, 0.102, 0.102, 0.009, 0.007, signal(m, p), segments=n)
    # A separate, raked strut takes the reaction from the back of the canopy.
    n = count(p, 3, 5, 8)
    end = x - a
    path = [
        (
            anchor + (end - anchor) * t,
            y + (lateral(p, 0) - y) * t**1.5,
            HEAD + 0.36 + (datum(p, end, 0) - 0.045 - HEAD - 0.36) * t,
        )
        for t in points(0.0, 1.0, n)
    ]
    bend(
        m,
        path,
        points(0.241, 0.122, n),
        points(0.18, 0.093, n),
        body(m, p),
        sides=count(p, 4, 6, 8),
    )
    m.beam(path[0], path[-1], 0.19, -1, 0.164, True)
    if p.detail != "lite":
        m.cable([(u, v - 0.074, z) for u, v, z in path], 0.047, anodized(m, p), n=5)


def fork(m, p, i, x, a, y, sign):
    start = x + a + sign * 0.076
    end = x + sign * (0.964 + 0.103 * swing(p, i + 15)) + a * 0.48
    tip = datum(p, end, 1) - 0.047
    root = HEAD + 0.233
    reach = lateral(p, 1) - y
    n = count(p, 5, 8, 13)
    ts = points(0.0, 1.0, n)
    # Two tines diverge from a common bearing. The skew changes along the row.
    path = [
        (
            start + (end - start) * t**1.11,
            y + reach * (0.071 * t + 0.929 * t**1.59),
            tip - (tip - root) * (1.0 - t) ** 1.54,
        )
        for t in ts
    ]
    # Rings are normal to the elevation tangent, with the broad side always
    # facing across the run. The bronze keel carries a luminous light channel.
    section = [
        (1.0, 0.26),
        (0.59, 0.923),
        (0.26, 1.0),
        (-0.26, 1.0),
        (-0.59, 0.923),
        (-1.0, 0.26),
        (-0.78, -0.68),
        (0.0, -1.0),
        (0.78, -0.68),
    ]
    if p.detail == "lite":
        section = [(1.0, 0.0), (0.36, 1.0), (-0.36, 1.0), (-1.0, 0.0), (0.0, -1.0)]
    rings = []
    for j, (u, v, z) in enumerate(path):
        t = ts[j]
        w = 0.096 - 0.055 * t + 0.019 * sin(pi * t)
        h = 0.126 - 0.085 * t + 0.025 * sin(pi * t)
        _, y0, z0 = path[max(0, j - 1)]
        _, y1, z1 = path[min(n, j + 1)]
        sl = h / hypot(z1 - z0, y1 - y0)
        rings.append(
            [(u + w * b, v + sl * c * (z1 - z0), z - sl * c * (y1 - y0)) for b, c in section]
        )
    if p.detail == "lite":
        seam(m, rings, [body(m, p), anodized(m, p), body(m, p), body(m, p), body(m, p)])
    else:
        coat = body(m, p)
        edge = anodized(m, p)
        colours = [edge, m.darkport, signal(m, p), m.darkport, edge, coat, coat, coat, coat]
        seam(m, rings, colours)
    reduced = path[::2]
    if n % 2:
        reduced.append(path[-1])
    bend(
        m,
        reduced,
        points(0.203, 0.094, len(reduced) - 1),
        points(0.23, 0.096, len(reduced) - 1),
        -1,
        solid=True,
    )
    # Short, articulated socket inside the public transfer rail.
    u, v, z = path[-1]
    m.section(u, v, z).drum(
        0.0, 0.0, 0.0, 0.118, 0.125, 0.144, anodized(m, p), n=count(p, 6, 8, 14)
    )
    if p.detail == "hero":
        m.section(u, v, z).drum(0.0, 0.0, 0.0, 0.08, 0.08, 0.177, m.darkport, n=12)
        for direction in (-1.0, 1.0):
            m.section(u, v, z).drum(0.0, 0.0, 0.091 * direction, 0.058, 0.058, 0.024, m.brass, n=6)
        for j in (3, 9):
            # The folded edges of the thin clamp bury into the casting.
            def strap(t, scale):
                centre = lerp(path[j], path[j + 1], t)
                return [lerp(centre, lerp(a, b, t), scale) for a, b in zip(rings[j], rings[j + 1])]

            m.loft(
                [strap(0.38, 0.91), strap(0.38, 1.062), strap(0.62, 1.062), strap(0.62, 0.91)],
                m.darkport,
                caps=False,
            )
    if sign == 1 and (p.detail != "lite" or i % 2 == 0):
        u, v, z = path[n // 2]
        tint = {"sail": BULB, "reed": MINT, "prism": DAY}[p.family]
        m.fixture(
            "shade",
            (u, v, z - 0.128),
            (0.0, 0.0, -1.0),
            (0.09, 0.62),
            510,
            3.88,
            tint,
            axis=(0.0, 1.0, 0.0),
        )


def arbor(m, p):
    for t in (0, 1):
        eave(m, p, t)
    for i, x in enumerate(p.posts):
        a, y, _ = crown(p, i)
        stem(m, p, i, x, a, y)
        for direction in (-1.0, 1.0):
            fork(m, p, i, x, a, y, direction)
