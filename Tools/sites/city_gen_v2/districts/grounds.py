"""The open parts of a block are also designed in section.

A second loop can pass behind a block of rooms and through a large garden
or loading court. The loop splits the bank. Long edges can then carry a run
of seats or a shade. All of them are shaped by the actual public approach.
"""
from __future__ import annotations

from dataclasses import dataclass,field
from functools import cached_property
from math import ceil,floor,hypot,dist,atan2,degrees
from itertools import combinations

import numpy as np
import shapely as s

from ..urban_blocks.plans import clean,contour,edges,union,PITCH,Axis
from .promenade import join,parts,Lane,containing,offset
from .pavements import street_layout



def canopy_access(p):
    # The signed aisle reaches both open ends of the canopy. Reserve a
    # turning circle there as well, so a raised edge cannot cap the walk.
    return p.walk.buffer(1., quad_segs=4)


def shape(area,depth):
    """Remove wedges and tiny steps. Preserve a bearing surface at the rim."""
    poly=s.set_precision(area,0.)
    if area.is_empty:return s.Polygon()
    inner=offset(poly,-depth)
    if inner.is_empty:return s.Polygon()
    volume=offset(inner,depth-.041).simplify(.146,preserve_topology=True)
    return clean(volume.intersection(poly))


def public(ground):
    for lane in ground.street.links:
        if lane.kind not in ('avenue','lane','shop','sill','return'):continue
        count=max(1,ceil(lane.line.length/3.8))
        for k in range(count):
            yield lane.line.interpolate((k+.5)/count,normalized=True).coords[0]


def inscribed(area):
    line=s.maximum_inscribed_circle(area,tolerance=.087)
    return line.coords[0],line.length


def axis_interest(g,p):
    """Follow the neighbour with the longest address on the bank."""
    edge=[v for v in edges(p.simplify(.58)) if v[1]>2.]
    def rating(q):
        a,w=q
        link=a.line(-w*.5,-.6,w*.5,-.6)
        alignment=min(w,36.)/(1.23+link.distance(g.work))
        return alignment+w*.042
    return max(edge,key=rating)[0] if edge else g.d.address


def elbow(g,p,center,r,public_points):
    """A return path makes two genuine connections to the existing street."""
    if r<5.4 or p.area<221. or p.area>12000.:return
    air=g.street.region
    links=[]
    for point in sorted(public_points,key=lambda a:dist(a,center)):
        span=dist(point,center)
        if span>min(43.,r*2.7+8.):break
        if span<r+.25:continue
        ray=s.LineString((center,point))
        if not air.covers(ray):continue
        walk=ray.intersection(p).length
        if walk<min(4.,span*.52):continue
        u,v=(np.asarray(point)-center)/span
        cost=span-walk*.28+.31*ray.intersection(g.work).length
        links.append((point,cost,u,v))
        if len(links)>24:break
    fits=[]
    for a,b in combinations(links,2):
        # A second endpoint on the same edge is only a real shortcut when
        # the two doors are far enough apart to define a distinct court.
        ratio=a[2]*b[2]+a[3]*b[3]
        gap=dist(a[0],b[0])
        if ratio>.415 or gap<max(9.8,1.49*r):continue
        clear=gap-.42*(a[1]+b[1])+.57*r*(1.-ratio)
        fits.append((clear,a,b))
    if not fits:return
    _,a,b=max(fits,key=lambda x:x[0])
    pa=np.asarray(a[0])
    pb=np.asarray(b[0])
    # Bend into the outdoor room. The corner is built into its retaining
    # walls. It is not a rectangular landing stamped over an existing walk.
    size=min(3.2,r*.49)
    u=np.array(center)+size*np.asarray(a[2:])
    v=np.array(center)+size*np.asarray(b[2:])
    route=s.LineString((pa,u,(u+v)*.25+np.asarray(center)*.5,v,pb)).simplify(.128)
    if not air.covers(route):return
    return route


@dataclass
class Court:
    shape:object
    position:tuple
    radius:float
    index:int
    role:str
    return_way:object
    width:float

    @cached_property
    def path(self):
        if self.return_way is None:return s.Polygon()
        return self.return_way.buffer(self.width/2.,quad_segs=4,join_style='round')

    @cached_property
    def land(self):
        return self.shape.difference(self.path)


@dataclass
class Bank:
    base:object
    role:str
    label:str
    court:Court
    frame:Axis
    depth:float
    seed:int
    anchor:tuple

    @cached_property
    def level(self):
        return (.385 if self.role=='green' else .61 if self.role=='pool'
                else .34 if self.role=='service' else .24)


@dataclass
class Outside:
    ground:object
    courts:list
    banks:list=field(default_factory=list)
    shelters:list=field(default_factory=list)
    seats:list=field(default_factory=list)
    margins:list=field(default_factory=list)
    equipment:list=field(default_factory=list)
    stands:list=field(default_factory=list)
    spans:list=field(default_factory=list)
    perch:object=None
    details:list=field(default_factory=list)
    yards:list=field(default_factory=list)

    @property
    def service_lanes(self):
        return [q for yard in self.yards for q in yard.lanes]

    @property
    def cafes(self):
        return [q for yard in self.yards for q in yard.cafes]

    @property
    def machines(self):
        return [p for yard in self.yards for p in yard.items]

    @property
    def works(self):
        return union(yard.bank.base for yard in self.yards)

    @property
    def parcel(self):return self.ground.d.parcel

    @property
    def t(self):return self.ground.d.site

    @property
    def town(self):return self.ground.block.town

    @property
    def profile(self):return self.ground.d.key

    @cached_property
    def loops(self):
        return join(c.path for c in self.courts)

    @cached_property
    def walks(self):
        paths = [self.ground.work,self.loops,*(q.branch.pavement for q in self.details if q.branch)]
        paths.extend(q.pavement for q in self.service_lanes)
        if self.perch:paths.extend((self.perch.lane.pavement,self.perch.apron))
        return join(paths)

    @cached_property
    def network(self):
        return clean(self.walks.intersection(self.ground.estate))

    @cached_property
    def routes(self):
        lines = [*(l.line for l in self.ground.street.links),
                 *(c.return_way for c in self.courts if c.return_way is not None)]
        lines.extend(p.branch.line for p in self.details if p.branch)
        lines.extend(q.line for q in self.service_lanes)
        if self.perch:lines.append(self.perch.lane.line)
        return lines

    @property
    def planters(self):
        return union([*(b.base for b in self.banks), *(b.base for b in self.margins if b.garden)])

    @property
    def collectors(self):return union(b.base for b in self.margins if not b.garden)

    @property
    def spaces(self):
        items = [*(g for name,axis,g in self.seats),*(q.base for q in self.stands)]
        items.extend(p.base for p in self.details)
        items.extend(p.base for p in self.machines)
        items.extend(p.base for p in self.cafes)
        if self.perch:items.append(self.perch.base)
        return union(items)

    @property
    def bays(self):return union(q.space for q in self.details)

    @property
    def shade(self):
        return union([*(p.reserve for p in self.shelters),*(q.canopy for q in self.cafes),
                      *(q.canopy for q in self.stands if q.key.endswith(('_tea','_produce')))])


def classify(ground,index,r):
    t=ground.d.site
    town=ground.block.town
    form=ground.d.key
    val=town.seed_at(index,'outdoor')
    if form in ('water','park'):
        return 'pool' if r>=4.5 and val<.45 else 'green'
    if form=='yard' and (index==0 or val<.53):
        return 'service'
    if val<.37*t.climate.industry and index<4:
        return 'service'
    if r>3. and form in ('court','plaza','arcade') and (index==0 or val>.78):
        return 'pool'
    return 'green'


def commons(g):
    # Larger lots can have more than one principal open space. Retain
    # the measured perimeter rather than inscribing rectangles in it.
    candidates=parts(shape(g.vacant(1.35,.25),1.22))
    points=list(public(g))
    out=[]
    for i,p in enumerate(sorted(candidates,key=lambda p:(-p.area,p.bounds))):
        if p.area<11.:break
        position,r=inscribed(p)
        if r<1.21:continue
        role=classify(g,i,r)
        path=elbow(g,p,position,r,points)
        width=3.44 if role=='service' else 2.9
        out.append(Court(p,position,r,i,role,path,width))
    return Outside(g,out)


def fields(out,obstacles=()):
    cleared=union([out.loops.buffer(.17,quad_segs=3),*obstacles])
    for c in out.courts:
        area=c.shape.difference(cleared)
        if area.area<7:continue
        patches=parts(shape(area,1.13))
        for j,face in enumerate(sorted(patches,key=lambda g:(-g.area,g.bounds))):
            if face.area<7.5:continue
            pt,r=inscribed(face)
            role=c.role
            if role=='pool' and (face.area<21. or r<1.89):role='green'
            if role=='service' and (face.area<25. or r<2.11):role='green'
            label='bank'+str(c.index)+'-'+str(j)
            seed=int(out.town.seed_at(label,'land')*100000)
            yield Bank(face,role,label,c,axis_interest(out.ground,face),r,seed,pt)

