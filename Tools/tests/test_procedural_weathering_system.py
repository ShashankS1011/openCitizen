#!/usr/bin/env python3
"""Unit & dry-run validation tests for SpaceGame's 4-Tier Wealth- & Biome-Driven Procedural Weathering System.

Covers:
  1. `Content/Data/World/weathering_profiles.json` v2 schema, 4-Tier Ladder, bounds & palette recipes
  2. Strict monotonic 4-Tier progression (`T1 < T2 < T3 < T4`) across temperate/arid & exterior/interior
  3. Strict `WetPuddleSheen == 0.0` on arid & volcanic across ALL 4 tiers & continuous sweeps
  4. Zero raised 3D puddle/stain/sand-drift discs in `procedural_weathering.py` (100% pure shader puddles)
  5. UE 5.8 `M_SpaceGame_TieredMaster` Metal 16-sampler budget, `const_default_value` (NOT `const_default`),
     pure-shader flat-normal mirror puddle core + damp halo, and 4-Tier escalation in SM6 & SM5 HLSL
  6. Zero flat-white/untextured facade classification across `mats=0` Meridian & Kharis GLBs
  7. Syntax (`py_compile`) & CLI `--dry-run` execution including `--weathering-4tier` on BOTH renderers!
"""

from __future__ import annotations

import json
import py_compile
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
UNREAL_DIR = REPO_ROOT / "Tools" / "unreal"
BLENDER_DIR = REPO_ROOT / "Tools" / "blender"
for p in (str(UNREAL_DIR), str(BLENDER_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import procedural_weathering as pw  # noqa: E402
import tiered_materials as tm  # noqa: E402
import upgrade_master_pbr_weathering as uwp  # noqa: E402


class TestProceduralWeatheringSystem(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.doc = uwp.load_weathering_profiles()

    def test_profiles_json_schema_and_4tier_layout(self) -> None:
        self.assertEqual(self.doc["schema"], "spacegame_procedural_weathering_v2")
        for vec in uwp.WEATHERING_VECTOR_NAMES:
            self.assertIn(vec, self.doc["vectors"])
        for tname in uwp.WEATHERING_TIERS:
            self.assertIn(tname, self.doc["tiers"])
        cd = self.doc["ue_custom_data_layout"]
        self.assertEqual(cd["0"], "DirtGrime")
        self.assertEqual(cd["1"], "SandblastWear")
        self.assertEqual(cd["2"], "OilRustStreaks")
        self.assertEqual(cd["3"], "WetPuddleSheen")
        self.assertEqual(cd["4"], "FloorScuffDust")
        self.assertEqual(cd["5"], "WeatheringSeed")
        self.assertEqual(cd["sentinel_unset"], -1.0)
        self.assertEqual(self.doc["biomes"]["arid"]["wet_cap"], 0.0)
        self.assertEqual(self.doc["biomes"]["volcanic"]["wet_cap"], 0.0)

    def test_4tier_monotonic_progression_and_arid_dry_lock(self) -> None:
        for biome in ("temperate", "arid", "volcanic", "arctic", "oceanic"):
            for is_int in (False, True):
                profs = [
                    uwp.get_tier_weathering(t, biome=biome, is_interior=is_int, profiles_doc=self.doc)
                    for t in uwp.WEATHERING_TIERS
                ]
                # Tier 1 Baseline is grounded/lived-in (NEVER flat CG plastic 0.0!) yet subtle (<= 0.22)
                self.assertGreaterEqual(profs[0]["DirtGrime"], 0.14)
                self.assertLessEqual(profs[0]["DirtGrime"], 0.22)
                # Tier 3 Heavy & Tier 4 Derelict push grime & decay dramatically harder
                self.assertGreaterEqual(profs[2]["DirtGrime"], 0.74)
                self.assertGreaterEqual(profs[3]["DirtGrime"], 0.94)

                # Strict monotonic progression T1 < T2 < T3 < T4 across key wear vectors
                for vec in ("DirtGrime", "SandblastWear", "OilRustStreaks", "FloorScuffDust"):
                    vals = [p[vec] for p in profs]
                    self.assertTrue(
                        vals[0] < vals[1] < vals[2] < vals[3],
                        f"Non-monotonic {vec} for {biome} int={is_int}: {vals}",
                    )

                # Strict WP == 0.0 on arid & volcanic across ALL 4 tiers!
                if biome in ("arid", "volcanic"):
                    for p in profs:
                        self.assertEqual(p["WetPuddleSheen"], 0.0, f"Dry biome got puddles: {p}")
                elif not is_int:
                    wps = [p["WetPuddleSheen"] for p in profs]
                    self.assertTrue(wps[0] <= wps[1] <= wps[2] <= wps[3], f"Non-monotonic WP for {biome}: {wps}")

    def test_strict_wealth_and_biome_bounds(self) -> None:
        # 1. Luxury plazas & luxury interiors map to Tier 1 Lived-In Baseline (subtle patina, <= 0.22)
        lux_plaza = uwp.compute_weathering_profile(0.94, 0.04, 0.05, "temperate", is_interior=False, profiles_doc=self.doc)
        lux_lobby = uwp.compute_weathering_profile(0.94, 0.04, 0.02, "temperate", is_interior=True, profiles_doc=self.doc)
        for prof in (lux_plaza, lux_lobby, uwp.get_preset_weathering("meridian_upscale_plaza", self.doc), uwp.get_preset_weathering("interior_luxury_pristine", self.doc)):
            self.assertEqual(prof["tier"], "tier1_baseline")
            self.assertGreaterEqual(prof["DirtGrime"], 0.12)
            self.assertLessEqual(prof["DirtGrime"], 0.22)
            self.assertLessEqual(prof["OilRustStreaks"], 0.14)
            self.assertLessEqual(prof["FloorScuffDust"], 0.20)

        # 2. Neo-Noir Underworld & Meridian Dockside Industrial hit Tier 3/4 heavy/derelict grime & streaks
        neo_noir = uwp.compute_weathering_profile(0.12, 0.94, 0.78, "temperate", is_interior=False, profiles_doc=self.doc)
        docks = uwp.compute_weathering_profile(0.22, 0.72, 0.94, "temperate", is_interior=False, profiles_doc=self.doc)
        for prof in (
            neo_noir,
            docks,
            uwp.get_preset_weathering("meridian_neonoir_underworld", self.doc),
            uwp.get_preset_weathering("meridian_dockside_industrial", self.doc),
            uwp.get_preset_weathering("interior_meridian_underworld", self.doc),
        ):
            self.assertGreaterEqual(prof["DirtGrime"], 0.80)
            self.assertGreaterEqual(prof["OilRustStreaks"], 0.84)
        self.assertGreaterEqual(neo_noir["WetPuddleSheen"], 0.85)

        # 3. Poor Kharis hits heavy/extreme SandblastWear >= 0.78 AND WetPuddleSheen == 0.0 STRICTLY!
        kh_bazaar = uwp.compute_weathering_profile(0.22, 0.66, 0.36, "arid", is_interior=False, profiles_doc=self.doc)
        kh_jakku = uwp.compute_weathering_profile(0.10, 0.86, 0.56, "arid", is_interior=False, profiles_doc=self.doc)
        kh_int = uwp.compute_weathering_profile(0.20, 0.64, 0.30, "arid", is_interior=True, profiles_doc=self.doc)
        for prof in (
            kh_bazaar,
            kh_jakku,
            kh_int,
            uwp.get_preset_weathering("kharis_bazaar_poor", self.doc),
            uwp.get_preset_weathering("kharis_jakku_shanty_village", self.doc),
            uwp.get_preset_weathering("interior_kharis_poor", self.doc),
            uwp.get_preset_weathering("interior_kharis_slum_vault", self.doc),
        ):
            self.assertGreaterEqual(prof["SandblastWear"], 0.78, f"Poor Kharis sandblast too low: {prof}")
            self.assertEqual(prof["WetPuddleSheen"], 0.0, f"Arid Kharis must NEVER have WetPuddleSheen: {prof}")
            self.assertGreaterEqual(prof["DirtGrime"], 0.76, f"Poor Kharis dirt too low: {prof}")

    def test_continuity_and_monotonicity(self) -> None:
        wealths = [i / 20.0 for i in range(21)]
        prev_dg = 2.0
        prev_fs = 2.0
        for w in wealths:
            p_temp = uwp.compute_weathering_profile(w, 0.45, 0.40, "temperate", profiles_doc=self.doc)
            self.assertLessEqual(p_temp["DirtGrime"], prev_dg + 1e-6)
            self.assertLessEqual(p_temp["FloorScuffDust"], prev_fs + 1e-6)
            prev_dg = p_temp["DirtGrime"]
            prev_fs = p_temp["FloorScuffDust"]

            p_arid = uwp.compute_weathering_profile(w, 0.90, 0.90, "arid", profiles_doc=self.doc)
            p_volc = uwp.compute_weathering_profile(w, 0.90, 0.90, "volcanic", profiles_doc=self.doc)
            self.assertEqual(p_arid["WetPuddleSheen"], 0.0)
            self.assertEqual(p_volc["WetPuddleSheen"], 0.0)

        prev_or = -1.0
        for i in range(21):
            ind = i / 20.0
            p_ind = uwp.compute_weathering_profile(0.45, 0.40, ind, "temperate", profiles_doc=self.doc)
            self.assertGreaterEqual(p_ind["OilRustStreaks"], prev_or - 1e-6)
            prev_or = p_ind["OilRustStreaks"]

    def test_all_72_ue_culture_climate_wealth_mis(self) -> None:
        count = 0
        for cult in tm.CULTURE_BASE_RECIPES:
            for clim in tm.CLIMATE_PRESETS:
                for wlth in tm.WEALTH_PRESETS:
                    sc, vec = uwp.compute_culture_climate_wealth_scalars(cult, clim, wlth, self.doc)
                    count += 1
                    for k in uwp.WEATHERING_VECTOR_NAMES:
                        self.assertGreaterEqual(sc[k], 0.0)
                        self.assertLessEqual(sc[k], 1.0)
                    if clim in ("Arid", "Volcanic"):
                        self.assertEqual(sc["WetPuddleSheen"], 0.0)
                    for vk in ("GrimeColor", "RustColor", "SubstrateColor"):
                        self.assertEqual(len(vec[vk]), 4)
        self.assertEqual(count, 72)

    def test_ue58_metal_sampler_budget_const_default_value_and_pure_shader_puddles(self) -> None:
        audit = uwp.audit_material_sampler_budget()
        self.assertTrue(audit["ok"], f"Sampler/HLSL audit failed: {audit}")
        self.assertTrue(audit["uses_const_default_value"], "UE 5.8 requires const_default_value (NOT const_default)!")
        # Strictly under macOS Metal 16-sampler limit (SM6=6, SM5=3 -> ZERO extra samplers added!)
        self.assertLess(audit["sm6_unique_samplers"], 16)
        self.assertEqual(audit["sm6_unique_samplers"], 6)
        self.assertLessEqual(audit["sm5_unique_samplers"], 8)
        self.assertEqual(audit["sm5_unique_samplers"], 3)
        self.assertEqual(audit["missing_sm6_tokens"], [])
        self.assertEqual(audit["missing_sm5_tokens"], [])

        # Confirm zero raised 3D puddle/stain/sand-drift discs remain in procedural_weathering.py
        pw_src = (BLENDER_DIR / "procedural_weathering.py").read_text(encoding="utf-8")
        for forbidden_disc in ("Scat_OilSpill_", "IntScat_FloorStain_", "IntScat_FloorDust_", "IntScat_CeilingSoot", "Scat_SandDrift_"):
            self.assertNotIn(forbidden_disc, pw_src, f"Forbidden raised scatter disc found: {forbidden_disc}")

    def test_zero_flat_white_facades_and_neon_fixture_classification(self) -> None:
        for neon_pid in ("mku_vertical_neon_blade_sign_3m", "mku_flicker_noodle_sign_2m"):
            rec = pw.resolve_facade_recipe(neon_pid, "arden_shanty_working", "meridian_dusk", profiles_doc=self.doc)
            self.assertEqual(rec["kind"], "neon_fixture")
            self.assertGreaterEqual(rec["emission_strength"], 10.0)

        for lamp_pid in ("mku_hanging_cage_floodlight_2m", "fs_street_lantern_post"):
            rec = pw.resolve_facade_recipe(lamp_pid, "arden_industrial_gritty", "meridian_dusk", profiles_doc=self.doc)
            self.assertEqual(rec["kind"], "lantern_fixture")
            self.assertGreaterEqual(rec["emission_strength"], 6.0)

        urban_buildings = (
            ("cdi_brutalist_concrete_tenement_32m", "arden_shanty_working"),
            ("cdi2_weathered_foundry_brewery_32m", "arden_industrial_gritty"),
            ("cdi2_interior_bounty_armory_guild_16m", "arden_industrial_gritty"),
            ("urb_city_block_plinth_48m", "arden_urban_street"),
            ("mc6_cornice_pilaster_tower_175m", "arden_civic_slate_tower"),
        )
        for pid, pal in urban_buildings:
            rec = pw.resolve_facade_recipe(pid, pal, "meridian_dusk", profiles_doc=self.doc)
            self.assertEqual(rec["kind"], "hero_urban_facade")
            rgb = rec["base_rgb"]
            lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
            self.assertLessEqual(lum, 0.65)
            self.assertGreaterEqual(lum, 0.10)

        kh_rec = pw.resolve_facade_recipe("fs_wall_adobe_4m", "mos_karran_adobe_poor", "desert_golden", profiles_doc=self.doc)
        self.assertEqual(kh_rec["kind"], "desert_adobe")
        self.assertGreater(kh_rec["base_rgb"][0], kh_rec["base_rgb"][1])
        self.assertGreater(kh_rec["base_rgb"][1], kh_rec["base_rgb"][2])

    def test_syntax_compile_all_scripts(self) -> None:
        scripts = (
            REPO_ROOT / "Tools/unreal/tiered_materials.py",
            REPO_ROOT / "Tools/unreal/upgrade_master_pbr_weathering.py",
            REPO_ROOT / "Tools/blender/procedural_weathering.py",
            REPO_ROOT / "Tools/blender/render_street_vibe_and_jakku_showcase.py",
            REPO_ROOT / "Tools/blender/render_interior_24_showcase.py",
        )
        for fp in scripts:
            self.assertTrue(fp.is_file(), f"Missing script: {fp}")
            py_compile.compile(str(fp), doraise=True)

    def test_cli_dry_runs_including_4tier(self) -> None:
        # 1. UE 5.8 weathering upgrader dry-run
        p1 = subprocess.run(
            [sys.executable, str(REPO_ROOT / "Tools/unreal/upgrade_master_pbr_weathering.py"), "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        d1 = json.loads(p1.stdout)
        self.assertTrue(d1["sampler_audit"]["ok"])
        self.assertTrue(d1["sampler_audit"]["uses_const_default_value"])
        self.assertEqual(d1["ue_matrix_mi_count"], 72)

        # 2. Street Vibes --weathering-4tier --dry-run
        p2 = subprocess.run(
            [sys.executable, str(REPO_ROOT / "Tools/blender/render_street_vibe_and_jakku_showcase.py"), "--dry-run", "--weathering-4tier"],
            capture_output=True, text=True, check=True,
        )
        d2 = json.loads(p2.stdout)
        self.assertEqual(d2["mode"], "weathering_4tier")
        self.assertEqual(d2["shot_count"], 4)
        self.assertEqual(d2["tiers"], list(uwp.WEATHERING_TIERS))
        for sid in ("m1_neonoir_alley", "m2_dockside_industrial", "k1_mos_karran_bazaar", "k3_kharis_loc03_jakku"):
            tiers = d2["shots"][sid]["tiers"]
            dgs = [tiers[t]["DirtGrime"] for t in uwp.WEATHERING_TIERS]
            self.assertTrue(dgs[0] < dgs[1] < dgs[2] < dgs[3], f"{sid} non-monotonic DG: {dgs}")
            if sid.startswith("k"):
                for t in uwp.WEATHERING_TIERS:
                    self.assertEqual(tiers[t]["WetPuddleSheen"], 0.0)

        # 3. Procedural Interiors --weathering-4tier --dry-run
        p3 = subprocess.run(
            [sys.executable, str(REPO_ROOT / "Tools/blender/render_interior_24_showcase.py"), "--dry-run", "--weathering-4tier"],
            capture_output=True, text=True, check=True,
        )
        d3 = json.loads(p3.stdout)
        self.assertEqual(d3["mode"], "weathering_4tier")
        self.assertEqual(d3["room_count"], 4)
        self.assertEqual(
            set(d3["rooms"].keys()),
            {
                "int_21_kharis_adobe_homestead",
                "int_17_kharis_bazaar_cantina",
                "int_14_meridian_dive_noodle_hall",
                "int_15_meridian_chopshop_workshop",
            },
        )
        for rid, rinfo in d3["rooms"].items():
            tiers = rinfo["tiers"]
            dgs = [tiers[t]["DirtGrime"] for t in uwp.WEATHERING_TIERS]
            self.assertTrue(dgs[0] < dgs[1] < dgs[2] < dgs[3], f"{rid} non-monotonic DG: {dgs}")
            if rinfo["biome"] == "arid":
                for t in uwp.WEATHERING_TIERS:
                    self.assertEqual(tiers[t]["WetPuddleSheen"], 0.0)

        # 4. All 24 interiors dry-run: verify Luxury Lobby maps to Tier 1 Lived-In Baseline
        p4 = subprocess.run(
            [sys.executable, str(REPO_ROOT / "Tools/blender/render_interior_24_showcase.py"), "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        d4 = json.loads(p4.stdout)
        self.assertEqual(d4["room_count"], 24)
        self.assertLessEqual(d4["rooms"]["int_01_meridian_luxury_lobby"]["weathered"]["DirtGrime"], 0.22)
        self.assertGreaterEqual(d4["rooms"]["int_01_meridian_luxury_lobby"]["weathered"]["DirtGrime"], 0.12)


if __name__ == "__main__":
    unittest.main(verbosity=2)
