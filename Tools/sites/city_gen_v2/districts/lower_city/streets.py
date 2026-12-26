"""Bind a lower shop to a real stop at its *lower* elevation.

The upper block's graph may sit several metres above a shop with the same
address. Fit existing city contacts or numbered pavement knots. Never
invent a link by snapping to a nearby shop, by lot ID or through a wall.
"""

from __future__ import annotations
from collections import Counter
import json
import numpy as np
import shapely as s

from ...quarters import survey
from .. import crossings as street
from ..legacy_links import frontage, live, verify
from ..legacy_links.openings import Route


def pavement(data, stores, *, reach=221.0):
    """Public anchors are distinct from unnumbered intermediate grade samples."""
    doors = {
        (h.span.bid, i): paths["counter"][:2]
        for i, (key, h, v, paths) in enumerate(stores)
    }
    toes = np.array([p[0, :2] for p in doors.values()])
    city = json.loads(survey.GEOMETRY.read_bytes())
    strips = street.Pavements(city, doors).strips
    old = frontage._sidewalk_nodes(
        sorted(live.old_nodes(data)), -2, strips, toes, reach + 4.0
    )
    new = frontage._sidewalk_nodes(
        sorted(live.quarter_nodes(data)), -3, strips, toes, reach + 4.0
    )
    anchors = {**old, **new}
    gates = {**doors, **anchors}
    plan = street.Pavements(city, gates)
    graph = plan.network(0.49)
    lanes = (
        street._Pavement(plan, 0.19, outside=0.66),
        s.STRtree([]),
        street._Decks(city),
        {},
    )
    for key in doors:
        options = frontage._choices(graph, [key], set(anchors), reach)
        best = sorted(
            frontage._candidates(options, gates),
            key=lambda row: (row[0] + 10 * (row[2][0] == -2) + 8 * len(row[3]), row),
        )
        yield key[1], gates, lanes, best


def valid(world, path):
    if path is None:
        return False
    return bool(
        verify.approved(world, [Route("street", -1, path)], Counter(), Counter())
    ) and bool(
        verify.approved(world, [Route("street", -1, path[::-1])], Counter(), Counter())
    )


def plan(world, data, stores, *, attempts=4, trace=None):
    result = {}
    for i, gates, lanes, options in pavement(data, stores):
        for order, item in enumerate(options[:attempts]):
            row = frontage._contact(world, gates, lanes, item)
            if row is None:
                continue
            path = np.asarray(row["points"])
            if valid(world, path):
                result[i] = (path, row["b"][0] == -2)
                break
        if trace:
            trace(i, options, result.get(i))
    return result
