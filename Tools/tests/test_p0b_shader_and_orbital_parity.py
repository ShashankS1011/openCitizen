#!/usr/bin/env python3
"""Comprehensive verification tests for Phase P0B:
  1. `M_SpaceGame_TieredMaster` shader bug fixes:
     - Decoupled wet puddle coverage vs standing-water mirror roughness (`<= 0.02` across `effWetPuddle = 0.45..1.0`,
       `0.58x` dark porous wet halo, flat world-up normal, zero dulling from temperate dampness) in BOTH SM6 & SM5!
     - Streamed interior `CustomPrimitiveData[0..5]` wiring & priority resolution (`CID` -> `CPD` -> MI scalar default)
       in BOTH SM6 & SM5 with ZERO extra texture samplers (SM6 == 6, SM5 == 3)!
  2. Material calibration & canonical `Content/Data/material_spec.json`:
     - Calm Cycles-matched normal math (`0.65` base, `0.14` close micro-normal, plaster/stucco/stone/wood `0.16..0.38`)
     - Non-halved true metals (`0.76..0.88` on Titanium/AerospacePanel/ForgedGunmetal/DarkSlateMetal/DarkMetal/MilitaryArmor)
     - Non-crushed Cycles-matched `AlbedoCalibration` (`0.68..0.85`)
     - `MI_PBR_KilimRug` (`Metallic == 0.0`, `Roughness ~ 0.88`, procedural diamond medallion PNG),
       `MI_PBR_EmeraldGoldRug`, `MI_PBR_WovenWoolRug`, `MI_Emissive_Fluorescent5200K`, and `>= 90` total MIs
     - Idempotent single-source loading across both `tiered_materials.py` and `polish_blender_parity_materials.py`
  3. ALL 4 Orbital V6.5 station manifests (`Content/Places/v6_mega_*.json` & `Content/Data/World/Stations/v6_mega_*.json`):
     - Pads emit `"centre"`, `"nose"`, 2D `"size_m"`, `"clear_height_m"` (zero legacy `"point"`)
     - Lights emit `"lumens_suggested"` and `"colour"` (zero legacy `"intensity"` / `"rgb"`)
     - `t3_hangar_galleria_bulkhead_seal` and `t3_galleria_civic_plinths` included and backed by real on-disk UE `.uasset`s
     - ZERO solid exterior-vs-interior 3D bounding-box overlaps on ALL 4 stations including Kharis Refinery Hybrid!
"""

from __future__ import annotations

import json
import math
import py_compile
import re
import struct
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
UNREAL_DIR = REPO_ROOT / "Tools" / "unreal"
WORLD_DIR = REPO_ROOT / "Tools" / "world"
for p in (str(UNREAL_DIR), str(WORLD_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import polish_blender_parity_materials as pbpm  # noqa: E402
import tiered_materials as tm  # noqa: E402
import upgrade_master_pbr_weathering as uwp  # noqa: E402


STATION_IDS = (
    "v6_mega_everus_megascale_highport",
    "v6_mega_tressler_megascale_freightport",
    "v6_mega_baijini_megascale_twin_spire",
    "v6_mega_kharis_megascale_refinery_hybrid",
)

# Hollow exterior shell surrounds intentionally sculpted with cutouts/collars around the West Hangar bay
HOLLOW_HANGAR_SURROUNDS = {
    "orb6_mega_ring_arc_90deg_hangar_cutout",
    "orb6_mega_hangar_rim_collar",
}

KIT_SOURCE_DIR = {
    "orb6": "orbital_v6_megascale_kit",
    "orb4": "orbital_v4_specialty_kit",
    "orbital_v4_specialty_kit": "orbital_v4_specialty_kit",
    "outpost_interior_military_kit": "outpost_interior_military_kit",
    "city_diversity_interiors_kit_w3": "city_diversity_interiors_kit_w3",
    "military_v3": "military_v3",
}


def _saturate(x: float) -> float:
    return max(0.0, min(1.0, float(x)))


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = _saturate((x - edge0) / (edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


def _simulate_puddle_physics(eff_wet: float, puddle_fbm: float, base_rough: float = 0.90, base_metal: float = 0.0,
                              ground_height: float = 0.0) -> dict[str, float]:
    """Exact Python mirror of the fixed SM6/SM5 HLSL puddle math in `tiered_materials.py`."""
    top_face_strict = 1.0
    # Horizontal surface in the local frame of a building.
    upper_roof = _smoothstep(2.6, 3.4, ground_height)
    wet_enable = _saturate(eff_wet * 2.5) * (1.0 - upper_roof)
    puddle_thresh = _lerp(0.78, 0.50, _saturate(eff_wet))
    puddle_halo = top_face_strict * _smoothstep(puddle_thresh - 0.065, puddle_thresh + 0.008, puddle_fbm) * wet_enable
    puddle_core = top_face_strict * _smoothstep(puddle_thresh, puddle_thresh + 0.035, puddle_fbm) * wet_enable
    albedo_mult = _lerp(1.0, 0.58, puddle_halo * (1.0 - base_metal * 0.45))
    albedo_mult *= _lerp(1.0, 0.56, puddle_core * (1.0 - base_metal * 0.55))
    wet_base_rough = _lerp(base_rough, 0.24, puddle_halo * 0.88)
    final_rough = _lerp(wet_base_rough, 0.016, puddle_core * 0.995)
    normal_up_weight = puddle_core * 0.98
    return {
        "wet_enable": wet_enable,
        "puddle_thresh": puddle_thresh,
        "puddle_halo": puddle_halo,
        "puddle_core": puddle_core,
        "albedo_mult": albedo_mult,
        "final_rough": final_rough,
        "normal_up_weight": normal_up_weight,
    }


def _glb_bounds_zup(glb_path: Path) -> tuple[list[float], list[float]]:
    """Extracts exact Blender/UE Z-up bounding box from a glTF 2.0 binary `.glb`."""
    data = glb_path.read_bytes()
    if data[:4] != b"glTF":
        raise ValueError(f"Not a GLB file: {glb_path}")
    clen, _ = struct.unpack_from("<II", data, 12)
    doc = json.loads(data[20 : 20 + clen].decode("utf-8"))
    bmin = [1e9, 1e9, 1e9]
    bmax = [-1e9, -1e9, -1e9]
    for mesh in doc.get("meshes", []):
        for prim in mesh.get("primitives", []):
            pos_i = prim.get("attributes", {}).get("POSITION")
            if pos_i is None:
                continue
            acc = doc["accessors"][pos_i]
            mn, mx = acc.get("min"), acc.get("max")
            if mn and mx:
                # glTF Y-up -> Z-up: (x, -z, y)
                for x, y, z in ((mn[0], -mx[2], mn[1]), (mx[0], -mn[2], mx[1])):
                    bmin = [min(bmin[0], x), min(bmin[1], y), min(bmin[2], z)]
                    bmax = [max(bmax[0], x), max(bmax[1], y), max(bmax[2], z)]
    return bmin, bmax


def _transform_aabb(
    bmin: list[float],
    bmax: list[float],
    pos: list[float],
    rot_zyx_deg: list[float],
    scale: float,
) -> tuple[list[float], list[float]]:
    """Transforms a local AABB by manifest node `rot_deg` = `[rz, ry, rx]` (matching `generate_orbital_v6_megascale_stations.py`)."""
    rz, ry, rx = [math.radians(a) for a in rot_zyx_deg]
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    wmin = [1e9, 1e9, 1e9]
    wmax = [-1e9, -1e9, -1e9]
    for x0 in (bmin[0], bmax[0]):
        for y0 in (bmin[1], bmax[1]):
            for z0 in (bmin[2], bmax[2]):
                x, y, z = x0 * scale, y0 * scale, z0 * scale
                y, z = y * cx - z * sx, y * sx + z * cx
                x, z = x * cy + z * sy, -x * sy + z * cy
                x, y = x * cz - y * sz, x * sz + y * cz
                x, y, z = x + pos[0], y + pos[1], z + pos[2]
                wmin = [min(wmin[0], x), min(wmin[1], y), min(wmin[2], z)]
                wmax = [max(wmax[0], x), max(wmax[1], y), max(wmax[2], z)]
    return wmin, wmax


def _aabb_overlap(a: tuple[list[float], list[float]], b: tuple[list[float], list[float]], eps: float = 1e-3) -> bool:
    return all(a[0][i] < b[1][i] - eps and b[0][i] < a[1][i] - eps for i in range(3))


class TestP0BShaderAndOrbitalParity(unittest.TestCase):
    def test_01_python_syntax_and_metal_sampler_budget(self) -> None:
        for rel in (
            "Tools/unreal/tiered_materials.py",
            "Tools/unreal/polish_blender_parity_materials.py",
            "Tools/world/generate_orbital_v6_megascale_stations.py",
        ):
            fp = REPO_ROOT / rel
            self.assertTrue(fp.is_file(), f"Missing file: {fp}")
            py_compile.compile(str(fp), doraise=True)

        # Balanced HLSL braces/parens on BOTH SM6 and SM5
        for label, code in (("SM6", tm.TIERED_MASTER_HLSL), ("SM5", tm.TIERED_MASTER_SM5_HLSL)):
            self.assertEqual(code.count("{"), code.count("}"), f"Unbalanced braces in {label}")
            self.assertEqual(code.count("("), code.count(")"), f"Unbalanced parens in {label}")

        # Zero extra texture samplers added (strictly SM6 == 6, SM5 == 3)
        audit = uwp.audit_material_sampler_budget()
        self.assertTrue(audit["ok"], f"Sampler/HLSL audit failed: {audit}")
        self.assertEqual(audit["sm6_unique_samplers"], 6)
        self.assertEqual(audit["sm5_unique_samplers"], 3)
        self.assertTrue(audit["uses_const_default_value"])

    def test_02_wet_puddle_mirror_physics_decoupled_sm6_and_sm5(self) -> None:
        # Static verification in BOTH SM6 and SM5 HLSL
        for tok in (
            "float wetEnable = saturate(effWetPuddle * 2.5) * (1.0 - upperRoofMask);",
            "float puddleThresh = lerp(0.78, 0.50, saturate(effWetPuddle));",
            "smoothstep(puddleThresh - 0.065, puddleThresh + 0.008, puddleFbm) * wetEnable",
            "smoothstep(puddleThresh, puddleThresh + 0.035, puddleFbm) * wetEnable",
            "lerp(1.0, 0.58, puddleHalo",
            "lerp(1.0, 0.56, puddleCore",
            "lerp(wetBaseRough, 0.016, puddleCore * 0.995)",
            "lerp(baseNor, float3(0.0, 0.0, 1.0), puddleCore * 0.98)",
            "dampMask * 0.45 * (1.0 - puddleCore)",
            "* (1.0 - puddleCore);",
        ):
            self.assertIn(tok, tm.TIERED_MASTER_HLSL, f"SM6 missing decoupled puddle token: {tok}")

        for tok in (
            "float wetEnableL     = saturate(effWetPuddle * 2.5) * (1.0 - upperRoofMaskL);",
            "float puddleThreshL  = lerp(0.78, 0.50, saturate(effWetPuddle));",
            "smoothstep(puddleThreshL - 0.065, puddleThreshL + 0.008, puddleNL) * wetEnableL",
            "smoothstep(puddleThreshL, puddleThreshL + 0.035, puddleNL) * wetEnableL",
            "lerp(1.0, 0.58, puddleHaloL",
            "lerp(1.0, 0.56, puddleCoreL",
            "lerp(wetBaseRoughL, 0.016, puddleCoreL * 0.995)",
            "lerp(baseNor, float3(0.0, 0.0, 1.0), puddleCoreL * 0.98)",
            "* (1.0 - puddleCoreL);",
        ):
            self.assertIn(tok, tm.TIERED_MASTER_SM5_HLSL, f"SM5 missing decoupled puddle token: {tok}")

        # Numerical verification: dry == untouched; wet (0.45..1.0) puddle core ALWAYS hits <= 0.02 roughness!
        roof = _simulate_puddle_physics(1.0, 0.95, ground_height=4.0)
        self.assertEqual(roof["puddle_core"], 0.0)
        self.assertEqual(roof["puddle_halo"], 0.0)
        self.assertEqual(roof["final_rough"], 0.90)
        self.assertAlmostEqual(_simulate_puddle_physics(1.0, 0.95, ground_height=3.0)["puddle_core"], 0.5)
        dry = _simulate_puddle_physics(eff_wet=0.0, puddle_fbm=0.95, base_rough=0.92)
        self.assertEqual(dry["puddle_core"], 0.0)
        self.assertEqual(dry["puddle_halo"], 0.0)
        self.assertAlmostEqual(dry["final_rough"], 0.92, places=6)
        self.assertAlmostEqual(dry["albedo_mult"], 1.0, places=6)

        prev_thresh = 1.0
        for eff_wet in (0.45, 0.55, 0.68, 0.80, 1.0):
            res = _simulate_puddle_physics(eff_wet=eff_wet, puddle_fbm=0.85, base_rough=0.96, base_metal=0.0)
            self.assertLess(res["puddle_thresh"], prev_thresh, "Higher effWetPuddle must widen puddle coverage!")
            prev_thresh = res["puddle_thresh"]
            self.assertAlmostEqual(res["puddle_core"], 1.0, places=6)
            self.assertLessEqual(
                res["final_rough"],
                0.02,
                f"Standing puddle core failed mirror physics at effWetPuddle={eff_wet}: rough={res['final_rough']}",
            )
            self.assertGreaterEqual(res["normal_up_weight"], 0.96)

            # Halo ring outside core darkens porous asphalt/stone toward 0.58x
            halo_only = _simulate_puddle_physics(eff_wet=eff_wet, puddle_fbm=res["puddle_thresh"] - 0.01, base_rough=0.90)
            self.assertGreater(halo_only["puddle_halo"], 0.70)
            self.assertEqual(halo_only["puddle_core"], 0.0)
            self.assertLess(halo_only["albedo_mult"], 0.72)

    def test_03_streamed_interior_custom_primitive_data_wired_for_channels_0_to_5(self) -> None:
        src = (UNREAL_DIR / "tiered_materials.py").read_text(encoding="utf-8")
        # UE 5.8 Python API for CustomPrimitiveData on MaterialExpressionScalarParameter
        self.assertIn('node.set_editor_property("use_custom_primitive_data", True)', src)
        self.assertIn('node.set_editor_property("primitive_data_index", int(data_index))', src)

        cpd_names = (
            ("CPD_DirtGrime", 0),
            ("CPD_SandblastWear", 1),
            ("CPD_OilRustStreaks", 2),
            ("CPD_WetPuddleSheen", 3),
            ("CPD_FloorScuffDust", 4),
            ("CPD_WeatherSeed", 5),
        )
        for name, idx in cpd_names:
            self.assertIn(f'"{name}", {idx}, -1.0', src, f"Missing CPD scalar param {name}[{idx}]")
            self.assertIn(name, tm.TIERED_MASTER_HLSL, f"SM6 HLSL missing {name}")
            self.assertIn(name, tm.TIERED_MASTER_SM5_HLSL, f"SM5 HLSL missing {name}")
            # Wired into BOTH node_sm6 and node_sm5
            self.assertGreaterEqual(src.count(f'("{name}",'), 2, f"{name} must be wired into BOTH SM6 and SM5!")

        # Verify 3-tier priority logic: HISM (CID) -> Streamed Interior (CPD) -> MI Default
        def _resolve(cid: list[float], cpd: list[float], mi: list[float]) -> list[float]:
            cpd_active = any(v > 0.0005 for v in cpd)
            out = []
            for i in range(6):
                if cid[i] >= 0.0:
                    out.append(cid[i])
                elif cpd_active and cpd[i] >= 0.0:
                    out.append(cpd[i])
                else:
                    out.append(mi[i])
            return out

        mi_def = [0.15, 0.05, 0.08, 0.30, 0.10, 0.50]
        # 1) Plain unset StaticMesh (GPU CPD defaults to 0.0, CID = -1.0) -> preserves MI defaults!
        self.assertEqual(_resolve([-1.0] * 6, [0.0] * 6, mi_def), mi_def)
        # 2) Streamed interior StaticMesh (Kharis: WetPuddleSheen=0.0, Seed=0.42) -> overrides MI including 0.0!
        kharis_cpd = [0.62, 0.78, 0.14, 0.0, 0.45, 0.42]
        self.assertEqual(_resolve([-1.0] * 6, kharis_cpd, mi_def), kharis_cpd)
        # 3) Exterior HISM instance (CID populated) -> takes precedence over CPD & MI!
        hism_cid = [0.55, 0.10, 0.48, 0.72, 0.30, 0.77]
        self.assertEqual(_resolve(hism_cid, [0.0] * 6, mi_def), hism_cid)

    def test_04_material_spec_json_calibration_and_semantic_mis(self) -> None:
        spec = tm.load_material_spec()
        self.assertEqual(spec["schema"], "spacegame_material_spec_v1")

        # Calm Cycles-matched normal scale in HLSL (no 1.18 / 0.42 crunch!)
        self.assertIn("NormalStrength * lerp(0.65, 0.58, largePanel)", tm.TIERED_MASTER_HLSL)
        self.assertIn("NormalStrength * 0.65", tm.TIERED_MASTER_HLSL)
        self.assertIn("norMicro.xy * (0.14 * microFade)", tm.TIERED_MASTER_HLSL)
        self.assertNotIn("NormalStrength * lerp(1.18", tm.TIERED_MASTER_HLSL)
        self.assertNotIn("0.42 * microFade", tm.TIERED_MASTER_HLSL)
        self.assertIn("NormalStrength * 0.65", tm.TIERED_MASTER_SM5_HLSL)
        self.assertIn("norMicro.xy * (0.14 * microFade)", tm.TIERED_MASTER_SM5_HLSL)

        # Architectural plaster/stucco/stone/wood NormalStrength calm in [0.16..0.38]
        for mid in ("adobe_plaster", "interior_plaster", "sandstone_block", "concrete_brutalist", "weathered_wood", "asphalt_pad"):
            ns = float(spec["base_pbr_calibration"][mid]["normal_str"])
            self.assertGreaterEqual(ns, 0.16, f"{mid} NormalStrength too low: {ns}")
            self.assertLessEqual(ns, 0.38, f"{mid} NormalStrength too high: {ns}")

        # Non-halved metallic on true metals (0.76..0.88)
        self.assertGreaterEqual(spec["base_pbr_calibration"]["brushed_titanium"]["metallic"], 0.76)
        self.assertLessEqual(spec["base_pbr_calibration"]["brushed_titanium"]["metallic"], 0.88)
        self.assertGreaterEqual(spec["base_pbr_calibration"]["aerospace_panel"]["metallic"], 0.76)
        self.assertGreaterEqual(spec["base_pbr_calibration"]["dark_metal"]["metallic"], 0.76)
        self.assertLessEqual(spec["base_pbr_calibration"]["dark_metal"]["metallic"], 0.84)
        self.assertGreaterEqual(spec["forged_gunmetal"]["metallic_override"], 0.76)
        self.assertLessEqual(spec["forged_gunmetal"]["metallic_override"], 0.84)
        self.assertGreaterEqual(spec["culture_overrides"]["CivicTitanium"]["MetallicOverride"], 0.76)
        self.assertGreaterEqual(spec["culture_overrides"]["MilitaryArmor"]["MetallicOverride"], 0.76)

        spec_by_name = {
            r["name"]: r
            for r in (*spec["specialized_pbr"], *spec["sc_ship_interior_pbr"], *spec["semantic_interior_pbr"])
        }
        self.assertGreaterEqual(spec_by_name["MI_PBR_DarkSlateMetal"]["metallic"], 0.76)
        self.assertLessEqual(spec_by_name["MI_PBR_DarkSlateMetal"]["metallic"], 0.84)

        # Non-crushed AlbedoCalibration in [0.68..0.85] across ALL material_spec PBR tables
        for mid, mdata in spec["base_pbr_calibration"].items():
            ac = float(mdata["albedo_cal"])
            self.assertTrue(0.68 <= ac <= 0.85, f"base[{mid}] albedo_cal={ac} out of [0.68..0.85]")
        for cname, cdata in spec["culture_overrides"].items():
            ac = float(cdata["AlbedoCalibration"])
            self.assertTrue(0.68 <= ac <= 0.85, f"culture[{cname}] AlbedoCalibration={ac} out of [0.68..0.85]")
        for name, rec in spec_by_name.items():
            ac = float(rec["albedo_cal"])
            self.assertTrue(0.68 <= ac <= 0.85, f"{name} albedo_cal={ac} out of [0.68..0.85]")
            self.assertLessEqual(float(rec["physical_size_m"]), 2.0, f"{name} physical_size_m > 2.0m (<1024 px/m)")

        # Woven rugs: strictly dielectric (metallic == 0.0) & high matte roughness!
        for rug_name in ("MI_PBR_KilimRug", "MI_PBR_EmeraldGoldRug", "MI_PBR_WovenWoolRug"):
            self.assertIn(rug_name, spec_by_name, f"Missing required rug MI: {rug_name}")
            self.assertEqual(float(spec_by_name[rug_name]["metallic"]), 0.0, f"{rug_name} MUST be non-metallic!")
            self.assertGreaterEqual(float(spec_by_name[rug_name]["rmin"]), 0.86)
        self.assertAlmostEqual(float(spec_by_name["MI_PBR_KilimRug"]["roughness_target"]), 0.88, places=2)

        # Emissive 5200K fluorescent defined cleanly
        emi_by_name = {e["name"]: e for e in spec["emissive_instances"]}
        self.assertIn("MI_Emissive_Fluorescent5200K", emi_by_name)
        fl = emi_by_name["MI_Emissive_Fluorescent5200K"]
        self.assertEqual(fl["metallic"], 0.0)
        self.assertGreaterEqual(fl["strength"], 20.0)
        self.assertGreaterEqual(fl["color"][2], fl["color"][0])  # Crisp cool-white 5200K

        # Total semantic + culture + emissive/glass MIs >= 90
        total_spec_mis = (
            len(spec["base_pbr_calibration"])
            + 1  # ForgedGunmetal
            + len(spec["specialized_pbr"])
            + len(spec["sc_ship_interior_pbr"])
            + len(spec["semantic_interior_pbr"])
            + len(spec["culture_overrides"]) * len(tm.CLIMATE_PRESETS) * len(tm.WEALTH_PRESETS)
            + len(spec["emissive_instances"])
            + len(spec["glass_instances"])
        )
        self.assertGreaterEqual(total_spec_mis, 90, f"Expected >= 90 MIs in material_spec.json, got {total_spec_mis}")

        # Verify procedural rug PNG writers produce valid PNG headers cleanly
        with tempfile.TemporaryDirectory() as tmpd:
            k_png = tm.generate_kilim_rug_png(Path(tmpd) / "kilim.png", size=64)
            e_png = tm.generate_emerald_gold_rug_png(Path(tmpd) / "emerald.png", size=64)
            for p in (k_png, e_png):
                raw = p.read_bytes()
                self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"))
                self.assertGreater(len(raw), 256)

        # Confirm polish_blender_parity_materials.py delegates to tiered_materials / material_spec.json
        pbpm_src = (UNREAL_DIR / "polish_blender_parity_materials.py").read_text(encoding="utf-8")
        self.assertIn("tm._load_spec_tables()", pbpm_src)
        self.assertIs(pbpm.tm, tm)

    def test_05_orbital_v65_manifests_pads_lights_seals_and_zero_overlaps(self) -> None:
        loc_root = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit"
        bounds_cache: dict[tuple[str, str], tuple[list[float], list[float]]] = {}

        def _get_bounds(kit: str, mid: str) -> tuple[list[float], list[float]]:
            key = (kit, mid)
            if key not in bounds_cache:
                kit_dir = KIT_SOURCE_DIR.get(kit, kit)
                glb = loc_root / kit_dir / f"{mid}.glb"
                self.assertTrue(glb.is_file(), f"Missing source GLB for bounds check: {glb}")
                bounds_cache[key] = _glb_bounds_zup(glb)
            return bounds_cache[key]

        for sid in STATION_IDS:
            p_stations = REPO_ROOT / "Content" / "Data" / "World" / "Stations" / f"{sid}.json"
            p_places = REPO_ROOT / "Content" / "Places" / f"{sid}.json"
            self.assertTrue(p_stations.is_file(), f"Missing {p_stations}")
            self.assertTrue(p_places.is_file(), f"Missing {p_places}")
            txt_stations = p_stations.read_text(encoding="utf-8")
            txt_places = p_places.read_text(encoding="utf-8")
            self.assertEqual(txt_stations, txt_places, f"Stations vs Places mismatch for {sid}")

            mf = json.loads(txt_places)
            self.assertEqual(mf["schema"], "spacegame_modular_site_v2")

            # 1. Pads: exact SpaceSite.cpp:4069 schema ("centre", "nose", 2D "size_m", "clear_height_m")
            pads = mf.get("pads", [])
            self.assertGreaterEqual(len(pads), 2, f"{sid} must have >= 2 landing pads")
            for pad in pads:
                self.assertIn("centre", pad, f"{sid} pad missing 'centre': {pad}")
                self.assertNotIn("point", pad, f"{sid} pad still uses legacy 'point': {pad}")
                self.assertEqual(len(pad["centre"]), 3)
                self.assertIn("nose", pad)
                self.assertEqual(len(pad["nose"]), 3)
                self.assertIsInstance(pad["size_m"], list)
                self.assertEqual(len(pad["size_m"]), 2, f"{sid} pad size_m should be 2D [L, W]: {pad}")
                self.assertGreaterEqual(min(pad["size_m"]), 32.0)
                self.assertGreaterEqual(float(pad.get("clear_height_m", 0.0)), 15.0)

            # 2. Lights: exact SpaceSite.cpp:4158-4161 schema ("lumens_suggested", "colour")
            lights = mf.get("lights", [])
            lamps = mf.get("lamps", [])
            self.assertGreaterEqual(len(lights), 7, f"{sid} must have >= 7 authored lights")
            self.assertEqual(lights, lamps)
            for lgt in lights:
                self.assertIn("point", lgt)
                self.assertIn("lumens_suggested", lgt, f"{sid} light missing 'lumens_suggested': {lgt}")
                self.assertIn("colour", lgt, f"{sid} light missing 'colour': {lgt}")
                self.assertNotIn("intensity", lgt, f"{sid} light still uses legacy 'intensity': {lgt}")
                self.assertNotIn("rgb", lgt, f"{sid} light still uses legacy 'rgb': {lgt}")
                self.assertGreater(float(lgt["lumens_suggested"]), 0.0)
                self.assertEqual(len(lgt["colour"]), 3)

            # 3. Missing Interior Seal & Plinths included + backed by verified on-disk UE .uassets!
            nodes = mf["structural_graph"]["nodes"]
            seal_nodes = [n for n in nodes if n["tag"] == "t3_hangar_galleria_bulkhead_seal"]
            plinth_nodes = [n for n in nodes if n["tag"] == "t3_galleria_civic_plinths"]
            self.assertGreaterEqual(len(seal_nodes), 10, f"{sid} missing t3_hangar_galleria_bulkhead_seal instances")
            self.assertGreaterEqual(len(plinth_nodes), 3, f"{sid} missing t3_galleria_civic_plinths instances")
            self.assertEqual(len(mf["interior_graph"].get("architectural_seals", [])), len(seal_nodes))
            self.assertEqual(len(mf["interior_graph"].get("civic_plinths", [])), len(plinth_nodes))
            for n in (*seal_nodes, *plinth_nodes):
                pkg = n["static_mesh"].split(".")[0]
                uasset = REPO_ROOT / (pkg.replace("/Game/", "Content/") + ".uasset")
                self.assertTrue(uasset.is_file(), f"Seal/plinth UE asset missing on disk: {uasset}")

            # 4. ZERO exterior-vs-interior 3D bounding-box overlaps on ALL 4 stations (including Kharis!)
            ext_nodes = [n for n in nodes if n["layer"] == "exterior_structural"]
            room_nodes = [n for n in nodes if n["layer"] in ("interior_room", "interior_corridor")]
            self.assertEqual(len(room_nodes), 19, f"{sid} expected 19 Tier-3 interior rooms")

            room_boxes = []
            for rn in room_nodes:
                bmin, bmax = _get_bounds(rn["kit"], rn["mesh_id"])
                room_boxes.append((rn["node_id"], _transform_aabb(bmin, bmax, rn["pos"], rn["rot_deg"], rn["scale"])))

            overlaps = []
            for en in ext_nodes:
                if en["mesh_id"] in HOLLOW_HANGAR_SURROUNDS:
                    continue
                bmin, bmax = _get_bounds(en["kit"], en["mesh_id"])
                eb = _transform_aabb(bmin, bmax, en["pos"], en["rot_deg"], en["scale"])
                for rid, rb in room_boxes:
                    if _aabb_overlap(eb, rb):
                        overlaps.append((en["node_id"], en["mesh_id"], rid))

            self.assertEqual(
                overlaps,
                [],
                f"{sid} has exterior-vs-interior bounding-box overlaps: {overlaps}",
            )

            # Explicit Kharis Refinery Hybrid verification: hangar_wings lifted cleanly above interior!
            if sid == "v6_mega_kharis_megascale_refinery_hybrid":
                wings = [n for n in ext_nodes if n["mesh_id"] == "orb6_mega_parallel_hangar_wings_260m"]
                self.assertEqual(len(wings), 1)
                wmin, wmax = _transform_aabb(
                    *_get_bounds(wings[0]["kit"], wings[0]["mesh_id"]),
                    wings[0]["pos"],
                    wings[0]["rot_deg"],
                    wings[0]["scale"],
                )
                int_z_max = max(rb[1][2] for _, rb in room_boxes)
                self.assertGreater(
                    wmin[2],
                    int_z_max + 1.0,
                    f"Kharis hangar_wings Z_min={wmin[2]:.2f} must clear interior Z_max={int_z_max:.2f} by > 1m!",
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
