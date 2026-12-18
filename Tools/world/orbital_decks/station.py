"""Assemble both public stations. Distances are in the V6 site metre frame."""
from __future__ import annotations

from collections import Counter
import json
import math
from pathlib import Path

import numpy as np

from . import carriage, reclaim
from .dispatch import dimensions, layout
from .deck_survey import BASE, FLOOR, ROOT
from .kit import MANIFEST
from .parts import BAR, package


PLACES = ROOT/"Content/Places"
SOURCES = (
    "v6_mega_everus_megascale_highport",
    "v6_mega_kharis_megascale_refinery_hybrid",
)
FRESH = ("orbit_highport","orbit_anchorage")
GALLERY_Y = 74.
WALK_Y = 71.25
GALLERY_W = -90.
HATCHES = (-84.,-48.,72.,120.)
# Kit folders in the original import. The bulk of the part paths are read
# directly from the existing source reports.
EXTRA = {
    "orb3":"orbital_v3",
    "orb4":"orbital_v4_specialty_kit",
    "anc4":"orbital_anchorage_mining_refinery_kit",
    "oim":"OutpostInteriorMilitaryKit",
    "oii":"OutpostInteriorIndustrialKit",
    "mkl":"MicroKitLivingCivic",
    "mkhs":"MicroKitHighSociety",
    "mk":"MicroKit",
    "mkf":"MicroKitFrontier",
    "mktr":"MicroKitTransitSystems",
    "mkst":"MicroKitUrbanStreetscape",
    "mkh":"MicroKitHangarArmory",
    "mku":"MicroKitUnderworldGrunge",
}


def identifier(pid):
    folder = EXTRA[pid.split("_",1)[0]]
    return f"/Game/Art/Modular/{folder}/SM_{pid}.SM_{pid}"


class Station:
    def __init__(self,industrial,kit_dir):
        self.industrial = industrial
        self.kit_dir = Path(kit_dir)
        self.end_x = 498. if industrial else 426.
        self.end_stop = self.end_x-18.
        self.dock_x = self.end_x+102.
        self.slug = FRESH[int(industrial)]
        self.v6 = [json.loads((PLACES/(k+".json")).read_text()) for k in SOURCES]
        self.west_source = self.v6[0]
        src = self.v6[int(industrial)]
        self.catalog = {}
        for s in self.v6:
            self.catalog.update(zip(s["block_part_ids"],s["blocks"]))
        kit = json.loads((self.kit_dir/MANIFEST).read_text())
        self.modules = {q["id"]:q for q in kit["parts"]}
        self.catalog.update({pid:package(pid) for pid in self.modules})
        self.rooms = {}
        self.parts = {}
        self.layers = Counter()
        self.lights = []
        self.layer = "structural"
        self.contacts = []
        title = "Anchorage" if industrial else "Highport"
        self.site = {k:src[k] for k in ("schema","size_tier","station_class","faction","wealth","seed",
                                         "kind","archetype","in_orbit","true_360_zero_g","auto_support_pylons",
                                         "palette_names","palettes")}
        self.site.update(
            name=self.slug,site_id=self.slug,title=title,orbital_schema_version="orbital_decks_v1",
            orbit_body="Brannoch" if industrial else "Arden",built_from=src["name"],
            is_hero_variant=True,approach=src["approach"],instances=[],blocks=[],block_part_ids=[],
            pads=src["pads"],lights=self.lights,player_spots={},npc_spots=[],walk_paths=[],
            orbital_kit=[package(pid).split(".")[0] for pid in self.modules])
        self.site["pads"][0]["name"] = "hangar_01"
        self.site["pads"][1].update(name="outer_berth_02",centre=[self.dock_x,WALK_Y,FLOOR])

    def place(self,pid,x,y,z=FLOOR,yaw=0.,pitch=0.,roll=0.,scale=1.,room=None):
        if pid not in self.parts:
            self.parts[pid] = len(self.parts)
            self.site["block_part_ids"].append(pid)
            self.site["blocks"].append(self.catalog.get(pid) or identifier(pid))
        row = [self.parts[pid],int(self.layer!="structural"),
               *(round(v,5) for v in (x,y,z,yaw,pitch,roll,scale))]
        instance = len(self.site["instances"])
        self.site["instances"].append(row)
        self.layers[self.layer] += 1
        if room is not None:
            if room in self.rooms:
                raise ValueError(f"Duplicate room {room}")
            self.rooms[room] = {"mesh_id":pid,"instance":instance,"center_xyz":row[2:5]}
        if pid+"_glass" in self.modules:
            self.place(pid+"_glass",x,y,z,yaw,pitch,roll,scale)
        return instance

    def floor(self,pid,x,y,yaw=0.,room=None,*,z=.0):
        return self.place(pid,x,y,FLOOR+z,yaw,room=room)

    def west(self,i,dx=.0,dy=.0,dz=.0,room=None):
        src = self.west_source
        r = src["instances"][i]
        return self.place(src["block_part_ids"][r[0]],r[2]+dx,r[3]+dy,r[4]+dz,*r[5:],room=room)

    def source(self,i):
        r = self.west_source["instances"][i]
        return self.west_source["block_part_ids"][r[0]]

    def external(self):
        self.layer = "structural"
        src = self.v6[int(self.industrial)]
        for i,r in enumerate(src["instances"]):
            pid = src["block_part_ids"][r[0]]
            if pid==self.source(18):
                break
            args = r[2:].copy()
            if pid=="orb6_mega_spoke_truss_125m" and r[3]>0.:
                # Raise the crossing above the skyway's pressure shell.
                args[2] = 4.578
            self.place(pid,*args)
        self.floor("od01_anchorage" if self.industrial else "od01_highport",-294.,.0,-90.)
        # A keel ties the arrival hangar, services and torus to the lower hub.
        self.place("orb3_radial_spoke_truss_140m",-208.,0.,-24.,scale=1.367)
        self.place("orb3_radial_spoke_truss_140m",-297.,0.,-18.014,scale=.781)
        self.place("orb3_radial_spoke_truss_140m",-84.,-1.,-21.,90.,scale=.621)
        self.place("orb3_radial_spoke_truss_140m",-124.,-4.,-21.,90.,scale=.211)
        self.place("orb3_radial_spoke_truss_140m",-102.,-2.,-22.,90.,scale=.164)
        # The elevated walk is structurally attached even where it crosses
        # the open C of the ring. Brace the berth back to the cargo spine.
        for i in range(round((self.end_x+78.)/48.)):
            self.place("od01_bracket",-54.+48.*i,74.,FLOOR-2.437)
        join = self.end_x-36.
        for x in (38.,138.,join):
            self.place("orb3_radial_spoke_truss_140m",x,0.,-17.842,90.,scale=.548)
        self.place("orb3_radial_spoke_truss_140m",join,73.,-23.,0.,scale=.716)
        self.place("orb3_radial_spoke_truss_140m",join,74.,-18.,180.,scale=1.177)
        self.place("orb3_radial_spoke_truss_140m",join-158.,74.,-18.,180.,scale=.836)
        self.place("orb3_radial_spoke_truss_140m",self.end_x-14.,74.,-27.,0.,scale=.563)
        self.place("orb3_fuel_depot_pod_48m",self.end_x-7.,91.76,-24.21,scale=.771)
        self.place("orb3_fuel_depot_pod_48m",self.end_x-7.,49.41,-24.21,180.,scale=.771)
        if self.industrial:
            self.processing()
        else:
            self.passengers()

    def ring(self,pid,yaw,radius,z,scale=1.,roll=.0):
        theta = math.radians(yaw)
        return self.place(pid,math.cos(theta)*radius,math.sin(theta)*radius,z,yaw+90.,roll=roll,scale=scale)

    def passengers(self):
        # Arc lengths leave room for radially separated truss heads.
        for start,count,radius in ((49.,5,214.),(102.,4,237.),(151.,3,214.),
                                    (207.,4,212.),(254.,3,235.),(282.,4,211.)):
            for i in range(count):
                t = start+14.07*i
                sc = (1.,.779,.906,.988,.851)[i]
                self.ring("od01_cabins",t,radius,11.241 if 168.<t<191. else 10.482,sc)
                if i%3==0:
                    self.ring("od01_cabins",t,radius,10.482+19.286*sc,.814*sc)
        for yaw in (58.,75.,91.,108.,124.,221.,238.,255.,272.,289.,306.):
            self.ring("od01_cabins",yaw,170.,-9.65,.841,180.)
        # Hotel pressure bands climb the central mast in unequal setbacks.
        for i,(base,scale) in enumerate(((52.,1.251),(85.,1.247),(117.,1.093),(145.,1.012),
                                        (194.,.901),(218.,.828),(296.,.648),(362.,.65))):
            self.place("od01_hotel",0.,0.,base,yaw=11.+19.*i,scale=scale)
        # The stock spire has a gap between two blades. Span the apex to
        # seat the antenna's circular foot on both sides.
        self.place("orb3_radial_spoke_truss_140m",-14.23,-3.813,394.135,15.,scale=.211)
        self.place("orb3_comms_sensor_needle_90m",0.,0.,394.,scale=.741)
        for s in (-1.,1.):
            self.place("orb3_solar_thermal_wing_140m",s*28.,0.,141.,yaw=0. if s>0. else 180.,roll=21.,scale=.831)
            self.place("orb3_fuel_depot_pod_48m",s*51.,-57.,-4.,90.,scale=.753)
            self.place("orb3_cantilever_docking_arm_80m",0.,-56.,-5.,-90.*s,scale=.741)
        self.place("orb3_capital_drydock_cradle_110m",343.,-106.,-7.,90.)
        self.place("orb3_radial_spoke_truss_140m",339.,-54.,-10.,-90.,scale=.471)
        self.place("orb4_intermodal_container_gantry_60m",264.,-50.,7.,90.,scale=.783)
        self.place("orb4_armored_observatory_dome_48m",180.,-53.,8.,scale=.779)
        self.place("orb3_cantilever_docking_arm_80m",-251.,46.,-8.,scale=.886)
        self.place("orb4_docking_collar_airlock_16m",-251.,124.,-10.,scale=1.11)

    def processing(self):
        # The refinery has one working sunlit bank and two submerged rows.
        for j,yaw in enumerate((51.,68.,109.,127.,229.,246.,291.,309.)):
            self.ring("anc4_refinery_cryo_tank_cluster_52m",yaw,207.,8.384,.893)
            self.ring("anc4_refinery_smelter_stack_64m",yaw+1.,243.,6.751,.726+.115*(j%3))
            self.ring("anc4_refinery_cryo_tank_cluster_52m",yaw,236.,-8.381,.91,180.)
            self.ring("anc4_refinery_slag_radiator_bridge_84m",yaw,174.,-7.3,.61,180.)
        for yaw in (82.,97.,260.,276.):
            self.ring("od01_cabins",yaw,225.,9.849,1.068)
        for i in range(3):
            self.place("anc4_refinery_cryo_tank_cluster_52m",98.+i*108.,0.,7.711,yaw=180.*(i%2))
            self.place("anc4_refinery_slag_radiator_bridge_84m",140.+i*108.,1.296,9.01,scale=.793)
            self.place("anc4_mining_excavator_derrick_56m",162.+i*108.,-.197,12.32,yaw=-90.,scale=.678)
            self.place("orb3_fusion_reactor_bulb_64m",106.+i*108.,-2.,-31.,scale=.826)
        for i in range(4):
            self.place("anc4_rock_bolted_docking_bay_64m",-97.-i*51.,49.,40.,yaw=180.,scale=.658)
        self.place("orb3_axial_command_core_120m",.0,.0,-284.,scale=.923)
        self.place("od01_hotel",.0,.0,-314.,scale=1.415)
        self.place("orb4_intermodal_container_gantry_60m",392.,0.,8.729,yaw=90.,scale=.797)
        self.place("orb3_comms_sensor_needle_90m",-29.,-3.,48.,scale=1.123)
        self.place("orb3_radial_spoke_truss_140m",-25.,0.,34.,180.,scale=.459)
        self.place("orb3_comms_sensor_needle_90m",-59.6,-46.54,39.58,scale=.735)

    def interior(self):
        self.layer = "west"
        self.west(18,room="capital_hangar")
        self.floor("od01_galleria",-192.,0.,z=-.32,room="galleria_concourse")
        for i in range(37,55):
            self.west(i)
        self.west(20,room="airlock")
        for x in (-156.,-148.):
            self.floor("od01_link",x,.0)
        for x in (-140.,-132.,-124.,-116.,-108.,-100.,-92.,-84.):
            north = x in (-124.,-100.,-84.)
            south = x in (-132.,-108.)
            self.floor(self.source(21 if north or south else 22),x,.0,-90. if south else 90.)
            if south or (north and x!=-84.):
                self.floor(self.source(22),x,-8. if south else 8.)
        for i,dx,name in ((23,24.,"tactical_ops"),(26,24.,"observation_lounge"),
                          (31,24.,"cantina"),(34,8.,"medbay"),(36,24.,"crew_quarters")):
            self.west(i,dx,room=name)
        for y in range(8,68,8):
            if y in (24,40):
                self.floor(self.source(21),-84.,y)
            else:
                self.floor("od01_link",-84.,y,90.)
        services = (("oii_ore_assay_lab_10m","assay_lab"),("oii_workshop_and_fabrication_12m","workshop")) if self.industrial else (
            ("oim_mess_hall_canteen_12m","crew_mess"),("oim_comms_server_vault_8m","operations"))
        for y,(pid,name) in zip((24.,40.),services):
            self.floor(pid,-76.,y,-90.,room=name)
        # Legacy cabin meshes do not cast exterior shadows. Tie each
        # isolated services room into its carrier with an insulating jacket.
        self.floor("od01_insulation",-108.,-16.,180.)
        for y in (.0,24.,40.):
            self.floor("od01_insulation",-76.,y,-90.)
        self.layer = "skyway"
        stops = (carriage.WEST_X,self.end_stop)
        for i,x in enumerate(range(-84,int(self.end_x),12)):
            self.floor("od01_gallery",x,GALLERY_Y)
            for k in (-4,0,4):
                if dimensions.cassette(x+k,self.end_x):
                    continue
                self.floor("od01_hatch" if x+k in HATCHES else "od01_window",x+k,68.)
            self.floor("od01_stop" if x in stops else "od01_shutter",x,carriage.GATE_Y)
            if i%4==1 and x not in stops:
                self.floor("od01_sign",x,WALK_Y,z=3.493)
        self.floor("od01_end",GALLERY_W,GALLERY_Y,90.)
        self.floor("od01_sundial",-52.,58.,room="sundial")
        self.floor("od01_lounge",72.,68.+reclaim.LEFT[reclaim.VIP],-90.,room="boarding_lounge")
        self.floor("od01_drydock",120.-reclaim.HATCH_Y,68.+reclaim.LEFT[reclaim.DOCK],-90.,room="drydock")
        self.floor("od01_transfer",self.end_x+8.,WALK_Y,room="transfer")
        self.floor("od01_berth",self.dock_x,WALK_Y,room="outer_berth")
        self.floor("od01_refinery" if self.industrial else "od01_direction",0.,0.)
        layout.extend(self)
        self.site["rim_shuttle"] = dict(
            stops_x_m=list(stops),guide_y_m=carriage.CAR_Y,gate_y_m=carriage.GATE_Y,
            door_y_m=carriage.DOOR_Y,leaf_x_m=carriage.LEAF_X,travel_m=carriage.LEAF_TRAVEL,
            deck_z_m=FLOOR,car_floor_m=carriage.CAR_DECK_Z,
            car=package("od01_car"),glass=package("od01_car_glass"),
            leaf=package("od01_leaf"),leaf_glass=package("od01_leaf_glass"))

    def add_bar(self,x,y,yaw,name):
        i=self.floor(BAR,x,y,yaw)
        self.contacts.append({"id":name,"instance":i,"worker":name+"_bartender"})

    def furnishings(self):
        self.layer = "furnishings"
        # The main V6 galleria and hangar keep the original character,
        # including the brass astrolabe and two different waiting levels.
        for i in (*range(55,73),*range(106,114),*range(114,136)):
            if i in (61,71,132,133,134,135):
                continue
            if i in (58,59):
                self.floor(self.source(i),-192.,2.635 if i==58 else -2.635,180. if i==58 else 0.)
            elif i in (68,69):
                self.west(i,-.829 if i==68 else .829)
            elif 114<=i<=131:
                y = self.west_source["instances"][i][3]
                offset = 2.136 if i==114 else 1.566 if i==120 else max(.0,17.719-abs(y))
                self.west(i,dy=math.copysign(offset,y))
            elif i==107:
                self.west(i,7.572,.916)
            elif i==112:
                self.west(i,-8.694,-.696)
            else:
                self.west(i)
        self.floor("od01_directory",-201.782,.0,90.)
        for i in (75,76,77,78,79,80,81,82,83,84,85,87,88,89,90,91,92,93,94,95,96,
                  97,98,99,100,101,102,103,104,105):
            if i in (77,81):
                continue
            if i in (75,76,79,80,82,91,92,93,94,97,98,99,101,102,104):
                src = self.west_source["instances"][i]
                x,y,z=src[2:5]
                if i==99:
                    x,y=-212.206,-9.384
                if i in (82,97,98):
                    y *= .887
                # Use the same calibrated scale as the V6 lounge noodle bar.
                # This preserves the worker's full standoff behind the counter.
                self.place(self.source(i),x,y,z,src[5]+180.,scale=.96 if i==75 else 1.)
            else:
                self.west(i)
        self.add_bar(-178.,8.35,.0,"galleria")
        # Service on the new upper decks. Keep the gallery edge open at
        # the stairheads, with command of the departures board below.
        for x,y,a in ((-201.233,9.846,0.),(-179.313,9.628,0.),(-203.7,-9.633,180.),
                      (-194.62,-10.096,180.),(-183.35,-9.634,180.)):
            self.floor(self.source(83),x,y,a,z=5.07)
        self.floor("od01_desk",-202.867,8.277,38.,z=5.07)
        self.floor("od01_works",122.201,58.259,-117.374,z=.16)
        self.floor(self.source(78),-188.191,9.41,32.,z=5.07)
        self.floor(self.source(91),-212.914,9.864,166.,z=5.07)
        self.floor(self.source(98),-172.562,-8.608,-90.,z=5.07)
        self.floor(self.source(82),-211.301,-9.409,-90.,z=5.07)
        # Use the captured empty areas of the V6 rooms for moveable
        # furniture. The desks, partitions and instruments in the base
        # mesh remain in place.
        for i in (137,138,142,143,144,147,148,150,152,153,154,155,156,157,162,163):
            self.west(i,24.)
        for i in (166,167,169,170):
            self.west(i,8.)
        for x,y in ((-156.,-2.612),(-148.,2.627),(-86.391,12.),(-81.626,52.)):
            self.floor(self.source(90),x,y)
        self.floor("od01_directory",-86.84,59.,0.)
        # The lounge has three arranged seating groups and a manned bar.
        self.add_bar(-45.,57.4,-90.,"panorama")
        for x,y,a in ((-56.983,64.714,.0),(-52.525,52.034,180.),(-61.26,57.288,90.)):
            self.floor(self.source(58),x,y,a)
        for x,y,a in ((-60.183,61.924,97.),(-57.475,53.293,158.),(-50.826,63.924,-22.)):
            self.floor(self.source(83),x,y,a)
        self.floor(self.source(137),-43.903,64.94,.0)
        self.floor(self.source(137),-46.665,50.323,180.)
        self.floor(self.source(55),-54.32,58.56,21.)
        for x,y in ((-62.29,65.48),(-62.167,50.222),(-41.796,52.494),(-49.71,49.508)):
            self.floor(self.source(90),x,y,x*47.)
        # Keep the 2.4 m centre strip along the route empty. Short breaks
        # in the row of seats maintain views toward the spire and drydock.
        for i,x in enumerate(range(-28,int(self.end_stop)-12,24)):
            if abs(x-72.)<10. or abs(x-120.)<10.:
                continue
            if i%4==1:
                self.floor("od01_directory",x,69.097,180.)
                self.floor(self.source(91),x+2.478,69.246,0.)
            elif i%4==3:
                self.floor(self.source(90),x,69.211)
            else:
                # This is a one-sided window seat. The street planter
                # bench has six entries, three of them outside this wall.
                self.floor(self.source(58),x,69.623,180.)
                self.floor(self.source(83),x+3.581,69.69,165.)
        # The archive rooms keep their stairs, galleries and consoles.
        self.floor(self.source(60),71.218,57.163,180.)
        self.floor(self.source(98),65.563,61.481,90.)
        for j in range(3):
            self.floor(self.source(97),75.311,50.215-j*5.374,90.)
            self.floor(self.source(90),68.479,49.31-j*5.442,0.)
        self.floor(self.source(137),64.432,56.214,90.)
        self.floor("mkhs_executive_conference_table_5m",64.348,47.465,90.,z=4.712)
        self.floor(self.source(58),63.442,38.043,90.,z=4.712)
        self.floor(self.source(90),63.85,40.814,.0,z=4.712)
        self.floor(self.source(90),63.42,63.007,.0,z=4.712)
        for j in range(3):
            self.floor(self.source(158),124.568,57.716-j*4.336,-90.,z=.16)
            # The workstation GLB has an integral operator chair. Keep a
            # separate row of observer seats on the raised catwalk instead.
            self.floor(self.source(160),115.971,58.144-j*3.981,90.,z=4.26)
        self.floor(self.source(162),116.047,61.331,87.,z=4.26)
        self.floor(self.source(162),116.047,48.178,87.,z=4.26)
        self.floor(self.source(162),119.38,56.99,21.)
        self.floor(self.source(119),118.74,50.481,160.)
        self.floor(self.source(118),116.798,53.927,90.)
        # Dock transfer is a separate check-in, customs and crew lounge.
        x,y = self.end_x+8.,WALK_Y
        self.floor(self.source(60),x+1.494,y+6.016,0.)
        self.floor(self.source(101),x-5.74,y+6.08,90.)
        self.floor(self.source(104),x-5.984,y-5.041,90.)
        self.floor(self.source(103),x-.13,y-5.613,.0)
        self.floor(self.source(97),x+5.199,y-6.45,-90.)
        self.floor(self.source(90),x+5.76,y+9.69)
        self.floor(self.source(90),x+5.759,y-10.34)
        self.floor("od01_directory",x-5.107,y+10.081,-10.)
        # All equipment on the apron is outside the declared landing rectangle.
        for i,yy in enumerate((-32.,-24.,-13.,11.,21.,31.)):
            self.floor(self.source((115,116,117,119,128,121)[i]),self.dock_x-82.82,WALK_Y+yy,90.)
        layout.dress(self)
        self.floor("od01_orrery",-204.245,10.567,z=5.07)
        self.floor("od01_ward",-108.,-16.,180.)
        if self.industrial:
            self.floor("od01_assay",-76.,24.,-90.)
        self.site["drink_service"] = self.contacts

