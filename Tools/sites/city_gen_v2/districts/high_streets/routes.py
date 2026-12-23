"""Install proposals only on explicitly reachable, load-bearing floor plates."""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
from itertools import pairwise
from math import dist
import numpy as np
import shapely as s

from ...quarters.wards import unit
from ...urban_blocks.plans import Axis, PITCH, RUN
from ...urban_blocks.verify.layout import Walk
from .. import aisle_clearance as ac, deck_pockets, gallery, massing
from .structure import track, units


def studios(span, job, zone):
    """Prefer a less common trade on this actual block, applying the district
    affinities from the original storefront catalogue before breaking ties.
    """
    prior = Counter(key for key, pose in job["placements"])
    chosen = []
    for w in (span.west, span.east):
        options = (
            ["tn50_apothecary", "tn50_chart"]
            if w == 4
            else massing.options("small", w, 3.2, span.height + 0.002)
        )

        def rating(k):
            local = zone in units()[k].get("districts", [])
            return (prior[k] - 0.87 * local + unit(job["bid"], k, "mezzanine"), k)

        chosen.append(min((k for k in options if k not in chosen), key=rating))
    return tuple(chosen)


def _contacts(district, pick, z):
    span, root = pick.span, pick.pose
    xy = [*span.pillars]
    for a in span.stairs:
        xy.extend(a.xy(x, y) for x in (0.04, RUN * 0.5) for y in (-1.248, 1.248))
    feet = np.array([[*root.xy(x, y), z] for x, y in xy])
    scene = district.scene([Walk(0, 14, feet, None)])
    xyz = []
    for point in feet:
        depth, f = scene.ray(point + [0.0, 0.0, 0.41], [0.0, 0.0, -1.0], 0.60)
        if f is None or abs(depth - 0.41) > 0.004 or not scene.level[f]:
            return
        xyz.append(np.round([*point[:2], z + 0.41 - depth], 5).tolist())
    return xyz


def _path(district, art, people, area, blocked, a, b):
    for r in (0.78, 0.63, 0.57):
        region = gallery._domain(area, blocked, a, b, r)
        if region is None:
            continue
        points = gallery._path(region, a, b)
        if points is None or not gallery._clear(area, blocked, points):
            continue
        scene = district.scene([Walk(0, 14, points, None)])
        if not ac.assess(scene, art, people, None, points):
            return points


def _receipt(bid, job, r, pick, z, keys, anchors, routes):
    span, root = pick.span, pick.pose

    def pose(a, h):
        x, y = root.xy(a.x, a.y)
        return [
            round(float(q), 5) for q in (x, y, z + h, (root.angle + a.angle + 180.0) % 360.0 - 180.0)
        ]

    placements = [[span.name, pose(Axis(0.0, 0.0, 0.0), 0.0)]]
    placements.extend(["ub49_stair", pose(a, 0.0)] for a in span.stairs)
    placements.extend([k, pose(a, PITCH)] for k, a in zip(keys, span.rooms, strict=True))
    walks = []
    labels = []
    counters = []

    def add(g, label, path):
        if g == 4:
            counters.append([len(walks), label.split()[0]])
        labels.append(label if g == 4 else f"high street {r['pair']} {label}")
        walks.append([bid, g, *np.ravel(path).tolist()])

    for i, p in enumerate(routes):
        add(14, "ascent " + str(i), p)
    for g, label, path in track(span, keys):
        add(g, label, np.round([[*root.xy(x, y), h + z] for x, y, h in path], 5))
    joins = [deck_pockets._knot(job, p) for p in pick.joins]
    total = sum(
        dist(a, b) for row in walks if row[1] != 4 for a, b in pairwise(gallery.walkways._points(row))
    )
    return dict(
        bid=bid,
        pair=r["pair"],
        module=span.name,
        placements=placements,
        first_walk=len(job["walks"]),
        walks=walks,
        labels=labels,
        counters=counters,
        joins=joins,
        bearings=anchors,
        length=round(total, 3),
        shops=len(keys),
        stairs=len(span.stairs),
        floors=3,
        area=round(span.upper.area, 3),
    )


def _reachable(job, report, plate, walls, z):
    # Only exact, already connected group-14 knots. Do not leave the
    # established upper street by walking through an existing business.
    graph = gallery._links(job, z)
    reached = {tuple(q) for q in report["points"]}
    pending = list(reached)
    while pending:
        a = pending.pop()
        for b in graph.get(a, {}):
            if b not in reached and gallery._clear(plate, walls, np.array([a, b])):
                reached.add(b)
                pending.append(b)
    return reached


def _joins(district, art, people, pick, knots, plate, blocked, z):
    variants = []
    for default, (b, _) in zip(pick.joins, pick.span.outside, strict=True):
        toe = np.round([*pick.pose.xy(*b), z], 5)
        options = []
        order = sorted((dist(toe, q), q) for q in knots)
        for i, (d, a) in enumerate(order):
            if i >= 5 and a != default:
                continue
            if d < 0.05:
                continue
            path = _path(district, art, people, plate, blocked, a, toe)
            if path is None:
                continue
            cost = sum(dist(u, v) for u, v in pairwise(path)) + 0.82 * (len(path) - 2)
            options.append((cost, a, path))
        if not options:
            return
        variants.append(sorted(options, key=lambda v: v[:2]))
    if len(variants) == 1:
        _, a, path = variants[0][0]
        return (a,), [path]
    pairs = []
    for fee, a, left in variants[0]:
        for cost, b, right in variants[1]:
            if dist(a, b) < 4.0:
                continue
            if s.LineString(left[:, :2]).distance(s.LineString(right[:, :2])) < 0.8:
                continue
            pairs.append((fee + cost - 0.16 * dist(a, b), (a, b), [left, right]))
    if pairs:
        return min(pairs, key=lambda v: v[:2])[1:]


def propose(district, art, people, job, r, pick, z, plate, walls, zone, knots):
    blocked = walls.union(pick.pose.global_geometry(pick.span.lower))
    result = _joins(district, art, people, pick, knots, plate, blocked, z)
    if result is None:
        return
    joins, routes = result
    bearings = _contacts(district, pick, z)
    if not bearings:
        return
    keys = studios(pick.span, job, zone)
    return _receipt(job["bid"], job, r, replace(pick, joins=joins), z, keys, bearings, routes)
