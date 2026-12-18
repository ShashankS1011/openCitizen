"""Playability regression checks against the published Mos Karran sidecars.

The terrain checks include the real terrace weights, pad guards, cooked
box collision, plaza seams and *all* stepped approaches simultaneously.
"""
from __future__ import annotations

import json
import math
import unittest

import numpy as np

from Tools.sites.city_gen_v2.public_places import hoist, medina, medina_layout, wellhouse
from Tools.sites.city_gen_v2.public_places.loop import KIT
from Tools.world.orbital_decks.clearance import Profile, Rise, intersects
from Tools.world.orbital_decks.deck_survey import MeshDirectory, Section, mesh

from Tools.sites.city_gen_v2.baked_furniture import stand_points
from Tools.sites.city_gen_v2.geom2d import OBB2D, OBBIndex
from Tools.sites.city_gen_v2.kharis_medina import APPROACHES, LEGACY, MANIFEST, SIDECARS, SLUG
from Tools.sites.city_gen_v2.medina_balconies import LANDING, OLD_STAIR, STAIR
from Tools.sites.city_gen_v2.medina_market import DOME, RAIL, SALVAGE_ROOF, TERRACE, WIND
from Tools.sites.city_gen_v2.medina_rooms import Occupancy
from Tools.sites.city_gen_v2.medina_routes import MedinaMap, _footprints, adobe_houses, parts_and_bounds
from Tools.sites.city_gen_v2.medina_survey import SITE
from Tools.sites.city_gen_v2.next_routes import blocked, transform, turn
from Tools.sites.city_gen_v2.sidewalk_walks import _footprint
from Tools.sites.city_gen_v2.walkin_survey import INTERACTIONS, ROOT


class TestMedina(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site = json.loads(SITE.read_text())
        cls.legacy = json.loads(LEGACY.read_text())
        cls.delta = json.loads((SIDECARS/APPROACHES).read_text())
        cls.manifest = json.loads((SIDECARS/MANIFEST).read_text())
        cls.parts = parts_and_bounds()
        cls.definitions = {q["part_id"]:q for q in json.loads(INTERACTIONS.read_text())["props"]}
        cls.rows = cls.site["instances"]
        cls.old_spots = cls.site["npc_spots"]
        for i,x,y,z,new in cls.delta["instance_edits"]:
            old = cls.rows[i]
            if old[2:5]!=[x,y,z] or len(old)!=len(new) or old[:2]!=new[:2] or old[6:]!=new[6:]:
                raise ValueError(f"Stale overlay at row {i}")
            cls.rows[i] = new
        cls.steps = {q[0] for q in cls.delta["stair_substitutions"]}
        changed = {q[0] for q in cls.delta["instance_edits"]}
        ids = cls.site["block_part_ids"]
        for i,x,y,z,new in cls.delta["stair_substitutions"]+cls.delta["roof_substitutions"]:
            old = cls.rows[i]
            if old[2:5]!=[x,y,z] or len(new)!=9 or i in changed:
                raise ValueError(f"Stale or duplicate substitution at row {i}")
            changed.add(i)
            if i in cls.steps:
                if len(old)!=6 or ids[old[0]]!=OLD_STAIR or ids[new[0]]!=STAIR or not .88<=new[8]<=1.12:
                    raise ValueError(f"Unexpected flight at row {i}")
            elif (len(old)!=9 or ids[old[0]]!=DOME or ids[new[0]] not in (TERRACE,SALVAGE_ROOF)
                    or new[2:5]!=old[2:5] or new[8]!=1.):
                raise ValueError(f"Unexpected roof at row {i}")
            cls.rows[i] = new
        for i, x, y, z, new in cls.delta["foundry_arch_substitutions"]:
            old = cls.rows[i]
            if (i in changed or old[2:5] != [x, y, z] or old[1:] != new[1:]
                    or ids[old[0]] != "fs_wall_corrugated_4m" or ids[new[0]] != "fs_wall_arch_door_4m"):
                raise ValueError(f"Invalid west drydock entrance at {i}")
            changed.add(i)
            cls.rows[i] = new
        ids.extend(cls.delta["additional_parts"])
        cls.rows.extend(cls.delta["additional_instances"])
        cls.bodies = OBBIndex(13.)
        for body in _footprints(cls.site,cls.parts):
            cls.bodies.add(body)
        for key in ("terrace_field","walk_paths","player_spots","npc_spots"):
            cls.site[key] = cls.delta[key]
        cls.native = {h.index:h for h in adobe_houses(cls.site)}
        cls.map = MedinaMap(cls.site,cls.parts,cls.native.values())
        cls.units = {q["unit_id"]:q for q in cls.manifest["full_shells"]}
        cls.new = [q for k,q in cls.units.items() if k.startswith("medina_")]
        cls.shops = [q for k,q in cls.units.items() if k.startswith("medina_house_")]
        cls.galleries = [q for k,q in cls.units.items() if k.startswith("medina_gallery_")]
        cls.slabs = OBBIndex(9.)
        for q in cls.new:
            for d in q["structural_details"]:
                if d["kind"] not in ("medina_step","medina_floor"):
                    continue
                x,y,z = transform(q["origin"],q["yaw_deg"],d["local_center"])
                if z>q["origin"][2]+2.:
                    continue
                u,v,w = d["size_m"]
                cls.slabs.add(OBB2D.create(x,y,u*.5,v*.5,q["yaw_deg"],meta=z+w*.5))

    def test_fittings_stay_on_walls_and_clear_customer_positions(self):
        total = fitted = 0
        names = set()
        for unit in self.shops+self.galleries:
            details = [q for q in unit["structural_details"] if q["kind"]=="medina_mount"]
            total += len(details)
            fitted += bool(details)
            slots = list(medina_layout.contacts(unit,self.definitions))
            obstacles = list(medina_layout.openings(unit))
            for detail in details:
                name = detail["material"]
                names.add(name)
                self.assertIn(name,medina.RECIPE)
                x,y,z = detail["local_center"]
                room = next(q for q in unit["rooms"] if q["room_id"]==detail["room_id"])
                self.assertAlmostEqual(z,room["local_aabb"][2]+1.995,delta=.001)
                yaw = detail["local_yaw_deg"]
                depth = .123 if name[5:] in medina_layout.DYE else medina_layout.DEPTH
                box = medina_layout.bounds(x,y,yaw,depth)
                host = detail["host"]
                if host.startswith("skin_"):
                    panel = self.rows[int(host[5:])]
                    self.assertIn(self.site["block_part_ids"][panel[0]],("fs_wall_adobe_4m","fs_wall_corrugated_4m"))
                    self.assertAlmostEqual((panel[5]-yaw-unit["yaw_deg"]+180.)%360.-180.,.0,delta=.06)
                    px,py,_ = transform(unit["origin"],unit["yaw_deg"],(x,y,z))
                    a,b = turn(px-panel[2],py-panel[3],-panel[5])
                    self.assertAlmostEqual(b,-.258,delta=.004)
                    self.assertLess(abs(a),1.011)
                else:
                    part = next(p for p in unit["interior_walls"] if p["wall_id"]==host)
                    t,fixed = (x,y) if part["axis"]=="X" else (y,x)
                    self.assertAlmostEqual(abs(fixed-part["fixed_coord"]),.5*part["thickness_m"],delta=.001)
                    for aperture in part["doorways"]:
                        self.assertGreater(abs(t-aperture["center"]),.95+.5*aperture["width_m"]+.24)
                for u,v,_ in slots:
                    self.assertFalse(medina_layout.overlaps(box,(u-.35,v-.35,u+.35,v+.35)),(detail,u,v))
                for p in unit["props"]:
                    a,b,_,c,d,top = p["local_aabb"]
                    if top>z-.62:
                        self.assertFalse(medina_layout.overlaps(box,(a,b,c,d)),(detail,p))
                self.assertFalse(any(medina_layout.overlaps(box,q) for q in obstacles),detail)
                obstacles.append(box)
        self.assertEqual(fitted,len(self.shops+self.galleries))
        self.assertGreater(total,3400)
        self.assertGreaterEqual(len(names),8)

    def test_wellhouse_decks_keep_existing_lift_addresses(self):
        retrofit = self.delta["wellhouse_v1"]
        unit = retrofit["unit"]
        self.assertEqual(self.rows[wellhouse.INDEX],retrofit["base"])
        self.assertEqual(retrofit["instance"],wellhouse.INDEX)
        self.assertEqual(self.site["block_part_ids"][retrofit["base"][0]],"sh3_water_cistern_silo_14m")
        self.assertEqual(unit["parent_part_id"],hoist.TOWER)
        lift = unit["elevators"][0]
        old = self.units[unit["unit_id"]]["elevators"][0]
        self.assertEqual(lift["shaft_id"],old["shaft_id"])
        self.assertEqual(lift["cab_part_id"],hoist.CAB)
        self.assertEqual(lift["cab_size_m"],[2.65,2.65,3.1])
        self.assertEqual(len(lift["stops"]),4)
        self.assertEqual(len(lift["call_panels"]),4)
        self.assertEqual(unit["origin"],list(wellhouse.FOOT))
        for i,stop in enumerate(lift["stops"]):
            self.assertEqual(i,stop["floor_idx"])
            self.assertAlmostEqual(stop["z_m"],unit["origin"][2]+i*hoist.D)
            self.assertEqual(lift["call_panels"][i]["label"],stop["label"])
            self.assertAlmostEqual(math.dist(stop["portal_pos"],lift["walk_links"][i][1]),1.44,delta=.002)
            self.assertGreaterEqual(len([p for p in unit["props"] if p["floor_idx"]==i]),6)
        clerk = self.units["medina_house_24172"]["props"][0]
        self.assertEqual(clerk["part_id"],"arch_checkout_pos_counter")
        for sign,goal in ((1,[-209.079,34.261,10.163]),(-1,[-209.124,34.046,10.163])):
            self.assertEqual(transform(clerk["world_pos"],clerk["yaw_deg"],(sign*.11,.338,1.02)),goal)

    def test_real_wellhouse_car_sweep_and_gate(self):
        if not (KIT/"public_places.json").is_file():
            self.skipTest("Generate the public_places kit to check the fitted lift")
        tower = self.delta["wellhouse_v1"]["unit"]
        meshes = MeshDirectory(KIT)
        meshes.sources.update({p.stem:p for p in (ROOT/"SourceAssets/generated/arch_interior_furniture").glob("*.glb")})
        c = hoist.CENTER
        def scene(level,opened):
            ids,rows = [],[]
            def part(name,x,y,z,yaw=.0,scale=1.):
                rows.append([len(ids),0,x,y,z,yaw,0.,0.,scale])
                ids.append(name)
            part(hoist.TOWER,0.,0.,0.)
            part(hoist.CAB,c,c,hoist.D*level)
            # Recreate the actual sliding inner and outer shutter poses.
            # Open shutters pack into the 26 cm jambs.
            for side in (-1.,1.):
                width = (2.65*.82*.5-.015)*(.11 if opened else 1.)
                cx = 2.65*.82*.5-.015-width*.5+(.08 if opened else .0)
                for y,depth in ((1.219,.07),(1.439,.09)):
                    part(hoist.SHUTTER,c+side*cx,c-y,hoist.D*level+1.32,.0,(width,depth,2.64))
            for p in tower["props"]:
                part(p["part_id"],*p["local_pos"],p["yaw_deg"]-wellhouse.YAW,p["scale"])
            for i,r in enumerate(self.rows):
                pid = self.site["block_part_ids"][r[0]]
                if i!=wellhouse.INDEX and math.dist(r[2:5],wellhouse.FOOT)<14. and pid in meshes.sources:
                    x,y = turn(r[2]-wellhouse.FOOT[0],r[3]-wellhouse.FOOT[1],-wellhouse.YAW)
                    part(pid,x,y,r[4]-wellhouse.FOOT[2],r[5]-wellhouse.YAW,r[8] if len(r)>8 else 1.)
            return {"block_part_ids":ids,"instances":rows}
        for collision in (False,True):
            shaft = mesh(KIT/(hoist.TOWER+("_c" if collision else "")+".glb"))
            self.assertFalse(intersects(shaft,(c-1.327,c-1.327,-.184),(c+1.327,c+1.327,13.80)))
            for i in range(4):
                for opened in (True,False):
                    sec = meshes.project(scene(i,opened),Section((-3.98,-3.98,4.,4.),z=i*hoist.D,res=30),collision)
                    cab = sec.regions[sec.grid(c,c)]
                    door = sec.regions[sec.grid(c,.0)]
                    self.assertTrue(cab and door)
                    self.assertEqual(cab==door,opened,(i,opened,collision))
            plan = scene(0,True)
            for j,(u,v) in enumerate(zip(wellhouse.ROUTE,wellhouse.ROUTE[1:])):
                r = Rise(str(j),(*u,-.348 if j==0 else .0),(*v,.0),1.04,.0,.0)
                profile = Profile(meshes,plan,r,collision)
                for side in (-.38,.0,.38):
                    q = profile.sample(side,.041)
                    floor = q[:,3]
                    error = (floor<-9.)|(q[:,4]-floor<2.)|np.r_[False,np.abs(np.diff(floor))>.26]
                    self.assertFalse(np.any(error),(collision,j,side,q[error][:4]))

    def test_separate_legacy_and_measured_layouts(self):
        self.assertEqual(self.site["version"],self.delta["base_version"])
        self.assertEqual(self.site["seed"],self.delta["base_seed"])
        self.assertEqual(len(self.rows),self.delta["expected_instances"]+len(self.delta["additional_instances"]))
        self.assertEqual(self.delta["additional_parts"],[RAIL])
        self.assertEqual(self.manifest["summary"]["city_version"],SLUG)
        self.assertEqual(self.manifest["elevators"],self.legacy["elevators"])
        towers = [q for q in self.legacy["full_shells"] if q["has_elevator"]]
        self.assertEqual(len(towers),30)
        for tower in towers:
            self.assertEqual(tower,self.units[tower["unit_id"]])
        self.assertEqual(len(self.units),len(self.manifest["full_shells"]))
        self.assertEqual(len(self.new)-len(self.shops)-len(self.galleries),len(self.site["enterable"]))
        self.assertGreaterEqual(len(self.shops),1000)
        self.assertGreaterEqual(len({q["archetype"] for q in self.shops}),15)
        self.assertGreaterEqual(len({q["neighborhood_name"] for q in self.shops}),29)
        self.assertEqual(len(self.native),2040)
        self.assertTrue(all(q["planet_theme"]=="arid_frontier" for q in self.new))
        self.assertFalse(any("glass_turbolift" in str(q) for q in self.new))

    def test_real_archways_and_sill_clearance(self):
        for q in self.shops:
            i = int(q["unit_id"].rsplit("_",1)[1])
            h,door = self.native[i],q["flush_street_doorway"]
            self.assertLess(math.dist(q["origin"],h.center),.06)
            self.assertLess(math.dist(door["world_pos"][:2],self.rows[i][2:4]),.055)
            self.assertGreaterEqual(door["height_m"],2.2)
            a,b = door["world_pos"],q["street_sidewalk_spawn"]
            self.assertFalse(blocked(self.map.scene,_footprint(a,b,.35),min(a[2],b[2])+.18,
                                     max(a[2],b[2])+2.05), q["unit_id"])
            floor = q["rooms"][0]["local_aabb"][2]
            for i in range(13):
                for j in range(9):
                    x,y,z = transform(h.center,h.yaw,((i/12.-.5)*(h.width-.53),
                                                       (j/8.-.5)*(h.depth-.53),floor))
                    self.assertLessEqual(self.map.floor_z(x,y),z+.008,q["unit_id"])

    def floor(self,x,y):
        z = self.map.floor_z(x,y)
        for i in self.slabs.query_indices(x,y,x,y):
            q = self.slabs.items[i]
            if q.contains_point(x,y):
                z = max(z,q.meta)
        return z

    def survey(self,points,key):
        # Use a different sample pitch to the generator and the final
        # combined height, not the optimistic local height of one unit.
        z = points[0][2]
        for a,b in zip(points,points[1:]):
            count = max(1,math.ceil(math.dist(a[:2],b[:2])/.085))
            for i in range(1,count+1):
                x = a[0]+(b[0]-a[0])*i/count
                y = a[1]+(b[1]-a[1])*i/count
                h = self.floor(x,y)
                if key.startswith("medina_shop_") and math.dist((x,y),points[0][:2])<.215:
                    h = max(h,points[0][2]-.012)
                if abs(h-z)>.28:
                    self.fail(f"{key} at {(x,y)} has a {abs(h-z):.3f} m step")
                z = h

    def test_foundations_do_not_fill_the_ground_floor(self):
        # The cooked game adds skirts independently of these two reports.
        # A 6 m foundation rise under a suspended wall fills the arch below,
        # or creates a pillar through a room under a setback. Compare the
        # actual piece pivots to the bilinear samples used by the runtime.
        private = ROOT/"Source/SpaceGame/Private"
        source = (private/"SpaceSite.cpp").read_text().split(
            "void ASpaceSite::BuildTerrainAdaptiveFoundations(",1)[1].split(
            "void ASpaceSite::BuildAdaptiveRampAndPadSupports(",1)[0]
        self.assertIn('CityInteriorManifest.CityId == TEXT("mos_karran_medina_v1")',source)
        self.assertIn("MaxFoundationRiseM = bMedina ? 2.4 : 6.0",source)
        self.assertIn("(FloorZM - GroundDatumZM) > MaxFoundationRiseM",source)
        self.assertIn("(MeshBottomZM - GroundDatumZM) > MaxFoundationRiseM",source)
        counts = [0,0]
        for row in self.rows:
            if not self.site["block_part_ids"][row[0]].startswith(("fs_wall_", "fs_int_floor_")):
                continue
            x,y,z = row[2:5]
            rise = z-self.map.terrain_z(x,y)
            self.assertGreater(abs(rise-2.4),.36,(x,y,z,rise))
            counts[int(rise>2.4)] += 1
        self.assertGreater(counts[0],14000)
        self.assertGreater(counts[1],5500)
        # Real upper bays directly above tea, clinic and books entrances,
        # then water-trade, hostel and cantina interiors.
        for i in (2121,2237,2305,2046,24183,50695):
            x,y,z = self.rows[i][2:5]
            self.assertGreater(z-self.map.terrain_z(x,y),2.4,i)

    def test_street_to_shop_traversal(self):
        checked = 0
        terrain = self.site["terrace_field"]
        weights = terrain["weights"]
        for q in self.new:
            if not q.get("street_route"):
                self.assertFalse(q["unit_id"].startswith("medina_house_"))
                continue
            door = q["flush_street_doorway"]["world_pos"]
            route = q["street_route"]
            self.assertEqual(route[0],q["street_sidewalk_spawn"])
            self.survey([door]+route,q["unit_id"])
            i,j = self.map.cell(*route[-1][:2])
            self.assertEqual(int(self.map.distances[j,i]),0)
            for x,y,z in [door,*route]:
                i = int((x-terrain["origin_x_m"])/terrain["grid_res_m"])
                j = int((y-terrain["origin_y_m"])/terrain["grid_res_m"])
                self.assertEqual(min(weights[(j+v)*terrain["grid_w"]+i+u] for u in (0,1) for v in (0,1)),255)
            checked += 1
        self.assertGreaterEqual(checked,1220)

    def test_foundry_to_shop_window(self):
        segments = self.delta["foundry_passages"]
        self.assertEqual(len(self.delta["foundry_arch_substitutions"]), 2)
        self.assertEqual(len(segments), 11)
        self.assertEqual(self.site["npc_spots"][12]["point"], segments[0][0])
        self.assertEqual(segments[7][0], segments[8][0])
        trader = self.site["npc_spots"][96]
        self.assertEqual(trader["role"], "trader")
        self.assertLess(math.dist(segments[7][1], trader["point"]), 2.4)
        for i, (a, b) in enumerate(segments):
            if i not in (0, 8):
                self.assertEqual(a, segments[i-1][1])
            self.survey((a, b), "foundry")
            for x, y, z in np.linspace(a, b, math.ceil(math.dist(a, b) * 25) + 1):
                self.assertLess(abs(self.floor(x, y)-z), .18)
                self.assertFalse(blocked(self.map.scene, OBB2D.create(x,y,.438,.438,-20.),z+.16,z+1.97),
                                 (i, x, y))
        for i, x, y, z, arch in self.delta["foundry_arch_substitutions"]:
            self.assertTrue(any(math.dist(((a[0]+b[0])/2, (a[1]+b[1])/2), (x,y)) < .09
                                for a,b in segments))

    def test_all_street_circuits_and_staff(self):
        paths = self.site["walk_paths"]
        for q in paths:
            if q["name"].startswith("walk_rooftop"):
                continue
            p = q["points"]
            self.assertGreaterEqual(len(p),3)
            self.survey(p+p[:1],q["name"])
        self.assertGreaterEqual(len(paths),850)
        for i in range(14):
            self.assertIn("_span_",paths[i*(len(paths)//14)]["name"])
        spots = self.site["npc_spots"]
        self.assertEqual([s["role"] for s in self.old_spots],[s["role"] for s in spots[:len(self.old_spots)]])
        self.assertEqual(self.delta['seeded_staff_count']-len(self.old_spots),8)
        for actor in spots[:len(self.old_spots)]:
            x,y,z = actor["point"]
            self.assertLess(abs(self.floor(x,y)-z),.085)
            self.assertFalse(blocked(self.map.scene,OBB2D.create(x,y,.325,.325,0.),z+.16,z+1.97),actor)
        self.assertGreaterEqual(self.manifest["summary"]["validation"]["native_hosts_behind_bar"],44)

    def test_street_conversations_can_be_reached_and_have_a_shared_open_floor(self):
        pairs=self.site["npc_spots"][self.delta["seeded_staff_count"]:]
        self.assertEqual(len(pairs),10)
        for a,b in zip(pairs[::2],pairs[1::2]):
            direction=np.subtract(b["point"],a["point"])
            x,y,z=np.mean([a["point"],b["point"]],axis=0)
            half=np.linalg.norm(direction[:2])*.5
            ang=math.degrees(math.atan2(direction[1],direction[0]))
            footprint=OBB2D.create(x,y,half+.61,.71,ang)
            self.assertFalse(blocked(self.map.scene,footprint,z+.19,z+2.1),a)
            for u,v,h in np.linspace(a["point"],b["point"],13):
                i,j=self.map.cell(u,v)
                self.assertLess(self.map.distances[j,i],160,a)
                self.assertAlmostEqual(self.floor(u,v),h,delta=.09,msg=a)

    def test_domed_cantina_shift_faces_the_guest_within_speaking_distance(self):
        hosts=[a for a in self.site["npc_spots"] if a["note"].endswith("arched portal")]
        self.assertEqual(len(hosts),47)
        self.assertEqual(sum(a["pose"]=="serve_side" for a in hosts),2)
        self.assertTrue(all(a["pose"] in ("serve","serve_side") and a["role"]=="bartender" for a in hosts))
        bars=[r for r in self.rows if self.site["block_part_ids"][r[0]]=="fs_int_bar_counter_4m"]
        self.assertEqual(len(bars),len(hosts))
        slot=self.definitions["fs_int_bar_counter_4m"]["slots"][0]
        self.assertEqual(slot["slot_name"],"bartender_station")
        covered=set()
        for actor in hosts:
            post=actor["point"]
            bar=min(bars,key=lambda r: math.dist(r[2:5],post))
            local=turn(post[0]-bar[2],post[1]-bar[3],-bar[5])
            self.assertLess(local[1],-.82)
            self.assertGreater(local[1],-1.03)
            aligned=sum(v*w for v,w in zip(turn(*slot["facing_local"][:2],bar[5]),actor["facing"]))
            self.assertGreater(aligned,.998)
            if actor["pose"]=="serve":
                at=transform(bar[2:5],bar[5],slot["entry_stand_local_m"])
                self.assertLess(math.dist(post,at),.122)
            covered.add(tuple(bar[2:5]))
        self.assertEqual(len(covered),47)
        spots=self.site["player_spots"]
        guest=spots["medina_domed_tea_house"]
        self.survey([spots["medina_domed_tea_house_entry"]["point"],guest["point"]],"domed_house")
        post=min((q["point"] for q in hosts),key=lambda p:math.dist(p,guest["point"]))
        distance=math.dist(post,guest["point"])
        self.assertLess(distance,2.84)
        dot=sum((v-u)*d for v,u,d in zip(post,guest["point"],guest["facing"]))
        self.assertGreater(dot/distance,.995)

    def test_rooms_partitions_and_workstations(self):
        stands = sliders = 0
        for unit in self.shops+self.galleries:
            origin,yaw = unit["origin"],unit["yaw_deg"]
            width,depth,_ = unit["footprint_m"]
            use = Occupancy(width,depth,unit["flush_street_doorway"]["local_pos"][0])
            rooms = {r["room_id"]:r["local_aabb"] for r in unit["rooms"]}
            for a,b,_,c,d,_ in rooms.values():
                use.goals.append(((a+c)*.5,(b+d)*.5))
            for wall in unit["interior_walls"]:
                fixed = wall["fixed_coord"]
                start = wall["span_min"]
                stops = []
                for door in wall["doorways"]:
                    center = door["center"]
                    self.assertGreaterEqual(door["width_m"],1.4)
                    stops.append((start,center-.5*door["width_m"]))
                    start = center+.5*door["width_m"]
                    sliders += int(door["leaf_state"]=="closed")
                    use.goals.append((center,fixed) if wall["axis"]=="X" else (fixed,center))
                for left,right in stops+[(start,wall["span_max"])]:
                    if wall["axis"]=="X":
                        use.reserve(left-.105,fixed-.105,right+.105,fixed+.105)
                    else:
                        use.reserve(fixed-.105,left-.105,fixed+.105,right+.105)
            for prop in unit["props"]:
                self.assertLess(math.dist(transform(origin,yaw,prop["local_pos"]),prop["world_pos"]),.003)
                x,y,z,u,v,w = prop["local_aabb"]
                a,b,h,c,d,t = rooms[prop["room_id"]]
                self.assertTrue(a<=x<u<=c and b<=y<v<=d and h<=z<w<t)
                pid = prop["part_id"]
                self.assertIn(pid,self.parts)
                slots = []
                if pid in self.definitions:
                    slots = [s[:2] for s in stand_points(self.definitions[pid],prop["local_pos"],
                                                         prop["yaw_deg"]-yaw,prop["scale"])]
                # Reserve the opening for a second customer while the first
                # gets up, turns around or trades at the till.
                door_x,door_y = unit["flush_street_doorway"]["local_pos"][:2]
                for sx,sy in slots:
                    self.assertFalse(abs(sx-door_x) < .96 and sy-door_y < 1.89, prop["prop_id"])
                self.assertTrue(use.add_object((x,y,u,v),slots),prop["prop_id"])
            self.assertTrue(use.stands,unit["unit_id"])
            stands += len(use.stands)
        self.assertGreaterEqual(stands,6700)
        self.assertGreaterEqual(sliders,900)

    def test_embedded_shops_and_stair_landings(self):
        treads = self.parts["fs_int_stair_flight_4m"]["collision"]
        self.assertEqual(len(treads),16)
        self.assertLessEqual(max(b[5]-a[5] for a,b in zip(treads,treads[1:])),.23)
        lofts = 0
        for unit in self.new:
            if unit["unit_id"].startswith("medina_shop_"):
                self.assertTrue(all(p["category"]=="embedded" for p in unit["props"]))
            if not unit["unit_id"].startswith("medina_cantina_"):
                continue
            lofts += 1
            landings = []
            for d in unit["structural_details"]:
                if d["kind"]!="medina_floor":
                    continue
                x,y,z = d["local_center"]
                u,v,w = d["size_m"]
                self.assertAlmostEqual(z+.5*w,3.6)
                landings.append(OBB2D.create(x,y,.5*u,.5*v,0.))
            for x,y in ((6.,2.025),(6.,2.9),(4.97,2.9),(2.,2.9),(2.,0.),(2.,-.44)):
                self.assertTrue(any(o.contains_point(x,y) for o in landings))
            self.assertFalse(any(o.contains_point(6.,1.94) for o in landings))
        self.assertEqual(lofts,47)

    def upper_route(self,key,points,flight=False):
        # Walk each edge again on the final combined collision, including
        # the automatic last-to-first link used by ASpaceSite::BuildNav.
        previous = None
        for a,b in zip(points,points[1:]):
            samples = max(1,math.ceil(math.dist(a,b)/.073))
            for j in range(samples+1):
                x,y,z = [u+(v-u)*j/samples for u,v in zip(a,b)]
                floor = self.map.floor_z(x,y)
                surfaces = [floor] if abs(floor-z)<.42 else []
                for i in self.bodies.query_indices(x-.024,y-.024,x+.024,y+.024):
                    q = self.bodies.items[i]
                    if q.tag in (LANDING,STAIR) and abs(q.meta[1]-z)<.421 and q.contains_point(x,y,.012):
                        surfaces.append(q.meta[1])
                self.assertTrue(surfaces,f"Open floor in {key} at {x:.2f},{y:.2f}")
                level = max(surfaces)
                self.assertLess(abs(level-z),.27,key)
                if previous is not None:
                    self.assertLess(abs(level-previous),.27,key)
                previous = level
                for obj in self.bodies.intersecting_items(OBB2D.create(x,y,.351,.351,14.)):
                    low,high,index = obj.meta
                    if index in self.steps and flight:
                        continue  # adjacent riser within the shoulder width
                    self.assertFalse(low<level+2.02 and high>level+.24,(key,index,obj.tag))

    def test_gallery_and_stairs(self):
        trails = {p["name"]:p["points"] for p in self.site["walk_paths"]
                  if p["name"].startswith("walk_rooftop")}
        self.assertEqual(len(trails),9)
        self.assertEqual(len(self.steps),6)
        self.assertEqual(len(self.galleries),24)
        self.assertGreaterEqual(len({q["archetype"] for q in self.galleries}),10)
        paths = self.site["walk_paths"]
        self.assertEqual(paths[8*(len(paths)//14)]["name"],"walk_rooftop_span_gallery")
        for name,points in trails.items():
            self.upper_route(name,points+points[:1],"_stair_" in name)
        for unit in self.galleries:
            door = unit["flush_street_doorway"]["world_pos"]
            inner = transform(unit["origin"],unit["yaw_deg"],(-2.,-1.15,.004))
            start = unit["balcony_access"]
            self.assertIn(start["trail"],trails)
            self.upper_route(unit["unit_id"],[start["point"],door,inner])
            for prop in unit["props"]:
                pid = prop["part_id"]
                if pid in self.definitions:
                    for p in stand_points(self.definitions[pid],prop["world_pos"],prop["yaw_deg"],prop["scale"]):
                        self.upper_route(prop["prop_id"],[p,p])
        for row in self.delta["additional_instances"]:
            pid = self.site["block_part_ids"][row[0]]
            if pid in self.definitions:
                for p in stand_points(self.definitions[pid],row[2:5],row[5],row[8] if len(row)>8 else 1.):
                    self.upper_route(pid,[p,p])
        for actor in self.site["npc_spots"][len(self.old_spots):self.delta["seeded_staff_count"]]:
            p = actor["point"]
            contact = transform(p,actor["yaw_deg"],(1.26,0.,0.))
            self.upper_route(actor["note"],[p,contact])

    def test_roof_equipment(self):
        equipment = {WIND,"fs_moisture_vaporator","fs_water_cistern_tank","mkf_atmo_condenser_fin_unit",
                     "mkh_rooftop_sensor_mast_8m","sh2_moisture_cistern_cluster","fs_comms_dish_scrap"}
        checked = 0
        for i in range(self.delta["expected_instances"],len(self.rows)):
            row = self.rows[i]
            pid = self.site["block_part_ids"][row[0]]
            if pid not in equipment:
                continue
            scale = row[8] if len(row)>8 else 1.
            a,b,c,u,v,w = [q*scale for q in self.parts[pid]["bounds"]]
            center = transform(row[2:5],row[5],((a+u)*.5,(b+v)*.5,0.))
            box = OBB2D.create(*center[:2],.5*(u-a),.5*(v-b),row[5])
            for obj in self.bodies.intersecting_items(box):
                low,high,other = obj.meta
                self.assertFalse(other!=i and high>row[4]+c+.1 and low<row[4]+w-.04,(i,pid,other,obj.tag))
            for x,y in box.corners():
                nearby = (self.bodies.items[n] for n in self.bodies.query_indices(x,y,x,y))
                self.assertTrue(any(q.tag==TERRACE and q.contains_point(x,y) and abs(q.meta[1]-row[4]-c)<.113
                                    for q in nearby),(i,pid,x,y))
            checked += 1
        self.assertGreater(checked,800)

    def test_runtime_overlay_and_legacy_guard(self):
        private = ROOT/"Source/SpaceGame/Private"
        src = (private/"SpaceSite.cpp").read_text()
        resolver = (private/"SpaceCityInteriors.cpp").read_text()
        self.assertEqual(src.count("SpaceSiteMedina::ApplyApproaches(Name, Report)"),2)
        for k in ("medina_floor","medina_step","medina_soffit","medina_parapet"):
            self.assertIn(f'TEXT("{k}")',src)
        self.assertIn("MosLegacyInteriors",resolver)
        self.assertIn(APPROACHES,resolver)
        self.assertIn(MANIFEST,resolver)
        self.assertIn("SpaceSiteMedina::UsesExistingWalls",src)
        for key in ("stair_substitutions","roof_substitutions","additional_parts","additional_instances",RAIL):
            self.assertIn(f'TEXT("{key}")',src)


if __name__=="__main__":
    unittest.main()
