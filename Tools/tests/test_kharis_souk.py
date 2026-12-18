"""The cut set, authored walking surfaces and actual interaction stands."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from Tools.sites.city_gen_v2.kharis_souk import build, check, gate, plan, shell, site
from Tools.sites.city_gen_v2.kharis_souk.make import dye
from Tools.sites.city_gen_v2.kharis_windworks import build as wind


class Souk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seats = site.pilot()
        cls.parts = build.modules(cls.seats.pair)
        cls.layer = plan.layer(cls.seats,cls.parts)

    def test_existing_empty_houses_and_precise_cuts(self):
        s = self.seats
        self.assertIn((s.gallery,s.ice), [(q.gallery,q.ice) for q in site.candidates()])
        self.assertEqual(s.pair,shell.Pair())
        self.assertEqual([c["index"] for c in self.layer["cuts"]],[2169,23636,2164,23640,2175])
        wind_anchors = {p[0] for p in json.loads(wind.OUT.read_text())["anchors"]} if wind.OUT.is_file() else set()
        for cut in self.layer["cuts"]:
            self.assertNotIn(cut["index"],wind_anchors)
            self.assertEqual(cut["old_id"],site.WALL)
            panel=self.layer["instances"][cut["entry"]]
            np.testing.assert_allclose(panel[2:],cut["original"][2:],atol=.018,rtol=.0)
        self.assertEqual({2161,23634,2173,2177,23650,56289},
                         {m["index"] for m in self.layer["supports"]})

    def test_world_registration_and_unchanged_stroller_stride(self):
        M=self.layer
        self.assertFalse(M["npc_spots"])
        self.assertEqual(len(M["walk_paths"]),34)
        self.assertTrue(all(len(p["points"])==2 and not p["closed"] for p in M["walk_paths"]))
        self.assertEqual([len(u["rooms"]) for u in M["full_shells"]],[4,3])
        self.assertEqual([len(u["props"]) for u in M["full_shells"]],[6,5])
        self.assertEqual(len(M["player_spots"]),4)
        for b in M["full_shells"]:
            self.assertTrue(b["unit_id"].startswith("medina_souk_"))
            self.assertFalse(b["interior_walls"] or b["structural_details"])
            for p in b["props"]+[b["flush_street_doorway"]]:
                xyz=np.asarray(b["origin"])+site.turn(b["yaw_deg"])@p["local_pos"]
                np.testing.assert_allclose(xyz,p["world_pos"],atol=.00002,rtol=.0)

    def test_parameterized_openings_are_stable_and_do_not_overcut(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)
            def panel(seed):
                return gate.cut("test",(0.,-6.,-.24),90.,-.1,.24,dye(seed),True).export(folder)
            first=panel(28)
            collision=(folder/"ks01_test_c.glb").read_bytes()
            self.assertEqual(first,panel(28))
            second=panel(31)
            self.assertNotEqual(first["signature"],second["signature"])
            self.assertEqual(collision,(folder/"ks01_test_c.glb").read_bytes())
            pair=shell.Pair(setback=1.49,gap=1.58,drop=.411,seed=93)
            self.assertEqual(len(pair.arches()),5)
            self.assertAlmostEqual(pair.z(pair.y-.43),-pair.drop)
            self.assertAlmostEqual(pair.z(-7.6),.0)
        with self.assertRaises(ValueError):
            gate.cut("test",(0.,0.,0.),90.,1.39,0.,dye(21))
        with self.assertRaises(ValueError):
            shell.Pair(drop=1.024)

    def test_installed_glbs_and_all_routes(self):
        if not build.OUT.is_file() or not (build.KIT/build.DOC).is_file():
            self.skipTest("Generate the optional Kharis Souk kit before replaying installed geometry")
        self.assertEqual(build.OUT.read_text(),build.packed(self.layer))
        records=build.installed(build.KIT)
        self.assertEqual(len(records),20)
        self.assertLess(sum(p["collision_triangles"] for p in records),3000)
        sweeps=check.validate(self.seats,self.layer,build.KIT)
        for run in sweeps:
            self.assertGreaterEqual(run["head"],2.21)
            self.assertLessEqual(run["step"],.19)
            self.assertGreaterEqual(run["samples"],5500)
            self.assertEqual(run["places"],11)
            self.assertGreaterEqual(run["protected"],12)


if __name__=="__main__":
    unittest.main()
