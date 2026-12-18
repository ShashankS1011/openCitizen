"""Public routes, staffed counters and timing gates shared by the city and orbital ports."""
from __future__ import annotations

from copy import deepcopy
import json
import math
import unittest

from Tools.qa.auto_qa_runner import ARRIVAL_PROBES, evaluate_view, missing_arrival_probes
from Tools.sites.city_gen_v2.saffron import counters, layout, plan, port_survey, survey
from Tools.unreal import import_saffron_market as installer

with_meshes=unittest.skipUnless((plan.KIT/plan.MANIFEST).exists(),"Export the Saffron Market kit first")


class SaffronMarket(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host=json.loads(plan.HOST.read_text())
        cls.market=json.loads(plan.OUTPUT.read_text())
        cls.service=cls.market["quay_service"]

    def test_layers_remain_optional_and_keep_existing_staff(self):
        d,h=self.market,self.host
        self.assertEqual(d["schema"],"saffron_market_v1")
        self.assertEqual((d["base_seed"],d["base_version"]),(h["seed"],h["version"]))
        self.assertEqual(len(h["npc_spots"]),149)
        self.assertEqual([len(x["npc_spots"]) for x in (d,self.service)],[23,13])
        self.assertFalse(set(h["player_spots"]) & set(d["player_spots"]))
        self.assertTrue(all(k.startswith("saffron_") for k in d["player_spots"]))
        self.assertEqual([q["index"] for q in d["staff_updates"]],[70,83])
        for row in d["staff_updates"]:
            host=h["npc_spots"][row["index"]]
            self.assertEqual(host["point"],row["previous"])
            for key in ("role","note"):
                self.assertEqual(host[key],row["replacement"][key])
        if (plan.KIT/plan.MANIFEST).exists():
            self.assertEqual(layout.generate(h,plan.KIT),d)
            with self.assertRaisesRegex(ValueError,"different host"):
                layout.generate(dict(h,seed=h["seed"]+1),plan.KIT)
            for i in (70,83):
                stale=dict(h,npc_spots=deepcopy(h["npc_spots"]))
                stale["npc_spots"][i]["role"]="worker"
                with self.assertRaisesRegex(ValueError,"counter assignments"):
                    layout.generate(stale,plan.KIT)

    def test_all_packages_placed_and_valid_palettes(self):
        mandatory=set()
        for layer,count in ((self.market,49),(self.service,11)):
            ids=layer["block_part_ids"]
            self.assertEqual(len(ids),len(set(ids)))
            self.assertEqual(len(ids),len(layer["blocks"]))
            self.assertEqual({r[0] for r in layer["instances"]},set(range(len(ids))))
            self.assertEqual(len(set(layer["required"])),count)
            self.assertFalse(mandatory.intersection(layer["required"]))
            mandatory.update(layer["required"])
            for i,pid in enumerate(ids):
                if pid.startswith("sm01_"):
                    self.assertEqual(layer["blocks"][i],plan.package(pid))
            for index,palette,*row in layer["instances"]:
                self.assertIn(index,range(len(ids)))
                self.assertIn(palette,range(len(self.host["palette_names"])))
                self.assertEqual(len(row),4)
                self.assertTrue(all(map(math.isfinite,row)))
        # The stations and installed full bars are fitted on loading.
        self.assertEqual(mandatory,{plan.package(p).split(".")[0] for p in installer.REQUIRED}
                         | {plan.package(p+"_c").split(".")[0] for p in installer.PAIRED})
        if (plan.KIT/plan.MANIFEST).exists():
            self.assertEqual(len(installer.validate(plan.KIT)),31)

    def test_visitor_waypoints_are_closed_on_foot_only(self):
        for layer,count in ((self.market,8),(self.service,9)):
            links=set()
            for path in layer["walk_paths"]:
                self.assertFalse(path["closed"])
                a,b=map(tuple,path["points"])
                self.assertGreater(math.dist(a,b),.42)
                links.add((a,b))
            circuits=list(layout.visits(layer))
            self.assertEqual(len(circuits),count)
            for _,points in circuits:
                self.assertEqual(points[0],points[-1])
                for a,b in zip(points,points[1:]):
                    self.assertIn((tuple(a),tuple(b)),links)
            for visitor in layer["npc_spots"]:
                stops=visitor.get("windows")
                if not stops:
                    continue
                self.assertEqual(visitor["pose"],"stand")
                self.assertFalse(visitor.get("social"))
                held=[visitor["point"]]
                for q in stops:
                    self.assertGreaterEqual(q["seconds"],0.)
                    self.assertAlmostEqual(math.hypot(*q["facing"]),1.,places=5)
                    if q["seconds"]>0.:
                        # The routine resumes within a 56 cm catchment at either end.
                        self.assertGreater(min(math.dist(q["point"],p) for p in held),1.12)
                        held.append(q["point"])
                self.assertGreaterEqual(len(held),3)

    def test_complete_neon_market_circuit(self):
        inbound=[r["arrival"] for r in self.host["high_line"]["transfers"] if r["to"]=="neon_market"]
        self.assertGreaterEqual(len(inbound),2)
        for origin in inbound:
            self.assertLess(math.dist(origin,self.market["player_spots"]["saffron_start"]["point"]),.011)
        stairs=list(plan.upstairs())
        self.assertEqual(sum(r[-1] for r in stairs),55)
        self.assertAlmostEqual(stairs[-1][3],plan.DECK)
        self.assertAlmostEqual(stairs[-1][2],plan.END)
        self.assertAlmostEqual(plan.BASE-plan.DOWN,17*.342)
        for (_,_,upper,z,_),(lower,h,*_) in zip(stairs,stairs[1:]):
            self.assertAlmostEqual(lower-upper,plan.REST)
            self.assertAlmostEqual(z,h)
        trails=dict(layout.trails())
        self.assertEqual(trails["lantern_street"][-1],trails["steps"][0])
        self.assertEqual(trails["steps"][-1],trails["upper_lane"][0])
        self.assertIn(trails["prize"][0],trails["upper_lane"])
        self.assertIn(trails["express"][1],trails["upper_lane"])
        kiosks=[r for r in self.market["instances"] if self.market["block_part_ids"][r[0]]==layout.CARD]
        self.assertEqual(len(kiosks),2)
        self.assertEqual([t["to"] for t in self.market["transfers"]],["crown_quay","capitol"])
        for fare in self.market["transfers"]:
            self.assertEqual(fare["from"],"neon_market")
            self.assertIn("fast travel",fare["label"])
            self.assertEqual(sum(math.dist(k[2:4],fare["reader"][:2])<.54 for k in kiosks),1)
            self.assertTrue(any(t["to"]==fare["to"] and math.dist(fare["arrival"],t["arrival"])<.011
                                for t in self.host["high_line"]["transfers"]))

    @with_meshes
    def test_both_sets_of_stairs_all_stops_and_sightlines(self):
        result=survey.audit(self.host,self.market,plan.KIT)
        for label in ("visual","collision"):
            s=result[label]
            self.assertGreaterEqual(s["legs"],155)
            self.assertGreater(s["samples"],32500)
            self.assertLess(s["max_step_m"],.231)
            self.assertGreater(s["head_m"],2.10)
            self.assertEqual(s["sightlines"],28)
            self.assertEqual(s["faults"]+s["blocked"],0)
            self.assertEqual(s["cup_samples"],576)

    @with_meshes
    def test_every_server_faces_their_actual_counter_and_guests_can_reach_the_cup(self):
        result=counters.audit(self.host,self.market,plan.KIT)
        self.assertEqual(len(result),11)
        for radii in result.values():
            self.assertGreaterEqual(min(radii),.39)
        for name,source,site in counters.room_tests(self.host,self.market,plan.KIT):
            if name=="market":
                staff=self.market["npc_spots"]+[r["replacement"] for r in self.market["staff_updates"]]
            else:
                staff=json.loads(plan.HOST.with_name(name+".json").read_text())["npc_spots"]
            for r in site["instances"]:
                if site["block_part_ids"][r[0]] not in (layout.BAR,layout.COUNTER,layout.HANDOFF):
                    continue
                entry=plan.centre(r[2:6],.0,.35)
                clerk,=[p for p in staff if math.dist(entry,p["point"])<.117]
                self.assertEqual(clerk["role"],"bartender")
                self.assertLess(math.dist(clerk["facing"],plan.heading(r[5]-90.)),.0002)
            if name=="orbit_highport":
                # Restoring the old stool breaks the real approach in both passes.
                for suffix in ("","_c"):
                    source.sources[layout.COUNTER+suffix]=plan.KIT.parent/"orbital_decks"/(counters.OLD+suffix+".glb")
                frame=next(r[2:6] for r in site["instances"] if site["block_part_ids"][r[0]]==layout.COUNTER)
                starts=list(counters.entrances(frame,name,layout.COUNTER))
                for collision in (True,False):
                    with self.assertRaisesRegex(ValueError,"collision="):
                        counters.check(source,site,frame,starts,collision)
        self.assertEqual(counters.station_windows(),216)

    @with_meshes
    def test_quay_with_new_visitors_keeps_berths_and_full_clearance(self):
        result=port_survey.audit(self.host,self.market,plan.KIT)
        self.assertEqual((result["seats"],result["staff"]),(110,34))
        self.assertGreaterEqual(result["activities"],155)
        self.assertGreater(result["visits"],13300)
        self.assertEqual(result["windows"],24)
        self.assertEqual(result["errors"]+result["blocked"],0)
        for label in ("visual","collision"):
            s=result[label]
            self.assertGreater(s["circuit_samples"],47000)
            self.assertGreater(s["stationary_samples"],3000)
            self.assertLess(s["max_step_m"],.18)
            self.assertGreater(s["min_head_m"],2.2)
            self.assertEqual(s["faults"],0)
            self.assertEqual(s["sightlines"],29)

    def test_failed_and_absent_actions_are_reported(self):
        for name,expected in (("saffron",range(162,170)),("arcade",range(174,178))):
            cases=ARRIVAL_PROBES[name]
            self.assertEqual(set(cases),set(expected))
            views=[dict(id=i,fps=59.,p99_frame_ms=23.,interaction=dict(probed=True,passed=True),note=t)
                   for i,t in cases.items()]
            self.assertEqual(missing_arrival_probes(views[:-1],name,0),[expected[-1]])
            self.assertEqual(missing_arrival_probes(views,name,0),[])
            for view in views:
                self.assertEqual(evaluate_view(view)[0],"PASS")
                self.assertEqual(evaluate_view(dict(view,note=""))[0],"FAIL")
                failed=dict(view,interaction=dict(probed=True,passed=False))
                self.assertEqual(evaluate_view(failed)[0],"FAIL")


if __name__=="__main__":
    unittest.main()
