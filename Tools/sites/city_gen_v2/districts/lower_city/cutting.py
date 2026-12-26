"""Paired ground apertures for surveyed retaining walls.

Run carve(base, slots, chunk=chunk) and carve(mesh, slots, chunk=chunk)
after the two build_chunk calls, while positions are still double precision.
Keep receipts for every participating host and call verify(slots, physical,
paired=visual) before accepting the bake. The pier is derived from tile 17
by the existing ground publisher. Only the vertical membrane is opened.
Thresholds, returns, interior walls and a walking replay belong to the build
that owns each opening.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cached_property
from math import isfinite

import numpy as np
import shapely as s

from .survey import HEAD, SILL, Span

# Half-width of a sound frame required immediately around the aperture.
# Position tolerance is for the GLB's tile-local float32 positions.
RIM = 0.020
TOL = 0.0002
WEB = 0.05


def _host(key):
    return "meridian_next_chunk_17" if key == "th01_pier" else key


@dataclass(frozen=True)
class Slot:
    """Start/end relative to span.midframe. Sill and horizontal head in world Z."""

    span: Span
    start: float
    end: float
    sill: float | tuple[float, float]
    head: float

    def __post_init__(self):
        s0, s1 = (self.sill, self.sill) if np.isscalar(self.sill) else self.sill
        object.__setattr__(self, "sill", (float(s0), float(s1)))
        if not all(map(isfinite, (self.start, self.end, s0, s1, self.head))):
            raise ValueError("Non-finite wall cut")
        q = self.span
        if not q.hosts or q.depth <= 0.0:
            raise ValueError("Opening requires a surveyed recess")
        if self.end - self.start < WEB or self.head - max(s0, s1) < WEB:
            raise ValueError("Empty or reversed cut")
        if self.start < -0.5 * q.width - 1.0e-7 or self.end > 0.5 * q.width + 1.0e-7:
            raise ValueError("Slot exceeds surveyed frontage")
        if self.head > q.z - HEAD + 1.0e-7 or min(s0, s1) < min(z for _, z in q.profile) - SILL - 1.0e-7:
            raise ValueError("Slot exceeds surveyed vertical clearance")

    @cached_property
    def hosts(self):
        return tuple(sorted(set(map(_host, self.span.hosts))))

    @cached_property
    def wall(self):
        q = self.span
        return q.bid, q.edge

    @cached_property
    def opening(self):
        center = (self.span.x0 + self.span.x1) * 0.5
        a, b = center + self.start, center + self.end
        return s.Polygon([(a, self.sill[0]), (b, self.sill[1]), (b, self.head), (a, self.head)])

    @cached_property
    def key(self):
        q = self.span
        return (
            *self.wall,
            q.axis.x,
            q.axis.y,
            q.axis.angle,
            q.z,
            *self.opening.bounds,
            *self.sill,
            self.hosts,
        )


@dataclass(frozen=True)
class _Witness:
    key: tuple
    before: object
    after: object
    removed: float


@dataclass(frozen=True)
class Receipt:
    host: str
    changed: int
    fragments: int
    witnesses: tuple[_Witness, ...]


def _order(slots):
    by_wall = defaultdict(list)
    for cut in sorted(slots, key=lambda x: x.key):
        earlier = by_wall[cut.wall]
        for other in earlier:
            if cut.span.axis != other.span.axis or cut.span.z != other.span.z:
                raise ValueError(f"Inconsistent frames at {cut.wall}")
            if cut.opening.distance(other.opening) < WEB - 1.0e-8:
                raise ValueError(f"Overlapping apertures or thin web at {cut.wall}")
        earlier.append(cut)
    return by_wall


def _project(raw, origin, axis):
    c, u = axis.rotation
    local = raw - np.array([axis.x - origin[0], axis.y - origin[1], -origin[2]])
    return local @ np.array([[c, -u, 0.0], [u, c, 0.0], [0.0, 0.0, 1.0]])


def _normal(t):
    return np.cross(t[..., 1, :] - t[..., 0, :], t[..., 2, :] - t[..., 0, :])


def _grid(source, xz, points, free):
    """Resolve a near-tie in the ground writer's dominant-axis UV rule.

    On an exact 45-degree wall, rounding X and Y independently can flip the
    projector from triangle to triangle. Search within 0.12 mm along the
    original exported edge. Retain both original endpoints and every Z.
    """
    line = source.reshape(-1, 3)[:, :2].astype("<f4").astype(float)
    x = xz[:, :, 0].ravel()
    a, b = line[x.argmin()], line[x.argmax()]
    u = (b - a) / np.linalg.norm(b - a)
    normal = np.array([-u[1], u[0]])
    xy = points[free, :2]
    t = (xy - a) @ u
    distance = t[:, None] + np.linspace(-TOL * 0.6, TOL * 0.6, 19)
    opts = (a + distance[:, :, None] * u).astype("<f4").astype(float)
    shift = np.linalg.norm(opts - xy[:, None], axis=2)
    cost = abs((opts - a) @ normal) + shift * 1.0e-6
    cost[shift > TOL * 0.85] = np.inf
    if np.isfinite(cost.min(1)).all():
        points[free, :2] = opts[np.arange(len(xy)), cost.argmin(1)]


def _attributes(faces, base):
    """Check winding, face normals and the actual Y-up projector after packing."""
    normals = _normal(faces.astype("<f4"))
    size = np.linalg.norm(normals, axis=1)
    if np.any(size <= 1.0e-6):
        return "Cut would collapse a triangle at output precision"
    n0 = _normal(base.astype("<f4"))
    if np.any(normals @ n0 < 0.99995 * size * np.linalg.norm(n0)):
        return "Winding or normal changed at the opening"
    normals /= size[:, None]
    n0 /= np.linalg.norm(n0)
    axes = [0, 2, 1]
    if np.any(abs(normals[:, axes]).argmax(1) != abs(n0[axes]).argmax()):
        return "UV projection would change at the opening"
    return None


def _lift(source, xz, kept, weld, *, primary=False):
    """Use the original plane for every vertex, including a skew pavement skirt.

    Triangulate the *remainder* with its holes. Clipping by four infinite
    planes would introduce new vertices far outside the opening, splitting
    edges shared with untouched panels. Original vertices stay byte-exact.
    """
    if kept.is_empty or kept.area < 1.0e-12:
        return []
    cells = s.get_parts(s.constrained_delaunay_triangles(kept))
    if not len(cells) or abs(s.area(cells).sum() - kept.area) > 1.0e-7:
        raise ValueError("Incomplete triangulation at a street opening")
    base = np.linalg.norm(_normal(source), axis=1).argmax()
    ref = xz[base]
    tri = source[base]
    clockwise = not s.is_ccw(s.LinearRing(ref))
    oriented = s.orient_polygons(cells, exterior_cw=clockwise)
    pts = s.get_coordinates(oriented).reshape(-1, 4, 2)[:, :3].reshape(-1, 2)
    coeff = (pts - ref[0]) @ np.linalg.inv(ref[1:] - ref[0])
    lifted = tri[0] + coeff @ (tri[1:] - tri[0])
    originals = {tuple(p): v for p, v in zip(xz.reshape(-1, 2), source.reshape(-1, 3))}
    for i, p in enumerate(pts):
        if tuple(p) in originals:
            lifted[i] = originals[tuple(p)]
    # Share an intersection on either half of a pre-existing diagonal even
    # when GEOS walked its two source edges in opposite directions.
    result = np.asarray([weld.setdefault(tuple(np.round(p, 8)), tuple(p)) for p in lifted]).reshape(-1, 3, 3)
    issue = _attributes(result, tri)
    if issue and primary:
        free = np.array([tuple(p) not in originals for p in pts])
        _grid(source, xz, result.reshape(-1, 3), free)
        issue = _attributes(result, tri)
    if issue:
        raise ValueError(issue)
    return list(result)


def _polys(t):
    if not len(t):
        return s.Polygon()
    polys = s.polygons(t[:, :, [0, 2]])
    return s.union_all(polys[s.area(polys) > 1.0e-12])


def _rims(tile):
    """Unpaired primary edges in the *exported* precision, before any GEOS weld."""
    edges = Counter()
    for triangle in tile[:, :, [0, 2]]:
        vertices = list(map(tuple, triangle))
        for a, b in zip(vertices, vertices[1:] + vertices[:1]):
            edges[a, b] += 1
    return [s.LineString((a, b)) for (a, b), n in edges.items() for _ in range(max(0, n - edges[b, a]))]


def _closed(rims, opening):
    # A surface union could hide a T-junction. Only an exact cycle of the
    # original unmatched mesh edges, including its lintel, counts as closed.
    near = opening.exterior.buffer(TOL)
    lines = [line for line in rims if line.intersects(near)]
    if not lines:
        return False
    ring = s.line_merge(s.MultiLineString(lines))
    return ring.is_ring and ring.hausdorff_distance(opening.exterior) < TOL


def _cut_wall(faces, origin, cuts, replaced):
    first = cuts[0]
    axis = first.span.axis
    aperture = s.union_all([c.opening for c in cuts])
    body = aperture.buffer(RIM + 0.005, join_style="mitre")
    x0, z0, x1, z1 = body.bounds
    t = _project(faces, origin, axis)
    ok = abs(t[:, :, 1]).max(1) <= 0.014
    for i, lo, hi in ((0, x0, x1), (2, z0, z1)):
        ok &= (t[:, :, i].max(1) >= lo) & (t[:, :, i].min(1) <= hi)
    rows = np.flatnonzero(ok)
    local = t[rows]
    # The public street has a reversed retaining skirt ending right at the
    # pavement. A buried sill can overlap it on a neighbouring host. Remove
    # only the overlapping part. It can never substitute for a proper wall.
    normal = _normal(local)
    mask = abs(normal[:, 1]) > 0.999 * np.linalg.norm(normal, axis=1)
    rows, local, normal = rows[mask], local[mask], normal[mask]
    primary = normal[:, 1] < 0.0
    captured = defaultdict(list)
    new = []
    weld = {}
    changed = []
    plates = []
    for i, h, part in zip(rows, primary, local):
        xz = part[:, [0, 2]]
        panel = s.Polygon(xz)
        if panel.intersection(body).area < 1.0e-12:
            continue
        overlap = panel.intersection(aperture)
        if h and panel.distance(aperture) <= TOL:
            if abs(part[:, 1]).max() > 1.0e-7:
                raise ValueError(f"Unexpected offset wall at {first.wall}")
            # On the original quad, an aperture corner can land within a
            # float32 rounding unit of the diagonal. Retriangulate contacting
            # receivers together to avoid submillimetre slivers or T-joints.
            plates.append(panel)
            changed.append(i)
        elif h:
            new.append(faces[i])
        elif overlap.area > 1.0e-12:
            if i in replaced:
                raise ValueError(f"Two wall frames select the same triangle at {first.wall}")
            kept = panel.difference(aperture)
            result = _lift(faces[i : i + 1], xz[None], kept, weld)
            replaced[i] = result
            if result:
                projected = _project(np.asarray(result, dtype="<f4").astype(float), origin, axis)
                if _polys(projected).intersects(aperture.buffer(-TOL)):
                    raise ValueError(f"Street apron remains in aperture at {first.wall}")
        if overlap.area > 1.0e-12:
            for c in cuts:
                cross = panel.intersection(c.opening)
                if cross.area <= 1.0e-12:
                    continue
                if not h and cross.bounds[3] > max(z for _, z in c.span.profile) + 0.18:
                    raise ValueError(f"Unexpected reversed wall at {first.wall}")
                captured[c.key].append(cross.area)
    if changed:
        source = faces[changed]
        xz = _project(source, origin, axis)[:, :, [0, 2]]
        kept = s.union_all(plates).difference(aperture)
        result = _lift(source, xz, kept, weld, primary=True)
        for i in changed:
            if i in replaced:
                raise ValueError(f"Two wall frames select the same triangle at {first.wall}")
            replaced[i] = []
        replaced[changed[0]] = result
        new.extend(result)
    before = _polys(local[primary])
    stamped = np.asarray(new, dtype="<f4").reshape(-1, 3, 3).astype(float)
    projected = _project(stamped, origin, axis)
    after = _polys(projected)
    rims = _rims(projected)
    for c in cuts:
        frame = c.opening.buffer(RIM, join_style="mitre")
        if before.buffer(TOL).covers(frame) and not _closed(rims, c.opening):
            raise ValueError(f"Unwelded aperture at {c.wall}")
        yield _Witness(c.key, before.intersection(frame), after.intersection(frame), sum(captured[c.key]))


def carve(bm, slots, *, chunk):
    """Mutate a single ChunkMesh in place, after validating its local changes.

    Supply the same complete slot list on every chunk. Other material,
    render-only and guard-rail groups are untouched. Original retaining
    triangles outside apertures and their float32 contact tolerance remain
    byte-exact. Check the collected receipts with verify.
    """
    host = _host(chunk["chunk_id"])
    groups = _order([c for c in slots if host in c.hosts])
    if not groups:
        return Receipt(host, 0, 0, ())
    (slot,) = [i for i, r in enumerate(bm.materials) if r[0] == "mn_retaining_wall"]
    key = slot, True
    original = bm.faces.get(key, [])
    source = np.asarray(original, dtype=float).reshape(-1, 3, 3)
    if not np.isfinite(source).all():
        raise ValueError(f"Non-finite wall on {host}")
    replaced = {}
    stamps = []
    for cuts in groups.values():
        stamps.extend(_cut_wall(source, chunk["origin"], cuts, replaced))
    if replaced:
        bm.faces[key] = [face for i, old in enumerate(original) for face in replaced.get(i, (old,))]
    return Receipt(host, len(replaced), sum(map(len, replaced.values())), tuple(stamps))


def _check(ordered, receipts):
    pending = {}
    for r in receipts:
        for w in r.witnesses:
            pair = w.key, r.host
            if pair in pending:
                raise ValueError(f"Repeated ground aperture on {r.host}")
            pending[pair] = w
    for c in ordered:
        parts = []
        for host in c.hosts:
            item = pending.pop((c.key, host), None)
            if item is None:
                raise ValueError(f"Missing ground pass on {host} at {c.wall}")
            parts.append(item)
        before = s.union_all([q.before for q in parts])
        after = s.union_all([q.after for q in parts])
        frame = c.opening.buffer(RIM, join_style="mitre")
        if not before.buffer(TOL).covers(frame):
            raise ValueError(f"Incomplete solid backing at {c.wall}")
        if after.intersects(c.opening.buffer(-TOL)):
            raise ValueError(f"Residual face inside aperture at {c.wall}")
        if not after.buffer(TOL).covers(frame.difference(c.opening)):
            raise ValueError(f"Unsealed jamb, sill or lintel at {c.wall}")
    if pending:
        raise ValueError("Unexpected aperture in receipts")


def verify(slots, receipts, *, paired=None):
    """Require complete coverage, continuous rims and empty openings after float32."""
    ordered = [c for group in _order(slots).values() for c in group]
    _check(ordered, receipts)
    if paired is not None:
        _check(ordered, paired)
