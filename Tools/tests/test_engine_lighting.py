"""Compare the effective settings to the engine rather than a private preset."""
import tempfile
import unittest
from pathlib import Path

from Tools.qa.check_engine_lighting import GROUPS, REQUIRED, inspect, reference


class NativeLighting(unittest.TestCase):
    def setUp(self):
        self.tables = {g + "@3": {} for g in GROUPS}
        self.tables["ShadowQuality@3"]["r.Shadow.Virtual.SMRT.RayCountDirectional"] = 8
        self.tables["GlobalIlluminationQuality@3"]["r.Lumen.Reflections.Allow"] = 1
        self.sample = "[texels] #378 render=100.0%\n"
        self.sample += "".join(f"[lighting] #378 sg.{g}=3.00000 from=GameSetting\n" for g in GROUPS)
        for k in REQUIRED:
            val = 8 if k.endswith("RayCountDirectional") else 1
            self.sample += f"[lighting] #378 {k}={val}.00000 from=Scalability\n"

    def test_engine_comment_and_sections(self):
        data = "; quality\n[ShadowQuality@3]\nr.Shadow.RadiusThreshold = 0.01 ; inline\n"
        data += "r.Shadow.Virtual.ResolutionLodBiasDirectional=-1.5\n[Other]\ncomment=nonNumeric\n"
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "BaseScalability.ini"
            base.write_text(data)
            table = reference(base)["ShadowQuality@3"]
            self.assertEqual(table["r.Shadow.RadiusThreshold"], .01)
            self.assertEqual(table["r.Shadow.Virtual.ResolutionLodBiasDirectional"], -1.5)

    def test_matching_sample(self):
        self.assertEqual(inspect(self.sample, self.tables)["errors"], [])

    def test_overrides_identical_values_and_omissions_are_visible(self):
        def messages(sample):
            return " ".join(inspect(sample, self.tables)["errors"])
        self.assertIn("Code", messages(self.sample.replace("from=Scalability","from=Code",1)))
        self.assertIn("expected 8", messages(self.sample.replace("8.00000","4.00000")))
        self.assertIn("ShadowQuality level", messages(self.sample.replace("ShadowQuality=3.", "ShadowQuality=1.")))
        self.assertIn("absent", messages(self.sample+"[texels] #379 render=100.0%"))
        self.assertIn("missing", messages(self.sample.replace(REQUIRED[0], "obsolete")))
        self.assertIn("No [lighting]", messages(""))

if __name__ == "__main__":
    unittest.main()

