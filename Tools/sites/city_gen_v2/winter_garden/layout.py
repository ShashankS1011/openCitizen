"""Compose the ground terraces and working observation gallery with the original site."""
from __future__ import annotations

import json

from ..saffron import plan as saffron
from ..saffron.layout import visits
from . import route, glasshouse, arcade, paths, towers
from .plan import (ANCHOR, BAR, BASE, CAB, CAR_X, CAR_Y, COUNTER, ENTRY, EYE, FRAME,
                   MANIFEST, PARK, ROAD, ROAD_Y, SCHEMA, SKY, STREET, heading, here,
                   lift, package, world)


WARM=[1.,.701,.446]
COOL=[.613,.832,1.]
TRANSPORT=("wg01_stop_","wg01_tram","wg01_scarlet","wg01_leaf","wg01_wheel","wg01_step","wg01_shelter","wg01_refuge")


class Layer:
    def __init__(self,base,directory,transport=False):
        self.directory=directory
        self.base=base
        self.paths=dict(zip(base["block_part_ids"],base["blocks"]))
        self.paths[BAR]=saffron.package(BAR)
        self.modules=set()
        self.data=dict(required=[],blocks=[],block_part_ids=[],instances=[],walk_paths=[],lights=[],
                       npc_spots=[],player_spots={})
        for v in json.loads((directory/MANIFEST).read_text())["parts"]:
            pid=v["id"]
            if pid.startswith(TRANSPORT)!=transport:
                continue
            self.modules.add(pid)
            self.paths[pid]=package(pid)
            self.data["required"].append(package(pid).split(".")[0])
            if v.get("collision_triangles"):
                self.data["required"].append(package(pid+"_c").split(".")[0])

    def place(self,pid,x,y,z,yaw=.0):
        if pid not in self.data["block_part_ids"]:
            self.data["block_part_ids"].append(pid)
            self.data["blocks"].append(self.paths[pid])
        self.data["instances"].append([self.data["block_part_ids"].index(pid),
                                      0 if pid in self.modules else 2,
                                      *world(x,y,z),round((FRAME[3]+yaw)%360.,5)])
        if pid+"_glass" in self.modules:
            self.place(pid+"_glass",x,y,z,yaw)

    def player(self,key,p,yaw,note):
        self.data["player_spots"]["garden_"+key]=dict(point=world(*p),facing=heading(yaw),note=note)

    def person(self,label,role,p,yaw,pose="stand",social=False,visits=None,waiting_for_car=False):
        spot=dict(note=label,role=role,pose=pose,point=world(*p),facing=heading(yaw))
        if social:
            spot.update(social=True)
        if waiting_for_car:
            spot["waiting_for_car"]=True
        if visits:
            spot["windows"]=[dict(point=world(*q),facing=heading(a),seconds=delay)for q,a,delay in visits]
        self.data["npc_spots"].append(spot)

    def lamp(self,x,y,z,lumens=3720.,radius=5.72,colour=WARM,size=.346):
        self.data["lights"].append(dict(kind="garden",point=world(x,y,z),colour=colour,
                                       lumens_suggested=lumens,radius_m=radius,source_radius_m=size))

    def walk(self,name,positions):
        for i,(a,b) in enumerate(zip(positions,positions[1:])):
            self.data["walk_paths"].append(dict(name=f"garden_{name}_{i}",points=[a,b],closed=False))

    def passengers(self):
        for name,stops in visits(self.data):
            self.walk(name,stops)

    def streetcars(self):
        self.data["service"]=route.service()
        self.place("wg01_refuge",-56.53,-36.193,-.55)
        for name,frame in zip(("crown","east","garden","civic"),route.frames()):
            self.place("wg01_shelter",*frame)
            self.place("wg01_stop_"+name,*frame)
            self.lamp(*here(frame,.0,-2.674,3.442),2350.,5.37,COOL,.491)
            self.player("stop_"+name,here(frame,.0,-3.12,.196),frame[3]+90.,name.title()+" streetcar stop")
            self.walk("tram_"+name,[world(*here(frame,x,-2.915,.184))for x in (-2.7,.0,2.7)])
            for index,x in enumerate((-2.786,2.58)):
                a=frame[3]
                shift=.74 if index==0 else -.79
                p=here(frame,x,-2.876,.184)
                self.person(name.title()+" passenger",("pilot" if index else "traveller"),p,a+67.+index*41.,
                            waiting_for_car=True,visits=[(here(frame,x+shift,-3.552,.184),a+136.,8.875-index),
                                    (here(frame,x+shift,-2.901,.184),a+65.,9.245+index)])
        self.walk("garden_stop",[world(*paths.RAMP),world(*paths.PLATFORM)])
        self.passengers()
        # The operator posts attach to the live rolling stock when the
        # site spawns. Their sites move with the cab and have no walk links.
        frames=list(route.frames())
        for i,index in enumerate(route.STARTS):
            frame=frames[index]
            self.person("Q1 motorman","engineer",here(frame,route.DRIVER_X,.0,route.CABIN_Z),
                        frame[3],f"q1_driver_{i}")
        return self.data

    def canopy(self,x,y,z,yaw):
        self.place("mkf_sculpted_planter_tree",x,y,z,yaw)
        self.place("meridian_next_olive_crown",x,y,z+.151,yaw+137.)

    def exhibits(self):
        for x,y,z,t in ((18.412,-2.881,BASE,90.),(27.471,-4.001,BASE,-90.),
                (27.343, 3.141,BASE,-112.),(38.771,-7.596,BASE,37.),
                (18.196,2.184,PARK,90.),(21.141,-5.447,PARK,18.),
                (31.394,6.02,PARK,101.),(37.466,8.161,PARK,-31.),
                (4.424,4.292,SKY,.0),(9.376,4.292,SKY,.0)):
            self.place("wg01_bouquets",x,y,z,t)
        for i,(x,y,z,t) in enumerate(((35.004,-8.475,BASE,.0),(35.004,-8.467,PARK,180.),
                    (24.347,-8.473,PARK,180.),(19.583,11.083,PARK,-42.),
                    (5.915,-7.549,SKY,180.),(12.333,-7.341,SKY,180.),(-9.746,9.436,SKY,.0),
                    (-1.117,9.442,SKY,.0),(10.437,9.432,SKY,.0),(17.781,-9.491,SKY,180.),
                    (26.707,-9.422,SKY,180.),(35.001,-9.479,SKY,180.),(39.021,6.247,SKY,-90.))):
            self.place("wg01_lilies" if i%3 else "wg01_roses",x,y,z,t)
        for x,y,z,t in ((25.147,6.211,BASE,-22.),(29.779,9.93,BASE,103.),
                        (25.056,8.342,PARK,141.),(19.036,-2.843,PARK,17.),
                        (-12.419,-5.853,SKY,-126.),(-13.367,8.193,SKY,31.),
                        (-5.526,8.204,SKY,328.),(2.711,7.896,SKY,62.),
                        (13.871,7.931,SKY,86.),(1.462,-5.164,SKY,232.),
                        (35.9,-5.969,SKY,103.),(16.051,-5.918,SKY,221.)):
            self.canopy(x,y,z,t)
        for x,y,z,yaw in ((27.419,5.331,SKY,77.),(32.303,5.411,SKY,11.),
                    (33.742,9.589,SKY,37.),(28.577,9.581,SKY,-17.),
                    (-13.383,1.532,SKY,193.),(24.004,-5.447,PARK,39.),
                    (29.873,9.19,PARK,-16.)):
            self.place("mkst_cafe_bistro_patio_set_3m",x,y,z,yaw)
        # The ground floor lies in the tower's shadow. Around the florist
        # raise mostly the back light, to reveal the seed packets without
        # putting the same increase on the face at the counter.
        for x,y,z in (glasshouse.BUD,glasshouse.GLAZIER):
            if z==BASE:
                self.lamp(x,y-1.011,z+2.766,7110.,4.37,WARM,.541)
                self.lamp(x,y-.141,z+3.2,6890.,5.43,COOL,.569)
            else:
                self.lamp(x,y-1.011,z+2.766,4984.,4.09,WARM,.541)
                self.lamp(x,y-.141,z+3.2,2182.,4.867,COOL)
        for z in (BASE,PARK):
            for x,y,power in ((19.13,-5.917,14670.),(29.841,-6.21,15740.),
                              (23.18,9.281,11270.),(35.124,7.464,11270.)):
                if z==BASE:
                    self.lamp(x,y,z+4.433,power,7.14 if y<0. else 7.,[1.,.817,.648],.687)
                else:
                    self.lamp(x,y,z+4.433,4390.,6.58,WARM,.573)
        for x,y,h in ((7.8,2.1,4.928),(-5.734,1.494,3.48),(-9.157,-2.021,4.947),
                      (17.811,3.9,4.26),(30.031,-3.291,4.361),(29.93,6.747,4.133),
                      (20.929,6.584,3.082)):
            self.lamp(x,y,SKY+h,6174.,7.186,WARM,.51)

    def street(self):
        for x,y,z in ((-8.321,-16.213,STREET),(-16.898,-16.288,STREET),
                    (13.781,-16.389,STREET),(38.928,-16.353,STREET+.011),
                    (-19.376,-44.289,STREET),(-4.312,-44.112,STREET),
                    (18.663,-44.264,STREET+.013)):
            self.canopy(x,y,z,x*17.)
        for i,(x,y,t) in enumerate(((-12.982,-15.574,.0),(-8.233,-44.948,180.),
                                    (8.003,-15.689,.0),(36.241,-15.718,.0),
                                    (13.417,-44.521,180.),(-28.571,-44.303,180.))):
            self.place("wg01_lilies" if i%3 else "wg01_roses",x,y,STREET,t)
        self.place("wg01_bouquets",-20.518,-15.712,STREET)
        self.place("wg01_bouquets",-5.902,-15.637,STREET)

    def people(self):
        self.person("Seed Archive","worker",arcade.HOST,-90.,"serve_side")
        self.person("Stems and Seeds","merchant",glasshouse.BUD,-90.,"serve_side")
        self.person("The Graft Room","trader",glasshouse.GLAZIER,-90.,"serve_side")
        self.person("Sundial Tea","bartender",(COUNTER[0],COUNTER[1]+.35,SKY),-90.,"serve")
        self.person("Summer collection","scientist",glasshouse.GROWER,-90.,"serve_side")
        # A genuine social pair on each terrace. Each pair has a direct sight line
        # away from the centre of the path used to enter the room.
        for i,(x,y,z,t) in enumerate(((-3.528,-6.938,arcade.LOBBY,4.),(18.854,6.697,BASE,-18.),
                (18.984,-7.164,PARK,26.),(1.042,3.381,SKY,17.),(20.014,-10.415,SKY,-21.),
                (-2.998,-42.881,STREET,11.),(14.38,-42.288,STREET,24.))):
            self.person("Break "+str(i),"traveller",(x,y,z),t,social=True)
            self.person("Break "+str(i),"meridian_citizen_a",(x+1.634,y,z),178.-t,social=True)
        def visitors(label,z,*windows,role="traveller"):
            path=[((x,y,z),yaw,h)for x,y,yaw,h in windows]
            self.person(label,role,path[0][0],path[0][1],visits=path[1:])
        visitors("First ferry",STREET,(-11.286,-42.172,188.,6.),(-10.914,-44.693,12.,3.8),
                 (-15.187,-44.624,90.,.0),(-17.475,-42.038,133.,7.6),(-15.258,-42.023,44.,.0),role="pilot")
        visitors("Flower buyer",STREET,(-2.228,-18.287,128.,6.),(-7.306,-17.827,121.,4.3),
                 (-11.216,-17.928,89.,8.42),(-7.081,-18.831,71.,.0))
        visitors("Greenhouse tour",arcade.LOBBY,(2.778,-9.241,14.,6.),(2.838,-6.363,136.,4.6),
                 (2.777,-4.269,41.,8.1),(3.783,-6.432,87.,.0))
        visitors("Market regular",BASE,(19.893,-1.576,-155.,4.),(19.868,2.11,22.,6.4),
                 (20.649,3.634,56.,9.6),(19.756,-.596,-26.,.0))
        visitors("Canopy guest",PARK,(19.947,.0,77.,3.),(19.837,3.373,-155.,7.6),
                 (20.212,5.269,160.,4.87),(21.002,.0,166.,.0))
        visitors("Clock visitor",SKY,(-6.351,-3.633,105.,5.),(-2.981,-2.396,133.,3.7),
                 (-1.092,.827,174.,8.3),(-2.98,5.022,-116.,9.8),
                 (-1.002,2.992,-174.,.0),(-1.321,-.119,139.,.0),(-3.692,-3.163,96.,.0))
        visitors("Tea guest",SKY,(25.278,3.96,14.,2.),(26.01,.431,126.,3.41),
                 (21.116,1.882,87.,8.6),(23.694,3.781,171.,.0))
        visitors("Balcony walker",SKY,(13.34,-10.847,-72.,7.),(7.322,-11.09,-130.,5.12),
                 (.734,-11.014,-90.,11.14),(8.45,-10.712,-88.,.0))
        self.passengers()

    def fit(self,index,pid,pose=None):
        """Replace only a verified source anchor. Installed rows retain indices."""
        original=self.base["instances"][index]
        name=self.base["block_part_ids"][original[0]]
        x,y,z,t=pose or (*original[2:5],original[5])
        entry=len(self.data["instances"])
        self.place(pid,.0,.0,.0)
        self.data["instances"][entry][2:]=[x,y,z,t]
        self.data.setdefault("facades",[]).append(dict(host=index,was=name,entry=entry,origin=original[2:6]))

    def move_lamp(self):
        # Keep the original pole and its actual light in sync beside the door.
        index=13342
        row=self.base["instances"][index]
        if self.base["block_part_ids"][row[0]]!="mkst_tall_civic_streetlamp_7m" or row[2:6]!=[201.68,321.9,3.61,6.16]:
            raise ValueError("Hydro Dome lamp has moved")
        point=world(-4.573,-17.131,STREET)
        self.fit(index,"mkst_tall_civic_streetlamp_7m",(*point,FRAME[3]))
        lamp=next(i for i,v in enumerate(self.base["lights"]) if v["point"]==[201.68,321.9,9.41])
        self.data["sidelight"]=dict(index=lamp,was=self.base["lights"][lamp]["point"],point=[*point[:2],9.41])

    def public(self):
        self.move_lamp()
        for index,style in towers.LOTS.items():
            old=self.base["block_part_ids"][self.base["instances"][index][0]]
            if old!=("mc6_cornice_pilaster_tower_175m" if index==110 else "mc6_cornice_pilaster_slim_145m"):
                raise ValueError("The original lot "+str(index)+" has changed")
            self.fit(index,towers.part(style))
        self.place("wg01_crossing",4.372,ROAD_Y,ROAD)
        self.place("wg01_arcade",CAR_X,CAR_Y,BASE)
        self.place("wg01_shaft",CAR_X,CAR_Y,BASE)
        self.place("wg01_hydro",.0,.0,.0)
        self.place("wg01_atrium",CAR_X,CAR_Y,BASE)
        self.place("wg01_pier",CAR_X,CAR_Y,13.1)
        self.place("wg01_orangery",11.311,CAR_Y,SKY)
        self.data["required"].extend(saffron.package(pid).split(".")[0] for pid in (BAR,BAR+"_c"))
        self.place(BAR,*COUNTER)
        self.exhibits()
        self.street()
        self.player("bridge",(.271,-65.936,.972),83.,"Winter Garden from the waterfront")
        # At the Seed Archive the light falls 4.5 m from the two halo
        # pendants to the floor. Keep the desk's own task light local.
        self.lamp(.0,-3.534,3.451,5290.,6.91,[1.,.799,.549],.425)
        self.lamp(-4.133,-7.172,5.035,19260.,8.28,[1.,.824,.647],.752)
        self.lamp(4.014,-7.457,5.035,18310.,8.22,[1.,.794,.601],.752)
        for x in (-2.713,2.713):
            self.lamp(x,-14.982,4.149,12330.,6.39,WARM,.481)
        self.people()
        for key,points in paths.routes():
            self.walk(key,[world(*p)for p in points])
        self.player("archive",paths.ARCHIVE,90.,"Seed Archive")
        self.player("market",paths.FLOWERS,90.,"Stems and Seeds")
        self.player("graft",paths.GRAFT,90.,"The Graft Room")
        self.player("tea",paths.TEA,90.,"Sundial Tea")
        self.player("sunset",(-6.291,-11.413,SKY),-95.,"Sea balcony")
        self.player("lift",paths.GROUND,90.,"Winter Garden lift")
        return self.data


def generate(base,directory):
    if base["name"]!="meridian_next_v2" or base["seed"]!=202612 or base["seeded_staff_count"]!=141:
        raise ValueError("Incorrect winter garden host")
    if base["block_part_ids"][base["instances"][121][0]]!=ANCHOR or tuple(base["instances"][121][2:6])!=FRAME:
        raise ValueError("The botanical tower has moved")
    core=Layer(base,directory).public()
    core.update(schema=SCHEMA,base_seed=base["seed"],base_version=base["version"],
                anchor=list(FRAME),elevators=[lift()],street=Layer(base,directory,True).streetcars())
    return core


def combined(source):
    layers=[source,source["street"]]
    fused=dict(block_part_ids=[],instances=[],walk_paths=[],npc_spots=[],player_spots={},lights=[])
    for layer in layers:
        offset=len(fused["block_part_ids"])
        fused["block_part_ids"].extend(layer["block_part_ids"])
        fused["instances"].extend([[r[0]+offset,*r[1:]]for r in layer["instances"]])
        for key in ("npc_spots","walk_paths","lights"):
            fused[key].extend(layer[key])
        fused["player_spots"].update(layer["player_spots"])
    fused["facades"]=source["facades"]
    return fused
