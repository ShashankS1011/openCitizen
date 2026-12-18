"""Offline checks for the Arden optical handoff and fixed flight comparisons."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Source/SpaceGame/Private"
saved = sys.path[:]
try:
    sys.path[:0] = [str(ROOT / "Tools/unreal"), str(ROOT / "Tools/tests")]
    import install_arden_grove as grove
    import install_sward as sward
    from test_arden_noise import living_ground
finally:
    sys.path[:] = saved


class GroveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = living_ground()
        cls.parents = {suffix:sward.transform(raw,suffix) for suffix in grove.FAMILY}

    def test_only_final_survey_composite_changes(self):
        line = "        return lerp(terrainFar,canopyColour,canopyBlend);"
        self.assertEqual(grove.FAMILY,{sward.SURFACE:"_Grove41"})
        for suffix,source in self.parents.items():
            result = grove.transform(source,suffix)
            self.assertEqual(result.count(grove.COMPOSITE.rstrip()),1)
            body = result.split("\n",1)[1]
            self.assertEqual(body.replace(grove.COMPOSITE.rstrip(),line),source)
            self.assertLess(body.index("survey > .999"), body.index("float3 groveGround"))
            self.assertIn("smoothstep(450000.,471000.,Dist)", body)
            self.assertEqual(body.count("Texture2DSampleLevel(TMeadowLive,TGrassDSampler"),1)
            self.assertEqual(body.count("{"),body.count("}"))
            self.assertEqual(body.count(sward.TRANSFER),1)

    def test_reject_stale_live_grid_and_walk_parent(self):
        parent=self.parents[sward.SURFACE]
        for code,key in ((parent,"_SwardWalk27"),
                         (parent.replace("Extra =", "Deleted ="),sward.SURFACE),
                         (parent+"\nMeadowGrid.xy",sward.SURFACE),
                         (grove.transform(parent,sward.SURFACE),sward.SURFACE)):
            with self.assertRaises(ValueError):
                grove.transform(code,key)

    def test_highland_calibration(self):
        # Measured alpha-tested LOD0 projection over four headings, with
        # the original shapeTree age draws and exact biome weights.
        areas = [
            [24.138,23.999,23.502,22.107,16.648],
            [27.937,27.768,27.171,25.528,19.210],
            [32.017,31.817,31.111,29.198,21.958],
            [36.379,36.145,35.321,33.119,24.892],
            [41.023,40.752,39.801,37.291,28.014],
        ]
        for i,row in enumerate(areas):
            for j,expected in enumerate(row):
                age=.767+.233*i/4.
                fit=age*age*(41.023-13.009*(j/4.)**4)
                self.assertLess(abs(fit/expected-1.),.026)
        self.assertAlmostEqual(4./15.32,.2610966,6)
        self.assertIn(".7389034*pine*coneAge*coneAge", grove.COMPOSITE)
        self.assertIn("41.023-13.009*c2*c2",grove.COMPOSITE)
        self.assertAlmostEqual((640000.*math.pi/2./4096./18.)**2,185.92372,5)

    def test_single_canopy_binding_and_unmodified_native_density(self):
        cpp=(SRC/"PlanetActor.cpp").read_text()
        self.assertIn("TreeSpacingM = 13.8",cpp)
        self.assertIn("Stream->Grove->Draw(Bytes->GetData(),EyeDir,Layers[0].CellInstances)",cpp)
        self.assertIn("TreeRangeM(0.)>=4500.",cpp)
        self.assertIn("GroveBase && State->Measure",cpp)
        self.assertIn("Stream->Grove->Bind(Ground,Patch.Key)",cpp)
        self.assertNotIn("PlanetFlightGround.inl",cpp)
        self.assertNotIn("CopyParameterOverrides",cpp)

    def test_qa_holds_true_survey_camera(self):
        cpp=(SRC/"SpaceAutoQA.cpp").read_text()
        for stage in (396,397,398,399):
            self.assertEqual(cpp.count(f'{{{stage}, TEXT("grove_survey")'),1)
        for pose in ("375,1300.,60.,14.","375,3700.,55.,45.","376,3700.,140.,45.","344,2450.,195.,28."):
            self.assertIn("{"+pose+"}",cpp)
        self.assertIn("Land->SetGrassSurvey(Camera->GetActorTransform(),66.f,Pixels,false)",cpp)
        self.assertIn("!bRequested || Land->GroveEnabled()",cpp)


if __name__ == "__main__":
    unittest.main()
