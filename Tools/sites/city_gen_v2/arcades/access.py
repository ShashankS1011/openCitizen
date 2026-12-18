"""Re-certify the public stair to the street, including late-built furniture."""
from __future__ import annotations
from collections import defaultdict
import math
import json

import numpy as np
from scipy.spatial import cKDTree

from ....world.orbital_decks import clearance as cc,deck_survey as ds
from ..winter_garden.survey import Volume
from . import layout,plan as a,routes


class City:
    """Build the same composite exterior as the runtime, in plot coordinates."""
    def __init__(self,base,extras,layer,directory,omit_base=()):
        self.src=ds.MeshDirectory(directory)
        for path in (a.ROOT/"SourceAssets/generated/cities/arden_meridian").glob("*.glb"):
            self.src.sources[path.stem]=path
        self.ids=[]
        self.rows=[]
        self.chunks=set()

        def add(group,remove=(),updates=None):
            names=list(group["block_part_ids"])
            shift=len(self.ids)
            if updates:
                for pid,change in updates.items():
                    names[names.index(pid)]=change["kind"]
            self.ids.extend(names)
            for i,row in enumerate(group["instances"]):
                if i in remove:
                    continue
                name=names[row[0]]
                if name.startswith(("meridian_next_chunk_","th01_pier")):
                    self.chunks.add(len(self.rows))
                self.rows.append([row[0]+shift,*row[1:]])

        guest=extras["tern_house"]
        winter=extras["winter_garden"]
        stars=extras["starling_post"]
        replaced={x["host"] for x in [guest["tile"], *guest["hotels"], *winter["facades"],*layer["arcades"]]}
        add(base,replaced.union(omit_base))
        add(extras["capital_quay"],updates=stars["bay"])
        for key in ("saffron","winter_garden","tern_house","starling_post"):
            add(extras[key])
        add(winter["street"])
        add(extras["saffron"]["quay_service"])
        add(layer)
        self.ix=cKDTree([row[2:4] for row in self.rows])

    def local(self,frame,reach=32.,omit_here=False):
        result=[]
        indices=self.chunks.union(self.ix.query_ball_point(frame[:2],reach+97.))
        for i in sorted(indices):
            row=self.rows[i]
            if i in self.chunks and math.dist(row[2:4],frame[:2])>reach+921.:
                continue
            if omit_here and self.ids[row[0]].startswith("ap01_") and math.dist(row[2:4],frame[:2])<.013:
                continue
            result.append([*row[:2],*layout.relative(frame,row[2:5]),row[5]-frame[-1],*row[6:]])
        return dict(block_part_ids=self.ids,instances=result)


def station(vol,site,path,solid,pitch=.093,offset=.336):
    """Trace three lanes across a real series of adjacent floor surfaces."""
    probes=[]
    for u,v in zip(path,path[1:]):
        p,q=np.asarray(u),np.asarray(v)
        d=q-p
        n=max(1,math.ceil(np.linalg.norm(d)/pitch))
        normal=np.array([-d[1],d[0],.0])
        normal/=np.linalg.norm(normal)
        probes.extend((pt,normal) for pt in np.linspace(p,q,n+1))
    count=0
    biggest=.0
    for side in (.0,-offset,offset):
        line=np.array([p+side*shift for p,shift in probes])
        prev=None
        for n in range(0,len(line),36):
            class Group:
                def line(self,shift,pitch):
                    return line[n:n+36]+np.array([shift,0.,0.])
            try:
                pts=cc.Profile(vol,site,Group(),solid).sample()
            except ValueError:
                return False,("missing_support",line[n].round(4).tolist())
            floor=pts[:,3]
            height=pts[:,4]-floor
            delta=np.abs(np.diff(floor,prepend=prev if prev is not None else floor[0]))
            bad=(height<1.972)|(floor<-700.)|(delta>.297)
            if np.any(bad):
                j=int(bad.argmax())
                index=int(pts[j,-1])
                name=site["block_part_ids"][site["instances"][index][0]] if index>=0 else "gap"
                return False,(name,pts[j,:4].round(3).tolist(),round(float(delta[j]),3))
            prev=floor[-1]
            count+=len(pts)
            biggest=max(biggest,float(delta.max()))
    return True,(count,round(biggest,4))


def access_points():
    geo=json.loads((a.ROOT/"Content/Data/World/meridian_next_geometry.json").read_text())
    near=defaultdict(list)
    for section in geo["chunks"]:
        for gate in section["terrace_access"]:
            end=np.array(gate["terrace"])
            road=np.array(gate["pavement"])
            back=end-road
            back[2]=.0
            start=end+back*(.64/np.linalg.norm(back))
            near[round(float(end[2]),2)].append((start,end,road))
    return near


def candidates(frame,gates):
    # The sill sits three centimetres above the terrace's finished level.
    z=round(frame[2]-.03,2)
    start=layout.at(frame,(.0,-11.17,-.03))
    exits=sorted(gates[z],key=lambda r:math.dist(start,r[0]))
    for local in ([.0,-11.376,-.03],[.0,-12.91,-.03],[.0,-10.974,-.03]):
        for path in exits[:6]:
            way=[layout.relative(frame,q) for q in path]
            if math.dist(local,way[0])>65.:
                break
            step=way[0]
            bends=[[]]
            if min(abs(step[0]),abs(step[1]-local[1]))>.731:
                bends+=[[(step[0],local[1],-.03)],[(.0,step[1],-.03)]]
            for via in bends:
                result=[routes.ENTRANCE,local,*via,*way]
                if min(math.dist(u,v) for u,v in zip(result,result[1:]))>.06:
                    yield result


def external(city,layer,verbose=False):
    gates=access_points()
    verified={}
    for building in layer["arcades"]:
        frame,plot=building["origin"],building["plot"]
        if plot==a.POINT:
            # This one is the complete route to Tern House and Uptown East.
            continue
        site=city.local(frame,81.)
        volumes={}
        for path in candidates(frame,gates):
            for solid in (True,False):
                if solid not in volumes:
                    volumes[solid]=Volume(city.src,site,(-77.,-84.,-7.),(77.,68.,6.),solid)
                ok,report=station(volumes[solid],site,path,solid)
                if not ok:
                    break
            else:
                verified[plot]=[layout.at(frame,p) for p in path]
                break
        if verbose:
            print(plot,"pass" if plot in verified else "miss",len(verified),flush=True)
    return verified

def contains(p,convex):
    # Inclusive on a shared edge. The survey verifies the actual landing.
    x,y=p[:2]
    odd=False
    for i,(u,v) in enumerate(convex):
        a1,b1=convex[i-1]
        if (b1>y)!=(v>y) and x<(a1-u)*(y-v)/(b1-v)+u:
            odd=not odd
    return odd


def blocks():
    geo=json.loads((a.ROOT/"Content/Data/World/meridian_next_geometry.json").read_text())
    gates=defaultdict(list)
    parcels=defaultdict(list)
    for section in geo["chunks"]:
        for terrace in section["terraces"]:
            parcels[round(terrace["z"],2)].append(terrace)
        for gate in section["terrace_access"]:
            end=np.array(gate["terrace"])
            road=np.array(gate["pavement"])
            back=end-road
            back[2]=.0
            start=end+back*(.64/np.linalg.norm(back))
            gates[gate["block_id"]].append((start,end,road))
    return parcels,gates


def connect(section,source,last,width):
    """Shortest path in the clear part of a terrace, then longest safe chords."""
    import heapq
    start,end=section.grid(*source[:2]),section.grid(*last[:2])
    mask=section.clear>=width
    rows,columns=mask.shape
    def safe(pos):
        return 0<=pos[0]<rows and 0<=pos[1]<columns and mask[pos]
    if not safe(start) or not safe(end):
        return []
    def distance(p,q):
        return math.hypot(q[0]-p[0],q[1]-p[1])
    def visible(p,q):
        n=math.ceil(distance(p,q)*1.55)
        return all(safe((round(p[0]+(q[0]-p[0])*i/n),round(p[1]+(q[1]-p[1])*i/n))) for i in range(1,n))
    source=(float(source[0]),float(source[1]),-.03)
    if visible(start,end):
        return [source]
    axial=((-1,0),(1,0),(0,-1),(0,1))
    steps=(*axial,(-1,-1),(1,-1),(1,1),(-1,1))
    known={start:.0}
    previous={}
    frontier=[(distance(start,end),.0,start)]
    while frontier:
        _,d,here=heapq.heappop(frontier)
        if d!=known[here]:
            continue
        if here==end:
            chain=[end]
            while chain[-1]!=start:
                chain.append(previous[chain[-1]])
            out=[source]
            i=len(chain)-1
            while i>0:
                j=0
                while j<i-1 and not visible(chain[i],chain[j]):
                    j+=1
                i=j
                if i:
                    out.append((*section.point(*chain[i]),-.03))
            return out
        y,x=here
        for dy,dx in steps:
            nxt=y+dy,x+dx
            if not safe(nxt):
                continue
            if dx and dy and not (safe((y,x+dx)) and safe((y+dy,x))):
                continue
            # Breaking ties away from corners prevents brushing cornices.
            score=d+(1.414214 if dx and dy else 1.)+.13/max(section.clear[nxt],.04)
            if score>=known.get(nxt,math.inf):
                continue
            known[nxt]=score
            previous[nxt]=here
            heapq.heappush(frontier,(score+distance(nxt,end),score,nxt))
    return []


def detour(city,parcel,gates,frame):
    fence=np.array([layout.relative(frame,(*xy,parcel["z"])) for xy in parcel["poly"]])
    lo,hi=fence.min(0)-[2.,2.,2.],fence.max(0)+[2.,2.,3.]
    exits=[[layout.relative(frame,p) for p in gate] for gate in gates[parcel["block_id"]]]
    if not exits:
        return
    lo=np.minimum(lo,np.min(exits,axis=(0,1))-[2.,2.,.78])
    hi=np.maximum(hi,np.max(exits,axis=(0,1))+[2.,2.,2.5])
    site=city.local(frame,max(np.linalg.norm(lo),np.linalg.norm(hi)))
    active={}
    collision=Volume(city.src,site,lo,hi,True)
    active[True]=collision
    section=collision.project(site,ds.Section((*lo[:2],*hi[:2]),-.03,5),True)
    for rad in (.671,.55,.464,.391):
        for landing in sorted(exits,key=lambda path:math.dist(routes.ENTRANCE,path[0])):
            curve=[]
            for front in (-11.371,-10.416,-11.893):
                curve=connect(section,(.0,front,-.03),landing[0],rad)
                if curve:
                    break
            if not curve:
                continue
            path=[routes.ENTRANCE,*curve,*landing]
            for solid in (True,False):
                if solid not in active:
                    active[solid]=Volume(city.src,site,lo,hi,solid)
                ok,_=station(active[solid],site,path,solid)
                if not ok:
                    break
            else:
                return [layout.at(frame,p) for p in path]


def detours(city,layer,plots,verbose=False):
    parcels,gates=blocks()
    paths={}
    for building in layer["arcades"]:
        plot=building["plot"]
        if plot not in plots:
            continue
        frame=building["origin"]
        level=round(frame[2]-.03,2)
        for parcel in parcels[level]:
            if contains(frame,parcel["poly"]):
                result=detour(city,parcel,gates,frame)
                if result:
                    paths[plot]=result
                    break
        if verbose:
            print(plot,"pass" if plot in paths else "miss",len(paths),flush=True)
    return paths
