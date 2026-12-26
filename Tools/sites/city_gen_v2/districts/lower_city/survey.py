"""Find candidate street-level facades and undercrofts in a *built* district.

Call scan(layout, folders=folders) on the final in-memory architecture, with
the same GLB overrides as the walk verifier. Coordinates follow street_edges.
Y increases into the terrace. Fronts reserve 20 cm for relief. Rooms are
overlapping options at two depths, exclusive of a 22 cm rear construction
joint. Never combine allocations until checking their plan()s for overlaps.

A result describes clearance, not a walk, a structural design or permission
to cut the host. A real aperture requires coordinated cuts to both the visual
and collision ground, intact upper floors and a replay of the signed walks.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import json
from math import ceil

import numpy as np
import shapely as s

from ...quarters import survey
from ...urban_blocks.plans import Axis
from ...urban_blocks.verify.geometry import Triangles
from .._walk_scene import rotation
from ..crossings_traffic import Traffic
from ..footings.clearance import legs
from ..roadside.stock import Stock
from ..street_edges.survey import Map

# Space in front of the relief, open even on a 2 m pavement. The grade
# reference line stays outside the projecting coping on the deck above.
TOE = -0.36
SILL_LINE = -0.225
FRONT = 0.20
WALK = 1.60
HEAD = 0.45
SILL = 0.18
BACK = 0.22
MARGIN = 0.10
DEPTHS = (4.0, 6.0)


@dataclass(frozen=True)
class Span:
    """One unbroken length. Profile knots are (local x, absolute street z).

    left and right are measured at TOE. sill_left and sill_right are the
    corresponding heights on SILL_LINE, just clear of the overhanging lip.
    hosts identifies every paired ground asset on the actual backing face.
    """

    bid: int
    edge: int
    zone: str
    axis: Axis
    z: float
    x0: float
    x1: float
    left: float
    right: float
    pavement: float
    depth: float
    profile: tuple[tuple[float, float], ...]
    sill_left: float
    sill_right: float
    hosts: tuple[str, ...]

    @property
    def width(self):
        return self.x1 - self.x0

    @property
    def drop_left(self):
        return self.z - self.left

    @property
    def drop_right(self):
        return self.z - self.right

    @property
    def midframe(self):
        return self.axis.subframe((self.x0 + self.x1) * 0.5, 0.0)

    @property
    def area(self):
        return sum(
            (b - a) * (self.z - (z0 + z1) * 0.5) for (a, z0), (b, z1) in zip(self.profile, self.profile[1:])
        )

    def floor(self, x):
        return np.interp(x, *zip(*self.profile))

    def plan(self):
        """Padded footprint, including both side piers."""
        return self.axis.box(
            self.x0 - MARGIN, -FRONT, self.x1 + MARGIN, self.depth + BACK if self.depth else 0.0
        )


@dataclass(frozen=True, order=True)
class Conflict:
    """At least one obstruction in [x0,x1]. Depth 0 affects every option."""

    bid: int
    edge: int
    depth: float
    reason: str
    source: str
    x0: float
    x1: float


@dataclass
class Report:
    fronts: list[Span]
    rooms: list[Span]
    conflicts: list[Conflict]


def _merge(spans, gap=1e-5):
    start = end = -np.inf
    for a, b in sorted(spans):
        if a > end + gap:
            if np.isfinite(end):
                yield start, end
            start = a
        end = max(end, b)
    if np.isfinite(end):
        yield start, end


def _free(left, right, blocked):
    for a, b in _merge(blocked):
        if a > left:
            yield left, min(right, a)
        left = max(left, b)
        if left >= right:
            return
    if left < right:
        yield left, right


def _clip(t, planes):
    """Clip triangles against inward half-spaces, retaining their real X extents.

    A long sloping triangle may only cut one corner of a recessed bay. AABB
    extents alone would lose the entire street. Split a clipped quad into two
    triangles and carry them both into the next plane.
    """
    for nx, ny, nz, h in planes:
        if not len(t):
            break
        d = t @ np.array([nx, ny, nz]) + h
        inside = d >= 0
        n = inside.sum(1)
        if np.all(n == 3):
            continue
        mixed = (n == 1) | (n == 2)
        pieces = [t[n == 3]]
        if mixed.any():
            one = n[mixed] == 1
            k = (inside[mixed] == one[:, None]).argmax(1)
            order = (k[:, None] + [0, 1, 2]) % 3
            i = np.arange(len(k))[:, None]
            tri = t[mixed][i, order]
            f = d[mixed][i, order]
            cut = tri[:, :1] + (tri[:, 1:] - tri[:, :1]) * (f[:, :1] / (f[:, :1] - f[:, 1:]))[:, :, None]
            # The unique vertex is either kept on its own side of the plane,
            # or cut off, leaving the opposite two vertices and a pair of cuts.
            pieces.append(np.stack((tri[:, 0], cut[:, 0], cut[:, 1]), 1)[one])
            pieces.append(np.stack((tri[:, 1], tri[:, 2], cut[:, 1]), 1)[~one])
            pieces.append(np.stack((tri[:, 1], cut[:, 1], cut[:, 0]), 1)[~one])
        t = np.concatenate(pieces)
    return t


def _intervals(t, x0, x1, y0, y1, bottom, top):
    """Project actual intersections with a (possibly pitched) prism onto X."""
    b, m = bottom
    c, n = top
    if not len(t):
        return []
    x, y, z = t.transpose(2, 0, 1)
    keep = (
        (x.min(1) <= x1)
        & (x.max(1) >= x0)
        & (y.min(1) <= y1)
        & (y.max(1) >= y0)
        & ((z - m * x).max(1) >= b)
        & ((z - n * x).min(1) <= c)
    )
    faces = _clip(t[keep], [(0, 1, 0, -y0), (0, -1, 0, y1), (-m, 0, 1, -b), (n, 0, -1, c)])
    if not len(faces):
        return []
    xs = faces[:, :, 0]
    lo = np.maximum(x0, xs.min(1))
    hi = np.minimum(x1, xs.max(1))
    ok = lo <= hi
    if not ok.any():
        return []
    lo, hi = lo[ok], hi[ok]
    order = np.argsort(lo)
    lo, hi = lo[order], np.maximum.accumulate(hi[order])
    starts = np.r_[0, np.flatnonzero(lo[1:] > hi[:-1] + 1e-6) + 1]
    return list(zip(lo[starts], hi[np.r_[starts[1:] - 1, -1]]))


def _profile(x, z, tol=0.002):
    """Preserve every change of pitch greater than 2 mm."""
    keep = [0, len(z) - 1]
    todo = [tuple(keep)]
    while todo:
        i, j = todo.pop()
        if i + 1 >= j:
            continue
        error = abs(z[i + 1 : j] - np.interp(x[i + 1 : j], x[[i, j]], z[[i, j]]))
        k = i + 1 + int(error.argmax())
        if error[k - 1 - i] > tol:
            keep.append(k)
            todo.extend(((i, k), (k, j)))
    return tuple((float(x[i]), float(z[i])) for i in sorted(keep))


def _grades(w):
    # Include triangle seams at the reference line. The regular stations
    # isolate door landings, stairs and gross longitudinal changes in grade.
    t = w.faces[w.up & (w.lo[:, 1] <= TOE) & (w.hi[:, 1] >= TOE)]
    a = t.reshape(-1, 3)
    b = np.roll(t, -1, axis=1).reshape(-1, 3)
    cut = (a[:, 1] <= TOE) != (b[:, 1] <= TOE)
    a, b = a[cut], b[cut]
    x = a[:, 0] + (b[:, 0] - a[:, 0]) * (TOE - a[:, 1]) / (b[:, 1] - a[:, 1])
    end = w.width * 0.5 - 0.18
    x = np.unique(np.r_[x[abs(x) < end], np.linspace(-end, end, 1 + ceil(w.width / 0.25))])
    return x, w.floor(x, TOE, low=-14.0, high=5.0)


def _local(w, tri):
    c, u = w.axis.rotation
    return (tri - [w.axis.x, w.axis.y, w.z]) @ np.array(((c, -u, 0.0), (u, c, 0.0), (0.0, 0.0, 1.0)))


def _zones(geom):
    """Return X intervals of separate polygon/line contacts."""
    if geom.is_empty:
        return
    if hasattr(geom, "geoms"):
        for part in geom.geoms:
            yield from _zones(part)
    else:
        a, _, b, _ = geom.bounds
        yield a, b


def _ground(t):
    if not len(t):
        return s.Polygon()
    return s.union_all(s.polygons(t[:, :, :2]), grid_size=0.0001).buffer(0.001)


class _Section:
    def __init__(self, wall, zone, knots, paving):
        self.wall = wall
        self.zone = zone
        self.knots = knots
        self.paving = paving
        self.lo = knots[0][0]
        self.hi = knots[-1][0]
        self.bottom = min(z for x, z in knots)
        self.outline = wall.axis.box(self.lo, -FRONT - WALK, self.hi, DEPTHS[-1] + BACK)
        self.z0 = wall.z + self.bottom - SILL - 0.025
        self.z1 = wall.z - 0.06
        self.blocked = defaultdict(list)
        self.receivers = defaultdict(list)
        self.supports = {}

    def grades(self):
        for (a, z0), (b, z1) in zip(self.knots, self.knots[1:]):
            m = (z1 - z0) / (b - a)
            yield a, b, z0 - m * a, m

    def mask(self, d, reason, source, shapes):
        for a, b in shapes:
            a, b = max(a, self.lo), min(b, self.hi)
            if a <= b:
                self.blocked[d, reason, source].append((float(a), float(b)))

    def reserve(self, d, reason, poly, y0, y1):
        self.mask(d, reason, "", _zones(poly.intersection(s.box(self.lo, y0, self.hi, y1))))

    def ground(self, plot, backing):
        """No step, missing strip of pavement, hole above or open side wall."""
        w = self.wall
        y0 = -FRONT - WALK
        band = s.box(self.lo, y0, self.hi, -FRONT)
        self.mask(0.0, "pavement", "", _zones(band.difference(self.paving)))
        self.reserve(0.0, "carriageway", w.cars, y0, -FRONT)
        self.riser = s.Polygon([*self.knots, (self.hi, -0.065), (self.lo, -0.065)])
        self.mask(0.0, "open face", "", _zones(self.riser.difference(backing.buffer(0.003))))
        feet = w.faces[w.up & (w.hi[:, 1] >= y0) & (w.lo[:, 1] <= -FRONT)]
        for a, b, c, m in self.grades():
            # Low relief-only surveys can still yield rooms wherever there
            # really is enough headroom beneath the upper deck.
            if max(c + m * a, c + m * b) > -3.50:
                end = np.clip((-3.50 - c) / m, a, b) if m else a
                self.mask(DEPTHS[0], "headroom", "", [(end, b) if m >= 0 else (a, end)])
            t = _clip(feet, [(-m, 0, 1, 0.095 - c), (m, 0, -1, 0.095 + c)])
            self.mask(
                0.0, "step or missing pavement", "", _zones(s.box(a, y0, b, -FRONT).difference(_ground(t)))
            )
        # No second exposure through the side or at the roof of a chamber.
        roof = w.faces[w.up & (w.hi[:, 1] >= 0.14) & (w.lo[:, 1] <= DEPTHS[-1] + BACK)]
        cover = _ground(_clip(roof, [(0, 0, 1, 0.05), (0, 0, -1, 0.05)]))
        for d in DEPTHS:
            target = s.box(self.lo, 0.14, self.hi, d + BACK)
            self.mask(d, "side return", "", _zones(target.difference(plot)))
            self.mask(d, "upper opening or stair", "", _zones(target.difference(cover)))

    def receivers_complete(self):
        # A signed cut would have to address every underlying tile, including
        # overlaps. Reject missing visual and missing physical faces separately.
        for variant in ("visual", "collision"):
            plates = []
            for (key, layer), panels in sorted(self.receivers.items()):
                if layer != variant:
                    continue
                face = s.union_all(panels, grid_size=0.001)
                plates.append(face)
                self.supports[key, layer] = face
            self.mask(
                0.0,
                "missing backing",
                variant,
                _zones(self.riser.difference(s.union_all(plates).buffer(0.003))),
            )

    def meshes(self, source, t, *, ground=None):
        """Test both visual and collision triangles, including every lower deck."""
        if not len(t):
            return
        if ground:
            # Only the existing retaining plane itself would be opened.
            # A return or a second, inset face intersects the chamber normally.
            plane = np.abs(t[:, :, 1]).max(1) <= 0.014
            if plane.any():
                panels = s.polygons(t[plane][:, :, [0, 2]])
                self.receivers[source, ground].extend(panels[s.area(panels) > 1.0e-7])
            t = t[~plane]
        if not len(t):
            return
        # The inside may be level even on a pitched street. Check all the
        # way down to the lowest grade in this run, plus the buried sill.
        inside = t[t[:, :, 1].max(1) >= 0.015]
        if len(inside):
            if ground:
                normal = np.cross(inside[:, 1] - inside[:, 0], inside[:, 2] - inside[:, 0])
                axis = np.abs(normal).argmax(1)
                groups = [
                    (name, inside[axis == i])
                    for i, name in enumerate(("cheek", "inner face", "deck or tread"))
                ]
            else:
                groups = [("inner structure", inside)]
            for kind, part in groups:
                for d in DEPTHS:
                    self.mask(
                        d,
                        kind,
                        source,
                        _intervals(
                            part, self.lo, self.hi, 0.015, d + BACK, (self.bottom - SILL, 0.0), (-HEAD, 0.0)
                        ),
                    )
        t = t[t[:, :, 1].min(1) <= 0.015]
        if len(t):
            for a, b, c, m in self.grades():
                self.mask(
                    0.0,
                    "toe",
                    source,
                    _intervals(t, a, b, -FRONT - WALK, -FRONT, (c + 0.096, m), (c + 2.36, m)),
                )
                self.mask(
                    0.0,
                    "facing",
                    source,
                    _intervals(t, a, b, -FRONT - 0.015, 0.015, (c + 0.05, m), (-0.077, 0.0)),
                )

    def finish(self, min_width):
        w = self.wall
        conflicts = [
            Conflict(w.bid, w.edge, d, what, key, a, b)
            for (d, what, key), ranges in self.blocked.items()
            for a, b in _merge(ranges)
        ]
        spans = []
        for d in (0.0, *DEPTHS):
            blocked = ((k.x0 - MARGIN, k.x1 + MARGIN) for k in conflicts if k.depth <= d)
            for left, right in _free(self.lo + MARGIN, self.hi - MARGIN, blocked):
                if right - left < min_width:
                    continue
                z = w.floor([left, right], TOE, low=-14.0, high=5.0)
                if not np.isfinite(z).all():
                    continue
                street0, street1 = map(float, z + w.z)
                knots = (
                    (left, street0),
                    *((x, w.z + v) for x, v in self.knots if left < x < right),
                    (right, street1),
                )
                if d and max(v for x, v in knots) > w.z - 3.50:
                    continue
                boundary = self.paving.boundary.intersection(s.box(left, -8.0, right, -FRONT))
                width = -boundary.bounds[-1] if not boundary.is_empty else 8.0
                sill = w.floor([left, right], SILL_LINE, low=-14.0, high=-0.18)
                if not np.isfinite(sill).all() or np.max(abs(sill - z)) > 0.095:
                    continue
                host = s.box(left, self.bottom, right, -0.065)
                keys = tuple(sorted({k for (k, _), face in self.supports.items() if face.intersects(host)}))
                spans.append(
                    Span(
                        w.bid,
                        w.edge,
                        self.zone,
                        w.axis,
                        w.z,
                        left,
                        right,
                        street0,
                        street1,
                        width,
                        d,
                        knots,
                        *map(float, sill + w.z),
                        keys,
                    )
                )
        return spans, conflicts


def _nearby(tree, poly):
    idx = tree.query(poly, predicate="intersects")
    return s.union_all(tree.geometries[np.sort(idx)])


def _strips(atlas, bids, minimum, min_width, refused):
    streets = s.STRtree(
        [
            s.Polygon([p[:2] for p in (r.start[0], r.start[1], r.end[1], r.end[0])]).buffer(0)
            for r in atlas.roads.edges.values()
        ]
    )
    for bid in bids:
        plot = atlas.plot(bid)[0]
        zone = atlas.records[atlas.lookup[bid]]["district"]
        for w in atlas.walls(bid):
            if w.width < min_width + MARGIN * 2:
                continue
            x, z = _grades(w)
            high = np.isfinite(z) & (z <= -minimum)
            if not high.any():
                continue
            valid = high[:-1] & high[1:]
            valid[valid] = abs(z[1:][valid] - z[:-1][valid]) <= 0.10 * np.diff(x)[valid] + 0.0025
            ranges = np.flatnonzero(np.diff(np.r_[False, valid, False])).reshape(-1, 2)
            spans = []
            for i, j in ranges:
                if x[j] - x[i] >= min_width + 2 * MARGIN:
                    spans.append((i, j))
                else:
                    refused.append(Conflict(bid, w.edge, 0.0, "too short", "", float(x[i]), float(x[j])))
            jumps = (~valid) & high[:-1] & high[1:]
            for i, j in np.flatnonzero(np.diff(np.r_[False, jumps, False])).reshape(-1, 2):
                refused.append(Conflict(bid, w.edge, 0.0, "grade break", "", float(x[i]), float(x[j])))
            if not spans:
                continue
            backing = w.backing()
            region = w.axis.box(-w.width * 0.5, -8.0, w.width * 0.5, 0.1)
            pavement = w.axis.local_geometry(_nearby(streets, region))
            for i, j in spans:
                section = _Section(w, zone, _profile(x[i : j + 1], z[i : j + 1]), pavement)
                section.ground(w.axis.local_geometry(plot), backing)
                yield section


def _urban(sections):
    world = json.loads(survey.GEOMETRY.read_bytes())
    traffic = Traffic(world, survey.load("streets")["lanes"])
    stations = s.STRtree(
        [
            s.Polygon(r["ring"]).buffer(2.25)
            for key in ("station_cuts", "station_aprons")
            for r in survey.chunks(world, key)
        ]
    )
    for q in sections:
        local = q.wall.axis.local_geometry
        nearby = local(_nearby(stations, q.outline))
        q.reserve(0.0, "station", nearby, -WALK - FRONT, 0.04)
        for d in DEPTHS:
            q.reserve(d, "station", nearby, 0.0, d + BACK)
        # Include the full walking strip in the swept vehicle reservation.
        q.reserve(0.0, "vehicle", local(traffic.reserve(q.outline)), -WALK - FRONT, 0.04)


def _pedestrians(sections, layout):
    jobs = [{"activity": layout.get("activity", {}).get("places", ())}]
    tree = s.STRtree([q.outline for q in sections])

    def check(paths):
        cells = np.concatenate(paths)
        i, j = tree.query(s.linestrings(cells[:, :, :2]), predicate="dwithin", distance=0.52)
        for a, b in zip(i, j):
            q = sections[b]
            z = cells[a, :, 2]
            if z.min() - 0.24 >= q.z1 or z.max() + 2.18 <= q.z0:
                continue
            path = s.LineString(cells[a, :, :2]).buffer(0.525, quad_segs=10)
            local = q.wall.axis.local_geometry(path)
            q.reserve(0.0, "pedestrian", local, -FRONT, 0.0)
            if z.min() - 0.24 < q.wall.z - HEAD:
                for d in DEPTHS:
                    q.reserve(d, "pedestrian", local, 0.0, d + BACK)

    batch = []
    for path in legs(layout, jobs):
        if len(path) > 1:
            batch.append(np.stack((path[:-1], path[1:]), axis=1))
        if len(batch) >= 4096:
            check(batch)
            batch.clear()
    if batch:
        check(batch)


def _geometry(sections, layout, folders):
    """Reuse the calibrated stock, paired ground tiles and asset precedence."""
    stock = Stock(layout, folders, sections)
    assets = stock.assets
    boxes = [q.outline for q in sections]
    tree = s.STRtree(boxes)
    corners = [
        np.array([(*p, z) for p in q.outline.exterior.coords[:4] for z in (q.z0, q.z1)]) for q in sections
    ]
    actors = defaultdict(list)
    i, j = stock.index.query(boxes, predicate="intersects")
    for a, b in zip(i, j):
        q = sections[a]
        if stock.low[b] < q.z1 and stock.high[b] > q.z0:
            key, row = stock.rows[b]
            actors[key].append((a, row))
    ground = set()
    for key, at in stock.ground:
        bound = np.stack([assets.bounds(path) + at for path in stock.paths(key)])
        xy = s.box(*bound[:, 0, :2].min(0), *bound[:, 1, :2].max(0))
        ground.add(key)
        for a in tree.query(xy, predicate="intersects"):
            actors[key].append((a, [0, 0, *at, 0.0]))
    for key, queries in sorted(actors.items()):
        for path in stock.paths(key):
            geo = Triangles()
            geo.index_faces(assets.proxy(path))
            for a, row in queries:
                q = sections[a]
                turn = rotation(row) * (row[8] if len(row) == 9 else 1.0)
                if key in stock.factors:
                    turn = stock.factors[key][:, None] * turn
                origin = row[2:5]
                ref = (corners[a] - origin) @ np.linalg.inv(turn)
                ids = geo.box(ref.min(0) - 0.001, ref.max(0) + 0.001)
                if not len(ids):
                    continue
                t = _local(q.wall, geo.tri[ids] @ turn + origin)
                layer = None
                if key in ground:
                    layer = "visual" if path == assets.files.get(key) else "collision"
                q.meshes(key, t, ground=layer)
    for q in sections:
        q.receivers_complete()
    if list(assets.changed()):
        raise ValueError("Street or ground assets changed during lower-city survey")


def _rank(q):
    return (-q.area, -q.depth, q.bid, q.edge, q.x0)


def scan(layout, *, folders, bids=None, minimum=3.5, min_width=3.2):
    """Return ranked independent alternatives and localized reasons for exclusions.

    The pavement width is the minimum physical wall-to-kerb width. The first
    WALK metres beyond FRONT are the continuously checked clear corridor.
    A lower minimum permits shallower relief, never shorter rooms.
    """
    if minimum < 0.5 or min_width < 1.0:
        raise ValueError("Unusable section limits")
    folders = tuple(folders)
    atlas = Map(folders)
    selected = sorted(atlas.lookup if bids is None else set(bids))
    conflicts = []
    sections = list(_strips(atlas, selected, minimum, min_width, conflicts))
    if not sections:
        return Report([], [], sorted(set(conflicts)))
    _urban(sections)
    _pedestrians(sections, layout)
    _geometry(sections, layout, folders)
    fronts, rooms = [], []
    for q in sections:
        spans, issues = q.finish(min_width)
        conflicts.extend(issues)
        for row in spans:
            (rooms if row.depth else fronts).append(row)
    return Report(sorted(fronts, key=_rank), sorted(rooms, key=_rank), sorted(set(conflicts)))
