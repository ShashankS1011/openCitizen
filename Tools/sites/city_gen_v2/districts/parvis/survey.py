"""Survey the exposed walking surface outside elevated towers.

The structural ground slab is often much larger than the space actually
open to weather. Work only inside continuous, level skin with a matching
collision receiver. Retain paving, steps, entries and existing shop floors.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from types import SimpleNamespace
import json

import numpy as np
import shapely as s

from ...quarters import survey
from .._walk_scene import rotation
from ..roadside.stock import Stock


def polygons(g, minimum=0.05, grid=0.01):
    """Drop wires, pinched returns and chips smaller than a paving stone."""
    if g.is_empty:
        return s.Polygon()
    parts = s.get_parts(s.set_precision(g, grid))
    ok = (s.get_type_id(parts) == 3) & (s.area(parts) > minimum)
    return s.set_precision(s.union_all(parts[ok]), 0.0) if ok.any() else s.Polygon()


def cover(t):
    """Projected union including inner courtyards and through openings."""
    if not len(t):
        return s.Polygon()
    p = t[:, :, :2]
    e = p[:, 1:] - p[:, :1]
    keep = abs(e[:, 0, 0] * e[:, 1, 1] - e[:, 1, 0] * e[:, 0, 1]) > 0.000001
    if not keep.any():
        return s.Polygon()
    shapes = s.polygons(p[keep])
    return s.union_all(shapes, grid_size=0.002)


def shared_area(faces, z):
    """Upward level receiver and independently projecting near-grade surfaces."""
    height = faces[:, :, 2] - z
    flat = np.abs(height).max(1) < 0.003
    e = faces[flat, 1:] - faces[flat, :1]
    up = np.cross(e[:, 0], e[:, 1])[:, 2] > 0.000002
    floor = cover(faces[flat][up])
    intrudes = (height.min(1) < 0.115) & (height.max(1) > 0.004)
    return floor, cover(faces[intrudes])


def band(faces, bounds, z, low, high):
    x, y, u, v = bounds
    lo, hi = faces.min(1), faces.max(1)
    choose = (hi[:, 2] >= z + low) & (lo[:, 2] <= z + high)
    choose &= (lo[:, 0] <= u) & (hi[:, 0] >= x) & (lo[:, 1] <= v) & (hi[:, 1] >= y)
    return faces[choose]


def supported(stock, plot, z):
    """Both tiles must be present, including at a change of ground chunk."""
    slices = [[], []]
    rims = []
    for key, origin in stock.ground:
        for i, suffix in enumerate(("", "_c")):
            path = stock.assets.files[key + suffix]
            lo, hi = stock.assets.bounds(path) + origin
            if (
                hi[2] < z - 0.003
                or lo[2] > z + 0.115
                or not plot.intersects(s.box(*lo[:2], *hi[:2]))
            ):
                continue
            raw = stock.assets.triangles(path)
            # Apply broad phase before translating a whole coastline.
            x, y = origin[:2]
            t = (
                band(
                    raw,
                    np.asarray(plot.bounds) - (x, y, x, y),
                    z - origin[2],
                    -0.003,
                    0.115,
                )
                + origin
            )
            if not len(t):
                continue
            g, e = shared_area(t, z)
            slices[i].append(g)
            rims.append(e)
    floor = plot.buffer(-0.138, join_style="mitre")
    for side in slices:
        floor = s.intersection(floor, s.union_all(side), grid_size=0.003)
    return polygons(floor.difference(s.union_all(rims).buffer(0.057)), 0.25)


def existing(stock, plot, z):
    """Project the active shell, not the bounding box of its upper storeys."""
    low, high = z + 0.003, z + 0.105
    layers = []
    for i in sorted(stock.index.query(plot, predicate="intersects")):
        if stock.low[i] > high or stock.high[i] < low:
            continue
        key, r = stock.rows[i]
        if key.startswith(("ub49_streetlife_", "mg39_v_")):
            # Their mounting shoes already straddle the surface. Allow stone
            # to run continuously under table legs, tree roots and benches.
            continue
        turn = rotation(r) * (r[8] if len(r) == 9 else 1.0)
        if key in stock.factors:
            turn = stock.factors[key][:, None] * turn
        pos = np.asarray(r[2:5])
        for path in stock.paths(key):
            raw = stock.assets.triangles(path)
            # Filter the local Z band before turning tall, high detail hosts.
            if not np.any(turn[:2, 2]) and turn[2, 2] > 0:
                heights = raw[:, :, 2]
                ids = (heights.min(1) <= (high - pos[2]) / turn[2, 2]) & (
                    heights.max(1) >= (low - pos[2]) / turn[2, 2]
                )
                if not ids.any():
                    continue
                raw = raw[ids]
            t = band(raw @ turn + pos, plot.bounds, z, 0.003, 0.105)
            if not len(t):
                continue
            mask = cover(t)
            if mask.is_empty:
                continue
            # Consolidate narrow wall trim and fasteners on the parent
            # before adding the short movement joint around each frontage.
            layers.append(mask.intersection(plot).buffer(0.062, quad_segs=2))
    return s.union_all(layers, grid_size=0.005)


@dataclass
class Forecourt:
    bid: int
    zone: str
    works: tuple
    outline: object
    level: float
    floor: object
    free: object


def surface(data, folders, hosts):
    drawings = survey.terraces(json.loads(survey.GEOMETRY.read_bytes()))
    plans = {q["block_id"]: (plot, q["z"]) for q, plot in zip(*drawings, strict=True)}
    group = defaultdict(list)
    for h in hosts:
        group[h.bid].append(h)
    if not group:
        return
    stock = Stock(data, folders, [SimpleNamespace(outline=plans[i][0]) for i in group])
    for bid, works in sorted(group.items()):
        plot, z = plans[bid]
        floor = supported(stock, plot, z)
        if floor.is_empty:
            continue
        prior = existing(stock, floor, z)
        # Preserve protected engineering seams even after snapping the cut
        # panels. Avoid complex slivers behind isolated mechanical details.
        open_area = floor.difference(prior)
        free = polygons(
            open_area.buffer(-0.216, quad_segs=2).buffer(0.177, quad_segs=2), 2.2
        )
        if free.is_empty:
            continue
        yield Forecourt(bid, works[0].district, tuple(works), plot, z, floor, free)
    if changed := list(stock.assets.changed()):
        raise ValueError(("Tower receiver changed during survey", changed[:3]))
