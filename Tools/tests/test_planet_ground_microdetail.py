#!/usr/bin/env python3
"""Offline shader & content-builder regression tests for M_PlanetGround close-range micro-detail.

`Tools/tests/test_planet_ground_microdetail.py`

Exercises the actual shader expansion, physical ground scans, sampler limits
and editor entry points without Unreal or Blender.
"""

from __future__ import annotations

import ast
import os
import py_compile
import re
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
BUILD_CONTENT_PATH = REPO_ROOT / "Tools" / "unreal" / "build_content.py"
FOUNDATION_DIR = REPO_ROOT / "SourceAssets/generated/ground_foundation"


def _strip_hlsl_comments(code: str) -> str:
    code = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
    code = re.sub(r"//[^\n]*", "", code)
    return code


def _extract_ground_constants() -> dict[str, object]:
    """Extract GROUND, TONE_STRUCT_HLSL, TONE_HLSL, GROUND_CODE, and constants via AST (no `unreal`)."""
    source = BUILD_CONTENT_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(BUILD_CONTENT_PATH))
    wanted = {
        "TILE_CM",
        "TREE_FADE_START_M",
        "TREE_FADE_END_M",
        "CANOPY_START_M",
        "GRASS_TARGET",
        "CANOPY_COLOR",
        "GROUND",
        "TONE_STRUCT_HLSL",
        "TONE_HLSL",
        "PROJECTED_SURFACE_HLSL",
        "GROUND_CODE",
    }
    env: dict[str, object] = {"PROJECT": str(REPO_ROOT)}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in wanted:
                env[name] = eval(compile(ast.Expression(node.value), str(BUILD_CONTENT_PATH), "eval"), {}, env)
        if isinstance(node, ast.FunctionDef) and node.name in ("vec", "fill", "foundation_layers", "calibrated_ground_code"):
            script = ast.Module(body=[node], type_ignores=[])
            exec(compile(script, str(BUILD_CONTENT_PATH), "exec"), env)
    return env


class TestPlanetGroundMicrodetail(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = BUILD_CONTENT_PATH.read_text(encoding="utf-8")
        cls.env = _extract_ground_constants()
        cls.ground_code = str(cls.env["GROUND_CODE"])
        cls.expanded_hlsl = cls.env["fill"](cls.env["calibrated_ground_code"]())

    def test_01_py_compile_build_content(self) -> None:
        compiled = py_compile.compile(str(BUILD_CONTENT_PATH), doraise=True)
        self.assertTrue(compiled)

    def test_02_ground_sources_registered(self) -> None:
        layers = self.env["foundation_layers"]()
        self.assertEqual(set(layers), {"Grass","Forest","Rock","Dry","Bare","Sand","Snow"})
        for layer, props in layers.items():
            self.assertEqual(set(props["files"]), {"D","N","A"})
            for channel, filename in props["files"].items():
                with self.subTest(layer=layer, channel=channel):
                    self.assertEqual(filename, f"T_{layer}_{channel}.png")
                    with (FOUNDATION_DIR / filename).open("rb") as file:
                        header = file.read(26)
                    self.assertEqual(header[:8], b"\x89PNG\r\n\x1a\n")
                    self.assertEqual([int.from_bytes(header[i:i+4], "big") for i in (16,20)], [4096,4096])
                    self.assertEqual(header[24], 8)
                    self.assertEqual(header[25], 6 if channel == "A" else 2)
            self.assertGreater(min(props["normal_agreement"]), .18)
            self.assertTrue(0 < props["datum"] < 1)
            self.assertIn(f"{props['scale_per_m']*props['width_m']:.8f}", self.expanded_hlsl)

    def test_03_hlsl_balance_zero_unresolved_tokens_and_metal_sampler_cap(self) -> None:
        stripped = _strip_hlsl_comments(self.expanded_hlsl)
        pairs = {"{": "}", "(": ")", "[": "]"}
        closing = {v: k for k, v in pairs.items()}
        stack: list[str] = []
        for idx, ch in enumerate(stripped):
            if ch in pairs:
                stack.append(ch)
            elif ch in closing:
                self.assertTrue(stack, f"Unmatched closing {ch!r} at char {idx}")
                top = stack.pop()
                self.assertEqual(
                    top,
                    closing[ch],
                    f"Mismatched delimiter {top!r} closed by {ch!r} near char {idx}",
                )
        self.assertEqual(stack, [], f"Unclosed delimiters remaining in GROUND_CODE: {stack}")

        # Zero unresolved macro placeholders
        for token in (
            "GRASS_M",
            "FOREST_M",
            "ROCK_M",
            "SAND_M",
            "SNOW_M",
            "DRY_M",
            "BARE_M",
            "GRASS_UNIT",
            "DRY_UNIT",
            "BARE_GAIN",
            "TILE_CM",
            "TREE_FADE_START",
            "CANOPY_START",
        ):
            self.assertNotIn(token, stripped, f"Unresolved placeholder {token} in expanded GROUND_CODE")

        # Strict Metal 16-sampler hardware compliance: all tiling maps share TGrassDSampler
        samplers = sorted(set(re.findall(r"\b\w+Sampler\b", stripped)))
        self.assertLessEqual(len(samplers), 16, f"Exceeded Metal 16-sampler limit: {samplers}")
        self.assertEqual(
            samplers,
            ["TDetailSampler", "TGrassDSampler"],
            f"New ARM textures must share TGrassDSampler with 0 extra samplers; got {samplers}",
        )

        # Every newly wired ARM texture is actively sampled in GROUND_CODE
        for arm_tex in ("TGrassA", "TForestA", "TBareA", "TRockA"):
            self.assertIn(arm_tex, stripped, f"Expected {arm_tex} to be sampled in GROUND_CODE")

    def test_04_registered_layers_and_kharis(self) -> None:
        stripped = _strip_hlsl_comments(self.ground_code)
        self.assertNotIn("_PROFILE", self.expanded_hlsl)
        for layer in self.env["foundation_layers"]():
            pins = f"T{layer}D,T{layer}N,T{layer}A,{layer.upper()}_PROFILE"
            self.assertIn(pins, stripped)
        self.assertIn("GetPositionPrimitiveSpace(Parameters)", stripped)
        self.assertIn("float2 UVY = patchM.xz", stripped)
        self.assertNotIn("float3(UV0, UV1.x)", stripped)
        # These arguments are all float3 and a transposition compiles.
        # On an XY plane an accidental U axis as scale gives a zero depth.
        self.assertIn("float3 scale, float3 u, float3 v, float3 eye,", stripped)
        self.assertIn("foot.Trace(A,Fil,mapping,dx,dy,shape,u,v,eye,sun,n,", stripped)
        self.assertNotIn("foot.Trace(A,Fil,mapping,dx,dy,u,v,shape,", stripped)
        for channel in ("D","B","A"):
            self.assertIn(f"Texture2DSampleGrad({channel},Fil,foot.uv,foot.dxUV,foot.dyUV)", stripped)
        self.assertIn("float3(armh.rg,armh.a-shape.z)", stripped)
        self.assertIn("AO *= lerp(1.,openSky", stripped)
        self.assertIn("Rough = lerp(Rough,roughBed", stripped)
        self.assertIn("TRI_NORMAL_M(TForestN,12.,middle)", stripped)
        self.assertIn("TRI_COLOR_M(TForestD, 12.0)", stripped)
        self.assertIn("TRI_NORMAL_M(TGrassN,6.,middle)", stripped)
        self.assertIn("TRI_COLOR_M(TGrassD, 6.0)", stripped)

        # 5. Kharis Desert close-range pass (0..65 m): nSand relax 0.72 -> 0.35, sandMicroWeight 0.20 -> 0.55, flat apron grit
        self.assertIn("smoothstep(2200.0, 6500.0, Dist)", stripped)
        self.assertIn("lerp(0.72, 0.35, desertSandNearRelax)", stripped)
        self.assertIn("lerp(0.20, 0.55, desertNearFade)", stripped)
        self.assertIn("smoothstep(0.012, 0.025, slopeVal)", stripped)
        self.assertIn("TRI_COLOR_M(TBareD, 0.75)", stripped)
        self.assertIn("TRI_COLOR(TBareD, 3.5)", stripped)
        self.assertIn("TRI_COLOR_M(TBareA, 0.75)", stripped)
        self.assertIn("TRI_NORMAL_M(TBareN, 0.75, crustFineN)", stripped)
        self.assertIn("TRI_NORMAL(TBareN, 3.5, crustMidN)", stripped)

    def test_05_only_ground_cli_and_env_short_circuit_and_sentinels(self) -> None:
        """Verify --only-ground and SPACEGAME_ONLY_GROUND=1 invoke ONLY build_ground() and log [script] done."""
        # Compile module body without executing the top-level `try: main() ...` runner.
        tree = ast.parse(self.source, filename=str(BUILD_CONTENT_PATH))
        body_without_runner = [n for n in tree.body if not isinstance(n, ast.Try)]
        mod_ast = ast.Module(body=body_without_runner, type_ignores=[])
        code_obj = compile(mod_ast, str(BUILD_CONTENT_PATH), "exec")

        logged: list[str] = []
        fake_unreal = types.ModuleType("unreal")
        fake_unreal.Paths = types.SimpleNamespace(
            project_dir=lambda: str(REPO_ROOT),
            convert_relative_path_to_full=lambda p: str(p),
        )
        fake_unreal.EditorAssetLibrary = object()
        fake_unreal.MaterialEditingLibrary = object()
        fake_unreal.AssetToolsHelpers = types.SimpleNamespace(get_asset_tools=lambda: object())
        fake_unreal.log = lambda msg: logged.append(str(msg))
        fake_unreal.log_error = lambda msg: logged.append("ERR:" + str(msg))

        ns: dict[str, object] = {"__name__": "build_content_test_sandbox"}
        with mock.patch.dict("sys.modules", {"unreal": fake_unreal}):
            exec(code_obj, ns)

        calls: list[str] = []
        ns["build_ground"] = lambda: calls.append("build_ground")
        ns["build_sea"] = lambda: calls.append("build_sea")
        ns["build_clouds"] = lambda: calls.append("build_clouds")
        ns["build_cliffs"] = lambda: calls.append("build_cliffs")

        # Case A: CLI flag --only-ground
        calls.clear()
        logged.clear()
        with mock.patch("sys.argv", ["build_content.py", "--only-ground"]), mock.patch.dict(
            os.environ, {"SPACEGAME_ONLY_GROUND": "", "SPACEGAME_CONTENT_ONLY": ""}, clear=False
        ):
            ns["main"]()
        self.assertEqual(calls, ["build_ground"])
        self.assertIn("[content] done", logged)
        self.assertIn("[script] done", logged)

        # Case B: Env var SPACEGAME_ONLY_GROUND=1
        calls.clear()
        logged.clear()
        with mock.patch("sys.argv", ["build_content.py"]), mock.patch.dict(
            os.environ, {"SPACEGAME_ONLY_GROUND": "1", "SPACEGAME_CONTENT_ONLY": ""}, clear=False
        ):
            ns["main"]()
        self.assertEqual(calls, ["build_ground"])
        self.assertIn("[content] done", logged)
        self.assertIn("[script] done", logged)

        # Case C: Legacy env var SPACEGAME_CONTENT_ONLY=ground
        calls.clear()
        logged.clear()
        with mock.patch("sys.argv", ["build_content.py"]), mock.patch.dict(
            os.environ, {"SPACEGAME_ONLY_GROUND": "", "SPACEGAME_CONTENT_ONLY": "ground"}, clear=False
        ):
            ns["main"]()
        self.assertEqual(calls, ["build_ground"])
        self.assertIn("[content] done", logged)
        self.assertIn("[script] done", logged)


if __name__ == "__main__":
    unittest.main()
