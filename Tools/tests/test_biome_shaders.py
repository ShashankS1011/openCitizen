"""A climate can prune dead branches but may not change any surface bindings."""
from hashlib import sha256
from pathlib import Path
import re
import unittest

from Tools.tests.test_arden_noise import universal_ground
from Tools.unreal import install_biome_shaders as shaders


class TestClimate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = universal_ground()
        cls.islands = shaders.islands.TAG+sha256(cls.original.encode()).hexdigest()+"\n"+shaders.islands.transform(cls.original)

    def test_every_token_except_climate_is_identical(self):
        for name in shaders.PROFILES:
            with self.subTest(name=name):
                master = self.islands if name=="Islands" else self.original
                climate = shaders.literals(name)
                result = shaders.transform(master,name)
                head, body = result.split("\n",1)
                self.assertEqual(head, shaders.TAG+name+" "+sha256(master.encode()).hexdigest())
                # Compare the substitutions independently on every original
                # line, including macro arguments, texel reads and comments.
                lines = master.splitlines(keepends=True)
                expected = []
                for line in lines:
                    code, divider, comment = line.partition("//")
                    for key, value in climate.items():
                        code = re.sub(r"\b"+key+r"\b",f"({value}.0)",code)
                    expected.append(code+divider+comment)
                self.assertEqual(body, "".join(expected))
                for pin in ("TBareD","TSandD","TDetail","TErosion","TScanOptics","TBiomeSurfN",
                            "TBiomeSurfORM","TLooseOptics","ParallaxAmount","Tier2DebugMask"):
                    self.assertGreater(master.count(pin),0)
                    self.assertEqual(body.count(pin),master.count(pin))

    def test_runtime_rejects_invalid_tuple(self):
        actor = (Path(__file__).resolve().parents[2]/"Source/SpaceGame/Private/PlanetActor.cpp").read_text()
        profiles = re.findall(r'\{EPlanetArchetype::(\w+),\s+(\d+)\.f,\s+(true|false),\s+(true|false),\s+TEXT\("(\w+)"\)\}',actor)
        self.assertEqual(len(profiles),len(shaders.PROFILES)-1)
        for family,mode,bare,dry,name in profiles:
            self.assertEqual(family,name)
            self.assertEqual(shaders.PROFILES[name],(int(mode),int(bare=="true"),dry=="true",shaders.ground.UNIVERSAL))
        self.assertEqual(shaders.PROFILES["Islands"][:3],shaders.PROFILES["Ocean"][:3])
        for check in ("Profile.Kind != InVisual.Archetype","Profile.Mode != InVisual.BiomeMode",
                      "Profile.bBareGround != bBare","Profile.bDry && InVisual.WetShoreStrength != 0.f",
                      "Stream->bIslandCanopy ? TEXT(\"Islands\")"):
            self.assertIn(check,actor)

    def test_no_repeat_or_swapped_parent(self):
        target = shaders.transform(self.original, "Desert")
        for master,name in [(target,"Desert"),(self.islands,"Ocean"),(self.original,"Islands"),
                            (self.original,"Arden"),(self.original.replace("float erg =","float old ="),"Desert")]:
            with self.assertRaises(ValueError):
                shaders.transform(master,name)
