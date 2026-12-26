"""Street sites shared by every edition, from measured thresholds, in site metres."""

from __future__ import annotations

from dataclasses import dataclass
from math import atan2, cos, degrees, hypot, radians, sin

import numpy as np
from scipy.spatial import cKDTree
import shapely as s
from shapely.geometry import shape

from ...quarters.plan import Axis
from .. import street_trade
from . import modules


def parts(g):
    if hasattr(g, "geoms"):
        for child in g.geoms:
            yield from parts(child)
    elif g.area > 0.36:
        yield g


def pad(g, d):
    return s.buffer(g, d, quad_segs=3)


def union(geoms):
    return s.union_all(geoms, grid_size=0.002)


def contact_knots(routes):
    """Keep exactly the live, exposed part of each retained row. No kerb samples."""
    points = {}
    for role, ident, group in routes:
        if role == "lane":
            allowed = range(len(group))
        elif role in ("through",):
            allowed = (0, -1)
        elif role in ("gate", "lobby", "contact"):
            allowed = (-1,)
        elif role in ("room", "counter"):
            allowed = (0,)
        elif role == "street":
            continue
        else:
            raise ValueError(("Unknown municipal path", role))
        for i in allowed:
            pt = tuple(group[i])
            points.setdefault(pt, set()).add(role)
    return points


@dataclass(frozen=True)
class Anchor:
    axis: Axis
    length: float
    kind: str


def walls(parcels):
    # Keep the owner and direction in the local frame, not the lot's north.
    for p in parcels:
        a = p.axis
        yield Anchor(a.subframe(0.0, -p.depth * 0.5), p.width, p.kind)
        for side in (-1.0, 1.0):
            yield Anchor(
                a.subframe(p.width * 0.5 * side, 0.0, side * 90.0), p.depth, "flank"
            )
        if not p.through:
            yield Anchor(a.subframe(0.0, p.depth * 0.5, 180.0), p.width, "rear")


def directions(routes):
    for kind, _, pts in routes:
        if kind not in ("gate", "lobby", "lane"):
            continue
        for a, b in zip(pts, pts[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = hypot(dx, dy)
            if length < 2.8:
                continue
            yield Anchor(
                Axis((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, degrees(atan2(dy, dx))),
                length,
                "street",
            )


def _layer(template, name):
    return s.make_valid(shape(template["layers"][name]))


def _important(foot, parcels):
    # Leave the central opening of every business free even if its route
    # was not accepted. Side approaches at the corner of an arcade also count.
    for p in parcels:
        if p.route or p.kind in ("hall", "garden"):
            yield p.path
        else:
            yield p.axis.box(-1.36, -p.depth * 0.5 - 2.18, 1.36, -p.depth * 0.5 + 0.08)
            if p.through:
                yield p.axis.box(
                    -1.18, p.depth * 0.5 - 0.08, 1.18, p.depth * 0.5 + 1.98
                )
    for x in (foot.court, foot.strip):
        if x is not None:
            yield x


def _avenues(edition, template):
    roads = modules.entrances(edition, template)
    return [(a.xy(0.5 * n, 0.0), n) for a, n in modules.centreline(roads) if n > 4.5]


class Lot:
    def __init__(
        self, edition, foot, parcels, plan, job, routes, shadows, palette, *, ceiling=()
    ):
        self.edition = edition
        self.id = edition.block
        if (
            foot.block != self.id
            or plan["bid"] != edition.source
            or job["bid"] != edition.source
        ):
            raise ValueError("Wrong block or inherited plan")
        self.foot = foot
        self.plan = plan
        self.palette = palette
        self.stock = modules.inventory(edition, job)
        self.base = Axis(*edition.focus, foot.orientation)
        self.wall = list(walls(parcels))
        self.road = list(directions(routes))
        knots = contact_knots(routes)
        self.points = np.array(list(knots), float).reshape(-1, 3)
        self.people = [knots[p] for p in knots]
        self.index = cKDTree(self.points[:, :2])
        self.z = round(foot.level + 0.020, 5)
        self.rise = edition.rise
        self.family = edition.family
        self.received = edition.project(
            _layer(plan, "buildings").difference(_layer(plan, "retained"))
        )
        self.squares = edition.project(
            union([_layer(plan, k) for k in ("courts", "gardens", "water", "service")])
        )
        self.guide = _avenues(edition, plan)
        self.guide_index = cKDTree(
            np.asarray([p for p, n in self.guide]).reshape(-1, 2)
        )
        self.ideas = {}
        for role, source in self.stock.items():
            self.ideas[role] = cKDTree([(a.x, a.y) for _, a in source])
        # A bay is allowed in a gap on the other side of the street.
        # The measured connection is allowed to cross that street.
        high, shelter, low, busy, old = shadows
        route_lines = [
            s.LineString([p[:2] for p in points])
            for _kind, _id, points in routes
            if len(points) > 1
        ]
        walks = [pad(v, 1.07) for v in route_lines]
        fixed = union([busy, *walks, *_important(foot, parcels)])
        self.keep = fixed
        terrain = s.set_precision(foot.land, 0.0)
        self.travel = terrain.difference(pad(low, 0.045))
        self.plots = []
        street = terrain.difference(fixed)
        for j, layer in enumerate((high, shelter, low)):
            if ceiling:
                extra = [
                    geo for bottom, geo in ceiling if bottom <= (14.4, 5.62, 2.62)[j]
                ]
                if extra:
                    layer = union([layer, *extra])
            domain = street.difference(pad(layer, 0.20))
            s.prepare(domain)
            self.plots.append(domain)
        s.prepare(self.travel)
        self.walkable = pad(self.travel, -0.423)
        s.prepare(self.walkable)
        self.target = modules.programme(edition, plan, self.plots[0].area, self.stock)
        self._picked = []
        self._rows = []
        self._paths = []
        self._front = []
        self.clear = {}
        self.visits = 0

    def seats(self):
        return self._rows

    def restrict(self, cover, apron, access, item):
        self._rows.append(item)
        shell = pad(cover, 0.132)
        if apron is not None:
            shell = shell.union(apron)
        s.prepare(shell)
        self._picked.append(shell)
        if access is not None:
            self._paths.append(pad(access, 0.66))
            self.visits += 1
        if apron is not None:
            self._front.append(apron)
        self.clear.clear()

    def blocked(self, shape):
        return any(p.intersects(shape) for p in self._picked) or any(
            p.intersects(shape) for p in self._paths
        )

    def gap(self, role):
        layer = modules.SIZES[role].height
        if layer not in self.clear:
            empty = self.plots[layer]
            if self._picked:
                empty = empty.difference(union([*self._picked, *self._paths]))
            self.clear[layer] = empty
        return self.clear[layer]

    def connect(self, a, size, turn):
        """Choose a nearby route with an unbroken sightline from the threshold."""
        x, y = a.xy(0.0, size.aisle)
        if not len(self.points) or not s.contains_xy(self.walkable, x, y):
            return
        distances, indices = self.index.query(
            (x, y), k=min(22, len(self.points)), distance_upper_bound=26.0
        )
        for d, k in zip(np.atleast_1d(distances), np.atleast_1d(indices)):
            if k >= len(self.points) or d < 0.76:
                continue
            px, py, pz = self.points[k]
            if abs(pz - self.z) > 0.21:
                continue
            ux, uy = a.rotation
            # Bend only across the free forecourt. A connection that runs
            # through the rear of its own building is never a shortcut.
            if -(px - x) * uy + (py - y) * ux > 0.026:
                continue
            line = s.LineString([(x, y), (px, py)])
            if not self.walkable.covers(line):
                continue
            if any(p.dwithin(line, 0.53) for p in self._picked):
                continue
            return tuple(self.points[k]), line

    def desire(self, role, x, y):
        """Keep the site closest to the same use on the original plan."""
        if role in self.ideas:
            d, _ = self.ideas[role].query((x, y))
        else:
            d, _ = self.guide_index.query((x, y))
        return min(45.0, d)
