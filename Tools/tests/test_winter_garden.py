"""The Crown Quay crossing, inhabited glasshouse and Q1 stops share one set of decks."""
from __future__ import annotations

import json
import math
import unittest

import numpy as np

from Tools.qa.auto_qa_runner import ARRIVAL_PROBES, evaluate_view, missing_arrival_probes
from Tools.sites.city_gen_v2.winter_garden import layout,plan,route,survey,towers
from Tools.unreal import import_winter_garden as importer


with_assets=unittest.skipUnless((plan.KIT/plan.MANIFEST).exists(),"Export Winter Garden first")


class WinterGarden(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.city=json.loads(plan.SITE.read_text())
        cls.garden=json.loads(plan.OUTPUT.read_text())
        cls.car=cls.garden["street"]

    def test_host_and_lots(self):
        g,h=self.garden,self.city
        self.assertEqual([g["schema"],g["base_seed"],g["base_version"]],[plan.SCHEMA,h["seed"],h["version"]])
        self.assertEqual(g["anchor"],h["instances"][121][2:6])
        self.assertEqual(h["block_part_ids"][h["instances"][121][0]],plan.ANCHOR)
        self.assertEqual({r["host"] for r in g["facades"]},set(towers.LOTS)|{13342})
        self.assertEqual(len({r["entry"] for r in g["facades"]}),7)
        for ref in g["facades"]:
            before=h["instances"][ref["host"]]
            prior=h["block_part_ids"][before[0]]
            self.assertEqual(prior,ref["was"])
            self.assertEqual(before[2:6],ref["origin"])
            after=g["instances"][ref["entry"]]
            new=g["block_part_ids"][after[0]]
            if ref["host"] in towers.LOTS:
                self.assertEqual(new,towers.part(towers.LOTS[ref["host"]]))
                self.assertEqual(after[2:6],before[2:6])
            else:
                light=g["sidelight"]
                self.assertEqual(new,prior)
                self.assertEqual(light["was"],h["lights"][light["index"]]["point"])
                self.assertEqual(light["was"][:2],before[2:4])
                self.assertEqual(light["point"][:2],after[2:4])
                self.assertGreater(math.dist(before[2:4],after[2:4]),3.8)

    @with_assets
    def test_repeatable_installation(self):
        self.assertEqual(self.garden,layout.generate(self.city,plan.KIT))
        with self.assertRaisesRegex(ValueError,"Incorrect winter garden host"):
            layout.generate(dict(self.city,seed=-1),plan.KIT)
        for i in (121,13342,*towers.LOTS):
            stale=dict(self.city,instances=self.city["instances"].copy())
            stale["instances"][i]=[0,*stale["instances"][i][1:]]
            with self.assertRaisesRegex(ValueError,"has (moved|changed)"):
                layout.generate(stale,plan.KIT)
        self.assertEqual(len(importer.validate(plan.KIT)),33)

    def test_archive_and_market_practical_lights(self):
        # Aim for legible merchandise under cloud without blowing out the
        # counter staff. Approximate just the inverse-square practical lights,
        # excluding indirect sky, exposure, reflections and skin shading.
        lights=self.garden["lights"]
        self.assertEqual(len(lights),24)
        self.assertLess(max(light["radius_m"] for light in lights),8.31)
        def direct(point,normal=(0.,0.,1.)):
            p=np.array(plan.world(*point))
            n=np.array(plan.world(*np.add(point,normal)))-p
            lux=0.
            for lamp in lights:
                v=np.subtract(lamp["point"],p)
                d=float(np.linalg.norm(v))
                if d>=lamp["radius_m"]:continue
                edge=(1.-(d/lamp["radius_m"])**4)**2
                lux+=2.8*lamp["lumens_suggested"]*edge*max(0.,v.dot(n))/(4.*math.pi*d**3)
            return lux
        front=(0.,-1.,0.)
        self.assertGreater(direct((0.,.52,2.25),front),39.)
        self.assertGreater(direct((0.,-9.812,.532)),41.)
        self.assertGreater(direct((20.612,-6.612,.181)),75.)
        self.assertGreater(direct((23.271,-1.01,1.841),front),375.)
        for face in ((0.,-2.164,2.13),(23.271,-2.116,1.8),(24.221,3.842,9.14)):
            self.assertTrue(185.<direct(face,front)<550.,face)

    def test_complete_packages(self):
        mandatory=set()
        spots=set(self.city["player_spots"])
        for d,count in ((self.garden,38),(self.car,20)):
            ids=d["block_part_ids"]
            self.assertEqual(len(ids),len(set(ids)))
            self.assertEqual(len(ids),len(d["blocks"]))
            self.assertEqual(len(set(d["required"])),count)
            self.assertEqual({r[0] for r in d["instances"]},set(range(len(ids))))
            self.assertTrue(mandatory.isdisjoint(d["required"]))
            self.assertTrue(spots.isdisjoint(d["player_spots"]))
            self.assertTrue(all(k.startswith("garden_") for k in d["player_spots"]))
            for pid,name in zip(ids,d["blocks"]):
                if pid.startswith("wg01_"):
                    self.assertEqual(name,plan.package(pid))
            for index,palette,*row in d["instances"]:
                self.assertIn(index,range(len(ids)))
                self.assertIn(palette,range(len(self.city["palette_names"])))
                self.assertEqual(len(row),4)
                self.assertTrue(all(map(math.isfinite,row)))
            mandatory.update(d["required"])
            spots.update(d["player_spots"])
        parts=importer.REQUIRED|{p+"_c" for p in importer.PAIRED}
        self.assertEqual({v for v in mandatory if "WinterGarden" in v},
                         {plan.package(k).split(".")[0] for k in parts})
        self.assertEqual({p.split("SM_")[1] for p in mandatory if "SaffronMarket" in p},
                         {"sm01_counter","sm01_counter_c"})

    def test_stops_and_driver_posts(self):
        data=self.car["service"]
        self.assertEqual(data,route.service())
        self.assertEqual(len(data["track"]),673)
        self.assertEqual([x["label"] for x in data["stops"]],list(plan.STOP_NAMES))
        self.assertEqual(data["starts"],[0,2,3])
        self.assertEqual(data["track"][0],data["track"][-1])
        self.assertAlmostEqual(sum(math.dist(a,b) for a,b in zip(data["track"],data["track"][1:])),357.854,places=2)
        posts=self.car["npc_spots"]
        self.assertEqual(len(posts),11)
        self.assertEqual([i for i,p in enumerate(posts) if p.get("waiting_for_car")],list(range(8)))
        self.assertFalse(any(p.get("waiting_for_car") for p in self.garden["npc_spots"]))
        runway=list(route.frames())
        for index,station in enumerate(data["starts"]):
            row=posts[8+index]
            self.assertEqual(row["pose"],"q1_driver_"+str(index))
            self.assertEqual(row["role"],"engineer")
            x,y,z,yaw=runway[station]
            c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
            expected=(x+c*route.DRIVER_X,y+s*route.DRIVER_X,z+route.CABIN_Z)
            self.assertLess(math.dist(plan.local(row["point"]),expected),.00021)
            self.assertNotIn("windows",row)
        for i,(x,y,z,yaw) in enumerate(runway):
            c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
            for p in posts[2*i:2*i+2]:
                for q in [p]+p["windows"]:
                    a,b,h=plan.local(q["point"])
                    self.assertGreater(abs((a-x)*c+(b-y)*s),1.64)
                    self.assertLess((b-y)*c-(a-x)*s,-2.21)
                    self.assertAlmostEqual(h,z+.184,places=3)

    def test_lift_and_staff(self):
        self.assertEqual(self.garden["elevators"],[plan.lift()])
        shaft=plan.lift()
        self.assertEqual([s["label"] for s in shaft["stops"]],list(plan.LEVELS))
        z=[s["z_m"] for s in shaft["stops"]]
        self.assertAlmostEqual(z[2]-z[0],55.641)
        self.assertAlmostEqual(z[2]-z[1],48.28)
        for s,c in zip(shaft["stops"],shaft["call_panels"]):
            self.assertEqual(c["floor_idx"],s["floor_idx"])
            self.assertAlmostEqual(c["pos"][2]-s["z_m"],1.426,places=4)
        staff=self.garden["npc_spots"]
        self.assertEqual(len(staff),27)
        for i,(role,key) in enumerate(zip(("worker","merchant","trader","bartender"),("archive","market","graft","tea"))):
            q=staff[i]
            a=self.garden["player_spots"]["garden_"+key]["point"]
            b=q["point"]
            self.assertEqual(q["role"],role)
            self.assertLess(math.dist(a,b),2.58)
            self.assertGreater(math.dist(a,b),1.76)
            self.assertGreater(float(np.dot(np.subtract(a,b),q["facing"])),1.75)
            self.assertEqual(a[2],b[2])
        for i in range(5,19,2):
            a,b=staff[i:i+2]
            self.assertTrue(a["social"] and b["social"])
            self.assertLess(math.dist(a["point"],b["point"]),2.22)
            self.assertGreater(math.dist(a["point"],b["point"]),1.34)
            self.assertLess(float(np.dot(a["facing"],b["facing"])),.0)
        for d in self.garden,self.car:
            links={(tuple(r["points"][0]),tuple(r["points"][1])) for r in d["walk_paths"]}
            tours=[h for h in d["npc_spots"] if "windows" in h]
            self.assertEqual(len(tours),8)
            for h in tours:
                a=[tuple(q["point"]) for q in [h,*h["windows"],h]]
                self.assertTrue(all((i,j) in links for i,j in zip(a,a[1:])))

    @with_assets
    def test_walkable_faces_and_balcony(self):
        summary=survey.audit(self.city,self.garden,plan.KIT)
        self.assertGreater(min(r[1] for r in summary["lots"]),6.66)
        for name in ("visible","collision"):
            checks=summary[name]
            route_test=checks["walk"]
            self.assertEqual(route_test["links"],176)
            self.assertGreater(route_test["samples"],24000)
            self.assertEqual(route_test["blocked"],0)
            self.assertLess(route_test["worst_m"],.20)
            doors=checks["boarding"]
            self.assertEqual(doors["sightlines"],12)
            self.assertEqual(doors["errors"],0)
            self.assertGreater(doors["samples"],5500)
            self.assertLess(doors["door_steps"],.09)
            street=checks["street"]
            self.assertEqual(street["poses"],672)
            self.assertEqual(street["wheels"],2688)
            self.assertEqual(street["blocked"],0)
            self.assertLess(street["worst_m"],.035)

    def test_completion_probes(self):
        for name,stages in (("winter_garden",range(178,183)),("streetcars",range(183,186))):
            cases=ARRIVAL_PROBES[name]
            self.assertEqual(set(cases),set(stages))
            views=[dict(id=i,fps=59.,p99_frame_ms=23.,interaction=dict(probed=True,passed=True),note=t)
                   for i,t in cases.items()]
            self.assertEqual(missing_arrival_probes(views[:-1],name,0),[stages[-1]])
            self.assertEqual(missing_arrival_probes(views,name,0),[])
            for view in views:
                self.assertEqual(evaluate_view(view)[0],"PASS")
                self.assertEqual(evaluate_view(dict(view,note=""))[0],"FAIL")
                failed=dict(view,interaction=dict(probed=True,passed=False))
                self.assertEqual(evaluate_view(failed)[0],"FAIL")


if __name__=="__main__":
    unittest.main()
