#!/usr/bin/env python3
"""Offline Unit, Contract, Zero-Glass, Doorway-Clearance, UE 5.8 MI &
Footprint-Preservation Tests for Wave 6J — Final Remaining Active Architectural Kits:
  - `shanty_components.py` (`shanty_modular`, 32/32 parts)
  - `shanty_v2_components.py` (`shanty_v2`, 26/26 parts)
  - `military_v3_components.py` (`military_v3`, 26/26 parts)
  - `military_v4_5_composer.py` (`military_v4_5`, 18/18 hero megastructures & garrisons)

Total = 102 active architectural assets upgraded to 100% AAA Tier-3 Nanite quality!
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
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_DIR = REPO_ROOT / "Tools" / "blender"
LOC_KIT_DIR = BLENDER_DIR / "loc_kit"
UNREAL_DIR = REPO_ROOT / "Tools" / "unreal"
TESTS_DIR = REPO_ROOT / "Tools" / "tests"
for p in (str(BLENDER_DIR), str(LOC_KIT_DIR), str(UNREAL_DIR), str(TESTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import export_wave6j_final_shanty_and_military as exp6j  # noqa: E402
import import_modular_kits as imk  # noqa: E402
import test_wave5a_tier3 as t5a  # noqa: E402
import test_wave6d_tier3 as t6d  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402

KIT_FILES: dict[str, Path] = {
    "shanty_modular": LOC_KIT_DIR / "shanty_components.py",
    "shanty_v2": LOC_KIT_DIR / "shanty_v2_components.py",
    "military_v3": LOC_KIT_DIR / "military_v3_components.py",
    "military_v4_5": LOC_KIT_DIR / "military_v4_5_composer.py",
}

ALL_WAVE6J_FILES: tuple[Path, ...] = (
    *KIT_FILES.values(),
    BLENDER_DIR / "export_wave6j_final_shanty_and_military.py",
    Path(__file__).resolve(),
)

WAVE6J_FORBIDDEN_SLOTS: frozenset[str] = frozenset(
    {
        "fs_glass",
        "sh2_glass_clear",
        "sh2_glass_amber",
        "sh2_glass_cyan",
        "mc3_glass",
        "mc3_glass_dark",
        "mk_glass",
    }
    | set(t5a.FORBIDDEN_GLASS_SLOTS)
)


def _canonical_blender_mat_name(kit_dir: str, slot: str) -> str:
    """Maps a kit-local slot name to its canonical exported Blender material name."""
    if kit_dir == "shanty_modular":
        return f"kharis_mos_karran__{slot}"
    if kit_dir == "shanty_v2":
        return f"SH2_kharis_ext_{slot}"
    if kit_dir == "military_v3":
        return f"MC3M_vesper_ext_{slot}"
    if kit_dir == "military_v4_5":
        mapping = {
            "mk_concrete": "ARD35_MIL45_concrete_brutalist",
            "mk_armor_hull": "ARD35_MIL45_armor_hull",
            "mk_gunmetal": "ARD35_MIL45_forged_gunmetal",
            "mk_steel_frame": "ARD35_MIL45_steel_frame",
            "mk_steel_dark": "ARD35_MIL45_steel_dark",
            "mk_ceramic_tile": "ARD35_MIL45_flight_deck_asphalt",
            "mk_accent_paint": "ARD35_MIL45_accent_paint",
            "mk_grate": "ARD35_MIL45_grate",
            "mkv_olive_armor": "ARD35_MIL45_mkv_olive_era",
            "mkv_blast_steel": "ARD35_MIL45_mkv_blast_steel",
            "mk_emissive_cyan": "MIL45_vesper_cyan",
            "mk_emissive_amber": "MIL45_vesper_amber",
            "mk_emissive_warm": "MIL45_vesper_warm",
            "mk_emissive_red": "MIL45_vesper_red",
            "mk_ui_screen": "MIL45_vesper_ui",
            "mk_signage_plate": "MIL45_vesper_signage",
            "m4_visor_glass": "MIL45_vesper_visor",
            "m4_visor_amber": "MIL45_vesper_visor_amber",
        }
        return mapping.get(slot, f"MIL45_vesper_{slot}")
    return slot


def _is_forbidden_wave6j_slot(kit_dir: str, slot_name: str) -> bool:
    low = slot_name.lower()
    if low in WAVE6J_FORBIDDEN_SLOTS:
        return True
    if t5a._is_forbidden_slot(slot_name):
        return True
    for candidate in (slot_name, _canonical_blender_mat_name(kit_dir, slot_name)):
        mi_path = imk.resolve_material_instance_path(candidate, default_mi=imk.UNMAPPED_SENTINEL)
        if mi_path != imk.UNMAPPED_SENTINEL:
            mi_name = mi_path.rsplit("/", 1)[-1].split(".", 1)[0].lower()
            if mi_name in qa.FORBIDDEN_TRANSLUCENT_MI_NAMES:
                return True
    return False


def _aabb_intersects(
    a: tuple[float, float, float, float, float, float],
    b: tuple[float, float, float, float, float, float],
    eps: float = 1e-4,
) -> bool:
    return (
        a[0] < b[3] - eps
        and a[3] > b[0] + eps
        and a[1] < b[4] - eps
        and a[4] > b[1] + eps
        and a[2] < b[5] - eps
        and a[5] > b[2] + eps
    )


class _SpatialBMeshStub:
    """Minimal BMesh stub capturing raw vertices & face material indices for UV-quad tarmac builders."""

    class _Vert:
        def __init__(self, co) -> None:
            self.co = co

    class _Loop:
        def __init__(self) -> None:
            self._d: dict[Any, Any] = {}

        def __getitem__(self, k: Any) -> Any:
            return self._d.setdefault(k, _SpatialBMeshStub._UV())

    class _UV:
        def __init__(self) -> None:
            self.uv = (0.0, 0.0)

    class _Face:
        def __init__(self, n: int, on_mat) -> None:
            self.loops = [_SpatialBMeshStub._Loop() for _ in range(n)]
            self._on_mat = on_mat
            self._mi = 0
            self._layer_vals: dict[Any, Any] = {}

        def __getitem__(self, k: Any) -> Any:
            return self._layer_vals.get(k, 0.0)

        def __setitem__(self, k: Any, v: Any) -> None:
            self._layer_vals[k] = v

        @property
        def material_index(self) -> int:
            return self._mi

        @material_index.setter
        def material_index(self, val: int) -> None:
            self._mi = int(val)
            self._on_mat(self._mi)

    class _UVLayerMgr:
        def verify(self) -> str:
            return "uv"

    class _FloatLayerMgr:
        def __getitem__(self, name: str) -> str:
            return name

        def new(self, name: str) -> str:
            return name

        def get(self, name: str) -> str:
            return name

        def verify(self) -> str:
            return "float_layer"

        def __contains__(self, name: str) -> bool:
            return True

    class _FaceLayers:
        def __init__(self) -> None:
            self.float = _SpatialBMeshStub._FloatLayerMgr()
            self.int = _SpatialBMeshStub._FloatLayerMgr()

    class _LoopLayers:
        def __init__(self) -> None:
            self.uv = _SpatialBMeshStub._UVLayerMgr()

    class _Loops:
        def __init__(self) -> None:
            self.layers = _SpatialBMeshStub._LoopLayers()

    class _VertList:
        def __init__(self, parent: "_SpatialBMeshStub") -> None:
            self._p = parent

        def new(self, co) -> "_SpatialBMeshStub._Vert":
            self._p._on_pt((float(co[0]), float(co[1]), float(co[2])))
            return _SpatialBMeshStub._Vert(co)

    class _FaceList:
        def __init__(self, parent: "_SpatialBMeshStub") -> None:
            self._p = parent
            self.layers = _SpatialBMeshStub._FaceLayers()

        def new(self, verts) -> "_SpatialBMeshStub._Face":
            pts = [(float(v.co[0]), float(v.co[1]), float(v.co[2])) for v in verts]
            self._p._on_pts_aabb(pts)
            return _SpatialBMeshStub._Face(len(verts), self._p._on_mat_idx)

    def __init__(self, recorder: "_SpatialRecordMixin", slot_list: list[str], bucket: str = "raw") -> None:
        self._rec = recorder
        self._slots = slot_list
        self._bucket = bucket
        self.verts = self._VertList(self)
        self.faces = self._FaceList(self)
        self.loops = self._Loops()

    def _on_pt(self, pt: tuple[float, float, float]) -> None:
        self._rec._accum_world_pt(pt)

    def _on_pts_aabb(self, pts: list[tuple[float, float, float]]) -> None:
        self._rec._record_aabb_pts(pts, label="raw_face")

    def _on_mat_idx(self, idx: int) -> None:
        if 0 <= idx < len(self._slots):
            self._rec._record_mat(self._slots[idx], self._bucket, 2)


class _SpatialRecordMixin:
    """Shared spatial AABB, primitive-box list, and material-slot validation recorder."""

    def _init_recorder(self, kit_dir: str, valid_slots: set[str], valid_buckets: set[str]) -> None:
        self.kit_dir = kit_dir
        self.valid_slots = valid_slots
        self.valid_buckets = valid_buckets
        self.prim_count = 0
        self.est_tris = 0
        self.materials_used: list[str] = []
        self.invalid_slots: list[str] = []
        self.invalid_buckets: list[str] = []
        self.glass_violations: list[str] = []
        self.prim_aabbs: list[tuple[tuple[float, float, float, float, float, float], str, str]] = []
        self.bmin = [float("inf"), float("inf"), float("inf")]
        self.bmax = [float("-inf"), float("-inf"), float("-inf")]

    def _record_mat(self, mat: str, bucket: str, tris: int = 12) -> None:
        self.prim_count += 1
        self.est_tris += tris
        if mat not in self.valid_slots:
            self.invalid_slots.append(mat)
        if bucket not in self.valid_buckets:
            self.invalid_buckets.append(bucket)
        self.materials_used.append(mat)
        if _is_forbidden_wave6j_slot(self.kit_dir, mat):
            self.glass_violations.append(mat)

    def _accum_world_pt(self, pt: tuple[float, float, float]) -> None:
        for i in range(3):
            v = float(pt[i])
            if v < self.bmin[i]:
                self.bmin[i] = v
            if v > self.bmax[i]:
                self.bmax[i] = v

    def _record_aabb_pts(self, pts: list[tuple[float, float, float]], mat: str = "", label: str = "") -> None:
        if not pts:
            return
        xs = [float(p[0]) for p in pts]
        ys = [float(p[1]) for p in pts]
        zs = [float(p[2]) for p in pts]
        for p in pts:
            self._accum_world_pt(p)
        self.prim_aabbs.append(((min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)), mat, label))

    @property
    def size_m(self) -> list[float]:
        if self.bmin[0] == float("inf"):
            return [0.0, 0.0, 0.0]
        return [round(self.bmax[i] - self.bmin[i], 4) for i in range(3)]


def _xf_box_pts(
    xf: Any,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> list[tuple[float, float, float]]:
    mu = sys.modules["mathutils"]
    m = xf @ mu.Matrix.Translation(mu.Vector(center)) @ mu.Euler(rot, "XYZ").to_matrix().to_4x4()
    hx, hy, hz = abs(size[0]) * 0.5, abs(size[1]) * 0.5, abs(size[2]) * 0.5
    out = []
    for sx in (-hx, hx):
        for sy in (-hy, hy):
            for sz in (-hz, hz):
                v = m @ mu.Vector((sx, sy, sz))
                out.append((float(v.x), float(v.y), float(v.z)))
    return out


def _xf_cyl_pts(
    xf: Any,
    center: tuple[float, float, float],
    r0: float,
    r1: float,
    height: float,
    axis: str = "Z",
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> list[tuple[float, float, float]]:
    mu = sys.modules["mathutils"]
    ax = axis.upper()
    ax_rot = (0.0, math.pi * 0.5, 0.0) if ax == "X" else ((math.pi * 0.5, 0.0, 0.0) if ax == "Y" else (0.0, 0.0, 0.0))
    m = (
        xf
        @ mu.Matrix.Translation(mu.Vector(center))
        @ mu.Euler(rot, "XYZ").to_matrix().to_4x4()
        @ mu.Euler(ax_rot, "XYZ").to_matrix().to_4x4()
    )
    r = max(abs(r0), abs(r1))
    hh = abs(height) * 0.5
    out = []
    for i in range(8):
        a = i * math.pi * 0.25
        ca, sa = math.cos(a) * r, math.sin(a) * r
        for z in (-hh, hh):
            v = m @ mu.Vector((ca, sa, z))
            out.append((float(v.x), float(v.y), float(v.z)))
    return out


def _install_stubs_and_import_kits() -> tuple[Any, Any, Any, Any]:
    t5a._install_offline_blender_stubs()
    mu = sys.modules["mathutils"]
    import tier3_detail_lib as _t3_mod
    vec_classes = {mu.Vector, getattr(_t3_mod, "Vector", mu.Vector)}
    # Ensure Vector.lerp, normalize, to_track_quat, rotation_difference exist on ALL stub Vector classes
    def _lerp(self, other, t: float):
        return mu.Vector((self.x + (other.x - self.x) * t, self.y + (other.y - self.y) * t, self.z + (other.z - self.z) * t))
    def _normalize(self):
        n = self.normalized()
        self.x, self.y, self.z = n.x, n.y, n.z
        return self
    class _QStub:
        def to_euler(self):
            return mu.Euler((0.0, 0.0, 0.0), "XYZ")
        def to_matrix(self):
            return mu.Matrix.Identity(3)
    for vc in vec_classes:
        if not hasattr(vc, "lerp"):
            vc.lerp = _lerp
        if not hasattr(vc, "normalize"):
            vc.normalize = _normalize
        if not hasattr(vc, "to_track_quat"):
            vc.to_track_quat = lambda self, track="Z", up="Y": _QStub()
        if not hasattr(vc, "rotation_difference"):
            vc.rotation_difference = lambda self, other: _QStub()
    mat_classes = {mu.Matrix, getattr(_t3_mod, "Matrix", mu.Matrix)}
    def _to_trans(self):
        return mu.Vector((self._m[0][3], self._m[1][3], self._m[2][3]))
    def _to_scale(self):
        sx = math.sqrt(self._m[0][0] ** 2 + self._m[1][0] ** 2 + self._m[2][0] ** 2) or 1.0
        sy = math.sqrt(self._m[0][1] ** 2 + self._m[1][1] ** 2 + self._m[2][1] ** 2) or 1.0
        sz = math.sqrt(self._m[0][2] ** 2 + self._m[1][2] ** 2 + self._m[2][2] ** 2) or 1.0
        return mu.Vector((sx, sy, sz))
    def _to_euler(self, order="XYZ"):
        sy = -max(-1.0, min(1.0, self._m[2][0]))
        ry = math.asin(sy)
        rx = math.atan2(self._m[2][1], self._m[2][2])
        rz = math.atan2(self._m[1][0], self._m[0][0])
        return mu.Euler((rx, ry, rz), order)
    def _transposed(self):
        n = len(self._m)
        return mu.Matrix([[self._m[r][c] for r in range(n)] for c in range(n)])
    for mc in mat_classes:
        if not hasattr(mc, "to_translation"):
            mc.to_translation = _to_trans
        if not hasattr(mc, "to_scale"):
            mc.to_scale = _to_scale
        if not hasattr(mc, "to_euler"):
            mc.to_euler = _to_euler
        if not hasattr(mc, "transposed"):
            mc.transposed = _transposed
    # Ensure Matrix can be constructed from tuple of 3 Vectors (used in add_i_beam)
    _orig_mat_init = mu.Matrix.__init__
    def _patched_mat_init(self, rows=None):
        if rows is not None and isinstance(rows, (list, tuple)) and len(rows) > 0 and hasattr(rows[0], "x"):
            rows = [[float(v.x), float(v.y), float(v.z)] for v in rows]
        _orig_mat_init(self, rows)
    mu.Matrix.__init__ = _patched_mat_init

    sh1 = importlib.import_module("loc_kit.shanty_components")
    sh2 = importlib.import_module("loc_kit.shanty_v2_components")
    mc3 = importlib.import_module("loc_kit.military_v3_components")
    m45 = importlib.import_module("loc_kit.military_v4_5_composer")
    return sh1, sh2, mc3, m45


def _make_shanty1_mock(sh1_mod: Any, name: str) -> Any:
    mu = sys.modules["mathutils"]

    class _MockShanty1(sh1_mod.HighPolyShantyBuilder, _SpatialRecordMixin):
        def __init__(self, cname: str) -> None:
            self.name = cname
            self.seam_half_w = 2.0
            self.seam_z_min = 0.0
            self.seam_z_max = 3.6
            self.displace_seed = 1.0
            self.adobe_subd_levels = 2
            self.adobe_disp_amp = 0.022
            self.stone_disp_amp = 0.013
            self.buckets = {}
            self.colliders = []
            self.sockets = []
            self._xform_stack = [mu.Matrix.Identity(4)]
            valid_bkts = {
                "subd_adobe", "subd_soft", "bevel_chunky", "bevel_med",
                "bevel_fine", "stone", "wood", "cloth", "pipe", "raw",
                "organic", "metal_heavy", "metal_fine", "adobe",
            } | set(sh1_mod._SHANTY_BUCKET_MAP.values())
            self._init_recorder("shanty_modular", set(sh1_mod.SHANTY_MATERIAL_SLOTS), valid_bkts)

        @property
        def _xf(self):
            return self._xform_stack[-1]

        def _bucket(self, bucket: str):
            return _SpatialBMeshStub(self, sh1_mod.SHANTY_MATERIAL_SLOTS, bucket=bucket)

        def box(self, x0, y0, z0, x1, y1, z1, mat="fs_adobe", bucket="metal_heavy", accent=0.0, **kw):
            if x0 > x1:
                x0, x1 = x1, x0
            if y0 > y1:
                y0, y1 = y1, y0
            if z0 > z1:
                z0, z1 = z1, z0
            self._record_mat(mat, bucket, 12)
            cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
            sx, sy, sz = max(0.002, x1 - x0), max(0.002, y1 - y0), max(0.002, z1 - z0)
            self._record_aabb_pts(_xf_box_pts(self._xf, (cx, cy, cz), (sx, sy, sz)), mat=mat, label="box")

        def subd_block(self, x0, y0, z0, x1, y1, z1, mat="fs_adobe", bucket="adobe", **kw):
            if x0 > x1:
                x0, x1 = x1, x0
            if y0 > y1:
                y0, y1 = y1, y0
            if z0 > z1:
                z0, z1 = z1, z0
            self._record_mat(mat, bucket, 96)
            cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
            sx, sy, sz = max(0.002, x1 - x0), max(0.002, y1 - y0), max(0.002, z1 - z0)
            self._record_aabb_pts(_xf_box_pts(self._xf, (cx, cy, cz), (sx, sy, sz)), mat=mat, label="subd_block")

        def cylinder(self, p0, p1, r0, r1=None, segs=16, mat="fs_dark_metal", bucket="organic", closed_ends=True, **kw):
            self._record_mat(mat, bucket, max(6, segs) * 4)
            r = max(abs(r0), abs(r0 if r1 is None else r1))
            v0 = self._xf @ mu.Vector(p0)
            v1 = self._xf @ mu.Vector(p1)
            pts = [
                (float(v0.x) - r, float(v0.y) - r, float(v0.z) - r),
                (float(v0.x) + r, float(v0.y) + r, float(v0.z) + r),
                (float(v1.x) - r, float(v1.y) - r, float(v1.z) - r),
                (float(v1.x) + r, float(v1.y) + r, float(v1.z) + r),
            ]
            self._record_aabb_pts(pts, mat=mat, label="cylinder")

        def prism_xy(self, pts, z0, z1, mat="fs_adobe", bucket="metal_heavy", **kw):
            self._record_mat(mat, bucket, len(pts) * 4)
            wpts = []
            for x, y in pts:
                for z in (z0, z1):
                    v = self._xf @ mu.Vector((x, y, z))
                    wpts.append((float(v.x), float(v.y), float(v.z)))
            self._record_aabb_pts(wpts, mat=mat, label="prism_xy")

        def prism_xz(self, pts, y0, y1, mat="fs_adobe", bucket="metal_heavy", **kw):
            self._record_mat(mat, bucket, len(pts) * 4)
            wpts = []
            for x, z in pts:
                for y in (y0, y1):
                    v = self._xf @ mu.Vector((x, y, z))
                    wpts.append((float(v.x), float(v.y), float(v.z)))
            self._record_aabb_pts(wpts, mat=mat, label="prism_xz")

        def prism_yz(self, pts, x0, x1, mat="fs_adobe", bucket="metal_heavy", **kw):
            self._record_mat(mat, bucket, len(pts) * 4)
            wpts = []
            for y, z in pts:
                for x in (x0, x1):
                    v = self._xf @ mu.Vector((x, y, z))
                    wpts.append((float(v.x), float(v.y), float(v.z)))
            self._record_aabb_pts(wpts, mat=mat, label="prism_yz")

        def loft_rings(self, rings, mat="fs_adobe", bucket="organic", **kw):
            self._record_mat(mat, bucket, max(12, len(rings) * 16))
            wpts = []
            for ring in rings:
                for p in ring:
                    v = self._xf @ mu.Vector(p)
                    wpts.append((float(v.x), float(v.y), float(v.z)))
            self._record_aabb_pts(wpts, mat=mat, label="loft_rings")

        def revolved_lathe(self, profile_rz, center=(0.0, 0.0, 0.0), segs=28, mat="fs_adobe", bucket="organic", **kw):
            self._record_mat(mat, bucket, max(8, segs) * max(2, len(profile_rz)) * 2)
            cx, cy, cz = center
            max_r = max((abs(r) for r, _ in profile_rz), default=0.1)
            zs = [z for _, z in profile_rz]
            z_mid = 0.5 * (min(zs) + max(zs)) if zs else 0.0
            h = max(0.01, (max(zs) - min(zs)) if zs else 0.1)
            self._record_aabb_pts(_xf_cyl_pts(self._xf, (cx, cy, cz + z_mid), max_r, max_r, h, axis="Z"), mat=mat, label="lathe")

        def _emit_thick_sheet(self, front, back, mat, bucket="organic", **kw):
            self._record_mat(mat, bucket, max(12, len(front) * 8))
            wpts = []
            for grid in (front, back):
                for row in grid:
                    for p in row:
                        v = self._xf @ mu.Vector(p)
                        wpts.append((float(v.x), float(v.y), float(v.z)))
            self._record_aabb_pts(wpts, mat=mat, label="thick_sheet")

        def pipe_path(self, points, radius, mat="fs_dark_metal", bucket="organic", **kw):
            self._record_mat(mat, bucket, max(16, len(points) * 16))
            if len(points) < 2:
                return
            wpts = [self._xf @ mu.Vector(p) for p in points]
            for i in range(len(wpts) - 1):
                a, b = wpts[i], wpts[i + 1]
                seg = [
                    (float(a.x) - radius, float(a.y) - radius, float(a.z) - radius),
                    (float(a.x) + radius, float(a.y) + radius, float(a.z) + radius),
                    (float(b.x) - radius, float(b.y) - radius, float(b.z) - radius),
                    (float(b.x) + radius, float(b.y) + radius, float(b.z) + radius),
                ]
                self._record_aabb_pts(seg, mat=mat, label="pipe_path")

        def add_collider_box(self, *args, **kw):
            self.colliders.append(args)

        def add_socket(self, *args, **kw):
            self.sockets.append(args)

    return _MockShanty1(name)


def _make_shanty2_mock(sh2_mod: Any, name: str) -> Any:
    mu = sys.modules["mathutils"]

    class _MockShanty2(sh2_mod.HighPolyShantyV2Builder, _SpatialRecordMixin):
        def __init__(self, cname: str) -> None:
            self.name = cname
            self.seed = 1.0
            self.seam_half_w = 2.0
            self.seam_z_min = 0.0
            self.seam_z_max = 3.6
            self.adobe_disp = 0.025
            self.stone_disp = 0.018
            self.buckets = {}
            self.colliders = []
            self.sockets = []
            self._stack = [mu.Matrix.Identity(4)]
            self._init_recorder("shanty_v2", set(sh2_mod.SH2_SLOTS), set(sh2_mod.SH2_BUCKETS.keys()))

        def _bm(self, bucket: str):
            return _SpatialBMeshStub(self, sh2_mod.SH2_SLOTS, bucket=bucket)

        def _slot(self, mat: str) -> int:
            return sh2_mod.SH2_SLOT_IDX[mat]

        def add_box(self, cx, cy, cz, sx, sy, sz, mat="sh2_adobe", bucket="plate", rot=(0.0, 0.0, 0.0), **kw):
            self._record_mat(mat, bucket, 12)
            self._record_aabb_pts(_xf_box_pts(self.xf, (cx, cy, cz), (sx, sy, sz), rot), mat=mat, label="box")

        def add_adobe_block(self, cx, cy, cz, sx, sy, sz, mat="sh2_adobe", rot=(0.0, 0.0, 0.0), **kw):
            self._record_mat(mat, "subd_adobe", 96)
            self._record_aabb_pts(_xf_box_pts(self.xf, (cx, cy, cz), (sx, sy, sz), rot), mat=mat, label="adobe_block")

        def add_cylinder(self, cx, cy, cz, r_bot, r_top, height, segs=14, mat="sh2_forged_iron", bucket="frame", axis="Z", rot=(0.0, 0.0, 0.0), **kw):
            self._record_mat(mat, bucket, max(6, segs) * 4)
            self._record_aabb_pts(_xf_cyl_pts(self.xf, (cx, cy, cz), r_bot, r_top, height, axis=axis, rot=rot), mat=mat, label="cylinder")

        def add_lathe(self, cx, cy, cz, profile_rz, segs=16, mat="sh2_forged_iron", bucket="raw", axis="Z", rot=(0.0, 0.0, 0.0), **kw):
            self._record_mat(mat, bucket, max(8, segs) * max(2, len(profile_rz)) * 2)
            max_r = max((abs(r) for r, _ in profile_rz), default=0.1)
            zs = [z for _, z in profile_rz]
            z_mid = 0.5 * (min(zs) + max(zs)) if zs else 0.0
            h = max(0.01, (max(zs) - min(zs)) if zs else 0.1)
            self._record_aabb_pts(_xf_cyl_pts(self.xf, (cx, cy, cz + z_mid), max_r, max_r, h, axis=axis, rot=rot), mat=mat, label="lathe")

        def add_torus_ring(self, cx, cy, cz, major_r, minor_r, major_segs=18, minor_segs=8, mat="sh2_forged_iron", bucket="fine", axis="Z", rot=(0.0, 0.0, 0.0), **kw):
            self._record_mat(mat, bucket, major_segs * minor_segs * 2)
            r = abs(major_r) + abs(minor_r)
            self._record_aabb_pts(_xf_cyl_pts(self.xf, (cx, cy, cz), r, r, abs(minor_r) * 2.0, axis=axis, rot=rot), mat=mat, label="torus")

        def add_curved_hull_rib(self, cx, cy, cz, r_in, r_out, depth, a0, a1, segs=18, mat="sh2_forged_iron", bucket="plate", axis="Y", flange=True, **kw):
            self._record_mat(mat, bucket, segs * 8)
            n_seg = max(6, min(18, int(segs)))
            for i in range(n_seg):
                seg_pts = []
                for k in (i, i + 1):
                    a = a0 + (a1 - a0) * (k / float(n_seg))
                    ca, sa = math.cos(a), math.sin(a)
                    for r in (r_in, r_out):
                        for d in (-depth * 0.5, depth * 0.5):
                            if axis.upper() == "Y":
                                p = (cx + ca * r, cy + d, cz + sa * r)
                            elif axis.upper() == "X":
                                p = (cx + d, cy + ca * r, cz + sa * r)
                            else:
                                p = (cx + ca * r, cy + sa * r, cz + d)
                            v = self.xf @ mu.Vector(p)
                            seg_pts.append((float(v.x), float(v.y), float(v.z)))
                self._record_aabb_pts(seg_pts, mat=mat, label="hull_rib")

        def add_corrugated_sheet(self, cx, cy, cz, width, length, amp=0.025, waves=12, mat="sh2_corrugated", rot=(0.0, 0.0, 0.0), **kw):
            self._record_mat(mat, "raw", 120)
            self._record_aabb_pts(_xf_box_pts(self.xf, (cx, cy, cz), (width, length, amp * 2.4), rot), mat=mat, label="corrugated")

        def add_catenary_tarp(self, p00, p10, p11, p01, sag, mat="sh2_cloth_a", grommets=True, **kw):
            self._record_mat(mat, "cloth", 120)
            wpts = []
            for p in (p00, p10, p11, p01):
                v = self.xf @ mu.Vector(p)
                wpts.append((float(v.x), float(v.y), float(v.z)))
                wpts.append((float(v.x), float(v.y), float(v.z) - sag))
            self._record_aabb_pts(wpts, mat=mat, label="tarp")
            if grommets:
                self._record_mat("sh2_weathered_copper", "fine", 24)

        def add_pipe_path(self, points, radius, mat="sh2_forged_iron", bucket="pipe", flanges=False, flange_mat="sh2_weathered_copper", **kw):
            self._record_mat(mat, bucket, max(16, len(points) * 16))
            if flanges:
                self._record_mat(flange_mat, "fine", 16)
            wpts = []
            for p in points:
                v = self.xf @ mu.Vector(p)
                wpts.append((float(v.x) - radius, float(v.y) - radius, float(v.z) - radius))
                wpts.append((float(v.x) + radius, float(v.y) + radius, float(v.z) + radius))
            self._record_aabb_pts(wpts, mat=mat, label="pipe_path")

        def _add_uv_quad(self, w, h, u0, u1, v0, v1, mat, mat4):
            self._record_mat(mat, "raw", 2)
            hw, hh = w * 0.5, h * 0.5
            pts = [mat4 @ mu.Vector((sx, 0.0, sz)) for sx in (-hw, hw) for sz in (-hh, hh)]
            self._record_aabb_pts([(float(p.x), float(p.y), float(p.z)) for p in pts], mat=mat, label="uv_quad")

        def add_collider_box(self, *args, **kw):
            self.colliders.append(args)

        def add_socket(self, *args, **kw):
            self.sockets.append(args)

    return _MockShanty2(name)


def _make_mc3_mock(mc3_mod: Any, name: str) -> Any:
    mu = sys.modules["mathutils"]

    class _MockCitadel(mc3_mod._CitadelBuilder, _SpatialRecordMixin):
        def __init__(self, cname: str) -> None:
            self.name = cname
            self.pad_uv_span = None
            self.buckets = {}
            self.screen_quads = []
            self.colliders = []
            self.sockets = []
            self._init_recorder("military_v3", set(mc3_mod.MC3_MIL_SLOTS), set(mc3_mod.MC3_MIL_BUCKETS.keys()))

        def add_box(self, center, size, mat, bucket="plate", rot=(0.0, 0.0, 0.0)):
            self._record_mat(mat, bucket, 12)
            self._record_aabb_pts(_xf_box_pts(mu.Matrix.Identity(4), center, size, rot), mat=mat, label="box")

        def add_beam(self, p0, p1, w, h, mat, bucket="frame"):
            self._record_mat(mat, bucket, 12)
            r = 0.5 * max(abs(w), abs(h))
            pts = [
                (p0[0] - r, p0[1] - r, p0[2] - r), (p0[0] + r, p0[1] + r, p0[2] + r),
                (p1[0] - r, p1[1] - r, p1[2] - r), (p1[0] + r, p1[1] + r, p1[2] + r),
            ]
            self._record_aabb_pts(pts, mat=mat, label="beam")

        def add_cyl(self, p0, p1, r0, r1=None, mat="mc3_armor_dark", bucket="frame", segs=16, cap=True):
            self._record_mat(mat, bucket, max(6, segs) * 4)
            r = max(abs(r0), abs(r0 if r1 is None else r1))
            pts = [
                (p0[0] - r, p0[1] - r, p0[2] - r), (p0[0] + r, p0[1] + r, p0[2] + r),
                (p1[0] - r, p1[1] - r, p1[2] - r), (p1[0] + r, p1[1] + r, p1[2] + r),
            ]
            self._record_aabb_pts(pts, mat=mat, label="cyl")

        def add_sphere(self, center, radius, mat, bucket="sculpt", u_segs=24, v_segs=14, scale=(1.0, 1.0, 1.0)):
            self._record_mat(mat, bucket, u_segs * v_segs * 2)
            rx, ry, rz = abs(radius * scale[0]), abs(radius * scale[1]), abs(radius * scale[2])
            cx, cy, cz = center
            self._record_aabb_pts([(cx - rx, cy - ry, cz - rz), (cx + rx, cy + ry, cz + rz)], mat=mat, label="sphere")

        def add_prism(self, pts_xy, z0, z1, mat, bucket="chunky", matrix=None):
            self._record_mat(mat, bucket, len(pts_xy) * 4)
            wpts = []
            for x, y in pts_xy:
                for z in (z0, z1):
                    v = mu.Vector((x, y, z))
                    if matrix is not None:
                        v = matrix @ v
                    wpts.append((float(v.x), float(v.y), float(v.z)))
            self._record_aabb_pts(wpts, mat=mat, label="prism")

        def add_tapered_prism(self, bot_xy, top_xy, z0, z1, mat, bucket="chunky"):
            self._record_mat(mat, bucket, len(bot_xy) * 4)
            wpts = [(x, y, z0) for x, y in bot_xy] + [(x, y, z1) for x, y in top_xy]
            self._record_aabb_pts(wpts, mat=mat, label="tapered_prism")

        def add_extrude_xz(self, pts_xz, y0, y1, mat, bucket="plate"):
            self._record_mat(mat, bucket, len(pts_xz) * 4)
            wpts = [(x, y0, z) for x, z in pts_xz] + [(x, y1, z) for x, z in pts_xz]
            self._record_aabb_pts(wpts, mat=mat, label="extrude_xz")

        def add_extrude_yz(self, pts_yz, x0, x1, mat, bucket="plate"):
            self._record_mat(mat, bucket, len(pts_yz) * 4)
            wpts = [(x0, y, z) for y, z in pts_yz] + [(x1, y, z) for y, z in pts_yz]
            self._record_aabb_pts(wpts, mat=mat, label="extrude_yz")

        def add_ring(self, cx, cy, r_outer, r_inner, z0, z1, mat, bucket="plate", segs=16, phase_deg=0.0):
            self._record_mat(mat, bucket, segs * 8)
            r = abs(r_outer)
            self._record_aabb_pts([(cx - r, cy - r, z0), (cx + r, cy + r, z1)], mat=mat, label="ring")

        def add_tube_path(self, pts, radius, mat="mc3_cable_black", bucket="sculpt", segs=12):
            self._record_mat(mat, bucket, max(12, len(pts) * segs * 2))
            wpts = []
            for p in pts:
                wpts.append((p[0] - radius, p[1] - radius, p[2] - radius))
                wpts.append((p[0] + radius, p[1] + radius, p[2] + radius))
            self._record_aabb_pts(wpts, mat=mat, label="tube_path")

        def add_screen_quad(self, center, width, height, mat, facing="-Y", tilt_x=0.0, yaw_z=0.0):
            self._record_mat(mat, "screen", 2)
            base_yaw = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}.get(facing, 0.0)
            self._record_aabb_pts(
                _xf_box_pts(mu.Matrix.Identity(4), center, (width, 0.04, height), (tilt_x, 0.0, base_yaw + yaw_z)),
                mat=mat,
                label="screen_quad",
            )

        def add_i_beam(self, p0, p1, depth=0.42, flange_w=0.28, mat="mc3_steel_truss", up_hint=(0.0, 0.0, 1.0), stiffeners=0):
            self.add_beam(p0, p1, flange_w, depth, mat=mat, bucket="frame")
            if stiffeners > 0:
                self._record_mat("mc3_mech_recess", "fine", stiffeners * 12)

    return _MockCitadel(name)


class _MockMil45Builder(t6d.Wave6DSpatialBuilder):
    """Spatial & per-primitive AABB recorder for `military_v4_5_composer.MIL45_TIER3_UPGRADERS`."""

    def __init__(self, name: str, valid_slots: set[str], valid_buckets: set[str], tier3_palette: dict[str, str]) -> None:
        super().__init__(name, valid_slots, valid_buckets, tier3_palette)
        self.w6j_aabbs: list[tuple[tuple[float, float, float, float, float, float], str, str]] = []

    @property
    def size_m(self) -> list[float]:
        if self.bmin[0] == float("inf"):
            return [0.0, 0.0, 0.0]
        return [round(self.bmax[i] - self.bmin[i], 4) for i in range(3)]

    def _record(self, mat: str, bucket: str, tris: int) -> None:
        eff_mat = self._remap(mat)
        self.prim_count += 1
        self.est_tris += tris
        if eff_mat not in self.valid_slots:
            self.invalid_slots.append(eff_mat)
        if bucket not in self.valid_buckets:
            self.invalid_buckets.append(bucket)
        self.materials_used.append(eff_mat)
        if _is_forbidden_wave6j_slot("military_v4_5", eff_mat):
            self.glass_violations.append(eff_mat)

    def _accum_box(self, center, size, rot=(0.0, 0.0, 0.0)) -> None:
        super()._accum_box(center, size, rot=rot)
        pts = _xf_box_pts(self.xform, center, size, rot)
        xs, ys, zs = [p[0] for p in pts], [p[1] for p in pts], [p[2] for p in pts]
        self.w6j_aabbs.append(((min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)), "", "box"))

    def cylinder(self, center, radius, depth, mat="mk_gunmetal", segs=16, rot=(0.0, 0.0, 0.0), bucket="smooth", r_top=None, **kwargs) -> None:
        super().cylinder(center, radius, depth, mat=mat, segs=segs, bucket=bucket, rot=rot, r_top=r_top)
        pts = _xf_cyl_pts(self.xform, center, radius, radius if r_top is None else r_top, depth, axis="Z", rot=rot)
        xs, ys, zs = [p[0] for p in pts], [p[1] for p in pts], [p[2] for p in pts]
        self.w6j_aabbs.append(((min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)), mat, "cylinder"))


class TestWave6JTier3(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sh1, cls.sh2, cls.mc3, cls.m45 = _install_stubs_and_import_kits()
        cls.baselines = exp6j.load_baseline_footprints(REPO_ROOT)

    def test_01_py_compile_all_wave6j_files(self) -> None:
        for path in ALL_WAVE6J_FILES:
            with self.subTest(file=str(path.relative_to(REPO_ROOT))):
                self.assertTrue(path.exists(), f"Missing file: {path}")
                py_compile.compile(str(path), doraise=True)

    def test_02_manifest_covers_all_102_assets_cleanly(self) -> None:
        self.assertEqual(len(exp6j.WAVE6J_MANIFEST), 102)
        self.assertEqual(len(set(exp6j.WAVE6J_PART_IDS)), 102, "Duplicate part IDs in WAVE6J_MANIFEST!")
        by_kit: dict[str, int] = {}
        for kit_dir, _pid, _col in exp6j.WAVE6J_MANIFEST:
            by_kit[kit_dir] = by_kit.get(kit_dir, 0) + 1
        self.assertEqual(
            by_kit,
            {"shanty_modular": 32, "shanty_v2": 26, "military_v3": 26, "military_v4_5": 18},
        )
        # Verify exact match with source registries
        self.assertEqual(
            set(self.sh1.SHANTY_COMPONENTS.keys()),
            {pid for k, pid, _ in exp6j.WAVE6J_MANIFEST if k == "shanty_modular"},
        )
        self.assertEqual(
            set(self.sh2.SH2_COMPONENTS.keys()),
            {pid for k, pid, _ in exp6j.WAVE6J_MANIFEST if k == "shanty_v2"},
        )
        self.assertEqual(
            set(self.mc3.MC3_MIL_COMPONENTS.keys()),
            {pid for k, pid, _ in exp6j.WAVE6J_MANIFEST if k == "military_v3"},
        )
        self.assertEqual(
            set(self.m45.MIL45_TIER3_UPGRADERS.keys()),
            {pid for k, pid, _ in exp6j.WAVE6J_MANIFEST if k == "military_v4_5"},
        )

    def test_03_ast_100_percent_tier3_and_zero_glass_literals(self) -> None:
        # 1. shanty_components.py
        t1 = ast.parse(KIT_FILES["shanty_modular"].read_text(encoding="utf-8"))
        for fn in [n for n in t1.body if isinstance(n, ast.FunctionDef) and n.name.startswith("fs_")]:
            has_t3 = any(isinstance(s, ast.Attribute) and isinstance(s.value, ast.Name) and s.value.id == "t3" for s in ast.walk(fn))
            self.assertTrue(has_t3, f"{fn.name} does not invoke tier3_detail_lib (t3.*)")
            for s in ast.walk(fn):
                if isinstance(s, ast.Constant) and isinstance(s.value, str):
                    self.assertNotIn("fs_glass", s.value.lower(), f"Forbidden fs_glass in {fn.name}")

        # 2. shanty_v2_components.py
        t2 = ast.parse(KIT_FILES["shanty_v2"].read_text(encoding="utf-8"))
        for fn in [n for n in t2.body if isinstance(n, ast.FunctionDef) and n.name.startswith("sh2_") and n.name != "sh2_component"]:
            has_t3 = any(isinstance(s, ast.Attribute) and isinstance(s.value, ast.Name) and s.value.id == "t3" for s in ast.walk(fn))
            self.assertTrue(has_t3, f"{fn.name} does not invoke tier3_detail_lib (t3.*)")
            for s in ast.walk(fn):
                if isinstance(s, ast.Constant) and isinstance(s.value, str):
                    self.assertNotIn("sh2_glass", s.value.lower(), f"Forbidden sh2_glass in {fn.name}")

        # 3. military_v3_components.py
        t3_ast = ast.parse(KIT_FILES["military_v3"].read_text(encoding="utf-8"))
        for fn in [n for n in t3_ast.body if isinstance(n, ast.FunctionDef) and n.name.startswith("build_") and n.name != "build_component"]:
            has_t3 = any(isinstance(s, ast.Attribute) and isinstance(s.value, ast.Name) and s.value.id == "t3" for s in ast.walk(fn))
            self.assertTrue(has_t3, f"{fn.name} does not invoke tier3_detail_lib (t3.*)")
            for s in ast.walk(fn):
                if isinstance(s, ast.Constant) and isinstance(s.value, str):
                    self.assertNotIn("mc3_glass", s.value.lower(), f"Forbidden mc3_glass in {fn.name}")

        # 4. military_v4_5_composer.py
        t4 = ast.parse(KIT_FILES["military_v4_5"].read_text(encoding="utf-8"))
        t3_helpers = {n.name: n for n in t4.body if isinstance(n, ast.FunctionDef) and n.name.startswith("_t3_")}
        self.assertGreaterEqual(len(t3_helpers), 18)
        for hname, fn in t3_helpers.items():
            for s in ast.walk(fn):
                if isinstance(s, ast.Constant) and isinstance(s.value, str):
                    self.assertNotIn("mk_glass", s.value.lower(), f"Forbidden mk_glass in {hname}")

    def test_04_offline_execute_shanty_modular_32_parts(self) -> None:
        unmapped: list[tuple[str, str]] = []
        for pid, spec in self.sh1.SHANTY_COMPONENTS.items():
            with self.subTest(part_id=pid):
                b = _make_shanty1_mock(self.sh1, pid)
                spec["build"](b)
                self.assertGreater(b.prim_count, 5, f"{pid} emitted too few primitives")
                self.assertGreaterEqual(len(set(b.materials_used)), 3, f"{pid} needs >= 3 material slots")
                self.assertEqual(b.invalid_slots, [], f"{pid} invalid slots: {b.invalid_slots}")
                self.assertEqual(b.invalid_buckets, [], f"{pid} invalid buckets: {b.invalid_buckets}")
                self.assertEqual(b.glass_violations, [], f"{pid} glass violations: {b.glass_violations}")
                self.assertGreater(len(b.colliders), 0, f"{pid} missing collider generation")
                for slot in sorted(set(b.materials_used)):
                    bmat = _canonical_blender_mat_name("shanty_modular", slot)
                    mi = imk.resolve_material_instance_path(bmat, default_mi=imk.UNMAPPED_SENTINEL)
                    if mi == imk.UNMAPPED_SENTINEL:
                        unmapped.append((pid, bmat))
        self.assertEqual(unmapped, [], f"Unmapped UE 5.8 MIs in shanty_modular: {unmapped}")

    def test_05_offline_execute_shanty_v2_26_parts(self) -> None:
        unmapped: list[tuple[str, str]] = []
        for pid, spec in self.sh2.SH2_COMPONENTS.items():
            with self.subTest(part_id=pid):
                b = _make_shanty2_mock(self.sh2, pid)
                spec["build"](b)
                self.assertGreater(b.prim_count, 5, f"{pid} emitted too few primitives")
                self.assertGreaterEqual(len(set(b.materials_used)), 3, f"{pid} needs >= 3 material slots")
                self.assertEqual(b.invalid_slots, [], f"{pid} invalid slots: {b.invalid_slots}")
                self.assertEqual(b.invalid_buckets, [], f"{pid} invalid buckets: {b.invalid_buckets}")
                self.assertEqual(b.glass_violations, [], f"{pid} glass violations: {b.glass_violations}")
                self.assertGreater(len(b.colliders), 0, f"{pid} missing collider generation")
                for slot in sorted(set(b.materials_used)):
                    bmat = _canonical_blender_mat_name("shanty_v2", slot)
                    mi = imk.resolve_material_instance_path(bmat, default_mi=imk.UNMAPPED_SENTINEL)
                    if mi == imk.UNMAPPED_SENTINEL:
                        unmapped.append((pid, bmat))
        self.assertEqual(unmapped, [], f"Unmapped UE 5.8 MIs in shanty_v2: {unmapped}")

    def test_06_offline_execute_military_v3_26_parts(self) -> None:
        unmapped: list[tuple[str, str]] = []
        for pid, spec in self.mc3.MC3_MIL_COMPONENTS.items():
            with self.subTest(part_id=pid):
                b = _make_mc3_mock(self.mc3, pid)
                spec["builder"](biome="vesper", builder=b)
                self.assertGreater(b.prim_count, 5, f"{pid} emitted too few primitives")
                self.assertGreaterEqual(len(set(b.materials_used)), 3, f"{pid} needs >= 3 material slots")
                self.assertEqual(b.invalid_slots, [], f"{pid} invalid slots: {b.invalid_slots}")
                self.assertEqual(b.invalid_buckets, [], f"{pid} invalid buckets: {b.invalid_buckets}")
                self.assertEqual(b.glass_violations, [], f"{pid} glass violations: {b.glass_violations}")
                self.assertGreater(len(b.colliders), 0, f"{pid} missing collider generation")
                for slot in sorted(set(b.materials_used)):
                    bmat = _canonical_blender_mat_name("military_v3", slot)
                    mi = imk.resolve_material_instance_path(bmat, default_mi=imk.UNMAPPED_SENTINEL)
                    if mi == imk.UNMAPPED_SENTINEL:
                        unmapped.append((pid, bmat))
        self.assertEqual(unmapped, [], f"Unmapped UE 5.8 MIs in military_v3: {unmapped}")

    def test_07_offline_execute_military_v4_5_18_heroes_and_footprint_bounds(self) -> None:
        mk_mod = importlib.import_module("loc_kit.micro_kit")
        valid_slots = set(mk_mod.MICRO_SLOTS)
        valid_buckets = set(mk_mod.MICRO_BUCKETS.keys())
        unmapped: list[tuple[str, str]] = []

        for pid, fn in self.m45.MIL45_TIER3_UPGRADERS.items():
            with self.subTest(part_id=pid):
                b = _MockMil45Builder(pid, valid_slots, valid_buckets, self.m45.MIL45_TIER3_PALETTE)
                fn(b)
                self.assertGreater(b.prim_count, 5, f"{pid} Tier-3 upgrader emitted too few primitives")
                self.assertGreaterEqual(len(set(b.materials_used)), 3, f"{pid} Tier-3 upgrader needs >= 3 material slots")
                self.assertEqual(b.invalid_slots, [], f"{pid} invalid slots: {b.invalid_slots}")
                self.assertEqual(b.invalid_buckets, [], f"{pid} invalid buckets: {b.invalid_buckets}")
                self.assertEqual(b.glass_violations, [], f"{pid} glass violations: {b.glass_violations}")
                for slot in sorted(set(b.materials_used)):
                    bmat = _canonical_blender_mat_name("military_v4_5", slot)
                    mi = imk.resolve_material_instance_path(bmat, default_mi=imk.UNMAPPED_SENTINEL)
                    if mi == imk.UNMAPPED_SENTINEL:
                        unmapped.append((pid, bmat))
                # Verify Tier-3 detail stays within <= 3% of each hero's baseline footprint!
                base = self.baselines[pid]
                b_size = base["size_m"]
                # Tier-3 sub-assemblies must never exceed baseline span * 1.03 on any axis
                for idx, ax in enumerate(("X", "Y", "Z")):
                    self.assertLessEqual(
                        b.size_m[idx],
                        b_size[idx] * 1.03 + 0.05,
                        f"{pid} Tier-3 {ax}-span {b.size_m[idx]}m exceeds baseline {b_size[idx]}m by >3%!",
                    )
        self.assertEqual(unmapped, [], f"Unmapped UE 5.8 MIs in military_v4_5: {unmapped}")

    def test_08_doorway_portal_and_bunker_clearance_100_percent_preserved(self) -> None:
        """Verifies NO primitive blocks ANY enterable doorway, archway, hangar mouth, or carved Track M3/M4 portal!"""
        # 1. shanty_modular navigable portals (strict clear opening boxes)
        sh1_portals: dict[str, tuple[float, float, float, float, float, float]] = {
            "fs_wall_arch_door_4m":      (-0.84, -0.30, 0.12, +0.84, +0.30, 2.10),
            "fs_int_arch_partition_4m":  (-0.95, -0.25, 0.12, +0.95, +0.25, 2.20),
            "fs_int_blast_door_frame_4m":(-0.92, -0.25, 0.12, +0.92, +0.25, 2.20),
            "fs_courtyard_arch_8m":      (-2.20, -0.60, 0.15, +2.20, +0.60, 3.25),
        }
        for pid, clear_box in sh1_portals.items():
            with self.subTest(kit="shanty_modular", portal=pid):
                b = _make_shanty1_mock(self.sh1, pid)
                self.sh1.SHANTY_COMPONENTS[pid]["build"](b)
                hits = [a for a in b.prim_aabbs if _aabb_intersects(a[0], clear_box)]
                self.assertEqual(hits, [], f"{pid} blocks clear portal volume {clear_box}: {hits[:3]}")

        # 2. shanty_v2 navigable portals
        sh2_portals: dict[str, tuple[float, float, float, float, float, float]] = {
            "sh2_hull_arch_portal_4m": (-0.95, -0.35, 0.12, +0.95, +0.35, 2.20),
            "sh2_salvage_rib_gate_8m": (-1.85, -0.60, 0.15, +1.85, +0.60, 3.25),
        }
        for pid, clear_box in sh2_portals.items():
            with self.subTest(kit="shanty_v2", portal=pid):
                b = _make_shanty2_mock(self.sh2, pid)
                self.sh2.SH2_COMPONENTS[pid]["build"](b)
                hits = [a for a in b.prim_aabbs if _aabb_intersects(a[0], clear_box)]
                self.assertEqual(hits, [], f"{pid} blocks clear portal volume {clear_box}: {hits[:3]}")

        # 3. military_v3 navigable blast gate & hangar portals
        mc3_portals: dict[str, tuple[float, float, float, float, float, float]] = {
            "mc3_int_blast_gate_16m":     (-3.20, -0.50, 0.12, +3.20, +0.50, 9.20),
            "mc3_hangar_trench_arch_24m": (-8.40, -4.00, 0.20, +8.40, +4.00, 10.20),
            "mc3_angled_hangar_bay_24m":  (-4.50, -9.50, 0.25, +4.50, +7.50, 10.00),
        }
        for pid, clear_box in mc3_portals.items():
            with self.subTest(kit="military_v3", portal=pid):
                b = _make_mc3_mock(self.mc3, pid)
                self.mc3.MC3_MIL_COMPONENTS[pid]["builder"](biome="vesper", builder=b)
                hits = [a for a in b.prim_aabbs if _aabb_intersects(a[0], clear_box)]
                self.assertEqual(hits, [], f"{pid} blocks clear portal volume {clear_box}: {hits[:3]}")

        # 4. military_v4_5 carved Track M3/M4 portals, elevator shafts, interior vaults & hangar mouths
        mk_mod = importlib.import_module("loc_kit.micro_kit")
        m45_clear_zones: dict[str, list[tuple[str, tuple[float, float, float, float, float, float]]]] = {
            "m45_grand_bastion_monolith_320m": [
                ("portal_1_airlock", (-2.45, +20.2, 0.05, +2.45, +23.8, 3.65)),
                ("portal_2_mech_bay", (+11.4, +20.2, 0.05, +20.6, +23.8, 3.75)),
                ("portal_3_2f_gallery", (-5.6, +20.2, 4.45, +5.6, +23.8, 7.80)),
                ("express_lift", (+11.6, +38.6, 12.0, +18.4, +45.4, 33.2)),
            ],
            "m45_grand_upper_citadel_220m": [
                ("high_cmd_vault", (-20.0, -33.0, 0.05, +20.0, +4.0, 9.20)),
            ],
            "m45_command_monolith_56m": [
                ("south_blast_portal", (-2.35, -14.2, 0.05, +2.35, -5.8, 3.65)),
                ("elevator_shaft", (-2.15, -0.15, 0.05, +2.15, +4.15, 44.3)),
                ("bridge_hq_cavern", (-10.6, -9.0, 44.0, +10.6, +9.0, 48.7)),
            ],
            "m45_garrison_control_tower_32m": [
                ("south_blast_portal", (-2.35, -14.2, 0.05, +2.35, -5.8, 3.65)),
                ("elevator_shaft", (-2.15, -0.15, 0.05, +2.15, +4.15, 24.3)),
                ("bridge_hq_cavern", (-7.3, -6.3, 24.0, +7.3, +6.3, 28.7)),
            ],
            "m45_squadron_hangar_34m": [
                ("open_hangar_bay_22m", (-10.5, -17.5, 0.20, +10.5, +13.0, 11.0)),
            ],
            "m45_outpost_command_bunker": [
                ("front_porch_doorway", (-2.35, -9.80, 0.05, +2.35, -7.00, 3.65)),
                ("1f_interior", (-4.40, -7.70, 0.05, +4.40, +6.60, 4.20)),
                ("2f_interior", (-7.50, -7.70, 4.00, +7.50, +6.60, 8.30)),
                ("2f_visor_opening", (-5.40, -9.50, 5.85, +5.40, -7.30, 7.85)),
            ],
            "m45_garrison_hangar_monolith": [
                ("door_a_front", (-27.85, -17.20, 0.05, -23.15, -14.00, 3.65)),
                ("door_b_hangar", (-5.80, -5.65, 0.05, +3.80, +0.65, 3.65)),
                ("hangar_bay_28m", (+3.00, -19.50, 0.25, +29.00, +17.50, 12.50)),
                ("elevator_shaft", (-19.70, +9.30, 7.90, -15.30, +13.70, 21.50)),
            ],
        }
        for pid, zones in m45_clear_zones.items():
            b = _MockMil45Builder(pid, set(mk_mod.MICRO_SLOTS), set(mk_mod.MICRO_BUCKETS.keys()), self.m45.MIL45_TIER3_PALETTE)
            self.m45.MIL45_TIER3_UPGRADERS[pid](b)
            for zname, clear_box in zones:
                with self.subTest(kit="military_v4_5", hero=pid, zone=zname):
                    hits = [a for a in b.w6j_aabbs if _aabb_intersects(a[0], clear_box)]
                    self.assertEqual(hits, [], f"{pid} Tier-3 geometry intrudes into {zname} {clear_box}: {hits[:3]}")

    def test_09_foundation_z_min_and_footprint_drift_guard(self) -> None:
        """Verifies deep foundation skirts (`-4m`, `-6m`, `-60m`) and <= 3% footprint drift helper."""
        # Check shanty_modular foundation skirt (`z_min <= -3.9`)
        b_fs = _make_shanty1_mock(self.sh1, "fs_foundation_skirt_4m")
        self.sh1.SHANTY_COMPONENTS["fs_foundation_skirt_4m"]["build"](b_fs)
        self.assertLessEqual(b_fs.bmin[2], -3.9, "fs_foundation_skirt_4m lost its -4.0m foundation skirt!")

        # Check shanty_v2 terrace foundation & starport pad skirts (`z_min <= -5.8`)
        for pid in ("sh2_terrace_foundation_8m", "sh2_starport_pad_24m"):
            b_s2 = _make_shanty2_mock(self.sh2, pid)
            self.sh2.SH2_COMPONENTS[pid]["build"](b_s2)
            self.assertLessEqual(b_s2.bmin[2], -5.8, f"{pid} lost its -6.0m canyon foundation skirt!")

        # Check military_v3 60m viaduct pier (`z_min <= -59.5`)
        b_mc3 = _make_mc3_mock(self.mc3, "mc3_viaduct_pier_60m")
        self.mc3.MC3_MIL_COMPONENTS["mc3_viaduct_pier_60m"]["builder"](biome="vesper", builder=b_mc3)
        self.assertLessEqual(b_mc3.bmin[2], -59.5, "mc3_viaduct_pier_60m lost its -60.0m gorge pier depth!")

        # Verify footprint drift guard logic (<= 3% pass, > 3% fail)
        ok_drift = exp6j.check_footprint_drift(
            "fs_wall_arch_door_4m",
            self.baselines["fs_wall_arch_door_4m"]["size_m"],
            self.baselines,
            max_drift_pct=3.0,
        )
        self.assertTrue(ok_drift["passed"])
        bad_size = [v * 1.08 for v in self.baselines["fs_wall_arch_door_4m"]["size_m"]]
        bad_drift = exp6j.check_footprint_drift(
            "fs_wall_arch_door_4m",
            bad_size,
            self.baselines,
            max_drift_pct=3.0,
        )
        self.assertFalse(bad_drift["passed"])

    def test_10_exporter_parse_args_and_dry_run_cli(self) -> None:
        # 1. Blender-style `--` separator parsing
        ns_blender = exp6j._parse_args(
            ["blender", "--background", "--python", "script.py", "--", "--dry-run", "--kit", "shanty_modular", "military_v4_5"]
        )
        self.assertTrue(ns_blender.dry_run)
        self.assertEqual(ns_blender.kit, ["shanty_modular", "military_v4_5"])

        # 2. Blender-mode with no `--` ignores Blender's own flags
        old_probe = exp6j._bpy_probe
        try:
            exp6j._bpy_probe = object()
            ns_no_sep = exp6j._parse_args(["blender", "--background", "--python", "script.py"])
            self.assertFalse(ns_no_sep.dry_run)
            self.assertIsNone(ns_no_sep.kit)
        finally:
            exp6j._bpy_probe = old_probe

        # 3. Full `--dry-run` CLI execution
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = exp6j.main(["export_wave6j_final_shanty_and_military.py", "--dry-run"])
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["total_planned"], 102)
        self.assertEqual(payload["colliders_planned"], 84)
        self.assertEqual(
            payload["kits"],
            {"shanty_modular": 32, "shanty_v2": 26, "military_v3": 26, "military_v4_5": 18},
        )
        self.assertEqual([p["part_id"] for p in payload["planned"] if p["baseline_size_m"] is None], [])


if __name__ == "__main__":
    unittest.main()
