"""Lay real entrance stones between the structural bays of an occupied tower.

Keep the common cross aisle and each lease's own floor. The narrow stone
below each shopfront is cut from the measured depth left by that lease,
including the two smaller workshops that can share one retail bay.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from itertools import pairwise
from math import cos, pi, sin

from ...waterfront_mesh import rect
from ..crowns.saddle import ALLOY, DARK, INK, SLATE, SPAR
from .pavement import course, drain, flags, flat, framed, return_fan, slab

SETBACK = 0.335
BEARING = 2.884
GUTTER = 4.321
WIDTH = 0.64


@dataclass(frozen=True)
class Front:
    left: float
    right: float
    near: float
    far: float
    inside: int
    outside: int


def flutes(q, frame, field):
    """Slim longitudinal grip strips stop at the metal ends of the threshold."""
    q.face([frame[j] for j in (0, 1, 6, 7)], SLATE)
    q.face(frame[2:6], SLATE)
    left, y, _ = frame[1]
    right, v, _ = frame[5]
    for j in range(3):
        a = y + (v - y) * j / 3.0
        b = y + (v - y) * (j + 1) / 3.0
        flat(q, left, right, a, b - 0.024, field)
        flat(q, left, right, b - 0.024, b, INK)


def doormat(q, a, b, depth, width, field, insert, trim):
    """Span every possible fitted shop door, including off-centre entrances."""
    from . import banks

    count = round((b - a) / width)
    if count < 1 or depth <= 0.086 + 2 * 0.274:
        raise ValueError(("Threshold does not fit", a, b, depth, width))
    lead = min(0.926, depth)
    step = (b - a) / count
    # Width-six shops may occupy an eight-metre bay. The width-four
    # arrangements are a pair of separate shops with their own thresholds.
    half = 0.274 + max(
        abs(offset) + opening * 0.5 for w, _, offset, opening, _ in banks.USES.values() if w == width
    )
    for j in range(count):
        left = a + j * step
        right = left + step
        x = (left + right) * 0.5
        flat(q, left, right, 0.0, 0.086, SPAR)
        for lo, hi in ((left, x - half), (x + half, right)):
            flat(q, lo, hi, 0.086, lead, field)
        framed(
            q,
            x - half,
            x + half,
            0.086,
            lead,
            0.274,
            insert,
            ((0.031, 0.0, field), (0.061, -0.004, DARK), (0.098, -0.004, trim), (0.144, 0.0, SLATE)),
            finish=flutes,
        )
        if depth > lead:
            flags(q, left, right, lead, depth, max(2, round(step / 1.61)), field, 0.028, SPAR)


def cutback(q, a, b, u, v, field, insert, trim):
    """Return the paving under the side passage and the stair strings."""
    if b - a < 0.841:
        flat(q, a, b, u, v, field)
        return
    p = q.moved(b, u, yaw=90.0)
    w, h = v - u, b - a
    count = max(3, round(w / 1.72))
    if h < 2.63:
        flags(p, 0.0, w, 0.0, h, count, field, 0.033, SLATE)
        return
    width = min(0.32, h * 0.087)
    course(p, (0.0, w), width, ((0.068, ALLOY), (width, SPAR)))
    flags(p, 0.0, w, width, h - width, count, insert, 0.033, SLATE)
    course(p, (0.0, w), h, ((h - 0.06, DARK), (h, trim)), h - width)


def street(p, start, stop, insert, trim, elbow=False):
    """Repeat the paving pitch along a real approach, with a swept inside corner."""
    pitch = max(2, round((stop - start) / 1.936))
    bands = (
        (-WIDTH, None),
        (-0.537, SLATE),
        (-0.482, trim),
        (-0.376, DARK),
        (0.376, insert),
        (0.482, DARK),
        (0.537, trim),
        (WIDTH, SLATE),
    )
    for (u, _), (v, coat) in pairwise(bands):
        if u == -0.376:
            flags(p, start, stop, u, v, pitch, coat, 0.042, SLATE)
        else:
            flat(p, start, stop, u, v, coat)
    if elbow:
        # At the turn the outside corner is one cut piece. The concentric
        # joints continue into the cross aisle without overlapping it.
        q = p.moved(stop, -WIDTH, yaw=90.0)
        diameter = 2.0 * WIDTH
        n = 8
        return_fan(q, diameter, n, [(t + WIDTH, mat) for t, mat in bands[1:]])
        arc = [
            (diameter * sin(j * pi / (2 * n)), -diameter * cos(j * pi / (2 * n)), 0.0)
            for j in range(n + 1)
        ]
        for a, b in pairwise(arc):
            q.face([a, (diameter, -diameter, 0.0), b], insert)


def covers(p, a, b, u, v, posts, field, trim):
    """Paired access lids beside the plinths carrying the arcade lighting."""

    def lid(q, frame, mat):
        q.face([frame[j] for j in (0, 1, 6, 7)], DARK)
        q.face(frame[2:6], DARK)
        left, low, _ = frame[1]
        right, high, _ = frame[5]
        split = (left + right) * 0.5
        for lo, hi in ((left, split - 0.018), (split + 0.018, right)):
            flat(q, lo, hi, low, low + 0.067, mat)
            for x0, x1, metal in (
                (lo, lo + 0.112, mat),
                (lo + 0.112, hi - 0.112, ALLOY),
                (hi - 0.112, hi, mat),
            ):
                flat(q, x0, x1, low + 0.067, low + 0.132, metal)
            flat(q, lo, hi, low + 0.132, high, mat)
        flat(q, split - 0.018, split + 0.018, low, high, INK)

    start = a
    for x in posts:
        if x - 0.836 <= a or x + 0.836 >= b:
            continue
        flags(
            p, start, x - 0.736, u, v, max(1, round((x - 0.736 - start) / 1.942)), field, 0.032, SLATE
        )
        framed(
            p,
            x - 0.736,
            x + 0.736,
            u,
            v,
            0.236,
            SPAR,
            ((0.053, 0.0, field), (0.082, -0.004, DARK), (0.112, -0.004, trim), (0.146, 0.0, SLATE)),
            finish=lid,
        )
        start = x + 0.736
    flags(p, start, b, u, v, max(1, round((b - start) / 1.942)), field, 0.032, SLATE)


def forecourt(q, a, b, y, limit, field, trim, posts):
    """Set out the broad stones between the tenant aisle and the curb."""
    if limit - y < 0.234:
        flat(q, a, b, y, limit, SLATE)
        return
    rows = max(1, round((limit - y) / 1.763))
    for i in range(rows):
        u = y + (limit - y) * i / rows
        v = y + (limit - y) * (i + 1) / rows
        count = max(1, round((b - a) / 1.956) + i % 2)
        if rows >= 3 and i == rows - 1 and posts:
            covers(q, a, b, u, v - 0.049, posts, field, trim)
        else:
            flags(q, a, b, u, v - 0.049, count, field, 0.033, SLATE)
        flat(q, a, b, v - 0.049, v, trim if i and i == rows - 2 else SLATE)


def arcades(m, x, y, aisle, banks, field, insert, trim, *, line=None, posts=()):
    """Tie the transverse bands to the room knees in leases and portico.passages."""
    flat(m, -aisle, aisle, -y, y, field)
    for sign in (-1, 1):
        flat(m.moved(side=sign), aisle, x, -aisle, aisle, field)
    for (side, end), fronts in banks.items():
        p = m.moved(yaw=180.0 if end < 0 else 0.0, side=side * end)
        first = aisle
        lane = line if line is not None else fronts[0].far + 1.68
        heel = lane - WIDTH
        for room in fronts:
            a, b = room.left, room.right
            cutback(p, first, a, aisle, heel, field, insert, trim)
            flat(p, a, b, room.near, room.far, field)
            inner = p.moved(y=room.near, yaw=180.0, side=-1.0)
            doormat(inner, a, b, room.near - aisle, room.inside, field, insert, trim)
            doormat(p.moved(y=room.far), a, b, heel - room.far, room.outside, field, insert, trim)
            first = b
        turn = first + 2.27
        elbow = line is None
        if elbow:
            cutback(p, first, turn - WIDTH, aisle, heel, field, insert, trim)
            cutback(p, turn + WIDTH, x, aisle, lane + WIDTH, field, insert, trim)
            street(p.moved(x=turn, yaw=90.0), aisle, heel, insert, trim)
        else:
            cutback(p, first, x, aisle, heel, field, insert, trim)
        street(p.moved(y=lane), aisle, turn - WIDTH if elbow else x, insert, trim, elbow)
        forecourt(p, aisle, x, lane + WIDTH, y, field, trim, posts)


def stations(r, half):
    """Use the exact same pitch for the iron shoes and the masonry joints."""
    first = r.span + 1.573
    distance = half + 0.355 - first
    count = max(1, round(distance / 9.6))
    return [first + j * distance / count for j in range(count + 1)]


def hem(q, r, half, depth, field, inset):
    """Wrap each pier in a cut stone collar and lead rain out to the edge."""
    first = r.span - 0.21
    flat(q, 0.0, first, 0.0, depth, field)
    course(q, (first, half), 0.227, ((0.123, field), (0.169, r.trim), (0.227, INK)))
    drain(q, first, half, 0.227, 0.451, max(5, round((half - first) / 1.394)), r.trim, SPAR)
    course(q, (first, half), 0.932, ((0.539, ALLOY), (0.932, inset)), 0.451)
    cursor = first
    for j, x in enumerate(stations(r, half)):
        reach = 1.613 if not j else 1.39
        left = x - reach
        flags(q, cursor, left, 0.932, 4.166, max(1, round((left - cursor) / 1.72)), field, 0.036, SLATE)
        if x > half:
            # The corner shoe straddles the joint into the radial course.
            flat(q, left, half, 0.932, 4.166, SLATE)
            break
        framed(
            q,
            left,
            x + reach,
            0.932,
            4.166,
            0.615,
            SLATE,
            ((0.086, 0.0, field), (0.144, -0.004, INK), (0.187, -0.004, r.trim), (0.278, 0.0, DARK)),
        )
        cursor = x + reach
    flat(q, first, half, 4.166, GUTTER, SPAR)
    if depth > GUTTER + 1e-7:
        flags(q, first, half, GUTTER, depth, round((half - first) / 1.795), field, 0.033, SLATE)


def standard(m, r, walk, field, inset):
    from . import banks

    p, x, y, radius, n = slab(
        m,
        [
            rect(0.0, 0.0, -20.0 + z, 2.0 * (r.x - u), 2.0 * (r.y - u), r.r - u, r.n)
            for z, u in ((0.0, 0.246), (20.067, 0.246), (20.135, 0.24), (20.0 + walk, SETBACK))
        ],
        field,
    )
    groups = {}
    for b in banks.design(r):
        groups[b.side, b.end] = [
            Front(b.start, b.start + b.length, b.front, b.front + b.depth, b.width, b.width)
        ]
    # Fit all four actual aisle turns. Two of the rounded families run
    # beyond the end of a straight edge, into the corner of the slab.
    dx = max(b[0].right for b in groups.values()) + 2.27 + WIDTH + 0.3 - x
    if dx > 0.0:
        dy = max(b[0].far for b in groups.values()) + 1.68 + WIDTH + 0.3 - y
        if min(dx, dy) <= 0.0 or max(dx, dy) >= radius - GUTTER:
            raise ValueError("Shop aisle outside the plinth shoulder")
    else:
        dx, dy = 0.0, radius - GUTTER
    arcades(p, x + dx, y + dy, r.span - 0.21, groups, field, inset, r.trim, posts=stations(r, x))
    for i in range(4):
        half, leg = (x, y) if i % 2 == 0 else (y, x)
        axis = p.moved(yaw=90.0 * i)
        edge = axis.moved(y=-leg - radius)
        for sign in (-1.0, 1.0):
            relief = dy if i % 2 == 0 else dx
            hem(edge.moved(side=sign), r, half, radius - relief, field, inset)
        corner = ((dx, dy) if i % 2 == 0 else (dy, dx)) if dx else None
        return_fan(
            axis.moved(half, -leg),
            radius,
            n,
            (
                (0.123, field),
                (0.169, r.trim),
                (0.539, SPAR),
                (0.932, inset),
                (4.166, SLATE),
                (GUTTER, SPAR),
                (radius, field),
            ),
            corner,
        )


def portico(m, s, field, inset):
    from .portico import plan

    p, x, y, radius, n = slab(
        m,
        [rect(0.0, 0.0, 0.099 + k * 0.116, s.width * 2, s.depth * 2, 2.24, 5) for k in (-0.5, 0.5)],
        field,
    )
    groups = defaultdict(list)
    for r in plan.islands(s):
        centre = abs(r.x - s.ox)
        groups[r.side, r.end].append(Front(centre - 4.0, centre + 4.0, r.start, r.stop, *r.sizes))
    arcades(p, x, s.depth - 1.302, 3.046, groups, field, inset, s.trim, line=17.08)
    # The bay families carry the original bronze grates at the edge.
    # Slip one long course and a heel strip under the return from each pier.
    for i in range(4):
        half, leg = (x, y) if i % 2 == 0 else (y, x)
        axis = p.moved(yaw=90.0 * i)
        edge = axis.moved(y=-leg - radius)
        flat(edge, -half, half, 0.0, 1.117, field)
        course(edge, (-half, half), 1.302, ((1.204, DARK), (1.302, s.trim)), 1.117)
        if i % 2:
            flags(edge, -half, half, 1.302, radius, round(2 * half / 1.625), inset, 0.024, SPAR)
        return_fan(
            axis.moved(half, -leg),
            radius,
            n,
            ((1.117, field), (1.204, DARK), (1.302, s.trim), (radius, inset)),
        )
