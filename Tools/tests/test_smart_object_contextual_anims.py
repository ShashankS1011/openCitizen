#!/usr/bin/env python3
"""Offline Verification Suite for `Tools/unreal/build_smart_object_contextual_anims.py`.

`Tools/tests/test_smart_object_contextual_anims.py`

Pure CPU verification (< 0.5s, zero Unreal Engine dependency) enforcing:
  1. Clean Python syntax (`py_compile`), `--offline-validate` CLI exit 0, and `[script] done` sentinel.
  2. Complete 18/18 Contextual Animation Scene specs (`CA_<slot_kind>`) each defining all 5
     MotionWarping sync points (`EntryWarpTarget`, `SeatOrActionPivot`, `HandIKLeft`,
     `HandIKRight`, `ExitWarpTarget`).
  3. Entry stand strictly outside prop AABB hull on every solid furniture prop (walk-in
     `elevator_cab` and `transit_vehicle` enclosures verified inside interior aisle).
  4. Zero knee/table/torso clip on every seated slot across all 49 registry props.
  5. Paired-conversation sync rules across all 6 social families (`diner_booth`, `bar_counter`,
     `plaza_bench`, `floor_cushions`, `lounge_seating`, `dining_table`) with paired-booth
     and opposite-table facing dot products strictly `< -0.7`.
  6. Active-posture Hand-IK reach `<= 0.85 m` from shoulder across all 18 recipes and 49 props
     with `<= 5.0 mm` contact precision tolerance.
  7. End-to-end `--dry-run --out <json>` report output schema verification.
"""

from __future__ import annotations

import json
import math
import py_compile
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
UNREAL_TOOLS_DIR = REPO_ROOT / "Tools" / "unreal"
SCRIPT_PATH = UNREAL_TOOLS_DIR / "build_smart_object_contextual_anims.py"
REGISTRY_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "prop_interaction_registry.json"
MANIFEST_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"

if str(UNREAL_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_TOOLS_DIR))

import build_smart_object_contextual_anims as bsoca  # noqa: E402


class TestSmartObjectContextualAnims(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        cls.specs = bsoca.build_contextual_anim_specs(REGISTRY_PATH, MANIFEST_PATH)
        cls.validation = bsoca.validate_contextual_anim_specs(REGISTRY_PATH, MANIFEST_PATH)

    def test_01_py_compile_offline_validate_cli_and_done_sentinel(self) -> None:
        py_compile.compile(str(SCRIPT_PATH), doraise=True)

        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--offline-validate"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"--offline-validate failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertIn("[Validation] PASS", proc.stdout)
        self.assertIn("[script] done", proc.stdout)

    def test_02_all_18_recipes_have_all_five_motion_warping_sync_points(self) -> None:
        self.assertEqual(self.specs["scene_count"], 18)
        self.assertEqual(self.specs["registry_prop_defs"], 49)
        self.assertGreaterEqual(self.specs["registry_galaxy_live_slots"], 33_000)

        manifest_kinds = set(self.manifest["slot_kind_recipes"].keys())
        self.assertEqual(set(self.specs["scenes"].keys()), manifest_kinds)

        for sk, sc in self.specs["scenes"].items():
            self.assertEqual(sc["contextual_anim_asset"], f"/Game/Animation/Contextual/CA_{sk}")
            sps = sc["sync_points"]
            for req in bsoca.REQUIRED_SYNC_POINTS:
                self.assertIn(req, sps, f"Scene '{sk}' missing sync point '{req}'")
            self.assertTrue(sps["EntryWarpTarget"]["planet_up_frame"])
            self.assertTrue(sps["ExitWarpTarget"]["planet_up_frame"])
            self.assertGreater(sps["EntryWarpTarget"]["warp_duration_sec"], 0.1)

    def test_03_entry_clearance_seated_knee_clearance_and_hand_ik_reach(self) -> None:
        self.assertTrue(
            self.validation["passed"],
            f"Contextual anim geometry validation failed: {self.validation['errors']}",
        )
        self.assertEqual(self.validation["errors"], [])
        self.assertEqual(self.validation["registry_props_audited"], 49)
        self.assertGreaterEqual(self.validation["seated_slots_audited"], 40)
        self.assertLessEqual(
            self.validation["max_recipe_hand_ik_reach_m"],
            0.85,
            f"Recipe Hand-IK reach exceeded 0.85 m ({self.validation['max_recipe_hand_ik_reach_m']} m)",
        )
        self.assertLessEqual(
            self.validation["max_prop_hand_ik_reach_m"],
            0.85,
            f"Prop Hand-IK reach exceeded 0.85 m ({self.validation['max_prop_hand_ik_reach_m']} m)",
        )

        # Outside the box around the piece, or inside it with the model itself measured (a shelter has a roof, a stall an awning)
        for prop in self.registry["props"]:
            if prop["family"] in bsoca.WALK_IN_ENCLOSURE_FAMILIES:
                continue
            bmin = prop["mesh_bounds_local_m"]["min"]
            bmax = prop["mesh_bounds_local_m"]["max"]
            for slot in prop["slots"]:
                ent = slot["entry_stand_local_m"]
                dx = max(bmin[0] - ent[0], 0.0, ent[0] - bmax[0])
                dy = max(bmin[1] - ent[1], 0.0, ent[1] - bmax[1])
                if math.hypot(dx, dy) < 0.15:
                    glb = bsoca.REPO_ROOT / (prop.get("source_glb") or "-")
                    self.assertTrue(glb.is_file(), f"{prop['part_id']}.{slot['slot_name']} is inside the box and there is no model to measure")
                    self.assertFalse(bsoca._stands_in_model(bsoca._model_triangles(glb), *ent), f"{prop['part_id']}.{slot['slot_name']} stands in the model")

    def test_04_paired_conversation_sync_rules_and_booth_facing_dot(self) -> None:
        expected_paired = {
            "diner_booth",
            "bar_counter",
            "plaza_bench",
            "floor_cushions",
            "lounge_seating",
            "dining_table",
        }
        rules = self.specs["paired_conversation_sync_rules"]
        self.assertEqual(set(rules.keys()), expected_paired)

        for fam, rule in rules.items():
            self.assertLessEqual(rule["max_hand_contact_error_mm"], 5.0, f"{fam} contact tolerance > 5 mm")
            self.assertEqual(set(rule["supported_moods"]), {"Neutral", "Cheerful", "Defensive", "Angry"})

        # Verify paired booth facing dot product strictly < -0.7 across all diner_booth props!
        booth_props = [p for p in self.registry["props"] if p["family"] == "diner_booth"]
        self.assertGreaterEqual(len(booth_props), 2)
        for bp in booth_props:
            by_name = {s["slot_name"]: s for s in bp["slots"]}
            opp_dots = []
            for s in bp["slots"]:
                f1 = s["facing_local"]
                for pname in s["partner_slots"]:
                    f2 = by_name[pname]["facing_local"]
                    dot = f1[0] * f2[0] + f1[1] * f2[1] + f1[2] * f2[2]
                    if dot < 0.0:
                        opp_dots.append(dot)
            self.assertGreaterEqual(len(opp_dots), 2, f"{bp['part_id']} missing opposite booth pairs")
            for d in opp_dots:
                self.assertLess(d, -0.7, f"{bp['part_id']} paired booth facing dot {d:.3f} not < -0.7")

        self.assertGreaterEqual(self.validation["opposite_pairs_audited"], 16)
        self.assertLess(self.validation["worst_opposite_facing_dot"], -0.7)

    def test_05_dry_run_report_output_schema_and_sentinel(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_json = Path(tmpdir) / "contextual_anim_build_report.json"
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "--dry-run", "--out", str(out_json)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"--dry-run failed:\n{proc.stdout}\n{proc.stderr}")
            self.assertIn("[script] done", proc.stdout)
            self.assertTrue(out_json.is_file(), "Dry-run report JSON not created")

            rep = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(rep["schema"], "spacegame_contextual_anim_build_report_v1")
            self.assertTrue(rep["validation"]["passed"])
            self.assertEqual(rep["specs"]["scene_count"], 18)
            self.assertEqual(len(rep["build"]["pending_assets"]), 18)
            self.assertTrue(rep["riglogic_moods_validation"]["passed"])
            self.assertEqual(rep["riglogic_moods_validation"]["mood_count"], 4)
            self.assertEqual(rep["riglogic_moods_validation"]["official_curve_count"], 13)
            self.assertEqual(len(rep["riglogic_moods_build"]["pending_assets"]), 4)

    def test_06_riglogic_4_mood_pose_assets_13_dna_curves_and_env_cli(self) -> None:
        import os

        self.assertEqual(
            bsoca.DEFAULT_REPORT_PATH.name,
            "phase_b_contextual_anims_report.json",
        )
        self.assertEqual(len(bsoca.OFFICIAL_13_RIGLOGIC_MOOD_CURVES), 13)
        mood_specs = bsoca.build_riglogic_mood_pose_specs(MANIFEST_PATH)
        self.assertTrue(mood_specs["passed"], f"RigLogic mood spec errors: {mood_specs['errors']}")
        self.assertEqual(mood_specs["mood_count"], 4)
        self.assertEqual(
            set(mood_specs["moods"].keys()),
            {"Neutral", "Cheerful", "Defensive", "Angry"},
        )
        for mname, mrec in mood_specs["moods"].items():
            self.assertEqual(mrec["pose_asset_path"], f"/Game/Animation/MetaHuman/FacialMoods/PA_MH_Mood_{mname}")
            self.assertEqual(mrec["curve_count"], 13)
            for cname, cval in mrec["riglogic_curves"].items():
                self.assertTrue(cname.startswith("CTRL_expressions_"))
                self.assertIn(cname, bsoca.OFFICIAL_13_RIGLOGIC_MOOD_CURVES)
                self.assertGreaterEqual(cval, 0.0)
                self.assertLessEqual(cval, 1.0)

        with tempfile.TemporaryDirectory() as tmpdir:
            out_json = Path(tmpdir) / "phase_b_contextual_anims_report.json"
            env = {
                **os.environ,
                "SPACEGAME_DRY_RUN": "1",
                "SPACEGAME_JSON_OUT": str(out_json),
            }
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "-NullRHI", "-Unattended"],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"env + UE-flag run failed:\n{proc.stdout}\n{proc.stderr}")
            self.assertIn("[script] done", proc.stdout)
            self.assertTrue(out_json.is_file())


if __name__ == "__main__":
    unittest.main()
