#!/usr/bin/env python3
"""Offline Unit, Contract, Zero-Glass, Smart-Object Ergonomics, UE 5.8 MI &
Footprint-Preservation Tests for Wave 6I — Final 4 MicroKit Packs
(`micro_kit_transit_systems`, `micro_kit_vertical_and_maritime`,
`micro_kit_variants`, `micro_kit_variants_wave2` — 88 newly upgraded parts ->
112/112 = 100% AAA Tier-3 across these 4 packs, completing 100% Tier-3 coverage
across ALL 11 MicroKit packs in SpaceGame!).

Runs 100% locally in pure Python without local Blender (`bpy`) or AWS calls.
"""

from __future__ import annotations

import ast
import importlib
import io
import json
import py_compile
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_DIR = REPO_ROOT / "Tools" / "blender"
LOC_KIT_DIR = BLENDER_DIR / "loc_kit"
UNREAL_DIR = REPO_ROOT / "Tools" / "unreal"
TESTS_DIR = REPO_ROOT / "Tools" / "tests"
for p in (str(BLENDER_DIR), str(LOC_KIT_DIR), str(UNREAL_DIR), str(TESTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import export_wave6i_final_microkits as exp6i  # noqa: E402
import import_modular_kits as imk  # noqa: E402
import test_wave4b_tier3 as t4b  # noqa: E402
import tier3_detail_lib as t3  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402

KIT_FILES: dict[str, Path] = {
    "micro_kit_transit_systems": LOC_KIT_DIR / "micro_kit_transit_systems.py",
    "micro_kit_vertical_and_maritime": LOC_KIT_DIR / "micro_kit_vertical_and_maritime.py",
    "micro_kit_variants": LOC_KIT_DIR / "micro_kit_variants.py",
    "micro_kit_variants_w2": LOC_KIT_DIR / "micro_kit_variants_wave2.py",
}

ALL_WAVE6I_FILES: tuple[Path, ...] = (
    *KIT_FILES.values(),
    BLENDER_DIR / "export_wave6i_final_microkits.py",
    Path(__file__).resolve(),
)

WAVE6I_FORBIDDEN_GLASS_SLOTS: frozenset[str] = frozenset({
    "mk_glass",
    "mktr_canopy_glass",
    "mktr_psd_clear_glass",
    "mkvm_panoramic_glass",
    "mkvm_smoked_glass",
    "mkv_luxury_glass",
})


def _is_forbidden_slot(slot_name: str) -> bool:
    low = slot_name.lower()
    if low in WAVE6I_FORBIDDEN_GLASS_SLOTS:
        return True
    mi_path = imk.resolve_material_instance_path(slot_name, default_mi=imk.UNMAPPED_SENTINEL)
    if mi_path != imk.UNMAPPED_SENTINEL:
        mi_name = mi_path.rsplit("/", 1)[-1].split(".", 1)[0]
        if mi_name in qa.FORBIDDEN_TRANSLUCENT_MI_NAMES:
            return True
    return False


def _execute_builder_offline(
    kit_dir: str,
    part_id: str,
    mods: dict[str, Any],
) -> dict[str, Any]:
    """Runs the real kit builder on the pure-Python FakeBMesh harness and captures exact stats."""
    t3_calls: list[str] = []
    t3_mod = sys.modules.get("loc_kit.tier3_detail_lib", t3)
    orig_fns: dict[str, Any] = {}
    for attr in dir(t3_mod):
        if attr.startswith("add_"):
            fn = getattr(t3_mod, attr)
            if callable(fn):
                orig_fns[attr] = fn

                def _wrap(f, name):
                    def _wrapped(*args, **kwargs):
                        t3_calls.append(name)
                        return f(*args, **kwargs)
                    return _wrapped

                setattr(t3_mod, attr, _wrap(fn, attr))

    try:
        if kit_dir == "micro_kit_transit_systems":
            mktr = mods["micro_kit_transit_systems"]
            b = mktr.TransitMicroBuilder(part_id)
            slot_list = mktr.TRANSIT_SLOTS
            fn = mktr.TRANSIT_BY_ID[part_id]["builder"]
        elif kit_dir == "micro_kit_vertical_and_maritime":
            mkvm = mods["micro_kit_vertical_and_maritime"]
            b = mkvm.VertMaritimeMicroBuilder(part_id)
            slot_list = mkvm.MKVM_SLOTS
            fn = mkvm.VERT_MARITIME_BY_ID[part_id]["builder"]
        elif kit_dir == "micro_kit_variants":
            mkv = mods["micro_kit_variants"]
            b = mkv.VariantBuilder(part_id)
            slot_list = mkv.VARIANT_SLOTS
            fn = mkv.VARIANT_BY_ID[part_id]["builder"]
        elif kit_dir == "micro_kit_variants_w2":
            mkvw2 = mods["micro_kit_variants_w2"]
            b = mkvw2.VariantBuilderW2(part_id)
            slot_list = mkvw2.VARIANT_SLOTS
            fn = mkvw2.VARIANT_W2_BY_ID[part_id]["builder"]
        else:
            raise ValueError(f"Unknown kit_dir: {kit_dir}")

        fn(b)
    finally:
        for attr, fn in orig_fns.items():
            setattr(t3_mod, attr, fn)

    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    used_slot_indices: set[int] = set()
    raw_tris = 0

    for bm in b.buckets.values():
        for v in bm.verts:
            xs.append(v.co.x)
            ys.append(v.co.y)
            zs.append(v.co.z)
        for f in bm.faces:
            used_slot_indices.add(f.material_index)
            nverts = len(f.verts)
            if nverts >= 3:
                raw_tris += nverts - 2

    used_slots: set[str] = {slot_list[i] for i in used_slot_indices if 0 <= i < len(slot_list)}
    for pts, mat, _uv in getattr(b, "atlas_quads", []):
        used_slots.add(mat)
        raw_tris += 2
        for px, py, pz in pts:
            xs.append(float(px))
            ys.append(float(py))
            zs.append(float(pz))

    if not xs:
        raise AssertionError(f"{kit_dir}/{part_id} emitted ZERO vertices!")

    bmin = [min(xs), min(ys), min(zs)]
    bmax = [max(xs), max(ys), max(zs)]
    size_m = [round(bmax[i] - bmin[i], 4) for i in range(3)]
    glass_hits = sorted(s for s in used_slots if _is_forbidden_slot(s))
    unmapped_slots = sorted(
        s for s in used_slots
        if imk.resolve_material_instance_path(s, default_mi=imk.UNMAPPED_SENTINEL) == imk.UNMAPPED_SENTINEL
    )

    return {
        "kit": kit_dir,
        "part_id": part_id,
        "xform_stack_depth": len(getattr(b, "_xform_stack", [])),
        "t3_call_count": len(t3_calls),
        "t3_calls": t3_calls,
        "raw_tris": raw_tris,
        "bounds_min": [round(v, 4) for v in bmin],
        "bounds_max": [round(v, 4) for v in bmax],
        "size_m": size_m,
        "used_slots": sorted(used_slots),
        "glass_violations": glass_hits,
        "unmapped_slots": unmapped_slots,
    }


class TestWave6IFinalMicroKitsTier3(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        t4b._install_offline_blender_stubs()
        cls.mods: dict[str, Any] = {}
        for mod_name, py_name in (
            ("micro_kit", "loc_kit.micro_kit"),
            ("micro_kit_transit_systems", "loc_kit.micro_kit_transit_systems"),
            ("micro_kit_vertical_and_maritime", "loc_kit.micro_kit_vertical_and_maritime"),
            ("micro_kit_variants", "loc_kit.micro_kit_variants"),
            ("micro_kit_variants_w2", "loc_kit.micro_kit_variants_wave2"),
        ):
            if py_name in sys.modules:
                cls.mods[mod_name] = importlib.reload(sys.modules[py_name])
            else:
                cls.mods[mod_name] = importlib.import_module(py_name)

        cls.baselines = exp6i.load_baseline_footprints(REPO_ROOT)
        cls.exec_results: dict[str, dict[str, Any]] = {}
        for kit_dir, part_id, _pivot in exp6i.WAVE6I_MANIFEST:
            cls.exec_results[part_id] = _execute_builder_offline(kit_dir, part_id, cls.mods)

    def test_01_py_compile_all_wave6i_files(self) -> None:
        for path in ALL_WAVE6I_FILES:
            self.assertTrue(path.exists(), f"Missing Wave 6I file: {path}")
            py_compile.compile(str(path), doraise=True)

    def test_02_manifest_exact_partition_112_of_112(self) -> None:
        self.assertEqual(len(exp6i.WAVE6I_MANIFEST), 88)
        self.assertEqual(len(set(exp6i.WAVE6I_PART_IDS)), 88)
        self.assertEqual(len(exp6i.WAVE4A_EXISTING_PART_IDS), 12)
        self.assertEqual(len(exp6i.WAVE4B_EXISTING_PART_IDS), 12)

        w6i_set = set(exp6i.WAVE6I_PART_IDS)
        w4_set = set(exp6i.WAVE4A_EXISTING_PART_IDS) | set(exp6i.WAVE4B_EXISTING_PART_IDS)
        self.assertEqual(w6i_set & w4_set, set(), "Wave 6I must NOT overlap untouched Wave 4A/4B parts")

        # Exact catalog parity for all 4 packs (24 + 24 + 32 + 32 = 112)
        expected_by_kit = {
            "micro_kit_transit_systems": set(self.mods["micro_kit_transit_systems"].TRANSIT_BY_ID.keys()),
            "micro_kit_vertical_and_maritime": set(self.mods["micro_kit_vertical_and_maritime"].VERT_MARITIME_BY_ID.keys()),
            "micro_kit_variants": set(self.mods["micro_kit_variants"].VARIANT_BY_ID.keys()),
            "micro_kit_variants_w2": set(self.mods["micro_kit_variants_w2"].VARIANT_W2_BY_ID.keys()),
        }
        all_catalog_ids = set().union(*expected_by_kit.values())
        self.assertEqual(len(all_catalog_ids), 112)
        self.assertEqual(w6i_set | w4_set, all_catalog_ids)

        kit_counts = {}
        for kit_dir, part_id, _pivot in exp6i.WAVE6I_MANIFEST:
            self.assertIn(part_id, expected_by_kit[kit_dir])
            kit_counts[kit_dir] = kit_counts.get(kit_dir, 0) + 1
        self.assertEqual(
            kit_counts,
            {
                "micro_kit_transit_systems": 18,
                "micro_kit_vertical_and_maritime": 18,
                "micro_kit_variants": 26,
                "micro_kit_variants_w2": 26,
            },
        )

    def test_03_ast_tier3_calls_and_zero_forbidden_glass_literals(self) -> None:
        # Build lookup from (kit_dir, part_id) -> builder function name
        fn_map: dict[tuple[str, str], str] = {}
        for pid, spec in self.mods["micro_kit_transit_systems"].TRANSIT_BY_ID.items():
            fn_map[("micro_kit_transit_systems", pid)] = spec["builder"].__name__
        for pid, spec in self.mods["micro_kit_vertical_and_maritime"].VERT_MARITIME_BY_ID.items():
            fn_map[("micro_kit_vertical_and_maritime", pid)] = spec["builder"].__name__
        for pid, spec in self.mods["micro_kit_variants"].VARIANT_BY_ID.items():
            fn_map[("micro_kit_variants", pid)] = spec["builder"].__name__
        for pid, spec in self.mods["micro_kit_variants_w2"].VARIANT_W2_BY_ID.items():
            fn_map[("micro_kit_variants_w2", pid)] = spec["builder"].__name__

        ast_funcs: dict[str, dict[str, ast.FunctionDef]] = {}
        for kit_dir, fpath in KIT_FILES.items():
            tree = ast.parse(fpath.read_text(encoding="utf-8"))
            ast_funcs[kit_dir] = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}

        for kit_dir, part_id, _pivot in exp6i.WAVE6I_MANIFEST:
            fname = fn_map[(kit_dir, part_id)]
            fnode = ast_funcs[kit_dir][fname]
            t3_add_calls = []
            glass_literals = []
            for node in ast.walk(fnode):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr.startswith("add_")
                ):
                    t3_add_calls.append(node.func.attr)
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    if node.value in WAVE6I_FORBIDDEN_GLASS_SLOTS:
                        glass_literals.append(node.value)
            self.assertGreaterEqual(
                len(t3_add_calls),
                4,
                f"{kit_dir}:{fname} ({part_id}) only has {len(t3_add_calls)} AST t3.add_* calls",
            )
            self.assertEqual(
                glass_literals,
                [],
                f"{kit_dir}:{fname} ({part_id}) contains forbidden glass literal(s): {glass_literals}",
            )

    def test_04_offline_execution_zero_glass_and_valid_ue58_materials(self) -> None:
        for kit_dir, part_id, _pivot in exp6i.WAVE6I_MANIFEST:
            res = self.exec_results[part_id]
            self.assertEqual(
                res["xform_stack_depth"],
                1,
                f"{part_id} left unbalanced xform stack depth={res['xform_stack_depth']} (expected 1 = identity)",
            )
            self.assertGreaterEqual(
                res["t3_call_count"],
                5,
                f"{part_id} executed only {res['t3_call_count']} runtime t3.add_* calls (need >=5)",
            )
            self.assertEqual(
                res["glass_violations"],
                [],
                f"{part_id} emitted forbidden translucent glass slot(s): {res['glass_violations']}",
            )
            self.assertEqual(
                res["unmapped_slots"],
                [],
                f"{part_id} emitted unmapped UE 5.8 MI slot(s): {res['unmapped_slots']}",
            )
            self.assertGreaterEqual(
                len(res["used_slots"]),
                3,
                f"{part_id} emitted fewer than 3 distinct materials: {res['used_slots']}",
            )

    def test_05_smart_object_and_footprint_bounds_parity(self) -> None:
        # Strict <= 3.0% check on ALL 88 Wave 6I parts vs baseline manifest & Smart-Object registry
        failures: list[str] = []
        for kit_dir, part_id, _pivot in exp6i.WAVE6I_MANIFEST:
            res = self.exec_results[part_id]
            drift = exp6i.check_footprint_drift(part_id, res["size_m"], self.baselines, max_drift_pct=3.0)
            self.assertTrue(drift["checked"], f"Missing baseline footprint for {part_id}")
            if not drift["passed"]:
                failures.append(
                    f"{kit_dir}/{part_id}: drift={drift['max_drift_pct']:.2f}% "
                    f"(axis={drift['axis_drift_pct']}) actual={res['size_m']} base={drift['baseline_size_m']} "
                    f"bmin={res['bounds_min']} bmax={res['bounds_max']}"
                )
        self.assertEqual(failures, [], "Footprint drift > 3.0% detected:\n  " + "\n  ".join(failures))

        # Extra strict Smart-Object z_min + size check on Wave 6I registered transit vehicles
        for so_id in exp6i.WAVE6I_SMART_OBJECT_IDS:
            base = self.baselines[so_id]
            res = self.exec_results[so_id]
            so_min = base["smart_object_min"]
            self.assertAlmostEqual(
                res["bounds_min"][2],
                so_min[2],
                delta=0.05,
                msg=f"Smart-Object {so_id} z_min drifted: actual={res['bounds_min'][2]} vs {so_min[2]}",
            )

    def test_06_exporter_cli_parse_args_and_dry_run(self) -> None:
        # Simulate Blender `--` arg stripping
        parsed_blender = exp6i._parse_args(["blender", "-b", "-P", "export.py", "--", "--dry-run", "--kit", "micro_kit_variants"])
        self.assertTrue(parsed_blender.dry_run)
        self.assertEqual(parsed_blender.kit, ["micro_kit_variants"])

        # Simulate bpy present with NO `--` separator (must NOT fail on Blender flags!)
        orig_probe = exp6i._bpy_probe
        try:
            exp6i._bpy_probe = object()
            parsed_no_sep = exp6i._parse_args(["blender", "-b", "--factory-startup", "-P", "export.py"])
            self.assertFalse(parsed_no_sep.dry_run)
            self.assertIsNone(parsed_no_sep.kit)
        finally:
            exp6i._bpy_probe = orig_probe

        # Full --dry-run execution
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = exp6i.main(["export_wave6i_final_microkits.py", "--dry-run"])
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["total_planned"], 88)
        self.assertEqual(payload["wave4a_untouched"], 12)
        self.assertEqual(payload["wave4b_untouched"], 12)
        self.assertEqual(
            payload["kits"],
            {
                "micro_kit_transit_systems": 18,
                "micro_kit_vertical_and_maritime": 18,
                "micro_kit_variants": 26,
                "micro_kit_variants_w2": 26,
            },
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
