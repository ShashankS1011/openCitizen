"""Fit long street walks around the installed entrances and their public furniture."""

from types import SimpleNamespace

import numpy as np
import shapely as s

from ...quarters import survey
from .. import crossings as street
from .. import crossings_levels, crossings_missing, crossings_traffic, through_corners, through_streets
from ..legacy_links import geometry, intersections
from ..lower_city import streets
from . import signals, terrain


class Fitter:
    def __init__(self, city, plan, world):
        self.plan = plan
        self.world = world
        self.services = survey.load('streets')['lanes']
        self.corners = through_corners.Corners(city, plan, {}, world.district, world.occupants, self.services)
        self.traffic = crossings_traffic.Traffic(city, self.services)
        self.pavement = street._Pavement(plan, .22, outside=.43)
        self.wider = street._Pavement(plan, -1.34, outside=.36)

    def _room(self, course, route, legal):
        blocked = intersections._occupied(self.world, route).union(route.hard)
        if course.margin is None:
            return self.pavement.available(route.near, blocked).intersection(legal), legal, blocked
        # At a street tree or platform, a strip of untrafficked hard shoulder
        # can keep an otherwise impassable corner open. The marked crossings
        # are the only permitted joins across traffic lanes. The reserve
        # includes every live service, ordinary street patterns and turns.
        reserve = self.traffic.reserve(route.near).buffer(.39, quad_segs=5)
        paths = self.wider.paths
        selected = paths.query(route.near, predicate='intersects')
        shoulder = s.union_all(paths.geometries[selected], grid_size=.0001).intersection(route.near)
        legal = legal.union(shoulder.difference(reserve))
        area = self.wider.available(route.near, blocked).intersection(legal)
        if course.margin:
            normal = self.pavement.available(route.near, s.Polygon()).buffer(.003)
            area = area.intersection(normal.union(blocked.buffer(course.margin, quad_segs=2)))
        return area, legal, blocked

    def fit(self, course):
        c, world = self.corners, self.world
        chain = self.plan.itinerary(course)
        if any(c.decks.blocked(s.Point(p[:2])) for p in course.marks):
            raise ValueError('Missing street crossing under a raised deck')
        route = street._Route(course.origin, course.destination, chain, self.plan.gates, c.tree,
                              c.district, c.cache, c.decks)
        local = SimpleNamespace(strips=[c.strips[i] for i in sorted(c.index.query(route.near))])
        legal, _, controls = through_streets._corridor(local, route, chain, course.marks, c.bridges)
        route.first, route.last = route.a[0, :2], route.b[0, :2]
        area, legal, blocked = self._room(course, route, legal)
        profile = None
        if course.relief and not area.is_empty:
            area, profile = terrain.slopes(c.district, route, area)
        else:
            for fan, waypoints in terrain.folded(local.strips, chain):
                area = area.union(fan.buffer(.001).difference(blocked))
                legal = legal.union(fan)
                controls.extend(waypoints)
        gates = list(signals.stripes(course.marks))
        path = intersections._path(area, route, signals.waypoints(route, controls, gates))
        if path is None:
            raise ValueError(('Closed sidewalk', course))
        if profile is not None:
            level = crossings_levels.floor_level(profile, path)
            keep = np.isfinite(level)
            path[keep, 2] = level[keep]
        seed = np.vstack((route.a[0], path, route.b[0]))
        scene = geometry.Local(world.scene([seed]))
        ends = SimpleNamespace(a=seed[:1], b=seed[-1:])
        points = crossings_missing._fit(scene, ends, path, pin_addresses=True)
        if points is None:
            raise ValueError(('No supported grade', course))
        # Seating can introduce fractional XY at an additional kerb tread.
        # Replay after the same quantisation used by the signed walking atlas.
        points = points.round(5)
        if (not np.array_equal(points[[0, -1]], [course.origin, course.destination])
                or not through_streets._admissible(points, legal, course.marks)
                or not signals.clear(c, self.services, points, gates)
                or not streets.valid(world, points)):
            raise ValueError(('Invalid final street sweep', course))
        return points
