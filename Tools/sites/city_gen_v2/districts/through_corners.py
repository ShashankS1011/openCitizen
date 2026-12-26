"""Find a continuous route around an obstructed junction on its other marked sides.

Each state retains the sequence of paired kerbs crossed to reach it. A lamp
or tree may close one whole side of a junction, even when it is the shortest
path. The longer way still has to fit inside the painted strips, over real
floors, outside active service turns and clear of occupied player positions.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from heapq import heappop, heappush
import math
from types import SimpleNamespace

import numpy as np
import shapely as s

from ..quarters import survey
from ..urban_blocks.verify.replay import RADIUS
from . import crossings_traffic, fixture_refits, through_streets as through
from .legacy_links.geometry import Occupancy


@dataclass
class Path:
    first: tuple
    last: tuple
    line: list
    marks: tuple
    length: float


def alternatives(network, gates, first, targets, *, limit=320.0, maximum=3):
    """Yield the shortest route per destination and ordered sequence of drops."""
    if first not in network.gates or not targets:
        return
    start = network.gates[first]
    root = start, ()
    distance = math.dist(gates[first][0], start)
    costs = {root: distance}
    previous = {root: None}
    todo = [(distance, root)]
    while todo:
        distance, state = heappop(todo)
        if distance != costs[state]:
            continue
        point, marks = state
        if point in targets and marks:
            line = []
            current = state
            while current is not None:
                line.append(current[0])
                current = previous[current]
            line.reverse()
            for last in targets[point]:
                length = distance + math.dist(point, gates[last][0])
                if length <= limit:
                    yield Path(first, last, line, marks, length)
        for step, span in network.links[point].items():
            onward = distance + span
            if onward > limit:
                continue
            if point in network.zebra and previous[state] is not None and step == previous[state][0]:
                continue
            visited = marks
            if step in network.zebra:
                if len(marks) >= maximum or step in marks:
                    continue
                visited = (*marks, step)
            candidate = step, visited
            if onward < costs.get(candidate, math.inf):
                costs[candidate] = onward
                previous[candidate] = state
                heappush(todo, (onward, candidate))


class Corners:
    def __init__(self, layout, plan, gates, district, people, services):
        self.gates = gates
        self.tree = s.STRtree([s.LineString(p[:, :2]) for p in gates.values()])
        self.strips = plan.strips
        self.index = s.STRtree([s.LineString([a.start[0], a.end[0]]) for a, _ in self.strips])
        self.lane = through.street._Pavement(plan, 0.32)
        self.decks = through.street._Decks(layout)
        self.bridges = {
            (tuple(r[k]), tuple(r[j]))
            for r in survey.chunks(layout, "streets")
            if r["is_bridge"]
            for k, j in (("p0", "p1"), ("p1", "p0"))
        }
        self.district = district
        self.world = SimpleNamespace(occupants=people, district=district)
        self.cache = {}
        self.routes = []
        for service in services:
            samples = np.asarray(service["samples"])[:, :5]
            self.routes.append(np.vstack((samples, samples[0])))
        self.active = s.STRtree([s.LineString(poses[:, :2]) for poses in self.routes])
        self.swept = {}

    def _busy(self, line):
        """Include vehicle overhangs on corners and the last turn back to the start."""
        for i in sorted(self.active.query(line, predicate="dwithin", distance=5.0)):
            if i not in self.swept:
                poses = self.routes[i]
                self.swept[i] = crossings_traffic._sweep(poses[:, :2], poses[:, 3:5])
            if self.swept[i].dwithin(line, RADIUS):
                return True
        return False

    def fit(self, path):
        if any(self.decks.blocked(s.Point(m[:2])) for m in path.marks):
            return None
        route = through.street._Route(
            path.first,
            path.last,
            path.line,
            self.gates,
            self.tree,
            self.district,
            self.cache,
            self.decks,
        )
        local = sorted(self.index.query(route.near))
        plan = SimpleNamespace(strips=[self.strips[i] for i in local])
        try:
            pts = through._fit(self.world, plan, route, path.line, path.marks, self.bridges, self.lane)
        except through.Blocked:
            return None
        middle = pts[len(route.a) - 1 : len(pts) - len(route.b) + 1]
        if self._busy(s.LineString(middle)):
            return None
        distance = float(np.linalg.norm(np.diff(middle, axis=0), axis=1).sum())
        return (
            through.street._record(
                path.first, path.last, path.marks[0], pts, 0.0, 0.0, centres=list(path.marks)
            ),
            distance,
        )

    def detour(self, network, a, b):
        """Try shorter walks first. Stop at the first supported alternative."""
        ends = defaultdict(list)
        for key, p in sorted(network.gates.items()):
            if key[0] == b:
                ends[p].append(key)
        choices = [
            q
            for k in sorted(network.gates)
            if k[0] == a
            for q in alternatives(network, self.gates, k, ends)
        ]
        for choice in sorted(choices, key=lambda q: (q.length, q.first, q.last, q.marks)):
            result = self.fit(choice)
            if result is not None and result[1] <= 320.0:
                return result[0]
        return None


def obstacles(district, data, jobs):
    active = [p for j in jobs for p in j.get("activity", ())]
    return Occupancy(district.assets.city(), dict(data, activity=dict(places=active)))


def survey_corners(layout, plan, gates, district, jobs, removed, folders):
    changes = fixture_refits.records((j["bid"] for j in jobs), folders=folders)
    data = dict(renewal=dict(rows=[[i] for i in sorted(removed)]), fixture_refits=changes)
    people = obstacles(district, data, jobs)
    return Corners(layout, plan, gates, district, people, survey.load("streets")["lanes"])
