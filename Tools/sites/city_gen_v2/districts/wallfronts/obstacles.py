"""Check occupied sweeps and proposed relief against the live, complete layout.

A city can reuse the same warehouse mesh hundreds of times. Walk the survey
once, then transform each candidate prism back to a shared local triangle
index. Keep at most one detail asset resident during the narrow phase.
"""
from __future__ import annotations

from collections import defaultdict
from itertools import islice

import numpy as np
import shapely as s

from ...quarters import survey,existing
from .. import _walk_scene as scene
from ..rainwalk import clearance
from . import layout

class Sections:
    """A broad tape of oriented prisms and their exact eight corners."""
    def __init__(self,picks,skip):
        self.picks=picks
        self.owner=[]
        sleeves=[]
        for i,q in enumerate(picks):
            if i in skip:continue
            for prism in q.volumes():
                self.owner.append(i)
                sleeves.append(prism)
        self.present=set()
        self.failed={}
        self.query=defaultdict(lambda:defaultdict(list))
        if not sleeves:return
        self.surface,low,high=map(np.asarray,zip(*sleeves))
        self.tree=s.STRtree(self.surface)
        rect=s.get_coordinates(self.surface).reshape(-1,5,2)[:,:4]
        xy=s.bounds(self.surface)
        self.lower=np.c_[xy[:,:2],low]
        self.upper=np.c_[xy[:,2:],high]
        self.corners=np.empty((len(sleeves),8,3))
        self.corners[:,:,:2]=np.tile(rect,(1,2,1))
        self.corners[:,:4,2]=low[:,None]
        self.corners[:,4:,2]=high[:,None]

    def batch(self,batch,spans):
        plan,base,cap=survey.obbs([(key,row)for key,row,_ in batch],spans)
        a,b=self.tree.query(plan,predicate="intersects")
        meets=(base[a]<=self.upper[b,2])&(cap[a]>=self.lower[b,2])
        for j,v in zip(a[meets],b[meets]):
            i=self.owner[v]
            if i in self.failed:continue
            key,row,label=batch[j]
            q=self.picks[i]
            pose=tuple(row[2:])
            if key==q.mount and layout.bearing(q,label,pose):
                self.present.add(i)
                continue
            # Keep the intact working envelope of small street furnishings,
            # entire fitted rooms, moving doors and the station reserve.
            if key!=q.mount and (
                key.startswith(("tn50_","nl41_","fr46_","cr48_","cc41_","cdi",
                                "ub49_station_","sub_","ub49_streetlife_deck_"))
                or (max(spans[key][3:5]-spans[key][:2])<7. and key!="ub49_stair")
            ):
                self.failed[i]=key
                continue
            self.query[key][pose].append(v)

    def check(self,assets,key,positions,scale):
        groups=[]
        for pose,indices in positions.items():
            use=[i for i in indices if self.owner[i] not in self.failed]
            if not use:continue
            row=(0,0,*pose)
            r=scene.rotation(row)*(row[8] if len(row)==9 else 1.)
            if scale is not None:r=scale[:,None]*r
            local=(self.corners[use]-pose[:3])@np.linalg.inv(r)
            lower,upper=local.min(1)-.0001,local.max(1)+.0001
            groups.extend((i,lo,hi,r,pose[:3])for i,lo,hi in zip(use,lower,upper))
        if not groups:return
        for source in reversed(clearance.parts(assets,key)):
            pending=[r for r in groups if self.owner[r[0]]not in self.failed]
            if not pending:break
            assets.watch(source)
            for t in existing.meshes(source):
                if not len(t):continue
                # Triangles in a GLB primitive tend to follow their actual
                # construction order. Bound small runs and only descend
                # into runs that could intersect the local query.
                a=np.minimum(np.minimum(t[:,0],t[:,1]),t[:,2])
                b=np.maximum(np.maximum(t[:,0],t[:,1]),t[:,2])
                spans=np.arange(0,len(a),64)
                left=np.minimum.reduceat(a,spans,axis=0)
                right=np.maximum.reduceat(b,spans,axis=0)
                lower=left.min(0)
                upper=right.max(0)
                for index,lo,hi,rotation,origin in pending:
                    owner=self.owner[index]
                    if owner in self.failed or (lo>upper).any() or (hi<lower).any():
                        continue
                    hits=spans[_touch(left,right,lo,hi)]
                    if not len(hits):continue
                    ids=(hits[:,None]+np.arange(64)).reshape(-1)
                    ids=ids[ids<len(a)]
                    rows=ids[_touch(a[ids],b[ids],lo,hi)]
                    if not len(rows):continue
                    world=t[rows]@rotation+origin
                    need=_touch(world.min(1),world.max(1),self.lower[index],self.upper[index])
                    if need.any() and clearance._overlap(world[need],self.surface[index]):
                        self.failed[owner]=source.stem

def _touch(a,b,low,high):
    return ((a[:,0]<=high[0])&(a[:,1]<=high[1])&(a[:,2]<=high[2])&
            (b[:,0]>=low[0])&(b[:,1]>=low[1])&(b[:,2]>=low[2]))

def contacts(assets,data,picks,skip):
    model=Sections(picks,skip)
    if not model.owner:return {}
    scales=scene.calibration(assets)
    rows=clearance.calibrated(assets,clearance.installed(assets,data,()),scales)
    ext={}
    while batch:=list(islice(rows,8192)):
        for k,r,n in batch:
            if k not in ext:ext[k]=clearance.envelope(assets,k,scales)
        model.batch(batch,ext)
    for key,requests in sorted(model.query.items()):
        model.check(assets,key,requests,scales.get(key))
    for i in set(model.owner)-model.present:
        model.failed.setdefault(i,"absent installed support")
    return model.failed
