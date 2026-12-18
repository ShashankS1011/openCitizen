"""City buildings as occupied volumes, open floors and vertical circulation.

A level describes the *whole* building plate, including holes over streets and
light courts. Shop and tower foundations are set inside it. A pedestrian may
stand at the same map location in an arcade, a gallery above it or a roof.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cached_property
import math

import numpy as np
import shapely as s

from ..quarters.plan import Axis
from ..quarters.wards import unit

PITCH = 5.24
BEAM = .92
CLEAR = round(PITCH - BEAM, 3)
WALK = 2.86
RUN = 11.20
RISE = 32
TREAD = .30
STAIR = 3.04


def clean(shape):
    return s.set_precision(s.simplify(shape,.0003,preserve_topology=True),.001)


def union(shapes):
    return clean(s.union_all(list(shapes),grid_size=.001))


def contour(shape, distance):
    return clean(s.set_precision(shape,0.).buffer(distance,join_style='mitre',mitre_limit=1.42))


def rect(x,y,u,v):
    if u <= x or v <= y:
        raise ValueError((x,y,u,v))
    return s.box(x,y,u,v)


def middle(x,y,w,d,angle):
    """Survey corner is the bottom left in the world, irrespective of local yaw."""
    return Axis(x+(d if angle%180 else w)/2,y+(w if angle%180 else d)/2,angle)


def edges(shape):
    """Face a run so the occupied interior is on +Y."""
    # Overlay algorithms may choose another vertex as the start of a ring
    # on different platforms. Wall bay numbers drive placement, so impose
    # a stable start point and polygon order before assigning a facing.
    for p in s.get_parts(s.orient_polygons(s.normalize(shape))):
        if p.geom_type!='Polygon' or p.is_empty:
            continue
        for ring in (p.exterior,*p.interiors):
            pts=ring.coords
            for (x,y),(u,v) in zip(pts,pts[1:]):
                length=math.hypot(u-x,v-y)
                if length>.001:
                    yield Axis((x+u)*.5,(y+v)*.5,math.degrees(math.atan2(v-y,u-x))),length


@dataclass(frozen=True)
class Let:
    key: str
    axis: Axis
    level: int
    role: str
    plot: str

    def pose(self):
        return self.axis.x,self.axis.y,round(self.level*PITCH,4),self.axis.angle


@dataclass(frozen=True)
class Face:
    axis: Axis
    length: float
    level: int
    plot: str
    purpose: str


@dataclass(frozen=True)
class Stair:
    axis: Axis
    lower: int
    width: float=STAIR

    @property
    def cut(self):
        # Lateral return plates and the three-stringer top shoe close this cut.
        return self.axis.box(-.24,-self.width/2, RUN,self.width/2)

    @property
    def site(self):
        return self.axis.box(0,-self.width/2,RUN,self.width/2)

    def landing(self, above):
        a=RUN if above else 0.
        return self.axis.box(a,-self.width*.40,a+(1 if above else -1)*1.86,self.width*.40)

    def centres(self):
        x=TREAD*RISE*.5
        return [(-1.04,0.),(0.,0.),(x,PITCH*.5),(RUN-x,PITCH*.5),
                (RUN,PITCH),(RUN+1.04,PITCH)]


@dataclass
class Floor:
    level:int
    plate:object
    solids:object
    edge:object
    openings:object
    stairs:object


class Project:
    def __init__(self,bid,basis,ground,seed,style):
        self.bid=bid
        self.basis=basis
        self.ground=ground
        self.seed=seed
        self.style=style
        self.plates=defaultdict(list)
        self.site=None
        self.holes=defaultdict(list)
        self.caps=defaultdict(list)
        self.footings=defaultdict(list)
        self.openings=defaultdict(list)
        self.occupied=defaultdict(list)
        self.walls=[]
        self.ties=[]
        self.homes=[]
        self.stairs=[]
        # Internal through-routes are polylines from one exterior sill
        # to the next, sometimes on a different storey.
        self.through=[]
        self.rooms=[]
        self.pillars=[]
        self.entries=[]
        self.landmarks=[]
        self.ports=[]
        self.attachments=[]
        self.names=set()
        self.wings=[]
        # An irregular street wall may turn between rooms or follow the
        # perimeter of an existing court. Use its exact runs when supplied.
        self.exposed={}
        self.bridges=[]
        self.fronts=[]
        self.meters=Counter()

    def seed_at(self,*path):
        return unit(self.bid,self.seed,*path)

    def build(self,name,mass,level,height):
        self.occupied[level].append((name,clean(mass),height))
        self.meters['rooms']+=1

    def stair(self,x,y,angle,level=0):
        f=Stair(Axis(x,y,angle),level)
        self.stairs.append(f)
        self.holes[level+1].append(f.cut)
        self.openings[level+1].append(f.axis.box(RUN-.075,-STAIR*.5+.003,RUN+.075,STAIR*.5-.003))
        self.plates[level+1].append(f.axis.box(RUN-1.,-STAIR*.5,RUN+2.5,STAIR*.5))

    def extend(self,deck,*boxes):
        self.plates[deck].extend(rect(*b) if isinstance(b,tuple) else b for b in boxes)

    def bridge(self,deck,a,b,width=4.):
        x,y=a
        u,v=b
        p=Axis(x,y,math.degrees(math.atan2(v-y,u-x)))
        length=math.dist(a,b)
        floor=p.box(0.,-width*.5,length,width*.5)
        self.plates[deck].append(floor)
        self.bridges.append((p,length,width,deck))

    def overlook(self,level,geom,margin):
        self.plates[level].append(contour(geom,margin))

    def occupy(self,let,footprint,height):
        self.homes.append(let)
        self.build(let.key,footprint,let.level,height)

    def shafts(self,deck):
        # Vertical returns above a tower's entrance level are continuous
        # occupied volume, including the outer skin of the furnace.
        body=union(g for j in range(deck) for _,g,h in self.occupied[j]
                   if j*PITCH+h>deck*PITCH-BEAM+.001)
        return clean(body.difference(union(self.caps[deck]))) if self.caps[deck] else body

    def floor(self,deck):
        cover=union([*self.plates[deck],*self.caps[deck]])
        holes=union(self.holes[deck])
        plate=clean(cover.difference(holes))
        solids=union([self.shafts(deck),*(g for _,g,h in self.occupied[deck])])
        openings=union(self.openings[deck])
        nosings=union([f.site for f in self.stairs if f.lower==deck])
        guard=clean(plate.boundary.difference(openings)) if not plate.is_empty else s.LineString()
        return Floor(deck,plate,solids,guard,openings,nosings)

    def validate(self):
        issues=[]
        for j in range(max(self.plates)+1):
            floor=self.floor(j)
            rows=self.occupied[j]
            # A theatre or other tenant may furnish its own structural roof.
            # Require exact bearing and continuity before giving it a street.
            if self.caps[j]:
                cap=union(self.caps[j])
                support=union(g for k in range(j) for _,g,h in self.occupied[k]
                              if abs(h-(j-k)*PITCH)<.001)
                if (cap-support).area>.002 or (cap-floor.plate).area>.002:
                    issues.append(('unbacked roof',j))
            if j and (overlap:=self.shafts(j).intersection(floor.plate)).area>.005:
                issues.append(('floor cuts vertical shaft',j,round(overlap.area,3),overlap.bounds))
            if not rows:
                continue
            areas=np.array([r[1] for r in rows])
            tree=s.STRtree(areas)
            left,right=tree.query(areas,predicate='intersects')
            for i,k in zip(left,right):
                if i<k and (areas[i]&areas[k]).area>.003:
                    issues.append(('volumes overlap',j,rows[i][0],rows[k][0],round((areas[i]&areas[k]).area,3)))
            for name,g,h in rows:
                if j and (g-floor.plate).area>.005:
                    issues.append(('no foundation',j,name,(g-floor.plate).bounds))
                for level in range(j+1,min(max(self.plates),j+math.ceil((h+BEAM-.001)/PITCH)-1)+1):
                    overlap=g.intersection(self.floor(level).plate)
                    if self.caps[level] and abs(h-(level-j)*PITCH)<.001:
                        overlap=overlap.difference(union(self.caps[level]))
                    if overlap.area>.005:
                        issues.append(('headroom',j,level,name,round(overlap.area,2)))
            if j:
                for item in self.stairs:
                    if item.lower+1==j:
                        if (item.landing(True)-floor.plate).area>.001:
                            issues.append(('arrival',j,item.axis))
        for item in self.stairs:
            for j in (item.lower,item.lower+1):
                floor=self.floor(j)
                if j and j==item.lower and (item.site-floor.plate).area>.002:
                    issues.append(('first floor stair support',item))
                if (item.site.intersection(self.shafts(j))).area>.01:
                    issues.append(('stair in vertical shaft',j,item.axis))
                for name,g,h in self.occupied[j]:
                    if (g & item.site).area>.001 or item.landing(j!=item.lower).intersects(g):
                        issues.append(('stair obstructed',item.axis,j,name))
        return issues
