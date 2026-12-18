#!/usr/bin/env python3
"""Offline Verification Suite for `Tools/unreal/import_v7_articulated_ships.py`.

`Tools/tests/test_v7_articulated_importer.py`

Pure CPU verification (zero Unreal Editor / Blender / AWS dependency) enforcing:
  1. Valid Python syntax (`py_compile`) and `[script] done` sentinel emission for `Tools/cloud_ue.py`.
  2. Clean `--dry-run --all` execution and machine-readable JSON manifest generation
     (`Saved/Reports/v7_articulated_import_report.json`).
  3. Exact 1:1 UE package path parity with `v7_articulation.py`, `v7_turret_splitter.py`
     & `build_v7_shared_doors.py`:
       - 8 V7 hero ships -> 76 articulated sub-parts (`/Game/Art/Ships/V7/<Ship>/Parts/SM_<ship>_*`)
       - 12 moving colliders (`5` `walkable_complex` ramps + `7` `block_simple` airlock/hangar gates)
       - 11 unique turret mesh pairs -> 22 turret GLBs (`/Game/Art/Ships/V7/<Ship>/Turrets/SM_*_{base,guns}`)
         covering all 16 fleet turret mounts (including Bastion's 6x heavy barbette deduplication)
       - 6 shared manufacturer bulkhead door leaves (`/Game/Art/Ships/V7/SharedDoors/SM_v7_door_*`)
       - 104 unique visual Nanite UE meshes (`116` total UE StaticMeshes including 12 paired `_c` colliders)
  4. Strict zero-ghost-collision enforcement across all `64` visual-only sub-parts AND all `22`
     split turret meshes (`NoCollision`).
  5. Strict `+X`-forward orientation contract (`bXForwardAsset = true`, zero `-90 deg` legacy twist).
  6. Zero missing, unmapped, or banned material mappings across all 6 shared doors, all 22 turret
     meshes, and all 8 V7 ships (Polaris blue-slate / Have-Glass V stealth / Aurelian Warm-Chalk 4K SC MIs).
  7. CLI filtering (`--ships`, `--turrets-only`, `--skip-turrets`, `--include-turrets`,
     `--shared-doors-only`, `--all`) and Nanite fallback budget (`10-15%`).

Usage:
    python3 -m unittest Tools/tests/test_v7_articulated_importer.py -v
"""

from __future__ import annotations

import ast
import json
import py_compile
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
UNREAL_DIR = REPO_ROOT / "Tools" / "unreal"
BLENDER_DIR = REPO_ROOT / "Tools" / "blender"
IMPORTER_SCRIPT = UNREAL_DIR / "import_v7_articulated_ships.py"

for _p in (str(UNREAL_DIR), str(BLENDER_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import import_modular_kits as imk  # noqa: E402
import import_v7_articulated_ships as imp  # noqa: E402
from ships_v7 import build_v7_shared_doors as shared_doors  # noqa: E402
from ships_v7 import v7_articulation as v7_art  # noqa: E402
from ships_v7 import v7_turret_splitter as v7_turrets  # noqa: E402


def _write_minimal_glb(path: Path, material_names: list[str]) -> None:
    """Writes a minimal valid glTF 2.0 binary `.glb` carrying `material_names` and Z-up bounds."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # Minimal JSON chunk with 1 accessor carrying valid min/max bounds + named materials
    gltf_doc = {
        "asset": {"version": "2.0"},
        "materials": [{"name": name} for name in material_names],
        "accessors": [
            {
                "componentType": 5126,
                "count": 3,
                "type": "VEC3",
                "min": [-1.0, -0.5, -0.5],
                "max": [1.0, 0.5, 0.5],
            }
        ],
        "meshes": [
            {
                "name": path.stem,
                "primitives": [{"attributes": {"POSITION": 0}, "material": idx} for idx in range(max(len(material_names), 1))],
            }
        ],
        "nodes": [{"mesh": 0}],
        "scenes": [{"nodes": [0]}],
    }
    raw_json = json.dumps(gltf_doc, separators=(",", ":")).encode("utf-8")
    pad = (-len(raw_json)) % 4
    if pad:
        raw_json += b" " * pad
    total_len = 12 + 8 + len(raw_json)
    header = struct.pack("<4sIIII", b"glTF", 2, total_len, len(raw_json), 0x4E4F534A)
    path.write_bytes(header + raw_json)


def _write_valid_binary_glb(path: Path, prim_material_tris: list[tuple[str, int]]) -> None:
    """Writes a complete binary glTF 2.0 `.glb` with real BIN POSITION + INDICES buffers so
    `import_modular_kits.split_v7_glb_opaque_and_glass()` and `_count_glb_triangles()` run end-to-end."""
    path.parent.mkdir(parents=True, exist_ok=True)
    bin_chunks = bytearray()
    buffer_views: list[dict[str, Any]] = []
    accessors: list[dict[str, Any]] = []
    materials: list[dict[str, Any]] = []
    primitives: list[dict[str, Any]] = []

    for mat_idx, (mat_name, n_tris) in enumerate(prim_material_tris):
        materials.append({"name": mat_name})
        n_verts = max(3, int(n_tris) * 3)
        pos_offset = len(bin_chunks)
        for v_i in range(n_verts):
            x = float(v_i % 3)
            y = float((v_i // 3) % 3)
            z = float(mat_idx)
            bin_chunks.extend(struct.pack("<fff", x, y, z))
        pos_len = len(bin_chunks) - pos_offset
        pos_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": pos_offset, "byteLength": pos_len, "target": 34962})
        pos_acc = len(accessors)
        accessors.append(
            {
                "bufferView": pos_bv,
                "componentType": 5126,
                "count": n_verts,
                "type": "VEC3",
                "min": [0.0, 0.0, float(mat_idx)],
                "max": [2.0, 2.0, float(mat_idx)],
            }
        )

        idx_offset = len(bin_chunks)
        for idx_val in range(n_verts):
            bin_chunks.extend(struct.pack("<H", idx_val))
        idx_len = len(bin_chunks) - idx_offset
        while len(bin_chunks) % 4:
            bin_chunks.append(0)
        idx_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": idx_offset, "byteLength": idx_len, "target": 34963})
        idx_acc = len(accessors)
        accessors.append(
            {
                "bufferView": idx_bv,
                "componentType": 5123,
                "count": n_verts,
                "type": "SCALAR",
            }
        )

        primitives.append({"attributes": {"POSITION": pos_acc}, "indices": idx_acc, "material": mat_idx, "mode": 4})

    while len(bin_chunks) % 4:
        bin_chunks.append(0)

    gltf_doc = {
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": len(bin_chunks)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
        "materials": materials,
        "meshes": [{"name": path.stem, "primitives": primitives}],
        "nodes": [{"mesh": 0}],
        "scenes": [{"nodes": [0]}],
        "scene": 0,
    }
    raw_json = json.dumps(gltf_doc, separators=(",", ":")).encode("utf-8")
    pad = (-len(raw_json)) % 4
    if pad:
        raw_json += b" " * pad

    total_len = 12 + 8 + len(raw_json) + 8 + len(bin_chunks)
    header = struct.pack("<4sIIII", b"glTF", 2, total_len, len(raw_json), 0x4E4F534A)
    bin_header = struct.pack("<II", len(bin_chunks), 0x004E4942)
    path.write_bytes(header + raw_json + bin_header + bytes(bin_chunks))


class _FakeUEObj:
    def __init__(self, props: dict[str, Any] | None = None, name: str = "FakeObj") -> None:
        self._props = dict(props or {})
        self._name = name

    def get_editor_property(self, key: str) -> Any:
        return self._props.get(key)

    def set_editor_property(self, key: str, value: Any) -> None:
        self._props[key] = value

    def get_name(self) -> str:
        return self._name

    def get_path_name(self) -> str:
        return f"/Game/{self._name}.{self._name}"


class _FakeStaticMesh(_FakeUEObj):
    """Mock UE StaticMesh that STRICTLY FORBIDS `set_editor_property('static_materials', ...)`
    and records `set_material(idx, mi)` calls + Nanite/collision/shadow state."""

    def __init__(self, slot_names: list[str], *, nanite_enabled: bool = True, fallback_pct: float = 0.15) -> None:
        static_mats = [_FakeUEObj({"material_slot_name": s, "material_interface": None}, name=s) for s in slot_names]
        nanite_settings = _FakeUEObj(
            {"enabled": nanite_enabled, "fallback_percent_triangles": fallback_pct, "fallback_target": None},
            name="NaniteSettings",
        )
        default_inst = _FakeUEObj({"collision_profile_name": "BlockAll", "collision_enabled": None}, name="BodyInst")
        body_setup = _FakeUEObj({"collision_trace_flag": None, "default_instance": default_inst}, name="BodySetup")
        super().__init__(
            {
                "static_materials": static_mats,
                "nanite_settings": nanite_settings,
                "body_setup": body_setup,
                "complex_collision_mesh": None,
            },
            name="FakeStaticMesh",
        )
        self.set_material_calls: list[tuple[int, Any]] = []
        self.section_cast_shadow: dict[int, bool] = {}
        self.lod_build_settings = _FakeUEObj({"distance_field_resolution_scale": 1.0}, name="LodBuild")
        self.collisions_removed = False

    def set_editor_property(self, key: str, value: Any) -> None:
        if key == "static_materials":
            raise AssertionError(
                "FORBIDDEN: set_editor_property('static_materials', ...) triggers a destructive 100%-fallback StaticMesh::Build()!"
            )
        super().set_editor_property(key, value)

    def set_material(self, idx: int, mat: Any) -> None:
        self.set_material_calls.append((idx, mat))
        self._props["static_materials"][idx].set_editor_property("material_interface", mat)


def _make_fake_unreal_env() -> tuple[Any, dict[str, Any]]:
    """Constructs a minimal fake `unreal` module + telemetry tracker for live-path unit tests."""
    tracker: dict[str, Any] = {
        "imported_meshes": {},
        "saved_assets": [],
        "tags": {},
        "nanite_build_calls": [],
        "glass_overlay_meshes": [],
        "logs": [],
    }

    class _FakeSubsys:
        def set_nanite_settings(self, mesh: _FakeStaticMesh, settings: Any, apply_changes: bool = True) -> None:
            mesh.set_editor_property("nanite_settings", settings)
            tracker["nanite_build_calls"].append(
                {
                    "mesh": mesh,
                    "enabled": bool(settings.get_editor_property("enabled")),
                    "apply_changes": bool(apply_changes),
                    "fallback": settings.get_editor_property("fallback_percent_triangles"),
                }
            )

        def get_lod_build_settings(self, mesh: _FakeStaticMesh, lod: int) -> Any:
            return mesh.lod_build_settings

        def set_lod_build_settings(self, mesh: _FakeStaticMesh, lod: int, build: Any) -> None:
            mesh.lod_build_settings = build

        def remove_collisions(self, mesh: _FakeStaticMesh) -> None:
            mesh.collisions_removed = True

        def add_simple_collisions(self, mesh: _FakeStaticMesh, shape: Any) -> None:
            return None

        def enable_section_cast_shadow(self, mesh: _FakeStaticMesh, cast_shadow: bool, lod: int, sec: int) -> None:
            mesh.section_cast_shadow[sec] = bool(cast_shadow)

    subsys = _FakeSubsys()

    class _FakeAssetLib:
        @staticmethod
        def does_asset_exist(path: str) -> bool:
            return True

        @staticmethod
        def load_asset(path: str) -> Any:
            return _FakeUEObj({}, name=path.rsplit("/", 1)[-1])

        @staticmethod
        def set_metadata_tag(mesh: Any, key: str, val: str) -> None:
            tracker["tags"].setdefault(id(mesh), {})[key] = val

        @staticmethod
        def save_asset(path: str, only_if_is_dirty: bool = False) -> bool:
            tracker["saved_assets"].append(path)
            return True

    class _FakeUnreal:
        EditorAssetLibrary = _FakeAssetLib
        StaticMeshEditorSubsystem = object
        NaniteFallbackTarget = type("NaniteFallbackTarget", (), {"PERCENT_TRIANGLES": "PERCENT_TRIANGLES"})
        CollisionTraceFlag = type(
            "CollisionTraceFlag",
            (),
            {
                "CTF_USE_DEFAULT": "CTF_USE_DEFAULT",
                "CTF_USE_COMPLEX_AS_SIMPLE": "CTF_USE_COMPLEX_AS_SIMPLE",
                "CTF_USE_SIMPLE_AND_COMPLEX": "CTF_USE_SIMPLE_AND_COMPLEX",
            },
        )
        CollisionEnabled = type("CollisionEnabled", (), {"NO_COLLISION": "NO_COLLISION"})
        ScriptingCollisionShapeType = type("ScriptingCollisionShapeType", (), {"BOX": "BOX"})

        @staticmethod
        def get_editor_subsystem(_cls: Any) -> Any:
            return subsys

        @staticmethod
        def log(msg: str) -> None:
            tracker["logs"].append(msg)

        @staticmethod
        def log_error(msg: str) -> None:
            tracker["logs"].append(f"ERROR:{msg}")

    return _FakeUnreal, tracker


class _MockMat:
    def __init__(self, name: str) -> None:
        self.name = name


class _MockMeshData:
    def __init__(self, materials: list[Any], faces: list[dict[str, int]]) -> None:
        self.materials = list(materials)
        self.faces = [dict(f) for f in faces]

    @property
    def loop_triangles(self) -> list[int]:
        return [0] * sum(int(f.get("tris", 1)) for f in self.faces)

    def calc_loop_triangles(self) -> None:
        return None


class _MockMeshObj:
    type = "MESH"

    def __init__(self, name: str, data: _MockMeshData) -> None:
        self.name = name
        self.data = data


EXPECTED_WALKABLE_RAMPS: frozenset[tuple[str, str]] = frozenset({
    ("wyvern_v7", "ramp_main"),
    ("halcyon_v7", "stern_ramp"),
    ("nightjar_v7", "ventral_drop_ramp"),
    ("sovereign_v7", "ramp_salvage"),
    ("foundry_v7", "aft_cargo_ramp"),
})

EXPECTED_BLOCK_SIMPLE_GATES: frozenset[tuple[str, str]] = frozenset({
    ("kestrel_v7", "ventral_airlock_hatch"),
    ("bastion_v7", "hangar_bow_door_port"),
    ("bastion_v7", "hangar_bow_door_stbd"),
    ("bastion_v7", "hangar_stern_door_port"),
    ("bastion_v7", "hangar_stern_door_stbd"),
    ("bastion_v7", "broadside_port_door"),
    ("bastion_v7", "broadside_stbd_door"),
})


class TestV7ArticulatedImporter(unittest.TestCase):
    report: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.report = imp.import_v7_articulated(
            ships=None,
            include_shared_doors=True,
            shared_doors_only=False,
            include_turrets=True,
            turrets_only=False,
            dry_run=True,
            require_glbs=False,
            fallback_pct=0.15,
            report_path=None,
        )

    def test_01_py_compile_and_cloud_ue_sentinel(self) -> None:
        self.assertTrue(IMPORTER_SCRIPT.is_file(), f"Missing importer script: {IMPORTER_SCRIPT}")
        py_compile.compile(str(IMPORTER_SCRIPT), doraise=True)
        src = IMPORTER_SCRIPT.read_text(encoding="utf-8")
        self.assertIn("[script] done", src, "Importer must emit '[script] done' sentinel for Tools/cloud_ue.py")
        self.assertIn("v7_articulated_import_report.json", src)
        self.assertEqual(
            imp.DEFAULT_REPORT_PATH,
            REPO_ROOT / "Saved" / "Reports" / "v7_articulated_import_report.json",
        )

    def test_02_dry_run_all_cli_and_report_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            report_file = Path(tmpdir) / "v7_articulated_import_report.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(IMPORTER_SCRIPT),
                    "--dry-run",
                    "--all",
                    "--report-path",
                    str(report_file),
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"--dry-run --all failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
            )
            self.assertTrue(report_file.is_file(), "Expected machine-readable JSON report to be written")
            data = json.loads(report_file.read_text(encoding="utf-8"))

        self.assertTrue(data["ok"], f"Dry-run report errors: {data.get('errors')}")
        self.assertEqual(data["mode"], "dry_run")
        self.assertTrue(data["nanite_enabled"])
        self.assertGreaterEqual(data["nanite_fallback_percent"], 0.10)
        self.assertLessEqual(data["nanite_fallback_percent"], 0.15)

        counts = data["counts"]
        self.assertEqual(counts["ships_selected"], 8)
        self.assertEqual(counts["subparts_total"], 76)
        self.assertEqual(counts["colliders_total"], 12)
        self.assertEqual(counts["walkable_complex_colliders"], 5)
        self.assertEqual(counts["block_simple_colliders"], 7)
        self.assertEqual(counts["no_collision_visual_parts"], 64)
        self.assertEqual(counts["shared_doors_total"], 6)
        self.assertEqual(counts["turret_assemblies_total"], 11)
        self.assertEqual(counts["turret_meshes_total"], 22)
        self.assertEqual(counts["turret_mounts_covered"], 16)
        self.assertEqual(counts["visual_ue_meshes_total"], 104)
        self.assertEqual(counts["all_ue_meshes_with_colliders"], 116)
        self.assertTrue(data["turret_validation"]["valid"])
        self.assertEqual(data["turret_validation"]["total_turrets_checked"], 16)
        self.assertEqual(data["turret_validation"]["unique_mesh_assemblies"], 11)

    def test_03_exact_one_to_one_ue_paths_with_v7_articulation_and_shared_doors(self) -> None:
        self.assertTrue(self.report["ok"], f"Report errors: {self.report['errors']}")

        # Collect authoritative UE paths directly from v7_articulation.py (76 sub-parts + 12 colliders)
        expected_part_paths: dict[tuple[str, str], str] = {}
        expected_collider_paths: dict[tuple[str, str], str] = {}
        for ship_id, builder in v7_art.ALL_V7_ARTICULATION_PLAN_BUILDERS.items():
            plan = builder()
            for spec in plan["parts"]:
                expected_part_paths[(ship_id, spec.name)] = spec.ue_static_mesh
                if spec.collider_glb:
                    expected_collider_paths[(ship_id, spec.name)] = f"{spec.ue_static_mesh}_c"

        actual_part_paths: dict[tuple[str, str], str] = {}
        actual_collider_paths: dict[tuple[str, str], str] = {}
        for sp in self.report["ships"]:
            sid = sp["ship_id"]
            for pr in sp["parts"]:
                key = (sid, pr["part_name"])
                actual_part_paths[key] = pr["ue_static_mesh"]
                self.assertEqual(
                    pr["source_glb"],
                    f"SourceAssets/generated/ships_v7/{sid}/parts/{sid}_{pr['part_name']}.glb",
                )
                if pr["collider_ue_static_mesh"] is not None:
                    actual_collider_paths[key] = pr["collider_ue_static_mesh"]
                    self.assertEqual(
                        pr["collider_glb"],
                        f"SourceAssets/generated/ships_v7/{sid}/parts/{sid}_{pr['part_name']}_c.glb",
                    )

        self.assertEqual(len(actual_part_paths), 76)
        self.assertEqual(actual_part_paths, expected_part_paths)
        self.assertEqual(len(actual_collider_paths), 12)
        self.assertEqual(actual_collider_paths, expected_collider_paths)

        # Collect authoritative UE paths directly from build_v7_shared_doors.py (6 shared door leaves)
        expected_door_paths = {s["door_id"]: s["ue_static_mesh"] for s in shared_doors.V7_SHARED_DOOR_SPECS}
        actual_door_paths = {d["door_id"]: d["ue_static_mesh"] for d in self.report["shared_doors"]}
        self.assertEqual(len(actual_door_paths), 6)
        self.assertEqual(actual_door_paths, expected_door_paths)
        for d in self.report["shared_doors"]:
            self.assertTrue(d["ue_static_mesh"].startswith("/Game/Art/Ships/V7/SharedDoors/SM_v7_door_"))
            self.assertTrue(d["source_glb"].startswith("SourceAssets/generated/ships_v7/shared_doors/v7_door_"))

        # Verify every ship kit door reference in V7_SHIP_SHARED_DOOR_KIT resolves to an imported shared door
        door_mesh_set = set(actual_door_paths.values())
        for ship_id, kit_cfg in v7_art.V7_SHIP_SHARED_DOOR_KIT.items():
            self.assertIn(kit_cfg["leaf_mesh_l"], door_mesh_set, f"{ship_id} leaf_mesh_l missing")
            self.assertIn(kit_cfg["leaf_mesh_r"], door_mesh_set, f"{ship_id} leaf_mesh_r missing")

        # Collect authoritative UE paths directly from v7_turret_splitter.py (11 unique pairs = 22 turret GLBs)
        expected_turret_paths: dict[tuple[str, str], str] = {}
        for asm in v7_turrets.get_unique_turret_mesh_assemblies():
            mg = asm["mesh_group"]
            expected_turret_paths[(mg, "turret_base")] = asm["base_mesh"]
            expected_turret_paths[(mg, "turret_guns")] = asm["guns_mesh"]

        actual_turret_paths: dict[tuple[str, str], str] = {}
        for tr in self.report["turrets"]:
            key = (tr["mesh_group"], tr["part_role"])
            actual_turret_paths[key] = tr["ue_static_mesh"]
            self.assertEqual(tr["ue_folder"], f"/Game/Art/Ships/V7/{tr['ship_title']}/Turrets")
            suffix = "base" if tr["part_role"] == "turret_base" else "guns"
            self.assertEqual(
                tr["source_glb"],
                f"SourceAssets/generated/ships_v7/turrets/{tr['ship_id']}/{tr['mesh_group']}_{suffix}.glb",
            )
            self.assertTrue(tr["nanite_enabled"])
            self.assertEqual(tr["nanite_fallback_percent"], 0.15)
            if tr["mesh_group"] == "bastion_v7_turret_heavy":
                self.assertEqual(tr["instance_count"], 6)
                self.assertEqual(
                    tr["ue_static_mesh"],
                    f"/Game/Art/Ships/V7/Bastion/Turrets/SM_bastion_v7_turret_heavy_{suffix}",
                )

        self.assertEqual(len(actual_turret_paths), 22)
        self.assertEqual(actual_turret_paths, expected_turret_paths)

        # All 104 visual UE StaticMesh paths (76 sub-parts + 22 turrets + 6 shared doors) must be globally unique
        all_visual_ue = (
            list(actual_part_paths.values())
            + list(actual_turret_paths.values())
            + list(actual_door_paths.values())
        )
        self.assertEqual(len(all_visual_ue), 104)
        self.assertEqual(len(set(all_visual_ue)), 104, "Duplicate target UE StaticMesh path detected")

    def test_04_strict_collision_isolation_and_zero_ghost_collision(self) -> None:
        walkable_seen: set[tuple[str, str]] = set()
        block_simple_seen: set[tuple[str, str]] = set()
        no_col_seen: set[tuple[str, str]] = set()

        for sp in self.report["ships"]:
            sid = sp["ship_id"]
            for pr in sp["parts"]:
                key = (sid, pr["part_name"])
                cmode = pr["collision_mode"]
                policy = pr["ue_collision_policy"]

                if cmode == "walkable_complex":
                    walkable_seen.add(key)
                    self.assertIsNotNone(pr["collider_glb"], f"{key} missing walkable_complex _c.glb")
                    self.assertIsNotNone(pr["collider_ue_static_mesh"])
                    self.assertEqual(policy["ue_trace_flag"], "CTF_USE_COMPLEX_AS_SIMPLE")
                    self.assertEqual(policy["ue_collision_profile"], "BlockAll")
                    self.assertFalse(policy["collider_nanite_enabled"])
                    self.assertFalse(policy["strip_all_collision"])
                elif cmode == "block_simple":
                    block_simple_seen.add(key)
                    self.assertIsNotNone(pr["collider_glb"], f"{key} missing block_simple _c.glb")
                    self.assertIsNotNone(pr["collider_ue_static_mesh"])
                    self.assertEqual(policy["ue_trace_flag"], "CTF_USE_SIMPLE_AND_COMPLEX")
                    self.assertEqual(policy["ue_collision_profile"], "BlockAll")
                    self.assertTrue(policy["add_simple_box"])
                    self.assertFalse(policy["collider_nanite_enabled"])
                    self.assertFalse(policy["strip_all_collision"])
                elif cmode == "none":
                    no_col_seen.add(key)
                    self.assertIsNone(pr["collider_glb"], f"Visual-only {key} must NOT pair collider_glb")
                    self.assertIsNone(pr["collider_ue_static_mesh"])
                    self.assertEqual(policy["ue_collision_profile"], "NoCollision")
                    self.assertTrue(policy["strip_all_collision"], f"Visual-only {key} must strip ghost collision")
                else:
                    self.fail(f"Unexpected collision_mode {cmode!r} on {key}")

        self.assertEqual(walkable_seen, EXPECTED_WALKABLE_RAMPS)
        self.assertEqual(block_simple_seen, EXPECTED_BLOCK_SIMPLE_GATES)
        self.assertEqual(len(no_col_seen), 64)
        self.assertEqual(len(walkable_seen) + len(block_simple_seen) + len(no_col_seen), 76)

        # Shared doors use tight block_simple collision so closed bulkheads block cleanly
        for d in self.report["shared_doors"]:
            self.assertEqual(d["collision_mode"], "block_simple")
            self.assertEqual(d["ue_collision_profile"], "BlockAll")

        # All 22 split turret meshes MUST enforce strict NoCollision (zero snagging/ghost collision!)
        self.assertEqual(len(self.report["turrets"]), 22)
        for tr in self.report["turrets"]:
            self.assertEqual(tr["collision_mode"], "none")
            self.assertEqual(tr["ue_collision_profile"], "NoCollision")
            self.assertTrue(tr["ue_collision_policy"]["strip_all_collision"])
            self.assertFalse(tr["ue_collision_policy"]["requires_collider_glb"])

    def test_05_x_forward_orientation_and_zero_legacy_twist(self) -> None:
        oc = self.report["orientation_contract"]
        self.assertEqual(oc["asset_forward"], "+X")
        self.assertTrue(oc["bXForwardAsset"])
        self.assertFalse(oc["legacy_minus_90_yaw_twist_applied"])
        self.assertTrue(oc["all_verified"])
        self.assertEqual(oc["failures"], [])

        for d in self.report["shared_doors"]:
            self.assertEqual(d["asset_forward"], "+X", f"Shared door {d['door_id']} not +X forward")
            self.assertTrue(d["bXForwardAsset"])
            self.assertEqual(d["asset_yaw_offset_deg"], 0.0)
            self.assertTrue(d["orientation_verified"])

        for sp in self.report["ships"]:
            for pr in sp["parts"]:
                self.assertEqual(pr["asset_forward"], "+X", f"{sp['ship_id']}/{pr['part_name']} not +X")
                self.assertTrue(pr["bXForwardAsset"])
                self.assertEqual(pr["asset_yaw_offset_deg"], 0.0)
                self.assertTrue(pr["orientation_verified"])

        for tr in self.report["turrets"]:
            self.assertEqual(tr["asset_forward"], "+X", f"Turret {tr['mesh_group']}/{tr['part_role']} not +X")
            self.assertTrue(tr["bXForwardAsset"])
            self.assertEqual(tr["asset_yaw_offset_deg"], 0.0)
            self.assertTrue(tr["orientation_verified"])

    def test_06_zero_missing_or_banned_material_mappings_and_polaris_pbr(self) -> None:
        ma = self.report["material_audit"]
        self.assertEqual(ma["sc_ship_mis_checked"], 7)
        self.assertEqual(ma["sc_ship_mis_missing"], [], f"Missing 4K SC ship MIs: {ma['sc_ship_mis_missing']}")
        self.assertEqual(ma["unmapped_count"], 0, f"Unmapped material slots: {ma['unmapped']}")
        self.assertEqual(ma["missing_uasset_count"], 0, f"Missing MI .uassets: {ma['missing_uassets']}")
        self.assertEqual(ma["banned_mi_count"], 0, f"Banned MIs mapped: {ma['banned_hits']}")

        # Verify Polaris blue-slate / manufacturer PBR material fidelity on all 3 shared door kits
        doors_by_id = {d["door_id"]: d for d in self.report["shared_doors"]}
        tessel_map = doors_by_id["tessel_leaf_l"]["material_audit"]["mappings"]
        self.assertEqual(
            tessel_map["V7DOOR_ty_hull_gunmetal"],
            "/Game/Materials/PBR/Instances/MI_PBR_SCHull_GunshipDark",
        )
        self.assertEqual(
            tessel_map["V7DOOR_ty_hull_slate"],
            "/Game/Materials/PBR/Instances/MI_PBR_SCHull_TitaniumSlate",
        )

        varda_map = doors_by_id["varda_chevron_l"]["material_audit"]["mappings"]
        self.assertEqual(
            varda_map["V7DOOR_va_hull_stealth_carbon"],
            "/Game/Materials/PBR/Instances/MI_PBR_SCHull_HaveGlassStealth",
        )

        aurelian_map = doors_by_id["aurelian_blast_l"]["material_audit"]["mappings"]
        self.assertEqual(
            aurelian_map["V7DOOR_aw_hull_pearl_titanium"],
            "/Game/Materials/PBR/Instances/MI_PBR_SCHull_AurelianChalk",
        )
        self.assertEqual(
            aurelian_map["V7DOOR_aw_accent_champagne_bronze"],
            "/Game/Materials/PBR/Instances/MI_PBR_CopperBrass",
        )

        # Verify Polaris blue-slate / manufacturer PBR material fidelity on turret meshes across all 3 kits
        turrets_by_key = {(t["mesh_group"], t["part_role"]): t for t in self.report["turrets"]}
        bastion_turret_map = turrets_by_key[("bastion_v7_turret_heavy", "turret_base")]["material_audit"]["mappings"]
        self.assertEqual(
            bastion_turret_map["V7TUR_ty_hull_gunmetal"],
            "/Game/Materials/PBR/Instances/MI_PBR_SCHull_GunshipDark",
        )
        self.assertEqual(
            bastion_turret_map["V7TUR_ty_hull_slate"],
            "/Game/Materials/PBR/Instances/MI_PBR_SCHull_TitaniumSlate",
        )
        kestrel_turret_map = turrets_by_key[("kestrel_v7_turret_stbd_chin_rotary_pod", "turret_guns")]["material_audit"]["mappings"]
        self.assertEqual(
            kestrel_turret_map["V7TUR_va_hull_stealth_carbon"],
            "/Game/Materials/PBR/Instances/MI_PBR_SCHull_HaveGlassStealth",
        )
        sovereign_turret_map = turrets_by_key[("sovereign_v7_turret_dorsal_defensive", "turret_base")]["material_audit"]["mappings"]
        self.assertEqual(
            sovereign_turret_map["V7TUR_aw_hull_pearl_titanium"],
            "/Game/Materials/PBR/Instances/MI_PBR_SCHull_AurelianChalk",
        )
        self.assertEqual(
            sovereign_turret_map["V7TUR_aw_accent_champagne_bronze"],
            "/Game/Materials/PBR/Instances/MI_PBR_CopperBrass",
        )

        # Verify every one of the 8 V7 ships audited real palette slots (> 40 slots each) with zero issues
        total_palette_slots = 0
        for sp in self.report["ships"]:
            self.assertGreaterEqual(sp["palette_slots_audited"], 40, f"{sp['ship_id']} palette not audited")
            total_palette_slots += sp["palette_slots_audited"]
        self.assertGreaterEqual(total_palette_slots, 400)

    def test_07_cli_filters_and_nanite_fallback_guard(self) -> None:
        # 1. --ships subset filter (`wyvern_v7,halcyon_v7`) includes turrets by default (6 turret meshes!)
        p_sub = subprocess.run(
            [
                sys.executable,
                str(IMPORTER_SCRIPT),
                "--dry-run",
                "--ships",
                "wyvern_v7,halcyon_v7",
                "--no-write-report",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_sub.returncode, 0, f"--ships subset failed:\n{p_sub.stdout}\n{p_sub.stderr}")
        self.assertIn("Ships=2", p_sub.stdout)
        self.assertIn("SubParts=21", p_sub.stdout)
        self.assertIn("TurretMeshes=6 (assemblies=3, mounts=3)", p_sub.stdout)
        self.assertIn("SharedDoors=0", p_sub.stdout)
        self.assertIn("TotalVisualMeshes=27", p_sub.stdout)

        # 2. --ships subset with --skip-turrets excludes turrets cleanly
        p_skip_tur = subprocess.run(
            [
                sys.executable,
                str(IMPORTER_SCRIPT),
                "--dry-run",
                "--ships",
                "wyvern_v7,halcyon_v7",
                "--skip-turrets",
                "--no-write-report",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_skip_tur.returncode, 0, f"--skip-turrets failed:\n{p_skip_tur.stdout}\n{p_skip_tur.stderr}")
        self.assertIn("SubParts=21", p_skip_tur.stdout)
        self.assertIn("TurretMeshes=0", p_skip_tur.stdout)
        self.assertIn("TotalVisualMeshes=21", p_skip_tur.stdout)

        # 3. --turrets-only filter imports all 11 unique turret pairs (22 GLBs covering 16 mounts)
        p_tur_only = subprocess.run(
            [
                sys.executable,
                str(IMPORTER_SCRIPT),
                "--dry-run",
                "--turrets-only",
                "--no-write-report",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_tur_only.returncode, 0, f"--turrets-only failed:\n{p_tur_only.stdout}\n{p_tur_only.stderr}")
        self.assertIn("Ships=0", p_tur_only.stdout)
        self.assertIn("SubParts=0", p_tur_only.stdout)
        self.assertIn("SharedDoors=0", p_tur_only.stdout)
        self.assertIn("TurretMeshes=22 (assemblies=11, mounts=16)", p_tur_only.stdout)
        self.assertIn("TotalVisualMeshes=22", p_tur_only.stdout)

        # 4. --turrets-only scoped to Bastion verifies 6x heavy barbette deduplication (7 mounts -> 2 pairs = 4 GLBs)
        p_bastion_tur = subprocess.run(
            [
                sys.executable,
                str(IMPORTER_SCRIPT),
                "--dry-run",
                "--turrets-only",
                "--ships",
                "bastion_v7",
                "--no-write-report",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            p_bastion_tur.returncode,
            0,
            f"--turrets-only --ships bastion_v7 failed:\n{p_bastion_tur.stdout}\n{p_bastion_tur.stderr}",
        )
        self.assertIn("TurretMeshes=4 (assemblies=2, mounts=7)", p_bastion_tur.stdout)
        self.assertIn("TotalVisualMeshes=4", p_bastion_tur.stdout)

        # 5. --shared-doors-only filter
        p_doors = subprocess.run(
            [
                sys.executable,
                str(IMPORTER_SCRIPT),
                "--dry-run",
                "--shared-doors-only",
                "--no-write-report",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_doors.returncode, 0, f"--shared-doors-only failed:\n{p_doors.stdout}\n{p_doors.stderr}")
        self.assertIn("Ships=0", p_doors.stdout)
        self.assertIn("SubParts=0", p_doors.stdout)
        self.assertIn("TurretMeshes=0", p_doors.stdout)
        self.assertIn("SharedDoors=6", p_doors.stdout)
        self.assertIn("TotalVisualMeshes=6", p_doors.stdout)

        # 6. Nanite fallback bounds (10-15%) and unknown ship validation
        self.assertEqual(imp.normalize_fallback_percent(0.10), 0.10)
        self.assertEqual(imp.normalize_fallback_percent(0.15), 0.15)
        with self.assertRaises(ValueError):
            imp.normalize_fallback_percent(0.05)
        with self.assertRaises(ValueError):
            imp.normalize_fallback_percent(0.25)
        with self.assertRaises(ValueError):
            imp.parse_ship_selection(["not_a_real_ship"])

    def test_08_translucent_glass_classifier_parity_and_bucket_extraction(self) -> None:
        # 1. Exact 100% parity with import_modular_kits M_SpaceGame_Glass across all 8 V7 hero ship GLBs
        audited_slots = 0
        for ship_id in imp.CANONICAL_V7_SHIPS:
            glb = imp.SHIPS_V7_SRC_ROOT / ship_id / f"{ship_id}.glb"
            if not glb.is_file():
                continue
            for slot in imk.read_glb_material_slots(glb):
                audited_slots += 1
                mi = imk.resolve_material_instance_path(slot, culture=ship_id)
                imk_glass = imk.classify_material_family(mi) == "M_SpaceGame_Glass"
                self.assertEqual(
                    v7_art.is_translucent_glass_material(slot),
                    imk_glass,
                    f"Classifier mismatch on {ship_id}:{slot} -> {mi}",
                )
        self.assertGreaterEqual(audited_slots, 350)

        # Verify critical opaque/emissive exclusions (Have-Glass V stealth armor, dark frames, emissive visors)
        for opaque_name in (
            "va_have_glass_stealth",
            "MI_PBR_SCHull_HaveGlassStealth",
            "ty_canopy_frame",
            "ty_viewport_frame",
            "aw_window_dark",
            "ty_window_amber",
            "ty_emi_glass_strip",
            "mil45_vesper_visor",
            "m4_visor_amber",
        ):
            self.assertFalse(
                v7_art.is_translucent_glass_material(opaque_name),
                f"{opaque_name} must NOT be classified as translucent glass",
            )
        for glass_name in (
            "SOV7_aw_glass_clear",
            "SOV7_aw_bridge_glass_smoked",
            "BST7_ty_canopy_glass",
            "ty_viewport_clear",
            "aw_window_clear",
            "ty_glazing_clear",
            "auv7_sc_ext_optic_lens",
        ):
            self.assertTrue(
                v7_art.is_translucent_glass_material(glass_name),
                f"{glass_name} MUST be classified as translucent glass",
            )

        # 2. Synthetic zero-triangle-loss extraction via V7PartPartitioner.extract_translucent_glass_bucket
        plan = v7_art.get_v7_articulation_plan("sovereign_v7")
        partitioner = v7_art.V7PartPartitioner(plan, "/tmp/sovereign_glass_test")

        # Mixed bridge+hull object (opaque hull + clear glass + smoked glass + optic lens + unused viewport slot)
        mixed_obj = _MockMeshObj(
            "Sovereign_Hull_Bridge",
            _MockMeshData(
                materials=[
                    _MockMat("SOV7_aw_hull_pearl_titanium"),     # 0 opaque
                    _MockMat("SOV7_aw_glass_clear"),             # 1 translucent
                    _MockMat("SOV7_aw_int_wall_slate"),          # 2 opaque
                    _MockMat("SOV7_aw_bridge_glass_smoked"),     # 3 translucent
                    _MockMat("auv7_sc_ext_optic_lens"),          # 4 translucent
                    _MockMat("SOV7_aw_viewport_unused"),         # 5 unused translucent slot
                ],
                faces=[
                    {"material_index": 0, "tris": 12000},
                    {"material_index": 1, "tris": 420},
                    {"material_index": 2, "tris": 8500},
                    {"material_index": 3, "tris": 680},
                    {"material_index": 4, "tris": 140},
                ],
            ),
        )
        # 100% glass standalone skylight pane -> must move completely out of static_objs
        pure_glass_obj = _MockMeshObj(
            "Sovereign_Atrium_Skylight",
            _MockMeshData(
                materials=[_MockMat("SOV7_aw_glazing_clear")],
                faces=[{"material_index": 0, "tris": 360}],
            ),
        )
        # 100% opaque interior deck -> untouched
        opaque_interior = _MockMeshObj(
            "Sovereign_DeckB_Furniture",
            _MockMeshData(
                materials=[_MockMat("SOV7_aw_int_wall_slate"), _MockMat("SOV7_aw_floor_deck_tile")],
                faces=[{"material_index": 0, "tris": 4000}, {"material_index": 1, "tris": 3200}],
            ),
        )

        static_objs = [mixed_obj, pure_glass_obj, opaque_interior]
        tris_before = partitioner.count_tris(static_objs)
        self.assertEqual(tris_before, 12000 + 420 + 8500 + 680 + 140 + 360 + 4000 + 3200)

        summary = partitioner.extract_translucent_glass_bucket(static_objs, "sovereign_v7")
        self.assertTrue(summary["triangle_conservation_pass"])
        self.assertTrue(summary["zero_translucent_on_static_hull"])
        self.assertEqual(summary["remaining_translucent_slots"], [])
        self.assertEqual(summary["part_name"], "glass")
        self.assertEqual(summary["category"], "canopy_glass")
        self.assertEqual(summary["drive"], "static")
        self.assertFalse(summary["nanite_enabled"])
        self.assertEqual(summary["collision_mode"], "none")
        self.assertEqual(summary["asset_forward"], "+X")
        self.assertEqual(summary["glb"], "sovereign_v7_glass.glb")
        self.assertEqual(summary["ue_static_mesh"], "/Game/Art/Ships/V7/Sovereign/SM_sovereign_v7_glass")
        self.assertEqual(summary["extracted_triangles"], 420 + 680 + 140 + 360)
        self.assertEqual(summary["static_hull_tris_after"], 12000 + 8500 + 4000 + 3200)
        self.assertEqual(summary["static_hull_tris_after"] + summary["extracted_triangles"], tris_before)

        # Pure-glass object was pruned from static_objs; mixed_obj has ONLY 2 compacted opaque slots
        self.assertEqual(len(static_objs), 2)
        self.assertEqual([m.name for m in mixed_obj.data.materials], ["SOV7_aw_hull_pearl_titanium", "SOV7_aw_int_wall_slate"])
        self.assertEqual({f["material_index"] for f in mixed_obj.data.faces}, {0, 1})
        self.assertEqual(v7_art.find_translucent_material_slots(partitioner.collect_material_slots(static_objs)), [])

        # Extracted glass lives strictly as companion HullGlassOverlay (SM_<ship>_glass),
        # NEVER duplicated into partitioner.specs / partitioner.buckets / report["parts"]!
        self.assertNotIn("glass", partitioner.specs)
        self.assertNotIn("glass", partitioner.buckets)
        self.assertIsNotNone(partitioner.glass_spec)
        self.assertEqual(len(partitioner.glass_objs), 2)
        glass_rep = partitioner.glass_spec.to_report_dict(include_ue_mesh=True)
        self.assertEqual(glass_rep["drive"], "static")
        self.assertFalse(glass_rep["nanite_enabled"])
        self.assertEqual(glass_rep["collision_mode"], "none")
        self.assertEqual(glass_rep["asset_forward"], "+X")
        self.assertEqual(glass_rep["ue_static_mesh"], "/Game/Art/Ships/V7/Sovereign/SM_sovereign_v7_glass")
        self.assertEqual(glass_rep["glb"], "sovereign_v7_glass.glb")

        # Idempotent second call
        summary_2 = partitioner.extract_translucent_glass_bucket(static_objs, "sovereign_v7")
        self.assertEqual(summary_2["extracted_triangles"], summary["extracted_triangles"])
        self.assertEqual(len(partitioner.glass_objs), 2)

        # Schema validator accepts valid non-Nanite static glass spec and rejects nanite_enabled=True
        plan_with_glass = dict(plan)
        plan_with_glass["parts"] = list(plan["parts"]) + [partitioner.glass_spec]
        self.assertTrue(v7_art.validate_articulation_plan(plan_with_glass)["valid"])

        bad_glass_spec = v7_art.V7PartSpec(
            name="glass",
            category="canopy_glass",
            drive="static",
            ue_static_mesh="/Game/Art/Ships/V7/Sovereign/SM_sovereign_v7_glass",
            glb_relpath="sovereign_v7_glass.glb",
            collision_mode="none",
            nanite_enabled=True,
        )
        bad_plan = dict(plan)
        bad_plan["parts"] = list(plan["parts"]) + [bad_glass_spec]
        bad_res = v7_art.validate_articulation_plan(bad_plan)
        self.assertFalse(bad_res["valid"])
        self.assertTrue(any("nanite_enabled=False" in e for e in bad_res["errors"]))

    def test_09_importer_non_nanite_glass_submesh_and_opaque_static_hull_assertion(self) -> None:
        # 1. Shrike's hinged canopy_glass defaults to nanite_enabled=False; opaque parts stay nanite_enabled=True
        shrike_plan = next(sp for sp in self.report["ships"] if sp["ship_id"] == "shrike_v7")
        shrike_parts = {pr["part_name"]: pr for pr in shrike_plan["parts"]}
        self.assertFalse(shrike_parts["canopy_glass"]["nanite_enabled"])
        self.assertIsNone(shrike_parts["canopy_glass"]["nanite_fallback_percent"])
        self.assertTrue(shrike_parts["gear_nose"]["nanite_enabled"])
        self.assertEqual(shrike_parts["gear_nose"]["nanite_fallback_percent"], 0.15)
        self.assertEqual(self.report["counts"]["non_nanite_subparts_total"], 1)

        # 2. Synthetic split Sovereign with 100% opaque <ship>_hull_static.glb + companion <ship>_glass.glb -> PASS
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            ship_dir = root / "sovereign_v7"
            _write_minimal_glb(
                ship_dir / "sovereign_v7_hull_static.glb",
                [
                    "SOV7_aw_hull_pearl_titanium",
                    "SOV7_aw_int_wall_slate",
                    "SOV7_aw_accent_champagne_bronze",
                    "SOV7_aw_emi_warm",
                ],
            )
            _write_minimal_glb(
                ship_dir / "sovereign_v7_glass.glb",
                [
                    "SOV7_aw_glass_clear",
                    "SOV7_aw_bridge_glass_smoked",
                    "auv7_sc_ext_optic_lens",
                ],
            )

            rep_ok = imp.import_v7_articulated(
                ships=["sovereign_v7"],
                include_shared_doors=False,
                include_turrets=False,
                dry_run=True,
                require_glbs=False,
                ships_root=root,
                report_path=None,
            )
            self.assertTrue(rep_ok["ok"], f"Clean opaque hull_static + split glass should pass: {rep_ok['errors']}")
            sp = rep_ok["ships"][0]
            # Strictly 11 real articulated moving parts — NO duplicate `Parts/SM_sovereign_v7_glass` in parts[]!
            self.assertEqual(sp["part_count"], 11)
            self.assertEqual(sp["non_nanite_part_count"], 0)
            self.assertTrue(all(p["part_name"] != "glass" for p in sp["parts"]))
            self.assertTrue(sp["static_hull_present"])
            self.assertEqual(sp["static_hull"]["ue_static_mesh"], "/Game/Art/Ships/V7/Sovereign/SM_sovereign_v7_hull_static")
            self.assertTrue(sp["static_hull"]["nanite_enabled"])
            self.assertTrue(sp["glass_submesh_present"])
            self.assertTrue(sp["static_hull_translucent_audit"]["enforced"])
            self.assertTrue(sp["static_hull_translucent_audit"]["zero_translucent_pass"])
            self.assertEqual(sp["static_hull_translucent_audit"]["translucent_slot_count"], 0)
            self.assertEqual(rep_ok["counts"]["static_hulls_glbs_present"], 1)
            self.assertEqual(rep_ok["counts"]["hull_glass_overlays_total"], 1)
            self.assertEqual(rep_ok["counts"]["hull_glass_glbs_present"], 1)

            glass_rec = sp["hull_glass"]
            self.assertIsNotNone(glass_rec)
            self.assertFalse(glass_rec["nanite_enabled"])
            self.assertIsNone(glass_rec["nanite_fallback_percent"])
            self.assertEqual(glass_rec["drive"], "static")
            self.assertEqual(glass_rec["category"], "canopy_glass")
            self.assertEqual(glass_rec["collision_mode"], "none")
            self.assertEqual(glass_rec["asset_forward"], "+X")
            self.assertTrue(glass_rec["bXForwardAsset"])
            self.assertEqual(glass_rec["ue_static_mesh"], "/Game/Art/Ships/V7/Sovereign/SM_sovereign_v7_glass")
            g_maps = glass_rec["material_audit"]["mappings"]
            # V7 ships use the low-glare canopy material even for clear windshield slots.
            self.assertEqual(g_maps["SOV7_aw_glass_clear"], "/Game/Materials/PBR/Instances/MI_Glass_CanopyClear")
            self.assertEqual(g_maps["SOV7_aw_bridge_glass_smoked"], "/Game/Materials/PBR/Instances/MI_PBR_Glass_Tinted")
            self.assertEqual(g_maps["auv7_sc_ext_optic_lens"], "/Game/Materials/PBR/Instances/MI_PBR_Glass_Tinted")

            # 3. Leaking ANY translucent slot onto the split static hull MUST fail strictly!
            _write_minimal_glb(
                ship_dir / "sovereign_v7_hull_static.glb",
                [
                    "SOV7_aw_hull_pearl_titanium",
                    "SOV7_aw_glass_clear",
                ],
            )
            rep_bad = imp.import_v7_articulated(
                ships=["sovereign_v7"],
                include_shared_doors=False,
                include_turrets=False,
                dry_run=True,
                require_glbs=False,
                ships_root=root,
                report_path=None,
            )
            self.assertFalse(rep_bad["ok"], "Leaked translucent slot on split static hull must fail!")
            self.assertFalse(rep_bad["ships"][0]["static_hull_translucent_audit"]["zero_translucent_pass"])
            self.assertEqual(rep_bad["material_audit"]["static_hull_translucent_violation_count"], 1)
            self.assertTrue(any("SOV7_aw_glass_clear" in e for e in rep_bad["errors"]))

        # 4. --include-static-glass CLI previews all 8 HullGlassOverlay meshes (HullGlass=8, SubParts stays 76!)
        p_glass = subprocess.run(
            [
                sys.executable,
                str(IMPORTER_SCRIPT),
                "--dry-run",
                "--all",
                "--include-static-glass",
                "--no-write-report",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_glass.returncode, 0, f"--include-static-glass failed:\n{p_glass.stdout}\n{p_glass.stderr}")
        self.assertIn("HullGlass=8", p_glass.stdout)
        self.assertIn("SubParts=76", p_glass.stdout)

    def test_10_forbids_static_materials_setter_and_uses_set_material_only(self) -> None:
        # 1. Static AST audit: NEVER call `set_editor_property("static_materials", ...)` in articulated importer!
        src = IMPORTER_SCRIPT.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(IMPORTER_SCRIPT))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr == "set_editor_property" and node.args:
                    first_arg = node.args[0]
                    if isinstance(first_arg, ast.Constant) and first_arg.value == "static_materials":
                        self.fail(
                            f"Forbidden set_editor_property('static_materials', ...) found at line {node.lineno}!"
                        )
        # Verify imk._assign_materials_to_mesh itself delegates to mesh.set_material(idx, mi)
        imk_src = (UNREAL_DIR / "import_modular_kits.py").read_text(encoding="utf-8")
        self.assertIn("mesh.set_material(idx, mi)", imk_src)
        self.assertNotIn('set_editor_property("static_materials"', imk_src)

        # 2. Live-path mock-UE check: sub-part, turret, AND shared door assign slots exclusively via set_material()
        fake_unreal, tracker = _make_fake_unreal_env()
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            subpart_glb = root / "wyvern_v7_gear_nose.glb"
            turret_glb = root / "wyvern_v7_turret_dorsal_base.glb"
            door_glb = root / "v7_door_tessel_l.glb"
            _write_valid_binary_glb(subpart_glb, [("WYV7_ty_hull_slate", 40), ("WYV7_ty_hull_gunmetal", 20)])
            _write_valid_binary_glb(turret_glb, [("V7TUR_ty_hull_gunmetal", 30), ("V7TUR_ty_hull_slate", 15)])
            _write_valid_binary_glb(door_glb, [("V7DOOR_ty_hull_slate", 25), ("V7DOOR_ty_hull_gunmetal", 12)])

            def _fake_import_glb(glb_path: Path, _staging: str, final_asset_path: str) -> _FakeStaticMesh:
                slots = imk.read_glb_material_slots(Path(glb_path))
                m = _FakeStaticMesh(slots, nanite_enabled=True, fallback_pct=0.15)
                tracker["imported_meshes"][final_asset_path] = m
                return m

            with (
                mock.patch.object(imp, "unreal", fake_unreal),
                mock.patch.object(imk, "unreal", fake_unreal),
                mock.patch.object(imk, "PATCHED_GLB_STAGING", root / "_patched"),
                mock.patch.object(imk, "_is_up_to_date", return_value=False),
                mock.patch.object(imk, "prepare_multimat_glb", side_effect=lambda p, *_a, **_k: Path(p)),
                mock.patch.object(imk, "_import_glb_static_mesh", side_effect=_fake_import_glb),
            ):
                part_rec = {
                    "ship_id": "wyvern_v7",
                    "part_name": "gear_nose",
                    "category": "landing_gear",
                    "drive": "gear",
                    "source_glb_abs": str(subpart_glb),
                    "collider_glb_abs": None,
                    "collider_ue_static_mesh": None,
                    "ue_folder": "/Game/Art/Ships/V7/Wyvern/Parts",
                    "asset_name": "SM_wyvern_v7_gear_nose",
                    "ue_static_mesh": "/Game/Art/Ships/V7/Wyvern/Parts/SM_wyvern_v7_gear_nose",
                    "collision_mode": "none",
                    "nanite_enabled": True,
                    "nanite_fallback_percent": 0.15,
                    "default_mi": imp.SHIP_DEFAULT_MI["wyvern_v7"],
                    "glb_material_slots": ["WYV7_ty_hull_slate", "WYV7_ty_hull_gunmetal"],
                }
                turret_rec = {
                    "ship_id": "wyvern_v7",
                    "mesh_group": "wyvern_v7_turret_dorsal",
                    "part_role": "turret_base",
                    "culture": "wyvern_v7",
                    "source_glb_abs": str(turret_glb),
                    "ue_folder": "/Game/Art/Ships/V7/Wyvern/Turrets",
                    "asset_name": "SM_wyvern_v7_turret_dorsal_base",
                    "ue_static_mesh": "/Game/Art/Ships/V7/Wyvern/Turrets/SM_wyvern_v7_turret_dorsal_base",
                    "nanite_enabled": True,
                    "nanite_fallback_percent": 0.15,
                    "default_mi": imp.SHIP_DEFAULT_MI["wyvern_v7"],
                    "material_slots": ["V7TUR_ty_hull_gunmetal", "V7TUR_ty_hull_slate"],
                }
                door_rec = {
                    "door_id": "tessel_leaf_l",
                    "kit": "tessel",
                    "culture": "tessel_v7",
                    "source_glb_abs": str(door_glb),
                    "ue_folder": "/Game/Art/Ships/V7/SharedDoors",
                    "asset_name": "SM_v7_door_tessel_l",
                    "ue_static_mesh": "/Game/Art/Ships/V7/SharedDoors/SM_v7_door_tessel_l",
                    "nanite_enabled": True,
                    "nanite_fallback_percent": 0.15,
                    "default_mi": imp.SHARED_DOOR_DEFAULT_MI["tessel"],
                    "material_slots": ["V7DOOR_ty_hull_slate", "V7DOOR_ty_hull_gunmetal"],
                }

                r_part = imp._import_ship_subpart_ue(part_rec, force=True)
                r_turret = imp._import_turret_mesh_ue(turret_rec, force=True)
                r_door = imp._import_shared_door_ue(door_rec, force=True)

            self.assertEqual(r_part["slots_assigned"], 2)
            self.assertEqual(r_turret["slots_assigned"], 2)
            self.assertEqual(r_door["slots_assigned"], 2)
            for path_key in (part_rec["ue_static_mesh"], turret_rec["ue_static_mesh"], door_rec["ue_static_mesh"]):
                mesh_obj = tracker["imported_meshes"][path_key]
                self.assertEqual(len(mesh_obj.set_material_calls), 2, f"{path_key} did not call set_material()")

    def test_11_translucent_glass_policy_splits_mixed_and_configures_pure_glass_overlay(self) -> None:
        # 1. Pure-Python policy classification across all 4 regimes
        p_opaque = imp.classify_glb_translucent_policy(
            ["WYV7_ty_hull_slate", "WYV7_ty_hull_gunmetal"],
            ship_id="wyvern_v7",
            default_mi=imp.SHIP_DEFAULT_MI["wyvern_v7"],
        )
        self.assertEqual(p_opaque["handling"], "opaque_nanite")
        self.assertTrue(p_opaque["nanite_enabled"])
        self.assertFalse(p_opaque["needs_split"])

        p_pure_glass = imp.classify_glb_translucent_policy(
            ["SOV7_aw_glass_clear", "auv7_sc_ext_optic_lens"],
            ship_id="sovereign_v7",
            default_mi=imp.SHIP_DEFAULT_MI["sovereign_v7"],
        )
        self.assertEqual(p_pure_glass["handling"], "pure_glass_overlay")
        self.assertFalse(p_pure_glass["nanite_enabled"])
        self.assertFalse(p_pure_glass["needs_split"])

        p_canopy = imp.classify_glb_translucent_policy(
            ["SHK7_va_hull_stealth_carbon", "SHK7_va_canopy_glass"],
            ship_id="shrike_v7",
            default_mi=imp.SHIP_DEFAULT_MI["shrike_v7"],
            explicit_nanite_enabled=False,
            category="canopy_glass",
            drive="canopy",
        )
        self.assertEqual(p_canopy["handling"], "pure_glass_overlay")
        self.assertFalse(p_canopy["nanite_enabled"])

        p_mixed = imp.classify_glb_translucent_policy(
            ["WYV7_ty_hull_slate", "auv7_sc_ext_optic_lens"],
            ship_id="wyvern_v7",
            default_mi=imp.SHIP_DEFAULT_MI["wyvern_v7"],
        )
        self.assertEqual(p_mixed["handling"], "split_opaque_and_glass")
        self.assertTrue(p_mixed["nanite_enabled"])
        self.assertTrue(p_mixed["needs_split"])
        self.assertEqual(p_mixed["translucent_slots"], ["auv7_sc_ext_optic_lens"])

        # 2. End-to-end live-path mock-UE test with REAL binary GLB splitting via split_v7_glb_opaque_and_glass()
        fake_unreal, tracker = _make_fake_unreal_env()
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            mixed_turret_glb = root / "wyvern_turret_mixed.glb"
            mixed_subpart_glb = root / "wyvern_hatch_mixed.glb"
            pure_glass_glb = root / "shrike_canopy_glass.glb"

            _write_valid_binary_glb(mixed_turret_glb, [("V7TUR_ty_hull_gunmetal", 60), ("auv7_sc_ext_optic_lens", 12)])
            _write_valid_binary_glb(mixed_subpart_glb, [("WYV7_ty_hull_slate", 80), ("SOV7_aw_glass_clear", 16)])
            _write_valid_binary_glb(pure_glass_glb, [("SOV7_aw_glass_clear", 24)])

            def _fake_import_glb(glb_path: Path, _staging: str, final_asset_path: str) -> _FakeStaticMesh:
                slots = imk.read_glb_material_slots(Path(glb_path))
                m = _FakeStaticMesh(slots, nanite_enabled=True, fallback_pct=0.15)
                tracker["imported_meshes"][final_asset_path] = m
                return m

            with (
                mock.patch.object(imp, "unreal", fake_unreal),
                mock.patch.object(imk, "unreal", fake_unreal),
                mock.patch.object(imk, "PATCHED_GLB_STAGING", root / "_patched"),
                mock.patch.object(imk, "_is_up_to_date", return_value=False),
                mock.patch.object(imk, "prepare_multimat_glb", side_effect=lambda p, *_a, **_k: Path(p)),
                mock.patch.object(imk, "_import_glb_static_mesh", side_effect=_fake_import_glb),
            ):
                # Mixed turret -> splits into 100% opaque Nanite primary + non-Nanite _glass overlay
                r_tur = imp._import_turret_mesh_ue(
                    {
                        "ship_id": "wyvern_v7",
                        "mesh_group": "wyvern_v7_turret_dorsal",
                        "part_role": "turret_base",
                        "culture": "wyvern_v7",
                        "source_glb_abs": str(mixed_turret_glb),
                        "ue_folder": "/Game/Art/Ships/V7/Wyvern/Turrets",
                        "asset_name": "SM_wyvern_v7_turret_dorsal_base",
                        "ue_static_mesh": "/Game/Art/Ships/V7/Wyvern/Turrets/SM_wyvern_v7_turret_dorsal_base",
                        "nanite_enabled": True,
                        "nanite_fallback_percent": 0.15,
                        "default_mi": imp.SHIP_DEFAULT_MI["wyvern_v7"],
                        "material_slots": ["V7TUR_ty_hull_gunmetal", "auv7_sc_ext_optic_lens"],
                    },
                    force=True,
                )
                # Mixed articulated hull sub-part -> splits into 100% opaque Nanite primary + non-Nanite _glass overlay
                r_sub = imp._import_ship_subpart_ue(
                    {
                        "ship_id": "wyvern_v7",
                        "part_name": "airlock_hatch",
                        "category": "airlock_door",
                        "drive": "hatch",
                        "source_glb_abs": str(mixed_subpart_glb),
                        "collider_glb_abs": None,
                        "collider_ue_static_mesh": None,
                        "ue_folder": "/Game/Art/Ships/V7/Wyvern/Parts",
                        "asset_name": "SM_wyvern_v7_airlock_hatch",
                        "ue_static_mesh": "/Game/Art/Ships/V7/Wyvern/Parts/SM_wyvern_v7_airlock_hatch",
                        "collision_mode": "none",
                        "nanite_enabled": True,
                        "nanite_fallback_percent": 0.15,
                        "default_mi": imp.SHIP_DEFAULT_MI["wyvern_v7"],
                        "glb_material_slots": ["WYV7_ty_hull_slate", "SOV7_aw_glass_clear"],
                    },
                    force=True,
                )
                # Pure glass canopy -> configured directly via imk._configure_glass_overlay_mesh (Nanite=False, NoCollision, CastShadow=False)
                r_can = imp._import_ship_subpart_ue(
                    {
                        "ship_id": "shrike_v7",
                        "part_name": "canopy_glass",
                        "category": "canopy_glass",
                        "drive": "canopy",
                        "source_glb_abs": str(pure_glass_glb),
                        "collider_glb_abs": None,
                        "collider_ue_static_mesh": None,
                        "ue_folder": "/Game/Art/Ships/V7/Shrike/Parts",
                        "asset_name": "SM_shrike_v7_canopy_glass",
                        "ue_static_mesh": "/Game/Art/Ships/V7/Shrike/Parts/SM_shrike_v7_canopy_glass",
                        "collision_mode": "none",
                        "nanite_enabled": False,
                        "nanite_fallback_percent": None,
                        "default_mi": imp.SHIP_DEFAULT_MI["shrike_v7"],
                        "glb_material_slots": ["SOV7_aw_glass_clear"],
                    },
                    force=True,
                )

            # Assert mixed turret split cleanly
            self.assertEqual(r_tur["translucent_handling"], "split_opaque_and_glass")
            self.assertEqual(
                r_tur["glass_overlay_ue_static_mesh"],
                "/Game/Art/Ships/V7/Wyvern/Turrets/SM_wyvern_v7_turret_dorsal_base_glass",
            )
            tur_primary = tracker["imported_meshes"]["/Game/Art/Ships/V7/Wyvern/Turrets/SM_wyvern_v7_turret_dorsal_base"]
            tur_glass = tracker["imported_meshes"]["/Game/Art/Ships/V7/Wyvern/Turrets/SM_wyvern_v7_turret_dorsal_base_glass"]
            self.assertEqual(len(tur_primary.set_material_calls), 1)
            self.assertTrue(tur_primary.get_editor_property("nanite_settings").get_editor_property("enabled"))
            self.assertEqual(len(tur_glass.set_material_calls), 1)
            self.assertFalse(tur_glass.get_editor_property("nanite_settings").get_editor_property("enabled"))
            self.assertEqual(tur_glass.lod_build_settings.get_editor_property("distance_field_resolution_scale"), 0.0)
            self.assertFalse(tur_glass.section_cast_shadow.get(0, True))
            self.assertTrue(tur_glass.collisions_removed)

            # Assert mixed sub-part split cleanly
            self.assertEqual(r_sub["translucent_handling"], "split_opaque_and_glass")
            self.assertEqual(
                r_sub["glass_overlay_ue_static_mesh"],
                "/Game/Art/Ships/V7/Wyvern/Parts/SM_wyvern_v7_airlock_hatch_glass",
            )
            sub_glass = tracker["imported_meshes"]["/Game/Art/Ships/V7/Wyvern/Parts/SM_wyvern_v7_airlock_hatch_glass"]
            self.assertFalse(sub_glass.get_editor_property("nanite_settings").get_editor_property("enabled"))
            self.assertEqual(sub_glass.lod_build_settings.get_editor_property("distance_field_resolution_scale"), 0.0)

            # Assert pure-glass canopy went straight through _configure_glass_overlay_mesh
            self.assertEqual(r_can["translucent_handling"], "pure_glass_overlay")
            self.assertFalse(r_can["nanite_enabled"])
            self.assertIsNone(r_can["glass_overlay_ue_static_mesh"])
            can_mesh = tracker["imported_meshes"]["/Game/Art/Ships/V7/Shrike/Parts/SM_shrike_v7_canopy_glass"]
            self.assertFalse(can_mesh.get_editor_property("nanite_settings").get_editor_property("enabled"))
            self.assertEqual(can_mesh.lod_build_settings.get_editor_property("distance_field_resolution_scale"), 0.0)
            self.assertFalse(can_mesh.section_cast_shadow.get(0, True))
            self.assertTrue(can_mesh.collisions_removed)

    def test_12_skips_redundant_second_build_on_1m_tri_interchange_nanite_meshes(self) -> None:
        fake_unreal, tracker = _make_fake_unreal_env()
        with tempfile.TemporaryDirectory() as tmpdir:
            glb_path = Path(tmpdir) / "sample_tris.glb"
            _write_valid_binary_glb(glb_path, [("WYV7_ty_hull_slate", 123), ("WYV7_ty_hull_gunmetal", 45)])
            self.assertEqual(imp._count_glb_triangles(glb_path), 168)

        with mock.patch.object(imp, "unreal", fake_unreal), mock.patch.object(imk, "unreal", fake_unreal):
            # 1. >= 1M tris AND Interchange already enabled Nanite -> MUST skip redundant 2nd StaticMesh::Build()!
            big_mesh = _FakeStaticMesh(["WYV7_ty_hull_slate"], nanite_enabled=True, fallback_pct=0.10)
            res_skip = imp._configure_opaque_nanite_mesh_fast(
                big_mesh,
                fallback_pct=0.15,
                opaque_tris=1_450_000,
                label="SM_bastion_v7_huge_hull_part",
            )
            self.assertTrue(res_skip["skipped_redundant_build"])
            self.assertFalse(res_skip["rebuilt"])
            self.assertTrue(res_skip["nanite_enabled"])
            self.assertEqual(len(tracker["nanite_build_calls"]), 0)

            # 2. < 1M tris -> configures explicit PERCENT_TRIANGLES fallback with apply_changes=True
            small_mesh = _FakeStaticMesh(["WYV7_ty_hull_slate"], nanite_enabled=True, fallback_pct=1.0)
            res_small = imp._configure_opaque_nanite_mesh_fast(
                small_mesh,
                fallback_pct=0.15,
                opaque_tris=240_000,
                label="SM_wyvern_v7_ramp_main",
            )
            self.assertFalse(res_small["skipped_redundant_build"])
            self.assertTrue(res_small["rebuilt"])
            self.assertEqual(len(tracker["nanite_build_calls"]), 1)
            self.assertTrue(tracker["nanite_build_calls"][0]["apply_changes"])
            self.assertAlmostEqual(tracker["nanite_build_calls"][0]["fallback"], 0.15, places=4)

            # 3. >= 1M tris BUT Interchange left Nanite=False -> MUST build Nanite explicitly!
            unbuilt_big = _FakeStaticMesh(["WYV7_ty_hull_slate"], nanite_enabled=False, fallback_pct=1.0)
            res_unbuilt = imp._configure_opaque_nanite_mesh_fast(
                unbuilt_big,
                fallback_pct=0.15,
                opaque_tris=1_450_000,
                label="SM_bastion_v7_unbuilt_part",
            )
            self.assertFalse(res_unbuilt["skipped_redundant_build"])
            self.assertTrue(res_unbuilt["rebuilt"])
            self.assertEqual(len(tracker["nanite_build_calls"]), 2)
            self.assertTrue(tracker["nanite_build_calls"][1]["enabled"])
            self.assertTrue(tracker["nanite_build_calls"][1]["apply_changes"])

    def test_13_all_16_turret_paths_populated_and_static_hull_live_importer(self) -> None:
        # 1. All 16/16 V7TurretSplitSpec entries across all 8 plans emit exact non-empty UE paths matching v7_turret_splitter!
        seen_turrets = 0
        for ship_id, builder in v7_art.ALL_V7_ARTICULATION_PLAN_BUILDERS.items():
            plan = builder()
            splitter_by_name = {s.name: s for s in v7_turrets.get_turret_specs_for_ship(ship_id)}
            self.assertEqual(len(plan["turrets"]), len(splitter_by_name), f"{ship_id} turret count mismatch")
            for t in plan["turrets"]:
                seen_turrets += 1
                expected = splitter_by_name[t.name]
                self.assertEqual(t.base_mesh, expected.base_mesh)
                self.assertEqual(t.guns_mesh, expected.guns_mesh)
                rep_split = t.to_report_dict(include_split_meshes=True)
                self.assertEqual(rep_split.get("base_mesh"), expected.base_mesh)
                self.assertEqual(rep_split.get("guns_mesh"), expected.guns_mesh)
                rep_mono = t.to_report_dict(include_split_meshes=False)
                self.assertNotIn("base_mesh", rep_mono)
                self.assertNotIn("guns_mesh", rep_mono)
        self.assertEqual(seen_turrets, 16)

        # 2. Live-path mock-UE check for _import_static_hull_ue & _import_hull_glass_ue:
        #    verifies SM_<ship>_hull_static (set_material only, >=1M Interchange Nanite skip, 0 translucent)
        #    + SM_<ship>_glass (non-Nanite HullGlassOverlay, NoCollision, CastShadow=False).
        fake_unreal, tracker = _make_fake_unreal_env()
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            ship_dir = root / "wyvern_v7"
            hull_glb = ship_dir / "wyvern_v7_hull_static.glb"
            col_glb = ship_dir / "wyvern_v7_c.glb"
            glass_glb = ship_dir / "wyvern_v7_glass.glb"
            _write_valid_binary_glb(hull_glb, [("WYV7_ty_hull_slate", 60), ("WYV7_ty_hull_gunmetal", 40)])
            _write_valid_binary_glb(col_glb, [("WYV7_ty_hull_gunmetal", 20)])
            _write_valid_binary_glb(glass_glb, [("WYV7_ty_canopy_glass", 18)])

            plan = imp.build_ship_subpart_import_plan("wyvern_v7", ships_root=root, fallback_pct=0.15)
            self.assertTrue(plan["static_hull_present"])
            self.assertEqual(plan["static_hull"]["ue_static_mesh"], "/Game/Art/Ships/V7/Wyvern/SM_wyvern_v7_hull_static")
            self.assertEqual(plan["hull_glass"]["ue_static_mesh"], "/Game/Art/Ships/V7/Wyvern/SM_wyvern_v7_glass")

            def _fake_import_glb(glb_path: Path, _staging: str, final_asset_path: str) -> _FakeStaticMesh:
                slots = imk.read_glb_material_slots(Path(glb_path))
                m = _FakeStaticMesh(slots, nanite_enabled=True, fallback_pct=0.15)
                tracker["imported_meshes"][final_asset_path] = m
                return m

            with (
                mock.patch.object(imp, "unreal", fake_unreal),
                mock.patch.object(imk, "unreal", fake_unreal),
                mock.patch.object(imk, "PATCHED_GLB_STAGING", root / "_patched"),
                mock.patch.object(imk, "_is_up_to_date", return_value=False),
                mock.patch.object(imk, "prepare_multimat_glb", side_effect=lambda p, *_a, **_k: Path(p)),
                mock.patch.object(imk, "_import_glb_static_mesh", side_effect=_fake_import_glb),
                mock.patch.object(imp, "_count_glb_triangles", return_value=1_550_000),
            ):
                r_hull = imp._import_static_hull_ue(plan["static_hull"], force=True)
                r_glass = imp._import_hull_glass_ue(plan["hull_glass"], force=True)

            self.assertEqual(r_hull["status"], "imported")
            self.assertEqual(r_hull["ue_static_mesh"], "/Game/Art/Ships/V7/Wyvern/SM_wyvern_v7_hull_static")
            self.assertEqual(r_hull["slots_assigned"], 2)
            self.assertTrue(r_hull["nanite_enabled"])
            self.assertTrue(r_hull["skipped_redundant_build"])
            hull_mesh = tracker["imported_meshes"]["/Game/Art/Ships/V7/Wyvern/SM_wyvern_v7_hull_static"]
            self.assertEqual(len(hull_mesh.set_material_calls), 2)

            self.assertEqual(r_glass["status"], "imported")
            self.assertEqual(r_glass["ue_static_mesh"], "/Game/Art/Ships/V7/Wyvern/SM_wyvern_v7_glass")
            self.assertFalse(r_glass["nanite_enabled"])
            glass_mesh = tracker["imported_meshes"]["/Game/Art/Ships/V7/Wyvern/SM_wyvern_v7_glass"]
            self.assertFalse(glass_mesh.get_editor_property("nanite_settings").get_editor_property("enabled"))
            self.assertEqual(glass_mesh.lod_build_settings.get_editor_property("distance_field_resolution_scale"), 0.0)
            self.assertFalse(glass_mesh.section_cast_shadow.get(0, True))
            self.assertTrue(glass_mesh.collisions_removed)

            # Translucent leak on <ship>_hull_static.glb MUST raise strictly!
            _write_valid_binary_glb(hull_glb, [("WYV7_ty_hull_slate", 60), ("WYV7_ty_canopy_glass", 12)])
            with mock.patch.object(imp, "unreal", fake_unreal):
                with self.assertRaises(RuntimeError):
                    imp._import_static_hull_ue(plan["static_hull"], force=True)


if __name__ == "__main__":
    unittest.main()
