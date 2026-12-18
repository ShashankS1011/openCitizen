"""Static architecture surrounds standard streamed Medina rooms and sockets."""
from __future__ import annotations

from hashlib import sha1
from itertools import product
from math import dist

import numpy as np

from ..kharis_craft import homes
from ..kharis_medina import SIDECARS, MANIFEST
from ..medina_routes import parts_and_bounds
from ....unreal.import_kharis_souk import FOLDER, SCHEMA
from .make import turn
from .site import rounded, hosts


class Shell:
    def __init__(self, seats, name, slot, origin, door, extent, role):
        self.seats=seats
        self.origin=np.asarray(origin)
        self.key="medina_souk_"+name
        self.parts=parts_and_bounds()
        self.spaces={}
        # Match the live district, even where two cells meet on the diagonal.
        site_origin=seats.world(origin)
        unit=min(homes.catalog()[1].values(),key=lambda v:dist(site_origin,v["origin"]))
        self.data=dict(unit_id=self.key,parent_shell_id=self.key,parent_part_id=slot,
                       district=unit["district"],neighborhood_name=unit["neighborhood_name"],
                       wealth=unit["wealth"],seediness=unit["seediness"],planet_theme="arid_frontier",
                       archetype=role,theme="desert_bazaar",origin=site_origin,yaw_deg=seats.yaw,
                       floor_count=2,footprint_m=rounded(extent),
                       flush_street_doorway=dict(local_pos=rounded(door-self.origin),
                           world_pos=seats.world(door),world_normal=rounded(turn(seats.yaw)@[-1.,0.,0.]),
                           width_m=1.97,height_m=2.48),
                       rooms=[],props=[],structural_details=[],interior_walls=[],interior_doors=[])

    def space(self, key, role, floor, rect, z, h, lm, rgb):
        x,y,u,v=rect
        lo=np.subtract((x,y,z),self.origin)
        hi=np.subtract((u,v,z+h),self.origin)
        row=dict(room_id=self.key+"_"+key,role=role,floor_idx=floor,
                 local_aabb=rounded([*lo,*hi]),lighting=dict(color_rgb=list(rgb),lumens=lm))
        self.spaces[key]=row
        self.data["rooms"].append(row)

    def prop(self, key, name, x, y, z, yaw=0.):
        side=self.parts[name]["bounds"]
        corners=np.asarray(list(product(*zip(side[:3],side[3:])))) @ turn(yaw).T
        at=np.asarray((x,y,z))
        local=at-self.origin
        aabb=rounded([*(local+corners.min(0)),*(local+corners.max(0))])
        props=self.data["props"]
        props.append(dict(prop_id=f"{self.key}_{len(props)}",room_id=self.spaces[key]["room_id"],
                          part_id=name,category="furniture",scale=1.,local_pos=rounded(local),
                          world_pos=self.seats.world(at),local_aabb=aabb,yaw_deg=self.seats.bearing(yaw)))


def rooms(seats):
    a=seats.pair
    x,y,z=a.setback,a.y,-a.drop
    g=Shell(seats,"exchange","ks01_exchange",(a.width*.5,-4.,0.),(0.,-6.13,0.),
            (a.width,8.,a.upper+3.6),"kharis_spice_trade")
    g.space("factors","market",0,(.23,-4.319,6.363,-.235),0.,2.97,4260,(1.,.751,.48))
    g.space("samples","tea_room",0,(6.363,-7.73,a.width-.571,-.235),0.,3.066,3610,(1.,.808,.593))
    g.space("vault","foyer",0,(.23,-7.73,6.363,-4.319),0.,2.845,1580,(1.,.713,.417))
    g.space("flight","loft",1,(.239,-7.747,7.73,-4.28),a.upper,3.332,1950,(1.,.782,.56))
    g.prop("factors","arch_checkout_pos_counter",3.288,-2.467,.0)
    g.prop("factors","arch_kharis_spice_rack",3.042,-.691,.0)
    g.prop("factors","arch_wall_terminal_screen",.577,-2.081,.0,90.)
    g.prop("samples","arch_kharis_low_table_cushions",a.width-2.896,-2.374,.024)
    g.prop("samples","arch_kharis_spice_rack",a.width-1.36,-6.327,.0,270.)
    g.prop("samples","arch_kharis_amphora_cluster",a.width-2.68,-6.767,.0,41.)
    b=Shell(seats,"ice","ks01_ice",(x+4.,y-4.,z),(x,y-5.97,z),
            (8.,8.,a.balcony-z+3.664),"kharis_refreshments")
    b.space("coil","kitchen",0,(x+.22,y-4.274,x+7.681,y-.266),z,3.094,3680,(.76,.895,1.))
    b.space("store","market",0,(x+.22,y-7.685,x+7.681,y-4.274),z,3.174,2170,(1.,.78,.577))
    b.space("balcony","balcony",1,(x-.02,y-3.887,x+4.986,y-.913),a.balcony,2.934,0,(1.,.79,.57))
    b.prop("coil","arch_kitchen_counter_compact",x+2.97,y-.784,z)
    b.prop("coil","arch_wall_terminal_screen",x+7.372,y-2.368,z,270.)
    b.prop("store","arch_kharis_spice_rack",x+5.874,y-7.27,z,180.)
    b.prop("store","arch_kharis_amphora_cluster",x+1.571,y-7.153,z,-4.)
    b.prop("balcony","arch_cluttered_desk_gritty",x+2.436,y-3.108,a.balcony,180.)
    return [g.data,b.data]


def connections(seats):
    a=seats.pair
    x,y,z=a.setback,a.y,-a.drop
    u=a.link
    # Open two-point connections. No new ambient patrol loops or fixed NPCs.
    steps=[
        [(-1.331,5.802,-.01),(-2.618,5.802,-.01),(-2.684,3.801,-.018),
         (-2.632,-.198,-.04),(-2.636,-1.851,-.172),(-2.623,-2.68,-.426),(-2.21,-6.13,-.398)],
        [(-2.21,-6.13,-.398),(.69,-6.13,0.),(1.694,-6.716,0.),(u,-6.716,0.),
         (u,-7.6,0.),(u,y-.43,z),(u,y-5.97,z)],
        [(x-2.207,y-5.97,z-.292),(x+.281,y-5.97,z),(u,y-5.97,z),
         (x+7.811,y-5.97,z),(x+9.112,y-5.97,z-.123)],
        [(u,-6.716,0.),(7.823,-6.447,0.),(7.826,-5.223,0.),
         (6.96,-5.223,0.),(1.97,-5.223,a.upper),(1.118,-5.223,a.upper),
         (1.177,-6.813,a.upper),(2.28,-6.813,a.upper),(2.28,-7.866,a.upper),
         (2.28,y-.848,a.balcony),(2.28,y-1.916,a.balcony)],
        [(1.694,-6.716,0.),(1.594,-3.618,.0),(7.543,-3.719,.0),(7.826,-5.223,0.)],
        [(-2.21,-6.13,-.398),(-2.428,-8.464,-.416),(-2.455,-12.513,-.393),(-2.228,-13.982,-.791),
         (-2.518,y-5.97,z-.296),(x-2.207,y-5.97,z-.292)],
    ]
    return [dict(name=f"souk_link_{i:02d}_{j:02d}",closed=False,
                 points=[seats.world(p),seats.world(q)])
            for i,route in enumerate(steps) for j,(p,q) in enumerate(zip(route,route[1:]))]


def markers(seats):
    a=seats.pair
    x,y,z=a.setback,a.y,-a.drop
    return { "souk_west":seats.mark((-5.721,-5.429,-.407),(2.11,-6.37,-.407)),
             "souk_exchange":seats.mark((7.74,-4.195,.0),(3.431,-2.223,.0)),
             "souk_ice":seats.mark((x+6.56,y-4.779,z),(x+1.968,y-2.201,z)),
             "souk_roof":seats.mark((4.656,y-1.725,a.balcony),(1.171,y-1.738,a.balcony)) }


def layer(seats, modules):
    names=[m.key for m in modules]
    required=[FOLDER+"/SM_"+key for key in names]
    blocks=[pkg+".SM_"+key for pkg,key in zip(required,names)]
    cuts,support=hosts(seats,modules)
    return dict(schema=SCHEMA,site="mos_karran_v2",base_seed=202612,
                interiors_sha1=sha1((SIDECARS/MANIFEST).read_bytes()).hexdigest(),
                required=required,blocks=blocks,block_part_ids=names,cuts=cuts,supports=support,
                instances=[[i,0,*seats.world(m.xyz),seats.bearing(m.yaw)] for i,m in enumerate(modules)],
                full_shells=rooms(seats),player_spots=markers(seats),
                walk_paths=connections(seats),npc_spots=[],lights=[])
