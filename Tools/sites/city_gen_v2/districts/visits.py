"""Short visits between nearby counters on the measured pedestrian graph.

These reference only existing vertices. In particular the endpoints of a
shopping walk on opposite sides of a street must keep *all* the entrance
landings and kerbs on the way to their signed crossing.
"""
from __future__ import annotations

from heapq import heappop, heappush
from math import dist


def candidates(start, targets, points, adjacent):
    frontier = [(0., start)]
    cost, parent = {start: 0.}, {}
    while frontier:
        at, i = heappop(frontier)
        if at > cost[i]:
            continue
        if i != start and i in targets:
            direct = dist(points[i], points[start])
            if at >= 12. and direct > max(6., .33 * at):
                route, end = [i], i
                while end != start:
                    end = parent[end]
                    route.append(end)
                yield at, route[::-1]
        for j, step in adjacent[i]:
            total = at + step
            if total < cost.get(j, 84.):
                parent[j], cost[j] = i, total
                heappush(frontier, (total, j))


def trips(points, edges, doors, market):
    """Balance local journeys and cross-street visits without a quadratic table."""
    targets = set(doors) | set(market)
    if len(targets) < 2:
        return []
    links = [[] for _ in points]
    for i, j in sorted(edges):
        a, b = points[i], points[j]
        length = dist(a, b)
        # Refuse steep transitions, gaps or an accidental vertical weld.
        if abs(a[2]-b[2]) > max(.17, .24*length):
            continue
        links[i].append((j,length))
        links[j].append((i,length))

    selected, degree = {}, [0]*len(points)
    for i in sorted(targets, key=lambda n:(n not in market,n)):
        ranked = []
        for length, path in candidates(i,targets,points,links):
            j = path[-1]
            if (min(i,j),max(i,j)) in selected:
                continue
            # Prefer a useful walk to the next frontage and a second,
            # less direct alternative. Give public market stands first pick.
            score = abs(length-34.) + 6.*degree[j] - 4.*(j in market)
            ranked.append((score,j,path))
        for _,j,path in sorted(ranked):
            if degree[i]>=2:
                break
            if degree[j]>=4:
                continue
            key = min(i,j),max(i,j)
            selected[key] = path if i<j else path[::-1]
            degree[i]+=1
            degree[j]+=1
    return [selected[key] for key in sorted(selected)]
