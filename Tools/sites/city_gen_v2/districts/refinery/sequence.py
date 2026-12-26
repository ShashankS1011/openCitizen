"""Distribute the small foundry kit over the extant industrial streets.

Solve the repetition problem in plan before choosing heights. The first
pass matches distant addresses into production lines. The next puts short
and tall units beside one another, keeping adjacent sight lines varied.
"""

from __future__ import annotations

from functools import lru_cache
from itertools import combinations, permutations
import math


def lines(sites, count):
    """Pair the second use of each assembly with its most distant partner.
    Optimise the shortest repeat before the second-shortest and so on.
    """
    n = len(sites)
    doubles = n - count
    if doubles <= 0:
        return tuple((s,) for s in sites)
    if doubles > count:
        raise ValueError("Process the foundry in banks of at most two lines per top")

    @lru_cache(None)
    def solve(ids, pairs):
        if not pairs:
            return (), tuple((i,) for i in ids)
        i, *tail = ids
        options = []
        if len(ids) > 2 * pairs:
            score, group = solve(tuple(tail), pairs)
            options.append((score, ((i,),) + group))
        for j in tail:
            d = math.dist(sites[i][2][:2], sites[j][2][:2])
            if sites[i][1] == sites[j][1]:
                d -= 10000.0
            rest = tuple(k for k in tail if k != j)
            score, group = solve(rest, pairs - 1)
            options.append((tuple(sorted((*score, d))), ((i, j),) + group))
        return max(options)

    groups = solve(tuple(range(n)), doubles)[1]
    return tuple(tuple(sites[i] for i in group) for group in groups)


def schedule(stations, heights):
    """Order within each industrial district is independent of input order."""
    sites = sorted(stations)
    count = len(heights)
    if not count:
        raise ValueError("No furnace designs")
    order = {}
    for start in range(0, len(sites), 2 * count):
        groups = lines(sites[start : start + 2 * count], count)
        weights = {}
        for i, j in combinations(range(len(groups)), 2):
            weights[i, j] = sum(
                1.0 / max(1.0, math.dist(a[2][:2], b[2][:2])) ** 2.0
                for a in groups[i]
                for b in groups[j]
            )

        def score(ids):
            # Long unbroken runs at a shared height flatten the silhouette.
            # Saturate the benefit of tall contrasts in the nearest cluster.
            return sum(
                w * math.log1p(abs(heights[ids[i]] - heights[ids[j]]))
                for (i, j), w in weights.items()
            )

        result = max(permutations(sorted(heights), len(groups)), key=score)
        for group, key in zip(groups, result, strict=True):
            for i, bid, pose in group:
                if i in order:
                    raise ValueError("Duplicate address")
                order[i] = key
    return order
