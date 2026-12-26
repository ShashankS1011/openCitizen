"""Physical checks for the opt-in waterfront, including imported-kit inputs."""
from __future__ import annotations

import json
import math
from pathlib import Path
import unittest

import numpy as np

from Tools.sites.city_gen_v2 import coastal_service as sea
from Tools.sites.city_gen_v2 import skyline
from Tools.sites.city_gen_v2.capitol_walk import LEVEL
from Tools.sites.city_gen_v2.geom2d import OBB2D, obb_intersects
from Tools.sites.city_gen_v2.next_interiors import LABELS
from Tools.sites.city_gen_v2.next_public_realm import COUNTERS, VISITORS
from Tools.sites.city_gen_v2.next_routes import transform, turn
from Tools.sites.city_gen_v2.next_streetscape import StreetKit
from Tools.sites.city_gen_v2.quay_planting import PLANTING
from Tools.sites.city_gen_v2.surface_validation import surface_delta
from Tools.sites.city_gen_v2.walkin_survey import SURVEY, Survey, catalogue, read_triangles
from Tools.tests import test_meridian_next_runtime as runtime
from Tools.tests.test_meridian_quarters import LAYOUT, no_models
from Tools.tests.source_models import needs_models


GENERATED = Path(__file__).resolve().parents[2] / "SourceAssets" / "generated"


def relative(pos, origin, yaw):
    return [*turn(pos[0]-origin[0],pos[1]-origin[1],-yaw),pos[2]-origin[2]]


def rotated(triangles,yaw):
    c,s = turn(1.,0.,yaw)
    return triangles @ np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])


FITTED = GENERATED/"districts/meridian_quarter_ground/meridian_next_chunks_kit"


def read_mesh(pid):
    """The collision the game loads: a street tile's fitted version, where there is one."""
    name = pid+"_c.glb"
    path = FITTED/name if (FITTED/name).is_file() else runtime.DEFAULT_OUT/name
    return read_triangles(path.read_bytes()).astype("f8")


def sides(points):
    """Uniform samples along the pedestrian path and across the doorway."""
    for a,b in zip(points,points[1:]):
        count = math.ceil(math.dist(a,b)/.19)
        yield from np.linspace(a,b,count+1)


@needs_models("modular_master_registry.json")
class MeridianHarbour(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site = runtime.load(runtime.PLACES/"meridian_next_v2.json")
        cls.geometry = runtime.load(runtime.WORLD/"meridian_next_geometry.json")
        cls.traffic = cls.site["high_line"]
        cls.chunks = cls.geometry["chunks"]
        cls.docks = [d for c in cls.chunks for d in c.get("berths",[])]
        # The survey keeps the piers as planned. In the game they stand in the sea of the planet's size.
        sea.plan_slips(sorted(cls.docks,key=lambda d:d["number"]))
        cls.origin = next(d for d in cls.docks if d["number"]==1)
        cls.markets = [m for c in cls.chunks for m in c.get("markets",[])]
        cls.parts = cls.site["block_part_ids"]
        cls.rows = cls.site["instances"]
        cls.library = StreetKit(cls.site)
        cls.art = runtime.load(runtime.KIT)["modules"] if runtime.KIT.is_file() else []
        cls.modules = {item["id"]:item for item in cls.art}

    def test_skyline_pairs_and_kit_contents(self):
        lots = self.site["skyline"]["lots"]
        self.assertGreaterEqual(len(lots),40)
        self.assertEqual(len({i for i,_,_ in lots}),len(lots))
        styles = {skyline.part(s) for s in skyline.PLANS}
        self.assertSetEqual(styles,{p for _,_,p in lots})
        self.assertEqual(set(self.geometry["waterfront_modules"]),styles|set(PLANTING)|set(sea.FLEET))
        for i,source,pid in lots:
            self.assertEqual(self.parts[self.rows[i][0]],pid)
            self.assertIn(source,{skyline.SLIM,skyline.BLADE})
            if not self.modules:
                continue
            module = self.modules[pid]
            _,lo,hi = self.library.parts[source]
            for j in range(2):
                self.assertGreaterEqual(module["bounds_min"][j],lo[j])
                self.assertLessEqual(module["bounds_max"][j],hi[j])
            self.assertGreater(module["tris"],14000)
            self.assertLess(module["collision_tris"],.26*module["tris"])
            self.assertIn("office_window_lit_warm",module["materials"])
            self.assertIn("sky_solar_cell",module["materials"])
        self.assertGreater(self.site["streetscape"]["canopies"],600)
        self.assertEqual(len([r for r in self.rows if self.parts[r[0]]==sea.FERRY]),9)

    def test_ferry_direction_and_return(self):
        docks = {d["number"]:d for d in self.docks}
        self.assertEqual(len(docks),9)
        gates = self.traffic["ferry_transfers"]
        self.assertEqual(len(gates),sum(len(d["ferry"]["gates"])+1 for d in self.docks))
        self.assertEqual(len({tuple(g["reader"]) for g in gates}),len(gates))
        for n,dock in docks.items():
            f = dock["ferry"]
            offered = [g for g in gates if g["from"]==n]
            self.assertEqual(len([g for g in offered if g.get("aboard")]),1)
            if n!=1:
                self.assertIn(1,{g["to"] for g in offered})
            reached = {n}
            for _ in docks:
                reached.update(g["to"] for g in gates if g["from"] in reached)
            self.assertSetEqual(reached,set(docks))
            for g in offered:
                self.assertIn(docks[g["to"]]["label"],g["label"])
                if g.get("aboard"):
                    self.assertEqual(g["to"],f["express"]["number"])
                    self.assertEqual(g["reader"],sea.at(dock,-8.73,-f["launch"],1.49))
                else:
                    info = next(v for v in f["gates"] if v["number"]==g["to"])
                    self.assertEqual(g["reader"],sea.at(dock,info["x"],-f["end"]+1.61,1.38))
        for key in ("next_ferry","next_express"):
            spot = self.site["player_spots"][key]
            eye = np.array(spot["point"])+[0.,0.,1.66]
            candidates = [g for g in gates if math.dist(eye,g["reader"])<2.66]
            self.assertEqual(len(candidates),1)
            delta = np.array(candidates[0]["reader"])-eye
            self.assertGreater(np.dot(delta,spot["facing"])/np.linalg.norm(delta),.94)

    def test_shipping_routes_dodge_pad_columns_and_docks(self):
        traffic = self.traffic["harbour_traffic"]
        self.assertGreaterEqual(sum(s["count"] for s in traffic),16)
        self.assertEqual({s["mesh"] for s in traffic},{skyline.object_path(pid) for pid in sea.FLEET})
        dock = self.origin
        f = dock["ferry"]
        land = [(0.,0.,f["edge"],f["edge"]),
                (0.,-f["end"]+.5*(f["end"]-f["edge"]),f["edge"]-6.,.5*(f["end"]-f["edge"])),
                (0.,-f["launch"],13.1,3.91),
                (-95.5,23.5,53.5,32.55),(95.5,23.5,53.5,32.55)]
        solids = [OBB2D.create(x,y,hx,hy,0.) for x,y,hx,hy in land]
        for route in traffic:
            track = route["track"]
            self.assertEqual(track[0],track[-1])
            length = sum(math.dist(a,b) for a,b in zip(track,track[1:]))
            self.assertGreater(length/route["count"],36.)
            pid = route["mesh"].split(".SM_")[-1]
            hx,hy = {sea.TAXI:(6.22,4.57),sea.FERRY:(13.17,3.91),sea.LIGHTER:(16.12,5.12)}[pid]
            for i,p in enumerate(track[:-1]):
                level = sea.tide(*p[:2])
                if route["fly"]:
                    self.assertGreater(p[2],level+17.)
                else:
                    self.assertAlmostEqual(p[2],level,delta=.001)
                a = relative(track[i-1 if i else -2],dock["centre"],dock["yaw_deg"])
                b = relative(track[i+1],dock["centre"],dock["yaw_deg"])
                x,y,_ = relative(p,dock["centre"],dock["yaw_deg"])
                yaw = math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
                hull = OBB2D.create(x,y,hx,hy,yaw)
                self.assertFalse(any(obb_intersects(hull,v,margin=1.) for v in solids),(pid,i,x,y))

    def test_market_windows_approaches_and_attendants(self):
        survey = runtime.load(SURVEY)
        units = runtime.load(runtime.PLACES/"CityInteriors"/"meridian_next_v2_interior_manifest_v2.json")
        shops = [u for u in units["full_shells"] if u["district"]=="crown_quay"]
        self.assertEqual(len(shops),len(COUNTERS))
        stands = self.site["npc_spots"]
        props = set()
        for market in self.markets:
            for fix in market["fixtures"]:
                props.add(fix["part"])
                u,v,_ = relative(fix["point"],market["origin"],market["yaw_deg"])
                self.assertGreater(abs(v-25.),3.9)
                self.assertLess(abs(u),134.)
            for s in market["shops"]:
                w = s["window"][1]
                self.assertGreater(w,2.45)
                self.assertGreater(s["front"]-(s["window"][0]+w*.5),2.77)
        self.assertGreaterEqual(len(props),18)
        for unit in shops:
            name = LABELS[unit["archetype"]]
            for data,tag in ((COUNTERS[name],"staff"),(VISITORS.get(name),"visitor")):
                if not data:
                    continue
                role,x,y,_ = data
                slot = [n for n in stands if n["note"]==f"Crown Quay {name.title()} {tag}"]
                self.assertEqual(len(slot),1)
                self.assertEqual(slot[0]["role"],role)
                expected = transform(unit["origin"],unit["yaw_deg"],(x,y,.008))
                self.assertLess(math.dist(slot[0]["point"],expected),.01)
                for station in survey[unit["parent_part_id"]]["stations"]:
                    for p in station["stands"]:
                        self.assertGreater(math.dist(p,[x,y,0.]),1.076)

    def test_shop_attendants_on_actual_furnished_floor(self):
        models = {p["id"]:p for p in catalogue()}
        checked = 0
        for key,desc in models.items():
            if "_interior_" not in key:
                continue
            label = LABELS.get(key.split("_interior_",1)[1].rsplit("_",1)[0])
            if label not in COUNTERS:
                continue
            src = next((GENERATED/"loc_kit").glob("*/"+key+".glb"),None)
            if not src:
                self.skipTest("Source CDI room meshes required for the furnishing survey")
            survey = Survey(desc,read_triangles(src.read_bytes()))
            for record in (COUNTERS[label],VISITORS.get(label)):
                if not record:
                    continue
                i,j = survey.grid(*record[1:3])
                self.assertTrue(survey.active[i,j],label)
                self.assertGreater(survey.clearance[i,j],.56,label)
                checked += 1
        self.assertEqual(checked,len(COUNTERS)+len(VISITORS))

    def test_landing_stairs_and_passenger_aisles_on_exported_collision(self):
        if not self.art:
            self.skipTest("Run the Meridian NEXT compiler for collision readback")
        missing = no_models(FITTED.parent/"meridian_quarter_ground.json", json.loads(LAYOUT.read_bytes())["ground_refits"]["receipt"])
        if missing:
            self.skipTest(missing)
        hull = read_mesh(sea.FERRY)
        for chunk in self.chunks:
            if not chunk.get("berths"):
                continue
            kit = read_mesh(chunk["chunk_id"])+chunk["origin"]
            for dock in chunk["berths"]:
                f = dock["ferry"]
                z,s,e = -f["drop"],f["stair_x"],-f["end"]
                launch_origin = sea.at(dock,0.,-f["launch"],-sea.FREEBOARD)
                self.assertAlmostEqual(launch_origin[2],sea.tide(*launch_origin[:2]),
                                       delta=.012 if f["drop"]!=f["plan_drop"] else sea.SLACK)
                bodies = [kit,rotated(hull,dock["yaw_deg"])+launch_origin]
                pts = []
                for dx in (-.53,0.,.53):
                    for side in (-1.,1.):
                        steps = list(sea.stair_profile(f["drop"],f["plan_drop"]))
                        self.assertLessEqual(f["drop"]/len(steps),.166)
                        for a,b,h in steps:
                            pts.append((side*s+dx,-f["edge"]-.5*(a+b),h))
                        pts.extend(sides([(side*s+dx,e+11.,z),(side*s+dx,e+5.93+dx,z),
                                           (dx,e+5.93+dx,z),(dx,-f["launch"]+dx,z),
                                           (side*6.,-f["launch"]+dx,z)]))
                        pts.extend(sides([(side*9.72+dx,e+5.93,z),(side*9.72+dx,e+2.91,z)]))
                probes = [transform(dock["centre"],dock["yaw_deg"],p) for p in pts]
                heights = surface_delta(probes,bodies,below=.42,above=2.05)
                self.assertLess(np.abs(heights).max(),.087,(dock["number"],pts[np.abs(heights).argmax()]))
                land = runtime.ground_at(self.site["terrace_field"],probes)
                self.assertLess(np.max(land-np.asarray(probes)[:,2]),-2.)
                # Intersect each upward landing column with the actual
                # static kit, excluding the deck itself and its paint.
                local = rotated(kit-dock["centre"],-dock["yaw_deg"])
                half = .5*dock["size"]
                above = ((local[:,:,2].max(1)>.13)&(local[:,:,2].min(1)<250.)&
                         (local[:,:,:2].min(1)<half).all(1)&(local[:,:,:2].max(1)>-half).all(1))
                self.assertEqual(int(sum(above)),0,dock["number"])

    def test_crown_pier_people_have_support_and_clearance(self):
        if not self.art:
            self.skipTest("Run the Meridian NEXT compiler to trace ground surfaces")
        main = self.origin
        tile = next(c for c in self.chunks if main in c.get("berths",[]))
        f = main["ferry"]
        bodies = [read_mesh(tile["chunk_id"])+tile["origin"],
                  rotated(read_mesh(sea.FERRY),main["yaw_deg"])+sea.at(main,0.,-f["launch"],-sea.FREEBOARD)]
        people = self.site["npc_spots"]
        for i,a in enumerate(people):
            for b in people[i+1:]:
                self.assertGreater(math.dist(a["point"],b["point"]),1.03)
        pts = []
        for p in people:
            x,y,_ = relative(p["point"],main["centre"],main["yaw_deg"])
            if (abs(x)<42 and y<0.) or p["note"].endswith(("street vendor","Salt walk","Bay trader")):
                pts.append(p["point"])
        for walk in self.site["walk_paths"]:
            if walk["name"] in ("waterfront_gallery","eastern_gallery","ferry_1","arrivals_to_west","arrivals_to_east"):
                pts.extend(sides(walk["points"]))
        for key in ("next_pier","next_jetty","next_launch","next_salon","next_ferry","next_express"):
            pts.append(self.site["player_spots"][key]["point"])
        dz = surface_delta(pts,bodies,below=.45,above=2.04)
        self.assertLess(np.max(np.abs(dz)),.225,pts[np.abs(dz).argmax()])

    def test_shore_grade_and_parliament_landings(self):
        origin = self.origin["centre"]
        yaw = self.origin["yaw_deg"]
        band = [transform(origin,yaw,(x,y,0.)) for x in range(-126,127,5) for y in range(56,64,2)]
        heights = runtime.ground_at(self.site["terrace_field"],band)
        self.assertLess(max(heights),-3.6)
        cap = GENERATED/"cities/arden_meridian/mer_concord_capitol_140m.glb"
        if not self.art or not cap.is_file():
            self.skipTest("Run the generator and Capitol source survey to verify civic stairs")
        row = next(r for r in self.rows if self.parts[r[0]]==cap.stem)
        buildings = rotated(read_triangles(cap.read_bytes()),row[5])+row[2:5]
        tile = next(c for c in self.chunks if "capitol_walk" in c)
        decks = [buildings,read_mesh(tile["chunk_id"])+tile["origin"]]
        for x,h in ((32.32,5.712),(75.4,5.52)):
            probes = [(x,float(y),LEVEL+(h-LEVEL)*np.clip((y-279.53)/7.99,0.,1.))
                      for y in np.arange(274.,292.61,.077)]
            actual = surface_delta(probes,decks,below=.49,above=2.035)
            self.assertLess(np.abs(actual).max(),.237)
            self.assertLess(np.abs(np.diff(actual+np.asarray(probes)[:,2])).max(),.30)


if __name__ == "__main__":
    unittest.main()
