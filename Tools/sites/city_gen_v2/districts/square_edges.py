"""Give existing public squares a second pass for seating, using the existing level slab."""

from __future__ import annotations

from dataclasses import replace
from math import atan2, degrees, dist

import shapely as s

from ..urban_blocks.plans import Axis, union
from . import gardens, pavements, street_trade as trade, streetlife, streetscape


def _pockets(out, clear):
    """Split narrow necks before locating a seat group. Keep the full traffic lanes."""
    g = out.ground
    fixed = [g.street.walk, g.high, out.bays]
    fixed.extend(span.line.buffer(0.3) for span in out.spans)
    edges = s.set_precision(g.d.hub, 0.0).intersection(clear)
    available = edges.difference(s.set_precision(union(fixed), 0.0).buffer(0.2, quad_segs=5))
    # An isolated stool in a narrow residual strip is not a meeting place.
    centers = available.buffer(-1.95, quad_segs=5)
    for region in sorted(s.get_parts(centers), key=lambda p: (-p.area, p.bounds)):
        if region.is_empty or region.area < 0.06:
            continue
        point = s.maximum_inscribed_circle(region, tolerance=0.04).coords[0]
        yield point, available


def _anchors(out, point):
    """Connect the actual counter or seat approach to the interior of a real lane."""
    choices = []
    center = s.Point(point)
    end = streetscape.END_RESERVE
    for i, road in enumerate(out.ground.street.links):
        if road.kind not in streetscape.FRONTAGES:
            continue
        for j, (a, b) in enumerate(zip(road.path, road.path[1:])):
            line = s.LineString((a, b))
            if line.length < streetscape.MIN_SEGMENT or not line.dwithin(center, 8.4):
                continue
            projected = line.project(center)
            interior = max(end, min(projected, line.length - end))
            for shift in (0.0, -1.65, 1.65):
                x = interior + shift
                if not end <= x <= line.length - end:
                    continue
                u, v = line.interpolate(x).coords[0]
                distance = dist(point, (u, v))
                if 2.5 <= distance <= 8.4:
                    facing = degrees(atan2(v - point[1], u - point[0])) + 90.0
                    choices.append((distance, i, j, shift, Axis(u, v, facing)))
    for distance, i, _, _, axis in sorted(choices, key=lambda row: row[:4])[:9]:
        yield out.ground.street.links[i], axis, distance


def _roles(out, point, mood, seed):
    near_stall = any(
        t.key.endswith(("_produce", "_tea")) and t.base.dwithin(s.Point(point), 16.0) for t in out.stands
    )
    cafe = near_stall or mood.family in ("night", "market", "promenade", "business")
    menu = trade.menu(mood, seed, cafe=cafe, square=True)
    recent = {q.role for q in out.details if q.base.dwithin(s.Point(point), 6.0)}
    return [role for role in menu if role in trade.SEATING and role not in recent]


def _connected(out):
    """Keep gates, vendors, lane junctions and each seat approach reachable."""
    nav = pavements.navigate(out.ground.block, gardens.reserve(out))
    if not nav.entrances or nav.issues or nav.orphans:
        return False
    node = nav.entrances[0].node
    if node is None or any(p.node != node for p in nav.entrances):
        return False
    if any(stand.stop(nav, i).node != node for i, stand in enumerate(out.stands)):
        return False
    if out.perch and nav.identify(0, out.perch.lane.path[0], "perch").node != node:
        return False
    for q in out.details:
        if not q.branch:
            continue
        points = list(q.branch.path)
        points.extend(q.axis.xy(seat[0], -0.83) for seat in streetlife.SEATS.get(q.role, ()))
        if any(nav.identify(0, p, q.role).node != node for p in points):
            return False
    return True


def _trial(out, point, room, floor, clear, number, used):
    mood = trade.sample(out.t, *point)
    seed = (out.t.bid, "square seating", number)
    roles = [q for q in _roles(out, point, mood, seed) if q not in used]
    occupied = [p.space for p in out.details]
    for road, frame, distance in _anchors(out, point):
        for role in roles:
            # Centre the seat group with its 1.4 m turning apron. The actual
            # road origin stays fixed, even when the spur is several metres long.
            depth = streetlife.SIZES[role][1]
            setback = distance + (streetscape.TURN - depth) * 0.5
            item = streetscape._place(frame, road, role, seed, mood, floor, clear, occupied, setback=setback)
            if item is None or not room.covers(item.base):
                continue
            # A lane's nominal stripe can stop short of the square. Keep
            # the whole turning area inside the hub and bridge only on
            # the verified, level pedestrian floor, as checked by _place.
            apron = streetscape._turn(item.axis, role)
            if not out.ground.d.hub.covers(apron) or not out.ground.street.region.covers(
                item.branch.pavement
            ):
                continue
            if any(
                item.branch.line.crosses(lane.line) for lane in out.ground.street.links if lane is not road
            ):
                continue
            trial = replace(out, details=[*out.details, item])
            if _connected(trial):
                return trial
    return out


def fit(out):
    """One gathering place per broad pocket, at most two across a large square."""
    area = out.ground.d.hub.area
    if area < 76.0:
        return out
    floor, clear = streetscape._clearance(out)
    added = {}
    for number, (point, room) in enumerate(_pockets(out, clear)):
        if any(dist(p, point) < 10.0 for p in added):
            continue
        trial = _trial(out, point, room, floor, clear, number, added.values())
        if trial is out:
            continue
        out = trial
        added[point] = out.details[-1].role
        if area < 650.0 or len(added) == 2:
            break
    return out
