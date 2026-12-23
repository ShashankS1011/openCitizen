"""Connect the occupied street walls to one public floor.

Survey a street a second time after leasing the rooms. The doors, service
fittings, stair mouths and both ends of any through passage are now known.
The pavement and the landscape are consequences of these routes.
"""
from __future__ import annotations

from copy import copy
from dataclasses import dataclass
from functools import cached_property
from math import ceil,dist
from collections import defaultdict

import numpy as np
import shapely as s

from ..urban_blocks.circulation import Streets
from ..urban_blocks.plans import clean,contour,edges,union,PITCH,Axis
from .promenade import Pathways,join,parts,containing,Lane,Street,offset
from .alleys import Alley


def navigate(block,extra=None):
    d=block.district
    t=d.site
    # 'main' is *already* an erosion of the real surveyed pedestrian
    # floor. Restore that offset before intersecting with new construction.
    floor=offset(t.main,.573,6)
    return Streets(block.town,floor,[p.seed for p in t.entries_used.values()],extra=extra)


@dataclass
class Ground:
    block:object
    principal:object
    street:Street
    open:object
    fronts:object
    clear:object

    @property
    def d(self):return self.block.district

    @cached_property
    def work(self):
        # Include stair entry courses and the full approach outside the
        # shell. Do not bury the first tread under a decorative kerb.
        return union([self.street.walk,self.d.frontage,self.fronts,*(
            s.LineString([*(p[:2]for p in gate.course),gate.seed]).buffer(
                gate.width*.54,quad_segs=4) for gate in self.d.site.entries_used.values())])

    @cached_property
    def estate(self):
        # Address all accessible public ground. The surface here includes
        # quiet strips under old overhangs which cannot support a building.
        return clean(self.open.intersection(self.d.site.ground))

    @cached_property
    def high(self):
        return union([b.plate for b in self.block.wings])

    @cached_property
    def street_wall(self):
        return union(b.footprint for b in self.block.wings)

    def vacant(self,head=3.95,pad=.45,shade=True):
        air=self.d.site.space(head)
        if not shade:air=air.difference(self.high)
        void=self.clear.union(offset(self.work,pad,4))
        return clean(air.intersection(self.estate).difference(void))


def furniture(town):
    for level,g in town.ties:
        if level==0:yield g
    for q in town.attachments:
        if not q.level and q.role=='machine':
            yield q.axis.box(-1.06,-.57,1.06,.09)


def vestibules(town):
    for q,width,depth,entry in town.fronts:
        yield q.axis.box(-width*.5,-1.94,width*.5,.09)
    for flying in town.stairs:
        yield flying.axis.box(-2.78,-1.73,.38,1.73)
    for j,axis,depth,width,name in town.entries:
        yield axis.box(-width*.5,-depth*.5-1.64,width*.5,depth*.5+1.64)


def assignments(b):
    # A cut inside a building is not connected until both ends meet the
    # public floor. Treat them like the mouths of a covered passage.
    for lane in b.district.lanes.links:
        if isinstance(lane,Alley):
            yield lane.source,lane.path[0]
            yield lane.finish,lane.path[-1]
    for j,(level,point,asset,name)in enumerate(b.town.ports):
        if level==0:yield 'shop'+str(j),point
    for i,f in enumerate(b.town.stairs):
        if not f.lower:yield 'stair'+str(i),f.axis.xy(-1.11,0.)
    for i,(_,a,n,w,label) in enumerate(b.town.entries):
        for side in (-1,1):
            yield 'arcade'+str(i)+'_'+str(side),a.xy(0.,side*(n*.5+1.24))


def _frontage(b, expected):
    """Check access from the street after placing the shop equipment."""
    nav=navigate(b)
    if not nav.entrances or nav.issues or nav.orphans:return None
    node=nav.entrances[0].node
    if node is None or any(q.node!=node for q in nav.entrances):return None
    floor=nav.regions[node]
    return floor if all(floor.covers(s.Point(p)) for p in expected.values()) else None


def _fit_equipment(b, expected):
    """Place carts and wall units only where the occupied street still works.

    A unit can fit at its own shop and sever a narrow route to an entire
    upstairs gallery. Keep every destination fixed. Admit the fittings in
    groups, subdividing only a group that breaks the public connections.
    Rejected alternatives never change the actual town or its reservations.
    """
    town=b.town
    # merchants.mounts adds the occupied shape and its visible cart in the
    # same order. Always fit both together, and keep the original pose order.
    carts=[i for i,q in enumerate(town.attachments) if q.role=='merchant']
    ties={i:j for j,i in enumerate(carts)}
    if len(ties)!=len(town.ties) or any(town.ties[j][0]!=town.attachments[i].level
                                       for i,j in ties.items()):
        raise ValueError(('unpaired merchant fixtures', b.id))
    # Preserve the shop's activity ahead of optional mechanical trim.
    choices=[i for i in carts if not town.attachments[i].level]
    choices.extend(i for i,q in enumerate(town.attachments) if q.role=='machine' and not q.level)
    if not choices:return None
    trial=copy(b)
    trial.town=copy(town)
    def layout(omit):
        held={ties[i] for i in omit if i in ties}
        trial.town.ties=[g for j,g in enumerate(town.ties) if j not in held]
        trial.town.attachments=[q for i,q in enumerate(town.attachments) if i not in omit]
        return _frontage(trial,expected)

    omit=set(choices)
    if layout(omit) is None:return None
    def admit(group):
        if layout(omit.difference(group)) is not None:
            omit.difference_update(group)
        elif len(group)>1:
            mid=len(group)//2
            admit(group[:mid])
            admit(group[mid:])
    admit(choices)
    floor=layout(omit)
    if floor is not None:
        town.ties=trial.town.ties
        town.attachments=trial.town.attachments
    return floor


def street_layout(b):
    d=b.district
    t=d.site
    town=b.town
    # Use the actual wall envelope at a shop threshold. The walk graph
    # here is outdoors. A private counter can never become a short cut.
    blocks=union([*(v.footprint for v in b.wings),*(f.site for f in town.stairs)])
    fixed=union(furniture(town))
    approach=t.main.difference(blocks.buffer(.84,quad_segs=5))
    if not fixed.is_empty:approach=approach.difference(fixed.buffer(.608,quad_segs=4))
    p=containing(approach,d.heart.coords[0])
    expected=dict(assignments(b))
    missing={k:v for k,v in expected.items() if not p.covers(s.Point(v))}
    if missing:
        # Clip exact dynamic obstacles before declaring a route unreachable.
        p=_frontage(b,expected)
        if p is None:
            p=_fit_equipment(b,expected)
            if p is None:raise ValueError(('disconnected frontage',b.id,missing))
            fixed=union(furniture(town))
    around=clean(union((blocks,fixed)))
    open=clean(t.ground.difference(around))
    goals={k:v for k,v in d.lanes.goals.items()if p.covers(s.Point(v))}
    links=list(d.lanes.links)
    portals=set()
    for i,(_,a,n,w,label) in enumerate(town.entries):
        ends=['arcade'+str(i)+'_'+str(q)for q in (-1,1)]
        portals.update(ends)
        links.append(Lane(*ends,tuple(expected[k]for k in ends),w,'passage'))
    # Make a pavement shared by each run of doors. A short detour can
    # join the preceding shop or public stair instead of fanning out
    # another dozen direct radial paths to the same main street.
    if expected:
        public=list(goals)
        if not public:raise ValueError(('no public walk',b.id))
        goals.update(expected)
        graph=Pathways(p,goals)
        arrivals={k:graph.lines(k)[0]for k in sorted(expected)}
        remaining=set(expected)
        while remaining:
            _,a,h=min((arrivals[k][graph.idx[c]],k,c) for k in sorted(remaining)for c in public)
            route=graph.route(a,h)
            remaining.remove(a)
            public.append(a)
            if dist(goals[a],goals[h])<.026:continue
            tag='return' if a.startswith(('stair','arcade','bend'))else 'shop'
            width=3.33 if tag=='return' else 2.76
            links.append(Lane(a,h,route,width,tag))
    clear=union((around.buffer(.77,quad_segs=3),t.keep_clear))
    labels=Street(p,goals,links,d.lanes.gates,d.lanes.doors)
    inside=clean(join(q.pavement for q in links if q.kind=='avenue').intersection(open))
    return Ground(b,inside,labels,open,union(vestibules(town)),clear)

