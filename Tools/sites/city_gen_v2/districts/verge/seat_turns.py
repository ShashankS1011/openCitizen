"""Look round a corner on the real garden walks before shelving a blocked seat."""

from __future__ import annotations

import heapq
from math import ceil, dist

import numpy as np

from ...urban_blocks.verify.layout import Walk
from .. import aisle_clearance as ac
from .. import walkways
from .seat_links import Link


def knots(job):
    """Stay on the surveyed or sloping canopies, returns and verge approaches."""
    for row in job["walks"]:
        if row[1] != 17:
            continue
        path = np.asarray(walkways._points(row))
        for a, b in zip(path, path[1:]):
            n = ceil(dist(a, b) / 2.5)
            for p in np.linspace(a, b, n + 1):
                yield tuple(np.round(p, 5))


class Turns:
    """Bounded search via the planted walks, measuring every turn before use.

    Only the street itself or an independently reached promenade can be a
    goal. Finding a second bench on an otherwise isolated terrace is not a
    connection. Unexamined edges are proposals, not published navigation.
    """

    def __init__(self, survey, graph, job, pending, success):
        starts = [tuple(f.centre) for f in pending]
        candidates = dict.fromkeys([*starts, *success, *knots(job)])
        nearby = (k for k in candidates if any(dist(k, o) <= 32.0 for o in starts))
        self.ids = {k: i for i, k in enumerate(nearby)}
        self.points = np.array(list(self.ids))
        self.edges = [[] for _ in self.points]
        queries = []
        for i, a in enumerate(self.points):
            close = np.linalg.norm(self.points[:i] - a, axis=1)
            for j in np.flatnonzero(
                (close >= 0.10) & (close <= 8.0) & (np.abs(self.points[:i, 2] - a[2]) < 0.055)
            ):
                b = self.points[j]
                path = np.array([a, b])
                if not graph.inside(path):
                    continue
                self.edges[i].append((close[j], int(j), None))
                self.edges[j].append((close[j], i, None))
                queries.append(Walk(0, 15, path, None))
            contact = success.get(tuple(a))
            if contact is not None:
                self.edges[i].append((0.0, -1, Link(contact, 0, False, a[None])))
                continue
            options = sorted(graph.project(a, 13.0), key=lambda r: dist(*r.path))
            for q in options[:6]:
                if not graph.inside(q.path):
                    continue
                self.edges[i].append((dist(*q.path), -1, q))
                queries.append(Walk(0, 15, q.path, None))
        self.scene = survey.district.scene(queries) if queries else None
        self.survey = survey
        self.issues = {}

    def clear(self, points):
        key = tuple(map(tuple, points))
        if key not in self.issues:
            self.issues[key] = ac.assess(
                self.scene, self.survey.fixtures, self.survey.occupants, (None, -1), points
            )
        return self.issues[key]

    def connect(self, front, reasons):
        start = self.ids[tuple(front.centre)]
        visits = set()
        candidates = [(0.0, start, (), -1)]
        # Include a small bend cost. Never spend dozens of turns skirting a building.
        while candidates:
            cost, i, prior, ticket = heapq.heappop(candidates)
            if i in visits or cost > 36.0:
                continue
            if i < 0:
                link = self.edges[prior[-1]][ticket][2]
                path = np.vstack([self.points[list(prior[:-1])], link.path])
                if len(path) < 2:
                    continue
                reason = ac.assess(
                    self.scene, self.survey.fixtures, self.survey.occupants, (front.uid, -1), path
                )
                if not reason:
                    return Link(link.route, link.segment, link.split, path)
                reasons.add(reason)
                continue
            if prior:
                reason = self.clear(self.points[[prior[-1], i]])
                if reason:
                    reasons.add(reason)
                    continue
            visits.add(i)
            for k, (d, j, _) in enumerate(self.edges[i]):
                if j not in visits:
                    heapq.heappush(candidates, (cost + d + 0.36, j, (*prior, i), k))
        return None
