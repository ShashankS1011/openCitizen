"""Fit parapet returns and structural shoes to the issued quayside geometry."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
import numpy as np

from ..uppers import clearance
from ...urban_blocks.verify.sources import Sources
from .layout import spans


def clip(polygon, axis, side, bound):
    if not polygon:
        return []
    result = []
    a = polygon[-1]
    for b in polygon:
        da, db = side * (a[axis] - bound), side * (b[axis] - bound)
        if (da < 0.0) != (db < 0.0):
            result.append(a + (b - a) * (da / (da - db)))
        if db >= 0.0:
            result.append(b)
        a = b
    return result


def occupied(t, edge):
    """Clip in XYZ. A support below the sidewalk must not truncate a handrail."""
    x, y, z = np.moveaxis(t, 2, 0)
    distance = edge.sign * y - edge.extent(x)
    height = z - edge.height(x)
    region = np.stack((x, distance, height), axis=2)
    low, high = (edge.x - 0.08, 0.042, -0.54), (edge.end + 0.08, 2.86, 3.24)
    near = ((region.min(1) <= high) & (region.max(1) >= low)).all(1)
    for tri in region[near]:
        poly = list(tri)
        for axis in (1, 2, 0):
            poly = clip(poly, axis, 1.0, low[axis])
            poly = clip(poly, axis, -1.0, high[axis])
        if poly:
            yield min(q[0] for q in poly), max(q[0] for q in poly)


def seat(river, neighbours):
    def placed(edge):
        a, b = edge.start, edge.stop
        for key, t in neighbours:
            for lo, hi in occupied(t, edge):
                if river.theme == "siding" and edge.sign > 0 and lo > 112.2 and hi < 115.6:
                    # The rail pier passes through a cut-out in the bypass floor.
                    continue
                if hi < river.length * 0.29:
                    a = max(a, hi + 0.262)
                elif lo > river.length * 0.71:
                    b = min(b, lo - 0.262)
                else:
                    raise ValueError(("Unexpected pier in the bridge rail", key, lo, hi, edge.sign))
        if b - a < 0.45 * river.length:
            raise ValueError(("No exposed river frontage", river.theme, a, b))
        return replace(edge, start=round(a, 5), stop=round(b, 5))

    return replace(river, left=placed(river.left), right=placed(river.right))


def survey(plan, jobs, folders, supports, refits):
    assets = Sources(folders)
    rows = list(clearance.context(assets, plan, jobs, supports, refits))
    requests = []
    found = []
    roads = list(spans())
    for i, r in enumerate(roads):
        pose = [*r.origin, r.pose[3]]
        extent = np.array([[0.0, -22.0, -4.0], [r.length, 22.0, 64.0]])
        requests.append(clearance.Fit.mount(i, i, r.theme, pose, SimpleNamespace(t=extent[:, None, :])))
        found.append([])
    for path, pairs in clearance._near(assets, rows, requests):
        tri = assets.triangles(path)
        for fit, label, turn, offset in pairs:
            t = tri @ turn + offset
            a, b = fit.part.t[:, 0]
            use = ((t.min(1) <= b) & (t.max(1) >= a)).all(1)
            if use.any():
                found[fit.bid].append((path.stem, t[use]))
    if list(assets.changed()):
        raise ValueError("Shoreline changed during survey")
    return [seat(r, hits) for r, hits in zip(roads, found, strict=True)]
