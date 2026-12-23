"""Fit courses to exposed sloping block faces after all street reservations."""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import cached_property
from itertools import chain, product
from math import ceil

import numpy as np
import shapely as s

from ...quarters.wards import unit
from ...urban_blocks.plans import Axis
from ...urban_blocks.verify.sources import Sources
from .. import casings
from ..footings import clearance
from ..roadside.measure import _box_hit

# Each receiving triangle is checked. No existing building is exempted.
RECEIVER = casings.Shell(-1, "street", (0.,0.,0.,0.))


@dataclass(frozen=True)
class Bay:
    bid: int
    zone: str
    edge: int
    axis: Axis
    z: float
    width: float
    start: float
    end: float
    seed: int
    ordinal: int
    planted: bool
    rail: bool

    @property
    def building(self):
        return RECEIVER

    @property
    def depth(self):
        return 1.35 if self.planted else .178

    @property
    def head(self):
        return 1.052 if self.rail else .68 if self.planted else -.042

    @cached_property
    def corners(self):
        return np.array([(*self.axis.xy(x,y),self.z+z) for x,y,z in product(
            (-self.width*.5,self.width*.5),(-self.depth,.005),
            (-max(self.start,self.end)-.16,self.head))])

    def intersects(self, tri, on_backing=False):
        """Test all neighbouring hardware, including the rooms above a lower walk.

        Ignore only the coping joint and actual backing plane. Test down to
        50 mm above the fitted lower pavement. The planting shoe beds into
        that pavement. Traffic is reserved independently of these faces.
        """
        c,u = self.axis.rotation
        t = (tri-[self.axis.x,self.axis.y,self.z]) @ np.array(
            ((c,-u,0.),(u,c,0.),(0.,0.,1.)))
        lo,hi = t.min(1),t.max(1)
        keep = (lo[:,0]<self.width*.5+.021) & (hi[:,0]>-self.width*.5-.021)
        keep &= (lo[:,1]<-.013)&(hi[:,1]>-self.depth-.019)
        keep &= (lo[:,2]<self.head+.021) & (hi[:,2]>-max(self.start,self.end)+.035)
        t = t[keep]
        if not len(t):
            return False
        a = (self.start+self.end)*.5
        b = (self.end-self.start)/self.width
        # Test both halves of the sloping prism. Clip the toe and the
        # horizontal rail against separate volumes to preserve headroom.
        def hit(y0,y1,z0,z1,faces):
            low = np.array([-self.width*.5-.019,y0,z0])
            top = np.array([self.width*.5+.019,y1,z1])
            return _box_hit(faces-.5*(low+top),.5*(top-low))
        if self.rail and hit(-.207,.044,.078,1.085,t):
            return True
        if self.planted and hit(-1.37,-.21,-.084,.67,t):
            return True
        below = t[t[:,:,2].min(1)<-.077]
        if not len(below):
            return False
        below[:,:,2] += a+b*below[:,:,0]
        return hit(-self.depth-.016,-.014,.055,max(self.start,self.end)+.02,below)

    def options(self):
        yield self
        if self.planted:
            yield replace(self,planted=False)
        if self.rail:
            yield replace(self,planted=False,rail=False)


def intervals(wall, arrivals):
    """Continuous lower pavement, with the stair openings removed."""
    if wall.width < 3.36:
        return
    backing = wall.backing()
    if backing.is_empty:
        return
    x = np.linspace(.25-wall.width*.5,wall.width*.5-.25,1+ceil(wall.width/.27))
    low = wall.floor(x,-.32,high=5.)
    wide = wall.floor(x,-1.21,high=5.)
    present = np.isfinite(wide)&np.isfinite(low)&(low<=-.408)&(low>=-3.991)
    present &= np.abs(np.subtract(low,wide,where=present,out=np.zeros_like(x)))<.116
    for a in arrivals:
        present &= abs(x-a.x)>a.width*.5+.038
    use = present[1:]&present[:-1]
    use[use] = abs(low[1:][use]-low[:-1][use]) < .098*np.diff(x)[use]+.003
    for i,j in np.flatnonzero(np.diff(np.r_[False,use,False])).reshape(-1,2):
        lo,hi = x[i]+.064,x[j]-.064
        if hi-lo < 2.72:
            continue
        depth = -low[i:j+1]
        if not backing.covers(s.box(lo,-depth.max(),hi,-.061)):
            continue
        yield lo,hi,x[i:j+1],depth


def seats(wall, zone, arrivals=()):
    for start,end,x,d in intervals(wall,arrivals):
        seed = int(1.e9*unit("grade-bands",wall.bid,wall.edge,round(start,2)))
        pitch = 4.42+1.13*unit("spacing",seed)
        n = max(1,ceil((end-start)/6.47),round((end-start)/pitch))
        while n>1 and (end-start)/n < 2.72:
            n -= 1
        joints = np.linspace(start,end,n+1)
        for j in range(n):
            a,b = joints[j]+.005,joints[j+1]-.005
            length = b-a
            if not 2.707<=length<=6.56:
                continue
            left,right = map(float,np.interp([a,b],x,d))
            if abs(right-left)>.0999*length:
                continue
            sample = np.linspace(a,b,11)
            predicted = np.linspace(left,right,11)
            err = abs(np.interp(sample,x,d)-predicted)
            if err.max()>.071:
                continue
            # Group garden bays in short runs. A procession of identical pots
            # along the entire street would conceal the entrances again.
            raised = min(left,right)>.85
            garden = (raised and length>=3.62 and err.max()<.042 and
                      unit("banks",seed,j//2) < (.64 if zone in ("capitol_civic","midtown_residential") else .36)
                      and not wall.cars.intersects(s.box(a,-2.68,b,0.))
                      and not any(a < q.margin[1] and b > q.margin[0] for q in arrivals))
            if garden:
                values = wall.floor(sample,-1.345)
                garden = bool(np.max(abs(values+predicted))<.066)
            yield Bay(wall.bid,zone,wall.edge,wall.axis.subframe(.5*(a+b),0.),wall.z,
                      length,left,right,seed,j,bool(garden),max(left,right)>.79)


def screen(proposals, data, jobs, *, folders, supports=(), refits=(), reserved=()):
    """Approve the deepest fitting with both visible and collision clearance."""
    if not proposals:
        return [], {}
    assets = Sources(tuple(folders))
    all_slots = []
    alternatives = []
    for q in proposals:
        index = []
        for candidate in q.options():
            index.append(len(all_slots))
            all_slots.append(candidate)
        alternatives.append(index)
    corners = np.stack([q.corners for q in all_slots])
    tree = s.STRtree(s.convex_hull(s.multipoints(corners[:,:,:2])))
    lo,hi = corners[:,:,2].min(1),corners[:,:,2].max(1)
    paths = chain(clearance.legs(data,jobs), (np.asarray(p,float) for p in reserved))
    blocked = clearance.pedestrians(tree,lo,hi,paths)
    public = len(blocked)
    hosts = clearance.placements(assets,data,jobs,supports,refits)
    clearance.neighbors(assets,hosts,all_slots,tree,lo,hi,blocked)
    chosen = []
    for group in alternatives:
        for i in group:
            if i not in blocked:
                chosen.append(all_slots[i])
                break
    if list(assets.changed()):
        raise ValueError("Geometry changed while fitting sloping street")
    return chosen, dict(considered=len(proposals),accepted=len(chosen),
                        planted=sum(k.planted for k in chosen), rails=sum(k.rail for k in chosen),
                        pedestrian_exclusions=public, span=round(sum(k.width for k in chosen),2))

