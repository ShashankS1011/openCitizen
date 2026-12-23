"""Find useful links to still-unserved streets over measured junctions.

The cheapest walking chain between two corners may involve two pedestrian
crossings. Keep both marked centres. No synthetic kerbs, diagonal road jumps,
traffic-lane detours or direct joins between nearby but separate decks.
"""

from collections import defaultdict
from math import ceil, dist
from types import SimpleNamespace

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import crossings as street, crossings_missing
from Tools.sites.city_gen_v2.districts.promenade import Pathways

from .geometry import Local, course_ok


def _chains(network, forest, gates, limit):
    ends = defaultdict(list)
    for key, point in network.gates.items():
        ends[point].append(key)
    for key, start in sorted(network.gates.items()):
        if key[0] < 0:
            continue
        a = tuple(gates[key][0])
        costs, parents = crossings_missing._reach(network, start, limit=limit)
        for target in ends.keys() & costs.keys():
            for end in ends[target]:
                if end[0] >= 0 and end < key:
                    continue
                b = tuple(gates[end][0])
                if forest.root(a) == forest.root(b):
                    continue
                p, path = target, []
                while p is not None:
                    path.append(p)
                    p = parents[p]
                path.reverse()
                centres = [q for q in path if q in network.zebra]
                if 1 <= len(centres) <= 3:
                    yield (costs[target]+4*len(centres), key, end, centres, path)


def _occupied(world, route):
    people = world.occupants
    near = people.tree.query(route.near, predicate='intersects')
    if not len(near):
        return s.Polygon()
    points = people.tree.geometries[near]
    z = s.get_z(s.line_interpolate_point(route.line, s.line_locate_point(route.line, points)))
    keep = np.abs(people.feet[near,2]-z) <= 1.86
    return s.union_all(s.buffer(points[keep], .694, quad_segs=7))


def _path(area, route, centres):
    """Follow every crossing in order, choosing a legal approach to each kerb."""
    if area.is_empty:
        return
    first = s.Point(route.first)
    last = s.Point(route.last)
    for face in s.get_parts(area):
        if face.geom_type != 'Polygon' or face.distance(first) > .78 or face.distance(last) > .78:
            continue
        if any(not face.covers(s.Point(c[:2])) for c in centres):
            continue
        interior = face.buffer(-.015)
        goals = {}
        for k, p in enumerate([first, *(s.Point(c[:2]) for c in centres), last]):
            if not face.contains(p):
                if interior.is_empty or p.distance(interior) > .78:
                    break
                p = s.Point(s.shortest_line(p, interior).coords[-1])
            goals[k] = p.coords[0]
        if len(goals) != len(centres)+2:
            continue
        try:
            floor = Pathways(face, goals)
            plan = [route.a[0,:2]]
            for k in range(len(goals)-1):
                plan.extend(floor.route(k,k+1)[:-1])
            plan.extend([goals[len(goals)-1], route.b[0,:2]])
        except ValueError:
            continue
        out = []
        for p,q in zip(plan, plan[1:]):
            for xy in np.linspace(p,q,ceil(dist(p,q)/2.8),endpoint=False):
                if out and dist(xy,out[-1][:2]) < .02:
                    continue
                height = route.line.interpolate(route.line.project(s.Point(xy))).z
                out.append((*xy,height))
        if out and dist(out[-1][:2],route.b[0,:2]) < .02:
            out.pop()
        if len(out)>1:
            return np.asarray(out[1:])


def _cross(world, gates, road, item):
    region, tree, decks, cache = road
    _, first, last, centres, chain = item
    if any(decks.blocked(s.Point(c[:2])) for c in centres):
        return
    route = street._Route(first, last, chain, gates, tree, world.district, cache, decks)
    busy = _occupied(world, route)
    # The original fixture pass reserves a hull even for an inset shop or a
    # high awning. Try that conservative layout first. On a closed strip
    # an alternative is allowed only after testing the actual mesh surfaces.
    for obstacles in (route.hard.union(busy), busy):
        area = region.available(route.near, obstacles)
        trial = _path(area, route, centres)
        if trial is None:
            continue
        path = np.vstack((route.a[0],trial,route.b[0]))
        if world.occupants.intersects(path):
            continue
        scene = world.scene([path])
        ends = SimpleNamespace(a=path[:1], b=path[-1:])
        final = crossings_missing._fit(Local(scene), ends, trial)
        if final is None or not course_ok(final) or world.occupants.intersects(final):
            continue
        if any(s.LineString(final[:,:2]).distance(s.Point(c[:2])) > .025 for c in centres):
            continue
        return dict(a=list(first), b=list(last), points=final.tolist(), centre=list(centres[0]),
                    centres=[list(c) for c in centres])


def grow(world, gates, plan, roads, forest, *, limit=154., progress=None):
    """Try a shorter connection before a longer one. Never extend a floating island."""
    _, tree, decks, cache = roads
    alternate = (street._Pavement(plan,.06), tree, decks, cache)
    options = sorted(_chains(plan.network(.49), forest, gates, limit))
    selected, attempts = [], 0
    while options:
        pending = []
        count = 0
        for choice in options:
            _, first, last, _, _ = choice
            a, b = tuple(gates[first][0]), tuple(gates[last][0])
            if forest.root(a) == forest.root(b):
                continue
            if not (forest.rooted(a) or forest.rooted(b)):
                pending.append(choice)
                continue
            attempts += 1
            if progress and attempts%100 == 0:
                progress('street', attempts, first[0])
            crossing = _cross(world, gates, alternate, choice)
            if crossing:
                forest.add(a,b)
                count += 1
                selected.append(crossing)
        if count == 0:
            break
        options = pending
    return selected, attempts
