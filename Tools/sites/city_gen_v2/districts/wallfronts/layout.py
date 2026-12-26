"""Fit whole courses of relief to the public side of standing buildings."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from itertools import product
import json

import numpy as np
import shapely as s

from ...quarters import renewal, survey
from ...quarters.plan import Axis
from ...quarters.wards import local
from .. import _walk_scene as scene
from ..arcade_returns.survey import _streets
from . import anchors

@dataclass(frozen=True)
class Section:
    width:float
    height:float

# Reveal-to-reveal sizes in metres. Only these unscaled frames can be used
# across buildings. All three share one plinth and one string course, so that
# different trades still line up along a street.
PROFILES={
    "slim":Section(2.03,2.93),
    "bay":Section(2.76,3.17),
    "tall":Section(3.42,4.04),
}
JOINT=.06
# Mirror-symmetric runs only. A pair of odd widths would read as a mistake.
RHYTHMS=tuple(
    tuple(q) for n in range(1,9) for q in product(("slim","bay"),repeat=n)
    if q==q[::-1] and (n<4 or len(set(q))==1 or q[0]!=q[1])
)+tuple(("tall",)*n for n in range(1,12))

@lru_cache(maxsize=512)
def course(width,height):
    """Largest symmetrical group in a reveal, set out from its centre line."""
    best=0.
    winner=()
    for names in RHYTHMS:
        spans=[PROFILES[k] for k in names]
        if max(v.height for v in spans)>height:continue
        total=sum(v.width for v in spans)+JOINT*(len(spans)-1)
        if total>width:continue
        area=sum(v.width*v.height for v in spans)-.35*(len(spans)-1)
        if area<=best:continue
        best=area
        x=-total*.5
        line=[]
        for key,v in zip(names,spans):
            line.append((x+v.width*.5,key))
            x+=v.width+JOINT
        winner=tuple(line)
    return winner

@dataclass(frozen=True)
class Fit:
    index:int
    bid:int
    mount:str
    source:tuple
    zone:str
    trade:str
    seat:int
    run:anchors.Run
    rank:int
    count:int
    style:str
    pose:tuple
    distance:float
    kind="facade"

    @property
    def axis(self):
        x,y,_,yaw=self.pose
        return Axis(x,y,yaw)

    def volumes(self):
        z=self.pose[2]
        frame=self.axis
        size=PROFILES[self.style]
        half=size.width*.5
        yield frame.box(-half,-anchors.HEEL,half,anchors.SEAT), z,z+anchors.HEAD
        yield frame.box(-half,-anchors.HOOD,half,anchors.SEAT), z+anchors.HEAD,z+size.height

def bearing(q,label,pose):
    return label==f"base[{q.index}]" and q.source==pose

def _lines(world,data,extra):
    yield from _streets(world,())
    for points in extra:
        yield from zip(points,points[1:])
    for q in data.get("walkways",{}).get("approaches",()):
        points=q["points"]
        yield from zip(points,points[1:])
    for line in data["walks"]:
        if line[1]==4:continue
        p=np.reshape(line[2:],(-1,3))
        yield from zip(p,p[1:])

class Frontage:
    def __init__(self,world,data,extra):
        lines=np.asarray(list(_lines(world,data,extra))).reshape(-1,2,3)
        delta=lines[:,1]-lines[:,0]
        useful=(delta[:,0]**2+delta[:,1]**2)>.05**2
        self.lines=lines[useful]
        self.tree=s.STRtree(s.linestrings(self.lines[:,:,:2]))

    def nearest(self,x,y,angle,z,width,sight=None):
        # Actual nearest point along each route, including long sidewalk
        # edges without intermediate graph vertices, at pedestrian height.
        axis=Axis(x,y,angle)
        ids=self.tree.query(s.box(x-19.,y-19.,x+19.,y+19.))
        if not len(ids):return None
        ab=self.lines[ids]
        d=ab[:,1]-ab[:,0]
        to=(x,y)-ab[:,0,:2]
        k=(to*d[:,:2]).sum(1)/(d[:,:2]**2).sum(1)
        t=ab[:,0]+d*np.clip(k,0.,1.)[:,None]-(x,y,z)
        c,u=axis.rotation
        normal=t[:,0]*u-t[:,1]*c
        dx=abs(t[:,0]*c+t[:,1]*u)
        good=(normal>=.81)&(normal<17.2)&(dx<=width*.5+normal*.67+1.68)&(t[:,2]>-1.55)&(t[:,2]<1.3)
        if not good.any():return None
        score=(normal+dx*.73+abs(t[:,2]))
        order=np.flatnonzero(good)
        order=order[np.argsort(score[order],kind="stable")]
        if sight is None:
            return round(float(score[order[0]]),3)
        local,host=sight
        cos,sin=host.rotation
        start=np.array([x-host.x,y-host.y])+np.array([u,-c])*.15
        for i in order[:8]:
            end=(x-host.x+t[i,0],y-host.y+t[i,1])
            edge=s.LineString([(sx*cos+sy*sin,sy*cos-sx*sin)for sx,sy in (start,end)])
            if not len(local.query(edge,predicate="intersects")):
                return round(float(score[i]),3)
        return None

def propose(assets,data,routes=(),*,measured=None):
    assets.watch(survey.GEOMETRY)
    world=json.loads(survey.GEOMETRY.read_bytes())
    plots={r["block_id"]:(r["district"],r["z"]) for r in survey.chunks(world,"terraces")}
    frontage=Frontage(world,data,routes)
    del world
    active=assets.city()
    start=active["counts"]["procedural_ground_chunks"]
    stop=start+active["stage3_buildings_alleys_report"]["total_buildings"]
    catalog=renewal.load()
    excluded=Counter()
    omit={r[0]for r in data["renewal"]["rows"]}
    factors=scene.calibration(assets)
    by={}
    barriers={}
    sight={}
    fits=[]
    for key,row,tag in scene.retained(
        assets,omit,data["concourse_floors"],data.get("span_refits",()),data.get("fixture_refits",())
    ):
        if not tag.startswith("base[") or not key.startswith(anchors.FAMILIES):
            continue
        i=int(tag[5:-1])
        if not start<=i<stop:continue
        nominal=active["instances"][i]
        if len(row)!=6 or key in factors or active["block_part_ids"][nominal[0]]!=key or tuple(nominal[2:])!=tuple(row[2:]):
            excluded["changed shell"]+=1
            continue
        if key not in by:
            if measured is None:
                by[key]=anchors.measure(assets,key,sightlines=sight)
            else:
                by[key]=measured[0].get(key,())
                sight[key]=measured[1].get(key,())
            if by[key]:
                barriers[key]=s.STRtree(s.linestrings(sight.pop(key)))
        if not by[key]:continue
        bid=catalog.block(i)
        zone,grade=plots[bid]
        x,y,z,angle=row[2:]
        if not -.64<z-grade<.85:
            excluded["displaced datum"]+=1
            continue
        axis=Axis(x,y,angle)
        trade=local(zone,bid,x,y).trade
        for j,run in enumerate(by[key]):
            sizes=course(round(run.width,4),run.height)
            if not sizes:
                excluded["nonstandard pitch"]+=1
                continue
            foot=z+run.foot
            if foot-grade<.071:
                excluded["buried foot"]+=1
                continue
            u,v=Axis(0.,0.,run.angle).xy(.5*(run.left+run.right),-run.depth)
            face=axis.subframe(u,v,run.angle)
            for rank,(offset,style) in enumerate(sizes):
                px,py=face.xy(offset,0.)
                distance=frontage.nearest(px,py,face.angle,grade,PROFILES[style].width,(barriers[key],axis))
                if distance is None:
                    excluded["unseen"]+=1
                    continue
                pose=tuple(round(q,6)for q in (px,py,foot,face.angle%360.))
                fits.append(Fit(i,bid,key,tuple(row[2:]),zone,trade,j,run,rank,len(sizes),style,pose,distance))
    return fits,excluded
