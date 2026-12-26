"""Compare gate detours on the actual provisional street network in three dimensions.

This is only an aid for choosing what to survey. The final pedestrian graph
still comes from walkways.build with the complete collision and door report.
Use the same declared contacts and XYZ knots for public streets and ground
approaches. Do not count rise on a ramp as horizontal travel or join a corner
to a nearby path by proximity. A subsequent tower or gallery refit may shorten
the published distance, so comparisons here are always stage-local.
"""

from __future__ import annotations

from collections import defaultdict
from heapq import heappush, heappop
from itertools import pairwise, combinations
import math
import numpy as np

from . import walkways


def _join(graph, a, b, distance):
    if a != b and graph[a].get(b, math.inf) > distance:
        graph[a][b] = graph[b][a] = distance


def _routes(job, height):
    paths = {}
    branches = set()
    streets = {}
    for i, (walk, label) in enumerate(zip(job["walks"], job["labels"], strict=True)):
        group = walk[1]
        if group not in (14, 15, 18):
            continue
        points = paths[i] = walkways._points(walk)
        if group == 18 and not label.startswith("berth "):
            continue
        if group == 14 and any(abs(p[2] - height) >= 0.5 for p in points):
            continue
        streets[i] = points
        if group == 15 and not label.startswith(("entrance ", "existing ")):
            branches.add(i)
    if streets:
        start = next(iter(streets.values()))[0]
        from .passages import contacts
        joins = (*job.get("seat_links", ()), *contacts(job))
        splits = walkways._junctions(streets, branches, start, joins)
        for target, i, spur in reversed(splits):
            paths[target].insert(i + 1, paths[spur][-1])
    yield from paths.values()


def _reduce(graph, gates):
    """Eliminate leaves, turns and T-junctions with exact sums of the original distances.

    These temporary costs are used only for ranking. No simplified segment
    is ever written to a walk or passed to the collision checker.
    """
    todo = list(graph)
    while todo:
        key = todo.pop()
        if key in gates or key not in graph or len(graph[key]) > 3:
            continue
        near = graph.pop(key)
        for p in near:
            del graph[p][key]
            todo.append(p)
        for a, b in combinations(near, 2):
            _join(graph, a, b, near[a] + near[b])


class Streets:
    def __init__(self, jobs, plans, gates):
        heights = {p["bid"]: p["z"] for p in plans}
        nodes = {}
        graph = defaultdict(dict)
        for job in jobs:
            for route in _routes(job, heights[job["bid"]]):
                for a, b in pairwise(route):
                    _join(
                        graph,
                        nodes.setdefault(a, len(nodes)),
                        nodes.setdefault(b, len(nodes)),
                        math.dist(a, b),
                    )
        self.nodes = {key: nodes[tuple(path[0])] for key, path in gates.items()}
        _reduce(graph, set(self.nodes.values()))
        self.graph = graph

    def measure(self, first, targets=()):
        start = self.nodes[first]
        goals = {self.nodes[g] for g in targets}
        todo = [(0.0, start)]
        costs = {start: 0.0}
        while todo:
            distance, p = heappop(todo)
            if costs[p] != distance:
                continue
            if p in goals:
                goals.remove(p)
                if not goals:
                    break
            for q, cost in self.graph[p].items():
                value = distance + cost
                if value < costs.get(q, math.inf):
                    costs[q] = value
                    heappush(todo, (value, q))
        return costs

    def connect(self, first, last, metres):
        _join(self.graph, self.nodes[first], self.nodes[last], metres)


class Origins:
    """An even spread of representative starting gates by walking distance."""

    def __init__(self, streets, count=24):
        keys = sorted(streets.nodes)
        self.index = {key: i for i, key in enumerate(keys)}
        nearest = np.full(len(keys), np.inf)
        origins = []
        rows = []
        for _ in range(min(count, len(keys))):
            pos = int(np.argmax(nearest))
            if nearest[pos] <= 0.001:
                break
            origins.append(pos)
            costs = streets.measure(keys[pos])
            row = np.array([costs.get(streets.nodes[key], math.inf) for key in keys])
            rows.append(row)
            nearest = np.minimum(nearest, row)
        self.origins = origins
        self.distance = np.asarray(rows)
        self.base = self.distance[:, self.origins]

    def rank(self, first, last, old, new):
        """Local saving plus mean trip saving from each origin, per metre of new walk."""
        base = self.base
        via = self.distance[:, self.index[first], None] + new + self.distance[None, :, self.index[last]]
        saving = np.maximum(0.0, np.where(np.isfinite(base), base, 0.0) - via)
        return (old - new + 2 * float(saving.sum()) / max(1, len(base) - 1)) / new
