"""Fit shade, seating and small commercial uses to an actual pavement edge."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from math import ceil,floor,dist,atan2,degrees

import numpy as np
import shapely as s

from .. import pergola
from ..urban_blocks.plans import Axis,edges,clean,union,contour
from . import verge, streetscape
from .grounds import canopy_access,commons,fields,Outside,offset


@dataclass(frozen=True)
class Margin:
    axis:Axis
    length:float
    index:int
    bank:object
    score:float

    def post(self,x,d):
        return self.axis.subframe(x,d)


def margins(out,raw):
    """Find bank faces along the same street. Ignore back-to-wall ledges."""
    roads=out.walks
    site=out.ground.street.region
    pad=offset(roads,1.32)
    for bank in raw:
        body=bank.base.simplify(.438)
        for i,(a,n) in enumerate(edges(body)):
            if n<3.38:continue
            extent=n*.5-.55
            view=a.line(-extent,-1.31,extent,-1.31)
            reach=site.intersection(view)
            if reach.length<1.72:continue
            access=pad.intersection(reach)
            if access.length<1.2:continue
            extent=max(.1,min(1.,access.length/view.length))
            value=.82*extent+.28/(1.+reach.distance(out.ground.d.hub)*.12)
            value+=.12*out.town.seed_at(bank.label,i,'edge')
            yield Margin(a,n,i,bank,value)


def setout(out):
    g=out.ground
    room=out.t.space(3.95).intersection(g.estate)
    # A door can share the shade, but its approach is protected from
    # the canopy structure and any outside furniture.
    keep=g.clear.union(g.fronts).union(g.block.street.low.buffer(.15))
    route=union(line.buffer(1.26,quad_segs=4)for line in out.routes)
    low=room.difference(keep.union(route))
    air=g.d.parcel.overhead.intersection(g.open).difference(g.high.buffer(.33))
    air=air.difference(keep)
    s.prepare(low)
    s.prepare(air)
    return low,air


def shelter(out,edge,low,air,occupied):
    """The supports stand on the bank. The cantilever covers the sidewalk."""
    family={'plaza':'sail','park':'reed','water':'reed','yard':'prism',
            'stack':'prism','court':'sail','row':'reed','arcade':'prism'}
    choices=(family.get(out.profile,'sail'),'sail','prism','reed')
    ticket=out.town.seed_at(edge.bank.label,edge.index,'form')
    role=choices[0 if ticket<.5 else 1+int(6*(ticket-.5))]
    seed=round(10000*out.town.seed_at(edge.bank.label,edge.index,'sail'))
    a=edge.axis
    face=out.ground.street.region
    span=min(31.,edge.length-.14)
    for n in (span,span*.85,span*.68):
        if n<6.12:continue
        for pos in (0.,(span-n)*.48,-(span-n)*.48) if n<span else (0.,):
            # From the inside of the bed the arbor looks out over
            # the footway. It never rests on a stair, grate or shop sill.
            for y in (.78,.06,1.58):
                c=a.subframe(pos,y)
                x=n*.5
                foot=c.box(-x+.167,-.805,x-.167,.805)
                if not low.covers(foot):continue
                if not occupied.is_empty and foot.distance(occupied)<.24:continue
                mid=c.line(-x+.56,-2.,x-.56,-2.)
                if not face.covers(mid):continue
                for width in (4.42,3.5):
                    env=c.box(-x,-width+.8,x,.8)
                    if not air.covers(env):continue
                    if not occupied.is_empty and env.distance(occupied)<.25:continue
                    line=[c.xy(-x,0.),c.xy(x,0.)]
                    if n>10.6:
                        sign=-1 if seed%2 else 1
                        kink=sign*min(.146*n,.98)
                        for amplitude in (kink,-kink,kink*.56):
                            bend=[c.xy(-x,0.),c.xy(-x*.37,amplitude),
                                  c.xy(x*.37,amplitude),c.xy(x,0.)]
                            try:
                                p=pergola.plan(bend,width=width,family=role,seed=seed,side=-1,
                                    planted=role=='reed',detail='lite')
                            except ValueError:continue
                            if (air.covers(p.reserve) and
                                (occupied.is_empty or p.reserve.distance(occupied)>.23) and
                                low.covers(p.line.buffer(.806,cap_style='flat')) and
                                face.covers(p.walk)):
                                return p
                    p=pergola.plan(line,width=width,family=role,seed=seed,
                                  side=-1,planted=role=='reed',detail='lite')
                    if face.covers(p.walk):return p


def benches(out,edges_,low,blocked):
    used=Counter()
    by_bank=Counter()
    walk=out.ground.street.region
    keep=blocked
    obstructions=union(p.line.buffer(.81,cap_style='flat') for p in out.shelters)
    openings=max(4,min(32,round(out.t.plot.area/792)))
    if out.profile in ('water','plaza','park'):openings*=1.5
    for edge in edges_:
        if len(out.seats)>=openings:break
        label=edge.bank.label
        if by_bank[label]>=3:continue
        remaining=edge.length-.08
        cursor=-remaining*.5
        count=0
        while remaining>=3. and count<3:
            booked=False
            def priority(q):
                k=verge.ROLES[q]
                w,d,_=verge.SIZES[q]
                bias=.43 if w==6 else -.21
                if k=='service':bias+=.62 if edge.bank.role=='service'else -.41
                if k in ('tea','stoop'):bias+=.33 if out.profile in ('plaza','court','arcade')else -.04
                if k=='terrace':bias+=.61 if edge.bank.role=='pool'else .14
                return (1.43*out.town.seed_at(label,edge.index,count,k,cursor)+
                        bias-.73*used[k])
            for key in sorted(verge.SIZES,key=priority,reverse=True):
                w,d,h=verge.SIZES[key]
                if remaining<w:continue
                pos=cursor+w*.5
                envelope=None
                for y in (-.32,.04,.55,1.1):
                    a=edge.post(pos,y)
                    footprint=a.box(-w*.5,0.,w*.5,d)
                    if not low.covers(footprint):continue
                    if not keep.is_empty and footprint.distance(keep)<.155:continue
                    access=a.line(-w*.5+.5,-1.12,w*.5-.5,-1.12)
                    if not walk.covers(access):continue
                    if not obstructions.is_empty and access.distance(obstructions)<.59:continue
                    envelope=footprint
                    break
                if envelope is None:continue
                k=verge.ROLES[key]
                out.seats.append((key,a,envelope))
                used[k]+=1
                keep=keep.union(a.box(-w*.5,-1.79,w*.5,d))
                obstructions=obstructions.union(envelope)
                cursor+=w+.23
                remaining-=w+.23
                count+=1
                by_bank[label]+=1
                booked=True
                break
            if not booked:
                cursor+=1.13
                remaining-=1.13


def furnish(g):
    out=commons(g)
    edges_=list(margins(out,fields(out)))
    if not edges_:
        out.details=streetscape.terraces(out)
        out.banks=list(fields(out,[offset(out.bays,.24)]))
        return out
    low,air=setout(out)
    largest=sorted(edges_,key=lambda e:-e.score*min(e.length,29.)**.62)
    room=s.Polygon()
    # An outdoor-led block can support more than one canopy. A densely
    # built arcade has its own cover from above.
    aim={'court':2,'plaza':3,'park':3,'water':3,'yard':1,'arcade':1}.get(out.profile,1)
    for e in largest:
        if e.length<6.4:continue
        p=shelter(out,e,low,air,room)
        if not p:continue
        out.shelters.append(p)
        room=room.union(p.reserve).union(canopy_access(p))
        if len(out.shelters)>=aim:break
    benches(out,sorted(edges_,key=lambda e:-e.score),low,room)
    stop=union([*(a.box(-verge.SIZES[k][0]*.5,-1.73,verge.SIZES[k][0]*.5,verge.SIZES[k][1])
                  for k,a,f in out.seats),room])
    out.details=streetscape.terraces(out)
    out.banks=list(fields(out,[offset(stop,.236),offset(out.bays,.24)]))
    return out

