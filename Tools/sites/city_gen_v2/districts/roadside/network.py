"""Sample actual mitred sidewalk halves at the original site elevations."""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
import shapely as s

from ...quarters import survey
from ...quarters.wards import unit
from ...street_surface import StreetNetwork

WIDTH, DEPTH, HEIGHT, BURIAL = 1.40, 0.55, 2.10, 0.14


def rectangle(center, x, y):
    return s.Polygon((center - x - y, center + x - y, center + x + y, center - x + y))


@dataclass
class Panel:
    road: int
    half: int
    bid: int
    zone: str
    grade: float
    width: float
    pavement: float
    curb: np.ndarray
    outer: np.ndarray
    junctions: tuple[bool, bool]
    outline: s.Polygon
    length: float

    def mid(self, index):
        return (self.curb[index] + self.outer[index]) * 0.5


class _MarkedStreets(StreetNetwork):
    """Reuse the emitter's crossing positions, including skewed junctions."""

    @staticmethod
    def _surface(marks, arm, crossings, slots, road):
        start, end = map(arm.chainage, (arm.start[0], arm.end[0]))
        if end - start < 0.2:
            return
        for station in crossings:
            # Include both sloping wings of the dropped kerb.
            a, b = ((station + offset - start) / (end - start) for offset in (-2.2, 2.2))
            marks.append(
                s.Polygon([arm.curb(a)[:2], arm.curb(b)[:2], arm.outside(b)[:2], arm.outside(a)[:2]])
            )


def streets(world, bids):
    """Return the ordinary block frontages and protected ramps and bridges."""
    chunks = world["chunks"]
    net = _MarkedStreets(chunks, district_bridges=True)
    terraces = list(survey.chunks(world, "terraces"))
    tree = s.STRtree([s.Polygon(r["poly"]) for r in terraces])
    panels = []
    marks = []
    for road, r in enumerate(survey.chunks(world, "streets")):
        if r["is_bridge"]:
            marks.append(s.LineString([r["p0"], r["p1"]]).buffer(r["width_m"] / 2 + r["sidewalk_m"] + 2.0))
            continue
        if r["is_stair"]:
            continue
        net.emit(marks, r, {})
        arms = net.halves(r)
        for side, arm in enumerate(arms):
            if arm.chainage(arm.end[0]) - arm.chainage(arm.start[0]) < 3.6:
                continue
            outer = np.array([arm.outside(0.0), arm.outside(1.0)])
            edge = s.Point(outer[:, :2].mean(0))
            near = tree.query_nearest(edge, max_distance=0.8)
            if not len(near):
                continue
            parcel = terraces[int(near.min())]
            if parcel["block_id"] not in bids:
                continue
            curb = np.array([arm.curb(0.0), arm.curb(1.0)])
            outline = s.Polygon([*curb[:, :2], *outer[::-1, :2]])
            if not outline.is_valid or outline.area < 1.0:
                continue
            mid = (outer + curb) * 0.5
            distance = math.dist(mid[0, :2], mid[1, :2])
            panels.append(
                Panel(
                    road,
                    side,
                    parcel["block_id"],
                    parcel["district"],
                    parcel["z"],
                    r["width_m"],
                    arm.pavement,
                    curb,
                    outer,
                    (arm.junction, arms[1 - side].junction),
                    outline,
                    distance,
                )
            )
    return panels, marks


def runs(panels):
    """Keep a single rhythm along every uninterrupted empty frontage."""

    def key(p, end):
        return p.bid, p.width, tuple(p.mid(end).round(5))

    starts = {key(p, 0): i for i, p in enumerate(panels) if not p.junctions[0]}
    links = {i: starts[key(p, 1)] for i, p in enumerate(panels) if not p.junctions[1] and key(p, 1) in starts}
    remaining = set(range(len(panels)))
    roots = remaining - set(links.values())
    for first in sorted(roots) + sorted(remaining - roots):
        i = first
        run = []
        while i in remaining:
            remaining.remove(i)
            run.append(panels[i])
            i = links.get(i, -1)
        if run:
            yield run


@dataclass
class Bay:
    panel: Panel
    run: int
    station: float
    edge: str
    center: np.ndarray
    tangent: np.ndarray
    back: np.ndarray
    footprint: s.Polygon
    wall_test: np.ndarray
    walk: float
    corner: float
    low: float = 0.0
    high: float = 0.0
    wall: bool = False
    seat: bool = False
    surface: tuple | None = None

    def space(self, extra=0.0, front=0.0):
        return rectangle(
            self.center[:2] - front * 0.5 * self.back,
            self.tangent * (WIDTH * 0.5 + extra),
            self.back * (DEPTH * 0.5 + extra + 0.5 * front),
        )


def samples(panels):
    for run, chain in enumerate(runs(panels)):
        along = 0.0
        for p in chain:
            n = max(1, round(p.length / 3.45))
            for i in range(n):
                # A repeatable phase offset keeps the mounting points clear of
                # slab ends and avoids mirroring the opposite side of the road.
                t = (i + 0.5 + 0.38 * (unit(p.bid, p.road, p.half, i) - 0.5)) / n
                # A high outer edge can take a pair of accurately fitted
                # short guards. Send both positions through every test.
                exposed = (p.outer[0, 2] * (1.0 - t) + p.outer[1, 2] * t) > p.grade + 1.05
                trials = [(t, False)]
                if exposed:
                    trials.append((t + 1.51 / p.length, True))
                for t, paired in trials:
                    end = min(t, 1.0 - t) * p.length
                    corner = min(
                        (d for d, turn in zip((t * p.length, (1.0 - t) * p.length), p.junctions) if turn),
                        default=1000.0,
                    )
                    if end < 1.0 or corner < 6.0:
                        continue
                    outside = p.outer[0] * (1.0 - t) + p.outer[1] * t
                    inside = p.curb[0] * (1.0 - t) + p.curb[1] * t
                    for edge, path, sign in (("outer", p.outer, 1), ("curb", p.curb, -1)):
                        if sign < 0 and paired:
                            continue
                        direction = (path[1, :2] - path[0, :2]) * sign
                        length = np.linalg.norm(direction)
                        if length < 1.0:
                            continue
                        tangent = direction / length
                        back = np.array([-tangent[1], tangent[0]])
                        width = sign * float((outside[:2] - inside[:2]) @ back)
                        # Leave the real rain slot unobstructed on the traffic side.
                        inset = 0.20 if sign == 1 else max(0.24, 0.091 * p.pavement + 0.06)
                        remaining = width - inset - DEPTH
                        if remaining < 1.72:
                            continue
                        fraction = (inset + DEPTH * 0.5) / width
                        if sign == 1:
                            fraction = 1.0 - fraction
                        center = inside + (outside - inside) * fraction
                        footprint = rectangle(center[:2], tangent * WIDTH * 0.5, back * DEPTH * 0.5)
                        if not p.outline.contains(footprint) or footprint.distance(p.outline.boundary) < 0.12:
                            continue
                        far_side = p.curb if sign == 1 else p.outer
                        remaining = min(remaining, footprint.distance(s.LineString(far_side[:, :2])))
                        if remaining < 1.72:
                            continue
                        wall = outside[:2] + back * sign * 0.57
                        yield Bay(
                            p,
                            run,
                            along + t * p.length,
                            edge,
                            center,
                            tangent,
                            back,
                            footprint,
                            wall,
                            remaining,
                            corner,
                        )
            along += p.length
