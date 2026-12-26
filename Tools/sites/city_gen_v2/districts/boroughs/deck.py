"""Measured doorsteps, work courts and inlaid alleys in the existing paving sectors.

The relief remains below 30 mm. No repeated slabs in world space, no lift of
the structural floor, no passing off a street finish as a building footprint.
"""

from __future__ import annotations

from collections import defaultdict
from math import pi, sin, cos

import shapely as s

from ...quarters import paving, wards
from ...quarters.plan import Axis
from ...quarters.public_space import polygons
from . import modules


# Local field, walk, inset, edge, millwork, highlight. The surface swatches
# are the same mapped PBR materials as the neighbouring shop interiors.
TILES = {
    "promenade": ("stone", "slate", "timber", "steel", "grate", "bronze"),
    "business": ("limestone", "stone", "slate", "bronze", "timber", "brass"),
    "foundry": ("concrete", "deck", "grate", "weathered", "tire", "orange"),
    "freight": ("concrete", "slate", "deck", "steel", "grate", "orange"),
    "market": ("stone", "timber", "deck", "bronze", "grate", "brass"),
    "night": ("slate", "deck", "graphite", "steel", "tire", "bronze"),
    "residential": ("stone", "slate", "wood", "bronze", "steel", "timber"),
}
BUSINESS = frozenset(("trade", "basin", "home", "yard", "statue", "kitchen"))
UTILITY = frozenset(
    (
        "haul",
        "yard",
        "service",
        "return",
        "bundles",
        "quay_pumps",
        "quay_reel",
        "quay_vanes",
        "pails",
    )
)


def join(pieces):
    return s.set_precision(s.union_all(pieces, grid_size=0.01), 0.0)


def cuff(geom, a, b):
    return geom.buffer(-a, quad_segs=1).difference(geom.buffer(-b, quad_segs=1))


def ground(x):
    return s.set_precision(polygons(x, 0.16), 0.0)


def stone(a, x0, y0, x1, y1, cut):
    return s.Polygon(
        [
            a.xy(x, y)
            for x, y in (
                (x0 + cut, y0),
                (x1 - cut, y0),
                (x1, y0 + cut),
                (x1, y1 - cut),
                (x1 - cut, y1),
                (x0 + cut, y1),
                (x0, y1 - cut),
                (x0, y0 + cut),
            )
        ]
    )


def floor_shape(assembly):
    """Link the end of a serving table to the loaded bay beside it."""
    cores = []
    for item in assembly:
        q = modules.SIZES[item.role]
        main = item.role in BUSINESS
        w = q.width * 0.5 + (0.78 if main else 0.35)
        d = q.front - (1.37 if main else 0.84 if item.destination is not None else 0.35)
        if main:
            d = min(d, q.aisle - 1.01)
        cores.append(
            stone(
                item.axis,
                -w,
                d,
                w,
                q.back + (0.67 if main else 0.42),
                min(0.46, 0.24 * w),
            )
        )
    field = join(cores)
    if len(cores) > 1:
        field = field.buffer(0.51, quad_segs=1).buffer(-0.44, quad_segs=1)
    return field


def district(plan, edition, paths, placements):
    walk = []
    threshold = []
    run = []
    marks = []
    drains = []
    lanes = set()
    for role, key, points in paths:
        if len(points) < 2:
            continue
        if role in ("lane", "lobby", "gate", "contact"):
            line = s.LineString([p[:2] for p in points])
            if line.length < 0.38:
                continue
            walk.append(line)
        elif role in ("room", "counter", "through"):
            threshold.append(s.Point(points[0][:2]))
            if role == "through":
                threshold.append(s.Point(points[-1][:2]))
    groups = defaultdict(list)
    for item in placements:
        groups[item.group].append(item)
        if not item.destination or item.role not in BUSINESS:
            continue
        axis = item.axis
        role = item.role
        spec = modules.SIZES[role]
        line = s.LineString((axis.xy(0.0, spec.aisle), item.destination[:2]))
        if line.length > 1.4:
            run.append(line.buffer(1.16, quad_segs=2))
        # Sills and floor grates meet at a shared reference for kitchens,
        # workshops and housing. Keep an unmarked opening at each entrance.
        y = spec.front - 0.74
        w = spec.width * 0.5
        for side in (-1.0, 1.0):
            x = w * side
            drains.append(axis.box(min(x, x * 0.38), y, max(x, x * 0.38), y + 0.27))
            n = 5 if role == "yard" else 3
            for j in range(n):
                offset = x - side * (0.13 + 0.193 * j)
                marks.append(
                    axis.box(offset - 0.049, y - 0.48, offset + 0.049, y - 0.15)
                )
    hearths = []
    loading = []
    for group in groups.values():
        if (
            len(group) == 1
            and group[0].role not in BUSINESS
            and not group[0].destination
        ):
            continue
        target = loading if group[0].role in UTILITY else hearths
        target.append(floor_shape(group))
    c = edition.profile
    width = 1.31 + 0.32 * c.density + 0.31 * c.wealth
    crossing = join(
        [
            s.union_all(walk).buffer(width, quad_segs=2),
            s.union_all(threshold).buffer(width + 0.26, quad_segs=2),
            *run,
        ]
    )
    return crossing, join(hearths), join(loading), join(marks), join(drains)


def courses(plan, edition, paths, placements):
    """Continuous mat right to the back walls. Open out around stopping places."""
    if not placements:
        yield from paving.courses(plan)
        return
    angle = plan.orientation
    field, walk, inset, edge, iron, highlight = TILES[edition.family]
    shell = s.set_precision(plan.land, 0.0)
    if not plan.court.is_empty:
        shell = shell.difference(plan.court)
    for bed in plan.beds:
        from ...quarters.pocket_gardens import surfaces

        yield from surfaces(bed, plan.level, plan.zone)
    if not plan.court.is_empty:
        from ...quarters.inlays import dial

        yield from dial(plan.court)
    if shell.is_empty:
        return
    ground_area = ground(shell)
    way, guests, shops, marks, drains = district(plan, edition, paths, placements)
    curb = ground(plan.circuit.intersection(ground_area))
    course = ground(ground_area.difference(curb))
    route = ground(course.intersection(way))
    sill = ground(guests.intersection(ground_area))
    utility = ground(shops.intersection(ground_area).difference(sill))
    # Keep the outboard rim visible even on an empty strip. On the inside
    # the same floor goes under a table and up to the two walls it serves.
    yield ground_area, field, 0.009, angle
    yield curb, walk, 0.012, angle
    yield route, walk, 0.012, angle
    rim = cuff(curb, 0.115, 0.325)
    yield rim, edge, 0.017, angle
    inner = ground(course.difference(route))
    yield cuff(inner, 0.13, 0.235), edge, 0.014, angle
    for direction in (angle, angle + 90):
        plates = paving.transoms(
            plan.plane,
            ground_area,
            direction,
            3.51 if direction == angle else 5.17,
            0.046,
        )
        if plates is not None:
            # The two ranks share a single cast seam even at the corners.
            if direction == angle:
                seams = [plates]
            else:
                seams.append(plates)
        elif direction == angle:
            seams = []
    yield join(seams), edge, 0.016, angle
    yield sill, inset, 0.018, angle
    yield utility, iron, 0.018, angle
    zones = ground(utility.union(sill))
    if zones.area > 0.50:
        yield cuff(zones, 0.041, 0.252), edge, 0.021, angle
        yield cuff(zones, 0.335, 0.387), highlight, 0.023, angle
        yield marks.intersection(zones), highlight, 0.027, angle
        yield drains.intersection(zones), iron, 0.027, angle
    if not rim.is_empty:
        yield cuff(curb, 0.197, 0.246).difference(zones), highlight, 0.021, angle
