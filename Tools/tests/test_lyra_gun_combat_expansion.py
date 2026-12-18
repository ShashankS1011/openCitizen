#!/usr/bin/env python3
"""Offline Verification Suite for `Tools/unreal/retarget_lyra_gun_combat_expansion.py`.

`Tools/tests/test_lyra_gun_combat_expansion.py`

Pure CPU verification (< 0.5s, zero Unreal Engine dependency) enforcing:
  1. Clean Python compilation (`py_compile`) & `--offline-validate` / `--dry-run` CLI exit 0.
  2. Complete, deterministic source -> target manifest covering all 6 gun-combat categories:
     reloading, equip_holster, firing_recoil, cover_crouch, lowered_gun_locomotion, hit_reacts.
  3. Strict zero melee/brawl/fistfight/CQC/emote clips in both manifest and derived unequips,
     plus negative test confirming `validate_manifest()` rejects melee clips if introduced.
  4. 100% of manifest `source_ue_path` entries resolve to real existing `.uasset` files on disk
     under `Content/` (Lyra RawClips & UE5 Mannequin 8-way diagonal gun locomotion).
  5. Idempotent batch planning: skips already-retargeted `MH_*` clips by default, queues all
     missing expansion clips (8-way diagonals, AimOffsets, BlendSpaces, and `AM_MM_*` montages)
     with `AnimSequence` batches scheduled strictly before montages/blendspaces.
"""

from __future__ import annotations

import py_compile
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTENT_DIR = REPO_ROOT / "Content"
UNREAL_TOOLS_DIR = REPO_ROOT / "Tools" / "unreal"
SCRIPT_PATH = UNREAL_TOOLS_DIR / "retarget_lyra_gun_combat_expansion.py"

if str(UNREAL_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_TOOLS_DIR))

import retarget_lyra_gun_combat_expansion as rgc  # noqa: E402


class TestLyraGunCombatExpansion(unittest.TestCase):
    def test_01_py_compile_and_cli_exit_zero(self) -> None:
        py_compile.compile(str(SCRIPT_PATH), doraise=True)

        for flag in ("--offline-validate", "--dry-run"):
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), flag],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"{flag} failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
            )
            if flag == "--offline-validate":
                self.assertIn("[Spec Validation] PASS", proc.stdout)

    def test_02_manifest_schema_uniqueness_and_existing_source_assets(self) -> None:
        validation = rgc.validate_manifest(
            rgc.GUN_COMBAT_MANIFEST,
            derived_unequips=rgc.DERIVED_UNEQUIP_SEQUENCES,
            content_dir=CONTENT_DIR,
            check_source_files_exist=True,
        )
        self.assertTrue(
            validation["valid"],
            f"Manifest validation failed with errors: {validation['errors'][:10]}",
        )
        self.assertEqual(validation["errors"], [])
        self.assertGreaterEqual(len(rgc.GUN_COMBAT_MANIFEST), 400)

        # Verify every single source_ue_path exists on disk and maps cleanly to an MH_* target.
        for spec in rgc.GUN_COMBAT_MANIFEST:
            src_disk = rgc.ue_package_to_disk_path(spec.source_ue_path, content_dir=CONTENT_DIR)
            self.assertTrue(
                src_disk.is_file(),
                f"Manifest references missing source asset on disk: {spec.source_ue_path} -> {src_disk}",
            )
            self.assertTrue(
                spec.target_name.startswith("MH_"),
                f"Retargeted asset name must start with MH_: {spec.target_ue_path}",
            )
            self.assertEqual(
                spec.target_name,
                f"MH_{spec.source_name}",
                f"Expected exact MH_<source_stem> mapping for {spec.source_ue_path}",
            )

    def test_03_zero_melee_or_brawl_clips_and_negative_guard(self) -> None:
        melee_ban_words = (
            "melee",
            "brawl",
            "fist",
            "punch",
            "kick",
            "shove",
            "takedown",
            "grapple",
            "cqc",
            "attack_01",
            "attack_02",
            "attack_03",
            "chargedattack",
            "fingerguns",
            "emote_mw",
        )
        for spec in rgc.GUN_COMBAT_MANIFEST:
            haystack = f"{spec.source_ue_path} {spec.target_ue_path} {spec.usage_role}".lower()
            for word in melee_ban_words:
                self.assertNotIn(
                    word,
                    haystack,
                    f"Forbidden melee/brawl clip '{word}' leaked into manifest: {spec}",
                )

        for dspec in rgc.DERIVED_UNEQUIP_SEQUENCES:
            haystack = f"{dspec.source_retargeted_ue_path} {dspec.target_ue_path} {dspec.usage_role}".lower()
            for word in melee_ban_words:
                self.assertNotIn(word, haystack)

        # Negative test: confirm validate_manifest() catches any melee clip if someone adds one.
        poisoned = (
            *rgc.GUN_COMBAT_MANIFEST,
            rgc.GunCombatClipSpec(
                category="firing_recoil",
                weapon="rifle",
                asset_class="AnimSequence",
                retargeter_profile="lyra_mannequin",
                source_ue_path="/Game/Animation/GASP/RawClips/Combat/CQC/MM_Rifle_Melee",
                target_ue_path="/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Rifle_Melee",
                usage_role="illegal_melee_test",
            ),
        )
        bad_result = rgc.validate_manifest(poisoned, check_source_files_exist=False)
        self.assertFalse(bad_result["valid"])
        self.assertTrue(
            any("melee" in err.lower() for err in bad_result["errors"]),
            f"Expected melee rejection error, got: {bad_result['errors']}",
        )

    def test_04_all_six_required_gun_combat_categories_covered(self) -> None:
        by_target = {s.target_name: s for s in rgc.GUN_COMBAT_MANIFEST}
        derived_targets = {d.target_ue_path.rsplit("/", 1)[-1]: d for d in rgc.DERIVED_UNEQUIP_SEQUENCES}

        # 1. Reloading
        for name in (
            "MH_MM_Rifle_Reload",
            "MH_MM_Pistol_Reload",
            "MH_AM_MM_Rifle_Reload",
            "MH_AM_MM_Pistol_Reload",
        ):
            self.assertIn(name, by_target)
            self.assertEqual(by_target[name].category, "reloading")

        # 2. Equip / Unholster / Holster
        for name in (
            "MH_MM_Rifle_Equip",
            "MH_MM_Pistol_Equip",
            "MH_AM_MM_Generic_Unequip",
            "MH_AM_MM_Rifle_Equip",
            "MH_AM_MM_Pistol_Equip",
        ):
            self.assertIn(name, by_target)
            self.assertEqual(by_target[name].category, "equip_holster")
        self.assertIn("MH_MM_Rifle_Unequip", derived_targets)
        self.assertIn("MH_MM_Pistol_Unequip", derived_targets)

        # 3. Firing & Recoil
        for name in (
            "MH_MM_Rifle_Fire",
            "MH_MM_Pistol_Fire",
            "MH_AM_MM_Rifle_Fire",
            "MH_AM_MM_Pistol_Fire",
            "MH_MM_Rifle_DryFire",
            "MH_MM_Pistol_DryFire",
        ):
            self.assertIn(name, by_target)
            self.assertEqual(by_target[name].category, "firing_recoil")

        # 4. Cover & Crouched Combat (Rifle, Pistol, Unarmed)
        for name in (
            "MH_MM_Rifle_Crouch_Idle",
            "MH_MM_Rifle_Crouch_Walk_Fwd",
            "MH_AO_MM_Rifle_Crouch_Idle",
            "MH_BS_MM_Rifle_Crouch_Walk",
            "MH_MM_Pistol_Crouch_Idle",
            "MH_MM_Pistol_Crouch_Walk_Fwd",
            "MH_MM_Unarmed_Crouch_Idle",
            "MH_MM_Unarmed_Crouch_Walk_Fwd",
        ):
            self.assertIn(name, by_target)
            self.assertEqual(by_target[name].category, "cover_crouch")

        # 5. Lowered-Gun / Patrol Locomotion (Hipfire, ADS, 8-Way Rifle & Pistol, Start/Stop/Pivot)
        for name in (
            "MH_MM_Rifle_Idle_Hipfire",
            "MH_MM_Rifle_Idle_ADS",
            "MH_MM_Rifle_Walk_Fwd",
            "MH_MM_Rifle_Walk_Fwd_Start",
            "MH_MM_Rifle_Walk_Fwd_Stop",
            "MH_MM_Rifle_Walk_Fwd_Pivot",
            "MH_MF_Rifle_Walk_Fwd_Left",
            "MH_MF_Rifle_Walk_Fwd_Right",
            "MH_MF_Rifle_Jog_Fwd_Left",
            "MH_MF_Rifle_Jog_Bwd_Right",
            "MH_MM_Pistol_Idle_Hipfire",
            "MH_MM_Pistol_Walk_Fwd",
            "MH_MF_Pistol_Walk_Fwd_Left",
            "MH_MF_Pistol_Jog_Bwd_Left",
            "MH_AO_MM_Rifle_Idle_ADS",
            "MH_AO_MM_Rifle_Idle_Hipfire",
            "MH_AO_MM_Pistol_Idle_ADS",
        ):
            self.assertIn(name, by_target)
            self.assertEqual(by_target[name].category, "lowered_gun_locomotion")

        # 6. Hit Reactions (Front/Back/Left/Right Light/Med/Heavy)
        for name in (
            "MH_MM_HitReact_Front_Lgt_01",
            "MH_MM_HitReact_Front_Hvy_01",
            "MH_MM_HitReact_Back_Med_01",
            "MH_MM_HitReact_Left_Med_01",
            "MH_MM_HitReact_Right_Med_01",
            "MH_AM_MM_HitReact_Front_Hvy_01",
            "MH_AM_MM_HitReact_Back_Lgt_01",
            "MH_AM_MM_HitReact_Left_Lgt_01",
            "MH_AM_MM_HitReact_Right_Lgt_01",
        ):
            self.assertIn(name, by_target)
            self.assertEqual(by_target[name].category, "hit_reacts")

    def test_05_idempotent_batch_planning_and_execution_order(self) -> None:
        audit = rgc.audit_manifest_disk_status(rgc.GUN_COMBAT_MANIFEST, content_dir=CONTENT_DIR)
        self.assertEqual(audit["missing_source_count"], 0)
        self.assertEqual(
            audit["already_retargeted_count"] + audit["pending_retarget_count"],
            len(rgc.GUN_COMBAT_MANIFEST),
        )

        # Default idempotent plan skips already-retargeted clips.
        batches, summary = rgc.plan_retarget_batches(
            rgc.GUN_COMBAT_MANIFEST,
            overwrite=False,
            content_dir=CONTENT_DIR,
        )
        self.assertEqual(summary["queued_count"], audit["pending_retarget_count"])
        self.assertEqual(summary["skipped_existing"], audit["already_retargeted_count"])

        # AnimSequence batches must be scheduled before AimOffset/BlendSpace/AnimMontage batches.
        order_rank = {
            "AnimSequence": 0,
            "AimOffsetBlendSpace": 1,
            "BlendSpace": 2,
            "AnimMontage": 3,
        }
        ranks = [order_rank[b["asset_class"]] for b in batches]
        self.assertEqual(ranks, sorted(ranks), "AnimSequences must retarget before AO/BS/Montages")

        # Overwrite=True queues the full manifest.
        _all_batches, all_summary = rgc.plan_retarget_batches(
            rgc.GUN_COMBAT_MANIFEST,
            overwrite=True,
            content_dir=CONTENT_DIR,
        )
        self.assertEqual(all_summary["queued_count"], len(rgc.GUN_COMBAT_MANIFEST))
        self.assertEqual(all_summary["skipped_existing"], 0)

        # Dry-run execution returns zero errors.
        report = rgc.run_retarget_expansion(dry_run=True, content_dir=CONTENT_DIR)
        self.assertEqual(report["errors"], [])
        self.assertTrue(report["validation"]["valid"])


if __name__ == "__main__":
    unittest.main()
