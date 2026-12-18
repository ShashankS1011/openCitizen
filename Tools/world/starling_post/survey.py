"""Counter, stamp, boarding, standing and exit checks over real geometry."""
from __future__ import annotations

import json
import math

import numpy as np

from ...sites.city_gen_v2.capital import plan as pier
from ...sites.city_gen_v2.sightlines import obstruction
from ..orbital_decks import clearance,deck_survey,fittings
from . import plan as a, routes


def read(label):
    return json.loads((a.PLACES/(label+".json")).read_text())


def local_scene(index,source,docked=True,closed=False):
    site=dict(instances=[],block_part_ids=[])
    ids=site["block_part_ids"]
    port=a.PORTS[index]
    def emit(pid,position,yaw=.0,rest=()):
        if pid not in ids:
            ids.append(pid)
        r=[ids.index(pid),.0,*position,yaw,*rest]
        while len(r)<9:
            r.append(1. if len(r)==8 else .0)
        site["instances"].append(r)
        return len(site["instances"])-1
    host=read(a.HOSTS[index])
    for report in ((host,read("meridian_next_v2")) if index else (host,)):
        for row in report["instances"]:
            pid=report["block_part_ids"][row[0]]
            if pid in (a.OLD[index],a.OLD[index]+"_glass"):
                pid=pid.replace(a.OLD[index],a.NEW[index])
            v=port.local(row[2:5])
            if index:
                extent=987. if pid.startswith("meridian_next_chunk_") else 125.
                if not (-31.-extent<v[0]<34.+extent and -638.-extent<v[1]<26.+extent):
                    continue
            emit(pid,v,(row[5] if len(row)>5 else .0)-port.yaw,row[6:])
    original=len(site["instances"])
    for name,pos in a.stationary(index):
        emit(name,pos)
        if name+"_glass" in source.sources:
            emit(name+"_glass",pos)
    seats=[]
    for name,pos,yaw in a.furniture(index):
        seats.append(emit(name,pos,yaw))
    still=len(site["instances"])
    for name,pos in a.cabins(index):
        if name=="sp01_gate":
            if not docked and pos[1]!=a.GATE:
                continue
            if closed or not docked:
                pos=(a.X+math.copysign(a.CLOSED,pos[0]-a.X),pos[1],.0)
            emit(name+"_glass",pos)
        elif not docked:
            continue
        emit(name,pos)
    site["original"]=original
    site["still"]=still
    site["seats"]=seats
    return site


class Cache:
    def __init__(self,source,scene,collision):
        self.collision=collision
        self.rows=list()
        for index,t in source.query(scene,(-21.,-40.,-.377),(18.,13.,2.798),collision):
            self.rows.append((index,t,t.min((0,1)),t.max((0,1))))

    project=deck_survey.MeshDirectory.project

    def query(self,scene,lo,hi,collision=True,skip=()):
        assert collision==self.collision
        for i,t,mn,mx in self.rows:
            if not (mx[0]<lo[0] or mx[1]<lo[1] or mx[2]<lo[2] or min(
                    hi[0]-mn[0],hi[1]-mn[1],hi[2]-mn[2])<.0 or i in skip):
                yield i,t


def audit_routes(index,source,site,collision,verbose=False):
    src=Cache(source,site,collision)
    floor=src.project(site,deck_survey.Section((-21.,-40.,18.,13.),.0,29),collision).finish(.378)
    start=floor.regions[floor.grid(*routes.entry(index)[0][:2])]
    shots=[]
    def ok(what,xyz,minr=.378):
        ix=floor.grid(*xyz[:2])
        if floor.regions[ix]!=start or floor.clear[ix]<minr or start==0:
            message=f"port {index} solid={collision} bad {what} {xyz} {floor.describe(site,xyz)}"
            if verbose:
                print(message)
            else:
                raise ValueError(message)
    for name,role,pose,point,yaw in routes.actors(index):
        ok(name,point,.402)
    for i,pid,slot,point in fittings.placements(site):
        if i in site["seats"]:
            ok(pid,point,.368)
            shots.append(point)
    if len(shots)!=10:
        raise ValueError(f"wrong seat count {len(shots)}")
    points=0
    worst=9.
    local=.0
    for name,legs in routes.walk(index):
        for u,v in zip(legs,legs[1:]):
            line=clearance.Rise(name,u,v,.81,.0,.0)
            sample=line.line(.0,.041)
            rc=np.asarray([floor.grid(x,y) for x,y,z in sample]).T
            width=floor.clear[tuple(rc)]
            lowest=np.argmin(width)
            worst=min(worst,float(width[lowest]))
            ok(name,sample[lowest])
            profile=clearance.Profile(src,site,line,collision)
            for side in (-.377,.0,.377):
                q=profile.sample(side,.047)
                h=q[:,3]
                err=(h<-.162)|(h>.188)|(q[:,4]<h+2.036)
                if err.any():
                    e=q[err][:1].round(3)
                    text=f"{index} {collision} {name} off {side} at {e}"
                    if not verbose: raise ValueError(text)
                    print(text)
                points+=len(h)
                diff=float(np.max(np.abs(np.diff(h))))
                local=max(local,diff)
                if diff>.247 and not verbose:
                    raise ValueError(f"{name} step {diff}")
    return dict(seats=len(shots),probes=points,min_radius_m=round(worst,4),max_step_m=round(local,4))


def survey(directory=a.KIT,verbose=False):
    src=deck_survey.MeshDirectory(directory)
    for index in range(2):
        site=local_scene(index,src)
        for collision in (True,False):
            print(index,collision,audit_routes(index,src,site,collision,verbose),flush=True)



def vision(index,source,site,collision,verbose=False):
    picks=[
        ((a.BADGE[0],-23.744),(a.BADGE[0],a.BADGE[1]+.016,a.BADGE[2])),
        (a.CUSTOMER[:2],(*a.CLERK[:2],1.521)),
        ((-12.877,-7.626),(-12.877,-5.298,1.529)),
        ((-3.62,-6.731),(a.STAMP[0],a.STAMP[1]+.244,a.STAMP[2])),
        ((a.X,-34.79),(a.X,a.HATCH+a.SEAT[1]+.586,1.056)),
    ]
    src=Cache(source,site,collision)
    probes=0
    for origin,target in picks:
        vec=np.subtract(target[:2],origin)
        side=vec[::-1]*[-1.,1.]/np.linalg.norm(vec)
        for height in (1.44,1.57,1.754):
            for u in (-.292,.0,.292):
                eye=(*np.add(origin,u*side),height)
                hit=obstruction(src,site,eye,target,collision)
                if hit is not None:
                    message=f"blocked {index} {collision} eye={eye} point={target} at {hit}"
                    if not verbose:
                        raise ValueError(message)
                    print(message)
                probes+=1
    return probes


def loading(index,source,site,collision,verbose=False):
    def check(label,lo,hi,condition):
        lo,hi=np.array(lo),np.array(hi)
        for i,t in source.query(site,lo,hi,collision):
            pid=site["block_part_ids"][site["instances"][i][0]]
            if not condition(i,pid):
                continue
            if clearance.intersects(t,lo,hi):
                m=f"blocked {label} at {pid} port={index} collision={collision}"
                if not verbose:
                    raise ValueError(m)
                print(m)
    for y in (a.GATE,a.HATCH):
        check("door sweep",(a.X-2.801,y-.129,.046),(a.X+2.801,y+.129,2.508),
              lambda i,pid:not pid.startswith("sp01_gate"))
    check("undock",(a.X-7.285,a.HATCH-14.1,-2.513),(a.X+7.285,a.HATCH+.011,4.441),
          lambda i,pid:i<site["still"])
    # The sill is narrower and lies below the recess of the aft pressure
    # ring. It projects 21.3 cm further back than the flat loading ramp.
    check("bellows",(a.X-3.,a.HATCH,.043),(a.X+3.,a.HATCH+.224,3.85),
          lambda i,pid:i<site["still"])
    for side in (-1.,1.):
        x=a.X+side*2.19
        check("jamb",(x-.811,a.HATCH,.021),(x+.811,a.HATCH+.224,.044),
              lambda i,pid:i<site["still"])
    for yfr,yto,zlo,zhi in ((.011,-53.,-38.,4.537),(-53.,-448.,-630.,4.537)) if not index else (
            (.011,-76.,-2.587,44.),(-76.,-412.,-2.587,840.)):
        check("departure",(a.X-7.415,a.HATCH+yto,zlo),(a.X+7.415,a.HATCH+yfr,zhi),
              lambda i,pid:i<site["still"])



def pressure(source,scene):
    """A closed door blocks the capsule. It can leave in either direction
    once the door has withdrawn. The aisle beside the seat remains available.
    """
    result=[]
    for closed in (False,True):
        sample=dict(scene)
        sample["instances"]=[list(row) for row in scene["instances"]]
        if closed:
            for r in sample["instances"]:
                pid=sample["block_part_ids"][r[0]]
                if pid.startswith("sp01_gate"):
                    r[2]=a.X+math.copysign(a.CLOSED,r[2]-a.X)
        src=Cache(source,sample,True)
        floor=src.project(sample,deck_survey.Section((-10.,-39.,-1.,-22.),.0,47),True).finish(.369)
        rows=[floor.regions[floor.grid(*pt)] for pt in (
            (a.X,-24.071),(a.X,a.HATCH-1.48),(a.X+a.AISLE[0],a.HATCH+a.AISLE[1]))]
        if not all(rows) or rows[1]!=rows[2] or bool(rows[0]==rows[1])==closed:
            raise ValueError(f"boarding gate closed={closed}, islands={rows}")
        result.append(bool(rows[0]==rows[1]))
    return result


def sight(source,scene):
    """A sight cone from seated eyes through the actual front canopy, with
    the cheek shields fully raised and dropped. The horizon stays visible.
    """
    count=0
    for roll in (.0,37.,72.):
        sample=dict(scene)
        sample["instances"]=[list(row) for row in scene["instances"]]
        for r in sample["instances"]:
            pid=sample["block_part_ids"][r[0]]
            if pid=="sp01_shade":
                r[7]=roll
        src=Cache(source,sample,False)
        for h in (1.204,1.298,1.362):
            for forward in (.114,.196):
                eye=(a.X,a.HATCH+a.SEAT[1]-forward,h)
                for yaw,pitch in ((.0,.0),(.0,-33.),(15.,4.),(-15.,4.),(.0,10.)):
                    target=np.add(eye,(math.tan(math.radians(yaw))*4.,-4.,math.tan(math.radians(pitch))*4.))
                    hit=obstruction(src,sample,eye,target,False)
                    if hit is not None:
                        raise ValueError(f"blocked view ({roll},{yaw},{pitch}) {eye} at {hit}")
                    count+=1
                for side in (-1.,1.):
                    # The back of each hooded gimbal sits outside the
                    # centre sight cone. The marked face must be legible
                    # across all measured first-person eye positions.
                    gear=(a.X+.594*side,a.HATCH-10.271,1.062)
                    if obstruction(src,sample,eye,gear,False) is not None:
                        raise ValueError(f"covered dial {side} at {eye}")
                    centre=(gear[0],a.HATCH-10.341,gear[2])
                    hit=obstruction(src,sample,eye,centre,False)
                    if not hit or hit[1]!="sp01_skylark" or math.dist(hit[-1],gear)>.065:
                        raise ValueError(f"missing gimbal {side} at {eye}")
    return count

