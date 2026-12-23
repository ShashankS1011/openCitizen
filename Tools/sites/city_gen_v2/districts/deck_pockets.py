"""Unbuilt planning envelopes for exterior social spaces on public upper walks.

The kit's origin is its floor centre. Front (local -Y) opens onto an aisle.
Its back faces the outer rail. Bearing, entry and sight samples use absolute
site metres. Never install furnishings or publish speculative routes here.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise
from math import ceil, cos, dist, isfinite, pi
import numpy as np
import shapely as s

from ..quarters.renewal_space import Corridors
from ..urban_blocks.plans import edges, Axis
from ..urban_blocks.verify.layout import Walk
from . import gallery, _walk_scene, podia
from .bridges import bridge_clearance

SIZES = ((8.0, 3.6), (6.4, 3.2), (4.8, 2.8), (3.6, 2.0))


def _uses(district, data, jobs):
    # Retained walks, doors, flight paths, interaction positions, rail and
    # surrounding businesses remain protected on a raised terrace too.
    assets = district.assets
    yield from bridge_clearance.protected(assets.city(), assets.active(), data)
    for job in jobs:
        for row in job["walks"]:
            points = list(zip(row[2::3], row[3::3], row[4::3], strict=True))
            yield "district", points, 0.57, 0.2, 2.25, 0.68
        for place in job.get("activity", ()):
            for slot in place["slots"]:
                yield "activity", [slot["point"], slot["approach"]], 0.68, 0.2, 2.25, 0.78


def _space(district, corridors, plate, job, z, heads, height):
    """Leave room for the entire public width, moving uses and landing fan."""
    lanes = []
    for row in job["walks"]:
        for a, b in pairwise(gallery.walkways._points(row)):
            if max(a[2], b[2]) >= z - 2.25 and min(a[2], b[2]) <= z + height + 0.2:
                line = s.LineString([a[:2], b[:2]])
                if line.distance(plate) < 1.5:
                    lanes.append(line)
    _, _, lines, radius = corridors.cuts(
        np.asarray([plate]), np.array([z - 0.04]), np.array([z + height + 0.04]), True
    )
    keep = s.union_all(
        [
            s.union_all(lanes).buffer(1.24),
            *(s.Point(p[:2]).buffer(3.1) for p in heads),
            *s.buffer(lines, radius / cos(pi / 32)),
        ]
    )
    ids = district.tree.query(plate, predicate="dwithin", distance=0.6)
    host = ids[(district.bottom[ids] <= z + height + 0.06) & (district.top[ids] >= z + 0.025)]
    x0, y0, x1, y1 = plate.bounds
    scene = _walk_scene.Corridor(
        district,
        sorted(map(int, host)),
        np.array([x0 - 0.6, y0 - 0.6, z + 0.025]),
        np.array([x1 + 0.6, y1 + 0.6, z + height + 0.06]),
    )
    # Include the vertical faces as lines. A convex hull per triangular
    # projection is conservative at the bottom and top of the volume.
    triangles = scene.tri[:, :, :2]
    obstacles = s.convex_hull(s.multipoints(triangles)) if len(triangles) else ()
    solids = s.union_all(obstacles).buffer(0.13, quad_segs=4)
    return plate.buffer(-0.66).difference(keep).difference(solids), solids, keep


@dataclass
class _Candidate:
    score: float
    anchor: tuple
    width: float
    depth: float
    axis: Axis
    pad: object
    aisle: object
    stop: tuple

    def related(self, first):
        """A second room continues a run or faces it across a common court."""
        if self.pad.distance(first.pad) < 1.6:
            return False
        u = self.axis
        x, y = first.axis.local_geometry(s.Point(u.x, u.y)).coords[0]
        parallel = abs((u.angle - first.axis.angle + 180.0) % 360.0 - 180.0)
        if parallel < 0.5:
            along = abs(x) - (self.width + first.width) * 0.5
            return abs(y) < 1.01 and 1.6 <= along <= 5.6
        if parallel > 179.5:
            between = -y - (self.depth + first.depth) * 0.5
            overlap = (self.width + first.width) * 0.5 - abs(x)
            return overlap >= min(2.45, self.width, first.width) and 4.2 <= between <= 11.0
        return False


def _candidates(area, plate, heads, stops, sizes):
    s.prepare(area)
    s.prepare(plate)
    raw = []
    for frame, length in edges(s.Polygon(plate.exterior).simplify(0.015)):
        for width, depth in sizes:
            spread = 0.5 * (length - width) - 0.54
            if spread < 0:
                continue
            for x in np.linspace(-spread, spread, 1 + ceil(2 * spread / 1.4)):
                for setback in (1.65, 0.81):
                    seat = frame.subframe(float(x), setback + depth / 2.0, 180.0)
                    axis = Axis(
                        round(seat.x, 5),
                        round(seat.y, 5),
                        round((seat.angle + 180) % 360.0 - 180.0, 6),
                    )
                    pad = axis.box(-width / 2.0, -depth / 2.0, width / 2.0, depth / 2.0)
                    if not area.covers(pad):
                        continue
                    centre = axis.xy(0.0, -depth / 2.0 - 1.21)
                    aisle = axis.box(-1.04, -depth / 2.0 - 1.9, 1.04, -depth / 2.0)
                    if not plate.covers(aisle):
                        continue
                    if min(dist(centre, q[:2]) for q in heads) < 2.9:
                        continue
                    for p in stops:
                        cost = dist(centre, p[:2])
                        if cost < 1.1 or cost > 24.0:
                            continue
                        score = width * depth - 0.61 * abs(cost - 5.0) + 4.0 * setback
                        raw.append(
                            _Candidate(
                                score,
                                tuple(p),
                                width,
                                depth,
                                axis,
                                pad,
                                aisle,
                                tuple(round(v, 5) for v in (*centre, p[2])),
                            )
                        )
    return sorted(raw, key=lambda q: (-q.score, q.anchor, q.axis.x, q.axis.y, q.axis.angle))


def _knot(job, point):
    for i, row in enumerate(job["walks"]):
        if row[1] != 14:
            continue
        for k, p in enumerate(gallery.walkways._points(row)):
            if tuple(point) == p:
                return [i, k]
    raise ValueError(("No signed stop", job["bid"], point))


def _approach(district, item, plate, solids, bend):
    a, b = item.anchor, item.stop
    avoid = solids.union(item.pad)
    if bend:
        domain = gallery._domain(plate, avoid, a, b, 0.63)
        if domain is None:
            return
        path = gallery._path(domain, a, b)
        if path is None or len(path) <= 2:
            return
    else:
        path = np.array([a, b])
    travel = s.LineString(path[:, :2]).buffer(0.57 / cos(pi / 32), quad_segs=8)
    if not plate.covers(travel) or travel.intersects(avoid):
        return
    if gallery._test(district, path):
        return
    return path


def _bearings(district, item, z):
    """Vertical bearing samples at three pairs of legs and the floor centre."""
    w, d = item.width * 0.5 - 0.14, item.depth * 0.5 - 0.14
    plan = [(x, y) for x in (-w, 0.0, w) for y in (-d, d)] + [(0.0, 0.0)]
    points = np.array([[*item.axis.xy(x, y), z] for x, y in plan])
    scene = district.scene([Walk(0, 14, points, None)])
    hits = []
    for p in points:
        dz, face = scene.ray(p + [0.0, 0.0, 0.41], [0.0, 0.0, -1.0], 0.6)
        if face is None or abs(dz - 0.41) > 0.004 or not scene.level[face]:
            return
        hits.append([round(float(v), 5) for v in (*p[:2], z + 0.41 - dz)])
    return hits


def _sight(district, item, z):
    """Measure eye-level clear distances from three positions on each side."""
    c, t = item.axis.rotation
    front = np.array([t, -c, 0.0])
    eyes = np.array(
        [[*item.axis.xy(x, 0.0), z + 1.52] for x in (-0.32 * item.width, 0.0, 0.32 * item.width)]
    )
    # Limit work to six sight segments, not the full neighbourhood.
    length = 24.0 + item.depth * 0.5
    rays = [
        Walk(i, 14, np.stack([p - length * front, p + length * front]), None)
        for i, p in enumerate(eyes)
    ]
    scene = district.scene(rays)

    def visible(p, heading):
        hit, _ = scene.ray(p, heading, length)
        return round(max(0.0, (hit if hit is not None else length) - item.depth * 0.5), 2)

    outward = [visible(p, -front) for p in eyes]
    inward = [visible(p, front) for p in eyes]
    return dict(
        facing=front.round(7).tolist(),
        outlook_m=outward,
        court_m=inward,
        focus="outlook" if sorted(outward)[1] >= 12.0 else "court",
    )


def _choose(district, raw, plate, solids, chosen, z):
    avoid = solids
    if chosen:
        avoid = avoid.union(s.union_all([q.pad for q, _ in chosen]))
    protected = s.union_all(
        [s.LineString(path[:, :2]).buffer(1.12).union(q.aisle) for q, path in chosen]
    )
    available = [
        i
        for i in raw
        if (not chosen or i.related(chosen[0][0]))
        and not avoid.intersects(i.aisle)
        and not protected.intersects(i.pad)
        and all(i.pad.distance(q.pad) > 1.6 for q, _ in chosen)
    ]
    for bend in (False, True):
        for item in available:
            path = _approach(district, item, plate, avoid, bend)
            if path is None:
                continue
            bearings = _bearings(district, item, z)
            if bearings is None:
                continue
            sight = _sight(district, item, z)
            if sight["focus"] == "court" and sorted(sight["court_m"])[1] < 4.0:
                continue
            return item, path, bearings, sight


def _deck(district, corridors, job, report, sizes, height, limit):
    z, sheet, _ = gallery._surface(district, job)
    a, b = report["top"]
    (plate,) = (
        q for q in s.get_parts(sheet) if q.covers(s.Point(a[:2])) and q.covers(s.Point(b[:2]))
    )
    free, solids, keep = _space(district, corridors, plate, job, z, [a, b], height)
    raw = _candidates(free, plate, [a, b], report["points"], sizes)
    chosen = []
    results = []
    for slot in range(limit):
        answer = _choose(district, raw, plate, solids, chosen, z)
        if answer is None:
            break
        item, path, bearings, sight = answer
        chosen.append((item, path))
        axis = item.axis
        results.append(
            dict(
                bid=job["bid"],
                pair=report["pair"],
                slot=slot,
                deck_m2=round(plate.area, 2),
                available_m2=round(free.area, 2),
                width=item.width,
                depth=item.depth,
                height=height,
                pose=[axis.x, axis.y, z, axis.angle],
                knot=_knot(job, item.anchor),
                approach=path.tolist(),
                bearings=bearings,
                **sight,
            )
        )
    return results, plate, free, solids, keep


def fit(data, jobs, galleries, *, folders=(), sizes=SIZES, height=2.75, limit=2):
    """Return candidate poses. Re-verify the chosen kits on the final signed layout.

    Call after gallery.connect. Supply sizes as (width,depth) pairs oriented
    along a rail. Empty decks only. Nothing is appended to the layout.
    """
    choices = tuple(sorted(set((float(w), float(d)) for w, d in sizes), reverse=True))
    if (
        not isfinite(height)
        or height <= 0.0
        or type(limit) is not int
        or limit < 1
        or any(not all(isfinite(x) and x > 0.3 for x in pair) for pair in choices)
    ):
        raise ValueError("Invalid gallery furnishing envelope")
    empty = [r for r in galleries if r.get("occupied") == 0.0 and r.get("points")]
    if not empty or not choices:
        return []
    by_id = {j["bid"]: j for j in jobs}
    district = podia.scene(data, folders)
    corridors = Corridors(_uses(district, data, jobs))
    result = []
    for r in empty:
        group, *_ = _deck(district, corridors, by_id[r["bid"]], r, choices, height, limit)
        result.extend(group)
    if changed := list(district.assets.changed()):
        raise ValueError(("Source changed during deck planning", changed[:3]))
    return result
