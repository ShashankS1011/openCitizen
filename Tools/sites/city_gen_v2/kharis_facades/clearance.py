"""Place the assemblies on measured elevations, preserving the working shops."""

from __future__ import annotations

from collections import Counter, OrderedDict

import numpy as np

from ..kharis_windworks import clearance as C
from ..mesh_contacts import _touch, groups
from ..walkin_survey import read_triangles
from .corners import QUOINS
from .halls import VISORS, dimensions, loading, openings
from .survey import Survey


def _overlap(low, high, a, b):
    return (
        (high[:, 0] >= a[0])
        & (high[:, 1] >= a[1])
        & (high[:, 2] >= a[2])
        & (low[:, 0] <= b[0])
        & (low[:, 1] <= b[1])
        & (low[:, 2] <= b[2])
    )


def contact(a, b):
    """Exact surface contact, including coplanar and shared-edge cases."""
    if not len(a) or not len(b):
        return False
    low, high = C._bounds(a)
    b = b[_overlap(b.min(1), b.max(1), low, high)]
    if not len(b):
        return False
    low, high = C._bounds(b)
    a = a[_overlap(a.min(1), a.max(1), low, high)]
    if len(a) < len(b):
        a, b = b, a
    if not len(b):
        return False
    amin, amax = a.min(1), a.max(1)
    bmin, bmax = b.min(1), b.max(1)
    step = max(1, 16384 // len(a))
    for offset in range(0, len(b), step):
        sl = slice(offset, offset + step)
        mask = np.ones((len(a), len(bmin[sl])), dtype=bool)
        for axis in (1, 0, 2):
            mask &= amax[:, axis, None] >= bmin[sl, axis]
            mask &= amin[:, axis, None] <= bmax[sl, axis]
        i, j = np.nonzero(mask)
        for k in range(0, len(i), 384):
            pick = slice(k, k + 384)
            if _touch(a[i[pick]], b[offset + j[pick]], 0.00015).any():
                return True
    return False


class Module:
    def __init__(self, file):
        self.name = file.stem[5:]
        self.path = file
        self.visual = read_triangles(file.read_bytes())
        self.groups = None
        hull = file.with_name(file.stem + "_c.glb")
        self.body = read_triangles(hull.read_bytes()) if hull.exists() else self.visual[:0]
        self.faces = np.concatenate([self.visual, self.body]) if len(self.body) else self.visual
        self.lo, self.hi = C._bounds(self.faces)
        self.cloud = (self.lo + self.hi) * 0.5 + C.SIGNS * (self.hi - self.lo) * 0.5
        # Each box encloses complete triangles, never just their centres.
        k = np.floor(self.faces.mean(1) / [0.551, 0.443, 0.632])
        code = k[:, 0] + k[:, 1] * 32 + k[:, 2] * 1024
        if self.name == "shoe":
            # Separate the long top tie from the low, outer fork. Its
            # aggregate box would otherwise run through the corner cap.
            code += (self.faces[:, :, 1].max(1) < -0.644) * 1048576
        self.boxes = np.asarray([C._bounds(self.faces[code == t]) for t in np.unique(code)])

    def contact_groups(self):
        if self.groups is None:
            self.groups = groups(self.visual)
        return self.groups


class Catalog:
    """Evaluate each local mounting pattern once, including all original apertures."""

    def __init__(self, directory, names):
        self.modules = {k: Module(directory / ("kc01_" + k + ".glb")) for k in names}
        self.shells = {}
        self.results = {}

    def check(self, file, seat):
        if file not in self.shells:
            self.shells[file] = list(loading(file))
        key = (file.stem, seat)
        if key not in self.results:
            if seat.name in QUOINS:
                self.results[key] = self._corner(file.stem, self.shells[file], seat)
            else:
                self.results[key] = self._check(file.stem, self.shells[file][seat.face], seat)
        return self.results[key]

    def _corner(self, host, shells, seat):
        # The right end of this elevation is the left end of the next.
        # Relative to the outside corner, positive Y is out of this wall
        # and positive X is out of the next wall. Check both seats.
        part = self.modules[seat.name]
        kind, half, distance, head = dimensions(host, seat.face)
        if (
            seat.x != half
            or seat.lift != 0.0
            or seat.stand != 0.0
            or part.hi[2] > head - 0.323
            or part.hi[0] > 0.605
            or -part.lo[1] > 0.605
        ):
            return "corner outline"
        local = part.faces * [1.0, -1.0, 1.0]
        if C.intersects(local, np.array([-1.0, -1.0, -2.0]), np.array([-0.176, -0.176, 8.0])):
            return "corner bedding"
        next_face = (seat.face + 1) % 4
        a = local + [half, 0.0, 0.0]
        b = local[:, :, [1, 0, 2]] * [-1.0, 1.0, 1.0] + [-distance, 0.0, 0.0]
        tags = part.contact_groups()
        for face, new in ((seat.face, a), (next_face, b)):
            old = shells[face]
            for label, lo, hi in openings(kind, face):
                if C.intersects(new, np.asarray(lo), np.asarray(hi)):
                    return label
            if not contact(new[: len(tags)], old):
                return "corner contact"
            high = old.max(1)
            if contact(new, old[(high[:, 1] > 0.159) & (high[:, 2] > 0.072)]):
                return "host relief"
        if len(np.unique(tags)) != 1:
            return "split corner"
        return ""

    def _check(self, host, old, seat):
        part = self.modules[seat.name]
        kind, span, offset, head = dimensions(host, seat.face)
        origin = np.asarray([seat.x, seat.stand, seat.lift])
        # Only a thin bed in the wall is allowed. Leave the heads of
        # the original walls and every roof socket alone.
        a = (part.lo[0], -part.hi[1], part.lo[2]) + origin
        b = (part.hi[0], -part.lo[1], part.hi[2]) + origin
        if a[1] < -0.176 or a[0] < -span + 0.008 or b[0] > span - 0.008 or b[2] > head - 0.323:
            return "outline"

        def outward(faces):
            return faces * [1.0, -1.0, 1.0] + origin

        new = outward(part.faces)
        for label, lo, hi in openings(kind, seat.face):
            if C.intersects(new, np.asarray(lo), np.asarray(hi)):
                return label
        # Test the complete visible mesh in every independently connected
        # group. A case clipped to a visor must touch the original visor.
        tags = part.contact_groups()
        for j in np.unique(tags):
            t = new[: len(tags)][tags == j]
            if not contact(t, old):
                return "unseated"
        # Test all old protrusions individually. Seat through the main
        # plaster and foundation, and through the underside of the original
        # visor for an attached knee or a hanging textile. Keep every other
        # blade sign, roll, light and fitting clear.
        p = old.max(1)
        prominent = (p[:, 1] > 0.159) & (p[:, 2] > 0.072)
        if (
            seat.face == 0
            and kind in VISORS
            and seat.name in ("wine", "bread", "cloth", "resin", "madder", "indigo")
        ):
            level = VISORS[kind][0]
            prominent &= old[:, :, 2].min(1) < level - 0.016
        if seat.face == 0 and kind in VISORS and seat.name == "shoe":
            # Only the surveyed planar underside receives the tie.
            flat = np.max(abs(old[:, :, 2] - VISORS[kind][0]), axis=1) < 0.006
            if not contact(new, old[flat]):
                return "missing soffit"
            prominent &= ~flat
        if contact(new, old[prominent]):
            return "host relief"
        return ""


class Triangles:
    """Bounded cache of adjacent hulls and renders in their original frames."""

    def __init__(self, limit=12 * 2**20):
        self.cache = OrderedDict()
        self.limit = limit
        self.used = 0

    def get(self, f):
        if f in self.cache:
            self.cache.move_to_end(f)
            return self.cache[f]
        tri = read_triangles(f.read_bytes())
        pack = (tri, tri.min(1), tri.max(1))
        size = sum(p.nbytes for p in pack)
        while self.cache and self.used + size > self.limit:
            self.used -= sum(p.nbytes for p in self.cache.popitem(last=False)[1])
        self.cache[f] = pack
        self.used += size
        return pack


class Field:
    def __init__(self, city: Survey, directory, names):
        self.city = city
        self.book = Catalog(directory, names)
        self.cache = Triangles()
        self.draws = []
        self.placed = C.Index()
        self.rejected = Counter()
        self.obstacles = Counter()

    @staticmethod
    def _touches(module, other, gap):
        a, b = other.min(1), other.max(1)
        for lo, hi in module.boxes:
            pick = _overlap(a, b, lo - gap, hi + gap)
            if pick.any() and C.intersects(other[pick], lo - gap, hi + gap):
                return True
        return False

    def _surroundings(self, building, module, origin, matrix, lo, hi):
        st = self.city
        if any(np.all(a < hi) and np.all(b > lo) for a, b in st.reserved):
            return "reservation"
        scale = building.scale
        for j in st.paths.find(lo, hi):
            a, b, r, h = st.routes[j]
            start, end = (a - origin) @ matrix, (b - origin) @ matrix
            down, up = np.array([r, r, h]) / scale, np.array([r, r, 0.08]) / scale
            if C._slab(start, end, module.boxes[:, 0] - down, module.boxes[:, 1] + up):
                # A triangle group can include a post and its lintel.
                # In that case the aggregate box covers the door itself.
                # Prove the entire path against each enclosing face box,
                # including the paired solid. Keep every blocked seat out.
                if C._slab(start, end, module.faces.min(1) - down, module.faces.max(1) + up):
                    return "route"
        for j in st.loads.find(lo, hi):
            point, axes, extent = st.bearing[j]
            posed = (module.faces @ np.linalg.inv(matrix) + (origin - point)) @ axes
            if C.intersects(posed, -extent, extent):
                return "streamed step or structure"
        # Leave explicit separation from a split module on this wall
        # or a neighbouring hall. HISM order is immaterial to clearances.
        for j in self.placed.find(lo - 0.011, hi + 0.011):
            prev, other, pose = self.draws[j]
            t = self.book.modules[other.name].faces
            transform = C.turn(pose[3]) * prev.scale
            f = (t @ transform.T + (pose[:3] - origin)) @ matrix
            if self._touches(module, f, 0.011 / scale):
                return "other fitting"
        for j in st.solid.find(lo, hi):
            if j == building.index:
                continue
            r = st.rows[j]
            key = r[0]
            kind = st.ids[key]
            # The new feet extend down through the paving to prevent
            # gaps across the height range of the existing foundation.
            # Only a real paving tile below the shop floor is a support.
            if kind == "fs_bazaar_plaza_tile_8m" and st.high[j, 2] < building.centre[2] - 0.025:
                continue
            gap = C.CRAFT_GAP if kind.startswith(("kh01_", "pp01_cart_")) else C.STRUCTURE_GAP
            perp = C.rotation(r)
            inverse = np.linalg.inv(perp)
            centre = (0.5 * (lo + hi) - r[2:5]) @ inverse.T
            extent = np.abs(inverse) @ (0.5 * (hi - lo) + gap)
            for f in (st.files[key], st.hulls[key]):
                if f is None:
                    continue
                tri, a, b = self.cache.get(f)
                keep = _overlap(a, b, centre - extent, centre + extent)
                if not keep.any():
                    continue
                q = (tri[keep] @ perp.T + (r[2:5] - origin)) @ matrix
                good = _overlap(q.min(1), q.max(1), module.lo - gap / scale, module.hi + gap / scale)
                if good.any() and self._touches(module, q[good], gap / scale):
                    self.obstacles[kind] += 1
                    return "neighbour"
        return ""

    def eligible(self, building, seat):
        mesh = self.city.files[building.row[0]]
        issue = self.book.check(mesh, seat)
        if issue:
            self.rejected[issue] += 1
            return False
        module = self.book.modules[seat.name]
        pose = seat.pose(building)
        origin = np.asarray(pose[:3])
        axes = C.turn(pose[3])
        cloud = module.cloud @ axes.T * building.scale + origin
        lo, hi = cloud.min(0), cloud.max(0)
        failure = self._surroundings(building, module, origin, axes / building.scale, lo, hi)
        if failure:
            self.rejected[failure] += 1
            return False
        self.placed.add(len(self.draws), lo, hi)
        self.draws.append((building, seat, pose))
        return True
