"""Conditional interior for the rebuilt reservoir in the Kharis cistern square.

The four original levels and their lift addresses survive the retrofit.
Only substitute this plan when both PublicPlaces meshes are present.
"""
from __future__ import annotations

from copy import deepcopy

from ..medina_routes import detail
from ..medina_rooms import (BOOKS, DESK, JARS, LAMP, LOCKER, PARTS, SPICE, TABLE, TEA,
                            TERMINAL, TILL, TOOLS, direction)
from ..next_routes import transform, turn
from .hoist import CENTER, D, TOWER


UNIT = "bldg_00272"
INDEX = 51782
MARK = .178
ORIGIN = (-216.37,213.35,14.16)
FOOT = (-216.37,213.35,14.338)
YAW = 22.5
ROUTE = ((.0,-7.5),(.0,-3.386),(.013,-2.292),(2.409,-.721),(CENTER,CENTER))


def upgrade(rows,parts,units,pieces):
    stock=rows[INDEX]
    if parts[stock[0]]!="sh3_water_cistern_silo_14m" or tuple(stock[2:6])!=(*ORIGIN,YAW):
        raise ValueError("The surveyed cistern has moved")
    old=next(q for q in units if q["unit_id"]==UNIT)
    if old["origin"]!=list(ORIGIN) or abs(FOOT[2]-ORIGIN[2]-MARK)>.0001:
        raise ValueError("Unexpected legacy tower datum")
    names=("Street", "Office", "Quarters", "Cistern")
    lift=deepcopy(old["elevators"][0])
    def world(x,y,z):
        return transform(FOOT,YAW,(x,y,z))
    lift.update(cab_pos=world(CENTER,CENTER,0.),stops_z_m=[round(FOOT[2]+D*i,3) for i in range(4)],
                cab_part_id="pp01_salvage_car",cab_ue_static_mesh="/Game/Art/Modular/PublicPlaces/SM_pp01_salvage_car.SM_pp01_salvage_car")
    for i,stop in enumerate(lift["stops"]):
        stop.update(label=f"L{i+1} "+names[i],z_m=lift["stops_z_m"][i],portal_pos=world(CENTER,CENTER-1.44,D*i))
        lift["call_panels"][i]["label"]=stop["label"]
        lift["call_panels"][i]["pos"]=world(CENTER+1.36,CENTER-1.50,D*i+1.38)
    lift["walk_links"]=[[stop["portal_pos"],world(CENTER,CENTER,D*i)] for i,stop in enumerate(lift["stops"])]
    rooms,walls,doors,props,details=[],[],[],[],[]
    rooms.append({"room_id":UNIT+"_shaft","role":"elevator_shaft","floor_idx":0,
                  "local_aabb":[.923,.923,.0,3.923,3.923,14.4]})
    ids=[]
    for i,(main,back) in enumerate((("water_trade","store"),("dispatch","study"),
                                   ("home","bedroom"),("repair_workshop","store"))):
        z=round(i*D,3)
        title=f"reservoir_{i+1}"
        ids.append((title+"_public",title+"_north"))
        for j,(role,box,center) in enumerate(((main,[-3.975,-3.975,z,3.975,.798,z+3.38],(0.,-1.61)),
                                              (back,[-3.975,1.008,z,.911,3.975,z+3.38],(-1.53,2.46)))):
            uid=ids[i][j]
            rooms.append({"room_id":uid,"floor_idx":i,"role":role,"local_aabb":box,
                          "lighting":{"color_rgb":[.884,.954,1.] if i==3 else [1.,.791,.569],
                                      "lumens":2020 if j else 5900}})
            details.append(detail("hanging_lantern","hanging_brass_lantern_2400k",
                                  (*center,z+2.932),(.318,.318,.432),uid))
            if (not j and i<3) or (j and i==2):
                rug=("woven_wool_rug","emerald_gold_rug","terracotta_kilim_rug")[i]
                details.append(detail("floor_rug",rug,(*center,z+.008),(2.751,2.185,.016),uid))
            for side in (-1.,1.):
                x,y=center
                details.append(detail("ceiling_vault_beam","desert_cedar_beam",
                                      (x,y+side*(.729 if j else 1.258),z+3.297),
                                      (4.84 if j else 7.97,.171,.168),uid))
        door={"door_id":title+"_door","center":-1.023,"width_m":1.52,"height_m":2.44,
              "frame_style":"timber_slider","leaf_state":"closed" if i in (1,2) else "arch_open"}
        walls.append({"wall_id":title+"_wall","axis":"X","fixed_coord":.903,"span_min":-3.984,
                      "span_max":.926,"z0":z,"z1":z+3.393,"thickness_m":.21,
                      "wall_type":"arched_adobe","floor_idx":i,"doorways":[door],
                      "world_start":world(-3.984,.903,z),"world_end":world(.926,.903,z)})
        doors.append(dict(door,wall_id=title+"_wall",local_pos=[-1.023,.903,z],
                          world_pos=world(-1.023,.903,z),world_normal=direction(YAW),
                          is_open_arch=door["leaf_state"]=="arch_open",floor_idx=i))

    def prop(i,pid,x,y,yaw=0.,f=1.):
        z=round(i*D,3)
        a,b,c,d,e,h=pieces[pid]["bounds"]
        corners=[turn(u*f,v*f,yaw) for u in (a,d) for v in (b,e)]
        left,bottom=map(min,zip(*corners))
        right,top=map(max,zip(*corners))
        props.append({"prop_id":f"well_{len(props)}","part_id":pid,"category":"furniture",
                      "scale":f,"room_id":ids[i][int(y>1.)],"floor_idx":i,
                      "local_pos":[x,y,z],"world_pos":world(x,y,z),"yaw_deg":(YAW+yaw)%360.,
                      "local_aabb":[round(v,3) for v in (x+left,y+bottom,z,x+right,y+top,z+(h-c)*f)]})

    def mount(i,name,x,y,yaw):
        item=detail("medina_mount","pp01_"+name,(x,y,1.995+D*i),(1.9,.255,1.24),ids[i][int(y>1.)])
        item.update(local_yaw_deg=yaw,floor_idx=i)
        details.append(item)
    prop(0,TILL,-2.466,-1.651,90)
    prop(0,JARS,3.355,-.123,270,.873)
    prop(0,"mkf_aeroponic_foliage_cluster",3.179,-3.128,270,.813)
    prop(0,"mkf_water_cistern_pod",-2.925,2.602,90,.925)
    prop(0,TERMINAL,.661,2.221,270)
    prop(0,SPICE,-.949,3.578)
    prop(0,LAMP,-3.53,.367)
    mount(0,"water",-2.81,.789,180)
    mount(0,"atlas",3.981,-1.735,270)
    mount(0,"indigo",2.624,-3.979,180)
    prop(1,TERMINAL,-3.746,.024,90)
    prop(1,DESK,3.43,-2.151,270)
    prop(1,TABLE,-1.743,-1.876)
    prop(1,BOOKS,-3.633,2.384,90)
    prop(1,DESK,-.361,3.471)
    prop(1,"arch_credenza_low",-.249,-3.579,180)
    prop(1,LAMP,3.427,-3.371)
    mount(1,"atlas",3.979,-2.153,270)
    mount(1,"ochre",-.831,3.979,.0)
    prop(2,TEA,-1.698,-1.674)
    prop(2,SPICE,3.484,-1.59,270)
    prop(2,"arch_bed_double",-2.714,2.403,90)
    prop(2,LAMP,.423,3.442)
    prop(2,"arch_credenza_low",-.126,-3.472,180)
    prop(2,"mkf_aeroponic_foliage_cluster",3.034,-3.275,270,.71)
    mount(2,"tea",.101,-3.978,180)
    mount(2,"ochre",-2.74,3.978,.0)
    prop(3,TOOLS,-3.216,-1.501,90)
    prop(3,PARTS,-.153,-3.388,180)
    prop(3,"mkf_water_cistern_pod",2.945,-2.728,270,.857)
    prop(3,LOCKER,.452,2.409,270)
    prop(3,BOOKS,-3.607,2.461,90)
    prop(3,"arch_credenza_low",-1.475,3.463)
    mount(3,"water",3.979,-.663,270)
    mount(3,"atlas",-1.474,3.979,.0)
    replacement={"unit_id":UNIT,"parent_shell_id":UNIT,"parent_part_id":TOWER,
                 "origin":list(FOOT),"yaw_deg":YAW,"archetype":"kharis_water_trade",
                 "theme":"desert_bazaar","planet_theme":"arid_frontier","floor_count":4,
                 "has_cellar":False,"has_elevator":True,"footprint_m":[8.486,8.486,18.508],
                 "rooms":rooms,"interior_walls":walls,"interior_doors":doors,
                 "props":props,"structural_details":details,"elevators":[lift],
                 "street_sidewalk_spawn":world(*ROUTE[0],-.348),
                 "flush_street_doorway":{"local_pos":[.0,-4.243,.0],"world_pos":world(.0,-4.243,.0),
                                         "world_normal":direction(YAW),"width_m":2.45,"height_m":2.681}}
    return {"instance":INDEX,"base":stock,"unit":replacement}
