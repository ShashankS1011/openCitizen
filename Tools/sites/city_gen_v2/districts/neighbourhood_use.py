"""Count address uses on the existing signed walking components."""

from collections import Counter
from math import isfinite

from . import habitat


def survey(layout):
    """Summarise a signed candidate without rounding or spatial shortcuts.

    A customer slot attaches to the last point on its group-14 counter
    approach. A group-15 street activity attaches at the first point.
    The graph represents permanent foot routes. A detached tower may
    already have access via other in-game connections.
    """
    graph = layout["walkways"]
    streets = tuple((r[0], r[2]) for r in layout["street_links"])
    base = {i for pair in streets for i in pair}
    if any(a == b for a, b in streets) or len({frozenset(e) for e in streets}) != len(streets):
        raise ValueError("Repeated or self-referential street")
    if not base or set(layout["sections"]) - set(habitat.FIXED) != base:
        raise ValueError("Missing connected district streets")
    walks = layout["walks"]
    nodes = {}

    def walk(route):
        if type(route) is not int or route < 0 or route >= len(walks):
            raise ValueError("Invalid walk number")
        row = walks[route]
        if len(row) < 5 or (len(row) - 2) % 3:
            raise ValueError("Malformed pedestrian walk")
        return row

    def point(line, k):
        n = 2 + 3 * k
        p = tuple(line[n : n + 3])
        if k < 0 or len(p) != 3 or not all(map(isfinite, p)):
            raise ValueError("Invalid walk coordinate")
        return p

    for route, *indices in graph["points"]:
        line = walk(route)
        for k in indices:
            p = point(line, k)
            if p in nodes:
                raise ValueError("Duplicate walk coordinate")
            nodes[p] = len(nodes)
    links = [[] for _ in nodes]
    for u, v in zip(graph["edges"][::2], graph["edges"][1::2], strict=True):
        if not 0 <= u < v < len(nodes):
            raise ValueError("Invalid walking link")
        links[u].append(v)
        links[v].append(u)

    def address(position):
        if position not in nodes:
            raise ValueError("Missing exact signed walk endpoint")
        return nodes[position]

    roots = set()
    for a, _, b, _, r in layout["street_links"]:
        row = walk(r)
        if row[:2] != [a, 18]:
            raise ValueError("Mismatched published street")
        roots.update((address(point(row, 0)), address(tuple(row[-3:]))))
    reached = set()
    stack = [min(roots)]
    while stack:
        i = stack.pop()
        if i not in reached:
            reached.add(i)
            stack.extend(links[i])
    if roots - reached:
        raise ValueError("Starting streets are disconnected")
    detached = Counter()
    quiet = set(base)
    for place in layout["activity"]["places"]:
        i = place["block"]
        row = walk(place["walk"])
        if row[0] != i or row[1] not in (14, 15):
            raise ValueError("Mismatched appointment")
        k = address(point(row, 0) if row[1] == 15 else tuple(row[-3:]))
        if k not in reached:
            if i in base:
                raise ValueError("Unreachable existing appointment")
            detached[i] += 1
        elif place["kind"] in (
            "bench",
            "perch",
            "coffee",
            "supper",
            "shrine",
            "sculpture",
            "tea",
            "produce",
        ):
            quiet.discard(i)
    return base, streets, detached, quiet
