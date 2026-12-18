#!/usr/bin/env python3
"""Unit tests for the Tier-3 MetaHuman Han Solo-style Smuggler / Spacer Outfit pipeline.

Verifies:
  - Offline `--dry-run` CLI execution for both Blender builder and UE 5.8 importer
  - Exact 26-bone real-MetaHuman `metahuman_base_skel` hierarchy & L/R mirror symmetry
  - Bone remapping of MetaHuman twist/corrective/finger/toe helper bones to canonical 26 bones
  - Shirt V-neck opening mask & sleeveless open-front utility vest mask invariants
  - 1:1 PBR material parity across Blender builder and UE 5.8 importer (`MI_PBR_Smuggler_*`, 0 translucent)
  - Mocked UE 5.8 live import execution (skeleton binding, MATUSAGE_SKELETAL_MESH,
    UseTriplanar=0.0, SkeletalMesh + RenderMesh import, JSON report, `[script] done`)
"""

from __future__ import annotations

import json
import py_compile
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_SCRIPT = REPO_ROOT / "Tools" / "blender" / "build_mh_smuggler_outfit.py"
UNREAL_SCRIPT = REPO_ROOT / "Tools" / "unreal" / "import_mh_smuggler_outfit.py"

for p in (str(REPO_ROOT / "Tools" / "blender"), str(REPO_ROOT / "Tools" / "unreal")):
    if p not in sys.path:
        sys.path.insert(0, p)

import build_mh_smuggler_outfit as builder  # noqa: E402
import import_mh_smuggler_outfit as importer  # noqa: E402


EXPECTED_MATERIAL_SLOTS = (
    "smuggler_shirt_ivory",
    "smuggler_vest_charcoal",
    "smuggler_vest_trim",
    "smuggler_trouser_navy",
    "smuggler_crimson_stripe",
    "smuggler_belt_leather",
    "smuggler_boot_leather",
    "smuggler_steel_buckle",
)


class TestSmugglerOutfitDesignAndCLI(unittest.TestCase):
    def test_scripts_compile_cleanly(self) -> None:
        py_compile.compile(str(BLENDER_SCRIPT), doraise=True)
        py_compile.compile(str(UNREAL_SCRIPT), doraise=True)

    def test_blender_dry_run_cli(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(BLENDER_SCRIPT), "--dry-run"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=f"stderr={proc.stderr}\nstdout={proc.stdout}")
        self.assertIn("[SmugglerOutfit][Dry-Run] PASS", proc.stdout)
        self.assertIn("bones=26", proc.stdout)
        self.assertIn("materials=8", proc.stdout)
        self.assertIn("holster=False", proc.stdout)

    def test_unreal_dry_run_cli(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(UNREAL_SCRIPT), "--dry-run"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=f"stderr={proc.stderr}\nstdout={proc.stdout}")
        self.assertIn("[Dry-Run] PASS", proc.stdout)
        self.assertIn("[script] done", proc.stdout)

    def test_real_metahuman_skeleton_hierarchy_and_symmetry(self) -> None:
        audit = builder.validate_design_spec()
        self.assertTrue(audit["valid"], msg=f"Audit errors: {audit['errors']}")
        self.assertEqual(audit["armature_object_name"], "Armature")
        self.assertEqual(audit["bone_count"], 26)
        self.assertFalse(audit["holster_included"])
        self.assertEqual(builder.BONE_MAP["root"].head_m, (0.0, 0.0, 0.0))

        for base in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball"):
            bl = builder.BONE_MAP[f"{base}_l"]
            br = builder.BONE_MAP[f"{base}_r"]
            self.assertGreater(bl.head_m[0], 0.0)
            self.assertAlmostEqual(bl.head_m[0], -br.head_m[0], places=6)
            self.assertAlmostEqual(bl.head_m[1], br.head_m[1], places=6)
            self.assertAlmostEqual(bl.head_m[2], br.head_m[2], places=6)

    def test_metahuman_bone_remapping_and_normalization(self) -> None:
        self.assertEqual(builder._remap_metahuman_bone_to_canonical("upperarm_twist_01_l"), "upperarm_l")
        self.assertEqual(builder._remap_metahuman_bone_to_canonical("lowerarm_twist_02_r"), "lowerarm_r")
        self.assertEqual(builder._remap_metahuman_bone_to_canonical("thigh_twist_01_l"), "thigh_l")
        self.assertEqual(builder._remap_metahuman_bone_to_canonical("calf_twist_02_r"), "calf_r")
        self.assertEqual(builder._remap_metahuman_bone_to_canonical("bigtoe_01_l"), "ball_l")
        # Regression guard: indextoe/middletoe/ringtoe/pinkytoe MUST map to ball_{l,r}, NEVER hand_{l,r}!
        for side in ("l", "r"):
            for toe_prefix in ("bigtoe_01", "bigtoe_02", "indextoe_01", "indextoe_02", "middletoe_01", "middletoe_02", "ringtoe_01", "ringtoe_02", "littletoe_01", "littletoe_02", "pinkytoe_01"):
                self.assertEqual(builder._remap_metahuman_bone_to_canonical(f"{toe_prefix}_{side}"), f"ball_{side}")
            for foot_bone in ("foot", "ankle_fwd", "ankle_bck"):
                self.assertEqual(builder._remap_metahuman_bone_to_canonical(f"{foot_bone}_{side}"), f"foot_{side}")
            for finger_bone in ("thumb_01", "index_01", "middle_02", "ring_01", "pinky_02", "index_metacarpal"):
                self.assertEqual(builder._remap_metahuman_bone_to_canonical(f"{finger_bone}_{side}"), f"hand_{side}")
        self.assertEqual(builder._remap_metahuman_bone_to_canonical("spine_03"), "spine_03")

        norm = builder._normalize_weight_dict({"spine_03": 0.4, "spine_04": 0.3, "spine_05": 0.2, "clavicle_l": 0.1, "pelvis": 0.05})
        self.assertLessEqual(len(norm), 4)
        self.assertAlmostEqual(sum(norm.values()), 1.0, places=5)

    def test_vneck_and_sleeveless_vest_masks(self) -> None:
        self.assertTrue(builder.is_in_shirt_vneck_cutout(0.0, -0.14, 1.40))
        self.assertFalse(builder.is_in_shirt_vneck_cutout(0.12, -0.14, 1.40))
        self.assertFalse(builder.is_in_shirt_vneck_cutout(0.0, 0.10, 1.40))

        self.assertFalse(builder.is_in_vest_body_mask(0.0, -0.15, 1.25))   # Open center front
        self.assertTrue(builder.is_in_vest_body_mask(0.11, -0.14, 1.25))   # Left front panel
        self.assertTrue(builder.is_in_vest_body_mask(-0.11, -0.14, 1.25))  # Right front panel
        self.assertTrue(builder.is_in_vest_body_mask(0.0, 0.10, 1.25))     # Full back panel
        self.assertFalse(builder.is_in_vest_body_mask(0.30, 0.0, 1.25))    # Sleeveless arms excluded

    def test_material_parity_and_zero_translucent_glass(self) -> None:
        self.assertEqual(builder.MATERIAL_ORDER, EXPECTED_MATERIAL_SLOTS)
        self.assertEqual(tuple(importer.SMUGGLER_MATERIAL_RECIPES.keys()), EXPECTED_MATERIAL_SLOTS)
        for slot in EXPECTED_MATERIAL_SLOTS:
            b_spec = builder.MATERIAL_SPECS[slot]
            u_spec = importer.SMUGGLER_MATERIAL_RECIPES[slot]
            self.assertFalse(b_spec["translucent"])
            self.assertFalse(u_spec["translucent"])
            self.assertEqual(b_spec["ue_mi_name"], u_spec["mi_name"])
            self.assertTrue(u_spec["mi_name"].startswith("MI_PBR_Smuggler_"))
            self.assertEqual(importer.resolve_slot_recipe_key(slot), slot)
            self.assertEqual(importer.resolve_slot_recipe_key(f"{slot}.001"), slot)


class TestSmugglerUnrealImporterMocked(unittest.TestCase):
    def test_live_import_pipeline_with_mocked_unreal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src_dir = tmp_path / "smuggler"
            src_dir.mkdir(parents=True, exist_ok=True)
            (src_dir / f"{importer.UE_SKM_NAME}.fbx").write_bytes(b"FAKE_SKM_FBX")
            (src_dir / f"{importer.UE_RENDER_SM_NAME}.fbx").write_bytes(b"FAKE_SM_FBX")
            report_path = tmp_path / "report.json"

            assets_store: dict[str, object] = {}
            dirs_store: set[str] = set()
            logs: list[str] = []
            mi_scalars: dict[str, dict[str, float]] = {}

            class _FakeAsset:
                def __init__(self, path: str):
                    self._path = path

                def get_path_name(self) -> str:
                    return self._path

            class _FakeSlot:
                def __init__(self, name: str):
                    self.material_slot_name = name
                    self.material_interface = None

                def get_editor_property(self, k: str):
                    return getattr(self, k)

                def set_editor_property(self, k: str, v):
                    setattr(self, k, v)

            class _FakeSkeletalMesh(_FakeAsset):
                def __init__(self, path: str, skeleton=None):
                    super().__init__(path)
                    self.skeleton = skeleton
                    self.materials = [_FakeSlot(s) for s in EXPECTED_MATERIAL_SLOTS]

                def get_editor_property(self, k: str):
                    return getattr(self, k)

                def set_editor_property(self, k: str, v):
                    setattr(self, k, v)

            class _FakeStaticMesh(_FakeAsset):
                def __init__(self, path: str):
                    super().__init__(path)
                    self.static_materials = [_FakeSlot(s) for s in EXPECTED_MATERIAL_SLOTS]
                    self.assigned = {}

                def get_editor_property(self, k: str):
                    return getattr(self, k)

                def set_material(self, idx: int, mat):
                    self.assigned[idx] = mat

            mh_skel = _FakeAsset("/Game/MetaHumans/Common/Female/Medium/NormalWeight/Body/metahuman_base_skel")
            pilot_body = _FakeSkeletalMesh("/Game/MetaHumans/MHC_pilot/Body/SKM_MHC_pilot_BodyMesh", skeleton=mh_skel)
            tiered_master = _FakeAsset(importer.TIERED_MASTER_PATH)
            assets_store[pilot_body.get_path_name()] = pilot_body
            assets_store[importer.TIERED_MASTER_PATH] = tiered_master

            fake_unreal = types.ModuleType("unreal")
            fake_unreal.log = lambda m: logs.append(str(m))
            fake_unreal.log_warning = lambda m: logs.append(f"WARN:{m}")
            fake_unreal.LinearColor = lambda r, g, b, a=1.0: (r, g, b, a)
            fake_unreal.MaterialUsage = types.SimpleNamespace(MATUSAGE_SKELETAL_MESH="MATUSAGE_SKELETAL_MESH")
            fake_unreal.FBXImportType = types.SimpleNamespace(FBXIT_SKELETAL_MESH="SKM", FBXIT_STATIC_MESH="SM")
            fake_unreal.MaterialInstanceConstant = _FakeAsset
            fake_unreal.MaterialInstanceConstantFactoryNew = lambda: object()

            class _FakeTask:
                def __init__(self):
                    self.filename = ""
                    self.destination_path = ""
                    self.destination_name = ""
                    self.options = None

            class _FakeFbxUI:
                def __init__(self):
                    self.import_as_skeletal = False
                    self.skeleton = None
                    self.skeletal_mesh_import_data = types.SimpleNamespace(
                        update_skeleton_reference_pose=True,
                        import_meshes_in_bone_hierarchy=False,
                        import_morph_targets=True,
                    )
                    self.static_mesh_import_data = types.SimpleNamespace(combine_meshes=False, auto_generate_collision=True)

            fake_unreal.AssetImportTask = _FakeTask
            fake_unreal.FbxImportUI = _FakeFbxUI

            class _FakeEAL:
                @staticmethod
                def does_directory_exist(d: str) -> bool:
                    return d in dirs_store

                @staticmethod
                def make_directory(d: str) -> bool:
                    dirs_store.add(d)
                    return True

                @staticmethod
                def does_asset_exist(p: str) -> bool:
                    return p in assets_store

                @staticmethod
                def load_asset(p: str):
                    return assets_store.get(p)

                @staticmethod
                def save_asset(p: str, only_if_is_dirty: bool = False) -> bool:
                    return True

            class _FakeMEL:
                @staticmethod
                def set_base_material_usage(mat, flag, enabled: bool):
                    pass

                @staticmethod
                def recompile_material(mat):
                    pass

                @staticmethod
                def set_material_instance_parent(mi, parent):
                    pass

                @staticmethod
                def set_material_instance_scalar_parameter_value(mi, name: str, val: float):
                    mi_scalars.setdefault(mi.get_path_name(), {})[name] = val

                @staticmethod
                def set_material_instance_vector_parameter_value(mi, name: str, val):
                    pass

                @staticmethod
                def set_material_instance_texture_parameter_value(mi, name: str, val):
                    pass

                @staticmethod
                def update_material_instance(mi):
                    pass

            class _FakeTools:
                @staticmethod
                def create_asset(name: str, folder: str, cls, factory):
                    p = f"{folder}/{name}"
                    obj = cls(p)
                    assets_store[p] = obj
                    return obj

                @staticmethod
                def import_asset_tasks(tasks):
                    for t in tasks:
                        dest = f"{t.destination_path}/{t.destination_name}"
                        if t.options is not None and getattr(t.options, "import_as_skeletal", False):
                            assets_store[dest] = _FakeSkeletalMesh(dest, skeleton=t.options.skeleton)
                        else:
                            assets_store[dest] = _FakeStaticMesh(dest)

            fake_unreal.EditorAssetLibrary = _FakeEAL
            fake_unreal.MaterialEditingLibrary = _FakeMEL
            fake_unreal.AssetToolsHelpers = types.SimpleNamespace(get_asset_tools=lambda: _FakeTools)

            with mock.patch.object(importer, "unreal", fake_unreal), mock.patch.object(importer, "HAS_UNREAL", True):
                code, report = importer.run_import(
                    source_dir=src_dir,
                    dest_root=importer.UE_DEST_ROOT,
                    overwrite=True,
                    report_out=report_path,
                    dry_run=False,
                )

            self.assertEqual(code, 0, msg=f"errors={report['errors']}")
            self.assertEqual(report["imported"]["smuggler_skm"], importer.UE_SKM_PATH)
            self.assertEqual(report["imported"]["smuggler_render_sm"], importer.UE_RENDER_SM_PATH)
            self.assertEqual(len(report["material_assignments"]["smuggler_skm"]), 8)
            self.assertEqual(len(mi_scalars), 8)
            for mi_p, params in mi_scalars.items():
                self.assertEqual(params.get("UseTriplanar"), 0.0, msg=f"{mi_p} must set UseTriplanar=0.0")
            self.assertTrue(report_path.is_file())
            self.assertIn("[script] done", logs)


if __name__ == "__main__":
    unittest.main()
