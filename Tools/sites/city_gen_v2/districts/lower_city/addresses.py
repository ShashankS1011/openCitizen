"""Divide the real volume under a terrace into occupiable rooms.

Each house is measured in the plane of its own street. The paving can fall
by over a metre while the deck over the shop stays level. Split at the
grade changes, keeping the room and, where possible, a mezzanine level.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import shapely as s

from .survey import Axis, Span

CLEARANCES = Path(__file__).with_name("clearances.json")
RECEIPT = "dbceb8e342895306124272936b16de8fe7df8f2f811ae6eedb5098ea78b46a5d"
SIDE = 0.224
LOFT = 3.168
WALK = -1.16


def lots():
    raw = CLEARANCES.read_bytes()
    if hashlib.sha256(raw).hexdigest() != RECEIPT:
        raise ValueError("Recheck exposed walls before cutting the street meshes")

    def unpack(e):
        e["axis"] = Axis(**e["axis"])
        e["hosts"] = tuple(e["hosts"])
        e["profile"] = tuple(map(tuple, e["profile"]))
        return Span(**e)

    data = json.loads(raw)
    return tuple(unpack(e) for e in data["fronts"]), tuple(
        unpack(e) for e in data["rooms"]
    )


def salt(span, start):
    raw = f"{span.bid}/{span.edge}/{start:.5f}".encode("ascii")
    return int.from_bytes(hashlib.sha256(raw).digest()[:4], "little")


@dataclass(frozen=True)
class House:
    span: Span
    a: float
    b: float
    z: float
    high: float
    loft: bool
    seed: int

    @property
    def width(self):
        return self.b - self.a

    @property
    def centre(self):
        return (self.a + self.b) * 0.5

    @property
    def axis(self):
        return self.span.axis.subframe(self.centre, 0.0)

    def level(self, x):
        return float(self.span.floor(self.centre + x))

    @property
    def head(self):
        return self.high - self.z

    @property
    def reveal(self):
        return self.width * 0.5 - SIDE

    @property
    def sill(self):
        # Leave a little of the original foundation below the seamless cap.
        # Its loadbearing face must run behind the rising threshold on both sides.
        return tuple(self.level(sign * self.reveal) - 0.046 for sign in (-1, 1))

    @property
    def depth(self):
        return self.span.depth

    def xy(self, x, y, z=0.0):
        return (*self.axis.xy(x, y), self.z + z)

    def slot(self):
        from .cutting import Slot

        dx = self.centre - (self.span.x0 + self.span.x1) * 0.5
        return Slot(self.span, dx - self.reveal, dx + self.reveal, self.sill, self.high)

    def floorplan(self):
        return self.span.axis.box(
            self.a - 0.018, -0.20, self.b + 0.018, self.span.depth + 0.211
        )


def _grades(span, a, b):
    return [
        float(span.floor(a)),
        *(z for x, z in span.profile if a < x < b),
        float(span.floor(b)),
    ]


def _divide(span, left=None, right=None):
    if left is None:
        left = span.x0
    if right is None:
        right = span.x1
    floor = _grades(span, left, right)
    distance = right - left
    seed = salt(span, span.x0)
    double = span.depth > 5.9 and span.z - max(floor) >= 6.805 and distance >= 12.82
    if double and distance > 17.84 and (distance > 21.2 or max(floor) - min(floor) > 0.54):
        # On a long hill, keep a gallery on the gentler end rather than
        # stretching one threshold over a full metre of fall.
        for length in (14.14, 13.52, 12.91):
            for split in (right - length, left + length):
                first, last = _divide(span, left, split), _divide(span, split, right)
                if first and last and any(h.loft for h in (*first, *last)):
                    return first + last
    maximum = 21.2 if double else (9.8 + seed % 17 * 0.13)
    # A high room has more depth available to ease onto a flat service floor.
    n = max(
        1,
        math.ceil(distance / maximum),
        math.ceil((max(floor) - min(floor)) / (0.54 if span.depth > 5 else 0.367)),
    )
    while distance / n >= 4.178:
        jobs = []
        for i in range(n):
            a = left + distance * i / n + 0.021
            b = left + distance * (i + 1) / n - 0.021
            ramp = _grades(span, a, b)
            if max(ramp) - min(ramp) > (0.545 if span.depth > 5 else 0.389):
                break
            z = round(0.5 * (max(ramp) + min(ramp)), 5)
            mezz = double and b - a >= 12.68
            high = round(min(span.z - 0.506, z + (6.71 if mezz else 4.54)), 5)
            if high - max(ramp) < 3.015 or (mezz and high - z < 6.215):
                break
            jobs.append(House(span, a, b, z, high, mezz, salt(span, a)))
        if len(jobs) == n:
            return tuple(jobs)
        n += 1
    return ()


def _strips(room, built):
    """Project neighbours onto the incoming wall, even at a skew corner."""
    reach = room.plan()
    limits = [(room.x0, room.x1)]
    for _, obstacle in built:
        if not reach.intersects(obstacle):
            continue
        p, _, q, _ = room.axis.local_geometry(obstacle.intersection(reach)).bounds
        keep = []
        for a, b in limits:
            if p >= b + 0.11 or q <= a - 0.11:
                keep.append((a, b))
                continue
            if p - a > 4.31:
                keep.append((a, p - 0.112))
            if b - q > 4.31:
                keep.append((q + 0.112, b))
        limits = keep
    return limits


def homes(rooms):
    """Reserve each new foundation as soon as its width is settled."""
    grouped = defaultdict(list)
    for r in rooms:
        if _divide(r):
            grouped[r.bid, r.edge].append(r)
    occupied = []
    for edge, options in sorted(grouped.items()):

        def rank(r):
            return (
                -sum(
                    h.width * (1 + 0.1 * (h.depth - 4) + 0.42 * h.loft)
                    for h in _divide(r)
                ),
                r.x0,
                r.x1,
                -r.depth,
            )

        for r in sorted(options, key=rank):
            for a, b in _strips(r, occupied):
                jobs = _divide(r, a, b)
                if not jobs:
                    continue
                area = r.axis.box(a - 0.10, -0.20, b + 0.10, r.depth + 0.22)
                if any(area.intersects(obstacle) for _, obstacle in occupied):
                    raise ValueError(("Corner foundation overlap", r.bid, r.edge, a, b))
                occupied.append((jobs, area))
    return tuple(h for units, _ in occupied for h in units)


def site_plan():
    fronts, rooms = lots()
    houses = homes(rooms)
    return fronts, houses


def openings():
    return tuple(h.slot() for h in site_plan()[1])
