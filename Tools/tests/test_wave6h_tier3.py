#!/usr/bin/env python3
"""Offline Unit, Contract, Zero-Glass, Smart-Object Ergonomics, UE 5.8 MI &
Footprint-Preservation Tests for Wave 6H — All Remaining Props across 4 MicroKit Packs
(`micro_kit_urban_streetscape`, `micro_kit_high_society`, `micro_kit_underworld_grunge`,
`micro_kit_hangar_armory` — 75 newly upgraded parts + 21 Wave 1B-1/4A flagships = 96/96
at 100% AAA Tier-3 Nanite quality!).

Runs 100% locally in pure Python without local Blender (`bpy`) or AWS calls.
"""

from __future__ import annotations

import ast
import importlib
import io
import json
import math
import py_compile
import sys
import types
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

import export_wave6h_microkits_street_underworld_hangar as exp6h  # noqa: E402
import import_modular_kits as imk  # noqa: E402
import test_wave5a_tier3 as t5a  # noqa: E402
import test_wave6g_tier3 as t6g  # noqa: E402
import tier3_detail_lib as t3  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402

KIT_FILES: dict[str, Path] = {
    "micro_kit_urban_streetscape": LOC_KIT_DIR / "micro_kit_urban_streetscape.py",
    "micro_kit_high_society": LOC_KIT_DIR / "micro_kit_high_society.py",
    "micro_kit_underworld_grunge": LOC_KIT_DIR / "micro_kit_underworld_grunge.py",
    "micro_kit_hangar_armory": LOC_KIT_DIR / "micro_kit_hangar_armory.py",
}

ALL_WAVE6H_FILES: tuple[Path, ...] = (
    *KIT_FILES.values(),
    BLENDER_DIR / "export_wave6h_microkits_street_underworld_hangar.py",
    Path(__file__).resolve(),
)

# Every raw slot that resolves to a forbidden translucent glass/water UE MI across the 4 kits
WAVE6H_FORBIDDEN_SLOTS: frozenset[str] = frozenset(
    {
        "mk_glass",
        "mkst_clear_glass",
        "mkst_smoked_glass",
        "mkst_solar_pv_glass",
        "mkst_water_stream",
        "mkhs_clear_glass",
        "mkhs_smoked_glass",
        "mkhs_fountain_water",
        "mku_dirty_glass",
        "mkh_eva_visor_gold",
    }
    | set(t5a.FORBIDDEN_GLASS_SLOTS)
)


def _is_forbidden_wave6h_slot(slot_name: str) -> bool:
    low = slot_name.lower()
    if low in WAVE6H_FORBIDDEN_SLOTS:
        return True
    if t5a._is_forbidden_slot(slot_name):
        return True
    mi_path = imk.resolve_material_instance_path(slot_name, default_mi=imk.UNMAPPED_SENTINEL)
    if mi_path != imk.UNMAPPED_SENTINEL:
        mi_name = mi_path.rsplit("/", 1)[-1].split(".", 1)[0]
        if mi_name in qa.FORBIDDEN_TRANSLUCENT_MI_NAMES:
            return True
    return False


class _OfflineBMeshShim:
    """Minimal bmesh recorder so builders writing direct faces via b._bm() + b._tag()
    (e.g. wavy banner cloth) record exact bounds and material slots offline."""

    class _Vert:
        def __init__(self, co):
            self.co = co

    class _Verts:
        def __init__(self, owner: "_OfflineBMeshShim"):
            self._owner = owner

        def new(self, co):
            v = _OfflineBMeshShim._Vert(co)
            self._owner.verts_list.append(v)
            return v

    class _Face:
        def __init__(self, verts):
            self.verts = verts
            self.material_index = 0

    class _Faces:
        def __init__(self, owner: "_OfflineBMeshShim"):
            self._owner = owner

        def new(self, vs):
            f = _OfflineBMeshShim._Face(vs)
            self._owner.faces_list.append(f)
            return f

    def __init__(self, bucket: str):
        self.bucket = bucket
        self.verts_list: list[Any] = []
        self.faces_list: list[Any] = []
        self.verts = self._Verts(self)
        self.faces = self._Faces(self)


class Wave6HSpatialBuilder(t6g.Wave6GSpatialBuilder):
    """Faithful pure-Python spatial & material recorder for Streetscape, High Society,
    Underworld Grunge & Hangar Armory MicroBuilders."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bm_shims: dict[str, _OfflineBMeshShim] = {}

    def _record(self, mat: str, bucket: str, tris: int) -> None:
        eff_mat = self._remap(mat)
        self.prim_count += 1
        self.est_tris += tris
        if eff_mat not in self.valid_slots:
            self.invalid_slots.append(eff_mat)
        if bucket not in self.valid_buckets:
            self.invalid_buckets.append(bucket)
        self.materials_used.append(eff_mat)
        if _is_forbidden_wave6h_slot(eff_mat):
            self.glass_violations.append(eff_mat)

    def _xf(self, local_mat: Any) -> Any:
        return self.xform @ local_mat

    def tube(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float = 0.02,
        mat: str = "mk_gunmetal",
        segs: int = 12,
        bucket: str = "smooth",
        **kwargs,
    ) -> None:
        self._record(mat, bucket, max(4, segs) * 2)
        self._accum_segment_perp(p0, p1, radius)

    def _bm(self, bucket: str = "smooth") -> _OfflineBMeshShim:
        if bucket not in self._bm_shims:
            self._bm_shims[bucket] = _OfflineBMeshShim(bucket)
        return self._bm_shims[bucket]

    def _tag(self, faces: list[Any], mat: str) -> None:
        self._record(mat, "smooth", max(2, len(faces) * 2))
        for f in faces:
            for v in getattr(f, "verts", ()):
                co = v.co
                pt = (co.x, co.y, co.z) if hasattr(co, "x") else tuple(co)
                # Direct b._bm() callers pre-multiply by b.xform already; clamp into global bounds directly
                for i in range(3):
                    if pt[i] < self.bmin[i]:
                        self.bmin[i] = float(pt[i])
                    if pt[i] > self.bmax[i]:
                        self.bmax[i] = float(pt[i])


def _bind_real_kit_helpers(rec: Wave6HSpatialBuilder, builder_cls: type, method_names: tuple[str, ...]) -> None:
    """Binds a kit builder class's real Python helper methods onto `rec` so helper geometry
    and material calls execute faithfully offline without bpy."""
    for name in method_names:
        fn = getattr(builder_cls, name, None)
        if fn is not None:
            setattr(rec, name, types.MethodType(fn, rec))


def _make_wave6h_recorder(kit_dir: str, pid: str) -> tuple[Any, Wave6HSpatialBuilder]:
    if kit_dir == "micro_kit_urban_streetscape":
        mod = importlib.import_module("loc_kit.micro_kit_urban_streetscape")
        rec = Wave6HSpatialBuilder(
            pid,
            valid_slots=set(mod.STREETSCAPE_SLOTS),
            valid_buckets=set(mod.STREETSCAPE_BUCKETS.keys()),
            tier3_palette=mod._MKST_T3_PALETTE,
            fallback_slot="mk_armor_hull",
        )
        _bind_real_kit_helpers(
            rec,
            mod.StreetscapeMicroBuilder,
            ("ornamental_shrub_clump", "bistro_chair", "curved_canopy_slab"),
        )
        return mod, rec

    if kit_dir == "micro_kit_high_society":
        mod = importlib.import_module("loc_kit.micro_kit_high_society")
        rec = Wave6HSpatialBuilder(
            pid,
            valid_slots=set(mod.HIGH_SOCIETY_SLOTS),
            valid_buckets=set(mod.HIGH_SOCIETY_BUCKETS.keys()),
            tier3_palette=mod._MKHS_T3_PALETTE,
            fallback_slot="mk_armor_hull",
        )
        _bind_real_kit_helpers(
            rec,
            mod.HighSocietyMicroBuilder,
            ("fluted_cylinder", "champagne_flute", "crystal_decanter", "luxury_chair"),
        )
        return mod, rec

    if kit_dir == "micro_kit_underworld_grunge":
        mod = importlib.import_module("loc_kit.micro_kit_underworld_grunge")
        rec = Wave6HSpatialBuilder(
            pid,
            valid_slots=set(mod.UNDERWORLD_SLOTS),
            valid_buckets=set(mod.UNDERWORLD_BUCKETS.keys()),
            tier3_palette=mod._MKU_T3_PALETTE,
            fallback_slot="mk_armor_hull",
        )
        _bind_real_kit_helpers(
            rec,
            mod.UnderworldMicroBuilder,
            ("corrugated_sheet", "chain_span", "oil_drum", "milk_crate", "industrial_fan_shroud", "bottle"),
        )
        return mod, rec

    if kit_dir == "micro_kit_hangar_armory":
        mod = importlib.import_module("loc_kit.micro_kit_hangar_armory")
        rec = Wave6HSpatialBuilder(
            pid,
            valid_slots=set(mod.HANGAR_SLOTS),
            valid_buckets=set(mod.HANGAR_BUCKETS.keys()),
            tier3_palette=mod._MKH_T3_PALETTE,
            fallback_slot="mk_armor_hull",
        )
        _bind_real_kit_helpers(
            rec,
            mod.HangarArmoryBuilder,
            (
                "industrial_wheel",
                "caster_wheel",
                "hydraulic_piston",
                "hazard_stripe_bar",
                "screw_thread",
                "curved_pipe_bend",
                "scifi_pulse_rifle",
            ),
        )
        return mod, rec

    raise ValueError(f"Unknown Wave 6H kit_dir: {kit_dir}")


class TestWave6HTier3(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        t5a._install_offline_blender_stubs()
        mu = sys.modules["mathutils"]
        for vec_cls in (t3.Vector, mu.Vector):
            if not hasattr(vec_cls, "lerp"):
                def _lerp(self, other, factor):
                    return mu.Vector((
                        self.x + (other.x - self.x) * factor,
                        self.y + (other.y - self.y) * factor,
                        self.z + (other.z - self.z) * factor,
                    ))
                vec_cls.lerp = _lerp
            if not hasattr(vec_cls, "to_track_quat"):
                class _QuatStub:
                    def to_euler(self):
                        return (0.0, 0.0, 0.0)
                    def to_matrix(self):
                        return mu.Matrix.Identity(3)
                vec_cls.to_track_quat = lambda self, track="-Z", up="Y": _QuatStub()
        cls.baselines = exp6h.load_baseline_footprints(REPO_ROOT)

    def test_01_py_compile_all_wave6h_files(self) -> None:
        for fpath in ALL_WAVE6H_FILES:
            self.assertTrue(fpath.exists(), f"Missing Wave 6H file: {fpath}")
            py_compile.compile(str(fpath), doraise=True)

    def test_02_manifest_exact_75_parts_and_96_of_96_complete_partition(self) -> None:
        rows = exp6h.WAVE6H_MANIFEST
        self.assertEqual(len(rows), 75, f"Expected exact 75 Wave 6H parts, got {len(rows)}")
        pids = [r[1] for r in rows]
        self.assertEqual(len(pids), len(set(pids)), "Duplicate part_id in WAVE6H_MANIFEST")

        expected_counts = {
            "micro_kit_urban_streetscape": 17,
            "micro_kit_high_society": 20,
            "micro_kit_underworld_grunge": 20,
            "micro_kit_hangar_armory": 18,
        }
        actual_counts: dict[str, int] = {}
        for kit_dir, _, _ in rows:
            actual_counts[kit_dir] = actual_counts.get(kit_dir, 0) + 1
        self.assertEqual(actual_counts, expected_counts)

        # Zero overlap with Wave 1B-1 / Wave 4A untouched flagship props
        set_6h = set(pids)
        set_prev = set(exp6h.WAVE1B1_WAVE4A_EXISTING_PART_IDS)
        self.assertEqual(len(set_prev), 21)
        self.assertEqual(set_6h & set_prev, set(), "Wave 6H must not overlap Wave 1B-1/4A props!")

        # Exact 96/96 partition across all 4 catalogs (75 Wave 6H + 21 Wave 1B-1/4A)
        catalog_ids: set[str] = set()
        for mod_name, cat_attr in (
            ("micro_kit_urban_streetscape", "STREETSCAPE_CATALOG"),
            ("micro_kit_high_society", "HIGH_SOCIETY_CATALOG"),
            ("micro_kit_underworld_grunge", "UNDERWORLD_CATALOG"),
            ("micro_kit_hangar_armory", "MICRO_KIT_HANGAR_ARMORY_CATALOG"),
        ):
            m = importlib.import_module(f"loc_kit.{mod_name}")
            for spec in getattr(m, cat_attr):
                catalog_ids.add(spec["id"])
        self.assertEqual(len(catalog_ids), 96)
        self.assertEqual(set_6h | set_prev, catalog_ids)

    def test_03_ast_100pct_tier3_and_zero_glass_in_75_wave6h_builders(self) -> None:
        by_kit: dict[str, list[str]] = {}
        for kit_dir, pid, _ in exp6h.WAVE6H_MANIFEST:
            by_kit.setdefault(kit_dir, []).append(pid)

        for kit_dir, kit_path in KIT_FILES.items():
            src = kit_path.read_text(encoding="utf-8")
            tree = ast.parse(src, filename=str(kit_path))
            fn_map = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
            self.assertIn("tier3_detail_lib", src, f"{kit_dir} must import tier3_detail_lib")

            # Verify ALL 75 Wave 6H builders use t3.* and have ZERO forbidden translucent glass/water/visor literals
            for pid in by_kit[kit_dir]:
                fn_name = f"build_{pid}"
                self.assertIn(fn_name, fn_map, f"Missing builder {fn_name} in {kit_dir}")
                seg = ast.get_source_segment(src, fn_map[fn_name]) or ""
                self.assertIn("t3.", seg, f"Wave 6H builder {fn_name} must call tier3_detail_lib (t3.*)")
                for node in ast.walk(fn_map[fn_name]):
                    if isinstance(node, ast.Constant) and isinstance(node.value, str):
                        self.assertNotIn(
                            node.value.lower(),
                            WAVE6H_FORBIDDEN_SLOTS,
                            f"Forbidden translucent slot literal '{node.value}' in {fn_name}",
                        )

            # Verify ALL Wave 1B-1 & Wave 4A flagship builders in this kit still use t3.*
            for pid in exp6h.WAVE1B1_WAVE4A_EXISTING_PART_IDS:
                fn_name = f"build_{pid}"
                if fn_name in fn_map:
                    seg = ast.get_source_segment(src, fn_map[fn_name]) or ""
                    self.assertIn("t3.", seg, f"Wave 1B-1/4A flagship {fn_name} regressed (no t3.* calls!)")

    def test_04_offline_execution_zero_glass_ue_mi_and_multimat_all_75_parts(self) -> None:
        unmapped_mi: list[tuple[str, str]] = []
        glass_failures: list[tuple[str, list[str]]] = []
        low_mat_parts: list[tuple[str, int]] = []
        invalid_slot_parts: list[tuple[str, list[str]]] = []
        invalid_bucket_parts: list[tuple[str, list[str]]] = []

        for kit_dir, pid, _pivot in exp6h.WAVE6H_MANIFEST:
            mod, rec = _make_wave6h_recorder(kit_dir, pid)
            builder_fn = getattr(mod, f"build_{pid}")
            builder_fn(rec)

            self.assertGreater(rec.prim_count, 0, f"{pid} emitted zero primitives")
            if rec.invalid_slots:
                invalid_slot_parts.append((pid, sorted(set(rec.invalid_slots))))
            if rec.invalid_buckets:
                invalid_bucket_parts.append((pid, sorted(set(rec.invalid_buckets))))
            if rec.glass_violations:
                glass_failures.append((pid, sorted(set(rec.glass_violations))))

            distinct_mats = sorted(set(rec.materials_used))
            if len(distinct_mats) < 3:
                low_mat_parts.append((pid, len(distinct_mats)))

            for slot in distinct_mats:
                mi_path = imk.resolve_material_instance_path(slot, default_mi=imk.UNMAPPED_SENTINEL)
                if mi_path == imk.UNMAPPED_SENTINEL:
                    unmapped_mi.append((pid, slot))
                else:
                    mi_name = mi_path.rsplit("/", 1)[-1].split(".", 1)[0]
                    self.assertNotIn(
                        mi_name,
                        qa.FORBIDDEN_TRANSLUCENT_MI_NAMES,
                        f"{pid} slot '{slot}' resolved to forbidden translucent MI '{mi_name}'",
                    )

        self.assertEqual(invalid_slot_parts, [], f"Invalid material slots: {invalid_slot_parts}")
        self.assertEqual(invalid_bucket_parts, [], f"Invalid bevel buckets: {invalid_bucket_parts}")
        self.assertEqual(glass_failures, [], f"Translucent glass/water/visor violations: {glass_failures}")
        self.assertEqual(unmapped_mi, [], f"Unmapped UE 5.8 MI slots: {unmapped_mi}")
        self.assertEqual(low_mat_parts, [], f"Parts with <3 distinct materials: {low_mat_parts}")

    def test_05_smart_object_ergonomic_bbox_parity_le_3pct_all_9_props(self) -> None:
        """Strictly verifies <= 3% Smart-Object bounding-box parity & z_min=0.0 on all 9 Wave 6H Smart Objects."""
        checked = 0
        for kit_dir, pid, _pivot in exp6h.WAVE6H_MANIFEST:
            if pid not in exp6h.WAVE6H_SMART_OBJECT_IDS:
                continue
            checked += 1
            mod, rec = _make_wave6h_recorder(kit_dir, pid)
            getattr(mod, f"build_{pid}")(rec)
            size_m = [rec.bmax[i] - rec.bmin[i] for i in range(3)]
            drift = exp6h.check_footprint_drift(pid, size_m, self.baselines, max_drift_pct=3.0)
            self.assertTrue(drift["is_smart_object"], f"{pid} missing Smart-Object bounds in registry")
            self.assertTrue(
                drift["passed"],
                f"Smart-Object {pid} exceeded 3% bbox drift: {drift}",
            )
            self.assertAlmostEqual(
                rec.bmin[2],
                0.0,
                delta=0.025,
                msg=f"Smart-Object {pid} drifted off z_min=0.0: bmin_z={rec.bmin[2]:.4f}",
            )
        self.assertEqual(checked, 9)

    def test_06_offline_footprint_and_ground_contact_audit_all_75_parts(self) -> None:
        """Checks offline simulated AABB bounds for all 75 Wave 6H parts against canonical baselines."""
        outliers: list[dict[str, Any]] = []
        z_floor_breaks: list[tuple[str, float, float]] = []

        for kit_dir, pid, pivot in exp6h.WAVE6H_MANIFEST:
            mod, rec = _make_wave6h_recorder(kit_dir, pid)
            getattr(mod, f"build_{pid}")(rec)
            size_m = [round(rec.bmax[i] - rec.bmin[i], 4) for i in range(3)]
            base = self.baselines.get(pid)
            self.assertIsNotNone(base, f"Missing baseline manifest entry for {pid}")

            tol_pct = 3.0 if pid in exp6h.WAVE6H_SMART_OBJECT_IDS else 12.0
            drift = exp6h.check_footprint_drift(pid, size_m, self.baselines, max_drift_pct=tol_pct)
            if not drift["passed"]:
                outliers.append({"part_id": pid, "pivot": pivot, **drift})

            base_zmin = base["bounds_min"][2]
            if pivot == "base_center" and abs(base_zmin) <= 0.015:
                if abs(rec.bmin[2] - base_zmin) > 0.045:
                    z_floor_breaks.append((pid, round(base_zmin, 4), round(rec.bmin[2], 4)))

        self.assertEqual(z_floor_breaks, [], f"Ground-contact z_min regressions: {z_floor_breaks}")
        self.assertEqual(outliers, [], f"Footprint drift outliers: {json.dumps(outliers, indent=2)}")

    def test_07_exporter_cli_dry_run_kit_filter_and_dashdash_safety(self) -> None:
        # 1. Full dry-run
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = exp6h.main(["export_wave6h_microkits_street_underworld_hangar.py", "--dry-run"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertTrue(data["ok"])
        self.assertTrue(data["dry_run"])
        self.assertEqual(data["total_planned"], 75)
        self.assertEqual(
            data["kits"],
            {
                "micro_kit_urban_streetscape": 17,
                "micro_kit_high_society": 20,
                "micro_kit_underworld_grunge": 20,
                "micro_kit_hangar_armory": 18,
            },
        )
        self.assertEqual(data["wave1b1_wave4a_untouched"], 21)
        self.assertEqual(len(data["smart_objects_in_wave6h"]), 9)

        # 2. --kit filter
        buf_kit = io.StringIO()
        with redirect_stdout(buf_kit):
            rc_kit = exp6h.main(
                [
                    "export_wave6h_microkits_street_underworld_hangar.py",
                    "--dry-run",
                    "--kit",
                    "micro_kit_underworld_grunge",
                    "micro_kit_hangar_armory",
                ]
            )
        self.assertEqual(rc_kit, 0)
        d_kit = json.loads(buf_kit.getvalue())
        self.assertEqual(d_kit["total_planned"], 38)
        self.assertEqual(
            d_kit["kits"],
            {"micro_kit_underworld_grunge": 20, "micro_kit_hangar_armory": 18},
        )

        # 3. --parts filter
        buf_part = io.StringIO()
        with redirect_stdout(buf_part):
            rc_part = exp6h.main(
                [
                    "export_wave6h_microkits_street_underworld_hangar.py",
                    "--dry-run",
                    "--parts",
                    "mkst_public_comm_booth_pod_3m",
                    "mkhs_upscale_cocktail_bar_4m",
                    "mku_noodle_bar_counter_4m",
                    "mkh_rifle_weapon_rack_4m",
                ]
            )
        self.assertEqual(rc_part, 0)
        d_part = json.loads(buf_part.getvalue())
        self.assertEqual(d_part["total_planned"], 4)

        # 4. Blender `--`-safe _parse_args check (both with and without simulated bpy)
        ns_dash = exp6h._parse_args(
            [
                "blender",
                "-b",
                "--python",
                "script.py",
                "--",
                "--dry-run",
                "--kit",
                "micro_kit_hangar_armory",
                "--contact-sheet",
                "/tmp/wave6h.jpg",
            ]
        )
        self.assertTrue(ns_dash.dry_run)
        self.assertEqual(ns_dash.kit, ["micro_kit_hangar_armory"])
        self.assertEqual(ns_dash.contact_sheet, "/tmp/wave6h.jpg")

        orig_bpy = exp6h._bpy_probe
        try:
            exp6h._bpy_probe = object()  # simulate Blender environment without `--`
            ns_bpy = exp6h._parse_args(["blender", "-b", "--python", "script.py"])
            self.assertFalse(ns_bpy.dry_run)
            self.assertIsNone(ns_bpy.kit)
            self.assertIsNone(ns_bpy.parts)
        finally:
            exp6h._bpy_probe = orig_bpy


if __name__ == "__main__":
    unittest.main()
