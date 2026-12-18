#!/usr/bin/env python3
"""Offline Verification Suite for the Phase B MetaHuman + GASP Animation Pipeline Manifest & Scaffolder.

`Tools/tests/test_metahuman_anim_manifest.py`

Pure CPU verification (< 0.5s, zero UE runtime dependency) enforcing:
  1. 100% 1:1 coverage of every `slot_kind` present in `prop_interaction_registry.json`
     (`props[]` + `ship_station_bindings.slot_templates`) plus `sit_turret_gunner`, and
     100% coverage of all 24 prop families + 4 ship/bunk station aliases.
  2. Every slot recipe defines valid `entry_warp_sync_point`, `entry_montage_slot`,
     `loop_pose_variants[]`, `exit_montage_slot`, canonical `hand_ik_mode`,
     `foot_lock_mode`, `look_at_target`, and valid `conversation_moods`.
  3. All 4 RigLogic conversation moods (`Neutral`, `Cheerful`, `Defensive`, `Angry`) have
     normalized `[0.0, 1.0]` RigLogic facial curve weights and matching posture polarity.
  4. All 16 required locomotion, prop-carry, seated, and combat overlays map cleanly to
     GASP `PoseSearchSchema` / `PoseSearchDatabase` / `ChooserTable` channels, `spine_02`
     upper-body layered blend bone, clip tags, and Epic Fab import paths.
  5. `SpaceGame.uproject` plugin audit accuracy for UE 5.8.4 Linux Phase B activation.
  6. Valid Python syntax & offline execution of `Tools/unreal/setup_metahuman_animation_pipeline.py`.
"""

from __future__ import annotations

import json
import math
import py_compile
import sys
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"
REGISTRY_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "prop_interaction_registry.json"
UPROJECT_PATH = REPO_ROOT / "SpaceGame.uproject"
SCAFFOLDER_PATH = REPO_ROOT / "Tools" / "unreal" / "setup_metahuman_animation_pipeline.py"

EXPECTED_HAND_IK_MODES = frozenset({
    "Left",
    "Right",
    "TwoHand",
    "DrinkGlass",
    "EatUtensil",
    "KeypadPress",
    "HotasStick",
    "None",
})

EXPECTED_MOODS = ("Neutral", "Cheerful", "Defensive", "Angry")

EXPECTED_16_OVERLAYS = (
    "RelaxedWalk",
    "BriskWalk",
    "Jog",
    "CarryCargoCrateTwoHand",
    "HoldDrinkGlass",
    "ArmedPatrolRifleLow",
    "ArmedAimRifle",
    "CombatCoverLow",
    "CombatCoverHigh",
    "HandToHandGuard",
    "SeatedPilotPrimary",
    "SeatedEngineeringSecondary",
    "SeatedBarDrink",
    "SeatedDinerEat",
    "SeatedTransitIdle",
    "OperateWallPanel",
)

REQUIRED_FAMILIES_AND_STATIONS = (
    "bar_counter",
    "diner_booth",
    "plaza_bench",
    "office_chair",
    "workstation_desk",
    "workbench",
    "console_panel",
    "market_stall",
    "holo_kiosk",
    "door_intercom",
    "cargo_crate",
    "floor_cushions",
    "transit_vehicle",
    "elevator_cab",
    "ship_pilot_seat",
    "ship_engineering_seat",
    "ship_turret_seat",
    "bunk_bed",
)

REQUIRED_UE58_ANIM_PLUGINS = (
    "PoseSearch",
    "MotionTrajectory",
    "MotionWarping",
    "Chooser",
    "IKRig",
    "ControlRig",
    "RigLogic",
    "MetaHumanCoreTech",
)


class TestMetaHumanAnimManifest(unittest.TestCase):
    manifest: dict[str, Any]
    registry: dict[str, Any]
    uproject: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        cls.uproject = json.loads(UPROJECT_PATH.read_text(encoding="utf-8"))

    def test_01_full_one_to_one_slot_kind_and_family_coverage(self) -> None:
        self.assertEqual(self.manifest.get("schema"), "spacegame_metahuman_anim_manifest_v1")

        # Collect EVERY slot_kind and contextual_anim present in prop_interaction_registry.json.
        reg_slot_kinds: set[str] = set()
        reg_anims_by_kind: dict[str, set[str]] = {}
        reg_families: set[str] = set()
        for prop in self.registry["props"]:
            reg_families.add(prop["family"])
            for slot in prop["slots"]:
                sk = slot["slot_kind"]
                reg_slot_kinds.add(sk)
                reg_anims_by_kind.setdefault(sk, set()).add(slot["contextual_anim"])
        for tpl in self.registry["ship_station_bindings"]["slot_templates"].values():
            sk = tpl["slot_kind"]
            reg_slot_kinds.add(sk)
            reg_anims_by_kind.setdefault(sk, set()).add(tpl["contextual_anim"])

        recipes = self.manifest["slot_kind_recipes"]
        missing_kinds = sorted(k for k in reg_slot_kinds if k not in recipes)
        self.assertEqual(missing_kinds, [], f"Manifest missing registry slot_kinds: {missing_kinds}")
        self.assertIn("sit_turret_gunner", recipes, "Manifest missing ship_turret_seat recipe (sit_turret_gunner)")

        # Every contextual_anim referenced in prop_interaction_registry.json must appear in its recipe.
        for sk, expected_anims in reg_anims_by_kind.items():
            recipe_anims = set(recipes[sk]["contextual_anim_assets"])
            missing_ca = sorted(expected_anims - recipe_anims)
            self.assertEqual(missing_ca, [], f"Recipe '{sk}' missing contextual_anim_assets: {missing_ca}")

        # Verify 100% coverage of all 24 registry prop families + required station aliases.
        fam_map = self.manifest["prop_family_to_slot_kinds"]
        for fam in sorted(reg_families | set(REQUIRED_FAMILIES_AND_STATIONS)):
            self.assertIn(fam, fam_map, f"prop_family_to_slot_kinds missing '{fam}'")
            self.assertGreaterEqual(len(fam_map[fam]), 1, f"Family '{fam}' maps to zero slot_kinds")
            for sk in fam_map[fam]:
                self.assertIn(sk, recipes, f"Family '{fam}' references unknown slot_kind '{sk}'")

    def test_02_every_slot_recipe_structure_and_hand_ik_modes(self) -> None:
        self.assertEqual(set(self.manifest["allowed_hand_ik_modes"]), EXPECTED_HAND_IK_MODES)
        overlay_ids = {o["overlay_id"] for o in self.manifest["locomotion_and_combat_overlays"]}
        mood_keys = set(self.manifest["conversation_mood_presets"].keys())

        recipes = self.manifest["slot_kind_recipes"]
        self.assertGreaterEqual(len(recipes), 18)

        for key, rec in recipes.items():
            self.assertEqual(rec["slot_kind"], key)
            self.assertTrue(rec["entry_warp_sync_point"], f"{key} missing entry_warp_sync_point")
            self.assertTrue(rec["entry_montage_slot"], f"{key} missing entry_montage_slot")
            self.assertTrue(rec["entry_montage_asset"].startswith("/Game/Animation/"), f"{key} bad entry_montage_asset")
            self.assertGreaterEqual(len(rec["loop_pose_variants"]), 2, f"{key} needs >= 2 loop_pose_variants")
            for lp in rec["loop_pose_variants"]:
                self.assertTrue(lp.startswith("/Game/Animation/"), f"{key} bad loop variant path: {lp}")
            self.assertTrue(rec["exit_montage_slot"], f"{key} missing exit_montage_slot")
            self.assertTrue(rec["exit_montage_asset"].startswith("/Game/Animation/"), f"{key} bad exit_montage_asset")
            self.assertIn(rec["hand_ik_mode"], EXPECTED_HAND_IK_MODES, f"{key} invalid hand_ik_mode")
            self.assertTrue(rec["foot_lock_mode"], f"{key} missing foot_lock_mode")
            self.assertTrue(rec["look_at_target"], f"{key} missing look_at_target")
            self.assertGreaterEqual(len(rec["conversation_moods"]), 1, f"{key} missing conversation_moods")
            for m in rec["conversation_moods"]:
                self.assertIn(m, mood_keys, f"{key} references unknown mood '{m}'")
            ub = rec.get("upper_body_overlay")
            if ub is not None:
                self.assertIn(ub, overlay_ids, f"{key} references unknown upper_body_overlay '{ub}'")

    def test_03_all_four_moods_and_riglogic_weight_ranges(self) -> None:
        presets = self.manifest["conversation_mood_presets"]
        self.assertEqual(set(presets.keys()), set(EXPECTED_MOODS))

        for mood_name in EXPECTED_MOODS:
            preset = presets[mood_name]
            self.assertEqual(preset["mood"], mood_name)
            self.assertTrue(preset["facial_pose_asset"].startswith("/Game/Animation/"))
            self.assertGreaterEqual(len(preset["upper_body_gesture_montages"]), 2)

            summary = preset["summary_curves"]
            for cname, val in summary.items():
                self.assertIsInstance(val, (int, float), f"{mood_name}.{cname} not numeric")
                self.assertTrue(math.isfinite(val), f"{mood_name}.{cname} not finite")
                self.assertGreaterEqual(val, 0.0, f"{mood_name}.{cname} < 0.0")
                self.assertLessEqual(val, 1.0, f"{mood_name}.{cname} > 1.0")

            rig_curves = preset["riglogic_curves"]
            self.assertGreaterEqual(len(rig_curves), 10, f"{mood_name} needs comprehensive RigLogic facial curves")
            for cname, val in rig_curves.items():
                self.assertTrue(cname.startswith("CTRL_expressions_"), f"{mood_name} curve '{cname}' not RigLogic CTRL_expressions_*")
                self.assertIsInstance(val, (int, float), f"{mood_name}.{cname} not numeric")
                self.assertTrue(math.isfinite(val), f"{mood_name}.{cname} not finite")
                self.assertGreaterEqual(val, 0.0, f"{mood_name}.{cname} < 0.0")
                self.assertLessEqual(val, 1.0, f"{mood_name}.{cname} > 1.0")

            posture = preset["posture_targets"]
            self.assertGreaterEqual(posture["head_tilt_deg"], -15.0)
            self.assertLessEqual(posture["head_tilt_deg"], 15.0)
            self.assertGreaterEqual(posture["spine_lean_deg"], -12.0)
            self.assertLessEqual(posture["spine_lean_deg"], 12.0)
            self.assertGreaterEqual(posture["blink_rate_scale"], 0.5)
            self.assertLessEqual(posture["blink_rate_scale"], 1.8)

        # Verify emotional polarity matches C++ FSpaceSmartObjectRegistry::GetMoodCurves()
        self.assertGreater(
            presets["Cheerful"]["summary_curves"]["mouth_smile"],
            presets["Neutral"]["summary_curves"]["mouth_smile"],
        )
        self.assertGreater(
            presets["Angry"]["summary_curves"]["brow_furrow"],
            presets["Defensive"]["summary_curves"]["brow_furrow"],
        )
        self.assertGreater(
            presets["Defensive"]["summary_curves"]["arm_cross_weight"],
            presets["Neutral"]["summary_curves"]["arm_cross_weight"],
        )
        self.assertLess(presets["Defensive"]["posture_targets"]["spine_lean_deg"], 0.0)
        self.assertGreater(presets["Angry"]["posture_targets"]["spine_lean_deg"], 0.0)

    def test_04_all_sixteen_locomotion_carry_and_combat_overlays(self) -> None:
        overlays = self.manifest["locomotion_and_combat_overlays"]
        overlay_ids = [o["overlay_id"] for o in overlays]
        self.assertEqual(len(overlays), 16, f"Expected exactly 16 overlays, got {len(overlays)}")
        self.assertEqual(len(set(overlay_ids)), 16, "Duplicate overlay_id detected")
        self.assertEqual(set(overlay_ids), set(EXPECTED_16_OVERLAYS))

        for ov in overlays:
            oid = ov["overlay_id"]
            self.assertTrue(ov["pose_search_schema"].startswith("/Game/Animation/GASP/"), f"{oid} bad schema path")
            self.assertTrue(ov["pose_search_database"].startswith("/Game/Animation/GASP/"), f"{oid} bad db path")
            self.assertTrue(ov["chooser_table"].startswith("/Game/Animation/GASP/"), f"{oid} bad chooser path")
            self.assertEqual(ov["layered_blend_bone"], "spine_02", f"{oid} must layer at spine_02")
            bw = ov["upper_body_blend_weight"]
            self.assertGreaterEqual(bw, 0.0, f"{oid} blend weight < 0")
            self.assertLessEqual(bw, 1.0, f"{oid} blend weight > 1")
            self.assertGreater(ov["inertialization_sec"], 0.05)
            self.assertLessEqual(ov["inertialization_sec"], 0.50)
            self.assertIn(ov["hand_ik_mode"], EXPECTED_HAND_IK_MODES, f"{oid} invalid hand_ik_mode")
            self.assertGreaterEqual(len(ov["gasp_clip_tags"]), 2, f"{oid} needs >= 2 gasp_clip_tags")
            self.assertGreaterEqual(len(ov["expected_gasp_import_paths"]), 2, f"{oid} needs expected import paths")
            for ipath in ov["expected_gasp_import_paths"]:
                self.assertTrue(ipath.startswith("/Game/Animation/"), f"{oid} bad import path: {ipath}")
            channels = ov["chooser_channels"]
            for ch in ("gait", "stance", "carry_mode", "combat_state", "seated_mode"):
                self.assertIn(ch, channels, f"{oid} missing chooser channel '{ch}'")

    def test_05_uproject_plugin_documentation_matches_live_uproject(self) -> None:
        live_enabled = {
            str(p["Name"])
            for p in self.uproject.get("Plugins", [])
            if p.get("Enabled", False)
        }
        doc_enabled = set(self.manifest["uproject_plugins"]["currently_enabled_in_uproject"])
        self.assertEqual(
            doc_enabled,
            live_enabled,
            "Manifest currently_enabled_in_uproject drifted from SpaceGame.uproject",
        )

        req_names = {
            str(p["name"])
            for p in self.manifest["uproject_plugins"]["required_for_phase_b_linux_ue58"]
        }
        for pname in REQUIRED_UE58_ANIM_PLUGINS:
            self.assertIn(pname, req_names, f"Required Phase B UE 5.8 plugin '{pname}' missing from manifest")

    def test_06_scaffolder_syntax_and_offline_audit_execution(self) -> None:
        # 1. Verify valid Python syntax via py_compile.
        py_compile.compile(str(SCAFFOLDER_PATH), doraise=True)

        # 2. Import and run offline audit end-to-end without requiring Unreal Editor.
        unreal_tools_dir = str(SCAFFOLDER_PATH.parent)
        if unreal_tools_dir not in sys.path:
            sys.path.insert(0, unreal_tools_dir)
        import setup_metahuman_animation_pipeline as smap  # noqa: E402

        report = smap.run_pipeline_audit(create_folders=False)
        self.assertEqual(report["schema"], "spacegame_metahuman_anim_audit_report_v1")
        self.assertEqual(report["readiness"]["missing_registry_slot_kinds"], [])
        self.assertEqual(report["readiness"]["overlays_total"], 16)
        self.assertEqual(report["readiness"]["mood_presets_total"], 4)
        self.assertGreaterEqual(report["readiness"]["metahuman_cast_roles_total"], 26)
        self.assertGreaterEqual(report["plugins"]["phase_b_required_total"], 8)
        self.assertGreater(report["content_scan"]["per_root_asset_counts"]["/Game/Characters"], 0)


if __name__ == "__main__":
    unittest.main()
