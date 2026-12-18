"""Published Meridian modules, fitted heights, apertures and public routes."""
from __future__ import annotations

from collections import Counter
import json
import math
import unittest

import numpy as np

from ..sites.city_gen_v2.conservation import publish as f, streets, promenade, quay
from ..sites.city_gen_v2.streets import plan, survey, clearance
from ..unreal.import_meridian_finishes import validate, REQUIRED
from ..world.orbital_decks import clearance as cc
from ..world.orbital_decks.deck_survey import mesh


class Finishes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kit = validate(f.KIT)
        cls.data = json.loads(f.PLACES.read_text())

    def test_composition(self):
        current = json.dumps(f.layer(),allow_nan=False,separators=(",",":"))+"\n"
        self.assertEqual(current, f.PLACES.read_text())
        self.assertEqual(self.data["schema"],"meridian_finishes_v1")
        self.assertEqual(self.data["site"],"meridian_next_v2")
        # This layer may not change navigation, access, occupancy, traffic,
        # furniture slots, collision or interactions in the fitted streets.
        self.assertEqual(set(self.data),{
            "site","schema","blocks","block_part_ids","required","instances","lights"})
        ids = self.data["block_part_ids"]
        self.assertEqual(len(ids),19)
        self.assertEqual(set(ids),REQUIRED)
        self.assertEqual([q["id"] for q in self.kit],ids)
        self.assertEqual({a.stem for a in f.KIT.glob("*.glb")},set(ids))
        for p,path,key in zip(self.data["required"],self.data["blocks"],ids):
            self.assertEqual(p,f.FOLDER+"/SM_"+key)
            self.assertEqual(path,p+".SM_"+key)
        counts = Counter()
        rows = self.data["instances"]
        self.assertEqual(len(rows),len({tuple(row) for row in rows}))
        for row in rows:
            self.assertEqual(len(row),6)
            self.assertEqual(row[1],0)
            self.assertTrue(all(map(math.isfinite,row)))
            counts[ids[row[0]]] += 1
        self.assertEqual(counts["mf01_walk"],2)
        self.assertEqual(counts["mf01_walk_glass"],2)
        self.assertEqual(sum(counts["mf01_"+k] for k in ("olive","bay","palm")),71)
        self.assertTrue(all(counts[k] for k in ids))
        self.assertLess(sum(k["triangles"] for k in self.kit),650000)
        self.assertFalse(any(k.get("collision_triangles") or k["moving"] for k in self.kit))

    def test_fixture_budget(self):
        points = set()
        for lamp in self.data["lights"]:
            self.assertEqual(lamp["kind"],"meridian_fixture")
            light, = lamp["panels"]
            self.assertEqual(lamp["point"],light["point"])
            self.assertTrue(all(map(math.isfinite,light["point"])))
            self.assertNotIn(tuple(light["point"]),points)
            points.add(tuple(light["point"]))
            self.assertAlmostEqual(math.hypot(*light["aim"]),1.,places=6)
            self.assertAlmostEqual(math.hypot(*light["axis"]),1.,places=6)
            self.assertLess(abs(np.dot(light["aim"],light["axis"])),.25)
            self.assertTrue(.0 < light["reach_m"] < 9.3)
            self.assertTrue(.0 < light["lumens"] <= 14300)
            self.assertTrue(all(.0 < x <= 1 for x in lamp["colour"]))
        self.assertEqual(len(points),80)

    def test_reading_room_and_planting(self):
        # All five skylight diffusers have a matching short-reach source
        # underneath the lower slab. There is no surface beneath them until
        # the shop fittings or floor. Sample inside the real aisle as well.
        fitted=mesh(f.KIT/"mf01_reading.glb")
        for x in f.library.LOWER_SPANS:
            self.assertTrue(cc.intersects(fitted,(x-.1,9.686,4.491),(x+.1,9.939,4.589)))
            self.assertFalse(cc.intersects(fitted,(x-.1,9.684,2.535),(x+.1,9.969,4.485)))
        self.assertFalse(cc.intersects(fitted,(-10.656,9.962,1.304),(1.087,10.377,3.493)))
        # Clear the active stair nosings. The actual floor rises by
        # twenty centimetres on each twenty-nine-centimetre going.
        # The next illuminated riser occupies its final two centimetres.
        for j in range(20):
            y,z=.2+j*.29,1.4+j*.2
            self.assertFalse(cc.intersects(fitted,(10.081,y+.009,z+.031),
                                           (12.362,y+.269,z+2.239)))
        lamps=list(f.library.lower_lights())
        self.assertEqual(len(lamps),7)
        self.assertTrue(all(light["reach_m"]<3.81 for light in lamps))
        for x in (-10.86,-9.,-7.32,-6.15,-4.):
            L=0.
            for q in lamps:
                delta=np.array((x,10.26,2.78))-q["point"]
                r=np.linalg.norm(delta)
                if r>=q["reach_m"]:
                    continue
                cos=max(np.dot(delta/r,q["aim"]),0.)
                L+=cos*max(-delta[2]/r,0.)*q["lumens"]*(1-(r/q["reach_m"])**4)**2/(math.pi*(r*r+.194))
            self.assertGreater(L,26.)
            self.assertLess(L,88.)
        # Match the height of the planter soil and all three independently
        # curved original crown shafts. No floating diamond canopy.
        palm=mesh(f.KIT/"mf01_palm.glb")
        self.assertLess(palm[:,:,2].min(),.715)
        for a,r,z in ((25.,.22,2.06),(152.,.28,1.72),(278.,.26,1.38)):
            xy=r*(math.sin(math.pi*.72)+.2)
            u=np.array((xy*math.cos(math.radians(a)),xy*math.sin(math.radians(a)),z+.057))
            self.assertTrue(cc.intersects(palm,u-.019,u+.019))

    def test_arrival_envelopes(self):
        # Test actual visuals at the launch pad, including the clearance
        # volume above it and the approaches to the four ticket machines.
        parts = ("arrival","arrival_glass","deck")
        shell = np.concatenate([mesh(f.KIT/("mf01_"+s+".glb")) for s in parts])
        self.assertTrue(all(q[2:]==list(quay.FRAME) for q in self.data["instances"]
                            if self.data["block_part_ids"][q[0]][5:] in parts))
        self.assertFalse(cc.intersects(shell,[-32.,-32.,.05],[32.,32.,22.]))
        for x in (-14.,-10.5,.0,10.5,14.):
            self.assertFalse(cc.intersects(shell,[x-.65,16.,.058],[x+.65,40.,2.9]),x)
        # The small projections below the old arch springs stay in the
        # occupied post bands. The aisle and each shop crossing stay open.
        gallery = np.concatenate([mesh(f.KIT/("mf01_walk"+k+".glb")) for k in ("","_glass")])
        self.assertFalse(cc.intersects(gallery,[41.,-3.15,.139],[133.,3.15,2.877]))
        for a,b in zip(promenade.BAYS,promenade.BAYS[1:]):
            self.assertFalse(cc.intersects(gallery,[a+.33,-4.,.139],[b-.33,4.,2.69]),a)
        self.assertEqual(promenade.entrances()[1][3]-promenade.entrances()[0][3],180.)

    def test_dropped_kerb_interpolation(self):
        # Road crossfall and gradients can change within each quad.
        # Check both host triangles and continuity at the common diagonal.
        for name,spans in streets.survey().items():
            self.assertTrue(spans,name)
            for r,t,_ in spans:
                for s in (r,t):
                    for u,v,expect in ((0,0,s.a),(1,0,s.b),(1,1,s.c),(0,1,s.d)):
                        self.assertLess(math.dist(s.position(u,v),expect),1.e-8)
                    for w in (.052,.3,.633,.89):
                        expect=np.array(s.a)*(1.-w)+np.array(s.c)*w
                        self.assertLess(math.dist(s.position(w,w),expect),1.e-8)
                        self.assertLess(math.dist(s.position(w,w-1.e-7),s.position(w,w+1.e-7)),1.e-4)


class Survey(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.city = f.compose()
        cls.host = json.loads(plan.OUT.read_text())

    def test_visual_walks(self):
        count,step = survey.circulation(self.city,False)
        self.assertGreaterEqual(count,25971)
        self.assertLessEqual(step,.216)

    def test_staff_postures(self):
        count,marks = survey.residents(self.city,self.host,False)
        self.assertGreaterEqual(count,16926)
        self.assertEqual(marks,35)
        self.assertGreaterEqual(survey.seats(self.city,self.host,False),17)

    def test_visibility(self):
        self.assertGreaterEqual(survey.clear(self.city,self.host),390)

    def test_moving_clearance(self):
        total = 0
        for lane in self.host["lanes"]:
            with self.subTest(lane=lane["id"]):
                result = clearance.probe(self.city,lane,False)
                self.assertFalse(result["faults"])
                total += result["positions"]
        self.assertGreater(total,11500)


if __name__=="__main__":
    unittest.main()
