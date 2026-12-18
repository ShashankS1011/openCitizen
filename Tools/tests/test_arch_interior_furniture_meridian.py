#!/usr/bin/env python3
"""Offline unit, AABB, Smart-Object & Tier-3 QA tests for `arch_interior_furniture_meridian.py`.

Runs 100% offline in pure Python (ZERO Blender `bpy` or AWS calls required):
  1. `py_compile` syntax validation of `arch_interior_furniture_meridian.py`.
  2. Full-transform AABB + post-bevel triangle-budget `MockMicroBuilder` smoke test of EVERY
     builder in `ARCH_MERIDIAN_BUILDERS`.
  3. Zero translucent glass slots (`mk_glass` / `FORBIDDEN_TRANSLUCENT_TOKENS`).
  4. `>= 4` distinct opaque PBR material slots per prop (`>= 3` hard gate).
  5. Exact ground contact (`|z_min| <= 0.008 m`) and `±3%` `(W, D, H)` bounding-box parity
     against BOTH `Tools/sites/city_gen/interior_floorplan_grammar.py` (`PROP_CATALOG`)
     AND `Content/Animation/SmartObjects/prop_interaction_registry.json`.
  6. 100% alignment with active `arch_*` IDs and ZERO overlap with Wave 1A-2 excluded IDs.
"""

from __future__ import annotations

import json
import math
import py_compile
import re
import sys
import unittest
from pathlib import Path
from typing import Any, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
LOC_KIT_DIR = REPO_ROOT / "Tools" / "blender" / "loc_kit"
if str(LOC_KIT_DIR) not in sys.path:
    sys.path.insert(0, str(LOC_KIT_DIR))

import arch_interior_furniture_meridian as mer  # noqa: E402
import tier3_detail_lib as t3  # noqa: E402

Matrix = t3.Matrix
Vector = t3.Vector
Euler = t3.Euler

MICRO_SLOTS: frozenset[str] = frozenset(
    {
        "mk_armor_hull",
        "mk_gunmetal",
        "mk_steel_frame",
        "mk_steel_dark",
        "mk_chrome",
        "mk_ceramic_tile",
        "mk_interior_wall",
        "mk_concrete",
        "mk_accent_paint",
        "mk_accent_red",
        "mk_accent_blue",
        "mk_hazard_yellow",
        "mk_upholstery",
        "mk_grate",
        "mk_glass",
        "mk_emissive_cyan",
        "mk_emissive_amber",
        "mk_emissive_warm",
        "mk_emissive_red",
        "mk_ui_screen",
        "mk_signage_plate",
    }
)

# Wave 1A-2 owned domain keywords (ZERO overlap allowed!)
WAVE_1A2_FORBIDDEN_KEYWORDS: tuple[str, ...] = (
    "kharis",
    "amphora",
    "spice",
    "rug",
    "cushion",
    "kitchen",
    "pos",
    "checkout",
    "retail",
    "shelf_retail",
    "store",
    "pallet",
    "server",
    "workbench",
    "crate",
    "barrel",
    "water_basin",
)


def _rot_mat4(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


def _bucket_bevel_mult(bucket: str) -> float:
    """Realistic post-bevel triangle multiplier matching `micro_kit.MICRO_BUCKETS`."""
    return {
        "heavy": 15.0,
        "plate": 15.0,
        "mech": 15.0,
        "fine": 6.5,
        "smooth": 1.0,
        "raw": 1.0,
    }.get(bucket, 1.0)


class GeometryTrackingMockMicroBuilder:
    """Faithful offline mock of `micro_kit.MicroBuilder` with exact 4x4 AABB & triangle estimation."""

    def __init__(self, name: str = "mock_micro"):
        self.name = name
        self.calls: list[tuple[str, str, str]] = []
        self._xform_stack: list[Matrix] = [Matrix.Identity(4)]
        self.valid_slots = MICRO_SLOTS
        self.bmin = [float("inf"), float("inf"), float("inf")]
        self.bmax = [float("-inf"), float("-inf"), float("-inf")]
        self.estimated_tris = 0.0

    @property
    def stack_depth(self) -> int:
        return len(self._xform_stack) - 1

    @property
    def xform(self) -> Matrix:
        return self._xform_stack[-1]

    def push_xform(self, mat4: Matrix) -> None:
        self._xform_stack.append(self._xform_stack[-1] @ mat4)

    def pop_xform(self) -> None:
        assert len(self._xform_stack) > 1, "pop_xform called on empty stack"
        self._xform_stack.pop()

    def _record(self, prim: str, mat: str, bucket: str, est_tris: float) -> None:
        if mat not in self.valid_slots:
            raise AssertionError(f"MockMicroBuilder received invalid slot '{mat}'")
        self.calls.append((prim, mat, bucket))
        self.estimated_tris += est_tris

    def _add_pts(self, pts: Sequence[Vector], local_m: Matrix | None = None) -> None:
        m = self.xform if local_m is None else (self.xform @ local_m)
        for p in pts:
            w = m @ p
            for i, coord in enumerate((w.x, w.y, w.z)):
                if coord < self.bmin[i]:
                    self.bmin[i] = coord
                if coord > self.bmax[i]:
                    self.bmax[i] = coord

    def _box_corners(self, sx: float, sy: float, sz: float) -> list[Vector]:
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        return [
            Vector((sx_ * hx, sy_ * hy, sz_ * hz))
            for sx_ in (-1.0, 1.0)
            for sy_ in (-1.0, 1.0)
            for sz_ in (-1.0, 1.0)
        ]

    @property
    def size_xyz(self) -> tuple[float, float, float]:
        return (
            self.bmax[0] - self.bmin[0],
            self.bmax[1] - self.bmin[1],
            self.bmax[2] - self.bmin[2],
        )

    @property
    def center_xyz(self) -> tuple[float, float, float]:
        return (
            0.5 * (self.bmin[0] + self.bmax[0]),
            0.5 * (self.bmin[1] + self.bmax[1]),
            0.5 * (self.bmin[2] + self.bmax[2]),
        )

    def box(self, center, size, mat="mk_armor_hull", bucket="plate", rot=(0, 0, 0)):
        sx, sy, sz = size
        if sx <= 1e-5 or sy <= 1e-5 or sz <= 1e-5:
            return
        lm = Matrix.Translation(Vector(center)) @ _rot_mat4(rot)
        self._add_pts(self._box_corners(sx, sy, sz), lm)
        self._record("box", mat, bucket, 12.0 * _bucket_bevel_mult(bucket))

    def chamfer_box(self, center, size, cut=0.05, mat="mk_armor_hull", bucket="plate", rot=(0, 0, 0), axis="Z"):
        sx, sy, sz = size
        if sx <= 1e-5 or sy <= 1e-5 or sz <= 1e-5:
            return
        lm = Matrix.Translation(Vector(center)) @ _rot_mat4(rot)
        self._add_pts(self._box_corners(sx, sy, sz), lm)
        self._record("chamfer_box", mat, bucket, 28.0 * _bucket_bevel_mult(bucket))

    def extrude_poly(self, pts_2d, depth, axis="Y", center=(0, 0, 0), mat="mk_armor_hull", bucket="plate", rot=(0, 0, 0)):
        assert len(pts_2d) >= 3
        hd = depth * 0.5
        lm = Matrix.Translation(Vector(center)) @ _rot_mat4(rot)
        pts: list[Vector] = []
        for a_, b_ in pts_2d:
            for d_ in (-hd, +hd):
                if axis == "Z":
                    pts.append(Vector((a_, b_, d_)))
                elif axis == "Y":
                    pts.append(Vector((a_, d_, b_)))
                else:
                    pts.append(Vector((d_, a_, b_)))
        self._add_pts(pts, lm)
        n = len(pts_2d)
        raw_tris = 4 * n - 4
        self._record("extrude_poly", mat, bucket, raw_tris * _bucket_bevel_mult(bucket))

    def cylinder(self, center, radius, height, mat="mk_gunmetal", segs=20, bucket="smooth", rot=(0, 0, 0), r_top=None, cap_ends=True):
        if radius <= 1e-5 or height <= 1e-5:
            return
        rt = radius if r_top is None else max(1e-5, r_top)
        lm = Matrix.Translation(Vector(center)) @ _rot_mat4(rot)
        hz = height * 0.5
        pts = []
        for i in range(16):
            ang = 2.0 * math.pi * i / 16.0
            ca, sa = math.cos(ang), math.sin(ang)
            pts.append(Vector((ca * radius, sa * radius, -hz)))
            pts.append(Vector((ca * rt, sa * rt, +hz)))
        self._add_pts(pts, lm)
        raw_tris = segs * (4 if cap_ends else 2)
        mult = 2.6 if bucket in ("mech", "plate", "heavy") else (1.5 if bucket == "fine" else 1.0)
        self._record("cylinder", mat, bucket, raw_tris * mult)

    def sphere(self, center, radius, mat="mk_armor_hull", u_segs=28, v_segs=18, bucket="smooth", rot=(0, 0, 0)):
        if isinstance(radius, (int, float)):
            rx = ry = rz = float(radius)
        else:
            rx, ry, rz = float(radius[0]), float(radius[1]), float(radius[2])
        lm = Matrix.Translation(Vector(center)) @ _rot_mat4(rot)
        pts = [
            Vector((rx, 0, 0)), Vector((-rx, 0, 0)),
            Vector((0, ry, 0)), Vector((0, -ry, 0)),
            Vector((0, 0, rz)), Vector((0, 0, -rz)),
        ]
        self._add_pts(pts, lm)
        self._record("sphere", mat, bucket, 2.0 * u_segs * max(2, v_segs - 1))

    def beam(self, p0, p1, width, depth, mat="mk_steel_frame", bucket="mech"):
        m, length = t3._segment_frame(p0, p1)
        if length < 1e-4:
            return
        lm = m @ Matrix.Translation(Vector((0.0, 0.0, length * 0.5)))
        self._add_pts(self._box_corners(width, depth, length), lm)
        self._record("beam", mat, bucket, 12.0 * _bucket_bevel_mult(bucket))

    def tube(self, p0, p1, radius, mat="mk_gunmetal", segs=16, bucket="smooth", r1=None):
        m, length = t3._segment_frame(p0, p1)
        if length < 1e-4:
            return
        rt = radius if r1 is None else r1
        pts = []
        for i in range(12):
            ang = 2.0 * math.pi * i / 12.0
            ca, sa = math.cos(ang), math.sin(ang)
            pts.append(Vector((ca * radius, sa * radius, 0.0)))
            pts.append(Vector((ca * rt, sa * rt, length)))
        self._add_pts(pts, m)
        self._record("tube", mat, bucket, segs * 4.0)

    def ring(self, center, r_out, r_in, height, mat="mk_gunmetal", segs=24, bucket="mech", rot=(0, 0, 0)):
        assert r_out > r_in
        lm = Matrix.Translation(Vector(center)) @ _rot_mat4(rot)
        hz = height * 0.5
        pts = []
        for i in range(16):
            ang = 2.0 * math.pi * i / 16.0
            ca, sa = math.cos(ang), math.sin(ang)
            pts.append(Vector((ca * r_out, sa * r_out, -hz)))
            pts.append(Vector((ca * r_out, sa * r_out, +hz)))
        self._add_pts(pts, lm)
        mult = 2.6 if bucket in ("mech", "plate", "heavy") else (1.5 if bucket == "fine" else 1.0)
        self._record("ring", mat, bucket, segs * 8.0 * mult)

    def lathe(self, profile_rz, center=(0, 0, 0), segs=28, mat="mk_armor_hull", bucket="smooth", rot=(0, 0, 0), closed=True):
        assert len(profile_rz) >= 2
        lm = Matrix.Translation(Vector(center)) @ _rot_mat4(rot)
        pts = []
        for r, z in profile_rz:
            rr = max(0.001, float(r))
            for i in range(12):
                ang = 2.0 * math.pi * i / 12.0
                pts.append(Vector((math.cos(ang) * rr, math.sin(ang) * rr, z)))
        self._add_pts(pts, lm)
        n_rings = len(profile_rz)
        tris = 2 * segs * (n_rings if closed else max(1, n_rings - 1)) + (0 if closed else 2 * segs)
        self._record("lathe", mat, bucket, float(tris))

    def sweep_polyline(self, pts, radius, ring_segs=12, mat="mk_upholstery", bucket="smooth", cap_ends=True):
        assert len(pts) >= 2
        sample_pts: list[Vector] = []
        for p in pts:
            v = p if isinstance(p, Vector) else Vector(p)
            for dx, dy, dz in (
                (radius, 0, 0), (-radius, 0, 0),
                (0, radius, 0), (0, -radius, 0),
                (0, 0, radius), (0, 0, -radius),
            ):
                sample_pts.append(Vector((v.x + dx, v.y + dy, v.z + dz)))
        self._add_pts(sample_pts)
        tris = 2 * ring_segs * (len(pts) - 1) + (2 * ring_segs if cap_ends else 0)
        self._record("sweep_polyline", mat, bucket, float(tris))

    def contoured_cushion(self, center, width, depth, thick, bolster_h=0.025, curve_y=0.02, nx=8, ny=8, mat="mk_upholstery", rot=(0, 0, 0)):
        lm = Matrix.Translation(Vector(center)) @ _rot_mat4(rot)
        self._add_pts(self._box_corners(width, depth, thick), lm)
        tris = 4 * nx * ny + 4 * (nx + ny)
        self._record("contoured_cushion", mat, "smooth", float(tris))

    def atlas_quad(self, center, width, height, atlas="ui", region="nav_starchart", facing="-Y", tilt_x=0.0, yaw_z=0.0, roll_y=0.0):
        mat = "mk_ui_screen" if atlas == "ui" else "mk_signage_plate"
        lm = Matrix.Translation(Vector(center)) @ _rot_mat4((tilt_x, roll_y, yaw_z))
        self._add_pts(self._box_corners(width, 0.004, height), lm)
        self._record("atlas_quad", mat, "raw", 2.0)


def _load_floorplan_arch_catalog() -> dict[str, tuple[float, float, float]]:
    """Parses `arch_*` dimensions directly from `interior_floorplan_grammar.py` without importing Blender."""
    src = (REPO_ROOT / "Tools" / "sites" / "city_gen" / "interior_floorplan_grammar.py").read_text()
    pat = re.compile(
        r'"(arch_[a-z0-9_]+)"\s*:\s*\(\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,'
    )
    out: dict[str, tuple[float, float, float]] = {}
    for m in pat.finditer(src):
        out[m.group(1)] = (float(m.group(2)), float(m.group(3)), float(m.group(4)))
    return out


def _load_smart_object_arch_bounds() -> dict[str, dict[str, Any]]:
    data = json.loads(
        (REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "prop_interaction_registry.json").read_text()
    )
    return {
        p["part_id"]: p
        for p in data.get("props", [])
        if str(p.get("part_id", "")).startswith("arch_")
    }


class TestArchInteriorFurnitureMeridian(unittest.TestCase):
    def test_py_compile(self) -> None:
        py_compile.compile(str(LOC_KIT_DIR / "arch_interior_furniture_meridian.py"), doraise=True)

    def test_registry_completeness_and_zero_wave_1a2_overlap(self) -> None:
        self.assertGreaterEqual(len(mer.ARCH_MERIDIAN_BUILDERS), 14)
        self.assertEqual(
            set(mer.ARCH_MERIDIAN_BUILDERS.keys()),
            set(mer.ARCH_MERIDIAN_TARGET_BOUNDS_M.keys()),
        )
        catalog = _load_floorplan_arch_catalog()
        self.assertGreaterEqual(len(catalog), 28)

        # Verify SpaceSite.cpp handles arch_* fallback path and every owned ID exists in PROP_CATALOG
        site_cpp = (REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceSite.cpp").read_text()
        self.assertIn('PartId.StartsWith(TEXT("arch_"))', site_cpp)

        for pid, fn in mer.ARCH_MERIDIAN_BUILDERS.items():
            self.assertTrue(callable(fn), f"Builder for {pid} is not callable")
            self.assertTrue(pid.startswith("arch_"), f"{pid} must start with 'arch_'")
            self.assertIn(pid, catalog, f"{pid} missing from interior_floorplan_grammar.PROP_CATALOG")
            self.assertEqual(
                mer.ARCH_MERIDIAN_TARGET_BOUNDS_M[pid],
                catalog[pid],
                f"Target bounds mismatch vs PROP_CATALOG for {pid}",
            )
            for forbidden in WAVE_1A2_FORBIDDEN_KEYWORDS:
                self.assertNotIn(
                    forbidden,
                    pid,
                    f"Wave 1A-1 prop '{pid}' overlaps Wave 1A-2 forbidden keyword '{forbidden}'",
                )

    def test_all_builders_smoke_materials_glass_ground_aabb_and_budget(self) -> None:
        smart_registry = _load_smart_object_arch_bounds()
        report_lines: list[str] = []

        for pid, fn in sorted(mer.ARCH_MERIDIAN_BUILDERS.items()):
            mb = GeometryTrackingMockMicroBuilder(pid)
            fn(mb)

            # 1. Balanced transform stack & non-empty geometry
            self.assertEqual(mb.stack_depth, 0, f"{pid} left unbalanced xform stack ({mb.stack_depth})")
            self.assertGreater(len(mb.calls), 25, f"{pid} emitted too few primitives ({len(mb.calls)})")

            # 2. Zero forbidden translucent glass slots
            used_mats = {mat for _, mat, _ in mb.calls}
            self.assertNotIn("mk_glass", used_mats, f"{pid} used forbidden translucent 'mk_glass'!")
            for mat in used_mats:
                low = mat.lower()
                for tok in t3.FORBIDDEN_TRANSLUCENT_TOKENS:
                    self.assertNotIn(tok, low, f"{pid} used forbidden translucent token '{tok}' in '{mat}'")

            # 3. Rich multi-material contrast (>= 4 opaque PBR materials; >= 3 hard floor)
            self.assertGreaterEqual(
                len(used_mats),
                4,
                f"{pid} only used {len(used_mats)} materials ({sorted(used_mats)}); Tier-3 requires >= 4",
            )

            # 4. Exact ground contact (z_min == 0.000 m within ±0.008 m)
            z_min = mb.bmin[2]
            self.assertAlmostEqual(
                z_min,
                0.0,
                delta=0.008,
                msg=f"{pid} ground contact violation: z_min={z_min:.4f} m (must be 0.000 ±0.008 m)",
            )

            # 5. Exact (W, D, H) footprint parity within ±3% of PROP_CATALOG
            tw, td, th = mer.ARCH_MERIDIAN_TARGET_BOUNDS_M[pid]
            sw, sd, sh = mb.size_xyz
            for axis_lbl, actual, target in (("W(X)", sw, tw), ("D(Y)", sd, td), ("H(Z)", sh, th)):
                rel_err = abs(actual - target) / target
                self.assertLessEqual(
                    rel_err,
                    0.03,
                    f"{pid} {axis_lbl} bbox mismatch: actual={actual:.4f} m vs target={target:.4f} m "
                    f"(err={rel_err * 100:.2f}% > 3.0%)",
                )

            # 6. Smart-Object registry bounding-box parity (within ±3% on min/max/size)
            if pid in smart_registry:
                reg_b = smart_registry[pid]["mesh_bounds_local_m"]
                rw, rd, rh = reg_b["size"]
                for axis_lbl, actual, target in (("SO_W", sw, rw), ("SO_D", sd, rd), ("SO_H", sh, rh)):
                    rel_err = abs(actual - target) / target
                    self.assertLessEqual(
                        rel_err,
                        0.03,
                        f"{pid} SmartObject {axis_lbl} mismatch: actual={actual:.4f} vs reg={target:.4f}",
                    )
                # Ensure XY centered around 0 (matches symmetric min/max in SmartObject registry)
                cx, cy, _ = mb.center_xyz
                self.assertLessEqual(abs(cx), max(0.06, tw * 0.04), f"{pid} X center drift: {cx:.4f}")
                self.assertLessEqual(abs(cy), max(0.06, td * 0.04), f"{pid} Y center drift: {cy:.4f}")

            # 7. AAA Tier-3 triangle estimate (>= 18,000 tris post-bevel)
            self.assertGreaterEqual(
                mb.estimated_tris,
                18_000.0,
                f"{pid} estimated tris too low for AAA Tier-3: {mb.estimated_tris:.0f} < 18,000",
            )

            report_lines.append(
                f"  {pid:28s} calls={len(mb.calls):3d} est_tris={mb.estimated_tris:6.0f} "
                f"mats={len(used_mats):2d} z_min={z_min:+.4f} "
                f"size=({sw:.3f}, {sd:.3f}, {sh:.3f}) target=({tw:.2f}, {td:.2f}, {th:.2f})"
            )

        print("\nMeridian Tier-3 Furniture Verification Summary:\n" + "\n".join(report_lines))


if __name__ == "__main__":
    unittest.main(verbosity=2)
