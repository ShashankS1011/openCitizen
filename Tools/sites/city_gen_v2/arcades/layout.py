"""Replace surveyed galleria frames as a self-contained overlay.

The district, indoor index, street door, deck and resident saves continue
to use the city's published addresses. No changes are made to the base
city or to the optional hotel and shuttle layers.
"""
from __future__ import annotations
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

from ..guesthouse.layout import at,heading,relative,spot
from . import citysigns,kit,plan as a,routes,post


def inputs():
    base=json.loads(a.BASE.read_text())
    extras={key:json.loads(a.BASE.with_name("meridian_next_"+key+"_v1.json").read_text())
            for key in a.LAYERS}
    return base,extras


def hosts(base,extras):
    original=json.loads(a.INTERIORS.read_text())
    units=[u for u in original["full_shells"] if u["parent_part_id"]==a.PART]
    shells={tuple(row[2:6]):i for i,row in enumerate(base["instances"]) if
            len(row)==6 and base["block_part_ids"][row[0]]==a.PART}
    if len(units)!=320:
        raise ValueError("Unexpected number of certified gallerias")
    transit=base["high_line"]
    stops={s["to"]:s["arrival"] for s in transit["transfers"]}
    points=list(stops.values())+[s["arrival"] for s in transit["ferry_transfers"]]
    rooms=[p["origin"][:3] for p in extras["tern_house"]["hotels"]]
    activity=[p["point"] for d in [base,*extras.values()] for p in d.get("npc_spots",())]

    def rank(unit):
        uid=unit["unit_id"]
        if int(uid[3:]) in a.PILOTS:
            return .0,uid
        door=unit["flush_street_doorway"]["world_pos"]
        best=lambda pts:min(math.dist(p,door) for p in pts)
        return min(best(points),best(rooms)*1.48)+.044*min(500.,best(activity)),uid

    used=[]
    # These plots intersect outlying features of their terrace tile. An
    # interior certificate alone does not guarantee an empty upper storey.
    exclude={5861,7194,6637}
    for unit in sorted(units,key=rank):
        plot=int(unit["unit_id"][3:])
        frame=(*unit["origin"],unit["yaw_deg"])
        if plot in exclude or any(math.dist(other,frame[:3])<114. for other in used):
            continue
        row=shells.pop(frame)
        if list(routes.ENTRANCE)!=unit["flush_street_doorway"]["local_pos"]:
            raise ValueError("Original entry changed at "+unit["unit_id"])
        region=min(stops,key=lambda k:math.dist(stops[k],frame[:3]))
        district=a.DISTRICTS.index(unit["district"])
        used.append(frame[:3])
        yield row,unit,plot,frame,district,a.PRECINCTS[region]
        if len(used)==a.COUNT:
            break
    if len(used)!=a.COUNT:
        raise ValueError("Too few suitable galleria sites")


def businesses(catalog):
    # The five district palettes have two local specialities. Distribute
    # new leases to avoid the same shop pair at opposite ends of a street.
    counts=Counter()
    prior=[]
    for host,unit,plot,frame,district,precinct in catalog:
        familiar=a.HOUSES[district].tenant
        neighbours=[(math.dist(location,frame[:3]),tenants) for location,tenants in prior]
        def rating(pair):
            weight=sum(1.92 if t in familiar else .0 for t in pair)
            weight-=sum(counts[t] for t in pair)*.044
            for dist,shops in neighbours:
                if dist<525.:
                    weight-=(1.-dist/525.)*(len(set(shops)&set(pair))*2.75+5.3*(pair==shops))
            return weight
        if plot in a.PILOTS:
            shops=familiar
        else:
            pairs=((left,right) for left in kit.SIDE if kit.SIDE[left]<0
                   for right in kit.SIDE if kit.SIDE[right]>0)
            shops=max(pairs,key=rating)
        counts.update(shops)
        prior.append((frame[:3],shops))
        yield host,unit,plot,frame,district,precinct,shops


def rooms(tenants):
    def room(uid,kind,floor,x,y,u,v):
        z=(.0,a.FLOOR,a.TOP)[floor]
        return dict(room_id=uid,role=kind,floor_idx=floor,is_subterranean=False,
                    local_aabb=[min(x,u),y,z,max(x,u),v,round(z+3.614,4)])
    yield room("concourse","lobby",0,-5.739,-9.8,5.739,9.664)
    yield room("crossing","lobby",1,-5.739,-7.93,5.739,4.18)
    yield room("steps","stairs",1,-5.739,4.18,5.739,9.66)
    yield room("bridge","gallery",2,-13.823,-5.511,13.823,3.604)
    yield room("ridge","gallery",2,3.43,3.604,13.823,9.516)
    yield room("garden","lounge",2,-13.823,3.604,-5.743,9.516)
    for side,t in zip((-1.,1.),tenants):
        x,u=5.739*side,13.823*side
        yield room(t,"shop",0,x,-7.844,u,.751)
        yield room(t+"_work","workshop",0,x,.751,u,9.524)
        yield room(t+"_salon","studio",1,x,-5.421,u,4.155)
        yield room(t+"_tea","lounge",1,x,4.155,u,9.524)


def furniture(tenants):
    # Register the staff first. The four seats remain distinct selectable
    # positions and both branch clerks keep stable IDs across reloads.
    for side,t in zip((-1.,1.),tenants):
        yield a.CHECKOUT,t,"shop",(side*a.TILL[0],*a.TILL[1:]),-90.*side
    for side,t in zip((-1.,1.),tenants):
        for x,yaw in ((8.209,90.),(13.046,-90.)):
            yield a.SEAT,t+"_tea","lounge",(x*side,6.374,a.FLOOR),yaw*side


def seats(unit,tenants,frame):
    for n,(pid,room,role,pos,yaw) in enumerate(furniture(tenants)):
        yield dict(prop_id=f"{unit['unit_id']}_arcade_{n}",part_id=pid,
                   room_id=room,room_role=role,category="furniture",floor_idx=int(pos[2]>.0),
                   local_pos=pos,world_pos=at(frame,pos),yaw_deg=round((frame[-1]+yaw)%360.,5),scale=1.)


def connections():
    data=json.loads(Path(__file__).with_name("connections.json").read_text())
    return {int(k):v for k,v in data.items()}


def generate(base,extras,directory,entrances=None):
    if entrances is None:
        entrances=connections()
    modules=set()
    required=[]
    for rec in json.loads((directory/a.MANIFEST).read_text())["parts"]:
        pid=rec["id"]
        modules.add(pid)
        required.append(a.package(pid).split(".")[0])
        if "collision_triangles" in rec:
            required.append(a.package(pid+"_c").split(".")[0])
    layer=dict(schema=a.SCHEMA,site=base["name"],required=required,
               blocks=[],block_part_ids=[],instances=[],arcades=[],full_shells=[],
               player_spots={},npc_spots=[],walk_paths=[],lights=[],signs=[],transfers=[routes.ticket(base)],
               fixtures=[dict(point=p,lumens=lm,radius_m=r,colour=c,source_m=v)
                         for p,lm,r,c,v in routes.lamps()])
    layer["interiors_sha1"]=hashlib.sha1(a.INTERIORS.read_bytes()).hexdigest()
    ids=layer["block_part_ids"]

    def add(pid,frame):
        if pid not in modules:
            raise ValueError("Missing arcade mesh "+pid)
        if pid not in ids:
            ids.append(pid)
            layer["blocks"].append(a.package(pid))
        row=len(layer["instances"])
        layer["instances"].append([ids.index(pid),0,*frame])
        return row

    def walk(label,nodes,frame=None):
        places=[at(frame,p) for p in nodes] if frame else nodes
        for i,(p,q) in enumerate(zip(places,places[1:])):
            layer["walk_paths"].append(dict(name=f"arcade_{label}_{i}",points=[p,q],closed=False))

    for host,old,plot,frame,district,title,shops in businesses(hosts(base,extras)):
        entry=len(layer["instances"])
        for pid,offset in kit.components(district,title,shops,plot==a.POINT):
            pos=(*at(frame,offset),frame[-1])
            add(pid,pos)
            if pid+"_glass" in modules:
                add(pid+"_glass",pos)
        layer["arcades"].append(dict(host=host,entry=entry,plot=plot,origin=frame,id=old["unit_id"],
               precinct=title,design=a.HOUSES[district].key,shops=shops))
        layer["full_shells"].append(dict(old,parent_part_id="ap01_markethall",floor_count=3,
                   rooms=list(rooms(shops)),interior_doors=[],props=list(seats(old,shops,frame))))
        for name,nodes in routes.links(plot in a.PILOTS):
            walk(f"{plot}_{name}",nodes,frame)
        if plot!=a.POINT and entrances:
            path=entrances[plot]
            if math.dist(path[0],old["flush_street_doorway"]["world_pos"])>.004:
                raise ValueError(f"Gate origin mismatch at {plot}")
            walk(f"{plot}_gate",path)
        if plot in a.PILOTS:
            for rec in routes.posts(district):
                layer["npc_spots"].append(spot(*rec,frame))
            for key,p,yaw,note in routes.marks():
                if plot!=a.POINT and key!="entry":
                    continue
                layer["player_spots"][f"arcade_{plot}_{key}"]=dict(
                  point=at(frame,p),facing=heading(frame[-1]+yaw),note=note if plot==a.POINT else title+" arcade")
        layer["lights"].append(dict(kind="arcade",point=at(frame,(.0,-8.664,3.516)),
                lumens_suggested=1730.,radius_m=5.581,colour=[1.,.713,.469],source_radius_m=.531))
    for key in citysigns.POSTS:
        index=add("ap01_route_"+key,(*citysigns.base(key),.0))
        layer["signs"].append(dict(leg=key,entry=index))
        # Existing walk passages cover both levels of the shuttle and
        # the Crown stair. Supply only the missing ground-level links.
        if key in ("crown","metro","tern"):
            walk("tour_"+key,routes.PUBLIC[key])
    walk("tour_kiosk",routes.EXPRESS[2:])
    walk("tour_waterfront",routes.HOME[:3])
    post.check(base)
    add("ap01_sorting",post.FRAME)
    layer["npc_spots"].append(spot("Luggage clerk","trader",post.CLERK,-90.,"serve_side",[],(.0,.0,.0,.0)))
    for p,lm,r,c in post.LIGHTS:
        layer["lights"].append(dict(kind="arcade",point=p,lumens_suggested=lm,
                                      radius_m=r,colour=c,source_radius_m=.271))
    walk("tour_post",routes.FREIGHT)
    return layer
