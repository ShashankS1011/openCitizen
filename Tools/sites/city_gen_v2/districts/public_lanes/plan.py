"""Walk ordered pairs of dropped kerbs on the as-built half-road network."""

from collections import defaultdict
from heapq import heappop, heappush
from itertools import pairwise
import math

import numpy as np
import shapely as s

from ...quarters import survey
from .. import crossings_graph as cg
from ..legacy_links import frontage


def knots(layout):
    """Only signed, numbered vertices can carry a municipal connection."""
    for route, *keys in layout['walkways']['points']:
        row = layout['walks'][route]
        for key in keys:
            yield route, key, tuple(row[2+key*3:5+key*3])


def _leg(network, start, stop):
    """The shortest sidewalk chain, excluding any unapproved road crossing."""
    cost, parent = {start: 0.}, {}
    todo = [(0., start)]
    while todo:
        d, p = heappop(todo)
        if d != cost[p]:
            continue
        if p == stop:
            result = [p]
            while p in parent:
                p = parent[p]
                result.append(p)
            return result[::-1]
        for step, span in network.links[p].items():
            if step != stop and step in network.zebra:
                continue
            via = d + span
            if via < cost.get(step, math.inf):
                parent[step], cost[step] = p, via
                heappush(todo, (via, step))
    raise ValueError(('Missing municipal pavement', start, stop))


class Roads(cg.Pavements):
    def __init__(self, city, contacts, options):
        network = cg._Streets(city['chunks'], district_bridges=True)
        self.strips = []
        for road in survey.chunks(city, 'streets'):
            network.emit(self.strips, road, None)
        self.cuts = s.STRtree([s.Polygon(row['ring']) for row in survey.chunks(city, 'station_cuts')])
        # The full public set contributes stations along each arm. Membership
        # is exact XYZ. A nearby portal never substitutes for a lost one.
        keys = list(dict.fromkeys(options))
        candidates = frontage._sidewalk_nodes(keys, -2, self.strips, np.asarray(contacts)[:, :2], math.inf)
        self.gates = {keys[i]: anchor for (_, i), anchor in candidates.items()}
        self.by_strip = defaultdict(list)
        for key, index, t in cg._anchors(self.strips, self.gates):
            self.by_strip[index].append((key, t))
        self.graph = self.network(.49)

    def itinerary(self, course):
        graph = self.graph
        if any(p not in graph.gates for p in (course.origin, course.destination)):
            raise ValueError(('No matching surveyed side and height', course))
        stations = list(course.marks)
        if any(p not in graph.zebra or len(graph.links[p]) != 2 or
               len(self.cuts.query(s.Point(p[:2]), predicate='intersects')) for p in stations):
            raise ValueError(('Missing paired road markings', course))
        for i, guide in course.guide:
            if guide not in graph.links or guide in graph.zebra:
                raise ValueError(('Changed municipal corner', guide))
            stations.insert(i, guide)
        first = graph.gates[course.origin]
        sequence = [first, *stations, graph.gates[course.destination]]
        line = [first]
        for a, b in pairwise(sequence):
            line.extend(_leg(graph, a, b)[1:])
        if len(set(line)) != len(line) or tuple(p for p in line if p in graph.zebra) != course.marks:
            raise ValueError(('Backtracking along municipal strip', course))
        return line
