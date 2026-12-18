#!/usr/bin/env python3
"""
Unit tests for Zero-Manual-Click Post-Download GASP Database Populator & AnimBP Wirer
(`Tools/unreal/populate_gasp_databases_and_animbp.py`).

Run locally without Unreal Engine:
    python3 -m unittest Tools/tests/test_populate_gasp_databases_and_animbp.py -v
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
SCRIPT_PATH = UNREAL_TOOLS_DIR / "populate_gasp_databases_and_animbp.py"
MANIFEST_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"
COMBAT_SPEC_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "combat_cover_and_weapon_stances.json"

if str(UNREAL_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_TOOLS_DIR))

import populate_gasp_databases_and_animbp as pgda  # noqa: E402


class _MockPin:
    def __init__(self) -> None:
        self.links: list[_MockPin] = []

    def make_link_to(self, other: _MockPin) -> None:
        self.links.append(other)


class _MockGraphNode:
    def __init__(self, cls_name: str) -> None:
        self.cls_name = cls_name
        self.props: dict[str, object] = {}
        self.in_pin = _MockPin()
        self.out_pin = _MockPin()

    def set_editor_property(self, name: str, val: object) -> None:
        self.props[name] = val

    def get_input_pin(self) -> _MockPin:
        return self.in_pin

    def get_output_pin(self) -> _MockPin:
        return self.out_pin


class _MockEdGraph:
    def __init__(self, name: str = "AnimGraph", allow_add: bool = True) -> None:
        self._name = name
        self._allow_add = allow_add
        self.nodes: list[_MockGraphNode] = [_MockGraphNode("AnimGraphNode_Root")]

    def get_name(self) -> str:
        return self._name

    def get_editor_property(self, name: str) -> object:
        if name == "nodes":
            return self.nodes
        return None

    def add_node(self, node_cls: type) -> _MockGraphNode | None:
        if not self._allow_add:
            raise RuntimeError("EdGraph.add_node disabled in readonly AnimGraph mock")
        node = _MockGraphNode(node_cls.__name__)
        self.nodes.append(node)
        return node


class _MockUEAsset:
    def __init__(self, asset_path: str, cls_name: str, *, attach_mode: str = "add_animation") -> None:
        self.asset_path = asset_path
        self.cls_name = cls_name
        self._attach_mode = attach_mode
        self.props: dict[str, object] = {
            "schema": None,
            "skeleton": None,
            "animation_assets": [],
            "parent_class": None,
            "function_graphs": [],
            "ubergraph_pages": [],
        }
        self._anims: list[_MockUEAsset] = []
        self.rebuild_count = 0

    def get_path_name(self) -> str:
        return self.asset_path

    def get_editor_property(self, name: str) -> object:
        return self.props.get(name)

    def set_editor_property(self, name: str, val: object) -> None:
        self.props[name] = val

    def request_rebuild(self) -> None:
        self.rebuild_count += 1

    def get_num_animation_assets(self) -> int:
        if self._attach_mode == "editor_property":
            return len(self.props["animation_assets"])  # type: ignore[arg-type]
        return len(self._anims)

    def get_animation_asset(self, index: int) -> object:
        if self._attach_mode == "editor_property":
            entry = self.props["animation_assets"][index]  # type: ignore[index]
            return getattr(entry, "sequence", None)
        return self._anims[index]

    def add_animation(self, seq: _MockUEAsset) -> None:
        if self._attach_mode != "add_animation":
            raise AttributeError("add_animation disabled in this attach_mode")
        self._anims.append(seq)

    def add_animation_asset(self, entry: object) -> None:
        if self._attach_mode != "add_animation_asset_wrapper":
            raise AttributeError("add_animation_asset disabled in this attach_mode")
        seq = getattr(entry, "sequence", None)
        if seq is None:
            raise TypeError("Expected PoseSearchDatabaseSequence wrapper")
        self._anims.append(seq)


def _make_mock_ue58(
    retargeted_clips: list[str],
    *,
    allow_animgraph_authoring: bool = True,
    attach_mode: str = "add_animation",
    include_cpp_editor_tools: bool = False,
) -> tuple[types.SimpleNamespace, dict[str, _MockUEAsset], dict[str, dict[str, str]]]:
    assets: dict[str, _MockUEAsset] = {}
    directories: set[str] = {"/Game", "/Game/Animation"}
    metadata: dict[str, dict[str, str]] = {}

    def _register_dir(folder: str) -> None:
        parts = folder.strip("/").split("/")
        for i in range(1, len(parts) + 1):
            directories.add("/" + "/".join(parts[:i]))

    # Populate retargeted AnimSequence clips
    for pkg in retargeted_clips:
        clean = pkg.split(".", 1)[0]
        assets[clean] = _MockUEAsset(clean, "AnimSequence")
        _register_dir(clean.rsplit("/", 1)[0])

    # Pre-create ControlRig & Face mood pose assets
    assets[pgda.CONTROL_RIG_FBIK_PATH] = _MockUEAsset(pgda.CONTROL_RIG_FBIK_PATH, "ControlRigBlueprint")
    for mood_p in pgda.FACE_MOOD_POSE_ASSETS:
        assets[mood_p] = _MockUEAsset(mood_p, "PoseAsset")

    # Pre-create Body & Face AnimBP scaffolds (Body initially inherits generic AnimInstance to test reparenting!)
    class _SpaceAnimInstance:
        @staticmethod
        def get_path_name() -> str:
            return pgda.SPACE_ANIM_INSTANCE_CLASS_PATH

    class _AnimInstance:
        @staticmethod
        def get_path_name() -> str:
            return "/Script/Engine.AnimInstance"

    body_bp = _MockUEAsset(pgda.BODY_ANIM_BP_PATH, "AnimBlueprint")
    body_bp.props["parent_class"] = _AnimInstance
    body_graph = _MockEdGraph("AnimGraph", allow_add=allow_animgraph_authoring)
    body_bp.props["function_graphs"] = [body_graph]
    assets[pgda.BODY_ANIM_BP_PATH] = body_bp

    face_bp = _MockUEAsset(pgda.FACE_ANIM_BP_PATH, "AnimBlueprint")
    face_bp.props["parent_class"] = _AnimInstance
    face_graph = _MockEdGraph("AnimGraph", allow_add=allow_animgraph_authoring)
    face_bp.props["function_graphs"] = [face_graph]
    assets[pgda.FACE_ANIM_BP_PATH] = face_bp

    class _PoseSearchSchema:
        pass

    class _PoseSearchDatabase:
        pass

    class _PoseSearchDatabaseSequence:
        def __init__(self) -> None:
            self.sequence: object = None

        def set_editor_property(self, name: str, val: object) -> None:
            if name == "sequence":
                self.sequence = val

    class _GenericFactory:
        def set_editor_property(self, _name: str, _val: object) -> None:
            pass

    class _EditorAssetLibrary:
        @staticmethod
        def does_directory_exist(path: str) -> bool:
            return path in directories

        @staticmethod
        def make_directory(path: str) -> bool:
            _register_dir(path)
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
        def set_metadata_tag(asset_obj: _MockUEAsset, tag: str, val: str) -> None:
            metadata.setdefault(asset_obj.asset_path, {})[tag] = val

    class _AssetTools:
        @staticmethod
        def create_asset(name: str, folder: str, asset_cls: type, _factory: object) -> _MockUEAsset:
            pkg = f"{folder.rstrip('/')}/{name}"
            obj = _MockUEAsset(pkg, asset_cls.__name__.lstrip("_"), attach_mode=attach_mode)
            assets[pkg] = obj
            return obj

    class _AssetToolsHelpers:
        @staticmethod
        def get_asset_tools() -> _AssetTools:
            return _AssetTools()

    class _AssetRegistry:
        @staticmethod
        def get_assets_by_path(root: str, recursive: bool = True) -> list[types.SimpleNamespace]:
            prefix = root.rstrip("/") + "/"
            return [
                types.SimpleNamespace(
                    package_name=pkg,
                    asset_name=pkg.rsplit("/", 1)[-1],
                    asset_class_path=types.SimpleNamespace(asset_name=obj.cls_name),
                )
                for pkg, obj in sorted(assets.items())
                if pkg.startswith(prefix) or pkg == root
            ]

    class _AssetRegistryHelpers:
        @staticmethod
        def get_asset_registry() -> _AssetRegistry:
            return _AssetRegistry()

    class _BlueprintEditorLibrary:
        @staticmethod
        def compile_blueprint(_bp: object) -> None:
            pass

        @staticmethod
        def reparent_blueprint(bp: _MockUEAsset, new_parent: object) -> None:
            bp.props["parent_class"] = new_parent

        @staticmethod
        def find_graph(bp: _MockUEAsset, name: str) -> object | None:
            for g in bp.props.get("function_graphs") or []:  # type: ignore[union-attr]
                if g.get_name() == name:
                    return g
            return None

    ns_kwargs: dict[str, object] = {
        "log": lambda _msg: None,
        "log_warning": lambda _msg: None,
        "EditorAssetLibrary": _EditorAssetLibrary,
        "AssetToolsHelpers": _AssetToolsHelpers,
        "AssetRegistryHelpers": _AssetRegistryHelpers,
        "BlueprintEditorLibrary": _BlueprintEditorLibrary,
        "SpaceAnimInstance": _SpaceAnimInstance,
        "AnimInstance": _AnimInstance,
        "PoseSearchSchema": _PoseSearchSchema,
        "PoseSearchSchemaFactory": _GenericFactory,
        "PoseSearchDatabase": _PoseSearchDatabase,
        "PoseSearchDatabaseFactory": _GenericFactory,
        "PoseSearchDatabaseSequence": _PoseSearchDatabaseSequence,
        "AnimSequence": None,
    }
    if allow_animgraph_authoring:
        ns_kwargs.update(
            {
                "EdGraph": _MockEdGraph,
                "AnimGraphNode_MotionMatching": type("AnimGraphNode_MotionMatching", (), {}),
                "AnimGraphNode_Slot": type("AnimGraphNode_Slot", (), {}),
                "AnimGraphNode_LayeredBoneBlend": type("AnimGraphNode_LayeredBoneBlend", (), {}),
                "AnimGraphNode_ControlRig": type("AnimGraphNode_ControlRig", (), {}),
                "AnimGraphNode_CopyPoseFromMesh": type("AnimGraphNode_CopyPoseFromMesh", (), {}),
                "AnimGraphNode_RigLogic": type("AnimGraphNode_RigLogic", (), {}),
                "AnimGraphNode_PoseBlendNode": type("AnimGraphNode_PoseBlendNode", (), {}),
                "AnimGraphNode_Root": type("AnimGraphNode_Root", (), {}),
            }
        )

    if include_cpp_editor_tools:
        class _SpaceAnimEditorTools:
            @staticmethod
            def populate_pose_search_database(
                database: _MockUEAsset,
                sequences: list[_MockUEAsset],
                b_clear_existing: bool = False,
            ) -> int:
                if database is None:
                    return 0
                if b_clear_existing:
                    database._anims.clear()
                seen: set[int] = set()
                added = 0
                for seq in sequences:
                    if seq is None or id(seq) in seen:
                        continue
                    seen.add(id(seq))
                    database._anims.append(seq)
                    added += 1
                return added

            @staticmethod
            def get_pose_search_database_asset_count(database: _MockUEAsset) -> int:
                return len(database._anims) if database is not None else 0

        ns_kwargs["SpaceAnimEditorTools"] = _SpaceAnimEditorTools

    return types.SimpleNamespace(**ns_kwargs), assets, metadata


class TestPopulateGaspDatabasesAndAnimBP(unittest.TestCase):
    def test_01_py_compile_offline_validate_and_dry_run_deterministic(self) -> None:
        py_compile.compile(str(SCRIPT_PATH), doraise=True)
        self.assertEqual(
            pgda.DEFAULT_REPORT_PATH.relative_to(REPO_ROOT),
            Path("Saved/Reports/gasp_populate_animbp_report.json"),
        )

        proc_val = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--offline-validate"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc_val.returncode, 0, f"--offline-validate failed:\n{proc_val.stdout}\n{proc_val.stderr}")
        self.assertIn("[script] done", proc_val.stdout)
        self.assertIn("[Validation] PASS", proc_val.stdout)
        self.assertIn("databases=11/11", proc_val.stdout)

        with tempfile.TemporaryDirectory() as tmpdir:
            out_a = Path(tmpdir) / "gasp_a.json"
            out_b = Path(tmpdir) / "gasp_b.json"

            proc_a = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "--dry-run", "--out", str(out_a)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_a.returncode, 0, f"--dry-run failed:\n{proc_a.stdout}\n{proc_a.stderr}")
            self.assertIn("[script] done", proc_a.stdout)

            env = {**os.environ, "SPACEGAME_DRY_RUN": "1", "SPACEGAME_JSON_OUT": str(out_b)}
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

            text_a = out_a.read_text(encoding="utf-8")
            text_b = out_b.read_text(encoding="utf-8")
            self.assertEqual(text_a, text_b, "Dry-run JSON report must be deterministic byte-for-byte")

            rep = json.loads(text_a)
            self.assertEqual(rep["schema"], "spacegame_gasp_populate_animbp_report_v1")
            self.assertTrue(rep["validation"]["passed"])
            self.assertEqual(rep["stage1_databases"]["databases_total_count"], 11)
            self.assertEqual(len(rep["stage1_databases"]["per_database"]), 11)
            self.assertTrue(rep["stage3_verification"]["all_11_databases_valid"])

    def test_02_manifest_11_databases_4_schemas_and_aliases(self) -> None:
        val = pgda.validate_offline_contract(MANIFEST_PATH, COMBAT_SPEC_PATH)
        self.assertTrue(val["passed"], f"Offline validation errors: {val['errors']}")
        self.assertEqual(val["database_count"], 11)
        self.assertEqual(val["schema_count"], 4)

        # Confirm shorthand aliases translate cleanly to manifest-canonical names
        self.assertEqual(pgda.resolve_canonical_database_name("PSD_Locomotion_RelaxedWalk"), "PSD_Unarmed_WalkRelaxed")
        self.assertEqual(pgda.resolve_canonical_database_name("PSD_Locomotion_BriskWalk"), "PSD_Unarmed_WalkBrisk")
        self.assertEqual(pgda.resolve_canonical_database_name("PSD_Locomotion_Jog"), "PSD_Unarmed_JogSprint")
        self.assertEqual(pgda.resolve_canonical_database_name("PSD_Social_Drink"), "PSD_Seated_CivilianSocial")
        self.assertEqual(pgda.resolve_canonical_database_name("PSD_Seated_Pilot"), "PSD_Seated_ShipCrew")

    def test_03_realistic_gasp_lyra_mixamo_clip_classification_covers_all_11_dbs(self) -> None:
        # 22 real Epic Fab GASP UEFN patterns + 12 Lyra patterns + 10 Mixamo/SpaceGame patterns + 6 trap cases
        corpus: list[tuple[str, str, set[str]]] = [
            # --- Real Epic Fab GASP UEFN (22 clips) ---
            ("M_Neutral_Walk_Loop_F", "Locomotion/Walk/M_Neutral_Walk_Loop_F", {"PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"}),
            ("M_Neutral_Walk_Loop_B", "Locomotion/Walk/M_Neutral_Walk_Loop_B", {"PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"}),
            ("M_Neutral_Walk_Start_F", "Locomotion/Walk/M_Neutral_Walk_Start_F", {"PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"}),
            ("M_Neutral_Walk_Stop_L", "Locomotion/Walk/M_Neutral_Walk_Stop_L", {"PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"}),
            ("M_Neutral_Walk_Slow_F", "Locomotion/Walk/M_Neutral_Walk_Slow_F", {"PSD_Unarmed_WalkRelaxed"}),
            ("M_Neutral_Walk_Relaxed_F", "Locomotion/Walk/M_Neutral_Walk_Relaxed_F", {"PSD_Unarmed_WalkRelaxed"}),
            ("M_Neutral_Walk_Fast_F", "Locomotion/Walk/M_Neutral_Walk_Fast_F", {"PSD_Unarmed_WalkBrisk"}),
            ("M_Neutral_Walk_Brisk_F", "Locomotion/Walk/M_Neutral_Walk_Brisk_F", {"PSD_Unarmed_WalkBrisk"}),
            ("M_Neutral_Idle_Ready", "", {"PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"}),
            ("M_Neutral_TurnInPlace_L90", "", {"PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"}),
            ("M_Neutral_Pivot_180", "", {"PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"}),
            ("M_Neutral_Run_Start_L90", "", {"PSD_Unarmed_JogSprint"}),
            ("M_Neutral_Run_Loop_F", "", {"PSD_Unarmed_JogSprint"}),
            ("M_Neutral_Run_Stop_R", "", {"PSD_Unarmed_JogSprint"}),
            ("M_Neutral_Sprint_Loop_F", "", {"PSD_Unarmed_JogSprint"}),
            ("M_Neutral_Jump_Start", "", {"PSD_Unarmed_JogSprint"}),
            ("M_Neutral_Fall_Loop", "", {"PSD_Unarmed_JogSprint"}),
            ("M_Neutral_Land_Heavy", "", {"PSD_Unarmed_JogSprint"}),
            ("M_Neutral_Traversal_Vault_1m", "", {"PSD_Unarmed_JogSprint"}),
            ("M_Neutral_Crouch_Walk_F", "", {"PSD_Combat_CoverLow"}),
            ("A_Jog_Fwd", "", {"PSD_Unarmed_JogSprint"}),
            ("MH_MF_Walk_Fwd", "Retargeted/MH_MF_Walk_Fwd", {"PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"}),
            # --- Real Lyra Starter Game (12 clips) ---
            ("MM_Rifle_Jog_Fwd", "Combat/Rifle/MM_Rifle_Jog_Fwd", {"PSD_Armed_Rifle_LowReady"}),
            ("MM_Rifle_Walk_Fwd", "Combat/Rifle/MM_Rifle_Walk_Fwd", {"PSD_Armed_Rifle_LowReady"}),
            ("MM_Rifle_LowReady_Idle", "Combat/Rifle/MM_Rifle_LowReady_Idle", {"PSD_Armed_Rifle_LowReady"}),
            ("MM_Pistol_Idle", "Combat/Rifle/MM_Pistol_Idle", {"PSD_Armed_Rifle_LowReady"}),
            ("MM_Rifle_Fire", "Combat/Rifle/MM_Rifle_Fire", {"PSD_Armed_Rifle_ADS"}),
            ("MM_Rifle_ADS_Walk_Fwd", "Combat/Rifle/MM_Rifle_ADS_Walk_Fwd", {"PSD_Armed_Rifle_ADS"}),
            ("MM_Pistol_ADS_Strafe_L", "Combat/Rifle/MM_Pistol_ADS_Strafe_L", {"PSD_Armed_Rifle_ADS"}),
            ("MM_Rifle_Crouch_Idle", "Combat/Rifle/MM_Rifle_Crouch_Idle", {"PSD_Combat_CoverLow", "PSD_Armed_Rifle_LowReady"}),
            ("A_CoverLow_Idle_Peek", "Combat/Cover/A_CoverLow_Idle_Peek", {"PSD_Combat_CoverLow"}),
            ("A_CoverHigh_LeanPeek", "Combat/Cover/A_CoverHigh_LeanPeek", {"PSD_Combat_CoverHigh"}),
            ("MM_Unarmed_Walk_Fwd", "ShooterCore/Weapons/Rifle/MM_Unarmed_Walk_Fwd", {"PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"}),
            ("MM_Unarmed_Jog_Fwd", "ShooterCore/Anims/MM_Unarmed_Jog_Fwd", {"PSD_Unarmed_JogSprint"}),
            # --- CQC / Melee (3 clips) ---
            ("A_CQC_Guard_Strafe", "Combat/CQC/A_CQC_Guard_Strafe", {"PSD_Combat_UnarmedCQC"}),
            ("MM_Melee_Jab_L", "", {"PSD_Combat_UnarmedCQC"}),
            ("Boxing_Guard_Idle", "", {"PSD_Combat_UnarmedCQC"}),
            # --- Mixamo / SpaceGame Carry, Social, Drink, Seated, ShipCrew (10 clips) ---
            ("Carry_Box_Walk_Fwd", "Carry/Carry_Box_Walk_Fwd", {"PSD_Carry_CargoCrate"}),
            ("Carry_Box_Idle", "", {"PSD_Carry_CargoCrate"}),
            ("A_CarryCrate_Walk_Fwd", "", {"PSD_Carry_CargoCrate"}),
            ("Sitting_Talking", "Social/Sitting_Talking", {"PSD_Seated_CivilianSocial"}),
            ("Drinking_Idle", "Social/Drinking_Idle", {"PSD_Seated_CivilianSocial"}),
            ("Drinking_At_Bar_Stool", "", {"PSD_Seated_CivilianSocial"}),
            ("Diner_Booth_Eating", "", {"PSD_Seated_CivilianSocial"}),
            ("Pilot_Seat_HOTAS_Idle", "ShipCrew/Pilot_Seat_HOTAS_Idle", {"PSD_Seated_ShipCrew"}),
            ("Turret_Gunner_Track", "", {"PSD_Seated_ShipCrew"}),
            ("Bunk_Sleep_Supine", "", {"PSD_Seated_ShipCrew"}),
            # --- Anti-False-Positive Substring Traps (6 clips) ---
            ("Breathing_Idle", "", {"PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"}),  # "eat" in "breathing"
            ("Heads_Up_Walk", "", {"PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"}),  # "ads" in "heads"
            ("Position_Idle", "", {"PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"}),  # "sit" in "position"
            ("Cross_Arms_Idle", "", {"PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"}),  # "cross" not CQC
            ("Ship_Turret_Gun_Fire", "", {"PSD_Seated_ShipCrew"}),  # turret gun stays ShipCrew, not rifle
            ("Operate_WallPanel_Idle", "Interact/Operate_WallPanel_Idle", {"PSD_Unarmed_WalkRelaxed"}),
        ]

        coverage: dict[str, int] = {db: 0 for db in pgda.CANONICAL_DATABASE_ORDER}
        for stem, rel, expected_set in corpus:
            got = pgda.classify_clip_to_databases(stem, rel)
            self.assertEqual(
                set(got),
                expected_set,
                f"Misrouted clip stem={stem!r} rel={rel!r}: got={got}, expected={sorted(expected_set)}",
            )
            for db in got:
                coverage[db] += 1

        empty = [db for db, cnt in coverage.items() if cnt == 0]
        self.assertEqual(empty, [], f"Databases with zero classified clips: {empty}")

    def test_04_ue58_headless_ast_and_bare_empty_folder_safety(self) -> None:
        source = SCRIPT_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)

        self.assertNotIn("/Users/", source)
        self.assertNotIn("C:\\\\", source)
        bare_unreal_imports = [
            n for n in tree.body if isinstance(n, ast.Import) and any(a.name == "unreal" for a in n.names)
        ]
        self.assertEqual(bare_unreal_imports, [], "import unreal must be guarded by try/except ImportError")
        self.assertIn("parse_known_args", source)
        self.assertIn("if not HAS_UNREAL:", source)

        # Bare headless UE mock: zero plugins, empty folders, missing AnimBPs
        bare_ue = types.SimpleNamespace(
            log=lambda _msg: None,
            log_warning=lambda _msg: None,
            EditorAssetLibrary=types.SimpleNamespace(
                does_directory_exist=lambda _p: False,
                make_directory=lambda _p: True,
                does_asset_exist=lambda _p: False,
                load_asset=lambda _p: None,
            ),
        )
        with mock.patch.object(pgda, "HAS_UNREAL", True), mock.patch.object(pgda, "unreal", bare_ue):
            rep = pgda.run_populate_and_wire_pipeline(offline_validate=False, dry_run=False)
            self.assertTrue(rep["validation"]["passed"])
            self.assertEqual(rep["stage1_databases"]["total_clips_discovered"], 0)
            self.assertEqual(rep["stage1_databases"]["databases_populated_count"], 0)
            self.assertEqual(rep["stage2_animbps"]["body_animbp"]["animgraph_wiring_status"], "missing_animbp")
            self.assertTrue(rep["stage3_verification"]["fallback_active"])

    def test_05_mock_ue58_full_wiring_idempotency_and_api_fallbacks(self) -> None:
        sample_retargeted = [
            f"{pgda.RETARGETED_CLIP_ROOT}/MH_{stem}"
            for stem, _rel, _exp in pgda.GOLDEN_OFFLINE_CLIP_PROBES
        ]

        # Case A: Full mock UE 5.8.4 with writable AnimGraph + add_animation
        mock_ue, mock_assets, mock_meta = _make_mock_ue58(
            sample_retargeted,
            allow_animgraph_authoring=True,
            attach_mode="add_animation",
        )
        with mock.patch.object(pgda, "HAS_UNREAL", True), mock.patch.object(pgda, "unreal", mock_ue):
            rep1 = pgda.run_populate_and_wire_pipeline(offline_validate=False, dry_run=False)
            self.assertTrue(rep1["validation"]["passed"])
            self.assertEqual(rep1["stage1_databases"]["total_clips_discovered"], len(sample_retargeted))
            self.assertEqual(rep1["stage1_databases"]["databases_populated_count"], 11)
            for db_name in pgda.CANONICAL_DATABASE_ORDER:
                db_rep = rep1["stage1_databases"]["per_database"][db_name]
                self.assertTrue(db_rep["exists"], f"{db_name} missing")
                self.assertTrue(db_rep["schema_bound"], f"{db_name} schema unbound")
                self.assertGreaterEqual(db_rep["total_clips_in_db"], 1, f"{db_name} empty")
                self.assertEqual(db_rep["attach_api_used"], "add_animation")
                self.assertTrue(db_rep["saved"])

            # Stage 2: Body AnimBP reparented to USpaceAnimInstance, wired (>= 2 nodes), compiled
            body = rep1["stage2_animbps"]["body_animbp"]
            self.assertTrue(body["inherits_space_anim_instance"])
            self.assertTrue(body["compiled"])
            self.assertGreaterEqual(body["compiled_anim_node_count"], 2)
            self.assertTrue(body["passes_has_populated_anim_graph"])
            self.assertEqual(body["animgraph_wiring_status"], "wired_via_python")
            self.assertFalse(body["fallback_active"])

            face = rep1["stage2_animbps"]["face_animbp"]
            self.assertTrue(face["compiled"])
            self.assertGreaterEqual(face["compiled_anim_node_count"], 2)
            self.assertTrue(face["passes_has_populated_anim_graph"])

            self.assertTrue(rep1["stage3_verification"]["ready_to_render"])
            self.assertIn("-UseMetaHumanBodyAnimBP", rep1["stage3_verification"]["recommended_launch_flags"])
            self.assertIn(pgda.BODY_ANIM_BP_PATH, mock_meta)

            # Second run must be 100% idempotent (0 newly attached clips, AnimBPs reported already_populated)
            rep2 = pgda.run_populate_and_wire_pipeline(offline_validate=False, dry_run=False)
            self.assertEqual(rep2["stage1_databases"]["total_clips_attached_new"], 0)
            self.assertEqual(
                rep2["stage1_databases"]["total_clips_in_all_dbs"],
                rep1["stage1_databases"]["total_clips_in_all_dbs"],
            )
            self.assertEqual(rep2["stage2_animbps"]["body_animbp"]["animgraph_wiring_status"], "already_populated")

        # Case B: Read-only Python AnimGraph + alternate add_animation_asset(PoseSearchDatabaseSequence) API
        ro_ue, _ro_assets, _ro_meta = _make_mock_ue58(
            sample_retargeted,
            allow_animgraph_authoring=False,
            attach_mode="add_animation_asset_wrapper",
        )
        with mock.patch.object(pgda, "HAS_UNREAL", True), mock.patch.object(pgda, "unreal", ro_ue):
            rep_ro = pgda.run_populate_and_wire_pipeline(offline_validate=False, dry_run=False)
            self.assertEqual(rep_ro["stage1_databases"]["databases_populated_count"], 11)
            self.assertEqual(
                rep_ro["stage1_databases"]["per_database"]["PSD_Unarmed_WalkRelaxed"]["attach_api_used"],
                "add_animation_asset_PoseSearchDatabaseSequence",
            )
            self.assertEqual(
                rep_ro["stage2_animbps"]["body_animbp"]["animgraph_wiring_status"],
                "python_animgraph_api_readonly",
            )
            self.assertTrue(rep_ro["stage2_animbps"]["body_animbp"]["fallback_active"])
            self.assertEqual(rep_ro["stage3_verification"]["recommended_launch_flags"], [])

        # Case C: editor_property animation_assets fallback API
        ep_ue, _ep_assets, _ep_meta = _make_mock_ue58(
            sample_retargeted,
            allow_animgraph_authoring=False,
            attach_mode="editor_property",
        )
        with mock.patch.object(pgda, "HAS_UNREAL", True), mock.patch.object(pgda, "unreal", ep_ue):
            rep_ep = pgda.run_populate_and_wire_pipeline(offline_validate=False, dry_run=False)
            self.assertEqual(rep_ep["stage1_databases"]["databases_populated_count"], 11)
            self.assertEqual(
                rep_ep["stage1_databases"]["per_database"]["PSD_Armed_Rifle_ADS"]["attach_api_used"],
                "editor_property_animation_assets_PoseSearchDatabaseSequence",
            )

    def test_06_space_anim_editor_tools_preferred_attach_and_idempotency(self) -> None:
        sample_retargeted = [
            f"{pgda.RETARGETED_CLIP_ROOT}/MH_{stem}"
            for stem, _rel, _exp in pgda.GOLDEN_OFFLINE_CLIP_PROBES
        ]
        # Attach mode disabled for raw Python APIs so ONLY SpaceAnimEditorTools can attach clips!
        mock_ue, mock_assets, _mock_meta = _make_mock_ue58(
            sample_retargeted,
            allow_animgraph_authoring=False,
            attach_mode="disabled_python_api",
            include_cpp_editor_tools=True,
        )
        with mock.patch.object(pgda, "HAS_UNREAL", True), mock.patch.object(pgda, "unreal", mock_ue):
            rep1 = pgda.run_populate_and_wire_pipeline(offline_validate=False, dry_run=False)
            s1 = rep1["stage1_databases"]
            self.assertTrue(s1["cpp_editor_tools_available"])
            self.assertEqual(s1["clip_source_mode"], "retargeted_only")
            self.assertEqual(s1["databases_populated_count"], 11)
            for db_name in pgda.CANONICAL_DATABASE_ORDER:
                db_rep = s1["per_database"][db_name]
                self.assertEqual(
                    db_rep["attach_api_used"],
                    "SpaceAnimEditorTools.populate_pose_search_database",
                    f"{db_name} should prefer SpaceAnimEditorTools",
                )
                self.assertGreaterEqual(db_rep["total_clips_in_db"], 1)
                self.assertEqual(
                    len(mock_assets[f"{pgda.POSE_SEARCH_DB_FOLDER}/{db_name}"]._anims),
                    db_rep["total_clips_in_db"],
                )
                self.assertTrue(db_rep["saved"])

            # Second idempotent run with bClearExisting=True must preserve exact clip counts with 0 net growth
            rep2 = pgda.run_populate_and_wire_pipeline(offline_validate=False, dry_run=False)
            self.assertEqual(rep2["stage1_databases"]["total_clips_attached_new"], 0)
            self.assertEqual(
                rep2["stage1_databases"]["total_clips_in_all_dbs"],
                rep1["stage1_databases"]["total_clips_in_all_dbs"],
            )

    def test_07_retargeted_only_priority_and_ao_filtering(self) -> None:
        # 1. Pure-Python AimOffset filtering tests (must never enter any PoseSearchDatabase)
        ao_clips = (
            ("M_Neutral_AO_CC", "Locomotion/Walk/M_Neutral_AO_CC"),
            ("MH_M_Neutral_AO_LU", "Retargeted/MH_M_Neutral_AO_LU"),
            ("MH_M_Neutral_Walk_AO_RD", ""),
            ("MM_Rifle_AO_Center", "Combat/Rifle/MM_Rifle_AO_Center"),
            ("M_Neutral_Stand_AO", ""),
            ("AO_Pistol_LU", ""),
            ("M_Neutral_Idle_Center", "AimOffsets/M_Neutral_Idle_Center"),
        )
        for stem, rel in ao_clips:
            self.assertTrue(
                pgda.is_single_frame_aim_offset_pose(stem, rel),
                f"Expected AimOffset filter to catch {stem!r} ({rel!r})",
            )
            self.assertEqual(
                pgda.classify_clip_to_databases(stem, rel),
                [],
                f"Single-frame AimOffset {stem!r} must not classify into any PoseSearchDatabase",
            )

        # Confirm real AWS GASP/Lyra looping/transition clips are NOT filtered and route cleanly
        aws_real_clips: list[tuple[str, set[str]]] = [
            ("MH_M_Relaxed_Walk_F", {"PSD_Unarmed_WalkRelaxed"}),
            ("MH_M_Neutral_Run_F", {"PSD_Unarmed_JogSprint"}),
            ("MH_M_Neutral_Stand_Idle_01", {"PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"}),
            ("MH_M_interaction_bench_sit_idle", {"PSD_Seated_CivilianSocial"}),
            ("MH_MF_Unarmed_Walk_Fwd", {"PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"}),
            ("MH_M_relaxed_takedown_01", {"PSD_Combat_UnarmedCQC"}),
            ("MH_M_relaxed_ragdoll_shove_01", {"PSD_Combat_UnarmedCQC"}),
            ("MH_M_Neutral_Crouch_Walk_F", {"PSD_Combat_CoverLow"}),
        ]
        for stem, expected in aws_real_clips:
            self.assertFalse(pgda.is_single_frame_aim_offset_pose(stem, ""))
            self.assertEqual(set(pgda.classify_clip_to_databases(stem, "")), expected)

        # 2. Mixed Retargeted + RawClips mock: Retargeted MUST win exclusively (no raw SK_Mannequin mixing!)
        mixed_clips = [
            f"{pgda.RETARGETED_CLIP_ROOT}/MH_M_Relaxed_Walk_F",
            f"{pgda.RETARGETED_CLIP_ROOT}/MH_M_Neutral_Run_F",
            f"{pgda.RETARGETED_CLIP_ROOT}/MH_M_Neutral_AO_CC",
            f"{pgda.RETARGETED_CLIP_ROOT}/MH_M_Neutral_AO_LU",
            f"{pgda.RAW_CLIPS_ROOT}/Locomotion/Walk/RAW_SK_Mannequin_Walk_ShouldNotMix",
            f"{pgda.RAW_CLIPS_ROOT}/Combat/Rifle/RAW_SK_Mannequin_Rifle_ShouldNotMix",
        ]
        mock_ue, mock_assets, _meta = _make_mock_ue58(
            mixed_clips,
            allow_animgraph_authoring=False,
            include_cpp_editor_tools=True,
        )
        with mock.patch.object(pgda, "HAS_UNREAL", True), mock.patch.object(pgda, "unreal", mock_ue):
            rep = pgda.run_populate_and_wire_pipeline(offline_validate=False, dry_run=False)
            s1 = rep["stage1_databases"]
            self.assertEqual(s1["clip_source_mode"], "retargeted_only")
            self.assertEqual(s1["scanned_roots"], [pgda.RETARGETED_CLIP_ROOT])
            self.assertEqual(s1["total_clips_discovered"], 4)
            self.assertEqual(s1["skipped_aim_offset_count"], 2)
            self.assertEqual(s1["total_clips_classified"], 2)
            self.assertEqual(s1["unclassified_clips"], [])
            # Verify zero raw clips and zero _AO_ clips entered any database!
            for db_name in pgda.CANONICAL_DATABASE_ORDER:
                db_obj = mock_assets[f"{pgda.POSE_SEARCH_DB_FOLDER}/{db_name}"]
                for seq in db_obj._anims:
                    self.assertTrue(
                        seq.asset_path.startswith(pgda.RETARGETED_CLIP_ROOT + "/"),
                        f"Non-retargeted clip leaked into {db_name}: {seq.asset_path}",
                    )
                    self.assertNotIn("_ao_", seq.asset_path.lower())

        # 3. Empty Retargeted folder -> gracefully falls back to RawClips
        raw_only = [
            f"{pgda.RAW_CLIPS_ROOT}/Locomotion/Walk/M_Relaxed_Walk_F",
            f"{pgda.RAW_CLIPS_ROOT}/Locomotion/Jog/M_Neutral_Run_F",
        ]
        raw_ue, _raw_assets, _raw_meta = _make_mock_ue58(
            raw_only,
            allow_animgraph_authoring=False,
            include_cpp_editor_tools=True,
        )
        with mock.patch.object(pgda, "HAS_UNREAL", True), mock.patch.object(pgda, "unreal", raw_ue):
            rep_fb = pgda.run_populate_and_wire_pipeline(offline_validate=False, dry_run=False)
            self.assertEqual(rep_fb["stage1_databases"]["clip_source_mode"], "raw_clips_fallback")
            self.assertEqual(rep_fb["stage1_databases"]["total_clips_discovered"], 2)
            self.assertGreaterEqual(rep_fb["stage1_databases"]["databases_populated_count"], 2)

    def test_08_cpp_space_anim_editor_tools_static_audit(self) -> None:
        hdr_path = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceAnimEditorTools.h"
        cpp_path = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceAnimEditorTools.cpp"
        self.assertTrue(hdr_path.is_file(), f"Missing header: {hdr_path}")
        self.assertTrue(cpp_path.is_file(), f"Missing source: {cpp_path}")

        hdr = hdr_path.read_text(encoding="utf-8")
        cpp = cpp_path.read_text(encoding="utf-8")

        # Public header stays private-module-clean (forward declares only; PoseSearch included in .cpp under WITH_EDITOR)
        self.assertIn("class SPACEGAME_API USpaceAnimEditorTools : public UBlueprintFunctionLibrary", hdr)
        self.assertIn("PopulatePoseSearchDatabase(", hdr)
        self.assertIn("GetPoseSearchDatabaseAssetCount(", hdr)
        self.assertNotIn('PoseSearch/PoseSearchDatabase.h', hdr)

        # Source implements WITH_EDITOR guarded UE 5.8 PoseSearchDatabase.h calls cleanly
        self.assertIn("#if WITH_EDITOR", cpp)
        self.assertIn('#include "PoseSearch/PoseSearchDatabase.h"', cpp)
        self.assertIn("FPoseSearchDatabaseAnimationAsset", cpp)
        self.assertIn("Database->AddAnimationAsset(", cpp)
        self.assertIn("Database->RemoveAnimationAssetAt(", cpp)
        self.assertIn("Database->GetNumAnimationAssets()", cpp)
        self.assertIn("Database->Modify()", cpp)
        self.assertIn("Database->MarkPackageDirty()", cpp)

        # Balanced braces & parens in both C++ files
        for name, text in (("SpaceAnimEditorTools.h", hdr), ("SpaceAnimEditorTools.cpp", cpp)):
            self.assertEqual(text.count("{"), text.count("}"), f"Unbalanced braces in {name}")
            self.assertEqual(text.count("("), text.count(")"), f"Unbalanced parens in {name}")

    def test_09_all_11_databases_populated_on_aws_gasp_lyra_corpus_with_caps_and_zero_ao(self) -> None:
        """Verifies all 11/11 DBs populate cleanly even with ZERO explicit Carry/ShipCrew/CoverHigh clips."""
        # Realistic AWS GASP+Lyra retargeted corpus: 80 walk/idle/run/bench/rifle/crouch/cqc clips + AO traps
        aws_retargeted: list[str] = [
            *(f"{pgda.RETARGETED_CLIP_ROOT}/MH_M_Relaxed_Walk_Loop_{i:02d}_F" for i in range(30)),
            *(f"{pgda.RETARGETED_CLIP_ROOT}/MH_M_Neutral_Walk_Loop_{i:02d}_B" for i in range(25)),
            *(f"{pgda.RETARGETED_CLIP_ROOT}/MH_M_Neutral_Stand_Idle_Break_v{i:02d}" for i in range(15)),
            *(f"{pgda.RETARGETED_CLIP_ROOT}/MH_M_Neutral_Run_Loop_{i:02d}_F" for i in range(10)),
            *(f"{pgda.RETARGETED_CLIP_ROOT}/MH_M_interaction_bench_idle_loop_{i:02d}" for i in range(12)),
            *(f"{pgda.RETARGETED_CLIP_ROOT}/MH_int_sit_bench_sit_convo_{i:02d}" for i in range(12)),
            *(f"{pgda.RETARGETED_CLIP_ROOT}/MH_LookAtPOI_test_relaxed_idle_loop_{i:02d}" for i in range(10)),
            *(f"{pgda.RETARGETED_CLIP_ROOT}/MH_MM_Rifle_Walk_Fwd_{i:02d}" for i in range(35)),
            *(f"{pgda.RETARGETED_CLIP_ROOT}/MH_MM_Rifle_Idle_ADS_{i:02d}" for i in range(25)),
            *(f"{pgda.RETARGETED_CLIP_ROOT}/MH_MM_Rifle_Crouch_Idle_{i:02d}" for i in range(25)),
            *(f"{pgda.RETARGETED_CLIP_ROOT}/MH_M_relaxed_ragdoll_shove_stand_F_{i:02d}" for i in range(8)),
            # Single-frame AimOffset poses that MUST be excluded from ALL 11 databases
            f"{pgda.RETARGETED_CLIP_ROOT}/MH_MM_Rifle_Idle_ADS_AO_CC",
            f"{pgda.RETARGETED_CLIP_ROOT}/MH_MM_Unarmed_Idle_Ready_AO_LU",
            f"{pgda.RETARGETED_CLIP_ROOT}/MH_LookAtPOI_test_relaxed_idle_loop_add",
        ]

        mock_ue, mock_assets, _meta = _make_mock_ue58(
            aws_retargeted,
            allow_animgraph_authoring=False,
            attach_mode="disabled_python_api",
            include_cpp_editor_tools=True,
        )
        with mock.patch.object(pgda, "HAS_UNREAL", True), mock.patch.object(pgda, "unreal", mock_ue):
            rep1 = pgda.run_populate_and_wire_pipeline(offline_validate=False, dry_run=False)
            s1 = rep1["stage1_databases"]
            self.assertEqual(s1["clip_source_mode"], "retargeted_only")
            self.assertEqual(s1["databases_populated_count"], 11, f"Expected 11/11 populated DBs: {s1['per_database']}")
            self.assertEqual(s1["skipped_aim_offset_count"], 2)

            # Verify specialized fallback DB caps (40 / 30 / 60) and zero AO/additive leaks
            carry_cnt = s1["per_database"]["PSD_Carry_CargoCrate"]["total_clips_in_db"]
            crew_cnt = s1["per_database"]["PSD_Seated_ShipCrew"]["total_clips_in_db"]
            cover_hi_cnt = s1["per_database"]["PSD_Combat_CoverHigh"]["total_clips_in_db"]
            self.assertGreaterEqual(carry_cnt, 30)
            self.assertLessEqual(carry_cnt, pgda.CARRY_FALLBACK_CAP)
            self.assertGreaterEqual(crew_cnt, 20)
            self.assertLessEqual(crew_cnt, pgda.SEATED_SHIPCREW_FALLBACK_CAP)
            self.assertGreaterEqual(cover_hi_cnt, 40)
            self.assertLessEqual(cover_hi_cnt, pgda.COVER_HIGH_FALLBACK_CAP)

            for db_name in pgda.CANONICAL_DATABASE_ORDER:
                db_obj = mock_assets[f"{pgda.POSE_SEARCH_DB_FOLDER}/{db_name}"]
                self.assertGreater(len(db_obj._anims), 0, f"{db_name} must not be empty")
                for seq in db_obj._anims:
                    self.assertNotIn("_ao_", seq.asset_path.lower())
                    if db_name in ("PSD_Carry_CargoCrate", "PSD_Seated_ShipCrew", "PSD_Combat_CoverHigh"):
                        self.assertFalse(seq.asset_path.lower().endswith("_add"))

            # Verify 100% deterministic idempotency on second run
            rep2 = pgda.run_populate_and_wire_pipeline(offline_validate=False, dry_run=False)
            self.assertEqual(rep2["stage1_databases"]["total_clips_attached_new"], 0)
            self.assertEqual(
                rep2["stage1_databases"]["total_clips_in_all_dbs"],
                rep1["stage1_databases"]["total_clips_in_all_dbs"],
            )


if __name__ == "__main__":
    unittest.main()
