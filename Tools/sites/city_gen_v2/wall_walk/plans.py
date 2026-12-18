"""Fit three lived-in storeys into each of the surviving curtain-wall addresses."""
from __future__ import annotations

from copy import deepcopy
from random import Random

from ..medina_routes import detail
from ..medina_rooms import (BEDS, BOOKS, DESK, GALLEY, JARS, LAMP, LOCKER, MEAL, PARTS,
                            SPICE, TABLE, TEA, TERMINAL, TILL, TOOLS, direction)
from ..next_routes import transform, turn
from .architecture import STOPS, X, Y, key


NAMES=("spice_shop","hostel_lobby","repair_workshop","book_shop","dry_goods_market","tea_room")
ROOF=("tea_room","balcony","workshop","study","terrace","diner")
THEME=("spice","keys","water","atlas","indigo","tea")
PLANT="mkf_aeroponic_foliage_cluster"
STAND="arch_credenza_low"
BED="arch_bed_double"


def make_lift(house,world,cab):
    """Match the existing lift call order and use the new opening facing +Y."""
    lift=deepcopy(house["elevators"][0])
    names=("Arcade","Flat","Roof")
    if len(lift["stops"])!=3 or len(lift["call_panels"])!=3:
        raise ValueError("Re-survey curtain lift stops")
    lift.update(cab_pos=world(X,Y,.0),cab_yaw_deg=cab,cab_size_m=[2.65,2.65,3.10],
                stops_z_m=[world(X,Y,h)[2] for h in STOPS],
                cab_part_id="pp01_salvage_car",
                cab_ue_static_mesh="/Game/Art/Modular/PublicPlaces/SM_pp01_salvage_car.SM_pp01_salvage_car")
    for i,stop in enumerate(lift["stops"]):
        stop.update(label=f"L{i+1} "+names[i],z_m=lift["stops_z_m"][i],
                    portal_pos=world(X,Y+1.439,STOPS[i]),door_facing=direction(cab))
        lift["call_panels"][i].update(label=stop["label"],pos=world(X-1.36,Y+1.50,STOPS[i]+1.38),
                                      facing=direction(cab))
    lift["walk_links"]=[[stop["portal_pos"],world(X,Y,STOPS[i])] for i,stop in enumerate(lift["stops"])]
    lift["walk_links"]+=[[world(X,Y,u),world(X,Y,v)] for u,v in zip(STOPS,STOPS[1:])]
    return lift


def furnished(house,origin,style,pieces,street):
    unit=house["unit_id"]
    yaw=house["yaw_deg"]
    cab=(yaw+180.)%360.
    rng=Random(unit)
    def world(x,y,z):
        return transform(origin,yaw,(x,y,z))
    lift=make_lift(house,world,cab)
    rooms=[dict(room_id=unit+"_shaft",role="elevator_shaft",floor_idx=0,
                local_aabb=[2.46,1.549,.0,5.451,4.618,10.99])]
    details=[]
    props=[]
    def room(i,label,role,box,lumens,colour):
        uid=unit+"_"+label
        x,y,right,upper=box
        z=STOPS[i]
        rooms.append(dict(room_id=uid,role=role,floor_idx=i,lighting=dict(lumens=lumens,color_rgb=colour),
                          local_aabb=[x,y,z,right,upper,round(z+(3.58,3.28,3.17)[i],3)]))
        return uid
    warm=[1.,.721,.45]
    cream=[1.,.851,.657]
    cool=[.635,.864,1.]
    market=room(0,"market",NAMES[style],(-5.31,1.601,2.336,6.446),5193,cool if style==2 else cream)
    lobby=room(0,"hall","foyer",(2.336,4.661,7.331,6.446),2208,warm)
    lounge=room(1,"flat","home",(-1.931,1.529,1.5,7.335),3211,cream)
    bed=room(1,"bed","bunk_room" if style==1 else "bedroom",(-5.31,1.529,-2.139,7.334),2476,warm)
    patio=room(1,"balcony","balcony",(1.842,4.677,7.261,7.698),886,warm)
    sky=room(2,"terrace",ROOF[style],(-5.41,1.703,2.299,7.677),1388,cream)
    landing=room(2,"roof","terrace",(2.299,4.654,7.126,7.677),703,warm)
    def prop(pid,x,y,yaw_rel=.0,s=1.,where=market):
        idx=next(q["floor_idx"] for q in rooms if q["room_id"]==where)
        z=STOPS[idx]
        a,b,c,d,e,h=pieces[pid]["bounds"]
        corners=[turn(u*s,v*s,yaw_rel) for u in (a,d) for v in (b,e)]
        left,bottom=map(min,zip(*corners))
        right,top=map(max,zip(*corners))
        props.append(dict(prop_id=f"{unit}_p{len(props)}",part_id=pid,category="furniture",
                          scale=s,room_id=where,floor_idx=idx,local_pos=[x,y,z],
                          world_pos=world(x,y,z),yaw_deg=round((yaw+yaw_rel)%360.,3),
                          local_aabb=[round(v,4) for v in (x+left,y+bottom,z,x+right,y+top,z+(h-c)*s)]))
    def put(where,kind,material,at,size,angle=.0):
        idx=next(q["floor_idx"] for q in rooms if q["room_id"]==where)
        d=detail(kind,material,(*at[:2],STOPS[idx]+at[2]),size,where)
        d.update(local_yaw_deg=angle,floor_idx=idx)
        details.append(d)
    def mount(where,name,x,y,yaw_rel,z=2.011):
        put(where,"medina_mount","pp01_"+name,(x,y,z),(1.90,.255,1.24),yaw_rel)
    rugs=["terracotta_kilim_rug","woven_wool_rug","emerald_gold_rug"]
    rng.shuffle(rugs)
    put(market,"floor_rug",rugs[0],(-.681,4.118,.008),(2.772,2.067,.016))
    put(lounge,"floor_rug",rugs[1],(-.231,4.182,.008),(2.177,1.815,.016))
    put(bed,"floor_rug",rugs[2],(-3.81,5.149,.008),(1.879,1.19,.016))
    for rid,x,y,z in ((market,-3.459,4.201,3.12),(lounge,-.271,4.113,2.886),(bed,-3.927,4.831,2.851)):
        put(rid,"hanging_lantern","hanging_brass_lantern_2400k",(x,y,z),(.289,.289,.433))
    # Every shop has a recognisable business. Fit the register or
    # operating station before communal seats, so staff can work there.
    mount(market,THEME[style],-.319,1.631,180.)
    mount(market,"ochre" if style%2 else "indigo",-5.27,4.094,90.)
    mount(lobby,"ochre" if style in (2,4) else "indigo",7.375,5.493,270.)
    mount(bed,"indigo" if style%3 else "ochre",-3.743,1.51,180.,1.976)
    mount(lounge,"tea" if style%2 else "spice",1.507,3.136,270.)
    if style in (0,1,4):
        prop(TILL,-3.416,4.461,90.)
        prop((SPICE,BOOKS,"arch_retail_shelf_aisle")[{0:0,1:1,4:2}[style]],-3.749,2.035,180.)
        prop((SPICE,STAND,STAND)[{0:0,1:1,4:2}[style]],-3.709,6.052)
        if style!=0:
            mount(market,"keys" if style==1 else "indigo",-3.779,6.455,.0)
        prop(TERMINAL if style==1 else JARS,1.799,2.239,270.,.88)
    elif style==2:
        prop(TOOLS,-4.672,4.089,90.)
        prop(PARTS,-2.532,2.167,180.,.927)
        prop(STAND,-2.763,6.075)
        prop(LOCKER,1.933,2.578,270.)
        mount(market,"atlas",-2.83,6.465,.0)
    elif style==3:
        prop(TERMINAL,-4.972,4.226,90.)
        prop(DESK,-2.672,2.101,180.)
        prop(BOOKS,-3.409,6.126)
        prop(BOOKS,-4.902,2.67,90.)
        prop(LAMP,-1.81,6.084)
        prop(BOOKS,1.923,2.825,270.)
    else:
        prop(GALLEY,-3.79,2.127,180.)
        prop(TABLE,-3.121,4.721,0.)
        prop(SPICE,-2.86,6.058)
        prop(JARS,1.763,2.459,270.,.78)
    prop(PLANT if style in (0,1,3) else JARS,6.656,5.524,180.,.73,lobby)
    prop(STAND,-.213 if style==2 else -.357,2.034,180.,.82 if style==2 else .92)
    if style not in (2,3):
        prop(LAMP,-1.892,2.041)
    # Sleeping room behind an actual timber slider, reached via the
    # shaded east gallery. Keep the threshold and slide pockets clear.
    prop(BEDS if style==1 else BED,-3.788,2.783,180.,1.,bed)
    prop(LAMP,-2.501,2.294,180.,.824,bed)
    prop("arch_wardrobe_closet" if style%2 else STAND,-3.752,6.924,.0,1.,bed)
    prop(GALLEY if style in (0,4,5) else DESK,-.233,1.978,180.,1.,lounge)
    prop(TABLE if style!=3 else LAMP,-.217 if style!=3 else -1.413,4.355,.0,1.,lounge)
    prop(STAND if style%2 else BOOKS,-.482,6.961,.0,1.,lounge)
    prop(JARS if style%2 else PLANT,6.603,6.123,270.,.667,patio)
    # The rooftop trades overlook the inward lanes. Keep the floor clear
    # from the landing to each chair and from there to the parapet.
    if style==2:
        prop(TOOLS,-.613,2.147,180.,1.,sky)
        prop(TABLE,-.801,5.619,.0,1.,sky)
    elif style==3:
        prop(DESK,.089,2.119,180.,1.,sky)
        prop(TERMINAL,-5.133,4.49,90.,1.,sky)
        prop(TABLE,-2.771,5.545,.0,1.,sky)
    elif style==1:
        prop(TABLE,-.437,5.244,.0,1.,sky)
        prop(LAMP,-2.215,6.687,180.,1.,sky)
    elif style==4:
        prop(MEAL,-.373,4.393,.0,1.,sky)
        prop(SPICE,-5.01,4.494,90.,.862,sky)
    else:
        prop(TEA,-.114,4.829,.0,1.,sky)
    prop(PLANT if style%2 else JARS,6.473,6.733,90.,.727,landing)
    prop(PLANT if style%3 else JARS,-4.71,6.967,90.,.66,sky)

    wall_x=-2.039
    y=5.572
    door=dict(door_id=unit+"_bed_gate",center=y,width_m=1.549,height_m=2.418,
              frame_style="timber_slider",leaf_state="closed")
    wall=dict(wall_id=unit+"_wall",axis="Y",fixed_coord=wall_x,span_min=1.476,span_max=7.346,
              z0=STOPS[1],z1=7.313,thickness_m=.20,wall_type="arched_adobe",floor_idx=1,
              doorways=[door],world_start=world(wall_x,1.476,STOPS[1]),
              world_end=world(wall_x,7.346,STOPS[1]))
    opening=dict(door,wall_id=wall["wall_id"],local_pos=[wall_x,y,STOPS[1]],
                 world_pos=world(wall_x,y,STOPS[1]),world_normal=direction(yaw+90.),
                 is_open_arch=False,floor_idx=1)
    return dict(unit_id=unit,parent_shell_id=unit,parent_part_id=key(style),origin=origin,yaw_deg=yaw,
                archetype="kharis_"+NAMES[style],theme="desert_bazaar",planet_theme="arid_frontier",
                floor_count=3,has_cellar=False,has_elevator=True,footprint_m=[16.64,20.586,12.97],
                containment_box_local=[-7.811,1.313,.0,7.811,9.379,11.235],
                rooms=rooms,interior_walls=[wall],interior_doors=[opening],props=props,
                structural_details=details,elevators=[lift],street_sidewalk_spawn=street,
                flush_street_doorway=dict(local_pos=[0.,6.612,.0],world_pos=world(.0,6.612,.0),
                                         world_normal=direction(cab),width_m=2.32,height_m=2.431))
