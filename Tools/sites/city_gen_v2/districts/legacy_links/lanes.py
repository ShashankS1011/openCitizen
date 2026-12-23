"""Lay out paths between real openings using one multi-source search per floor."""

from collections import Counter, defaultdict
from math import dist
from types import SimpleNamespace

import numpy as np
import shapely as s
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

from Tools.sites.city_gen_v2.urban_blocks.routes import branch, reduce_path
from Tools.sites.city_gen_v2.districts import crossings_missing

from .geometry import Local, Walk, failures, grade, course_ok
from .openings import Route


def _portals(routes):
    for item in routes:
        if item.kind in ('gate', 'lobby'):
            yield tuple(item.points[-1])
        else:
            yield tuple(item.points[0])
            if item.kind == 'through':
                yield tuple(item.points[-1])


def _outline(site, xyz):
    axis = site['axis']
    delta = np.asarray(xyz)[:, :2] - [axis.x, axis.y]
    c, u = axis.rotation
    return delta @ [[c, -u], [u, c]]


def _adjacent(poly, points):
    """Neighbouring catchments in the walkable polygon, not nearest across a wall.

    Triangle edges are portals. The Voronoi boundary between two starts gives a
    genuine path to each. Searching once bounds memory even on a giant podium.
    """
    _, cells, centres, index = next(branch([(0, poly)]))
    starts = len(centres) + np.arange(len(points))
    loc = np.vstack((centres, points))
    a, b = s.STRtree(cells).query(s.points(points), predicate='intersects')
    u = np.r_[index.ravel(), np.repeat(starts[a], 3)]
    v = np.r_[np.roll(index, -1, axis=1).ravel(), index[b].ravel()]
    lengths = np.maximum(.0001, np.linalg.norm(loc[u]-loc[v], axis=1))
    graph = csr_matrix((lengths, (u, v)), shape=(len(loc),) * 2)
    costs, prev, source = dijkstra(graph, indices=starts, directed=False, min_only=True,
                                   return_predecessors=True)
    candidates = np.flatnonzero((source[u] != source[v]) & (source[u] >= 0) & (source[v] >= 0))
    costs = costs[u] + costs[v] + lengths
    reserved = set()

    def trace(i):
        while i >= 0:
            yield i
            i = prev[i]

    for k in candidates[np.argsort(costs[candidates], kind='stable')]:
        i, j = int(u[k]), int(v[k])
        a, b = int(source[i]-len(centres)), int(source[j]-len(centres))
        if b < a:
            a, b, i, j = b, a, j, i
        if (a, b) in reserved:
            continue
        reserved.add((a, b))
        path = [*reversed(list(trace(i))), *trace(j)]
        yield a, b, loc[path]


def _points(poly, path, site, a, b):
    if dist(a[:2], b[:2]) < .005:
        return
    if poly.covers(s.LineString([path[0], path[-1]])):
        return np.asarray([a, b])
    route = reduce_path(poly, path)
    if len(route) < 2 or not poly.buffer(1.e-6).covers(s.LineString(route)):
        return
    middle = [(*site['axis'].xy(*p), site['z']+.04) for p in route[1:-1]]
    xyz = np.asarray([a, *middle, b])
    xyz[1:-1] = np.round(xyz[1:-1], 5)
    return xyz


def _edges(site, knots):
    local = _outline(site, knots)
    points = s.points(local)
    for face in s.get_parts(site['reach']):
        ids = np.flatnonzero(s.contains(face, points))
        if len(ids) < 2:
            continue
        s.prepare(face)
        for ia, ib, path in _adjacent(face, local[ids]):
            a, b = int(ids[ia]), int(ids[ib])
            points3 = _points(face, path, site, knots[a], knots[b])
            if points3 is not None:
                length = float(np.linalg.norm(np.diff(points3, axis=0), axis=1).sum())
                yield length, a, b, points3


class Components:
    def __init__(self, n):
        self.ids = np.arange(n)
        self.cost = np.full((n,n), np.inf)
        np.fill_diagonal(self.cost, 0.)

    def add(self, i, j, length):
        self.ids[self.ids == self.ids[i]] = self.ids[j]
        self.cost[i, j] = self.cost[j, i] = min(length, self.cost[i, j])

    def select(self, pending):
        tentative = self.ids.copy()
        selected = []
        for index, (_, a, b, _) in pending.items():
            if tentative[a] != tentative[b]:
                tentative[tentative == tentative[a]] = tentative[b]
                selected.append(index)
        return selected


def _checked(world, selected, held):
    paths = [p for _, _, _, p in selected.values()]
    scene = world.scene(paths)
    probes = [Walk(k, 14, row[-1], None) for k, row in selected.items()]
    rejected = failures(scene, probes)
    for probe in probes:
        key, path = probe.index, probe.points
        if world.occupants.intersects(path):
            held['lane_reserved'] += 1
            continue
        if (key in rejected or not course_ok(path)
                or next(grade.floor_gaps(scene, path), None) is not None):
            # Trace shallow lips against real floor. Never drape a long chord
            # across an unsupported courtyard or over a new raised structure.
            if max(np.linalg.norm(np.diff(path, axis=0), axis=1)) < 16.:
                ends = SimpleNamespace(a=path[:1], b=path[-1:])
                path = crossings_missing._fit(Local(scene), ends, path[1:-1])
            else:
                path = None
            if path is None or not course_ok(path) or world.occupants.intersects(path):
                held['lane_' + rejected.get(key, 'grade')] += 1
                continue
        yield key, path


def _reserved(site, occupants):
    """A seat, queue or staff position near an aisle needs its own standing room."""
    axis, floor = site['axis'], site['reach']
    ids = occupants.tree.query(axis.global_geometry(floor.envelope), predicate='dwithin', distance=.7)
    ids = ids[abs(occupants.feet[ids, 2]-site['z']) < 1.98]
    if not len(ids):
        return site
    local = _outline(site, occupants.feet[ids])
    keep = s.dwithin(floor, s.points(local), .69)
    if not keep.any():
        return site
    discs = s.buffer(s.points(local[keep]), .685, quad_segs=7)
    return dict(site, reach=floor.difference(s.union_all(discs)))


def lanes(world, site, routes, held):
    knots = list(dict.fromkeys(_portals(routes)))
    if len(knots) < 2:
        return []
    groups = Components(len(knots))
    for link in routes:
        if link.kind == 'through':
            groups.add(knots.index(tuple(link.points[0])), knots.index(tuple(link.points[-1])),
                       np.linalg.norm(np.diff(link.points, axis=0), axis=1).sum())
    free = _reserved(site, world.occupants)
    pending = dict(enumerate(sorted(_edges(free, knots), key=lambda r: r[:3])))
    accepted = []
    while (tree := groups.select(pending)):
        selected = {k: pending.pop(k) for k in tree}
        for k, path in _checked(world, selected, held):
            length, a, b, _ = selected[k]
            groups.add(a, b, length)
            accepted.append(Route('lane', -1, path))
    # A short route between close doors should not force a walk around the
    # entire block. Add a few independent loops only where the detour is real.
    if pending:
        costs = dijkstra(csr_matrix(np.where(np.isfinite(groups.cost), groups.cost, 0.)), directed=False)
        loops = [(length / costs[i,j], k) for k,(length,i,j,_) in pending.items()
                 if length < 34. and length * 2.1 < costs[i,j] < np.inf]
        turns = {k: pending[k] for _, k in sorted(loops)[:max(1, len(knots)//6)]}
        if turns:
            accepted.extend(Route('lane', -1, path) for k, path in _checked(world, turns, held))
    return accepted


def reachable(routes, held):
    """Flood exact XYZ only. An isolated staircase is not a destination."""
    keys = dict.fromkeys(tuple(p) for r in routes for p in (r.points[0], r.points[-1]))
    nodes = {v: i for i, v in enumerate(keys)}
    groups = Components(len(nodes))
    joins = [(nodes[tuple(r.points[0])], nodes[tuple(r.points[-1])]) for r in routes]
    for a, b in joins:
        groups.add(a, b, 1.)
    labels = groups.ids[[a for a, _ in joins]]
    live = Counter(k for k, r in zip(labels, routes) if r.kind == 'gate')
    active = {k for k, r in zip(labels, routes) if r.kind in ('lobby', 'room', 'through', 'counter')}
    keep = []
    for k, r in zip(labels, routes):
        if live[k] >= 2 or (live[k] and k in active):
            keep.append(r)
        else:
            held['unconnected_' + r.kind] += 1
    return keep
