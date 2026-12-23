#!/usr/bin/env python3
"""Offline Quality Gate: Eye-Level Architectural/Interior Texel Density & Tactile Micro-Detail.

`Tools/tests/test_eye_level_texel_density.py`

Pure-Python verification (< 0.1 s, zero UE runtime dependency) ensuring architectural,
street, landing-pad, and interior 2K PBR surfaces stay crisp next to 1.78 m MetaHumans:
  1. All 2K architectural, metal, and interior recipes in `Tools/unreal/tiered_materials.py`
     enforce `PhysicalSizeM <= 3.0 m` (`>= 680 px/m`), and `MI_PBR_PadTarmac` enforces
     `AsphaltTile >= 14.0` (`>= 896 px/m`, target `16.0 = 1024 px/m` on 32 m pads).
  2. `M_SpaceGame_TieredMaster` wires `MaterialExpressionPixelDepth` -> `CamDistCm` into
     BOTH `node_sm6` and `node_sm5` (100% LWC-safe, 0 extra samplers, pixel-shader safe with
     `MP_WORLD_POSITION_OFFSET` unbound), gates 12.5 m macro cross-blend via
     `smoothstep(7.0, 26.0, camDistM)` (zero eye-level blurry smear in 0-7 m), and applies
     dynamic-branched close-range `microFade` normal/roughness/AO breakup (`microMult = 3.6`,
     ~3,700 px/m grain) in both SM6 (triplanar + UV) and Metal SM5 (<= 3 texture objects /
     <= 8 samplers total).
  3. `Tools/unreal/location_materials.py` eliminates all `0.25` 4x UV stretch on non-glass
     architectural MIs (`UVScale >= 0.85`), while keeping multi-story curtain glass at `0.125`.
  4. `Tools/unreal/build_sc_ship_materials.py` 4K starship hull recipes remain untouched.

Usage:
    python3 Tools/tests/test_eye_level_texel_density.py -v
"""

from __future__ import annotations

import ast
import importlib.util
import json
import re
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
TIERED_MATERIALS_PY = REPO_ROOT / "Tools" / "unreal" / "tiered_materials.py"
LOCATION_MATERIALS_PY = REPO_ROOT / "Tools" / "unreal" / "location_materials.py"
SC_SHIP_MATERIALS_PY = REPO_ROOT / "Tools" / "unreal" / "build_sc_ship_materials.py"


def _load_module(path: Path, mod_name: str) -> Any:
    spec = importlib.util.spec_from_file_location(mod_name, path)
    assert spec is not None and spec.loader is not None, f"Could not load module spec: {path}"
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _strip_hlsl_comments_and_strings(src: str) -> str:
    no_block = re.sub(r"/\*.*?\*/", "", src, flags=re.DOTALL)
    no_line = re.sub(r"//[^\n]*", "", no_block)
    return re.sub(r'"(?:\\.|[^"\\])*"', '""', no_line)


def _assert_balanced_hlsl(tc: unittest.TestCase, label: str, hlsl: str) -> None:
    cleaned = _strip_hlsl_comments_and_strings(hlsl)
    for open_ch, close_ch in (("{", "}"), ("(", ")"), ("[", "]")):
        tc.assertEqual(
            cleaned.count(open_ch),
            cleaned.count(close_ch),
            f"{label}: unbalanced '{open_ch}' ({cleaned.count(open_ch)}) vs '{close_ch}' ({cleaned.count(close_ch)})",
        )
    tc.assertIn("return baseCol;", cleaned, f"{label}: missing 'return baseCol;'")


def _extract_sampled_textures(hlsl: str) -> set[str]:
    cleaned = _strip_hlsl_comments_and_strings(hlsl)
    return set(re.findall(r"\bTexture2DSample(?:Grad|Level)?\s*\(\s*([A-Za-z_]\w*)\s*,", cleaned))


class TestEyeLevelTexelDensity(unittest.TestCase):
    """Regression gates for eye-level texel density, close-range micro-detail & UV scale."""

    tiered_mod: Any
    tiered_src: str
    location_mod: Any
    location_src: str
    ship_src: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.tiered_src = TIERED_MATERIALS_PY.read_text(encoding="utf-8")
        cls.tiered_mod = _load_module(TIERED_MATERIALS_PY, "_sg_tiered_materials_audit")
        cls.location_src = LOCATION_MATERIALS_PY.read_text(encoding="utf-8")
        cls.location_mod = _load_module(LOCATION_MATERIALS_PY, "_sg_location_materials_audit")
        cls.ship_src = SC_SHIP_MATERIALS_PY.read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 1. Strict >= 1,024 px/m Floor Across ALL 2K PBR, Manifest & Pad MIs
    # ------------------------------------------------------------------
    def test_01_2k_architectural_and_interior_physical_sizes_and_texel_density(self) -> None:
        max_phys_m = 2.0
        min_px_per_m = 1024.0

        # Source PBR manifest (all 15 scanned 2K materials must be <= 2.0 m -> >= 1,024 px/m)
        manifest = json.loads((REPO_ROOT / "SourceAssets" / "pbr_library" / "manifest.json").read_text(encoding="utf-8"))
        for mat_id, spec in manifest["materials"].items():
            phys_m = float(spec["physical_size_m"])
            px_per_m = 2048.0 / phys_m
            self.assertLessEqual(
                phys_m,
                max_phys_m,
                f"manifest.json[{mat_id}].physical_size_m={phys_m} exceeds {max_phys_m} m (< 1,024 px/m)",
            )
            self.assertGreaterEqual(px_per_m, min_px_per_m)

        # Culture overrides (CivicTitanium, MilitaryArmor)
        for culture, overrides in self.tiered_mod.CULTURE_SCALAR_OVERRIDES.items():
            phys_m = float(overrides["PhysicalSizeM"])
            px_per_m = 2048.0 / phys_m
            self.assertLessEqual(
                phys_m,
                max_phys_m,
                f"CULTURE_SCALAR_OVERRIDES[{culture}].PhysicalSizeM={phys_m} exceeds {max_phys_m} m",
            )
            self.assertGreaterEqual(px_per_m, min_px_per_m)

        # Forged Gunmetal spec
        fg_phys = float(self.tiered_mod.FORGED_GUNMETAL_SPEC["physical_size_m"])
        self.assertLessEqual(fg_phys, max_phys_m, f"FORGED_GUNMETAL_SPEC physical_size_m={fg_phys} > {max_phys_m}")
        self.assertGreaterEqual(2048.0 / fg_phys, min_px_per_m)

        # Specialized architectural recipes
        spec_by_name = {r["name"]: r for r in self.tiered_mod.SPECIALIZED_PBR_RECIPES}
        for name, rec in spec_by_name.items():
            if "physical_size_m" in rec:
                phys_m = float(rec["physical_size_m"])
                self.assertLessEqual(
                    phys_m,
                    max_phys_m,
                    f"SPECIALIZED_PBR_RECIPES[{name}].physical_size_m={phys_m} > {max_phys_m}",
                )
                self.assertGreaterEqual(2048.0 / phys_m, min_px_per_m)
        for expected_name in (
            "MI_PBR_DarkSlateMetal",
            "MI_PBR_IndustrialAmber",
            "MI_PBR_CopperBrass",
            "MI_PBR_SolarCell",
        ):
            self.assertIn(expected_name, spec_by_name)
            self.assertLessEqual(float(spec_by_name[expected_name]["physical_size_m"]), max_phys_m)

        # Ship interior recipes (all 5 calm Star-Citizen interior MIs)
        self.assertGreaterEqual(len(self.tiered_mod.SC_SHIP_INTERIOR_RECIPES), 5)
        for rec in self.tiered_mod.SC_SHIP_INTERIOR_RECIPES:
            phys_m = float(rec["physical_size_m"])
            self.assertLessEqual(
                phys_m,
                max_phys_m,
                f"SC_SHIP_INTERIOR_RECIPES[{rec['name']}].physical_size_m={phys_m} > {max_phys_m}",
            )
            self.assertGreaterEqual(2048.0 / phys_m, min_px_per_m)

        # Check inline `aerospace_panel` default in import_pbr_library & build_all_instances override
        m_ap = re.search(
            r'"id":\s*"aerospace_panel",\s*"physical_size_m":\s*([0-9.]+)',
            self.tiered_src,
        )
        self.assertIsNotNone(m_ap, "aerospace_panel physical_size_m spec not found in import_pbr_library")
        ap_phys = float(m_ap.group(1))
        self.assertLessEqual(ap_phys, max_phys_m, f"aerospace_panel physical_size_m={ap_phys} > {max_phys_m}")
        self.assertGreaterEqual(2048.0 / ap_phys, min_px_per_m)

        m_bt = re.search(
            r'if mat_id in \("brushed_titanium", "aerospace_panel"\).*?phys_m\s*=\s*([0-9.]+)',
            self.tiered_src,
            flags=re.DOTALL,
        )
        self.assertIsNotNone(m_bt, "brushed_titanium/aerospace_panel phys_m override not found in build_all_instances")
        bt_phys = float(m_bt.group(1))
        self.assertLessEqual(bt_phys, max_phys_m, f"build_all_instances brushed_titanium phys_m={bt_phys} > {max_phys_m}")

        # MI_PBR_PadTarmac AsphaltTile >= 16.0 (2.0 m/tile = 1,024 px/m on 32 m pad)
        m_pad_mi = re.search(
            r'"MI_PBR_PadTarmac",\s*pad_master,\s*scalars=\{"AsphaltTile":\s*([0-9.]+)',
            self.tiered_src,
            flags=re.DOTALL,
        )
        self.assertIsNotNone(m_pad_mi, "MI_PBR_PadTarmac AsphaltTile override not found")
        self.assertGreaterEqual(float(m_pad_mi.group(1)), 16.0)

        m_pad_master = re.search(r'_scalar_param\(mat,\s*"AsphaltTile",\s*([0-9.]+)', self.tiered_src)
        self.assertIsNotNone(m_pad_master, "build_pad_surface_master AsphaltTile default not found")
        self.assertGreaterEqual(float(m_pad_master.group(1)), 16.0)

        # Planet ground layers in Tools/unreal/build_content.py (all 2K layers <= 2.0 m -> >= 1,024 px/m)
        bc_src = (REPO_ROOT / "Tools" / "unreal" / "build_content.py").read_text(encoding="utf-8")
        gm = re.search(r"GROUND\s*=\s*\{(.*?)\n\}", bc_src, flags=re.DOTALL)
        self.assertIsNotNone(gm, "GROUND dict not found in build_content.py")
        ground_repeats = re.findall(r'"([A-Za-z]+)":\s*\("[^"]+",\s*([0-9.]+),', gm.group(1))
        self.assertGreaterEqual(len(ground_repeats), 7)
        for layer, rep_str in ground_repeats:
            rep_m = float(rep_str)
            self.assertLessEqual(rep_m, 2.0, f"M_PlanetGround layer {layer} repeat={rep_m} m (> 2.0 m -> < 1,024 px/m)")

    # ------------------------------------------------------------------
    # 2. TIERED_MASTER_HLSL (SM6) PixelDepth Wiring, Macro Gate & Micro Detail
    # ------------------------------------------------------------------
    def test_02_tiered_master_sm6_macro_gate_and_micro_detail_hlsl(self) -> None:
        hlsl = self.tiered_mod.TIERED_MASTER_HLSL
        _assert_balanced_hlsl(self, "TIERED_MASTER_HLSL", hlsl)

        # Verify PixelDepth -> CamDistCm wired into BOTH node_sm6 and node_sm5
        tree = ast.parse(self.tiered_src)
        build_fn = next(
            (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "build_tiered_master"),
            None,
        )
        self.assertIsNotNone(build_fn, "build_tiered_master function not found")
        fn_src = ast.get_source_segment(self.tiered_src, build_fn) or ""

        self.assertIn("MaterialExpressionPixelDepth", fn_src, "build_tiered_master must create MaterialExpressionPixelDepth")
        cam_dist_wirings = re.findall(r'\("CamDistCm",\s*cam_dist,\s*""\)', fn_src)
        self.assertEqual(
            len(cam_dist_wirings),
            2,
            f"Expected CamDistCm wired into BOTH node_sm6 and node_sm5 (found {len(cam_dist_wirings)})",
        )
        # PixelDepth is Pixel-Shader-only in UE 5.8 -> MP_WORLD_POSITION_OFFSET must NOT be connected to node_sm6!
        self.assertNotIn(
            "MP_WORLD_POSITION_OFFSET",
            fn_src,
            "MP_WORLD_POSITION_OFFSET must not be bound when PixelDepth feeds node_sm6 (PS-only node in UE 5.8)",
        )

        # Verify LWC-safe distance calculation + 7-26 m macro fade gate
        self.assertIn("float camDistM = max(CamDistCm, 0.0) * 0.01;", hlsl)
        self.assertIn("float macroDistFade = smoothstep(7.0, 26.0, camDistM);", hlsl)
        self.assertIn("macroMix *= macroDistFade;", hlsl)
        self.assertIn("norMacroMix *= macroDistFade;", hlsl)

        # Verify eye-level micro-detail layer (0-14 m, 0 extra samplers, both triplanar + UV branches)
        self.assertIn("float microFade = (1.0 - smoothstep(4.0, 14.0, camDistM)) * lerp(1.0, 0.35, largePanel);", hlsl)
        self.assertGreaterEqual(
            hlsl.count("if (microFade > 0.01)"),
            2,
            "Both triplanar and UV branches must include dynamic-branched `if (microFade > 0.01)` micro-detail",
        )
        # Preserve frequency and the calibrated contrast in both projection
        # paths. The old .42 normal gain predates the material_spec parity pass.
        def check_micro(code: str) -> None:
            tri, flat = code.split("    colTex   = Texture2DSample(TCol, TColSampler, uvFlat)")
            for branch in (tri, flat):
                self.assertIn("float microMult = 3.6;", branch)
                self.assertIn("norMicro.xy * (0.14 * microFade)", branch)
                self.assertIn("(roughMicro - 0.5) * (0.14 * microFade)", branch)
                self.assertIn("lerp(0.92, 1.04, aoMicro), 0.25 * microFade", branch)
                self.assertIn("Texture2DSampleGrad(TNor", branch)
                self.assertIn("Texture2DSampleGrad(TRough", branch)
                self.assertIn("Texture2DSampleGrad(TAO", branch)

        check_micro(hlsl)
        self.assertIn("Texture2DSampleGrad(", hlsl, "Dynamic-branched micro/macro samples should use Texture2DSampleGrad")

        # Zero extra texture samplers: strictly the 6 existing SM6 texture objects
        sampled = _extract_sampled_textures(hlsl)
        self.assertEqual(
            sampled,
            {"TCol", "TNor", "TRough", "TAO", "TMetal", "TDisp"},
            f"SM6 shader introduced unexpected extra texture objects: {sorted(sampled)}",
        )
        # The optional refresh reorients the triplanar micro-normal and
        # substitutes a single packed texture for clothing only.
        detail = _load_module(TIERED_MATERIALS_PY.with_name("shared_pbr_detail.py"), "_sg_pbr_detail_audit")
        refreshed = detail.high_shader(hlsl)
        check_micro(refreshed)
        self.assertIn("faceRise += (.14*microFade)*SG.ProjectRise(dnx,dny,dnz,triW)", refreshed)
        self.assertEqual(_extract_sampled_textures(refreshed), sampled | {"TPacked"})

    # ------------------------------------------------------------------
    # 3. TIERED_MASTER_SM5_HLSL (Low/Med Metal SM5) Micro-Detail & <= 8 Samplers
    # ------------------------------------------------------------------
    def test_03_tiered_master_sm5_eye_level_micro_detail_and_sampler_cap(self) -> None:
        hlsl_sm5 = self.tiered_mod.TIERED_MASTER_SM5_HLSL
        _assert_balanced_hlsl(self, "TIERED_MASTER_SM5_HLSL", hlsl_sm5)

        self.assertIn("CamDistCm", hlsl_sm5)
        self.assertIn("float microFade = (1.0 - smoothstep(4.0, 14.0, max(CamDistCm, 0.0) * 0.01)) * 0.65;", hlsl_sm5)
        self.assertIn("if (microFade > 0.01)", hlsl_sm5)
        self.assertIn("norMicro.xy * (0.14 * microFade)", hlsl_sm5)
        self.assertIn("(roughMicro - 0.5) * (0.14 * microFade)", hlsl_sm5)

        # Strictly <= 3 texture objects (<= 8 total hardware samplers on Metal SM5!)
        sampled_sm5 = _extract_sampled_textures(hlsl_sm5)
        self.assertEqual(
            sampled_sm5,
            {"TCol", "TNor", "TRough"},
            f"SM5 shader must bind strictly <= 3 texture objects (TCol/TNor/TRough), got {sorted(sampled_sm5)}",
        )

    # ------------------------------------------------------------------
    # 4. location_materials.py Non-Glass Architectural UVScale >= 0.85
    # ------------------------------------------------------------------
    def test_04_location_materials_non_glass_uv_scale_no_4x_stretch(self) -> None:
        # LOCATION_TEXTURE_SETS
        tex_sets = self.location_mod.LOCATION_TEXTURE_SETS
        for key, spec in tex_sets.items():
            uvs = float(spec["uv_scale"])
            if "glass" in key:
                self.assertAlmostEqual(uvs, 0.125, places=3, msg=f"{key} curtain glass should remain 0.125")
            else:
                self.assertGreaterEqual(
                    uvs,
                    0.85,
                    f"LOCATION_TEXTURE_SETS[{key}].uv_scale={uvs} (< 0.85 -> stretched architectural UVs!)",
                )

        # Master default UVScale in build_m_loc_master
        m_master_uv = re.search(
            r'def build_m_loc_master.*?_scalar_param\(mat,\s*"UVScale",\s*([0-9.]+)',
            self.location_src,
            flags=re.DOTALL,
        )
        self.assertIsNotNone(m_master_uv, "build_m_loc_master UVScale default not found")
        self.assertGreaterEqual(float(m_master_uv.group(1)), 0.85)

        # Inspect every non-glass architectural MI in build_location_material_instances
        expected_non_glass = (
            "MI_LocConcreteDeck",
            "MI_LocIndustrialSteel",
            "MI_LocWhiteCladding",
            "MI_LocTrimArch",
            "MI_LocInteriorFinish",
            "MI_LocWhiteCladding_Snow",
            "MI_LocIndustrialSteel_Dust",
            "MI_LocConcreteDeck_Wet",
        )
        for mi_name in expected_non_glass:
            m = re.search(
                rf'"{mi_name}".*?"UVScale":\s*([0-9.]+)',
                self.location_src,
                flags=re.DOTALL,
            )
            self.assertIsNotNone(m, f"{mi_name} UVScale override not found in location_materials.py")
            val = float(m.group(1))
            self.assertGreaterEqual(
                val,
                0.85,
                f"{mi_name} UVScale={val} (< 0.85 -> 4x texture stretch regression!)",
            )

        # Curtain glass MIs must keep 0.125 for multi-story tower windows
        for glass_mi in ("MI_LocCurtainGlass", "MI_LocCurtainGlass_Snow"):
            m = re.search(
                rf'"{glass_mi}".*?"UVScale":\s*([0-9.]+)',
                self.location_src,
                flags=re.DOTALL,
            )
            self.assertIsNotNone(m, f"{glass_mi} UVScale not found in location_materials.py")
            self.assertAlmostEqual(float(m.group(1)), 0.125, places=3)

    # ------------------------------------------------------------------
    # 5. 4K Starship Hull Materials (Strict >= 1,024 px/m Floor + NeverStream)
    # ------------------------------------------------------------------
    def test_05_sc_4k_ship_hulls_aaa_texel_density_and_never_stream(self) -> None:
        ship_mod = _load_module(SC_SHIP_MATERIALS_PY, "_sg_ship_materials_audit")
        recipes = ship_mod.SC_SHIP_MI_RECIPES
        self.assertGreaterEqual(len(recipes), 7, "Expected >= 7 4K SC ship hull recipes in build_sc_ship_materials.py")
        for rec in recipes:
            name = rec["name"]
            sz = float(rec["physical_size_m"])
            px_per_m = 4096.0 / sz
            if "Greeble" in name:
                self.assertLessEqual(sz, 2.0, f"{name} physical_size_m={sz} > 2.0 m")
                self.assertGreaterEqual(px_per_m, 2048.0)
            else:
                self.assertLessEqual(sz, 4.0, f"4K hull {name} physical_size_m={sz} > 4.0 m (< 1,024 px/m)")
                self.assertGreaterEqual(px_per_m, 1024.0)
        self.assertIn("4096x4096", self.ship_src)
        self.assertIn('"never_stream", True', self.ship_src)
        self.assertIn('"virtual_texture_streaming", False', self.ship_src)
        self.assertIn('"lod_bias", 0', self.ship_src)
        self.assertIn("TMGS_SHARPEN2", self.ship_src)

    # ------------------------------------------------------------------
    # 6. Global Custom-HLSL NeverStream, Engine Anisotropy & Pad Micro-Detail
    # ------------------------------------------------------------------
    def test_06_global_custom_hlsl_never_stream_and_engine_crispness(self) -> None:
        # tiered_materials.py, location_materials.py, build_content.py & fix_all_game_textures.py
        # must all enforce never_stream=True + lod_bias=0 + max_texture_size=0 on Custom-HLSL textures!
        for rel in (
            "Tools/unreal/tiered_materials.py",
            "Tools/unreal/location_materials.py",
            "Tools/unreal/build_content.py",
            "Tools/unreal/fix_all_game_textures.py",
        ):
            src = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("never_stream", src, f"{rel} missing never_stream enforcement")
            self.assertIn("virtual_texture_streaming", src, f"{rel} missing virtual_texture_streaming=False")
            self.assertIn("lod_bias", src, f"{rel} missing lod_bias=0")
            self.assertIn("max_texture_size", src, f"{rel} missing max_texture_size=0")
            self.assertIn("TMGS_SHARPEN2", src, f"{rel} missing TMGS_SHARPEN2 for crisp sRGB mips")

        # M_SpaceGame_PadSurface wires PixelDepth + 3.6x close-range tarmac aggregate micro-detail
        pad_fn_m = re.search(
            r"def build_pad_surface_master\(.*?\ndef build_signage_surface_master",
            self.tiered_src,
            flags=re.DOTALL,
        )
        self.assertIsNotNone(pad_fn_m, "build_pad_surface_master not found")
        pad_src = pad_fn_m.group(0)
        self.assertIn("MaterialExpressionPixelDepth", pad_src)
        self.assertIn("Texture2DSampleGrad(", pad_src)
        self.assertIn("microFade", pad_src)

        # Engine renderer config enforces 16x anisotropy, LODBias=0, and full mip loading on Linux Vulkan SM6
        def_ini = (REPO_ROOT / "Config" / "DefaultEngine.ini").read_text(encoding="utf-8")
        lin_ini = (REPO_ROOT / "Config" / "Linux" / "LinuxEngine.ini").read_text(encoding="utf-8")
        for line in ("r.MaxAnisotropy=16", "r.MipMapLODBias=0", "r.Streaming.UseAllMips=1"):
            # Linux reads DefaultEngine.ini as well: once there is enough, as long as LinuxEngine.ini does not say otherwise.
            self.assertIn(line, def_ini, f"DefaultEngine.ini missing {line}")
            for own in re.findall(rf"^{re.escape(line.split('=')[0])}=.*$", lin_ini, re.MULTILINE):
                self.assertEqual(own.strip(), line, "LinuxEngine.ini says otherwise")
        self.assertIn("r.Streaming.FullyLoadUsedTextures=1", lin_ini)
        self.assertIn("r.Streaming.LimitPoolSizeToVRAM=0", lin_ini)


if __name__ == "__main__":
    unittest.main()
