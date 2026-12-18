"""End-to-end geometry, passenger and reporting tests for Starling Post."""
from __future__ import annotations

from collections import Counter,defaultdict
import hashlib
import json
import math
import unittest
from unittest.mock import patch

import numpy as np

from Tools.qa.auto_qa_runner import ARRIVAL_PROBES,evaluate_view,missing_arrival_probes
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.unreal import import_starling_post as installer
from Tools.world.starling_post import build,plan,routes,survey


def exported():
    return (plan.KIT/plan.MANIFEST).is_file()


class StarlingPost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reports=list(map(survey.read,plan.REPORTS))
        cls.hosts=list(map(survey.read,plan.HOSTS))

    def test_two_stable_host_openings(self):
        for i,(host,doc) in enumerate(zip(self.hosts,self.reports)):
            self.assertEqual(doc["schema"],"starling_post_v1")
            self.assertEqual(doc["port"],i)
            self.assertEqual(doc["host"],plan.HOSTS[i])
            path=plan.PLACES/(doc["host"]+".json")
            self.assertEqual(doc["host_sha1"],hashlib.sha1(path.read_bytes()).hexdigest())
            self.assertEqual(doc["origin"],list(plan.PORTS[i].origin))
            self.assertEqual(doc["yaw"],plan.PORTS[i].yaw)
            self.assertEqual(set(doc["bay"]),{plan.OLD[i],plan.OLD[i]+"_glass"})
            for old,bay in doc["bay"].items():
                ix=host["block_part_ids"].index(old)
                instance,=[r for r in host["instances"] if r[0]==ix]
                self.assertEqual(host["blocks"][ix],bay["source"])
                self.assertEqual(instance[2:6],bay["instance"])
                self.assertIn(instance[6:],([], [.0,.0,1.]))
                self.assertEqual(bay["kind"],old.replace(plan.OLD[i],plan.NEW[i]))
                self.assertEqual(bay["target"],plan.asset(bay["kind"]))
            self.assertTrue(set(doc["player_spots"]).isdisjoint(host["player_spots"]))
            self.assertEqual(len(doc["player_spots"]),8)
            self.assertEqual(len(doc["lights"]),13)
            self.assertLess(max(v["radius_m"] for v in doc["lights"]),9.)
            self.assertEqual(len(set(v["name"] for v in doc["lights"])),13)
            self.assertTrue(all(.0<t["lumens_suggested"]<9000. for t in doc["lights"]))

    def test_highport_area_lights_follow_the_fittings(self):
        highport,city=self.reports
        self.assertFalse(any("panels" in row for row in city["lights"]))
        banks={row["name"]:row["panels"] for row in highport["lights"] if "panels" in row}
        lamps=[p for bank in banks.values() for p in bank]
        self.assertEqual(len(lamps),22)
        self.assertEqual(sum(int(p["shadow"]) for p in lamps),2)
        for lamp in lamps:
            pos=plan.PORTS[0].local(lamp["point"])
            self.assertTrue(plan.WEST<pos[0]<plan.EAST)
            self.assertTrue(plan.FRONT<pos[1]<plan.PORCH)
            self.assertTrue(2.64<pos[2]<plan.AIR)
            self.assertAlmostEqual(np.dot(lamp["axis"],lamp["aim"]),0.,places=6)
            self.assertAlmostEqual(np.linalg.norm(lamp["aim"]),1.,places=6)
            self.assertLess(lamp["aim"][2],-.85)
            self.assertLess(lamp["reach_m"],8.)
            self.assertLess(lamp["width_m"],lamp["reach_m"]*1.6)
            self.assertTrue(800<lamp["lumens"]<14500)
        self.assertEqual(len(banks["starling_slots"]),3)
        for lamp in banks["starling_slots"]:
            x,y,z=plan.PORTS[0].local(lamp["point"])
            self.assertAlmostEqual(plan.DESK[0]+3.717-x,.55)
            self.assertAlmostEqual(abs(y-plan.DESK[1]),1.951 if abs(y-plan.DESK[1])>1 else 0.)
            self.assertAlmostEqual(z,2.689)
        # The counter lamp has a pool on the work rather than on the sign.
        bar=banks["starling_counter"][0]
        x,y,z=plan.PORTS[0].local(bar["point"])
        vx,vy,vz=bar["aim"]
        self.assertAlmostEqual(x+(1-z)*vx/vz,plan.DESK[0]+.38,places=5)
        self.assertAlmostEqual(y+(1-z)*vy/vz,plan.DESK[1],places=5)

    def test_reject_ambiguous_bay(self):
        for i,host in enumerate(self.hosts):
            kind=host["block_part_ids"].index(plan.OLD[i])
            slot,=[r for r in host["instances"] if r[0]==kind]
            stale=dict(host,instances=host["instances"]+[slot])
            with patch.object(survey,"read",return_value=stale),self.assertRaisesRegex(ValueError,"Ambiguous"):
                build.compile_report(i,{})

    def test_two_connected_halls_no_boarding_through_navigation(self):
        for i,doc in enumerate(self.reports):
            port=plan.PORTS[i]
            markers=doc["player_spots"]
            graph=defaultdict(set)
            self.assertEqual(len(doc["walk_paths"]),31)
            self.assertEqual(len(set(e["name"] for e in doc["walk_paths"])),31)
            for path in doc["walk_paths"]:
                self.assertFalse(path["closed"])
                a,b=map(tuple,path["points"])
                self.assertGreater(math.dist(a,b),.3)
                for end in (a,b):
                    x,y,z=port.local(end)
                    self.assertGreater(y,plan.GATE+2.30)
                    self.assertAlmostEqual(z,.0,places=4)
                graph[a].add(b)
                graph[b].add(a)
            todo=[tuple(markers["starling_arrival"]["point"])]
            seen=set()
            while todo:
                a=todo.pop()
                if a not in seen:
                    seen.add(a)
                    todo.extend(graph[a])
            self.assertEqual(set(graph),seen)
            for name in ("counter","gate","sky","archive","postmarks"):
                self.assertIn(tuple(markers["starling_"+name]["point"]),seen)
            self.assertEqual(markers["starling_door"]["point"],list(port.origin))
            self.assertEqual(markers["starling_door"]["facing"],port.vector(-90.))
            self.assertEqual(len(doc["npc_spots"]),5)
            self.assertEqual(len(set(t["id"] for t in doc["npc_spots"])),5)
            self.assertEqual(sum(bool(t.get("social")) for t in doc["npc_spots"]),2)
            for npc,(name,role,pose,pt,yaw) in zip(doc["npc_spots"],routes.actors(i)):
                self.assertEqual((npc["id"],npc["role"],npc["pose"]),("starling_"+name,role,pose))
                self.assertEqual(npc["point"],port.xyz(*pt))
                self.assertEqual(npc["facing"],port.vector(yaw))
                x=np.array(npc["point"])
                for p,links in graph.items():
                    for q in links:
                        r=np.subtract(q,p)
                        t=np.clip((x-p).dot(r)/r.dot(r),0.,1.)
                        self.assertGreater(np.linalg.norm(x-(p+t*r)),.9)
            for clerk,key in zip(doc["npc_spots"][:2],("counter","archive")):
                offset=np.subtract(markers["starling_"+key]["point"],clerk["point"])
                distance=np.linalg.norm(offset)
                self.assertTrue(1.9<distance<2.34)
                self.assertGreater(offset.dot(clerk["facing"])/distance,.9999)

    def test_asset_paths_and_palettes(self):
        for i,doc in enumerate(self.reports):
            self.assertEqual(len(doc["required"]),26)
            self.assertEqual(set(doc["required"]),{plan.asset(p).split(".")[0] for p in installer.REQUIRED})
            ids=doc["block_part_ids"]
            self.assertTrue(set(ids).isdisjoint(installer.MOVING))
            self.assertEqual(len(doc["instances"]),15)
            kinds=Counter()
            for k,p,*frame in doc["instances"]:
                self.assertEqual(p,1-i)
                self.assertEqual(len(frame),4)
                self.assertTrue(all(math.isfinite(t) for t in frame))
                kinds[ids[k]]+=1
                self.assertTrue(doc["blocks"][k].endswith(".SM_"+ids[k]))
            self.assertEqual(kinds[plan.WING[i]],1)
            self.assertEqual(kinds[plan.ROOMS[i]],1)
            self.assertEqual(kinds[plan.CHAIR],7)
            self.assertEqual(kinds[plan.SOFA],1)

    @unittest.skipUnless(exported(),"Export the Starling Post kit first")
    def test_import_and_identical_reports(self):
        parts=build.inspect(plan.KIT)
        self.assertEqual(len(installer.validate(plan.KIT)),26)
        self.assertEqual({key for key,p in parts.items() if p.get("collision_triangles")},installer.PAIRED)
        self.assertEqual({key for key,p in parts.items() if p.get("glass")},installer.GLASS)
        for i,doc in enumerate(self.reports):
            self.assertEqual(json.loads(json.dumps(build.compile_report(i,parts),allow_nan=False)),doc)
        glbs=sorted(plan.KIT.glob("sp01_*.glb"))
        self.assertEqual(len(glbs),38)
        for path in glbs:
            tri=read_triangles(path.read_bytes())
            areas=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
            self.assertTrue(np.all(areas>1.e-7),path.name)

    @unittest.skipUnless(exported(),"Export the Starling Post kit first")
    def test_airlocks_floors_door_clearance_seats_and_windows(self):
        samples=[]
        for i in range(2):
            proof=build.audit(i,plan.KIT)
            self.assertEqual(proof["gate"],[True,False])
            self.assertEqual(proof["views"],90)
            self.assertEqual([r["collision"] for r in proof["routes"]],[False,True])
            for run in proof["routes"]:
                self.assertEqual(run["seats"],10)
                self.assertEqual(run["eye_lines"],45)
                self.assertGreater(run["min_radius_m"],.442)
                self.assertLess(run["max_step_m"],.09)
                samples.append(run["probes"])
        self.assertGreaterEqual(sum(samples),38000)

    def test_full_arrival_set_required(self):
        cases=ARRIVAL_PROBES["starling_post"]
        self.assertEqual(set(cases),set(range(208,216)))
        pages=[dict(id=i,fps=54.,p99_frame_ms=26.,interaction=dict(probed=True,passed=True),note=t)
               for i,t in cases.items()]
        self.assertEqual(missing_arrival_probes([v for v in pages if v["id"] not in (210,211)],
                                                "starling_post",0),[210,211])
        self.assertEqual(missing_arrival_probes(pages,"starling_post",0),[])
        for page in pages:
            self.assertEqual(evaluate_view(page)[0],"PASS")
            self.assertEqual(evaluate_view(dict(page,note=""))[0],"FAIL")
            self.assertEqual(evaluate_view(dict(page,interaction=dict(probed=True,passed=False)))[0],"FAIL")


if __name__=="__main__":
    unittest.main()
