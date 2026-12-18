"""Offline collision-floor ray probes for generated modular city tiles.

Resolve samples against the actual export triangles in tile coordinates. A
centroid tree per radius bucket avoids assuming that all streets are short.
Thin ornamental strips (which do not enter the collision GLB) are ignored.
"""

from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree


def tiles(geometry, roads):
    from .build_meridian_next_chunks import build_chunk
    for chunk in geometry["chunks"]:
        solids = [tris for (_, solid), tris in build_chunk(chunk, roads).triangles().items() if solid]
        yield np.concatenate(solids).astype("f8") + chunk["origin"]


def surface_delta(points, chunks, *, below=2., above=2.):
    """Highest upward, walkable hit's signed Z difference from each sample."""
    best = np.full(len(points), -np.inf)
    q = np.asarray(points, dtype="f8")
    if not len(points):
        return best
    for triangles in chunks:
        v0 = triangles[:, 0]
        a, b = triangles[:, 1] - v0, triangles[:, 2] - v0
        normal = np.cross(a, b)
        keep = (normal[:, 2] > 1e-7) & (np.linalg.norm(normal, axis=1) < 1.4 * normal[:, 2])
        if not np.any(keep):
            continue
        t, a, b, normal, v0 = (v[keep] for v in (triangles, a, b, normal, v0))
        centers = t[:, :, :2].mean(1)
        radius = np.max(np.linalg.norm(t[:, :, :2] - centers[:, None, :], axis=2), axis=1)
        p0, p1 = t[:, :, :2].min((0, 1)), t[:, :, :2].max((0, 1))
        candidates = np.flatnonzero(((q[:, :2] >= p0) & (q[:, :2] <= p1)).all(1))
        if not len(candidates):
            continue
        levels = np.ceil(np.log2(np.maximum(1., radius))).astype(np.int32)
        for level in np.unique(levels):
            ids = np.flatnonzero(levels == level)
            tree = cKDTree(centers[ids])
            hits = tree.query_ball_point(q[candidates, :2], 2.**level)
            pt = np.repeat(candidates, [len(h) for h in hits])
            if not len(pt):
                continue
            tri = ids[np.fromiter((i for group in hits for i in group), dtype=np.int32, count=len(pt))]
            offset = q[pt] - v0[tri]
            u = (offset[:, 0]*b[tri, 1] - offset[:, 1]*b[tri, 0]) / normal[tri, 2]
            v = (a[tri, 0]*offset[:, 1] - a[tri, 1]*offset[:, 0]) / normal[tri, 2]
            dz = v0[tri, 2] + u*a[tri, 2] + v*b[tri, 2] - q[pt, 2]
            inside = (u >= -1e-5) & (v >= -1e-5) & (u+v <= 1.00001) & (dz >= -below) & (dz < above)
            np.maximum.at(best, pt[inside], dz[inside])
    return best
