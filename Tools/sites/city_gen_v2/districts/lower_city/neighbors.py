"""Public pavement between neighbouring businesses under the same terrace."""

from __future__ import annotations
from collections import defaultdict
from itertools import pairwise


from . import footpath


def walkways(world, stores):
    faces = defaultdict(list)
    for i, (key, h, v, paths) in enumerate(stores):
        faces[h.span.bid, h.span.edge].append((h.centre, i, h))
    for rows in faces.values():
        for (x, i, h), (y, j, g) in pairwise(sorted(rows)):
            # Do not jump an intervening junction. Stay in the continuous
            # clearance band of the actual measured street frontage.
            if y - x > 25.0 or h.span.axis != g.span.axis:
                continue
            if g.a - h.b > 4.0:
                continue
            a = stores[i][3]["counter"][0]
            b = stores[j][3]["counter"][0]
            lane = footpath.exchange(world, a, b)
            if lane is not None:
                yield i, j, lane


def connected(links, paths):
    """Walk the real measured segments outwards from certified anchor points."""
    served = set(links)
    order = []
    pending = list(paths)
    while pending:
        left = []
        for i, j, lane in pending:
            if i in served or j in served:
                served.update((i, j))
                order.append((i, j, lane))
            else:
                left.append((i, j, lane))
        if len(left) == len(pending):
            break
        pending = left
    return served, order
