#!/usr/bin/env python3
"""
Unit tests for Phase B Vertical Slice 2 Combat, Cover, Carry, CQC, Bunk & Turret Animation Builder
(`Tools/unreal/build_combat_cover_anims.py`).

Run locally without Unreal Engine:
    python3 -m unittest Tools/tests/test_combat_cover_anims.py -v
"""

from __future__ import annotations

import ast
import json
import os
import py_compile
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
UNREAL_TOOLS_DIR = REPO_ROOT / "Tools" / "unreal"
SCRIPT_PATH = UNREAL_TOOLS_DIR / "build_combat_cover_anims.py"
COMBAT_SPEC_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "combat_cover_and_weapon_stances.json"
MANIFEST_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"

if str(UNREAL_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_TOOLS_DIR))

import build_combat_cover_anims as bcca  # noqa: E402
import verify_gasp_clip_coverage as vgcc  # noqa: E402


class _MockAsset:
    """Minimal mock UE 5.8 UObject supporting editor properties, metadata, and PoseSearch DB methods."""

    def __init__(self, asset_path: str, cls_name: str) -> None:
        self.asset_path = asset_path
        self.cls_name = cls_name
        self.props: dict[str, object] = {
            "skeleton": None,
            "schema": None,
            "slot_anim_tracks": [types.SimpleNamespace(slot_name="DefaultSlot")],
            "blend_in": types.SimpleNamespace(blend_time=0.25),
            "blend_out": types.SimpleNamespace(blend_time=0.25),
            "blend_parameters": [
                types.SimpleNamespace(display_name="None", min=0.0, max=100.0, grid_num=4),
                types.SimpleNamespace(display_name="None", min=0.0, max=100.0, grid_num=4),
            ],
        }
        self.animations: list[_MockAsset] = []

    def get_path_name(self) -> str:
        return self.asset_path

    def get_editor_property(self, name: str) -> object:
        return self.props.get(name)

    def set_editor_property(self, name: str, val: object) -> None:
        self.props[name] = val

    def add_animation(self, seq: _MockAsset) -> None:
        self.animations.append(seq)

    def get_num_animation_assets(self) -> int:
        return len(self.animations)

    def get_animation_asset(self, index: int) -> _MockAsset:
        return self.animations[index]


def _make_full_mock_unreal(prepopulated_clips: list[str] | None = None) -> tuple[types.SimpleNamespace, dict[str, _MockAsset], dict[str, dict[str, str]]]:
    """Builds a realistic in-memory UE 5.8.4 Editor Python mock module for headless safety tests."""
    assets: dict[str, _MockAsset] = {}
    directories: set[str] = {
        "/Game",
        "/Game/Animation",
        "/Game/MetaHumans/Common/Female/Tall/NormalWeight/Body",
    }
    metadata: dict[str, dict[str, str]] = {}

    # Target body skeleton
    skel_pkg = "/Game/MetaHumans/Common/Female/Tall/NormalWeight/Body/metahuman_base_skel"
    assets[skel_pkg] = _MockAsset(skel_pkg, "Skeleton")

    # Optional discovered retargeted / raw combat AnimSequences
    for clip_path in prepopulated_clips or []:
        pkg = clip_path.split(".", 1)[0]
        assets[pkg] = _MockAsset(pkg, "AnimSequence")
        folder = pkg.rsplit("/", 1)[0]
        parts = folder.strip("/").split("/")
        for i in range(1, len(parts) + 1):
            directories.add("/" + "/".join(parts[:i]))

    class _Skeleton:
        pass

    class _AnimSequence:
        pass

    class _PoseSearchSchema:
        pass

    class _PoseSearchDatabase:
        pass

    class _ChooserTable:
        pass

    class _AimOffsetBlendSpace:
        pass

    class _AnimMontage:
        pass

    class _ContextualAnimSceneAsset:
        pass

    class _GenericFactory:
        def __init__(self) -> None:
            self.props: dict[str, object] = {}

        def set_editor_property(self, name: str, val: object) -> None:
            self.props[name] = val

    class _EditorAssetLibrary:
        @staticmethod
        def does_directory_exist(path: str) -> bool:
            return path in directories

        @staticmethod
        def make_directory(path: str) -> bool:
            parts = path.strip("/").split("/")
            for i in range(1, len(parts) + 1):
                directories.add("/" + "/".join(parts[:i]))
            return True

        @staticmethod
        def does_asset_exist(path: str) -> bool:
            return path.split(".", 1)[0] in assets

        @staticmethod
        def load_asset(path: str) -> object | None:
            return assets.get(path.split(".", 1)[0])

        @staticmethod
        def save_loaded_asset(asset_obj: object, only_if_is_dirty: bool = True) -> bool:
            return asset_obj is not None

        @staticmethod
        def set_metadata_tag(asset_obj: _MockAsset, tag: str, value: str) -> None:
            metadata.setdefault(asset_obj.asset_path, {})[tag] = value

    class _AssetTools:
        @staticmethod
        def create_asset(name: str, folder: str, asset_cls: type, factory: object) -> _MockAsset:
            pkg = f"{folder.rstrip('/')}/{name}"
            obj = _MockAsset(pkg, asset_cls.__name__.lstrip("_"))
            assets[pkg] = obj
            return obj

    class _AssetToolsHelpers:
        @staticmethod
        def get_asset_tools() -> _AssetTools:
            return _AssetTools()

    class _AssetRegistry:
        @staticmethod
        def get_assets_by_path(root: str, recursive: bool = True) -> list[types.SimpleNamespace]:
            out: list[types.SimpleNamespace] = []
            prefix = root.rstrip("/") + "/"
            for pkg, obj in sorted(assets.items()):
                if pkg.startswith(prefix) or pkg == root:
                    out.append(
                        types.SimpleNamespace(
                            package_name=pkg,
                            asset_name=pkg.rsplit("/", 1)[-1],
                            asset_class_path=types.SimpleNamespace(asset_name=obj.cls_name),
                        )
                    )
            return out

    class _AssetRegistryHelpers:
        @staticmethod
        def get_asset_registry() -> _AssetRegistry:
            return _AssetRegistry()

    mock_ue = types.SimpleNamespace(
        log=lambda _msg: None,
        log_warning=lambda _msg: None,
        EditorAssetLibrary=_EditorAssetLibrary,
        AssetToolsHelpers=_AssetToolsHelpers,
        AssetRegistryHelpers=_AssetRegistryHelpers,
        PoseSearchSchema=_PoseSearchSchema,
        PoseSearchSchemaFactory=_GenericFactory,
        PoseSearchDatabase=_PoseSearchDatabase,
        PoseSearchDatabaseFactory=_GenericFactory,
        ChooserTable=_ChooserTable,
        ChooserTableFactory=_GenericFactory,
        AimOffsetBlendSpace=_AimOffsetBlendSpace,
        AimOffsetBlendSpaceFactoryNew=_GenericFactory,
        AnimMontage=_AnimMontage,
        AnimMontageFactory=_GenericFactory,
        ContextualAnimSceneAsset=_ContextualAnimSceneAsset,
        ContextualAnimSceneAssetFactory=_GenericFactory,
        Skeleton=None,
        AnimSequence=None,
    )
    return mock_ue, assets, metadata


class TestCombatCoverAnimsBuilder(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.combat_spec = json.loads(COMBAT_SPEC_PATH.read_text(encoding="utf-8"))
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        cls.plan = bcca.build_combat_cover_asset_plan(COMBAT_SPEC_PATH, MANIFEST_PATH)
        cls.validation = bcca.validate_combat_cover_spec(COMBAT_SPEC_PATH, MANIFEST_PATH)

    def test_01_py_compile_and_offline_validate_cli_exit_zero(self) -> None:
        py_compile.compile(str(SCRIPT_PATH), doraise=True)
        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--offline-validate"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"--offline-validate failed:\n{proc.stdout}\n{proc.stderr}")
        self.assertIn("[script] done", proc.stdout)
        self.assertIn("[Validation] PASS", proc.stdout)
        self.assertIn("vs2_catalog=43/43", proc.stdout)

    def test_02_dry_run_deterministic_report_and_ue_flag_tolerance(self) -> None:
        self.assertEqual(bcca.DEFAULT_REPORT_PATH.name, "combat_cover_anims_report.json")
        self.assertEqual(
            bcca.DEFAULT_REPORT_PATH.relative_to(REPO_ROOT),
            Path("Saved/Reports/combat_cover_anims_report.json"),
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            out_a = Path(tmpdir) / "report_a.json"
            out_b = Path(tmpdir) / "report_b.json"

            proc_a = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "--dry-run", "--out", str(out_a)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_a.returncode, 0, f"--dry-run failed:\n{proc_a.stdout}\n{proc_a.stderr}")
            self.assertIn("[script] done", proc_a.stdout)
            self.assertTrue(out_a.is_file())

            # Run via env vars + arbitrary Unreal Engine CLI flags (-NullRHI -Unattended)
            env = {
                **os.environ,
                "SPACEGAME_DRY_RUN": "1",
                "SPACEGAME_JSON_OUT": str(out_b),
            }
            proc_b = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "-NullRHI", "-Unattended", "-NoSound"],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_b.returncode, 0, f"UE-flag env run failed:\n{proc_b.stdout}\n{proc_b.stderr}")
            self.assertIn("[script] done", proc_b.stdout)
            self.assertTrue(out_b.is_file())

            # Determinism check: byte-for-byte identical JSON report across runs
            text_a = out_a.read_text(encoding="utf-8")
            text_b = out_b.read_text(encoding="utf-8")
            self.assertEqual(text_a, text_b, "JSON report must be completely deterministic across runs")

            rep = json.loads(text_a)
            self.assertEqual(rep["schema"], "spacegame_combat_cover_anims_report_v1")
            self.assertTrue(rep["validation"]["passed"])
            self.assertEqual(rep["vs2_43_asset_alignment"]["vs2_expected_total"], 43)
            self.assertEqual(rep["plan_summary"]["counts"]["pose_search_schemas"], 2)
            self.assertEqual(rep["plan_summary"]["counts"]["pose_search_databases"], 6)
            self.assertEqual(rep["plan_summary"]["counts"]["combat_montages_total"], 17)
            self.assertEqual(rep["plan_summary"]["counts"]["contextual_anims_primary"], 5)

    def test_03_all_43_vs2_assets_exact_parity_with_verify_gasp_clip_coverage(self) -> None:
        self.assertTrue(self.validation["passed"], f"Validation errors: {self.validation['errors']}")

        # Cross-verify against verify_gasp_clip_coverage.build_required_clip_catalog
        full_catalog, _ = vgcc.build_required_clip_catalog(self.manifest, self.combat_spec)
        expected_vs2 = [req for req in full_catalog if req.vertical_slice == "VS2"]
        expected_paths = {req.asset_path for req in expected_vs2}
        self.assertEqual(len(expected_vs2), 43, f"Expected 43 VS2 entries from verify_gasp_clip_coverage, got {len(expected_vs2)}")

        plan_vs2 = self.plan["vs2_catalog"]
        plan_paths = {entry["asset_path"] for entry in plan_vs2}
        self.assertEqual(len(plan_vs2), 43)
        self.assertEqual(
            plan_paths,
            expected_paths,
            f"VS2 43-asset mismatch!\nMissing: {sorted(expected_paths - plan_paths)}\nExtra: {sorted(plan_paths - expected_paths)}",
        )

    def test_04_schemas_databases_aim_offset_montage_slots_and_contextual_anims(self) -> None:
        # 2 UPoseSearchSchemas under canonical /Game/Animation/GASP/MotionMatching
        schema_paths = [s["asset_path"] for s in self.plan["pose_search_schemas"]]
        self.assertEqual(
            schema_paths,
            [
                "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
                "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Carry",
            ],
        )

        # 6 UPoseSearchDatabases under /Game/Animation/GASP/Databases with exact schema bindings
        db_map = {d["asset_name"]: d for d in self.plan["pose_search_databases"]}
        self.assertEqual(
            set(db_map.keys()),
            {
                "PSD_Armed_Rifle_LowReady",
                "PSD_Armed_Rifle_ADS",
                "PSD_Combat_CoverLow",
                "PSD_Combat_CoverHigh",
                "PSD_Combat_UnarmedCQC",
                "PSD_Carry_CargoCrate",
            },
        )
        for combat_db in (
            "PSD_Armed_Rifle_LowReady",
            "PSD_Armed_Rifle_ADS",
            "PSD_Combat_CoverLow",
            "PSD_Combat_CoverHigh",
            "PSD_Combat_UnarmedCQC",
        ):
            self.assertEqual(db_map[combat_db]["schema_path"], "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat")
        self.assertEqual(
            db_map["PSD_Carry_CargoCrate"]["schema_path"],
            "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Carry",
        )

        # AimOffset 8-way spec
        ao = self.plan["aim_offset"]
        self.assertEqual(ao["asset_path"], "/Game/Animation/MetaHuman/Combat/MH_Rifle_ADS_AimOffset")
        self.assertEqual(ao["strafe_directions"], 8)
        self.assertEqual(ao["yaw_range_deg"], [-90.0, 90.0])
        self.assertEqual(ao["pitch_range_deg"], [-65.0, 70.0])

        # Exact 17 combat montages (1 recoil + 5 low cover + 5 high cover + 6 CQC melee) and exact slot names
        montage_slots = {m["asset_path"]: m["montage_slot"] for m in self.plan["combat_montages"]}
        expected_slots = {
            "/Game/Animation/MetaHuman/Combat/AM_Rifle_FireRecoil_Additive": "UpperBody.AdditiveRecoil",
            "/Game/Animation/MetaHuman/Combat/AM_CoverLow_Enter": "FullBody.CoverTransition",
            "/Game/Animation/MetaHuman/Combat/AM_CoverLow_PopUpFire": "FullBody.CoverPeek",
            "/Game/Animation/MetaHuman/Combat/AM_CoverLow_LeanLeftFire": "FullBody.CoverPeek",
            "/Game/Animation/MetaHuman/Combat/AM_CoverLow_LeanRightFire": "FullBody.CoverPeek",
            "/Game/Animation/MetaHuman/Combat/AM_CoverLow_Exit": "FullBody.CoverTransition",
            "/Game/Animation/MetaHuman/Combat/AM_CoverHigh_Enter": "FullBody.CoverTransition",
            "/Game/Animation/MetaHuman/Combat/AM_CoverHigh_PeekLeftFire": "FullBody.CoverPeek",
            "/Game/Animation/MetaHuman/Combat/AM_CoverHigh_PeekRightFire": "FullBody.CoverPeek",
            "/Game/Animation/MetaHuman/Combat/AM_CoverHigh_SwapShoulder": "UpperBody.CoverTransition",
            "/Game/Animation/MetaHuman/Combat/AM_CoverHigh_Exit": "FullBody.CoverTransition",
            "/Game/Animation/MetaHuman/Combat/AM_CQC_Jab_L": "UpperBody.MeleeStrike",
            "/Game/Animation/MetaHuman/Combat/AM_CQC_Cross_R": "UpperBody.MeleeStrike",
            "/Game/Animation/MetaHuman/Combat/AM_CQC_Hook_R": "FullBody.MeleeHeavy",
            "/Game/Animation/MetaHuman/Combat/AM_CQC_BlockGuard": "UpperBody.MeleeDefense",
            "/Game/Animation/MetaHuman/Combat/AM_CQC_SlipDodge": "FullBody.MeleeEvade",
            "/Game/Animation/MetaHuman/Combat/AM_CQC_HitReact_Directional": "FullBody.HitReact",
        }
        self.assertEqual(len(montage_slots), 17)
        self.assertEqual(montage_slots, expected_slots)

        # 5 Primary UContextualAnimSceneAssets + manifest bunk alias
        ca_paths = {c["asset_path"] for c in self.plan["contextual_anims"]}
        self.assertEqual(
            ca_paths,
            {
                "/Game/Animation/Contextual/CA_CQC_GrappleBreak_Paired",
                "/Game/Animation/Contextual/CA_Lie_Bunk_Sleep",
                "/Game/Animation/Contextual/CA_Sit_TurretGunner",
                "/Game/Animation/Contextual/CA_Crate_Pickup",
                "/Game/Animation/Contextual/CA_Crate_Drop",
            },
        )
        aliases = {a for c in self.plan["contextual_anims"] for a in c.get("manifest_aliases", [])}
        self.assertIn("/Game/Animation/Contextual/CA_Bunk_LieDown_Sleep", aliases)

        # VS2 Smart-Object montages (4 bunk + 4 turret + 2 crate = 10)
        so_paths = {m["asset_path"] for m in self.plan["smart_object_montages"]}
        self.assertEqual(len(so_paths), 10)
        for required_so in (
            "/Game/Animation/Montages/SmartObjects/AM_Enter_Bunk_LieDown",
            "/Game/Animation/Montages/SmartObjects/AM_Loop_Bunk_SleepSupine",
            "/Game/Animation/Montages/SmartObjects/AM_Loop_Bunk_RestSide",
            "/Game/Animation/Montages/SmartObjects/AM_Exit_Bunk_SitUpStand",
            "/Game/Animation/Montages/SmartObjects/AM_Enter_Ship_TurretChair",
            "/Game/Animation/Montages/SmartObjects/AM_Loop_Ship_TurretTrackDual",
            "/Game/Animation/Montages/SmartObjects/AM_Loop_Ship_TurretFireBrace",
            "/Game/Animation/Montages/SmartObjects/AM_Exit_Ship_TurretChair",
            "/Game/Animation/Montages/SmartObjects/AM_Enter_Crate_PickupTwoHand",
            "/Game/Animation/Montages/SmartObjects/AM_Exit_Crate_DropTwoHand",
        ):
            self.assertIn(required_so, so_paths)

    def test_05_combat_and_carry_speed_monotonicity(self) -> None:
        self.assertTrue(self.validation["combat_speed_monotonic_ok"])
        self.assertTrue(self.validation["carry_speed_monotonic_ok"])

        cs = self.validation["combat_speeds_cm_per_sec"]
        self.assertEqual(cs["CombatCoverLow"], 90.0)
        self.assertEqual(cs["CombatCoverHigh"], 105.0)
        self.assertEqual(cs["ArmedAimRifle"], 125.0)
        self.assertEqual(cs["ArmedPatrolRifleLow"], 150.0)
        self.assertEqual(cs["HandToHandGuard"], 165.0)
        self.assertTrue(
            cs["CombatCoverLow"]
            < cs["CombatCoverHigh"]
            < cs["ArmedAimRifle"]
            < cs["ArmedPatrolRifleLow"]
            < cs["HandToHandGuard"]
        )

        ps = self.validation["carry_speeds_cm_per_sec"]
        self.assertEqual(ps["CarryCargoCrateTwoHand"], 110.0)
        self.assertEqual(ps["HoldDrinkGlass"], 120.0)
        self.assertEqual(ps["RelaxedWalk"], 135.0)
        self.assertEqual(ps["BriskWalk"], 185.0)
        self.assertEqual(ps["Jog"], 360.0)
        self.assertTrue(
            ps["CarryCargoCrateTwoHand"]
            < ps["HoldDrinkGlass"]
            < ps["RelaxedWalk"]
            < ps["BriskWalk"]
            < ps["Jog"]
        )
        self.assertLess(cs["HandToHandGuard"], ps["Jog"])

    def test_06_all_25_cover_props_across_8_families_consistent_with_cover_recipes(self) -> None:
        counts = self.plan["counts"]
        self.assertEqual(counts["cover_families"], 8)
        self.assertEqual(counts["cover_props_total"], 25)
        self.assertEqual(counts["cover_props_low"], 17)
        self.assertEqual(counts["cover_props_high"], 8)

        expected_families = {
            "cargo_crate",
            "bar_counter",
            "diner_booth",
            "plaza_bench",
            "console_panel",
            "workbench",
            "bulkhead_corner",
            "concrete_barrier",
        }
        self.assertEqual(set(self.plan["cover_families"]), expected_families)

        low_props = [p for p in self.plan["cover_props"] if p["cover_overlay"] == "CombatCoverLow"]
        high_props = [p for p in self.plan["cover_props"] if p["cover_overlay"] == "CombatCoverHigh"]
        self.assertEqual(len(low_props), 17)
        self.assertEqual(len(high_props), 8)

        # Verify cover stance recipes align identically with classifier rules
        rules = self.plan["cover_classifier_rules"]
        low_stance_contract = self.combat_spec["armed_and_prop_stances"]["CombatCoverLow"]["cover_geometry_contract"]
        high_stance_contract = self.combat_spec["armed_and_prop_stances"]["CombatCoverHigh"]["cover_geometry_contract"]
        self.assertEqual(low_stance_contract["height_range_m"], rules["low_cover_effective_height_range_m"])
        self.assertEqual(high_stance_contract["min_height_m"], rules["high_cover_min_effective_height_m"])
        self.assertEqual(low_stance_contract["cover_standoff_m"], rules["agent_standoff_from_face_m"])
        self.assertEqual(high_stance_contract["cover_standoff_m"], rules["agent_standoff_from_face_m"])

        lo_min, lo_max = low_stance_contract["height_range_m"]
        hi_min = high_stance_contract["min_height_m"]
        for p in low_props:
            self.assertGreaterEqual(p["effective_cover_height_m"], lo_min, f"{p['part_id']} too short")
            self.assertLessEqual(p["effective_cover_height_m"], lo_max, f"{p['part_id']} too tall for Low cover")
            self.assertTrue(p["allow_popup_fire"], f"{p['part_id']} low cover must allow popup fire")
            self.assertTrue(p["ue_static_mesh"].startswith("/Game/"))
        for p in high_props:
            self.assertGreaterEqual(p["effective_cover_height_m"], hi_min, f"{p['part_id']} too short for High cover")
            self.assertFalse(p["allow_popup_fire"], f"{p['part_id']} high cover must disallow popup fire")
            self.assertTrue(p["ue_static_mesh"].startswith("/Game/"))

    def test_07_zero_hardcoded_crash_paths_on_ue58_linux_headless(self) -> None:
        source = SCRIPT_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)

        # 1. No hardcoded workstation paths or Windows drive paths
        self.assertNotIn("/Users/", source)
        self.assertNotIn("C:\\\\", source)

        # 2. `import unreal` must live inside a Try/Except block (never bare module-level crash)
        top_level_bare_unreal = [
            node
            for node in tree.body
            if isinstance(node, ast.Import) and any(a.name == "unreal" for a in node.names)
        ]
        self.assertEqual(top_level_bare_unreal, [], "import unreal must be guarded by try/except ImportError")

        # 3. `parse_known_args` used so UE headless flags never trigger argparse SystemExit
        self.assertIn("parse_known_args", source)
        self.assertIn("if not HAS_UNREAL:", source)

        # 4. Headless resilience test A: plugins missing, raw Fab clip folders absent, skeleton missing
        bare_mock_ue = types.SimpleNamespace(
            log=lambda _msg: None,
            log_warning=lambda _msg: None,
            EditorAssetLibrary=types.SimpleNamespace(
                does_directory_exist=lambda _p: False,
                make_directory=lambda _p: True,
                does_asset_exist=lambda _p: False,
                load_asset=lambda _p: None,
            ),
        )
        with mock.patch.object(bcca, "HAS_UNREAL", True), mock.patch.object(bcca, "unreal", bare_mock_ue):
            rep_bare = bcca.run_combat_cover_pipeline(offline_validate=False, dry_run=False)
            self.assertTrue(rep_bare["validation"]["passed"])
            self.assertFalse(rep_bare["target_body_skeleton_loaded"])
            self.assertEqual(rep_bare["clip_discovery"]["discovered_count"], 0)
            self.assertFalse(rep_bare["build"]["pose_search"]["plugin_available"])
            self.assertFalse(rep_bare["build"]["contextual_anims"]["plugin_available"])
            self.assertEqual(rep_bare["vs2_43_asset_alignment"]["vs2_expected_total"], 43)

        # 5. Headless resilience test B: full UE 5.8.4 mock build + idempotent second run
        mock_ue, mock_assets, mock_meta = _make_full_mock_unreal(
            prepopulated_clips=[
                "/Game/Animation/MetaHuman/Retargeted/MH_A_Rifle_LowReady_Walk",
                "/Game/Animation/GASP/RawClips/Combat/Rifle/A_Rifle_ADS_Strafe",
                "/Game/Animation/GASP/RawClips/Carry/A_CarryCrate_Walk_Fwd",
            ]
        )
        with mock.patch.object(bcca, "HAS_UNREAL", True), mock.patch.object(bcca, "unreal", mock_ue):
            rep1 = bcca.run_combat_cover_pipeline(offline_validate=False, dry_run=False)
            self.assertTrue(rep1["validation"]["passed"])
            self.assertTrue(rep1["target_body_skeleton_loaded"])
            self.assertEqual(len(rep1["build"]["pose_search"]["schemas_created"]), 2)
            self.assertEqual(len(rep1["build"]["pose_search"]["databases_created"]), 6)
            self.assertEqual(rep1["build"]["pose_search"]["chooser_status"], "created")
            self.assertEqual(rep1["build"]["aim_offset"]["status"], "created")
            self.assertEqual(len(rep1["build"]["montages"]["created_assets"]), 27)  # 17 combat + 10 smart-object
            self.assertEqual(len(rep1["build"]["contextual_anims"]["created_assets"]), 5)
            self.assertEqual(
                rep1["build"]["contextual_anims"]["alias_created_assets"],
                ["/Game/Animation/Contextual/CA_Bunk_LieDown_Sleep"],
            )
            # Matched clips attached to their databases
            db_clips = rep1["build"]["pose_search"]["database_clip_status"]
            self.assertGreaterEqual(db_clips["PSD_Armed_Rifle_LowReady"]["attached_clip_count"], 1)
            self.assertGreaterEqual(db_clips["PSD_Armed_Rifle_ADS"]["attached_clip_count"], 1)
            self.assertGreaterEqual(db_clips["PSD_Carry_CargoCrate"]["attached_clip_count"], 1)
            # Recoil montage slot stamped accurately
            recoil_obj = mock_assets["/Game/Animation/MetaHuman/Combat/AM_Rifle_FireRecoil_Additive"]
            self.assertEqual(recoil_obj.props["slot_anim_tracks"][0].slot_name, "UpperBody.AdditiveRecoil")
            self.assertEqual(
                mock_meta["/Game/Animation/MetaHuman/Combat/AM_Rifle_FireRecoil_Additive"]["SpaceGameMontageSlot"],
                "UpperBody.AdditiveRecoil",
            )

            # Second run must be 100% idempotent (0 newly created assets, no duplicate DB clips)
            rep2 = bcca.run_combat_cover_pipeline(offline_validate=False, dry_run=False)
            self.assertEqual(len(rep2["build"]["pose_search"]["schemas_created"]), 0)
            self.assertEqual(len(rep2["build"]["pose_search"]["schemas_existing"]), 2)
            self.assertEqual(len(rep2["build"]["pose_search"]["databases_created"]), 0)
            self.assertEqual(len(rep2["build"]["pose_search"]["databases_existing"]), 6)
            self.assertEqual(rep2["build"]["aim_offset"]["status"], "existing_updated")
            self.assertEqual(len(rep2["build"]["montages"]["created_assets"]), 0)
            self.assertEqual(len(rep2["build"]["montages"]["existing_assets"]), 27)
            self.assertEqual(len(rep2["build"]["contextual_anims"]["created_assets"]), 0)
            self.assertEqual(len(rep2["build"]["contextual_anims"]["existing_assets"]), 5)
            self.assertEqual(
                rep2["build"]["pose_search"]["database_clip_status"]["PSD_Carry_CargoCrate"]["attached_clip_count"],
                rep1["build"]["pose_search"]["database_clip_status"]["PSD_Carry_CargoCrate"]["attached_clip_count"],
            )


if __name__ == "__main__":
    unittest.main()
