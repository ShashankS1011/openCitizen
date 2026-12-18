"""Numpy-only exact narrow phase for linear sweeps of upright character capsules.

The swept vertical axis is a filled parallelogram (a segment at a stationary
point). A capsule touches a triangle when the distance to that axis sweep is
less than its radius. Test edge-to-face piercings, both sets of vertex-to-face
projections and the closest point of every edge pair. Units are local metres.
"""

from __future__ import annotations

import numpy as np


def dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def plane(a, b):
    """Distance squared of vertices of a to interior of b, including edge crossings."""
    normal = np.cross(b[:, 1] - b[:, 0], b[:, -1] - b[:, 0])
    d = np.linalg.norm(normal, axis=1)
    n = normal / np.maximum(d[:, None], 1e-20)
    h = dot(a - b[:, :1], n[:, None])
    q = np.roll(h, -1, axis=1)
    t = np.clip(np.divide(h, h - q, out=np.zeros_like(h), where=np.abs(h - q) > 1.0e-14), 0.0, 1.0)
    hits = a + (np.roll(a, -1, axis=1) - a) * t[..., None]
    vertices = np.concatenate((a, hits), axis=1)
    ok = np.concatenate((np.ones_like(h, dtype=bool), h * q <= 0), axis=1) & (d[:, None] > 1.0e-13)
    for i in range(len(b[0])):
        inward = np.cross(n, b[:, i] - b[:, i - 1])
        ok &= dot(vertices - b[:, i - 1, None], inward[:, None]) >= -2.0e-10
    distances = np.concatenate((h * h, np.zeros_like(h)), axis=1)
    return np.min(np.where(ok, distances, np.inf), axis=1)


def edge(a, b):
    """Minimum over all pairs of finite edges, including parallel segments."""
    ab = np.roll(a, -1, axis=1) - a
    cd = np.roll(b, -1, axis=1) - b
    x = ab[:, :, None]
    y = cd[:, None, :]
    w = a[:, :, None] - b[:, None, :]
    xx = dot(x, x)
    xy = dot(x, y)
    yy = dot(y, y)
    xw = dot(x, w)
    yw = dot(y, w)
    det = xx * yy - xy * xy
    t = np.clip(
        np.divide(xy * yw - yy * xw, det, out=np.zeros_like(det), where=det > 1.0e-14 * xx * yy),
        0.0,
        1.0,
    )
    s = np.clip((xy * t + yw) / np.maximum(yy, 1.0e-22), 0.0, 1.0)
    t = np.clip((xy * s - xw) / np.maximum(xx, 1.0e-22), 0.0, 1.0)
    v = w + x * t[..., None] - y * s[..., None]
    return np.min(dot(v, v), axis=(1, 2))


def separation(tri, a, b, length):
    """Spine bottom a to b. Length is the constant vertical span between sphere centres."""
    up = [0.0, 0.0, length]
    quad = np.stack((a, b, b + up, a + up), axis=1)
    return np.sqrt(np.minimum.reduce([plane(tri, quad), plane(quad, tri), edge(tri, quad)]))


def matrix(degrees):
    """Right-handed yaw for row vectors in the generation coordinate frame."""
    c, s = np.cos(np.deg2rad(degrees)), np.sin(np.deg2rad(degrees))
    return np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]])


def intersects(lo, hi, a, b):
    return np.all((lo <= b) & (hi >= a), axis=-1)


def rounded(p):
    return [round(float(v), 5) for v in p]


class Triangles:
    """Small spatial index local to one project or one filtered mesh."""

    BATCH = 64

    def index_faces(self, faces):
        self.tri = np.asarray(faces, dtype=np.float64).reshape(-1, 3, 3)
        if not np.isfinite(self.tri).all():
            raise ValueError("Non-finite mesh positions")
        t = self.tri
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        self.level = n[:, 2] > 0.72 * np.linalg.norm(n, axis=1)
        self.x0, self.y0, self.z0 = np.ascontiguousarray(t.min(1).T)
        self.x1, self.y1, self.z1 = np.ascontiguousarray(t.max(1).T)
        self._order = None
        if len(t) >= 4096:
            # Locality affects only the cost of a query. A group envelope
            # always contains the full faces, including long walls and roofs.
            gx = np.floor((self.x0 + self.x1) / 8.0)
            gy = np.floor((self.y0 + self.y1) / 8.0)
            self._order = np.lexsort((self.z0, gy, gx))
            self._ids = np.arange(self.BATCH)
            starts = np.arange(0, len(t), self.BATCH)
            self._groups = tuple(
                np.minimum.reduceat(a[self._order], starts) for a in (self.x0, self.y0, self.z0)
            ) + tuple(
                np.maximum.reduceat(a[self._order], starts) for a in (self.x1, self.y1, self.z1)
            )

    def box(self, lo, hi, floor=False):
        if self._order is not None:
            a, b, c, u, v, w = self._groups
            groups = np.flatnonzero(
                (u >= lo[0])
                & (v >= lo[1])
                & (w >= lo[2])
                & (a <= hi[0])
                & (b <= hi[1])
                & (c <= hi[2])
            )
            if not len(groups):
                return groups
            if len(groups) < len(a) * 0.4:
                ix = (groups[:, None] * self.BATCH + self._ids).ravel()
                order = self._order[ix[ix < len(self.tri)]]
                mask = (
                    (self.x1[order] >= lo[0])
                    & (self.y1[order] >= lo[1])
                    & (self.z1[order] >= lo[2])
                )
                mask &= (
                    (self.x0[order] <= hi[0])
                    & (self.y0[order] <= hi[1])
                    & (self.z0[order] <= hi[2])
                )
                if floor:
                    mask &= self.level[order]
                # Preserve tie breaking at coplanar joints in original GLB order.
                return np.sort(order[mask])
        mask = (self.x1 >= lo[0]) & (self.y1 >= lo[1]) & (self.z1 >= lo[2])
        mask &= (self.x0 <= hi[0]) & (self.y0 <= hi[1]) & (self.z0 <= hi[2])
        if floor:
            mask &= self.level
        return np.flatnonzero(mask)

    def ray(self, eye, direction, distance):
        """First two-sided surface hit along a finite ray, or (None, None)."""
        d = np.asarray(direction, float)
        norm = np.linalg.norm(d)
        if not np.isfinite(norm) or norm < 1.0e-9 or not np.isfinite(distance) or distance <= 0.0:
            raise ValueError("Invalid ray")
        d = d / norm
        end = eye + d * distance
        idx = self.box(np.minimum(eye, end), np.maximum(eye, end))
        if len(idx):
            t = self.tri[idx]
            ab, ac = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
            p = np.cross(d, ac)
            v = eye - t[:, 0]
            q = np.cross(v, ab)
            det = dot(ab, p)
            valid = abs(det) > 1.0e-10
            divisor = np.where(valid, det, 1.0)
            s, u, depth = dot(p, v) / divisor, dot(q, d) / divisor, dot(q, ac) / divisor
            inside = valid & (s >= -1.0e-9) & (u >= -1.0e-9) & (s + u <= 1.000000001)
            ok = inside & (depth >= 0.0) & (depth <= distance)
            if ok.any():
                j = np.argmin(np.where(ok, depth, np.inf))
                return float(depth[j]), int(idx[j])
        return None, None


def body_hits(index, records, radius, height, tolerance=0.001):
    """Yield (segment, face, distance to swept spine) for each penetration.

    records are centreline foot poses after shoe/grade offsets, in metres.
    Bound temporary memory even when a district contains a very long route.
    """
    if not (0 < radius < 0.9 and 2 * radius < height < 3.0 and 0.0 <= tolerance < radius):
        raise ValueError("Invalid capsule dimensions or contact tolerance")
    edges = np.asarray(records, dtype=float).reshape(-1, 2, 3)
    if not len(edges):
        return
    reach = [radius, radius, 0.0]
    lo = edges.min(1) - reach
    hi = edges.max(1) + [radius, radius, height]

    def measure(pairs):
        seg, face = np.concatenate(pairs).T
        for off in range(0, len(seg), 8192):
            ix = slice(off, off + 8192)
            indices, faces = seg[ix], face[ix]
            a, b = edges[indices].transpose(1, 0, 2)
            a[:, 2] += radius
            b[:, 2] += radius
            dist = separation(index.tri[faces], a, b, height - 2.0 * radius)
            for i in np.flatnonzero(dist < radius - tolerance):
                yield int(indices[i]), int(faces[i]), float(dist[i])

    pairs = []
    length = 0
    for i, (a, b) in enumerate(zip(lo, hi)):
        faces = index.box(a, b)
        if len(faces):
            pairs.append(np.column_stack((np.full_like(faces, i), faces)))
            length += len(faces)
        if length >= 8192:
            yield from measure(pairs)
            pairs.clear()
            length = 0
    if pairs:
        yield from measure(pairs)
