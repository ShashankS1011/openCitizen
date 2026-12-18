"""A small triangle-mesh toolkit in numpy for building the people: meshes that carry skin weights
and a colour on every vertex through cutting, joining and thickening, plus the handful of shapes
(lofts, tubes, boxes, strips swept along a line) that the clothes and hair are made of.

Conventions: metres; the figure faces -Y, +X is its left, Z is up. A Mesh's "c" is the colour its
slot's plain colour is multiplied by (white = plain), "w" its skin weights (one column a bone).
"""

import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

X, Y, Z = np.array((1.0, 0.0, 0.0)), np.array((0.0, 1.0, 0.0)), np.array((0.0, 0.0, 1.0))


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-12)


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def bump(x, centre, width):
    """1 at centre, falling smoothly to 0 at centre +- width."""
    t = np.clip(1.0 - np.abs((np.asarray(x, float) - centre) / width), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def rotation(axis, angle):
    """3x3 rotation about an axis (radians)."""
    axis = unit(axis)
    x, y, z = axis
    c, s = math.cos(angle), math.sin(angle)
    k = 1.0 - c
    return np.array(((c + x * x * k, x * y * k - z * s, x * z * k + y * s),
                     (y * x * k + z * s, c + y * y * k, y * z * k - x * s),
                     (z * x * k - y * s, z * y * k + x * s, c + z * z * k)))


def arc(a, b):
    """The shortest rotation that takes direction a to direction b."""
    a, b = unit(a), unit(b)
    axis = np.cross(a, b)
    s = np.linalg.norm(axis)
    c = float(np.dot(a, b))
    if s < 1e-9:
        return np.eye(3)
    return rotation(axis / s, math.atan2(s, c))


def frame(x_axis, reference):
    """A right-handed frame (columns x, y, z) whose x is x_axis and whose y leans to reference."""
    x = unit(x_axis)
    z = unit(np.cross(x, reference))
    y = np.cross(z, x)
    return np.stack((x, y, z), axis=1)


def perpendiculars(axis):
    axis = unit(axis)
    other = X if abs(axis[0]) < 0.9 else Y
    e1 = unit(np.cross(axis, other))
    return e1, np.cross(axis, e1)


def hash01(i, seed=0):
    """A repeatable pseudo-random number in 0..1 for every integer (array) i."""
    x = np.sin(np.asarray(i, float) * 12.9898 + seed * 78.233) * 43758.5453
    return x - np.floor(x)


def value_noise(p, scale, seed=0):
    """Smooth 3D noise in -1..1 with features about `scale` metres across."""
    p = np.asarray(p, float) / scale
    cell = np.floor(p).astype(np.int64)
    t = p - cell
    t = t * t * (3.0 - 2.0 * t)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                corner = (cell[..., 0] + dx) * 73856093 ^ (cell[..., 1] + dy) * 19349663 ^ (cell[..., 2] + dz) * 83492791
                value = hash01(corner % 1000003, seed) * 2.0 - 1.0
                weight = (t[..., 0] if dx else 1.0 - t[..., 0]) * (t[..., 1] if dy else 1.0 - t[..., 1]) * (t[..., 2] if dz else 1.0 - t[..., 2])
                out = out + value * weight
    return out


class Mesh:
    """Triangles with, per vertex, any number of attributes (all cut and joined along with it) and,
    per face, a slot name index. `angle` is the fold (degrees) past which an edge is shaded hard."""

    def __init__(self, v, f, slot=0, angle=180.0, **attrs):
        self.v = np.asarray(v, float).reshape(-1, 3)
        self.f = np.asarray(f, np.int64).reshape(-1, 3)
        self.slot = np.full(len(self.f), slot, np.int32) if np.isscalar(slot) else np.asarray(slot, np.int32)
        self.angle = angle
        self.a = {key: np.asarray(value) for key, value in attrs.items()}

    def copy(self):
        return Mesh(self.v.copy(), self.f.copy(), self.slot.copy(), self.angle, **{k: a.copy() for k, a in self.a.items()})

    # -- measurements ---------------------------------------------------------------------
    def face_normals(self):
        a, b, c = self.v[self.f[:, 0]], self.v[self.f[:, 1]], self.v[self.f[:, 2]]
        return np.cross(b - a, c - a)

    def normals(self):
        fn = self.face_normals()
        out = np.zeros_like(self.v)
        for k in range(3):
            np.add.at(out, self.f[:, k], fn)
        return unit(out)

    def edges(self):
        """Unique undirected edges (E, 2) and how many faces each has."""
        e = np.concatenate((self.f[:, (0, 1)], self.f[:, (1, 2)], self.f[:, (2, 0)]))
        e = np.sort(e, axis=1)
        unique, counts = np.unique(e, axis=0, return_counts=True)
        return unique, counts

    def boundary_loops(self):
        """Boundary loops as ordered vertex arrays, each running the way its faces do."""
        e = np.concatenate((self.f[:, (0, 1)], self.f[:, (1, 2)], self.f[:, (2, 0)]))
        key = np.sort(e, axis=1)
        _, inverse, counts = np.unique(key, axis=0, return_inverse=True, return_counts=True)
        rim = e[counts[inverse.reshape(-1)] == 1]
        following = {}
        for a, b in rim:
            following.setdefault(int(a), []).append(int(b))
        loops = []
        while following:
            start = next(iter(following))
            loop = [start]
            current = start
            while True:
                options = following.get(current)
                if not options:
                    following.pop(current, None)
                    break
                step = options.pop()
                if not options:
                    following.pop(current)
                if step == start:
                    break
                loop.append(step)
                current = step
            if len(loop) >= 3:
                loops.append(np.array(loop))
        return loops

    # -- editing --------------------------------------------------------------------------
    def keep_faces(self, mask):
        """The mesh with only the faces chosen (and the vertices they use)."""
        faces = self.f[mask]
        used = np.zeros(len(self.v), bool)
        used[faces.reshape(-1)] = True
        index = np.cumsum(used) - 1
        return Mesh(self.v[used], index[faces], self.slot[mask], self.angle, **{k: a[used] for k, a in self.a.items()})

    def keep_verts(self, mask):
        """Only the faces whose three vertices are all chosen."""
        return self.keep_faces(mask[self.f].all(axis=1))

    def split(self, field):
        """Cuts every triangle the zero line of `field` (one value a vertex) crosses. Returns the
        mesh and, per face, whether it lies on the positive side."""
        field = np.asarray(field, float).copy()
        field[np.abs(field) < 1e-7] = 1e-7
        f = self.f
        s = field[f] > 0.0
        mixed = s.any(axis=1) & ~s.all(axis=1)
        if not mixed.any():
            return self, s.all(axis=1)
        tri = f[mixed]
        pairs = np.concatenate((tri[:, (0, 1)], tri[:, (1, 2)], tri[:, (2, 0)]))
        crossing = (field[pairs[:, 0]] > 0.0) != (field[pairs[:, 1]] > 0.0)
        pairs = np.sort(pairs[crossing], axis=1)
        pairs = np.unique(pairs, axis=0)
        fa, fb = field[pairs[:, 0]], field[pairs[:, 1]]
        t = np.clip(fa / (fa - fb), 0.02, 0.98)
        count = len(self.v)
        new_id = {(int(a), int(b)): count + i for i, (a, b) in enumerate(pairs)}
        v = np.concatenate((self.v, lerp(self.v[pairs[:, 0]], self.v[pairs[:, 1]], t[:, None])))
        attrs = {}
        for key, values in self.a.items():
            tt = t.reshape((-1,) + (1,) * (values.ndim - 1))
            attrs[key] = np.concatenate((values, lerp(values[pairs[:, 0]], values[pairs[:, 1]], tt).astype(values.dtype)))
        faces, slots, side = [], [], []
        mixed_slots = self.slot[mixed]
        for triangle, slot in zip(tri, mixed_slots):
            a, b, c = (int(i) for i in triangle)
            pos = [field[a] > 0.0, field[b] > 0.0, field[c] > 0.0]
            # rotate so that the odd vertex out comes first
            if pos[0] == pos[1]:
                a, b, c = c, a, b
            elif pos[0] == pos[2]:
                a, b, c = b, c, a
            ab = new_id[(min(a, b), max(a, b))]
            ac = new_id[(min(a, c), max(a, c))]
            lone = field[a] > 0.0
            faces += [(a, ab, ac), (ab, b, c), (ab, c, ac)]
            slots += [slot, slot, slot]
            side += [lone, not lone, not lone]
        keep = ~mixed
        all_faces = np.concatenate((f[keep], np.array(faces, np.int64)))
        all_slots = np.concatenate((self.slot[keep], np.array(slots, np.int32)))
        all_side = np.concatenate((s[keep].all(axis=1), np.array(side, bool)))
        return Mesh(v, all_faces, all_slots, self.angle, **attrs), all_side

    def clip(self, field):
        """Only what lies where `field` is positive, with a clean cut along its zero line."""
        mesh, side = self.split(field)
        return mesh.keep_faces(side)

    def score(self, field):
        """Adds an edge along the zero line of `field` and keeps everything."""
        return self.split(field)[0]

    def flip(self):
        self.f = self.f[:, ::-1].copy()
        return self

    def moved(self, matrix3=None, offset=None):
        out = self.copy()
        if matrix3 is not None:
            out.v = out.v @ np.asarray(matrix3).T
        if offset is not None:
            out.v = out.v + np.asarray(offset)
        return out

    def smooth(self, iterations, strength=0.5, mask=None, edges=None):
        """Laplacian smoothing of the positions (in place); mask (0..1 a vertex) limits it."""
        self.v = smooth_values(self.v, self.edges()[0] if edges is None else edges, iterations, strength, mask)
        return self

    def rim(self, depth, normals=None, loops=None, lip=0.0, slot=None):
        """Gives open edges thickness: every boundary loop is turned in toward the inside by
        `depth` (and, with lip, a little way back under), so the cloth is seen to have an edge."""
        normals = self.normals() if normals is None else normals
        loops = self.boundary_loops() if loops is None else loops
        v, f, s = [self.v], [self.f], [self.slot]
        attrs = {k: [a] for k, a in self.a.items()}
        count = len(self.v)
        face_slot = {}
        if slot is None:
            for face, sl in zip(self.f, self.slot):
                for i in face:
                    face_slot[int(i)] = int(sl)
        for loop in loops:
            n = len(loop)
            p = self.v[loop]
            tangent = unit(np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0))
            inward = unit(np.cross(tangent, normals[loop]))      # away from the cloth, in its plane
            rows = [p - normals[loop] * depth]
            if lip > 0.0:
                rows.append(p - normals[loop] * depth - inward * lip)
            previous = loop
            for row in rows:
                ids = np.arange(count, count + n)
                count += n
                v.append(row)
                for k, a in self.a.items():
                    attrs[k].append(a[loop])
                a0, a1 = previous, np.roll(previous, -1)
                b0, b1 = ids, np.roll(ids, -1)
                f.append(np.concatenate((np.stack((a1, a0, b0), axis=1), np.stack((a1, b0, b1), axis=1))))
                sl = np.array([slot if slot is not None else face_slot[int(i)] for i in loop], np.int32)
                s.append(np.concatenate((sl, sl)))
                previous = ids
        return Mesh(np.concatenate(v), np.concatenate(f), np.concatenate(s), self.angle,
                    **{k: np.concatenate(a) for k, a in attrs.items()})

    def weld(self, tolerance=1e-5):
        """Merges vertices that coincide (attributes of the first are kept)."""
        key = np.round(self.v / tolerance).astype(np.int64)
        _, first, inverse = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inverse = inverse.reshape(-1)
        faces = inverse[self.f]
        good = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])
        return Mesh(self.v[first], faces[good], self.slot[good], self.angle, **{k: a[first] for k, a in self.a.items()})

    def subdivide(self):
        """Every triangle into four (new vertices at edge middles; attributes averaged)."""
        e = np.concatenate((self.f[:, (0, 1)], self.f[:, (1, 2)], self.f[:, (2, 0)]))
        key = np.sort(e, axis=1)
        unique, inverse = np.unique(key, axis=0, return_inverse=True)
        inverse = inverse.reshape(-1)
        count, m = len(self.v), len(self.f)
        mid = count + inverse
        ab, bc, ca = mid[:m], mid[m:2 * m], mid[2 * m:]
        a, b, c = self.f[:, 0], self.f[:, 1], self.f[:, 2]
        faces = np.concatenate((np.stack((a, ab, ca), axis=1), np.stack((ab, b, bc), axis=1),
                                np.stack((ca, bc, c), axis=1), np.stack((ab, bc, ca), axis=1)))
        v = np.concatenate((self.v, 0.5 * (self.v[unique[:, 0]] + self.v[unique[:, 1]])))
        attrs = {k: np.concatenate((val, (0.5 * (val[unique[:, 0]].astype(float) + val[unique[:, 1]].astype(float))).astype(val.dtype)))
                 for k, val in self.a.items()}
        return Mesh(v, faces, np.tile(self.slot, 4), self.angle, **attrs)

    def triangles(self):
        return len(self.f)


def smooth_values(values, edges, iterations, strength=0.5, mask=None):
    values = np.asarray(values, float).copy()
    flat = values.reshape(len(values), -1)
    degree = np.bincount(edges.reshape(-1), minlength=len(values)).astype(float)
    degree = np.maximum(degree, 1.0)[:, None]
    w = strength if mask is None else (strength * np.asarray(mask, float))[:, None]
    for _ in range(iterations):
        total = np.zeros_like(flat)
        np.add.at(total, edges[:, 0], flat[edges[:, 1]])
        np.add.at(total, edges[:, 1], flat[edges[:, 0]])
        flat += (total / degree - flat) * w
    return flat.reshape(values.shape)


def join(meshes, angle=None):
    """One mesh from several. Attributes missing from a part are filled with ones (colour) or
    zeros."""
    meshes = [m for m in meshes if m is not None and len(m.f)]
    keys = {}
    for m in meshes:
        for k, a in m.a.items():
            keys[k] = (a.shape[1:], a.dtype)
    v, f, s = [], [], []
    attrs = {k: [] for k in keys}
    count = 0
    for m in meshes:
        v.append(m.v)
        f.append(m.f + count)
        s.append(m.slot)
        for k, (shape, dtype) in keys.items():
            if k in m.a:
                attrs[k].append(m.a[k])
            else:
                attrs[k].append((np.ones if k == "c" else np.zeros)((len(m.v),) + shape, dtype))
        count += len(m.v)
    return Mesh(np.concatenate(v), np.concatenate(f), np.concatenate(s), meshes[0].angle if angle is None else angle,
                **{k: np.concatenate(a) for k, a in attrs.items()})


class Surface:
    """A mesh to measure against: nearest points and rays, with any attribute read off at the hit."""

    def __init__(self, mesh):
        self.mesh = mesh
        self.tree = BVHTree.FromPolygons([tuple(p) for p in mesh.v], [tuple(int(i) for i in t) for t in mesh.f])
        self._normals = None

    def _bary(self, points, faces):
        tri = self.mesh.f[faces]
        a, b, c = self.mesh.v[tri[:, 0]], self.mesh.v[tri[:, 1]], self.mesh.v[tri[:, 2]]
        v0, v1, v2 = b - a, c - a, points - a
        d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
        d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
        denom = np.maximum(d00 * d11 - d01 * d01, 1e-18)
        v = np.clip((d11 * d20 - d01 * d21) / denom, 0.0, 1.0)
        w = np.clip((d00 * d21 - d01 * d20) / denom, 0.0, 1.0)
        u = np.clip(1.0 - v - w, 0.0, 1.0)
        total = np.maximum(u + v + w, 1e-12)
        return tri, np.stack((u, v, w), axis=1) / total[:, None]

    def nearest(self, points, reach=10.0):
        """Closest surface points: (positions, face index, distance)."""
        points = np.asarray(points, float)
        hits = np.empty_like(points)
        faces = np.zeros(len(points), np.int64)
        dist = np.zeros(len(points))
        find = self.tree.find_nearest
        for i, p in enumerate(points):
            hit = find(Vector(p), reach)
            if hit[0] is None:
                hits[i], faces[i], dist[i] = p, -1, reach
            else:
                hits[i], faces[i], dist[i] = hit[0], hit[2], hit[3]
        return hits, faces, dist

    def read(self, name, points, faces):
        """Attribute `name` (or "n" for the smooth normal) at points known to lie on faces."""
        values = self.normals() if name == "n" else self.mesh.a[name]
        tri, bary = self._bary(points, np.maximum(faces, 0))
        shape = (-1,) + (1,) * (values.ndim - 1)
        return (values[tri[:, 0]] * bary[:, 0].reshape(shape) + values[tri[:, 1]] * bary[:, 1].reshape(shape)
                + values[tri[:, 2]] * bary[:, 2].reshape(shape))

    def normals(self):
        if self._normals is None:
            self._normals = self.mesh.normals()
        return self._normals

    def ray(self, origins, directions, reach=10.0):
        """First hits along rays: (positions, face index (-1 = miss), distance)."""
        origins = np.asarray(origins, float)
        directions = np.broadcast_to(np.asarray(directions, float), origins.shape)
        hits = np.empty_like(origins)
        faces = np.full(len(origins), -1, np.int64)
        dist = np.full(len(origins), reach)
        cast = self.tree.ray_cast
        for i in range(len(origins)):
            hit = cast(Vector(origins[i]), Vector(directions[i]), reach)
            if hit[0] is None:
                hits[i] = origins[i] + directions[i] * reach
            else:
                hits[i], faces[i], dist[i] = hit[0], hit[2], hit[3]
        return hits, faces, dist


# ----------------------------------------------------------------------------------------------
# Shapes.
# ----------------------------------------------------------------------------------------------

def grid_faces(rows, cols, close_cols=False, close_rows=False, offset=0):
    """Triangles for a rows x cols grid of vertices numbered row by row."""
    r = np.arange(rows if close_rows else rows - 1)
    c = np.arange(cols if close_cols else cols - 1)
    rr, cc = np.meshgrid(r, c, indexing="ij")
    r0, c0 = rr.reshape(-1), cc.reshape(-1)
    r1, c1 = (r0 + 1) % rows, (c0 + 1) % cols
    a, b, c_, d = r0 * cols + c0, r0 * cols + c1, r1 * cols + c1, r1 * cols + c0
    return np.concatenate((np.stack((a, b, c_), axis=1), np.stack((a, c_, d), axis=1))) + offset


def loft(rings, slot=0, closed=True, caps=(False, False), angle=180.0, flip=False):
    """A skin over a stack of rings (R, n, 3). With closed, each ring is a loop; caps fills the
    first and last ring with a fan."""
    rings = np.asarray(rings, float)
    rows, cols = rings.shape[:2]
    v = rings.reshape(-1, 3)
    f = grid_faces(rows, cols, close_cols=closed)
    extra_v, extra_f = [], []
    count = len(v)
    for which, row in ((0, 0), (1, rows - 1)):
        if not caps[which]:
            continue
        extra_v.append(rings[row].mean(axis=0))
        ids = np.arange(cols) + row * cols
        nxt = np.roll(ids, -1)
        centre = np.full(cols, count)
        fan = np.stack((centre, nxt, ids), axis=1) if which == 0 else np.stack((centre, ids, nxt), axis=1)
        extra_f.append(fan if closed else fan[:-1])
        count += 1
    if extra_v:
        v = np.concatenate((v, np.array(extra_v)))
        f = np.concatenate([f] + extra_f)
    mesh = Mesh(v, f, slot, angle)
    # rings are expected to run anticlockwise seen from the far end; flip if asked
    return mesh.flip() if flip else mesh


def ring(centre, e1, e2, r1, r2=None, n=12, start=0.0):
    angles = start + np.arange(n) * (2.0 * math.pi / n)
    r2 = r1 if r2 is None else r2
    return np.asarray(centre) + np.outer(np.cos(angles) * r1, e1) + np.outer(np.sin(angles) * r2, e2)


def cylinder(p0, p1, r0, r1=None, n=10, slot=0, caps=(True, True), angle=40.0, steps=None):
    """A turned shape between two points; steps = [(t along 0..1, radius)] gives a profile."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    axis = unit(p1 - p0)
    e1, e2 = perpendiculars(axis)
    profile = steps if steps is not None else [(0.0, r0), (1.0, r0 if r1 is None else r1)]
    rings = np.array([ring(lerp(p0, p1, t), e1, e2, r, n=n) for t, r in profile])
    return orient_outward(loft(rings, slot, True, caps, angle))


def box(centre, ax, ay, az, hx, hy, hz, slot=0, angle=30.0, taper=1.0):
    """A box given its centre, three axes and half sizes; taper narrows the +z face."""
    ax, ay, az = unit(ax), unit(ay), unit(az)
    corners = []
    for sz, k in ((-1, 1.0), (1, taper)):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            corners.append(np.asarray(centre) + ax * hx * sx * k + ay * hy * sy * k + az * hz * sz)
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    # separate vertices per face so that the box shades flat
    v, f = [], []
    for quad in quads:
        base = len(v)
        v += [corners[i] for i in quad]
        f += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    return orient_outward(Mesh(np.array(v), np.array(f), slot, angle))


def orient_outward(mesh):
    """Flips the whole mesh if it is inside out (signed volume negative)."""
    a, b, c = mesh.v[mesh.f[:, 0]], mesh.v[mesh.f[:, 1]], mesh.v[mesh.f[:, 2]]
    centre = mesh.v.mean(axis=0)
    volume = np.einsum("ij,ij->i", a - centre, np.cross(b - centre, c - centre)).sum()
    if volume < 0.0:
        mesh.flip()
    return mesh


def path_frames(path, up):
    """Tangents and two side vectors along a polyline; `up` (one vector or one a point) is the
    side that should lean to e2."""
    path = np.asarray(path, float)
    tangent = np.empty_like(path)
    tangent[1:-1] = path[2:] - path[:-2]
    tangent[0], tangent[-1] = path[1] - path[0], path[-1] - path[-2]
    tangent = unit(tangent)
    up = np.broadcast_to(np.asarray(up, float), path.shape)
    e1 = unit(np.cross(up, tangent))
    e2 = np.cross(tangent, e1)
    return tangent, e1, e2


def resample(path, count=None, spacing=None, closed=False):
    """Points evenly spaced along a polyline."""
    path = np.asarray(path, float)
    if closed:
        path = np.concatenate((path, path[:1]))
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    s = np.concatenate(((0.0,), np.cumsum(seg)))
    if count is None:
        count = max(2, int(round(s[-1] / spacing)) + 1)
    targets = np.linspace(0.0, s[-1], count + 1)[:-1] if closed else np.linspace(0.0, s[-1], count)
    return np.stack([np.interp(targets, s, path[:, k]) for k in range(3)], axis=1)


def smooth_path(path, iterations=2, closed=False):
    path = np.asarray(path, float).copy()
    for _ in range(iterations):
        if closed:
            path = 0.25 * np.roll(path, 1, axis=0) + 0.5 * path + 0.25 * np.roll(path, -1, axis=0)
        else:
            path[1:-1] = 0.25 * path[:-2] + 0.5 * path[1:-1] + 0.25 * path[2:]
    return path


def tube(path, radius, n=8, slot=0, up=Z, closed=False, caps=(True, True), angle=180.0, squash=1.0):
    """A round (or, with squash, oval: e2 radius = radius * squash) tube along a polyline; radius
    may be one number or one a point."""
    path = np.asarray(path, float)
    radius = np.broadcast_to(np.asarray(radius, float), (len(path),))
    _, e1, e2 = path_frames(path, up)
    angles = np.arange(n) * (2.0 * math.pi / n)
    rings = (path[:, None, :] + radius[:, None, None] * (np.cos(angles)[None, :, None] * e1[:, None, :]
                                                         + squash * np.sin(angles)[None, :, None] * e2[:, None, :]))
    if closed:
        v = rings.reshape(-1, 3)
        return orient_outward(Mesh(v, grid_faces(len(path), n, close_cols=True, close_rows=True), slot, angle))
    return orient_outward(loft(rings, slot, True, caps, angle))


def strip(path, normals, profile, slot=0, closed=False, angle=40.0, close_profile=True):
    """Sweeps a flat outline along a path. `profile` is a list of (across, out) points: across is
    along normal x tangent, out is along the normal (one a path point). The outline is closed into
    a solid section unless close_profile is False."""
    path = np.asarray(path, float)
    normals = unit(np.broadcast_to(np.asarray(normals, float), path.shape))
    tangent = np.empty_like(path)
    if closed:
        tangent = np.roll(path, -1, axis=0) - np.roll(path, 1, axis=0)
    else:
        tangent[1:-1] = path[2:] - path[:-2]
        tangent[0], tangent[-1] = path[1] - path[0], path[-1] - path[-2]
    tangent = unit(tangent)
    side = unit(np.cross(normals, tangent))
    profile = np.asarray(profile, float)
    if profile.ndim == 2:
        profile = np.broadcast_to(profile, (len(path),) + profile.shape)
    rings = path[:, None, :] + profile[:, :, 0:1] * side[:, None, :] + profile[:, :, 1:2] * normals[:, None, :]
    rows, cols = rings.shape[:2]
    v = rings.reshape(-1, 3)
    f = grid_faces(rows, cols, close_cols=close_profile, close_rows=closed)
    mesh = Mesh(v, f, slot, angle)
    if not closed and close_profile:
        count = len(v)
        ends_v, ends_f = [], []
        for row, way in ((0, 0), (rows - 1, 1)):
            ids = np.arange(cols) + row * cols
            ends_v.append(rings[row].mean(axis=0))
            centre = np.full(cols, count)
            fan = np.stack((centre, np.roll(ids, -1), ids), axis=1) if way == 0 else np.stack((centre, ids, np.roll(ids, -1)), axis=1)
            ends_f.append(fan)
            count += 1
        mesh = Mesh(np.concatenate((v, np.array(ends_v))), np.concatenate([f] + ends_f), slot, angle)
    if close_profile:
        orient_outward(mesh)
    return mesh


def disc(centre, normal, radius, tall, n=10, slot=0, dome=0.0, angle=40.0):
    """A button or stud: a low cylinder standing on a surface, optionally domed."""
    normal = unit(normal)
    steps = [(0.0, radius), (1.0, radius)] if dome <= 0.0 else [(0.0, radius), (0.6, radius), (1.0, radius * (1.0 - dome))]
    return cylinder(np.asarray(centre) - normal * tall * 0.3, np.asarray(centre) + normal * tall, radius, n=n, slot=slot,
                    caps=(False, True), angle=angle, steps=steps)


def solidify(mesh, thickness, normals=None):
    """A closed solid from an open sheet: the sheet, a copy pushed back by thickness, and walls."""
    normals = mesh.normals() if normals is None else normals
    loops = mesh.boundary_loops()
    back = mesh.copy()
    back.v = mesh.v - normals * thickness
    back.flip()
    count = len(mesh.v)
    walls, wall_slots = [], []
    slot_of = {}
    for face, sl in zip(mesh.f, mesh.slot):
        for i in face:
            slot_of[int(i)] = int(sl)
    for loop in loops:
        a0, a1 = loop, np.roll(loop, -1)
        walls.append(np.concatenate((np.stack((a1, a0, a0 + count), axis=1), np.stack((a1, a0 + count, a1 + count), axis=1))))
        sl = np.array([slot_of[int(i)] for i in loop], np.int32)
        wall_slots.append(np.concatenate((sl, sl)))
    out = join([mesh, back])
    if walls:
        out.f = np.concatenate([out.f] + walls)
        out.slot = np.concatenate([out.slot] + wall_slots)
    out.angle = mesh.angle
    return out


def resample_attributes(target, source, names=None):
    """Gives `target` the attributes of `source` read at the nearest points of its surface."""
    surface = Surface(source)
    hits, faces, _ = surface.nearest(target.v)
    for key in (names or source.a.keys()):
        target.a[key] = surface.read(key, hits, faces).astype(source.a[key].dtype)
    return target


def decimate(mesh, ratio):
    """Fewer triangles by Blender's edge-collapse, the attributes read back off the original."""
    import bpy
    if ratio >= 0.999:
        return mesh
    data = bpy.data.meshes.new("decimate")
    data.from_pydata(mesh.v.tolist(), [], mesh.f.tolist())
    data.update()
    obj = bpy.data.objects.new("decimate", data)
    bpy.context.scene.collection.objects.link(obj)
    data.polygons.foreach_set("material_index", mesh.slot.astype(np.int32))
    for i in range(int(mesh.slot.max()) + 1):
        data.materials.append(None)
    modifier = obj.modifiers.new("Decimate", "DECIMATE")
    modifier.ratio = ratio
    modifier.use_collapse_triangulate = True
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    result = obj.evaluated_get(depsgraph).to_mesh()
    count = len(result.vertices)
    co = np.empty(count * 3)
    result.vertices.foreach_get("co", co)
    result.calc_loop_triangles()
    tris = np.empty(len(result.loop_triangles) * 3, dtype=np.int32)
    result.loop_triangles.foreach_get("vertices", tris)
    slots = np.empty(len(result.loop_triangles), dtype=np.int32)
    result.loop_triangles.foreach_get("material_index", slots)
    out = Mesh(co.reshape(-1, 3), tris.reshape(-1, 3), slots, mesh.angle)
    obj.evaluated_get(depsgraph).to_mesh_clear()
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(data)
    return resample_attributes(out, mesh)
