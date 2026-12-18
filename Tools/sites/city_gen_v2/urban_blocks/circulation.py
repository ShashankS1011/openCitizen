"""Street-level and raised public circulation on actual floor polygons.

A two-dimensional flood through the terrace alone is not sufficient. Nodes
are connected components on *one storey*. The only vertical edges between
these nodes are physical stairs with landings on both sides. A private room
or a single elevator never counts as an escape route for the public realm.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from math import hypot

import numpy as np
import shapely as s

from .interiors import carving, rooms, trim
from .plans import RUN, PITCH, STAIR, union, contour, clean


@dataclass
class Landing:
    level:int
    point:tuple
    node:tuple | None
    label:str


def public(town,j,ground,extra=(),radius=.57,ring=None,rail=.184):
    floor=town.floor(j)
    # Include both sides of the plate boundary, the stairs, service cores,
    # independent bearing columns and every real building.
    sheet=ground if j==0 else floor.plate
    more=[]
    if j and ring is not None and j==1:
        sheet=union([sheet,ring])
    if j:
        more.append(floor.edge.buffer(rail,quad_segs=5))
    for stair in town.stairs:
        if stair.lower==j:
            more.append(stair.axis.box(-.12,-stair.width*.5,RUN+.05,stair.width*.5))
    for q in town.pillars:
        if q[3]==j:
            x,y,r=q[:3]
            more.append(s.Point(x,y).buffer(r))
    more.extend(extra)
    # Shared arcade endpoints join exactly at the party wall. Shop aisles
    # end inside the same volume. Only this measured clearance is public.
    interior=clean(floor.solids.difference(carving(town,j)))
    core=union([interior,*trim(town,j),*more])
    return s.set_precision(sheet,0.).difference(s.set_precision(core,0.)).buffer(-radius,quad_segs=5)


class Streets:
    def __init__(self,town,ground,entries,radius=.57,*,ring=None,extra=None):
        if not 0.<radius<2.:
            raise ValueError('Specify a positive walking radius in metres')
        self.town=town
        self.radius=radius
        self.regions={}
        self.trees={}
        self.issues=[]
        self.entrances=[]
        self.landings=[]
        self.destinations=[]
        self.links=defaultdict(list)
        self.flights={}
        self.extra=extra or {}
        for deck in range(max(town.plates)+1):
            surface=public(town,deck,ground,self.extra.get(deck,()),radius,ring=ring)
            areas=s.get_parts(surface)
            self.trees[deck]=s.STRtree(areas)
            for k,piece in enumerate(areas):
                s.prepare(piece)
                self.regions[deck,k]=piece
        for i,point in enumerate(entries):
            self.entrances.append(self.identify(0,point,'street%d'%i))
        for i,f in enumerate(town.stairs):
            a=self.identify(f.lower,f.axis.xy(-1.11,0),'stair%d down'%i)
            b=self.identify(f.lower+1,f.axis.xy(RUN+1.11,0),'stair%d up'%i)
            self.landings.extend([a,b])
            self.flights[i]=(a,b)
            if a.node is not None and b.node is not None:
                self.links[a.node].append((i,b.node))
                self.links[b.node].append((i,a.node))
        self.through = {}
        for k, (name, points) in enumerate(town.through):
            ends = []
            for endpoint in (points[0], points[-1]):
                deck = round(endpoint[2]/PITCH)
                if abs(endpoint[2]-deck*PITCH) > .001:
                    raise ValueError('Through route misses exterior landing '+name)
                gate = self.identify(deck, tuple(endpoint[:2]), name+' door '+str(len(ends)))
                self.landings.append(gate)
                ends.append(gate)
            a,b = ends
            i = len(town.stairs) + k
            self.through[i] = points
            if a.node is not None and b.node is not None:
                self.links[a.node].append((i,b.node))
                self.links[b.node].append((i,a.node))
        self.active=self.visit()
        for j,p,key,name in town.ports:
            self.destinations.append(self.identify(j,p,name+' '+key))
        self.counters=[]
        for j in range(max(town.plates)+1):
            for item,role,width,path in rooms(town,j):
                if role in ('passage','arcade'):
                    continue
                p=s.LineString(path).interpolate(-.68)
                self.counters.append(self.identify(j,(p.x,p.y),item.plot+' '+item.key+' '+role))
        for landing in (*self.landings,*self.destinations,*self.counters):
            if landing.node not in self.active:
                self.issues.append(('inaccessible',landing.level,landing.label,
                                    tuple(round(t,2) for t in landing.point),landing.node))
        for i,landing in enumerate(self.entrances):
            if not landing.node:
                self.issues.append(('entrance',i,landing.point))
        lives={q.node for q in self.landings+self.destinations+self.counters if q.node}
        self.orphans=[(n,round(p.area,2))for n,p in self.regions.items() if
                      n[0] and p.area>2. and n not in self.active]
        self.cuts=[i for i in (*self.flights,*self.through) if lives.difference(self.visit(i))]
        for i in self.cuts:
            self.issues.append(('single stair',i))
        self.alternates=max(len(self.flights)+1-len({p.node for p in self.landings}),0)

    def visit(self,skip=-1):
        active={v.node for v in self.entrances if v.node}
        queue=list(active)
        while queue:
            for i,j in self.links[queue.pop()]:
                if j not in active and i!=skip:
                    active.add(j)
                    queue.append(j)
        return active

    def identify(self,j,p,what):
        found=self.trees[j].query(s.Point(*p),predicate='intersects')
        return Landing(j,p,(j,int(found[0])) if found.size else None,what)


def corona_plate(x,y):
    """Nominal usable surface with a 19cm reserve against both rails."""
    centre=s.Point(x,y)
    ring=centre.buffer(8.5,quad_segs=48)&s.box(x-8.26,y-8.26,x+8.26,y+8.26)
    return clean(ring.difference(centre.buffer(5.46,quad_segs=48)))
