"""A block's high street, the paths around an outdoor room and the doors they reach.

All widths in metres. The solid reservations are for the pedestrian capsule.
A broader strip marks paving and keeps seats and market stands out of the
approach. Its area is deliberately not used as a coverage score.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from math import dist

import numpy as np
import shapely as s
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

from ..urban_blocks.routes import branch,reduce_path


def offset(g, distance, segments=3):
    """Round a path on the parcel grid without leaving self-intersections."""
    try:
        buffered = g.buffer(distance, quad_segs=segments)
        if buffered.is_valid:
            return buffered
    except s.errors.GEOSException:
        # Touching arcs can cross by less than a grid cell, including the
        # elbows of the pedestrian right of way. Retry before snapping.
        pass
    arcs = s.set_precision(g, 0.).buffer(distance, quad_segs=segments)
    return s.set_precision(arcs, s.get_precision(g))


def parts(polys):
    return [a for a in s.get_parts(polys) if a.geom_type=='Polygon' and not a.is_empty]


def containing(shape,point):
    p=s.Point(point[:2])
    return next((a for a in parts(shape) if a.covers(p)),s.Polygon())


def near(shape,point):
    if shape.is_empty:raise ValueError('no floor')
    line=s.shortest_line(s.Point(point[:2]),shape)
    return line.coords[-1]


def mid(shape):
    return s.maximum_inscribed_circle(shape,tolerance=.04).coords[0]


def join(shapes):
    return s.union_all(list(shapes),grid_size=.001)


class Pathways:
    """Route on the actual load-bearing polygon and favour the wider turns."""
    def __init__(self,floor,goals):
        names=list(goals)
        self.floor=floor
        self.goal=goals
        self.safe=floor.buffer(-.9,quad_segs=4)
        self.inner=floor.buffer(-.14,quad_segs=4)
        for g in floor,self.inner,self.safe:s.prepare(g)
        _,cells,pts,index=next(branch([(0,floor)]))
        tree=s.STRtree(cells)
        loc=np.array([goals[v] for v in names],float)
        dest=s.points(loc)
        a,b=tree.query(dest,predicate='intersects')
        matches=np.bincount(a,minlength=len(names))
        if not matches.all():
            bad=[(names[i],loc[i].tolist()) for i,v in enumerate(matches) if not v]
            raise ValueError(('unreachable node',bad[:4]))
        self.idx={k:len(pts)+i for i,k in enumerate(names)}
        self.coords=np.vstack([pts,loc])
        edges=np.vstack((np.c_[index.ravel(),np.roll(index,1,axis=1).ravel()],
                         np.c_[np.repeat(a+len(pts),3),index[b].ravel()]))
        u,v=edges.T
        length=np.linalg.norm(self.coords[u]-self.coords[v],axis=1)
        # A turn around a planter should leave space for someone coming
        # the other way. A narrow throat is still usable when unavoidable.
        clearance=s.distance(s.points((self.coords[u]+self.coords[v])*.5),floor.boundary)
        weights=np.maximum(length,.0001)*(1.+1.6*np.maximum(0.,1.-clearance/1.4)**2)
        self.graph=csr_matrix((weights,(u,v)),shape=(len(self.coords),)*2)
        self.source={}

    def lines(self,origin):
        if origin not in self.source:
            self.source[origin]=dijkstra(self.graph,indices=self.idx[origin],directed=False,
                                         return_predecessors=True)
        return self.source[origin]

    def distance(self,a,b):
        return self.lines(a)[0][self.idx[b]]

    def route(self,a,b):
        if a==b:raise ValueError(a)
        distance,prev=self.lines(a)
        i=self.idx[b]
        if not np.isfinite(distance[i]):
            raise ValueError(('different components',a,b))
        path=[self.coords[i]]
        while i!=self.idx[a]:
            i=prev[i]
            path.append(self.coords[i])
        path=reduce_path(self.floor,np.asarray(path[::-1]),self.safe)
        # Ease the turns while keeping the new line entirely in the walk band.
        if len(path)>2:
            curved=[path[0]]
            for p,q,r in zip(path,path[1:],path[2:]):
                left,right=dist(p,q),dist(q,r)
                for d in (min(left*.42,right*.42,3.8),1.,.4):
                    if d>min(left,right)*.46:continue
                    a1=q+(p-q)*(d/left)
                    a2=q+(r-q)*(d/right)
                    pts=[a1,q*.5+(a1+a2)*.25,a2]
                    if self.floor.covers(s.LineString(pts)):
                        curved.extend(pts)
                        break
                else:curved.append(q)
            path=[*curved,path[-1]]
        return tuple(tuple(map(float,p)) for p in path)


@dataclass(frozen=True)
class Lane:
    source:str
    finish:str
    path:tuple
    width:float
    kind:str

    @cached_property
    def line(self):
        return s.LineString(self.path)

    @cached_property
    def pavement(self):
        return self.line.buffer(self.width/2,quad_segs=5)

    @cached_property
    def reserve(self):
        return self.line.buffer(.72,quad_segs=6)

    def route(self):
        return [(*p,.04)for p in self.path]


@dataclass
class Street:
    region:object
    goals:dict
    links:list[Lane]
    gates:dict
    doors:dict

    @cached_property
    def walk(self):
        return join(line.pavement for line in self.links)

    @cached_property
    def reserve(self):
        return join(line.reserve for line in self.links)

    def verify(self,solids):
        check=join(solids) if not isinstance(solids,s.Geometry) else solids
        for line in self.links:
            if not self.region.buffer(1.e-5).covers(line.line):
                raise ValueError(('outside public ground',line.source,line.finish))
        blocked=[(q.source,q.finish) for q in self.links if q.line.distance(check)<.57]
        if blocked:raise ValueError(('intrusion into route',blocked[:4]))
        return True

def door_paths(site):
    """Find the first interval of public floor on the actual entry route.

    A recessed lobby can put the sill six metres inside the envelope. Its
    recorded exit still leads to the correct side of the property. Projecting
    onto the nearest wall can exit a different building entirely.
    """
    measured=getattr(site,'public_exits',None)
    if measured is not None:
        yield from measured
        return
    inner=site.main.buffer(-.04,quad_segs=3)
    for d in site.doors:
        # next_routes.door records the actual clear aisle at route[0].
        # The architectural midpoint can be on a jamb or a column between
        # two openings. Start one stride inside, then cross the surveyed
        # plane normally instead of sliding sideways through the column.
        x,y=d.route[0][:2] if d.route else (d.x,d.y)
        line=[(x-.82*d.u,y-.82*d.v),(x,y),*(tuple(r[:2]) for r in d.route[1:])]
        if len(line)<3:line.append((x+3.25*d.u,y+3.25*d.v))
        line=s.remove_repeated_points(s.LineString(line),tolerance=.002)
        geom=s.intersection(line,inner)
        spans=[q for q in s.get_parts(geom) if q.length>.10]
        if not spans:continue
        entry=min(spans,key=lambda p:line.project(s.Point(p.coords[0])))
        endpoint=entry.interpolate(min(.62,entry.length*.51))
        distance=line.project(endpoint)
        from shapely.ops import substring
        if distance>.03:
            yield 'door'+str(d.building),tuple(substring(line,0.,distance).coords)


def public_exits(block,site):
    """Keep the surveyed doorway and the public street at the other end.

    A later market or terrace may obstruct the long exterior leg between
    them. Reroute just that leg if a measured passage supports both ends.
    """
    for key,path in door_paths(site):
        if len(path)>=4 and not site.main.covers(s.Point(path[-2])):
            a,b=path[-2:]
            room=block.covered_walk(a)
            if (room is not None and room.covers(s.Point(b))
                    and not room.covers(s.LineString((a,b)))):
                run=Pathways(room,{'step':a,'street':b}).route('step','street')
                path=(*path[:-2],*run)
        yield key,path


def thresholds(site):
    """External ends of the measured legacy entrance path."""
    for key,path in door_paths(site):
        yield key,path[-1]


def road(site,obstacles,anchors,main=(),links=(),width=4.1):
    """Join gates and doorways to an already designed square or through walk.

    A declared main arm belongs to the block. It must survive construction.
    Secondary approaches can join it from either side. A failed mandatory
    connection rejects this room instead of hiding its entrance from the test.
    """
    gates={'gate'+str(i):p.seed for i,p in site.entries_used.items()}
    doors=dict(thresholds(site))
    named={**gates,**doors,**anchors}
    if len(named)<2:raise ValueError(('too few public points',site.bid))
    solid=join(obstacles)
    clear=site.main.difference(solid.buffer(.63,quad_segs=6))
    region=containing(clear,next(iter(named.values())))
    for k,v in named.items():
        if not region.covers(s.Point(v)):
            raise ValueError(('isolated public point',site.bid,k))
    if region.is_empty:raise ValueError(('no walking surface',site.bid))
    g=Pathways(region,named)
    joined=set()
    lanes=[]
    def attach(a,b,w,kind):
        if not a in named or not b in named or a==b:raise ValueError((a,b))
        path=g.route(a,b)
        if len(path)>=2:
            lanes.append(Lane(a,b,path,w,kind))
        joined.update((a,b))
    for lane in links:
        if lane.source not in named or lane.finish not in named:raise KeyError(lane.source)
        if (dist(lane.path[0],named[lane.source])>.001 or
                dist(lane.path[-1],named[lane.finish])>.001):
            raise ValueError(('unsupported ends',lane.source,lane.finish))
        joined.update((lane.source,lane.finish))
        lanes.append(lane)
    for a,b in zip(main,main[1:]):
        attach(a,b,width,'avenue')
    if not joined:
        source=next(iter(anchors or gates or doors))
        joined.add(source)
    remaining=set(named)-joined
    while remaining:
        d,a,b=min((g.distance(a,b),a,b)for a in sorted(joined)for b in sorted(remaining))
        if not np.isfinite(d):raise ValueError(('isolated street',site.bid,b))
        through=b in anchors or b in gates
        attach(a,b,max(3.45,width*.82) if through else 2.45,'lane' if through else 'sill')
        remaining.remove(b)
    # If independent walks were supplied, put in the links between them.
    groups=[]
    for q in lanes:
        start={q.source,q.finish}
        seen=[s for s in groups if not s.isdisjoint(start)]
        for k in seen:
            start.update(k)
            groups.remove(k)
        groups.append(start)
    while len(groups)>1:
        _,a,b,i=min((g.distance(a,b),a,b,i)for i,group in enumerate(groups[1:],1)
                    for a in sorted(groups[0]) for b in sorted(group))
        attach(a,b,width,'avenue')
        groups[0].update(groups.pop(i))
    result=Street(region,named,lanes,gates,doors)
    result.verify(solid)
    return result

