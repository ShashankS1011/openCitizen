"""Load-bearing surfaces and separation from city vehicles."""

from __future__ import annotations

import numpy as np
import shapely as s

from ...urban_blocks.verify.design import sample_floor
from .._walk_scene import Corridor
from .datum import LOGGIA, QUAY


def frame(site, area):
    return s.Polygon([site.world(x, y, 0.0)[:2] for x, y in area.exterior.coords])


def envelope(traffic, site, model):
    """No new plate, roof, stair or foundation over the reserved lanes.

    The only element outside this envelope is the narrow grasp rail
    standing directly on the retained 10 m deep station slab. Restrict it
    to that slab, excluding both stair openings. Check all active vehicles
    against the entire site including this rail.
    """
    bounds = [s.box(*r) for r in site.footprint]
    space = s.union_all([frame(site, r) for r in bounds])
    if traffic.reserve(space).intersects(space):
        raise ValueError(("Station reaches vehicle space", site.key))
    if site is not LOGGIA:
        u = -1.0 if site is QUAY else 1.0
        front = -4.56 if site is QUAY else 1.56
        bounds.extend([s.box(u * 12.96, -12.67, front, -12.41), s.box(u * 12.96, -12.67, u * 12.86, 0.0)])
    whole = s.union_all([frame(site, r) for r in bounds])
    for loop in traffic.routes:
        route = s.LineString(np.vstack((loop[:, :2], loop[0, :2])))
        if route.distance(whole) <= 3.34:
            raise ValueError(("Moving service at station", site.key))
    tri = np.concatenate(list(model.mesh.triangles().values()))
    xy = tri[:, :, :2]
    if site is LOGGIA:
        xy = xy + site.origin[:2]
    coverage = s.union_all(bounds).buffer(1.0e-5)
    s.prepare(coverage)
    if not s.contains_xy(coverage, xy[:, :, 0], xy[:, :, 1]).all():
        raise ValueError(("Outside surveyed station site", site.key))
    # Check the faces too, e.g. a beam bridging a re-entrant corner.
    if not s.covers(coverage, s.polygons(xy)).all():
        raise ValueError(("Overhang outside surveyed site", site.key))


def supports(district, site):
    """Probe the centre and corners of each bearing on other, existing meshes."""
    feet = []
    for x, y, z in site.bearings:
        feet.extend(
            site.world(x + u, y + v, z)
            for u, v in ((0.0, 0.0), (-0.3, -0.24), (0.3, -0.24), (-0.3, 0.24), (0.3, 0.24))
        )
    if site is not LOGGIA:
        # Include the real walking slab along the original narrow shoulder.
        sign = -1 if site is QUAY else 1
        for y in np.arange(-12.5, site.footprint[0][1], 0.2):
            feet.extend(site.world(x * sign, y, -0.026) for x in (12.15, 12.49, 12.91))
        for x in np.arange(0.0, 12.93, 0.23):
            feet.append(site.world(x * sign, -12.51, -0.026))
    points = np.array(feet)
    area = s.MultiPoint(points[:, :2])
    neighbours = district.tree.query(area, predicate="dwithin", distance=0.06)
    # The pavilion sill projects across the inner lip of its apron. Its
    # cap, station additions and street props are not foundation surfaces.
    bearing = {f"ub49_lot{site.block}_base", "mer_concord_capitol_140m"}
    ids = sorted(
        i for i in neighbours if district.roles[i].startswith("ground[") or district.rows[i][0] in bearing
    )
    scene = Corridor(district, ids, points.min(0) - 0.1, points.max(0) + 0.1)
    for p in feet:
        heights, _, _ = sample_floor(scene, np.array([p, p]))
        if not np.isfinite(heights).all() or abs(heights[0] - p[2]) > 0.015:
            raise ValueError(("Unsupported station bearing", site.key, p.tolist()))
