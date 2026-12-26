"""Assemble the piers, their transit links and their own service roster."""
from __future__ import annotations

from copy import deepcopy
import json
import math

from ....world.orbital_decks.parts import package as orbital_path
from .. import retide
from ..neighbours import face
from . import kit
from .plan import (BAR, BASE, BERTHS, BOARDING, CAB, CAR_X, COUNTER, DECK, END, FIRST,
                   FLOORS, FRAME, HEIGHT_M, JOIN, KIOSK, LENGTH_M, LOFT, MAIN_Y, MANIFEST,
                   NAMES, PIER_TURN, PIER_Y, RIBS, SCHEMA, SCREEN, STAIR_X, START, UPPER, WIDTH_M, X, cab,
                   heading, package, reader, stairs, world)


SITE_KEY="meridian_next_v2"
BENCH="mkf_civic_planter_bench_4m"
PALM="mkl_potted_palm_planter"
OLIVE="mkhs_sculpted_olive_tree_planter_3m"
ARM="mkhs_curved_velvet_lounge_sofa_4m"
TABLE="mkst_cafe_bistro_patio_set_3m"
ORRERY="mkhs_gilded_astrolabe_sculpture_4m"
HELP="mkst_neighborhood_holo_map_kiosk_3m"
TOOL="mkf_tool_workbench_4m"
CARGO="mkf_strapped_cargo_cluster"
CAR_YARD="mkvm_dockside_davit_cargo_hoist_4m"
REEL="mkf_cable_reel_and_hoses"
BOLLARD="mktr_charging_dock_bollard_2m"
HYDRANT="mkst_fire_suppression_hydrant_pylon_2m"


def walk_route():
    """Spice Pier over the original railing, on to all five numbered gates."""
    yield "boarding",[(.0,.0,.0),JOIN,(BOARDING,.0,.0),(FIRST,.0,BASE),(-43.8,.0,BASE),
                      (STAIR_X,.0,BASE),(-56.146,.0,BASE),(-60.28,.0,BASE)]
    yield "customs",[(STAIR_X,.0,BASE),(-51.84,3.791,BASE)]
    runs=[]
    for y,z,end,top in stairs():
        runs.extend(((STAIR_X,y,z),(STAIR_X,end,top)))
    yield "stairs",[(STAIR_X,.0,BASE),*runs,(STAIR_X,-22.53,DECK),(-56.146,-22.53,DECK)]
    yield "departures",[(-60.28,.0,DECK),(-56.146,.0,DECK),(-56.146,-6.11,DECK),
                        (-56.146,-22.53,DECK),(X,-25.166,DECK),(X,MAIN_Y,DECK)]
    by_reader=[(-62.853,reader(i)[1],DECK) for i in range(len(BERTHS))]
    yield "express",[(-56.146,-6.11,DECK),*by_reader,(-62.853,-21.645,DECK),(-56.146,-22.53,DECK)]
    yield "lantern",[(-60.28,.0,LOFT),(X,.0,LOFT),(X,4.046,LOFT)]
    yield "skyway",[(x,MAIN_Y,DECK) for x in RIBS]
    for x,label in zip(BERTHS,NAMES):
        yield label,[(x,MAIN_Y,DECK),(x,-45.769,DECK),(x,-57.37,DECK)]
        yield label+"_gate",[(x,-45.769,DECK),(x+2.036,-45.769,DECK)]
        yield label+"_call",[(x,-45.769,DECK),(x-1.978,SCREEN[1],DECK)]


class Layout:
    def __init__(self,base,directory):
        self.catalog={s:t for s,t in zip(base["block_part_ids"],base["blocks"])}
        self.catalog[BAR]=orbital_path(BAR)
        src=json.loads((directory/MANIFEST).read_text())
        self.parts={q["id"] for q in src["parts"]}
        # Check every inbound ferry, so the terminal and the landing agree.
        if base["name"]!=SITE_KEY or base["seed"]!=202612 or len(base["pads"])!=12:
            raise ValueError("Incorrect base city")
        # The hall stands where it was planned; the pier below follows the sea of the planet's size.
        self.tide=retide.since_plan()
        frame,turn=list(FRAME[:3]),deepcopy(PIER_TURN)
        for p in (frame,*turn):
            self.tide(p)
        routes=[v for v in base["high_line"]["ferry_transfers"] if v["to"]==4]
        if len(routes)<2 or any(math.dist(v["arrival"],frame)>.017 for v in routes):
            raise ValueError("The ferry approach to Spice Pier has changed")
        paths=[v for v in base["walk_paths"] if isinstance(v,dict) and v.get("name")=="ferry_4"]
        points=paths[0]["points"] if len(paths)==1 else []
        if (tuple(points[28:31])!=turn or tuple(points[32:35])!=turn[::-1]
                or not paths[0].get("closed")):
            raise ValueError("The Spice Pier lower stair walk has changed")
        self.data=dict(schema=SCHEMA,base_version=base["version"],base_seed=base["seed"],
                       detour=dict(walk="ferry_4",turn=list(deepcopy(PIER_TURN)),replacement=world(*JOIN)),
                       pier=base["pads"][3]["centre"],arrival=list(FRAME[:3]),pads=[],instances=[],
                       block_part_ids=[],blocks=[],required=[],elevators=[cab()],
                       transfers=[],npc_spots=[],walk_paths=[],lights=[],player_spots={})
        for item in src["parts"]:
            pid=item["id"]
            self.catalog[pid]=package(pid)
            mesh=self.catalog[pid].split(".")[0]
            self.data["required"].append(mesh)
            if "collision_triangles" in item:
                self.data["required"].append(mesh+"_c")
        self.data["required"].append(orbital_path(BAR).split(".")[0]+"_c")

    def instance(self,pid,x,y,z,yaw=.0):
        # Indices are local to this expansion. The live loader resolves the
        # full package, preserving a same-named V6 counter in the base kit.
        ids=self.data["block_part_ids"]
        for name in (pid,pid+"_glass") if pid+"_glass" in self.parts else (pid,):
            if name not in ids:
                self.data["blocks"].append(self.catalog[name])
                ids.append(name)
            self.data["instances"].append([ids.index(name),0 if name in self.parts else 2,
                                           *world(x,y,z),round(yaw+FRAME[3],5)])

    def public_port(self):
        self.instance("cq01_span",*kit.BRIDGE_ORIGIN)
        for name in ("pavilion","cupola","desks"):
            self.instance("cq01_"+name,*kit.HALL_ORIGIN)
        for x in RIBS:
            self.instance("cq01_promenade",x,MAIN_Y,DECK)
            for side in (-1,1):
                opening=(x in BERTHS and side<0) or (x==X and side>0)
                self.instance("cq01_exit" if opening else "cq01_window",x,MAIN_Y+side*5.743,DECK,
                              .0 if side>0 else 180.)
        self.instance("cq01_end",RIBS[0]-5.848,MAIN_Y,DECK,90.)
        self.instance("cq01_end",RIBS[-1]+5.848,MAIN_Y,DECK,-90.)
        self.instance("cq01_board",X,MAIN_Y,DECK)
        for i,(x,label) in enumerate(zip(BERTHS,NAMES)):
            side=(-1)**i
            self.data["pads"].append(dict(name=f"Capital {i+1:02} {label}",centre=world(x,PIER_Y,DECK),
                nose=heading(-90.),ramp_foot=world(x,PIER_Y+9.,DECK),
                terminal_centre=world(x+SCREEN[0],SCREEN[1],DECK+SCREEN[2]),size_m=[LENGTH_M,WIDTH_M],clear_height_m=HEIGHT_M,checked_clear=True))
            self.instance("cq01_berth",x,PIER_Y,DECK)
            self.instance("cq01_crossing",x,-46.5,DECK)
            self.instance("cq01_"+label.lower(),x,-46.5,DECK)
            self.instance("cq01_crane",x+side*53.663,PIER_Y+78.,DECK,180.*(i%2))
            self.instance(CAR_YARD,x-side*53.514,PIER_Y+78.016,DECK,90.*side)
            for j,pid in enumerate((CARGO,REEL,CARGO,BOLLARD) if i%2 else (TOOL,CARGO,REEL)):
                self.instance(pid,x-side*(51.438+2.83*(j%2)),PIER_Y+72.22-5.946*j,DECK,90.*side)
            self.instance(HYDRANT,x-4.363,-48.758,DECK,90.)
            # The number belongs to the actual ship pad, not a duplicate
            # destination marker. The reverse machine returns to the hall.
            u,v,z=reader(i)
            self.instance(KIOSK,u,v,z,90.)
            self.instance(KIOSK,x+4.244,-45.769,DECK,-90.)
            def link(label,button,target,yaw):
                self.data["transfers"].append(dict(label=label+"  /  fast travel",reader=world(*button),
                                                  arrival=world(*target),heading=heading(yaw)))
            link(f"Capital Quay express to {label} 0{i+1}",(u+.319,v,z+1.379),(x,-48.48,DECK),-90.)
            link("Return to Capital Quay terminal",(x+3.925,-45.769,DECK+1.379),(-57.392,-18.37,DECK),86.)

    def furniture(self):
        def placed(z,batch):
            for source,x,y,angle in batch:
                self.instance(source,x,y,z,angle)
        placed(BASE,(
            (OLIVE,-45.862,-4.597,-27.),(PALM,-45.613,4.225,-17.),
            (PALM,-58.601,6.982,-21.),(HELP,-60.492,8.167,13.),
            (BENCH,-63.651,9.746,16.),(BENCH,-65.024,-10.461,90.),
            (OLIVE,-64.343,-14.871,-27.),(BENCH,-64.981,-19.471,90.),
            (TABLE,-60.009,-18.293,31.),(TABLE,-54.751,-20.344,-17.),
            (ARM,-45.481,8.251,-90.),(PALM,-60.431,-21.798,13.),
            (ORRERY,-58.136,-10.299,91.)))
        placed(DECK,(
            (OLIVE,-46.032,2.844,-27.),(BENCH,-54.096,9.857,.0),
            (ARM,-65.001,7.893,90.),(ORRERY,-58.104,6.672,-16.),
            (HELP,-49.311,8.005,.0),(PALM,-62.148,10.388,141.),
            (PALM,-65.071,-21.676,-71.),(ARM,-45.093,-8.332,-90.),
            (ARM,-45.218,-15.342,-90.),(PALM,-45.321,-19.549,-33.)))
        placed(LOFT,(
            (BAR,*UPPER,.0),(TABLE,-49.117,5.153,-15.),(TABLE,-60.118,7.246,32.),
            (ARM,-45.113,4.6,-90.),(PALM,-45.11,9.659,.0),
            (ARM,-65.272,6.947,90.),(PALM,-64.083,10.149,-13.),
            (OLIVE,-45.641,-3.372,-66.),(ARM,-45.344,-8.752,-90.),
            (TABLE,-49.91,-8.298,17.),(TABLE,-55.,-12.493,-61.),
            (ARM,-58.117,-21.748,180.),(ARM,-51.351,-21.631,180.),
            (PALM,-45.534,-21.024,19.),(ORRERY,-60.8,-9.431,-84.),
            (TABLE,-62.212,-16.145,-16.),(ARM,-65.039,-15.091,90.)))
        for j,x in enumerate(RIBS[1:-1],1):
            if x in BERTHS or x==X:
                continue
            if j%4==2:
                self.instance(ARM,x,MAIN_Y+4.34,DECK)
                self.instance(PALM,x+3.81,MAIN_Y+4.166,DECK,j*33.)
            elif j%4==1:
                self.instance(BENCH,x,MAIN_Y-4.127,DECK,180.)
            elif j%4==3:
                self.instance(TABLE,x-.814,MAIN_Y-3.752,DECK,-18.+9.*(j%5))
                self.instance(PALM,x+2.761,MAIN_Y-4.281,DECK,j*47.)
            elif j%4==0:
                self.instance(OLIVE,x-2.635,MAIN_Y+4.028,DECK,j*69.)
                self.instance(PALM,x+1.883,MAIN_Y-4.146,DECK,j*21.)

    def people(self):
        def post(key,role,x,y,z,angle,pose="stand"):
            self.data["npc_spots"].append(dict(note=key,point=world(x,y,z),facing=heading(angle),role=role,pose=pose))
        post("Spice Pier reception","dock_master",COUNTER[0],COUNTER[1]+1.061,BASE,-90.,"serve_side")
        post("Waterbus enquiries","trader",-60.892,4.906,BASE,-60.,"serve_side")
        post("Baggage attendant","worker",-51.391,-17.431,BASE,-89.)
        post("Capital Quay dispatcher","trader",-54.471,5.136,DECK,-106.,"serve_side")
        post("Lantern Room","bartender",UPPER[0],UPPER[1]+.35,LOFT,-90.,"serve")
        post("Off duty courier","pilot",-58.873,-14.484,LOFT,-83.)
        post("Berth controller","officer",-52.362,-32.326,DECK,145.)
        for i,(x,name) in enumerate(zip(BERTHS,NAMES)):
            post(name+" check in","trader" if i%2 else "worker",x-3.973,-43.649,DECK,.0,"serve_side")
            post(name+" launch crew","mechanic",x+25.178,-55.044,DECK,-121.,"serve_side")
        for i in (1,4):
            x=BERTHS[i]
            post(NAMES[i]+" arrivals","traveller",x-2.636,-30.232,DECK,.0)
            post(NAMES[i]+" arrivals","pilot",x-.948,-30.078,DECK,180.)
            face(*self.data["npc_spots"][-2:],-1)
        def point(key,p,yaw):
            self.data["player_spots"]["quay_"+key]=dict(note=key.replace("_"," "),point=world(*p),facing=heading(yaw))
        for name,pos,angle in (
             ("pier",(.0,.0,.0),180.),("boarding",(-28.2,.0,BASE),180.),
             ("office",(COUNTER[0],4.224,BASE),90.),("main",(-60.01,.0,DECK),.0),
             ("lantern",(UPPER[0],4.21,LOFT),90.),("express",(-60.921,-11.666,DECK),180.),
             ("gallery",(X,-28.134,DECK),-90.),("outer",(BERTHS[-1],-54.946,DECK),-90.)):
            point(name,pos,angle)
        for label,route in walk_route():
            for i,(a,b) in enumerate(zip(route,route[1:])):
                self.data["walk_paths"].append(dict(name=f"quay_{label}_{i}",points=[world(*a),world(*b)],closed=False))

    def illuminate(self):
        ivory=(1.,.844,.657)
        steel=(.76,.86,1.)
        brass=(1.,.613,.341)
        def lamp(label,x,y,z,lm,r,colour=ivory,size=.454):
            self.data["lights"].append(dict(kind=label,point=world(x,y,z),colour=list(colour),
                           lumens_suggested=lm,radius_m=r,source_radius_m=size))
        for i,x in enumerate(RIBS):
            lamp("concourse",x,MAIN_Y,DECK+5.66,16835,9.233,steel if i%5==3 else ivory,.729)
        for i,x in enumerate(BERTHS):
            lamp("waiting",x,MAIN_Y+3.021,DECK+3.872,3147,5.422,brass if i%2 else steel)
            lamp("reader",x-2.712,-43.638,DECK+2.342,1757,3.531)
            lamp("pier",x,-46.514,DECK+4.282,9410,7.24)
            lamp("apron",x,-52.133,DECK+3.733,6421,6.218,steel)
        for x in (-26.231,-33.897,-41.545):
            lamp("bridge",x,.0,BASE+3.215,5753,5.667)
        for z in FLOORS:
            for x in (-60.773,-50.241):
                for y in (6.182,-5.813,-17.853):
                    if z==BASE and x>-54. and y<-1.:
                        continue
                    lamp("salon",x,y,z+6.22,31886,12.33,ivory,.784)
            lamp("lift",-62.109,.0,z+3.235,5211,5.148,ivory)
            lamp("car",-65.202,.0,z+2.541,1375,2.861,steel,.38)
        lamp("office",COUNTER[0]+.743,COUNTER[1]-.443,BASE+2.528,4380,4.264,ivory)
        lamp("lounge",UPPER[0]-.441,UPPER[1]-1.618,LOFT+2.552,5182,4.112)
        lamp("planetarium",X,-2.336,LOFT+3.981,7490,7.442,brass)
        lamp("third_flight",STAIR_X,-11.453,BASE+6.576,11332,8.467,steel)
        for i in (0,2,4):
            x,y,z=reader(i)
            lamp("readers",x+1.417,y,z+3.197,6589,5.839,steel)


def generate(base,directory):
    layout=Layout(base,directory)
    layout.public_port()
    layout.furniture()
    layout.people()
    layout.illuminate()
    retide.quay(layout.data,layout.tide)
    return layout.data

