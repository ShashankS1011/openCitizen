"""The mitred walk under the lantern. Use the same corners as the signed route."""

from __future__ import annotations

from itertools import pairwise
from math import sqrt

from ...crowns.saddle import ALLOY, DARK, INK, SLATE, SPAR
from ..pavement import flags, flat, framed
from .stones import INKSTONE, RAIL, ROOM, TILE

AXIS = 8.548
SHOULDER = 64.5
SEAT = 28.5
TURN = 37.0
WIDTH = 3.478
SKIRTS = ((0.27, SLATE), (1.41, INKSTONE), (1.62, ALLOY), (5.72, SPAR), (5.867, INK), (10.11, SLATE))


def section(d):
    """Offset the 45 degree turn and meet the room wall on its own bearing."""
    bend = TURN + d * (sqrt(2.0) - 1.0)
    edge = RAIL + TURN + d * sqrt(2.0) - SHOULDER
    return (AXIS, -RAIL - d), (bend, -RAIL - d), (edge, -SHOULDER)


def flags_on_bend(q, inside, outside, diagonal):
    """Keep joints normal to the direction of travel, even across the mitre."""
    stations = (
        (-29.0, -22.0, -15.0, -8.0, 0.0, 8.0, 15.0, 22.0, 29.0)
        if diagonal
        else (13.0, 17.79, 22.58, 27.37, 32.16)
    )
    width = 0.128 * (sqrt(2.0) if diagonal else 1.0)

    def edge(line, x):
        u, v = line[0]
        if not diagonal:
            return x, v
        d = (x - u - v) * 0.5
        return u + d, v + d

    u, v = inside[0], outside[0]
    for x in stations:
        for t, stone in ((x - width * 0.5, TILE), (x + width * 0.5, SLATE)):
            a, b = edge(inside, t), edge(outside, t)
            q.face([(*p, 0.0) for p in (u, v, b, a)], stone)
            u, v = a, b
    q.face([(*p, 0.0) for p in (u, v, outside[1], inside[1])], TILE)


def runner(q, trim, diagonal=False):
    bands = (
        (-WIDTH, None),
        (-3.194, INKSTONE),
        (-3.026, trim),
        (-2.57, TILE),
        (-2.29, INKSTONE),
        (-2.085, SLATE),
        (2.085, TILE),
        (2.29, SLATE),
        (2.57, INKSTONE),
        (3.026, TILE),
        (3.194, trim),
        (WIDTH, INKSTONE),
    )

    def path(d):
        a, b, _ = section(d)
        return (b, (-b[1], -b[0])) if diagonal else (a, b)

    for (lo, _), (hi, stone) in pairwise(bands):
        inside, outside = path(lo), path(hi)
        if lo == -2.085:
            flags_on_bend(q, inside, outside, diagonal)
        else:
            a, b = inside
            c, d = outside
            q.face([(*v, 0.0) for v in (a, c, d, b)], stone)


def corner(q, radius, trim):
    """Divide the centre along both mitres, keeping all twelve joints continuous."""
    _, _, a = section(-WIDTH)
    _, _, b = section(WIDTH)
    q.face(
        [
            (0.0, 0.0, 0.0),
            (0.0, -SHOULDER, 0.0),
            (*a, 0.0),
            (SHOULDER, -a[0], 0.0),
            (SHOULDER, 0.0, 0.0),
        ],
        TILE,
    )
    x = b[0]
    for distance, mat in SKIRTS:
        stop = b[0] + distance
        q.face(
            [(x, -SHOULDER, 0.0), (stop, -SHOULDER, 0.0), (SHOULDER, -stop, 0.0), (SHOULDER, -x, 0.0)],
            mat,
        )
        x = stop
    q.face([(x, -SHOULDER, 0.0), (SHOULDER, -SHOULDER, 0.0), (SHOULDER, -x, 0.0)], INKSTONE)
    runner(q, trim, diagonal=True)
    flat(q, SHOULDER, radius, -radius, -SHOULDER, INKSTONE)


def threshold(p, side, trim):
    """A recessed waiting stone on one bank, a splayed office sill on the other."""
    a, b, c = section(-WIDTH)
    x, y = a
    end = b[0]
    top = c[1]
    if side > 0:
        half = 4.038
        for left, right in ((x, SEAT - half), (SEAT + half, end)):
            flags(p, left, right, y, top, max(1, round((right - left) / 4.18)), TILE, 0.059, SLATE)
        framed(
            p,
            SEAT - half,
            SEAT + half,
            y,
            top,
            1.18,
            INKSTONE,
            ((0.129, 0.0, INKSTONE), (0.233, 0.0, trim), (0.435, -0.006, SLATE), (0.565, 0.0, DARK)),
        )
        p.face([(*b, 0.0), (*c, 0.0), (end, top, 0.0)], TILE)
        return
    # The room mouth is wider than the straight before the bend.
    # Fan the joints from the mitre to either side of its real threshold.
    start = ROOM - 10.72
    flags(p, x, start, y, top, 4, TILE, 0.059, SLATE)
    steps = (
        (start, start, None),
        (25.66, ROOM - 6.01, TILE),
        (25.91, ROOM - 5.76, SLATE),
        (26.078, ROOM - 5.592, trim),
        (26.55, ROOM - 5.12, INKSTONE),
        (32.97, ROOM + 5.12, TILE),
        (33.44, ROOM + 5.592, INKSTONE),
        (33.608, ROOM + 5.76, trim),
        (33.858, ROOM + 6.01, SLATE),
        (end, c[0], TILE),
    )
    for (u, v, _), (t, r, stone) in pairwise(steps):
        p.face([(u, y, 0.0), (t, y, 0.0), (r, top, 0.0), (v, top, 0.0)], stone)


def sector(q, half, heel, side, trim):
    """From the original doorway on the centre aisle to the corner shoe."""
    flat(q, 0.0, AXIS, -heel, -SHOULDER, TILE)
    threshold(q, side, trim)
    runner(q, trim)
    a, b, c = section(WIDTH)
    flat(q, AXIS, half, -heel, -heel + 0.146, SLATE)
    flags(q, AXIS, half, -heel + 0.146, a[1], 13, INKSTONE, 0.069, SPAR)
    # A cut triangular course turns the same way as the retaining edge.
    # The last tile stops exactly where it meets the diagonal return fan.
    lo, hi = b[0], c[0]
    for distance, mat in SKIRTS:
        end0, end1 = b[0] + distance, c[0] + distance
        q.face([(lo, b[1], 0.0), (end0, b[1], 0.0), (end1, c[1], 0.0), (hi, c[1], 0.0)], mat)
        lo, hi = end0, end1
    q.face([(lo, b[1], 0.0), (SHOULDER, b[1], 0.0), (SHOULDER, c[1], 0.0), (hi, c[1], 0.0)], INKSTONE)
    flat(q, SHOULDER, half, b[1], -half, INKSTONE)
