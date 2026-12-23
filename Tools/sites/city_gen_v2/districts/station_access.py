"""Fit a station's public approach without adding pavement or moving furniture."""

from __future__ import annotations

from itertools import groupby
from math import ceil, dist

import numpy as np
import shapely as s

from ..quarters import survey
from ..street_surface import lerp
from ..urban_blocks.verify.replay import RADIUS
from .crossings import _fixtures, _leave
from .crossings_traffic import Traffic, roads
from .promenade import Pathways, containing


def outside_traffic(traffic, line):
    """Stay outside the vehicle envelopes even on existing pedestrian paving.

    The reserve for *new* paving blankets whole skew junctions, including
    their original sidewalks. These links use those sidewalks, so check
    through lanes plus the entire rotating vehicle extent on active loops.
    """
    for loop in traffic.routes:
        route = s.LineString(np.vstack((loop[:, :2], loop[0, :2])))
        if route.distance(line) <= 3.0 + RADIUS:
            return False
    for i in traffic.axes.query(line, predicate="dwithin", distance=12.0):
        street = traffic.streets[i]
        radius = roads.side(street["width_m"]) + 1.31
        if line.distance(traffic.axes.geometries[i]) <= radius + RADIUS:
            return False
    return True


def _prefixes(job, end, gate, kerb):
    """Reuse a built shoulder up to its turn, before the actual crossing."""
    name = f"{end[0]}/{end[1]}"
    if not any(p[0] == f"ub49_lot{end[0]}_curb" for p in job.get("placements", ())):
        return
    for label, row in zip(job["labels"], job["walks"], strict=True):
        if row[1] != 18 or not label.startswith("crossing "):
            continue
        path = np.asarray(row[2:]).reshape(-1, 3)
        if label.endswith(" to " + name):
            path = path[::-1]
        elif not label.startswith(f"crossing {name} to "):
            continue
        start = len(gate) - 1
        if not np.array_equal(path[start], gate[0]):
            continue
        # Keep the existing alignment, then fit all vertical samples again
        # for the walking grade and the direction of this particular turn.
        route = np.asarray(s.LineString(path[start:]).simplify(0.01).coords)
        axis = kerb[-2, :2] - kerb[-1, :2]
        axis /= np.linalg.norm(axis)
        for j, (a, b) in enumerate(zip(route, route[1:])):
            along = b[:2] - a[:2]
            if along @ axis < -0.5:
                break
            if along @ axis > max(5.0, 0.985 * np.linalg.norm(along)) and dist(b, kerb[1]) < 6.0:
                yield route[: j + 2][::-1]
                break


def _shoulder(station, kerb, prefix):
    """Turn past the side of the stair opening before joining the footway."""
    toe = station[-1]
    face = toe - station[-2]
    face[2] = 0.0
    face /= np.linalg.norm(face)
    side = np.array([-face[1], face[0], 0.0])
    if (kerb[1] - toe) @ side < 0.0:
        side *= -1
    turn = toe + 0.215 * face + 2.05 * side
    turn[2] -= 0.09
    along = kerb[1] - kerb[0]
    next_knot = kerb[0] + along * min(0.93, 3.05 / np.linalg.norm(along))
    return np.vstack((station, turn, next_knot, kerb[1], prefix))


def _strip(pavement, line):
    """The actual strip polygons on this level, without zebra approaches."""
    near = line.buffer(4.5)
    rings = []
    for arm, _ in pavement.strips:
        a, b = arm.start
        c, d = arm.end
        inner, outer = 0.23 / arm.pavement, 0.045 / arm.pavement
        corners = (lerp(a, b, inner), lerp(b, a, outer), lerp(d, c, outer), lerp(c, d, inner))
        shape = s.Polygon([p[:2] for p in corners])
        if not shape.is_valid or shape.area < 0.08 or not shape.intersects(near):
            continue
        point = line.interpolate(line.project(shape.centroid))
        if abs(point.z - np.mean([p[2] for p in corners])) <= 0.54:
            rings.append(shape)
    return s.union_all(rings, grid_size=0.0001).intersection(near)


def _walls(world, strip, line):
    """Raised terrace skirts and their square-ended 19 cm kerb copings."""
    probe = strip.buffer(0.8)
    samples = np.asarray(line.segmentize(0.65).coords)
    for terrace in survey.chunks(world, "terraces"):
        block = s.Polygon(terrace["poly"])
        if not block.intersects(probe):
            continue
        edge = list(block.exterior.coords)
        coping = s.union_all(
            [s.LineString((a, b)).buffer(0.19, cap_style="flat") for a, b in zip(edge, edge[1:])]
        )
        for raised, steps in groupby(samples, lambda p: p[2] < terrace["z"] - 0.20):
            if raised:
                section = list(steps)
                if len(section) > 1:
                    yield block.union(coping).intersection(s.LineString(section).buffer(3.8))


def _detour(district, world, pavement, station, kerb, gate):
    """Follow the free polygon between planters, raised terraces and kiosks."""
    line = s.LineString(kerb)
    strip = _strip(pavement, line)
    furnishings = s.union_all(list(_fixtures(district, line, {})))
    walls = s.union_all(list(_walls(world, strip, line)))
    room = strip.difference(furnishings.buffer(0.40, quad_segs=8))
    room = containing(room.difference(walls.buffer(0.375, quad_segs=8)), kerb[0])
    toe = gate[0, :2]
    exit_axis = _leave(gate) - toe
    end = toe + 0.44 * exit_axis / np.linalg.norm(exit_axis)
    if not room.covers(s.Point(end)):
        return
    curve = Pathways(room, {"a": kerb[0, :2], "b": end}).route("a", "b")
    points = []
    for a, b in zip(curve, curve[1:]):
        for p in np.linspace(a, b, max(1, ceil(dist(a, b) / 4.0)), endpoint=False):
            if points and dist(p, points[-1][:2]) < 0.033:
                continue
            points.append([*p, line.interpolate(line.project(s.Point(p))).z])
    points.append([*curve[-1], line.interpolate(line.project(s.Point(curve[-1]))).z])
    return np.vstack((station, points, gate[0]))


def _options(district, world, job, gate, pavement, station, end, ordinary, kerb):
    if kerb is not None and len(kerb) > 1:
        for prefix in _prefixes(job, end, gate, kerb):
            yield _shoulder(station, kerb, prefix)
    yield np.vstack((station, ordinary, gate[0]))
    if kerb is not None and len(kerb) > 1:
        detour = _detour(district, world, pavement, station, kerb, gate)
        if detour is not None:
            yield detour


def extend(district, world, jobs, gates, proposals, check):
    """Stage station routes. Require a verified path for every selected approach."""
    traffic = Traffic(world, survey.load("streets")["lanes"])
    table = {j["bid"]: j for j in jobs}
    for label, station, end, ordinary, kerb, pavement in proposals:
        job = table[end[0]]
        reasons = []
        for guides in _options(
            district, world, job, gates[end], pavement, station, end, ordinary, kerb
        ):
            guides = guides.round(5)
            if not outside_traffic(traffic, s.LineString(guides[len(station) - 1 :])):
                reasons.append("carriageway")
                continue
            try:
                path = check(district, guides)
            except ValueError as exc:
                reasons.append(str(exc))
                continue
            if not np.array_equal(path[[0, -1]], [station[0], gates[end][0]]):
                raise ValueError(("Moved station endpoint", label, end))
            yield job, label, path
            break
        else:
            raise ValueError(("No safe station footway", label, end, reasons))
