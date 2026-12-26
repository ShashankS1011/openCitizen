"""Lay the closed bays beside real chambers and preserve neighbouring returns."""

from __future__ import annotations

from dataclasses import dataclass
from math import ceil
import shapely as s

from . import addresses, facades

MINIMUM = 2.70
PROJECTION = 0.20


def _available(span, occupied):
    length = [(span.x0, span.x1)]
    bounds = span.axis.box(span.x0, -PROJECTION, span.x1, 0.016)
    for polygon in occupied:
        contact = bounds.intersection(polygon)
        if contact.is_empty:
            continue
        xa, _, xb, _ = span.axis.local_geometry(contact).bounds
        clipped = []
        for a, b in length:
            if a > xb + 0.034 or b < xa - 0.034:
                clipped.append((a, b))
                continue
            if xa - a >= MINIMUM + 0.035:
                clipped.append((a, xa - 0.034))
            if b - xb >= MINIMUM + 0.035:
                clipped.append((xb + 0.034, b))
        length = clipped
    return length


def intervals(fronts, houses):
    """Flat pairs of wall endpoints measured along the original edge axis.

    The incoming front has up to 20 cm of room at the foot. A shorter
    return on an adjacent street can wrap around into that same clearance.
    Reserve the doors first, followed by the longer unbroken frontages.
    """
    solids = [q.floorplan() for q in houses]
    tree = s.STRtree(solids)
    previous = []
    answer = []
    for span in sorted(fronts, key=lambda f: (-f.width, f.bid, f.edge, f.x0)):
        with_depth = span.axis.box(span.x0, -PROJECTION, span.x1, 0.016)
        clash = [
            solids[i] for i in sorted(tree.query(with_depth, predicate="intersects"))
        ]
        clash.extend(
            p for bid, p in previous if bid == span.bid and with_depth.intersects(p)
        )
        for a, b in _available(span, clash):
            if b - a < MINIMUM:
                continue
            previous.append((span.bid, span.axis.box(a, -PROJECTION, b, 0.016)))
            answer.append((span, a, b))
    return sorted(answer, key=lambda t: (t[0].bid, t[0].edge, t[1]))


@dataclass(frozen=True)
class Panel:
    span: addresses.Span
    a: float
    b: float
    scheme: int
    seed: int
    style: str

    @property
    def axis(self):
        return self.span.axis.subframe((self.a + self.b) * 0.5, 0.0)

    def plan(self):
        return self.span.axis.box(self.a, -PROJECTION, self.b, 0.016)

    def draw(self, m):
        s = self.span
        return facades.draw(
            m,
            width=self.b - self.a,
            left=s.z - s.floor(self.a),
            right=s.z - s.floor(self.b),
            zone=s.zone,
            seed=self.seed,
            style=self.style,
            suite=self.scheme,
            high=False,
        )


def remnants(fronts, houses):
    for edge, x, y in intervals(fronts, houses):
        suite = addresses.salt(edge, 0.0)
        seed = addresses.salt(edge, x)
        width = 3.436 + (seed % 99) / 65.0
        count = max(1, min(int((y - x) / MINIMUM), ceil((y - x) / width)))
        for i, style in enumerate(facades.sequence(edge.zone, seed, count)):
            a = x + (y - x) * i / count
            b = x + (y - x) * (i + 1) / count
            yield Panel(edge, a, b, suite, addresses.salt(edge, a), style)
