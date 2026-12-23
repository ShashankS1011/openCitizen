"""Plan public journeys between stair heads on a raised outdoor street.

Work against the actual signed walking slabs and the fitted receivers. A
surveyed ground route to each stair does not imply an upper-level route
between them. A service aisle inside a leased unit is not a public shortcut.
"""

from __future__ import annotations

from heapq import heappop, heappush
from itertools import pairwise
from math import cos, dist, pi
import re

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
import shapely as s

from ..urban_blocks import routes
from ..urban_blocks.verify.geometry import matrix
from ..urban_blocks.verify.layout import Walk
from ..urban_blocks.verify.replay import measure, RADIUS
from . import aisle_clearance, walkways


def _stairs(job):
    steps = {}
    for i, (r, name) in enumerate(zip(job["walks"], job["labels"], strict=True)):
        match = re.fullmatch(r"stair([0-9]+)", name)
        if not match:
            continue
        n = int(match[1])
        if r[1] != 14 or n in steps or r[-1] < r[4] + 3.0:
            raise ValueError(("Invalid gallery stair", job["bid"], i))
        steps[n] = (i, tuple(r[-3:]))
    if len(steps) % 2 or set(steps) != set(range(len(steps))):
        raise ValueError(("Incomplete gallery pair", job["bid"]))
    return steps


def _surface(district, job):
    """Top triangles of the public plate only, never the roofs in the ground shell."""
    key = f"ub49_lot{job['bid']}_walk"
    (pose,) = (p for k, p in job["placements"] if k == key)
    tri = district.assets.proxy(district.files[key])
    upper = tri[np.max(abs(tri[:, :, 2]), axis=1) < 0.001] @ matrix(pose[3]) + pose[:3]
    if not len(upper):
        raise ValueError(("No upper plate", key))
    # Shared vertices are bit-identical. Grid rounding here introduced
    # artificial splits on long, oblique edges in two surveyed lots.
    sheet = s.union_all(s.polygons(upper[:, :, :2]))
    blocked = []
    for k, p in job["placements"]:
        if k == key or abs(p[2] - pose[2]) > 0.02 or k not in district.files:
            continue
        mesh = district.assets.proxy(district.files[k])
        faces = mesh[(mesh[:, :, 2].max(1) > 0.04) & (mesh[:, :, 2].min(1) < 2.10)]
        if not len(faces):
            continue
        xy = (faces.reshape(-1, 3) @ matrix(p[3]) + p[:3])[:, :2]
        blocked.append(s.convex_hull(s.multipoints(xy)))
    return pose[2], sheet, s.union_all(blocked)


def _path(shape, start, end):
    """Walk the public face using exact shared edges, keeping the signed knots."""
    xy = np.array([start[:2], end[:2]])
    direct = s.LineString(xy)
    if shape.covers(direct):
        return np.array([start, end])
    ((_, faces, points, ids),) = routes.branch([(0, shape)])
    which, side = s.STRtree(faces).query(s.points(xy), predicate="intersects")
    if set(which) != {0, 1}:
        return None
    n = len(points)
    points = np.vstack((points, xy))
    edges = np.vstack(
        (
            np.c_[ids.ravel(), np.roll(ids, 1, axis=1).ravel()],
            np.c_[np.repeat(n + which, 3), ids[side].ravel()],
        )
    )
    edges = np.unique(np.sort(edges, axis=1), axis=0)
    weight = np.maximum(0.00001, np.linalg.norm(points[edges[:, 1]] - points[edges[:, 0]], axis=1))
    graph = csr_matrix((weight, tuple(edges.T)), shape=(len(points),) * 2)
    cost, prev = dijkstra(graph, directed=False, indices=n, return_predecessors=True)
    if not np.isfinite(cost[-1]):
        return None
    arc = [n + 1]
    while arc[-1] != n:
        arc.append(int(prev[arc[-1]]))
    curve = routes.reduce_path(shape, points[arc[::-1]], shape.buffer(-0.12, quad_segs=4))
    route = np.round(np.column_stack((curve, np.full(len(curve), start[2]))), 5)
    route[0], route[-1] = start, end
    return route


def _domain(sheet, blocked, start, end, radius):
    """Keep the deck rail, the whole pedestrian radius and rounded inside corners."""
    wide = radius / cos(pi / 32)
    p = sheet.buffer(-(0.186 + wide), quad_segs=8)
    if not blocked.is_empty:
        p = p.difference(blocked.buffer(wide, quad_segs=8))
    a, b = (s.Point(pt[:2]) for pt in (start, end))
    return next((q for q in s.get_parts(p) if q.covers(a) and q.covers(b)), None)


def _test(district, route):
    walk = Walk(0, 14, route, None)
    scene = district.scene([walk])
    reason = aisle_clearance.supported(scene, route)
    if reason:
        return reason
    # measure performs continuous body_hits with zero penetration tolerance.
    replay = measure(scene, [walk])
    if replay["failures"]:
        issue = replay["failures"][0]
        return issue.get("owner", issue["kind"])
    return ""


def _links(job, z):
    """Exact XYZ adjacency. Exterior paths are in group 14, without indoor probes."""
    graph = {}
    for row in job["walks"]:
        if row[1] != 14:
            continue
        for a, b in pairwise(walkways._points(row)):
            if a[2] != z or b[2] != z:
                continue
            graph.setdefault(a, {})[b] = dist(a, b)
            graph.setdefault(b, {})[a] = dist(a, b)
    return graph


def _existing(graph, a, b, allowed=None):
    best, previous, todo = {a: 0.0}, {}, [(0.0, a)]
    while todo:
        length, p = heappop(todo)
        if length > best[p]:
            continue
        if p == b:
            route = [p]
            while p != a:
                p = previous[p]
                route.append(p)
            return np.asarray(route[::-1])
        for q, weight in sorted(graph.get(p, {}).items()):
            if allowed is not None and not allowed(p, q):
                continue
            value = length + weight
            if value < best.get(q, float("inf")):
                best[q] = value
                previous[q] = p
                heappush(todo, (value, q))


def _clear(sheet, blocked, route):
    path = s.LineString(route[:, :2])
    return sheet.covers(path.buffer(RADIUS / cos(pi / 64), quad_segs=16)) and (
        blocked.is_empty or blocked.distance(path) > RADIUS
    )


def _find(district, sheet, blocked, graph, a, b):
    old = _existing(graph, a, b)
    if old is not None:
        outside = old
        if not _clear(sheet, blocked, old):
            # A shorter path through a leased arcade can obscure an existing
            # outside route, including one produced by a previous pass.
            def eligible(p, q):
                return _clear(sheet, blocked, np.array([p, q]))

            outside = _existing(graph, a, b, eligible)
        if outside is not None and not _test(district, outside):
            return "existing", outside
    # Keep the larger clear lane when it fits. The precise collision,
    # uninterrupted disk support and full-body sweep are always required.
    for radius in (0.81, 0.66, 0.57):
        domain = _domain(sheet, blocked, a, b, radius)
        if domain is None:
            continue
        route = _path(domain, a, b)
        if route is None or not _clear(sheet, blocked, route) or _test(district, route):
            continue
        return ("new" if old is None else "bypass"), route
    return "blocked", None


def inspect(district, job):
    heads = _stairs(job)
    if not heads:
        return
    z, sheet, blocked = _surface(district, job)
    graphs = {}
    # section.pair lays out two stairs per occupied wing. Tenure keeps
    # their order. Insist that both heads actually land on one plate.
    for n in range(0, len(heads), 2):
        first, a = heads[n]
        last, b = heads[n + 1]
        if max(abs(a[2] - z), abs(b[2] - z)) > 0.001 or a[2] != b[2]:
            raise ValueError(("Uneven public gallery", job["bid"], n, z, a, b))
        plate = next(
            (
                piece
                for piece in s.get_parts(sheet)
                if piece.covers(s.Point(a[:2])) and piece.covers(s.Point(b[:2]))
            ),
            None,
        )
        info = dict(bid=job["bid"], pair=n // 2, stairs=[first, last], top=[a, b])
        if plate is None:
            yield dict(info, state="split")
            continue
        if a[2] not in graphs:
            graphs[a[2]] = _links(job, a[2])
        state, route = _find(district, plate, blocked, graphs[a[2]], a, b)
        info.update(
            state=state,
            area=round(plate.area, 2),
            occupied=round(plate.intersection(blocked).area, 2),
        )
        if route is not None:
            if tuple(route[0]) != a or tuple(route[-1]) != b:
                raise ValueError(("Missing stair contact", job["bid"], n))
            info.update(
                points=route.tolist(), length=round(sum(dist(u, v) for u, v in pairwise(route)), 3)
            )
        yield info


def connect(data, jobs, *, folders=()):
    """After aisle routing and before the publisher assigns global walk indices."""
    from . import podia

    district = podia.scene(data, folders)
    results = [(job, report) for job in jobs for report in inspect(district, job)]
    if list(district.assets.changed()):
        raise ValueError("Source changed during gallery survey")
    for job, report in results:
        if report["state"] in ("new", "bypass"):
            report["walk"] = len(job["walks"])
            job["walks"].append([job["bid"], 14, *np.ravel(report["points"]).tolist()])
            job["labels"].append(f"gallery return {report['pair']}")
    return [report for _, report in results]
