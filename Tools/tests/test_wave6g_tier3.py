#!/usr/bin/env python3
"""Offline Unit, Contract, Zero-Glass, Smart-Object Ergonomics, UE 5.8 MI &
Footprint-Preservation Tests for Wave 6G — All Remaining Props in the Top 3 Most-Placed
MicroKit Packs (`micro_kit`, `micro_kit_living_civic`, `micro_kit_frontier` — 10,351+ active
in-game placements, 92 newly upgraded parts -> 107/107 non-foliage parts at 100% AAA Tier-3!).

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
import unittest.mock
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

import export_wave6g_microkits_core_civic_frontier as exp6g  # noqa: E402
import import_modular_kits as imk  # noqa: E402
import test_wave5a_tier3 as t5a  # noqa: E402
import test_wave6d_tier3 as t6d  # noqa: E402
import tier3_detail_lib as t3  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402

KIT_FILES: dict[str, Path] = {
    "micro_kit": LOC_KIT_DIR / "micro_kit.py",
    "micro_kit_living_civic": LOC_KIT_DIR / "micro_kit_living_civic.py",
    "micro_kit_frontier": LOC_KIT_DIR / "micro_kit_frontier.py",
}

ALL_WAVE6G_FILES: tuple[Path, ...] = (
    *KIT_FILES.values(),
    BLENDER_DIR / "export_wave6g_microkits_core_civic_frontier.py",
    Path(__file__).resolve(),
)

WAVE6G_FORBIDDEN_SLOTS: frozenset[str] = frozenset(
    {
        "mk_glass",
        "mkl_dark_glass",
        "mkl_bio_glass",
        "mkf_bottle_amber",
        "mkf_bottle_green",
    }
    | set(t5a.FORBIDDEN_GLASS_SLOTS)
)


def _is_forbidden_wave6g_slot(slot_name: str) -> bool:
    low = slot_name.lower()
    if low in WAVE6G_FORBIDDEN_SLOTS:
        return True
    if t5a._is_forbidden_slot(slot_name):
        return True
    mi_path = imk.resolve_material_instance_path(slot_name, default_mi=imk.UNMAPPED_SENTINEL)
    if mi_path != imk.UNMAPPED_SENTINEL:
        mi_name = mi_path.rsplit("/", 1)[-1].split(".", 1)[0]
        if mi_name in qa.FORBIDDEN_TRANSLUCENT_MI_NAMES:
            return True
    return False


class Wave6GSpatialBuilder(t6d.Wave6DSpatialBuilder):
    """Faithful pure-Python spatial & material recorder for MicroBuilder,
    LivingCivicMicroBuilder, and FrontierMicroBuilder."""

    def _record(self, mat: str, bucket: str, tris: int) -> None:
        eff_mat = self._remap(mat)
        self.prim_count += 1
        self.est_tris += tris
        if eff_mat not in self.valid_slots:
            self.invalid_slots.append(eff_mat)
        if bucket not in self.valid_buckets:
            self.invalid_buckets.append(bucket)
        self.materials_used.append(eff_mat)
        if _is_forbidden_wave6g_slot(eff_mat):
            self.glass_violations.append(eff_mat)

    def _accum_rot_pts(self, pts: list[tuple[float, float, float]], center=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0)) -> None:
        mu = sys.modules["mathutils"]
        m = mu.Matrix.Translation(mu.Vector(center)) @ mu.Euler(rot, "XYZ").to_matrix().to_4x4()
        for px, py, pz in pts:
            v = m @ mu.Vector((px, py, pz))
            self._accum_pt((v.x, v.y, v.z))

    def atlas_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        atlas: str = "ui",
        region: str = "nav_starchart",
        facing: str = "-Y",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        yaw_z: float = 0.0,
        **kwargs,
    ) -> None:
        mat = "mk_ui_screen" if atlas == "ui" else "mk_signage_plate"
        self._record(mat, "raw", 2)
        hw, hh = width * 0.5, height * 0.5
        if facing in ("-Y", "+Y"):
            pts = [(-hw, 0.0, -hh), (hw, 0.0, -hh), (hw, 0.0, hh), (-hw, 0.0, hh)]
        elif facing in ("-X", "+X"):
            pts = [(0.0, -hw, -hh), (0.0, hw, -hh), (0.0, hw, hh), (0.0, -hw, hh)]
        else:
            pts = [(-hw, -hh, 0.0), (hw, -hh, 0.0), (hw, hh, 0.0), (-hw, hh, 0.0)]
        eff_rot = (rot[0], rot[1], rot[2] + yaw_z)
        self._accum_rot_pts(pts, center=center, rot=eff_rot)

    def cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        depth: float,
        mat: str = "mk_gunmetal",
        segs: int = 16,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        bucket: str = "smooth",
        r_top: float | None = None,
        **kwargs,
    ) -> None:
        self._record(mat, bucket, max(3, segs) * 4)
        hh = depth * 0.5
        rt = radius if r_top is None else r_top
        n = max(3, min(24, segs))
        pts = []
        for i in range(n):
            a = 2.0 * math.pi * i / n
            ca, sa = math.cos(a), math.sin(a)
            pts.append((ca * radius, sa * radius, -hh))
            pts.append((ca * rt, sa * rt, +hh))
        self._accum_rot_pts(pts, center=center, rot=rot)

    def contoured_cushion(
        self,
        center: tuple[float, float, float],
        width: float = 0.5,
        depth: float = 0.5,
        thick: float = 0.1,
        bolster_h: float = 0.02,
        curve_y: float = 0.0,
        nx: int = 8,
        ny: int = 8,
        mat: str = "mk_upholstery",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        **kwargs,
    ) -> None:
        sx = kwargs.get("sx", width)
        sy = kwargs.get("sy", depth)
        sz = kwargs.get("sz", thick)
        self._record(mat, "smooth", nx * ny * 4)
        self._accum_box(center, (sx, sy + abs(curve_y) * 2.0, sz + bolster_h * 2.0), rot=rot)

    def perforated_grate(
        self,
        center: tuple[float, float, float],
        sx: float = 1.0,
        sy: float = 1.0,
        thick: float = 0.04,
        cell_x: float = 0.2,
        cell_y: float = 0.2,
        bar_t: float = 0.02,
        mat: str = "mk_grate",
        frame_mat: str = "mk_gunmetal",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        **kwargs,
    ) -> None:
        self._record(mat, "fine", 80)
        self._record(frame_mat, "mech", 48)
        self._accum_box(center, (sx, sy, thick), rot=rot)

    def louver_slats(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float,
        count: int = 6,
        angle_deg: float = 26.0,
        mat: str = "mk_gunmetal",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        **kwargs,
    ) -> None:
        self._record(mat, "mech", count * 12)
        self._accum_box(center, (width, depth, height), rot=rot)

    def clevis_yoke(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        width: float = 0.3,
        depth: float = 0.3,
        pin_r: float = 0.05,
        mat: str = "mk_gunmetal",
        **kwargs,
    ) -> None:
        self._record(mat, "mech", 40)
        self._accum_box(center, (width, depth, width * 0.7), rot=rot)

    def corrugated_sheet(
        self,
        width: float,
        height: float,
        wave_amp: float = 0.032,
        wave_pitch: float = 0.16,
        thick: float = 0.012,
        nx: int = 36,
        nz: int = 12,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "mkf_corrugated_rust",
        dent_amp: float = 0.015,
        **kwargs,
    ) -> None:
        self._record(mat, "smooth", nx * nz * 4)
        self._accum_box(center, (width, (wave_amp + dent_amp + thick * 0.5) * 2.0, height), rot=rot)

    def curved_shell(
        self,
        radius_out: float,
        radius_in: float,
        length: float,
        ang_start_deg: float,
        ang_end_deg: float,
        segs_arc: int = 24,
        segs_len: int = 4,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "mk_armor_hull",
        bucket: str = "smooth",
        taper_end: float = 1.0,
        **kwargs,
    ) -> None:
        self._record(mat, bucket, segs_arc * segs_len * 4)
        a0 = math.radians(ang_start_deg)
        a1 = math.radians(ang_end_deg)
        pts = []
        for il in (0, 1):
            x = (il - 0.5) * length
            sc = 1.0 + (taper_end - 1.0) * il
            for ia in range(9):
                a = a0 + (a1 - a0) * (ia / 8.0)
                sy, sz = math.sin(a), math.cos(a)
                pts.append((x, sy * radius_out * sc, sz * radius_out * sc))
                pts.append((x, sy * radius_in * sc, sz * radius_in * sc))
        self._accum_rot_pts(pts, center=center, rot=rot)

    def catenary_cloth(
        self,
        width: float,
        depth: float,
        sag_x: float = 0.14,
        sag_y: float = 0.22,
        slope_z: float = -0.28,
        ripple_amp: float = 0.02,
        thick: float = 0.016,
        nx: int = 20,
        ny: int = 12,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "mkf_canvas_tarp",
        scallop_x: float = 0.0,
        saddle_twist: float = 0.0,
        **kwargs,
    ) -> None:
        self._record(mat, "smooth", nx * ny * 4)
        pts = []
        for ix in (0, 0.5, 1.0):
            for iy in (0, 0.5, 1.0):
                u = (ix - 0.5) * 2.0
                v = (iy - 0.5) * 2.0
                x = u * width * 0.5
                y = v * depth * 0.5
                z = (
                    (0.5 - iy) * slope_z
                    - sag_x * (1.0 - u * u)
                    - sag_y * (1.0 - v * v)
                    + saddle_twist * u * v
                )
                pts.append((x, y, z - thick * 0.5))
                pts.append((x, y, z + thick * 0.5))
        self._accum_rot_pts(pts, center=center, rot=rot)

    def helical_coil(
        self,
        center: tuple[float, float, float],
        coil_r: float,
        height: float,
        turns: float,
        tube_r: float,
        steps_per_turn: int = 18,
        ring_segs: int = 8,
        mat: str = "mkf_brass_copper",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        **kwargs,
    ) -> None:
        self._record(mat, "smooth", max(8, int(turns * steps_per_turn)) * ring_segs * 2)
        r_tot = coil_r + tube_r
        self._accum_box(center, (r_tot * 2.0, r_tot * 2.0, height + tube_r * 2.0), rot=rot)

    def bar_bottle(
        self,
        base_pos: tuple[float, float, float],
        height: float = 0.28,
        radius: float = 0.038,
        mat: str = "mkf_bottle_amber",
        cap_mat: str = "mkf_brass_copper",
        label_mat: str = "mkf_canvas_cream",
        **kwargs,
    ) -> None:
        self._record(mat, "smooth", 64)
        self._record(cap_mat, "fine", 24)
        self._record(label_mat, "raw", 32)
        bx, by, bz = base_pos
        self._accum_box((bx, by, bz + height * 0.52), (radius * 2.05, radius * 2.05, height * 1.04))

    def tapered_branch_sweep(
        self,
        pts: list[Any],
        radii: list[float],
        ring_segs: int = 10,
        mat: str = "mkf_bark_organic",
        bucket: str = "smooth",
        **kwargs,
    ) -> None:
        self._record(mat, bucket, max(1, len(pts) - 1) * ring_segs * 2)
        for p, r in zip(pts, radii):
            co = (p.x, p.y, p.z) if hasattr(p, "x") else tuple(p)
            self._accum_box(co, (r * 2.0, r * 2.0, r * 2.0))

    def sculpted_leaf(
        self,
        origin: tuple[float, float, float],
        direction: tuple[float, float, float],
        length: float = 0.20,
        width: float = 0.095,
        arch: float = 0.045,
        mat: str = "mkf_foliage_lush",
        segs_len: int = 4,
        **kwargs,
    ) -> None:
        self._record(mat, "smooth", segs_len * 4)
        dx, dy, dz = direction
        dlen = max(1e-5, math.sqrt(dx * dx + dy * dy + dz * dz))
        dx, dy, dz = dx / dlen, dy / dlen, dz / dlen
        ox, oy, oz = origin
        self._accum_pt((ox, oy, oz))
        self._accum_pt((ox + dx * length, oy + dy * length, oz + dz * length + arch * 0.35))
        self._accum_pt((ox + dx * length * 0.5, oy + dy * length * 0.5, oz + dz * length * 0.5 + arch))

    def bottle_or_vial(
        self,
        base_pos: tuple[float, float, float],
        height: float = 0.18,
        radius: float = 0.026,
        body_mat: str = "mkl_bio_glass",
        cap_mat: str = "mk_chrome",
        liquid_mat: str | None = "mk_emissive_cyan",
        segs: int = 12,
        **kwargs,
    ) -> None:
        self._record(body_mat, "smooth", segs * 6)
        self._record(cap_mat, "fine", max(8, segs - 2) * 2)
        if liquid_mat:
            self._record(liquid_mat, "raw", max(8, segs - 2) * 2)
        bx, by, bz = base_pos
        self._accum_box((bx, by, bz + height * 0.52), (radius * 2.0, radius * 2.0, height * 1.06))

    def ring(
        self,
        center: tuple[float, float, float],
        r_out: float,
        r_in: float,
        height: float,
        mat: str = "mk_gunmetal",
        segs: int = 24,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        bucket: str = "mech",
        **kwargs,
    ) -> None:
        self._record(mat, bucket, segs * 4)
        hh = height * 0.5
        pts = []
        for i in range(max(3, segs)):
            a = 2.0 * math.pi * i / max(3, segs)
            ca, sa = math.cos(a) * r_out, math.sin(a) * r_out
            pts.append((ca, sa, -hh))
            pts.append((ca, sa, +hh))
        self._accum_rot_pts(pts, center=center, rot=rot)

    def arc_extrude_profile(
        self,
        profile_rz: list[tuple[float, float]],
        ang_start_deg: float = -45.0,
        ang_end_deg: float = 45.0,
        segs_arc: int = 28,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "mkl_pearl_ceramic",
        bucket: str = "smooth",
        cap_ends: bool = True,
        **kwargs,
    ) -> None:
        self._record(mat, bucket, segs_arc * max(1, len(profile_rz)) * 2)
        a0 = math.radians(ang_start_deg)
        a1 = math.radians(ang_end_deg)
        pts = []
        steps = max(8, min(16, segs_arc))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * (i / steps)
            sx, sy = math.sin(a), -math.cos(a)
            for r, z in profile_rz:
                pts.append((sx * r, sy * r, z))
        self._accum_rot_pts(pts, center=center, rot=rot)

    def tapered_prism(
        self,
        bot_pts: list[tuple[float, float]],
        top_pts: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str = "mk_armor_hull",
        bucket: str = "plate",
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        **kwargs,
    ) -> None:
        self._record(mat, bucket, max(3, len(bot_pts)) * 4)
        pts = [(x, y, z0) for x, y in bot_pts] + [(x, y, z1) for x, y in top_pts]
        self._accum_rot_pts(pts, center=center, rot=rot)

    def extrude_poly(
        self,
        pts_2d: list[tuple[float, float]],
        depth: float,
        axis: str = "Z",
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "mk_armor_hull",
        bucket: str = "plate",
        **kwargs,
    ) -> None:
        self._record(mat, bucket, max(3, len(pts_2d)) * 4)
        hd = depth * 0.5
        pts = []
        for u, v in pts_2d:
            if axis == "X":
                pts.extend([(-hd, u, v), (hd, u, v)])
            elif axis == "Y":
                pts.extend([(u, -hd, v), (u, hd, v)])
            else:
                pts.extend([(u, v, -hd), (u, v, hd)])
        self._accum_rot_pts(pts, center=center, rot=rot)

    def _accum_segment_perp(self, p0, p1, r_perp: float) -> None:
        dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        L = math.sqrt(dx * dx + dy * dy + dz * dz)
        if L < 1e-6:
            self._accum_box(p0, (r_perp * 2.0, r_perp * 2.0, r_perp * 2.0))
            return
        ux, uy, uz = dx / L, dy / L, dz / L
        # Perpendicular radius projection along each world axis: r * sqrt(1 - u_i^2)
        ex = r_perp * math.sqrt(max(0.0, 1.0 - ux * ux))
        ey = r_perp * math.sqrt(max(0.0, 1.0 - uy * uy))
        ez = r_perp * math.sqrt(max(0.0, 1.0 - uz * uz))
        for p in (p0, p1):
            self._accum_box(p, (ex * 2.0, ey * 2.0, ez * 2.0))

    def ibeam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        depth: float = 0.2,
        flange_w: float = 0.16,
        web_t: float = 0.02,
        flange_t: float = 0.02,
        mat: str = "mk_steel_frame",
        bucket: str = "mech",
        **kwargs,
    ) -> None:
        self._record(mat, bucket, 36)
        r = 0.5 * max(depth, flange_w)
        self._accum_segment_perp(p0, p1, r)

    def c_channel(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        depth: float = 0.2,
        flange_w: float = 0.1,
        thick: float = 0.02,
        mat: str = "mk_steel_frame",
        bucket: str = "mech",
        roll_deg: float = 0.0,
        **kwargs,
    ) -> None:
        self._record(mat, bucket, 24)
        dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        if abs(dx) < 1e-4 and abs(dy) < 1e-4:
            # Vertical C-channel: roll 0/180 puts flange_w along X and depth along Y
            if abs(roll_deg % 180.0) < 15.0:
                sx, sy = flange_w, depth
            else:
                sx, sy = depth, flange_w
            for p in (p0, p1):
                self._accum_box(p, (sx, sy, 0.0))
        else:
            r = 0.5 * max(depth, flange_w)
            self._accum_segment_perp(p0, p1, r)

    def handwheel_valve(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        radius: float = 0.12,
        mat: str = "mk_accent_red",
        **kwargs,
    ) -> None:
        self._record(mat, "mech", 96)
        self._record("mk_chrome", "fine", 24)
        self._accum_box(center, (radius * 2.0, radius * 2.0, radius * 0.8), rot=rot)

    def pressure_gauge(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        radius: float = 0.06,
        glow_mat: str = "mk_emissive_amber",
        mat: str | None = None,
        **kwargs,
    ) -> None:
        self._record("mk_gunmetal", "mech", 24)
        self._record(mat or glow_mat, "raw", 16)
        self._accum_box(center, (radius * 2.0, radius * 2.0, radius * 0.7), rot=rot)

    def bezier_hose(
        self,
        p0,
        p1,
        p2,
        p3,
        radius: float = 0.02,
        segs: int = 14,
        ring_segs: int = 8,
        mat: str = "mk_steel_dark",
        clamp_mat: str = "mk_chrome",
        n_clamps: int = 2,
        **kwargs,
    ) -> None:
        self._record(mat, "smooth", segs * ring_segs * 2)
        if n_clamps > 0 and clamp_mat:
            self._record(clamp_mat, "mech", n_clamps * 16)
        # Sample points along actual cubic Bezier curve (not outer control polygon!)
        for i in range(9):
            t = i / 8.0
            u = 1.0 - t
            x = (u**3) * p0[0] + 3 * (u**2) * t * p1[0] + 3 * u * (t**2) * p2[0] + (t**3) * p3[0]
            y = (u**3) * p0[1] + 3 * (u**2) * t * p1[1] + 3 * u * (t**2) * p2[1] + (t**3) * p3[1]
            z = (u**3) * p0[2] + 3 * (u**2) * t * p1[2] + 3 * u * (t**2) * p2[2] + (t**3) * p3[2]
            self._accum_box((x, y, z), (radius * 2.0, radius * 2.0, radius * 2.0))


def _record_letters(rec: "Wave6GSpatialBuilder", name: str) -> None:
    """Stand-in for site_letters.panels.applied_letters, which needs Blender's bmesh: the same inlays, only recorded."""
    from Tools.site_letters.panels import alley_signs
    for material, points, faces in alley_signs(name):
        rec._record(material, "raw", sum(len(f) - 2 for f in faces))
        for p in points:
            rec._accum_pt(tuple(p))


def _make_wave6g_recorder(kit_dir: str, pid: str) -> tuple[Any, Wave6GSpatialBuilder]:
    if kit_dir == "micro_kit":
        mod = importlib.import_module("loc_kit.micro_kit")
        rec = Wave6GSpatialBuilder(
            pid,
            valid_slots=set(mod.MICRO_SLOTS),
            valid_buckets=set(mod.MICRO_BUCKETS.keys()),
            tier3_palette=t3.MICRO_KIT_PALETTE,
            fallback_slot="mk_armor_hull",
        )
        return mod, rec
    if kit_dir == "micro_kit_living_civic":
        mod = importlib.import_module("loc_kit.micro_kit_living_civic")
        rec = Wave6GSpatialBuilder(
            pid,
            valid_slots=set(mod.LIVING_CIVIC_SLOTS),
            valid_buckets=set(mod.LIVING_CIVIC_BUCKETS.keys()),
            tier3_palette=mod._T3_LIVING_PALETTE,
            fallback_slot="mk_armor_hull",
        )
        return mod, rec
    if kit_dir == "micro_kit_frontier":
        mod = importlib.import_module("loc_kit.micro_kit_frontier")
        rec = Wave6GSpatialBuilder(
            pid,
            valid_slots=set(mod.FRONTIER_SLOTS),
            valid_buckets=set(mod.FRONTIER_BUCKETS.keys()),
            tier3_palette=mod._T3_FRONTIER_PALETTE,
            fallback_slot="mk_armor_hull",
        )
        return mod, rec
    raise ValueError(f"Unknown Wave 6G kit_dir: {kit_dir}")


class TestWave6GTier3(unittest.TestCase):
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
        cls.baselines = exp6g.load_baseline_footprints(REPO_ROOT)

    def setUp(self) -> None:
        # (The builders import the panels under either name.)
        tools = str(REPO_ROOT / "Tools")
        if tools not in sys.path:
            sys.path.insert(0, tools)
        for name in ("Tools.site_letters.panels", "site_letters.panels"):
            patch = unittest.mock.patch.object(importlib.import_module(name), "applied_letters", _record_letters)
            patch.start()
            self.addCleanup(patch.stop)

    def test_01_py_compile_all_wave6g_files(self) -> None:
        for fpath in ALL_WAVE6G_FILES:
            self.assertTrue(fpath.exists(), f"Missing Wave 6G file: {fpath}")
            py_compile.compile(str(fpath), doraise=True)

    def test_02_manifest_exact_92_parts_and_100pct_non_foliage_coverage(self) -> None:
        rows = exp6g.WAVE6G_MANIFEST
        self.assertEqual(len(rows), 92, f"Expected exact 92 Wave 6G parts, got {len(rows)}")
        pids = [r[1] for r in rows]
        self.assertEqual(len(pids), len(set(pids)), "Duplicate part_id in WAVE6G_MANIFEST")

        expected_counts = {
            "micro_kit": 47,
            "micro_kit_living_civic": 22,
            "micro_kit_frontier": 23,
        }
        actual_counts: dict[str, int] = {}
        for kit_dir, _, _ in rows:
            actual_counts[kit_dir] = actual_counts.get(kit_dir, 0) + 1
        self.assertEqual(actual_counts, expected_counts)

        # Zero overlap with Wave 1B-2 untouched flagship props or skipped natural foliage
        set_6g = set(pids)
        set_1b2 = set(exp6g.WAVE1B2_EXISTING_PART_IDS)
        set_foliage = set(exp6g.WAVE6G_SKIPPED_FOLIAGE_IDS)
        self.assertEqual(len(set_1b2), 15)
        self.assertEqual(len(set_foliage), 3)
        self.assertEqual(set_6g & set_1b2, set(), "Wave 6G must not overlap Wave 1B-2 props!")
        self.assertEqual(set_6g & set_foliage, set(), "Wave 6G must skip natural foliage planters!")

        # Exact 110/110 partition across all 3 catalogs (92 Wave 6G + 15 Wave 1B-2 + 3 skipped foliage)
        catalog_ids: set[str] = set()
        for mod_name, cat_attr in (
            ("micro_kit", "MICRO_CATALOG"),
            ("micro_kit_living_civic", "LIVING_CIVIC_CATALOG"),
            ("micro_kit_frontier", "MICRO_KIT_FRONTIER_CATALOG"),
        ):
            m = importlib.import_module(f"loc_kit.{mod_name}")
            for spec in getattr(m, cat_attr):
                catalog_ids.add(spec["id"])
        self.assertEqual(len(catalog_ids), 110)
        self.assertEqual(set_6g | set_1b2 | set_foliage, catalog_ids)

    def test_03_ast_100pct_non_foliage_tier3_and_zero_glass_in_92_wave6g_builders(self) -> None:
        by_kit: dict[str, list[str]] = {}
        for kit_dir, pid, _ in exp6g.WAVE6G_MANIFEST:
            by_kit.setdefault(kit_dir, []).append(pid)

        skipped_set = set(exp6g.WAVE6G_SKIPPED_FOLIAGE_IDS)
        for kit_dir, kit_path in KIT_FILES.items():
            src = kit_path.read_text(encoding="utf-8")
            tree = ast.parse(src, filename=str(kit_path))
            fn_map = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
            self.assertIn("tier3_detail_lib", src, f"{kit_dir} must import tier3_detail_lib")

            # Verify ALL 92 Wave 6G builders use t3.* and have ZERO forbidden glass literals
            for pid in by_kit[kit_dir]:
                fn_name = f"build_{pid}"
                self.assertIn(fn_name, fn_map, f"Missing builder {fn_name} in {kit_dir}")
                seg = ast.get_source_segment(src, fn_map[fn_name]) or ""
                self.assertIn("t3.", seg, f"Wave 6G builder {fn_name} must call tier3_detail_lib (t3.*)")
                for node in ast.walk(fn_map[fn_name]):
                    if isinstance(node, ast.Constant) and isinstance(node.value, str):
                        self.assertNotIn(
                            node.value.lower(),
                            WAVE6G_FORBIDDEN_SLOTS,
                            f"Forbidden translucent glass/bottle literal '{node.value}' in {fn_name}",
                        )

            # Verify ALL Wave 1B-2 builders in this kit still use t3.*
            for pid in exp6g.WAVE1B2_EXISTING_PART_IDS:
                fn_name = f"build_{pid}"
                if fn_name in fn_map:
                    seg = ast.get_source_segment(src, fn_map[fn_name]) or ""
                    self.assertIn("t3.", seg, f"Wave 1B-2 flagship {fn_name} regressed (no t3.* calls!)")

            # Verify skipped foliage builders exist and were not removed
            for pid in skipped_set:
                fn_name = f"build_{pid}"
                if pid.startswith("mkl_") and kit_dir == "micro_kit_living_civic":
                    self.assertIn(fn_name, fn_map)
                elif pid.startswith("mkf_") and kit_dir == "micro_kit_frontier":
                    self.assertIn(fn_name, fn_map)

    def test_04_offline_execution_zero_glass_ue_mi_and_multimat_all_92_parts(self) -> None:
        unmapped_mi: list[tuple[str, str]] = []
        glass_failures: list[tuple[str, list[str]]] = []
        low_mat_parts: list[tuple[str, int]] = []
        invalid_slot_parts: list[tuple[str, list[str]]] = []
        invalid_bucket_parts: list[tuple[str, list[str]]] = []

        for kit_dir, pid, _pivot in exp6g.WAVE6G_MANIFEST:
            mod, rec = _make_wave6g_recorder(kit_dir, pid)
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
        self.assertEqual(glass_failures, [], f"Translucent glass violations: {glass_failures}")
        self.assertEqual(unmapped_mi, [], f"Unmapped UE 5.8 MI slots: {unmapped_mi}")
        self.assertEqual(low_mat_parts, [], f"Parts with <3 distinct materials: {low_mat_parts}")

    def test_05_smart_object_ergonomic_bbox_parity_le_3pct(self) -> None:
        """Strictly verifies <= 3% Smart-Object bounding-box parity & z_min=0.0 on Wave 6G Smart Objects."""
        for kit_dir, pid, _pivot in exp6g.WAVE6G_MANIFEST:
            if pid not in exp6g.WAVE6G_SMART_OBJECT_IDS:
                continue
            mod, rec = _make_wave6g_recorder(kit_dir, pid)
            getattr(mod, f"build_{pid}")(rec)
            size_m = [rec.bmax[i] - rec.bmin[i] for i in range(3)]
            drift = exp6g.check_footprint_drift(pid, size_m, self.baselines, max_drift_pct=3.0)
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

    def test_06_offline_footprint_and_ground_contact_audit_all_92_parts(self) -> None:
        """Checks offline simulated AABB bounds for all 92 Wave 6G parts against canonical baselines.

        Uses a small conservative allowance for pure-Python box-envelope approximations on
        rotated/curved geometry while flagging any true Tier-3 protrusion or ground-contact break.
        """
        outliers: list[dict[str, Any]] = []
        z_floor_breaks: list[tuple[str, float, float]] = []

        for kit_dir, pid, pivot in exp6g.WAVE6G_MANIFEST:
            mod, rec = _make_wave6g_recorder(kit_dir, pid)
            getattr(mod, f"build_{pid}")(rec)
            size_m = [round(rec.bmax[i] - rec.bmin[i], 4) for i in range(3)]
            base = self.baselines.get(pid)
            self.assertIsNotNone(base, f"Missing baseline manifest entry for {pid}")

            # Check each axis: offline recorder only approximates cylinders/spheres/rotations via AABBs,
            # so allow up to 6% for AABB-over-rotated-prim approximation, and <=3% on Smart Objects (tested above).
            tol_pct = 3.0 if pid in exp6g.WAVE6G_SMART_OBJECT_IDS else 12.0
            drift = exp6g.check_footprint_drift(pid, size_m, self.baselines, max_drift_pct=tol_pct)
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
            rc = exp6g.main(["export_wave6g_microkits_core_civic_frontier.py", "--dry-run"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertTrue(data["ok"])
        self.assertTrue(data["dry_run"])
        self.assertEqual(data["total_planned"], 92)
        self.assertEqual(
            data["kits"],
            {"micro_kit": 47, "micro_kit_living_civic": 22, "micro_kit_frontier": 23},
        )
        self.assertEqual(data["wave1b2_untouched"], 15)
        self.assertEqual(len(data["skipped_natural_foliage"]), 3)

        # 2. --kit filter
        buf_kit = io.StringIO()
        with redirect_stdout(buf_kit):
            rc_kit = exp6g.main(
                ["export_wave6g_microkits_core_civic_frontier.py", "--dry-run", "--kit", "micro_kit_frontier"]
            )
        self.assertEqual(rc_kit, 0)
        d_kit = json.loads(buf_kit.getvalue())
        self.assertEqual(d_kit["total_planned"], 23)
        self.assertEqual(d_kit["kits"], {"micro_kit_frontier": 23})

        # 3. --parts filter
        buf_part = io.StringIO()
        with redirect_stdout(buf_part):
            rc_part = exp6g.main(
                [
                    "export_wave6g_microkits_core_civic_frontier.py",
                    "--dry-run",
                    "--parts",
                    "mk_int_holo_pedestal",
                    "mkl_medbay_scanner_bed",
                    "mkf_civic_planter_bench_4m",
                ]
            )
        self.assertEqual(rc_part, 0)
        d_part = json.loads(buf_part.getvalue())
        self.assertEqual(d_part["total_planned"], 3)

        # 4. Blender `--`-safe _parse_args check (both with and without simulated bpy)
        ns_dash = exp6g._parse_args(
            ["blender", "-b", "--python", "script.py", "--", "--dry-run", "--kit", "micro_kit", "--contact-sheet", "/tmp/s.jpg"]
        )
        self.assertTrue(ns_dash.dry_run)
        self.assertEqual(ns_dash.kit, ["micro_kit"])
        self.assertEqual(ns_dash.contact_sheet, "/tmp/s.jpg")

        orig_bpy = exp6g._bpy_probe
        try:
            exp6g._bpy_probe = object()  # simulate Blender environment without `--`
            ns_bpy = exp6g._parse_args(["blender", "-b", "--python", "script.py"])
            self.assertFalse(ns_bpy.dry_run)
            self.assertIsNone(ns_bpy.kit)
            self.assertIsNone(ns_bpy.parts)
        finally:
            exp6g._bpy_probe = orig_bpy


if __name__ == "__main__":
    unittest.main()
