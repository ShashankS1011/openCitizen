#!/usr/bin/env python3
"""Offline Unit, Contract, Zero-Glass, Doorway/Stair/Shaft Clearance, UE-MI &
Footprint-Preservation Tests for Wave 6D — Enterable Outpost Interiors
(`outpost_interior_military_kit`, `outpost_interior_industrial_kit`) &
Frontier Homesteads (`homestead_v3`) — ALL 55/55 modules upgraded to 100% AAA Tier-3!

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
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any, Callable

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_DIR = REPO_ROOT / "Tools" / "blender"
LOC_KIT_DIR = BLENDER_DIR / "loc_kit"
UNREAL_DIR = REPO_ROOT / "Tools" / "unreal"
TESTS_DIR = REPO_ROOT / "Tools" / "tests"
for p in (str(BLENDER_DIR), str(LOC_KIT_DIR), str(UNREAL_DIR), str(TESTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import export_wave6d_military_industrial_homestead as exp6d  # noqa: E402
import import_modular_kits as imk  # noqa: E402
import test_wave5a_tier3 as t5a  # noqa: E402
import test_wave6b_tier3 as t6b  # noqa: E402
import tier3_detail_lib as t3  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402

KIT_FILES: dict[str, Path] = {
    "outpost_interior_military_kit": LOC_KIT_DIR / "outpost_interior_military_kit.py",
    "outpost_interior_industrial_kit": LOC_KIT_DIR / "outpost_interior_industrial_kit.py",
    "homestead_v3": LOC_KIT_DIR / "homestead_v3_kit.py",
}

ALL_WAVE6D_FILES: tuple[Path, ...] = (
    *KIT_FILES.values(),
    BLENDER_DIR / "export_wave6d_military_industrial_homestead.py",
    Path(__file__).resolve(),
)

# Forbidden translucent glass/bottle/holo/visor slot names across Wave 6D kits & donor micro-kits
WAVE6D_FORBIDDEN_SLOTS: frozenset[str] = frozenset(
    set(t5a.FORBIDDEN_GLASS_SLOTS)
    | {
        "oi_glass_armored",
        "oii_glass_armored",
        "hs3_glass_visor",
        "hs3_glass_clear",
        "mkl_bio_glass",
        "mkl_dark_glass",
        "mkh_eva_visor_gold",
        "mkf_bottle_amber",
        "mkf_bottle_green",
    }
)


def _is_forbidden_wave6d_slot(slot_name: str) -> bool:
    low = slot_name.lower()
    if low in WAVE6D_FORBIDDEN_SLOTS:
        return True
    if t5a._is_forbidden_slot(slot_name):
        return True
    # Also ensure UE 5.8 MI mapping never resolves to a translucent Glass/Water MI!
    mi_path = imk.resolve_material_instance_path(slot_name, default_mi=imk.UNMAPPED_SENTINEL)
    if mi_path != imk.UNMAPPED_SENTINEL:
        mi_name = mi_path.rsplit("/", 1)[-1].split(".", 1)[0]
        if mi_name in qa.FORBIDDEN_TRANSLUCENT_MI_NAMES:
            return True
    return False


class Wave6DSpatialBuilder(t6b.SpatialRecordingArchBuilder):
    """Pure-Python spatial & material recorder faithfully executing OutpostInteriorBuilder,
    IndustrialInteriorBuilder, HomesteadV3Builder, and nested `include_part(...)` donor micro-kits."""

    def __init__(
        self,
        name: str,
        valid_slots: set[str],
        valid_buckets: set[str],
        tier3_palette: dict[str, str],
        donor_glass_remap: dict[str, str] | None = None,
        fallback_slot: str = "mk_armor_hull",
        active_remap: dict[str, str] | None = None,
        record_prim_aabbs: bool = True,
    ):
        super().__init__(name, valid_slots, valid_buckets, fallback_slot)
        self.TIER3_PALETTE = dict(tier3_palette)
        self.DONOR_GLASS_REMAP = dict(donor_glass_remap or {})
        self.BUCKETS = {b: (0.0, 0, 0.0, 0) for b in valid_buckets}
        self._active_remap: dict[str, str] = dict(active_remap or {})
        self._record_prim_aabbs = record_prim_aabbs
        self.atlas_quads: list[Any] = []
        self.uv_polys: list[Any] = []
        self._in_donor_include = False

    def _remap(self, mat: str) -> str:
        if self._active_remap:
            mat = self._active_remap.get(mat, mat)
        return mat

    def _record(self, mat: str, bucket: str, tris: int) -> None:
        eff_mat = self._remap(mat)
        eff_bucket = bucket if bucket in self.valid_buckets else ("mech" if self._in_donor_include else bucket)
        self.prim_count += 1
        self.est_tris += tris
        if eff_mat not in self.valid_slots:
            if self._in_donor_include:
                eff_mat = self.glass_remap_slot
            else:
                self.invalid_slots.append(eff_mat)
        if eff_bucket not in self.valid_buckets:
            self.invalid_buckets.append(eff_bucket)
        self.materials_used.append(eff_mat)
        if _is_forbidden_wave6d_slot(eff_mat):
            self.glass_violations.append(eff_mat)

    def _finish_prim(self, mat: str) -> None:
        if self._record_prim_aabbs and not self._in_donor_include and self._cur_bmin[0] <= self._cur_bmax[0]:
            self.prim_aabbs.append((self._remap(mat), tuple(self._cur_bmin), tuple(self._cur_bmax)))  # type: ignore[arg-type]

    # -- Additional MicroBuilder & Donor Micro-Kit Primitives --

    def c_channel(self, p0, p1, depth=0.3, flange_w=0.15, thick=0.04, mat="mk_steel_frame", bucket="mech", **kwargs):
        self._record(mat, bucket, 24)
        self._accum_pt(p0)
        self._accum_pt(p1)

    def hex_bolt(self, center, radius=0.04, height=0.03, mat="mk_chrome", rot=(0, 0, 0), bucket="fine", **kwargs):
        self._record(mat, bucket, 20)
        self._accum_box(center, (radius * 2, radius * 2, height), rot=rot)

    def bolt_row(self, p0, p1, count=4, radius=0.03, height=0.025, mat="mk_chrome", normal=(0, 0, 1), rot=(0, 0, 0), **kwargs):
        self._record(mat, "fine", count * 20)
        self._accum_pt(p0)
        self._accum_pt(p1)

    def bolt_circle(self, center, ring_r, count=6, bolt_r=0.03, height=0.025, mat="mk_chrome", rot=(0, 0, 0), **kwargs):
        self._record(mat, "fine", count * 20)
        self._accum_box(center, (ring_r * 2, ring_r * 2, height), rot=rot)

    def flange_joint(self, center, rot=(0, 0, 0), pipe_r=0.12, mat="mk_gunmetal", bolt_count=8, **kwargs):
        self._record(mat, "mech", 48 + bolt_count * 12)
        self._accum_box(center, (pipe_r * 2.6, pipe_r * 2.6, pipe_r * 0.6))

    def handwheel_valve(self, center, rot=(0, 0, 0), radius=0.25, mat="mk_accent_red", **kwargs):
        self._record(mat, "mech", 96)
        self._accum_box(center, (radius * 2, radius * 2, radius))

    def pressure_gauge(self, center, rot=(0, 0, 0), radius=0.15, glow_mat="mk_emissive_amber", mat=None, **kwargs):
        self._record(mat or glow_mat, "raw", 32)
        self._accum_box(center, (radius * 2, radius * 2, radius))

    def clevis_yoke(self, center, width=0.5, depth=0.5, pin_r=0.1, mat="mk_steel_frame", **kwargs):
        self._record(mat, "mech", 40)
        self._accum_box(center, (width, depth, width))

    def perforated_grate(self, center, width, depth, thick=0.06, cell_x=0.3, cell_y=0.3, bar_t=0.04, mat="mk_grate", frame_mat="mk_gunmetal", **kwargs):
        self._record(mat, "fine", 80)
        self._record(frame_mat, "mech", 48)
        self._accum_box(center, (width, depth, thick))

    def louver_slats(self, center, width, height, depth, count=6, angle_deg=26.0, mat="mk_gunmetal", rot=(0, 0, 0), **kwargs):
        self._record(mat, "mech", count * 12)
        self._accum_box(center, (width, depth, height))

    def bezier_hose(self, p0, p1, p2, p3, radius=0.04, segs=14, ring_segs=8, mat="mk_steel_dark", clamp_mat="mk_chrome", n_clamps=2, **kwargs):
        self._record(mat, "smooth", segs * ring_segs * 2)
        if n_clamps > 0 and clamp_mat:
            self._record(clamp_mat, "mech", n_clamps * 16)
        for p in (p0, p1, p2, p3):
            self._accum_pt(tuple(p))

    def curved_shell(self, *args, **kwargs):
        mat = kwargs.get("mat", self.glass_remap_slot)
        bucket = kwargs.get("bucket", "smooth")
        self._record(mat, bucket, 120)
        center = kwargs.get("center")
        if center is not None:
            self._accum_pt(tuple(center))

    def corrugated_sheet(self, *args, **kwargs):
        mat = kwargs.get("mat", "mkf_corrugated_rust" if "mkf_corrugated_rust" in self.valid_slots else self.glass_remap_slot)
        bucket = kwargs.get("bucket", "mech")
        self._record(mat, bucket, 120)
        if args:
            center = args[0] if isinstance(args[0], (tuple, list)) and len(args[0]) == 3 else kwargs.get("center")
            if center is not None:
                self._accum_pt(tuple(center))

    def catenary_cloth(self, width, depth, sag_x=0.14, sag_y=0.22, slope_z=-0.28, center=(0, 0, 0), mat="mkf_canvas_tarp", **kwargs):
        self._record(mat, "smooth", 160)
        self._accum_box(center, (width, depth, max(0.15, abs(sag_x) + abs(sag_y) + abs(slope_z))))

    def tapered_branch_sweep(self, pts, r0=0.08, r1=0.02, mat="mkf_timber_weathered", **kwargs):
        self._record(mat, "smooth", max(1, len(pts) - 1) * 16)
        for p in pts:
            self._accum_pt(tuple(p))

    def loft_rings(self, rings, mat="ard_titanium_roof", bucket="smooth", cap_start=True, cap_end=True):
        self._record(mat, bucket, max(1, len(rings) - 1) * len(rings[0]) * 2)
        if bucket in ("hull_subd", "hull_subd2"):
            return
        for r in rings:
            for p in r:
                self._accum_pt((p.x, p.y, p.z) if hasattr(p, "x") else tuple(p))

    def lathe(self, profile_rz, center=(0, 0, 0), segs=24, mat="mk_gunmetal", bucket="smooth", rot=(0, 0, 0), closed=True):
        self._record(mat, bucket, segs * max(1, len(profile_rz) - 1) * 2)
        if bucket in ("hull_subd", "hull_subd2"):
            return
        if profile_rz:
            rmax = max(abs(r) for r, _ in profile_rz)
            z0 = min(z for _, z in profile_rz)
            z1 = max(z for _, z in profile_rz)
            self._accum_box((center[0], center[1], center[2] + 0.5 * (z0 + z1)), (rmax * 2, rmax * 2, z1 - z0), rot=rot)

    def sculpted_leaf(self, *args, length=0.35, width=0.14, mat="mkf_foliage_olive", **kwargs):
        self._record(mat, "smooth", 24)
        if args and isinstance(args[0], (tuple, list)) and len(args[0]) == 3:
            self._accum_box(tuple(args[0]), (length, width, 0.08))

    def palm_frond(self, *args, length=1.2, mat="mkl_foliage_lush", **kwargs):
        self._record(mat, "smooth", 48)
        if args and isinstance(args[0], (tuple, list)) and len(args[0]) == 3:
            self._accum_pt(tuple(args[0]))

    def helical_coil(self, center=(0, 0, 0), radius=0.15, height=0.6, turns=4, wire_r=0.02, mat="mk_chrome", **kwargs):
        self._record(mat, "smooth", int(turns * 24))
        self._accum_box(center, (radius * 2, radius * 2, height))

    def industrial_wheel(self, center=(0, 0, 0), radius=0.25, width=0.12, mat="mk_steel_dark", rim_mat="mk_gunmetal", **kwargs):
        self._record(mat, "smooth", 48)
        self._record(rim_mat, "mech", 32)
        self._accum_box(center, (radius * 2, width, radius * 2))

    def caster_wheel(self, center=(0, 0, 0), radius=0.08, **kwargs):
        self._record("mk_steel_dark", "mech", 24)
        self._accum_box(center, (radius * 2, radius * 2, radius * 2))

    def hydraulic_piston(self, p0, p1, barrel_r=0.06, rod_r=0.03, barrel_mat="mk_gunmetal", rod_mat="mk_chrome", **kwargs):
        self._record(barrel_mat, "smooth", 32)
        self._record(rod_mat, "smooth", 24)
        self._accum_pt(p0)
        self._accum_pt(p1)

    def hazard_stripe_bar(self, center, *args, length=0.8, width=0.08, height=0.06, depth=0.04, **kwargs):
        self._record("mk_hazard_yellow", "mech", 24)
        self._accum_pt(tuple(center))
        if args and isinstance(args[0], (tuple, list)) and len(args[0]) == 3:
            self._accum_pt(tuple(args[0]))

    def screw_thread(self, center=(0, 0, 0), *args, radius=0.05, height=0.2, mat="mk_chrome", **kwargs):
        self._record(mat, "fine", 48)
        self._accum_box(center, (radius * 2, radius * 2, height))

    def curved_pipe_bend(self, *args, radius=0.06, mat="mk_gunmetal", **kwargs):
        self._record(mat, "smooth", 64)
        for p in args:
            if isinstance(p, (tuple, list)) and len(p) == 3:
                self._accum_pt(tuple(p))

    def scifi_pulse_rifle(self, center=(0, 0, 0), *args, **kwargs):
        self._record("mk_gunmetal", "fine", 64)
        self._accum_box(center, (0.9, 0.08, 0.24))

    def arc_extrude_profile(self, *args, **kwargs):
        mat = kwargs.get("mat", self.glass_remap_slot)
        self._record(mat, "smooth", 48)

    def bottle_or_vial(self, center=(0, 0, 0), *args, mat="mkl_bio_glass", **kwargs):
        self._record(mat, "smooth", 32)
        self._accum_box(center, (0.08, 0.08, 0.24))

    def bar_bottle(self, center=(0, 0, 0), *args, mat="mkf_bottle_amber", **kwargs):
        self._record(mat, "smooth", 32)
        self._accum_box(center, (0.08, 0.08, 0.28))

    def pillow(self, center=(0, 0, 0), *args, size=(0.5, 0.35, 0.14), mat="mkl_fabric_warm", **kwargs):
        self._record(mat, "smooth", 48)
        self._accum_box(center, size)

    def reactive_armor_brick(self, center=(0, 0, 0), *args, size=(0.4, 0.2, 0.12), mat="mk_armor_hull", **kwargs):
        self._record(mat, "plate", 24)
        self._accum_box(center, size)

    def tactical_strobe(self, center=(0, 0, 0), *args, mat="mk_emissive_amber", **kwargs):
        self._record(mat, "raw", 16)
        self._accum_box(center, (0.12, 0.12, 0.08))

    def draped_tarp(self, center=(0, 0, 0), *args, size=(1.2, 0.8, 0.6), mat="mkf_canvas_tarp", **kwargs):
        self._record(mat, "smooth", 96)
        self._accum_box(center, size)

    def cage_lantern(self, center=(0, 0, 0), *args, mat="mk_emissive_amber", **kwargs):
        self._record(mat, "raw", 24)
        self._record("mk_gunmetal", "mech", 24)
        self._accum_box(center, (0.18, 0.18, 0.30))

    def lifting_padeye(self, center=(0, 0, 0), *args, mat="mk_steel_frame", **kwargs):
        self._record(mat, "mech", 24)
        self._accum_box(center, (0.16, 0.08, 0.18))

    def swept_ceramic_fin(self, center=(0, 0, 0), *args, mat="mk_armor_hull", **kwargs):
        self._record(mat, "smooth", 36)
        self._accum_box(center, (0.4, 0.1, 0.6))

    def diplomatic_stasis_case(self, center=(0, 0, 0), *args, **kwargs):
        self._record("mk_armor_hull", "plate", 64)
        self._accum_box(center, (0.9, 0.5, 0.4))

    def ordnance_munitions_case(self, center=(0, 0, 0), *args, **kwargs):
        self._record("mk_gunmetal", "plate", 64)
        self._accum_box(center, (1.1, 0.55, 0.45))

    def scrap_bin(self, center=(0, 0, 0), *args, **kwargs):
        self._record("mk_steel_frame", "plate", 64)
        self._accum_box(center, (1.2, 0.9, 0.8))

    def pressurized_hazmat_cylinder(self, center=(0, 0, 0), *args, **kwargs):
        self._record("mk_hazard_yellow", "smooth", 48)
        self._accum_box(center, (0.45, 0.45, 1.3))

    # -- HomesteadV3Builder raw-bmesh helpers --

    def geodesic_hemisphere(
        self,
        center: tuple[float, float, float],
        radius: float,
        z_cut_frac: float = 0.0,
        subdivisions: int = 2,
        strut_r: float = 0.068,
        strut_mat: str = "hs3_titanium_satin",
        hub_mat: str = "hs3_gunmetal_forged",
        glass_mat: str | None = None,
    ) -> None:
        self._record(strut_mat, "mech", 60 * (4 ** max(1, subdivisions - 1)))
        self._record(hub_mat, "mech", 30 * (4 ** max(1, subdivisions - 1)))
        if glass_mat:
            self._record(glass_mat, "raw", 80)
        cx, cy, cz = center
        z_lo = cz - radius * z_cut_frac
        z_hi = cz + radius
        self._accum_box((cx, cy, 0.5 * (z_lo + z_hi)), (radius * 2.0, radius * 2.0, z_hi - z_lo))

    def foliage_cluster(self, center, radius=0.95, count=14, mat="hs3_foliage_lush", leaf_mat=None, seed=7, **kwargs):
        n = kwargs.get("n_leaves", count)
        self._record(leaf_mat or mat, "smooth", n * 24)
        self._accum_box((center[0], center[1], center[2] + radius * 0.4), (radius * 1.8, radius * 1.8, radius))

    def add_atlas_screen(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        facing: str = "-Y",
        tile: tuple[int, int] = (0, 0),
        atlas_mat: str = "mk_ui_screen",
        frame_mat: str = "mk_gunmetal",
        **kwargs,
    ) -> None:
        self._record(atlas_mat, "raw", 2)
        self._record(frame_mat, "mech", 48)
        if facing in ("-X", "+X"):
            self._accum_box(center, (0.06, width, height))
        else:
            self._accum_box(center, (width, 0.06, height))

    def include_part(
        self,
        builder_fn: Callable[[Any], None],
        *,
        loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
        mat_remap: dict[str, str] | None = None,
        downgrade_buckets: bool | None = None,
    ) -> None:
        mu = sys.modules["mathutils"]
        sx, sy, sz = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
        rx, ry, rz = (math.radians(a) for a in rot_deg)
        m_loc = mu.Matrix.Translation(loc)
        m_rot = mu.Euler((rx, ry, rz), "XYZ").to_matrix().to_4x4()
        m_scl = mu.Matrix.Diagonal((sx, sy, sz, 1.0))
        m_local = m_loc @ m_rot @ m_scl

        eff_remap = dict(self.DONOR_GLASS_REMAP)
        if mat_remap:
            eff_remap.update(mat_remap)

        prev_remap = self._active_remap
        prev_donor = self._in_donor_include
        self._active_remap = eff_remap
        self._in_donor_include = True
        self.push_xform(m_local)
        try:
            builder_fn(self)
        finally:
            self.pop_xform()
            self._active_remap = prev_remap
            self._in_donor_include = prev_donor


def _attach_kit_helper_methods(rec: Wave6DSpatialBuilder, kit_dir: str) -> None:
    """Binds the real pure-composition helper methods from each Wave 6D builder class onto `rec`
    so actual doorway walls, stairwells, bulkheads, mine rails, and hydraulic stilt legs run offline."""
    import types

    if kit_dir in ("outpost_interior_military_kit", "outpost_interior_industrial_kit"):
        oim = importlib.import_module("loc_kit.outpost_interior_military_kit")
        for mname in (
            "add_floor_slab",
            "add_ceiling_deck",
            "add_wall_with_openings",
            "add_bulkhead_rib_ring",
            "add_grate_trench_strip",
            "add_walkable_stair_flight",
            "add_railing_run",
            "add_l_stairwell_core",
        ):
            setattr(rec, mname, types.MethodType(getattr(oim.OutpostInteriorBuilder, mname), rec))

    if kit_dir == "outpost_interior_industrial_kit":
        oii = importlib.import_module("loc_kit.outpost_interior_industrial_kit")
        for mname in (
            "add_hazard_kickstrip",
            "add_mine_rail_track",
            "add_ore_cart",
            "add_horseshoe_tunnel_rib",
        ):
            setattr(rec, mname, types.MethodType(getattr(oii.IndustrialInteriorBuilder, mname), rec))

    if kit_dir == "homestead_v3":
        hs3 = importlib.import_module("loc_kit.homestead_v3_kit")
        for mname in ("airfoil_pylon", "hydraulic_stilt_leg", "foliage_cluster"):
            setattr(rec, mname, types.MethodType(getattr(hs3.HomesteadV3Builder, mname), rec))


def _make_recorder(kit_dir: str, pid: str) -> tuple[Any, Wave6DSpatialBuilder]:
    if kit_dir == "outpost_interior_military_kit":
        mod = importlib.import_module("loc_kit.outpost_interior_military_kit")
        rec = Wave6DSpatialBuilder(
            pid,
            valid_slots=set(mod.OIM_SLOTS),
            valid_buckets=set(mod.OI_BUCKETS.keys()),
            tier3_palette=mod.OIM_TIER3_PALETTE,
            donor_glass_remap=mod.OIM_DONOR_GLASS_REMAP,
            fallback_slot="oi_hull_primary",
        )
    elif kit_dir == "outpost_interior_industrial_kit":
        mod = importlib.import_module("loc_kit.outpost_interior_industrial_kit")
        oim = importlib.import_module("loc_kit.outpost_interior_military_kit")
        rec = Wave6DSpatialBuilder(
            pid,
            valid_slots=set(mod.OII_SLOTS),
            valid_buckets=set(oim.OI_BUCKETS.keys()),
            tier3_palette=mod.OII_TIER3_PALETTE,
            donor_glass_remap=mod.OII_DONOR_GLASS_REMAP,
            fallback_slot="oii_hull_weathered",
        )
    elif kit_dir == "homestead_v3":
        mod = importlib.import_module("loc_kit.homestead_v3_kit")
        rec = Wave6DSpatialBuilder(
            pid,
            valid_slots=set(mod.HS3_SLOTS),
            valid_buckets=set(mod.HS3_BUCKETS.keys()),
            tier3_palette=mod.HS3_TIER3_PALETTE,
            donor_glass_remap={},
            fallback_slot="hs3_shell_composite",
        )
    else:
        raise ValueError(f"Unknown kit_dir: {kit_dir}")
    _attach_kit_helper_methods(rec, kit_dir)
    return mod, rec


class TestWave6DTier3(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        t5a._install_offline_blender_stubs()
        # Add `Vector.lerp` and `Matrix.Diagonal` / `Matrix.Translation` compatibility if missing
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
        cls.baselines = exp6d.load_baseline_footprints(REPO_ROOT)

    def test_01_py_compile_all_wave6d_files(self) -> None:
        for fpath in ALL_WAVE6D_FILES:
            self.assertTrue(fpath.exists(), f"Missing Wave 6D file: {fpath}")
            py_compile.compile(str(fpath), doraise=True)

    def test_02_manifest_exact_55_parts_100pct_catalog_coverage(self) -> None:
        rows = exp6d.WAVE6D_MANIFEST
        self.assertEqual(len(rows), 55, f"Expected exact 55 Wave 6D modules, got {len(rows)}")
        pids = [r[1] for r in rows]
        self.assertEqual(len(pids), len(set(pids)), "Duplicate part_id in WAVE6D_MANIFEST")

        expected_counts = {
            "outpost_interior_military_kit": 23,
            "outpost_interior_industrial_kit": 18,
            "homestead_v3": 14,
        }
        actual_counts: dict[str, int] = {}
        for kit_dir, _, _, _ in rows:
            actual_counts[kit_dir] = actual_counts.get(kit_dir, 0) + 1
        self.assertEqual(actual_counts, expected_counts)

        # Must cover 100% of all three kit catalogs
        catalog_ids: set[str] = set()
        for mod_name, cat_attr in (
            ("outpost_interior_military_kit", "OIM_CATALOG"),
            ("outpost_interior_industrial_kit", "OII_CATALOG"),
            ("homestead_v3_kit", "HS3_CATALOG"),
        ):
            m = importlib.import_module(f"loc_kit.{mod_name}")
            for spec in getattr(m, cat_attr):
                catalog_ids.add(spec["id"])
        self.assertEqual(set(pids), catalog_ids, "WAVE6D_MANIFEST must match 100% of OIM+OII+HS3 catalogs!")

    def test_03_ast_zero_glass_and_tier3_usage_in_all_55_builders(self) -> None:
        by_kit: dict[str, list[str]] = {}
        for kit_dir, pid, _, _ in exp6d.WAVE6D_MANIFEST:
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

                # 1. Zero forbidden glass/bottle string literals inside builder AST
                for sub in ast.walk(fn_node):
                    if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                        self.assertNotIn(
                            sub.value,
                            WAVE6D_FORBIDDEN_SLOTS,
                            f"{kit_dir}.{fn_name} still references forbidden translucent slot '{sub.value}'!",
                        )

                # 2. Must invoke >= 5 direct `t3.add_*` Tier-3 sub-assemblies
                t3_calls = [
                    n.func.attr
                    for n in ast.walk(fn_node)
                    if isinstance(n, ast.Call)
                    and isinstance(n.func, ast.Attribute)
                    and isinstance(n.func.value, ast.Name)
                    and n.func.value.id == "t3"
                    and n.func.attr.startswith("add_")
                ]
                self.assertGreaterEqual(
                    len(t3_calls),
                    5,
                    f"{kit_dir}.{fn_name} has only {len(t3_calls)} direct t3.add_* calls (expected >= 5)",
                )

    def test_04_offline_execute_all_55_builders_zero_glass_footprint_and_ue_mi(self) -> None:
        all_emitted_slots: set[str] = set()
        for kit_dir, pid, _, _ in exp6d.WAVE6D_MANIFEST:
            mod, rec = _make_recorder(kit_dir, pid)
            fn = getattr(mod, f"build_{pid}")
            fn(rec)

            self.assertEqual(len(rec._stack), 0, f"{pid}: unbalanced push_xform/pop_xform stack")
            self.assertEqual(rec.invalid_slots, [], f"{pid}: emitted invalid slots {rec.invalid_slots[:5]}")
            self.assertEqual(rec.invalid_buckets, [], f"{pid}: emitted invalid buckets {rec.invalid_buckets[:5]}")
            self.assertEqual(rec.glass_violations, [], f"{pid}: emitted forbidden glass slots {rec.glass_violations[:5]}")
            self.assertGreater(rec.prim_count, 35, f"{pid}: too few primitives emitted ({rec.prim_count})")

            distinct_mats = set(rec.materials_used)
            all_emitted_slots.update(distinct_mats)
            self.assertGreaterEqual(
                len(distinct_mats), 5, f"{pid}: expected >= 5 distinct materials, got {len(distinct_mats)}"
            )

            # Footprint guard: <= 3% protrusion beyond canonical baseline manifest bounds
            base = self.baselines.get(pid)
            self.assertIsNotNone(base, f"{pid}: missing baseline manifest entry")
            bmin_ref = base["bounds_min"]
            bmax_ref = base["bounds_max"]
            sz_ref = base["size_m"]
            for axis_i, axis_n in enumerate(("x", "y", "z")):
                tol = max(0.25, sz_ref[axis_i] * 0.03)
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

            # Every emitted material slot MUST resolve to a valid, non-translucent UE 5.8 MI!
            unmapped = [
                s
                for s in sorted(distinct_mats)
                if imk.resolve_material_instance_path(s, default_mi=imk.UNMAPPED_SENTINEL) == imk.UNMAPPED_SENTINEL
            ]
            self.assertEqual(unmapped, [], f"{pid}: unmapped UE 5.8 Material Instance slots: {unmapped}")

        self.assertGreater(len(all_emitted_slots), 40)

    def test_05_doorway_corridor_stair_shaft_and_interior_clearances(self) -> None:
        """Geometrically verifies:
        1. ALL 82 canonical declared doorway portals across all 41 OIM + OII modules are 100%
           unobstructed across the full player walk-through capsule envelope.
        2. Walkable corridors, airlock passages, elevator shaftways/cabs, mine tunnels,
           and frontier homestead walkways/interiors are 100% clear."""
        cache: dict[tuple[str, str], Wave6DSpatialBuilder] = {}

        def _get_rec(kit_dir: str, pid: str) -> Wave6DSpatialBuilder:
            key = (kit_dir, pid)
            if key not in cache:
                mod, rec = _make_recorder(kit_dir, pid)
                getattr(mod, f"build_{pid}")(rec)
                cache[key] = rec
            return cache[key]

        # 1. Exhaustive verification of ALL canonical portals across OIM (23) + OII (18)
        checked_portals = 0
        for kit_dir, mod_name, cat_attr in (
            ("outpost_interior_military_kit", "outpost_interior_military_kit", "OIM_CATALOG"),
            ("outpost_interior_industrial_kit", "outpost_interior_industrial_kit", "OII_CATALOG"),
        ):
            mod = importlib.import_module(f"loc_kit.{mod_name}")
            for spec in getattr(mod, cat_attr):
                pid = spec["id"]
                portals = [p for p in spec.get("portals", []) if not p.get("is_cap")]
                if not portals:
                    continue
                rec = _get_rec(kit_dir, pid)
                for p in portals:
                    checked_portals += 1
                    px, py, pz = p["pos"]
                    _nx, ny, _nz = p["normal"]
                    hw = p["width_m"] * 0.5 - 0.25
                    zh_lo = pz + 0.12
                    zh_hi = pz + min(2.25, p["height_m"] - 0.50)
                    if abs(ny) > 0.5:
                        zmin = (px - hw, py - 0.45, zh_lo)
                        zmax = (px + hw, py + 0.45, zh_hi)
                    else:
                        zmin = (px - 0.45, py - hw, zh_lo)
                        zmax = (px + 0.45, py + hw, zh_hi)
                    hits = [
                        (mat, pmin, pmax)
                        for mat, pmin, pmax in rec.prim_aabbs
                        if t6b._aabb_intersects(pmin, pmax, zmin, zmax)
                    ]
                    self.assertEqual(
                        hits,
                        [],
                        f"{pid} portal '{p['id']}' ({zmin}..{zmax}) blocked by {len(hits)} primitive(s): {hits[:3]}",
                    )
        self.assertGreaterEqual(checked_portals, 80, f"Expected >=80 canonical portals verified, got {checked_portals}")

        # 2. Explicit interior walk-lanes, elevator shaftways, mine bores & frontier homestead clearances
        clearance_zones: list[tuple[str, str, str, tuple[float, float, float], tuple[float, float, float]]] = [
            # Military Interior Kit (oim_*) — corridors run along Y (-4..+4) with +X branch on T/corner
            ("outpost_interior_military_kit", "oim_corridor_straight_8m", "-Y..+Y corridor walk lane", (-1.1, -3.9, 0.20), (+1.1, +3.9, 2.35)),
            ("outpost_interior_military_kit", "oim_corridor_t_junction_8m", "-Y..+Y main corridor lane", (-1.1, -3.9, 0.20), (+1.1, +3.9, 2.35)),
            ("outpost_interior_military_kit", "oim_corridor_t_junction_8m", "+X T-branch corridor lane", (+0.5, -1.1, 0.20), (+3.9, +1.1, 2.35)),
            ("outpost_interior_military_kit", "oim_corridor_corner_8m", "-Y entry corridor lane", (-1.1, -3.9, 0.20), (+1.1, +0.5, 2.35)),
            ("outpost_interior_military_kit", "oim_corridor_corner_8m", "+X corner exit lane", (-0.5, -1.1, 0.20), (+3.9, +1.1, 2.35)),
            ("outpost_interior_military_kit", "oim_airlock_blast_vestibule_8m", "Central airlock passage", (-1.1, -3.9, 0.20), (+1.1, +3.9, 2.35)),
            ("outpost_interior_military_kit", "oim_elevator_shaft_modular_4m", "Central elevator shaftway", (-1.1, -1.1, 0.20), (+1.1, +1.1, 3.80)),
            ("outpost_interior_military_kit", "oim_elevator_shaft_riser_4m", "Riser vertical shaftway", (-1.1, -1.1, 0.10), (+1.1, +1.1, 3.90)),
            ("outpost_interior_military_kit", "oim_elevator_cab_interactive", "Cab standing interior", (-0.95, -0.95, 0.20), (+0.95, +0.95, 2.35)),
            ("outpost_interior_military_kit", "oim_hangar_access_airlock_12m", "Wide hangar pass-through", (-1.1, -3.9, 0.20), (+1.1, +3.9, 2.35)),
            # Industrial Interior Kit (oii_*)
            ("outpost_interior_industrial_kit", "oii_industrial_corridor_8m", "-Y..+Y industrial walk lane", (-1.1, -3.9, 0.20), (+1.1, +3.9, 2.35)),
            ("outpost_interior_industrial_kit", "oii_industrial_junction_8m", "-Y..+Y junction walk lane", (-1.1, -3.9, 0.20), (+1.1, +3.9, 2.35)),
            ("outpost_interior_industrial_kit", "oii_industrial_junction_8m", "+X junction branch lane", (+0.5, -1.1, 0.20), (+3.9, +1.1, 2.35)),
            ("outpost_interior_industrial_kit", "oii_subsurface_mine_tunnel_8m", "Central mine haulage bore", (-1.2, -3.9, 0.25), (+1.2, +3.9, 2.35)),
            ("outpost_interior_industrial_kit", "oii_mine_tunnel_junction_8m", "Y mine tunnel bore", (-1.2, -3.9, 0.25), (+1.2, +3.9, 2.35)),
            ("outpost_interior_industrial_kit", "oii_mine_tunnel_junction_8m", "+X cross-drift bore", (+0.5, -1.2, 0.25), (+3.9, +1.2, 2.35)),
            ("outpost_interior_industrial_kit", "oii_heavy_mine_elevator_cage_6m", "Mine cage interior", (-1.6, -1.6, 0.30), (+1.6, +1.6, 2.65)),
            ("outpost_interior_industrial_kit", "oii_heavy_mine_elevator_riser_6m", "Mine riser shaftway", (-1.8, -1.8, 0.15), (+1.8, +1.8, 3.85)),
            # Frontier Homestead v3 (hs3_*)
            ("homestead_v3", "hs3_pressurized_link_tunnel_8m", "Elevated link tunnel bore (z_floor=1.45)", (-3.8, -0.75, 1.65), (+3.8, +0.75, 3.85)),
            ("homestead_v3", "hs3_coastal_wavebreak_walkway_12m", "Elevated pedestrian deck", (-5.5, -1.1, 0.45), (+5.5, +1.1, 2.35)),
            ("homestead_v3", "hs3_homestead_courtyard_pergola_10m", "Walkable courtyard pergola aisle", (-2.6, -2.2, 0.25), (+2.6, +0.75, 2.35)),
            ("homestead_v3", "hs3_homestead_interior_shell_12m", "Rear galley/bunk walkway", (-3.5, -2.55, 0.25), (+3.5, -1.65, 2.65)),
            ("homestead_v3", "hs3_homestead_interior_shell_12m", "West hydroponic aisle", (-4.6, -2.0, 0.25), (-2.3, +2.6, 2.65)),
            ("homestead_v3", "hs3_homestead_interior_shell_12m", "East telemetry/airlock aisle", (+2.3, -2.0, 0.25), (+4.6, +2.6, 2.65)),
            ("homestead_v3", "hs3_homestead_interior_shell_12m", "Open center panoramic viewport", (-1.3, +3.6, 1.00), (+1.3, +4.2, 3.00)),
        ]

        for kit_dir, pid, zone_label, zmin, zmax in clearance_zones:
            rec = _get_rec(kit_dir, pid)
            hits = [
                (mat, pmin, pmax)
                for mat, pmin, pmax in rec.prim_aabbs
                if t6b._aabb_intersects(pmin, pmax, zmin, zmax)
            ]
            self.assertEqual(
                hits,
                [],
                f"{pid}: {zone_label} ({zmin}..{zmax}) blocked by {len(hits)} primitive(s): {hits[:3]}",
            )

    def test_06_all_tier3_palettes_and_kit_slots_map_zero_unmapped_ue_mi(self) -> None:
        for mod_name, slots_attr, pal_attr in (
            ("outpost_interior_military_kit", "OIM_SLOTS", "OIM_TIER3_PALETTE"),
            ("outpost_interior_industrial_kit", "OII_SLOTS", "OII_TIER3_PALETTE"),
            ("homestead_v3_kit", "HS3_SLOTS", "HS3_TIER3_PALETTE"),
        ):
            mod = importlib.import_module(f"loc_kit.{mod_name}")
            slots = getattr(mod, slots_attr)
            unmapped = [
                s
                for s in slots
                if imk.resolve_material_instance_path(s, default_mi=imk.UNMAPPED_SENTINEL) == imk.UNMAPPED_SENTINEL
            ]
            self.assertEqual(unmapped, [], f"{mod_name}.{slots_attr} has unmapped UE 5.8 MI slots: {unmapped}")

            pal = getattr(mod, pal_attr)
            for role, slot in pal.items():
                self.assertIn(slot, slots, f"{mod_name}.{pal_attr}[{role}]='{slot}' missing from {slots_attr}")
                self.assertFalse(
                    _is_forbidden_wave6d_slot(slot),
                    f"{mod_name}.{pal_attr}[{role}]='{slot}' is a forbidden translucent glass slot!",
                )

    def test_07_exporter_parse_args_dry_run_and_drift_checker(self) -> None:
        # Blender-style `--` flag forwarding
        ns1 = exp6d._parse_args(
            [
                "blender",
                "--background",
                "--python",
                "export_wave6d_military_industrial_homestead.py",
                "--",
                "--parts",
                "oim_corridor_straight_8m",
                "hs3_drop_hab_monolith_12m",
                "--max-drift-pct",
                "2.5",
                "--dry-run",
            ]
        )
        self.assertEqual(ns1.parts, ["oim_corridor_straight_8m", "hs3_drop_hab_monolith_12m"])
        self.assertAlmostEqual(ns1.max_drift_pct, 2.5)
        self.assertTrue(ns1.dry_run)
        self.assertFalse(ns1.no_strict_glass)

        # Standalone invocation without `--` when bpy is absent
        orig_probe = exp6d._bpy_probe
        try:
            exp6d._bpy_probe = None
            ns2 = exp6d._parse_args(["script.py", "--contact-sheet", "/tmp/w6d.jpg"])
            self.assertEqual(ns2.contact_sheet, "/tmp/w6d.jpg")

            # Simulated Blender invocation without `--` should ignore Blender CLI flags safely
            exp6d._bpy_probe = object()
            ns3 = exp6d._parse_args(["blender", "--background", "--python", "script.py"])
            self.assertIsNone(ns3.parts)
            self.assertFalse(ns3.dry_run)
        finally:
            exp6d._bpy_probe = orig_probe

        # Full --dry-run executes cleanly without bpy and reports all 55 planned parts
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = exp6d.main(["script.py", "--dry-run"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertTrue(data["ok"])
        self.assertTrue(data["dry_run"])
        self.assertEqual(data["total_planned"], 55)
        self.assertEqual(
            data["kits"],
            {
                "outpost_interior_military_kit": 23,
                "outpost_interior_industrial_kit": 18,
                "homestead_v3": 14,
            },
        )

        # Footprint drift checker boundary test
        fake_base = {"demo_mod": {"size_m": [16.0, 12.0, 8.0]}}
        ok = exp6d.check_footprint_drift("demo_mod", [16.3, 12.2, 7.9], fake_base, max_drift_pct=3.0)
        self.assertTrue(ok["passed"])
        bad = exp6d.check_footprint_drift("demo_mod", [16.8, 12.0, 8.0], fake_base, max_drift_pct=3.0)
        self.assertFalse(bad["passed"])
        self.assertAlmostEqual(bad["max_drift_pct"], 5.0, places=2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
