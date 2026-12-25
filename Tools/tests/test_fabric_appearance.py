"""CPU checks of the cloth palette and material interface before cooking."""
import math
import unittest
from Tools import orbital_fabrics as work
from Tools.unreal.import_orbital_workwear import suit_shader, source_plan, SRC


class TestFabrics(unittest.TestCase):
    def test_cloth_panels_stay_distinct(self):
        for role in work.DYE_PAIRS:
            with self.subTest(role=role):
                palette = work.palette(role)
                shirt, panel = (work.linear(palette[k][0]) for k in ("Drill", "Second"))
                self.assertGreater(math.dist(shirt, panel), .045)
                self.assertGreater(max(shirt), 1.8*min(shirt))
                self.assertLess(max(*shirt, *panel), .75)
        self.assertTrue(all("transit_"+body in work.DYE_PAIRS for body in work.TRAVEL_FORMS))

    def test_finishes(self):
        for role in work.PROFILES:
            with self.subTest(role=role):
                yarn, density, edge = work.finish_profile(role)
                self.assertIn(yarn, (0., 1., 2., 3.))
                self.assertTrue(.85 <= density/work.DYE_DEPTH <= 1.2)
                self.assertTrue(.0 <= edge <= .32)
                self.assertTrue(all(all(0. <= c <= 1. for c in work.linear(spec[0]))
                                    for spec in work.palette(role).values()))

    def test_aged_dyes_stay_earthy(self):
        self.assertTrue(1. <= work.DYE_DEPTH <= 1.25)
        spread = lambda c: max(int(c[i:i+2], 16) for i in (0, 2, 4))-min(int(c[i:i+2], 16) for i in (0, 2, 4))
        for loud in ("ff2090", "20d0ff", "8040ff", "ff6010"):
            self.assertLess(spread(work.aged(loud)), .75*spread(loud))
        for quiet in ("3a3833", "aeae91"):
            self.assertLess(max(abs(int(quiet[i:i+2], 16)-int(work.aged(quiet)[i:i+2], 16)) for i in (0, 2, 4)), 4)

    @unittest.skipUnless(SRC.is_dir(), "local clothing source not installed")
    def test_wardrobe_only(self):
        plan = {r for r, _, _ in source_plan()}
        self.assertLessEqual(plan, set(work.PROFILES))
        # The importer takes what is exported. Nobody has the heavy build any more, so those need no export; and a machine may hold an
        # older set, without the newest cuts at all. A cut that is there in part only is a fault.
        cuts = {r.split("_")[0] for r in plan}
        self.assertEqual([r for r in sorted(set(work.PROFILES)-plan) if "heavyset" not in r and r.split("_")[0] in cuts], [])

    def test_flight_mask_only_for_three_uv_garments(self):
        self.assertIn("Fatigue.", suit_shader(True))
        self.assertNotIn("Fatigue.", suit_shader(False))
        for mode in (False, True):
            shader = suit_shader(mode)
            self.assertIn("Spec =", shader)
            self.assertEqual(shader.count("if (SurfaceID =="), len(work.SWATCHES))


if __name__ == "__main__":
    unittest.main()
