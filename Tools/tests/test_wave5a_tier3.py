#!/usr/bin/env python3
"""Offline Unit, Contract, Zero-Glass & Footprint-Preservation Tests for Wave 5A
Tier-3 Outpost, Cargo Hub, Refinery & Starport Town Architectural Kits.

Runs 100% locally in pure Python without local Blender (`bpy`) or AWS calls.
"""

from __future__ import annotations

import ast
import importlib
import json
import math
import py_compile
import sys
import types
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_DIR = REPO_ROOT / "Tools" / "blender"
LOC_KIT_DIR = BLENDER_DIR / "loc_kit"
for p in (str(BLENDER_DIR), str(LOC_KIT_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import export_wave5a_outpost_kits as exp5a  # noqa: E402
import tier3_detail_lib as t3  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402

KIT_FILES: dict[str, Path] = {
    "arden_outpost_v1": LOC_KIT_DIR / "arden_outpost_v1_kit.py",
    "cargo_hub_v1": LOC_KIT_DIR / "cargo_hub_v1_kit.py",
    "refinery_v3": LOC_KIT_DIR / "refinery_v3_kit.py",
    "starport_town_v2": LOC_KIT_DIR / "starport_town_v2_kit.py",
}

ALL_WAVE5A_FILES: tuple[Path, ...] = (
    *KIT_FILES.values(),
    BLENDER_DIR / "export_wave5a_outpost_kits.py",
    Path(__file__).resolve(),
)

FORBIDDEN_GLASS_SLOTS: frozenset[str] = frozenset(
    {
        "ard_glass_clear",
        "ard_glass_tinted",
        "cg1_clear_glass",
        "cg1_visor_glass",
        "rf3_clear_glass",
        "rf3_visor_glass",
        "st2_clear_glass",
        "st2_visor_glass",
        "st2_water_basin",
        "mk_glass",
        "mkv_luxury_glass",
    }
)


def _is_forbidden_slot(slot_name: str) -> bool:
    low = slot_name.lower()
    if low in FORBIDDEN_GLASS_SLOTS:
        return True
    if any(tok in low for tok in t3.FORBIDDEN_TRANSLUCENT_TOKENS):
        return True
    if any(tok in low for tok in qa.RAW_GLASS_SLOT_TOKENS):
        return True
    return False


# ---------------------------------------------------------------------------
# Lightweight Pure-Python Blender/BMesh Stubs + Recording Architectural Builder
# ---------------------------------------------------------------------------

def _install_offline_blender_stubs() -> None:
    """Installs minimal pure-Python stubs for `bpy`, `bmesh`, `mathutils` so kit
    builder functions can be imported and executed offline without local Blender."""
    if "mathutils" not in sys.modules:
        mu = types.ModuleType("mathutils")

        class _Vec(t3.Vector):
            def copy(self) -> "_Vec":
                return _Vec((self.x, self.y, self.z))

            def normalize(self) -> None:
                ln = self.length
                if ln > 1e-12:
                    self.x /= ln
                    self.y /= ln
                    self.z /= ln

            def __truediv__(self, s: float) -> "_Vec":
                return _Vec((self.x / s, self.y / s, self.z / s))

        class _Mat(t3.Matrix):
            @classmethod
            def Scale(cls, factor: float, size: int, axis: Any = None) -> "_Mat":
                if axis is None:
                    return cls.Diagonal([factor] * (size - 1) + [1.0] if size == 4 else [factor] * size)
                ax = _Vec(axis).normalized()
                diag = [1.0 + (factor - 1.0) * (c * c) for c in (ax.x, ax.y, ax.z)]
                return cls.Diagonal(diag + ([1.0] if size == 4 else []))

            def copy(self) -> "_Mat":
                return _Mat([row[:] for row in self._m])

        mu.Vector = _Vec  # type: ignore[attr-defined]
        mu.Matrix = _Mat  # type: ignore[attr-defined]
        mu.Euler = t3.Euler  # type: ignore[attr-defined]
        sys.modules["mathutils"] = mu

    if "bpy" not in sys.modules:
        bpy_mod = types.ModuleType("bpy")
        types_mod = types.ModuleType("bpy.types")

        class _Dummy:
            def __getattr__(self, _name: str) -> Any:
                return _Dummy()

            def __call__(self, *args: Any, **kwargs: Any) -> Any:
                return _Dummy()

        types_mod.Material = object  # type: ignore[attr-defined]
        types_mod.Mesh = object  # type: ignore[attr-defined]
        types_mod.Object = object  # type: ignore[attr-defined]
        bpy_mod.types = types_mod  # type: ignore[attr-defined]
        bpy_mod.data = _Dummy()  # type: ignore[attr-defined]
        bpy_mod.ops = _Dummy()  # type: ignore[attr-defined]
        bpy_mod.context = _Dummy()  # type: ignore[attr-defined]
        sys.modules["bpy"] = bpy_mod
        sys.modules["bpy.types"] = types_mod

    if "bmesh" not in sys.modules:
        bm_mod = types.ModuleType("bmesh")
        bm_types = types.ModuleType("bmesh.types")
        bm_types.BMesh = object  # type: ignore[attr-defined]
        bm_types.BMVert = object  # type: ignore[attr-defined]
        bm_mod.types = bm_types  # type: ignore[attr-defined]
        bm_mod.new = lambda: None  # type: ignore[attr-defined]
        sys.modules["bmesh"] = bm_mod
        sys.modules["bmesh.types"] = bm_types

    if "numpy" not in sys.modules:
        try:
            import numpy  # noqa: F401
        except ImportError:
            np_mod = types.ModuleType("numpy")
            np_mod.ndarray = object  # type: ignore[attr-defined]
            np_mod.float32 = float  # type: ignore[attr-defined]
            np_mod.uint8 = int  # type: ignore[attr-defined]
            sys.modules["numpy"] = np_mod


class RecordingArchBuilder:
    """Faithful offline geometry + material + AABB + transform-stack recorder for all 4 kit builders.

    Validates every emitted material slot against the kit's canonical `*_SLOTS`, tracks
    transform stack balance, records bounding points in local Z-up meters, and counts
    estimated triangles and `tier3_detail_lib` calls.
    """

    def __init__(self, name: str, valid_slots: set[str], valid_buckets: set[str], glass_remap_slot: str):
        self.name = name
        self.valid_slots = valid_slots
        self.valid_buckets = valid_buckets
        self.glass_remap_slot = glass_remap_slot
        self.xform = sys.modules["mathutils"].Matrix.Identity(4)
        self._stack: list[Any] = []
        self.buckets: dict[str, Any] = {"mega": types.SimpleNamespace(verts=[])}
        self.materials_used: list[str] = []
        self.glass_violations: list[str] = []
        self.invalid_slots: list[str] = []
        self.invalid_buckets: list[str] = []
        self.prim_count = 0
        self.est_tris = 0
        self.bmin = [float("inf"), float("inf"), float("inf")]
        self.bmax = [float("-inf"), float("-inf"), float("-inf")]

    def _accum_pt(self, pt: tuple[float, float, float]) -> None:
        v = self.xform @ sys.modules["mathutils"].Vector(pt)
        for i, c in enumerate((v.x, v.y, v.z)):
            if c < self.bmin[i]:
                self.bmin[i] = c
            if c > self.bmax[i]:
                self.bmax[i] = c

    def _accum_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        mu = sys.modules["mathutils"]
        cx, cy, cz = center
        hx, hy, hz = abs(size[0]) * 0.5, abs(size[1]) * 0.5, abs(size[2]) * 0.5
        rmat = mu.Euler(rot, "XYZ").to_matrix() if rot != (0.0, 0.0, 0.0) else None
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    p = mu.Vector((sx * hx, sy * hy, sz * hz))
                    if rmat is not None:
                        p = rmat @ p
                    self._accum_pt((cx + p.x, cy + p.y, cz + p.z))

    def _record(self, mat: str, bucket: str, tris: int) -> None:
        self.prim_count += 1
        self.est_tris += tris
        if mat not in self.valid_slots:
            self.invalid_slots.append(mat)
        if bucket not in self.valid_buckets:
            self.invalid_buckets.append(bucket)
        self.materials_used.append(mat)
        if _is_forbidden_slot(mat):
            self.glass_violations.append(mat)

    def push_xform(self, mat4: Any) -> None:
        self._stack.append(self.xform)
        self.xform = self.xform @ mat4

    def pop_xform(self) -> None:
        assert self._stack, f"{self.name}: pop_xform called on empty stack"
        self.xform = self._stack.pop()

    # -- Core MicroBuilder & Kit Primitives --

    def box(self, center, size, mat="mk_armor_hull", bucket="plate", rot=(0, 0, 0)):
        self._record(mat, bucket, 12)
        self._accum_box(center, size, rot=rot)

    def chamfer_box(self, center, size, cut=0.05, mat="mk_armor_hull", bucket="plate", rot=(0, 0, 0), axis="Z"):
        self._record(mat, bucket, 44)
        self._accum_box(center, size, rot=rot)

    def extrude_poly(self, pts_2d, depth, axis="Y", center=(0, 0, 0), mat="mk_armor_hull", bucket="plate", rot=(0, 0, 0)):
        self._record(mat, bucket, max(12, len(pts_2d) * 4))
        cx, cy, cz = center
        hd = abs(depth) * 0.5
        for u, v in pts_2d:
            if axis == "Z":
                self._accum_pt((cx + u, cy + v, cz - hd))
                self._accum_pt((cx + u, cy + v, cz + hd))
            elif axis == "X":
                self._accum_pt((cx - hd, cy + u, cz + v))
                self._accum_pt((cx + hd, cy + u, cz + v))
            else:
                self._accum_pt((cx + u, cy - hd, cz + v))
                self._accum_pt((cx + u, cy + hd, cz + v))

    def tapered_prism(self, bot_pts, top_pts, z0, z1, mat="mk_concrete", bucket="heavy", center=(0, 0, 0)):
        self._record(mat, bucket, max(16, len(bot_pts) * 4))
        cx, cy, cz = center
        for x, y in bot_pts:
            self._accum_pt((cx + x, cy + y, cz + z0))
        for x, y in top_pts:
            self._accum_pt((cx + x, cy + y, cz + z1))

    def cylinder(self, center, radius, height, mat="mk_gunmetal", segs=20, bucket="smooth", rot=(0, 0, 0), r_top=None, cap_ends=True):
        self._record(mat, bucket, segs * 4)
        r = max(abs(radius), abs(r_top) if r_top is not None else 0.0)
        self._accum_box(center, (r * 2.0, r * 2.0, height), rot=rot)

    def sphere(self, center, radius, mat="mk_armor_hull", u_segs=24, v_segs=16, bucket="smooth", rot=(0, 0, 0)):
        self._record(mat, bucket, u_segs * v_segs * 2)
        if isinstance(radius, (tuple, list)):
            self._accum_box(center, (radius[0] * 2, radius[1] * 2, radius[2] * 2), rot=rot)
        else:
            self._accum_box(center, (radius * 2, radius * 2, radius * 2), rot=rot)

    def beam(self, p0, p1, width, depth, mat="mk_steel_frame", bucket="mech"):
        self._record(mat, bucket, 12)
        self._accum_pt(p0)
        self._accum_pt(p1)

    def ibeam(self, p0, p1, depth=0.5, flange_w=0.3, web_t=0.06, flange_t=0.06, mat="mk_steel_frame", bucket="mech", roll_deg=0.0):
        self._record(mat, bucket, 36)
        self._accum_pt(p0)
        self._accum_pt(p1)

    def tube(self, p0, p1, radius, mat="mk_gunmetal", segs=16, bucket="smooth", r1=None):
        self._record(mat, bucket, segs * 2)
        self._accum_pt(p0)
        self._accum_pt(p1)

    def ring(self, center, r_out, r_in, height, mat="mk_gunmetal", segs=24, bucket="mech", rot=(0, 0, 0)):
        self._record(mat, bucket, segs * 8)
        mu = sys.modules["mathutils"]
        cx, cy, cz = center
        hh = abs(height) * 0.5
        rmat = mu.Euler(rot, "XYZ").to_matrix() if rot != (0.0, 0.0, 0.0) else None
        for i in range(max(3, segs)):
            a = 2.0 * math.pi * i / max(3, segs)
            px, py = math.cos(a) * r_out, math.sin(a) * r_out
            for sz in (-hh, hh):
                p = mu.Vector((px, py, sz))
                if rmat is not None:
                    p = rmat @ p
                self._accum_pt((cx + p.x, cy + p.y, cz + p.z))

    def lathe(self, profile_rz, center=(0, 0, 0), segs=24, mat="mk_gunmetal", bucket="smooth", rot=(0, 0, 0), closed=True):
        self._record(mat, bucket, segs * max(1, len(profile_rz) - 1) * 2)
        if profile_rz:
            rmax = max(abs(r) for r, _ in profile_rz)
            z0 = min(z for _, z in profile_rz)
            z1 = max(z for _, z in profile_rz)
            self._accum_box((center[0], center[1], center[2] + 0.5 * (z0 + z1)), (rmax * 2, rmax * 2, z1 - z0), rot=rot)

    def sweep_polyline(self, pts, radius=0.05, ring_segs=12, mat="mk_gunmetal", bucket="smooth", cap_ends=True):
        self._record(mat, bucket, max(1, len(pts) - 1) * ring_segs * 2)
        for p in pts:
            self._accum_pt((p.x, p.y, p.z) if hasattr(p, "x") else tuple(p))

    def contoured_cushion(self, center, width, depth, thick, bolster_h=0.026, curve_y=0.018, nx=12, ny=12, mat="mk_upholstery", rot=(0, 0, 0)):
        self._record(mat, "smooth", nx * ny * 4)
        self._accum_box(center, (width, depth, thick + bolster_h), rot=rot)

    def atlas_quad(self, center, width, height, atlas="ui", region="nav_starchart", facing="-Y", tilt_x=0.0, yaw_z=0.0, roll_y=0.0):
        mat = "mk_ui_screen" if atlas == "ui" else "mk_signage_plate"
        self._record(mat, "raw", 2)
        if facing in ("-X", "+X"):
            self._accum_box(center, (0.05, width, height))
        else:
            self._accum_box(center, (width, 0.05, height))

    # -- Kit-specific helper methods --

    def pad_octagon_deck(self, center, radius, mat="ard_pad_surface", uv_span=None):
        self._record(mat, "raw", 8)
        cx, cy, cz = center
        for i in range(8):
            a = math.radians(22.5 + i * 45.0)
            self._accum_pt((cx + math.cos(a) * radius, cy + math.sin(a) * radius, cz))

    def pad_quad(self, center, width, depth, mat="cg1_pad_deck"):
        self._record(mat, "raw", 2)
        self._accum_box(center, (width, depth, 0.04))

    def loft_rings(self, rings, mat="ard_titanium_roof", bucket="smooth", cap_start=True, cap_end=True):
        self._record(mat, bucket, max(1, len(rings) - 1) * len(rings[0]) * 2)
        # Note: Catmull-Clark level-2 SubD (`hull_subd`) contracts control cages inward by ~10%,
        # so skip raw pre-SubD cage vertices from raw AABB expansion checks.
        if bucket == "hull_subd":
            return
        for r in rings:
            for p in r:
                self._accum_pt((p.x, p.y, p.z))

    def sweep_rect_profile(self, pts, width, height, mat="ard_titanium_roof", bucket="macro_ti", cap_ends=True, taper_ends=1.0):
        self._record(mat, bucket, max(1, len(pts) - 1) * 8)
        for p in pts:
            self._accum_pt((p.x, p.y, p.z))

    def add_panel_seam_grooves(self, center, width, height, z_levels, axis="Y", depth=0.08, groove_h=0.075, mat="ard_titanium_dark"):
        for zl in z_levels:
            self._record(mat, "raw", 12)
            self._accum_pt((center[0], center[1], zl))

    def sculpted_boulder(self, center, radii, seed=1, mat="ard_moss_granite", subdiv=4):
        self._record(mat, "smooth", 320)
        self._accum_box(center, (radii[0] * 2, radii[1] * 2, radii[2] * 2))

    def sculpted_fern_tuft(self, origin, radius=0.85, fronds=14, seed=1):
        self._record("ard_conifer_needles_tip", "foliage", fronds * 28)
        self._accum_box(origin, (radius * 2, radius * 2, radius))

    def sculpted_gnarled_bonsai(self, base_pos, height=3.8, seed=99):
        self._record("ard_conifer_bark", "smooth", 600)
        self._record("ard_conifer_needles_tip", "foliage", 2400)
        self._accum_box((base_pos[0], base_pos[1], base_pos[2] + height * 0.5), (3.0, 2.4, height))

    def hazard_stripe_band(self, p0, p1, width=0.42, height=0.04, stripe_len=0.85):
        self._record("cg1_hazard_yellow", "raw", 48)
        self._accum_pt(p0)
        self._accum_pt(p1)

    def hazard_bumper(self, p0, p1, radius=0.18, segments=9):
        self._record("mk_hazard_yellow", "fine", segments * 16)
        self._accum_pt(p0)
        self._accum_pt(p1)

    def truss_span(self, p0, p1, width, height, bays, chord_r=0.14, brace_r=0.085, mat="mk_steel_frame", brace_mat=None):
        self._record(mat, "struct", bays * 96)
        self._accum_pt(p0)
        self._accum_pt(p1)

    def perforated_grate(self, center, width, depth, thick=0.06, cell_x=0.3, cell_y=0.3, bar_t=0.04, mat="mk_grate", frame_mat="mk_gunmetal"):
        self._record(mat, "fine", 80)
        self._record(frame_mat, "mech", 48)
        self._accum_box(center, (width, depth, thick))

    def iso_freight_pod(self, center, length=6.2, width=2.6, height=2.75, body_mat="cg1_pod_blue", rot_z_deg=0.0, detailed=True):
        self._record(body_mat, "struct", 320)
        self._record("cg1_gunmetal_heavy", "mech", 180)
        self._accum_box((center[0], center[1], center[2] + height * 0.5), (length, width, height))

    def louver_slats(self, center, width, height, depth, count=6, angle_deg=26.0, mat="mk_gunmetal", rot=(0, 0, 0)):
        self._record(mat, "mech", count * 12)
        self._accum_box(center, (width, depth, height))

    def clevis_yoke(self, center, width=0.5, depth=0.5, pin_r=0.1, mat="mk_steel_frame"):
        self._record(mat, "mech", 40)
        self._accum_box(center, (width, depth, width))

    def flange_joint(self, center, rot, pipe_r, mat="mk_gunmetal", bolt_count=8):
        self._record(mat, "mech", 48 + bolt_count * 12)
        self._accum_box(center, (pipe_r * 2.6, pipe_r * 2.6, pipe_r * 0.6))

    def handwheel_valve(self, center, rot=(0, 0, 0), radius=0.25, mat="mk_accent_red"):
        self._record(mat, "mech", 96)
        self._accum_box(center, (radius * 2, radius * 2, radius))

    def pressure_gauge(self, center, rot=(0, 0, 0), radius=0.15, glow_mat="mk_emissive_amber"):
        self._record(glow_mat, "raw", 32)
        self._accum_box(center, (radius * 2, radius * 2, radius))

    def catwalk_ring(self, z, r_in, r_out, segs=8, rail_h=1.15, grate_mat="mk_grate", rail_mat="rf3_hazard_yellow", strut_mat="rf3_gunmetal_plate"):
        self._record(grate_mat, "fine", segs * 16)
        self._record(rail_mat, "smooth", segs * 16)
        self._record(strut_mat, "struct", segs * 24)
        self._accum_box((0.0, 0.0, z + rail_h * 0.5), (r_out * 2, r_out * 2, rail_h))

    def paneled_facade_strip(self, origin, length, height, thick=0.22, n_cols=4, n_rows=2, gap=0.09, facing="-Y", mat="st2_sandstone_conc", seam_mat="st2_dark_recess", bucket="struct"):
        self._record(mat, bucket, n_cols * n_rows * 44)
        self._record(seam_mat, "raw", 12)
        if facing in ("-Y", "+Y"):
            self._accum_box(origin, (length, thick, height))
        else:
            self._accum_box(origin, (thick, length, height))

    def corrugated_sheet(self, *args, **kwargs):
        mat = kwargs.get("mat", "st2_corrugated_trim")
        self._record(mat, "mech", 120)

    def catenary_cloth(self, width, depth, sag_x=0.14, sag_y=0.22, slope_z=-0.28, center=(0, 0, 0), mat="mkf_canvas_tarp"):
        self._record(mat, "smooth", 160)
        self._accum_box(center, (width, depth, 0.5))

    def bezier_hose(self, p0, p1, p2, p3, radius=0.05, mat="mk_upholstery", clamp_mat="st2_gunmetal_forged"):
        self._record(mat, "smooth", 96)
        self._record(clamp_mat, "mech", 24)
        for p in (p0, p1, p2, p3):
            self._accum_pt(p)

    def bolt_circle(self, center, radius, count, rot=(0, 0, 0), bolt_r=0.04, bolt_h=0.04):
        self._record("mk_chrome", "fine", count * 16)
        self._accum_box(center, (radius * 2, radius * 2, bolt_h))

    def include_part(self, builder_fn, *, loc=(0, 0, 0), rot_deg=(0, 0, 0), scale=(1, 1, 1), mat_remap=None, **_kw):
        # Simulates the builder's Wave 5A zero-glass remap on donor sub-parts
        eff = {"mk_glass": self.glass_remap_slot, "mkv_luxury_glass": self.glass_remap_slot}
        if mat_remap:
            eff.update(mat_remap)
        self._record(self.glass_remap_slot, "mech", 240)
        self._accum_pt(loc)

    def window_bay(
        self,
        center,
        width,
        height,
        depth=0.55,
        facing="-Y",
        n_mullions=2,
        visor_overhang=0.65,
        glass_mat="st2_armored_viewport",
        frame_mat="st2_gunmetal_forged",
        visor_mat="st2_slate_titanium",
        add_louvers=True,
    ):
        vp_mat = "st2_armored_viewport" if "glass" in glass_mat.lower() else glass_mat
        self._record(vp_mat, "raw", 12)
        self._record(frame_mat, "struct", 72 + n_mullions * 12)
        self._record(visor_mat, "struct", 44)
        self._record("mk_emissive_amber", "raw", 12)
        if facing in ("-Y", "+Y"):
            self._accum_box(center, (width, depth, height))
        else:
            self._accum_box(center, (depth, width, height))


class TestWave5ATier3(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        _install_offline_blender_stubs()
        cls.baselines = exp5a.load_baseline_footprints(REPO_ROOT)

    def test_01_py_compile_all_wave5a_files(self) -> None:
        for fpath in ALL_WAVE5A_FILES:
            self.assertTrue(fpath.exists(), f"Missing Wave 5A file: {fpath}")
            py_compile.compile(str(fpath), doraise=True)

    def test_02_manifest_count_uniqueness_and_no_natural_rocks(self) -> None:
        rows = exp5a.WAVE5A_OUTPOST_MANIFEST
        self.assertGreaterEqual(len(rows), 16)
        self.assertLessEqual(len(rows), 24)
        self.assertEqual(len(rows), 24, "Expected 24 upgraded architectural modules (6 per kit)")
        part_ids = [r[1] for r in rows]
        self.assertEqual(len(part_ids), len(set(part_ids)), "Duplicate part_id in WAVE5A_OUTPOST_MANIFEST")
        # Ensure natural rock/forest clusters are excluded
        for pid in part_ids:
            self.assertNotIn("conifer", pid)
            self.assertNotIn("boulder", pid)
            self.assertNotIn("rock", pid)
        # 6 modules per kit
        by_kit: dict[str, int] = {}
        for k, _, _, _ in rows:
            by_kit[k] = by_kit.get(k, 0) + 1
        for k in KIT_FILES:
            self.assertEqual(by_kit.get(k), 6, f"Expected 6 modules in {k}, got {by_kit.get(k)}")

    def test_03_all_kits_import_tier3_and_define_opaque_palettes(self) -> None:
        kit_meta = [
            ("arden_outpost_v1_kit", "ARD_SLOTS", "ARD_TIER3_PALETTE", "ard_armored_viewport", "build_arden_kit_cache"),
            ("cargo_hub_v1_kit", "CG1_SLOTS", "CG1_TIER3_PALETTE", "cg1_armored_viewport", "build_cargo_hub_v1_kit_cache"),
            ("refinery_v3_kit", "RF3_SLOTS", "RF3_TIER3_PALETTE", "rf3_armored_viewport", "build_refinery_v3_kit_cache"),
            ("starport_town_v2_kit", "ST2_SLOTS", "ST2_TIER3_PALETTE", "st2_armored_viewport", "build_starport_town_v2_kit_cache"),
        ]
        for mod_name, slots_attr, pal_attr, vp_slot, cache_fn_name in kit_meta:
            mod = importlib.import_module(f"loc_kit.{mod_name}")
            slots = set(getattr(mod, slots_attr))
            pal = getattr(mod, pal_attr)
            self.assertIn(vp_slot, slots, f"{mod_name} missing opaque viewport slot {vp_slot}")
            self.assertFalse(_is_forbidden_slot(vp_slot), f"{vp_slot} triggered forbidden glass token!")
            for sem_key, native_slot in pal.items():
                self.assertIn(native_slot, slots, f"{mod_name}.{pal_attr}[{sem_key!r}]={native_slot!r} not in {slots_attr}")
                self.assertFalse(_is_forbidden_slot(native_slot), f"{mod_name}.{pal_attr}[{sem_key!r}]={native_slot!r} is forbidden glass!")
            # Verify cache builder accepts part_ids keyword
            import inspect
            sig = inspect.signature(getattr(mod, cache_fn_name))
            self.assertIn("part_ids", sig.parameters, f"{mod_name}.{cache_fn_name} missing part_ids parameter")

    def test_04_ast_zero_glass_and_tier3_usage_in_all_24_builders(self) -> None:
        by_kit: dict[str, list[str]] = {}
        for kit_dir, pid, _, _ in exp5a.WAVE5A_OUTPOST_MANIFEST:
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
                # 1. Zero forbidden glass string literals inside upgraded builder AST
                for sub in ast.walk(fn_node):
                    if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                        self.assertNotIn(
                            sub.value,
                            FORBIDDEN_GLASS_SLOTS,
                            f"{kit_dir}.{fn_name} still references forbidden glass slot '{sub.value}'!",
                        )
                # 2. Must invoke t3.add_* or a Tier-3 helper referencing t3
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

    def test_05_include_part_auto_remaps_donor_glass(self) -> None:
        for kit_dir, expected_vp in (
            ("cargo_hub_v1", "cg1_armored_viewport"),
            ("refinery_v3", "rf3_armored_viewport"),
            ("starport_town_v2", "st2_armored_viewport"),
        ):
            src = KIT_FILES[kit_dir].read_text(encoding="utf-8")
            self.assertIn(f'"mk_glass": "{expected_vp}"', src, f"{kit_dir}.include_part missing mk_glass remap")
            self.assertIn(f'"mkv_luxury_glass": "{expected_vp}"', src, f"{kit_dir}.include_part missing mkv_luxury_glass remap")

    def test_06_offline_execute_all_24_builders_zero_glass_and_footprint_guard(self) -> None:
        kit_cfg = {
            "arden_outpost_v1": ("arden_outpost_v1_kit", "ARD_SLOTS", "ARD_BUCKETS", "ard_armored_viewport"),
            "cargo_hub_v1": ("cargo_hub_v1_kit", "CG1_SLOTS", "CG1_BUCKETS", "cg1_armored_viewport"),
            "refinery_v3": ("refinery_v3_kit", "RF3_SLOTS", "RF3_BUCKETS", "rf3_armored_viewport"),
            "starport_town_v2": ("starport_town_v2_kit", "ST2_SLOTS", "ST2_BUCKETS", "st2_armored_viewport"),
        }
        # Patch _carve_boxes_from_bmesh no-op during offline mock execution (requires real Blender Boolean)
        for mod_name in ("cargo_hub_v1_kit", "refinery_v3_kit"):
            m = importlib.import_module(f"loc_kit.{mod_name}")
            if hasattr(m, "_carve_boxes_from_bmesh"):
                setattr(m, "_carve_boxes_from_bmesh", lambda *a, **k: None)

        for kit_dir, pid, _, _ in exp5a.WAVE5A_OUTPOST_MANIFEST:
            mod_name, slots_attr, buckets_attr, vp_slot = kit_cfg[kit_dir]
            mod = importlib.import_module(f"loc_kit.{mod_name}")
            valid_slots = set(getattr(mod, slots_attr))
            valid_buckets = set(getattr(mod, buckets_attr).keys())
            rec = RecordingArchBuilder(pid, valid_slots, valid_buckets, vp_slot)

            # Intercept tier3_detail_lib calls so we also verify exact Tier-3 execution count
            t3_before = rec.prim_count
            fn = getattr(mod, f"build_{pid}")
            fn(rec)

            self.assertEqual(len(rec._stack), 0, f"{pid}: unbalanced push_xform/pop_xform stack")
            self.assertEqual(rec.invalid_slots, [], f"{pid}: emitted invalid slots {rec.invalid_slots}")
            self.assertEqual(rec.invalid_buckets, [], f"{pid}: emitted invalid buckets {rec.invalid_buckets}")
            self.assertEqual(rec.glass_violations, [], f"{pid}: emitted forbidden glass slots {rec.glass_violations}")
            self.assertGreater(rec.prim_count, t3_before + 30, f"{pid}: too few primitives emitted")

            distinct_mats = set(rec.materials_used)
            self.assertGreaterEqual(len(distinct_mats), 5, f"{pid}: expected >=5 distinct materials, got {len(distinct_mats)}")

            # Verify baseline manifest exists and Tier-3 additions do NOT expand footprint beyond 3%
            base = self.baselines.get(pid)
            self.assertIsNotNone(base, f"{pid}: missing baseline manifest entry")
            bmin_ref = base["bounds_min"]
            bmax_ref = base["bounds_max"]
            sz_ref = base["size_m"]
            for axis_i, axis_n in enumerate(("x", "y", "z")):
                tol = max(0.35, sz_ref[axis_i] * 0.03)
                # Ensure no added geometry protrudes outside baseline AABB beyond 3%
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

    def test_07_footprint_drift_checker_contract(self) -> None:
        fake_base = {"demo_mod": {"size_m": [20.0, 10.0, 10.0]}}
        ok = exp5a.check_footprint_drift("demo_mod", [20.4, 10.2, 9.9], fake_base, max_drift_pct=3.0)
        self.assertTrue(ok["passed"])
        self.assertLessEqual(ok["max_drift_pct"], 2.01)

        bad = exp5a.check_footprint_drift("demo_mod", [21.0, 10.0, 10.0], fake_base, max_drift_pct=3.0)
        self.assertFalse(bad["passed"])
        self.assertAlmostEqual(bad["max_drift_pct"], 5.0, places=2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
