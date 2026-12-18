"""Run the wave function used by both water passes on a CPU test grid."""

import ast
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


HERE = Path(__file__).resolve().parent


class SurfaceSwell(unittest.TestCase):
    @unittest.skipUnless(shutil.which("clang++"), "requires clang vector types")
    def test_ocean_height_and_derivatives(self):
        tree = ast.parse((HERE.parent/"unreal/build_content.py").read_text())
        source = next(ast.literal_eval(a.value) for a in tree.body if isinstance(a, ast.Assign)
                      and getattr(a.targets[0], "id", "") == "SWELL_CODE")
        # Clang vectors accept scalar broadcasts but need initializer lists
        # instead of HLSL's vector constructors. Double for finite differences.
        code = source.replace("[branch]", "").replace("float ", "double ")
        code = code.replace("float3(", "vec(").replace("float4(", "vec4(")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path/"swell.inc").write_text(code)
            exe = path/"surface"
            subprocess.run(["clang++", "-std=c++17", "-O2", "-I", tmp,
                            HERE/"surface_swell.cpp", "-o", exe], check=True)
            subprocess.run([exe], check=True)


if __name__ == "__main__":
    unittest.main()
