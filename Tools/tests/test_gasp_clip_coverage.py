#!/usr/bin/env python3
"""Offline Verification Suite for `Tools/unreal/verify_gasp_clip_coverage.py`.

`Tools/tests/test_gasp_clip_coverage.py`

Pure CPU verification (< 0.3s, zero UE / Blender / AWS dependencies) enforcing:
  1. Complete catalog extraction across all 18 Smart-Object recipes (contextual +
     entry/loop/exit montages), all 16 locomotion/prop-carry/seated/combat overlays
     (PoseSearch DBs + clips + 8-way AimOffset + recoil + cover peeks + 6 melee combo
     slots), and all 4 RigLogic facial moods (`Neutral`, `Cheerful`, `Defensive`, `Angry`).
  2. Exact status classification (`PRESENT` vs `MISSING_EPIC_FAB_GASP` vs
     `MISSING_CUSTOM_CONTEXTUAL`), VS1/VS2 accounting conservation, and actionable Epic
     Fab download checklist coverage with zero uncategorized assets.
  3. Accurate `.uasset` and `.fbx` file discovery (preferring `.uasset` over `.fbx`),
     live readiness percentage computation, and `--strict-vs1` exit-code gating.
  4. Valid JSON report schema (`spacegame_gasp_clip_coverage_v1`) and CLI output.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
UNREAL_TOOLS_DIR = REPO_ROOT / "Tools" / "unreal"
if str(UNREAL_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_TOOLS_DIR))

import verify_gasp_clip_coverage as cov


class TestGaspClipCoverage(unittest.TestCase):
    def test_01_catalog_covers_18_recipes_16_overlays_4_moods_and_combat_slots(self) -> None:
        manifest = json.loads(cov.DEFAULT_MANIFEST_PATH.read_text(encoding="utf-8"))
        combat = json.loads(cov.DEFAULT_COMBAT_SPEC_PATH.read_text(encoding="utf-8"))

        catalog, counts = cov.build_required_clip_catalog(manifest, combat)
        self.assertEqual(counts["smart_object_recipes"], 18)
        self.assertEqual(counts["locomotion_and_combat_overlays"], 16)
        self.assertEqual(counts["facial_mood_presets"], 4)
        self.assertEqual(counts["combat_stances_spec"], 7)
        self.assertGreaterEqual(len(catalog), 180)

        paths = {item.asset_path for item in catalog}
        # Spot-check all 3 pillars & combat extensions:
        expected_present_in_catalog = (
            "/Game/Animation/Contextual/CA_Sit_Booth_SlideIn",
            "/Game/Animation/Montages/SmartObjects/AM_Enter_Sit_BarStool",
            "/Game/Animation/Montages/SmartObjects/AM_Loop_Cushion_CrossLeggedTea",
            "/Game/Animation/Montages/SmartObjects/AM_Exit_Crate_DropTwoHand",
            "/Game/Animation/GASP/Databases/PSD_Unarmed_WalkRelaxed",
            "/Game/Animation/GASP/Databases/PSD_Armed_Rifle_ADS",
            "/Game/Animation/MetaHuman/Combat/MH_Rifle_ADS_AimOffset",
            "/Game/Animation/MetaHuman/Combat/AM_Rifle_FireRecoil_Additive",
            "/Game/Animation/MetaHuman/Combat/AM_CoverLow_PopUpFire",
            "/Game/Animation/MetaHuman/Combat/AM_CoverHigh_PeekLeftFire",
            "/Game/Animation/MetaHuman/Combat/AM_CQC_Jab_L",
            "/Game/Animation/MetaHuman/Combat/AM_CQC_Cross_R",
            "/Game/Animation/MetaHuman/Combat/AM_CQC_Hook_R",
            "/Game/Animation/MetaHuman/Combat/AM_CQC_BlockGuard",
            "/Game/Animation/MetaHuman/Combat/AM_CQC_SlipDodge",
            "/Game/Animation/MetaHuman/Combat/AM_CQC_HitReact_Directional",
            "/Game/Animation/MetaHuman/FacialMoods/PA_MH_Mood_Neutral",
            "/Game/Animation/MetaHuman/FacialMoods/PA_MH_Mood_Cheerful",
            "/Game/Animation/MetaHuman/FacialMoods/PA_MH_Mood_Defensive",
            "/Game/Animation/MetaHuman/FacialMoods/PA_MH_Mood_Angry",
        )
        for asset in expected_present_in_catalog:
            self.assertIn(asset, paths, f"Required asset missing from clip catalog: {asset}")

    def test_02_empty_scan_accounting_and_checklist_conservation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty_dir = Path(tmp) / "EmptyAnimDir"
            empty_dir.mkdir(parents=True, exist_ok=True)
            report = cov.evaluate_clip_coverage(scan_dirs=[empty_dir], content_root=Path(tmp))

        self.assertEqual(report["schema"], "spacegame_gasp_clip_coverage_v1")
        s = report["summary"]
        total = s["total_required_assets"]
        self.assertEqual(s["present"], 0)
        self.assertEqual(s["overall_readiness_pct"], 0.0)
        self.assertGreater(s["missing_epic_fab_gasp"], 0)
        self.assertGreater(s["missing_custom_contextual"], 0)
        self.assertEqual(s["missing_epic_fab_gasp"] + s["missing_custom_contextual"], total)

        vs1 = report["vertical_slice_readiness"]["VS1"]
        vs2 = report["vertical_slice_readiness"]["VS2"]
        self.assertGreater(vs1["total"], 100)
        self.assertGreater(vs2["total"], 30)
        self.assertEqual(vs1["total"] + vs2["total"], total)

        pillar_sum = sum(p["total"] for p in report["pillar_breakdown"].values())
        self.assertEqual(pillar_sum, total)

        checklist_missing_sum = sum(c["missing_count"] for c in report["epic_fab_download_checklist"])
        self.assertEqual(
            checklist_missing_sum,
            total,
            "Checklist pack missing counts must conserve 100% of missing assets with zero leaks",
        )

    def test_03_uasset_and_fbx_detection_and_uasset_precedence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            content_root = Path(tmp) / "Content"
            gasp_dir = content_root / "Animation" / "GASP" / "RawClips" / "Locomotion" / "Walk"
            gasp_dir.mkdir(parents=True, exist_ok=True)
            retarget_dir = content_root / "Animation" / "MetaHuman" / "Retargeted"
            retarget_dir.mkdir(parents=True, exist_ok=True)

            # Create both .fbx and .uasset for A_Walk_Relaxed_Fwd (should prefer .uasset!)
            fbx_file = gasp_dir / "A_Walk_Relaxed_Fwd.fbx"
            uasset_file = gasp_dir / "A_Walk_Relaxed_Fwd.uasset"
            fbx_file.write_bytes(b"FBX_STUB")
            uasset_file.write_bytes(b"UASSET_STUB")

            # Drop-in FBX matched by stem in Retargeted folder (VS1 custom + VS2 combat):
            (retarget_dir / "CA_Sit_Booth_SlideIn.uasset").write_bytes(b"UASSET_STUB")
            (retarget_dir / "PA_MH_Mood_Cheerful.uasset").write_bytes(b"UASSET_STUB")
            (retarget_dir / "MH_Rifle_ADS_AimOffset.fbx").write_bytes(b"FBX_STUB")
            (retarget_dir / "AM_CQC_Jab_L.fbx").write_bytes(b"FBX_STUB")

            report = cov.evaluate_clip_coverage(
                scan_dirs=[content_root / "Animation"],
                content_root=content_root,
            )

        self.assertEqual(report["summary"]["present"], 5)
        self.assertEqual(report["vertical_slice_readiness"]["VS1"]["present"], 3)
        self.assertEqual(report["vertical_slice_readiness"]["VS2"]["present"], 2)
        self.assertGreater(report["vertical_slice_readiness"]["VS1"]["readiness_pct"], 0.0)
        self.assertGreater(report["vertical_slice_readiness"]["VS2"]["readiness_pct"], 0.0)

        by_path = {a["asset_path"]: a for a in report["assets"]}
        walk_rec = by_path["/Game/Animation/GASP/RawClips/Locomotion/Walk/A_Walk_Relaxed_Fwd"]
        self.assertEqual(walk_rec["status"], cov.STATUS_PRESENT)
        self.assertTrue(walk_rec["resolved_disk_path"].endswith(".uasset"))
        self.assertEqual(by_path["/Game/Animation/MetaHuman/Combat/MH_Rifle_ADS_AimOffset"]["status"], cov.STATUS_PRESENT)
        self.assertEqual(by_path["/Game/Animation/MetaHuman/Combat/AM_CQC_Jab_L"]["status"], cov.STATUS_PRESENT)

    def test_04_strict_vs1_cli_gating(self) -> None:
        manifest = json.loads(cov.DEFAULT_MANIFEST_PATH.read_text(encoding="utf-8"))
        combat = json.loads(cov.DEFAULT_COMBAT_SPEC_PATH.read_text(encoding="utf-8"))
        catalog, _ = cov.build_required_clip_catalog(manifest, combat)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            scan_dir = tmp_root / "AllVS1"
            scan_dir.mkdir(parents=True, exist_ok=True)
            out_json = tmp_root / "report.json"

            # Empty directory -> --strict-vs1 must fail with rc=1
            rc_fail = cov.main(["--scan-dirs", str(scan_dir), "--out", str(out_json), "--strict-vs1", "--quiet"])
            self.assertEqual(rc_fail, 1)

            # Populate every VS1 asset as .uasset -> --strict-vs1 must succeed with rc=0 and 100.0%
            for req in catalog:
                if req.vertical_slice == "VS1":
                    (scan_dir / f"{req.asset_name}.uasset").write_bytes(b"UASSET")

            rc_pass = cov.main(["--scan-dirs", str(scan_dir), "--out", str(out_json), "--strict-vs1", "--quiet"])
            self.assertEqual(rc_pass, 0)
            rep = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(rep["vertical_slice_readiness"]["VS1"]["readiness_pct"], 100.0)
            self.assertEqual(rep["vertical_slice_readiness"]["VS1"]["missing_epic_fab_gasp"], 0)
            self.assertEqual(rep["vertical_slice_readiness"]["VS1"]["missing_custom_contextual"], 0)

    def test_05_cli_writes_valid_report_and_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_json = Path(tmp) / "gasp_clip_coverage_report.json"
            rc = cov.main(["--out", str(out_json), "--quiet"])
            self.assertEqual(rc, 0)
            self.assertTrue(out_json.is_file())
            rep = json.loads(out_json.read_text(encoding="utf-8"))
            summary_text = cov.format_console_summary(rep)
            self.assertIn("Vertical Slice 1", summary_text)
            self.assertIn("Vertical Slice 2", summary_text)
            self.assertIn("ACTIONABLE EPIC FAB DOWNLOAD", summary_text)

    def test_06_json_out_alias_env_vars_disk_inventory_and_done_sentinel(self) -> None:
        import os
        import subprocess

        script_path = UNREAL_TOOLS_DIR / "verify_gasp_clip_coverage.py"
        with tempfile.TemporaryDirectory() as tmp:
            out_json = Path(tmp) / "gasp_clip_coverage.json"
            proc = subprocess.run(
                [sys.executable, str(script_path), "--json-out", str(out_json), "-NullRHI"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"--json-out failed:\n{proc.stdout}\n{proc.stderr}")
            self.assertIn("[script] done", proc.stdout)
            self.assertTrue(out_json.is_file())
            rep = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(rep["vertical_slice_readiness"]["VS1"]["total"], 141)
            self.assertEqual(rep["vertical_slice_readiness"]["VS2"]["total"], 43)
            self.assertEqual(rep["summary"]["total_required_assets"], 184)
            inv = rep["disk_uasset_inventory"]
            self.assertIn("gasp_raw_clips", inv)
            self.assertIn("metahuman_retargeted", inv)
            self.assertGreater(inv["mannequin_fallback_anims"]["uasset_count"], 50)

            env_json = Path(tmp) / "env_cov.json"
            proc_env = subprocess.run(
                [sys.executable, str(script_path)],
                cwd=str(REPO_ROOT),
                env={**os.environ, "SPACEGAME_JSON_OUT": str(env_json)},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_env.returncode, 0)
            self.assertIn("[script] done", proc_env.stdout)
            self.assertTrue(env_json.is_file())


if __name__ == "__main__":
    unittest.main()
