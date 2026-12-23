"""Keep the existing transfer landings grounded and the avenues open."""

from __future__ import annotations

import numpy as np
import shapely as s

from ...urban_blocks.verify.design import sample_floor
from ...urban_blocks.verify.geometry import matrix
from .._walk_scene import Corridor
from .outer import DELTA

# Include under-deck framing and other fittings, not only the deck walk line.
HEADROOM = 4.5


def envelope(traffic, section, model):
    tri = np.concatenate(list(model.mesh.triangles().values()))
    tri = tri @ matrix(section.origin[3]) + section.origin[:3]
    xy = tri[:, :, :2]
    area = s.box(*xy.min(axis=(0, 1)), *xy.max(axis=(0, 1)))
    for loop in traffic.routes:
        lane = s.LineString(np.vstack((loop[:, :2], loop[0, :2])))
        if lane.distance(area) <= 3.34:
            raise ValueError(("Moving service at station", section.key))
    if section is DELTA:
        if traffic.reserve(area).intersects(area):
            raise ValueError("Step landing in a service lane")
        return
    # Conservative headroom over the *whole* carriageway, not just
    # service centres. At a long, graded edge use the highest road datum
    # beside this bridge, including the portion below the observation bay.
    margins = []
    seen = False
    for i in traffic.axes.query(area, predicate="dwithin", distance=20.0):
        edge = traffic.streets[i]
        axis = traffic.axes.geometries[i]
        strip = axis.buffer(edge["width_m"] / 2, cap_style="flat")
        if not strip.intersects(area):
            continue
        if edge["is_stair"]:
            raise ValueError("Unsurveyed stair beneath bridge")
        seen = True
        a, b = (np.array(edge[key]) for key in ("p0", "p1"))
        v = b[:2] - a[:2]
        footprint = area.intersection(strip)
        pts = s.get_coordinates(footprint)
        t = np.clip(((pts - a[:2]) @ v) / (v @ v), 0.0, 1.0)
        maximum = max(a[2] + (b[2] - a[2]) * t)
        margins.append((strip, maximum))
    if not seen:
        raise ValueError("Missing bridge street")
    margins.append((traffic.reserve(area), max(h for _, h in margins)))
    # Vertical faces can project to a single line. Include the degenerate
    # projections as well as the interiors of horizontal panels.
    hull = s.convex_hull(s.linestrings(xy))
    low = tri[:, :, 2].min(axis=1)
    for shape, h in margins:
        if np.any(s.intersects(hull[low < h + HEADROOM], shape)):
            raise ValueError(("Station bridge headroom", section.key))


def anchors(section):
    if section is DELTA:
        return ((0.33, 0.28, -0.839), (1.25, 0.28, -0.905))
    return [p[:3] for i in (0, 1) for p in section.pins(i)]


def supports(district, section):
    check = np.array(
        [
            section.world(x + u, y + v, z)
            for x, y, z in anchors(section)
            for u, v in ((0.0, 0.0), (-0.19, -0.19), (-0.19, 0.19), (0.19, -0.19), (0.19, 0.19))
        ]
    )
    nearby = district.tree.query(s.MultiPoint(check[:, :2]), predicate="dwithin", distance=0.05)
    ids = sorted(
        i
        for i in nearby
        if district.roles[i].startswith("ground[")
        or district.rows[i][0] == f"ub49_lot{section.block}_base"
    )
    scene = Corridor(district, ids, check.min(0) - 0.1, check.max(0) + 0.1)
    for p in check:
        levels, _, _ = sample_floor(scene, np.stack((p, p)))
        if not np.isfinite(levels).all() or abs(levels[0] - p[2]) > 0.031:
            raise ValueError(("Unsupported span bearing", section.key, p.tolist()))
