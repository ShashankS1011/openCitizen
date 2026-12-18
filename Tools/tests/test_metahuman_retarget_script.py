#!/usr/bin/env python3
"""Offline Verification Suite for `Tools/unreal/build_metahuman_retarget_and_rig.py`.

`Tools/tests/test_metahuman_retarget_script.py`

Pure CPU verification (< 0.5s, zero Unreal Engine dependency) enforcing:
  1. Clean Python compilation (`py_compile`) & `--offline-validate` CLI exit 0.
  2. Exact 18-chain `IK_UEFN_Mannequin -> IK_MetaHuman_Body` anatomy (spine, head,
     separate clavicles, arms, foot-locked legs, all 10 left/right finger chains),
     zero invalid bone names, and `pelvis` RetargetRoot.
  3. Height-safe bone translation retargeting policy (`pelvis=AnimationScaled`,
     `root/ik_*=Animation`, all other body bones=`Skeleton`).
  4. Complete Planet-Up Control Rig (`CR_SpaceMetaHuman_FBIK`) pin contract
     (`bEnableFootLock`, `PlanetUpWorld`, `LeftHandIKWorld`, `RightHandIKWorld`,
     `HandIKAlpha`, `LookAtWorld`, `SeatHipTargetWorld`) and `< 5 mm` Hand-IK routing.
  5. 100% alignment with `Content/Animation/SmartObjects/metahuman_anim_manifest.json`
     (`18` slot recipes, `16` overlays, `4` moods, `11` PoseSearchDatabases, `4` schemas).
  6. Safe offline dry-run execution of `retarget_gasp_library(dry_run=True)`.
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
SCRIPT_PATH = UNREAL_TOOLS_DIR / "build_metahuman_retarget_and_rig.py"
MANIFEST_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"

if str(UNREAL_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_TOOLS_DIR))

import build_metahuman_retarget_and_rig as bmr  # noqa: E402


class TestMetaHumanRetargetScript(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    def test_01_py_compile_and_offline_validate_cli_exit_zero(self) -> None:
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
        self.assertIn("[Spec Validation] PASS", proc.stdout)

    def test_02_ik_rig_chains_bones_and_foot_lock_goals(self) -> None:
        self.assertEqual(bmr.SOURCE_IK_RIG_NAME, "IK_UEFN_Mannequin")
        self.assertEqual(bmr.TARGET_IK_RIG_NAME, "IK_MetaHuman_Body")
        self.assertEqual(bmr.RETARGET_ROOT_BONE, "pelvis")
        self.assertIn(bmr.RETARGET_ROOT_BONE, bmr.CANONICAL_UE5_BODY_BONES)

        chain_by_name = {c["chain_name"]: c for c in bmr.IK_RIG_CHAINS}
        self.assertEqual(len(bmr.IK_RIG_CHAINS), 18, "Expected 18 canonical body+finger chains")
        self.assertEqual(len(chain_by_name), 18, "Duplicate chain name detected")

        required_chains = (
            "Spine",
            "Head",
            "LeftClavicle",
            "RightClavicle",
            "LeftArm",
            "RightArm",
            "LeftLeg",
            "RightLeg",
            "LeftThumb",
            "LeftIndex",
            "LeftMiddle",
            "LeftRing",
            "LeftPinky",
            "RightThumb",
            "RightIndex",
            "RightMiddle",
            "RightRing",
            "RightPinky",
        )
        for cname in required_chains:
            self.assertIn(cname, chain_by_name, f"Missing required IK Rig chain '{cname}'")

        # Zero invalid bone names across all chains and IK goals.
        for ch in bmr.IK_RIG_CHAINS:
            self.assertIn(ch["start_bone"], bmr.CANONICAL_UE5_BODY_BONES, f"Invalid start_bone on {ch['chain_name']}")
            self.assertIn(ch["end_bone"], bmr.CANONICAL_UE5_BODY_BONES, f"Invalid end_bone on {ch['chain_name']}")
            if ch["goal_bone"] is not None:
                self.assertIn(ch["goal_bone"], bmr.CANONICAL_UE5_BODY_BONES, f"Invalid goal_bone on {ch['chain_name']}")

        # Verify Foot-Lock IK goals on LeftLeg & RightLeg (blend_to_source == 1.0) and Hand IK goals on Arms.
        for leg in ("LeftLeg", "RightLeg"):
            self.assertEqual(chain_by_name[leg]["solver_mode"], "IK_FootLock")
            self.assertEqual(chain_by_name[leg]["blend_to_source"], 1.0)
            self.assertTrue(chain_by_name[leg]["ik_goal"])
        for arm in ("LeftArm", "RightArm"):
            self.assertEqual(chain_by_name[arm]["solver_mode"], "IK_And_FK")
            self.assertTrue(chain_by_name[arm]["ik_goal"])

    def test_03_height_safe_bone_translation_retargeting_policy(self) -> None:
        self.assertEqual(bmr.resolve_bone_translation_mode("pelvis"), "AnimationScaled")
        self.assertEqual(bmr.resolve_bone_translation_mode("root"), "Animation")
        for ik_bone in bmr.IK_AUX_BONES:
            self.assertEqual(
                bmr.resolve_bone_translation_mode(ik_bone),
                "Animation",
                f"IK aux bone '{ik_bone}' must use Animation translation mode",
            )

        body_bones = (
            "spine_01",
            "spine_02",
            "spine_03",
            "spine_04",
            "spine_05",
            "neck_01",
            "neck_02",
            "head",
            "clavicle_l",
            "clavicle_r",
            "upperarm_l",
            "lowerarm_r",
            "hand_l",
            "hand_r",
            "thigh_l",
            "calf_r",
            "foot_l",
            "ball_r",
            "index_01_r",
        )
        for bone in body_bones:
            self.assertIn(bone, bmr.CANONICAL_UE5_BODY_BONES)
            self.assertEqual(
                bmr.resolve_bone_translation_mode(bone),
                "Skeleton",
                f"Body bone '{bone}' must use Skeleton translation mode for height safety",
            )

    def test_04_planet_up_control_rig_and_hand_ik_pin_contract(self) -> None:
        self.assertEqual(bmr.CONTROL_RIG_NAME, "CR_SpaceMetaHuman_FBIK")
        pin_by_name = {p["name"]: p for p in bmr.CONTROL_RIG_PUBLIC_PINS}

        expected_pins = {
            "bEnableFootLock": "bool",
            "PlanetUpWorld": "FVector",
            "LeftHandIKWorld": "FVector",
            "RightHandIKWorld": "FVector",
            "HandIKAlpha": "float",
            "LookAtWorld": "FVector",
            "SeatHipTargetWorld": "FVector",
        }
        for pname, expected_type in expected_pins.items():
            self.assertIn(pname, pin_by_name, f"Missing required Control Rig pin '{pname}'")
            self.assertEqual(pin_by_name[pname]["cpp_type"], expected_type, f"Pin '{pname}' wrong cpp_type")

        # Verify planet-up trace axis is strictly -PlanetUpWorld (never hardcoded world -Z).
        spec = bmr.CONTROL_RIG_FBIK_SOLVER_SPEC
        self.assertEqual(spec["foot_trace_axis"], "-PlanetUpWorld")
        self.assertEqual(spec["foot_trace_up_cm"], 45.0)
        self.assertEqual(spec["foot_trace_down_cm"], 60.0)
        self.assertIn(spec["root_bone"], bmr.CANONICAL_UE5_BODY_BONES)

        # Verify look-at spline weights sum to 1.0 across spine_04, neck_01, head, metahuman_eyes.
        lw = spec["look_at_distribution"]
        self.assertAlmostEqual(lw["spine_04"] + lw["neck_01"] + lw["head"] + lw["metahuman_eyes"], 1.0, places=6)

        # Verify all 8 manifest Hand-IK modes route to valid bones & pins with <= 5.0 mm precision.
        manifest_ik_modes = set(self.manifest["allowed_hand_ik_modes"])
        self.assertEqual(set(bmr.HAND_IK_MODE_ROUTING.keys()), manifest_ik_modes)
        for mode_name, cfg in bmr.HAND_IK_MODE_ROUTING.items():
            self.assertLessEqual(cfg["max_error_mm"], 5.0, f"HandIKMode '{mode_name}' exceeds 5 mm tolerance")
            for bone in cfg["effectors"]:
                self.assertIn(bone, bmr.CANONICAL_UE5_BODY_BONES)
            for pin in cfg["pins"]:
                self.assertIn(pin, pin_by_name)

    def test_05_full_manifest_alignment_and_offline_retarget_dry_run(self) -> None:
        val = bmr.validate_pipeline_spec(MANIFEST_PATH)
        self.assertTrue(val["passed"], f"validate_pipeline_spec failed: {val['errors']}")
        self.assertEqual(val["errors"], [])

        align = val["manifest_alignment"]
        self.assertEqual(align["slot_kind_recipes"], 18)
        self.assertEqual(align["overlays"], 16)
        self.assertEqual(align["moods"], 4)
        self.assertEqual(align["hand_ik_modes"], 8)
        self.assertEqual(align["pose_search_databases"], 11)
        self.assertEqual(align["pose_search_schemas"], 4)

        retarget_rep = bmr.retarget_gasp_library(manifest_path=MANIFEST_PATH, dry_run=True)
        self.assertEqual(retarget_rep["source_root"], "/Game/Animation/GASP")
        self.assertEqual(retarget_rep["output_root"], "/Game/Animation/MetaHuman/Retargeted")
        self.assertTrue(retarget_rep["preserved_root_motion"])
        self.assertGreaterEqual(len(retarget_rep["preserved_curves"]), 5)
        self.assertEqual(retarget_rep["pose_search"]["databases_expected"], 11)
        self.assertEqual(retarget_rep["pose_search"]["schemas_expected"], 4)
        self.assertGreaterEqual(retarget_rep["pose_search"]["choosers_expected"], 2)
        self.assertIn(bmr.CHOOSER_LOCOMOTION_ALIAS_PATH, val["chooser_tables"])
        self.assertEqual(val["body_anim_bp"], "/Game/Animation/Blueprints/ABP_SpaceMetaHuman_Body")
        self.assertEqual(val["face_anim_bp"], "/Game/Animation/Blueprints/ABP_SpaceMetaHuman_Face")

    def test_06_env_vars_ue_flags_sentinel_and_fallback_clip_discovery(self) -> None:
        import os
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            # 1. Live workspace scan (passes whether RawClips has 1,200 staged GASP/Lyra clips or 0 clips).
            out_json = Path(tmp) / "retarget_report.json"
            env = {
                **os.environ,
                "SPACEGAME_DRY_RUN": "1",
                "SPACEGAME_JSON_OUT": str(out_json),
                "SPACEGAME_MAX_RETARGET_CLIPS": "0",
            }
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "-NullRHI", "-Unattended"],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"env-var + UE-flag execution failed (rc={proc.returncode}):\n{proc.stdout}\n{proc.stderr}",
            )
            self.assertIn("[script] done", proc.stdout)
            self.assertTrue(out_json.is_file(), "SPACEGAME_JSON_OUT did not write JSON report")
            rep = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertTrue(rep["validation"]["passed"])
            ret = rep["retarget"]
            self.assertEqual(ret["max_retarget_clips"], 0)
            self.assertTrue(
                ret["discovered_gasp_clips"] > 0
                or (ret["fallback_clip_source_used"] and ret["fallback_clips_discovered"] > 50),
                f"Expected either staged RawClips or fallback clips discovered, got: {ret}",
            )
            self.assertEqual(
                ret["control_rig"]["required_seam_b_pins"],
                list(bmr.SEAM_B_REQUIRED_CONTROL_RIG_PINS),
            )

            # 2. Explicit empty source root verifies fallback clip discovery path deterministically.
            fb_json = Path(tmp) / "retarget_fallback_report.json"
            fb_env = {
                **os.environ,
                "SPACEGAME_DRY_RUN": "1",
                "SPACEGAME_JSON_OUT": str(fb_json),
                "SPACEGAME_GASP_SOURCE_ROOT": "/Game/Animation/_EmptyTestRoot",
                "SPACEGAME_MAX_RETARGET_CLIPS": "25",
            }
            fb_proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "-NullRHI", "-Unattended"],
                cwd=str(REPO_ROOT),
                env=fb_env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(fb_proc.returncode, 0, f"fallback dry-run failed:\n{fb_proc.stdout}\n{fb_proc.stderr}")
            fb_rep = json.loads(fb_json.read_text(encoding="utf-8"))["retarget"]
            self.assertEqual(fb_rep["discovered_gasp_clips"], 0)
            self.assertEqual(fb_rep["max_retarget_clips"], 25)
            self.assertTrue(fb_rep["fallback_clip_source_used"])
            self.assertGreater(fb_rep["fallback_clips_discovered"], 50)

    def test_07_setup_scaffolder_14_canonical_folders_env_and_sentinel(self) -> None:
        import os
        import tempfile

        import setup_metahuman_animation_pipeline as smap  # noqa: E402

        py_compile.compile(str(UNREAL_TOOLS_DIR / "setup_metahuman_animation_pipeline.py"), doraise=True)
        self.assertEqual(len(smap.CANONICAL_ANIMATION_FOLDERS), 14)
        self.assertIn("/Game/Animation/MetaHuman/Retargeted", smap.CANONICAL_ANIMATION_FOLDERS)

        scaf = smap.scaffold_ue_directories(self.manifest)
        self.assertEqual(scaf["target_count"], 14)
        self.assertEqual(len(scaf["skipped_offline"]), 14)

        with tempfile.TemporaryDirectory() as tmp:
            out_json = Path(tmp) / "setup_audit.json"
            env = {
                **os.environ,
                "SPACEGAME_CREATE_FOLDERS": "1",
                "SPACEGAME_JSON_OUT": str(out_json),
            }
            proc = subprocess.run(
                [sys.executable, str(UNREAL_TOOLS_DIR / "setup_metahuman_animation_pipeline.py"), "-NullRHI"],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"setup scaffolder CLI failed:\n{proc.stdout}\n{proc.stderr}")
            self.assertIn("[script] done", proc.stdout)
            self.assertTrue(out_json.is_file())
            rep = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(rep["scaffolding"]["target_count"], 14)

    def test_08_multi_skeleton_profile_mapping_output_paths_and_chunk_planning(self) -> None:
        uefn = bmr.resolve_source_skeleton_profile("/Game/Characters/UEFN_Mannequin/Meshes/SK_UEFN_Mannequin.SK_UEFN_Mannequin")
        self.assertEqual(uefn["ik_rig_name"], "IK_UEFN_Mannequin")
        self.assertEqual(uefn["retargeter_name"], "RTG_GASP_To_MetaHuman")
        self.assertIn("/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin", uefn["mesh_candidates"])

        lyra = bmr.resolve_source_skeleton_profile("/Game/Characters/Heroes/Mannequin/Meshes/SK_Mannequin")
        self.assertEqual(lyra["ik_rig_name"], "IK_Lyra_Mannequin")
        self.assertEqual(lyra["retargeter_name"], "RTG_Lyra_To_MetaHuman")
        self.assertIn("/Game/Characters/Heroes/Mannequin/Meshes/SKM_Manny", lyra["mesh_candidates"])

        ue5 = bmr.resolve_source_skeleton_profile("/Game/Characters/UE5_Mannequins/Meshes/SK_Mannequin")
        self.assertEqual(ue5["ik_rig_name"], "IK_UE5_Mannequin")
        self.assertEqual(ue5["retargeter_name"], "RTG_UE5_Mannequin_To_MetaHuman")
        self.assertIn("/Game/Characters/UE5_Mannequins/Meshes/SKM_Manny", ue5["mesh_candidates"])

        fallback = bmr.resolve_source_skeleton_profile("/Game/Characters/Mannequins/Meshes/SK_Mannequin")
        self.assertEqual(fallback["ik_rig_name"], "IK_Space_Mannequin")
        self.assertEqual(fallback["retargeter_name"], "RTG_Mannequin_To_MetaHuman")

        custom = bmr.resolve_source_skeleton_profile("/Game/Mixamo/SK_YBot")
        self.assertEqual(custom["ik_rig_name"], "IK_YBot")
        self.assertEqual(custom["retargeter_name"], "RTG_YBot_To_MetaHuman")

        # Output path preserves canonical RawClips bucket subpaths and stays flat for fallback clips.
        self.assertEqual(
            bmr.compute_retargeted_output_path(
                "/Game/Animation/GASP/RawClips/Locomotion/Walk/MM_Walk_Fwd", "MM_Walk_Fwd"
            ),
            "/Game/Animation/MetaHuman/Retargeted/Locomotion/Walk/MH_MM_Walk_Fwd",
        )
        self.assertEqual(
            bmr.compute_retargeted_output_path(
                "/Game/Animation/GASP/RawClips/Combat/Rifle/MM_Rifle_Idle", "MM_Rifle_Idle"
            ),
            "/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Rifle_Idle",
        )
        self.assertEqual(
            bmr.compute_retargeted_output_path(
                "/Game/Characters/Mannequins/Anims/Manny/MM_Idle", "MM_Idle"
            ),
            "/Game/Animation/MetaHuman/Retargeted/MH_MM_Idle",
        )

        # Chunk planning: unlimited (max_clips=0) vs bounded cap (max_clips=125).
        grouped = {
            "/Game/Characters/UEFN_Mannequin/Meshes/SK_UEFN_Mannequin": [f"g{i}" for i in range(130)],
            "/Game/Characters/Heroes/Mannequin/Meshes/SK_Mannequin": [f"l{i}" for i in range(60)],
        }
        planned_all, total_all = bmr.plan_skeleton_retarget_batches(grouped, max_clips=0, batch_size=100)
        self.assertEqual(total_all, 190)
        self.assertEqual(len(planned_all), 2)
        by_key = {g["profile"]["key"]: g for g in planned_all}
        self.assertEqual([len(c) for c in by_key["uefn_mannequin"]["chunks"]], [100, 30])
        self.assertEqual([len(c) for c in by_key["lyra_mannequin"]["chunks"]], [60])

        planned_cap, total_cap = bmr.plan_skeleton_retarget_batches(grouped, max_clips=75, batch_size=50)
        self.assertEqual(total_cap, 75)
        self.assertEqual(sum(g["total_clips"] for g in planned_cap), 75)

    def test_09_mocked_ue_multi_skeleton_batch_filtering_relocation_and_idempotency(self) -> None:
        from types import SimpleNamespace
        from unittest import mock

        class _FakeSkeleton:
            def __init__(self, path: str) -> None:
                self._path = path

            def get_path_name(self) -> str:
                return f"{self._path}.{self._path.rsplit('/', 1)[-1]}"

        class _FakeSkeletalMesh:
            def __init__(self, path: str, skeleton: _FakeSkeleton) -> None:
                self._path = path
                self._skeleton = skeleton

            def get_path_name(self) -> str:
                return f"{self._path}.{self._path.rsplit('/', 1)[-1]}"

            def get_skeleton(self) -> _FakeSkeleton:
                return self._skeleton

            def get_editor_property(self, key: str) -> object:
                if key == "skeleton":
                    return self._skeleton
                raise KeyError(key)

        class _FakeAnimSequence:
            def __init__(self, path: str, skeleton: _FakeSkeleton, root_motion: bool = False) -> None:
                self._path = path
                self._skeleton = skeleton
                self.props: dict[str, object] = {
                    "enable_root_motion": root_motion,
                    "force_root_lock": False,
                }

            def get_path_name(self) -> str:
                return f"{self._path}.{self._path.rsplit('/', 1)[-1]}"

            def get_skeleton(self) -> _FakeSkeleton:
                return self._skeleton

            def get_editor_property(self, key: str) -> object:
                return self.props[key]

            def set_editor_property(self, key: str, val: object) -> None:
                self.props[key] = val

        class _FakeAnimMontage:
            def __init__(self, path: str) -> None:
                self._path = path

        class _FakeClassPath:
            def __init__(self, name: str) -> None:
                self.asset_name = name

        class _FakeAssetData:
            def __init__(self, pkg: str, cls_name: str, obj: object) -> None:
                self.package_name = pkg
                self.asset_name = pkg.rsplit("/", 1)[-1]
                self.asset_class_path = _FakeClassPath(cls_name)
                self._obj = obj

            def get_asset(self) -> object:
                return self._obj

        skel_uefn = _FakeSkeleton("/Game/Characters/UEFN_Mannequin/Meshes/SK_UEFN_Mannequin")
        skel_lyra = _FakeSkeleton("/Game/Characters/Heroes/Mannequin/Meshes/SK_Mannequin")
        skel_ue5 = _FakeSkeleton("/Game/Characters/UE5_Mannequins/Meshes/SK_Mannequin")
        skel_mh = _FakeSkeleton("/Game/MetaHumans/Common/Female/Tall/NormalWeight/Body/metahuman_base_skel")

        mesh_uefn = _FakeSkeletalMesh("/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin", skel_uefn)
        mesh_lyra = _FakeSkeletalMesh("/Game/Characters/Heroes/Mannequin/Meshes/SKM_Manny", skel_lyra)
        mesh_ue5 = _FakeSkeletalMesh("/Game/Characters/UE5_Mannequins/Meshes/SKM_Manny", skel_ue5)
        mesh_mh = _FakeSkeletalMesh("/Game/MetaHumans/MHC_pilot/Body/SKM_MHC_pilot_BodyMesh", skel_mh)

        store: dict[str, object] = {
            skel_uefn._path: skel_uefn,
            skel_lyra._path: skel_lyra,
            skel_ue5._path: skel_ue5,
            skel_mh._path: skel_mh,
            mesh_uefn._path: mesh_uefn,
            mesh_lyra._path: mesh_lyra,
            mesh_ue5._path: mesh_ue5,
            mesh_mh._path: mesh_mh,
        }

        raw_clips_data: list[_FakeAssetData] = [
            _FakeAssetData(
                "/Game/Animation/GASP/RawClips/Locomotion/Walk/MM_Walk_Fwd",
                "AnimSequence",
                _FakeAnimSequence("/Game/Animation/GASP/RawClips/Locomotion/Walk/MM_Walk_Fwd", skel_uefn, True),
            ),
            _FakeAssetData(
                "/Game/Animation/GASP/RawClips/Locomotion/Walk/MM_Bad_Clip",
                "AnimSequence",
                _FakeAnimSequence("/Game/Animation/GASP/RawClips/Locomotion/Walk/MM_Bad_Clip", skel_uefn, True),
            ),
            _FakeAssetData(
                "/Game/Animation/GASP/RawClips/Combat/Rifle/MM_Rifle_Idle",
                "AnimSequence",
                _FakeAnimSequence("/Game/Animation/GASP/RawClips/Combat/Rifle/MM_Rifle_Idle", skel_lyra, False),
            ),
            _FakeAssetData(
                "/Game/Animation/GASP/RawClips/Locomotion/Jog/MF_Jog_Fwd",
                "AnimSequence",
                _FakeAnimSequence("/Game/Animation/GASP/RawClips/Locomotion/Jog/MF_Jog_Fwd", skel_ue5, True),
            ),
            # Non-AnimSequence assets that MUST be filtered out before duplicate_and_retarget!
            _FakeAssetData(
                "/Game/Animation/GASP/RawClips/Combat/Rifle/AM_Rifle_Fire",
                "AnimMontage",
                _FakeAnimMontage("/Game/Animation/GASP/RawClips/Combat/Rifle/AM_Rifle_Fire"),
            ),
            _FakeAssetData(
                "/Game/Animation/GASP/RawClips/Combat/Rifle/AO_Rifle_Aim",
                "AimOffsetBlendSpace",
                object(),
            ),
            _FakeAssetData(
                "/Game/Animation/GASP/RawClips/Locomotion/Walk/PSD_Dense",
                "PoseSearchDatabase",
                object(),
            ),
        ]
        for ad in raw_clips_data:
            store[ad.package_name] = ad._obj

        batch_calls: list[dict[str, object]] = []

        class _FakeEAL:
            @staticmethod
            def does_directory_exist(d: str) -> bool:
                return True

            @staticmethod
            def make_directory(d: str) -> bool:
                return True

            @staticmethod
            def does_asset_exist(p: str) -> bool:
                return p.split(".", 1)[0] in store

            @staticmethod
            def load_asset(p: str) -> object:
                return store.get(p.split(".", 1)[0])

            @staticmethod
            def save_loaded_asset(asset: object, only_if_dirty: bool = False) -> bool:
                return True

            @staticmethod
            def duplicate_asset(src: str, dst: str) -> object:
                orig = store.get(src)
                if isinstance(orig, _FakeAnimSequence):
                    dup = _FakeAnimSequence(dst, orig._skeleton, bool(orig.props["enable_root_motion"]))
                    store[dst] = dup
                    return dup
                return None

            @staticmethod
            def delete_asset(p: str) -> bool:
                return store.pop(p, None) is not None

        class _FakeAssetRegistry:
            def scan_paths_synchronous(self, paths: list[str], force: bool = False) -> None:
                return None

            def get_assets_by_path(self, path: str, recursive: bool = True) -> list[_FakeAssetData]:
                if path == bmr.GASP_SCAN_ROOT:
                    return list(raw_clips_data)
                return []

        class _FakeAssetRegistryHelpers:
            @staticmethod
            def get_asset_registry() -> _FakeAssetRegistry:
                return _FakeAssetRegistry()

        class _FakeBatchOp:
            @staticmethod
            def duplicate_and_retarget(
                assets: list[_FakeAssetData],
                src_mesh: _FakeSkeletalMesh,
                tgt_mesh: _FakeSkeletalMesh,
                rtg: object,
                search: str,
                replace: str,
                prefix: str,
                suffix: str,
                inc_ref: bool,
                overwrite: bool,
            ) -> list[_FakeAssetData]:
                names = [a.asset_name for a in assets]
                batch_calls.append(
                    {
                        "names": names,
                        "src_mesh": src_mesh._path,
                        "tgt_mesh": tgt_mesh._path,
                        "rtg": rtg,
                    }
                )
                # Simulate 1 corrupt clip throwing inside a multi-clip chunk to verify bisection isolation!
                if "MM_Bad_Clip" in names:
                    raise RuntimeError("simulated corrupt clip")
                created: list[_FakeAssetData] = []
                for a in assets:
                    folder = a.package_name.rsplit("/", 1)[0]
                    tmp_pkg = f"{folder}/{prefix}{a.asset_name}"
                    out_seq = _FakeAnimSequence(tmp_pkg, tgt_mesh._skeleton, False)
                    store[tmp_pkg] = out_seq
                    created.append(_FakeAssetData(tmp_pkg, "AnimSequence", out_seq))
                return created

        fake_unreal = SimpleNamespace(
            SkeletalMesh=_FakeSkeletalMesh,
            Skeleton=_FakeSkeleton,
            AnimSequence=_FakeAnimSequence,
            EditorAssetLibrary=_FakeEAL,
            AssetRegistryHelpers=_FakeAssetRegistryHelpers,
            IKRetargetBatchOperation=_FakeBatchOp,
            log=lambda _m: None,
            log_warning=lambda _m: None,
        )

        built_rigs: list[tuple[str, str]] = []
        built_rtgs: list[str] = []

        def _fake_build_rig(rig_name: str, mesh: object) -> str:
            mpath = mesh._path if isinstance(mesh, _FakeSkeletalMesh) else str(mesh)
            built_rigs.append((rig_name, mpath))
            return f"RIG:{rig_name}"

        def _fake_build_rtg(
            src_rig: object,
            tgt_rig: object,
            retargeter_name: str = bmr.RETARGETER_NAME,
            source_mesh: object = None,
            target_mesh: object = None,
        ) -> str:
            built_rtgs.append(retargeter_name)
            return f"RTG:{retargeter_name}"

        with (
            mock.patch.object(bmr, "HAS_UNREAL", True),
            mock.patch.object(bmr, "unreal", fake_unreal),
            mock.patch.object(bmr, "build_ik_rig_ue", side_effect=_fake_build_rig),
            mock.patch.object(bmr, "build_ik_retargeter_ue", side_effect=_fake_build_rtg),
            mock.patch.object(bmr, "scaffold_pose_search_databases_ue", return_value={"databases_expected": 11}),
            mock.patch.object(bmr, "scaffold_control_rig_ue", return_value={"status": "ready"}),
            mock.patch.object(bmr, "scaffold_anim_blueprints_ue", return_value={}),
        ):
            # Pass 1: retargets all 3 good AnimSequences across all 3 skeletons, isolates 1 bad clip, skips 3 non-sequences!
            rep1 = bmr.retarget_gasp_library(manifest_path=MANIFEST_PATH, dry_run=False, max_clips=0, batch_size=100)
            self.assertEqual(rep1["discovered_gasp_clips"], 4)
            self.assertEqual(rep1["discovered_anim_sequences"], 4)
            self.assertEqual(rep1["retargeted_clips"], 3)
            self.assertEqual(len(rep1["retarget_errors"]), 1)
            self.assertEqual(rep1["retarget_errors"][0]["clip"], "/Game/Animation/GASP/RawClips/Locomotion/Walk/MM_Bad_Clip")
            self.assertEqual(
                rep1["skipped_non_anim_sequence"],
                {"AnimMontage": 1, "AimOffsetBlendSpace": 1, "PoseSearchDatabase": 1},
            )
            self.assertEqual(len(rep1["skeleton_groups"]), 3)
            self.assertIn("RTG_GASP_To_MetaHuman", built_rtgs)
            self.assertIn("RTG_Lyra_To_MetaHuman", built_rtgs)
            self.assertIn("RTG_UE5_Mannequin_To_MetaHuman", built_rtgs)

            # Verify every retargeted clip was relocated cleanly under /Game/Animation/MetaHuman/Retargeted/<bucket>/
            # and temporary MH_* copies were deleted from RawClips/!
            expected_outs = (
                "/Game/Animation/MetaHuman/Retargeted/Locomotion/Walk/MH_MM_Walk_Fwd",
                "/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Rifle_Idle",
                "/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_MF_Jog_Fwd",
            )
            for out_p in expected_outs:
                self.assertIn(out_p, store, f"Retargeted clip missing at {out_p}")
            self.assertNotIn("/Game/Animation/GASP/RawClips/Locomotion/Walk/MH_MM_Walk_Fwd", store)
            self.assertNotIn("/Game/Animation/GASP/RawClips/Combat/Rifle/MH_MM_Rifle_Idle", store)
            self.assertNotIn("/Game/Animation/GASP/RawClips/Locomotion/Jog/MH_MF_Jog_Fwd", store)

            # Verify source-faithful root motion preservation (Walk=True, Rifle_Idle=False, Jog=True).
            self.assertTrue(store[expected_outs[0]].props["enable_root_motion"])
            self.assertFalse(store[expected_outs[1]].props["enable_root_motion"])
            self.assertTrue(store[expected_outs[2]].props["enable_root_motion"])

            # Verify each skeleton group used its OWN matching preview USkeletalMesh & IKRetargeter!
            success_calls = [c for c in batch_calls if "MM_Bad_Clip" not in c["names"]]
            by_clip = {c["names"][0]: c for c in success_calls}
            self.assertEqual(by_clip["MM_Walk_Fwd"]["src_mesh"], mesh_uefn._path)
            self.assertEqual(by_clip["MM_Walk_Fwd"]["rtg"], "RTG:RTG_GASP_To_MetaHuman")
            self.assertEqual(by_clip["MM_Rifle_Idle"]["src_mesh"], mesh_lyra._path)
            self.assertEqual(by_clip["MM_Rifle_Idle"]["rtg"], "RTG:RTG_Lyra_To_MetaHuman")
            self.assertEqual(by_clip["MF_Jog_Fwd"]["src_mesh"], mesh_ue5._path)
            self.assertEqual(by_clip["MF_Jog_Fwd"]["rtg"], "RTG:RTG_UE5_Mannequin_To_MetaHuman")

            # Pass 2: idempotent rerun skips all 3 already-retargeted clips!
            batch_calls.clear()
            raw_clips_data[:] = [ad for ad in raw_clips_data if ad.asset_name != "MM_Bad_Clip"]
            rep2 = bmr.retarget_gasp_library(manifest_path=MANIFEST_PATH, dry_run=False, max_clips=0, batch_size=100)
            self.assertEqual(rep2["skipped_existing"], 3)
            self.assertEqual(rep2["retargeted_clips"], 0)
            self.assertEqual(batch_calls, [])


if __name__ == "__main__":
    unittest.main()
