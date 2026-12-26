"""Structural section of a room cut into a quay, in the room's local frame.

The street is continuous. Form the threshold over the actual gradient and
carry two side returns, a back and a soffit all the way to the saw cut.
No parallel copy of the old street floor is drawn inside the shop.
"""

from __future__ import annotations

import math
from ..crowns.saddle import ALLOY, DARK, INK, IRON, SLATE, SPAR

# Project beyond the coping and the small setback at the foot of the wall,
# still inside the reserved 20 cm frontage.
LIP = -0.199
THROAT = 1.55


def _levels(home, x):
    # Preserve the longitudinal bends of the measured street. The two
    # crossfalls were sampled at the *ends* of the entire frontage, so take
    # their halfway correction instead of extending either corner in full.
    p = home.span
    k = (home.centre + x - p.x0) / p.width
    across = (1.0 - k) * (p.sill_left - p.left) + k * (p.sill_right - p.right)
    lip = home.level(x) + 0.5 * across + 0.013
    # The cut itself is a straight chord. On a hollow street it can stand
    # proud of the paving. Rise over it before entering the opening.
    left, right = home.sill
    t = (x / home.reveal + 1.0) * 0.5
    sill = (1.0 - t) * left + t * right
    return lip - home.z, max(lip, sill + 0.010) - home.z


def ramp_z(home, x, y):
    lip, wall = _levels(home, x)
    if y < 0.0:
        return wall + (lip - wall) * min(1.0, y / LIP)
    return wall * max(0.0, 1.0 - y / THROAT)


def _columns(home, h):
    # Align the actual triangles with the entrance centre and each change
    # of grade. Skip redundant knots very close to a compulsory edge.
    edges = [-h, 0.0, h]
    for x, _ in home.span.profile:
        x -= home.centre
        if abs(x) < h and all(abs(x - edge) > 0.002 for edge in edges):
            edges.append(x)
    edges.sort()
    yield -h
    for a, b in zip(edges, edges[1:]):
        n = math.ceil((b - a) / 0.46)
        for i in range(1, n):
            yield a + (b - a) * i / n
        yield b


def _deck(m, columns, rear):
    # Preserve every vertex along the ramp boundary. A single broad floor
    # quad here creates T-junctions. After rotating into the frontage and
    # exporting float32 positions even a narrow split can lose a foot probe.
    for a, b in zip(columns, columns[1:]):
        top = [(a, THROAT, 0.0), (b, THROAT, 0.0), (b, rear, 0.0), (a, rear, 0.0)]
        base = [(x, y, -0.132) for x, y, _ in top]
        m.face(top, SLATE, True)
        m.face(base[::-1], SLATE, True)
        for i, j in ((0, 1), (2, 3), (1, 2), (3, 0)):
            if (i == 1 and b != columns[-1]) or (i == 3 and a != columns[0]):
                continue
            m.face([base[i], base[j], top[j], top[i]], SLATE, True)


def _floor(m, q, v):
    # The street lip, the actual cut and the level shop floor are distinct
    # stations. Keep exactly the same triangles under the boots.
    h = q.reveal + 0.074
    columns = tuple(_columns(q, h))
    rows = LIP, 0.0, 0.18, 0.64, 1.10, THROAT

    def strip(a, b, c, d, lift=0.0):
        return [
            (x, y, ramp_z(q, x, y) + lift) for x, y in ((a, c), (b, c), (b, d), (a, d))
        ]

    for a, b in zip(columns, columns[1:]):
        for c, d in zip(rows, rows[1:]):
            ring = strip(a, b, c, d)
            coat = SLATE
            if c < 0.18:
                coat = ALLOY if a == -h or b == h else SPAR
            m.face(ring[:3], coat, True)
            m.face([ring[i] for i in (0, 2, 3)], coat, True)
            if c == LIP:
                m.face(
                    [
                        (a, c, ring[0][2] - 0.089),
                        (b, c, ring[1][2] - 0.089),
                        ring[1],
                        ring[0],
                    ],
                    IRON,
                    True,
                )

    # Split the metal and light strips at the same grade changes so they
    # cannot bridge a dip or sink into a hump across a wide opening.
    def inlay(x0, x1, y0, y1, ink, lift):
        xs = (x0, *(x for x in columns if x0 + 0.001 < x < x1 - 0.001), x1)
        ys = (y0, *(y for y in rows if y0 < y < y1), y1)
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(ys, ys[1:]):
                m.face(strip(a, b, c, d, lift), ink)

    inlay(-h + 0.012, h - 0.012, 0.087, 0.132, v.accent, 0.004)
    inlay(-h + 0.022, h - 0.022, 0.137, 0.155, INK, 0.004)
    for sign in (-1, 1):
        for start, ink in ((0.217, ALLOY), (0.292, v.lamp)):
            x = sign * (h - start)
            inlay(x - 0.017, x + 0.017, 0.18, THROAT, ink, 0.005)
    depth = q.depth - THROAT + 0.116
    _deck(m, columns, THROAT + depth)
    for i in (-1, 1):
        x = i * (h - 0.217)
        m.box(x, THROAT + depth * 0.5, 0.001, 0.061, depth, 0.006, ALLOY)
        m.box(x - i * 0.064, THROAT + depth * 0.5, 0.001, 0.057, depth, 0.008, v.accent)
    count = max(2, round(2 * h / 1.168))
    for i in range(1, count):
        x = (i / count * 2.0 - 1.0) * (h - 0.31)
        m.box(x, THROAT + depth * 0.5, 0.001, 0.019, depth - 0.05, 0.005, INK)
    for i in range(round(depth)):
        m.box(0.0, THROAT + 0.116 + i, 0.001, h * 2 - 0.62, 0.019, 0.006, INK)


def _envelope(m, q, v):
    d, h = q.depth, q.head
    # Above the sill trim the shelf follows the level of the finished room.
    # Keep the lintel within the checked 45 cm pocket below the upper deck.
    m.box(
        0.0, (d + 0.191) * 0.5, h + 0.001, q.width - 0.044, d + 0.213, 0.1, SPAR, True
    )
    m.box(
        0.0, d + 0.099, h * 0.5 - 0.048, q.width - 0.082, 0.192, h + 0.148, IRON, True
    )
    for sign in (-1, 1):
        x = sign * (q.width * 0.5 - 0.130)
        low = min(q.sill) - q.z - 0.087
        m.box(
            x,
            (d + 0.187) * 0.5,
            (h + low + 0.032) * 0.5,
            0.236,
            d + 0.204,
            h - low + 0.032,
            v.frame,
            True,
        )
        for k in range(3):
            r = m.moved(x - sign * 0.126, (k + 0.5) * (d - 0.58) / 3 + 0.48, h * 0.5)
            r.box(
                0.0,
                0.0,
                0.0,
                0.068,
                (d - 0.58) / 3 - 0.027,
                h - 0.306,
                v.shell,
                cut=0.024,
            )
            r.box(
                -sign * 0.05,
                0.0,
                h * 0.276,
                0.078,
                (d - 0.58) / 3 - 0.147,
                0.073,
                v.accent,
                cut=0.018,
            )
        # Each jamb meets the falling pavement independently.
        bottom = ramp_z(q, x, LIP) - 0.084
        m.box(
            x,
            0.081,
            (bottom + h) * 0.5,
            0.252,
            0.529,
            h - bottom + 0.011,
            DARK,
            True,
            cut=0.083,
            segments=2,
        )
        m.box(
            x,
            -0.127,
            (bottom + h) * 0.5,
            0.169,
            0.112,
            h - bottom - 0.027,
            v.shell,
            cut=0.044,
        )
        m.box(x, -0.171, bottom + 0.512, 0.187, 0.047, 0.678, SPAR, cut=0.014)
        m.box(x, 0.018, bottom + 0.209, 0.292, 0.414, 0.397, IRON, cut=0.048)
        m.box(x, -0.168, bottom + 0.403, 0.24, 0.058, 0.067, v.accent, cut=0.027)
        length = h - bottom - 0.948
        m.box(
            x,
            -0.177,
            bottom + 0.922 + length * 0.5,
            0.035,
            0.04,
            length - 0.161,
            v.lamp,
        )
        m.box(x - sign * 0.115, 0.039, h * 0.55, 0.047, 0.28, h * 0.83, ALLOY)
    w = q.width - 0.008
    m.box(0.0, -0.034, h - 0.088, w, 0.304, 0.235, v.shell, True, cut=0.096, segments=3)
    m.box(0.0, -0.161, h - 0.154, w - 0.16, 0.048, 0.103, v.accent)
    m.box(0.0, -0.142, h - 0.213, w - 0.306, 0.065, 0.041, INK)
    # Cover the edge of a buttressed opening. An external head is below
    # the sound deck even when service space above the shop is very shallow.
    gap = q.span.z - q.high
    if gap > 0.555:
        pad = min(gap - 0.277, 3.62)
        m.box(0.0, -0.076, h + 0.015 + pad * 0.5, w - 0.016, 0.147, pad, IRON)
        n = math.ceil(w / 1.661)
        dx = (w - 0.219) / n
        for i in range(n):
            r = m.moved((i - (n - 1) * 0.5) * dx, -0.124, h + 0.045)
            r.box(
                0.0, 0.0, pad * 0.5, dx - 0.071, 0.071, pad - 0.067, v.frame, cut=0.031
            )
            if pad > 0.92:
                r.box(
                    -dx * 0.093, -0.045, pad * 0.5, dx * 0.679, 0.025, pad - 0.252, INK
                )
                for k in range(5):
                    r.box(
                        (k - 2.8) * dx * 0.12,
                        -0.049,
                        pad * 0.5,
                        0.051,
                        0.042,
                        pad - 0.19,
                        ALLOY if k == 1 else v.shell,
                    )
                r.box(
                    dx * 0.358, -0.050, pad * 0.621, 0.052, 0.036, pad * 0.28, v.accent
                )
        m.box(0.0, -0.068, h + pad + 0.061, w - 0.063, 0.136, 0.097, v.frame)
    for sign in (-1, 1):
        # Slant the corners of the opening. Different bays share the same
        # bearing detail independent of the operator behind the window.
        u = q.reveal * sign
        size = min(0.694, 0.14 * w)
        m.beam(
            (u, 0.124, h - 0.186 - size),
            (u - sign * size, 0.124, h - 0.186),
            0.344,
            v.frame,
            0.189,
            True,
        )
        m.beam(
            (u, -0.117, h - 0.212 - size),
            (u - sign * size, -0.117, h - 0.212),
            0.081,
            v.accent,
        )
        m.beam(
            (u - sign * 0.142, -0.144, h - 0.24 - size),
            (u - sign * (size + 0.142), -0.144, h - 0.24),
            0.042,
            v.lamp,
            n=6,
        )


def _ceiling(m, q, v):
    h, d = q.head, q.depth
    w = q.width - 0.34
    # Keep a full 2.7 m minimum clear head even in the lowest recesses.
    n = math.ceil(w / 2.13)
    for i in range(n):
        x = w * ((i + 0.5) / n - 0.5)
        m.box(x, d * 0.5, h - 0.075, w / n - 0.063, d - 0.25, 0.095, INK, cut=0.035)
        m.box(
            x,
            d * 0.5,
            h - 0.115,
            w / n - 0.246,
            d - 0.433,
            0.076,
            v.frame,
            cut=0.113,
            segments=2,
        )
        m.box(x, d * 0.53, h - 0.155, 0.153, d - 0.742, 0.102, SPAR)
        for end in (-1, 1):
            m.box(x + end * 0.047, d * 0.53, h - 0.204, 0.046, d - 0.931, 0.032, v.lamp)
    for y in (0.414, d - 0.58):
        m.box(0.0, y, h - 0.131, w, 0.204, 0.227, v.shell, cut=0.029)
        m.box(0.0, y, h - 0.235, w - 0.24, 0.111, 0.049, v.accent)
    centre = 1.42 if q.loft else d * 0.53
    m.fixture(
        "plenum",
        (0.0, centre, h - 0.251),
        (0.0, 0.0, -1.0),
        (min(3.4, w - 0.82), 0.55),
        min(4600.0, w * 461),
        min(8.12, h + 1.88),
        v.tint,
    )


def line(m, q, v):
    _floor(m, q, v)
    _envelope(m, q, v)
    _ceiling(m, q, v)
