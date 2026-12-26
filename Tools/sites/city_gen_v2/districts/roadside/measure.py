"""Measure the real deck and check rendered and collision triangles in site metres."""

from __future__ import annotations

from collections import defaultdict

import numpy as np
import shapely as s

from .._walk_scene import rotation
from .network import WIDTH, DEPTH, HEIGHT, BURIAL, rectangle


def _sample(faces, tree, xy, guess, out):
    """Highest upright face within one step, including at shared tile seams."""
    normal = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    ids = np.flatnonzero(normal[:, 2] > 0.72 * np.linalg.norm(normal, axis=1))
    for start in range(0, len(ids), 8192):
        group = ids[start : start + 8192]
        plan = faces[group, :, :2]
        boxes = s.box(*plan.min(1).T, *plan.max(1).T)
        hit, j = tree.query(boxes)
        if not len(hit):
            continue
        tri, n = faces[group[hit]], normal[group[hit]]
        u = xy[j, None, :] - tri[:, :, :2]
        e = np.roll(tri[:, :, :2], -1, axis=1) - tri[:, :, :2]
        inside = (e[:, :, 0] * u[:, :, 1] - e[:, :, 1] * u[:, :, 0] >= -1.0e-6).all(1)
        z = tri[:, 0, 2] - np.sum(n[:, :2] * u[:, 0], axis=1) / n[:, 2]
        ok = inside & (np.abs(z - guess[j]) < 0.23)
        np.maximum.at(out, j[ok], z[ok])


def _box_hit(tri, half):
    """3D separating axes against a local axis-aligned box centred at zero."""
    tri = tri[(tri.min(1) <= half).all(1) & (tri.max(1) >= -half).all(1)]
    if not len(tri):
        return False
    edges = np.roll(tri, -1, axis=1) - tri

    def intersects(axis):
        dots = np.einsum("ijk,ik->ij", tri, axis)
        extent = np.abs(axis) @ half
        return (dots.max(1) >= -extent) & (dots.min(1) <= extent)

    ok = intersects(np.cross(edges[:, 0], edges[:, 1]))
    for unit in np.eye(3):
        for j in range(3):
            if not ok.any():
                return False
            ok &= intersects(np.cross(edges[:, j], unit))
    return bool(ok.any())


class Prism:
    """Oriented envelope of one possible street use."""

    def __init__(self, bay, center, width, depth, low, high):
        x, y = bay.tangent
        self.frame = np.array([[x, -y, 0.0], [y, x, 0.0], [0.0, 0.0, 1.0]])
        self.center = np.array([*center, (low + high) * 0.5])
        self.half = np.array([width, depth, high - low]) * 0.5
        size = np.abs(self.frame) @ self.half
        self.lo = self.center - size
        self.hi = self.center + size
        self.plan = rectangle(center, bay.tangent * self.half[0], bay.back * self.half[1])
        self.plane = bay.surface


def _above_shoe(faces, v):
    """Flush wear strips and joints accept feet. Keep caps, bevels and obstructions.

    Check relative to the measured sloping visual sidewalk rather than a
    world-height cutoff, which could hide a lip at the downhill end.
    """
    if v.plane is None:
        return faces
    x, y, z = v.plane
    grade = faces.copy()
    grade[:, :, 2] -= z + x * (faces[:, :, 0]-v.center[0]) + y * (faces[:, :, 1]-v.center[1])
    normal = np.cross(grade[:, 1]-grade[:, 0], grade[:, 2]-grade[:, 0])
    flat = np.hypot(normal[:, 0], normal[:, 1]) < .035 * normal[:, 2]
    flush = (grade[:, :, 2].min(1) >= -.005) & (grade[:, :, 2].max(1) <= .031)
    return faces[~(flat & flush)]


def _broad_phase(lo, hi, volumes):
    # Road tiles can span a kilometre. Index the smaller set of test boxes
    # and query batches of triangles. Keep exactly the same inclusive Z test.
    if len(volumes) > 128 and len(volumes) * lo.shape[1] > 2500000:
        lower = np.stack([v.lo for _, v in volumes])
        upper = np.stack([v.hi for _, v in volumes])
        index = s.STRtree(s.box(lower[:, 0], lower[:, 1], upper[:, 0], upper[:, 1]))
        for start in range(0, lo.shape[1], 4096):
            a, b = lo[:, start:start+4096], hi[:, start:start+4096]
            tri, boxes = index.query(s.box(a[0], a[1], b[0], b[1]))
            keep = (a[2, tri] <= upper[boxes, 2]) & (b[2, tri] >= lower[boxes, 2])
            if not keep.any():
                continue
            tri, boxes = start + tri[keep], boxes[keep]
            order = boxes.argsort(kind="stable")
            keys, offsets = np.unique(boxes[order], return_index=True)
            for j, ids in zip(keys, np.split(order, offsets[1:]), strict=True):
                yield volumes[j][0], volumes[j][1], tri[ids]
        return
    for i, v in volumes:
        mask = (
            (lo[0] <= v.hi[0]) & (hi[0] >= v.lo[0])
            & (lo[1] <= v.hi[1]) & (hi[1] >= v.lo[1])
            & (lo[2] <= v.hi[2]) & (hi[2] >= v.lo[2])
        )
        if mask.any():
            yield i, v, mask


def _contacts(faces, volumes, *, course=False):
    lo = np.ascontiguousarray(faces.min(1).T)
    hi = np.ascontiguousarray(faces.max(1).T)
    accepted = set()
    for i, v, mask in _broad_phase(lo, hi, list(volumes)):
        if i in accepted:
            continue
        candidates = faces[mask]
        if course and i[1] == "fixture":
            candidates = _above_shoe(candidates, v)
        if len(candidates) and _box_hit((candidates - v.center) @ v.frame, v.half):
            accepted.add(i)
            yield i


def _deck(stock, bays):
    if not bays:
        return []
    # Sample all four corners, all edge midpoints and the centre. Check
    # headroom against the same tiles, including steps and retaining walls.
    corners = np.stack([s.get_coordinates(b.footprint)[:4] for b in bays])
    center = np.array([b.center for b in bays])
    xy = np.concatenate(
        (center[:, None, :2], corners, 0.5 * (corners + np.roll(corners, 1, axis=1))), axis=1
    ).reshape(-1, 2)
    tree = s.STRtree(s.points(xy))
    z = np.repeat(center[:, 2], 9)
    surfaces = np.full((2, len(z)), -np.inf)
    obstacles = set()
    for key, origin in stock.ground:
        for layer, suffix in enumerate(("_c", "")):
            path = stock.assets.files[key + suffix]
            low, high = stock.assets.bounds(path) + origin
            ids = np.flatnonzero(
                ((center >= low - [1.2, 1.2, 2.5]) & (center <= high + [1.2, 1.2, 0.3])).all(1)
            )
            if not len(ids):
                continue
            geo = stock.assets.triangles(path) + origin
            _sample(geo, tree, xy, z, surfaces[layer])
            check = []
            for i in ids:
                b = bays[i]
                check.append(
                    (
                        i,
                        Prism(
                            b,
                            b.center[:2],
                            WIDTH + 0.16,
                            DEPTH + 0.16,
                            b.center[2] + 0.11,
                            b.center[2] + HEIGHT + 0.17,
                        ),
                    )
                )
            obstacles.update(_contacts(geo, check))
            del geo

    good = []
    for i, (b, (floor, skin)) in enumerate(
        zip(bays, surfaces.reshape(2, -1, 9).transpose(1, 0, 2), strict=True)
    ):
        if i in obstacles or not np.isfinite((floor, skin)).all():
            continue
        if np.abs(floor - skin).max() > 0.025 or abs(floor[0] - b.center[2]) > 0.035:
            continue
        b.low = float(min(floor.min(), skin.min()))
        b.high = float(max(floor.max(), skin.max()))
        if b.high - b.low > BURIAL - 0.015:
            continue
        # Fit the proven visual ground, never the superimposed pavement
        # trim. Allow flush contact only on a locally planar, measured deck.
        span = xy[i*9:i*9+9] - b.center[:2]
        slope = np.linalg.lstsq(span, skin-skin[0], rcond=None)[0]
        if np.max(np.abs(skin-skin[0]-span@slope)) < .004:
            b.surface = (*slope, skin[0])
        b.center[2] = b.high + 0.003
        good.append(b)
    return good


def _tests(bays):
    for i, b in enumerate(bays):
        z = b.center[2]
        yield (
            (i, "fixture"),
            Prism(b, b.center[:2], WIDTH + 0.3, DEPTH + 0.3, z - BURIAL - 0.005, z + HEIGHT + 0.05),
        )
        # A high terrace or a blank wall just beyond the sidewalk is not
        # an exposed drop, even when the lot datum is several metres down.
        yield (i, "wall"), Prism(b, b.wall_test, WIDTH, 1.04, z + 0.35, z + 1.85)
        if b.seat:
            yield (
                (i, "seat"),
                Prism(b, b.center[:2] - b.back * 0.59, WIDTH + 0.16, 0.85, b.low + 0.10, z + 1.95),
            )


def clear(stock, bays):
    bays = _deck(stock, bays)
    if not bays:
        return []
    hits = obstructions(stock, list(_tests(bays)))
    for i, b in enumerate(bays):
        b.wall = (i, "wall") in hits
        b.seat &= (i, "seat") not in hits
    return [b for i, b in enumerate(bays) if (i, "fixture") not in hits]


def obstructions(stock, tests):
    """Test both the installed mesh and its playable body at each candidate."""
    if not tests:
        return set()
    i, actors = stock.index.query([v.plan for _, v in tests], predicate="intersects")
    jobs = defaultdict(lambda: defaultdict(list))
    for j, a in zip(i, actors):
        key, row = stock.rows[a]
        tag, v = tests[j]
        if stock.high[a] >= v.lo[2] and stock.low[a] <= v.hi[2]:
            jobs[key][a].append((tag, v))

    hits = set()
    for key, uses in sorted(jobs.items()):
        for path in stock.paths(key):
            raw = stock.assets.triangles(path)
            for a, volumes in uses.items():
                row = stock.rows[a][1]
                turn = rotation(row) * (row[8] if len(row) == 9 else 1.0)
                if key in stock.factors:
                    turn = stock.factors[key][:, None] * turn
                pending = [
                    (tag, v) for tag, v in volumes if tag not in hits and (tag[0], "fixture") not in hits
                ]
                if not pending:
                    continue
                for start in range(0, len(raw), 65536):
                    faces = raw[start : start + 65536] @ turn + row[2:5]
                    hits.update(_contacts(faces, pending, course=key in stock.courses and path == stock.assets.files.get(key)))
                    del faces
            del raw
    return hits
