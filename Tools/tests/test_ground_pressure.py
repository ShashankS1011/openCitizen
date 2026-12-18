"""Exercise the actual ground-cover HLSL at feet and thrust footprints."""

import ast
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class GroundPressure(unittest.TestCase):
    @unittest.skipUnless(shutil.which("clang++"), "uses clang vector types")
    def test_anchoring_radius_droop_and_opposing_jets(self):
        module = ast.parse((HERE.parent / "unreal/build_groundcover.py").read_text())
        snippet = next(ast.literal_eval(a.value) for a in module.body if isinstance(a, ast.Assign)
                       and getattr(a.targets[0], "id", None) == "PRESSURE_CODE")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            code = snippet.replace("float ", "double ").replace("float4(", "vec4(")
            (path / "pressure.inc").write_text(code)
            binary = path / "pressure"
            subprocess.run(["clang++", "-std=c++17", "-O2", "-I", tmp,
                            HERE / "ground_pressure.cpp", "-o", binary], check=True)
            subprocess.run([binary], check=True)


if __name__ == "__main__":
    unittest.main()
