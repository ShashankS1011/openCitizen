"""Form a continuous raised pavement and slope it to existing thresholds.

The old lot contains diagonal drainage beds, raised kerbs and buried
footpaths with independent collision. A level bearing course takes the new
street above them and returns to the original height at working doors.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import atan2,degrees,dist,ceil

import numpy as np
import shapely as s

from ..quarters.paving import triangulate
from ..urban_blocks.fabrication import plate,inlay,at,CONCRETE
from ..urban_blocks.plans import clean,union,contour,Axis,edges
from .promenade import parts

LIFT=.192
TOP=.014


@dataclass(frozen=True)
class Approach:
    axis:Axis
    length:float
    width:float
    low:float
    name:str
    back:float
    incoming:float=0.

    def panels(self):
        # Splay into the surrounding pavement so a crossing walk can
        # arrive from the side without running into a vertical kerb.
        l=self.length
        r=self.width*.5
        q=r+.984
        yield self.axis.box(-self.back,-r,0.,r)
        yield self.axis.global_geometry(s.Polygon(((0.,-r),(l,-q),(l,q),(0.,r))))
        for side in (-1.,1.):
            yield self.axis.global_geometry(s.Polygon(((-self.back,side*r),(0.,side*r),
                (l,side*q),(-self.back,side*q))))

    def height(self,x,y):
        dx,dy=x-self.axis.x,y-self.axis.y
        c,u=self.axis.rotation
        t=min(1.,max(0.,(dx*c+dy*u)/self.length,
                     (abs(dy*c-dx*u)-self.width*.5)/.984))
        base=self.low+self.incoming*min(0.,dx*c+dy*u)
        return base+(LIFT-base)*t


def nose(p):
    """Upper envelope over the old stair treads plus the traction plate."""
    rise=abs(p.rise+.009)
    count=max(3,ceil(rise/.18)) if rise>=.35 else 0
    # The sidewalk has its own raised lip. Even the nearly level
    # approaches need a full-depth nose tying into the kerb.
    return max(.106,(.5*rise/count if count else 0.)+.022)


def landing(p):
    if p.landing:return p.course
    thickness=nose(p)
    return ((*p.toe,-p.rise+.026+thickness),(*p.at(0.),.035+thickness))


def slopes(d):
    for i,e in d.site.entries_used.items():
        a=Axis(e.x,e.y,degrees(atan2(e.v,e.u)))
        low=landing(e)[-1][2]
        rise=max(0.,e.rise+.009) if not e.landing else 0.
        yield Approach(a,1.69,e.width+.22,low,'gate'+str(i),1.33,
                       rise/dist(e.toe,e.at(0.)))
    for key,line in d.original:
        # Locate the exterior plane on the registered path. A retained
        # doorway can be five metres back, beyond a turn in the lobby.
        segment=max((p for p in s.get_parts(line.intersection(d.site.ground))if
                     p.geom_type=='LineString'),key=lambda p:p.length,default=line)
        at=segment.coords[0]
        k=line.project(s.Point(at))
        ahead=line.interpolate(min(k+.52,line.length)).coords[0]
        start=line.interpolate(max(0.,k-.23)).coords[0]
        u,v=ahead[0]-start[0],ahead[1]-start[1]
        a=Axis(*at,degrees(atan2(v,u)))
        yield Approach(a,1.58,2.31,.052,key,.195)


class Formation:
    def __init__(self,d):
        self.site=d.site
        self.surface=clean(d.site.ground)
        self.ramps=[]
        body=self.surface
        for line in slopes(d):
            for sheet in line.panels():
                area=clean(body.intersection(sheet))
                if area.area<.002:continue
                self.ramps.append((line,area))
                body=clean(body.difference(area))
        self.plane=body
        self.low=union(g for _,g in self.ramps)
        self.outline=self.surface
        s.prepare(self.outline)
        s.prepare(self.low)

    def height(self,x,y):
        p=s.Point(x,y)
        if not self.outline.covers(p):return .03
        if self.low.distance(p)>.006:return LIFT
        for r,g in self.ramps:
            if g.distance(p)<.006:return r.height(x,y)
        return LIFT

    def lift(self,points):
        # Follow changes of grade explicitly. A straight three-dimensional
        # chord from the first step to a shop on the far side is not a walk.
        path=list(points)
        for j,(x,y,z)in enumerate(path):
            if j and z<.08 and path[j-1][2]<.08:
                a,b,h=path[j-1]
                length=dist((a,b),(x,y))
                if length>.52:
                    line=s.LineString([(a,b),(x,y)])
                    if line.distance(self.low)<.22:
                        for k in range(1,max(1,round(length/.458))):
                            t=k/round(length/.458)
                            u,v=a+t*(x-a),b+t*(y-b)
                            if self.low.distance(s.Point(u,v))<.32:
                                yield u,v,self.height(u,v)+.034
            yield x,y,z+LIFT if z>=.08 else self.height(x,y)+.034

    def cast(self,m):
        # m's origin is at the new street datum, as are every new stair
        # shoe and every new tenant. The old threshold profiles are fixed.
        plate(m,self.plane,-LIFT-.07,0.,CONCRETE,m.slate,m.tire,True)
        for p in self.site.entries_used.values():
            if not p.landing:traction(m,p)
        for r,g in self.ramps:
            def point(x,y):return (x,y,r.height(x,y)-LIFT)
            for triangle in triangulate(g):
                m.face([point(x,y)for x,y in triangle],m.deck,True)
            for a,n in edges(g):
                u=a.xy(-.5*n,0.)
                v=a.xy(.5*n,0.)
                m.face([(*u,-LIFT-.065),(*v,-LIFT-.065),point(*v),point(*u)],m.graphite,True)



def traction(m,p):
    """Ribbed central tread over an older access ramp or short stair."""
    low,high=landing(p)
    length=dist(low[:2],high[:2])
    axis=Axis(*p.toe,degrees(atan2(p.v,p.u)))
    f=at(m,axis,low[2]-LIFT)
    r=p.width*.401
    grade=(high[2]-low[2])/length
    def face(x,y,u,v,z,depth,key,solid=False):
        def q(a,b):return a,b,z+grade*a
        a,b,c,d=q(x,y),q(u,y),q(u,v),q(x,v)
        f.face([a,b,c,d],key,solid)
        for first,second in ((a,b),(b,c),(c,d),(d,a)):
            A=(*first[:2],first[2]-depth)
            B=(*second[:2],second[2]-depth)
            f.face([A,B,second,first],f.graphite,solid)
    # Lap both ends over the landing. The toe is also the first
    # shared floor sample in the adjoining pavement, never a free edge.
    face(-.043,-r,length+.043,r,0.,nose(p)+.046,f.slate,True)
    for side in (-1,1):
        y=side*(r-.097)
        face(0.,y-.097,length,y+.097,.017,.027,f.graphite)
        face(0.,y-.032,length,y+.032,.019,.004,f.bronze)
        for x in (.19,length-.19):
            face(x-.089,y-.066,x+.089,y+.066,.026,.026,f.warm)
    n=max(1,round(length/.14))
    for k in range(n):
        x=length*(k+.5)/n
        face(x-.021,-r+.19,x+.021,r-.19,.009,.014,f.tire)

