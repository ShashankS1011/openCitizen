"""Collision, headroom, nearby seating and the handoff from behind the bar."""
from __future__ import annotations

import math

import numpy as np

from ....world.orbital_decks.parts import BAR as ORIGINAL_BAR
from ....world.orbital_decks import clearance as cc, deck_survey as ds, fittings
from ..concord.survey import columns
from ..sightlines import obstruction
from . import housing, layout, shops
from .plan import (ALLEY, CAFE, CAPITOL, CLINIC, CLOCK_1, CLOCK_2, DECK, LAND, LOFT, NOODLE,
                   PRIZE, START, STATION, TIME_CARD, X, centre)


def zones():
    yield (-391.,716.,15.5),(-332.,790.,32.)
    for x,y,h,_ in (CAFE,CLINIC,CAPITOL):
        yield (x-12.,y-13.,h-.58),(x+12.,y+2.83,h+4.11)


def scene(base,layer):
    """Include the 900 m ground chunks well outside a station's pivot."""
    ids=layer["block_part_ids"][:]
    rows=[r[:]for r in layer["instances"]]
    regions=list(zones())
    for r in base["instances"]:
        pid=base["block_part_ids"][r[0]]
        margin=827. if pid.startswith("meridian_next_chunk_") else 73.
        if not any(lo[0]-margin<r[2]<hi[0]+margin and lo[1]-margin<r[3]<hi[1]+margin for lo,hi in regions):
            continue
        if pid not in ids:
            ids.append(pid)
        rows.append([ids.index(pid),*r[1:]])
    return dict(block_part_ids=ids,instances=[r if len(r)==9 else [*r,.0,.0,1.]for r in rows])


class Index:
    """Query triangles at the actual instanced scale and yaw for each room."""
    def __init__(self,site,src,collision):
        self.collision=collision
        self.spans=[]
        for lo,hi in zones():
            for i,t in src.query(site,lo,hi,collision):
                mn,mx=t.min(axis=1),t.max(axis=1)
                ok=np.all((mn<=hi)&(mx>=lo),axis=1)
                if np.any(ok):
                    self.spans.append((i,t[ok],mn[ok],mx[ok],mn[ok].min(axis=0),mx[ok].max(axis=0)))

    def query(self,site,lo,hi,collision=True,skip=()):
        assert self.collision==collision
        for i,t,mn,mx,a,b in self.spans:
            if i in skip or np.any(a>hi) or np.any(b<lo):
                continue
            valid=(mn[:,0]<=hi[0])&(mn[:,1]<=hi[1])&(mn[:,2]<=hi[2])&(
                  mx[:,0]>=lo[0])&(mx[:,1]>=lo[1])&(mx[:,2]>=lo[2])
            if np.any(valid):
                yield i,t[valid]


def standing(site,layer):
    for p in layer["npc_spots"]+list(layer["player_spots"].values())+[e["replacement"] for e in layer["staff_updates"]]:
        yield p["note"],p["point"],.371
    ids=[ORIGINAL_BAR if pid==layout.BAR else pid for pid in site["block_part_ids"]]
    for i,pid,slot,entry in fittings.placements(dict(block_part_ids=ids,instances=site["instances"][:len(layer["instances"])])):
        if pid==ORIGINAL_BAR and slot["slot_name"]=="bar_stool_1":
            continue
        if pid!=layout.CARD:
            # Staff stand still in the gap behind the counter.
            radius=.25 if slot["slot_name"]=="bartender_station" else .351
            yield f"{i}_{pid}_{slot['slot_name']}",entry,radius


def circle(centre):
    class Stops:
        def line(self,side,pitch):
            points=columns(centre,.358).line(side,pitch)
            # A footprint can span the first two risers at a landing.
            # Compare the contacts against the sloped walk line, then
            # measure each tread-to-tread delta independently.
            if abs(centre[0]-X)<1.09 and centre[1]>=START-.001:
                levels=np.asarray(list(layout.climb()))
                points[:,2]=np.interp(points[:,1],levels[:,1],levels[:,2])
            return points
    return Stops()


def running_lane():
    """The right-hand 88 cm offset through the steps and both approaches in #166."""
    return [(-365.444,725.99,LAND),(X+.88,726.396,LAND),*[(x+.88,y,z) for x,y,z in layout.climb()],
            (X+.88,781.53,ALLEY),(-354.39,781.53,23.67)]


def clear(ref,site,layer,verbose):
    points=legs=errors=0
    step=.0
    head=10.
    def inspect(label,a):
        nonlocal errors,head,step,points
        points+=len(a)
        h=a[:,3]
        hole=(h<-40.)|(np.abs(a[:,2]-h)>.27)
        diff=np.r_[.0,np.abs(np.diff(h))]
        clearance=np.minimum(a[:,4],a[:,2]+2.4)-h
        issue=hole|(diff>.296)|(clearance<2.032)
        if issue.any():
            errors+=1
            sample=a[issue][0]
            k=int(sample[-1])
            name=site["block_part_ids"][site["instances"][k][0]] if k>=0 else "ground"
            message=f"{label} collision={ref.collision} {name}, XYZ, floor, roof, row {sample.round(4)}"
            if not verbose:
                raise ValueError(message)
            if errors<21:
                print(message,flush=True)
            return
        head=min(head,float(clearance.min()))
        step=max(step,float(diff.max()))
    for name,path in (*layout.trails(),*layout.visits(layer),('running_lane',running_lane())):
        for j,p in enumerate(path):
            inspect(f"{name} vertex {j}",cc.Profile(ref,site,circle(p),ref.collision).sample())
        for i,(a,b) in enumerate(zip(path,path[1:])):
            r=cc.Rise(name,a,b,.924,.0,.0)
            test=cc.Profile(ref,site,r,ref.collision)
            legs+=1
            for bias in (-.386,.0,.386):
                inspect(f"{name} {i} {bias}",test.sample(bias,.052))
    for name,p,radius in standing(site,layer):
        inspect(name,cc.Profile(ref,site,columns(p,radius),ref.collision).sample())
        legs+=1
    return dict(faults=errors,legs=legs,samples=points,max_step_m=round(step,4),head_m=round(head,4))


def sights(ref,site,layer,verbose):
    good=errors=0
    def see(label,eye,target):
        nonlocal good,errors
        hit=obstruction(ref,site,eye,target,ref.collision)
        if hit is not None:
            errors+=1
            message=f"{label} collision={ref.collision} hit {hit}"
            if not verbose:
                raise ValueError(message)
            if errors<16:
                print(message)
        else:
            good+=1
    pairs=[("baker",centre(CAFE,.623,1.071),centre(CAFE,*layout.BAKER)),
           ("clinic",centre(CLINIC,-1.063,.311),centre(CLINIC,*layout.MEDIC)),
           ("agent",centre(CAPITOL,layout.AGENT[0],-7.748),centre(CAPITOL,*layout.AGENT)),
           ("neon",centre(STATION,layout.AGENT[0],-7.748),centre(STATION,*layout.AGENT)),
           ("kitchen",(-350.957,782.614,23.67),NOODLE),
           ("balcony",(-351.901,735.696,LOFT),(-350.08,735.696,LOFT)),
           ("records",(-352.143,738.041,layout.BALCONY),(-350.158,738.219,layout.BALCONY)),
           ("lanterns",(-367.449,730.8,LAND),(layout.WEST,730.8,LAND))]
    for name,p,h in pairs:
        if math.dist(p,h)>2.72:
            raise ValueError(f"Distant host {name}")
        for z in (1.45,1.563,1.696):
            see(name,np.add(p,(.0,.0,1.627)),np.add(h,(.0,.0,z)))
    for name,p,target in (("departure",centre(STATION,1.82,-9.659,-.024),TIME_CARD[:3]),
                          ("prize",(-351.305,782.622,23.67),PRIZE[:3]),
                          ("steps",(X-3.,START-1.69,LAND),CLOCK_1),
                          ("bridge",(X,751.21,DECK),CLOCK_2)):
        see(name,np.add(p,(.0,.0,1.627)),target)
    return dict(sightlines=good,blocked=errors)


def tops(ref,site,layer):
    """Bracket the actual cup travel from all three shelves to the guest."""
    count=0
    for r in layer["instances"]:
        if layer["block_part_ids"][r[0]]!=layout.HANDOFF:
            continue
        frame=tuple(r[2:6])
        work=centre(frame,.0,.35)
        staff=layer["npc_spots"]+[v["replacement"]for v in layer["staff_updates"]]
        owner,=[u for u in staff if u["role"]=="bartender" and math.dist(u["point"],work)<.03]
        if owner["pose"]!="serve":
            raise ValueError("Counter is missing its dedicated server")
        # Right in the reflected site frame is -X for a worker facing -Y.
        pickup=centre(frame,-.144,-.805,1.08)
        for i in range(3):
            a=centre(frame,-.106-.109*i,-.2235,1.08)
            profile=cc.Profile(ref,site,cc.Rise("handoff",a,pickup,.11,.0,.0),ref.collision)
            for dx in (-.035,.0,.035):
                trace=profile.sample(dx,.03)
                if np.any(np.abs(trace[:,3]-trace[:,2])>.003) or np.any(trace[:,4]-trace[:,3]<.22):
                    raise ValueError(f"Uneven or obstructed serving edge at {r}")
                count+=len(trace)
        guest=centre(frame,-.115,-1.465,1.08)
        if math.dist(guest,pickup)>.754:
            raise ValueError("Cup is out of reach")
    return count


def audit(base,layer,directory,verbose=False):
    source=ds.MeshDirectory(directory)
    site=scene(base,layer)
    stats={}
    for collision,name in ((True,"collision"),(False,"visual")):
        ref=Index(site,source,collision)
        outcomes=clear(ref,site,layer,verbose)
        outcomes.update(sights(ref,site,layer,verbose))
        outcomes["cup_samples"]=tops(ref,site,layer)
        stats[name]=outcomes
    return stats

