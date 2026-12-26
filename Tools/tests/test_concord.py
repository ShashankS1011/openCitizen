"""Civic promenade regression. The reference geometry is read from exported GLBs."""
from __future__ import annotations

from collections import defaultdict
import copy
import json
import math
import unittest

from Tools.qa.auto_qa_runner import ARRIVAL_PROBES, missing_arrival_probes
from Tools.sites.city_gen_v2.concord import build, datum, kit, promenade, survey
from Tools.sites.city_gen_v2.next_routes import transform
from Tools.sites.city_gen_v2.walkin_survey import INTERACTIONS
from Tools.unreal import import_concord
from Tools.world.orbital_decks.deck_survey import Section


class CapitolWalk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=json.loads(build.SITE.read_text())
        cls.layer=json.loads(build.OUTPUT.read_text())

    def test_exact_survey(self):
        layer=self.layer
        self.assertEqual(layer["schema"],"concord_v1")
        self.assertEqual(layer["source"]["version"],self.base["version"])
        for key in ("seed","blocks","instances","npc_spots","walk_paths","lights"):
            expected=self.base[key] if key=="seed" else len(self.base[key])
            self.assertEqual(layer["source"][key],expected)
        for host in layer["source"]["anchors"]:
            row=self.base["instances"][host["index"]]
            self.assertEqual(host["row"],row)
            self.assertEqual(self.base["block_part_ids"][row[0]],host["part"])
        self.assertFalse(set(self.base["player_spots"])&set(layer["player_spots"]))

    def test_no_rebase_on_host_movement(self):
        base=copy.copy(self.base)
        base["instances"]=list(base["instances"])
        r=list(base["instances"][12209])
        r[4]+=.09
        base["instances"][12209]=r
        with self.assertRaisesRegex(ValueError,"Survey failed"):
            build.Promenade(base,[])

    def test_import_set(self):
        self.assertEqual(len(self.layer["blocks"]),6)
        self.assertEqual(self.layer["block_part_ids"][-1],promenade.ORBITAL_BAR)
        self.assertIn("/OrbitalDecks/",self.layer["blocks"][-1])
        self.assertEqual(set(self.layer["block_part_ids"][:-1]),import_concord.REQUIRED)
        self.assertEqual({s.split("/SM_")[1][:-2] for s in self.layer["collision_packages"]},
                         import_concord.PAIRED|{promenade.ORBITAL_BAR})
        self.assertTrue(all(0<=r[0]<len(self.base["blocks"])+6 for r in self.layer["instances"]))
        if (kit.KIT/kit.MANIFEST).exists():
            self.assertEqual(len(import_concord.validate(kit.KIT)),5)
            self.assertEqual(build.generate(self.base,kit.KIT),self.layer)

    def test_graph_joins_existing_station_and_services(self):
        edges=defaultdict(set)
        for passage in self.layer["walk_paths"]:
            self.assertFalse(passage["closed"])
            a,b=map(tuple,passage["points"])
            edges[a].add(b)
            edges[b].add(a)
        entry=tuple(datum.here(datum.STREET_FRAME,.0,-19.685))
        gap=min(math.dist(entry,p) for walk in self.base["walk_paths"] for p in walk["points"])
        self.assertLess(gap,.01)
        todo=[entry]
        seen=set()
        while todo:
            point=todo.pop()
            if point not in seen:
                seen.add(point)
                todo.extend(edges[point]-seen)
        self.assertEqual(seen,set(edges))
        for key in ("news","forum","landing","sundial"):
            self.assertIn(tuple(self.layer["player_spots"]["concord_"+key]["point"]),seen)
        self.assertEqual(len(self.layer["npc_spots"]),7)
        for key,role in (("news","trader"),("sundial","bartender")):
            a=self.layer["player_spots"]["concord_"+key]
            who,=[p for p in self.layer["npc_spots"] if p["role"]==role]
            self.assertLess(math.dist(a["point"],who["point"]),2.3)
            self.assertLess(sum(x*y for x,y in zip(a["facing"],who["facing"])), -.985)

    def test_qa_delivery(self):
        self.assertEqual(ARRIVAL_PROBES["concord"],{140:"crossing=1",141:"terrace=1"})
        self.assertEqual(missing_arrival_probes([{"id":140}],"concord",-1),[141])
        self.assertEqual(missing_arrival_probes([],"concord",140),[140])
        self.assertEqual(missing_arrival_probes([{"id":140},{"id":141}],"concord",-1),[])

    def require_glbs(self):
        if not (kit.KIT/kit.MANIFEST).exists():
            self.skipTest("Generate the Concord source kit for geometry verification")

    def test_floors_and_traffic(self):
        self.require_glbs()
        result=survey.verify(self.base,self.layer,kit.KIT)
        self.assertEqual(result["sightlines"],21)
        # 04_08's tree blocked the planetary dial at the first landing.
        # Recreate that view to check that the test catches a real obstruction.
        old=copy.deepcopy(self.layer)
        for row in old["instances"]:
            if math.dist(row[2:4],datum.here(datum.MURAL,14.351,-2.064)[:2])<.1:
                row[2:4]=datum.here(datum.MURAL,8.366,-3.018)[:2]
        with self.assertRaisesRegex(ValueError,"olive_crown"):
            survey.views(*survey.scene(self.base,old,kit.KIT),old)
        self.assertGreater(result["route_samples"],18000)
        self.assertGreater(result["stationary_samples"],1400)
        self.assertLess(result["max_step_m"],.2)
        self.assertGreaterEqual(result["min_clearance_m"],2.36)
        self.assertGreater(result["highway_clearance_m"],5.2)

    def test_orrery_recess(self):
        # A full-width lane to the parapet-side view in scenario 141. The top
        # and bottom of the dial must fit inside a 52 degree vertical lens.
        self.require_glbs()
        src,site=survey.scene(self.base,self.layer,kit.KIT)
        path=[self.layer["player_spots"]["concord_landing"]["point"]]+[
            (x,y,datum.GALLERY) for x,y in ((24.236,385.564),(27.851,386.016),
            (31.928,386.422),(37.053,384.808),(41.564,385.201))]
        for a,b in zip(path,path[1:]):
            for solids in (False,True):
                profile=survey.Profile(src,site,survey.Rise("dial_view",a,b,1.11,0.,0.),solids)
                for offset in (-.52,-.38,.0,.38,.52):
                    height,clear=survey.check(profile.sample(offset),"dial_view")
                    self.assertLess(height,.017)
                    self.assertGreater(clear,2.27)
        eye=datum.GALLERY+1.626
        pitch=math.degrees(math.atan2(18.108-eye,386.422-379.901))
        for label in (4.356,8.675,12.213):
            angle=math.degrees(math.atan2(datum.GALLERY+label-eye,386.422-380.04))
            self.assertLess(abs(angle-pitch),26.)

    def test_actual_customer_and_seat_access(self):
        self.require_glbs()
        fixtures={p["part_id"]:p for p in json.loads(INTERACTIONS.read_text())["props"]}
        src,site=survey.scene(self.base,self.layer,kit.KIT)
        first=len(site["instances"])-len(self.layer["instances"])
        count=0
        for z,bounds in ((datum.STREET,(-3.,412.,40.,440.)),(datum.GALLERY,(4.,374.,62.,391.))):
            section=src.project(site,Section(bounds,z,32),True)
            for row in site["instances"][first:]:
                pid=site["block_part_ids"][row[0]]
                if abs(row[4]-z)>.05 or pid not in fixtures:
                    continue
                for slot in fixtures[pid]["slots"]:
                    p=transform(row[2:5],row[5],slot["entry_stand_local_m"])
                    i,j=section.grid(*p[:2])
                    # Staff stand still in the gap behind the counter.
                    room=.25 if slot["slot_name"]=="bartender_station" else .406
                    self.assertGreater(section.clear[i,j],room,(pid,slot["slot_name"],p))
                    if slot["slot_name"]=="bartender_station":
                        worker,=[q for q in self.layer["npc_spots"] if q["role"]=="bartender"]
                        self.assertLess(math.dist(p,worker["point"]),.18)
                    count+=1
        self.assertEqual(count,20)


if __name__=="__main__":
    unittest.main()

