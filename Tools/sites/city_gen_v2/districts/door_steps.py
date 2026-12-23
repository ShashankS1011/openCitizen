"""A missing first tread between an existing level landing and a high kerb.

The local building envelope is intentionally conservative. Only work inside
a registered exit aisle on the old terrace and prove the surveyed host meshes
are clear first. Leave all other floor, reservation and door tests unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import atan2, degrees, dist, ceil

import numpy as np
import shapely as s

from ..quarters import existing, terrain
from ..quarters._envelope_geometry import checked
from ..quarters.plan import Axis
from ..urban_blocks.fabrication import at
from ..urban_blocks.verify.geometry import Triangles, matrix, intersects
from ..urban_blocks.verify.replay import contact
from .promenade import door_paths

RUN = .435
DEPTH = RUN + .017  # conceal the join under the existing vertical riser
HALF = .65


@dataclass(frozen=True)
class Step:
    axis: Axis
    height: float


def _edge(scene, a, b):
    """A single jump, with a level landing outside the registered door."""
    n = ceil(dist(a[:2], b[:2])/.035)
    p = np.linspace(a, b, n+1)
    levels = contact(scene,p)+p[:,2]
    if not np.isfinite(levels).all():
        return None
    # A single 24 cm upstand can block the swept foot even if the
    # probes find both levels. Share the rise between two treads.
    rises = np.flatnonzero(np.diff(levels)>.23)
    if len(rises)!=1:
        return None
    i = int(rises[0])
    low, high = levels[i:i+2]
    if high-low>.31 or abs(low-a[2])>.004:
        return None
    left, right = p[i:i+2]
    for _ in range(11):
        mid = (left+right)*.5
        if contact(scene,mid[None,:])[0]+mid[2]>(low+high)*.5:
            right = mid
        else:
            left = mid
    if dist(a[:2],right[:2]) < 1.20+RUN or dist(b[:2],right[:2])<.24:
        return None
    return right,high


def _empty(t, zone, low, high):
    """The complete opening must clear the actual, digest-verified solids."""
    w = t._window
    masks = w.layers(low,high,precise=t.atlas.precise,physical=True)
    if any(layer.intersects(zone) for k,layer in masks.items() if k!='asset'):
        return False
    data = t.atlas.assets
    x,y,u,v = zone.bounds
    for i in data.nearby(zone):
        if data.low[i]>high or data.high[i]<low:
            continue
        key,row = data.site.rows[i]
        visual = checked(data.catalogue[key])
        if not visual or any(row[6:8]):
            return False
        scale = row[8] if len(row)>8 else 1.
        if scale<=0.:
            return False
        turn = matrix(row[5])*scale
        for path in (visual,data.collision.get(key)):
            if path is None:
                continue
            for tri in existing.meshes(path):
                xyz = tri @ turn + row[2:5]
                keep = intersects(xyz.min(1),xyz.max(1),[x,y,low],[u,v,high])
                if keep.any() and s.intersects(terrain.section(xyz[keep],low,high),zone).any():
                    return False
    return True


def _seated(t, scene, axis, upper):
    """Require full bearing below both feet and level support on either side."""
    zone = axis.box(-.96,-HALF-.04,DEPTH+.20,HALF+.04)
    if not t.surface.covers(t.local(zone)) or t.ground.intersects(t.local(zone)):
        return False
    lo = t.z
    faces = scene.tri[scene.level]
    for x0,x1,z in ((-.96,RUN-.005,lo),(RUN+.005,DEPTH+.20,upper)):
        support = terrain.footprint(faces,0.,zone,z-.004,z+.004,0.)
        strip = axis.box(x0,-HALF,x1,HALF)
        obstacles = terrain.footprint(scene.tri,0.,zone,z+.004,upper+1.90,0.)
        if not support.covers(strip) or obstacles.intersects(strip):
            return False
    return _empty(t,zone,lo-.012,upper+1.90)


def propose(t, site):
    """Only a two-rise kerb in the first outgoing span of a retained door."""
    if not site.doors or t._ground_cut.is_empty:
        return ()
    scene = None
    steps = []
    for _,path in door_paths(site):
        if len(path)<3 or dist(path[1],path[2]) < 1.20+RUN+.24:
            continue
        if not t._ground_cut.intersects(s.LineString(path[1:3])):
            continue
        a,b = [np.array(site.xyz(*p,0.)) for p in path[1:3]]
        if scene is None:
            scene = Triangles()
            scene.index_faces(t._window.faces)
        edge = _edge(scene,a,b)
        if edge is None:
            continue
        top,z = edge
        u = (b-a)/dist(a[:2],b[:2])
        x,y = (top-u*RUN)[:2]
        axis = Axis(x,y,degrees(atan2(u[1],u[0])))
        if _seated(t,scene,axis,z):
            local = Axis(*site.point((x,y)),axis.angle-site.axis.angle)
            if all(not local.box(-.1,-HALF,DEPTH+.1,HALF).intersects(
                    old.axis.box(0.,-HALF,DEPTH,HALF)) for old in steps):
                steps.append(Step(local,(z-site.z)*.5))
    return tuple(steps)


def cast(m,steps,lift):
    for step in steps:
        f = at(m,step.axis,step.height-lift)
        # A level, supported nosing with a short embedded skirt. The narrow
        # traction and chamfer bands are visual only.
        top = [(0.,-HALF,0.),(DEPTH,-HALF,0.),(DEPTH,HALF,0.),(0.,HALF,0.)]
        f.face(top,f.slate,True)
        for a,b in zip(top,top[1:]+top[:1]):
            f.face([(*a[:2],-step.height-.009),(*b[:2],-step.height-.009),b,a],f.graphite,True)
        for start,material in ((.019,f.bronze),(.078,f.tire),(.125,f.tire)):
            x = start+.022
            w = HALF-.028
            f.face([(start,-w,.002),(x,-w,.002),(x,w,.002),(start,w,.002)],material)
