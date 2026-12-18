"""Replay the authored walks and every smart-object stand on exported faces.

The tests use the live terrace height field, both sides of the old shell,
the original street furniture, the optional craft and wind layers, and the
room props. Run visual triangles and the lower-cost collision pairs separately.
"""
from __future__ import annotations

import json

import numpy as np

from ....world.orbital_decks.clearance import Profile, Rise, intersects
from ....world.orbital_decks.deck_survey import corners, local_triangles
from ..kharis_craft import homes, survey, build as craft
from ..kharis_windworks import build as wind, clearance
from ..rain_house.survey import Street
from ..rain_house import plan as rain
from ..wall_walk.survey import source
from ..walkin_survey import ROOT
from .make import unit, turn

XY0=(-6.91,-17.81,-1.44)
XY1=(13.16,6.64,8.04)


def scene(seats, plan, directory):
    files=source(directory).sources
    records=[]

    def add(name, row, original=False):
        xyz=seats.local(row[2:5])
        local_row=[0,0,*xyz,row[5]-seats.yaw,*row[6:]]
        records.append((name,local_row,original))

    xs=survey.survey()
    cuts={r["index"] for r in plan["cuts"]}
    centre=np.asarray(seats.origin)
    lo=centre+(-17.,-22.,-2.)
    hi=centre+(17.,8.,8.)
    near=np.flatnonzero(np.all((xs.high>=lo)&(xs.low<=hi),axis=1))
    for index in near:
        if index in cuts:
            continue
        r=xs.rows[index]
        pid=xs.ids[r[0]]
        if pid in clearance.SCALES and np.ndim(r[8] if len(r)==9 else 1.)==0:
            r=clearance._calibrated(pid,r,float(corners(xs.files[r[0]])[0,:,2].min()))
        add(pid,r,True)
    for path in (craft.OUT,wind.OUT):
        if path.is_file():
            layer=json.loads(path.read_text())
            for j,r in enumerate(layer["instances"]):
                if not np.all((r[2:5]>=lo-7.)&(r[2:5]<=hi+7.)):
                    continue
                if "mounts" in layer:
                    anchor=layer["anchors"][layer["mounts"][j]]
                    if len(anchor)>8:
                        r=[*r,.0,.0,anchor[8]]
                add(layer["block_part_ids"][r[0]],r,True)
    for r in plan["instances"]:
        add(plan["block_part_ids"][r[0]],r)
    for group in plan["full_shells"]:
        for v in group["props"]:
            add(v["part_id"],[0,0,*v["world_pos"],v["yaw_deg"],0.,0.,v["scale"]])
    return records,files


class Section:
    def __init__(self, records, files, collision, seats):
        self.names=[]
        self.sections=[]
        self.collision=collision
        terrain=Street(homes.catalog()[0])
        def floor(x,y):
            p=seats.world((x,y,.0))
            return terrain.terrain_z(*p[:2])-p[2]
        self.floor=floor
        for name,row,older in records:
            target=files[name+"_c"] if collision and name+"_c" in files else files[name]
            # Keep the full transformed envelope of every large instance near
            # the court. This also catches neighbouring walls crossing an edge.
            v=corners(target)[0]
            bounds=v @ clearance.rotation(row).T+row[2:5]
            if np.any(bounds.max(0)<XY0) or np.any(bounds.min(0)>XY1):
                continue
            t=local_triangles(target,row)
            mn,mx=t.min(1),t.max(1)
            ok=np.all((mx>=XY0)&(mn<=XY1),axis=1)
            if not np.any(ok):
                continue
            self.names.append(name)
            self.sections.append((len(self.names)-1,t[ok],mn[ok],mx[ok],
                                  mn[ok].min(0),mx[ok].max(0),older))

    def query(self, scene, lo, hi, collision=False, added=False):
        for i,t,mn,mx,low,high,older in self.sections:
            if (added and older) or np.any(hi<low) or np.any(lo>high):
                continue
            ok=(mn[:,0]<=hi[0])&(mx[:,0]>=lo[0])&(mn[:,1]<=hi[1])&(mx[:,1]>=lo[1])&(
                mn[:,2]<=hi[2])&(mx[:,2]>=lo[2])
            if np.any(ok):
                yield i,t[ok]

    def sweep(self, start, end, radius=.367, head=2.016, heel=.223, added=False):
        # The box is sheared along the grade. Horizontal and almost vertical
        # faces count in the test even when a downward sample could miss.
        a,b=np.asarray(start),np.asarray(end)
        delta=b-a
        span=np.linalg.norm(delta[:2])
        f=unit([*delta[:2],0.]) if span>1.e-5 else np.array([1.,0.,0.])
        z=np.array([0.,0.,1.])
        matrix=np.stack([f,np.cross(z,f),z-f*(delta[2]/max(span,1.e-5))])
        lo=np.minimum(a,b)-[radius,radius,.1]
        hi=np.maximum(a,b)+[radius,radius,head+.26]
        back=radius if span<.001 else .001
        for i,t in self.query(None,lo,hi,added=added):
            q=(t-a) @ matrix.T
            if intersects(q,(-back,-radius,heel),(span+back,radius,head)):
                yield self.names[i]


def existing_routes(seats):
    base,units,_=homes.catalog()
    guild=json.loads(rain.DATA.read_text())
    xs=survey.survey()
    for source in (clearance._routes(base,units,guild),clearance._sockets(xs.rows,xs.ids)):
        for a,b,r,h in source:
            x,y=seats.local(a),seats.local(b)
            if np.any(np.maximum(x,y)+[r,r,h]<XY0) or np.any(np.minimum(x,y)-[r,r,.0]>XY1):
                continue
            yield x,y,r,h


def validate(seats, plan, directory, verbose=False):
    records,files=scene(seats,plan,directory)
    slots={p["part_id"]:p["slots"] for p in json.loads(
        (ROOT/"Content/Animation/SmartObjects/prop_interaction_registry.json").read_text())["props"]}
    result=[]
    protected=list(existing_routes(seats))
    failed=[]
    for collision in (True,False):
        d=Section(records,files,collision,seats)
        count=0
        worst=0.
        head=5.
        max_dev=.0
        for path in plan["walk_paths"]:
            start,end=map(seats.local,path["points"])
            name=path["name"]
            hits=set(d.sweep(start,end))
            if hits:
                failed.append((name,"sides",collision,sorted(hits)))
            rise=Rise(name,start,end,1.,0.,0.)
            ext=np.concatenate([rise.line(side,.34) for side in (-.53,.53)])
            lo=ext.min(0)-[.1,.1,.52]
            hi=ext.max(0)+[.1,.1,2.4]
            profile=Profile(d,None,rise,collision) if next(d.query(None,lo,hi),None) is not None else None
            for side in (-.345,0.,.345):
                if profile:
                    q=profile.sample(side,.044,d.floor)
                else:
                    q=np.array([[x,y,z,d.floor(x,y),1000.,-1] for x,y,z in rise.line(side,.044)])
                step=np.r_[0.,np.abs(np.diff(q[:,3]))]
                height=q[:,4]-q[:,3]
                dev=np.abs(q[:,3]-q[:,2])
                count+=len(q)
                err=np.maximum.reduce([2.005-height,dev-.252,step-.224])
                ix=err.argmax()
                if err[ix]>0.:
                    owner=int(q[ix,5])
                    failed.append((name,side,collision,d.names[owner] if owner>=0 else "-",
                                   q[ix].round(3).tolist(),round(step[ix],3)))
                worst=max(worst,np.max(step))
                max_dev=max(max_dev,np.max(dev))
                head=min(head,np.min(height))
        for x,y,r,h in protected:
            hits=set(d.sweep(x,y,r,h,.17 if h>1.2 else .0,added=True))
            if hits:
                failed.append(("existing route",x,collision,sorted(hits)))
        places=0
        for u in plan["full_shells"]:
            for prop in u["props"]:
                name=prop["part_id"]
                m=turn(prop["yaw_deg"]-seats.yaw)
                pos=seats.local(prop["world_pos"])
                for slot in slots.get(name,()):
                    at=pos+m @ slot["entry_stand_local_m"]
                    hits=set(d.sweep(at,at,.334,1.966,.128))
                    if hits:
                        failed.append((name,slot["slot_name"],collision,sorted(hits)))
                    places+=1
        for name,mark in plan["player_spots"].items():
            at=seats.local(mark["point"])
            hits=set(d.sweep(at,at,.383))
            if hits:
                failed.append((name,"standing",collision,sorted(hits)))
        result.append(dict(collision=collision,parts=len(d.sections),samples=count,places=places,protected=len(protected),
                           head=round(float(head),4),step=round(float(worst),4),
                           deviation=round(float(max_dev),4)))
    if verbose:
        for item in failed:
            print(*item)
        print(result)
    if failed:
        raise ValueError(f"{len(failed)} accessibility failures, first {failed[:3]}")
    return result
