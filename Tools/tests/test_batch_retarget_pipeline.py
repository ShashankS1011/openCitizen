#!/usr/bin/env python3
"""Offline Verification Suite for `Tools/unreal/batch_retarget_animation_pack.py`.

`Tools/tests/test_batch_retarget_pipeline.py`

Pure CPU verification (< 0.5 s, zero Unreal Engine dependency) enforcing:
  1. Clean compilation (`py_compile`) & CLI exit 0 across `--offline-validate`, `--dry-run`,
     and `--emit-template` round-trips for all 3 starter packs (`gasp`, `kubold_rifle_cover`,
     `mixamo_living_world`).
  2. Strict manifest schema validation (pack_id, source_skeleton, category, stance, duplicate
     targets, unknown PSDs, invalid montage slots, and mandatory finger preservation).
  3. Canonical ergonomic profile validation directly against
     `Content/Animation/SmartObjects/ergonomic_standards.json` (16 deg rake / +0.30 m HOTAS,
     0.52 m crew bunk, 0.48 m chair / 0.76 m desk, 1.12 m keypad, HandGrip_R weapon frame).
  4. Multi-skeleton 18-chain IK Rig & Retargeter invariants across `UE5_Manny`
     (`RTG_Lyra_To_MetaHuman`), `UE4_Mannequin`, and `Mixamo` with zero finger clobbering.
  5. Deterministic PoseSearchDatabase (`PSD_*`) routing across all 11 canonical databases.
  6. Offline `--dry-run` retarget batch planning, FBX staging, idempotent skip vs `--overwrite`,
     montage planning, and AnimGym 18 FPS preview manifest generation (`Saved/AnimGym/`).
"""

from __future__ import annotations

import copy
import json
import py_compile
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
UNREAL_TOOLS_DIR = REPO_ROOT / "Tools" / "unreal"
SCRIPT_PATH = UNREAL_TOOLS_DIR / "batch_retarget_animation_pack.py"
ERGONOMIC_STANDARDS_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "ergonomic_standards.json"

if str(UNREAL_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_TOOLS_DIR))

import batch_retarget_animation_pack as brp  # noqa: E402


class TestBatchRetargetPipeline(unittest.TestCase):
    def test_01_py_compile_and_starter_pack_cli_exit_zero(self) -> None:
        py_compile.compile(str(SCRIPT_PATH), doraise=True)

        for pack_key in ("gasp", "kubold_rifle_cover", "mixamo_living_world"):
            for flag in ("--offline-validate", "--dry-run"):
                proc = subprocess.run(
                    [sys.executable, str(SCRIPT_PATH), "--starter-pack", pack_key, flag],
                    cwd=str(REPO_ROOT),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(
                    proc.returncode,
                    0,
                    f"{pack_key} {flag} failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
                )
                if flag == "--offline-validate":
                    self.assertIn("[Validation PASS]", proc.stdout)
                    self.assertIn("fingers_preserved=True", proc.stdout)
                else:
                    self.assertIn("[Dry-Run]", proc.stdout)
                    self.assertIn("animgym_18fps_clips=", proc.stdout)

        # GASP starter pack references 100% real staged raw .uasset clips on disk.
        gasp_disk = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_PATH),
                "--starter-pack",
                "gasp",
                "--offline-validate",
                "--require-sources-on-disk",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(gasp_disk.returncode, 0, f"GASP disk check failed:\n{gasp_disk.stdout}\n{gasp_disk.stderr}")

    def test_02_emit_template_roundtrip_and_cli_manifest_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            manifest_file = tmp / "kubold_cover.json"
            animgym_file = tmp / "animgym_preview.json"
            psd_file = tmp / "psd_manifest.json"
            report_file = tmp / "report.json"

            emit_proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "--emit-template", "kubold_rifle_cover", "--out", str(manifest_file)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(emit_proc.returncode, 0, emit_proc.stderr)
            self.assertTrue(manifest_file.is_file())

            run_proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_PATH),
                    "--manifest",
                    str(manifest_file),
                    "--dry-run",
                    "--animgym-out",
                    str(animgym_file),
                    "--psd-out",
                    str(psd_file),
                    "--report-out",
                    str(report_file),
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(run_proc.returncode, 0, f"STDOUT:\n{run_proc.stdout}\nSTDERR:\n{run_proc.stderr}")

            for out_file in (animgym_file, psd_file, report_file):
                self.assertTrue(out_file.is_file(), f"Missing output artifact: {out_file}")

            animgym = json.loads(animgym_file.read_text(encoding="utf-8"))
            self.assertEqual(animgym["schema"], brp.ANIMGYM_PREVIEW_SCHEMA)
            self.assertEqual(animgym["capture_fps"], 18)
            self.assertEqual(animgym["frames_per_clip"], 18)
            self.assertEqual(animgym["output_root"], "Saved/AnimGym/kubold_rifle_cover_pro")
            self.assertGreaterEqual(animgym["clip_count"], 10)
            self.assertIn("--fps 18", animgym["stitch_command"])

            psd_manifest = json.loads(psd_file.read_text(encoding="utf-8"))
            self.assertEqual(psd_manifest["schema"], brp.PSD_MANIFEST_SCHEMA)
            self.assertIn("PSD_Combat_CoverHigh", psd_manifest["databases"])
            self.assertIn("PSD_Combat_CoverLow", psd_manifest["databases"])
            self.assertIn("PSD_Armed_Rifle_LowReady", psd_manifest["databases"])

            report = json.loads(report_file.read_text(encoding="utf-8"))
            self.assertEqual(report["mode"], "dry_run")
            self.assertEqual(report["errors"], [])

    def test_03_ergonomic_standards_validation_and_canonical_metrics(self) -> None:
        standards = brp.load_ergonomic_standards(ERGONOMIC_STANDARDS_PATH)
        index = brp.build_ergonomic_profile_index(standards)

        # Every canonical archetype in ergonomic_standards.json must resolve cleanly.
        required_archetypes = (
            "ship_pilot_hotas",
            "seated_dining_office_booth",
            "seated_bar_stool",
            "seated_floor_cushion",
            "bed_and_crew_bunk",
            "standing_console_intercom_workbench",
            "weapons_rifle_and_pistol",
        )
        for arch in required_archetypes:
            self.assertIn(arch, index, f"Missing canonical archetype in index: {arch}")
            self.assertFalse(index[arch]["exempt"])

        # Exact ergonomic invariants verified against ergonomic_standards.json.
        self.assertAlmostEqual(index["ship_pilot_hotas"]["canonical_metrics"]["backrest_rake_deg"], 16.0)
        self.assertAlmostEqual(index["ship_pilot_hotas"]["canonical_metrics"]["hotas_pedestal_forward_offset_m"], 0.30)
        self.assertAlmostEqual(index["bed_and_crew_bunk"]["canonical_metrics"]["mattress_surface_z_m"], 0.52)
        self.assertAlmostEqual(index["seated_dining_office_booth"]["canonical_metrics"]["seat_pan_z_m"], 0.48)
        self.assertAlmostEqual(index["seated_dining_office_booth"]["canonical_metrics"]["table_or_desk_top_z_m"], 0.76)
        self.assertAlmostEqual(index["standing_console_intercom_workbench"]["canonical_metrics"]["keypad_button_intercom_z_m"], 1.12)
        self.assertEqual(index["weapons_rifle_and_pistol"]["canonical_metrics"]["attach_socket"], "HandGrip_R")

        # Slot kinds also resolve to their parent archetype.
        self.assertEqual(index["sit_pilot_helm"]["archetype_id"], "ship_pilot_hotas")
        self.assertEqual(index["sit_diner_booth"]["archetype_id"], "seated_dining_office_booth")
        self.assertEqual(index["lie_bunk_sleep"]["archetype_id"], "bed_and_crew_bunk")
        self.assertEqual(index["stand_workbench_repair"]["archetype_id"], "standing_console_intercom_workbench")
        self.assertEqual(index["weapon_rifle"]["archetype_id"], "weapons_rifle_and_pistol")
        self.assertTrue(index["stand_crate_pickup_drop"]["exempt"])

        # Negative test: unknown ergonomic_profile must fail manifest validation.
        bad_raw = copy.deepcopy(brp.STARTER_PACK_TEMPLATES["mixamo_living_world"])
        bad_raw["clips"][0]["ergonomic_profile"] = "nonexistent_chair_profile_xyz"
        res = brp.validate_pack_manifest(brp.parse_pack_manifest_dict(bad_raw))
        self.assertFalse(res["valid"])
        self.assertTrue(any("ergonomic_profile" in e for e in res["errors"]))

    def test_04_manifest_validation_guards_and_finger_preservation_law(self) -> None:
        # 1. Attempting to disable finger preservation must ALWAYS be rejected.
        bad_fingers = copy.deepcopy(brp.STARTER_PACK_TEMPLATES["kubold_rifle_cover"])
        bad_fingers["clips"][0]["preserve_fingers"] = False
        res = brp.validate_pack_manifest(brp.parse_pack_manifest_dict(bad_fingers))
        self.assertFalse(res["valid"])
        self.assertTrue(any("preserve_fingers" in e for e in res["errors"]))

        # 2. Duplicate target_name (even with/without MH_ prefix) must be rejected.
        dup_raw = copy.deepcopy(brp.STARTER_PACK_TEMPLATES["gasp"])
        dup_raw["clips"][1]["target_name"] = dup_raw["clips"][0]["target_name"].removeprefix("MH_")
        res_dup = brp.validate_pack_manifest(brp.parse_pack_manifest_dict(dup_raw))
        self.assertFalse(res_dup["valid"])
        self.assertTrue(any("duplicate target_name" in e for e in res_dup["errors"]))

        # 3. Unknown source_skeleton & unknown category must be rejected.
        bad_skel = copy.deepcopy(brp.STARTER_PACK_TEMPLATES["gasp"])
        bad_skel["source_skeleton"] = "Biped_999"
        bad_skel["category"] = "underwater_ballet"
        res_skel = brp.validate_pack_manifest(brp.parse_pack_manifest_dict(bad_skel))
        self.assertFalse(res_skel["valid"])
        self.assertTrue(any("source_skeleton" in e for e in res_skel["errors"]))
        self.assertTrue(any("category" in e for e in res_skel["errors"]))

        # 4. Unknown PSD database name & invalid montage slot must be rejected.
        bad_route = copy.deepcopy(brp.STARTER_PACK_TEMPLATES["kubold_rifle_cover"])
        bad_route["clips"][0]["register_psd"] = "PSD_Bogus_Database"
        bad_route["clips"][0]["create_montage"] = "FakeSlot.BadName"
        res_route = brp.validate_pack_manifest(brp.parse_pack_manifest_dict(bad_route))
        self.assertFalse(res_route["valid"])
        self.assertTrue(any("PoseSearchDatabase" in e for e in res_route["errors"]))
        self.assertTrue(any("montage slot" in e for e in res_route["errors"]))

    def test_05_multi_skeleton_18_chains_and_calibrated_rtg_mapping(self) -> None:
        # UE5_Manny MUST use our proven calibrated RTG_Lyra_To_MetaHuman.
        self.assertEqual(
            brp.SKELETON_PROFILES["UE5_Manny"]["retargeter_path"],
            "/Game/Animation/Retargeting/RTG_Lyra_To_MetaHuman",
        )
        self.assertEqual(brp.normalize_source_skeleton("lyra_mannequin"), "UE5_Manny")
        self.assertEqual(brp.normalize_source_skeleton("ue4"), "UE4_Mannequin")
        self.assertEqual(brp.normalize_source_skeleton("mixamo_fbx"), "Mixamo")

        for skel_key in brp.VALID_SOURCE_SKELETONS:
            prof = brp.SKELETON_PROFILES[skel_key]
            chains = prof["chains"]
            self.assertEqual(len(chains), 18, f"{skel_key} must define exact 18 IK Rig chains")
            chain_map = {c["chain_name"]: c for c in chains}
            for finger_chain in brp.FINGER_CHAIN_NAMES:
                self.assertIn(finger_chain, chain_map, f"{skel_key} missing finger chain {finger_chain}")
                self.assertEqual(chain_map[finger_chain]["solver_mode"], "FK")
                self.assertEqual(chain_map[finger_chain]["translation_mode"], "None")
                self.assertEqual(chain_map[finger_chain]["blend_to_source"], 0.0)
            self.assertTrue(prof["reference_pose_calibration"]["preserve_authored_fingers"])

        # Bone translation policy must preserve root motion & IK effectors while keeping skeleton bone lengths.
        self.assertEqual(brp.BONE_TRANSLATION_RETARGET_POLICY["root"], "Animation")
        self.assertEqual(brp.BONE_TRANSLATION_RETARGET_POLICY["pelvis"], "AnimationScaled")
        self.assertEqual(brp.BONE_TRANSLATION_RETARGET_POLICY["ik_hand_gun"], "Animation")
        self.assertEqual(brp.BONE_TRANSLATION_RETARGET_POLICY["default_other_bones"], "Skeleton")

    def test_06_deterministic_psd_routing_covers_all_11_canonical_databases(self) -> None:
        self.assertEqual(len(brp.CANONICAL_DATABASE_TO_SCHEMA), 11)

        probes = [
            ("living", "unarmed_walk", "MH_City_Walk_Casual", True, "PSD_Unarmed_WalkRelaxed"),
            ("traversal", "unarmed", "MH_Brisk_Step", True, "PSD_Unarmed_WalkBrisk"),
            ("traversal", "unarmed_jog", "MH_Vault_Run", True, "PSD_Unarmed_JogSprint"),
            ("living", "carry_crate", "MH_Crate_Walk", True, "PSD_Carry_CargoCrate"),
            ("living", "seated_social", "MH_Sit_Dining", True, "PSD_Seated_CivilianSocial"),
            ("cockpit", "seated_pilot", "MH_Pilot_HOTAS", True, "PSD_Seated_ShipCrew"),
            ("patrol", "rifle_low_ready", "MH_Rifle_Patrol_Walk", True, "PSD_Armed_Rifle_LowReady"),
            ("patrol", "rifle_ads", "MH_Rifle_ADS_Strafe", True, "PSD_Armed_Rifle_ADS"),
            ("cover", "cover_low", "MH_CoverLow_Move", True, "PSD_Combat_CoverLow"),
            ("cover", "cover_high", "MH_CoverHigh_Move", True, "PSD_Combat_CoverHigh"),
            ("patrol", "cqc", "MH_CQC_Guard", True, "PSD_Combat_UnarmedCQC"),
            ("living", "seated_social", "MH_OneShot_Drink", False, None),
        ]

        routed_psds: set[str] = set()
        for category, stance, target_name, reg_psd, expected in probes:
            actual = brp.resolve_target_psd(category, stance, target_name, reg_psd)
            self.assertEqual(actual, expected, f"Routing mismatch for {(category, stance, target_name)}")
            if actual is not None:
                routed_psds.add(actual)
                self.assertIn(actual, brp.CANONICAL_DATABASE_TO_SCHEMA)

        # Verify all 11 canonical PoseSearchDatabases are reachable through routing.
        self.assertEqual(routed_psds, set(brp.CANONICAL_DATABASE_TO_SCHEMA.keys()))

    def test_07_offline_dry_run_planning_idempotency_fbx_and_animgym(self) -> None:
        mixamo_manifest = brp.get_starter_pack_manifest("mixamo_living_world")

        # 1. Full plan with nothing existing yet.
        plan_fresh = brp.plan_pack_ingestion(
            mixamo_manifest,
            overwrite=False,
            batch_size=5,
            existing_target_checker=lambda _pkg: False,
        )
        self.assertEqual(plan_fresh["queued_count"], len(mixamo_manifest.clips))
        self.assertEqual(plan_fresh["skipped_existing_count"], 0)
        self.assertEqual(plan_fresh["fbx_import_count"], len(mixamo_manifest.clips))
        self.assertEqual(plan_fresh["batch_count"], 3)  # 12 clips / batch_size 5 -> 3 batches
        self.assertEqual(plan_fresh["retargeter_path"], "/Game/Animation/Retargeting/RTG_Mixamo_To_MetaHuman")

        # Ergonomic metrics must be propagated to AnimGym preview clips (e.g. pilot HOTAS & bunk).
        gym_by_id = {c["clip_id"]: c for c in plan_fresh["animgym_preview_manifest"]["clips"]}
        pilot_clip = gym_by_id["mixamo_living_world_and_ship_ops_mh_mixamo_cockpit_pilothotas_idle"]
        self.assertEqual(pilot_clip["fps"], 18)
        self.assertAlmostEqual(pilot_clip["ergonomic_metrics"]["backrest_rake_deg"], 16.0)
        self.assertAlmostEqual(pilot_clip["ergonomic_metrics"]["hotas_pedestal_forward_offset_m"], 0.30)

        bunk_clip = gym_by_id["mixamo_living_world_and_ship_ops_mh_mixamo_bunk_sleep_supine"]
        self.assertAlmostEqual(bunk_clip["ergonomic_metrics"]["mattress_surface_z_m"], 0.52)

        # 2. Idempotent skip when targets already exist vs forced re-queue with overwrite=True.
        first_target = brp.resolve_clip_target_ue_path(mixamo_manifest, mixamo_manifest.clips[0])
        plan_skip = brp.plan_pack_ingestion(
            mixamo_manifest,
            overwrite=False,
            existing_target_checker=lambda pkg: pkg == first_target,
        )
        self.assertEqual(plan_skip["skipped_existing_count"], 1)
        self.assertEqual(plan_skip["queued_count"], len(mixamo_manifest.clips) - 1)

        plan_overwrite = brp.plan_pack_ingestion(
            mixamo_manifest,
            overwrite=True,
            existing_target_checker=lambda pkg: pkg == first_target,
        )
        self.assertEqual(plan_overwrite["skipped_existing_count"], 0)
        self.assertEqual(plan_overwrite["queued_count"], len(mixamo_manifest.clips))


if __name__ == "__main__":
    unittest.main()
