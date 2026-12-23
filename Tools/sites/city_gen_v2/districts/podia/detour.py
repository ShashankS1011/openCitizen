"""Find pedestrian turns around actual tenant, canopy and terrace geometry."""
from __future__ import annotations

import math

import numpy as np
import shapely as s

from .. import promenade
from .._walk_scene import Corridor


def _section(district, start, polygon, floor_z):
    """The full set of colliders near a candidate, including slender posts."""
    i = district.tree.query(polygon, predicate="intersects")
    ground, head = floor_z-.075, floor_z+2.31
    ids = i[(district.top[i]>=ground) & (district.bottom[i]<=head)]
    x,y,u,v = polygon.bounds
    scene = Corridor(district, sorted(ids), np.array([x,y,ground]), np.array([u,v,head]))
    t = scene.tri
    z = t[:,:,2]-floor_z
    hard = (z.max(1)>.473) & (z.min(1)<2.26)
    # Ignore only the low blade of a riser. Interior geometry is tested as
    # triangles with the body after the walk is graded, in both directions.
    faces = t[hard,:,:2]
    plan = s.convex_hull(s.linestrings(faces))
    plan = plan[s.intersects(plan, polygon)]
    walls = s.union_all(plan, grid_size=.004)
    # Follow the actual walking slab. A projected overhang is not a floor.
    up = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2] > .00005
    base = t[up & (z.min(1)>-.06) & (z.max(1)<.441),:,:2]
    floor = s.union_all(s.polygons(base), grid_size=.001)
    return polygon.intersection(floor), walls


def routes(district, p, ends, ground, *, width=8.4, detour=27.):
    """Yield options in increasing distance from a real saved street knot."""
    if not ends:
        return
    start = s.Point(p[:2])
    polygon = s.union_all([s.LineString([p[:2], q[:2]]).buffer(width,quad_segs=3)
                           for q in ends])
    floor, walls = _section(district, start, polygon, ground)
    for clear in (.73, .449):
        space = floor.difference(walls.buffer(clear,quad_segs=4))
        usable = promenade.containing(space, p)
        if usable.is_empty:
            continue
        room = usable.simplify(.023, preserve_topology=True)
        stops = {j:e[:2] for j,e in enumerate(ends) if room.covers(s.Point(e[:2]))}
        if not stops or not room.covers(start):
            continue
        paths = promenade.Pathways(room, dict(stops, origin=p[:2]))
        for j in sorted(stops, key=lambda i:(paths.distance("origin",i),i)):
            if paths.distance("origin",j)>math.dist(p,ends[j])+detour:
                continue
            path = paths.route("origin",j)
            z = np.interp(np.arange(len(path)), [0,len(path)-1], [p[2],ends[j][2]])
            yield np.column_stack((path,z)).round(5)

