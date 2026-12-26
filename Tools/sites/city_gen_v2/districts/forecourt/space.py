"""Conservative horizontal clearance around real, occupied tower bases.

Project the vertical extent of both the imported faces and their physical
proxies. A thin, perfectly vertical plate needs the same exclusion as a wall.
The row intervals below also handle folded or non-manifold railings.
"""

from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
from types import SimpleNamespace
import numpy as np
import shapely as s

from .._walk_scene import rotation
from ..footings import clearance
from ..parvis.survey import band, polygons
from ..roadside.stock import Stock


class Shadow:
    def __init__(self, surface, pitch=0.1875):
        self.pitch = pitch
        self.origin = np.floor(np.array(surface.bounds[:2]) / pitch) * pitch
        self.width, self.height = np.ceil(
            (np.array(surface.bounds[2:]) - self.origin) / pitch
        ).astype(int)
        # One extra column holds the negative edge of the last interval.
        self.rows = np.zeros((self.height, self.width + 1), dtype=np.int32)

    def cast(self, triangles):
        if not len(triangles):
            return
        points = (triangles[:, :, :2] - self.origin) / self.pitch
        left = np.floor(points.min(1)).astype(int)
        right = np.floor(points.max(1)).astype(int)
        mask = (
            (right[:, 0] >= 0)
            & (right[:, 1] >= 0)
            & (left[:, 0] < self.width)
            & (left[:, 1] < self.height)
        )
        p = points[mask]
        y0 = np.maximum(0, left[mask, 1])
        y1 = np.minimum(self.height - 1, right[mask, 1])
        # Most rivets and short beams lie entirely within one cell row.
        small = y0 == y1
        self._write(y0[small], left[mask, 0][small], right[mask, 0][small])
        if small.all():
            return
        p, y0, y1 = p[~small], y0[~small], y1[~small]
        # Bound temporary storage for collapsed caps and long, angled shells.
        jobs = (y1 - y0 + 1).cumsum()
        for ids in np.split(
            np.arange(len(y0)),
            np.searchsorted(jobs, np.arange(140000, jobs[-1], 140000)),
        ):
            if not len(ids):
                continue
            n = y1[ids] - y0[ids] + 1
            which = np.repeat(ids, n)
            iy = np.arange(len(which)) + np.repeat(y0[ids] - n.cumsum() + n, n)
            self._slices(p[which], iy)

    def _slices(self, p, iy):
        """Clip each occupied triangle to each strip, then cover its full width."""
        xl = np.full(len(iy), np.inf)
        xr = -xl
        for i in range(3):
            a, b = p[:, i], p[:, (i + 1) % 3]
            ax, ay = a.T
            bx, by = b.T
            meet = (np.minimum(ay, by) <= iy + 1.0) & (np.maximum(ay, by) >= iy)
            # Include both endpoints of a horizontal edge, even if it is
            # the third face of a vertical, edge-on piece of glazing.
            delta = by - ay
            horizontal = delta == 0.0
            denom = np.where(horizontal, 1.0, delta)
            x0 = ax + (bx - ax) * np.clip((iy - ay) / denom, 0.0, 1.0)
            x1 = ax + (bx - ax) * np.clip((iy + 1.0 - ay) / denom, 0.0, 1.0)
            x0[horizontal] = ax[horizontal]
            x1[horizontal] = bx[horizontal]
            xl = np.minimum(xl, np.where(meet, np.minimum(x0, x1), np.inf))
            xr = np.maximum(xr, np.where(meet, np.maximum(x0, x1), -np.inf))
        if not np.isfinite(xl).all():
            raise ValueError("Footprint left the municipal grid")
        self._write(iy, np.floor(xl).astype(int), np.floor(xr).astype(int))

    def _write(self, iy, x0, x1):
        np.add.at(self.rows, (iy, x0.clip(0, self.width)), 1)
        np.add.at(self.rows, (iy, (x1 + 1).clip(0, self.width)), -1)

    def occupied(self):
        active = self.rows.cumsum(1) > 0
        edges = np.diff(active.astype(np.int8), axis=1, prepend=0)
        y, x0 = np.where(edges == 1)
        last, x1 = np.where(edges == -1)
        if not len(y):
            return s.Polygon()
        if not np.array_equal(y, last):
            raise ValueError("Unterminated section")
        left, low = self.origin
        return s.union_all(
            s.box(
                left + x0 * self.pitch,
                low + y * self.pitch,
                left + x1 * self.pitch,
                low + (y + 1) * self.pitch,
            )
        )


def obstacles(stock, site, maximum):
    limits = site.surface.bounds
    z = site.z
    for i in sorted(stock.index.query(site.surface, predicate="intersects")):
        if stock.low[i] > z + maximum or stock.high[i] < z + 0.036:
            continue
        name, pose = stock.rows[i]
        turn = rotation(pose) * (pose[8] if len(pose) == 9 else 1.0)
        if name in stock.factors:
            turn = stock.factors[name][:, None] * turn
        origin = np.asarray(pose[2:5])
        for path in stock.paths(name):
            tri = stock.assets.triangles(path)
            if not np.any(turn[:2, 2]) and turn[2, 2] > 0:
                heights = tri[:, :, 2]
                tri = tri[
                    (heights.min(1) <= (z + maximum - origin[2]) / turn[2, 2])
                    & (heights.max(1) >= (z + 0.036 - origin[2]) / turn[2, 2])
                ]
            if not len(tri):
                continue
            t = band(tri @ turn + origin, limits, z, 0.036, maximum)
            if len(t):
                yield t


def occupied(stock, p, heights):
    out = [Shadow(p.surface) for h in heights]
    for tri in obstacles(stock, p, max(heights)):
        lo = tri[:, :, 2].min(1) - p.z
        for height, field in zip(heights, out, strict=True):
            field.cast(tri[lo <= height])
    return [field.occupied() for field in out]


def routes(layout, sites):
    active = (dict(activity=layout.get("activity", {}).get("places", ())),)
    subsets = defaultdict(list)
    tree = s.STRtree([p.surface for p in sites])
    paths = clearance.legs(layout, active)
    lines = np.concatenate(
        [np.stack((a[:-1], a[1:]), axis=1) for a in paths if len(a) > 1]
    )
    for n in range(0, len(lines), 4096):
        segment = lines[n : n + 4096]
        pieces = s.linestrings(segment[:, :, :2])
        rows, cols = tree.query(pieces, predicate="dwithin", distance=2.5)
        for col in np.unique(cols):
            site = sites[col]
            sel = rows[cols == col]
            z = segment[sel, :, 2]
            sel = sel[
                (z.max(1) + 2.19 > site.z - 0.2) & (z.min(1) - 0.24 < site.z + 6.79)
            ]
            subsets[site.bid].extend(segment[sel])
    return subsets


@dataclass
class Level:
    columns: object
    available: object


def decks(layout, folders, sites):
    if not sites:
        return
    stock = Stock(layout, folders, [SimpleNamespace(outline=p.surface) for p in sites])
    ways = routes(layout, sites)
    for p in sites:
        lines = np.asarray(ways[p.bid]).reshape(-1, 2, 3)
        traffic = s.union_all(
            s.buffer(s.linestrings(lines[:, :, :2]), 0.83, quad_segs=3), grid_size=0.01
        )
        protected = s.union_all(
            [traffic, p.path, p.garden, p.porches, p.drains], grid_size=0.01
        )
        clear = p.surface.difference(protected).buffer(-0.24, quad_segs=2)
        levels = []
        for blocked in occupied(stock, p, (4.32, 6.78)):
            actual = blocked.buffer(0.24, quad_segs=2)
            open_floor = polygons(clear.difference(actual), 3.0)
            levels.append(Level(actual, open_floor))
        yield p, levels, traffic, lines
    if changed := list(stock.assets.changed()):
        raise ValueError(("The concourse changed while fitting pavilions", changed[:2]))
