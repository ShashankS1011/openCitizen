"""Verify that both cliff actors and the material use one coordinate system."""
import math
from pathlib import Path
import struct
import unittest

from Tools.qa import check_planet_shaders as corpus
from Tools.unreal import install_cliff_strata as cliffs


class CliffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.variants = {}
        for name, _, source, _, outputs in corpus.programs():
            if name in ("cliff", "cliff_strata"):
                cls.variants[name] = (source, outputs)
            if name == "cliff_strata":
                break

    def test_master_preserves_scans(self):
        original, pins = self.variants["cliff"]
        out, response = self.variants["cliff_strata"]
        self.assertEqual(pins, response)
        for name in ("TRockN", "TRockD", "TRockA", "TGrassD", "outcrop.slope"):
            self.assertGreater(out.count(name), 0)
            self.assertEqual(out.count(name), original.count(name))
        self.assertNotIn("WP - PlanetCenter", out)
        self.assertNotIn("Tone.Tile(Parameters.AbsoluteWorldPosition)", out)
        self.assertIn("WallHeight + localRise", out)
        self.assertIn("dot(Pm,GradeN) + GradeBias", out)
        self.assertEqual(out.count("{"), out.count("}"))
        with self.assertRaises(ValueError):
            cliffs.transform(out, 307200.)

    def test_eight_values_and_both_lenses(self):
        self.assertEqual([n for _, k, w in cliffs.PINS for n in range(k, k+w)], list(range(8)))
        root = Path(__file__).resolve().parents[2] / "Source/SpaceGame/Private"
        self.assertIn("Instances->SetNumCustomDataFloats(8)", (root/"PlanetActor.cpp").read_text())
        lens = (root/"SpaceAutoQA.cpp").read_text()
        self.assertIn("bRift ? LandableWorlds.FindRef(FSpaceSystem::Kharis).Get() : Planet.Get()", lens)
        self.assertNotIn("LandableWorlds.FindRef(FSpaceSystem::Home)", lens)
        self.assertEqual(lens.count('TEXT("cliff_survey")'), 10)

    def test_local_height_against_double_radius(self):
        def f32(x):
            return struct.unpack('f',struct.pack('f',x))[0]
        for radius in (640000.,379550.):
            xyz = [.4,.48,math.sqrt(1.-.4**2-.48**2)]
            anchor = [a*(radius+1112.581) for a in xyz]
            normal = [f32(f32(a)/math.hypot(*map(f32,anchor))) for a in anchor]
            for p in ((0.,0.,0.),(5.,-19.,3.2),(47.,17.,4.1),(-82.,-18.,51.)):
                rise = sum(map(lambda a,b: a*b,normal,p))
                expected = math.hypot(*(a+b for a,b in zip(anchor,p))) - radius
                offset = (math.hypot(*p)**2-rise**2)/(2*math.hypot(*anchor))
                self.assertLess(abs(f32(1112.581)+rise+offset-expected), .0005)


if __name__ == '__main__':
    unittest.main()
