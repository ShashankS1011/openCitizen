"""Additional fixtures on empty sidewalks of the ordinary Meridian blocks."""

from __future__ import annotations

import json
import re

from ...quarters import survey
from . import measure, network, spacing, uses, boulevard
from .stock import Stock


def select(layout, *, folders=(), bids=None, reserved=(), towers=()):
    """Return measured street poses. Never mutate the signed input or write files.

    Invoke after resident route repair. Pass the same mesh folders as the
    district verifier, including any signed ground overlay. Optional reserved
    footprints are site-space Shapely geometries excluded at all elevations.

    Local origin at the footprint centre, front facing -Y. The 1.40 x .55 m
    body can rise 2.10 m, with only feet extending to -.14 m. Shelters
    need separate mast and overhang tests before use. Pose height is
    3 mm over the highest measured support. Drop is relative to the parcel
    datum, swing is the measured support range and margin is the minimum
    distance to the sidewalk outline. Dimensions are metres and yaw degrees.
    """
    ordinary = {int(m[1]) for k in layout["block_part_ids"] if (m := re.fullmatch(r"ub49_lot(\d+)_base", k))}
    towers = set(towers)
    ordinary.update(towers)
    if bids is not None:
        ordinary.intersection_update(bids)
    if not ordinary:
        return []
    if "approaches" not in layout.get("walkways", {}):
        raise ValueError("Fit the resident approaches before selecting street positions")
    reserved = tuple(reserved)
    if any(g.is_empty or not g.is_valid for g in reserved):
        raise ValueError("Invalid additional street reservation")
    world = json.loads(survey.GEOMETRY.read_bytes())
    panels, marks = network.streets(world, ordinary)
    if not panels:
        return []
    stock = Stock(layout, folders, panels)
    # On the long streets surrounding towers, a single inherited utility
    # must not turn a whole 24 m panel into a keep-out zone. Test individual
    # sites against that utility and both sides of the footpath instead.
    empty = {id(p) for p in stock.empty([p for p in panels if p.bid not in towers])}
    candidates = list(network.samples([p for p in panels if p.bid in towers or id(p) in empty]))
    keep = [*marks, *stock.bridges, *reserved]
    bays = uses.available(world, stock, layout, candidates, keep)
    clear = measure.clear(stock, bays)
    if not towers:
        return spacing.compose(clear)
    return boulevard.compose(world, stock, layout, clear, keep, towers)
