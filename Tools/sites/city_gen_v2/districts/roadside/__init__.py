"""Additional fixtures on empty sidewalks of the ordinary Meridian blocks."""

from __future__ import annotations

import json
import re

from ...quarters import survey
from . import measure, network, spacing, uses
from .stock import Stock


def select(layout, *, folders=(), bids=None, reserved=()):
    """Return measured street poses. Never mutate the signed input or write files.

    Invoke after resident route repair. Pass the same mesh folders as the
    district verifier, including any signed ground overlay. Optional reserved
    footprints are site-space Shapely geometries excluded at all elevations.

    Local origin at the footprint centre, front facing -Y. The 1.40 x .55 m
    body can rise 2.10 m, with only feet extending to -.14 m. Pose height is
    3 mm over the highest measured support. Drop is relative to the parcel
    datum, swing is the measured support range and margin is the minimum
    distance to the sidewalk outline. Dimensions are metres and yaw degrees.
    """
    ordinary = {int(m[1]) for k in layout["block_part_ids"] if (m := re.fullmatch(r"ub49_lot(\d+)_base", k))}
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
    candidates = list(network.samples(stock.empty(panels)))
    bays = uses.available(world, stock, layout, candidates, [*marks, *stock.bridges, *reserved])
    return spacing.compose(measure.clear(stock, bays))
