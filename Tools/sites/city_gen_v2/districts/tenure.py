"""Fit real rooms into the walls that bound an ordinary city street.

The public approach, room and service core all use the same wall datum.
A shop can occupy either side of a covered way. It cannot replace a stair,
take the corner of an earlier room or open onto an inaccessible strip.
"""
from __future__ import annotations

from collections import Counter,defaultdict
from dataclasses import dataclass
from math import ceil,floor

import shapely as s

from ..urban_blocks.plans import Project,Face,Let,Axis,edges,CLEAR,RUN,clean,union
from ..urban_blocks.sections import UNITS,TENANTS,finish
from ..urban_blocks.interiors import arcade_posts
from .promenade import containing
from .section import section
from . import shop_streets
from ..trades.merchants import Leases


@dataclass(frozen=True)
class Front:
    index:int
    axis:Axis
    length:float
    solid:object
    label:str


@dataclass(frozen=True)
class Unit:
    key:str
    width:float
    depth:float
    entry:float | None
    opening:float


def units():
    for prefix,library in (('tn50_',TENANTS),('nl41_',UNITS)):
        for k,(w,d,e,op,_) in library.items():
            if k!='dispatch':
                yield Unit(prefix+k,w,d,e,op)


UNITS_BY_SIZE=defaultdict(list)
for unit in units():
    UNITS_BY_SIZE[unit.width,unit.depth].append(unit)


def floorplan(d,buildings):
    t=d.site
    town=Project(t.bid,t.axis,t.z,'street',t.climate.trade)
    town.site=clean(t.ground)
    town.extend(0,town.site)
    for b in buildings:
        if b.flights:
            town.extend(1,b.plate)
        for p in b.passages:
            town.entries.append((0,p.axis,p.length,p.width,b.label))
        for f in b.flights:
            a=f.stair.axis
            town.stair(a.x,a.y,a.angle)
    return town


def walls(buildings):
    n=0
    for b in buildings:
        for a,length in edges(b.footprint):
            yield Front(n,a,length,b.footprint,b.label)
            n+=1


def shoulder(d,buildings):
    body=union([*(v.footprint for v in buildings),
                *(f.stair.site for b in buildings for f in b.flights)])
    clear=d.site.main.difference(body.buffer(.93,quad_segs=4))
    return containing(clear,d.heart.coords[0])


def score_front(d,face,visible):
    if face.length<4.18:return -1.
    h=face.length*.5-.21
    ledge=face.axis.line(-h,-1.51,h,-1.51)
    span=visible.intersection(ledge)
    if span.length<1.84:return -1.
    walk=span.distance(d.frontage)
    # Two real, facing walls create a secondary lane. Give that street
    # the same access to tenancies as the one crossing the square.
    if not d.parcel.keep.is_empty:
        opposing=span.buffer(3.86,quad_segs=3).intersection(d.parcel.keep.boundary)
        if opposing.length>min(face.length*.54,4.8):walk=min(walk,1.64)
    focal=span.distance(d.hub)
    return (2.6/(1.+.32*walk)+.87/(1.+.08*focal)+
            .28*min(1.,span.length/18.)+.33*span.length/face.length)


def preference(unit,town,d,used):
    key=unit.key[5:]
    q=d.site.climate
    places=town.style
    weight=0.
    if key in ('broth','dye','apothecary','oven','ice','tap'):
        weight+=.95 if places in ('kitchen','after','bazaar','pier','quay') else .26
    if key in ('overhaul','splice','cast','valve','lung'):
        weight+=q.industry*1.45
    if key in ('garden','optic','apothecary','iris'):
        weight+=q.wealth*1.12
    if key in ('dive','chandler','chart'):
        weight+=.87 if places in ('tackle','pier','quay') else .05
    return weight-1.42*used[unit.key]+.56*town.seed_at('merchants',unit.key)


def rent(d,town,buildings):
    """Let a continuous run of shops, then close the solid space behind them."""
    exposed=[]
    keep=shoulder(d,buildings)
    s.prepare(keep)
    avoid=union(f.stair.axis.box(-2.19,-1.48,.12,1.48)
                for b in buildings for f in b.flights)
    bare=list(walls(buildings))
    selections=defaultdict(list)
    cuts=defaultdict(list)
    use=Counter()
    leases=Leases(d.site)
    posts=union(arcade_posts(town,0))
    for wall in bare:s.prepare(wall.solid)

    facing=set()
    if d.key in shop_streets.SHARES:
        occupied=union([d.parcel.keep,*(b.footprint for b in buildings)])
        street=union([d.lanes.walk,*(p.core for b in buildings for p in b.passages)]).buffer(.9,quad_segs=3)
        s.prepare(occupied)
        s.prepare(street)
        facing={w.index for w in bare if shop_streets.facing(w.axis,w.length,occupied,street)}

    def lease(wall,priority):
        # Keep the party walls on the common beam grid even when a row ends
        # at a diagonal return. A room's entire depth must be buildable.
        n=wall.index
        count=floor((wall.length-.14)/2.)
        if count<2 or priority<0:return
        offset=-count
        service=.19+.39*d.site.climate.industry
        active=min(.94,.31+.19*priority*d.form.reach)
        busy=priority>2.55
        # Leave occasional long panels for a planted bench, cargo or a bay
        # of equipment. Choose these at the street level, before dressing.
        fill=.23+.18*priority
        if n not in facing and (town.seed_at(n,'occupancy')>fill or (priority<1.1 and d.key=='park')):return
        if not busy and count>=7 and town.seed_at(n,'porch')<.69:
            if town.seed_at(n,'return')>.5:offset+=4
            else:count-=2
        cursor=offset
        while cursor+4<=count:
            ticket=town.seed_at('use',n,cursor)
            entered=active>ticket
            wide=town.seed_at('span',n,cursor)
            sizes=sorted(UNITS_BY_SIZE,key=lambda v:(
                (v[1]>=3)!=entered,abs(v[0]-(8 if wide<.24 else 4 if wide>.58 else 6)),
                town.seed_at(n,cursor,*v)))
            found=False
            for width,depth in sizes:
                if cursor+width>count:continue
                if depth<3 and entered and not busy and ticket>service:continue
                x=cursor+width/2.
                a=wall.axis.subframe(x,.252)
                h=width*.5
                inside=a.box(-h-.005,-.244,h+.005,depth+.078)
                if not wall.solid.covers(inside):continue
                # Allow a steel expansion joint behind party walls. On a
                # skew frontage the two wall planes have independent
                # millimetre snaps, as does the service wall behind them.
                remove=a.box(-h,-.37,h,depth+.003)
                if any(remove.intersection(cut).area>.001 for cut in cuts[wall.label]):continue
                court=a.line(-h+.66,-1.52,h-.66,-1.52)
                if not keep.covers(court):continue
                clear=a.box(-h,-.64,h,-.12)
                if not avoid.is_empty and avoid.intersects(clear):continue
                if any(clear.intersection(c).area>.003 for c in cuts[wall.label]):continue
                options=UNITS_BY_SIZE[width,depth]
                if not posts.is_empty and posts.distance(clear)<.58:
                    # Tenants of equal width can have the hatch on opposite
                    # sides. Leave the full public clearance all the way
                    # from the approach through the chosen opening.
                    options=[q for q in options if q.entry is None or
                             posts.distance(a.line(q.entry,-1.4,q.entry,.12))>.58]
                    if not options:continue
                best=max(options,key=lambda u:preference(u,town,d,use)+
                         1.64*town.seed_at(n,cursor,u.key))
                # Keep the physical lease hand and depth. The compact
                # workshop kit changes only the occupant of that envelope.
                item=Let(leases.choose(best.key,a),a,0,'booth',wall.label)
                town.occupy(item,a.box(-h+.002,-.18,h-.002,depth),CLEAR)
                town.fronts.append((item,width,depth,best.entry))
                if best.entry is not None:
                    town.ports.append((0,a.xy(best.entry,-1.35),item.key,wall.label))
                use[best.key]+=1
                selections[n].append((cursor,cursor+width))
                cuts[wall.label].append(remove)
                cursor+=width
                found=True
                break
            if not found:cursor+=2
    # Busy edges get first use of the corner shared with a quieter side.
    def order(w):
        value=score_front(d,w,keep)
        if value>=0. and w.index in facing:
            value+=1.23
        return -value,w.index
    for value,index in sorted(map(order,bare)):
        lease(bare[index],-value)
    for wall in bare:
        cursor=-wall.length*.5
        def panel(a,b):
            if b-a>.166:
                exposed.append((wall.axis.subframe((a+b)*.5,0.),b-a))
        groups=[]
        for left,right in selections[wall.index]:
            if groups and groups[-1][1]==left:groups[-1]=(groups[-1][0],right)
            else:groups.append((left,right))
        for x,y in groups:
            panel(cursor,x)
            axis=wall.axis.subframe((x+y)*.5,0.)
            town.walls.append(Face(axis,y-x,0,wall.label,'arcade'))
            cursor=y
        panel(cursor,wall.length*.5)
    for b in buildings:
        town.footings[0].append(clean(b.footprint.difference(union(cuts[b.label]))))
    town.exposed[0]=exposed
    return finish(town)


def ground_floor(d,buildings=None):
    if buildings is None:buildings=section(d)
    return rent(d,floorplan(d,buildings),buildings)

