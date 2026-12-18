#!/usr/bin/env python3
"""Unit test suite for the NVIDIA Kimodo -> Blender BVH-to-FBX -> UE 5.8 MetaHuman 5-Clip Pipeline.

`Tools/tests/test_kimodo_pipeline.py`

Verifies:
  1. `py_compile` passes cleanly on all 3 pipeline scripts.
  2. `--dry-run` CLI execution exits 0 cleanly on all 3 scripts.
  3. Exact ergonomic height alignment against `Content/Animation/SmartObjects/ergonomic_standards.json`.
  4. Complete SOMA-77 -> MetaHuman chain mapping, alias resolution, bone-translation policy,
     and 18 FPS AnimGym preview manifest emission.
  5. Blender `--`-safe `_parse_args`, BVH unit auto-detection, and cosine loop-blending math.
"""

from __future__ import annotations

import importlib.util
import json
import py_compile
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


REPO_ROOT = Path(__file__).resolve().parents[2]
ERGONOMIC_STANDARDS_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "ergonomic_standards.json"
COMBAT_STANCES_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "combat_cover_and_weapon_stances.json"

KIMODO_SCRIPT = REPO_ROOT / "Tools" / "kimodo" / "generate_kimodo_poc.py"
BLENDER_SCRIPT = REPO_ROOT / "Tools" / "blender" / "convert_soma_bvh_to_fbx.py"
UE_SCRIPT = REPO_ROOT / "Tools" / "unreal" / "retarget_kimodo_soma_to_metahuman.py"

EXPECTED_CLIP_IDS: tuple[str, ...] = (
    "kimodo_rifle_patrol_lowready",
    "kimodo_division_cover_peek",
    "kimodo_diner_seated_drink",
    "kimodo_workbench_wrench_repair",
    "kimodo_bunk_lie_sleep",
)


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


kimodo_mod = _load_module("test_mod_generate_kimodo_poc", KIMODO_SCRIPT)
blender_mod = _load_module("test_mod_convert_soma_bvh_to_fbx", BLENDER_SCRIPT)
ue_mod = _load_module("test_mod_retarget_kimodo_soma_to_metahuman", UE_SCRIPT)


class TestKimodoPipelineCompileAndDryRun(unittest.TestCase):
    """Verifies syntax compilation and `--dry-run` CLI execution across all 3 pipeline stages."""

    def test_py_compile_all_scripts(self) -> None:
        for script_path in (KIMODO_SCRIPT, BLENDER_SCRIPT, UE_SCRIPT):
            self.assertTrue(script_path.is_file(), f"Missing script: {script_path}")
            py_compile.compile(str(script_path), doraise=True)

    def test_dry_run_all_three_scripts_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            kimodo_manifest = tmp_path / "kimodo_manifest.json"
            blender_report = tmp_path / "blender_report.json"
            animgym_manifest = tmp_path / "animgym_preview_kimodo_poc.json"
            ue_report = tmp_path / "ue_report.json"

            # 1. Kimodo generator --dry-run
            p1 = subprocess.run(
                [sys.executable, str(KIMODO_SCRIPT), "--dry-run", "--manifest-out", str(kimodo_manifest)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p1.returncode, 0, f"Kimodo dry-run failed:\n{p1.stdout}\n{p1.stderr}")
            self.assertIn("TEXT_ENCODER_DEVICE=cpu", p1.stdout)
            self.assertTrue(kimodo_manifest.is_file())
            kdoc = json.loads(kimodo_manifest.read_text(encoding="utf-8"))
            self.assertEqual(len(kdoc["clips"]), 5)

            # 2. Blender BVH-to-FBX converter --dry-run
            p2 = subprocess.run(
                [sys.executable, str(BLENDER_SCRIPT), "--dry-run", "--report-out", str(blender_report)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p2.returncode, 0, f"Blender dry-run failed:\n{p2.stdout}\n{p2.stderr}")
            self.assertIn("COSINE_LOOP", p2.stdout)
            self.assertIn("rest_pose_f0=False", p2.stdout)
            self.assertTrue(blender_report.is_file())
            brep = json.loads(blender_report.read_text(encoding="utf-8"))
            self.assertFalse(brep["insert_rest_pose_frame0"])
            self.assertTrue(all(not item["insert_rest_pose_frame0"] for item in brep["plan"]))

            # 3. UE 5.8 SOMA-77 -> MetaHuman retargeter --dry-run
            p3 = subprocess.run(
                [
                    sys.executable,
                    str(UE_SCRIPT),
                    "--dry-run",
                    "--animgym-out",
                    str(animgym_manifest),
                    "--report-out",
                    str(ue_report),
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p3.returncode, 0, f"UE retargeter dry-run failed:\n{p3.stdout}\n{p3.stderr}")
            self.assertIn("[script] done", p3.stdout)
            self.assertTrue(animgym_manifest.is_file())
            self.assertTrue(ue_report.is_file())

            ag = json.loads(animgym_manifest.read_text(encoding="utf-8"))
            self.assertEqual(ag["schema"], "spacegame_animgym_preview_manifest_v1")
            self.assertEqual(ag["capture_fps"], 18)
            self.assertEqual(ag["clip_count"], 5)
            self.assertEqual(
                [c["sequence_ue_path"] for c in ag["clips"]],
                [f"/Game/Animation/MetaHuman/Retargeted/KimodoPoC/MH_{cid}" for cid in EXPECTED_CLIP_IDS],
            )


class TestErgonomicAlignment(unittest.TestCase):
    """Verifies exact ergonomic height alignment against `ergonomic_standards.json`."""

    def test_five_poc_clips_and_durations(self) -> None:
        ids = tuple(c.clip_id for c in kimodo_mod.KIMODO_POC_CLIPS)
        self.assertEqual(ids, EXPECTED_CLIP_IDS)

        by_id = kimodo_mod.KIMODO_POC_CLIPS_BY_ID
        self.assertEqual(by_id["kimodo_rifle_patrol_lowready"].duration_sec, 3.0)
        self.assertEqual(by_id["kimodo_rifle_patrol_lowready"].num_frames, 90)
        self.assertTrue(by_id["kimodo_rifle_patrol_lowready"].loopable)

        for cid in (
            "kimodo_division_cover_peek",
            "kimodo_diner_seated_drink",
            "kimodo_workbench_wrench_repair",
            "kimodo_bunk_lie_sleep",
        ):
            self.assertEqual(by_id[cid].duration_sec, 4.0)
            self.assertEqual(by_id[cid].num_frames, 120)

        self.assertTrue(by_id["kimodo_workbench_wrench_repair"].loopable)
        self.assertFalse(by_id["kimodo_division_cover_peek"].loopable)
        self.assertFalse(by_id["kimodo_diner_seated_drink"].loopable)
        self.assertFalse(by_id["kimodo_bunk_lie_sleep"].loopable)

    def test_exact_ergonomic_heights_against_standards_json(self) -> None:
        standards = json.loads(ERGONOMIC_STANDARDS_PATH.read_text(encoding="utf-8"))
        archetypes = standards["archetypes"]
        by_id = kimodo_mod.KIMODO_POC_CLIPS_BY_ID

        # Diner booth: 0.48 m seat pan / 0.76 m table
        diner = by_id["kimodo_diner_seated_drink"].ergonomic_constraints
        booth_metrics = archetypes["seated_dining_office_booth"]["canonical_metrics"]
        self.assertAlmostEqual(diner["seat_pan_z_m"], booth_metrics["seat_pan_z_m"], places=4)
        self.assertAlmostEqual(diner["table_or_desk_top_z_m"], booth_metrics["table_or_desk_top_z_m"], places=4)

        # Industrial workbench: 0.95 m within canonical 0.94 +/- 0.02 m
        bench = by_id["kimodo_workbench_wrench_repair"].ergonomic_constraints
        bench_arch = archetypes["standing_console_intercom_workbench"]
        bench_canonical = bench_arch["canonical_metrics"]["standing_workbench_top_z_m"]
        bench_tol = bench_arch["tolerances"]["standing_workbench_top_z_m"]
        self.assertLessEqual(abs(bench["workbench_top_z_m"] - bench_canonical), bench_tol + 1e-9)

        # Crew bunk: 0.52 m mattress / 0.62 m pillow top
        bunk = by_id["kimodo_bunk_lie_sleep"].ergonomic_constraints
        bunk_metrics = archetypes["bed_and_crew_bunk"]["canonical_metrics"]
        self.assertAlmostEqual(bunk["mattress_surface_z_m"], bunk_metrics["mattress_surface_z_m"], places=4)
        self.assertAlmostEqual(bunk["pillow_top_z_m"], bunk_metrics["pillow_top_z_m"], places=4)

        # Division low cover: 1.05 m inside canonical [0.85, 1.35] m range
        cover = by_id["kimodo_division_cover_peek"].ergonomic_constraints
        stances = json.loads(COMBAT_STANCES_PATH.read_text(encoding="utf-8"))
        lo, hi = stances["tactical_cover_prop_classifier"]["classification_rules"]["low_cover_effective_height_range_m"]
        self.assertGreaterEqual(cover["low_cover_barrier_height_m"], lo)
        self.assertLessEqual(cover["low_cover_barrier_height_m"], hi)

        # Full validator pass
        result = kimodo_mod.validate_kimodo_poc_specs()
        self.assertTrue(result["valid"], f"Validation errors: {result['errors']}")
        self.assertGreaterEqual(result["ergonomic_checks_total"], 10)
        self.assertEqual(result["ergonomic_checks_passed"], result["ergonomic_checks_total"])

    def test_ergonomic_validator_rejects_bad_height(self) -> None:
        bad_clip = kimodo_mod.KimodoClipSpec(
            clip_id="bad_diner",
            title="Bad Diner",
            prompt="Seated at wrong height.",
            duration_sec=4.0,
            fps=30,
            loopable=False,
            root_motion=False,
            category="living",
            stance="seated_social",
            ergonomic_profile="sit_diner_booth",
            ergonomic_archetype="seated_dining_office_booth",
            animgym_camera="smart_object_3q",
            ergonomic_constraints={
                "seat_pan_z_m": 0.90,  # Way outside 0.48 +/- 0.02
                "table_or_desk_top_z_m": 0.76,
                "hip_to_table_vertical_clearance_m": 0.28,
            },
        )
        res = kimodo_mod.validate_kimodo_poc_specs([bad_clip])
        self.assertFalse(res["valid"])
        self.assertTrue(any("seat_pan_z_m" in e for e in res["errors"]))

    def test_setup_instructions_graceful_when_missing_env(self) -> None:
        fake_env = {
            "ready_for_live_generation": False,
            "missing_requirements": ["kimodo", "HF_TOKEN"],
            "setup_commands": [
                "git clone https://github.com/nv-tlabs/kimodo.git ~/kimodo",
                "export TEXT_ENCODER_DEVICE=cpu",
            ],
        }
        msg = kimodo_mod.format_setup_instructions(fake_env)
        self.assertIn("nv-tlabs/kimodo", msg)
        self.assertIn("TEXT_ENCODER_DEVICE=cpu", msg)


class TestSoma77ToMetaHumanMapping(unittest.TestCase):
    """Verifies SOMA-77 -> MetaHuman chain completeness, alias handling, and bone-translation policy."""

    def test_chain_mapping_completeness_and_policy(self) -> None:
        validation = ue_mod.validate_retarget_spec()
        self.assertTrue(validation["valid"], f"Retarget spec errors: {validation['errors']}")
        self.assertEqual(validation["core_body_chains"], 8)
        self.assertEqual(validation["finger_chains"], 10)
        self.assertTrue(validation["has_root_chain"])
        self.assertEqual(validation["total_chains"], 19)

        # Verify exact bone-translation retargeting policy
        self.assertEqual(ue_mod.resolve_bone_translation_mode("root"), "Animation")
        self.assertEqual(ue_mod.resolve_bone_translation_mode("pelvis"), "AnimationScaled")
        self.assertEqual(ue_mod.resolve_bone_translation_mode("ik_hand_gun"), "Animation")
        self.assertEqual(ue_mod.resolve_bone_translation_mode("ik_foot_l"), "Animation")
        self.assertEqual(ue_mod.resolve_bone_translation_mode("spine_01"), "Skeleton")
        self.assertEqual(ue_mod.resolve_bone_translation_mode("upperarm_l"), "Skeleton")
        self.assertEqual(ue_mod.resolve_bone_translation_mode("thigh_r"), "Skeleton")

        # Verify Foot-Lock on legs
        by_name = {c.chain_name: c for c in ue_mod.SOMA77_TO_METAHUMAN_CHAINS}
        self.assertEqual(by_name["LeftLeg"].solver_mode, "IK_FootLock")
        self.assertEqual(by_name["RightLeg"].solver_mode, "IK_FootLock")
        self.assertEqual(by_name["LeftLeg"].blend_to_source, 1.0)
        self.assertEqual(by_name["RightLeg"].blend_to_source, 1.0)

    def test_runtime_soma77_and_soma30_bone_alias_resolution(self) -> None:
        # Full SOMA-77 skeleton with alternate pinky naming (`LeftHandLittle*`) + `LeftUpLeg`
        soma77_bones = {
            "Root",
            "Hips",
            "Spine1",
            "Spine2",
            "Chest",
            "Neck1",
            "Neck2",
            "Head",
            "LeftShoulder",
            "LeftArm",
            "LeftForeArm",
            "LeftHand",
            "RightShoulder",
            "RightArm",
            "RightForeArm",
            "RightHand",
            "LeftUpLeg",
            "LeftShin",
            "LeftFoot",
            "LeftToeBase",
            "RightUpLeg",
            "RightShin",
            "RightFoot",
            "RightToeBase",
            "LeftHandThumb1",
            "LeftHandThumb3",
            "LeftHandIndex1",
            "LeftHandIndex3",
            "LeftHandMiddle1",
            "LeftHandMiddle3",
            "LeftHandRing1",
            "LeftHandRing3",
            "LeftHandLittle1",
            "LeftHandLittle3",
            "RightHandThumb1",
            "RightHandThumb3",
            "RightHandIndex1",
            "RightHandIndex3",
            "RightHandMiddle1",
            "RightHandMiddle3",
            "RightHandRing1",
            "RightHandRing3",
            "RightHandLittle1",
            "RightHandLittle3",
        }
        resolved_full = ue_mod.resolve_soma_chains_for_bone_set(soma77_bones)
        self.assertEqual(len(resolved_full), 19)
        by_chain = {c["chain_name"]: c for c in resolved_full}
        self.assertEqual(by_chain["LeftLeg"]["soma_start_bone"], "LeftUpLeg")
        self.assertEqual(by_chain["LeftPinky"]["soma_start_bone"], "LeftHandLittle1")
        self.assertEqual(by_chain["RightPinky"]["soma_end_bone"], "RightHandLittle3")

        # Compact SOMA-30 skeleton (no fingers, no Root bone): resolves all 8 core body chains cleanly
        soma30_bones = {
            "Hips",
            "Spine1",
            "Spine2",
            "Chest",
            "Neck1",
            "Head",
            "LeftShoulder",
            "LeftArm",
            "LeftHand",
            "RightShoulder",
            "RightArm",
            "RightHand",
            "LeftLeg",
            "LeftFoot",
            "LeftToeBase",
            "RightLeg",
            "RightFoot",
            "RightToeBase",
        }
        resolved_compact = ue_mod.resolve_soma_chains_for_bone_set(soma30_bones)
        self.assertEqual({c["chain_name"] for c in resolved_compact}, set(ue_mod.CORE_REQUIRED_CHAINS))

    def test_tpose_to_apose_alignment_bone_resolution_and_quat_math(self) -> None:
        soma_bones = [
            "Root",
            "Hips",
            "Spine1",
            "Spine2",
            "Chest",
            "Neck1",
            "Neck2",
            "Head",
            "LeftShoulder",
            "LeftArm",
            "LeftForeArm",
            "LeftHand",
            "RightShoulder",
            "RightArm",
            "RightForeArm",
            "RightHand",
            "LeftLeg",
            "LeftShin",
            "LeftFoot",
            "LeftToeBase",
            "RightLeg",
            "RightShin",
            "RightFoot",
            "RightToeBase",
            "LeftHandIndex1",
        ]
        src_align = ue_mod.resolve_retarget_pose_alignment_bones(soma_bones, side="SOURCE")
        self.assertEqual(
            src_align,
            [
                "Spine1",
                "Spine2",
                "Chest",
                "Neck1",
                "Neck2",
                "LeftShoulder",
                "LeftArm",
                "LeftForeArm",
                "LeftHand",
                "RightShoulder",
                "RightArm",
                "RightForeArm",
                "RightHand",
            ],
        )
        # Pelvis, legs, head leaf, and fingers must stay unaligned/preserved.
        preserved = set(ue_mod.resolve_preserved_unaligned_bones(soma_bones, side="SOURCE"))
        for must_preserve in ("Root", "Hips", "Head", "LeftLeg", "LeftFoot", "RightLeg", "RightFoot", "LeftHandIndex1"):
            self.assertIn(must_preserve, preserved)

        # Quaternion angle math check
        self.assertAlmostEqual(ue_mod.quat_angle_deg((0.0, 0.0, 0.0, 1.0)), 0.0, places=4)
        fallback = ue_mod.compute_soma_apose_fallback_offsets(soma_bones)
        by_bone = {f["bone"]: f for f in fallback}
        self.assertAlmostEqual(ue_mod.quat_angle_deg(by_bone["LeftArm"]["quat_xyzw"]), 45.0, places=3)
        self.assertAlmostEqual(ue_mod.quat_angle_deg(by_bone["RightArm"]["quat_xyzw"]), 45.0, places=3)
        self.assertAlmostEqual(ue_mod.quat_angle_deg(by_bone["LeftForeArm"]["quat_xyzw"]), 15.0, places=3)
        self.assertAlmostEqual(ue_mod.quat_angle_deg(by_bone["RightForeArm"]["quat_xyzw"]), 15.0, places=3)

    def test_align_soma_tpose_to_metahuman_apose_primary_and_fallbacks(self) -> None:
        import math
        from types import SimpleNamespace

        class FakeQuat:
            def __init__(self, x: float, y: float, z: float, w: float) -> None:
                self.x, self.y, self.z, self.w = x, y, z, w

        def _deg_quat(deg: float) -> FakeQuat:
            r = math.radians(deg) * 0.5
            return FakeQuat(0.0, 0.0, math.sin(r), math.cos(r))

        fake_ue = SimpleNamespace(
            RetargetSourceOrTarget=SimpleNamespace(SOURCE="SOURCE", TARGET="TARGET"),
            RetargetAutoAlignMethod=SimpleNamespace(CHAIN_TO_CHAIN="CHAIN_TO_CHAIN"),
            Quat=FakeQuat,
        )
        soma_bones = [
            "Root", "Hips", "Spine1", "Spine2", "Chest", "Neck1", "Neck2", "Head",
            "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand",
            "RightShoulder", "RightArm", "RightForeArm", "RightHand",
            "LeftLeg", "LeftFoot", "RightLeg", "RightFoot",
        ]
        mh_bones = [
            "root", "pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05",
            "neck_01", "neck_02", "head",
            "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l",
            "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r",
            "thigh_l", "foot_l", "thigh_r", "foot_r",
        ]

        # 1. Primary strategy: auto_align_bones(SOURCE, CHAIN_TO_CHAIN) succeeds directly.
        class PrimaryController:
            def __init__(self) -> None:
                self.offsets: dict[tuple[str, str], FakeQuat] = {}
                self.reset_calls: list[tuple[str, list[str], str]] = []

            def get_current_retarget_pose_name(self, side: str) -> str:
                return "Default"

            def reset_retarget_pose(self, pose: str, bones: list[str], side: str) -> None:
                self.reset_calls.append((pose, list(bones), side))
                if not bones:
                    self.offsets = {k: v for k, v in self.offsets.items() if k[1] != side}
                else:
                    for b in bones:
                        self.offsets.pop((b, side), None)

            def auto_align_bones(self, bones: list[str], method: str, side: str) -> None:
                if side == "SOURCE" and method == "CHAIN_TO_CHAIN":
                    for b in bones:
                        ang = 46.0 if b in ("LeftArm", "RightArm") else 14.0
                        self.offsets[(b, side)] = _deg_quat(ang)

            def get_rotation_offset_for_retarget_pose_bone(self, bone: str, side: str) -> FakeQuat:
                return self.offsets.get((bone, side), FakeQuat(0.0, 0.0, 0.0, 1.0))

        c1 = PrimaryController()
        res1 = ue_mod._align_soma_tpose_to_metahuman_apose_ue(
            c1, source_bones=soma_bones, target_bones=mh_bones, unreal_mod=fake_ue
        )
        self.assertEqual(res1["strategy_used"], "auto_align_bones_source_chain_to_chain")
        self.assertEqual(res1["side"], "SOURCE")
        self.assertTrue(res1["verified_tpose_to_apose_applied"])
        self.assertAlmostEqual(res1["bone_offset_angles_deg"]["LeftArm"], 46.0, places=1)
        self.assertAlmostEqual(res1["bone_offset_angles_deg"]["RightArm"], 46.0, places=1)
        # Verify legs were never touched
        self.assertNotIn(("LeftLeg", "SOURCE"), c1.offsets)
        self.assertNotIn(("RightLeg", "SOURCE"), c1.offsets)

        # 2. Fallback strategy: if auto_align_* is missing, explicit quaternion offsets apply cleanly.
        class FallbackOnlyController:
            def __init__(self) -> None:
                self.offsets: dict[tuple[str, str], FakeQuat] = {}

            def set_rotation_offset_for_retarget_pose_bone(self, bone: str, q: FakeQuat, side: str) -> None:
                self.offsets[(bone, side)] = q

            def get_rotation_offset_for_retarget_pose_bone(self, bone: str, side: str) -> FakeQuat:
                return self.offsets.get((bone, side), FakeQuat(0.0, 0.0, 0.0, 1.0))

        c2 = FallbackOnlyController()
        res2 = ue_mod._align_soma_tpose_to_metahuman_apose_ue(
            c2, source_bones=soma_bones, target_bones=mh_bones, unreal_mod=fake_ue
        )
        self.assertEqual(res2["strategy_used"], "explicit_soma_apose_quat_fallback")
        self.assertTrue(res2["verified_tpose_to_apose_applied"])
        self.assertAlmostEqual(res2["bone_offset_angles_deg"]["LeftArm"], 45.0, places=1)
        self.assertAlmostEqual(res2["bone_offset_angles_deg"]["RightArm"], 45.0, places=1)


class TestBlenderArgsAndBvhMath(unittest.TestCase):
    """Verifies Blender `--`-safe `_parse_args`, BVH unit auto-detection, and cosine loop-blending."""

    def test_parse_args_pure_python(self) -> None:
        args = blender_mod._parse_args(["--dry-run", "--fps", "30", "--loop-blend-frames", "10"])
        self.assertTrue(args.dry_run)
        self.assertEqual(args.fps, 30)
        self.assertEqual(args.loop_blend_frames, 10)
        self.assertFalse(args.insert_rest_pose_frame0)
        self.assertFalse(args.no_rest_pose_frame0)

        # Default conversion plan must NOT insert a synthetic frame-0 rest pose pop on animated clips.
        plan = blender_mod.build_conversion_plan()
        self.assertEqual(len(plan), 5)
        self.assertTrue(all(not item.insert_rest_pose_frame0 for item in plan))

    def test_parse_args_blender_with_double_dash(self) -> None:
        args = blender_mod._parse_args(
            [
                "blender",
                "--background",
                "--python",
                "Tools/blender/convert_soma_bvh_to_fbx.py",
                "--",
                "--dry-run",
                "--clips",
                "kimodo_rifle_patrol_lowready,kimodo_workbench_wrench_repair",
                "--no-rest-pose-frame0",
            ]
        )
        self.assertTrue(args.dry_run)
        self.assertEqual(args.clips, "kimodo_rifle_patrol_lowready,kimodo_workbench_wrench_repair")
        self.assertTrue(args.no_rest_pose_frame0)
        self.assertFalse(args.insert_rest_pose_frame0)

        opt_in = blender_mod._parse_args(["--insert-rest-pose-frame0"])
        self.assertTrue(opt_in.insert_rest_pose_frame0)

    def test_parse_args_blender_without_double_dash_when_bpy_present(self) -> None:
        with mock.patch.object(blender_mod, "bpy", object()):
            args = blender_mod._parse_args(
                ["blender", "--background", "--python", "Tools/blender/convert_soma_bvh_to_fbx.py"]
            )
            self.assertFalse(args.dry_run)
            self.assertEqual(args.fps, 30)
            self.assertEqual(args.loop_blend_frames, 12)

    def test_bvh_unit_scale_detection_and_yup_to_zup(self) -> None:
        bvh_meters = "HIERARCHY\nROOT Hips\n{\n  OFFSET 0.0 0.95 0.0\n  JOINT Spine1 { OFFSET 0.0 0.12 0.0 }\n}\nMOTION\n"
        bvh_cm = "HIERARCHY\nROOT Hips\n{\n  OFFSET 0.0 95.0 0.0\n  JOINT Spine1 { OFFSET 0.0 12.0 0.0 }\n}\nMOTION\n"
        self.assertEqual(blender_mod.detect_bvh_unit_scale_to_cm(bvh_meters), 100.0)
        self.assertEqual(blender_mod.detect_bvh_unit_scale_to_cm(bvh_cm), 1.0)

        # Y-up (0, 1.0, 0) in meters -> Z-up (0, 0, 100.0) in cm
        x, y, z = blender_mod.convert_yup_to_ue_zup_point(0.0, 1.0, 0.0, scale_to_cm=100.0)
        self.assertAlmostEqual(x, 0.0)
        self.assertAlmostEqual(y, 0.0)
        self.assertAlmostEqual(z, 100.0)

    def test_cosine_loop_blending_closes_loop_smoothly(self) -> None:
        self.assertAlmostEqual(blender_mod.cosine_loop_blend_weight(0.0), 0.0, places=6)
        self.assertAlmostEqual(blender_mod.cosine_loop_blend_weight(0.5), 0.5, places=6)
        self.assertAlmostEqual(blender_mod.cosine_loop_blend_weight(1.0), 1.0, places=6)

        # Cyclic curve: end value differs from start, cosine blend closes final frame exactly to start
        raw = [0.0] + [1.0] * 19
        blended = blender_mod.blend_looping_keyframes(raw, blend_frames=8)
        self.assertAlmostEqual(blended[0], 0.0, places=6)
        self.assertAlmostEqual(blended[-1], blended[0], places=6)
        # Early untouched frames remain intact
        self.assertAlmostEqual(blended[5], 1.0, places=6)

        # Root progression curve: total forward travel preserved while closing oscillation residual
        prog = [float(i) * 5.0 + (2.0 if i == 19 else 0.0) for i in range(20)]
        blended_prog = blender_mod.blend_looping_keyframes(
            prog, blend_frames=6, preserve_linear_progression=True
        )
        self.assertAlmostEqual(blended_prog[0], prog[0], places=6)
        self.assertAlmostEqual(blended_prog[-1], prog[-1], places=6)


if __name__ == "__main__":
    unittest.main()
