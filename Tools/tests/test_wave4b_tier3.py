#!/usr/bin/env python3
"""Offline unit & contract test suite for Wave 4B Tier-3 Asset Quality Redesign.

`Tools/tests/test_wave4b_tier3.py`

Runs in pure Python (ZERO local Blender or AWS GPU dependency) and verifies:
  1. `py_compile` syntax check on all 4 modified kit files + `export_wave4b_kits.py`.
  2. `export_wave4b_kits.WAVE4B_MANIFEST` completeness (24 parts across 4 kits, exact catalog
     parity, existing canonical GLB paths on disk, Megascans natural exclusions enforced).
  3. AST contracts on all 24 upgraded builder functions:
       - `t3.Tier3Adapter` + >=5 `t3.add_*` sub-assembly calls,
       - ZERO forbidden raw glass material slots (`mk_glass`, `mkv_luxury_glass`,
         `urb_glass_shop`, `urb_glass_curtain`),
       - ZERO open-bottom lofts (`cap_bottom=False`) or open domes (`closed=False`),
       - `micro_kit_variants.py` has ZERO `get_glass_material` calls and remaps `mk_glass`
         to opaque slots across all 4 cultures,
       - `urban_street_kit.py` defines opaque `urb_obsidian_glaze` & `urb_obsidian_cavity`
         with ZERO `_glass` substring in their material names,
       - All 4 kit exporters accept `part_ids`.
  4. Full offline geometry execution of ALL 24 upgraded builders using a lightweight pure-Python
     `bmesh` + `mathutils` + `bpy` harness:
       - Balanced transform stack (`len(_xform_stack) == 0`),
       - Runtime `tier3_detail_lib` invocation count >= 5 per part,
       - ZERO forbidden/raw glass material slots emitted at runtime,
       - >= 3 distinct opaque materials emitted per part,
       - Exact bounding-box footprint parity <= 3.0% drift vs canonical baseline GLB on X, Y, Z,
       - Ground contact (`|z_min| <= 0.008m` for `mount_mode == "ground"`) and preserved `z_min`
         for skirted/cantilevered modules,
       - Conservative estimated post-bevel triangle counts clearing `tier3_qa_gate` bands
         (`>= 20,000` medium, `>= 35,000` hero).

Usage:
  python3 Tools/tests/test_wave4b_tier3.py
"""

from __future__ import annotations

import ast
import importlib
import math
import py_compile
import sys
import types
import unittest
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PROJECT = Path(__file__).resolve().parents[2]
BLENDER_DIR = PROJECT / "Tools" / "blender"
LOC_KIT_DIR = BLENDER_DIR / "loc_kit"
for p in (str(BLENDER_DIR), str(LOC_KIT_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import export_wave4b_kits as w4b  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402

WAVE4B_OWNED_CODE_FILES: tuple[Path, ...] = (
    LOC_KIT_DIR / "micro_kit_variants.py",
    LOC_KIT_DIR / "micro_kit_variants_wave2.py",
    LOC_KIT_DIR / "urban_street_kit.py",
    LOC_KIT_DIR / "groundworks_kit.py",
    BLENDER_DIR / "export_wave4b_kits.py",
)

# Canonical builder function names for the 24 upgraded Wave 4B parts
PART_BUILDER_MAP: dict[str, tuple[str, str]] = {
    # micro_kit_variants
    "mk_ballistic_window_4m__core_luxury": ("micro_kit_variants.py", "build_window_core_luxury"),
    "mk_maint_balcony_4m__core_luxury": ("micro_kit_variants.py", "build_balcony_core_luxury"),
    "mk_int_bulkhead_frame__core_luxury": ("micro_kit_variants.py", "build_bulkhead_core_luxury"),
    "mk_armor_panel_4m__core_luxury": ("micro_kit_variants.py", "build_armor_panel_core_luxury"),
    "mk_floodlight_bank__core_luxury": ("micro_kit_variants.py", "build_floodlight_core_luxury"),
    "mk_comms_dish_assembly__core_luxury": ("micro_kit_variants.py", "build_comms_core_luxury"),
    # micro_kit_variants_wave2
    "mk_hvac_louver_bay_4m__frontier_salvage": ("micro_kit_variants_wave2.py", "build_hvac_frontier_salvage"),
    "mk_stair_flight_4m__core_luxury": ("micro_kit_variants_wave2.py", "build_stair_core_luxury"),
    "mk_corner_bumper_4m__core_luxury": ("micro_kit_variants_wave2.py", "build_corner_pillar_core_luxury"),
    "mk_catwalk_grate_4m__core_luxury": ("micro_kit_variants_wave2.py", "build_catwalk_core_luxury"),
    "mk_int_holo_pedestal__core_luxury": ("micro_kit_variants_wave2.py", "build_holo_pedestal_core_luxury"),
    "mk_int_ergo_chair__industrial_heavy": ("micro_kit_variants_wave2.py", "build_chair_industrial_heavy"),
    # urban_street_kit
    "urb_side_street_24m": ("urban_street_kit.py", "build_urb_side_street_24m"),
    "urb_dense_midrise_row_48m": ("urban_street_kit.py", "build_urb_dense_midrise_row_48m"),
    "urb_shopfront_arcade_24m": ("urban_street_kit.py", "build_urb_shopfront_arcade_24m"),
    "urb_courtyard_block_48m": ("urban_street_kit.py", "build_urb_courtyard_block_48m"),
    "urb_commercial_galleria_48m": ("urban_street_kit.py", "build_urb_commercial_galleria_48m"),
    "urb_back_alley_16m": ("urban_street_kit.py", "build_urb_back_alley_16m"),
    # groundworks_kit
    "gw_retaining_embankment_wall_16m": ("groundworks_kit.py", "build_gw_retaining_embankment_wall_16m"),
    "gw_concrete_terrace_pad_12m": ("groundworks_kit.py", "build_gw_concrete_terrace_pad_12m"),
    "gw_access_ramp_12m": ("groundworks_kit.py", "build_gw_access_ramp_12m"),
    "gw_metal_walkway_deck_8m": ("groundworks_kit.py", "build_gw_metal_walkway_deck_8m"),
    "gw_industrial_deckway_16m": ("groundworks_kit.py", "build_gw_industrial_deckway_16m"),
    "gw_perimeter_security_fence_12m": ("groundworks_kit.py", "build_gw_perimeter_security_fence_12m"),
}

FORBIDDEN_GLASS_SLOT_KEYS = frozenset({
    "mk_glass",
    "mkv_luxury_glass",
    "urb_glass_shop",
    "urb_glass_curtain",
})


# ===========================================================================
# Lightweight Pure-Python `mathutils` / `bmesh` / `bpy` Offline Simulator
# ===========================================================================
class _Vec3:
    __slots__ = ("x", "y", "z")

    def __init__(self, xyz=(0.0, 0.0, 0.0), y=None, z=None):
        if y is not None and z is not None:
            self.x, self.y, self.z = float(xyz), float(y), float(z)
        elif isinstance(xyz, _Vec3):
            self.x, self.y, self.z = xyz.x, xyz.y, xyz.z
        else:
            vals = list(xyz)
            self.x = float(vals[0]) if len(vals) > 0 else 0.0
            self.y = float(vals[1]) if len(vals) > 1 else 0.0
            self.z = float(vals[2]) if len(vals) > 2 else 0.0

    def copy(self) -> "_Vec3":
        return _Vec3(self.x, self.y, self.z)

    def __iter__(self):
        yield self.x
        yield self.y
        yield self.z

    def __len__(self):
        return 3

    def __getitem__(self, i: int) -> float:
        return (self.x, self.y, self.z)[i]

    def __setitem__(self, i: int, val: float) -> None:
        if i == 0:
            self.x = float(val)
        elif i == 1:
            self.y = float(val)
        else:
            self.z = float(val)

    def __add__(self, o) -> "_Vec3":
        o = _Vec3(o)
        return _Vec3(self.x + o.x, self.y + o.y, self.z + o.z)

    def __radd__(self, o) -> "_Vec3":
        return self.__add__(o)

    def __sub__(self, o) -> "_Vec3":
        o = _Vec3(o)
        return _Vec3(self.x - o.x, self.y - o.y, self.z - o.z)

    def __rsub__(self, o) -> "_Vec3":
        o = _Vec3(o)
        return _Vec3(o.x - self.x, o.y - self.y, o.z - self.z)

    def __neg__(self) -> "_Vec3":
        return _Vec3(-self.x, -self.y, -self.z)

    def __mul__(self, s: float) -> "_Vec3":
        s = float(s)
        return _Vec3(self.x * s, self.y * s, self.z * s)

    def __rmul__(self, s: float) -> "_Vec3":
        return self.__mul__(s)

    def __truediv__(self, s: float) -> "_Vec3":
        s = float(s)
        return _Vec3(self.x / s, self.y / s, self.z / s)

    @property
    def length(self) -> float:
        return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

    def normalized(self) -> "_Vec3":
        L = self.length
        return _Vec3(self.x / L, self.y / L, self.z / L) if L > 1e-12 else _Vec3(0.0, 0.0, 0.0)

    def normalize(self) -> None:
        L = self.length
        if L > 1e-12:
            self.x /= L
            self.y /= L
            self.z /= L

    def dot(self, o) -> float:
        o = _Vec3(o)
        return self.x * o.x + self.y * o.y + self.z * o.z

    def lerp(self, o, t: float) -> "_Vec3":
        o = _Vec3(o)
        tf = float(t)
        return _Vec3(
            self.x + (o.x - self.x) * tf,
            self.y + (o.y - self.y) * tf,
            self.z + (o.z - self.z) * tf,
        )

    @property
    def length_squared(self) -> float:
        return self.x * self.x + self.y * self.y + self.z * self.z

    def cross(self, o) -> "_Vec3":
        o = _Vec3(o)
        return _Vec3(
            self.y * o.z - self.z * o.y,
            self.z * o.x - self.x * o.z,
            self.x * o.y - self.y * o.x,
        )

    def to_track_quat(self, track: str = "Z", up: str = "Y") -> "_Quat":
        return _Quat.from_track(self, track, up)

    def rotation_difference(self, other: "_Vec3") -> "_Quat":
        a = self.normalized()
        b = _Vec3(other).normalized()
        d = max(-1.0, min(1.0, a.dot(b)))
        if d > 0.999999:
            return _Quat(_Mat4.Identity(4))
        if d < -0.999999:
            axis = _Vec3(1, 0, 0).cross(a)
            if axis.length < 1e-5:
                axis = _Vec3(0, 1, 0).cross(a)
            axis = axis.normalized()
            return _Quat(_Mat4.Rotation(math.pi, 4, axis))
        axis = a.cross(b).normalized()
        ang = math.acos(d)
        return _Quat(_Mat4.Rotation(ang, 4, axis))


class _Quat:
    def __init__(self, mat4: "_Mat4"):
        self._m = mat4

    def to_matrix(self) -> "_Mat4":
        return self._m.copy()

    def to_euler(self) -> "_Euler":
        # Extract XYZ Euler from 3x3 rotation
        m = self._m.m
        sy = max(-1.0, min(1.0, -m[2][0]))
        ry = math.asin(sy)
        if abs(abs(sy) - 1.0) > 1e-6:
            rx = math.atan2(m[2][1], m[2][2])
            rz = math.atan2(m[1][0], m[0][0])
        else:
            rx = 0.0
            rz = math.atan2(-m[0][1], m[1][1])
        return _Euler((rx, ry, rz))

    @staticmethod
    def from_track(vec: _Vec3, track: str = "Z", up: str = "Y") -> "_Quat":
        # Build orthonormal rotation mapping local `track` axis -> vec.normalized()
        t_sgn = -1.0 if track.startswith("-") else 1.0
        t_ax = track[-1].upper()
        u_ax = up[-1].upper()
        v = vec.normalized()
        if v.length < 1e-12:
            return _Quat(_Mat4.Identity(4))
        t_vec = v * t_sgn
        ref = _Vec3(0, 0, 1) if abs(t_vec.z) < 0.99 else _Vec3(0, 1, 0)
        # Choose basis for (X, Y, Z)
        if t_ax == "Z":
            z_b = t_vec
            if u_ax == "Y":
                x_b = ref.cross(z_b)
                if x_b.length < 1e-9:
                    x_b = _Vec3(1, 0, 0).cross(z_b)
                x_b = x_b.normalized()
                y_b = z_b.cross(x_b).normalized()
            else:
                y_b = z_b.cross(ref)
                if y_b.length < 1e-9:
                    y_b = z_b.cross(_Vec3(0, 1, 0))
                y_b = y_b.normalized()
                x_b = y_b.cross(z_b).normalized()
        elif t_ax == "Y":
            y_b = t_vec
            x_b = y_b.cross(ref)
            if x_b.length < 1e-9:
                x_b = y_b.cross(_Vec3(1, 0, 0))
            x_b = x_b.normalized()
            z_b = x_b.cross(y_b).normalized()
        else:  # X
            x_b = t_vec
            z_b = x_b.cross(ref)
            if z_b.length < 1e-9:
                z_b = x_b.cross(_Vec3(0, 1, 0))
            z_b = z_b.normalized()
            y_b = z_b.cross(x_b).normalized()
        mat = _Mat4([
            [x_b.x, y_b.x, z_b.x, 0.0],
            [x_b.y, y_b.y, z_b.y, 0.0],
            [x_b.z, y_b.z, z_b.z, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ])
        return _Quat(mat)


class _Euler:
    def __init__(self, xyz=(0.0, 0.0, 0.0), order="XYZ"):
        vals = list(xyz)
        self.x = float(vals[0])
        self.y = float(vals[1])
        self.z = float(vals[2])
        self.order = order

    def __iter__(self):
        yield self.x
        yield self.y
        yield self.z

    def to_matrix(self) -> "_Mat4":
        rx = _Mat4.Rotation(self.x, 4, "X")
        ry = _Mat4.Rotation(self.y, 4, "Y")
        rz = _Mat4.Rotation(self.z, 4, "Z")
        return rz @ ry @ rx


class _Mat4:
    __slots__ = ("m",)

    def __init__(self, rows=None):
        if rows is None:
            self.m = [
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 0.0],
                [0.0, 0.0, 1.0, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ]
        elif isinstance(rows, _Mat4):
            self.m = [r[:] for r in rows.m]
        else:
            r = [list(map(float, row)) for row in rows]
            if len(r) == 3:
                self.m = [
                    r[0] + [0.0],
                    r[1] + [0.0],
                    r[2] + [0.0],
                    [0.0, 0.0, 0.0, 1.0],
                ]
            else:
                self.m = r

    def copy(self) -> "_Mat4":
        return _Mat4(self)

    def to_4x4(self) -> "_Mat4":
        return self.copy()

    def to_3x3(self) -> "_Mat4":
        return _Mat4([
            [self.m[0][0], self.m[0][1], self.m[0][2], 0.0],
            [self.m[1][0], self.m[1][1], self.m[1][2], 0.0],
            [self.m[2][0], self.m[2][1], self.m[2][2], 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ])

    @staticmethod
    def Identity(n: int = 4) -> "_Mat4":
        return _Mat4()

    @staticmethod
    def Translation(v) -> "_Mat4":
        v = _Vec3(v)
        return _Mat4([
            [1.0, 0.0, 0.0, v.x],
            [0.0, 1.0, 0.0, v.y],
            [0.0, 0.0, 1.0, v.z],
            [0.0, 0.0, 0.0, 1.0],
        ])

    @staticmethod
    def Diagonal(vals) -> "_Mat4":
        v = list(vals)
        while len(v) < 4:
            v.append(1.0)
        return _Mat4([
            [float(v[0]), 0.0, 0.0, 0.0],
            [0.0, float(v[1]), 0.0, 0.0],
            [0.0, 0.0, float(v[2]), 0.0],
            [0.0, 0.0, 0.0, float(v[3])],
        ])

    @staticmethod
    def Scale(factor: float, size: int = 4, axis=None) -> "_Mat4":
        f = float(factor)
        if axis is None:
            return _Mat4.Diagonal((f, f, f, 1.0))
        a = _Vec3(axis).normalized()
        k = f - 1.0
        return _Mat4([
            [1.0 + k * a.x * a.x, k * a.x * a.y, k * a.x * a.z, 0.0],
            [k * a.y * a.x, 1.0 + k * a.y * a.y, k * a.y * a.z, 0.0],
            [k * a.z * a.x, k * a.z * a.y, 1.0 + k * a.z * a.z, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ])

    @staticmethod
    def Rotation(angle: float, size: int = 4, axis="Z") -> "_Mat4":
        c = math.cos(angle)
        s = math.sin(angle)
        if isinstance(axis, str):
            ax = axis.upper()
            if ax == "X":
                return _Mat4([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]])
            if ax == "Y":
                return _Mat4([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]])
            return _Mat4([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])
        u = _Vec3(axis).normalized()
        t = 1.0 - c
        return _Mat4([
            [t * u.x * u.x + c, t * u.x * u.y - s * u.z, t * u.x * u.z + s * u.y, 0.0],
            [t * u.x * u.y + s * u.z, t * u.y * u.y + c, t * u.y * u.z - s * u.x, 0.0],
            [t * u.x * u.z - s * u.y, t * u.y * u.z + s * u.x, t * u.z * u.z + c, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ])

    def __matmul__(self, other):
        if isinstance(other, _Mat4):
            a, b = self.m, other.m
            out = [[0.0] * 4 for _ in range(4)]
            for i in range(4):
                ai0, ai1, ai2, ai3 = a[i]
                for j in range(4):
                    out[i][j] = ai0 * b[0][j] + ai1 * b[1][j] + ai2 * b[2][j] + ai3 * b[3][j]
            return _Mat4(out)
        v = _Vec3(other)
        m = self.m
        return _Vec3(
            m[0][0] * v.x + m[0][1] * v.y + m[0][2] * v.z + m[0][3],
            m[1][0] * v.x + m[1][1] * v.y + m[1][2] * v.z + m[1][3],
            m[2][0] * v.x + m[2][1] * v.y + m[2][2] * v.z + m[2][3],
        )


class _BMVert:
    __slots__ = ("co", "index", "is_valid", "link_faces")

    def __init__(self, co):
        self.co = _Vec3(co)
        self.index = 0
        self.is_valid = True
        self.link_faces: list["_BMFace"] = []


class _BMLoopUV:
    __slots__ = ("uv",)

    def __init__(self):
        self.uv = (0.0, 0.0)


class _BMLoop:
    __slots__ = ("vert", "_data")

    def __init__(self, vert: _BMVert):
        self.vert = vert
        self._data: dict[Any, _BMLoopUV] = {}

    def __getitem__(self, layer: Any) -> _BMLoopUV:
        uv = self._data.get(layer)
        if uv is None:
            uv = _BMLoopUV()
            self._data[layer] = uv
        return uv


class _BMFace:
    __slots__ = ("verts", "loops", "material_index", "smooth", "is_valid")

    def __init__(self, verts: list[_BMVert]):
        self.verts = list(verts)
        self.loops = [_BMLoop(v) for v in self.verts]
        self.material_index = 0
        self.smooth = False
        self.is_valid = True

    def calc_center_median(self) -> _Vec3:
        n = len(self.verts)
        if n == 0:
            return _Vec3(0, 0, 0)
        sx = sum(v.co.x for v in self.verts)
        sy = sum(v.co.y for v in self.verts)
        sz = sum(v.co.z for v in self.verts)
        return _Vec3(sx / n, sy / n, sz / n)


class _BMSeq(list):
    def ensure_lookup_table(self) -> None:
        for i, item in enumerate(self):
            if hasattr(item, "index"):
                item.index = i


class _BMVertSeq(_BMSeq):
    def new(self, co=(0.0, 0.0, 0.0)) -> _BMVert:
        v = _BMVert(co)
        v.index = len(self)
        self.append(v)
        return v


class _BMFaceSeq(_BMSeq):
    def new(self, verts) -> _BMFace:
        vlist = list(verts)
        f = _BMFace(vlist)
        for v in vlist:
            v.link_faces.append(f)
        self.append(f)
        return f


class _FakeBMesh:
    def __init__(self):
        self.verts = _BMVertSeq()
        self.faces = _BMFaceSeq()
        self.edges = _BMSeq()
        uv_token = object()
        self.loops = types.SimpleNamespace(
            layers=types.SimpleNamespace(
                uv=types.SimpleNamespace(verify=lambda: uv_token, active=uv_token),
            ),
        )

    def free(self) -> None:
        pass


def _bmesh_create_cube(bm: _FakeBMesh, size: float = 1.0, matrix: _Mat4 | None = None, calc_uvs: bool = False):
    h = float(size) * 0.5
    M = matrix if matrix is not None else _Mat4.Identity(4)
    corners = [
        (-h, -h, -h), (h, -h, -h), (h, h, -h), (-h, h, -h),
        (-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h),
    ]
    vs = [bm.verts.new(M @ c) for c in corners]
    quads = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (2, 3, 7, 6),
        (1, 2, 6, 5), (3, 0, 4, 7),
    ]
    for q in quads:
        bm.faces.new([vs[i] for i in q])
    return {"verts": vs}


def _bmesh_create_cone(
    bm: _FakeBMesh,
    cap_ends: bool = True,
    cap_tris: bool = False,
    segments: int = 12,
    radius1: float = 0.5,
    radius2: float = 0.5,
    depth: float = 1.0,
    matrix: _Mat4 | None = None,
    calc_uvs: bool = False,
):
    n = max(3, int(segments))
    hz = float(depth) * 0.5
    r1 = float(radius1)
    r2 = float(radius2)
    M = matrix if matrix is not None else _Mat4.Identity(4)
    bot = [bm.verts.new(M @ (r1 * math.cos(math.tau * i / n), r1 * math.sin(math.tau * i / n), -hz)) for i in range(n)]
    top = [bm.verts.new(M @ (r2 * math.cos(math.tau * i / n), r2 * math.sin(math.tau * i / n), +hz)) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    if cap_ends:
        bm.faces.new(list(reversed(bot)))
        bm.faces.new(top)
    return {"verts": bot + top}


def _bmesh_create_uvsphere(
    bm: _FakeBMesh,
    u_segments: int = 16,
    v_segments: int = 8,
    radius: float = 1.0,
    matrix: _Mat4 | None = None,
    calc_uvs: bool = False,
):
    u = max(4, int(u_segments))
    v = max(3, int(v_segments))
    r = float(radius)
    M = matrix if matrix is not None else _Mat4.Identity(4)
    all_vs: list[_BMVert] = []
    v_top = bm.verts.new(M @ (0.0, 0.0, r))
    v_bot = bm.verts.new(M @ (0.0, 0.0, -r))
    all_vs.extend([v_top, v_bot])
    rings: list[list[_BMVert]] = []
    for iv in range(1, v):
        phi = math.pi * iv / v
        sp, cp = math.sin(phi), math.cos(phi)
        ring = []
        for iu in range(u):
            th = math.tau * iu / u
            vv = bm.verts.new(M @ (r * sp * math.cos(th), r * sp * math.sin(th), r * cp))
            ring.append(vv)
            all_vs.append(vv)
        rings.append(ring)
    for iu in range(u):
        jn = (iu + 1) % u
        bm.faces.new([v_top, rings[0][iu], rings[0][jn]])
        bm.faces.new([v_bot, rings[-1][jn], rings[-1][iu]])
    for ri in range(len(rings) - 1):
        for iu in range(u):
            jn = (iu + 1) % u
            bm.faces.new([rings[ri][iu], rings[ri + 1][iu], rings[ri + 1][jn], rings[ri][jn]])
    return {"verts": all_vs}


def _bmesh_delete(bm: _FakeBMesh, geom=None, context: str = "FACES"):
    if not geom:
        return {}
    gset = set(geom)
    if "FACE" in context.upper():
        for f in gset:
            f.is_valid = False
        bm.faces[:] = [f for f in bm.faces if f not in gset]
        used_vs = {v for f in bm.faces for v in f.verts}
        for v in bm.verts:
            if v not in used_vs:
                v.is_valid = False
        bm.verts[:] = [v for v in bm.verts if v in used_vs]
    elif "VERT" in context.upper():
        for v in gset:
            v.is_valid = False
        bm.verts[:] = [v for v in bm.verts if v not in gset]
        bm.faces[:] = [f for f in bm.faces if all(v not in gset for v in f.verts)]
    return {}


def _bmesh_recalc_face_normals(bm: _FakeBMesh, faces=None):
    return {}


def _install_offline_blender_stubs() -> None:
    """Installs lightweight pure-Python `mathutils`, `bmesh`, `bpy`, and optional `numpy` stubs."""
    if "numpy" not in sys.modules:
        try:
            importlib.import_module("numpy")
        except ImportError:
            np_mod = types.ModuleType("numpy")
            np_mod.ndarray = list
            np_mod.float32 = float
            np_mod.uint8 = int
            np_mod.zeros = lambda *a, **kw: []
            np_mod.array = lambda x, *a, **kw: list(x)
            sys.modules["numpy"] = np_mod

    if "mathutils" not in sys.modules:
        mu = types.ModuleType("mathutils")
        mu.Vector = _Vec3
        mu.Matrix = _Mat4
        mu.Euler = _Euler
        mu.Quaternion = _Quat
        sys.modules["mathutils"] = mu

    if "bmesh" not in sys.modules:
        bm_mod = types.ModuleType("bmesh")
        bm_ops = types.SimpleNamespace(
            create_cube=_bmesh_create_cube,
            create_cone=_bmesh_create_cone,
            create_uvsphere=_bmesh_create_uvsphere,
            delete=_bmesh_delete,
            recalc_face_normals=_bmesh_recalc_face_normals,
        )
        bm_types = types.SimpleNamespace(BMesh=_FakeBMesh, BMVert=_BMVert, BMFace=_BMFace)
        bm_mod.new = _FakeBMesh
        bm_mod.ops = bm_ops
        bm_mod.types = bm_types
        sys.modules["bmesh"] = bm_mod

    if "bpy" not in sys.modules:
        bpy_mod = types.ModuleType("bpy")

        class _FakeMat:
            def __init__(self, name: str):
                self.name = name

        bpy_mod.types = types.SimpleNamespace(
            Material=_FakeMat,
            Mesh=object,
            Object=object,
            Collection=object,
        )
        bpy_mod.data = types.SimpleNamespace(
            materials={},
            meshes={},
            objects={},
        )
        bpy_mod.context = types.SimpleNamespace(
            scene=types.SimpleNamespace(collection=types.SimpleNamespace(objects=[])),
            view_layer=types.SimpleNamespace(objects=types.SimpleNamespace(active=None)),
        )
        bpy_mod.ops = types.SimpleNamespace()
        sys.modules["bpy"] = bpy_mod


@dataclass
class _OfflineBuildStats:
    part_id: str
    kit_dir: str
    bmin: tuple[float, float, float]
    bmax: tuple[float, float, float]
    size_xyz: tuple[float, float, float]
    raw_tris: int
    est_beveled_tris: int
    used_slots: list[str]
    t3_calls: int
    xform_stack_depth: int


def _analyze_buckets(
    part_id: str,
    kit_dir: str,
    buckets: dict[str, _FakeBMesh],
    slot_keys: list[str],
    bucket_bevel_specs: dict[str, tuple[float, int, float]],
    extra_verts: list[_Vec3] | None = None,
    extra_slots: set[str] | None = None,
    extra_tris: int = 0,
    t3_calls: int = 0,
    xform_stack_depth: int = 0,
) -> _OfflineBuildStats:
    xmin = ymin = zmin = float("inf")
    xmax = ymax = zmax = float("-inf")
    used_slot_idxs: set[int] = set()
    raw_tris = int(extra_tris)
    est_beveled = int(extra_tris)

    for bname, bm in buckets.items():
        if not bm.faces:
            continue
        b_raw = 0
        for f in bm.faces:
            nv = len(f.verts)
            if nv < 3:
                continue
            b_raw += nv - 2
            used_slot_idxs.add(int(f.material_index))
            for v in f.verts:
                x, y, z = v.co.x, v.co.y, v.co.z
                if x < xmin: xmin = x
                if y < ymin: ymin = y
                if z < zmin: zmin = z
                if x > xmax: xmax = x
                if y > ymax: ymax = y
                if z > zmax: zmax = z
        raw_tris += b_raw
        spec = bucket_bevel_specs.get(bname, (0.0, 0, 30.0))
        width, segs = float(spec[0]), int(spec[1])
        # Conservative post-bevel triangle multiplier calibrated against Blender angle-limited BEVEL
        mult = 1.0 if (width <= 0.0 or segs <= 0) else (1.0 + 1.8 * min(segs, 3))
        est_beveled += int(round(b_raw * mult))

    for v in (extra_verts or []):
        x, y, z = v.x, v.y, v.z
        if x < xmin: xmin = x
        if y < ymin: ymin = y
        if z < zmin: zmin = z
        if x > xmax: xmax = x
        if y > ymax: ymax = y
        if z > zmax: zmax = z

    used_slots = sorted(
        {slot_keys[i] for i in used_slot_idxs if 0 <= i < len(slot_keys)} | set(extra_slots or set())
    )
    return _OfflineBuildStats(
        part_id=part_id,
        kit_dir=kit_dir,
        bmin=(xmin, ymin, zmin),
        bmax=(xmax, ymax, zmax),
        size_xyz=(xmax - xmin, ymax - ymin, zmax - zmin),
        raw_tris=raw_tris,
        est_beveled_tris=est_beveled,
        used_slots=used_slots,
        t3_calls=t3_calls,
        xform_stack_depth=xform_stack_depth,
    )


_CACHED_OFFLINE_STATS: dict[str, _OfflineBuildStats] | None = None


def _execute_all_24_offline() -> dict[str, _OfflineBuildStats]:
    """Executes all 24 Wave 4B builders offline using pure-Python `FakeBMesh`."""
    global _CACHED_OFFLINE_STATS
    if _CACHED_OFFLINE_STATS is not None:
        return _CACHED_OFFLINE_STATS

    _install_offline_blender_stubs()

    # Import all kit modules cleanly under the stubbed Blender environment
    import tier3_detail_lib as t3  # noqa: E402
    import micro_kit as mk  # noqa: E402
    import micro_kit_variants as mkv  # noqa: E402
    import micro_kit_variants_wave2 as mkv2  # noqa: E402
    import urban_street_kit as urb  # noqa: E402
    import groundworks_kit as gw  # noqa: E402

    # Wrap all t3.add_* helpers on BOTH `tier3_detail_lib` and `loc_kit.tier3_detail_lib` if aliased
    t3_modules = [t3]
    lk_t3 = sys.modules.get("loc_kit.tier3_detail_lib")
    if lk_t3 is not None and lk_t3 is not t3:
        t3_modules.append(lk_t3)

    call_counter = {"n": 0}
    orig_t3_fns: list[tuple[Any, str, Any]] = []
    for mod in t3_modules:
        for attr in dir(mod):
            if attr.startswith("add_") and callable(getattr(mod, attr)):
                fn = getattr(mod, attr)
                orig_t3_fns.append((mod, attr, fn))

                def _make_wrapper(f):
                    def _wrapped(*args, **kwargs):
                        call_counter["n"] += 1
                        return f(*args, **kwargs)
                    return _wrapped

                setattr(mod, attr, _make_wrapper(fn))

    # Build dummy material dicts for Urban & Groundworks
    FakeMat = sys.modules["bpy"].types.Material
    urb_mats = {slot: FakeMat(f"URB_{slot}") for slot in urb.URB_SLOTS}
    gw_mats = {slot: FakeMat(f"GW_{slot}") for slot in gw.GW_SLOTS}

    # Intercept UrbanStreetBuilder.finish and GroundworksBuilder.finish to return bucket snapshots
    orig_urb_finish = urb.UrbanStreetBuilder.finish
    orig_gw_finish = gw.GroundworksBuilder.finish

    def _mock_urb_finish(self, collection=None):
        return (self.buckets, list(urb.URB_SLOTS), len(self._xform_stack) - 1)

    def _mock_gw_finish(self):
        return (self.buckets, list(gw.GW_SLOTS), len(self._xform_stack) - 1)

    urb.UrbanStreetBuilder.finish = _mock_urb_finish
    gw.GroundworksBuilder.finish = _mock_gw_finish

    # Normalize bevel spec dictionaries to (width, segs, angle)
    mk_bevel_specs: dict[str, tuple[float, int, float]] = {
        k: (float(v[0]), int(v[1]), float(v[2])) for k, v in mk.MICRO_BUCKETS.items()
    }

    results: dict[str, _OfflineBuildStats] = {}
    try:
        urb_by_id = {spec["id"]: spec["builder"] for spec in urb.URBAN_STREET_CATALOG}
        gw_by_id = {pid: fn for pid, _desc, fn in gw.GROUNDWORKS_SPECS}

        for kit_dir, part_id, _mount_mode, _inst, _base_sz, _base_zmin in w4b.WAVE4B_MANIFEST:
            call_counter["n"] = 0

            if kit_dir == "micro_kit_variants":
                spec = mkv.VARIANT_BY_ID[part_id]
                vb = mkv.VariantBuilder(part_id)
                spec["builder"](vb)
                extra_vs: list[_Vec3] = []
                extra_slots: set[str] = set()
                extra_tris = 0
                for corners, mat_slot, _uv in getattr(vb, "atlas_quads", []):
                    for c in corners:
                        extra_vs.append(_Vec3(c))
                    extra_slots.add(mat_slot)
                    extra_tris += 2
                results[part_id] = _analyze_buckets(
                    part_id, kit_dir, vb.buckets, list(mkv.VARIANT_SLOTS), mk_bevel_specs,
                    extra_verts=extra_vs, extra_slots=extra_slots, extra_tris=extra_tris,
                    t3_calls=call_counter["n"], xform_stack_depth=len(vb._xform_stack) - 1,
                )

            elif kit_dir == "micro_kit_variants_w2":
                spec = mkv2.VARIANT_W2_BY_ID[part_id]
                vb = mkv2.VariantBuilderW2(part_id)
                spec["builder"](vb)
                extra_vs = []
                extra_slots = set()
                extra_tris = 0
                for corners, mat_slot, _uv in getattr(vb, "atlas_quads", []):
                    for c in corners:
                        extra_vs.append(_Vec3(c))
                    extra_slots.add(mat_slot)
                    extra_tris += 2
                results[part_id] = _analyze_buckets(
                    part_id, kit_dir, vb.buckets, list(mkv2.VARIANT_SLOTS), mk_bevel_specs,
                    extra_verts=extra_vs, extra_slots=extra_slots, extra_tris=extra_tris,
                    t3_calls=call_counter["n"], xform_stack_depth=len(vb._xform_stack) - 1,
                )

            elif kit_dir == "urban_street_kit":
                buckets, slot_keys, xdepth = urb_by_id[part_id](urb_mats)
                results[part_id] = _analyze_buckets(
                    part_id, kit_dir, buckets, slot_keys, urb.URB_BUCKETS,
                    t3_calls=call_counter["n"], xform_stack_depth=xdepth,
                )

            elif kit_dir == "groundworks_kit":
                buckets, slot_keys, xdepth = gw_by_id[part_id](gw_mats)
                results[part_id] = _analyze_buckets(
                    part_id, kit_dir, buckets, slot_keys, gw.GW_BUCKETS,
                    t3_calls=call_counter["n"], xform_stack_depth=xdepth,
                )
            else:
                raise AssertionError(f"Unknown kit_dir: {kit_dir}")
    finally:
        urb.UrbanStreetBuilder.finish = orig_urb_finish
        gw.GroundworksBuilder.finish = orig_gw_finish
        for mod, attr, fn in orig_t3_fns:
            setattr(mod, attr, fn)

    _CACHED_OFFLINE_STATS = results
    return results


# ===========================================================================
# Unit & Contract Test Suite
# ===========================================================================
class TestWave4BTier3(unittest.TestCase):
    _offline_stats: dict[str, _OfflineBuildStats] | None = None
    _baseline_metrics: dict[str, qa.GlbMetrics] | None = None

    @classmethod
    def setUpClass(cls) -> None:
        cls._offline_stats = _execute_all_24_offline()
        cls._baseline_metrics = {}
        for kit_dir, part_id, *_ in w4b.WAVE4B_MANIFEST:
            glb = PROJECT / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{part_id}.glb"
            if glb.is_file():
                cls._baseline_metrics[part_id] = qa.parse_glb_metrics(glb)

    # 1. Syntax / py_compile gate
    def test_01_py_compile_all_wave4b_files(self) -> None:
        for path in WAVE4B_OWNED_CODE_FILES:
            self.assertTrue(path.is_file(), f"Missing owned file: {path}")
            py_compile.compile(str(path), doraise=True)

    # 2. Manifest, catalog, and canonical GLB parity
    def test_02_exporter_manifest_and_catalog_parity(self) -> None:
        self.assertEqual(len(w4b.WAVE4B_MANIFEST), 24, "Wave 4B must upgrade exactly 24 parts")
        self.assertEqual(len(set(w4b.WAVE4B_PART_IDS)), 24, "Duplicate part IDs in WAVE4B_MANIFEST")

        by_kit: dict[str, int] = {}
        for kit_dir, part_id, mount_mode, inst, base_sz, _zmin in w4b.WAVE4B_MANIFEST:
            by_kit[kit_dir] = by_kit.get(kit_dir, 0) + 1
            self.assertIn(mount_mode, ("ground", "floating"))
            self.assertGreater(inst, 0)
            self.assertEqual(len(base_sz), 3)
            glb = PROJECT / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{part_id}.glb"
            self.assertTrue(glb.is_file(), f"Canonical baseline GLB missing on disk: {glb}")

        self.assertEqual(
            by_kit,
            {
                "micro_kit_variants": 6,
                "micro_kit_variants_w2": 6,
                "urban_street_kit": 6,
                "groundworks_kit": 6,
            },
        )

    # 3. Megascans natural elements explicitly skipped
    def test_03_megascans_natural_items_explicitly_skipped(self) -> None:
        for forbidden_natural in ("gw_gravel_dirt_track_16m", "gw_frontier_boardwalk_12m"):
            self.assertNotIn(forbidden_natural, w4b.WAVE4B_PART_IDS)
        skipped_names = {row[1] for row in w4b.WAVE4B_SKIPPED_MEGASCANS}
        self.assertIn("gw_gravel_dirt_track_16m", skipped_names)
        self.assertIn("gw_frontier_boardwalk_12m", skipped_names)

    # 4. AST contracts: Tier3Adapter usage, zero glass literals, zero open edges, part_ids support
    def test_04_ast_tier3_usage_and_zero_glass_contracts(self) -> None:
        file_asts: dict[str, tuple[str, ast.Module]] = {}
        for fname in (
            "micro_kit_variants.py",
            "micro_kit_variants_wave2.py",
            "urban_street_kit.py",
            "groundworks_kit.py",
        ):
            src = (LOC_KIT_DIR / fname).read_text(encoding="utf-8")
            file_asts[fname] = (src, ast.parse(src, filename=fname))

        # Verify micro_kit_variants has ZERO get_glass_material calls
        mkv_src = file_asts["micro_kit_variants.py"][0]
        self.assertNotIn("get_glass_material", mkv_src, "micro_kit_variants.py must not emit translucent glass shaders")

        # Verify urban_street_kit defines opaque obsidian slots with no _glass token in material name
        urb_src = file_asts["urban_street_kit.py"][0]
        self.assertIn('"urb_obsidian_glaze"', urb_src)
        self.assertIn('"urb_obsidian_cavity"', urb_src)
        self.assertIn('f"URB_ObsidianGlaze{suf}"', urb_src)
        self.assertIn('f"URB_ObsidianCavity{suf}"', urb_src)

        # Verify every one of the 24 builder functions uses Tier3Adapter, >=5 t3.add_* calls,
        # zero forbidden glass slot strings, and zero cap_bottom=False / closed=False
        for part_id, (fname, fn_name) in PART_BUILDER_MAP.items():
            src, tree = file_asts[fname]
            fn_node = next(
                (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == fn_name),
                None,
            )
            self.assertIsNotNone(fn_node, f"Builder function {fn_name} missing in {fname}")
            fn_src = ast.get_source_segment(src, fn_node) or ""

            self.assertIn("Tier3Adapter", fn_src, f"{part_id} ({fn_name}) does not use t3.Tier3Adapter")
            t3_add_calls = sum(
                1
                for n in ast.walk(fn_node)
                if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute)
                and n.func.attr.startswith("add_")
                and isinstance(n.func.value, ast.Name)
                and n.func.value.id == "t3"
            )
            self.assertGreaterEqual(
                t3_add_calls, 5, f"{part_id} ({fn_name}) has only {t3_add_calls} t3.add_* calls (need >= 5)"
            )

            # Zero forbidden glass slot literals inside upgraded builder
            # (allow naming a glass slot ONLY inside `strip_boxes=...` where it is being stripped!)
            strip_box_nodes: set[int] = set()
            for call in ast.walk(fn_node):
                if isinstance(call, ast.Call):
                    for kw in call.keywords:
                        if kw.arg == "strip_boxes":
                            for sub in ast.walk(kw.value):
                                strip_box_nodes.add(id(sub))
            for lit in ast.walk(fn_node):
                if id(lit) in strip_box_nodes:
                    continue
                if isinstance(lit, ast.Constant) and isinstance(lit.value, str):
                    self.assertNotIn(
                        lit.value,
                        FORBIDDEN_GLASS_SLOT_KEYS,
                        f"{part_id} ({fn_name}) emits forbidden glass slot '{lit.value}'",
                    )

            # Zero open-bottom lofts or open domes
            for call in ast.walk(fn_node):
                if isinstance(call, ast.Call):
                    for kw in call.keywords:
                        if kw.arg in ("cap_bottom", "closed") and isinstance(kw.value, ast.Constant):
                            self.assertNotEqual(
                                kw.value.value,
                                False,
                                f"{part_id} ({fn_name}) passes {kw.arg}=False (open edge risk!)",
                            )

    # 5. Runtime zero-glass, >=3 materials, balanced xforms, and Tier-3 runtime invocations
    def test_05_runtime_zero_glass_materials_and_t3_invocations(self) -> None:
        assert self._offline_stats is not None
        for kit_dir, part_id, *_ in w4b.WAVE4B_MANIFEST:
            st = self._offline_stats[part_id]
            self.assertEqual(
                st.xform_stack_depth,
                0,
                f"{part_id} ended with unbalanced xform stack depth={st.xform_stack_depth}",
            )
            self.assertGreaterEqual(
                st.t3_calls,
                5,
                f"{part_id} executed only {st.t3_calls} tier3_detail_lib calls at runtime",
            )
            self.assertGreaterEqual(
                len(st.used_slots),
                3,
                f"{part_id} emitted only {len(st.used_slots)} materials ({st.used_slots}); need >= 3",
            )
            for slot in st.used_slots:
                low = slot.lower()
                self.assertNotIn(
                    slot,
                    FORBIDDEN_GLASS_SLOT_KEYS,
                    f"{part_id} emitted forbidden glass slot '{slot}'",
                )
                self.assertNotIn(
                    "_glass",
                    low,
                    f"{part_id} emitted raw *_glass slot '{slot}' (fails strict tier3_qa_gate!)",
                )

    # 6. Exact footprint preservation (<= 3.0% max extent drift) & grounding parity
    def test_06_footprint_preservation_within_3pct_and_grounding(self) -> None:
        assert self._offline_stats is not None
        assert self._baseline_metrics is not None
        failures: list[str] = []

        for kit_dir, part_id, mount_mode, _inst, base_sz, base_zmin in w4b.WAVE4B_MANIFEST:
            st = self._offline_stats[part_id]
            ref_m = self._baseline_metrics.get(part_id)
            ref_sz = ref_m.size_zup if ref_m is not None else base_sz

            for i, ax in enumerate(("x", "y", "z")):
                exp_v = float(ref_sz[i])
                act_v = float(st.size_xyz[i])
                rel = abs(act_v - exp_v) / exp_v if exp_v > 1e-5 else abs(act_v - exp_v)
                if rel > 0.03:
                    failures.append(
                        f"{part_id}: axis {ax} actual={act_v:.4f}m vs baseline={exp_v:.4f}m "
                        f"(drift={rel * 100.0:.2f}% > 3.00%) | bmin={[round(v, 3) for v in st.bmin]} "
                        f"bmax={[round(v, 3) for v in st.bmax]}"
                    )

            if mount_mode == "ground":
                if abs(st.bmin[2]) > 0.008:
                    failures.append(
                        f"{part_id}: ground_contact z_min={st.bmin[2]:+.4f}m exceeds ±0.008m"
                    )
            else:
                ref_zmin = ref_m.z_min if ref_m is not None else base_zmin
                if abs(st.bmin[2] - ref_zmin) > 0.06:
                    failures.append(
                        f"{part_id}: skirt/cantilever z_min={st.bmin[2]:+.4f}m drifted from baseline {ref_zmin:+.4f}m"
                    )

        if failures:
            self.fail("Footprint/grounding drift failures:\n  - " + "\n  - ".join(failures))

    # 7. Tier-3 triangle density band check (conservative post-bevel estimate)
    def test_07_tier3_triangle_density_bands(self) -> None:
        assert self._offline_stats is not None
        failures: list[str] = []

        for kit_dir, part_id, _mount_mode, _inst, base_sz, _zmin in w4b.WAVE4B_MANIFEST:
            st = self._offline_stats[part_id]
            tier_band = qa.infer_tier_band(part_id, st.size_xyz)
            req_tris = qa.TIER3_TRI_BANDS[tier_band]
            if st.est_beveled_tris < req_tris:
                failures.append(
                    f"{part_id} ({tier_band}): est_beveled_tris={st.est_beveled_tris:,} "
                    f"(raw={st.raw_tris:,}) < required {req_tris:,}"
                )

        if failures:
            self.fail("Tier-3 triangle density failures:\n  - " + "\n  - ".join(failures))

    # 8. Exporter CLI arg parser and footprint helper unit tests
    def test_08_exporter_cli_and_footprint_helper(self) -> None:
        ns = w4b._parse_args(["blender", "--", "--parts", "urb_side_street_24m", "--qa-json", "/tmp/w4b.json"])
        self.assertEqual(ns.parts, ["urb_side_street_24m"])
        self.assertEqual(ns.qa_json, "/tmp/w4b.json")
        self.assertFalse(ns.no_strict_glass)

        ok, deltas, errs = w4b._check_footprint_drift((24.0, 12.1, 18.0), (24.0, 12.0, 17.99), max_drift_frac=0.03)
        self.assertTrue(ok)
        self.assertEqual(errs, [])
        self.assertLessEqual(max(deltas.values()), 3.0)

        ok_bad, _d, errs_bad = w4b._check_footprint_drift((26.0, 12.0, 18.0), (24.0, 12.0, 18.0), max_drift_frac=0.03)
        self.assertFalse(ok_bad)
        self.assertTrue(any("footprint_drift_x" in e for e in errs_bad))


def _print_diagnostic_table() -> None:
    stats = _execute_all_24_offline()
    print("\n=== Wave 4B Offline Geometry Verification Table (24 Assets) ===")
    print(
        f"{'part_id':42s} | {'kit':21s} | {'inst':>5s} | {'tier':>6s} | "
        f"{'old_tri':>7s} | {'raw_tri':>7s} | {'est_tri':>7s} | {'drift%':>6s} | {'z_min':>7s} | {'mats':>4s} | {'t3':>3s}"
    )
    print("-" * 145)
    for kit_dir, part_id, _mm, inst, base_sz, _zmin in w4b.WAVE4B_MANIFEST:
        st = stats[part_id]
        glb = PROJECT / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{part_id}.glb"
        ref = qa.parse_glb_metrics(glb)
        drift = max(
            abs(st.size_xyz[i] - ref.size_zup[i]) / ref.size_zup[i] * 100.0
            for i in range(3)
        )
        tier = qa.infer_tier_band(part_id, st.size_xyz)
        print(
            f"{part_id:42s} | {kit_dir:21s} | {inst:5d} | {tier:>6s} | "
            f"{ref.triangles:7,d} | {st.raw_tris:7,d} | {st.est_beveled_tris:7,d} | "
            f"{drift:5.2f}% | {st.bmin[2]:+7.3f} | {len(st.used_slots):4d} | {st.t3_calls:3d}"
        )


if __name__ == "__main__":
    if "--table" in sys.argv:
        sys.argv.remove("--table")
        _print_diagnostic_table()
    unittest.main(verbosity=2)
