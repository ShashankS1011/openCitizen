"""Stepped outdoor gathering places formed around a shallow cooling basin.

A lower promenade continues into the street network. Rain gardens and an
upper walk follow the outer wall. Three radial stairs divide the banks of
seats. Each step and each entrance uses the same radii as the walk survey.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from math import radians,sin,cos,ceil,atan2,degrees,dist

import shapely as s

from ..quarters.plan import Axis
from .promenade import join,road,Lane

RISE=.156
PITCH=1.32
BALCONY=2.96
OVER=.32
FLOOR=.038


def fan(a,b,count):
    return [a+(b-a)*i/count for i in range(count+1)]


def arc(a,b):
    return fan(a,b,max(1,ceil(abs(b-a)/4.)))


def polar(r,a):
    u=radians(a)
    return r*cos(u),r*sin(u)


def bearing(point):
    return degrees(atan2(point[1],point[0]))


def normal(a):
    return ((a+180.)%360.)-180.


def wedge(ax,r1,r2,a,b):
    values=arc(a,b)
    return s.Polygon([ax.xy(*polar(r2,t)) for t in values]+[
        ax.xy(*polar(r1,t)) for t in reversed(values)])


@dataclass(frozen=True)
class Court:
    axis:Axis
    rows:int
    inner:float
    opening:float
    water:float
    broad:bool

    @property
    def steps(self):
        return 3*self.rows

    @property
    def height(self):
        return FLOOR+self.steps*RISE

    @property
    def edge(self):
        return self.inner+self.rows*PITCH

    @property
    def back(self):
        return self.edge+BALCONY

    @property
    def flights(self):
        return (-self.opening*.75,0.,self.opening*.75)

    @property
    def aisle(self):
        return degrees(1.24/self.inner)

    @property
    def ring(self):
        return self.inner-2.42

    @property
    def upper(self):
        return self.edge+1.31

    def xy(self,r,a):
        return self.axis.xy(*polar(r,a))

    @cached_property
    def pond(self):
        # Offset the deepest point toward the seats. The shallow tip faces
        # the sea. A spine through this mark continues across the paving.
        def pt(i):
            a=radians(i)
            r=self.water
            return self.axis.xy(r*cos(a)*(1.-.09*cos(a)),
                               r*sin(a)*(1.11+.15*cos(a)))
        return s.Polygon([pt(i*7.5)for i in range(48)])

    @cached_property
    def platform(self):
        return wedge(self.axis,self.inner,self.back,-self.opening,self.opening)

    @cached_property
    def parapet(self):
        return wedge(self.axis,self.back-.32,self.back,-self.opening,self.opening)

    @property
    def wings(self):
        start=-self.opening
        for v in self.flights:
            yield start,v-self.aisle
            start=v+self.aisle
        yield start,self.opening

    def gallery(self):
        """Ground to gallery to ground, in two independently usable loops."""
        for i,(a,b) in enumerate(zip(self.flights,self.flights[1:])):
            def climb(yaw):
                return [(*self.xy(self.ring,yaw),FLOOR),
                        (*self.xy(self.inner-.77,yaw),FLOOR),
                        (*self.xy(self.inner-.20,yaw),FLOOR),
                        (*self.xy(self.edge-.20,yaw),self.height),
                        (*self.xy(self.upper,yaw),self.height)]
            yield f'gallery{i}',[*climb(a),
                        *((*self.xy(self.upper,t),self.height) for t in arc(a,b)[1:-1]),
                        *reversed(climb(b))]

    @cached_property
    def clear(self):
        """A low landing in front of every riser. No fixtures in these zones."""
        return join(wedge(self.axis,self.ring-.45,self.inner+.3,a-self.aisle,a+self.aisle)
                    for a in self.flights)

    @cached_property
    def barriers(self):
        return self.pond.buffer(.51,quad_segs=3),self.platform

    @property
    def bounds(self):
        return [self.pond.buffer(.64),self.platform.buffer(OVER,quad_segs=4),
                self.clear,s.Point(self.axis.x,self.axis.y).buffer(self.inner+.2)]

    @cached_property
    def outline(self):
        return join(self.bounds)

    def plan(self,t):
        # Give each group of entrances a landing on the loop at the foot
        # of the stairs. Walking across the room always has two alternatives.
        angles=[*self.flights,-self.opening-9,self.opening+9,180.]
        for e in t.entries_used.values():
            local=self.axis.local_geometry(s.Point(e.seed))
            theta=bearing(local.coords[0])
            if all(abs(normal(theta-a))>22 for a in angles):
                angles.append(theta)
        around=sorted(angles)
        pts={f'pool{i}':self.xy(self.ring,a)for i,a in enumerate(around)}
        lanes=[]
        for i,a in enumerate(around):
            j=(i+1)%len(around)
            b=around[j] if j else around[0]+360.
            track=tuple(self.xy(self.ring,v)for v in arc(a,b))
            lanes.append(Lane(f'pool{i}',f'pool{j}',track,3.37,'circle'))
        return road(t,self.barriers,pts,links=lanes,width=4.85)


def circle(mask):
    if mask.is_empty:return (0.,0.),0.
    centre=s.maximum_inscribed_circle(mask,tolerance=.092)
    return centre.coords[0],centre.length


def options(t,aspect=None):
    """Find a basin between the retained buildings and face the seats outward."""
    mask=t.space(7.).intersection(t.main).difference(t.keep_clear.buffer(.45))
    centre,radius=circle(mask)
    if radius<10.85:return
    # A named view can set the aspect, e.g. open toward a particular quay.
    if aspect is None:
        if not t.entries_used:return
        target=min(t.entries_used.values(),key=lambda a:(-a.rise,a.index))
        aspect=bearing((centre[0]-target.x,centre[1]-target.y))
    # Start on an unobstructed circle. On one-sided sites offset its centre
    # toward the audience, gaining extra room for the upper walk.
    tall=t.space(11.4)
    for rows,i,w in ((5,10.25,4.55),(4,9.58,3.92),(3,8.98,3.53),(2,8.5,3.21)):
        for a in (0,10,-10,24,-24):
            base=Axis(*centre,normal(aspect+a))
            for offset in (0.,1.2,2.6):
                ax=base.subframe(-offset,0.)
                if not tall.covers(s.Point(ax.x,ax.y).buffer(2.55)):continue
                for spread in (79.,68.,57.):
                    q=Court(ax,rows,i,spread,w,radius>19)
                    if mask.covers(q.outline):
                        yield q

