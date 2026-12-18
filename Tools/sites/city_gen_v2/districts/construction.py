"""Cast a continuous city block from the street up to its occupied roofs."""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil

import shapely as s

from ..urban_blocks import deck,spines,stalls,merchants
from ..quarters import apron_overlays
from ..urban_blocks.fabrication import at,plate,bands,inlay,CONCRETE,GRATE
from ..urban_blocks.plans import PITCH,CLEAR,Axis,Let,clean,union,edges,contour
from ..urban_blocks.kit import export,studio
from .tenure import ground_floor
from .massing import skyline
from .section import section
from .formation import Formation,LIFT
from . import casings,fascia,verge,gardens,fronts,pavements,surfacing


@dataclass
class Block:
    district:object
    wings:list
    town:object
    street:object
    outside:object=None

    @property
    def id(self):return self.district.site.bid

    @property
    def prefix(self):return 'ub49_lot'+str(self.id)+'_'


def design(d,dress=True):
    d=casings.accept(d)
    bs=section(d)
    t=ground_floor(d,bs)
    skyline(d,t,bs)
    if dress:
        stalls.panels(t)
        merchants.mounts(t)
    return Block(d,bs,t,Formation(d))


def full(d):
    b=design(d)
    g=pavements.street_layout(b)
    b.outside=fronts.furnish(g)
    return g


def crown(m,b,town):
    """The roof of a low street, with a deep continuous head over the bays."""
    body=b.plate
    plate(m,body,CLEAR,PITCH,m.weathered,m.graphite,m.tire,True)
    lip=clean(body.difference(contour(body,-.22)))
    plate(m,lip,PITCH-.01,PITCH+.23,m.slate,m.tire)
    bands(m,body,PITCH+.015,[(.23,None),(.54,m.slate),(.692,GRATE),(.765,m.steel)])
    for i,(a,n) in enumerate(edges(body)):
        deck.edge(at(m,a,PITCH),n,False,i)


def structure(m,block):
    t=block.town
    site=block.district.site
    apron_overlays.cast(m.moved(z=-LIFT,yaw=-site.axis.angle),block.district.parcel.repairs,
                         (site.axis.x,site.axis.y,site.z))
    if t.footings:spines.core(m,t,0)
    for b in block.wings:
        if not b.flights:crown(m,b,t)


def parts(b):
    yield 'base',0,b.street.cast
    if b.outside is not None:
        yield 'grade',0,lambda m:surfacing.grid(m,b.outside)
        if b.outside.banks or b.outside.shelters:
            yield 'yard',0,lambda m:gardens.build(m,b.outside)
    if b.wings or b.district.parcel.restored:
        yield 'body',0,lambda m:structure(m,b)
    if b.town.stairs:
        yield 'walk',1,lambda m:deck.deck(m,b.town,1)


def export_parts(block,folder,study=False):
    folder.mkdir(parents=True,exist_ok=True)
    for k,j,draw in parts(block):
        m=studio()
        draw(m)
        yield export(m,block.prefix+k,folder,study=study)


def shared(blocks):
    done=set()
    verge_kit={'ub49_'+k:f for k,f in verge.fittings()}
    for b in blocks:
        if b.outside:
            for name,axis,footprint in b.outside.seats:
                if name in done:continue
                done.add(name)
                yield name,verge_kit[name]
        for shell,name,method,_ in casings.halls(b.district):
            if name in done:continue
            done.add(name)
            yield name,method
        for shell,mood,name in casings.installed(b):
            if name in done:continue
            done.add(name)
            yield name,lambda m,key=shell.key,q=mood:fascia.build(m,key,q)


def fittings(b):
    t=b.town
    for k,j,_ in parts(b):
        yield Let(b.prefix+k,Axis(0.,0.,0.),j,'structure','street')
    yield from t.homes
    for i,f in enumerate(t.stairs):
        yield Let('ub49_stair',f.axis,f.lower,'stairs','flight'+str(i))
    yield from t.attachments


def poses(block):
    t=block.district.site
    if block.outside:
        for key,a,z in gardens.poses(block.outside):
            yield [key,[round(float(v),5) for v in (*t.xyz(a.x,a.y,LIFT+z),(t.axis.angle+a.angle+180)%360-180)]]
    for shell,name,_,_ in casings.halls(block.district):
        yield [name,list(shell.pose)]
    for shell,_,name in casings.installed(block):
        yield [name,list(shell.pose)]
    for let in fittings(block):
        x,y,z,yaw=let.pose()
        yield [let.key,[round(float(v),5) for v in (*t.xyz(x,y,z+LIFT),(t.axis.angle+yaw+180)%360-180)]]

