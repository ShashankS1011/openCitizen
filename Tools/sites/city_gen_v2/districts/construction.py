"""Cast a continuous city block from the street up to its occupied roofs."""
from __future__ import annotations

from dataclasses import dataclass, replace
from math import ceil, hypot

import shapely as s

from . import alleys, islands, quaysides, return_walls, roofscape, rooftops, tidelocks
from ..urban_blocks import deck,spines,stalls,merchants
from ..quarters import apron_overlays
from ..urban_blocks.fabrication import at,plate,bands,inlay,CONCRETE,GRATE
from ..urban_blocks.plans import PITCH,CLEAR,Axis,Let,clean,union,edges,contour
from ..urban_blocks.kit import export,studio
from .tenure import ground_floor
from .massing import skyline
from .section import section
from .formation import Formation,LIFT
from . import casings,courtyard,fascia,verge,gardens,fronts,pavements,surfacing,rainwater
from . import squares, pavilions, rigging, pendants, streetscape, public_art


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
    d,wings=alleys.open_corners(d,islands.sweep(d))
    bs=section(d,wings)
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
    b.outside.stands=squares.arrange(g)
    from . import workyards
    b.outside=workyards.plan(b.outside)
    if "civic" in d.brief:
        b.outside.stands = public_art.assign(b.outside.stands, d.brief["civic"])
    b.outside=replace(b.outside,details=streetscape.plan(b.outside))
    b.outside.margins=list(rainwater.fit(b.outside))
    b.outside.equipment=list(courtyard.install(b.outside))
    from .pockets import fit
    b.outside=fit(b.outside)
    b.outside.spans=rigging.plan(b.outside)
    from . import square_edges
    b.outside=square_edges.fit(b.outside)
    return g


def crown(m,b,town,fit=None):
    """The roof of a low street, with a deep continuous head over the bays."""
    body=b.plate
    plate(m,body,CLEAR,PITCH,m.weathered,m.graphite,m.tire,True)
    lip=clean(body.difference(contour(body,-.22)))
    plate(m,lip,PITCH-.01,PITCH+.23,m.slate,m.tire)
    bands(m,body,PITCH+.015,[(.23,None),(.54,m.slate),(.692,GRATE),(.765,m.steel)])
    for i,(a,n) in enumerate(edges(body)):
        p=at(m,a,PITCH)
        if fit:
            inset=fit(a,n*.5,.223,PITCH-.883,PITCH-.016)
            if inset:
                p=p.moved(y=inset)
        deck.edge(p,n,False,i)


def structure(m,block,entries,spans):
    t=block.town
    site=block.district.site
    apron_overlays.cast(m.moved(z=-LIFT,yaw=-site.axis.angle),block.district.parcel.repairs,
                         (site.axis.x,site.axis.y,site.z))
    fit=None
    if block.district.parcel.sources:
        from .bridges import reservation
        fit=reservation.nose_clearance(site.axis,site.z+LIFT,
                                       reservation.index(block.district.parcel.sources))
    if t.footings:
        from . import passages, solarium_walk, winter_gardens
        shell, rooms = winter_gardens.open_rooms(t)
        shell, gallery = solarium_walk.open_room(shell)
        shell, passage = passages.open_shell(shell)
        spines.core(m,shell,0,entries=entries,wall=return_walls.Street(shell,site.district),fit=fit)
        winter_gardens.dress(m, shell, rooms)
        passages.dress(m, passage, site.district)
        if gallery:
            solarium_walk.dress(m, shell, gallery)
    for b in block.wings:
        if not b.flights:crown(m,b,t,fit)
    pendants.light(m,spans)
    if t.footings and block.outside:
        # Tenant lights are shades on the beams above, with no new light actors.
        from . import festoon
        festoon.dress(m,block.outside)


def body_sections(b):
    """Place distant light-bearing components in a frame centred on the emitter.

    Both the exporter and the runtime bound the fixture offset from its mesh
    origin. Keep remote cables, shades and arcade beams with their own light.
    """
    entries,spans=[],[]
    for i,entry in enumerate(b.town.entries):
        j,a,n,w,_=entry
        if j!=0 or hypot(a.x,a.y)<=136.:
            entries.append(entry)
            continue
        def arcade(m,length=n,gap=w,yaw=a.angle):
            spines.aisle(m,Axis(0.,0.,yaw),length,gap,0)
        yield 'aisle'+str(i),0,Axis(a.x,a.y,0.),arcade
    for i,span in enumerate(b.outside.spans if b.outside else ()):
        x,y,_=pendants.feed(span)[1](.5)
        if hypot(x,y)<=136.:
            spans.append(span)
            continue
        def lights(m,run=span,dx=x,dy=y):
            pendants.hang(m.moved(-dx,-dy),run)
        yield 'cord'+str(i),0,Axis(x,y,0.),lights
    if b.wings or b.district.parcel.restored or spans:
        yield 'body',0,Axis(0.,0.,0.),lambda m:structure(m,b,entries,spans)


def parts(b):
    from .door_steps import cast
    def base(m):
        b.street.cast(m)
        cast(m,getattr(b.district.parcel,'door_steps',()),LIFT)
    origin=Axis(0.,0.,0.)
    yield 'base',0,origin,base
    for index,(pivot,runs) in enumerate(quaysides.sections(b.district.parcel.quays)):
        key='quaywall'+(str(index) if index else '')
        def wall(m,o=pivot,sections=runs):
            tidelocks.build(m.moved(-o.x,-o.y,-LIFT),sections,b.id,b.district.site.district)
        yield key,0,pivot,wall
    if b.outside is not None:
        yield 'grade',0,origin,lambda m:surfacing.grid(m,b.outside)
        for name,anchor,draw in gardens.partition(b.outside):
            yield name,0,anchor,draw
        if gardens.shared_yard(b.outside):
            yield 'yard',0,origin,lambda m:gardens.build(m,b.outside)
    yield from body_sections(b)
    if b.town.stairs:
        yield 'walk',1,origin,lambda m:deck.deck(m,b.town,1)


def export_parts(block,folder,study=False):
    folder.mkdir(parents=True,exist_ok=True)
    for k,j,pivot,draw in parts(block):
        m=studio()
        draw(m)
        yield export(m,block.prefix+k,folder,study=study)


def shared(blocks):
    done=set()
    verge_kit={'ub49_'+k:f for k,f in verge.fittings()}
    for b in blocks:
        if b.outside:
            for machine in [*b.outside.cafes,*b.outside.machines]:
                if machine.key in done:continue
                done.add(machine.key)
                yield machine.key,machine.builder
            for piece in b.outside.details:
                if piece.key in done:continue
                done.add(piece.key)
                yield piece.key,piece.builder
            for stand in b.outside.stands:
                if stand.key in done:continue
                done.add(stand.key)
                yield stand.key,pavilions.MODELS[stand.key]
            for name,_,_ in b.outside.equipment:
                if name in done:continue
                done.add(name)
                yield name,courtyard.MODELS[name][0]
            for name,axis,footprint in b.outside.seats:
                if name in done:continue
                done.add(name)
                yield name,verge_kit[name]
        for shell,name,method,_ in casings.halls(b.district):
            if name in done:continue
            done.add(name)
            yield name,method
        for shell,mood,name,walls in casings.installed(b):
            if name in done:continue
            done.add(name)
            yield name,lambda m,faces=walls,q=mood:fascia.build(m,faces,q)
        for name,_,style,size in roofscape.installed(b):
            if name in done:continue
            done.add(name)
            yield name,lambda m,k=style,i=size:rooftops.build(m,k,i)


def fittings(b):
    t=b.town
    for k,j,pivot,_ in parts(b):
        yield Let(b.prefix+k,pivot,j,'structure','street')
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
    for shell,_,name,_ in casings.installed(block):
        yield [name,list(shell.pose)]
    for name,pose,_,_ in roofscape.installed(block):
        yield [name,[round(v,5) for v in pose]]
    for let in fittings(block):
        x,y,z,yaw=let.pose()
        yield [let.key,[round(float(v),5) for v in (*t.xyz(x,y,z+LIFT),(t.axis.angle+yaw+180)%360-180)]]

