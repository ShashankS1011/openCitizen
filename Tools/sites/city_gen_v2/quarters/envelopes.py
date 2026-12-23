"""Height-aware right-of-way, pedestrian and structural surveys of Meridian.

An Atlas indexes one measured reserve.Site. Its block() method uses the source
block_id, never the incidental order in the terrace table. Block geometry is XY
in the chosen plan.Axis and heights are relative to the terrace. Atlas geometry
and Volume use site XY and absolute Z, in metres throughout.
"""

from __future__ import annotations

from collections import OrderedDict
from copy import copy
from dataclasses import dataclass, replace
from functools import cached_property
import json
import math

import numpy as np
import shapely as s

from . import network, plan, renewal, renewal_space, terrain
from ._envelope_geometry import ApronGround, Assets, Chunks, stair_clear
from ._envelope_rules import Approaches, SOLID, SWEPT, Zones, civic, mouths, moving

Axis = plan.Axis
SITE = Axis(0.0, 0.0, 0.0)
_HEAD = terrain.HEAD
_R = terrain.CLEAR
_GUARD = terrain.GUARD


def _finite(*values):
    if not all(map(math.isfinite, values)):
        raise ValueError("A finite measurement is required")


def _band(low, high, clear=0.0):
    _finite(low, high, clear)
    if low > high or clear < 0:
        raise ValueError("Reversed heights or negative clearance")


def _area(shape):
    if (
        not isinstance(shape, (s.Polygon, s.MultiPolygon))
        or shape.is_empty
        or shape.has_z
        or not shape.is_valid
        or shape.area <= 0
    ):
        raise ValueError("Expected a valid nonempty 2D footprint")


def _polygon(shape):
    if shape.is_empty:
        return s.Polygon()
    if isinstance(shape, (s.Polygon, s.MultiPolygon)):
        return shape
    return shape.buffer(0.0)


def _union(shapes):
    rows = list(shapes)
    if not rows:
        return s.Polygon()
    return rows[0] if len(rows) == 1 else s.union_all(rows)


def _footprint(faces, plot, low, high, radius=0.0):
    # Reuse the survey's fixed-grid weld and explicit degenerate line/point
    # preservation. A floating union can split nearly coincident rim edges.
    return terrain.footprint(faces, 0.0, plot, low, high, radius)


def _offset(g, r):
    if not r or g.is_empty:
        return g
    # Enclose the true circular caps despite tessellation.
    return g.buffer(r / math.cos(math.pi / 32), quad_segs=8)


@dataclass(frozen=True)
class Volume:
    """An occupied absolute site prism, e.g. a prior building or bridge."""

    shape: s.Polygon | s.MultiPolygon
    low: float
    high: float
    tag: str = "building"

    def __post_init__(self):
        _area(self.shape)
        _band(self.low, self.high)
        if not isinstance(self.tag, str) or not self.tag.strip():
            raise ValueError("A committed volume needs an identifier")


@dataclass(frozen=True)
class Edge:
    """Boundary run, with a unit inward normal (u,v) in the block frame."""

    index: int
    a: tuple
    b: tuple
    u: float
    v: float

    @property
    def line(self):
        return s.LineString([self.a, self.b])

    @property
    def length(self):
        return math.dist(self.a, self.b)

    @property
    def tangent(self):
        return self.v, -self.u

    @property
    def normal(self):
        return self.u, self.v


@dataclass(frozen=True)
class Entry:
    """Physical stair axis, clearance and measured connection into the terrace."""

    index: int
    x: float
    y: float
    u: float
    v: float
    width: float
    toe: tuple
    rise: float
    source: str = "terrace_access"
    seed: tuple | None = None
    landing: float = 0.0

    course: tuple = ()
    retained_step: bool = False

    def at(self, distance):
        return self.x + distance * self.u, self.y + distance * self.v

    @property
    def mouth(self):
        dx, dy = self.v * self.width * 0.5, -self.u * self.width * 0.5
        return s.LineString([(self.x - dx, self.y - dy), (self.x + dx, self.y + dy)])

    @property
    def ray(self):
        return s.LineString([self.at(0.0), self.at(1.16)])

    @property
    def approach(self):
        path = [tuple(q[:2]) for q in self.course] if self.course else [self.toe, self.at(0.0)]
        return s.LineString([*path, self.at(1.16)])


@dataclass(frozen=True)
class Door:
    """Registered original interior and its outward-facing approach."""

    building: str
    key: str
    x: float
    y: float
    z: float
    u: float
    v: float
    route: tuple


class _Window:
    """Reuse spatial lookups across successive height bands of the same lot."""

    def __init__(self, atlas, zone, grade=None):
        self.atlas = atlas
        self.zone = zone
        self.grade = grade
        self.assets = atlas.assets.nearby(zone)
        self.static = atlas.static.nearby(zone)
        self.committed = atlas._committed.nearby(zone)
        self.cache = OrderedDict()

    @cached_property
    def faces(self):
        return self.atlas.chunks.faces(self.zone)

    @cached_property
    def bounds(self):
        z = self.faces[:, :, 2]
        return z.min(1), z.max(1)

    def terrain(self, low, high):
        a, b = self.bounds
        keep = (a <= high) & (b >= low)
        if self.grade is not None:
            # A bearing at grade is intentional. Exempt only its flat cap and
            # the 22 mm perimeter coping. Foundations still test below grade.
            keep &= (b > self.grade + 0.024) | (a < self.grade - 0.024)
            if low >= self.grade - _GUARD:
                keep &= b > self.grade + 0.024
        if not keep.any():
            return s.Polygon()
        g = _footprint(self.faces[keep], self.zone, low, high)
        # Preserve collapsed walls and points under polygon difference.
        return g.buffer(0.003, quad_segs=3)

    @cached_property
    def has_traffic(self):
        routes = self.atlas.routes
        return any(routes.use[i] in SWEPT for i in routes.tree.query(self.zone))

    def layers(self, low, high, precise=False, physical=False):
        key = (low, high, precise, physical)
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        atlas = self.atlas
        low -= _GUARD
        high += _GUARD
        masks = atlas.static.masks(self.static, low, high, SOLID if physical else None)
        masks.update(atlas._committed.masks(self.committed, low, high))
        assets = atlas.assets.layer(self.assets, low, high, precise)
        if len(assets):
            masks["asset"] = _union(assets)
        if not physical or self.has_traffic:
            for role, g in atlas.routes.masks(self.zone, low, high).items():
                if not physical or role in SWEPT:
                    masks[role] = g
        if not physical:
            g = self.terrain(low, high)
            if not g.is_empty:
                masks["terrain"] = g
        self.cache[key] = masks
        if len(self.cache) > 6:
            self.cache.popitem(last=False)
        return masks


def _mask(layers, limit, clear):
    if not layers:
        return s.Polygon()
    # Clip the affected neighbourhood before buffering long line networks.
    obstacle = _union(layers.values()).intersection(limit)
    return _offset(obstacle, clear)


def _commit(values):
    if any(not isinstance(v, Volume) for v in values):
        raise TypeError("Expected Volume values in absolute site coordinates")
    return Zones(("committed/" + v.tag, v.shape, v.low, v.high) for v in values)


class Atlas:
    """One immutable survey shared by all lots of a renewal selection."""

    def __init__(self, site, *, committed=(), catalogue=None, precise=False, regraded=None):
        if catalogue is None:
            catalogue = json.loads(renewal.CATALOGUE.read_bytes())
        self.site = site
        self.precise = precise
        self.committed = tuple(committed)
        self._committed = _commit(self.committed)
        self.assets = Assets(site, catalogue)
        self.doors = json.loads(renewal.ENVELOPES.read_bytes())["envelopes"]
        self.door_index = s.STRtree(s.points([q["door_world_xyz"][:2] for q in self.doors]))
        self.static = Zones(civic(site, catalogue))
        self._base = Chunks(site.hosts, overrides=site.ground_proxies)
        self._set_approaches(dict(regraded or {}))

    def with_regraded(self, regraded):
        """Replace the repair selection for a new snapshot sharing this site."""
        result = copy(self)
        result._set_approaches(dict(regraded))
        return result

    def _set_approaches(self, regraded):
        self.stairs = mouths(self.site, regraded)
        self.chunks = ApronGround(self._base, self.stairs) if regraded else self._base
        self.routes = renewal_space.Corridors(moving(self.site, self.stairs, self.doors))
        self.approaches = Approaches(self.stairs, self.assets, self.static)
        self.blocked = self.approaches.blocked | self.approaches.contacts(self._committed)

    def with_committed(self, volumes):
        """Add a batch without rebuilding surveys or mutating existing blocks."""
        result = copy(self)
        result.committed = self.committed + tuple(volumes)
        result._committed = _commit(result.committed)
        result.blocked = self.approaches.blocked | self.approaches.contacts(result._committed)
        return result

    def block(self, bid, axis=None):
        return Block(self, bid, axis)

    def masks(self, outline, low, high, *, clear=0.0, precise=None):
        """Absolute-space conflicts clipped to a survey window, by use.

        Includes the ground itself. Use Block for a foundation intended to
        meet a known terrace. Spans between sites can use this method directly.
        """
        _area(outline)
        _band(low, high, clear)
        zone = _offset(outline, max(0.02, clear + 0.01))
        layers = _Window(self, zone).layers(low, high, self.precise if precise is None else precise)
        result = {}
        for role, g in sorted(layers.items()):
            overlap = _offset(g.intersection(zone), clear).intersection(outline)
            if not overlap.is_empty:
                result[role] = overlap
        return result

    def conflicts(self, volume, *, clear=0.0, precise=None):
        """Intersect an absolute Volume with existing solids and protected uses."""
        return self.masks(volume.shape, volume.low, volume.high, clear=clear, precise=precise)

    def free(self, outline, low, high, *, clear=0.08, precise=None):
        """Absolute empty space for elevated spans. Does not promise support."""
        _area(outline)
        _band(low, high, clear)
        zone = _offset(outline, max(0.02, clear + 0.01))
        layers = _Window(self, zone).layers(low, high, self.precise if precise is None else precise)
        return _polygon(outline.difference(_mask(layers, zone, clear)))


class Block:
    """Local multi-storey site context. Derive expensive surfaces only on demand."""

    def __init__(self, atlas, bid, axis):
        self.atlas = atlas
        self.bid = bid
        site = atlas.site
        self.index = site.by_id[bid]
        self.block = site.blocks[self.index]
        self.z = self.block["z"]
        self.district = self.block["district"]
        self.axes = tuple(plan.axes(site, self.index))
        self.axis = self.axes[0] if axis is None else axis
        _finite(self.axis.x, self.axis.y, self.axis.angle)
        self.site_plot = site.poly[self.index]
        self.plot = self.local(self.site_plot)

    def local(self, shape):
        return self.axis.local_geometry(shape)

    def global_geometry(self, shape):
        return self.axis.global_geometry(shape)

    def volume(self, shape, low, high, tag="building"):
        """Convert a local shape and grade-relative heights to a site Volume."""
        return Volume(self.global_geometry(shape), low + self.z, high + self.z, tag)

    @cached_property
    def edges(self):
        out = []
        for p in s.get_parts(self.plot):
            ring = list(p.exterior.coords)
            if not p.exterior.is_ccw:
                ring.reverse()
            for a, b in zip(ring, ring[1:]):
                d = math.dist(a, b)
                if d > 0:
                    out.append(Edge(len(out), a, b, (a[1] - b[1]) / d, (b[0] - a[0]) / d))
        return tuple(out)

    @cached_property
    def surface(self):
        """Bearing from the actual clipped top triangles, including stair cuts."""
        support = network.bearing(self.block)
        return _polygon(self.local(self.site_plot.intersection(support)))

    @cached_property
    def _window(self):
        return _Window(self.atlas, _offset(self.site_plot, 1.0), self.z)

    def _layers(self, low, high, clear, precise):
        _band(low, high, clear)
        w = (
            self._window
            if clear <= 0.98
            else _Window(self.atlas, _offset(self.site_plot, clear + 0.02), self.z)
        )
        return w.layers(
            self.z + low, self.z + high, self.atlas.precise if precise is None else precise
        ), w.zone

    def masks(self, low, high, *, clear=0.0, precise=None):
        """Local exclusion polygons clipped to this plot. Includes absent support."""
        layers, limit = self._layers(low, high, clear, precise)
        out = {}
        for role, g in sorted(layers.items()):
            local = self.local(_offset(g.intersection(limit), clear))
            overlap = _polygon(local.intersection(self.plot))
            if not overlap.is_empty:
                out[role] = overlap
        missing = _polygon(self.plot.difference(self.surface))
        if not missing.is_empty:
            out["unsupported"] = missing
        return out

    def setback(self, inset=0.2, setbacks=None):
        """Apply metric setbacks. Entries override the default by edge.index."""
        widths = dict(setbacks or {})
        _finite(inset, *widths.values())
        if inset < 0 or any(v < 0 for v in widths.values()):
            raise ValueError("Negative site setback")
        if not widths:
            return _offset(self.surface, -inset)
        edges = self.edges
        if set(widths) - set(range(len(edges))):
            raise ValueError("Unknown boundary edge")
        smallest = min(inset, min(widths.values()))
        area = _offset(self.surface, -smallest)
        clips = [
            _offset(e.line, widths.get(e.index, inset))
            for e in edges
            if widths.get(e.index, inset) > smallest
        ]
        if smallest < inset:
            clips.append(_offset(self.plot.difference(self.surface), inset))
        return _polygon(area.difference(_union(clips)))

    def free(self, low, high, *, inset=0.2, clear=0.08, setbacks=None, precise=None):
        """Buildable support at every elevation of a closed relative band.

        Output is a footprint limit. Upper plates still need a load path, stairs
        and a viable public connection supplied by the urban plan.
        """
        layers, limit = self._layers(low, high, clear, precise)
        base = self.setback(inset, setbacks)
        closed = self.local(_mask(layers, limit, clear))
        return _polygon(base.difference(closed))

    def _fixed(self, low, high):
        # Walk, toe and bearing tests use the same verified height sections
        # as the buildable bands. Unknown assets keep their full boxes.
        layers = self._window.layers(self.z + low, self.z + high,
                                     precise=self.atlas.precise, physical=True)
        return self.local(_union(layers.values()))

    @cached_property
    def _ground_cut(self):
        return self.local(
            _footprint(self._window.faces, self.site_plot, self.z + terrain.STEP, self.z + _HEAD, _R)
        )

    @cached_property
    def ground(self):
        """Clear floor, before pedestrian erosion or new construction."""
        return self.paving_at(.15)

    @cached_property
    def _paving_cut(self):
        """Meet shallow, raised treads flush. Keep wall and ramp clearances."""
        cut = self._ground_cut
        if cut.is_empty:
            return cut
        # A 3 mm offset around the tread itself leaves a slit all the way
        # down to the old slab. Only join upward surfaces within 10 cm of
        # step height and no steeper than 1:20. Leave bearing holes, bare
        # vertical edges and steep descents on the original survey.
        faces = self._window.faces
        normals = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
        shallow = np.hypot(normals[:, 0], normals[:, 1]) < normals[:, 2] * .05
        low = self.z + terrain.STEP
        treads = _polygon(self.local(_footprint(faces[shallow], self.site_plot, low, low + .10)))
        if treads.is_empty:
            return cut.buffer(.003, quad_segs=3)
        # Independently clipped edges can differ by two 0.1 mm weld cells.
        # Match those faces to the guard only. Keep the exact cut underneath.
        guard = cut.difference(treads.buffer(.0002, quad_segs=3)).buffer(.003, quad_segs=3)
        return _union((guard, _polygon(cut)))

    def paving_at(self, clearance):
        """Bearing for a floor which can cover fittings below clearance."""
        if not 0. <= clearance <= terrain.STEP:
            raise ValueError("Raised paving must stay within one step of grade")
        fixed = self._fixed(clearance, 2.31)
        return _polygon(self.surface.difference(fixed).difference(self._paving_cut))

    @cached_property
    def _walls(self):
        return _offset(self._fixed(terrain.STEP, _HEAD), _R)

    def covered_walk(self, origin):
        """Walk out from under a retained canopy without freeing land to build.

        A single convex envelope can span posts on both sides of an arcade.
        Only for an exit inside that envelope, try its paired collision faces.
        Keep every neighbouring reservation and the normal public walk intact.
        """
        if not self.atlas.precise:
            return None
        from ..walkin_survey import read_triangles

        assets = self.atlas.assets
        ids = self._window.assets
        start = s.Point(self.axis.xy(*origin))
        low, high = self.z + terrain.STEP, self.z + _HEAD
        opened = {}
        for i in ids[s.covers(assets.shapes[ids], start)]:
            key, row = assets.site.rows[i]
            # Assets only registers proxies beside digest-checked sources.
            if key not in assets.collision or len(row) != 6:
                continue
            if assets.low[i] > high or assets.high[i] < low:
                continue
            x, y, z, yaw = row[2:]
            axis = Axis(x, y, yaw)
            faces = read_triangles(assets.collision[key].read_bytes())
            walls = terrain.footprint(faces, self.z-z, axis.local_geometry(self.site_plot),
                                      terrain.FLOOR + terrain.SHOE - _GUARD, _HEAD + _GUARD, _R)
            solid = axis.global_geometry(walls)
            if not solid.dwithin(start, _R):
                opened[i] = solid
        if not opened:
            return None
        masks = dict(self._window.layers(low, high, precise=True, physical=True))
        keep = ids[~np.isin(ids, list(opened))]
        others = assets.layer(keep, low-_GUARD, high+_GUARD, True)
        masks["asset"] = _union([*others, *opened.values()])
        walls = self.local(_union(masks.values())).union(self._ground_cut)
        floor = _offset(self.surface, -_R).difference(_offset(walls, _R))
        return next((p for p in s.get_parts(floor) if p.covers(s.Point(origin))), None)

    @cached_property
    def walk(self):
        """Centres of pedestrians who may step over normal low curbs."""
        walls = _offset(self._ground_cut, _R + 0.0001)
        base = _offset(self.surface, -_R)
        return _polygon(base.difference(self._walls).difference(walls))

    @cached_property
    def flat_walk(self):
        """Stricter fixed-height authored routes, including rounded toe clearance."""
        foot = terrain.FLOOR + terrain.SHOE
        toe = math.sqrt(terrain.RADIUS**2 - (foot + terrain.RADIUS - terrain.STEP) ** 2) + 0.005
        low = _offset(self._fixed(foot - _GUARD, terrain.STEP), toe)
        ground = _footprint(
            self._window.faces, self.site_plot, self.z + foot - _GUARD, self.z + terrain.STEP, toe
        )
        return _polygon(self.walk.difference(low).difference(_offset(self.local(ground), toe + 0.0001)))

    @cached_property
    def landings(self):
        """All measured stairs, including those with an obstructed landing."""
        out = []
        for j, row in enumerate(self.atlas.stairs.get(self.bid, ())):
            start = row["terrace"]
            end = row["pavement"]
            d = math.dist(start[:2], end[:2])
            if d <= 0.02:
                continue
            x, y = self.local(s.Point(start[:2])).coords[0]
            a, b = self.local(s.Point(end[:2])).coords[0]
            out.append(
                Entry(
                    j,
                    x,
                    y,
                    (x - a) / d,
                    (y - b) / d,
                    row["width_m"],
                    (a, b),
                    start[2] - end[2],
                    landing=row.get("landing", 0.0),
                    retained_step=bool(getattr(row.get("sleeve"), "cut", 0.0)),
                    course=tuple(
                        (*self.local(s.Point(p[:2])).coords[0], p[2] - self.z) for p in row["course"]
                    ),
                )
            )
        return tuple(out)

    @cached_property
    def doors(self):
        """Registered interior thresholds on this lot, including occupied hosts."""
        result = []
        for index in sorted(self.atlas.door_index.query(self.site_plot, predicate="intersects")):
            row = self.atlas.doors[index]
            a = math.radians(row["door_facing_yaw_deg"] - self.axis.angle)

            def point(p):
                return (*self.local(s.Point(p[:2])).coords[0], p[2] - self.z)

            result.append(
                Door(
                    row["building_id"],
                    row["part_id"],
                    *point(row["door_world_xyz"]),
                    math.cos(a),
                    math.sin(a),
                    tuple(map(point, row["route_to_pavement"])),
                )
            )
        return tuple(result)

    @cached_property
    def exterior(self):
        """Indices with a clear stair run, including the pavement end."""
        rows = self.atlas.stairs.get(self.bid, ())
        if not rows:
            return frozenset()
        depth = max(math.dist(row["pavement"][:2], row["terrace"][:2]) for row in rows)
        faces = self.atlas.chunks.faces(_offset(self.site_plot, depth + _R + 0.01))
        bounds = faces.min(1), faces.max(1)
        return frozenset(
            j
            for j, row in enumerate(rows)
            if (self.bid, j) not in self.atlas.blocked and stair_clear(faces, row, bounds, check_steps=True)
        )

    def _entries(self, floor, closed):
        if floor.is_empty:
            return
        for p in self.landings:
            if p.width < 2 * _R or p.index not in self.exterior:
                continue
            ray = p.ray
            if closed.intersects(ray):
                continue
            # The stair's own final tread can overlap the outer edge by a
            # few cm. Seed on the first *interval* of usable interior floor.
            # A point contact at a sidewalk corner is not an entrance.
            parts = s.get_parts(floor.intersection(ray))
            spans = [q for q in parts if q.length > 0.005]
            if not spans:
                continue
            piece = min(spans, key=lambda q: q.distance(s.Point(p.x, p.y)))
            seed = piece.interpolate(0.5, normalized=True)
            if not floor.contains(seed):
                continue
            path = s.LineString([(p.x, p.y), seed.coords[0]])
            if self._rims.intersects(path):
                continue
            yield replace(p, seed=seed.coords[0])

    @cached_property
    def _rims(self):
        return self._ground_cut.buffer(0.003, quad_segs=3)

    @cached_property
    def entries(self):
        """Accessible inward stairs only. Every seed lies inside walk."""
        return tuple(self._entries(self.walk, self._walls))

    def reachable(self, obstacles=(), *, flat=False):
        """Pedestrian centres still connected to a public entrance.

        Obstacles are unexpanded local solids intersecting the pedestrian band.
        Count neither isolated islands nor a clear patch beyond a blocked stair.
        """
        floor = self.flat_walk if flat else self.walk
        if isinstance(obstacles, s.Geometry):
            obstacles = [obstacles]
        blockers = _offset(_union(obstacles), _R)
        if blockers.is_empty and not flat:
            entries = self.entries
        else:
            floor = _polygon(floor.difference(blockers))
            entries = tuple(self._entries(floor, self._walls.union(blockers)))
        if not entries or floor.is_empty:
            return s.Polygon()
        points = s.points([p.seed for p in entries])
        parts = s.get_parts(floor)
        _, active = s.STRtree(parts).query(points, predicate="within")
        return _polygon(_union(parts[np.unique(active)]))
