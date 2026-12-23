"""Bake the collision-tested walks into adjacency for the existing site navigator.

A node references an existing point in a signed route. Build the intersections
here so the engine doesn't need to infer connections from proximity, duplicate
the coordinates, or scan the whole city for every resident.
"""
from __future__ import annotations

from collections import defaultdict
from itertools import pairwise

from . import visits, walkways


def graph(layout, index):
    if index['version'] != 1:
        raise ValueError("Unknown pedestrian route index")
    nodes, order, numbered = {}, [], {}
    galleries = index.get('galleries',())
    for route in sorted([*index['paths'],*galleries]):
        raw = layout['walks'][route]
        if route in numbered or raw[1] not in ((14,16) if route in galleries else (14,15,18)):
            raise ValueError(f"Invalid street walk {route}")
        points, added = [], []
        for knot, point in enumerate(walkways._points(raw)):
            if point not in nodes:
                nodes[point] = len(nodes)
                added.append(knot)
            points.append(nodes[point])
        if added:
            order.append([route, *added])
        numbered[route] = points

    branches = defaultdict(list)
    for route, step, spur in index['splits']:
        if not 0 <= step < len(numbered[route])-1:
            raise ValueError("Invalid junction index")
        branches[route, step].append(numbered[spur][-1])

    edges = set()
    for route, path in numbered.items():
        for step, (a, b) in enumerate(pairwise(path)):
            branch = branches.get((route, step), ())
            for i, j in pairwise((a, *branch, b)):
                if i != j:
                    edges.add((min(i, j), max(i, j)))
    starts = index['gates']+index['retained']
    # A surveyed stair can be reached through another signed gate. Only
    # explicit street contacts may ask BuildNav for a dynamic join.
    if 'live_portals' in index:
        allowed = set(starts)
        starts = index['live_portals']
        if any(type(i) is not int or i not in allowed for i in starts):
            raise ValueError("Unknown live street entrance")
    portals = sorted({numbered[i][0] for i in starts})
    doors = sorted({numbered[i][-1] for i in index['doors']})
    upper = sorted({numbered[i][j] for i,j in index.get('upper',())})
    if len(upper) != len(index.get('upper',())) or set(upper).intersection(doors):
        raise ValueError("Two different entrances resolved to the same upper stop")
    market = {numbered[i][-1] for i in index.get('market', ())}
    # Like other branches, a café walk runs from the destination back
    # to the through route. Stop beside the table, not in the main flow.
    market.update(numbered[i][0] for i in index.get('stops', ()))

    # No isolated shopping galleries. Every walking component must have
    # contact with at least one measured gate back to the parent city.
    links = [[] for _ in nodes]
    for i, j in edges:
        links[i].append(j)
        links[j].append(i)
    pending = list(portals) if 'live_portals' in index else [numbered[i][0] for i in index['gates']]
    reached = set(pending)
    while pending:
        for j in links[pending.pop()]:
            if j not in reached:
                reached.add(j)
                pending.append(j)
    if not nodes or len(reached) != len(nodes) or not all(links):
        raise ValueError("A street graph is disconnected from the city")
    return dict(version=1, points=order, edges=[k for edge in sorted(edges) for k in edge],
                portals=portals, doors=doors, upper=upper, market=sorted(market),
                trips=visits.trips(list(nodes),edges,doors+upper,market))
