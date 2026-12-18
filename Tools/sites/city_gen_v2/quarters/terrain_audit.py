"""Replay the public sweeps against installed legacy ground collision.

This is a preflight for the base layer. It catches intrusions, including
terrain that sticks up through a shop floor, and reports exact tangencies.
The Unreal survey remains responsible for all instances, support from the
finished layers, reachability of the service face and the cooked meshes.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely as s

from . import survey, terrain

# Match SpaceQuarterSurvey::Paths. Values below are metres.
HEIGHT = 1.76
R = terrain.RADIUS
AXIS = HEIGHT - 2 * R
TOE = terrain.SHOE + R
PROBE = 0.90
MOUTH = 0.36
# Always flag contact within the registration tolerance. Exact tangencies
# can alternate between a hit and a miss after conversion to UE centimetres.
WELD = 0.0001


def paths(walks, counters):
    stops = {i for i, _ in counters}
    ids = []
    base = []
    casts = []
    for walk, row in enumerate(walks):
        points = np.asarray(row[2:], dtype=float).reshape((-1, 3))
        step = np.diff(points, axis=0)
        span = np.linalg.norm(step, axis=1)
        if not len(step) or np.any(span < 0.001):
            raise ValueError(f"Zero walk section on {walk + 1}")
        grade = np.abs(step[:, 2]) / np.maximum(np.linalg.norm(step[:, :2], axis=1), 0.01)
        lift = R * (np.sqrt(1.0 + np.clip(grade, 0.0, 1.0) ** 2) - 1.0)
        shifted = points.copy()
        shifted[:, 2] += np.maximum(np.r_[0.0, lift], np.r_[lift, 0.0])
        if walk in stops:
            if row[1] not in (4, 5) or span[-1] < 0.96 or lift[-1] != 0.0:
                raise ValueError(f"Invalid service approach on {walk + 1}")
            shifted[-1] -= step[-1] * (MOUTH / span[-1])
        for i in range(len(step)):
            # Diagnostic walk and section numbers match the engine log.
            ids.append((walk + 1, 5 + 3 * i))
            base.append(points[i : i + 2])
            casts.append(shifted[i : i + 2])
    return np.asarray(ids), np.asarray(base), np.asarray(casts)


def near(tiles, base, casts):
    # Stream the tiles. No full-city triangle buffer or per-asset caches.
    lo = base.min(1) - [R + WELD, R + WELD, WELD - terrain.SHOE]
    hi = base.max(1) + [R + WELD, R + WELD, 0.0]
    hi[:, 2] = casts[:, :, 2].max(1) + HEIGHT + terrain.SHOE + WELD
    tree = s.STRtree(s.box(lo[:, 0], lo[:, 1], hi[:, 0], hi[:, 1]))
    for name, t in tiles:
        for j in range(0, len(t), 16384):
            q = t[j : j + 16384]
            a, b = q.min(1), q.max(1)
            face, route = tree.query(s.box(a[:, 0], a[:, 1], b[:, 0], b[:, 1]))
            mask = (b[face, 2] >= lo[route, 2]) & (a[face, 2] <= hi[route, 2])
            if np.any(mask):
                yield name, q[face[mask]], route[mask]


def dot(a, b):
    return np.sum(a * b, axis=-1)


def sq(a):
    return dot(a, a)


def safe(a):
    return np.maximum(1.0e-25, a)


def segment_dist2(r, edge):
    alpha = np.clip(dot(r, edge) / safe(sq(edge)), 0.0, 1.0)
    return sq(r - alpha[:, None] * edge)


def sweep(triangles, segments):
    """Euclidean distance from each triangle to the swept capsule axis.

    During a straight sweep, the vertical axis traces a parallelogram.
    The closest point between the two convex faces lies in a projection
    of a vertex, an edge piercing a face, or a pair of edges. Include
    skew pairs and parallel edges, including the case of a vertical wall.
    """
    a, b = segments[:, 0] + [0.0, 0.0, TOE], segments[:, 1] + [0.0, 0.0, TOE]
    rect = np.stack([a, b, b + [0.0, 0.0, AXIS], a + [0.0, 0.0, AXIS]], axis=1)
    d2 = np.full(len(triangles), np.inf)
    for probe, face in ((rect, triangles), (triangles, rect)):
        p = face[:, 0]
        normal = np.cross(face[:, 1] - p, face[:, -1] - p)
        n = normal / np.sqrt(safe(sq(normal)))[:, None]
        side = np.cross(n[:, None, :], np.roll(face, -1, 1) - face)

        def inside(x):
            return np.all(dot(x[:, None, :] - face, side) > -1.0e-10, axis=1) & (sq(normal) > 1.0e-20)

        start = probe[:, -1]
        for i in range(probe.shape[1]):
            end = probe[:, i]
            height = dot(start - p, n)
            d2 = np.minimum(d2, np.where(inside(start), height**2, np.inf))
            other = dot(end - p, n)
            lam = np.abs(height) / safe(np.abs(height) + np.abs(other))
            penetration = (other * height <= 0) & inside(start + (end - start) * lam[:, None])
            d2[penetration] = 0.0
            start = end
    for i in range(3):
        a = triangles[:, i]
        u = triangles[:, (i + 1) % 3] - a
        for j in range(4):
            b = rect[:, j]
            v = rect[:, (j + 1) % 4] - b
            r = b - a
            for corner in (r, r + v):
                d2 = np.minimum(d2, segment_dist2(corner, u))
            for corner in (-r, u - r):
                d2 = np.minimum(d2, segment_dist2(corner, v))
            w = np.cross(u, v)
            den = safe(sq(w))
            alpha = dot(np.cross(r, v), w) / den
            beta = dot(np.cross(r, u), w) / den
            both = (alpha >= 0.0) & (alpha <= 1.0) & (beta >= 0.0) & (beta <= 1.0) & (den > 1.0e-21)
            d2 = np.minimum(d2, np.where(both, sq(r + v * beta[:, None] - u * alpha[:, None]), np.inf))
    return np.sqrt(d2)


def intrusions(t, indices, base, ids):
    """High samples along the unshortened survey trace, including both ends."""
    step = base[indices, 1] - base[indices, 0]
    subdivisions = np.maximum(1, np.ceil(np.linalg.norm(step, axis=1) / PROBE)).astype(int)
    corners = t[:, 0]
    u, v = t[:, 1] - corners, t[:, 2] - corners
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    for k in range(1 + int(subdivisions.max())):
        valid = (k <= subdivisions) & (np.abs(det) > 1.0e-11)
        if not k:
            valid &= ids[indices, 1] == 5
        q = np.flatnonzero(valid)
        xy = base[indices[q], 0] + step[q] * (k / subdivisions[q])[:, None] - corners[q]
        a = (v[q, 1] * xy[:, 0] - v[q, 0] * xy[:, 1]) / det[q]
        b = (u[q, 0] * xy[:, 1] - u[q, 1] * xy[:, 0]) / det[q]
        gap = a * u[q, 2] + b * v[q, 2] - xy[:, 2]
        hits = (a >= 0.0) & (b >= 0.0) & (a + b <= 1.0) & (gap > 0.16) & (gap <= 0.42)
        for i, h in zip(indices[q[hits]], gap[hits], strict=True):
            yield i, k, h


@dataclass(frozen=True)
class Hit:
    walk: int
    section: int
    block: int
    group: int
    host: str
    kind: str
    distance: float
    sample: int = -1


def check(report, tiles):
    if not report["walks"]:
        raise ValueError("Empty route survey")
    ids, base, casts = paths(report["walks"], report.get("counters", ()))
    stops = {}
    steps = {}
    for name, t, idx in near(tiles, base, casts):
        dist = sweep(t, casts[idx])
        for j in np.flatnonzero(dist <= R + WELD):
            k = idx[j]
            if k not in stops or dist[j] < stops[k][0]:
                stops[k] = (dist[j], name)
        for k, sample, h in intrusions(t, idx, base, ids):
            if (k, sample) not in steps or h > steps[k, sample][0]:
                steps[k, sample] = (h, name)

    def issue(i, name, kind, d, sample=-1):
        walk, section = map(int, ids[i])
        block, group = report["walks"][walk - 1][:2]
        return Hit(walk, section, block, group, name, kind, float(d), int(sample))

    hits = [
        issue(i, name, "blocked" if d < R - WELD else "tangent", d)
        for i, (d, name) in sorted(stops.items())
    ]
    hits.extend(issue(i, name, "high", h, k) for (i, k), (h, name) in sorted(steps.items()))
    return hits


def preflight(report, tiles):
    """Reject blocked complete surveys before writing the placement and stamp."""
    hits = check(report, tiles)
    if hits:
        raise ValueError(f"{len(hits)} terrain conflicts, first {hits[0]}")


def inspect(report):
    city = survey.load()
    parts, _ = survey.instances(city)
    return check(report, terrain.hosts(parts[: city["counts"]["procedural_ground_chunks"]]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, nargs="?", default=survey.source("quarters"))
    args = parser.parse_args()
    report = json.loads(args.report.read_bytes())
    hits = inspect(report)
    print(len(report["walks"]), "routes", dict(Counter(h.kind for h in hits)))
    for hit in hits:
        print(hit)
    raise SystemExit(int(bool(hits)))
