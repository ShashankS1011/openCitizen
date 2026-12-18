"""Overlay Tern House in the original hotel's exact street frame.

The site keeps the same block, resident and interior indices. Replacing one
address must not silently re-key any other occupancy, save or street door.
"""
from __future__ import annotations

import hashlib
import json
import math

from . import kit,plan,routes,quay


def rotate(x,y,a):
    angle=math.radians(a)
    return x*math.cos(angle)-y*math.sin(angle),x*math.sin(angle)+y*math.cos(angle)


def heading(angle):
    return [*(round(x,6) for x in rotate(1.,.0,angle)),.0]


def at(frame,p):
    x,y=rotate(*p[:2],frame[-1])
    return [round(u+v,5) for u,v in zip(frame,(x,y,p[2]))]


def relative(frame,p):
    dx,dy,z=[a-b for a,b in zip(p,frame)]
    return (*rotate(dx,dy,-frame[-1]),z)


def hosts(base):
    src=json.loads(plan.INTERIORS.read_text())
    units=[j for j in src["full_shells"] if j["parent_part_id"]==plan.TARGET]
    if len(units)!=17 or units[0]["unit_id"]!=plan.LOBBY:
        raise ValueError("Missing original lobby or changed number of hotels")
    # District chunk insertion moved the older instance array by 33 rows.
    # The stable interior IDs have not changed. Match the entire frame instead.
    shells={tuple(row[2:6]):i for i,row in enumerate(base["instances"]) if
            len(row)==6 and base["block_part_ids"][row[0]]==plan.TARGET}
    for index,unit in enumerate(units):
        frame=(*unit["origin"],unit["yaw_deg"])
        if frame not in shells or tuple(unit["flush_street_doorway"]["local_pos"])!=plan.ENTRANCE:
            raise ValueError("Original hotel address moved at "+unit["unit_id"])
        i=shells.pop(frame)
        row=base["instances"][i]
        yield index,i,unit,tuple(row[2:6])


def rooms():
    def room(uid,kind,floor,left,front,right,back):
        z=floor*plan.HEIGHT
        return dict(room_id=uid,role=kind,floor_idx=floor,is_subterranean=False,
                    local_aabb=[left,front,z,right,back,round(z+3.831,4)])
    yield room("reception","hotel",0,-3.831,-8.828,4.211,1.36)
    yield room("breakfast","diner",0,-9.731,-8.713,-3.831,1.36)
    yield room("club","lounge",0,4.211,-8.713,9.731,1.36)
    yield room("kitchen","kitchen",0,-9.731,3.617,-4.11,8.717)
    yield room("linen","laundry",0,-4.11,3.617,5.265,8.717)
    yield room("library","reading_room",1,-9.731,3.617,5.265,8.717)
    yield room("photo","studio",2,-9.731,3.617,5.265,8.717)
    for floor in range(3):
        yield room(f"landing_{floor}","corridor",floor,-9.731,1.36,9.731,3.617)
        yield room(f"stair_{floor}","stairs",floor,5.265,3.617,9.731,8.717)
    for code in plan.ROOMS:
        side=plan.hand(code)
        for name,a,x,y,u,v in (("sleep","bedroom",.0,-8.71,3.244,1.36),
                    ("salon","lounge",3.244,-8.71,9.731,-2.813),
                    ("entry","vestibule",3.244,-2.813,6.116,1.36),
                    ("wash","bathroom",6.116,-2.813,9.731,1.36)):
            yield room(f"{name}_{code}",a,plan.level(code),
                       min(x*side,u*side),y,max(x*side,u*side),v)


def gate(address,frame,g):
    # The sculpted Tier 3 animated leaf is a single panel (not two retracting
    # halves). Every service doorway has a free side long enough to swallow it.
    if g.code:
        normal,slide=90.,-plan.hand(g.code)
    elif g.name.startswith("bath_"):
        normal,slide=(.0,1.) if g.x<0 else (180.,-1.)
    elif g.name.startswith("sleep_"):
        normal,slide=(180.,1.) if g.x<0 else (.0,-1.)
    else:
        normal,slide=-90.,(-1. if g==plan.LINEN else 1.)
    return dict(door_id=f"tern_{address}_{g.name}",floor_idx=g.level,local_pos=g.point,
                world_pos=at(frame,g.point),world_normal=heading(frame[-1]+normal),
                width_m=g.width,height_m=g.height,frame_style="tern_pocket",
                swing_sign=slide,leaf_state="locked" if g.code else "closed",
                is_open_arch=False)


def seats(unit,index,frame):
    for n,prop in enumerate(kit.furniture(index)):
        pid,pos=prop["part_id"],prop["local_pos"]
        yield dict(prop_id=f"{unit['unit_id']}_tern_{n}",part_id=pid,
                   room_id=prop["room"],room_role="lounge",category="furniture",
                   floor_idx=round(pos[2]/plan.HEIGHT),local_pos=pos,world_pos=at(frame,pos),
                   yaw_deg=round((frame[-1]+prop["yaw_deg"])%360.,5),scale=1.)


def spot(name,role,pos,angle,pose,visits,frame):
    d=dict(note=name,role=role,point=at(frame,pos),facing=heading(angle+frame[-1]),
           pose="stand" if pose=="social" else pose)
    if pose=="social":
        d["social"]=True
    if visits:
        d["windows"]=[dict(point=at(frame,p),facing=heading(frame[-1]+a),seconds=delay)
                      for p,a,delay in visits]
    return d


def generate(base,directory):
    modules=set()
    required=[]
    for rec in json.loads((directory/plan.MANIFEST).read_text())["parts"]:
        pid=rec["id"]
        modules.add(pid)
        required.append(plan.package(pid).split(".")[0])
        if "collision_triangles" in rec:
            required.append(plan.package(pid+"_c").split(".")[0])
    result=dict(schema=plan.SCHEMA,site=base["name"],required=required,
                blocks=[],block_part_ids=[],instances=[],hotels=[],full_shells=[],
                player_spots={},npc_spots=[],walk_paths=[],lights=[],
                fixtures=[dict(point=p,lumens=lm,radius_m=r,colour=c,source_m=v)
                          for p,lm,r,c,v in routes.lights()])
    # Avoid replacing the shell if the matched interior file is different.
    result["interiors_sha1"]=hashlib.sha1(plan.INTERIORS.read_bytes()).hexdigest()
    ids=result["block_part_ids"]
    tile=base["instances"][17]
    if base["block_part_ids"][tile[0]]!=quay.TILE or tile[2:]!=[450.,450.,.0,.0]:
        raise ValueError("Original W06 tile moved")
    ids.append(quay.TRIMMED)
    result["blocks"].append(plan.package(quay.TRIMMED))
    result["tile"]=dict(host=17,was=quay.TILE,origin=tile[2:],entry=0)
    result["instances"].append([0,*tile[1:]])
    for index,host,old,frame in hosts(base):
        address=plan.house_key(old["unit_id"])
        entry=len(result["instances"])
        for pid,pos in kit.components(index):
            if pid not in modules:
                raise ValueError("Missing guesthouse mesh "+pid)
            for part in (pid,pid+"_glass"):
                if part not in modules:
                    continue
                if part not in ids:
                    ids.append(part)
                    result["blocks"].append(plan.package(part))
                result["instances"].append([ids.index(part),0,*at(frame,pos),frame[3]])
        result["hotels"].append(dict(host=host,plot=address,entry=entry,origin=list(frame),id=old["unit_id"]))
        result["full_shells"].append(dict(old,parent_part_id="th01_house",floor_count=3,
                   footprint_m=[19.983,18.772,22.578],rooms=list(rooms()),
                   interior_doors=[gate(address,frame,q) for q in plan.GATES],
                   props=list(seats(old,index,frame))))
        for name,nodes in routes.public():
            for i,(a,b) in enumerate(zip(nodes,nodes[1:])):
                result["walk_paths"].append(dict(name=f"tern_{address}_{name}_{i}",
                    points=[at(frame,a),at(frame,b)],closed=False))
        for rec in routes.posts(index):
            result["npc_spots"].append(spot(*rec,frame))
        # Exterior entry lantern, separate from streamed lamps.
        result["lights"].append(dict(kind="guest",point=at(frame,(.0,-9.46,3.217)),
                lumens_suggested=1930.,radius_m=4.771,colour=[1.,.674,.414],source_radius_m=.482))
        if not index:
            clerk=base["npc_spots"][76]
            if clerk["note"]!="Crown Quay Hotel staff":
                raise ValueError("Crown Quay hotel clerk moved")
            result["clerk"]=dict(index=76,previous=clerk,
                 fitted=spot(clerk["note"],clerk["role"],plan.CLERK,-90.,"serve_side",[],frame))
            for label,p,yaw,note in routes.marks():
                result["player_spots"]["tern_"+label]=dict(point=at(frame,p),
                                  facing=heading(frame[-1]+yaw),note=note)
    return result

