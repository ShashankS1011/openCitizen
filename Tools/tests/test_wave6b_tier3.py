#!/usr/bin/env python3
"""Offline Unit, Contract, Zero-Glass, Doorway-Clearance, UE-MI & Footprint-Preservation Tests
for Wave 6B — Remaining 18 Outpost, Refinery, Cargo Hub & Starport Town Architectural Modules
(completing ALL 42/42 modules across all 4 kits to 100% AAA Tier-3!).

Runs 100% locally in pure Python without local Blender (`bpy`) or AWS calls.
"""

from __future__ import annotations

import ast
import importlib
import math
import py_compile
import sys
import unittest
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

import export_wave5a_outpost_kits as exp5a  # noqa: E402
import export_wave6b_complete_outpost_kits as exp6b  # noqa: E402
import import_modular_kits as imk  # noqa: E402
import test_wave5a_tier3 as t5a  # noqa: E402

KIT_FILES: dict[str, Path] = {
    "refinery_v3": LOC_KIT_DIR / "refinery_v3_kit.py",
    "cargo_hub_v1": LOC_KIT_DIR / "cargo_hub_v1_kit.py",
    "arden_outpost_v1": LOC_KIT_DIR / "arden_outpost_v1_kit.py",
    "starport_town_v2": LOC_KIT_DIR / "starport_town_v2_kit.py",
}

ALL_WAVE6B_FILES: tuple[Path, ...] = (
    *KIT_FILES.values(),
    BLENDER_DIR / "export_wave6b_complete_outpost_kits.py",
    Path(__file__).resolve(),
)


class SpatialRecordingArchBuilder(t5a.RecordingArchBuilder):
    """Extends Wave 5A's `RecordingArchBuilder` with conifer-tree support & per-primitive AABB
    tracking for geometric doorway/interior clearance verification."""

    def __init__(self, name: str, valid_slots: set[str], valid_buckets: set[str], glass_remap_slot: str):
        super().__init__(name, valid_slots, valid_buckets, glass_remap_slot)
        self.prim_aabbs: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]] = []
        self._capture_aabbs = False
        self._cur_bmin = [float("inf")] * 3
        self._cur_bmax = [float("-inf")] * 3

    def _begin_prim(self) -> None:
        self._cur_bmin = [float("inf")] * 3
        self._cur_bmax = [float("-inf")] * 3

    def _accum_pt(self, pt: tuple[float, float, float]) -> None:
        v = self.xform @ sys.modules["mathutils"].Vector(pt)
        for i, c in enumerate((v.x, v.y, v.z)):
            if c < self.bmin[i]:
                self.bmin[i] = c
            if c > self.bmax[i]:
                self.bmax[i] = c
            if c < self._cur_bmin[i]:
                self._cur_bmin[i] = c
            if c > self._cur_bmax[i]:
                self._cur_bmax[i] = c

    def _finish_prim(self, mat: str) -> None:
        if self._cur_bmin[0] <= self._cur_bmax[0]:
            self.prim_aabbs.append((mat, tuple(self._cur_bmin), tuple(self._cur_bmax)))  # type: ignore[arg-type]

    def box(self, center, size, mat="mk_armor_hull", bucket="plate", rot=(0, 0, 0)):
        self._begin_prim()
        super().box(center, size, mat=mat, bucket=bucket, rot=rot)
        self._finish_prim(mat)

    def chamfer_box(self, center, size, cut=0.05, mat="mk_armor_hull", bucket="plate", rot=(0, 0, 0), axis="Z"):
        self._begin_prim()
        super().chamfer_box(center, size, cut=cut, mat=mat, bucket=bucket, rot=rot, axis=axis)
        self._finish_prim(mat)

    def cylinder(self, center, radius, height, mat="mk_gunmetal", segs=20, bucket="smooth", rot=(0, 0, 0), r_top=None, cap_ends=True):
        self._begin_prim()
        super().cylinder(center, radius, height, mat=mat, segs=segs, bucket=bucket, rot=rot, r_top=r_top, cap_ends=cap_ends)
        self._finish_prim(mat)

    def sculpted_conifer_tree(self, base_pos, height=14.0, crown_radius=3.2, trunk_r=0.35, whorls=18, seed=11, dense=True):
        self._record("ard_conifer_bark", "smooth", 480)
        self._record("ard_conifer_needles_deep", "foliage", whorls * 96)
        self._record("ard_conifer_needles_tip", "foliage", whorls * 64)
        # Real conical conifer branches taper inward radially (effective bounding extent ~0.72 * crown_radius)
        eff_r = crown_radius * 0.72
        self._accum_box(
            (base_pos[0], base_pos[1], base_pos[2] + height * 0.5),
            (eff_r * 2.0, eff_r * 2.0, height),
        )


def _aabb_intersects(
    a_min: tuple[float, float, float],
    a_max: tuple[float, float, float],
    b_min: tuple[float, float, float],
    b_max: tuple[float, float, float],
) -> bool:
    return (
        a_min[0] < b_max[0] and a_max[0] > b_min[0]
        and a_min[1] < b_max[1] and a_max[1] > b_min[1]
        and a_min[2] < b_max[2] and a_max[2] > b_min[2]
    )


class TestWave6BTier3(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        t5a._install_offline_blender_stubs()
        cls.baselines = exp6b.load_baseline_footprints(REPO_ROOT)

    def test_01_py_compile_all_wave6b_files(self) -> None:
        for fpath in ALL_WAVE6B_FILES:
            self.assertTrue(fpath.exists(), f"Missing Wave 6B file: {fpath}")
            py_compile.compile(str(fpath), doraise=True)

    def test_02_manifest_exact_18_remaining_and_100pct_42_union(self) -> None:
        rows = exp6b.WAVE6B_OUTPOST_MANIFEST
        self.assertEqual(len(rows), 18, f"Expected exact 18 remaining Wave 6B modules, got {len(rows)}")
        w6b_ids = [r[1] for r in rows]
        self.assertEqual(len(w6b_ids), len(set(w6b_ids)), "Duplicate part_id in WAVE6B_OUTPOST_MANIFEST")

        # Per-kit exact counts: 6 refinery_v3, 4 cargo_hub_v1, 4 arden_outpost_v1, 4 starport_town_v2
        expected_counts = {
            "refinery_v3": 6,
            "cargo_hub_v1": 4,
            "arden_outpost_v1": 4,
            "starport_town_v2": 4,
        }
        actual_counts: dict[str, int] = {}
        for kit_dir, _, _, _ in rows:
            actual_counts[kit_dir] = actual_counts.get(kit_dir, 0) + 1
        self.assertEqual(actual_counts, expected_counts)

        # Zero overlap with Wave 5A and 100% (42/42) union across all four kit catalogs!
        w5a_set = set(exp5a.WAVE5A_PART_IDS)
        w6b_set = set(w6b_ids)
        self.assertEqual(w5a_set & w6b_set, set(), f"Overlap between Wave 5A and Wave 6B: {w5a_set & w6b_set}")
        union_42 = w5a_set | w6b_set
        self.assertEqual(len(union_42), 42, f"Expected 42/42 total modules across all 4 kits, got {len(union_42)}")

        catalog_ids: set[str] = set()
        for mod_name, cat_attr in (
            ("refinery_v3_kit", "RF3_CATALOG"),
            ("cargo_hub_v1_kit", "CG1_CATALOG"),
            ("arden_outpost_v1_kit", "ARDEN_CATALOG"),
            ("starport_town_v2_kit", "ST2_CATALOG"),
        ):
            m = importlib.import_module(f"loc_kit.{mod_name}")
            for spec in getattr(m, cat_attr):
                catalog_ids.add(spec["id"])
        self.assertEqual(union_42, catalog_ids, "Wave 5A + Wave 6B union must cover 100% of all 4 kit catalogs!")

    def test_03_ast_zero_glass_and_tier3_usage_in_all_18_builders(self) -> None:
        by_kit: dict[str, list[str]] = {}
        for kit_dir, pid, _, _ in exp6b.WAVE6B_OUTPOST_MANIFEST:
            by_kit.setdefault(kit_dir, []).append(pid)

        for kit_dir, pids in by_kit.items():
            src = KIT_FILES[kit_dir].read_text(encoding="utf-8")
            tree = ast.parse(src, filename=str(KIT_FILES[kit_dir]))
            fn_map = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
            self.assertIn("tier3_detail_lib", src, f"{kit_dir} must import tier3_detail_lib")

            for pid in pids:
                fn_name = f"build_{pid}"
                self.assertIn(fn_name, fn_map, f"Missing builder function {fn_name} in {kit_dir}")
                fn_node = fn_map[fn_name]
                # 1. Zero forbidden translucent glass / water string literals inside builder AST
                for sub in ast.walk(fn_node):
                    if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                        self.assertNotIn(
                            sub.value,
                            t5a.FORBIDDEN_GLASS_SLOTS,
                            f"{kit_dir}.{fn_name} still references forbidden translucent slot '{sub.value}'!",
                        )
                # 2. Must invoke >= 5 Tier-3 sub-assemblies (`add_*`)
                calls = [
                    n.func.attr
                    for n in ast.walk(fn_node)
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                ]
                t3_calls = [c for c in calls if c.startswith("add_")]
                self.assertGreaterEqual(
                    len(t3_calls),
                    5,
                    f"{kit_dir}.{fn_name} has only {len(t3_calls)} Tier-3 sub-assembly calls (expected >= 5)",
                )

    def test_04_offline_execute_all_18_builders_zero_glass_footprint_and_ue_mi(self) -> None:
        kit_cfg = {
            "refinery_v3": ("refinery_v3_kit", "RF3_SLOTS", "RF3_BUCKETS", "rf3_armored_viewport"),
            "cargo_hub_v1": ("cargo_hub_v1_kit", "CG1_SLOTS", "CG1_BUCKETS", "cg1_armored_viewport"),
            "arden_outpost_v1": ("arden_outpost_v1_kit", "ARD_SLOTS", "ARD_BUCKETS", "ard_armored_viewport"),
            "starport_town_v2": ("starport_town_v2_kit", "ST2_SLOTS", "ST2_BUCKETS", "st2_armored_viewport"),
        }
        for mod_name in ("cargo_hub_v1_kit", "refinery_v3_kit"):
            m = importlib.import_module(f"loc_kit.{mod_name}")
            if hasattr(m, "_carve_boxes_from_bmesh"):
                setattr(m, "_carve_boxes_from_bmesh", lambda *a, **k: None)

        all_emitted_slots: set[str] = set()

        for kit_dir, pid, _, _ in exp6b.WAVE6B_OUTPOST_MANIFEST:
            mod_name, slots_attr, buckets_attr, vp_slot = kit_cfg[kit_dir]
            mod = importlib.import_module(f"loc_kit.{mod_name}")
            valid_slots = set(getattr(mod, slots_attr))
            valid_buckets = set(getattr(mod, buckets_attr).keys())
            rec = SpatialRecordingArchBuilder(pid, valid_slots, valid_buckets, vp_slot)

            fn = getattr(mod, f"build_{pid}")
            fn(rec)

            self.assertEqual(len(rec._stack), 0, f"{pid}: unbalanced push_xform/pop_xform stack")
            self.assertEqual(rec.invalid_slots, [], f"{pid}: emitted invalid slots {rec.invalid_slots}")
            self.assertEqual(rec.invalid_buckets, [], f"{pid}: emitted invalid buckets {rec.invalid_buckets}")
            self.assertEqual(rec.glass_violations, [], f"{pid}: emitted forbidden glass slots {rec.glass_violations}")
            self.assertGreater(rec.prim_count, 40, f"{pid}: too few primitives emitted ({rec.prim_count})")

            distinct_mats = set(rec.materials_used)
            all_emitted_slots.update(distinct_mats)
            self.assertGreaterEqual(len(distinct_mats), 5, f"{pid}: expected >=5 distinct materials, got {len(distinct_mats)}")

            # Verify <= 3% footprint guard against canonical baseline manifest
            base = self.baselines.get(pid)
            self.assertIsNotNone(base, f"{pid}: missing baseline manifest entry")
            bmin_ref = base["bounds_min"]
            bmax_ref = base["bounds_max"]
            sz_ref = base["size_m"]
            for axis_i, axis_n in enumerate(("x", "y", "z")):
                tol = max(0.35, sz_ref[axis_i] * 0.03)
                over_hi = rec.bmax[axis_i] - bmax_ref[axis_i]
                over_lo = bmin_ref[axis_i] - rec.bmin[axis_i]
                self.assertLessEqual(
                    over_hi,
                    tol,
                    f"{pid} +{axis_n} protrusion {over_hi:.3f}m > 3% tol ({tol:.3f}m): "
                    f"actual_max={rec.bmax[axis_i]:.3f} vs baseline_max={bmax_ref[axis_i]:.3f}",
                )
                self.assertLessEqual(
                    over_lo,
                    tol,
                    f"{pid} -{axis_n} protrusion {over_lo:.3f}m > 3% tol ({tol:.3f}m): "
                    f"actual_min={rec.bmin[axis_i]:.3f} vs baseline_min={bmin_ref[axis_i]:.3f}",
                )

            # Every emitted material slot must resolve cleanly to a valid UE 5.8 Material Instance!
            unmapped = [s for s in sorted(distinct_mats) if not imk.resolve_material_instance_path(s)]
            self.assertEqual(unmapped, [], f"{pid}: unmapped UE 5.8 Material Instance slots: {unmapped}")

        self.assertGreater(len(all_emitted_slots), 25)

    def test_05_doorway_loading_bay_and_walkable_interior_clearances(self) -> None:
        """Geometrically verifies that NO emitted box/cylinder blocks any critical enterable
        doorway, drive-through bay, freighter loading mouth, or walkable concourse corridor."""
        kit_cfg = {
            "refinery_v3": ("refinery_v3_kit", "RF3_SLOTS", "RF3_BUCKETS", "rf3_armored_viewport"),
            "cargo_hub_v1": ("cargo_hub_v1_kit", "CG1_SLOTS", "CG1_BUCKETS", "cg1_armored_viewport"),
            "arden_outpost_v1": ("arden_outpost_v1_kit", "ARD_SLOTS", "ARD_BUCKETS", "ard_armored_viewport"),
            "starport_town_v2": ("starport_town_v2_kit", "ST2_SLOTS", "ST2_BUCKETS", "st2_armored_viewport"),
        }

        # (kit_dir, part_id, zone_label, clear_bmin, clear_bmax)
        clearance_zones: list[tuple[str, str, str, tuple[float, float, float], tuple[float, float, float]]] = [
            # Refinery v3
            ("refinery_v3", "rf3_cracker_monolith_150m", "-Y airlock entry", (-1.8, -22.2, 0.25), (+1.8, -21.75, 3.6)),
            ("refinery_v3", "rf3_ore_hopper_silo_24m", "Y drive-through ore truck lane", (-4.2, -5.0, 0.25), (+4.2, +5.0, 5.1)),
            ("refinery_v3", "rf3_smelter_hall_interior_40m", "+Y 18m freighter bay mouth", (-8.2, 18.9, 0.25), (+8.2, 21.5, 11.8)),
            ("refinery_v3", "rf3_smelter_hall_interior_40m", "West walkable hall deck", (-8.5, -14.0, 0.25), (-3.4, +14.0, 3.8)),
            ("refinery_v3", "rf3_refinery_control_bridge_20m", "Main walkable bridge floor", (-8.4, -0.9, 0.25), (+8.4, +4.4, 3.8)),
            ("refinery_v3", "rf3_refinery_control_bridge_20m", "+X airlock entry clearance", (8.6, -3.4, 0.25), (9.5, -1.4, 2.8)),
            # Cargo Hub v1
            ("cargo_hub_v1", "cg1_sorting_warehouse_interior_44m", "+Y 16m freighter bay mouth", (-7.4, 21.2, 0.25), (+7.4, 23.0, 9.8)),
            ("cargo_hub_v1", "cg1_sorting_warehouse_interior_44m", "Central freight transfer lane", (-3.8, -18.0, 0.25), (+3.8, +20.0, 4.2)),
            ("cargo_hub_v1", "cg1_sorting_warehouse_interior_44m", "-Y rear airlock approach", (-1.5, -21.4, 0.25), (+1.5, -19.5, 3.0)),
            ("cargo_hub_v1", "cg1_dispatch_control_interior_20m", "Main walkable dispatch deck", (-8.6, -1.0, 0.25), (+8.6, +4.6, 3.8)),
            ("cargo_hub_v1", "cg1_dispatch_control_interior_20m", "Rear airlock walkway on dais", (-1.4, -5.5, 0.55), (+1.4, -1.8, 3.0)),
            # Arden Outpost v1
            ("arden_outpost_v1", "ard_river_suspension_walkway_24m", "Arched cedar pedestrian deck", (-10.5, -1.4, 0.85), (+10.5, +1.4, 3.2)),
            ("arden_outpost_v1", "ard_hydro_generator_weir_20m", "West spillway catwalk span", (-7.5, -0.95, 4.95), (-3.7, +0.75, 6.8)),
            ("arden_outpost_v1", "ard_hydro_generator_weir_20m", "Center spillway catwalk span", (-1.9, -0.95, 4.95), (+1.9, +0.75, 6.8)),
            ("arden_outpost_v1", "ard_hydro_generator_weir_20m", "East spillway catwalk span", (+3.7, -0.95, 4.95), (+7.5, +0.75, 6.8)),
            # Starport Town v2
            ("starport_town_v2", "st2_control_tower_monolith_36m", "-Y security airlock threshold", (-1.3, -6.5, 0.25), (+1.3, -6.15, 2.8)),
            ("starport_town_v2", "st2_customs_trade_hall_interior_32m", "Main concourse promenade", (-6.8, +1.6, 0.25), (+6.8, +4.8, 3.6)),
            ("starport_town_v2", "st2_customs_trade_hall_interior_32m", "West mezzanine office door", (-7.4, -8.35, 4.55), (-5.6, -7.2, 6.8)),
            ("starport_town_v2", "st2_customs_trade_hall_interior_32m", "East mezzanine office door", (+3.6, -8.35, 4.55), (+5.4, -7.2, 6.8)),
        ]

        cache: dict[tuple[str, str], SpatialRecordingArchBuilder] = {}
        for kit_dir, pid, zone_label, zmin, zmax in clearance_zones:
            key = (kit_dir, pid)
            if key not in cache:
                mod_name, slots_attr, buckets_attr, vp_slot = kit_cfg[kit_dir]
                mod = importlib.import_module(f"loc_kit.{mod_name}")
                rec = SpatialRecordingArchBuilder(
                    pid, set(getattr(mod, slots_attr)), set(getattr(mod, buckets_attr).keys()), vp_slot
                )
                getattr(mod, f"build_{pid}")(rec)
                cache[key] = rec
            rec = cache[key]
            hits = [
                (mat, pmin, pmax)
                for mat, pmin, pmax in rec.prim_aabbs
                if _aabb_intersects(pmin, pmax, zmin, zmax)
            ]
            self.assertEqual(
                hits,
                [],
                f"{pid}: {zone_label} ({zmin}..{zmax}) blocked by {len(hits)} primitive(s): {hits[:3]}",
            )

    def test_06_all_four_kit_slot_tables_map_zero_unmapped_ue_mi(self) -> None:
        for mod_name, slots_attr in (
            ("refinery_v3_kit", "RF3_SLOTS"),
            ("cargo_hub_v1_kit", "CG1_SLOTS"),
            ("arden_outpost_v1_kit", "ARD_SLOTS"),
            ("starport_town_v2_kit", "ST2_SLOTS"),
        ):
            mod = importlib.import_module(f"loc_kit.{mod_name}")
            slots = getattr(mod, slots_attr)
            unmapped = [s for s in slots if not imk.resolve_material_instance_path(s)]
            self.assertEqual(unmapped, [], f"{mod_name} has unmapped UE MI slots: {unmapped}")

    def test_07_exporter_parse_args_and_drift_checker(self) -> None:
        # Blender-style `--` flag forwarding
        ns1 = exp6b._parse_args(["blender", "--background", "--python", "script.py", "--", "--parts", "rf3_cracker_monolith_150m", "--max-drift-pct", "2.5"])
        self.assertEqual(ns1.parts, ["rf3_cracker_monolith_150m"])
        self.assertAlmostEqual(ns1.max_drift_pct, 2.5)
        self.assertFalse(ns1.no_strict_glass)

        # Standalone invocation without `--` when bpy is absent
        ns2 = exp6b._parse_args(["script.py", "--contact-sheet", "/tmp/w6b.jpg"])
        self.assertEqual(ns2.contact_sheet, "/tmp/w6b.jpg")

        # Footprint drift checker boundary test
        fake_base = {"demo_mod": {"size_m": [20.0, 10.0, 10.0]}}
        ok = exp6b.check_footprint_drift("demo_mod", [20.4, 10.2, 9.9], fake_base, max_drift_pct=3.0)
        self.assertTrue(ok["passed"])
        bad = exp6b.check_footprint_drift("demo_mod", [21.0, 10.0, 10.0], fake_base, max_drift_pct=3.0)
        self.assertFalse(bad["passed"])
        self.assertAlmostEqual(bad["max_drift_pct"], 5.0, places=2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
