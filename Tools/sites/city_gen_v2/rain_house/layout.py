"""Install the connected Rain House without touching old files or identities.

New instances and posts follow their originals. A few rows are replaced
in place so the wall, stairs, doors, lift shafts and all earlier IDs keep
their existing indices. The runtime verifies every host and both addresses.
"""
from __future__ import annotations

import hashlib
import json
import math

from . import kit, plan as a, routes as r, site_frame
from ..wall_walk import sites


def package(pid):
    return f"{a.FOLDER}/SM_{pid}"


def dependencies(parts):
    yield "/Game/Art/Modular/ArchInteriorFurniture/SM_arch_checkout_pos_counter"
    yield "/Game/Art/Modular/ArchInteriorFurniture/SM_arch_kharis_low_table_cushions"
    yield "/Game/Art/Modular/PublicPlaces/SM_pp01_till"
    for v in parts:
        yield package(v["id"])
        if v.get("collision_triangles"):
            yield package(v["id"]+"_c")


def lights():
    # Each is attached to a specific shade or window in the gallery.
    # They register and retire with that street's existing stream cells.
    w=(1.,.679,.398)
    c=(.581,.831,1.)
    soft=(1.,.847,.653)
    g=a.MARKET
    b=a.HOUSE
    return (
        (g,(1.14,-.345,2.509),2490.,3.6,soft,.26),
        (g,(-2.916,.664,2.187),1440.,2.72,w,.235),
        (g,(-1.827,-2.693,2.671),1540.,3.136,w,.273),
        (g,(5.143,-1.483,2.181),1800.,3.48,w,.264),
        (g,(-1.696,3.612,2.522),1430.,3.406,w,.294),
        (g,(-1.721,8.849,2.534),1730.,3.31,soft,.237),
        (g,(3.441,4.153,6.116),1890.,3.741,w,.249),
        (g,(.886,4.171,5.932),1360.,3.34,soft,.261),
        (b,(2.249,11.627,2.788),2620.,3.662,soft,.231),
        (b,(-.546,16.363,2.685),2650.,3.278,soft,.325),
        (b,(2.576,16.271,2.663),1690.,3.297,w,.311),
        (b,(5.523,15.383,2.319),1870.,3.749,w,.35),
        (b,(11.273,16.879,.714),1770.,3.493,c,.38),
        (b,(6.389,16.218,-.954),2370.,3.548,soft,.308),
        (b,(6.729,18.812,-.792),1130.,3.266,w,.177),
        (b,(4.129,16.568,-1.084),1140.,2.383,w,.25),
        (b,(4.717,12.503,-.956),2250.,3.215,soft,.318),
        (b,(7.719,11.913,-1.078),1750.,2.973,c,.277),
        (b,(10.351,12.346,-.976),2140.,3.236,soft,.321),
        (b,(.746,11.723,-1.132),2020.,2.942,soft,.262),
        (b,(-1.238,15.536,-.946),2410.,3.488,c,.312),
        (b,(1.381,16.033,-.974),1890.,3.324,w,.271),
    )


def posts():
    # Index zero through three have assigned jobs. The two collectors
    # know one another. The gardener makes a round between the wind
    # press and the cistern, out of the flow of people on the stairs.
    yield "Bell clerk","water_merchant",a.HOST,180.,"serve",()
    yield "Dye loft","worker",a.ARTISAN,-114.,"serve_side",()
    yield "Kiln scales","merchant",a.KILNER,-41.,"serve_side",()
    yield "Wind Tea","bartender",a.SERVER,90.,"serve",()
    yield "Soak pans","colonist",a.KEEPERS[0],4.,"social",()
    yield "Cool room","traveller",a.KEEPERS[1],204.,"social",()
    yield "Wind press","farmer",(6.956,15.817,a.SKY),8.,"stand",(
        ((6.193,16.413,a.SKY),101.,9.),
        ((5.321,16.322,a.SKY),165.,4.7),
        ((5.537,15.289,a.SKY),-49.,2.7),
        ((6.723,15.343,a.SKY),26.,5.))
    

def facing(angle):
    return [round(v,6) for v in (*a.turn(1.,0.,angle+a.BEARING),.0)]


def anchor(pt,yaw):
    return dict(point=a.world(*pt),facing=facing(yaw))


def residents():
    for name,role,pt,angle,pose,turns in posts():
        d=dict(note=name,role=role,**anchor(pt,angle),pose=pose if pose!="social" else "stand")
        if pose=="social":
            d["social"]=True
        if turns:
            d["windows"]=[dict(**anchor(pos,yaw),seconds=span) for pos,yaw,span in turns]
        yield d


def passages():
    # Two-point passages never seed strollers, and never implicitly join
    # a staircase's upper end back to its lower end.
    seen=set()
    for name,path in r.WALKS.items():
        for i,(u,v) in enumerate(zip(path,path[1:])):
            line=[a.world(*t) for t in (u,v)]
            key=tuple(sorted(tuple(q) for q in line))
            if key in seen:
                continue
            seen.add(key)
            yield dict(name=f"rain_{name}_{i:02}",points=line,closed=False)


def rooms(gallery):
    if gallery:
        yield "register","water_trade",0,(-3.779,-1.816,.0,3.765,1.814,3.251)
        yield "clay","workshop",0,(4.204,-1.966,.05,7.856,1.772,3.203)
        yield "gallery","corridor",0,(-3.322,2.117,.1,-.142,10.216,3.214)
        yield "tea","cafe",1,(-3.319,2.643,3.7,7.61,5.676,6.341)
        yield "awning","lounge",1,(4.173,-1.665,3.7,7.563,2.642,6.31)
        yield "roof_link","terrace",1,(-3.319,5.899,3.7,-.23,10.161,6.31)
    else:
        yield "wells","water_trade",0,(2.739,10.629,-3.325,12.446,14.181,-.188)
        yield "seal","workshop",0,(-3.038,10.623,-3.325,2.361,17.91,-.188)
        yield "scales","store",0,(2.743,14.393,-3.325,7.116,18.151,-.188)
        yield "lower","stairs",0,(7.236,14.55,-3.325,12.433,18.026,.074)
        yield "dial","workshop",1,(-3.085,10.609,.1,4.47,14.115,3.29)
        yield "loom","workshop",1,(-3.087,14.61,.1,4.52,18.084,3.372)
        yield "landing","corridor",1,(4.841,10.569,.1,7.176,18.194,3.39)
        yield "upper","stairs",1,(7.268,10.545,.1,12.384,14.175,3.692)
        yield "yard","terrace",2,(4.867,14.46,3.7,12.479,18.186,6.44)
        yield "press","terrace",2,(4.857,10.312,3.7,7.189,14.46,6.439)


def unit(base):
    g=base["unit_id"]==a.MARKET
    def local(triple):
        x,y,z=a.world(*triple)
        x0,y0,z0=base["origin"]
        u,v=a.turn(x-x0,y-y0,-base["yaw_deg"])
        return [round(q,4) for q in (u,v,z-z0)]

    def bounds(coords):
        v=local(coords[:3])
        w=local(coords[3:])
        return [fn(x,y) for fn in (min,max) for x,y in zip(v,w)]

    layout=[dict(room_id="rain_"+rid,role=role,floor_idx=floor,is_subterranean=False,
                 local_aabb=bounds(b)) for rid,role,floor,b in rooms(g)]
    props=[]
    for i,(part,pt) in enumerate(site_frame.seating()):
        if (pt!=a.PARLOUR)!=g:
            continue
        rid="awning" if pt==a.SETTEE else "seal" if pt==a.PARLOUR else "register"
        props.append(dict(prop_id=base["unit_id"]+f"_p{i}",room_id="rain_"+rid,
            room_role="lounge" if i else "water_trade",floor_idx=int(pt==a.SETTEE),
            part_id=part,scale=1.,world_pos=a.world(*pt[:3]),local_pos=local(pt[:3]),
            yaw_deg=round((pt[3]+a.BEARING)%360.,5),category="furniture"))
    return dict(base,rooms=layout,props=props,interior_doors=[],interior_walls=[],
                structural_details=[],floor_count=2 if g else 3,
                footprint_m=[11.84,12.411,6.75] if g else [16.,8.,9.966])


def generate(directory=a.KIT):
    city,buildings=site_frame.base()
    delta=json.loads((sites.SIDECARS/sites.APPROACHES).read_text())
    src=sites.SIDECARS/sites.MANIFEST
    parts=json.loads((directory/a.MANIFEST).read_text())["parts"]
    ids=[p["id"] for p in parts if not p["moving"]]
    units=[unit(buildings[u]) for u in (a.MARKET,a.HOUSE)]
    d=dict(schema=a.SLUG,site="mos_karran_v2",interiors_sha1=hashlib.sha1(src.read_bytes()).hexdigest(),
           base_seed=city["seed"],expected_staff=len(city["npc_spots"]),seeded_staff=delta["seeded_staff_count"],
           required=list(dependencies(parts)),block_part_ids=ids,blocks=[package(pid)+".SM_"+pid for pid in ids],
           instances=[],cuts=[],reseat=[],full_shells=units,walk_paths=list(passages()),
           player_spots={"rain_"+k:anchor(pt,heading) for k,pt,heading in (
               ("market",r.MARKET,90.),("doors",r.STREET,-94.),("wheel",r.CLAY,59.),
               ("register",r.QUEUE,0.),("valves",r.FAR,90.),("meter",r.DIAL,-90.),
               ("weaver",r.MAKER,65.),("kiln",r.FILL,154.),("draw",r.WASH,.0),
               ("press",r.DARK,-83.),("tea",r.DRINK,-96.),("garden",r.PATH,112.),
               ("parlour",r.WEST,124.),("roof",r.BAY,-98.))},
           npc_spots=list(residents()),lights=[],fixtures=[
               dict(unit=k,point=a.world(*pt),lumens=lm,radius_m=r0,colour=clr,source_m=s)
               for k,pt,lm,r0,clr,s in lights()])
    def add(pid,pose,palette):
        for name in (pid,pid+"_glass"):
            if name in ids:
                d["instances"].append([ids.index(name),palette,*a.world(*pose[:3]),a.BEARING+pose[3]])
    for i,(old,new) in a.REPLACE.items():
        row=city["instances"][i]
        d["cuts"].append(dict(index=i,old_id=old,original=row,new_id=new,entry=len(d["instances"])))
        add(new,(.0,.0,.0,.0),row[1])
    for i,(old,pt,theta,scale) in a.RESEAT.items():
        row=city["instances"][i]
        d["reseat"].append(dict(index=i,old_id=old,original=row,
            changed=row[:2]+a.world(*pt)+[a.BEARING+theta,.0,.0,scale]))
    for name,pose in site_frame.attachments():
        add(name,pose,4)
    if len(d["instances"])!=len(ids) or len(ids)!=len(kit.STATIC)+3:
        raise ValueError("Rain House parts did not close")
    return d

