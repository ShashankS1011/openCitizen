"""Lay out an articulated threshold between tower porches and the high street."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from math import dist, atan2, degrees

import shapely as s
import numpy as np

from ...quarters import wards
from ...quarters.plan import Axis
from .survey import polygons


def lines(rows):
    """Recover physical widths from the signed fronts and the resident lanes."""
    roles = {i: key for i, bid, key, _ in rows["served"]}
    paths = defaultdict(list)
    for i, row in enumerate(rows["rows"]):
        kind = roles.get(i, "lane")
        if kind not in ("lane", "lobby", "gate", "contact", "through"):
            continue
        xyz = np.array(row[2:]).reshape(-1, 3)
        if len(xyz) < 2:
            continue
        paths[row[0]].append((kind, xyz))
    return paths


@dataclass
class Pattern:
    bid: int
    axis: Axis
    z: float
    zone: str
    profile: object
    surface: object
    path: object
    porches: object
    garden: object
    drains: object
    circles: list
    anchors: list

    @property
    def key(self):
        return f"ub49_parvis_{self.bid}_grade"

    @property
    def pose(self):
        return [self.axis.x, self.axis.y, self.z, 0.0]


def cut(available, shape):
    if shape.is_empty:
        return s.Polygon()
    patch = polygons(available.intersection(shape), 0.25)
    # A continuous copper bead needs room to turn at an internal angle.
    if patch.is_empty:
        return patch
    return polygons(patch.buffer(-0.136, quad_segs=2).buffer(0.116, quad_segs=2), 0.55)


def draw(q, paths, settings):
    if q.free.area < 4.0:
        return
    h = q.works[0]
    x, y = h.pose[:2]
    # Keep every threshold aligned to the tower, including waterfront
    # buildings rotated away from the municipal grid.
    origin = Axis(round(x, 4), round(y, 4), h.pose[3])
    profile = wards.local(q.zone, q.bid, x, y)
    level = q.level
    streets = []
    gates = []
    seating = []
    for use, xyz in paths:
        road = s.LineString(xyz[:, :2])
        if use in ("lobby", "gate", "contact"):
            gates.append(xyz[-1, :2])
        if road.length < 0.27:
            continue
        # Clip raised passages and the portions of stairs still below grade.
        if np.max(abs(xyz[:, 2] - level)) > 0.26:
            until = next(
                (
                    k
                    for k in range(len(xyz) - 1, -1, -1)
                    if abs(xyz[k, 2] - level) > 0.26
                ),
                -1,
            )
            if len(xyz) - until < 3:
                continue
            road = s.LineString(xyz[until + 1 :, :2])
        streets.append(road)
    doors = [h.xyz(*pt)[:2] for h in q.works for pt in h.portals()]
    # An entrance at the lip can only have a half apron. Keep that half
    # where it is, rather than pulling a medallion into the centre of the lot.
    gateposts = []
    for p in (*doors, *gates):
        if all(dist(p, a) > 3.2 for a in gateposts):
            gateposts.append(p)
    for item in settings:
        x, y, z, yaw = item["pose"]
        if item["bid"] == q.bid and abs(z - level) < 0.25:
            f = Axis(x, y, yaw)
            shade = item["role"] in ("supper", "coffee")
            pad = (
                f.box(-2.16, -3.2, 2.16, 1.12)
                if shade
                else f.box(-1.83, -1.53, 1.83, 0.92)
            )
            seating.append(pad.buffer(0.435, quad_segs=3))
    traffic = s.union_all(streets)
    # Keep remote service roofs and enclosed courtyards untouched.
    limit = s.union_all(
        [
            traffic.buffer(12, quad_segs=3),
            s.MultiPoint(gateposts).buffer(11, quad_segs=3),
            s.union_all(seating).buffer(6, quad_segs=3),
        ]
    )
    # Streets identify a space, but they do not draw its edges. Follow
    # whole connected floor plates to their real walls and expansion joints.
    parts = s.get_parts(q.free)
    found = parts[s.intersects(parts, limit)]
    ground = polygons(s.union_all(found), 2.2)
    if ground.area < 6.0:
        return
    avenue = traffic.buffer(
        1.65 + profile.wealth * 0.635, quad_segs=5, join_style="round"
    )
    shelters = s.union_all(seating)
    doors = s.MultiPoint(gateposts).buffer(3.42, quad_segs=7)
    landing = cut(ground, doors)
    gardens = cut(ground.difference(landing), shelters)
    way = cut(ground.difference(s.union_all([landing, gardens])), avenue)
    ribbon = q.outline.boundary.buffer(3.9, join_style="mitre")
    drains = cut(ground.difference(s.union_all([way, gardens, landing])), ribbon)
    # Pick a small number of generous thresholds to receive a brass
    # compass. Never stamp a cropped circle through a joint or shop floor.
    centers = []
    arrivals = []
    for p in gateposts:
        limit = landing.intersection(s.Point(p).buffer(4.15))
        if limit.area < 6.0:
            continue
        for face in s.get_parts(limit):
            if face.area < 6.0 or face.geom_type != "Polygon":
                continue
            circle = s.maximum_inscribed_circle(face, tolerance=0.042)
            if circle.is_empty:
                continue
            x, y = circle.coords[0][:2]
            r = min(2.415, circle.length - 0.172)
            if r > 1.205 and all(dist((x, y), k[:2]) > 16.0 for k in centers):
                centers.append((round(x, 4), round(y, 4), round(r, 3)))
                break
    for curve in streets:
        a, b = curve.coords[0], curve.coords[-1]
        if dist(a, b) < 4.1:
            continue
        for at in np.arange(2.35, curve.length - 0.72, 5.8):
            p = curve.interpolate(at)
            if p.distance(way.boundary) > 1.46 and way.contains(p):
                if any(
                    dist((p.x, p.y), (prior.x, prior.y)) < 2.62 for prior in arrivals
                ):
                    continue
                # Bend with the footway on curves, even when both ends
                # of the course lie on the same side of the building.
                before = curve.interpolate(at - 0.47)
                after = curve.interpolate(at + 0.47)
                brg = degrees(atan2(after.y - before.y, after.x - before.x))
                arrivals.append(Axis(p.x, p.y, brg))
    return Pattern(
        q.bid,
        origin,
        level,
        q.zone,
        profile,
        ground,
        way,
        landing,
        gardens,
        drains,
        centers,
        arrivals,
    )
