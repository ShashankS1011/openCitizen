"""Verify the precise Spice Pier seam, passenger route, seats, lift and ship volumes."""
from __future__ import annotations

import math

import numpy as np
from scipy import ndimage

from ....world.orbital_decks import clearance, deck_survey, fittings
from ....world.orbital_decks.parts import KIT as ORBITAL
from ..concord.survey import columns
from ..sightlines import obstruction
from .layout import walk_route
from .plan import (BAR, BASE, BERTHS, CAB, CAR_X, CAR_YAW, DECK, FLOORS, FRAME, KIOSK,
                   LOFT, MAIN_Y, PIER_Y, SCREEN, reader)


def local(p):
    a=math.radians(FRAME[3])
    c,s=math.cos(a),math.sin(a)
    x,y,h=np.subtract(p,FRAME[:3])
    return tuple(round(v,4) for v in (x*c+y*s,y*c-x*s,h))


def row(r):
    return [*r[:2],*local(r[2:5]),r[5]-FRAME[3],*(r[6:] if len(r)>6 else (.0,.0,1.))]


def scene(base,layer,directory):
    ids=layer["block_part_ids"][:]+[CAB]
    rows=[row(r) for r in layer["instances"]]
    for r in base["instances"]:
        x,y,_=local(r[2:5])
        pid=base["block_part_ids"][r[0]]
        # The host ground is a set of 900 m chunks. Include neighbours
        # over the sea even if their pivots sit outside the additions.
        margin=912. if pid.startswith("meridian_next_chunk_") else 142.
        if not (-537.-margin<x<138.+margin and -369.-margin<y<17.+margin):
            continue
        if pid not in ids:
            ids.append(pid)
        rows.append([ids.index(pid),*row(r)[1:]])
    src=deck_survey.MeshDirectory(directory)
    for suffix in ("","_c"):
        src.sources[BAR+suffix]=ORBITAL/(BAR+suffix+".glb")
    return src,dict(block_part_ids=ids,instances=rows)


class View:
    """Index once per variant. Many neighbouring traces use the same pieces."""
    def __init__(self,src,site,collision):
        self.collision=collision
        self.ids=site["block_part_ids"]
        self.rows=[]
        self.src=src
        for i,t in src.query(site,(-537.,-369.,-2.),(138.,17.,274.),collision):
            self.add(i,t)

    def add(self,i,t):
        lo,hi=t.min(axis=(0,1)),t.max(axis=(0,1))
        self.rows.append((i,t,lo,hi))

    def query(self,site,lo,hi,collision=True,skip=()):
        assert self.collision==collision
        for i,t,mn,mx in self.rows:
            if mx[0]<lo[0] or mx[1]<lo[1] or mx[2]<lo[2] or min(
                    hi[0]-mn[0],hi[1]-mn[1],hi[2]-mn[2])<0.:
                continue
            if i not in skip:
                yield i,t

    project=deck_survey.MeshDirectory.project


def volumes(src,site):
    solids=[]
    for row in site["pads"]:
        x,y,z=local(row["centre"])
        length,width=row["size_m"]
        # Include the path of the largest supported ship from the seaward
        # approach point across the whole deck and vertically to 250 m.
        solids.append((row["name"],(x-width*.5,y-203.,z+.097),
                       (x+width*.5,y+length*.5,z+row["clear_height_m"])))
        # A free sightline through the LCD to the passenger and enough
        # space to hold a 68 by 92 cm diegetic display on its front.
        x,y,z=local(row["terminal_centre"])
        solids.append((row["name"]+" panel",(x-.005,y-.34,z-.46),(x+1.731,y+.34,z+.46)))
    solids.append(("moving car",(CAR_X-1.469,-2.04,BASE-.275),(CAR_X+1.456,2.04,LOFT+3.031)))
    for key,lo,hi in solids:
        for i,t in src.query(site,lo,hi,src.collision):
            if clearance.intersects(t,lo,hi):
                raise ValueError(f"{key} binding at {i}. Collision={src.collision}")


def detailed_routes(layer):
    yield from walk_route()
    detour=layer["detour"]
    a,_,c=detour["turn"]
    yield "lower_ferry",[local(a),local(detour["replacement"]),local(c)]
    # At a landing the rig is open. Trace three lines all the way through
    # the portal and include the 6 mm seam between moving and fixed floors.
    for i,z in enumerate(FLOORS):
        yield f"lift_{i}",[(CAR_X,.0,z),(-60.28,.0,z)]
    for x in BERTHS:
        yield f"arrival_{x}",[(x,-48.48,DECK),(x,-57.37,DECK),(x,PIER_Y,DECK)]
    yield "gate",[(BERTHS[-1],-56.,DECK),(BERTHS[-1],-45.769,DECK),(BERTHS[-1]+2.036,-45.769,DECK)]
    yield "return",[(-57.392,-18.37,DECK),(-56.146,-22.53,DECK)]


def visit(src,site,layer,verbose):
    runs=points=0
    step=.0
    head=float("inf")
    errors=[]
    def inspect(name,sample):
        nonlocal step,head
        h=sample[:,3]
        jump=np.r_[.0,np.abs(np.diff(h))]
        clearance_m=sample[:,4]-h
        err=(h<-2.)|(jump>.296)|(clearance_m<2.042)|(np.abs(h-sample[:,2])>.27)
        if np.any(err):
            errors.append(name)
            msg=f"{name} collision={src.collision} bad XYZ, floor, roof, row {sample[err][:2].round(4)}"
            if verbose:
                if len(errors)<21:
                    print(msg)
            else:
                raise ValueError(msg)
        step=max(step,float(jump.max()))
        # Profile only includes geometry up to 2.4 metres over the line.
        head=min(head,float(np.minimum(clearance_m,sample[:,2]+2.4-h).min()))
    for label,route in detailed_routes(layer):
        for i,(a,b) in enumerate(zip(route,route[1:])):
            r=clearance.Rise(label,a,b,1.,.0,.0)
            profile=clearance.Profile(src,site,r,src.collision)
            for offset in (-.387,.0,.387):
                data=profile.sample(offset,.095 if a[2]==b[2] else .051)
                inspect(f"{label}_{i} {offset}",data)
                runs+=len(data)
    for item in layer["npc_spots"]+list(layer["player_spots"].values())+layer["transfers"]:
        p=local(item.get("point",item.get("arrival")))
        data=clearance.Profile(src,site,columns(p,.377),src.collision).sample()
        inspect(item.get("note",item.get("label")),data)
        points+=len(data)
    return dict(circuit_samples=runs,stationary_samples=points,max_step_m=round(step,4),
                min_head_m=round(head,4),faults=len(errors))


STAFF_ROOM=.25


def activity(src,site,layer,verbose,*,bar_slots=None):
    """Check both sides of the chairs and the real service points."""
    posts=[local(p["point"]) for p in layer["npc_spots"]]
    # Exclude the host's furniture and the intentionally exclusive ticket
    # kiosks. ASpaceSite reserves these readers for the transit service.
    data=dict(site,instances=site["instances"][:len(layer["instances"])])
    entries=[u for u in fittings.placements(data) if u[1]!=KIOSK]
    if bar_slots is not None:
        entries=[u for u in entries if u[1]!=BAR or u[2]["slot_name"] in bar_slots]
    checked=0
    seats=0
    errors=0
    groups=[
        ((-68.,-24.5,-41.,12.5),z,(-59.,.0)) for z in FLOORS]
    for a in (-494.,-398.,-302.,-206.,-110.,-14.,82.):
        groups.append(((a-4.,-51.,a+100.,-27.),DECK,(a+4.,MAIN_Y)))
    for x in BERTHS:
        groups.append(((x-59.,-108.,x+59.,-52.),DECK,(x,-56.)))
    waiting=list(entries)
    waiting+=[(-1,"post",None,p) for p in posts]
    for (x0,y0,x1,y1),z,start in groups:
        check=[q for q in waiting if x0+.59<q[3][0]<x1-.59 and y0+.41<q[3][1]<y1-.41 and abs(q[3][2]-z)<.34]
        if not check:
            continue
        plan=src.project(site,deck_survey.Section((x0,y0,x1,y1),z,17),src.collision)
        regions,_=ndimage.label(plan.clear>=.362)
        first=regions[plan.grid(*start)]
        if first==0:
            raise ValueError(f"Blocked public entrance {start}")
        for item in check:
            i,pid,key,pos=item
            cell=plan.grid(*pos[:2])
            # Whoever takes the bar's own place stands still behind the counter.
            desc=plan.describe(site,pos)
            staff=(key and key["slot_name"]=="bartender_station" and isinstance(desc,tuple)
                   and desc[1]>=STAFF_ROOM and desc[2]!="-")
            if regions[cell]!=first and not staff:
                errors+=1
                message=f"Blocked {pid} {i} at {pos}: {plan.describe(site,pos)}"
                if verbose:
                    print(message)
                else:
                    raise ValueError(message)
            checked+=1
            seats+=int(bool(key and key.get("seat_hip_local_m")))
            waiting.remove(item)
    if waiting:
        raise ValueError(f"Untraced activities {[(x[0],x[1],x[3]) for x in waiting]}")
    return dict(seats=seats,activities=checked,staff=len(posts),errors=errors)


def service_sightlines(src,site,layer):
    """Check desk faces, flight boards, reader faces and lift call screens."""
    count=0
    def verify(label,a,b):
        nonlocal count
        hit=obstruction(src,site,a,b,src.collision)
        if hit is not None:
            raise ValueError(f"Hidden {label} at {hit}, collision={src.collision}")
        count+=1
    for who,slot in ((0,"office"),(4,"lantern")):
        floor=local(layer["player_spots"]["quay_"+slot]["point"])
        staff=local(layer["npc_spots"][who]["point"])
        for z in (1.461,1.581,1.69):
            verify(slot,np.add(floor,[.0,.0,1.629]),np.add(staff,[.0,.0,z]))
    for i,x in enumerate(BERTHS):
        k,y,h=reader(i)
        # Stop in front of the plastic keyguard. The interact origin
        # itself is 32 cm in from the outer edge of a ticket machine.
        verify("outbound",(-62.853,y,h+1.62),(k+.672,y,h+1.379))
        verify("return",(x+2.036,-45.769,DECK+1.62),(x+3.572,-45.769,DECK+1.379))
        verify("hangar",(x-1.978,-46.325,DECK+1.62),(x+SCREEN[0],SCREEN[1],DECK+SCREEN[2]))
        verify("boarding",(x-1.587,-43.649,DECK+1.62),(x-3.973,-43.649,DECK+1.56))
    for h,panel in zip(FLOORS,layer["elevators"][0]["call_panels"]):
        verify("call",(-61.37,.0,h+1.62),local(panel["pos"]))
    return count


def audit(base,layer,directory,verbose=False,*,fitted_bar=None):
    src,s=scene(base,layer,directory)
    bar_slots=None
    if fitted_bar is not None:
        # The service counter keeps its furniture identity. Swap the
        # actual geometry as well as retaining only the fitted seats.
        replacement,bar_slots=fitted_bar
        for suffix in ("","_c"):
            src.sources[BAR+suffix]=src.sources[replacement+suffix]
    checks={}
    for collision in (True,False):
        view=View(src,s,collision)
        if verbose:
            try:
                volumes(view,layer)
            except ValueError as exc:
                print(exc)
        else:
            volumes(view,layer)
        # Same car geometry at each docked position, after the full sweep.
        cab=s["block_part_ids"].index(CAB)
        for j,z in enumerate(FLOORS):
            asset=src.sources[CAB+"_c" if collision else CAB]
            view.add(-10-j,deck_survey.local_triangles(asset,[cab,0,CAR_X,.0,z,CAR_YAW]))
        if collision:
            checks.update(activity(view,s,layer,verbose,bar_slots=bar_slots))
        result=visit(view,s,layer,verbose)
        result["sightlines"]=service_sightlines(view,s,layer)
        checks["collision" if collision else "visual"]=result
        del view
    return checks

