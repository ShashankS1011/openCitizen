"""Pick a few spans per alley with intentional gaps between them."""

from __future__ import annotations

from collections import defaultdict
from math import dist, floor

import shapely as s

from ...quarters.wards import unit

# Distance between two bodies in one lane. Close pairs read as a cluster only
# if one hangs a storey higher.
GAP = 6.2
STAGGER = 3.1
MOST = 3
# Above this only washing and lanterns, over a line that hangs lower down.
LOFTY = 8.6
# Two copies of one body must not hang in the same view.
TWIN = 24.0


def _pair(q):
    return min(q.a.address, q.b.address), max(q.a.address, q.b.address)


def allowance(edition):
    """How many spans a block may carry. Busy, worn wards fill up first."""
    mood = edition.mood
    chance = 0.95 + 0.6 * mood.activity + 0.5 * mood.wear - 0.25 * mood.wealth
    n = floor(chance + unit(edition.block, "overhead"))
    return min(MOST, max(1, n + (unit(edition.block, "second lane") < 0.4)))


def _free(q, volumes, others):
    for r, shapes in others:
        d = dist(q.centre, r.centre)
        if q.model == r.model and (q.block == r.block or d < TWIN):
            return False
        if d < STAGGER or (d < GAP and abs(q.z - r.z) < 1.3):
            return False
        for a, lo, hi in volumes:
            for b, u, v in shapes:
                if lo < v + 0.25 and hi > u - 0.25 and s.dwithin(a, b, 0.35):
                    return False
    return True


def choose(rows, editions):
    lots = defaultdict(list)
    for merit, q in rows:
        lots[q.block].append((merit, q))
    accepted = []
    grid = defaultdict(list)
    for bid in sorted(lots):
        room = allowance(editions[bid])
        lanes = defaultdict(int)
        styles = defaultdict(int)
        while room:
            best = None
            for merit, q in lots[bid]:
                if q.z - q.walk[2] > LOFTY and (not lanes or q.style not in ("hem", "loom")):
                    continue
                score = merit - 2.2 * lanes[_pair(q)] - 1.4 * styles[q.style, q.length]
                # Successive lines along one lane step up and down.
                near = [r for r, _ in lots_near(grid, q) if r.block == bid]
                if near and min(abs(q.z - r.z) for r in near) < 0.4:
                    score -= 2.0
                order = score, -q.z, q.centre
                if best is None or order > best[0]:
                    best = order, q
            if best is None:
                break
            q = best[1]
            lots[bid] = [row for row in lots[bid] if row[1] is not q]
            volumes = q.volumes()
            if not _free(q, volumes, lots_near(grid, q)):
                continue
            accepted.append(q)
            lanes[_pair(q)] += 1
            styles[q.style, q.length] += 1
            grid[_cell(q.centre)].append((q, volumes))
            room -= 1
    return sorted(accepted, key=lambda q: (q.block, q.z, q.centre))


def _cell(p):
    return floor(p[0] / 24.0), floor(p[1] / 24.0)


def lots_near(grid, q):
    x, y = _cell(q.centre)
    return [r for i in (-1, 0, 1) for j in (-1, 0, 1) for r in grid.get((x + i, y + j), ())]
