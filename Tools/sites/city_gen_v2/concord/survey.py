"""Sweep the paired solids and the rendered GLBs, including both seam lines."""
from __future__ import annotations

import math

import numpy as np

from ....world.orbital_decks import deck_survey as survey
from ....world.orbital_decks.clearance import Profile, Rise
from ....world.orbital_decks.parts import KIT as ORBITAL
from ..sightlines import obstruction
from ..walkin_survey import ROOT
from .datum import GALLERY, STAIR, STATION, STREET_FRAME, here
from .promenade import ORBITAL_BAR


CAPITOL=ROOT/"SourceAssets/generated/cities/arden_meridian/mer_concord_capitol_140m.glb"


def scene(base,delta,directory):
    """The two cut ground chunks, Capitol, and all nearby legacy assets."""
    src=survey.MeshDirectory(directory)
    src.sources[CAPITOL.stem]=CAPITOL
    for suffix in ("","_c"):
        src.sources[ORBITAL_BAR+suffix]=ORBITAL/(ORBITAL_BAR+suffix+".glb")
    ids=base["block_part_ids"]+delta["block_part_ids"]
    rows=[r for i,r in enumerate(base["instances"]) if i in (14,17,33)
          or (-18.<r[2]<74. and 353.<r[3]<460. and -1.<r[4]<20.)]
    rows+=delta["instances"]
    return src,dict(block_part_ids=ids,instances=rows)


def approaches(base,delta):
    arrivals=[v["arrival"] for v in base["high_line"]["transfers"] if v["to"]=="capitol"
              and math.dist(v["arrival"],STATION[:3])<13.]
    if not arrivals:
        raise ValueError("Missing Concord gate arrival")
    for i,point in enumerate({tuple(v) for v in arrivals}):
        yield Rise(f"station_exit_{i}",point,here(STATION,.0,-12.685,-.026),1.27,.0,.0)
    yield Rise("station_stairs",here(STATION,.0,-12.685,-.026),here(STREET_FRAME,.0,-19.685),2.74,.26,.5)
    for r in delta["walk_paths"]:
        yield Rise(r["name"],*r["points"],.918,.0,.0)
    # Traverse every seam at the balcony edge and both highway approaches.
    for x in (-2.96,2.96,.0):
        yield Rise(f"balcony_{x}",here(STAIR,x,-35.,GALLERY-STAIR[2]),
                   here(STAIR,x,-39.4,GALLERY-STAIR[2]),1.1,.0,.0)


def columns(point,radius):
    class Spot:
        def line(self,side,pitch):
            rings=[point]
            for r in (radius*.57,radius):
                for i in range(29):
                    a=i*math.tau/29.
                    rings.append((point[0]+r*math.cos(a),point[1]+r*math.sin(a),point[2]))
            return np.array(rings)
    return Spot()


def check(sample,name,head=2.04):
    z,floor,roof=sample[:,2],sample[:,3],sample[:,4]
    diff=np.r_[.0,np.abs(np.diff(floor))]
    err=(floor<-50.)|(diff>.296)|(roof-floor<head)|(np.abs(floor-z)>.27)
    if np.any(err):
        raise ValueError(f"{name} invalid XYZ, floor, next ceiling, instance {sample[err][:3]}")
    return float(diff.max()),float(min(2.4,(roof-floor).min()))


def views(src,site,delta):
    """Protect the arrival view and the lines from customers to both staff."""
    seen=0
    def clear(start,end,collision):
        nonlocal seen
        hit=obstruction(src,site,start,end,collision)
        if hit is not None:
            raise ValueError(f"Blocked Atlas Walk view at {hit}, collision={collision}")
        seen+=1
    def eye(name):
        return np.add(delta["player_spots"]["concord_"+name]["point"],[.0,.0,1.629])
    # A rectangle just in front of the mural, seen from the bridge.
    for x in (30.,32.32,35.):
        for z in (14.,16.382,19.):
            clear(eye("landing"),(x,380.59,z),False)
    for spot,role in (("news","trader"),("sundial","bartender")):
        actor,=[q["point"] for q in delta["npc_spots"] if q["role"]==role]
        for z in (1.461,1.581,1.69):
            for collision in (True,False):
                clear(eye(spot),np.add(actor,[.0,.0,z]),collision)
    return seen


def verify(base,delta,directory):
    src,site=scene(base,delta,directory)
    points=chief=0
    max_step=.0
    min_clear=2.4
    road=10.
    for collision in (True,False):
        for rise in approaches(base,delta):
            profile=Profile(src,site,rise,collision)
            for side in (-.408,-.214,.0,.214,.408):
                sample=profile.sample(side)
                step,height=check(sample,f"{rise.name} {side} collision={collision}")
                points+=len(sample)
                max_step=max(max_step,step)
                min_clear=min(min_clear,height)
        for obj in delta["npc_spots"]+list(delta["player_spots"].values()):
            sample=Profile(src,site,columns(obj["point"],.397),collision).sample()
            step,height=check(sample,f"{obj['note']} collision={collision}")
            chief+=len(sample)
            max_step=max(max_step,step)
            min_clear=min(min_clear,height)
        # Strip over all four lanes. Include deck girders and end piers.
        for _,t in src.query(site,(12.5,390.08,4.88),(24.,409.92,20.),collision):
            over=(t.max(axis=1)[:,1]>=390.08)&(t.min(axis=1)[:,1]<=409.92)&(t.max(axis=1)[:,2]>4.88)
            over &= (t.max(axis=1)[:,0]>=12.5)&(t.min(axis=1)[:,0]<=24.)
            if np.any(over):
                road=min(road,float(t[over,:,2].min()-3.715))
    if road<4.78:
        raise ValueError(f"Bridge underside {road:.2f} m above the highway")
    return dict(route_samples=points,stationary_samples=chief,max_step_m=round(max_step,4),
                sightlines=views(src,site,delta),
                min_clearance_m=round(min_clear,4),highway_clearance_m=round(road,4))

