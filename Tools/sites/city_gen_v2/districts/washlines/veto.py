"""Prove every offered span against the meshes that are really installed.

Four oriented boxes per span are cut against the triangles of each visual and
physical mesh near them. Only the wall that carries a shoe may touch it, and
only behind its own face. A second pass casts lines of sight, a third keeps
the headroom over every public walk.
"""

from __future__ import annotations

from collections import defaultdict
from itertools import islice

import numpy as np
import shapely as s

from ...quarters import existing, survey
from ...urban_blocks.verify.geometry import Triangles
from .. import _walk_scene as scene
from ..rainwalk import clearance

HEADROOM = 3.5
FACE = 0.004
EYE = 1.65


def overlaps(tri, half):
    """Separating axes between triangles and one origin-centred box."""
    lo, hi = tri.min(1), tri.max(1)
    ok = ((lo < half) & (hi > -half)).all(1)
    if not ok.any():
        return ok
    ids = np.flatnonzero(ok)
    t = tri[ids]
    e = np.roll(t, -1, axis=1) - t
    n = np.cross(e[:, 0], e[:, 1])
    keep = np.abs(np.einsum("ij,ij->i", n, t[:, 0])) <= np.abs(n) @ half
    for k in range(3):
        # Cross products of the box axes with every edge.
        axis = np.zeros(e.shape)
        i, j = (k + 1) % 3, (k + 2) % 3
        axis[:, :, i], axis[:, :, j] = -e[:, :, j], e[:, :, i]
        p = np.einsum("nax,nbx->nab", axis, t)
        r = np.abs(axis) @ half
        keep &= ~((p.min(2) > r) | (p.max(2) < -r)).any(1)
    ok[ids] = keep
    return ok


def crossings(tri, origins, ends):
    """Whether each segment pierces any triangle, two sided."""
    if not len(tri):
        return np.zeros(len(origins), bool)
    d = (ends - origins)[:, None]
    ab, ac = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    p = np.cross(d, ac[None])
    v = origins[:, None] - tri[None, :, 0]
    q = np.cross(v, ab[None])
    det = np.einsum("tk,rtk->rt", ab, p)
    good = np.abs(det) > 1.0e-10
    k = np.where(good, det, 1.0)
    a = np.einsum("rtk,rtk->rt", p, v) / k
    b = np.einsum("rtk,rtk->rt", q, np.broadcast_to(d, q.shape)) / k
    c = np.einsum("rtk,tk->rt", q, ac) / k
    return (good & (a >= 0) & (b >= 0) & (a + b <= 1) & (c > 0) & (c < 1)).any(1)


class Stage:
    """Installed rows close to any offered span, with one mesh loaded at a time."""

    def __init__(self, assets, data, poses, spans):
        self.assets = assets
        self.factors = scene.calibration(assets)
        self.spans = list(spans)
        reach = s.STRtree([s.Point(q.centre).buffer(q.chord * 0.5 + 16.0) for q in self.spans])
        self.rows, shapes, lows, highs = [], [], [], []
        bounds = {}
        rows = clearance.calibrated(assets, clearance.installed(assets, data, poses), self.factors)
        while batch := list(islice(rows, 8192)):
            for key, _, _ in batch:
                if key not in bounds:
                    bounds[key] = clearance.envelope(assets, key, self.factors)
            shape, lo, hi = survey.obbs([(k, r) for k, r, _ in batch], bounds)
            for i in np.unique(reach.query(shape, predicate="intersects")[0]):
                self.rows.append(batch[i])
                shapes.append(shape[i])
                lows.append(lo[i])
                highs.append(hi[i])
        self.low, self.high = np.array(lows), np.array(highs)
        self.tree = s.STRtree(shapes)

    def pairs(self, footprints, low, high):
        """Broad phase, yielded as (row, item) grouped by mesh name."""
        item, row = self.tree.query(np.asarray(footprints), predicate="intersects")
        good = (self.low[row] <= np.asarray(high)[item]) & (self.high[row] >= np.asarray(low)[item])
        jobs = defaultdict(lambda: defaultdict(list))
        for i, j in zip(item[good], row[good]):
            jobs[self.rows[j][0]][int(j)].append(int(i))
        return jobs

    def local(self, key):
        out = []
        for path in clearance.parts(self.assets, key):
            self.assets.watch(path)
            tri = Triangles()
            tri.index_faces(np.concatenate(list(existing.meshes(path))))
            out.append(tri)
        return out

    def turn(self, row):
        key, r, _ = self.rows[row]
        m = scene.rotation(r) * (r[8] if len(r) == 9 else 1.0)
        if key in self.factors:
            m = self.factors[key][:, None] * m
        return m, np.array(r[2:5], float)

    def collisions(self, alive):
        """{span: name of the first obstacle} for the given span numbers."""
        boxes, owner = [], []
        for i in alive:
            for box in self.spans[i].boxes():
                boxes.append(box)
                owner.append(i)
        blocked = {}
        jobs = self.pairs([b.polygon() for b in boxes], [b.low for b in boxes], [b.high for b in boxes])
        for key in sorted(jobs):
            rows = {j: [v for v in ids if owner[v] not in blocked] for j, ids in jobs[key].items()}
            if not any(rows.values()):
                continue
            meshes = self.local(key)
            for j, ids in rows.items():
                m, origin = self.turn(j)
                inverse = np.linalg.inv(m)
                label = self.rows[j][2]
                for v in ids:
                    i, box = owner[v], boxes[v]
                    if i in blocked:
                        continue
                    left = FACE if box.shoe is not None and label == f"base[{box.shoe}]" else box.left
                    half = box.half.copy()
                    half[0] = 0.5 * (box.right - left)
                    middle = 0.5 * (box.right + left)
                    x, y = box.xy(middle, 0.0)
                    centre = np.array((x, y, 0.5 * (box.low + box.high)))
                    axes = np.array(((box.nx, box.ny, 0.0), (-box.ny, box.nx, 0.0), (0.0, 0.0, 1.0)))
                    corner = np.array([(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]) * half
                    q = (corner @ axes + centre - origin) @ inverse
                    for mesh in meshes:
                        near = mesh.box(q.min(0), q.max(0))
                        if len(near):
                            tri = (mesh.tri[near] @ m + origin - centre) @ axes.T
                            if overlaps(tri, half).any():
                                blocked[i] = key
                                break
        return blocked

    def cast(self, bundles):
        """bundles: {span: (origins, ends)}. True where a segment is interrupted."""
        ids = list(bundles)
        hits = {i: np.zeros(len(bundles[i][0]), bool) for i in ids}
        lo = [np.minimum(*map(np.asarray, bundles[i])).min(0) for i in ids]
        hi = [np.maximum(*map(np.asarray, bundles[i])).max(0) for i in ids]
        shapes = [s.box(*a[:2] - 0.01, *b[:2] + 0.01) for a, b in zip(lo, hi)]
        jobs = self.pairs(shapes, [a[2] for a in lo], [b[2] for b in hi])
        for key in sorted(jobs):
            mesh = self.local(key)[0]
            for j, items in jobs[key].items():
                m, origin = self.turn(j)
                inverse = np.linalg.inv(m)
                for k in items:
                    i = ids[k]
                    todo = np.flatnonzero(~hits[i])
                    if not len(todo):
                        continue
                    a, b = ((np.asarray(w)[todo] - origin) @ inverse for w in bundles[i])
                    near = mesh.box(np.minimum(a, b).min(0), np.maximum(a, b).max(0))
                    for part in range(0, len(near), 4096):
                        hits[i][todo] |= crossings(mesh.tri[near[part : part + 4096]], a, b)
        return hits

    def seated(self, alive):
        """The plate must bear on its own wall at the centre and all corners."""
        bundles = {}
        for i in alive:
            a, b = [], []
            for foot in (self.spans[i].a, self.spans[i].b):
                for u, z in ((0, 0), (-0.1, -0.08), (0.1, -0.08), (0.1, 0.08), (-0.1, 0.08)):
                    x, y = foot.x - u * foot.ny, foot.y + u * foot.nx
                    a.append((x + 0.012 * foot.nx, y + 0.012 * foot.ny, self.spans[i].z + z))
                    b.append((x - 0.012 * foot.nx, y - 0.012 * foot.ny, self.spans[i].z + z))
            bundles[i] = np.array(a), np.array(b)
        hits = self.cast(bundles)
        return {i: "absent wall" for i in alive if not hits[i].all()}

    def hidden(self, alive):
        """Seen from the walk below, from along the lane, and lit from above."""
        bundles = {}
        for i in alive:
            q = self.spans[i]
            x, y, nx, ny, _ = q.axis()
            side = q.length * 0.5 - 0.9
            z = q.z - 0.35
            body = [(x + t * side * nx, y + t * side * ny, z) for t in (-0.8, -0.4, 0.0, 0.4, 0.8)]
            px, py, pz = q.walk
            eyes = [(px + d * -ny, py + d * nx, pz + EYE) for d in (0.0, -6.0, 6.0, -11.0, 11.0)]
            a = [e for e in eyes for _ in body] + [(u, v, q.z + 0.5) for u, v, _ in body]
            b = body * len(eyes) + [(u, v, q.z + 45.0) for u, v, _ in body]
            bundles[i] = np.array(a), np.array(b)
        hits = self.cast(bundles)
        report = {}
        for i in alive:
            free = 5 - hits[i].reshape(-1, 5).sum(1)
            sight = free[1:5]
            if free[0] < 3:
                report[i] = "covered from the walk"
            elif (sight >= 3).sum() < 1:
                report[i] = "hidden along the lane"
            elif free[5] < 3:
                report[i] = "under a roof"
        return report


def headroom(spans, lines, clear=HEADROOM):
    """Reject anything low over a walk, or in the way of one on an upper deck."""
    segments = np.concatenate([np.stack((p[:-1], p[1:]), axis=1) for p in lines if len(p) > 1])
    flat = s.linestrings(segments[:, :, :2])
    tree = s.STRtree(flat)
    blocked = {}
    for i, span in enumerate(spans):
        for box in span.boxes():
            shape = s.buffer(box.polygon(), 0.36, quad_segs=2)
            for k in tree.query(shape, predicate="intersects"):
                a, b = segments[k]
                size = np.hypot(*(b - a)[:2])
                if size < 1.0e-6:
                    heights = a[2], b[2]
                else:
                    cut = s.get_coordinates(s.intersection(flat[k], shape))
                    t = np.clip(((cut - a[:2]) @ (b - a)[:2]) / size**2, 0.0, 1.0)
                    heights = a[2] + t * (b[2] - a[2])
                if (np.min(heights) < box.high + 0.4) and (np.max(heights) > box.low - clear):
                    blocked[i] = "headroom"
                    break
            if i in blocked:
                break
    return blocked


def paths(data, routes):
    """All public lines in world metres, from the plan and the signed layout."""
    for rows in routes.values():
        for _, _, points in rows:
            yield np.asarray(points, float)
    for walk in data["walks"]:
        yield np.asarray(walk[2:], float).reshape(-1, 3)


