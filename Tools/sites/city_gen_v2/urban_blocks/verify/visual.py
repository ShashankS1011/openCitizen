"""Narrow-phase checks on display geometry, including art with a separate proxy."""

from __future__ import annotations

from collections import Counter
import numpy as np

from .geometry import Triangles, body_hits, intersects, matrix, separation
from .scene import transformed_bounds


def candidates(scene, hosts, lo, hi):
    """Stream one visual at a time. Crop very large terrain and paving tiles."""
    active = None
    region = (lo.min(0), hi.max(0))
    for h in sorted(hosts, key=lambda x: x.source):
        bounds = transformed_bounds(h.part, scene.sources.bounds(h.source))
        selection = np.flatnonzero(intersects(*bounds, lo, hi))
        if not len(selection):
            continue
        if active != h.source:
            positions = scene.sources.triangles(h.source)
            active = h.source
        xyz = positions @ (matrix(h.part.pose[3]) * h.part.scale) + h.part.pose[:3]
        ids = np.flatnonzero(intersects(xyz.min(1), xyz.max(1), *region))
        if len(ids):
            yield h, selection, ids, xyz[ids]


def artwork(scene, segments, labels, traces, radius, height):
    """Non-colliding art above the shoe. Report separately from physical obstructions."""
    result = dict(checked=len(scene.visual_only), unexpected=[])
    if not segments or not scene.visual_only:
        return result
    edges = np.array(segments)
    # The cap normally follows the shoe with a 12 cm allowance for trim.
    trim = min(0.12, (height - 2 * radius) * 0.5)
    edges[:, :, 2] += trim
    lo = edges.min(1) - [radius, radius, 0.0]
    hi = edges.max(1) + [radius, radius, height - trim]
    for host, selected, faces, tri in candidates(scene, scene.visual_only, lo, hi):
        probe = Triangles()
        probe.index_faces(tri)
        seen = set()
        for k, face, _ in body_hits(probe, edges[selected], radius, height - trim):
            i, j = labels[selected[k]]
            if (i, j) not in seen:
                seen.add((i, j))
                result["unexpected"].append(
                    dict(
                        index=i,
                        segment=j,
                        label=traces[i].name,
                        route=traces[i].kind,
                        owner=host.label(),
                        triangle=int(faces[face]),
                    )
                )
    return result


def eye_clearance(scene, segments, labels, envelope):
    """Continuous eye-centre distance to the nearest rendered surface per shot."""
    edges = np.asarray(segments, dtype=float)
    lo, hi = edges.min(1) - envelope, edges.max(1) + envelope
    closest = {}
    tested = Counter()
    for host, selected, faces, tri in candidates(scene, scene.art, lo, hi):
        lower, upper = tri.min(1), tri.max(1)
        tested["placements"] += 1
        tested["triangles"] += len(tri)
        for e in selected:
            ids = np.flatnonzero(intersects(lower, upper, lo[e], hi[e]))
            for first in range(0, len(ids), 8192):
                f = ids[first : first + 8192]
                a, b = (np.broadcast_to(v, (len(f), 3)) for v in edges[e])
                d = separation(tri[f], a, b, 0.0)
                m = int(np.argmin(d))
                value = float(d[m])
                name, j = labels[e]
                if value < envelope and (
                    name not in closest or value < closest[name]["distance_m"]
                ):
                    closest[name] = dict(
                        distance_m=value, segment=j, owner=host.label(), face=int(faces[f[m]])
                    )
    return closest, dict(tested)
