"""Walk the pavement strips and dropped kerbs used to build Port Meridian."""

from __future__ import annotations

from collections import defaultdict
from heapq import heappop, heappush
import math

import shapely as s

from ..street_surface import StreetNetwork, lerp, lift


def _lane(arm, t, fraction, drop=0.0):
    return lerp(lift(arm.curb(t), -drop), arm.outside(t), fraction)


class _Streets(StreetNetwork):
    """Ask the street mesh emitter for each actual half-road and crossing.

    A matched pair of kerbs is required. The road report's survey dots are
    only approximate and can differ by metres from the dropped crossing.
    """

    def _surface(self, mesh, arm, crossings, slots, road):
        first = arm.chainage(arm.start[0])
        span = arm.chainage(arm.end[0]) - first
        # The emitter clips narrow islands into triangular carriageway fans.
        if span < .2 or arm.pavement <= .64:
            return
        mesh.append((arm, [(x-first)/span for x in crossings]))


def _strips(world, gates):
    network = _Streets(world['chunks'], district_bridges=True)
    # A short walk between neighbours never needs the entire city graph.
    nearby = s.STRtree([s.Point(row[0, :2]) for row in gates.values()])
    for chunk in world['chunks']:
        for road in chunk['streets']:
            line = s.LineString((road['p0'][:2], road['p1'][:2]))
            if len(nearby.query(line, predicate='dwithin', distance=106.)):
                sides = []
                network.emit(sides, road, None)
                yield from sides


def _anchors(strips, gates):
    """Associate a toe with the correct side and deck height of a street."""
    lines = s.STRtree([s.LineString((a.start[1][:2], a.end[1][:2])) for a,_ in strips])
    for gate, path in sorted(gates.items()):
        toe = s.Point(path[0, :2])
        dx,dy = path[1,:2] - path[0,:2]
        options = []
        for i in lines.query(toe, predicate='dwithin', distance=3.75):
            arm = strips[i][0]
            # A walking entrance points away from the road, to its left.
            cosine = (dy*arm.dx - dx*arm.dy)/math.hypot(dx,dy)
            if cosine < .4:
                continue
            edge = lines.geometries[i]
            t = edge.project(toe, normalized=True)
            z = abs(arm.outside(t)[2] - path[0,2])
            if z <= .4:
                options.append((edge.distance(toe)+2*z+1-cosine, int(i), t))
        if options:
            _,i,t = min(options)
            yield gate, i, t


class Pavements:
    """A lane along each half-road. Distinct street levels never share nodes."""

    def __init__(self, world, gates):
        self.strips = list(_strips(world, gates))
        self.by_strip = defaultdict(list)
        for key,i,t in _anchors(self.strips, gates):
            self.by_strip[i].append((key,t))

    def network(self, fraction):
        graph = Graph()
        waiting = {}
        for i,(arm, crossings) in enumerate(self.strips):
            anchors = self.by_strip[i]
            stations = {0., 1., *crossings, *(t for _,t in anchors)}
            nodes = {}
            for t in sorted(stations):
                x = _lane(arm, t, fraction, .135 if t in crossings else 0.)
                node = graph.node(x)
                nodes[t] = node
            for gate,t in anchors:
                graph.gates[gate] = nodes[t]
            points = list(nodes.values())
            for a,b in zip(points, points[1:]):
                graph.join(a,b)
            for t in crossings:
                x = arm.curb(t)
                centre = lerp(arm.a, arm.b, arm.chainage(x)/arm.length)
                key = tuple(round(v, 5) for v in centre)
                if key in waiting:
                    # Leave one kerb, follow the marked road, enter the other.
                    a = waiting.pop(key)
                    graph.join(a, key)
                    graph.join(key, nodes[t])
                    graph.zebra.add(key)
                else:
                    waiting[key] = nodes[t]
        return graph


class Graph:
    def __init__(self):
        self.links = defaultdict(dict)
        self.gates = {}
        self.zebra = set()

    @staticmethod
    def node(x):
        # A common miter may be traversed in either floating-point direction.
        return tuple(round(v, 5) for v in x)

    def join(self, a, b):
        if a != b:
            self.links[a][b] = self.links[b][a] = math.dist(a,b)

    def routes(self, start, ends, limit=192.):
        """Find shortest walks using one marked crossing between adjacent blocks."""
        if start not in self.gates:
            return
        source = self.gates[start]
        targets = defaultdict(list)
        for key in ends:
            if key in self.gates:
                targets[self.gates[key]].append(key)
        # Keep a separate cost per crossing. The geographically closest
        # zebra may have no clear approach past a tree, deck or stall.
        initial = (source, ())
        queue = [(0., initial)]
        costs = {initial: 0.}
        parents = {initial: None}
        while queue and targets:
            cost,state = heappop(queue)
            if cost != costs[state]:
                continue
            pt,centre = state
            if centre and pt in targets:
                road = []
                node = state
                while node is not None:
                    road.append(node[0])
                    node = parents[node]
                for key in targets[pt]:
                    yield cost, key, road[::-1]
            for nxt, span in self.links[pt].items():
                if pt in self.zebra and nxt == parents[state][0]:
                    continue  # A U-turn on the same kerb is not a crossing.
                if nxt in self.zebra and centre:
                    continue
                longer = cost+span
                step = nxt, nxt if nxt in self.zebra else centre
                if longer <= limit and longer < costs.get(step, math.inf):
                    costs[step] = longer
                    parents[step] = state
                    heappush(queue, (longer,step))
