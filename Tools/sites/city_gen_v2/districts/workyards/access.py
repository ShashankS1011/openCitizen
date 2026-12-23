"""Survey the accessible back of a block before deciding its use.

A large raised grille used to close every space behind a warehouse. Keep
real equipment on individual plinths and open an aisle on the original
load-bearing slab. Every aisle joins a surveyed through street at grade.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import atan2, ceil, degrees, dist, isfinite

import shapely as s

from ...urban_blocks.plans import Axis, union
from .. import pavements
from ..promenade import Lane, Pathways, containing, offset, parts


@dataclass(frozen=True)
class Passage:
    lanes: tuple
    aisles: tuple
    gates: tuple


def floor_space(out, bank):
    """The walk can share public circulation. Never walk through a queue."""
    g = out.ground
    slab = g.block.street
    fixed = [
        g.street_wall,
        out.spaces,
        out.collectors,
        out.shade,
        out.bays,
        *pavements.vestibules(out.town),
        *(q.queue for q in out.stands),
        *(p.base for p in out.banks if p is not bank and p.role != "green"),
        *(p.base for p in out.margins if p.garden),
    ]
    # New lanes may extend through existing public paving to the
    # surveyed centreline. No movement of a facade or doorway is allowed.
    fixed.extend(m.apron for m in out.machines)
    free = slab.plane.intersection(g.estate).intersection(out.t.space(2.66))
    free = free.difference(offset(slab.low, 0.22))
    blocked = union(fixed)
    floor = s.set_precision(free, 0.0).difference(s.set_precision(blocked, 0.0))
    return s.set_precision(offset(floor, -0.715, 6), 0.002)


def _chord(region, pivot, reach):
    """Longest interior reach containing the service point."""
    ray = pivot.line(-reach, 0.0, reach, 0.0)
    origin = s.Point(pivot.x, pivot.y)
    for line in s.get_parts(region.intersection(ray)):
        if line.geom_type == "LineString" and line.dwithin(origin, 0.003):
            a, b = (line.coords[0], line.coords[-1])
            return a, b
    return None


def _run(poly, axis):
    heart = s.maximum_inscribed_circle(poly, tolerance=0.06)
    center = heart.coords[0]
    need = min(1.68, heart.length * 0.39)
    region = offset(poly, -need, 6)
    rect = poly.minimum_rotated_rectangle
    p, q = rect.exterior.coords[:2]
    theta = degrees(atan2(q[1] - p[1], q[0] - p[0]))
    choices = []
    for angle in (axis, axis + 90.0, theta, theta + 90.0):
        place = Axis(*center, angle)
        section = _chord(region, place, 480.0)
        if section is None:
            continue
        a, b = section
        length = dist(a, b)
        if length < 5.4:
            continue
        # Prefer room on both sides for sheds, trees and seating.
        frame = Axis(*a, degrees(atan2(b[1] - a[1], b[0] - a[0])))
        apron = frame.box(0.0, -6.3, length, 6.3)
        value = length + apron.intersection(poly).area * 0.104
        choices.append((value, (a, center, b)))
    return max(choices, key=lambda row: row[0])[1] if choices else ()


def _doors(out, bank, access, existing=()):
    """Actual points on public lanes, including an exact join on curved roads."""
    gates = []
    for lane in (*out.ground.street.links, *existing):
        if lane.kind not in ("lane", "avenue", "return", "shop", "sill", "passage", "yard"):
            continue
        for a, b in zip(lane.path, lane.path[1:]):
            n = max(1, ceil(dist(a, b) / 2.65))
            for i in range(n):
                t = (i + 0.47) / n
                point = tuple(x + t * (y - x) for x, y in zip(a, b))
                if s.contains_xy(access, *point):
                    gates.append((bank.base.distance(s.Point(point)), point, lane))
    if not gates:
        return []
    limit = min(gap for gap, _, _ in gates) + 32.0
    return [(pt, lane) for gap, pt, lane in sorted(gates, key=lambda v: v[0]) if gap < limit]


def _connect(out, bank, access, spine, existing):
    gates = _doors(out, bank, access, existing)
    if not gates:
        return []
    # Keep the triangles of this local connection small, including in a
    # district with hundreds of planters outside the yard.
    gates.sort(key=lambda row: min(dist(row[0], spine[0]), dist(row[0], spine[-1])))
    gates = gates[:126]
    goals = {i: p for i, (p, _) in enumerate(gates)}
    goals.update({-1: spine[0], -2: spine[-1]})
    nav = Pathways(access, goals)
    links = []
    buffer = s.LineString(spine).buffer(1.23)
    for key, step in ((-1, 0), (-2, -1)):
        prices = sorted((nav.distance(key, i), i) for i in range(len(gates)))
        for near, i in prices[:28]:
            point, road = gates[i]
            if not isfinite(near):
                continue
            path = nav.route(key, i)
            if len(path) < 2 or dist(path[0], path[-1]) < 0.15:
                continue
            route = s.LineString(path)
            distance = route.length
            if distance > max(48.0, 2.25 * bank.base.area**0.5) + 0.31 * spine_distance(spine):
                continue
            # Penalise doubling back into the work aisle. Adjacent yards
            # should face their own streets, not the first route on the lot.
            shared = route.intersection(buffer).length
            cost = distance + 0.32 * near + 2.6 * shared + (3.0 if road.kind == "yard" else 0.0)
            links.append((cost, step, i, point, road, path))
    if not links:
        return []
    links.sort(key=lambda item: item[0])
    # Keep the two entrances separate. A short continuous path through
    # the court is more useful than two paths to the same point.
    budget = min(160.0, 2.0 * links[0][0] + max(42.0, 1.23 * spine_distance(spine)))
    best = None
    for a in (row for row in links if row[1] == 0):
        for b in (row for row in links if row[1] != 0):
            if a[0] + b[0] > budget:
                break
            gap = dist(a[3], b[3])
            if gap < 8.6:
                continue
            score = a[0] + b[0] - 0.55 * min(61.0, gap)
            if best and score >= best[0]:
                continue
            if s.LineString(a[-1]).intersects(s.LineString(b[-1])):
                continue
            best = score, a, b
    return best[1:] if best else [links[0]]


def spine_distance(points):
    return sum(dist(a, b) for a, b in zip(points, points[1:]))


def route(out, bank):
    if bank.base.area < 294.0 or bank.depth < 3.2:
        return
    support = floor_space(out, bank)
    available = s.set_precision(bank.base, 0.0).intersection(s.set_precision(support, 0.0))
    lanes, aisles, gates = [], [], []
    for attempt in range(min(9, 1 + ceil(bank.base.area / 460.0))):
        site = max(parts(available), key=lambda p: p.area, default=None)
        if not site or site.area < (191.0 if not lanes else 149.0):
            break
        spine = _run(site, bank.frame.angle)
        if not spine:
            available = available.difference(site)
            continue
        access = containing(support, spine[1])
        s.prepare(access)
        links = _connect(out, bank, access, spine, lanes)
        if not links:
            available = available.difference(site)
            continue
        name = f"{bank.label}-aisle{len(aisles)}"
        width = 4.36 if bank.depth >= 8.0 else 3.30
        aisle = Lane(name, links[0][4].source, spine, width, "yard")
        aisles.append(aisle)
        lanes.append(aisle)
        used = [aisle.line]
        for j, (_, _, _, _, road, points) in enumerate(links):
            entry = Lane(f"{name}-door{j}", road.source, points, 2.51, "yard")
            lanes.append(entry)
            used.append(entry.line)
            if road.kind != "yard":
                gates.append(points[-1])
        # A deep or wrapping court can have several work faces. After each
        # connection look for a second face beyond a bay's working depth.
        available = available.difference(offset(s.union_all(used), 9.6, 6))
    if lanes:
        return Passage(tuple(lanes), tuple(aisles), tuple(gates))
