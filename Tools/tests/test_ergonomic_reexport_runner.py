#!/usr/bin/env python3
"""Offline unit & contract tests for `Tools/blender/export_ergonomic_reexports_and_sheets.py`.

Runs 100% locally in pure Python without Blender (`bpy`) or AWS GPU calls.

Verifies:
  1. `py_compile` syntax cleanliness of runner & test suite.
  2. `_parse_args` handling of Blender invocations both WITH and WITHOUT `--`, plus direct Python CLI.
  3. Exact 8 ergonomically unified prop specs (`scale = 1.00`, zero squashing per
     `ergonomic_standards.json`, canonical `SourceAssets/generated/...` paths & themes).
  4. Resolution of EVERY ONE of the 8 ergonomic builder symbols in Python (both pure-Python AST
     verification and live `importlib` callable + catalog/registry verification).
  5. Exact 4 Wave 4B & Wave 5A showcase studio sheet GLB specs match the canonical
     `export_wave4b_kits.WAVE4B_MANIFEST` and `export_wave5a_outpost_kits.WAVE5A_OUTPOST_MANIFEST`,
     exist on disk, and pass `tier3_qa_gate.validate_glbs(..., mount_mode="floating", strict_glass=True)`.
  6. Subprocess CLI `--dry-run --mode all` (plus `--mode reexport` & `--mode sheets` subsets).
  7. Mocked single-session execution of `run_reexport` (scale=1.00 invariant, 4 theme batches) and
     `run_sheets` (`tier3_qa_gate.render_contact_sheet` args, `< 450 KB` JPEG budget).
"""

from __future__ import annotations

import inspect
import json
import py_compile
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_DIR = REPO_ROOT / "Tools" / "blender"
LOC_KIT_DIR = BLENDER_DIR / "loc_kit"
RUNNER_PATH = BLENDER_DIR / "export_ergonomic_reexports_and_sheets.py"
TEST_PATH = Path(__file__).resolve()

for _p in (str(BLENDER_DIR), str(LOC_KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import export_arch_interior_furniture as exp_arch  # noqa: E402
import export_ergonomic_reexports_and_sheets as runner  # noqa: E402
import export_wave1b_interior_props as exp_w1b  # noqa: E402
import export_wave4a_microkits as exp_w4a  # noqa: E402
import export_wave4b_kits as exp_w4b  # noqa: E402
import export_wave5a_outpost_kits as exp_w5a  # noqa: E402
import tier3_detail_lib as t3  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402


EXPECTED_8_ERGONOMIC_IDS: tuple[str, ...] = (
    "mkf_padded_booth_table_4m",
    "mkf_crew_bunk_pod_4m",
    "arch_kharis_low_table_cushions",
    "arch_bed_double",
    "arch_bunk_metal_tenement",
    "mkvm_armored_service_door_intercom_3m",
    "mktr_panoramic_turbolift_car_4m",
    "mktr_platform_bench_and_shelter_6m",
)

EXPECTED_4_SHOWCASE_SHEETS: dict[str, tuple[str, ...]] = {
    "wave4b_p2_urban_street.jpg": (
        "urb_side_street_24m",
        "urb_shopfront_arcade_24m",
        "urb_commercial_galleria_48m",
        "urb_back_alley_16m",
    ),
    "wave4b_p3_groundworks.jpg": (
        "gw_retaining_embankment_wall_16m",
        "gw_access_ramp_12m",
        "gw_industrial_deckway_16m",
        "gw_perimeter_security_fence_12m",
    ),
    "wave5a_p2_cargo_hub.jpg": (
        "cg1_automated_container_vault_44m",
        "cg1_cantilever_port_crane_48m",
        "cg1_freight_dispatch_tower_38m",
        "cg1_customs_inspection_arch_28m",
    ),
    "wave5a_p3_refinery_starport.jpg": (
        "rf3_smelter_bastion_96m",
        "rf3_cryo_tank_monolith_32m",
        "st2_arcade_townhouse_wide_20m",
        "st2_street_skybridge_arcade_16m",
    ),
}


def _make_blender_stub_modules() -> dict[str, types.ModuleType]:
    """Builds minimal pure-Python stubs for `bpy`, `bmesh`, `mathutils` to import kit modules offline."""
    mu = types.ModuleType("mathutils")
    mu.Vector = t3.Vector  # type: ignore[attr-defined]
    mu.Matrix = t3.Matrix  # type: ignore[attr-defined]
    mu.Euler = t3.Euler  # type: ignore[attr-defined]

    class _Dummy:
        def __getattr__(self, _name: str) -> Any:
            return _Dummy()

        def __call__(self, *args: Any, **kwargs: Any) -> Any:
            return _Dummy()

    bpy_mod = types.ModuleType("bpy")
    bpy_types = types.ModuleType("bpy.types")
    for cls_name in ("Material", "Mesh", "Object", "Scene", "Image", "Collection"):
        setattr(bpy_types, cls_name, type(cls_name, (), {}))
    bpy_mod.types = bpy_types  # type: ignore[attr-defined]
    bpy_mod.data = _Dummy()  # type: ignore[attr-defined]
    bpy_mod.context = _Dummy()  # type: ignore[attr-defined]
    bpy_mod.ops = _Dummy()  # type: ignore[attr-defined]

    bmesh_mod = types.ModuleType("bmesh")
    bmesh_mod.types = types.ModuleType("bmesh.types")  # type: ignore[attr-defined]
    bmesh_mod.types.BMesh = type("BMesh", (), {})  # type: ignore[attr-defined]
    bmesh_mod.new = lambda: _Dummy()  # type: ignore[attr-defined]
    bmesh_mod.ops = _Dummy()  # type: ignore[attr-defined]

    stubs: dict[str, types.ModuleType] = {
        "mathutils": mu,
        "bpy": bpy_mod,
        "bpy.types": bpy_types,
        "bmesh": bmesh_mod,
        "bmesh.types": bmesh_mod.types,  # type: ignore[attr-defined]
    }
    try:
        import numpy  # noqa: F401
    except ImportError:
        np_mod = types.ModuleType("numpy")
        np_mod.float32 = float  # type: ignore[attr-defined]
        np_mod.uint8 = int  # type: ignore[attr-defined]
        stubs["numpy"] = np_mod
    return stubs


class TestErgonomicReexportRunner(unittest.TestCase):
    def test_01_py_compile(self) -> None:
        """Both the runner and this test file compile cleanly with zero syntax errors."""
        for path in (RUNNER_PATH, TEST_PATH):
            self.assertTrue(path.is_file(), f"Missing file: {path}")
            py_compile.compile(str(path), doraise=True)

    def test_02_parse_args_blender_with_and_without_double_dash(self) -> None:
        """_parse_args handles Blender args with `--`, Blender without `--`, and direct Python CLI."""
        # 1. Explicit argv with Blender `--` separator
        ns = runner._parse_args(
            ["blender", "--background", "--python", "script.py", "--", "--mode", "sheets", "--samples", "32"]
        )
        self.assertEqual(ns.mode, "sheets")
        self.assertEqual(ns.samples, 32)
        self.assertFalse(ns.dry_run)

        # 2. sys.argv inside Blender WITH `--`
        with mock.patch.object(runner, "bpy", object()), mock.patch.object(
            sys,
            "argv",
            ["blender", "--background", "--python", str(RUNNER_PATH), "--", "--mode", "reexport", "--dry-run"],
        ):
            ns_with = runner._parse_args()
            self.assertEqual(ns_with.mode, "reexport")
            self.assertTrue(ns_with.dry_run)

        # 3. sys.argv inside Blender WITHOUT `--` (must ignore Blender's flags and use defaults)
        with mock.patch.object(runner, "bpy", object()), mock.patch.object(
            sys,
            "argv",
            ["blender", "--background", "--factory-startup", "--python", str(RUNNER_PATH)],
        ):
            ns_without = runner._parse_args()
            self.assertEqual(ns_without.mode, "all")
            self.assertFalse(ns_without.dry_run)
            self.assertEqual(ns_without.samples, 24)
            self.assertLessEqual(ns_without.max_bytes, 450_000)

        # 4. Direct Python CLI outside Blender (bpy is None)
        with mock.patch.object(runner, "bpy", None), mock.patch.object(
            sys,
            "argv",
            [str(RUNNER_PATH), "--dry-run", "--mode", "all", "--parts", "arch_bed_double"],
        ):
            ns_py = runner._parse_args()
            self.assertEqual(ns_py.mode, "all")
            self.assertTrue(ns_py.dry_run)
            self.assertEqual(ns_py.parts, "arch_bed_double")

    def test_03_ergonomic_reexport_specs_and_canonical_paths(self) -> None:
        """All 8 ergonomic specs match canonical exporters, scale=1.00, and ergonomic_standards.json."""
        self.assertEqual(runner.ERGONOMIC_PART_IDS, EXPECTED_8_ERGONOMIC_IDS)
        self.assertEqual(len(runner.ERGONOMIC_REEXPORT_SPECS), 8)
        self.assertEqual(len(set(runner.ERGONOMIC_PART_IDS)), 8)

        archetypes = runner.load_ergonomic_archetypes()
        self.assertGreater(len(archetypes), 0, "ergonomic_standards.json must define archetypes")

        w1b_map = {pid: kit for kit, pid in exp_w1b.WAVE1B_INTERIOR_SPECS}
        w4a_map = {pid: (kit, theme) for kit, pid, theme, _ in exp_w4a.WAVE4A_MICROKIT_MANIFEST}
        arch_builders, _arch_sources = exp_arch.collect_arch_builders()

        for spec in runner.ERGONOMIC_REEXPORT_SPECS:
            self.assertAlmostEqual(spec.uniform_scale, 1.00, places=6)
            self.assertIn(spec.ergonomic_archetype, archetypes)
            self.assertTrue(spec.rel_glb.startswith("SourceAssets/generated/"))
            self.assertTrue(spec.rel_glb.endswith(f"/{spec.part_id}.glb"))

            # Verify AST check passes offline
            ast_res = runner.verify_builder_symbol_ast(spec)
            self.assertTrue(ast_res["ok"], f"AST symbol check failed for {spec.part_id}: {ast_res}")

            # Verify canonical path + theme parity with source wave exporters
            if spec.part_id in w1b_map:
                self.assertEqual(spec.kit_dir, w1b_map[spec.part_id])
                self.assertEqual(
                    spec.rel_glb,
                    f"SourceAssets/generated/loc_kit/{w1b_map[spec.part_id]}/{spec.part_id}.glb",
                )
                self.assertEqual(spec.theme, "studio")
            elif spec.part_id in w4a_map:
                kit_dir, theme = w4a_map[spec.part_id]
                self.assertEqual(spec.kit_dir, kit_dir)
                self.assertEqual(spec.theme, theme)
                self.assertEqual(
                    spec.rel_glb,
                    f"SourceAssets/generated/loc_kit/{kit_dir}/{spec.part_id}.glb",
                )
            else:
                self.assertIn(spec.part_id, arch_builders)
                self.assertEqual(spec.kit_dir, "arch_interior_furniture")
                self.assertEqual(
                    spec.rel_glb,
                    f"SourceAssets/generated/arch_interior_furniture/{spec.part_id}.glb",
                )
                expected_theme = "frontier_arid" if spec.part_id.startswith("arch_kharis_") else "studio"
                self.assertEqual(spec.theme, expected_theme)
                self.assertTrue(spec.snap_z_min)

    def test_04_all_8_ergonomic_builder_symbols_resolve_cleanly_in_python(self) -> None:
        """Every one of the 8 ergonomic builder symbols resolves to a real callable in Python."""
        # First confirm pure-Python arch_* builders resolve with ZERO stubs
        arch_builders, _ = exp_arch.collect_arch_builders()
        for pid in ("arch_kharis_low_table_cushions", "arch_bed_double", "arch_bunk_metal_tenement"):
            spec = runner.ERGONOMIC_SPECS_BY_ID[pid]
            fn = runner.resolve_builder_callable(spec)
            self.assertTrue(callable(fn))
            self.assertIs(fn, arch_builders[pid])

        # Now install minimal pure-Python Blender stubs so all 8 modules import & resolve cleanly
        stubs = _make_blender_stub_modules()
        saved_modules: dict[str, Any] = {}
        injected_keys: list[str] = []
        kit_mod_names = {
            "micro_kit",
            "micro_kit_frontier",
            "micro_kit_vertical_and_maritime",
            "micro_kit_transit_systems",
            "pbr_materials",
            "geom",
            "loc_kit",
            "loc_kit.micro_kit",
            "loc_kit.micro_kit_frontier",
            "loc_kit.micro_kit_vertical_and_maritime",
            "loc_kit.micro_kit_transit_systems",
            "loc_kit.pbr_materials",
            "loc_kit.geom",
        }
        try:
            for k, mod in stubs.items():
                if k in sys.modules:
                    saved_modules[k] = sys.modules[k]
                else:
                    injected_keys.append(k)
                sys.modules[k] = mod

            for spec in runner.ERGONOMIC_REEXPORT_SPECS:
                fn = runner.resolve_builder_callable(spec)
                self.assertTrue(callable(fn), f"Builder not callable for {spec.part_id}")
                sig = inspect.signature(fn)
                self.assertGreaterEqual(
                    len(sig.parameters),
                    1,
                    f"Builder {spec.builder_symbol} must accept MicroBuilder parameter",
                )
                mat_mod = __import__(spec.materials_module)
                self.assertTrue(
                    callable(getattr(mat_mod, "build_theme_materials", None)),
                    f"{spec.materials_module}.build_theme_materials missing",
                )
                self.assertTrue(
                    hasattr(mat_mod, spec.builder_class),
                    f"{spec.materials_module}.{spec.builder_class} missing",
                )
        finally:
            for k in injected_keys:
                sys.modules.pop(k, None)
            for k, old in saved_modules.items():
                sys.modules[k] = old
            # Clean any Blender-stubbed kit imports so subsequent tests stay pure
            for k in kit_mod_names:
                if k not in saved_modules:
                    sys.modules.pop(k, None)

    def test_05_wave4b_and_wave5a_sheet_specs_match_canonical_exporters(self) -> None:
        """All 4 showcase sheet GLB specs match Wave 4B & Wave 5A canonical manifests and pass QA."""
        self.assertEqual(len(runner.SHOWCASE_SHEET_SPECS), 4)
        self.assertEqual(
            {s.filename: s.part_ids for s in runner.SHOWCASE_SHEET_SPECS},
            EXPECTED_4_SHOWCASE_SHEETS,
        )

        # Build canonical lookup tables directly from the Wave 4B and Wave 5A exporter modules
        w4b_by_id = {
            part_id: (kit_dir, mount_mode)
            for kit_dir, part_id, mount_mode, _inst, _sz, _zmin in exp_w4b.WAVE4B_MANIFEST
        }
        w5a_by_id = {
            part_id: kit_dir
            for kit_dir, part_id, _theme, _inst in exp_w5a.WAVE5A_OUTPOST_MANIFEST
        }

        for sheet in runner.SHOWCASE_SHEET_SPECS:
            self.assertEqual(len(sheet.entries), 4)
            self.assertEqual(sheet.mount_mode, "floating")
            for kit_dir, part_id in sheet.entries:
                if sheet.wave == "wave4b":
                    self.assertIn(part_id, w4b_by_id, f"{part_id} missing from WAVE4B_MANIFEST")
                    exp_kit, exp_mount = w4b_by_id[part_id]
                    self.assertEqual(kit_dir, exp_kit)
                    self.assertEqual(exp_mount, "floating")
                elif sheet.wave == "wave5a":
                    self.assertIn(part_id, w5a_by_id, f"{part_id} missing from WAVE5A_OUTPOST_MANIFEST")
                    self.assertEqual(kit_dir, w5a_by_id[part_id])
                else:
                    self.fail(f"Unexpected wave tag: {sheet.wave}")

            glb_paths = sheet.abs_glbs(REPO_ROOT)
            for glb_p in glb_paths:
                self.assertTrue(glb_p.is_file(), f"Missing canonical GLB on disk: {glb_p}")

            # Verify every referenced Wave 4B / 5A GLB passes offline tier3_qa_gate
            qa_rep = qa.validate_glbs(glb_paths, mount_mode=sheet.mount_mode, strict_glass=True)
            self.assertTrue(qa_rep["ok"], f"QA failed for {sheet.filename}: {qa_rep}")
            self.assertEqual(qa_rep["passed"], 4)

    def test_06_cli_dry_run_mode_all_and_subsets(self) -> None:
        """CLI `--dry-run --mode all` and filtered subsets succeed offline with valid JSON."""
        proc = subprocess.run(
            [sys.executable, str(RUNNER_PATH), "--dry-run", "--mode", "all"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"stderr:\n{proc.stderr}\nstdout:\n{proc.stdout}")
        json_start = proc.stdout.index("{")
        payload = json.loads(proc.stdout[json_start:])

        self.assertTrue(payload["ok"])
        self.assertTrue(payload["dry_run"])
        self.assertEqual(payload["mode"], "all")
        self.assertTrue(payload["single_blender_session"])
        self.assertEqual(payload["reexport_count"], 8)
        self.assertEqual(payload["reexport_batch_count"], 4)
        self.assertEqual(payload["sheets_count"], 4)
        self.assertEqual(
            [item["part_id"] for item in payload["reexport_plan"]],
            list(EXPECTED_8_ERGONOMIC_IDS),
        )
        self.assertTrue(all(item["ok"] and item["uniform_scale"] == 1.0 for item in payload["reexport_plan"]))
        self.assertEqual(
            [item["filename"] for item in payload["sheets_plan"]],
            list(EXPECTED_4_SHOWCASE_SHEETS.keys()),
        )
        self.assertTrue(all(item["ok"] and item["existing_glb_count"] == 4 for item in payload["sheets_plan"]))

        # Filtered reexport-only dry-run
        proc_re = subprocess.run(
            [
                sys.executable,
                str(RUNNER_PATH),
                "--dry-run",
                "--mode",
                "reexport",
                "--parts",
                "arch_bed_double,mkf_crew_bunk_pod_4m",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc_re.returncode, 0, proc_re.stderr)
        p_re = json.loads(proc_re.stdout[proc_re.stdout.index("{") :])
        self.assertEqual(p_re["reexport_count"], 2)
        self.assertEqual(p_re["sheets_count"], 0)

        # Filtered sheets-only dry-run
        proc_sh = subprocess.run(
            [
                sys.executable,
                str(RUNNER_PATH),
                "--dry-run",
                "--mode",
                "sheets",
                "--sheets",
                "wave4b_p2_urban_street.jpg,wave5a_p2_cargo_hub",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc_sh.returncode, 0, proc_sh.stderr)
        p_sh = json.loads(proc_sh.stdout[proc_sh.stdout.index("{") :])
        self.assertEqual(p_sh["reexport_count"], 0)
        self.assertEqual(p_sh["sheets_count"], 2)

        # Unknown selectors raise ValueError cleanly
        with self.assertRaises(ValueError):
            runner.select_ergonomic_specs("nonexistent_prop_id")
        with self.assertRaises(ValueError):
            runner.select_sheet_specs("nonexistent_sheet.jpg")

    def test_07_mocked_sheets_invocation_contract(self) -> None:
        """run_sheets invokes tier3_qa_gate.render_contact_sheet with <450KB cap & floating QA."""
        calls: list[dict[str, Any]] = []

        def _fake_render(glbs: Any, out_jpg: Any, **kwargs: Any) -> dict[str, Any]:
            calls.append({"glbs": [Path(p) for p in glbs], "out_jpg": Path(out_jpg), "kwargs": kwargs})
            return {
                "ok": True,
                "sheet_jpg": str(out_jpg),
                "sheet_bytes": 312_000,
                "qa": {"ok": True, "passed": 4, "total": 4, "failed": 0, "results": []},
            }

        with tempfile.TemporaryDirectory(prefix="test_ergo_sheets_") as tmp_dir:
            with mock.patch.object(runner, "bpy", object()), mock.patch.object(
                qa, "render_contact_sheet", side_effect=_fake_render
            ):
                res = runner.run_sheets(
                    runner.SHOWCASE_SHEET_SPECS,
                    sheets_dir=Path(tmp_dir),
                    samples=24,
                    max_bytes=440_000,
                    strict_glass=True,
                )
            self.assertTrue(res["ok"])
            self.assertEqual(res["sheets_count"], 4)
            self.assertEqual(len(calls), 4)
            for spec, call in zip(runner.SHOWCASE_SHEET_SPECS, calls):
                self.assertEqual(call["out_jpg"].name, spec.filename)
                self.assertEqual([p.stem for p in call["glbs"]], list(spec.part_ids))
                self.assertEqual(call["kwargs"]["samples"], 24)
                self.assertLessEqual(call["kwargs"]["max_bytes"], 450_000)
                self.assertEqual(
                    call["kwargs"]["qa_kwargs"],
                    {"mount_mode": "floating", "strict_glass": True},
                )

    def test_08_mocked_single_session_reexport_flow(self) -> None:
        """run_reexport groups into 4 theme batches, enforces scale=(1,1,1), and exports all 8 props."""
        factory_resets: list[bool] = []
        built_parts: list[str] = []
        exported_scales: dict[str, tuple[float, float, float]] = {}

        class _FakeVert:
            def __init__(self, z: float) -> None:
                self.co = types.SimpleNamespace(z=z)

        class _FakeMesh:
            def __init__(self, pid: str) -> None:
                self.name = pid
                self.vertices = [_FakeVert(0.0), _FakeVert(1.0)]
                self.materials = [
                    types.SimpleNamespace(name="mat_a"),
                    types.SimpleNamespace(name="mat_b"),
                    types.SimpleNamespace(name="mat_c"),
                ]

            def update(self) -> None:
                pass

        class _FakeObj:
            def __init__(self, pid: str, mesh: _FakeMesh) -> None:
                self.name = pid
                self.data = mesh
                self.scale = (1.0, 1.0, 1.0)

        class _FakeBuilder:
            def __init__(self, pid: str) -> None:
                self.pid = pid

            def finish(self, _mats: Any) -> _FakeMesh:
                return _FakeMesh(self.pid)

        fake_bpy = types.SimpleNamespace(
            ops=types.SimpleNamespace(
                wm=types.SimpleNamespace(
                    read_factory_settings=lambda use_empty=True: factory_resets.append(bool(use_empty))
                )
            ),
            data=types.SimpleNamespace(
                objects=types.SimpleNamespace(
                    new=lambda pid, mesh: _FakeObj(pid, mesh),
                    remove=lambda _obj, do_unlink=True: None,
                ),
                meshes=types.SimpleNamespace(remove=lambda _mesh: None),
            ),
            context=types.SimpleNamespace(
                scene=types.SimpleNamespace(
                    collection=types.SimpleNamespace(objects=types.SimpleNamespace(link=lambda _obj: None))
                )
            ),
        )

        def _fake_export_glb(obj: _FakeObj, filepath: str) -> None:
            exported_scales[obj.name] = tuple(obj.scale)
            Path(filepath).write_bytes(b"glTF\x02\x00\x00\x00mock_glb")

        fake_mk = types.SimpleNamespace(
            _mesh_tri_count=lambda _mesh: 25_000,
            _mesh_bounds=lambda _mesh: ([0.0, 0.0, 0.0], [2.0, 1.2, 1.1]),
        )
        fake_geom = types.SimpleNamespace(export_glb=_fake_export_glb)
        fake_loc_kit = types.ModuleType("loc_kit")
        fake_loc_kit.micro_kit = fake_mk  # type: ignore[attr-defined]
        fake_loc_kit.geom = fake_geom  # type: ignore[attr-defined]

        def _fake_import(name: str) -> Any:
            return types.SimpleNamespace(
                build_theme_materials=lambda theme: {"theme": theme},
                FrontierMicroBuilder=_FakeBuilder,
                VertMaritimeMicroBuilder=_FakeBuilder,
                TransitMicroBuilder=_FakeBuilder,
            )

        def _fake_resolve(spec: runner.ErgonomicPropSpec) -> Any:
            def _builder(mb: _FakeBuilder) -> None:
                built_parts.append(mb.pid)

            return _builder

        with tempfile.TemporaryDirectory(prefix="test_ergo_reexport_") as tmp_dir:
            tmp_root = Path(tmp_dir)
            with mock.patch.object(runner, "bpy", fake_bpy), mock.patch.object(
                runner, "PROJECT", tmp_root
            ), mock.patch.object(
                runner.importlib, "import_module", side_effect=_fake_import
            ), mock.patch.object(
                runner, "resolve_builder_callable", side_effect=_fake_resolve
            ), mock.patch.dict(
                sys.modules,
                {
                    "loc_kit": fake_loc_kit,
                    "loc_kit.micro_kit": fake_mk,
                    "loc_kit.geom": fake_geom,
                },
            ):
                res = runner.run_reexport(runner.ERGONOMIC_REEXPORT_SPECS, skip_qa=True)

            self.assertTrue(res["ok"])
            self.assertEqual(res["exported_count"], 8)
            self.assertEqual(len(factory_resets), 4, "Should reset scene once per (kit, theme) batch")
            self.assertEqual(set(built_parts), set(EXPECTED_8_ERGONOMIC_IDS))
            for pid in EXPECTED_8_ERGONOMIC_IDS:
                self.assertEqual(exported_scales[pid], (1.0, 1.0, 1.0))
                spec = runner.ERGONOMIC_SPECS_BY_ID[pid]
                self.assertTrue((tmp_root / spec.rel_glb).is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
