"""Attach to registered stairs, actual host sills, shop through routes and counter approaches."""

from collections import defaultdict
from dataclasses import dataclass
from math import dist
from types import SimpleNamespace

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import crossings_missing, resident_grade
from .geometry import Local, Walk, service, public, failures, clear, grade, course_ok
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import contact, measure


@dataclass
class Route:
    kind: str
    source: int
    points: np.ndarray

    def export(self):
        return [self.kind, self.source, self.points.tolist()]


def _station(site, p, up=0.):
    return (*site['axis'].xy(*p[:2]), site['z'] + p[2] + up)


def _lobby(site, door):
    """Keep the original opening and approach it from outside the registered wall."""
    if not door.route or abs(door.route[0][2]) > .29:
        return
    start = door.route[0]
    band = site['reach']
    for n, point in enumerate(door.route[1:], 1):
        if abs(point[2]) > .18 or dist(start[:2], point[:2]) > 6.:
            break
        if s.contains_xy(band, *point[:2]):
            return [*door.route[:n], point]
    for length in (.92, 1.38, 1.86, 2.45, 3.1):
        x, y = start[0] + door.u * length, start[1] + door.v * length
        if s.contains_xy(band, x, y):
            return [start, (x, y, .04)]


def _outside(site, points):
    """Extend only the actual final doorway direction into the eroded public floor."""
    a, b = points[:2]
    delta = a-b
    length = np.hypot(*delta[:2])
    if length < .1 or abs(a[2] - site['z']) > .18 or abs(delta[2]) > .01:
        return
    delta[2] = 0.
    for step in (1.1, .85, 1.45, 1.8, 2.2):
        foot = np.round(a + delta * (step / length), 5)
        if site['reach'].contains(site['axis'].local_geometry(s.Point(foot[:2]))):
            return np.vstack((foot, points))


def _candidates(world, site):
    s.prepare(site['reach'])
    for gate in site['gates']:
        points = [_station(site, p, .04) for p in gate.course]
        points.append(_station(site, (*gate.seed, 0.), .04))
        yield 'gate', gate.index, 0, np.round(points, 5), None
    for door in site['doors']:
        plan = _lobby(site, door)
        if plan:
            yield 'lobby', door.building, 0, np.round([_station(site, p) for p in plan], 5), None
    for index, row in world.rooms[site['bid']]:
        pts = np.asarray(row[2:], float).reshape(-1, 3)
        counter = service(world.counters.get(index), row)
        for side in ((0,) if counter else (0, 1)):
            points = _outside(site, pts[::-1] if side else pts)
            if points is not None:
                yield ('counter' if counter else 'room'), index, side, points, counter


def _fit_gate(scene, occupants, original):
    # A high tread may be the centre of a simple planar grade. Try its
    # measured tangent first, then solve for each individual stair nose.
    height = contact(scene, original)
    if not np.isfinite(height).all():
        return
    correction = np.minimum(height+.114, np.maximum(height, grade.footprint(scene, original)-original[:, 2])+.024)
    raised = original.copy()
    raised[:, 2] = np.round(original[:, 2] + correction, 5)
    if clear(scene, occupants, raised):
        return raised
    alternative = original.copy()
    alternative[:, 2] = np.round(alternative[:, 2]+.038, 5)
    if clear(scene, occupants, alternative):
        return alternative
    ends = SimpleNamespace(a=raised[:1], b=raised[-1:])
    path = crossings_missing._fit(Local(scene), ends, raised[1:-1])
    if path is None:
        path = resident_grade.refit(scene, original - [0., 0., .04], False)
    if path is None or not course_ok(path) or occupants.intersects(path):
        return
    return path


def _fit_room(scene, probe):
    # Regrade the exterior sill only. Every interior knot and its hand
    # target remain exactly where the installed survey placed them.
    outside, inside = probe.points[:2]
    path = grade.fitted(scene, outside, inside)
    if path is None:
        path = crossings_missing._drape(scene, outside, inside)
    if path is None:
        return
    path[-1] = inside
    grade.smooth_grade(path)
    if not np.array_equal(path[-1], inside):
        return
    points = np.vstack((np.round(path[:-1], 5), probe.points[1:]))
    try:
        points = grade.seat(scene, points, points[:1], probe.points[1:])
    except ValueError:
        return
    if course_ok(points) and not measure(scene, [Walk(0, 14, points, probe.service)])['failures']:
        return public(points, probe.service)


def openings(world, site, held):
    """Return local candidates only. The issuing graph still has to prove access."""
    options = list(_candidates(world, site))
    checks = [Walk(i, 15, pts, reach) for i, (_, _, _, pts, reach) in enumerate(options)]
    if not checks:
        return []
    scene = world.scene([w.points for w in checks])
    blocked = failures(scene, checks)
    mouths, routes = defaultdict(dict), []
    for (kind, key, side, pts, reach), check in zip(options, checks, strict=True):
        safe = public(pts, reach)
        if world.occupants.intersects(safe):
            held['occupied'] += 1
            continue
        if (check.index in blocked or not course_ok(safe)
                or next(grade.floor_gaps(scene, safe), None) is not None):
            if kind == 'gate':
                safe = _fit_gate(scene, world.occupants, pts)
            elif kind in ('room', 'counter'):
                safe = _fit_room(scene, check)
            else:
                safe = None
            if safe is None:
                held[kind + '_' + blocked.get(check.index, 'grade')] += 1
                continue
        if kind == 'room':
            mouths[key][side] = safe
        else:
            routes.append(Route(kind, key, safe))
    for key, sides in mouths.items():
        if len(sides) == 2:
            n = (len(world.last[key])-2)//3
            both = np.vstack((sides[0], sides[1][:-n][::-1]))
            if clear(scene, world.occupants, both):
                routes.append(Route('through', key, both))
                continue
        routes.append(Route('room', key, next(iter(sides.values()))))
    return routes
