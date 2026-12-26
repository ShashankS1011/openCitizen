"""Small clusters of public amenities along the occupied tower streets.

Keep the existing clearance at foot level. The wings of a rain shelter can
reach over the walk only where their own volume clears every surveyed use,
including overhead bridges, raised terraces, rail and the retained scenery.
"""

from __future__ import annotations

from collections import defaultdict
import math

import numpy as np
import shapely as s

from ...quarters import survey
from ...quarters.renewal_space import Corridors
from ...quarters.wards import unit
from ..crossings_traffic import Traffic
from . import measure, spacing, uses

# Two intersecting solids, relative to the shoe. Keep the long side of the
# overhang on the pedestrian side. Both fit entirely inside one mitred slab.
COLUMN = (-0.70, -0.275, -0.14, 0.70, 0.275, 3.35)
WING = (-1.54, -2.015, 2.65, 1.54, 0.245, 4.58)


def _volume(b, bounds, margin=0.06):
    left, front, bottom, right, rear, top = bounds
    xy = b.center[:2] + b.back * (front + rear) * 0.5
    z = b.center[2]
    return measure.Prism(
        b,
        xy,
        right - left + margin * 2,
        rear - front + margin * 2,
        z + bottom - margin,
        z + top + margin,
    )


def _allowed(world, stock, layout, bays, keep):
    """Clear the part above the original 2.1 m body and sidewalk."""
    if not bays:
        return set()
    tests = []
    for i, b in enumerate(bays):
        cap = _volume(b, WING)
        if b.corner < 8.5 or not b.panel.outline.contains(cap.plan):
            continue
        mast = _volume(b, (*COLUMN[:2], 2.0, *COLUMN[3:]))
        tests.extend([((i, "mast"), mast), ((i, "wing"), cap)])
    if not tests:
        return set()
    candidates = {tag[0] for tag, v in tests}
    lanes = survey.load("streets")["lanes"]
    stops = [
        s.Point(r["samples"][r["stop"]][:2]).buffer(7.25)
        for r in lanes
        if r["stop"] >= 0
    ]
    exclusions = s.STRtree([*keep, *stops])
    sweep = Corridors(uses._bands(stock, layout))
    plans = np.asarray([v.plan for _, v in tests])
    low = np.array([v.lo[2] for _, v in tests])
    high = np.array([v.hi[2] for _, v in tests])
    occupied = exclusions.query(plans, predicate="dwithin", distance=0.35)[0]
    cut = sweep.cuts(plans, low, high, True)[0]
    candidates.difference_update(tests[j][0][0] for j in np.union1d(occupied, cut))
    traffic = Traffic(world, lanes)
    roads = {}
    for (i, _), v in tests:
        if i not in candidates:
            continue
        p = bays[i].panel
        key = p.road, p.half
        if key not in roads:
            roads[key] = traffic.reserve(p.outline)
        if v.plan.distance(roads[key]) <= 0.2:
            candidates.discard(i)
    # Measured ground includes retaining walls and the upper walks themselves.
    left = [(tag, v) for tag, v in tests if tag[0] in candidates]
    if not left:
        return set()
    tree = s.STRtree([v.plan for _, v in left])
    for key, origin in stock.ground:
        for suffix in ("", "_c"):
            path = stock.assets.files[key + suffix]
            lo, hi = stock.assets.bounds(path) + origin
            work = [
                left[j]
                for j in tree.query(s.box(*lo[:2], *hi[:2]))
                if left[j][0][0] in candidates
                and left[j][1].hi[2] >= lo[2]
                and left[j][1].lo[2] <= hi[2]
            ]
            if work:
                faces = stock.assets.triangles(path) + origin
                candidates.difference_update(
                    tag[0] for tag in measure._contacts(faces, work)
                )
                del faces
    hits = measure.obstructions(
        stock, [(tag, v) for tag, v in left if tag[0] in candidates]
    )
    candidates.difference_update(tag[0] for tag in hits)
    return {id(bays[i]) for i in candidates}


def _cluster(bays, anchors, towers):
    """Group seats with planting and servicing, leaving quiet gaps between."""
    panel = defaultdict(list)
    placed = defaultdict(list)
    for b in bays:
        if b.panel.bid in towers:
            panel[b.run, b.edge].append(b)

    def cell(b):
        return tuple(np.floor(b.center[:2] / 6).astype(int))

    def fits(b):
        i, j = cell(b)
        for u in range(i - 1, i + 2):
            for v in range(j - 1, j + 2):
                for other in placed.get((u, v), ()):
                    # Both settings must leave the same through lane. A
                    # companion may sit close only on the very same edge.
                    nearby = (b.run, b.edge) == (other.run, other.edge)
                    if math.dist(b.center[:2], other.center[:2]) < (
                        2.25 if nearby else 4.35
                    ):
                        return False
        return True

    for b, _ in anchors:
        placed[cell(b)].append(b)
    for b, role in anchors:
        if b.panel.bid not in towers or role == "guard":
            yield b, role, False
            continue
        seed = (b.panel.bid, b.panel.road, b.panel.half, round(b.station, 2), b.edge)
        strength = unit(*seed, "frontage")
        shelter = strength > 0.38 and b.walk > 1.79
        yield b, role, shelter
        if strength < 0.25:
            continue
        # Never add a prop on the opposite side, around a bend, or over the
        # edge of a raised sidewalk. Select among already cleared supports.
        sides = [1, -1] if unit(*seed, "hand") < 0.5 else [-1, 1]
        for k, side in enumerate(sides):
            if k and strength < 0.70:
                break
            options = [
                other
                for other in panel[b.run, b.edge]
                if 2.25 < (other.station - b.station) * side < 5.1
                and b.tangent @ other.tangent > 0.999
                and abs(other.center[2] - b.center[2]) < 0.32
                and spacing.condition(other) != "drop"
                and fits(other)
            ]
            if not options:
                continue
            c = min(options, key=lambda v: abs(v.station - b.station))
            if c.seat and (role != "perch" or shelter) and k == 0:
                choice = "perch"
            elif role == "planter" or (c.panel.zone == "east_foundry" and k == 1):
                choice = "utility" if k == 0 else "beacon"
            else:
                choice = "planter"
            placed[cell(c)].append(c)
            yield c, choice, False


def compose(world, stock, layout, bays, keep, towers):
    groups = list(_cluster(bays, spacing.anchors(bays), towers))
    available = _allowed(
        world, stock, layout, [b for b, _, candidate in groups if candidate], keep
    )
    caps = []
    rows = []
    for b, role, _ in groups:
        if id(b) in available and all(
            math.dist(b.center[:2], v.center[:2]) > 15.5
            for v in caps
            if v.panel.bid == b.panel.bid
        ):
            caps.append(b)
            role = "shelter"
        rows.append(spacing.record(b, role))
    return rows
