"""Trace a marked crossing on the measured street profile at a sloping junction."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely as s
from scipy import ndimage as nd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from . import crossings as c, crossings_missing as cm
from ._walk_scene import Corridor


def terrain(district, route):
    district_tree = district.tree
    lo = np.asarray(route.line.coords).min(0) - [6.25, 6.25, 1.3]
    hi = np.asarray(route.line.coords).max(0) + [6.25, 6.25, 2.64]
    near = district_tree.query(route.near, predicate="dwithin", distance=0.86)
    active = near[(district.bottom[near] < hi[2]) & (district.top[near] > lo[2])]
    return Corridor(district, sorted(active), lo, hi)


def floor_level(scene, points):
    """Highest contact close to the design grade. Use the original terrain triangles."""
    height = np.full(len(points), -np.inf)
    tree = s.STRtree(s.points(points[:, :2]))
    lo, hi = points.min(0) - [0.42, 0.42, 1.0], points.max(0) + [0.42, 0.42, 2.3]
    faces = scene.tri[scene.box(lo, hi, floor=True)]
    for k in range(0, len(faces), 192):
        group = faces[k : k + 192]
        face, pt = tree.query(s.polygons(group[:, :, :2]), predicate="intersects")
        if not len(pt):
            continue
        a, b, c = group[:, 0], group[:, 1], group[:, 2]
        n = np.cross(b - a, c - a)[face]
        delta = points[pt, :2] - a[face, :2]
        hit = a[face, 2] - (delta * n[:, :2]).sum(1) / n[:, 2]
        ok = abs(hit - points[pt, 2]) < 0.625
        np.maximum.at(height, pt[ok], hit[ok])
    return height


@dataclass
class Survey:
    line: object
    xy: np.ndarray
    uv: np.ndarray
    step: float
    shape: tuple
    z: np.ndarray
    gradient: np.ndarray
    smooth: np.ndarray
    nearest: cKDTree

    @classmethod
    def sample(cls, scene, route, pavement, step=0.146):
        surface = pavement.available(route.near, s.Polygon()).buffer(0.9)
        if surface.is_empty:
            return None
        bounds = surface.bounds
        ox, oy = np.round(bounds[:2], 2)
        xx, yy = np.arange(ox, bounds[2], step), np.arange(oy, bounds[3], step)
        ix, iy = np.nonzero(s.contains_xy(surface, xx[:, None], yy[None, :]))
        if not len(ix):
            return None
        xy = np.column_stack((xx[ix], yy[iy]))
        points = s.points(xy)
        distances = s.line_locate_point(route.line, points)
        expected = s.get_z(s.line_interpolate_point(route.line, distances))
        z = floor_level(scene, np.column_stack((xy, expected)))
        shape = (len(xx), len(yy))
        grid = np.full(shape, -np.inf)
        grid[ix, iy] = z
        # Estimate the rise across a shoe and across the character capsule.
        # Curbs are cheaper to cross at the dropped plate. A folded mitre
        # or the edge of a building stair should never attract a shortcut.
        low = nd.minimum_filter(grid, 3)[ix, iy]
        high = nd.maximum_filter(grid, 3)[ix, iy]
        rad = int(np.ceil(0.343 / step))
        rr = np.arange(-rad, rad + 1) * step
        near = nd.maximum_filter(
            grid, footprint=np.hypot(rr[:, None], rr[None, :]) < 0.352
        )[ix, iy]
        with np.errstate(invalid="ignore"):
            gradient = high - low
            smooth = near - z
        return cls(
            route.line,
            xy,
            np.column_stack((ix, iy)),
            step,
            shape,
            z,
            gradient,
            smooth,
            cKDTree(xy),
        )

    def trace(self, route, area, centre):
        """Trace from both real gates to the same point on the signed crossing."""
        okay = (
            np.isfinite(self.z)
            & np.isfinite(self.gradient)
            & (self.smooth < 0.254)
            & (self.gradient < 0.313)
        )
        okay &= s.contains_xy(area, self.xy[:, 0], self.xy[:, 1])
        if not np.any(okay):
            return
        xy, uv, z = self.xy[okay], self.uv[okay], self.z[okay]
        clearance = np.zeros(self.shape, dtype=bool)
        clearance[uv[:, 0], uv[:, 1]] = True
        room = nd.distance_transform_edt(clearance)[uv[:, 0], uv[:, 1]] * self.step
        cost = (
            1.0
            + 1.35 * np.maximum(0.0, 0.91 - room) ** 2
            + (
                7.0 * np.maximum(self.gradient[okay] - 0.066, 0.0)
                + 14.0 * np.maximum(self.smooth[okay] - 0.078, 0.0)
            )
        )
        # Pad the upper edge so that offsets -1, -2 and +1, +2
        # beyond the grid all hit a sentinel, including NumPy wraparound.
        table = np.full((self.shape[0] + 4, self.shape[1] + 4), -1, np.int32)
        table[uv[:, 0], uv[:, 1]] = np.arange(len(uv))
        edges = []
        for dx, dy in (
            (1, 0),
            (0, 1),
            (1, 1),
            (1, -1),
            (1, 2),
            (1, -2),
            (2, 1),
            (2, -1),
        ):
            length = self.step * np.hypot(dx, dy)
            dest = table[uv[:, 0] + dx, uv[:, 1] + dy]
            keep = (dest >= 0) & (abs(z - z[dest]) <= max(0.182, 0.65 * length))
            if max(dx, abs(dy)) == 2:
                keep &= table[uv[:, 0] + dx // 2, uv[:, 1] + dy // 2] >= 0
                keep &= table[uv[:, 0] + (dx + 1) // 2, uv[:, 1] + (dy + 1) // 2] >= 0
            i, j = np.flatnonzero(keep), dest[keep]
            edges.append((i, j, length * (cost[i] + cost[j]) * 0.5))
        u, v, w = (np.concatenate(values) for values in zip(*edges))
        graph = csr_matrix((w, (u, v)), shape=(len(uv), len(uv)))
        nearest = []
        for p in (route.first, route.last):
            d = np.linalg.norm(xy - p, axis=1)
            if d.min() > 0.84:
                return
            nearest.append(d.argmin())
        distances, prev = dijkstra(
            graph, directed=False, indices=nearest, return_predecessors=True
        )
        gap = np.linalg.norm(xy - centre[:2], axis=1)
        score = distances.sum(0) + 1.37 * gap
        score[gap > 1.02] = np.inf
        anchor = np.argmin(score)
        if not np.isfinite(score[anchor]):
            return
        chains = []
        for walk in prev:
            node, path = anchor, [anchor]
            while walk[node] >= 0:
                node = walk[node]
                path.append(node)
            chains.append(path)
        ids = chains[0][::-1] + chains[1][1:]
        line = s.LineString(xy[ids])
        if len(ids) != len(set(ids)):
            return
        for tol in (0.147, 0.067, 0.019):
            fine = line.simplify(tol).segmentize(2.2)
            path = s.get_coordinates(fine)
            path[0], path[-1] = route.first, route.last
            if (np.linalg.norm(np.diff(path, axis=0), axis=1) < 0.013).any():
                continue
            full = s.LineString([route.a[0, :2], *path, route.b[0, :2]])
            if not full.is_simple or full.intersects(route.hard):
                continue
            if full.distance(s.Point(centre[:2])) > c.CENTRE_TOLERANCE:
                continue
            _, indices = self.nearest.query(path)
            z_hint = self.z[indices].copy()
            for i in np.flatnonzero(~np.isfinite(z_hint)):
                z_hint[i] = self.line.interpolate(self.line.project(s.Point(path[i]))).z
            yield np.column_stack((path, z_hint))


def choice(district, graph, gates, tree, cache, decks, lanes, opt):
    _, _, start, end, road = opt
    (centre,) = graph.zebra.intersection(road)
    if decks.blocked(s.Point(centre[:2])):
        return None
    route = c._Route(start, end, road, gates, tree, district, cache, decks)
    natural = lanes[0.0].available(route.near, s.Polygon()).buffer(0.0004)
    survey = Survey.sample(terrain(district, route), route, lanes[0.0])
    if survey is None:
        return None
    for margin in c.EDGES:
        area = lanes[margin].available(route.near, route.hard)
        # A high transverse lip can catch the capsule even on a continuous
        # surface. Cut only the actual blocked strides out of the next search.
        # Each proposed line still has to pass the same full collision replay.
        for _ in range(6):
            avoid = []
            for trial in survey.trace(route, area, centre):
                points = cm._fit(district, route, trial, obstacles=avoid)
                if points is None:
                    continue
                line = s.LineString(np.vstack((route.a[0], trial, route.b[0]))[:, :2])
                outside = line.difference(natural)
                depth = (
                    0.0
                    if outside.is_empty
                    else float(
                        np.max(
                            s.distance(
                                natural,
                                s.points(s.get_coordinates(outside.segmentize(0.2))),
                            )
                        )
                    )
                )
                return c._record(start, end, centre, points, outside.length, depth)
            if not avoid:
                break
            area = area.difference(
                s.union_all([s.LineString(p).buffer(0.21) for p in avoid])
            )
    return None


def repair(graph, gates, tree, district, cache, decks, lanes, options):
    """Last resort for a signed crossing with a bad approach or grade."""
    for opt in options:
        result = choice(district, graph, gates, tree, cache, decks, lanes, opt)
        if result is not None:
            return result
    return None
