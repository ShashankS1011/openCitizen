"""Last-resort routes for the skew northern streets.

The original walk survey tries only the shortest chain of zebras per gate.
Here one such chain has an open miter. Another meets a real, raised triangular
refuge. Use existing marked crossings and the normal curb exporter. Never
change a signed gate or accept a detached route on the basis of plan view.
"""
from __future__ import annotations

from heapq import heappop, heappush
import math
from types import SimpleNamespace

import numpy as np
import shapely as s

from ..quarters import survey
from ..urban_blocks.verify.replay import contact
from . import crossings as c, crossings_missing as missing
from .crossings_repairs import _Trial
from .crossings_traffic import Traffic


def _chains(graph, a, b, limit=180.):
    """Keep alternate three-zebra chains even when a shorter chain exists."""
    targets = {v: k for k, v in graph.gates.items() if k[0] == b}
    found = []
    for key, start in sorted(graph.gates.items()):
        if key[0] != a:
            continue
        todo = [(0., start, (), (start,))]
        done = set()
        while todo:
            cost, node, marks, road = heappop(todo)
            if (node, marks) in done:
                continue
            done.add((node, marks))
            if node in targets:
                if len(marks) == 3:
                    found.append((cost, key, targets[node], road, marks))
                continue
            for nxt, length in graph.links[node].items():
                if cost + length > limit or nxt in road:
                    continue
                stops = marks + (nxt,) if nxt in graph.zebra else marks
                if len(stops) <= 3 and (nxt, stops) not in done:
                    heappush(todo, (cost + length, nxt, stops, road + (nxt,)))
    return sorted(found)


def _via(route, marks, lanes):
    """Require each marked station in order and stay inside the sidewalk."""
    goals = dict(enumerate([route.first, *(p[:2] for p in marks), route.last]))
    for margin in (m for m in c.EDGES if m > 0.):
        room = c.containing(lanes[margin].available(route.near, route.hard), route.first)
        if not all(room.covers(s.Point(pt)) for pt in goals.values()):
            continue
        path = [route.a[0, :2]]
        try:
            network = c.Pathways(room, goals)
            for i in range(len(goals)-1):
                path.extend(network.route(i, i+1)[:-1])
        except ValueError:
            continue
        path.extend([route.last, route.b[0, :2]])
        points = []
        for a, b in zip(path, path[1:]):
            for xy in np.linspace(a, b, math.ceil(math.dist(a, b)/2.8), endpoint=False):
                if points and math.dist(points[-1][:2], xy) < .015:
                    continue
                station = route.line.project(s.Point(xy))
                points.append((*xy, route.line.interpolate(station).z))
        yield points[1:]


def _ramp(district, ring, height, marks, traffic, hard, decks):
    """Find the closest vehicle-clear position on the entering refuge edge.

    The terrace has a 380 mm perimeter cap standing 22 mm above the floor.
    Bear the head on the outer 31 mm of this lip. Pick up both lower corners
    independently on the old camber. Reject a missing or encroaching support.
    """
    vertices = np.column_stack((ring, np.full(len(ring), height)))
    if not s.is_ccw(s.LinearRing(vertices)):
        vertices = vertices[::-1]
    edges = zip(vertices, np.roll(vertices, -1, axis=0))
    first, last = map(np.asarray, marks)
    a, b = min(edges, key=lambda edge: s.LineString(edge).distance(s.Point(first)))
    axis = (b-a) / math.dist(a, b)
    out = np.array([axis[1], -axis[0], 0.])
    if (first-a) @ out < 2.:
        return
    toward = math.copysign(1., (last-first) @ axis)
    for offset in np.arange(0., 1.45, .11):
        where = (first-a) @ axis + offset * toward
        if min(where, math.dist(a, b)-where) < 1.:
            continue
        foot = a + where * axis
        top = foot + .159 * out + [0., 0., .042]
        bottom = foot + 1.85 * out
        side = .81 * axis
        quad = np.array([top-side, bottom-side, bottom+side, top+side])
        area = s.Polygon(quad)
        if hard.intersects(area) or decks.blocked(area) or traffic.reserve(area).distance(area) < .12:
            continue
        scene = district.scene([c.Walk(0, c.GROUP, quad, None)])
        quad[1:3, 2] += contact(scene, quad[1:3]-[0., 0., .42]) - .404
        rise = top[2] - quad[1:3, 2]
        if not (.20 < min(rise) and max(rise) < .65 and np.ptp(rise) < .10):
            continue
        # Probe both actual triangles, including each exposed edge.
        u, v = np.linspace(0., 1., 29)[:, None, None], np.linspace(0., 1., 29)[None, :, None]
        floor = ((1.-u)*quad[0] + (u-v)*quad[1] + v*quad[2] +
                 np.maximum(v-u, 0.)*(quad[1]+quad[3]-quad[0]-quad[2]))
        gap = -contact(scene, floor.reshape(-1, 3)).reshape(floor.shape[:2])
        if gap.min() < .002 or gap.max() > .60 or gap[[0, -1]].max() > .030:
            continue
        yield quad, [first, quad[1:3].mean(0), top, foot-.94*out, last]
        return


def _refuge(world, a, b, plan, graph, gates, tree, district, decks, lanes):
    refuge = next((r for r in survey.chunks(world, 'terraces') if r['block_id'] == 750), None)
    if not refuge or len(refuge['poly']) != 3:
        return
    ring = refuge['poly']
    traffic = Traffic(world, survey.load('streets')['lanes'])
    for _, first, last, road, marks in missing._links(graph, a, b):
        if len(marks) != 2 or any(decks.blocked(s.Point(p)) for p in marks):
            continue
        if not s.LineString(road).intersects(s.Polygon(ring)):
            continue
        route = missing._approach(first, last, road, marks, gates, tree, district, decks)
        for quad, pivots in _ramp(district, ring, refuge['z'], marks, traffic, route.hard, decks):
            for path in missing._paths(route, plan, road, marks, lanes, None):
                points = np.asarray(path)
                i, j = (np.argmin(np.linalg.norm(points-p, axis=1)) for p in marks)
                if i < j:
                    trial = np.vstack((points[:i], pivots, points[j+1:]))
                    yield first, last, route, trial, marks, dict(ramp=quad.tolist(), ring=ring)


def _bypass(a, b, graph, gates, tree, district, decks, lanes):
    for _, first, last, road, marks in _chains(graph, a, b):
        if any(decks.blocked(s.Point(p)) for p in marks):
            continue
        route = missing._approach(first, last, road, marks, gates, tree, district, decks)
        for trial in _via(route, marks, lanes):
            yield first, last, route, trial, list(marks), None


def repair(world, plan, graph, gates, tree, district, cache, decks, lanes, options, a, b):
    if (a, b) == (730, 732):
        # An oblique curb needs the continuous support correction
        # from the long-route fitter. Keep normal cost order and real zebra.
        for first, last, mark, trial, edge, depth in c._ranked(
                options, graph, gates, tree, district, cache, decks, lanes):
            route = SimpleNamespace(a=gates[first], b=gates[last])
            path = missing._fit(district, route, trial)
            if path is not None:
                return c._record(first, last, mark, path, edge, depth)
        return None
    if (a, b) == (732, 734):
        trials = _refuge(world, a, b, plan, graph, gates, tree, district, decks, lanes)
    elif (a, b) == (734, 749):
        trials = _bypass(a, b, graph, gates, tree, district, decks, lanes)
    else:
        return None
    for first, last, route, trial, marks, apron in trials:
        line = s.LineString(np.vstack((route.a[0], trial, route.b[0]))[:, :2])
        if not line.is_simple or line.intersects(route.hard):
            continue
        natural = lanes[0.].available(route.near, s.Polygon())
        extra = {}
        scene = district
        if apron:
            natural = natural.union(s.Polygon(apron['ring'])).union(s.Polygon(apron['ramp']))
            extra['apron'] = apron
            scene = _Trial(district, apron['ramp'])
        if not natural.buffer(.0004).covers(line):
            continue
        if any(line.distance(s.Point(mark)) > .001 for mark in marks):
            continue
        path = missing._fit(scene, route, trial)
        if path is not None:
            return c._record(first, last, marks[0], path, 0., 0., centres=marks, **extra)
    return None
