#!/usr/bin/env python3
"""Offline Verification Suite for the Phase B Living-World Population Simulator & LOD Budget Validator.

`Tools/tests/test_npc_living_world_density.py`

Pure CPU verification (< 1.5s, zero Unreal Engine dependency) enforcing:
  1. Valid Python syntax (`py_compile`) & clean CLI execution writing `Saved/Reports/npc_living_world_density_report.json`.
  2. Port Meridian V11 (`250..400` civilians, incl. peak `400`) maintains `< 0.65` slot saturation
     across all 6 districts & all 24 hours, with `>= 20` paired conversation spots.
  3. Mos Karran V4 (`150..250` residents, incl. peak `250`) maintains `< 0.65` slot saturation
     across all 5 desert districts & all 24 hours, with `>= 20` paired conversation spots.
  4. All 65 Arden (`50`) & Kharis (`15`) outposts maintain `< 0.65` shift saturation at every hour.
  5. MetaHuman LOD ring budgets (`<= 16` Near `< 18 m`, `<= 48` Mid `< 45 m`, `<= 200` Far,
     `<= 5.0 ms` CPU, `<= 1,536 MB` VRAM) pass for all shipping scenes and reject over-budget inputs.
  6. Hourly circadian schedule weights sum strictly to `1.0` for every hour `0..23`.
"""

from __future__ import annotations

import json
import py_compile
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
UNREAL_TOOLS_DIR = REPO_ROOT / "Tools" / "unreal"
SCRIPT_PATH = UNREAL_TOOLS_DIR / "audit_npc_living_world_density.py"
DEFAULT_REPORT_PATH = REPO_ROOT / "Saved" / "Reports" / "npc_living_world_density_report.json"

if str(UNREAL_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_TOOLS_DIR))

import audit_npc_living_world_density as lw  # noqa: E402


class TestNpcLivingWorldDensity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # Stress-test at the top of both population ranges (400 Meridian, 250 Mos Karran)
        cls.report_peak = lw.run_living_world_audit(meridian_pop=400, mos_karran_pop=250)

    def test_01_py_compile_and_cli_generates_budget_report_json(self) -> None:
        py_compile.compile(str(SCRIPT_PATH), doraise=True)

        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--out", str(DEFAULT_REPORT_PATH)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"CLI audit failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertIn("Overall Status    : PASS", proc.stdout)
        self.assertTrue(DEFAULT_REPORT_PATH.is_file(), "Expected Saved/Reports/npc_living_world_density_report.json")

        saved = json.loads(DEFAULT_REPORT_PATH.read_text(encoding="utf-8"))
        self.assertEqual(saved["schema"], "spacegame_npc_living_world_density_report_v1")
        self.assertTrue(saved["passed"])

    def test_02_hourly_circadian_weights_normalized_all_24_hours(self) -> None:
        for h in range(24):
            mw = lw._meridian_hourly_weights(h)
            kw = lw._mos_karran_hourly_weights(h)
            self.assertAlmostEqual(sum(mw.values()), 1.0, places=6, msg=f"Meridian hour {h} weights != 1.0")
            self.assertAlmostEqual(sum(kw.values()), 1.0, places=6, msg=f"Mos Karran hour {h} weights != 1.0")
            for k, v in mw.items():
                self.assertGreater(v, 0.0, f"Meridian hour {h} district {k} weight <= 0")
            for k, v in kw.items():
                self.assertGreater(v, 0.0, f"Mos Karran hour {h} district {k} weight <= 0")

    def test_03_port_meridian_400_civilians_zero_overcrowding_and_paired_spots(self) -> None:
        pm = self.report_peak["port_meridian_v11"]
        self.assertEqual(pm["active_population"], 400)
        self.assertGreaterEqual(pm["total_slots"], 20_000)
        self.assertTrue(pm["zero_overcrowding_passed"], f"Meridian overcrowded: {pm['peak_saturation_by_district']}")
        self.assertLess(pm["global_peak_saturation"], 0.65)
        self.assertTrue(pm["paired_spots_passed"])
        self.assertGreaterEqual(pm["paired_conversation_props"], 20)

        expected_districts = {
            "civic_plaza",
            "market_promenade",
            "industrial_alley",
            "underworld_cantinas",
            "transit_stations",
            "streamed_tier2_buildings",
        }
        self.assertEqual(set(pm["district_slots"].keys()), expected_districts)
        for dist, sat in pm["peak_saturation_by_district"].items():
            self.assertLess(sat, 0.65, f"Meridian district '{dist}' exceeded 0.65 saturation ({sat})")

    def test_04_mos_karran_250_residents_zero_overcrowding_and_paired_spots(self) -> None:
        mk = self.report_peak["mos_karran_v4"]
        self.assertEqual(mk["active_population"], 250)
        self.assertGreaterEqual(mk["total_slots"], 10_000)
        self.assertTrue(mk["zero_overcrowding_passed"], f"Mos Karran overcrowded: {mk['peak_saturation_by_district']}")
        self.assertLess(mk["global_peak_saturation"], 0.65)
        self.assertTrue(mk["paired_spots_passed"])
        self.assertGreaterEqual(mk["paired_conversation_props"], 20)

        expected_districts = {
            "shaded_souk_lanes",
            "domed_cantinas",
            "spice_bazaars",
            "salvage_tinker_shops",
            "oasis_homesteads",
        }
        self.assertEqual(set(mk["district_slots"].keys()), expected_districts)
        for dist, sat in mk["peak_saturation_by_district"].items():
            self.assertLess(sat, 0.65, f"Mos Karran district '{dist}' exceeded 0.65 saturation ({sat})")

    def test_05_all_65_arden_and_kharis_outposts_zero_overcrowding(self) -> None:
        op = self.report_peak["outposts_65"]
        self.assertEqual(op["outpost_count"], 65)
        self.assertEqual(op["arden_count"], 50)
        self.assertEqual(op["kharis_count"], 15)
        self.assertTrue(op["zero_overcrowding_passed"], f"Overcrowded outposts: {op['overcrowded_outposts']}")
        self.assertEqual(op["overcrowded_outposts"], [])
        self.assertLess(op["max_outpost_saturation"], 0.65)
        self.assertGreaterEqual(op["total_prop_smart_slots"], 1000)

        for role in ("military_garrison", "refinery_smelter", "cargo_port", "mine_excavation", "frontier_settlement"):
            self.assertGreater(op["by_role_counts"].get(role, 0), 0, f"Expected >= 1 '{role}' outpost")

    def test_06_metahuman_lod_cpu_and_vram_budgets_enforced(self) -> None:
        budgets = self.report_peak["lod_performance_budgets"]
        self.assertGreaterEqual(len(budgets), 3)
        for key, b in budgets.items():
            self.assertTrue(b["within_caps"], f"LOD budget failed for '{key}': {b}")
            self.assertLessEqual(b["near_lod_npcs"], 16)
            self.assertLessEqual(b["mid_lod_npcs"], 48)
            self.assertLessEqual(b["far_lod_npcs"], 200)
            self.assertLessEqual(b["cpu_breakdown_ms"]["total_anim_cpu_ms"], 5.0)
            self.assertLessEqual(b["vram_total_mb"], 1536.0)

        # Adversarial over-budget checks must cleanly return within_caps == False
        bad_near = lw.evaluate_lod_performance_budget(scene_name="BadNear", near_lod_npcs=20, mid_lod_npcs=20, far_lod_npcs=50)
        bad_mid = lw.evaluate_lod_performance_budget(scene_name="BadMid", near_lod_npcs=10, mid_lod_npcs=60, far_lod_npcs=50)
        bad_far = lw.evaluate_lod_performance_budget(scene_name="BadFar", near_lod_npcs=10, mid_lod_npcs=20, far_lod_npcs=250)
        self.assertFalse(bad_near["within_caps"])
        self.assertFalse(bad_mid["within_caps"])
        self.assertFalse(bad_far["within_caps"])


if __name__ == "__main__":
    unittest.main()
