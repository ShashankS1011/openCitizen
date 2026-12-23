"""Clearance checks shared by the proposal stage and the independent final replay."""

from collections import defaultdict
from .strips import Strips
import json

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.quarters import renewal, renewal_space, survey
from Tools.sites.city_gen_v2.urban_blocks.verify.layout import Walk, Service
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import HEIGHT, RADIUS, SETBACK, measure
from Tools.sites.city_gen_v2.districts import crossings_grade as grade
from Tools.sites.city_gen_v2.districts._walk_scene import District, Corridor


class Geometry:
    def __init__(self, data, folders):
        keys = data['block_part_ids']
        fixtures = [(keys[row[0]], row, f'quarter[{i}]') for i, row in enumerate(data['instances'])]
        retired = {r[0] for r in data['renewal']['rows']}
        self.district = District(folders, fixtures, retired, data['concourse_floors'], True,
                                 refits=data.get('span_refits', ()), fixtures=data.get('fixture_refits', ()))
        self.strips = Strips(self.district)
        self.counters = dict(data['counters'])
        self.rooms = defaultdict(list)
        for index, row in enumerate(data['walks']):
            if row[1] in (2, 3, 4, 8, 9):
                self.rooms[row[0]].append((index, row))
        self.occupants = Occupancy(self.district.assets.city(), data)
        self.last = data['walks']

    def scene(self, paths):
        return self.strips.scene(paths)

    def check(self):
        stale = list(self.district.assets.changed())
        if stale:
            raise ValueError(('Inputs changed during retained street survey', stale[:3]))


class Occupancy:
    """Treat active counters, queue positions and similarly reserved stops as occupied."""
    def __init__(self, city, data):
        from .. import fixture_refits
        active = list(survey.instances(city)[0])
        if data.get('fixture_refits'):
            for i, entry in fixture_refits.corrections(active, data['fixture_refits']).items():
                active[i] = entry
        for row in data.get('renewal', {}).get('rows', ()):
            active[row[0]] = (active[row[0]][0], ())
        doors = json.loads(renewal.ENVELOPES.read_bytes())['envelopes']
        records = renewal_space.activities(city, doors, active, live=True)
        points = [p[0][:3] for use, p, *_ in records if use in ('interaction', 'resident_or_camera')]
        points.extend(slot['point'] for place in data.get('activity', {}).get('places', ())
                      for slot in place['slots'])
        self.feet = np.asarray(points).reshape(-1, 3)
        self.tree = s.STRtree(s.points(self.feet[:, :2]))

    def intersects(self, path):
        ids = self.tree.query(s.LineString(path[:, :2]), predicate='dwithin', distance=2 * RADIUS)
        if not len(ids):
            return False
        levels = self.feet[ids, 2]
        return bool(((levels >= path[:, 2].min() - HEIGHT) & (levels <= path[:, 2].max() + HEIGHT)).any())


def course_ok(points):
    if len(points) < 2 or not np.isfinite(points).all():
        return False
    delta = np.diff(points, axis=0)
    run = np.hypot(delta[:, 0], delta[:, 1])
    return bool((run > .001).all() and (abs(delta[:, 2]) <= .74 * run + .001).all())


def service(key, row):
    if key is not None:
        return Service(key, tuple(row[-6:-3]), tuple(row[-3:]))


def public(path, counter):
    """A hand probe is not a place to stand. Retain its exact serving distance."""
    if counter is None:
        return path
    safe = path.copy()
    aim = safe[-1] - safe[-2]
    safe[-1] = np.round(safe[-1] - SETBACK * aim / np.linalg.norm(aim), 5)
    return safe


def failures(scene, checks):
    """Measure a whole batch, retaining every consumer of a rejected segment."""
    report = measure(scene, checks)
    failed = {}
    for error in report['failures']:
        for hit in error.get('routes', [error]):
            index = hit.get('index', error.get('label'))
            if index is None:
                raise ValueError(('Unattributed clearance failure', error))
            failed[index] = error['kind']
    return failed


def clear(scene, occupants, path):
    return (course_ok(path) and not occupants.intersects(path)
            and not measure(scene, [Walk(0, 14, path, None)])['failures']
            and next(grade.floor_gaps(scene, path), None) is None)


class Local:
    """Reuse the encompassing collision box for alternate grades on the same centreline."""
    def __init__(self, scene):
        self.region = scene

    def scene(self, walks):
        return self.region
