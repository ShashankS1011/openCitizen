"""Preserve the old town boundary, inhabitants and lifts while opening wall addresses."""
from __future__ import annotations

from collections import Counter
import json
import math
import unittest

import numpy as np

from Tools.qa.auto_qa_runner import ARRIVAL_PROBES, missing_arrival_probes
from Tools.sites.city_gen_v2.kharis_medina import MANIFEST, SIDECARS
from Tools.sites.city_gen_v2.next_routes import transform
from Tools.sites.city_gen_v2.public_places.hoist import CAB
from Tools.sites.city_gen_v2.walkin_survey import ROOT
from Tools.sites.city_gen_v2.wall_walk import architecture as a, kit, masonry, sites, survey
from Tools.unreal import import_wall_walk
from Tools.world.orbital_decks.deck_survey import Section


class Addresses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layout=json.loads(sites.FILE.read_text())
        cls.placements=cls.layout["houses"]
        cls.units=[p["unit"] for p in cls.placements]
        cls.site,old=sites.merged()
        cls.old={q["unit_id"]:q for q in old}

    def test_exact_survey_base(self):
        self.assertEqual(self.layout["schema"],sites.SLUG)
        self.assertEqual(self.layout["base_seed"],self.site["seed"])
        self.assertEqual(len(self.site["instances"]),self.layout["expected_instances"])
        self.assertEqual(len(self.placements),25)
        self.assertEqual({q["unit_id"] for q in self.units},set(self.old))
        self.assertEqual(len(self.layout["street_edits"]),17)
        seen=set()
        for p in [*self.placements,*self.layout["street_edits"]]:
            i=p["instance"]
            self.assertNotIn(i,seen)
            seen.add(i)
            self.assertEqual(self.site["instances"][i],p["base"])
            self.assertEqual(self.site["block_part_ids"][p["base"][0]],p.get("part",masonry.OLD))
            if "after" in p:
                after,old=p["after"],p["base"]
                self.assertEqual(after[:2]+after[6:],old[:2]+old[6:])
                self.assertLess(math.dist(after[2:5],old[2:5]),17.)
            else:
                u=p["unit"]
                self.assertEqual(u["origin"][:2],p["base"][2:4])
                self.assertEqual(u["yaw_deg"],p["base"][5])
                self.assertGreater(u["origin"][2]-p["base"][4],.08)
                self.assertLess(u["origin"][2]-p["base"][4],.94)
        self.assertEqual(len(seen),42)

    def test_lift_and_rooms_share_the_same_address(self):
        canonical={q["shaft_id"]:q for q in json.loads((SIDECARS/MANIFEST).read_text())["elevators"]}
        for q in self.units:
            before=self.old[q["unit_id"]]
            yaw=q["yaw_deg"]
            self.assertEqual(q["floor_count"],3)
            self.assertTrue(q["has_elevator"])
            lift,=q["elevators"]
            self.assertEqual(lift["shaft_id"],before["elevators"][0]["shaft_id"])
            self.assertIn(lift["shaft_id"],canonical)
            self.assertEqual(lift["cab_part_id"],CAB)
            self.assertEqual(lift["cab_size_m"],[2.65,2.65,3.1])
            self.assertEqual(lift["style"],"frontier_salvage_hoist")
            self.assertEqual(lift["cab_yaw_deg"],(yaw+180.)%360.)
            self.assertEqual(len(lift["stops"]),3)
            self.assertEqual(lift["cab_pos"],transform(q["origin"],yaw,(a.X,a.Y,.0)))
            for i,stop in enumerate(lift["stops"]):
                stop_z=a.STOPS[i]
                self.assertEqual(stop["portal_pos"],transform(q["origin"],yaw,(a.X,a.Y+1.439,stop_z)))
                self.assertEqual(stop["door_facing"],q["flush_street_doorway"]["world_normal"])
                self.assertAlmostEqual(lift["stops_z_m"][i],q["origin"][2]+stop_z)
                self.assertEqual(lift["call_panels"][i]["label"],stop["label"])
                self.assertEqual(stop["portal_pos"],lift["walk_links"][i][0])
            door,=q["interior_doors"]
            wall,=q["interior_walls"]
            self.assertEqual(door["wall_id"],wall["wall_id"])
            self.assertEqual(door["leaf_state"],"closed")
            self.assertEqual(door["world_pos"],transform(q["origin"],yaw,door["local_pos"]))
            self.assertEqual(q["flush_street_doorway"]["world_pos"],transform(q["origin"],yaw,(.0,6.612,.0)))
            self.assertEqual(len({r["room_id"] for r in q["rooms"]}),8)

    def test_reach_and_variety(self):
        usage=Counter(u["parent_part_id"] for u in self.units)
        self.assertEqual(set(usage),import_wall_walk.REQUIRED)
        self.assertGreaterEqual(min(usage.values()),4)
        self.assertGreaterEqual(len({u["archetype"] for u in self.units}),6)
        total=slots=0
        for u in self.units:
            for index,p in enumerate(u["props"]):
                self.assertEqual(p["world_pos"],transform(u["origin"],u["yaw_deg"],p["local_pos"]))
                for other in u["props"][:index]:
                    b,c=p["local_aabb"],other["local_aabb"]
                    self.assertFalse(all(min(b[k+3],c[k+3])-max(b[k],c[k])>.008 for k in range(3)),(p,other))
            for level in range(3):
                self.assertTrue(any(p["floor_idx"]==level for p in u["props"]))
                slots+=sum(1 for _ in survey.entries(u,level))
            total+=len(u["props"])
        self.assertGreaterEqual(total,440)
        self.assertGreaterEqual(slots,250)

    def test_complete_runner_receipts(self):
        cases={136:"loom=1",137:"lift=0-1 landed=1",138:"lift=1-2 landed=1",139:"lift=2-0 landed=1"}
        self.assertEqual(ARRIVAL_PROBES["wall_walk"],cases)
        self.assertEqual(missing_arrival_probes([{"id":136},{"id":138}],"wall_walk",0),[137,139])
        source=(ROOT/"Source/SpaceGame/Private/SpaceAutoQA.cpp").read_text()
        for i in cases:
            self.assertIn(str(i)+', TEXT("wall_walk")',source)
        local={u["unit_id"]:u for u in self.units}
        self.assertEqual(local["bldg_00072"]["parent_part_id"],"ww01_spice")
        self.assertEqual(local["bldg_00140"]["parent_part_id"],"ww01_weavers")
        for key,dz in (("bldg_00072",-.242),("bldg_00140",-.433)):
            u=local[key]
            self.assertEqual(u["street_sidewalk_spawn"],transform(u["origin"],u["yaw_deg"],(0.,12.615,dz)))


@unittest.skipUnless((kit.KIT/kit.MANIFEST).is_file(),"Generate the Wall Walk kit for geometric checks")
class Physical(unittest.TestCase):
    def test_module_contract_and_reproducible_survey(self):
        parts=import_wall_walk.validate(kit.KIT)
        self.assertEqual(len(parts),6)
        data,streets=sites.compile_layout()
        data["audit"]=survey.audit(data,streets)
        self.assertEqual(data,json.loads(sites.FILE.read_text()))
        checks=list(data["audit"]["homes"].values())
        self.assertGreaterEqual(sum(v["samples"] for v in checks),31_000)
        self.assertLess(max(v["max_step_m"] for v in checks),.28)
        self.assertGreaterEqual(min(v["headroom_m"] for v in checks),2.25)
        self.assertGreaterEqual(min(v["minimum_m"] for v in data["audit"]["variants"].values()),.363)

    def test_walkthrough_legs_clear_of_furnishings(self):
        data=json.loads(sites.FILE.read_text())
        homes={p["unit"]["unit_id"]:p["unit"] for p in data["houses"]}
        source=survey.source()
        x,y=a.X,a.Y
        legs=[
            ("bldg_00140",0,[(.0,8.994),(.0,5.341),(-2.331,4.254)]),
            ("bldg_00072",0,[(.0,8.994),(.0,5.626),(x,5.689),(x,y)]),
            ("bldg_00072",1,[(x,y),(x,5.689),(1.657,5.805),(-.802,5.611),(-3.692,5.477)]),
            ("bldg_00072",2,[(x,y),(x,5.689),(1.163,6.243)]),
        ]
        for unit,level,line in legs:
            q=homes[unit]
            scene=survey.unit_scene(q,level)
            for c in (True,False):
                plan=source.project(scene,Section((-7.8,1.06,7.8,9.76),a.STOPS[level],48),c)
                if level==1:
                    survey.partition(plan,q)
                for start,end in zip(line,line[1:]):
                    xy=tuple(np.array([plan.grid(u,v) for u,v in np.linspace(start,end,151)]).T)
                    self.assertGreater(plan.clear[xy].min(),.389,(unit,level,start,end))


if __name__=="__main__":
    unittest.main()
