"""Stationing and clearance contracts for a freestanding linear shade."""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from functools import cached_property
import math
from typing import NamedTuple

import numpy as np
import shapely as s

# Distances are from the anchor line to the left of the internal direction.
BACK = 0.80
HEAD = 2.35
END = 1.31
MAX_SPAN = 10.5
FAMILIES = ("sail", "reed", "prism")
DETAILS = ("lite", "standard", "hero")


class Seat(NamedTuple):
    x: float
    y: float
    z: float
    yaw: float


@dataclass(frozen=True)
class Ribbon:
    line: object
    points: tuple
    station: tuple
    normals: tuple
    origin: tuple
    turns: tuple
    cuts: tuple
    reserve: object
    walk: object

    def point(self, at, depth, z=0.0):
        """Piecewise affine stationing uses the same miter on both sides of a knot."""
        j = min(len(self.station) - 2, max(0, bisect_right(self.station, at) - 1))
        u = (at - self.station[j]) / (self.station[j + 1] - self.station[j])
        x0, y0 = self.points[j]
        x1, y1 = self.points[j + 1]
        a, b = self.normals[j]
        c, d = self.normals[j + 1]
        return (
            x0 + (x1 - x0) * u + depth * (a + (c - a) * u),
            y0 + (y1 - y0) * u + depth * (b + (d - b) * u),
            z,
        )

    def mapped(self, triangles):
        """Cut crossing faces *before* bending the model through a sharp corner.

        Projecting only the vertices would send some chords outside the inner
        offset. A cut at the common miter keeps both faces in their trapezoids.
        """
        faces = np.asarray(triangles, dtype=float)
        for at in self.cuts:
            faces = split(faces, at)
        xyz = faces.reshape(-1, 3).copy()
        axis = np.asarray(self.station)
        xy = np.asarray(self.points)
        depth = np.asarray(self.normals)
        k = np.searchsorted(axis, xyz[:, 0], side="right").clip(1, len(axis) - 1)
        u = ((xyz[:, 0] - axis[k - 1]) / (axis[k] - axis[k - 1]))[:, None]
        xyz[:, :2] = (
            xy[k - 1]
            + (xy[k] - xy[k - 1]) * u
            + xyz[:, 1:2] * (depth[k - 1] + (depth[k] - depth[k - 1]) * u)
        )
        return xyz.reshape(-1, 3, 3)

    def stations(self, start, end, n):
        """Represent real corners explicitly even when the bay straddles one."""
        knots = [v for v in self.turns if start + 0.022 < v < end - 0.022]
        points = [start, end, *knots]
        for i in range(1, n):
            x = start + (end - start) * i / n
            if all(abs(t - x) > 0.044 for t in knots):
                points.append(x)
        return sorted(points)


def split(faces, at):
    """Clip to a station, keeping counterclockwise winding and common vertices."""
    x = faces[:, :, 0]
    mask = (x.min(1) < at) & (x.max(1) > at)
    if not mask.any():
        return faces
    crossing = faces[mask]
    left = crossing[:, :, 0] < at
    # A is the lone vertex on one side. The rest is a quad or a triangle
    # when either B or C lies on the plane. ChunkMesh drops zero-area faces.
    single = np.where(left.sum(1, keepdims=True) == 1, left, ~left)
    order = (single.argmax(1)[:, None] + np.arange(3)) % 3
    a, b, c = np.take_along_axis(crossing, order[:, :, None], axis=1).transpose(1, 0, 2)

    def clip(end):
        point = a + ((at - a[:, :1]) / (end[:, :1] - a[:, :1])) * (end - a)
        point[:, 0] = at
        return point

    d, e = clip(b), clip(c)
    return np.concatenate(
        (
            faces[~mask],
            np.stack([a, d, e], axis=1),
            np.stack([d, b, c], axis=1),
            np.stack([d, c, e], axis=1),
        )
    )


def ribbon(xy, width, side):
    if isinstance(xy, s.LineString):
        xy = xy.coords
    pts = np.asarray(list(xy), dtype=float)
    if (
        pts.ndim != 2
        or pts.shape[1] != 2
        or len(pts) < 2
        or not np.isfinite(pts).all()
        or np.any(np.linalg.norm(np.diff(pts, axis=0), axis=1) < 1e-5)
    ):
        raise ValueError("Expected finite XY points, separated along the support line")
    line = s.LineString(pts)
    if not line.is_simple or line.is_closed:
        raise ValueError("Split a closed or crossing support line at an open edge")
    # Collinear survey points are not additional corners. A one-centimetre
    # sample before a true bend must not artificially truncate its miter.
    pts = np.asarray(line.simplify(1.0e-8).coords)
    if side < 0:
        pts = pts[::-1]
    origin = (pts.min(0) + pts.max(0)) * 0.5
    local = pts - origin
    delta = np.diff(local, axis=0)
    lengths = np.linalg.norm(delta, axis=1)
    distances = np.r_[0.0, np.cumsum(lengths)]
    directions = delta / lengths[:, None]
    left = np.column_stack((-directions[:, 1], directions[:, 0]))
    dot = (directions[1:] * directions[:-1]).sum(1)
    if (dot < math.cos(math.radians(45.01))).any():
        raise ValueError("Split corners over 45 degrees into separate runs")
    inner = (left[1:] + left[:-1]) / (1.0 + dot[:, None])
    normals = np.vstack((left[0], inner, left[-1]))
    edge = width - BACK
    back, front = pts - BACK * normals, pts + edge * normals
    # A short leg can consume its whole inner offset even on a gentle bend.
    # Reject a folded or severely pinched cross-section before emitting a face.
    for trace in (back, front):
        advance = (np.diff(trace, axis=0) * directions).sum(1)
        if (advance < lengths * 0.30).any():
            raise ValueError("Insufficient length for the inside radius of this run")
    reserve = s.Polygon(np.vstack((back, front[::-1])))
    if not reserve.is_valid:
        raise ValueError("Canopy crosses itself at this width")
    aisle = pts + normals * ((0.92 + edge) * 0.5)
    walk = s.LineString(aisle[::side])
    turns = distances[1:-1][dot < math.cos(math.radians(3.0))]
    cuts = distances[1:-1][dot < math.cos(math.radians(10.0))]
    if len(turns) > max(6, math.ceil(distances[-1] * 0.7)):
        raise ValueError("Use a smoother support curve with fewer sharp knots")
    return Ribbon(
        line,
        tuple(map(tuple, local.tolist())),
        tuple(distances.tolist()),
        tuple(map(tuple, normals.tolist())),
        tuple(origin.tolist()),
        tuple(turns.tolist()),
        tuple(cuts.tolist()),
        reserve,
        walk,
    )


@dataclass(frozen=True)
class Plan:
    rail: Ribbon
    family: str
    seed: int
    side: int
    width: float
    planted: bool
    detail: str
    bays: int
    posts: tuple

    @property
    def length(self):
        return self.rail.station[-1]

    @property
    def front(self):
        return self.width - BACK

    @property
    def line(self):
        return self.rail.line

    @property
    def reserve(self):
        return self.rail.reserve

    @property
    def walk(self):
        return self.rail.walk

    @cached_property
    def seats(self):
        slots = []
        x, y = self.rail.origin
        for anchor in self.posts:
            for dx in (-0.48, 0.48):
                u, v, _ = self.rail.point(anchor + dx, 0.446)
                a, b, _ = self.rail.point(anchor + dx, 0.546)
                slots.append(Seat(x + u, y + v, 0.463, math.degrees(math.atan2(b - v, a - u))))
        return tuple(slots)

    @cached_property
    def _base(self):
        from .draw import lower

        return lower(self)

    @cached_property
    def _canopy(self):
        from .draw import upper

        return upper(self)

    @property
    def solids(self):
        return self._base.footprint

    @property
    def roof(self):
        return self._canopy.footprint

    @property
    def bounds(self):
        return self._base.low, self._canopy.high

    @property
    def bands(self):
        return tuple(
            (layer.low, layer.high, layer.footprint) for layer in (self._base, self._canopy)
        )

    @property
    def triangles(self):
        return self._base.visible + self._canopy.visible

    @property
    def collision_triangles(self):
        return self._base.solid + self._canopy.solid


def plan(
    xy, *, family="sail", seed=0, side=1, width=4.4, planted=False, detail="standard", max_bays=8
):
    """An open planar support line. Side +1 faces left, −1 faces right."""
    if type(side) is not int or side not in (-1, 1):
        raise ValueError("Expected side +1 or -1")
    if not 3.30 <= width <= 5.80:
        raise ValueError("Expected a total canopy width in [3.30, 5.80] m")
    if family not in FAMILIES or detail not in DETAILS:
        raise ValueError("Unknown family or detail setting")
    if type(max_bays) is not int or not 1 <= max_bays <= 12:
        raise ValueError("Choose one to twelve bays per exported group")
    run = ribbon(xy, float(width), side)
    length = run.station[-1]
    if not 5.80 <= length <= MAX_SPAN * max_bays + 0.000001:
        raise ValueError("Run outside length budget, shorten or split the path")
    count = min(max_bays, max(1, math.ceil(length / MAX_SPAN - 1e-7), round(length / 8.68)))
    posts = tuple(float(x) for x in np.linspace(END, length - END, count + 1))
    return Plan(run, family, int(seed), side, float(width), bool(planted), detail, count, posts)
