"""Mesh and route tests in metres. No sampling along a player's path."""

from __future__ import annotations

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, body_hits, intersects
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import SHOE, RADIUS, HEIGHT
from .bridge_clearance import envelope


def local_faces(piece):
    parts = piece.mesh.triangles()
    return np.concatenate(list(parts.values()))


def pairs(a, b):
    """Broad phase in AABB space followed by 3D separating axes including coplanars."""
    if not len(a) or not len(b):
        return
    lo, hi = b.min(1), b.max(1)
    coarse = np.flatnonzero(intersects(lo, hi, a.min((0, 1)), a.max((0, 1))))
    if not len(coarse):
        return
    lo, hi = lo[coarse], hi[coarse]
    size = max(1, 120000 // len(coarse))
    for start in range(0, len(a), size):
        part = a[start : start + size]
        i, j = np.nonzero(intersects(lo, hi, part.min(1)[:, None], part.max(1)[:, None]))
        if not len(i):
            continue
        for off in range(0, len(i), 3072):
            ix, jx = i[off : off + 3072] + start, coarse[j[off : off + 3072]]
            p, q = a[ix], b[jx]
            u, v = p[:, [1, 2, 0]] - p, q[:, [1, 2, 0]] - q
            m, n = np.cross(u[:, 0], u[:, 1]), np.cross(v[:, 0], v[:, 1])
            axes = np.concatenate(
                (
                    m[:, None],
                    n[:, None],
                    np.cross(u[:, :, None], v[:, None, :]).reshape((-1, 9, 3)),
                    np.cross(m[:, None], u),
                    np.cross(n[:, None], v),
                ),
                axis=1,
            )
            dot = lambda f: np.einsum("rac,rvc->rav", axes, f)
            pa, pb = dot(p), dot(q)
            gap = np.maximum(pa.min(-1) - pb.max(-1), pb.min(-1) - pa.max(-1))
            ok = (gap <= 1.0e-7 * np.linalg.norm(axes, axis=-1)).all(axis=1)
            for j0 in np.flatnonzero(ok):
                yield int(ix[j0]), int(jx[j0])


def headroom(end, tri):
    """An addition must leave the old full deck axis usable to both original tips."""
    shell = Triangles()
    shell.index_faces(tri)
    traces = np.array([[[x, y, SHOE] for x in (-end.length, 0.0)] for y in (0.0, -0.40, 0.40)])
    return list(body_hits(shell, traces, RADIUS, HEIGHT, tolerance=0.0))


def reservations(corridors, tri):
    """Height-clip movement sweeps against individual triangular faces on a near miss."""
    if not len(tri):
        return set()
    envelope_xy, lo, hi = envelope(tri)
    hits = list(corridors.contacts([envelope_xy], [lo], [hi]))
    if not hits:
        return set()
    footprint = s.convex_hull(s.multipoints(tri[:, :, :2]))
    return {
        label for _, label in corridors.contacts(footprint, tri[:, :, 2].min(1), tri[:, :, 2].max(1))
    }
