"""Navigation through the *occupied* section of a building.

Triangulate the space available to the centre of a pedestrian. The three
midpoints in each triangle see one another, including in narrow slivers at
the end of a closed door. Link adjacent faces at their common midpoint.
Levels only join by traversing a physical flight, including its half landing.
"""
from __future__ import annotations

from collections import defaultdict
import math

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
import shapely as s

from .circulation import Landing
from .plans import PITCH, RUN
from .sills import Crossings


def branch(regions):
    """One exact planar subdivision for each disconnected public floor."""
    for node,poly in sorted(regions):
        faces=s.get_parts(s.constrained_delaunay_triangles(poly))
        if abs(s.area(faces).sum()-poly.area)>.0001:
            raise ValueError(('unfilled public face',node))
        corners=s.get_coordinates(faces).reshape(-1,4,2)
        arcs=.5*(corners[:,:3]+corners[:,1:])
        # Common edges have identical endpoint coordinates in reverse order.
        # Match the edges themselves. Midpoints alone can be coincident, e.g.
        # at a narrow cut in two entirely different walls.
        a=corners[:,:3].reshape(-1,2)
        b=corners[:,1:].reshape(-1,2)
        flip=(a[:,0]>b[:,0])|((a[:,0]==b[:,0])&(a[:,1]>b[:,1]))
        key=np.column_stack((np.where(flip[:,None],b,a),np.where(flip[:,None],a,b)))
        _,index,ids,count=np.unique(key,axis=0,return_inverse=True,return_index=True,return_counts=True)
        if (count>2).any():
            raise ValueError(('non-manifold floor',node))
        yield node,faces,arcs.reshape(-1,2)[index],ids.reshape(-1,3)


def reduce_path(poly,path,safer=None):
    """Pull a walk taut without introducing a shortcut through a wall."""
    answer=[path[0]]
    i=0
    while i<len(path)-1:
        candidates=np.arange(len(path)-1,i,-1)
        pairs=np.empty((len(candidates),2,2))
        pairs[:,0]=path[i]
        pairs[:,1]=path[candidates]
        lines=s.linestrings(pairs)
        good=s.covers(poly,lines)
        if not good.any():
            # The midpoint of the common edge is exactly on both triangles.
            # Floating point midpoint rounding may put its centre outside by
            # an ulp. Authorised tolerance is one micron, never a wall skip.
            good=s.covered_by(lines,poly.buffer(1.e-6))
        if not good.any():
            raise ValueError(('broken route',path[i],path[i+1]))
        j=int(candidates[good][0])
        if safer is not None and j-i>2:
            preferred=candidates[s.covers(safer,lines)&good]
            if len(preferred) and preferred[0]-i>=.52*(j-i):
                j=int(preferred[0])
        if math.dist(path[j],answer[-1])>1.e-5:answer.append(path[j])
        i=j
    return answer


class Ways:
    def __init__(self,streets,extra=()):
        if streets.issues:raise ValueError(streets.issues[:4])
        self.streets=streets
        self.point=[]
        self.area=[]
        self.arcs=[]
        self.flight={}
        self.safe={}
        self.index={}
        self.critical=[]
        self.sills={j:Crossings(streets.town,j) for j in streets.trees}
        interests=(*streets.entrances,*streets.landings,*streets.destinations,*streets.counters,*extra)
        pending=defaultdict(list)
        for place in interests:
            if place.node not in streets.active:raise ValueError(('blocked start',place))
            pending[place.node].append(place)
        for node,faces,points,ids in branch((n,streets.regions[n]) for n in streets.active):
            p=streets.regions[node]
            safe=p.buffer(-.145,quad_segs=4)
            s.prepare(safe)
            self.safe[node]=safe
            # Resolve vertices at the middle of each portal. Edges which
            # terminate on boundary walls never create a path to a new face.
            skip=len(self.point)
            ids=ids+skip
            self.point.extend(points.tolist())
            self.area.extend([node]*len(points))
            self.arcs.extend(np.c_[ids.ravel(),np.roll(ids,1,axis=1).ravel()].tolist())
            tree=s.STRtree(faces)
            keys=pending[node]
            where=s.points([q.point for q in keys])
            a,b=tree.query(where,predicate='intersects')
            hit=np.bincount(a,minlength=len(keys))
            if not hit.all():
                raise ValueError(('no cell',keys[int(np.argmin(hit))]))
            offset=len(self.point)
            for item in keys:
                self.index[id(item)]=len(self.point)
                self.critical.append(item)
                self.point.append(item.point)
                self.area.append(node)
            self.arcs.extend(np.c_[np.repeat(a+offset,3),ids[b].ravel()].tolist())
        for i,(a,b) in streets.flights.items():
            v=self.vertex(a)
            w=self.vertex(b)
            self.arcs.append((v,w))
            self.flight[v,w]=i,False
            self.flight[w,v]=i,True
        # Whole buildings can also be walked through. The path between
        # their public doors must follow the measured room and stair floor.
        self.indoor={}
        pairs=streets.landings[len(streets.flights)*2:]
        for i,a,b in zip(streets.through,pairs[::2],pairs[1::2],strict=True):
            v,w=self.vertex(a),self.vertex(b)
            self.indoor[v,w]=streets.through[i]
            self.indoor[w,v]=self.indoor[v,w][::-1]
            self.arcs.append((v,w))
        self.point=np.array(self.point)
        ids=np.asarray(self.arcs,dtype=np.int32)
        delta=self.point[ids[:,1]]-self.point[ids[:,0]]
        lengths=np.linalg.norm(delta,axis=1)
        cost=np.maximum(lengths,.00001)
        start=len(ids)-len(streets.flights)-len(streets.through)
        cost[start:start+len(streets.flights)]=math.hypot(RUN,PITCH)+2.22+1.2
        for i,path in enumerate(streets.through.values(),start+len(streets.flights)):
            cost[i]=sum(math.dist(a,b) for a,b in zip(path,path[1:]))
        # scipy sums repeated sparse entries. A gate on the edge of two
        # faces must not be penalised for being visible from both of them.
        edges,unique=np.unique(np.sort(ids,axis=1),return_index=True,axis=0)
        self.graph=csr_matrix((cost[unique],(edges[:,0],edges[:,1])),shape=(len(self.point),)*2)
        self.table={}
        self.seed=[self.vertex(q)for q in streets.entrances]
        self.dist,self.prev,self.source=dijkstra(self.graph,directed=False,indices=self.seed,
                                  return_predecessors=True,min_only=True)
        for v in self.critical:
            if not np.isfinite(self.dist[self.vertex(v)]):
                raise ValueError(('isolated destination',v))

    def vertex(self,item):
        return self.index[id(item)]

    def route(self,node,source=None):
        stop=self.vertex(node)
        start=int(self.source[stop]) if source is None else self.vertex(source)
        prev=self.prev
        if source is not None:
            if start not in self.table:
                d,tree=dijkstra(self.graph,directed=False,indices=start,return_predecessors=True)
                self.table[start]=tree
            prev=self.table[start]
        vertices=[stop]
        while stop!=start:
            stop=int(prev[stop])
            if stop<0 or len(vertices)>len(self.point):raise ValueError('Missing connected walk')
            vertices.append(stop)
        return self.three_d(vertices[::-1])

    def three_d(self,vertices):
        path=[]
        begin=0
        for i,v in enumerate(vertices):
            last=i==len(vertices)-1
            if not last:
                step=(v,vertices[i+1])
                if step not in self.flight and step not in self.indoor:continue
            node=self.area[v]
            h=node[0]*PITCH
            points=self.point[vertices[begin:i+1]]
            walk=reduce_path(self.streets.regions[node],points,self.safe[node])
            walk=self.sills[node[0]].modify(self.streets.regions[node],walk)
            path.extend((float(x),float(y),h)for x,y in walk)
            begin=i+1
            if not last:
                if step in self.indoor:
                    path.extend(self.indoor[step][1:-1])
                    continue
                f,back=self.flight[step]
                stair=self.streets.town.stairs[f]
                row=[(*stair.axis.xy(x,0.),stair.lower*PITCH+z)for x,z in stair.centres()[1:-1]]
                path.extend(row[::-1] if back else row)
        return path

    def survey(self):
        # Every declared destination has a measured connection from a real
        # street. For a runtime test, repeated segments can be walked once.
        for p in (*self.streets.landings,*self.streets.destinations,*self.streets.counters):
            yield p.label,self.route(p)
        entrances=self.streets.entrances
        for i,source in enumerate(entrances):
            for dest in entrances[i+1:]:
                yield source.label+' / '+dest.label,self.route(dest,source)
        for i,(a,b) in self.streets.flights.items():
            yield 'stair%d'%i,self.three_d([self.vertex(a),self.vertex(b)])
        yield from self.streets.town.through
        yield from self.streets.town.rooms

