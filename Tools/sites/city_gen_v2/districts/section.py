"""Occupy the section of a city block from grade to the shared upper walk.

An arcade cuts right through a building. A stair removes rooms on the ground
*and* the slab above. Both are laid out before leasing any shop frontage.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from itertools import combinations
from math import ceil,floor,dist,hypot

import numpy as np
import shapely as s

from ..urban_blocks.plans import Axis,Stair,edges,clean,union,contour,PITCH,STAIR,RUN
from ..quarters.wards import unit
from .islands import sweep,parts,fair
from .promenade import containing


@dataclass(frozen=True)
class Passage:
    axis:Axis
    length:float
    width:float
    value:float

    @property
    def cut(self):
        return self.axis.box(-self.width*.5,-self.length*.5-1.,
                             self.width*.5,self.length*.5+1.)

    @property
    def route(self):
        return self.axis.line(0.,-self.length*.5-1.28,0.,self.length*.5+1.28)

    @property
    def core(self):
        return self.axis.box(-self.width*.5,-self.length*.5,
                             self.width*.5,self.length*.5)


@dataclass(frozen=True)
class Lift:
    stair:Stair
    value:float

    @property
    def recess(self):
        return self.stair.axis.box(-1.89,-2.05,RUN+.27,2.05)

    @property
    def arrival(self):
        return self.stair.axis.box(RUN-.01,-1.44,RUN+2.2,1.44)


@dataclass
class Building:
    wing:object
    plate:object
    passages:list
    flights:list
    footprint:object
    label:str

    @cached_property
    def held(self):
        return union((*(s.recess for s in self.flights),
                      *(s.arrival for s in self.flights)))

    @cached_property
    def walk(self):
        if not self.flights:return s.Polygon()
        apertures=union(s.stair.cut for s in self.flights)
        return clean(self.plate.difference(apertures))

    @cached_property
    def open(self):
        return union(h.route.buffer(1.02) for h in self.passages)


def portals(d,g,neighbours):
    """An opening has to reach actual public ground beyond both jambs."""
    street=d.frontage
    service=d.site.main
    length=max(g.bounds[2]-g.bounds[0],g.bounds[3]-g.bounds[1])+5.
    width=4.6 if d.key in ('yard','plaza') else 4.
    span=width*.5
    if g.area<176:return
    for edge,n in edges(g):
        if n<width+5.5 or abs(edge.angle%90.)>.001:continue
        # Sample from wall bay centres so a second room can meet the opening.
        margin=min(n*.5,span+3.95)
        for x in np.linspace(-n*.5+margin,n*.5-margin,max(1,ceil((n-2*margin)/2.8)+1)):
            a=edge.subframe(float(x),0.)
            ray=a.line(0.,-.01,0.,length)
            side=sorted((p for p in s.get_parts(ray.intersection(g)) if p.length>.01),
                        key=lambda p:p.distance(s.Point(a.x,a.y)))
            if not side or not 5.5<side[0].length<34.5:continue
            depth=side[0].length
            # A straight opening between two parallel faces has no bits of
            # wall left in mid-air and cannot open into an enclosed pocket.
            if not g.covers(a.box(-span-1.96,.008,span+1.96,depth-.008)):continue
            if g.intersects(a.box(-span-.25,depth+.01,span+.25,depth+1.02)):continue
            ends=[s.Point(a.xy(0.,y))for y in (-1.28,depth+1.28)]
            if not all(service.covers(q.buffer(.73,quad_segs=3)) for q in ends):continue
            if any(q.distance(neighbours)<1.74 for q in ends):continue
            foot=sum(1./(1.+q.distance(street)*.23) for q in ends)
            # Prefer addresses close to another useful lane and long detours.
            far=min(x+n/2,n/2-x)
            value=foot+.37*min(far/10.,1.)-.013*depth
            yield Passage(a.subframe(0.,depth/2),depth,width,value)


def route_cut(d,g,others):
    out=[]
    if g.area<176:return out
    blocked=s.Polygon()
    for p in sorted(portals(d,g,others),key=lambda a:-a.value):
        if not blocked.is_empty and blocked.distance(p.cut)<9:continue
        remain=g.difference(p.cut)
        if any(v.area<29. for v in parts(remain)):continue
        if p.core.area>g.area*.26:continue
        out.append(p)
        blocked=blocked.union(p.cut)
        if len(out)>=min(3,max(1,int(g.area/860))):break
    return out


def cantilever(wing,g):
    # Square framing on right angles. Keep the outer corners of the
    # covered sidewalk clear of adjacent hosts, bridges and fixed lamps.
    geometry=s.set_precision(wing.shade,0)
    inner=geometry.buffer(-.91,join_style='mitre',mitre_limit=1.72)
    domain=geometry.intersection(inner.buffer(.909,join_style='mitre',mitre_limit=1.72))
    domain=clean(g.union(domain))
    body=max(parts(domain),key=lambda a:a.intersection(g).area,default=g)
    # A surveyed bridge pier can contribute dozens of sub-centimetre
    # edges. A real girder or handrail needs a straight run. Step it back
    # inside the clear envelope, reinstating all the masonry below.
    for tolerance in (.48,.24,.105):
        inner=body.buffer(-tolerance-.008,quad_segs=1,join_style='mitre')
        if inner.is_empty:continue
        raw=clean(g.union(inner.simplify(tolerance,preserve_topology=True)))
        if len(parts(raw))==1 and raw.area>body.area*.91 and body.buffer(.004).covers(raw):
            body=raw
            break
    # Do not put a handrail around a smaller hole than a post.
    return clean(body)


def flight_candidates(d,g,walk,neighbours,avoid):
    """Cut a flight into the depth of a wall and step out onto the roof."""
    free=d.site.main
    outside=d.frontage
    s.prepare(free)
    s.prepare(walk)
    s.prepare(g)
    for edge,n in edges(g):
        if n<5.5 or abs(edge.angle-round(edge.angle/90.)*90.)>.001:continue
        dx=n/2-2.65
        for x in np.linspace(-dx,dx,max(1,ceil(dx/1.28)+1)):
            p=edge.subframe(float(x),0,90.)
            for outward in (.18,1.59,2.91):
                a=p.subframe(-outward,0.)
                if not walk.covers(a.box(-.49,-1.78,RUN+2.51,1.78)):continue
                if not free.covers(a.box(-1.88,-1.04,-.02,1.04)):continue
                hold=a.box(-1.55,-1.86,RUN+2.29,1.86)
                if not avoid.is_empty and hold.distance(avoid)<.43:continue
                if not neighbours.is_empty and hold.distance(neighbours)<.62:continue
                start=a.box(-1.79,-1.44,-.22,1.44)
                if start.intersects(g):continue
                # A stair can project into an arcade under its own upper
                # walk. Keep the lower approach away from public traffic.
                shaft=a.box(-.135,-1.62,RUN+.07,1.62)
                if not d.parcel.loose.covers(shaft) or shaft.intersects(d.keep):continue
                if g.intersection(shaft).area<20:continue
                v=1./(1.+start.distance(outside)*.38)
                v+=.16*min(1.,(dx-abs(x))/4.)
                yield Lift(Stair(a,0),v)
                break


def pair(d,g,plate,neighbours,passages):
    if g.area<224.:return []
    avoid=union(p.cut for p in passages)
    spots=sorted(flight_candidates(d,g,plate,neighbours,avoid),key=lambda v:-v.value)
    if len(spots)<2:return []
    # Two openings onto a side court are of little use if nobody can
    # reach that court after the street walls are built.
    at_grade=d.site.main.difference(union((g,neighbours)).buffer(.92,quad_segs=4))
    road=containing(at_grade,d.heart.coords[0])
    s.prepare(road)
    spots=[f for f in spots if road.covers(s.Point(f.stair.axis.xy(-1.11,0.)))]
    pairs=[]
    for i,a in enumerate(spots):
        for j in range(i+1,len(spots)):
            b=spots[j]
            u,v=a.stair.axis,b.stair.axis
            spread=dist(u.xy(0.,0.),v.xy(0.,0.))
            if spread<9.4:continue
            score=a.value+b.value+min(.91,spread/36.)+.23*(abs(u.angle-v.angle)>40.)
            pairs.append((-score,i,j))
    for _,i,j in sorted(pairs)[:120]:
        a,b=spots[i],spots[j]
        if a.recess.distance(b.recess)<2.1:continue
        if a.arrival.distance(b.recess)<.53 or b.arrival.distance(a.recess)<.53:continue
        cut=union(q.stair.cut for q in (a,b))
        # Match the actual rail projection and pedestrian clearance.
        # Eroding further can hide a stranded pocket behind a stair.
        upper=plate.difference(cut).buffer(-.754,quad_segs=5)
        landings=[s.Point(q.stair.axis.xy(RUN+1.11,0.))for q in (a,b)]
        if not any(all(face.covers(e)for e in landings) for face in parts(upper)):continue
        if any(face.area>1.7 and not face.covers(landings[0]) for face in parts(upper)):continue
        bottom=road.difference(union((a.stair.site,b.stair.site)).buffer(.71,quad_segs=4))
        cluster=containing(bottom,d.heart.coords[0])
        if not all(cluster.covers(s.Point(f.stair.axis.xy(-1.11,0.)))for f in (a,b)):continue
        return [a,b]
    return []


def section(d,wings=None):
    if wings is None:wings=sweep(d)
    out=[]
    taken=s.Polygon()
    for i,h in enumerate(wings):
        body=h.shape
        other=union(w.shape for w in wings if w is not h)
        cuts=route_cut(d,body,other)
        overhead=cantilever(h,body)
        if not other.is_empty:overhead=clean(overhead.difference(contour(other,.36)))
        if not taken.is_empty:overhead=clean(overhead.difference(contour(taken,.43)))
        roof=max(parts(overhead),key=lambda q:q.intersection(body).area,default=body)
        if (body-roof).area>.005:roof=body
        flights=pair(d,body,roof,other,cuts)if d.form.storeys else []
        # A non-public roof only needs an eave over its ground-floor windows.
        if not flights:
            roof=clean(roof.intersection(contour(body,1.43)))
            roof=max(parts(roof),key=lambda q:q.area,default=body)
        loss=union([*(p.cut for p in cuts),*(f.recess for f in flights)])
        occupied=clean(body.difference(loss))
        out.append(Building(h,roof,cuts,flights,occupied,'wing'+str(i)))
        taken=taken.union(roof)
    return out

