"""Capital Quay expansion contracts, geometry and complete passenger journeys."""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import unittest

import numpy as np

from Tools.qa.auto_qa_runner import ARRIVAL_PROBES, evaluate_view, missing_arrival_probes
from Tools.sites.city_gen_v2 import retide
from Tools.sites.city_gen_v2.capital import layout, plan, survey
from Tools.unreal import import_capital_quay

PRIVATE=Path(__file__).resolve().parents[2]/"Source/SpaceGame/Private"


class CapitalQuay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host=json.loads(plan.SITE.read_text())
        cls.layer=json.loads(plan.OUTPUT.read_text())

    def test_host_contract_and_live_ferry_corner(self):
        base,layer=self.host,self.layer
        self.assertEqual(layer["schema"],"capital_quay_v1")
        self.assertEqual(layer["base_seed"],base["seed"])
        self.assertEqual(layer["base_version"],base["version"])
        self.assertEqual(len(base["pads"]),12)
        self.assertNotIn("elevators",base)
        self.assertEqual(base["pads"][3]["centre"],layer["pier"])
        self.assertEqual(base["seeded_staff_count"],141)
        self.assertEqual(len(base["npc_spots"]),149)
        self.assertFalse(set(base["player_spots"])&set(layer["player_spots"]))
        approach=[q["arrival"] for q in base["high_line"]["ferry_transfers"] if q["to"]==4]
        self.assertGreaterEqual(len(approach),2)
        for a in approach:
            self.assertLess(math.dist(a,layer["arrival"]),.017)
        detour=layer["detour"]
        path,=[q for q in base["walk_paths"] if isinstance(q,dict) and q.get("name")==detour["walk"]]
        self.assertTrue(path["closed"])
        self.assertEqual(path["points"][28:31],detour["turn"])
        self.assertEqual(path["points"][32:35],detour["turn"][::-1])
        # The corner lies on the pier, which follows the sea of the planet's size.
        corner=list(plan.world(*plan.JOIN))
        retide.since_plan()(corner)
        self.assertEqual(detour["replacement"],corner)
        self.assertGreater(plan.JOIN[0]-plan.BOARDING,2.)
        self.assertEqual(len(layer["npc_spots"]),21)
        for a,b in [(17,18),(19,20)]:
            x,y=layer["npc_spots"][a],layer["npc_spots"][b]
            self.assertTrue(x["social"] and y["social"])
            self.assertLess(math.dist(x["point"],y["point"]),2.1)
            self.assertLess(np.dot(x["facing"],y["facing"]),-.781)

    def test_local_block_addresses_and_import_set(self):
        layer=self.layer
        ids=layer["block_part_ids"]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(len(layer["blocks"]),len(ids))
        self.assertIn("/OrbitalDecks/",layer["blocks"][ids.index(plan.BAR)])
        self.assertEqual(set(q for q in ids if q.startswith("cq01_"))|{plan.CAB},import_capital_quay.REQUIRED)
        mandatory={plan.package(pid).split(".")[0] for pid in import_capital_quay.REQUIRED}
        mandatory.update(plan.package(pid).split(".")[0]+"_c" for pid in import_capital_quay.PAIRED)
        mandatory.add(layer["blocks"][ids.index(plan.BAR)].split(".")[0]+"_c")
        self.assertEqual(set(layer["required"]),mandatory)
        self.assertNotIn(plan.CAB,ids)
        for index,_,*row in layer["instances"]:
            self.assertIn(index,range(len(ids)))
            self.assertEqual(len(row),4)
            self.assertTrue(all(map(math.isfinite,row)))
        if (plan.KIT/plan.MANIFEST).exists():
            parts=import_capital_quay.validate(plan.KIT)
            self.assertEqual(len(parts),21)
            self.assertEqual([p["id"] for p in parts if p["moving"]],[plan.CAB])
            self.assertEqual(layout.generate(self.host,plan.KIT),layer)
            stale=dict(self.host,walk_paths=deepcopy(self.host["walk_paths"]))
            stale["walk_paths"][1711]["points"][29][1]+=.147
            with self.assertRaisesRegex(ValueError,"lower stair"):
                layout.generate(stale,plan.KIT)

    def test_explicit_open_links_and_three_floors(self):
        data=self.layer
        edges=defaultdict(set)
        for path in data["walk_paths"]:
            self.assertFalse(path["closed"])
            a,b=map(tuple,path["points"])
            self.assertGreater(math.dist(a,b),.01)
            edges[a].add(b)
            edges[b].add(a)
        self.assertIn(tuple(data["detour"]["replacement"]),edges)
        stops=[tuple(plan.world(-60.28,.0,h)) for h in plan.FLOORS]
        def reached(start):
            todo=[start]
            seen=set()
            while todo:
                u=todo.pop()
                if u in seen:
                    continue
                seen.add(u)
                todo.extend(edges[u]-seen)
            return seen
        origin=tuple(data["arrival"])
        lower=reached(origin)
        self.assertIn(stops[1],lower)
        self.assertNotIn(stops[2],lower)
        for u,v in zip(stops,stops[1:]):
            edges[u].add(v)
            edges[v].add(u)
        self.assertEqual(reached(origin),set(edges))
        for x in plan.BERTHS:
            self.assertIn(tuple(plan.world(x,-57.37,plan.DECK)),lower)
            self.assertIn(tuple(plan.world(x-1.978,plan.SCREEN[1],plan.DECK)),lower)
        car,=data["elevators"]
        self.assertEqual(car["cab_ue_static_mesh"],plan.package(plan.CAB))
        self.assertEqual(car["shaft_id"],"Lantern Express")
        self.assertEqual([s["label"] for s in car["stops"]],list(plan.LEVELS))
        self.assertEqual([s["z_m"] for s in car["stops"]],[2.832,10.752,18.672])
        self.assertTrue(car["mount_call_panels"])
        for stop,panel in zip(car["stops"],car["call_panels"]):
            self.assertEqual(panel["floor_idx"],stop["floor_idx"])
            self.assertAlmostEqual(panel["pos"][2]-stop["z_m"],1.426,places=3)
            self.assertEqual(stop["door_facing"],plan.heading(.0))

    def test_berths_admit_real_hulls_over_the_open_water(self):
        data=self.layer
        self.assertEqual(len(data["pads"]),5)
        terrain=self.host["terrace_field"]
        grid=np.array(terrain["heights_m"]).reshape(terrain["grid_h"],terrain["grid_w"])
        for pad,x,name in zip(data["pads"],plan.BERTHS,plan.NAMES):
            self.assertTrue(pad["name"].endswith(name))
            self.assertIn("Capital",pad["name"])
            self.assertTrue(pad["checked_clear"])
            self.assertGreaterEqual(pad["clear_height_m"],250.)
            self.assertEqual(pad["size_m"],[192.,96.])
            self.assertEqual(pad["nose"],plan.heading(-90.))
            self.assertEqual(pad["centre"],plan.world(x,plan.PIER_Y,plan.DECK))
            screen=survey.local(pad["terminal_centre"])
            self.assertAlmostEqual(screen[0],x+plan.SCREEN[0],places=3)
            self.assertGreater(screen[1]-plan.PIER_Y,pad["size_m"][0]*.5+8.)
            # Whole platform including the nearest interpolation corners.
            a,b,z=pad["centre"]
            i=round((a-terrain["origin_x_m"])/terrain["grid_res_m"])
            j=round((b-terrain["origin_y_m"])/terrain["grid_res_m"])
            self.assertLess(grid[j-7:j+8,i-5:i+6].max(),-1.)
        hulls={}
        for report in (plan.SITE.parents[1]/"Ships").glob("**/*.json"):
            if report.name!="citadel.json" and not report.name.endswith("_v7_report.json"):
                continue
            doc=json.loads(report.read_text())
            if "hull_box" in doc:
                hulls[report.name]=doc["hull_box"]
        for name,box in hulls.items():
            for i,span in enumerate(data["pads"][0]["size_m"]):
                self.assertLess(abs(box["middle"][i])+box["half"][i]+4.,span*.5,name)
        for line in self.host["high_line"]["harbour_traffic"]+self.host["high_line"]["lines"]:
            for point in line["track"]:
                x,y,z=survey.local(point)
                self.assertFalse(-528.<x<113. and -364.<y<19. and z<43.)

    def test_every_reader_returns_to_the_hall(self):
        data=self.layer
        ids=data["block_part_ids"]
        kiosks=[row[2:5] for row in data["instances"] if ids[row[0]]==plan.KIOSK]
        self.assertEqual(len(kiosks),10)
        self.assertEqual(len(data["transfers"]),10)
        for i,placement in enumerate(kiosks):
            op=data["transfers"][i]
            keypad=op["reader"]
            self.assertLess(math.dist(keypad[:2],placement[:2]),.55)
            self.assertAlmostEqual(keypad[2]-placement[2],1.379,places=3)
            self.assertEqual(sum(math.dist(p[:2],keypad[:2])<.55 for p in kiosks),1)
            self.assertIn("fast travel",op["label"])
            x,y,z=survey.local(op["arrival"])
            expected=(plan.BERTHS[i//2],-48.48,plan.DECK) if i%2==0 else (-57.392,-18.37,plan.DECK)
            self.assertLess(math.dist((x,y,z),expected),.001)
            self.assertLess(abs(math.dist(op["heading"],[0.,0.,0.])-1.),.0001)
        self.assertIn("express to Ember 05",data["transfers"][-2]["label"])
        self.assertIn("Return to Capital Quay terminal",data["transfers"][-1]["label"])

    def test_survey_all_occupied_surfaces(self):
        if not (plan.KIT/plan.MANIFEST).exists():
            self.skipTest("Export the source modules for the geometric audit")
        stats=survey.audit(self.host,self.layer,plan.KIT)
        self.assertEqual(stats["staff"],21)
        self.assertGreaterEqual(stats["seats"],111)
        self.assertGreaterEqual(stats["activities"],143)
        self.assertEqual(stats["errors"],0)
        for label in ("visual","collision"):
            checked=stats[label]
            self.assertGreater(checked["circuit_samples"],47000)
            self.assertGreater(checked["stationary_samples"],2200)
            self.assertLess(checked["max_step_m"],.182)
            self.assertGreater(checked["min_head_m"],2.2)
            self.assertEqual(checked["faults"],0)
            self.assertEqual(checked["sightlines"],29)

    def test_real_approach_required_both_directions(self):
        cases=ARRIVAL_PROBES["capital_quay"]
        self.assertEqual(set(cases),set(range(156,162)))
        views=[{"id":i,"fps":65.,"p99_frame_ms":24.,"interaction":{"probed":True,"passed":True},"note":text}
               for i,text in cases.items()]
        self.assertEqual(missing_arrival_probes(views[:-1],"capital_quay",0),[161])
        self.assertEqual(missing_arrival_probes(views,"capital_quay",0),[])
        for v in views:
            self.assertEqual(evaluate_view(v)[0],"PASS")
            self.assertEqual(evaluate_view(dict(v,note=""))[0],"FAIL")
            self.assertEqual(evaluate_view(dict(v,interaction={"probed":True,"passed":False}))[0],"FAIL")

    def test_native_panel_focus_and_nonoverlapping_saved_rosters(self):
        cxx=os.environ.get("CXX") or shutil.which("clang++") or shutil.which("g++")
        if not cxx:
            self.skipTest("No C++ compiler available")
        subprocess.run([cxx,"-I",str(PRIVATE),"-std=c++20","-x","c++","-fsyntax-only","-"],check=True,
                       text=True,input=r"""
#include "SpacePanelAim.h"
#include "SpaceResidentRoster.h"
using SpacePanelAim::Facing;
static_assert(Facing(43.,18.));       // pressed up against the switch
static_assert(Facing(213.,200.));     // looking through the lift portal
static_assert(!Facing(161.,-53.));    // bed, door behind the player
static_assert(!Facing(227.,32.));     // teapot, hoist on the right
static_assert(!Facing(225.,182.));    // unrelated panel outside the view
using SpaceResidentRoster::FIndices;
constexpr FIndices Both(149+21+7,7,141);
constexpr FIndices Quay(149+21,0,141);
constexpr FIndices Terrace(149+7,7,141);
static_assert(Both.Persistent(140)==140 && Both.Persistent(141)==4000);
static_assert(Both.Persistent(149)==4008 && Both.Persistent(169)==4028);
static_assert(Both.Persistent(149)==Quay.Persistent(149));
static_assert(Both.Persistent(170)==Terrace.Persistent(149));
static_assert(Both.Persistent(176)==147);
""")


if __name__=="__main__":
    unittest.main()
