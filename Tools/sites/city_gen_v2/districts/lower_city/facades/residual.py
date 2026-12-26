"""Idle portions of visible pavement walls, including edges without a ground tenant.

Build Skin once from the eased road network. On each tile call finish on the
*visual* ChunkMesh after carving it. The physical source remains separate.
Only outward-facing skirts matching an actual terrace perimeter participate.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import numpy as np
import shapely as s

from . import membrane


@dataclass(frozen=True)
class Field:
    """Metres along one original edge. Drops are positive from its top edge."""

    start: float
    end: float
    left: float
    right: float
    top: float = 0.136

    @property
    def area(self):
        return (self.end - self.start) * (0.5 * (self.left + self.right) - self.top)

    @property
    def outline(self):
        return np.array(
            [
                (self.start, -self.left),
                (self.end, -self.right),
                (self.end, -self.top),
                (self.start, -self.top),
            ]
        )


@dataclass
class Wall:
    bid: int
    edge: int
    district: str
    foot: np.ndarray
    basis: np.ndarray
    width: float
    height: float
    featured: bool
    fields: tuple[Field, ...]

    @property
    def area(self):
        return sum(f.area for f in self.fields)


def _line(span, a, b):
    return np.asarray([span.axis.xy(x, 0.0) for x in (a, b)])


def _exposed(left, right, low, high, subject, height):
    """Trim progressively buried ends. Do not decorate the hidden 10 m skirt."""
    threshold = 1.46 if subject else 2.31
    if max(low, high) < threshold:
        return
    if min(low, high) < threshold:
        at = left + (right - left) * (threshold - low) / (high - low)
        if low < high:
            left, low = at, threshold
        else:
            right, high = at, threshold
    if right - left < (1.04 if subject else 2.02):
        return
    if not subject and 0.5 * (low + high) < (2.64 if right - left > 15.0 else 3.05):
        return
    bottom = height - 0.09
    field = Field(left + 0.064, right - 0.064, min(bottom, low - 0.065), min(bottom, high - 0.065))
    if min(field.left, field.right) > 1.21:
        yield field


def _gaps(lo, hi, busy):
    for a, b in sorted(busy):
        if b <= lo:
            continue
        if a >= hi:
            break
        if a > lo:
            yield lo, a
        lo = max(lo, b)
    if lo < hi:
        yield lo, hi


class Skin:
    """The outer sidewalk line is shared across tiles after the street easing pass."""

    def __init__(self, network, fronts, intervals=()):
        arms = [
            a
            for a in network.edges.values()
            if a.pavement > 0.64 and a.chainage(a.end[0]) - a.chainage(a.start[0]) > 0.2
        ]
        self.outer = np.array([(a.outside(0.0), a.outside(1.0)) for a in arms]).reshape((-1, 2, 3))
        self.index = s.STRtree(s.linestrings(self.outer[:, :, :2]))
        self.front = defaultdict(list)
        self.reserved = defaultdict(list)
        for f in fronts:
            self.front[f.bid].append(_line(f, f.x0, f.x1))
        for f, a, b in intervals:
            self.reserved[f.bid].append((_line(f, a, b), 0.009))

    def _backing(self, bid, a, b, deck, depth, booked):
        dx, dy = np.subtract(b, a)
        width = np.hypot(dx, dy)
        dx, dy = dx / width, dy / width
        mat = np.array([[dx, -dy], [dy, dx]])

        def along(row):
            pts = (row - a) @ mat
            if abs(pts[:, 1]).max() < 0.0002:
                return pts[:, 0]

        featured = any(
            v is not None and v.max() > 0.0 and v.min() < width
            for v in map(along, self.front.get(bid, ()))
        )
        busy = []
        for row, gap in booked:
            q = along(row)
            if q is not None:
                busy.append((q.min() - gap, q.max() + gap))
        ids = self.index.query(s.LineString((a, b)), predicate="dwithin", distance=0.124)
        hits = []
        for i in ids:
            arm = self.outer[i]
            ((x, y), (u, v)) = (arm[:, :2] - a) @ mat
            separation = max(abs(y), abs(v))
            if u <= x + 0.25 or separation > 0.124 or u <= 0.0 or x >= width:
                continue
            hits.append((separation, int(i), x, u))
        fields = []
        for _, i, x, u in sorted(hits):
            p, q = deck - self.outer[i, :, 2]
            if abs(p - q) > 0.19 * (u - x):
                continue
            lo, hi = max(0.0, x), min(width, u)
            for start, end in _gaps(lo, hi, busy):

                def level(k):
                    return p + (q - p) * (k - x) / (u - x)

                fields.extend(_exposed(start, end, level(start), level(end), featured, depth))
            busy.append((lo, hi))
        return featured, tuple(sorted(fields, key=lambda f: f.start))

    def walls(self, slots, *, chunk):
        reservations = defaultdict(list)
        for slot in slots:
            a, _, b, _ = slot.opening.bounds
            # Leave the full reveal and return outside both jambs. Never use a
            # secondary road skirt as the backing for an inset.
            reservations[slot.span.bid].append((_line(slot.span, a, b), 0.263))
        for t in chunk.get("terraces", ()):
            pts = t["poly"]
            bid = t["block_id"]
            depth = float(t.get("skirt_depth_m", 10.0))
            z = float(t["z"])
            if depth < 1.65:
                continue
            booked = (*self.reserved.get(bid, ()), *reservations.get(bid, ()))
            for edge, (a, b) in enumerate(zip(pts, pts[1:] + pts[:1])):
                d = np.subtract(b, a)
                width = np.linalg.norm(d)
                if width < 1.05:
                    continue
                measured, fields = self._backing(bid, a, b, z, depth, booked)
                if not fields:
                    continue
                dx, dy = d / width
                basis = np.array([[dx, dy, 0.0], [-dy, dx, 0.0], [0.0, 0.0, 1.0]])
                foot = np.array([*a, z]) - chunk["origin"]
                yield Wall(bid, edge, t["district"], foot, basis, width, depth, measured, fields)

    def finish(self, mesh, slots, *, chunk):
        return membrane.replace(mesh, self.walls(slots, chunk=chunk))
