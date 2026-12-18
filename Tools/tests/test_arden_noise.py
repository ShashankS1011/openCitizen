"""Arden page source and numerical contracts, independent of any editor or GPU."""
import ast
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
UE = ROOT / "Tools/unreal"
PRIVATE = ROOT / "Tools/qa/ground_reference"
saved_path = sys.path[:]
try:
    sys.path.insert(0, str(UE))
    import install_arden_noise as page
finally:
    sys.path[:] = saved_path


def universal_ground():
    """Expand the live custom node without executing build_content's Unreal operations."""
    source = (UE / "build_content.py").read_text()
    env = {"PROJECT": str(ROOT)}
    constants = {"GRASS_TARGET", "CANOPY_COLOR", "CANOPY_START_M", "TREE_FADE_START_M", "TREE_FADE_END_M",
                 "GROUND", "TILE_CM", "GROUND_CODE", "TONE_STRUCT_HLSL", "PROJECTED_SURFACE_HLSL"}
    functions = {"vec", "fill", "foundation_layers", "calibrated_ground_code"}
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            name = getattr(node.targets[0], "id", None)
            if name in constants:
                env[name] = eval(compile(ast.Expression(node.value), "ground", "eval"), env)
        elif isinstance(node, ast.FunctionDef) and node.name in functions:
            exec(compile(ast.Module(body=[node], type_ignores=[]), "ground", "exec"), env)
    if (ROOT / "SourceAssets/generated/ground_foundation/manifest.json").is_file():
        code = env["calibrated_ground_code"]()
    else:
        # Source-only checkout. Calibration changes physical constants, not the hash slots.
        code = env["GROUND_CODE"]
    return env["fill"](code)


def living_ground():
    return page.sg.specialize(universal_ground())


class NoisePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = living_ground()
        cls.pair = page.compile_pair(cls.base)

    def test_correspondence(self):
        header = (PRIVATE / "GroundNoisePage.h").read_text()
        table = header.split("constexpr Field fields[] = {", 1)[1].split("};", 1)[0]
        pairs = re.findall(r"\{\s*(\d+),\s*(\d+)(?=\}|,)", table)
        n = int(re.search(r"\bBroad\s*=\s*(\d+)", header)[1])
        self.assertEqual(n, 22)
        self.assertEqual(tuple(tuple(map(int, item)) for item in pairs[:n]), page.FIELDS)
        self.assertEqual(len(set(page.FIELDS)), n)
        direct, cached = self.pair[page.DIRECT], self.pair[page.PAGED]
        self.assertEqual(cached.count("PageAt("), 25)
        self.assertEqual(direct.count("DirectAt("), 25)
        self.assertNotIn("TGroundNoise", direct)
        self.assertNotIn("TGroundNoiseSampler", cached)
        self.assertNotIn("DirectAt(", cached)
        self.assertIn("TGroundNoise.GetDimensions", cached)
        self.assertIn("h.z >> 12u", cached)
        self.assertIn("precise float4", direct)
        self.assertEqual(cached.count("page.Load("), 3)
        for i in range(n):
            self.assertIn(f"PageAt(TGroundNoise,{i}u,", cached)
        for source in (direct, cached):
            self.assertEqual(source.count("Texture2DSample"), self.base.count("Texture2DSample"))
            self.assertEqual(source.count("AtGrad("), self.base.count("AtGrad("))
            self.assertEqual(source.count("Tone.Grass("), self.base.count("Tone.Grass("))
        self.assertEqual(self.pair, page.compile_pair(self.base))

    def test_refuses_unknown_transform_and_domain_drift(self):
        for old, new in (("fmod(WP.rgb,", "fmod(Up.rgb,"), ("3200.0;", "3300.0;"),
                         ("-trailW * 0.7", "-trailW * 0.9"), ("Tone.Field(P,", "Tone.Field(P + 1.,"),
                         ("33.33);", "33.31);"), ("34000.0, 18.0", "34000.0, 23.0")):
            with self.subTest(needle=old):
                self.assertIn(old, self.base)
                with self.assertRaises(ValueError):
                    page.compile_pair(self.base.replace(old, new))
        with self.assertRaises(ValueError):
            page.compile_pair(self.pair[page.PAGED])

    def test_page_and_mixed_origin_seams(self):
        compiler = shutil.which("clang++") or shutil.which("g++")
        if not compiler:
            self.skipTest("A C++20 compiler is needed")
        with tempfile.TemporaryDirectory() as tmp:
            test = Path(tmp) / "check"
            subprocess.run([compiler, "-std=c++20", "-O2", "-ffp-contract=off",
                            "-I", PRIVATE, "-I", ROOT / "Source/PlanetCore/Public",
                            ROOT / "Tools/qa/probe_arden_noise.cpp", PRIVATE / "GroundNoisePage.cpp",
                            "-o", test], check=True)
            report = subprocess.run([test], check=True, capture_output=True, text=True).stdout
            self.assertIn("comparisons=633600 corner_errors=0", report)


if __name__ == "__main__":
    unittest.main()
