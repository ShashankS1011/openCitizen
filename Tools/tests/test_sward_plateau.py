"""Airborne Sward diagnostic must follow the production optical transfer."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
old = sys.path[:]
try:
    sys.path[:0] = [str(ROOT / "Tools/unreal"), str(ROOT / "Tools/tests")]
    import install_sward_plateau as testbed
    from test_arden_noise import living_ground
finally:
    sys.path[:] = old


class Plateau(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = living_ground()
        cls.wide, cls.first = testbed.plan(cls.source, testbed.WIDE)
        cls.bench, cls.second = testbed.plan(cls.source, testbed.BENCH)
        cls.meadow, cls.third = testbed.plan(cls.source, testbed.MEADOW)

    def test_optical_transfer_and_beds(self):
        for code in (self.wide, self.bench, self.meadow):
            self.assertEqual(code.count(testbed.sward.TRANSFER), 1)
            self.assertIn(testbed.flight.FIELD_WEIGHT, code)
            self.assertNotIn(testbed.flight.FULL, code)
            self.assertNotIn("SWARD_OPTICS", code)
            self.assertEqual(code.count("{"), code.count("}"))
            for term in ("TCanopyMeadow", "TCanopyPasture", "Texture2DSampleGrad(TGrassD", "Texture2DSampleGrad(TDryD",
                         "MeadowView", "swardRange", "bladeNormal", "canopyShade"):
                self.assertIn(term, code)

    def test_distinct_footprints(self):
        self.assertIn("max(pixelMetres,.044)", self.bench)
        self.assertIn("max(pixelMetres,.28)", self.wide)
        self.assertLess(len(self.bench), len(self.wide))
        self.assertNotIn("[branch] if (fieldFade >= 1.)", self.wide)

    def test_meadow_keeps_local_soil_and_wind(self):
        for term in ("survey = 0.;", "max(pixelMetres,.044)", "Dist<22000.", "Dist<12000.",
                     "Dist<16800.", "leafSlope+=", "wornPath", "SurfaceWater.x","SurfaceWater.y"):
            self.assertIn(term, self.meadow)
        self.assertNotIn("survey = max(survey,room", self.meadow)
        self.assertEqual(self.first,self.third)

    def test_shared_vertex_payload(self):
        self.assertEqual(self.first, self.second)
        self.assertEqual(len(self.first), 2)
        for code in self.first:
            self.assertEqual(code.count("{"), code.count("}"))
            for term in ("WP", "PatchOffsetM", "return float4("):
                self.assertIn(term, code)
            for term in ("Texture2D", "ddx(", "ddy(", "MeadowView"):
                self.assertNotIn(term, code)
        for key in testbed.EXTRA:
            self.assertIn(key, self.wide)
            self.assertIn(key, self.bench)

    def test_unknown_family(self):
        with self.assertRaises(ValueError):
            testbed.plan(self.source, "_SwardInland27")


if __name__ == "__main__":
    unittest.main()
