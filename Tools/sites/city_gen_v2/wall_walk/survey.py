"""Survey exported Wall Walk geometry and every transformed approach."""
from __future__ import annotations

from functools import lru_cache
import json

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

from ....world.orbital_decks.clearance import Profile, Rise, intersects
from ....world.orbital_decks.deck_survey import MeshDirectory, Section
from ..baked_furniture import stand_points
from ..next_routes import transform, turn
from ..walkin_survey import INTERACTIONS, ROOT
from .architecture import STOPS, X, Y
from .kit import KIT
from .sites import STREET


def source(path=KIT):
    library=MeshDirectory(path)
    library.sources.update({p.stem:p for p in (ROOT/"SourceAssets/generated/arch_interior_furniture").glob("*.glb")})
    return library


def scene():
    return dict(instances=[],block_part_ids=[])


def add(s,pid,x,y,z,yaw=.0,scale=1.,pitch=.0,roll=.0):
    s["instances"].append([len(s["block_part_ids"]),0,x,y,z,yaw,pitch,roll,scale])
    s["block_part_ids"].append(pid)


def unit_scene(unit,level):
    s=scene()
    add(s,unit["parent_part_id"],0.,0.,0.)
    add(s,"pp01_salvage_car",X,Y,STOPS[level],180.)
    for p in unit["props"]:
        if p["floor_idx"]==level:
            add(s,p["part_id"],*p["local_pos"],p["yaw_deg"]-unit["yaw_deg"],p["scale"])
    for d in unit["structural_details"]:
        if d["kind"]=="medina_mount" and d["floor_idx"]==level:
            add(s,d["material"],*d["local_center"],d["local_yaw_deg"])
    return s


def partition(plan,unit):
    # Account for the loaded wall and both jambs with the slider retracted.
    wall,=unit["interior_walls"]
    door,=wall["doorways"]
    x=wall["fixed_coord"]
    half=wall["thickness_m"]*.5+.028
    y=door["center"]
    side=door["width_m"]*.5-.079
    for a,b in ((wall["span_min"],y-side),(y+side,wall["span_max"])):
        plan.mask.rectangle([plan.grid(x-half,b)[::-1],plan.grid(x+half,a)[::-1]],fill=999)
    plan.finish()


@lru_cache(maxsize=1)
def definitions():
    return {q["part_id"]:q for q in json.loads(INTERACTIONS.read_text())["props"]}


def entries(q,level):
    specs=definitions()
    for item in q["props"]:
        pid=item["part_id"]
        if item["floor_idx"]!=level or pid not in specs:
            continue
        for s in stand_points(specs[pid],item["local_pos"],item["yaw_deg"]-q["yaw_deg"],item["scale"]):
            yield pid,s


def inside(library,unit):
    hits=0
    least=20.
    for i,z in enumerate(STOPS):
        site=unit_scene(unit,i)
        activity=list(entries(unit,i))
        hits+=len(activity)
        marks=[("slider",(-2.039,5.55))] if i==1 else [("stairs",(.0,8.99))] if i==0 else []
        for collision in (False,True):
            plan=library.project(site,Section((-7.8,1.06,7.8,9.72),z,46),collision)
            if i==1:
                partition(plan,unit)
            # Player radius is .34 m. Reserve 2.3 cm of registration
            # margin and test a path from each activity to the car.
            labels,_=ndimage.label(plan.clear>=.363)
            start=labels[plan.grid(X,Y)]
            for pid,pt in activity+marks+[("landing",(X,5.562))]:
                index=plan.grid(*pt[:2])
                r=plan.clear[index]
                if labels[index]!=start or not start:
                    raise ValueError((unit["unit_id"],i,collision,pid,pt,r))
                least=min(least,r)
    return dict(slots=hits,minimum_m=round(float(least),4))


def neighbours(streets,layout):
    rows=list(streets.rows)
    parts=list(streets.parts)
    for e in layout["street_edits"]:
        rows[e["instance"]]=e["after"]
    for e in layout["houses"]:
        q=e["unit"]
        rows[e["instance"]]=[len(parts),e["base"][1],*q["origin"],q["yaw_deg"]]
        parts.append(q["parent_part_id"])
    kd=cKDTree([r[2:4] for r in rows])
    for e in layout["houses"]:
        site=scene()
        q=e["unit"]
        x,y,z=q["origin"]
        yaw=q["yaw_deg"]
        for i in sorted(kd.query_ball_point((x,y),29.)):
            row=rows[i]
            a,b=turn(row[2]-x,row[3]-y,-yaw)
            add(site,parts[row[0]],a,b,row[4]-z,row[5]-yaw,
                row[8] if len(row)>8 else 1.,row[6] if len(row)>6 else 0.,row[7] if len(row)>7 else 0.)
        yield q,site


def approach(library,streets,unit,site):
    base=unit["origin"]
    top=unit["street_sidewalk_spawn"][2]-base[2]
    rise=Rise("arcade",(.0,STREET,top),(.0,5.93,0.),2.261,.24,.10)
    largest=0.
    head=1000.
    count=0
    for collision in (True,False):
        # Measure the entire carriage sweep, including both travel stops,
        # loose exterior decorations, embedded curtain and adjacent towers.
        low=(X-1.324,Y-1.324,-.179)
        high=(X+1.324,Y+1.324,STOPS[-1]+2.99)
        for idx,t in library.query(site,low,high,collision):
            if intersects(t,low,high):
                raise ValueError(f"{unit['unit_id']} car crosses {site['block_part_ids'][idx]}")
        # Traces also pick up thin upright barriers with few or no floor
        # intersections. The lowest 20 cm contain the stepped nosings.
        low=(-.589,5.587,.192)
        high=(.589,STREET+.22,1.983)
        for idx,t in library.query(site,low,high,collision):
            if intersects(t,low,high):
                raise ValueError(f"{unit['unit_id']} arch crosses {site['block_part_ids'][idx]}")
        flight=Profile(library,site,rise,collision)
        for side in (-.438,-.146,.0,.146,.438):
            def grade(u,v):
                return streets.terrain_z(*transform(base,unit["yaw_deg"],(u,v,0.))[:2])-base[2]
            samples=flight.sample(side,.057,grade)
            deck=samples[:,3]
            n=int(np.argmax(np.abs(np.diff(deck))))
            step=float(abs(deck[n]-deck[n+1]))
            if step>.294:
                raise ValueError((unit["unit_id"],collision,side,"step",step,samples[n:n+2]))
            largest=max(largest,step)
            gaps=samples[:,4]-deck
            # The plaza mesh need not exist where the ground is bare.
            # In those cells the synthetic terrain carries the walker.
            if gaps.min()<2.005:
                j=int(gaps.argmin())
                raise ValueError((unit["unit_id"],collision,side,"headroom",samples[j],deck[j]))
            head=min(head,float(gaps.min()))
            count+=len(deck)
    return dict(max_step_m=round(largest,4),headroom_m=round(min(2.4,head),4),samples=count)


def audit(layout,streets,directory=KIT):
    lib=source(directory)
    types={}
    surveys={}
    for unit,site in neighbours(streets,layout):
        pid=unit["parent_part_id"]
        if pid not in types:
            types[pid]=inside(lib,unit)
        surveys[unit["unit_id"]]=approach(lib,streets,unit,site)
    return dict(homes=surveys,variants=types)

