"""Verify every Tern House branch against the actual streets, room kit and saves."""
from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import json
import math
import unittest

import numpy as np

from Tools.qa.auto_qa_runner import ARRIVAL_PROBES, evaluate_view, missing_arrival_probes
from Tools.sites.city_gen_v2.guesthouse import kit, layout, plan, quay, routes, survey
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.unreal import import_tern_house as importer


def available():
    return (plan.KIT/plan.MANIFEST).is_file()


class TernHotel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=json.loads(plan.SITE.read_text())
        cls.hotels=json.loads(plan.OUTPUT.read_text())
        cls.addresses=list(layout.hosts(cls.base))

    def test_existing_plots_and_lobbies(self):
        city,side=self.base,self.hotels
        self.assertEqual((side["site"],side["schema"]),(city["name"],"tern_house_v1"))
        self.assertEqual(side["interiors_sha1"],hashlib.sha1(plan.INTERIORS.read_bytes()).hexdigest())
        addresses=side["hotels"]
        self.assertEqual(len(addresses),17)
        self.assertEqual(len({x["host"] for x in addresses}),17)
        self.assertEqual(len({x["plot"] for x in addresses}),17)
        self.assertEqual(len({x["entry"] for x in addresses}),17)
        self.assertEqual(len(side["full_shells"]),len(addresses))
        self.assertEqual(side["tile"],dict(host=17,was=quay.TILE,origin=city["instances"][17][2:],entry=0))
        self.assertEqual(tuple(addresses[0]["origin"]),plan.CROWN)
        for i,host,prior,frame in self.addresses:
            record=addresses[i]
            unit=side["full_shells"][i]
            self.assertEqual(record["host"],host)
            self.assertEqual(record["id"],prior["unit_id"])
            self.assertEqual(f'mn_{record["plot"]:05d}',record["id"])
            previous=city["instances"][host]
            self.assertEqual(city["block_part_ids"][previous[0]],plan.TARGET)
            shell=side["instances"][record["entry"]]
            self.assertEqual(shell[2:],previous[2:])
            self.assertEqual(shell[2:],record["origin"])
            self.assertEqual(side["block_part_ids"][shell[0]],"th01_house")
            for key in ("unit_id","parent_shell_id","origin","yaw_deg","district","flush_street_doorway"):
                self.assertEqual(unit[key],prior[key])
            self.assertLess(math.dist(layout.at(frame,plan.ENTRANCE),unit["flush_street_doorway"]["world_pos"]),.001)

    def test_mechanical_gates_and_furniture(self):
        names=set()
        for branch,unit in zip(self.hotels["hotels"],self.hotels["full_shells"]):
            plot=branch["plot"]
            frame=branch["origin"]
            rooms={p["room_id"]:p for p in unit["rooms"]}
            self.assertEqual(len(rooms),29)
            self.assertTrue({"library","photo","linen","reception","kitchen","club","breakfast"} <= rooms.keys())
            self.assertEqual(len(unit["interior_doors"]),15)
            self.assertEqual(len(unit["props"]),17)
            for door in unit["interior_doors"]:
                self.assertNotIn(door["door_id"],names)
                names.add(door["door_id"])
                self.assertEqual(door["frame_style"],"tern_pocket")
                self.assertFalse(door["is_open_arch"])
                self.assertIn(door["swing_sign"],(-1,1))
                self.assertGreater(door["width_m"],1.42)
                self.assertGreater(door["height_m"],2.49)
                self.assertAlmostEqual(math.hypot(*door["world_normal"]),1.,places=5)
                self.assertEqual(door["world_pos"],layout.at(frame,door["local_pos"]))
                self.assertEqual(door["leaf_state"],"locked" if "_room_" in door["door_id"] else "closed")
            for room in (201,202,301,302):
                self.assertTrue({f"{key}_{room}" for key in ("wash","entry","sleep","salon")} <= rooms.keys())
                gate,=[q for q in unit["interior_doors"] if q["door_id"]==f"tern_{plot}_room_{room}"]
                self.assertEqual(gate["swing_sign"],1 if room%2 else -1)
                self.assertLess(math.dist(gate["local_pos"],plan.shell(room,4.479,1.36)),.001)
                self.assertEqual(sum(v["room_id"]==f"salon_{room}" for v in unit["props"]),2)
            for seat in unit["props"]:
                self.assertIn(seat["part_id"],(kit.CHAIR,kit.SOFA))
                self.assertIn(seat["room_id"],rooms.keys()|{"garden"})
                self.assertEqual(seat["world_pos"],layout.at(frame,seat["local_pos"]))
        self.assertEqual(len(names),255)

    def test_connected_public_network_and_private_rooms(self):
        graph=defaultdict(set)
        names=set()
        for path in self.hotels["walk_paths"]:
            self.assertFalse(path["closed"])
            self.assertNotIn(path["name"],names)
            names.add(path["name"])
            a,b=map(tuple,path["points"])
            self.assertGreater(math.dist(a,b),.1)
            graph[a].add(b)
            graph[b].add(a)
        self.assertEqual(len(names),1037)
        for branch in self.hotels["hotels"]:
            frame=branch["origin"]
            todo=[tuple(layout.at(frame,plan.ENTRANCE))]
            seen=set()
            while todo:
                spot=todo.pop()
                if spot in seen:
                    continue
                seen.add(spot)
                todo.extend(graph[spot])
                _,y,z=layout.relative(frame,spot)
                if 3.9<=z<12.1:
                    self.assertGreaterEqual(y,plan.HALL-.001)
            self.assertEqual(sum(len(graph[a]) for a in seen)//2,61)
            for room in plan.ROOMS:
                self.assertIn(tuple(layout.at(frame,plan.shell(room,plan.PASSAGE,plan.HALL))),seen)
            self.assertIn(tuple(layout.at(frame,(-5.144,-4.995,plan.ROOF))),seen)
            self.assertIn(tuple(layout.at(frame,plan.DESK)),seen)
        for room in plan.ROOMS:
            private=[p for _,path in routes.room(room) for p in path]
            for gate in plan.suite(room):
                self.assertIn(gate.point,private)

    def test_staffed_branches_and_shifts(self):
        side=self.hotels
        self.assertEqual(side["clerk"]["index"],76)
        self.assertEqual(side["clerk"]["previous"],self.base["npc_spots"][76])
        self.assertEqual(len(side["npc_spots"]),68)
        people=[side["clerk"]["fitted"],*side["npc_spots"]]
        desks=Counter(tuple(p["point"]) for p in people if p["pose"]=="serve_side")
        expected=Counter(tuple(layout.at(h["origin"],plan.CLERK)) for h in side["hotels"])
        self.assertEqual(desks,expected)
        self.assertEqual(sum(bool(p.get("social")) for p in people),10)
        self.assertGreaterEqual(sum(len(p.get("windows",())) for p in people),80)
        self.assertEqual(len(side["player_spots"]),11)
        self.assertTrue(side["player_spots"].keys().isdisjoint(self.base["player_spots"]))
        self.assertEqual(len(side["lights"]),17)
        self.assertEqual(len(side["fixtures"]),41)
        for lamp in side["fixtures"]:
            self.assertTrue(0.<lamp["lumens"]<=12000.)
            self.assertTrue(.5<=lamp["radius_m"]<=7.)
            self.assertTrue(.01<=lamp["source_m"]<=1.)

    def test_case_and_luggage_visible_with_the_room_lights(self):
        lights=self.hotels["fixtures"]
        # Keep total attenuation volume below the initial fixture layout.
        self.assertLess(sum(lamp["radius_m"]**3 for lamp in lights),3850.)
        used=Counter()
        for label,p,t,_,_ in survey.targets(0):
            if label not in {"case","trunk","bell","clerk"}:
                continue
            normal=np.subtract(np.add(p,(0.,0.,1.6)),t)
            normal/=np.linalg.norm(normal)
            direct=0.
            for lamp in lights:
                v=np.subtract(lamp["point"],t)
                d=float(np.linalg.norm(v))
                if d>=lamp["radius_m"]:continue
                edge=(1.-(d/lamp["radius_m"])**4)**2
                direct+=2.8*lamp["lumens"]*edge*max(0.,v.dot(normal))/(4.*math.pi*d**3)
            self.assertTrue((22. if label=="trunk" else 75.)<direct<270.,(label,direct))
            used[label]+=1
        self.assertEqual(used,Counter(case=2,trunk=2,bell=1,clerk=1))

    def test_all_guest_albums_have_clues_within_guide_radius(self):
        hotels=self.hotels["hotels"]
        p=np.array([layout.at(h["origin"],(0.,-8.83,0.)) for h in hotels])
        counts=Counter()
        for i,h in enumerate(hotels):
            for study in range(4):
                candidates=[(np.linalg.norm(p[i]-p[j]),other["plot"],room)
                            for j,other in enumerate(hotels) for room in plan.GUEST
                            if plan.style(j,room)==study]
                distance,plot,code=min(candidates)
                self.assertIn(code,(201,302))
                self.assertLess(distance,1600.)
                counts[h["plot"]]+=int(distance<1.)
                if not i and study==2:
                    self.assertEqual((plot,code),(6432,201))
        self.assertEqual(list(counts.values()),[2]*17)

    def test_packages_and_sections(self):
        side=self.hotels
        required={plan.package(p).split(".")[0] for p in importer.REQUIRED}
        required.update(plan.package(p+"_c").split(".")[0] for p in importer.PAIRED)
        self.assertEqual(len(required),62)
        self.assertEqual(set(side["required"]),required)
        self.assertEqual(len(side["required"]),len(required))
        self.assertEqual(side["blocks"],list(map(plan.package,side["block_part_ids"])))
        self.assertEqual(set(side["block_part_ids"]),importer.REQUIRED-importer.MOVING)
        self.assertEqual(len(side["instances"]),545)
        counts=Counter()
        for kind,palette,*frame in side["instances"]:
            self.assertIn(palette,range(len(self.base["palette_names"])))
            self.assertEqual(len(frame),4)
            self.assertTrue(all(math.isfinite(x) for x in frame))
            counts[side["block_part_ids"][kind]]+=1
        self.assertEqual(counts["th01_stair"],51)
        for name in kit.SALONS:
            self.assertEqual(counts["th01_"+name],17)
        self.assertEqual([counts["th01_"+name] for name in ("tent","vault","pagoda")],[6,6,5])

    def test_reject_stale_roof_or_instances(self):
        stale=dict(self.base,instances=self.base["instances"].copy())
        host=self.hotels["hotels"][9]["host"]
        stale["instances"][host]=stale["instances"][host].copy()
        stale["instances"][host][5]+=.5
        with self.assertRaisesRegex(ValueError,"address moved"):
            list(layout.hosts(stale))
        ordinary=np.array([[[1.,.0,.0],[.0,1.,.0],[.0,.0,1.]]])
        twin=np.concatenate((ordinary,ordinary))
        np.testing.assert_equal(quay.retain(twin,[ordinary]),ordinary)
        with self.assertRaisesRegex(ValueError,"unmatched shop triangles"):
            quay.retain(ordinary,[twin])

    @unittest.skipUnless(available(),"Export the Tern House kit first")
    def test_identical_export_and_valid_import(self):
        export=layout.generate(self.base,plan.KIT)
        self.assertEqual(json.loads(json.dumps(export,allow_nan=False)),self.hotels)
        self.assertEqual(len(importer.validate(plan.KIT)),36)
        packages=sorted(plan.KIT.glob("th01_*.glb"))
        self.assertEqual(len(packages),62)
        for path in packages:
            faces=read_triangles(path.read_bytes())
            normals=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])
            self.assertTrue(np.all(np.linalg.norm(normals,axis=1)>1.e-7),path.name)

    @unittest.skipUnless(available(),"Export the Tern House kit first")
    def test_w06_roof_and_window_only(self):
        omitted=quay.azur()
        for suffix,solid in (("",False),("_c",True)):
            old=read_triangles((quay.SOURCE/f"{quay.TILE}{suffix}.glb").read_bytes())
            actual=read_triangles((plan.KIT/f"{quay.TRIMMED}{suffix}.glb").read_bytes())
            dropped=[t for (_,collider),t in omitted.items() if not solid or collider]
            keep=quay.retain(old,dropped)
            self.assertEqual(len(keep),len(actual))
            # Material order changes as stone slots merge. Triangle order within a slot can also change.
            self.assertEqual(Counter(row.tobytes() for row in keep),Counter(row.tobytes() for row in actual))

    @unittest.skipUnless(available(),"Export the Tern House kit first")
    def test_all_17_streets_six_flights_and_furnishings(self):
        summary=survey.audit(self.base,self.hotels,plan.KIT)
        street,=[r for r in summary if "street_samples" in r]
        self.assertGreaterEqual(street["street_samples"],11700)
        self.assertLess(street["street_max_step"],.296)
        self.assertEqual(sum(r.get("secure",0) for r in summary),8)
        self.assertGreaterEqual(sum(r.get("path_samples",0) for r in summary),43000)
        self.assertGreaterEqual(sum(r.get("usable_rays",0) for r in summary),1200)
        self.assertGreaterEqual(sum(r.get("spots",0) for r in summary),968)
        self.assertGreater(min(r.get("min_height",10.) for r in summary),2.10)
        self.assertGreater(min(r.get("minimum_radius",1.) for r in summary),.398)
        self.assertLess(max(r.get("max_step",0.) for r in summary),.23)

    def test_physical_outcomes_required(self):
        cases=ARRIVAL_PROBES["tern_house"]
        self.assertEqual(set(cases),set(range(200,208)))
        views=[dict(id=i,fps=55.,p99_frame_ms=26.,interaction=dict(probed=True,passed=True),note=t)
               for i,t in cases.items()]
        self.assertEqual(missing_arrival_probes(views[:-1],"tern_house",0),[207])
        self.assertEqual(missing_arrival_probes(views,"tern_house",0),[])
        for view in views:
            self.assertEqual(evaluate_view(view)[0],"PASS")
            self.assertEqual(evaluate_view(dict(view,note=""))[0],"FAIL")
            self.assertEqual(evaluate_view(dict(view,interaction=dict(probed=True,passed=False)))[0],"FAIL")


if __name__=="__main__":
    unittest.main()
