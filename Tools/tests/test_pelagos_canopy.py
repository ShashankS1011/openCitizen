"""CPU checks for the optional Ocean tree optics and matched flight lenses."""
import ast
from math import exp, pi
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
UE = ROOT / "Tools/unreal"
PRIVATE = ROOT / "Source/SpaceGame/Private"
saved = sys.path[:]
try:
    sys.path.insert(0, str(UE))
    import install_pelagos_canopy as islands
finally:
    sys.path[:] = saved


def ground():
    # Evaluate the source's string constants without importing Unreal.
    source = UE / "build_content.py"
    env = {}
    for node in ast.parse(source.read_text()).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            key = getattr(node.targets[0], "id", None)
            if key in ("GROUND_CODE", "TONE_STRUCT_HLSL", "PROJECTED_SURFACE_HLSL"):
                env[key] = eval(compile(ast.Expression(node.value), "body", "eval"), env)
    return env["GROUND_CODE"]


class IslandCanopy(unittest.TestCase):
    def test_scoped_derivative_resolves_after_beach(self):
        source = ground()
        code = islands.transform(source)
        self.assertTrue(islands.TARGET.endswith("_PelagosCanopy30"))
        self.assertNotEqual(islands.TARGET, islands.graph.UNIVERSAL)
        self.assertEqual(source, ground())
        self.assertEqual(code.count("{"), code.count("}"))
        self.assertEqual(code.count("float islandClosure"), 1)
        self.assertLess(code.index("land = lerp(land, beach"), code.index("float islandClosure"))
        self.assertLess(code.index("float islandClosure"), code.index("return lerp(terrainFar"))
        self.assertIn("isOceanWorld > .5 && islandRange >= 2400.", code)
        self.assertNotIn("W.b", islands.COMPOSITE)
        self.assertNotIn("ddx(", islands.COMPOSITE)
        self.assertNotIn("ddy(", islands.COMPOSITE)
        self.assertEqual(set(re.findall(r"\bT[A-Z][a-zA-Z0-9_]+",code)),
                         set(re.findall(r"\bT[A-Z][a-zA-Z0-9_]+",source)))
        self.assertIn("Texture2DSampleLevel(TMeadowLive,TDetailSampler", code)
        self.assertIn("islandDry*(1.-islandClear)", code)
        self.assertIn("MeadowView.z < -.5", code)
        with self.assertRaises(ValueError):
            islands.transform(code)
        with self.assertRaises(ValueError):
            islands.transform(source.replace("float height = UV2.y;", "float height = 0.;"))

    def test_native_extent_and_fade_remain_authoritative(self):
        actor = (PRIVATE / "PlanetActor.cpp").read_text()
        self.assertIn('TEXT("PelagosCanopy")',actor)
        self.assertIn('TEXT("PelagosCanopyMask=")',actor)
        self.assertIn(islands.TARGET,actor)
        self.assertIn('TEXT("' + islands.PARAM + '")',actor)
        self.assertIn("float(TreeRangeM(0.))",actor)
        self.assertIn("TreeRangeM(AltitudeM)",actor)
        self.assertIn("planet::island::grove(Terrain, Dir, At, SlopeDeg)",actor)
        self.assertIn("planet::island::grove(Terrain, Dir, Sample, SlopeDeg)",actor)
        self.assertIn("if (KeepDraw >= Density)",actor)
        self.assertIn("Refresh(ShownChunks)",actor)
        self.assertIn("Refresh(ReadyChunks)",actor)

    def test_raster_area_integral_is_bounded_and_directional(self):
        cell = (510000*pi*.5/4096/23)**2
        self.assertAlmostEqual(cell,72.31103,5)
        areas = [72.38,76.09,81.69,87.70,92.60]
        for i,measured in enumerate(areas):
            mu = i/4.
            fit = 72.38+mu*(16.4+3.82*mu)
            self.assertLess(abs(measured-fit),1.)
            prev = 0.
            for chance in (0.,.03,.35,.7,.94):
                opacity = 1.-exp(-chance*fit/(cell*max(.08,mu)))
                self.assertLessEqual(prev,opacity)
                self.assertLessEqual(opacity,1.)
                if chance==0.: self.assertEqual(opacity,0.)
                prev = opacity

    def test_optical_cameras_are_a_fixed_azimuth_series(self):
        qa = (PRIVATE / "SpaceAutoQA.cpp").read_text()
        lens = qa.split("case 393:",1)[1].split("case 382:",1)[0]
        self.assertIn("SpaceSurfaceDetail::Lens(381).Station",lens)
        self.assertIn("normalized(North-East)",lens)
        self.assertIn("DegreesToRadians(8.)",lens)
        self.assertIn("Up,88.f",lens)
        self.assertIn("{400.,1000.,2300.}",lens)
        self.assertIn("!bRequested || Land->IslandCanopyEnabled()",lens)
        self.assertNotIn("SetActorHiddenInGame",lens)
        for i,alt in enumerate((400,1000,2300),393):
            self.assertIn(f'{{{i}, TEXT("island_survey"), TEXT("{i}_pelagos_islands_{alt}")',qa)


if __name__=="__main__":
    unittest.main()
