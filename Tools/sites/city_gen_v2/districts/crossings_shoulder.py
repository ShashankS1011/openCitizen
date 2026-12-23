"""Short entrance turns and a supported footway around a tram excavation."""
from __future__ import annotations

from math import ceil, dist

import numpy as np
import shapely as s

from ..quarters import survey
from ..urban_blocks.verify.replay import contact
from . import crossings as c, crossings_missing as missing
from .crossings_repairs import _Trial, _posts
from .crossings_traffic import Traffic


def _foot(gate, outward, right=0.):
    """The surveyed toe stays fixed. Shorten the turn beyond the bottom plate."""
    axis = c._leave(gate) - gate[0, :2]
    axis /= np.linalg.norm(axis)
    return gate[0, :2] + outward * axis + right * axis[::-1] * [-1., 1.]


def tight(graph, gates, tree, district, cache, decks, lanes, options):
    """Avoid the side of a shelter, bollard group or bench on a narrow walk."""
    for _, _, first, last, road in options:
        mark, = graph.zebra.intersection(road)
        if decks.blocked(s.Point(mark)):
            continue
        way = c._Route(first, last, road, gates, tree, district, cache, decks)
        near_a, near_b = s.points((way.first, way.last))
        if min(way.hard.distance(near_a), way.hard.distance(near_b)) > .08:
            continue
        # Resist shaving across the curb on a long detour. Evaluate the
        # short toe on both sides, then vary the angle at the blocked end.
        turns = [(.29, 0., .29, 0.)]
        if way.hard.distance(near_b) <= .08:
            turns += [(.82, 0., .31, j) for j in (-.23, .23, 0.)]
        if way.hard.distance(near_a) <= .08:
            turns += [(.31, j, .82, 0.) for j in (-.23, .23, 0.)]
        for u, v, x, y in turns:
            way.first, way.last = _foot(way.a, u, v), _foot(way.b, x, y)
            if way.hard.intersects(s.MultiPoint((way.first, way.last))):
                continue
            choices = sorted(way.alternatives(lanes, mark), key=lambda row: row[0])
            for _, trial, length, depth in choices:
                if length > 12. or depth > 1.5:
                    continue
                path = missing._fit(district, way, trial)
                if path is not None:
                    return c._record(first, last, mark, path, length, depth)
    return None


def _frame(arm):
    origin = np.asarray(arm.curb(1.))[:2]
    along = np.asarray(arm.curb(0.))[:2] - origin
    length = np.linalg.norm(along)
    along /= length
    return origin, np.stack((along, along[::-1] * [1., -1.])), length


def _shoulder(scene, arm, posts, traffic):
    """Land both ends on asphalt beyond the skew cuts in the old street.

    The lip must bear on both road triangles on each end. Keep the edge
    clear of the actual pillars, and the whole plate clear of vehicle turns.
    """
    origin, axes, length = _frame(arm)
    inside, outside = -.74, -2.48
    start, end = -4.7, length - 3.498
    uv = np.array(((start, inside), (end, inside), (end, outside), (start, outside)))
    z0, z1 = arm.curb(1.)[2], arm.curb(0.)[2]
    guess = z0 + uv[:, 0] * (z1 - z0) / length
    quad = np.column_stack((origin + uv @ axes, guess))
    shape = s.Polygon(quad)
    if shape.distance(posts) < .05 or shape.distance(traffic) < .11:
        return
    floor = quad[:, 2] + contact(scene, quad)
    if not np.isfinite(floor).all():
        return
    for pair in ([0, 3], [1, 2]):
        if np.ptp(floor[pair]) > .019:
            return
        quad[pair, 2] = floor[pair].min() + .02
    if abs(quad[1, 2] - quad[0, 2]) > .08 * (end - start):
        return
    return quad


def _via(way, room, origin, axes, length):
    goals = dict(a=way.first, b=way.last,
                 west=origin + (-3.89, -1.61) @ axes,
                 east=origin + (length - 4.308, -1.61) @ axes)
    if not all(room.covers(s.Point(v)) for v in goals.values()):
        return
    try:
        paths = c.Pathways(room, goals)
        trip = [way.a[0, :2], *paths.route('a', 'west'),
                *paths.route('east', 'b'), way.b[0, :2]]
    except ValueError:
        return
    pts = []
    for a, b in zip(trip, trip[1:]):
        for xy in np.linspace(a, b, max(1, ceil(dist(a, b) / 1.4)), endpoint=False):
            if pts and dist(pts[-1][:2], xy) < .019:
                continue
            z = way.line.interpolate(way.line.project(s.Point(xy))).z
            pts.append((*xy, z))
    return np.asarray(pts[1:])


def _drop(q, origin, axes, lateral):
    """Use the flush far edge of the marked crossing at a skew miter."""
    result = q.copy()
    local = (result[:, :2] - origin) @ axes.T
    y = local[:, 1]
    fraction = np.clip((y + 24.) / 3., 0., 1.) * np.clip((-y - 12.) / 7., 0., 1.)
    local[:, 0] += fraction * (lateral - local[:, 0])
    result[:, :2] = origin + local @ axes
    return result


def docks(world, plan, graph, gates, tree, district, cache, decks, lanes, options):
    """Continue the Foundry Docks footway across the cut above the tram stair."""
    for _, _, start, end, road in options:
        if start != (951, 6) or end != (952, 0):
            continue
        centre, = graph.zebra.intersection(road)
        if decks.blocked(s.Point(centre)):
            continue
        way = c._Route(start, end, road, gates, tree, district, cache, decks)
        way.first = _foot(way.a, .29)
        crossing = s.LineString(road)
        aprons = [a for a in survey.chunks(world, 'station_aprons')
                  if crossing.intersects(s.Polygon(a['ring']))]
        if len(aprons) != 1:
            continue
        apron, = aprons
        zone = s.Polygon(apron['ring'])
        columns = s.union_all(list(_posts(district, apron, way.near.buffer(9.))))
        traffic = Traffic(world, survey.load('streets')['lanes']).reserve(way.near)
        nominal = c.Walk(0, c.GROUP, np.asarray(way.line.coords), None)
        scene = district.scene([nominal])
        for arm, _ in plan.strips:
            origin, axes, length = _frame(arm)
            if abs(length - 14.) > .02 or dist(origin, road[1][:2]) > 1.1:
                continue
            offset = (np.asarray(centre[:2]) - origin) @ axes.T
            if abs(offset[1] + 10.) > .01 or abs(offset[0] - 11.75) > .02:
                continue
            quad = _shoulder(scene, arm, columns, traffic)
            if quad is None:
                continue
            plate = s.Polygon(quad)
            natural = lanes[0.].available(way.near, s.Polygon()).union(plate).buffer(.0004)
            hard = way.hard.union(zone.buffer(.46)).union(columns).difference(plate)
            hard = hard.union(traffic.buffer(.71).difference(natural))
            extra = lanes[-2.25].available(way.near, s.Polygon())
            room = c.containing(extra.union(plate.buffer(-.39)).difference(hard), way.first)
            points = _via(way, room, origin, axes, length)
            if points is None:
                continue
            ground = _Trial(district, quad)
            for aim in (12.94, 13.22, 12.66, 12.32):
                trial = _drop(points, origin, axes, aim)
                path = missing._fit(ground, way, trial)
                if path is None:
                    continue
                line = s.LineString(path[len(way.a)-1:len(path)-len(way.b)+1, :2])
                if not line.is_simple or line.distance(s.Point(centre)) > c.CENTRE_TOLERANCE:
                    continue
                outside = line.difference(natural)
                probes = s.points(s.get_coordinates(outside.segmentize(.22)))
                depth = float(np.max(s.distance(natural, probes), initial=0.))
                return c._record(start, end, centre, path, outside.length, depth,
                                 apron=dict(ring=quad[:, :2].tolist(), ramp=quad.tolist()))
    return None

