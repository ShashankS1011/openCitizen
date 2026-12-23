"""Measured structure and terrain layers for quarters.envelopes.

Global XY and absolute heights in metres. No site or asset file is modified.
"""

from __future__ import annotations

from functools import lru_cache
import hashlib
import math
import json
import struct
import mmap

import numpy as np
import shapely as s

from . import aprons, existing, plan, survey, terrain


class Chunks:
    """Spatial index of *all* collision faces, including high retaining walls.

    Each packet stores the original float32 GLB coordinates with a float64 host
    translation. Indexing batches avoids building 1.5 million GEOS polygons, and
    permits arbitrary queries across the streets between adjacent terraces.
    """

    def __init__(self, hosts, packet=48, *, overrides=None):
        origins = {key: np.asarray(row[2:5], float) for key, row in hosts}
        if len(origins) != len(hosts):
            raise ValueError("Duplicate collision host")
        self.parts = []
        boxes = []
        for key, xyz in terrain.hosts(hosts, overrides=overrides):
            if not len(xyz):
                continue
            # Sort by horizontal cells so packets seldom span a whole tile.
            origin = origins[key]
            cell = np.floor(xyz[:, :, :2].mean(1) / 12).astype(np.int32)
            order = np.argsort(16384 * cell[:, 1] + cell[:, 0], kind="stable")
            local = (xyz[order] - origin).astype(np.float32)
            starts = np.arange(0, len(local), packet)
            lo = np.minimum.reduceat(local.min(1), starts) + origin
            hi = np.maximum.reduceat(local.max(1), starts) + origin
            boxes.extend(s.box(*lo[:, :2].T, *hi[:, :2].T))
            self.parts.extend((local[i : i + packet], origin) for i in starts)
        self.index = s.STRtree(boxes)

    def faces(self, zone):
        ids = self.index.query(zone)
        if not ids.size:
            return np.empty((0, 3, 3))
        t = np.concatenate([self.parts[i][0] + self.parts[i][1] for i in ids])
        x, y, u, v = zone.bounds
        keep = (
            (t[:, :, 0].min(1) <= u)
            & (t[:, :, 0].max(1) >= x)
            & (t[:, :, 1].min(1) <= v)
            & (t[:, :, 1].max(1) >= y)
        )
        return t[keep]


def checked(meta):
    """A different artist export is not evidence for shrinking a cooked box."""
    if not meta.get("path") or not meta.get("sha256"):
        return None
    path = survey.ROOT / meta["path"]
    if path.is_file():
        h = hashlib.sha256()
        with path.open("rb") as fp:
            for chunk in iter(lambda: fp.read(262144), b""):
                h.update(chunk)
        if h.hexdigest() == meta["sha256"]:
            return path
    return None


def band_tops(path, meta):
    """Upper limits of the original half-metre viaduct strips.

    The keys in measure.sections are floors of triangle minimum heights.
    Some triangles extend across many such strata. Only tighten the top
    after inspecting every triangle whose projection overlaps a strip.
    """
    bands = meta["bands"]
    top = meta["extent"][5]
    if path is None:
        return np.full(sum(map(len, bands.values())), top)
    values = []
    for t in existing.meshes(path):
        if len(t):
            lo, hi = t.min(1), t.max(1)
            values.append(np.column_stack((lo, hi)))
    boxes = np.concatenate(values)
    low = np.floor(boxes[:, 2] / 2) * 2
    result = []
    if {int(x) for x in bands} != set(low):
        raise ValueError("Rebuild viaduct bands for " + path.name)
    for z, strips in bands.items():
        m = boxes[low == float(z)]
        # Match the conservative half-metre raster in measure.strips.
        a = np.floor(2 * m[:, :2]) * 0.5
        b = np.maximum(a + 0.5, np.ceil(2 * m[:, 3:5]) * 0.5)
        index = s.STRtree(s.box(*np.asarray(strips).T))
        row, strip = index.query(s.box(*a.T, *b.T))
        heights = np.full(len(strips), -np.inf)
        np.maximum.at(heights, strip, m[row, 5])
        if not np.isfinite(heights).all() or np.unique(row).size != len(m):
            raise ValueError("Unmatched strip on " + path.name)
        result.append(heights)
    return np.concatenate(result)


def grouped(site, catalogue):
    """Match grouped skins to the order used by viaduct.Overhead."""
    tops = []
    for i in np.flatnonzero(site.overhead.grouped):
        key, row = site.rows[i]
        meta = catalogue[key]
        tops.extend(band_tops(checked(meta), meta) + row[4])
    n = len(tops)
    if not n:
        return np.empty(0, object), np.empty(0), np.empty(0)
    low = site.overhead.low[:n]
    if np.any(low > tops):
        raise ValueError("Invalid viaduct elevation")
    return site.overhead.parts[:n], low, np.asarray(tops)


def vertices(path):
    """Read each POSITION accessor once, including any unindexed vertices.

    Avoid exploding a large repeated-index building into millions of triangles
    to compute its convex enclosure. The survey already certifies the export
    as an identity-node glTF in the site's common coordinate convention.
    """
    with path.open("rb") as fp:
        magic, ver, size, n, tag = struct.unpack("<4sIII4s", fp.read(20))
        if (magic, ver, tag) != (b"glTF", 2, b"JSON") or size != path.stat().st_size:
            raise ValueError("Unexpected survey mesh " + path.name)
        doc = json.loads(fp.read(n))
        ids = sorted({p["attributes"]["POSITION"] for p in doc["meshes"][0]["primitives"]})
        with mmap.mmap(fp.fileno(), 0, access=mmap.ACCESS_READ) as data:
            pieces = []
            for i in ids:
                acc = doc["accessors"][i]
                view = doc["bufferViews"][acc["bufferView"]]
                if acc["type"] != "VEC3" or acc["componentType"] != 5126 or "sparse" in acc:
                    raise ValueError("Unexpected POSITION accessor in " + path.name)
                offset = 28 + n + view.get("byteOffset", 0) + acc.get("byteOffset", 0)
                xyz = np.ndarray(
                    (acc["count"], 3),
                    dtype="<f4",
                    buffer=data,
                    offset=offset,
                    strides=(view.get("byteStride", 12), 4),
                )
                pieces.append(xyz[:, (0, 2, 1)] * [1.0, -1.0, 1.0])
                del xyz
            return np.concatenate(pieces) if len(pieces) > 1 else pieces[0]


class Profile:
    """Cross sections of the enclosing 3D hull of draw and collision vertices.

    Unlike slicing a footprint at a single eye height, this retains roofs,
    undersides and *all* intermediate overhangs. The enclosure also keeps
    new volumes out of hollow buildings. A missing GLB retains the full OBB.
    """

    def __init__(self, points):
        from scipy.spatial import ConvexHull

        hull = ConvexHull(points)
        p = points[hull.vertices]
        self.vertices = p
        ids = np.vstack([hull.simplices[:, (0, 1)], hull.simplices[:, (1, 2)], hull.simplices[:, (2, 0)]])
        a, b = points[np.unique(np.sort(ids, axis=1), axis=0)].transpose((1, 0, 2))
        swap = a[:, 2] > b[:, 2]
        self.a = np.where(swap[:, None], b, a)
        self.b = np.where(swap[:, None], a, b)
        self.low = p[:, 2].min()
        self.high = p[:, 2].max()

    def slice(self, low, high):
        z = self.vertices[:, 2]
        parts = [self.vertices[(z >= low) & (z <= high), :2]]
        for h in (low, high):
            crossing = (self.a[:, 2] < h) & (self.b[:, 2] > h)
            a, b = self.a[crossing], self.b[crossing]
            ratio = (h - a[:, 2]) / (b[:, 2] - a[:, 2])
            parts.append(a[:, :2] + ratio[:, None] * (b[:, :2] - a[:, :2]))
        pts = np.concatenate(parts)
        if not len(pts):
            return None
        return s.convex_hull(s.multipoints(pts)).buffer(0.002, quad_segs=3)


class Assets:
    """Full measured boxes, including larger paired collision, and optional hulls."""

    def __init__(self, site, catalogue):
        self.site = site
        self.catalogue = catalogue
        self.profile = lru_cache(maxsize=160)(self._profile)
        self.slice = lru_cache(maxsize=4096)(self._slice)
        self.collision = {}
        expanded = {}
        for key in sorted({k for k, _ in site.rows}):
            meta = catalogue[key]
            if not meta.get("path"):
                continue
            p = survey.ROOT / meta["path"]
            c = p.with_name(p.stem + "_c.glb")
            if not c.is_file() or not checked(meta):
                continue
            self.collision[key] = c
            base = np.asarray(meta["extent"])
            paired = np.asarray(survey.extent(c))
            combined = np.r_[np.minimum(base[:3], paired[:3]), np.maximum(base[3:], paired[3:])]
            if not np.array_equal(base, combined):
                expanded[key] = combined
        change = [i for i, (k, _) in enumerate(site.rows) if k in expanded]
        self.low, self.high = site.lo.copy(), site.hi.copy()
        shapes = np.array(site.assets.shapes, dtype=object, copy=True)
        if change:
            shapes[change], self.low[change], self.high[change] = survey.obbs(
                [site.rows[i] for i in change], expanded
            )
        self.shapes = shapes
        self.changed = np.asarray(change, dtype=int)
        self.additional = s.STRtree(shapes[self.changed])

    def nearby(self, zone):
        ids = self.site.assets.query(zone)
        if self.changed.size:
            more = self.additional.query(zone, predicate="intersects")
            if more.size:
                ids = np.union1d(ids, self.changed[more])
        return ids[~self.site.overhead.grouped[ids]]

    def _profile(self, key):
        path = checked(self.catalogue[key])
        if not path:
            return None
        from scipy.spatial import QhullError

        try:
            pts = vertices(path)
            if key in self.collision:
                pts = np.concatenate([pts, vertices(self.collision[key])])
            return Profile(pts)
        except QhullError:
            # Planar or line-like mesh.
            return None

    def _slice(self, key, low, high):
        profile = self.profile(key)
        return None if profile is None else profile.slice(low, high)

    def layer(self, ids, low, high, precise):
        ids = ids[(self.low[ids] <= high) & (self.high[ids] >= low)]
        shapes = self.shapes[ids]
        if precise and len(ids):
            # Restrict the more expensive operation to substantial envelopes.
            for j in np.flatnonzero(s.area(shapes) >= 9):
                i = ids[j]
                key, row = self.site.rows[i]
                scale = row[8] if len(row) > 8 else 1.0
                if any(row[6:8]) or scale <= 0:
                    continue
                x, y, z, yaw = row[2:6]
                lo = math.floor((max(low, self.low[i]) - z) * 10000 / scale) / 10000
                hi = math.ceil((min(high, self.high[i]) - z) * 10000 / scale) / 10000
                g = self.slice(key, lo, hi)
                if g is None:
                    continue
                if scale != 1.0:
                    g = s.transform(g, lambda p: p * scale)
                shapes[j] = plan.Axis(x, y, yaw).global_geometry(g).intersection(shapes[j])
        return shapes


def stair_clear(faces, row, bounds=None, *, check_steps=False):
    """Clearance above each sloping interval and both exterior half-disks.

    Test discrete exposed floor transitions separately. A continuous ideal
    plane can clear a lip which actually stands above an entire tread.
    """
    landing = row.get("landing", 0.0)
    flight = row.get("sleeve") or (aprons.Flight.fit(row, landing) if landing else None)
    a, b = np.asarray(row["pavement"]), np.asarray(row["terrace"])
    if flight and not flight.uphill:
        a, b = b, a
    delta = b - a
    d = math.hypot(*delta[:2])
    if d <= 0.02:
        return False
    width = terrain.CLEAR
    low = terrain.STEP - terrain.GUARD
    high = terrain.HEAD + 0.04 + terrain.GUARD
    shift = flight.shift if flight else 0.0
    pad = width + abs(shift) + (flight.extension if flight else 0.0)
    bottom, top = np.minimum(a, b) - [pad, pad, 0.39], np.maximum(a, b) + [pad, pad, high + 0.16]
    lo, hi = bounds if bounds is not None else (faces.min(1), faces.max(1))
    keep = np.all((hi >= bottom) & (lo <= top), axis=1)
    if not keep.any():
        return not check_steps
    u, v = delta[:2] / d
    local = (faces[keep] - a) @ np.asarray([[u, -v, 0.0], [v, u, 0.0], [0.0, 0.0, 1.0]])
    section = flight.walk if flight else ((0.0, 0.0), (d, delta[2]))
    for (x, z), (end, h) in zip(section, section[1:]):
        sloped = local.copy()
        sloped[:, :, 2] -= z + (local[:, :, 0] - x) * ((h - z) / (end - x))
        cut = terrain.section(sloped, low, high)
        if len(cut) and s.intersects(cut, s.box(x, min(shift, 0) - width, end, max(shift, 0) + width)).any():
            return False
    for (edge, z), sign in ((section[0], -1), (section[-1], 1)):
        beyond = local[np.any(sign * (local[:, :, 0] - edge) > 0, axis=1)]
        cut = terrain.section(beyond, low + z, high + z)
        if len(cut):
            cap = s.Point(edge, shift if sign < 0 else 0.0).buffer(
                width / math.cos(math.pi / 32), quad_segs=8
            )
            cap = cap.intersection(s.box(edge, -pad * 2, edge + 2 * sign * width, pad * 2))
            if s.intersects(cut, cap).any():
                return False
    if check_steps:
        floors = np.concatenate([local, flight.contact()]) if flight else local
        offsets = (0.0, shift - width, shift, shift + width) if shift else (0.0,)
        for y in offsets:
            crossing = aprons.profile(floors, d, delta[2], y, extension=flight.extension if flight else 0.0)
            if crossing is None or abs(crossing[0]) > low or crossing[2] > terrain.GUARD:
                return False
    return True


class ApronGround:
    """Add the exact scheduled ramp solids to the ordinary ground survey."""

    def __init__(self, base, stairs):
        self.base = base
        self.parts = [
            row["sleeve"].site_collision() for rows in stairs.values() for row in rows if row["sleeve"]
        ]
        boxes = [s.box(*t[:, :, :2].min((0, 1)), *t[:, :, :2].max((0, 1))) for t in self.parts]
        self.index = s.STRtree(boxes)

    def faces(self, zone):
        t = self.base.faces(zone)
        ids = self.index.query(zone)
        if not len(ids):
            return t
        return np.concatenate([t, *(self.parts[i] for i in ids)])
