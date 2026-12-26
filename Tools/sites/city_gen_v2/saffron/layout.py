"""Fitted interiors, market structures, street sellers and local express service."""
from __future__ import annotations

import json
import math

from . import housing, kit, paving, port, shops
from .plan import (ALLEY, BALCONY, BASE, CAFE, CAPITOL, CLINIC, DECK, DOWN, END, KITCHEN,
                   LAND, LOFT, MANIFEST, NOODLE, PRIZE, REST, SCHEMA, START, STATION, STREET_X,
                   TIME_CARD, WEST, X, centre, heading, package, upstairs)


HANDOFF="sm01_handoff"
BAR="sm01_marketbar"
COUNTER="sm01_counter"
BAKER=(.663,2.889)
MEDIC=(-1.25,2.)
AGENT=(-5.94,-5.603)
ARM="mkhs_designer_accent_armchair_1m"
CARD="mktr_ticket_holo_kiosk_2m"
SPAN="mkvm_alley_overhead_lantern_span_6m"
FOLD="mkvm_alley_folding_noodle_table_2m"
NOODLE_SIGN="mku_flicker_noodle_sign_2m"
REUSED={ARM:"MicroKitHighSociety",NOODLE_SIGN:"MicroKitUnderworldGrunge"}
COOL=[.671,.871,1.]
ROOM=[1.,.762,.51]
GOLD=[1.,.559,.261]
PERIWINKLE=[.619,.737,1.]


def climb():
    yield X,START,LAND
    for j,(a,h,b,k,n) in enumerate(upstairs()):
        if j:
            yield X,a,h
        yield X,b,k
    yield X,DOWN,DECK
    yield X,BASE,ALLEY


def visits(data):
    for i,v in enumerate(data["npc_spots"]):
        if not v.get("windows"):
            continue
        points=[v["point"]]+[mark["point"] for mark in v["windows"]]
        yield f"window_{i}",points+[points[0]]


def trails():
    yield "bakery",[centre(CAFE,x,y) for x,y in ((1.2,-6.91),(1.15,-2.681),(.623,1.071))]
    yield "clinic",[centre(CLINIC,x,y) for x,y in ((.0,-7.83),(.0,-5.3),(-1.063,.311))]
    for key,ref in (("capitol",CAPITOL),("neon",STATION)):
        yield key+"_concourse",[centre(ref,x,y) for x,y in ((.0,-8.83),(-.4,-7.55),(-4.,-7.689),
                                                         (AGENT[0],-7.748))]
    q=centre(STATION,.0,-16.685,-1.65)
    yield "turnstile",[centre(STATION,-.4,-7.55),centre(STATION,.0,-8.83),centre(STATION,1.82,-9.659,-.024)]
    yield "lantern_street",[centre(STATION,1.82,-9.659,-.024),centre(STATION,.0,-11.492,-.024),
                            centre(STATION,.0,-12.685,-.024),q,(-369.835,723.98,LAND),
                            (-365.444,725.99,LAND),(X,726.396,LAND),(X,START,LAND)]
    yield "arcade",[(STREET_X,725.99,LAND),(STREET_X,730.8,LAND),(STREET_X,737.,LAND),
                    (STREET_X,742.959,LAND),(STREET_X,746.751,LAND),(STREET_X,751.76,19.98)]
    yield "lamps",[(STREET_X,730.8,LAND),(-367.449,730.8,LAND)]
    yield "stalls",[(STREET_X,737.,LAND),(-368.811,737.,LAND),(-368.811,742.959,LAND),
                     (STREET_X,742.959,LAND)]
    yield "steps",list(climb())
    for name,(_,_,a,z,_) in zip(("tea","record"),upstairs()):
        y=a+REST*.5
        target=(735.696,-351.901) if name=="tea" else (738.041,-352.143)
        yield name,[(X,y,z),(-353.108,y,z),(-353.108,target[0],z),(target[1],target[0],z)]
    yield "balcony_lane",[(-353.108,730.227,LOFT),(-353.108,742.918,LOFT)]
    yield "upper_lane",[(X,BASE,ALLEY),(X,781.53,ALLEY),(-354.39,781.53,23.67),(-352.312,781.53,23.67),
                        (-344.54,781.53,23.67),(-337.548,781.53,23.67)]
    yield "prize",[(-352.312,781.53,23.67),(-351.305,782.622,23.67)]
    yield "kitchen",[(-352.312,781.53,23.67),(-350.957,782.614,23.67)]
    yield "supper",[(X,781.53,ALLEY),(-366.629,781.53,ALLEY),(-366.629,778.79,ALLEY)]
    yield "express",[(-337.548,779.922,23.67),(-337.548,781.53,23.67),(-337.548,783.164,23.67)]


class Plan:
    def __init__(self,base,directory,*,quay=False):
        if base["name"]!="meridian_next_v2" or base["seed"]!=202612 or base["seeded_staff_count"]!=141:
            raise ValueError("A different host was supplied")
        self.base=base
        self.paths=dict(zip(base["block_part_ids"],base["blocks"]))
        for name,kitname in REUSED.items():
            self.paths[name]=f"/Game/Art/Modular/{kitname}/SM_{name}.SM_{name}"
        self.data=dict(schema=SCHEMA,base_version=base["version"],base_seed=base["seed"],instances=[],blocks=[],
                       block_part_ids=[],required=[],staff_updates=[],npc_spots=[],walk_paths=[],lights=[],
                       player_spots={},transfers=[])
        manifest=json.loads((directory/MANIFEST).read_text())
        piers={"sm01_"+s for s in port.PARTS}
        self.parts={item["id"] for item in manifest["parts"] if (item["id"] in piers)==quay}
        for item in manifest["parts"]:
            if item["id"] not in self.parts:
                continue
            pid=item["id"]
            self.paths[pid]=package(pid)
            self.data["required"].append(package(pid).split(".")[0])
            if item.get("collision_triangles"):
                self.data["required"].append(package(pid+"_c").split(".")[0])

    def put(self,pid,point,angle=.0):
        ids=self.data["block_part_ids"]
        if pid not in ids:
            ids.append(pid)
            self.data["blocks"].append(self.paths[pid])
        self.data["instances"].append([ids.index(pid),0 if pid in self.parts else 2,
                                       *[round(a,4)for a in point],round(angle%360.,4)])
        if pid+"_glass" in self.parts:
            self.put(pid+"_glass",point,angle)

    def spot(self,key,p,facing,note):
        self.data["player_spots"]["saffron_"+key]=dict(point=list(p),facing=heading(facing),note=note)

    def light(self,p,lumens=3270.,colour=ROOM,radius=5.8,source=.31,kind="lane_lantern"):
        self.data["lights"].append(dict(kind=kind,point=list(p),colour=colour,lumens_suggested=lumens,
                                         radius_m=radius,source_radius_m=source))

    def person(self,p,facing,role,note,pose="stand",social=False):
        row=dict(point=list(p),facing=heading(facing),role=role,note=note,pose=pose)
        if social:
            row["social"]=True
        self.data["npc_spots"].append(row)

    def browse(self,stops):
        """Place the previous visitor on a circuit. Zero dwell is a steering point."""
        self.data["npc_spots"][-1]["windows"]=[
            dict(point=list(p),facing=heading(yaw),seconds=hold) for p,yaw,hold in stops]

    def adjust(self,index,role,p,facing,pose):
        old=self.base["npc_spots"][index]
        if old["role"]!=role or "staff" not in old["note"]:
            raise ValueError("Original counter assignments have changed")
        self.data["staff_updates"].append(dict(index=index,previous=old["point"],replacement=dict(
            old,point=list(p),facing=heading(facing),pose=pose)))

    def service(self):
        for pid,frame in (("sm01_baker",CAFE),("sm01_triage",CLINIC)):
            self.put(pid,frame[:3],frame[3])
        self.put(HANDOFF,centre(CAFE,BAKER[0],BAKER[1]-.35),CAFE[3])
        self.adjust(70,"bartender",centre(CAFE,*BAKER,.004),CAFE[3]-90.,"serve")
        self.adjust(83,"medbay_medic",centre(CLINIC,*MEDIC,.004),CLINIC[3]-84.,"serve_side")
        self.spot("bakery",centre(CAFE,1.2,-6.91),CAFE[3]+94.,"Crown Quay morning pastries")
        self.spot("clinic",centre(CLINIC,.0,-7.83),CLINIC[3]+98.,"Examination bay")
        self.light(centre(CAFE,.618,1.927,2.326),1490.,ROOM,3.43,.45,"cafe_pendants")
        self.light(centre(CLINIC,-1.653,.235,2.597),1230.,COOL,3.881,.64,"triage")
        self.light(centre(CLINIC,-4.927,-4.152,2.641),1940.,COOL,4.9,.55,"intake")
        for frame,gate in ((CAPITOL,"Concord Capitol"),(STATION,"Neon Market")):
            self.put("sm01_lights",frame[:3],frame[3])
            self.put("sm01_desk",centre(frame,*AGENT),frame[3])
            self.person(centre(frame,*AGENT,.012),frame[3]-90.,"worker",gate+" ticket clerk","serve_side")
            self.person(centre(frame,6.348,-6.963,.009),frame[3]+153.,"pilot",gate+" commuter")
            self.browse([(centre(frame,x,y,.009),frame[3]+yaw,delay) for x,y,yaw,delay in (
                (4.869,-7.64,93.,5.4),(1.572,-7.818,107.,2.1),(1.631,-8.651,-101.,.0),(3.751,-8.002,168.,3.7),(5.621,-7.251,26.,.0))])
            for x in (-3.59,.0,3.22):
                self.light(centre(frame,x,-6.971,3.216),5290.,COOL if x else ROOM,6.213,.68,"turnstiles")
            self.light(centre(frame,AGENT[0],AGENT[1]-.97,2.539),2140.,ROOM,4.18,.43,"ticket_office")
            self.light(centre(frame,8.781,-5.178,2.469),3680.,COOL,5.813,.56,"concourse")
        self.spot("agent",centre(CAPITOL,.0,-8.83),CAPITOL[3]+159.,"Concord Capitol ticket office")
        self.spot("coast",centre(CAPITOL,-.4,-7.55),CAPITOL[3]+171.,"Neon Market train")
        self.spot("start",centre(STATION,-.4,-7.55,.01),STATION[3]-77.,"Neon Market station")
        self.spot("gallery",(X,START-.91,LAND),90.,"Lantern House balconies")
        self.spot("arcade",(STREET_X,725.99,LAND),90.,"Lantern Street shopping")
        self.spot("lane",(X,BASE+.381,ALLEY),88.,"Saffron Kitchen and Upper Terrace")
        self.spot("express",(-352.312,781.53,23.67),.0,"Night Express")

    def massing(self):
        for label,p in (("rise",kit.STAIR),("gantry",kit.SPAN),("galleries",kit.HALL),
                ("repair",kit.ARCADE),("pavilion",shops.TEA_HALL),("lookout",kit.LOOKOUT),
                ("street",paving.COURT),("terrace",paving.UPPER),
                ("lantern",(WEST,730.8,LAND)),("corner",(*housing.OLD[:2],LAND))):
            self.put("sm01_"+label,p,90. if label=="lantern" else .0)
        self.put("sm01_sill",centre(STATION,.0,-16.685,-1.65),STATION[3])
        self.put("sm01_clock",TIME_CARD[:3],TIME_CARD[3])
        self.put("sm01_stamp",PRIZE[:3])
        self.put(HANDOFF,(NOODLE[0],NOODLE[1]-.35,NOODLE[2]))
        for (x,y,z),n in ((housing.TOWER,housing.STACKS),(housing.OLD,housing.OLD_STACKS)):
            for k in range(n):
                self.put("sm01_floor" if k%3 else "sm01_loft",(x,y,z+housing.LEVEL*k),180. if k%2 else .0)
            self.put("sm01_cooling" if n==housing.STACKS else "sm01_tank",(x,y,z+n*housing.LEVEL))
        for i,(x,y,z) in enumerate(shops.KIOSKS):
            self.put(CARD,(x,y,z),-90.)
            stop="crown_quay" if i==0 else "capitol"
            ticket=next(v for v in self.base["high_line"]["transfers"] if
                        v["from"]=="neon_market" and v["to"]==stop)
            self.data["transfers"].append(dict(ticket,reader=[round(x-.29,4),y,z+1.38],
                    label="Night Express to "+("Crown Quay" if i==0 else "Capitol")+"  /  fast travel"))

    def furnishings(self):
        self.put("mkf_tool_workbench_4m",(-373.29,742.876,LAND),90.)
        self.put("mku_grimy_vending_kiosk_2m",(-373.706,733.008,LAND),90.)
        self.put("mkvm_alley_crate_barrel_alcove_3m",(-369.17,746.357,LAND),71.)
        self.put("mku_metal_milk_crate_stack_1m",(-371.06,743.923,LAND),-21.)
        for x,y,h,a in ((-372.872,721.577,LAND,37.),(-355.98,745.716,LAND,82.),
                        (-361.06,788.77,ALLEY,165.),(-375.602,781.271,ALLEY,19.)):
            self.put("mkhs_sculpted_olive_tree_planter_3m",(x,y,h),a)
            self.put("meridian_next_olive_crown",(x,y,h),a-12.)
        self.put("mku_overhead_cable_festoon_6m",(-365.835,721.09,LAND),-6.)
        self.put("mkst_neighborhood_holo_map_kiosk_3m",(-360.717,722.541,LAND),192.)
        self.put("mkvm_alley_folding_noodle_table_2m",(-369.383,734.104,LAND),-35.)
        self.put(BAR,shops.TEA[:3],shops.TEA[3])
        for x,y,yaw in ((-368.671,773.267,91.),(-369.614,782.521,18.),(-343.644,727.933,181.)):
            self.put("mkst_cafe_bistro_patio_set_3m",(x,y,ALLEY if y>750 else LAND),yaw)
        for y in (772.13,783.739):
            self.put("mkl_potted_palm_planter",(-371.113,y,ALLEY))
        self.put("mkf_civic_planter_bench_4m",(-366.689,788.316,ALLEY),.0)
        self.put(NOODLE_SIGN,(-355.235,784.475,26.664),-90.)
        self.put("mku_steam_vent_grate_2m",(-357.026,784.331,ALLEY),-90.)
        self.put("mku_tangled_pipe_manifold_4m",(-369.817,789.71,ALLEY),180.)
        # Sheltered mezzanines and a pair of window seats overlooking the lane.
        for z in (LOFT,BALCONY):
            for y,angle in ((730.322,-5.),(740.317,19.)):
                self.put(ARM,(-350.496,y,z),-90.+angle)
            self.put(FOLD,(-351.761,732.404,z),33. if z==LOFT else -11.)
            self.put("mkl_potted_palm_planter",(-349.794,743.201,z),5.)
        self.put(HANDOFF,(-350.43,735.696,LOFT),-90.)
        self.put("mku_grimy_vending_kiosk_2m",(-349.637,735.865,BALCONY),-90.)
        self.put(BAR,(-351.386,740.234,LAND),-90.)
        self.put("mku_grimy_vending_kiosk_2m",(-350.279,731.817,LAND),-90.)
        self.put("mkl_potted_palm_planter",(-352.818,743.437,LAND))
        self.put("mkf_civic_planter_bench_4m",(-352.661,726.666,LAND),180.)
        self.put("mkst_cafe_bistro_patio_set_3m",(-348.009,725.733,LAND),-45.)
        self.put("mku_steam_vent_grate_2m",(-341.679,741.448,LAND),61.)

    def crowd(self):
        self.person((WEST,730.8,LAND),.0,"merchant","Lantern maker","serve_side")
        self.person((-371.739,737.103,LAND),-9.,"trader","Iron and Silk","serve_side")
        self.person((-372.33,742.16,LAND),177.,"mechanic","Chiller repairs","serve")
        self.person(NOODLE,-90.,"bartender","Saffron Kitchen","serve")
        self.person((-369.84,777.978,ALLEY),.0,"bartender","Upper Terrace","serve")
        self.person((-350.08,735.696,LOFT),180.,"bartender","Saffron Tea","serve")
        self.person((-351.036,740.234,LAND),180.,"bartender","Red Lantern court","serve")
        loops={
            "Fruit buyer":[((-367.116,727.51,LAND),127.,3.2),((-366.713,732.301,LAND),-164.,6.7),
                           ((-368.339,735.864,LAND),149.,4.9),((-366.226,736.79,LAND),-63.,.0),
                           ((-365.196,731.731,LAND),-38.,3.1),((-366.114,727.663,LAND),-148.,.0)],
            "Lantern Street":[((-367.569,740.554,LAND),173.,1.7),((-369.143,742.623,LAND),172.,4.8),
                              ((-368.444,744.862,LAND),-117.,4.6),((-364.232,744.944,LAND),81.,5.1)],
            "Overnight pilot":[((-344.671,737.954,LAND),-.5,5.2),((-344.934,742.312,LAND),139.,4.7),
                                ((-344.151,738.695,LAND),-81.,.0)],
            "Express passenger":[((-337.689,782.823,23.67),4.,5.4),((-338.04,780.143,23.67),-29.,4.9),
                                 ((-341.663,780.148,23.67),-111.,3.8),((-340.387,782.789,23.67),96.,2.9)],
            "Bridge visitors":[((X-1.011,757.916,DECK),144.,3.6),((X-1.147,766.369,DECK),-145.,6.2),
                               ((X-.946,762.211,DECK),167.,2.1),((X-1.162,754.005,DECK),-161.,2.6)],
            "Neighbourhood supper":[((-367.558,780.704,ALLEY),-145.,3.7),((-366.631,778.202,ALLEY),145.,6.84),
                                     ((-366.575,776.232,ALLEY),-106.,3.4),((-366.479,782.723,ALLEY),69.,.0)],
        }
        for p,yaw,role,title in (
                ((-370.611,725.813,LAND),-124.,"worker","Fruit buyer"),
                ((-364.412,741.213,LAND),143.,"traveller","Lantern Street"),
                ((-344.411,732.284,LAND),171.,"pilot","Overnight pilot"),
                ((-350.158,738.219,BALCONY),-162.,"merchant","Record shop"),
                ((-341.513,780.417,23.67),63.,"trader","Lane merchant"),
                ((-339.255,783.152,23.67),-138.,"traveller","Express passenger"),
                ((X-1.084,751.595,DECK),175.,"traveller","Bridge visitors"),
                ((-367.484,783.842,ALLEY),-131.,"merchant","Neighbourhood supper")):
            self.person(p,yaw,role,title,"serve_side" if title=="Record shop" else "stand")
            if title in loops:
                self.browse(loops[title])
        for title,p,q,angles in (
             ("Fountain court",(-346.642,743.16,LAND),(-347.037,744.868,LAND),(107.,-65.)),
             ("Upper Terrace",(-364.293,777.294,ALLEY),(-364.572,779.115,ALLEY),(116.,-92.))):
            self.person(p,angles[0],"traveller",title,social=True)
            self.person(q,angles[1],"meridian_citizen_a",title,social=True)

    def lighting(self):
        for p in ((-368.623,730.792,20.163),(-370.46,737.029,20.435),(-371.291,742.661,20.483),
                  (-374.49,726.392,20.988),(-365.128,722.453,20.89),(-356.082,781.43,27.11)):
            self.light(p,4870.,GOLD,7.247)
        for y,z in ((730.51,21.754),(740.713,25.955),(747.948,29.188),(757.708,29.546),
                    (765.713,29.948),(773.288,27.883)):
            self.light((X,y,z),3890.,ROOM,7.4,.482)
        for h in (LAND,LOFT,BALCONY):
            for y in (730.455,735.045,741.171):
                self.light((-351.88,y,h+2.267),1630.,PERIWINKLE if h==BALCONY else ROOM,4.204,.411,"shophouse")
        for x,y in ((-368.415,777.511),(-369.974,781.581),(-368.416,772.616),
                    (-352.454,782.417),(-347.313,783.12),(-343.941,780.251)):
            self.light((x,y,26.118),2310.,ROOM,4.616,.421,"night_kitchen")
        for p in ((-354.165,780.631,26.2),(-337.111,781.76,26.51),(-364.857,783.731,27.45),
                  (-343.767,733.382,21.897),(-343.767,744.12,21.797),(-380.109,728.37,21.747)):
            self.light(p,3470.,COOL,6.311,.37,"neon")
        # Let the shop interior stay legible in rain. These are small,
        # short throw fittings inside the shade, separate from face fill.
        self.light((-369.943,731.736,19.953),8260.,GOLD,3.319,.564,"sample_rack")
        self.light((-369.918,729.797,19.887),5830.,ROOM,2.921,.477,"sample_rack")
        self.light((-350.681,737.344,25.869),8440.,GOLD,3.649,.556,"listening_room")
        self.light((-350.804,739.637,25.868),4970.,PERIWINKLE,3.538,.336,"listening_room")
        self.light((-351.687,784.272,26.158),7510.,ROOM,4.367,.578,"stove")
        self.light((-369.12,739.483,20.158),7830.,GOLD,5.837,.541,"lane_lantern")
        self.light((-358.424,731.644,22.048),6940.,GOLD,6.126,.519,"lane_lantern")
        for frame in (CAPITOL,STATION):
            self.light(centre(frame,-6.218,-6.334,2.611),6530.,ROOM,4.368,.525,"ticket_window")

    def build(self):
        self.service()
        self.massing()
        self.furnishings()
        self.crowd()
        self.lighting()
        for name,chain in (*trails(),*visits(self.data)):
            for i,(a,b) in enumerate(zip(chain,chain[1:])):
                self.data["walk_paths"].append(dict(name=f"saffron_{name}_{i}",points=[list(a),list(b)],closed=False))
        # The regular Sundial version is fitted to the older sites on load.
        if self.parts-{COUNTER,"sm01_shopfront"}-set(self.data["block_part_ids"]):
            raise ValueError("Unplaced structure")
        return self.data


def generate(base,directory):
    market=Plan(base,directory).build()
    quay=Plan(base,directory,quay=True)
    port.furnish(quay)
    for name,chain in visits(quay.data):
        for i,(a,b) in enumerate(zip(chain,chain[1:])):
            quay.data["walk_paths"].append(dict(name=f"parcels_{name}_{i}",points=[list(a),list(b)],closed=False))
    if not quay.parts.issubset(quay.data["block_part_ids"]):
        raise ValueError("Unplaced pier equipment")
    market["quay_service"]={k:v for k,v in quay.data.items()
                            if k not in ("transfers","staff_updates","schema","base_version","base_seed")}
    return market

