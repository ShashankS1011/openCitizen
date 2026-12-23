"""Select work by street distance. All geometry still comes from the survey."""
from __future__ import annotations

import heapq
import math

from . import fabric, habitat
from ..quarters import beacons


# The current production limits are addresses. A limit does not choose a
# building, court, shop, floor count, route or fixture for any of these lots.
HARBOR = (*range(398,402), *range(416,424), *range(434,438))
CENTRAL_STREET = (38,39,676)
EAST_QUAYS = (111,112,908,909,912,922)
PRODUCTION = (*HARBOR, *CENTRAL_STREET, *EAST_QUAYS)
RINGS = ((701,2),)


def neighbors(rows, minimum=0.):
    """Both sides of a real frontage, including offset lots across a corner."""
    links = {k:set() for k in rows}
    for k, row in rows.items():
        for j, _, length in row['adjacent']:
            if j in rows and j != k and length >= minimum:
                links[k].add(j)
                links[j].add(k)
    return links


def corridor(rows, links, origins, targets):
    """Least-cost frontage chain. Prefer even grades and smaller infill lots."""
    destinations = set(targets)
    heap = [(0., (bid,)) for bid in origins if bid in links]
    heapq.heapify(heap)
    seen = set()
    while heap:
        cost, path = heapq.heappop(heap)
        i = path[-1]
        if i in seen:
            continue
        if i in destinations:
            return path
        seen.add(i)
        a = rows[i]
        for j in links[i] - seen:
            b = rows[j]
            length = math.dist(a["centre"], b["centre"])
            penalty = min(85., b["area"]/150.) + 4.*abs(b["z"]-a["z"])
            heapq.heappush(heap, (cost + (length + penalty), (*path,j)))
    raise ValueError(f"No ordinary blocks connect to {sorted(destinations)}")


def extend(rows, allowed, chosen):
    """Grow continuous streets from the port to the starport and across town.

    The quays on opposite banks don't share a frontage. The later crossing
    pass must join them via the real river bridge. Keep the three original
    groups fixed while searching, so adding a new branch can't reroute others.
    """
    districts = {bid: group for group in components(rows, chosen) for bid in group}
    port, central, east = (districts[bid] for bid in (398, 38, 112))
    links = neighbors({i: rows[i] for i in allowed})
    trips = ((port, central), (central, (87,)),
             (east, (114,)), (east, (945,)), (east, (973,)),
             ((690,), (693,)), ((690,), (641,)), ((691,), (646,)))
    result = set(chosen)
    for start, end in trips:
        result.update(corridor(rows, links, start, end))
    # Extend the public street towards actual station aprons and pier
    # ends. Price every trip against the same backbone so one district
    # cannot steal a later connection by changing the order of the survey.
    return arrivals(rows, links, result)


def arrivals(rows, links, backbone):
    """Walk out to the rail and waterfront, then close the hillside loop."""
    chosen = set(backbone)
    for target in (506, 673, 578, 696, 1211, 109, 585):
        chosen.update(corridor(rows, links, backbone, (target,)))
    # Make Spice Pier reachable via the station rather than the nearer
    # stretch of vacant sidewalk. Keep the second hillside approach to
    # avoid backtracking all the way through the market.
    for start, end in ((673, 34), (645, 693)):
        chosen.update(corridor(rows, links, (start,), (end,)))
    # The nearest public frontages of Central, Starport East, both
    # Foundry stops, the north river bank and the two upper stations.
    # Branch independently so an earlier arm does not divert a later one.
    trunk = frozenset(chosen)
    for target in (782, 990, 906, 951, 96, 792, 764):
        chosen.update(corridor(rows, links, trunk, (target,)))
    return chosen


def select(rows, lots=None, rings=RINGS, *, compact=False):
    """Expand through shared frontages, preserving protected landmarks."""
    briefs, _ = fabric.compose(rows.values())
    reserved = set(habitat.FIXED) | set(beacons.TARGETS)
    allowed = {bid for bid, brief in briefs.items() if brief['form'] != 'edge'} - reserved
    chosen = set(PRODUCTION if lots is None else lots)
    if bad := chosen - allowed:
        raise ValueError(f'Unknown, protected or non-buildable lots {sorted(bad)}')
    links = neighbors(rows, 20.)
    for center, radius in rings:
        if center not in rows or radius < 0:
            raise ValueError(f'Invalid street search {center}/{radius}')
        found = {center}
        edge = {center}
        for _ in range(radius):
            edge = {j for i in edge for j in links[i] if j in allowed} - found
            if not edge:
                break
            found.update(edge)
        chosen.update(found & allowed)
    if not chosen:
        raise ValueError('The street search did not reach an ordinary lot')
    if lots is None and not compact:
        chosen = extend(rows, allowed, chosen)
    return tuple(sorted(chosen))


def components(rows, bids):
    """Ensure each disconnected district gets its own streets and cameras."""
    links = neighbors({k:rows[k] for k in bids})
    remaining = set(links)
    groups = []
    while remaining:
        adjacent = {min(remaining)}
        seen = set()
        while adjacent:
            i = adjacent.pop()
            seen.add(i)
            adjacent.update(links[i] - seen)
        groups.append(tuple(sorted(seen)))
        remaining.difference_update(seen)
    return sorted(groups, key=lambda g: (-len(g), g))
