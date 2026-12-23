"""Close surface texture scheduling contracts. No assets or editor needed."""
from hashlib import sha256
from pathlib import Path
import sys
import unittest
from unittest import mock

ROOT=Path(__file__).resolve().parents[2]
saved=sys.path[:]
try:
    sys.path[:0]=[str(ROOT/"Tools/unreal"),str(ROOT/"Tools/tests")]
    import install_sward_relief as relief
    from test_arden_noise import living_ground
finally:
    sys.path[:]=saved


class Relief(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.arden=living_ground()

    def test_only_two_supported_parents(self):
        self.assertEqual(set(relief.SOURCES.values()),{relief.close.STEP,relief.close.FOOT})
        for mode in (relief.close.RISE,relief.close.SOURCE,"wrong"):
            with self.assertRaises(ValueError):
                relief.transform(self.arden,mode)

    def test_source_and_bound_texture_chains(self):
        for name,source in relief.SOURCES.items():
            with self.subTest(name=name):
                before=relief.close.transform(self.arden,source)
                text=relief.transform(self.arden,name)
                self.assertEqual(text,relief.transform(self.arden,name))
                self.assertTrue(text.startswith(relief.flight.TAG+name[1:]+" from "+sha256(before.encode()).hexdigest()))
                self.assertIn("float underTrees = 0.;",text)
                self.assertIn("float wForest = 0.;",text)
                self.assertIn("float wGrass = 1.;",text)
                self.assertIn("hasActiveErosion",text)
                self.assertIn("READ_BED(sandstoneScan,TRockD,TRockN,TRockA",text)
                self.assertEqual(before.count("Texture2DSampleGrad("),text.count("Texture2DSampleGrad("))
                original=before[before.index("            float f = saturate(-error/"):before.index("    float3 Vector(")]
                self.assertIn(original,text)
                self.assertIn("shape.x==2. ? 9 : 7",text)
                self.assertIn("int launch=8",text)
                self.assertIn("for (int tap=launch;tap<16;tap+=2)",text)
                self.assertIn("float3(0.,e0,z0)",text)
                self.assertIn("float3(e8,e9,z9)",text)
                for j in range(1,10):
                    self.assertIn(f"c{j}=c{j-1}-run*stride;",text)
                    self.assertIn(f"z{j}=z{j-1}-stride;",text)

    def test_refuse_to_apply_to_stale_parent(self):
        graph=relief.flight.sg.graph
        with mock.patch.object(relief.flight.sg,"graph",return_value=(None,None,self.arden)), \
                mock.patch.object(relief.flight,"install") as deploy:
            with self.assertRaises(RuntimeError):
                relief.install(None)
            deploy.assert_not_called()
        self.assertIs(relief.flight.sg.graph,graph)

    def test_live_ground_keeps_both_scans_without_the_experimental_parent(self):
        src=(ROOT/'Source/SpaceGame/Private/PlanetActor.cpp').read_text()
        self.assertIn('M_PlanetGround_Arden_Sward41',src)
        self.assertIn('Scan->Relief.R > .01f',src)
        for parameter in ('BiomeSurfD','BiomeSurfN','BiomeSurfORM','ScanOptics',
                          'LooseD','LooseN','LooseORM','LooseOptics'):
            self.assertIn(f'SetTextureParameterValue(TEXT("{parameter}")',src)
        # Old profiling graphs are reproducible in Tools but must never
        # be loaded for a few frames by the runtime during an approach.
        for flag in ('ArdenFlight','ArdenBand','ArdenWalk'):
            self.assertNotIn(flag,src)
        self.assertNotRegex(src, r'M_PlanetGround_Arden_(?:Air|Field|Walk|Plateau|Sward[A-Za-z])')
        for key in relief.SOURCES:
            self.assertNotIn(key[1:],src)


if __name__=='__main__':
    unittest.main()
