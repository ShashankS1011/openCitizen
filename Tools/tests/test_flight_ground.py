"""Validate the production shader transforms before authoring UE assets."""
from pathlib import Path
import math
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
saved = sys.path[:]
try:
    sys.path[:0] = [str(ROOT / "Tools/unreal"), str(ROOT / "Tools/tests")]
    import install_flight_ground as flight
    from test_arden_noise import living_ground
finally:
    sys.path[:] = saved


class FlightGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = living_ground()

    def test_migration_keeps_the_page_pin_and_rejects_other_changes(self):
        for tail in ([], ["TGroundNoise"]):
            prior = ["WP", "PatchOffsetM", "MeadowView"]
            updated = prior + list(flight.sg.GRID_PINS) + tail
            self.assertTrue(flight.sg.needs_grid(updated, prior+tail))
            self.assertFalse(flight.sg.needs_grid(updated, updated))
            for invalid in (prior[1:]+tail, prior+["TMeadowLive"]+tail, list(reversed(updated))):
                with self.assertRaises(RuntimeError):
                    flight.sg.needs_grid(updated, invalid)

    def test_close_treatment_retains_all_scans_and_storm_response(self):
        first = self.source.index(flight.FULL)
        suffix = self.source.index(flight.FINAL)
        for mode in (flight.FOOTPRINT,flight.FIELD):
            code = flight.transform(self.source,mode)
            self.assertIn(self.source[first:suffix],code)
            self.assertIn(self.source[suffix:],code)
            self.assertIn("smoothstep(2100.,3600.,Dist)",code)
            self.assertIn("Tier2DebugMask <= .004",code)
            self.assertEqual(code.count("{"),code.count("}"))
            self.assertIn("TMeadowLive",code)
            self.assertIn("float3 pDx = ddx(patchM)",code)

    def test_survey_control_uses_current_mountain_and_meadow(self):
        test = flight.transform(self.source,flight.SURVEY)
        self.assertIn("ROCK_PAIR(173.,667.", test)
        self.assertIn("canopyColour,canopyBlend", test)
        self.assertNotIn(flight.FULL,test)
        self.assertEqual(test.count("{"),test.count("}"))
        for bad in (test, self.source.replace(flight.START,""), self.source.replace(flight.SAFETY,"")):
            with self.assertRaises(ValueError):
                flight.transform(bad,flight.SURVEY)

    def test_optical_response_and_full_material_fallbacks(self):
        for mode in flight.MODES:
            code = flight.transform(self.source,mode)
            self.assertEqual(code.count("{"),code.count("}"))
            self.assertIn("float2 leafOptics",code)
            self.assertIn("leafOptics.x,litLeaves",code)
            self.assertIn("leafOptics.y,litLeaves",code)
            self.assertIn("Texture2DSampleLevel(TMeadowLive",code)
            if mode in (flight.FIELD,flight.INTERIOR,flight.FOOTHILLS):
                self.assertIn("smoothstep(.50,.58,dry)",code)
                self.assertIn("if (fieldFade >= 1.)",code)
                self.assertIn("float ragged",code)
                self.assertIn("float fromSpace",code)
        self.assertNotIn("float ragged",flight.transform(self.source,flight.ISOLATE))

    def test_footprint_is_symmetric_and_preserves_zoom(self):
        def step(a, b, x):
            t = min(1.,max(0.,(x-a)/(b-a)))
            return t*t*(3.-2.*t)
        def weight(dx,dy,metres):
            minor = dx*dy/max(dx,dy)
            pixel = min(math.sqrt(dx*dy), 2.5*minor)
            return step(21.,36.,metres)*step(.025,.044,pixel)
        self.assertEqual(weight(2.,2.,15.),0.)
        self.assertEqual(weight(.02,.02,100.),0.)
        self.assertEqual(weight(.08,.12,100.),1.)
        self.assertEqual(weight(.009,12.,80.),0.)
        self.assertAlmostEqual(weight(.03,.05,29.),weight(.05,.03,29.))
        self.assertIn("fieldFade = room*plain*smoothstep(.025,.044,pixelMetres)",flight.FIELD_WEIGHT)


if __name__ == "__main__":
    unittest.main()
