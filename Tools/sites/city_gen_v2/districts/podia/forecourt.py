"""Give retained high-rises a street address before building the surrounding wings."""
from __future__ import annotations

from dataclasses import replace
from math import dist, hypot

import shapely as s

from .. import casings
from ..promenade import Lane, Pathways
from . import leases, survey


def lobbies(d):
    for row in casings.plots().get(d.site.bid, ()):
        if row.key in survey.HOSTS and row.row not in d.parcel.removed:
            yield leases.Lobby(row.row, d.site.bid, row.key, d.site.district, row.pose)


def mouths(host, district):
    """First usable walking strip on each bearing of the public cross.

    The inner walk and outside terrace are different meshes. Start a little
    way into the parcel's safe region, leaving room to fit the grade to the
    precise threshold at export. Never jump a detached strip of pavement.
    """
    street = district.lanes
    scale = getattr(host, "scale", 1.)
    for idx, point in enumerate(host.portals()):
        x, y = point[0]*scale, point[1]*scale
        radius = hypot(x, y)
        ray = host.axis.line(x, y, x+x*10./radius, y+y*10./radius)
        axis = district.site.axis.local_geometry(ray)
        intervals = []
        for part in s.get_parts(axis.intersection(street.region)):
            if part.length < .83:
                continue
            a, b = sorted(axis.project(s.Point(p)) for p in (part.coords[0], part.coords[-1]))
            if a < 6.2:
                intervals.append((a, b))
        if intervals:
            a, b = min(intervals)
            p = axis.interpolate(a+min(1.26, (b-a)*.55))
            yield idx, tuple(p.coords[0])


def _picks(lobby, entrances, graph, trunks):
    """Select two independent approaches where the land allows it."""
    routes = []
    for name, side in entrances:
        for end in trunks:
            if dist(graph.goal[name], graph.goal[end]) < .08:
                continue
            cost = graph.distance(name, end)
            routes.append((cost, name, side, end))
    if not routes:
        return
    first = min(routes)
    yield first
    options = [(d, name, i, end) for d, name, i, end in routes if i != first[2]
               and d <= max(48., first[0]+18.)
               and dist(graph.goal[first[3]], graph.goal[end]) > 10.]
    if options:
        # When costs are close prefer a walk all the way through the tower.
        yield min(options, key=lambda q: (q[0] - 9.*(q[2]//2 == first[2]//2), q))


def reserve(district):
    proposals = []
    points = {}
    street = district.lanes
    for host in lobbies(district):
        entrances = []
        for i, a in mouths(host, district):
            key = f"tower{host.address}.{i}"
            entrances.append((key, i))
            points[key] = a
        if entrances:
            proposals.append((host, entrances))
    if not proposals:
        return district
    goals = dict(street.goals)
    trunks = sorted(k for k in goals if k == 'square' or k in street.gates
                    or k.startswith('street'))
    graph = Pathways(street.region, {**goals, **points})
    links = list(street.links)
    for host, entrances in proposals:
        for _, name, side, end in _picks(host, entrances, graph, trunks):
            path = graph.route(name, end)
            if len(path) < 2:
                raise ValueError(f"Collapsed arrival at tower {host.address}")
            width = min(4.48, district.form.width*.54+1.28)
            goals[name] = points[name]
            links.append(Lane(name, end, path, width, 'lane'))
    fitted = replace(street, goals=goals, links=links)
    fitted.verify([])
    return replace(district, lanes=fitted)

