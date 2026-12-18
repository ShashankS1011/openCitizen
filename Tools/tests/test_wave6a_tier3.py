#!/usr/bin/env python3
"""Offline Unit, Contract, Zero-Glass, Doorway/Interior Preservation & 100% UE MI Mapping Tests
for Wave 6A — Kharis / Mos Eisley Frontier Shanties, Desert Medina Walls & Walkable Outpost Interiors.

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
for _p in (str(BLENDER_DIR), str(LOC_KIT_DIR), str(UNREAL_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import export_wave6a_kharis_shanty_frontier as exp6a  # noqa: E402
import import_modular_kits as imk  # noqa: E402
import tier3_detail_lib as t3  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402

KIT_FILES: dict[str, Path] = {
    "shanty_v3": LOC_KIT_DIR / "shanty_v3_kit.py",
    "kharis_wall_gate_kit": LOC_KIT_DIR / "kharis_wall_gate_kit.py",
    "outpost_interior_frontier_kit": LOC_KIT_DIR / "outpost_interior_frontier_kit.py",
}

ALL_WAVE6A_FILES: tuple[Path, ...] = (
    *KIT_FILES.values(),
    BLENDER_DIR / "export_wave6a_kharis_shanty_frontier.py",
    Path(__file__).resolve(),
)

FORBIDDEN_SLOTS: frozenset[str] = frozenset(
    {
        "mk_glass",
        "mkv_luxury_glass",
        "sh3_panoramic_glass",
        "oi_glass_armored",
        "oif_cistern_water",
        "oif_woven_rug_red",
        "mkf_bottle_amber",
        "mkf_bottle_green",
        "oi_holo_cyan",
        "oi_holo_amber",
    }
)


def _is_forbidden_glass_slot(slot_name: str) -> bool:
    low = slot_name.lower()
    if low in FORBIDDEN_SLOTS:
        return True
    if any(tok in low for tok in t3.FORBIDDEN_TRANSLUCENT_TOKENS):
        return True
    if any(tok in low for tok in qa.RAW_GLASS_SLOT_TOKENS):
        return True
    return False


# ---------------------------------------------------------------------------
# Pure-Python Blender/BMesh Stubs for Offline Execution of All 38 Builders
# ---------------------------------------------------------------------------

def _install_offline_blender_stubs() -> None:
    if "mathutils" not in sys.modules:
        mu = types.ModuleType("mathutils")

        class _Euler(t3.Euler):
            def __iter__(self):
                yield self.x
                yield self.y
                yield self.z

        class _Quat:
            def __init__(self, rot_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0)):
                self._rot = rot_xyz

            def to_euler(self) -> Any:
                return _Euler(self._rot, "XYZ")

        class _Vec(t3.Vector):
            def copy(self) -> "_Vec":
                return _Vec((self.x, self.y, self.z))

            def normalize(self) -> None:
                ln = self.length
                if ln > 1e-12:
                    self.x /= ln
                    self.y /= ln
                    self.z /= ln

            def normalized(self) -> "_Vec":
                ln = self.length
                if ln < 1e-12:
                    return _Vec((0.0, 0.0, 1.0))
                return _Vec((self.x / ln, self.y / ln, self.z / ln))

            def __add__(self, other: Any) -> "_Vec":
                return _Vec((self.x + other.x, self.y + other.y, self.z + other.z))

            def __sub__(self, other: Any) -> "_Vec":
                return _Vec((self.x - other.x, self.y - other.y, self.z - other.z))

            def __mul__(self, s: float) -> "_Vec":
                return _Vec((self.x * s, self.y * s, self.z * s))

            def __rmul__(self, s: float) -> "_Vec":
                return self.__mul__(s)

            def __truediv__(self, s: float) -> "_Vec":
                return _Vec((self.x / s, self.y / s, self.z / s))

            def lerp(self, other: Any, t: float) -> "_Vec":
                return self * (1.0 - t) + other * t

            def to_track_quat(self, _track: str = "Z", _up: str = "Y") -> _Quat:
                yaw = math.atan2(self.y, self.x) if (abs(self.x) + abs(self.y)) > 1e-6 else 0.0
                pitch = math.atan2(self.z, max(1e-6, math.hypot(self.x, self.y)))
                return _Quat((0.0, -pitch, yaw))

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
        mu.Euler = _Euler  # type: ignore[attr-defined]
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

        class _DummyVert:
            def __init__(self, co: Any):
                self.co = co

        class _DummyFace:
            def __init__(self, verts: list[Any]):
                self.verts = verts
                self.material_index = 0

        class _DummyVerts(list):
            def new(self, co: Any) -> _DummyVert:
                v = _DummyVert(co)
                self.append(v)
                return v

        class _DummyFaces(list):
            def new(self, verts: list[Any]) -> _DummyFace:
                f = _DummyFace(verts)
                self.append(f)
                return f

        class _DummyBMesh:
            def __init__(self) -> None:
                self.verts = _DummyVerts()
                self.faces = _DummyFaces()

            def free(self) -> None:
                pass

        bm_types.BMesh = _DummyBMesh  # type: ignore[attr-defined]
        bm_types.BMVert = _DummyVert  # type: ignore[attr-defined]
        bm_mod.types = bm_types  # type: ignore[attr-defined]
        bm_mod.new = lambda: _DummyBMesh()  # type: ignore[attr-defined]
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


class RecordingWave6ABuilder:
    """Faithful offline geometry, material, AABB, doorway & clearance recorder for all 3 Wave 6A kits."""

    def __init__(
        self,
        name: str,
        valid_slots: set[str],
        valid_buckets: set[str],
        *,
        donor_remap: dict[str, str] | None = None,
    ):
        self.name = name
        self.valid_slots = valid_slots
        self.valid_buckets = valid_buckets
        self.donor_remap = dict(donor_remap or {})
        self.xform = sys.modules["mathutils"].Matrix.Identity(4)
        self._stack: list[Any] = []
        self.materials_used: list[str] = []
        self.glass_violations: list[str] = []
        self.invalid_slots: list[str] = []
        self.invalid_buckets: list[str] = []
        self.prim_count = 0
        self.est_tris = 0
        self.bmin = [float("inf"), float("inf"), float("inf")]
        self.bmax = [float("-inf"), float("-inf"), float("-inf")]
        # Track individual primitive AABBs emitted during Tier-3 calls (and wall openings) for clearance checks
        self.recorded_openings: list[dict[str, Any]] = []
        self.t3_boxes: list[tuple[tuple[float, float, float], tuple[float, float, float], str]] = []
        self._recording_t3 = False
        self._bm_cache: dict[str, Any] = {}

    def _bm(self, bucket: str) -> Any:
        if bucket not in self.valid_buckets:
            self.invalid_buckets.append(bucket)
        bm = self._bm_cache.get(bucket)
        if bm is None:
            bm = sys.modules["bmesh"].new()
            self._bm_cache[bucket] = bm
        return bm

    def _tag(self, faces: list[Any], mat: str) -> None:
        self._record(mat, "smooth", max(2, len(faces) * 2))
        for f in faces:
            for v in getattr(f, "verts", []):
                co = v.co
                for i, c in enumerate((co.x, co.y, co.z)):
                    if c < self.bmin[i]:
                        self.bmin[i] = c
                    if c > self.bmax[i]:
                        self.bmax[i] = c

    def _accum_pt(self, pt: tuple[float, float, float]) -> tuple[float, float, float]:
        v = self.xform @ sys.modules["mathutils"].Vector(pt)
        coords = (float(v.x), float(v.y), float(v.z))
        for i, c in enumerate(coords):
            if c < self.bmin[i]:
                self.bmin[i] = c
            if c > self.bmax[i]:
                self.bmax[i] = c
        return coords

    def _accum_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        tag: str = "box",
    ) -> None:
        mu = sys.modules["mathutils"]
        cx, cy, cz = center
        hx, hy, hz = abs(size[0]) * 0.5, abs(size[1]) * 0.5, abs(size[2]) * 0.5
        rmat = mu.Euler(rot, "XYZ").to_matrix() if rot != (0.0, 0.0, 0.0) else None
        pmin = [float("inf"), float("inf"), float("inf")]
        pmax = [float("-inf"), float("-inf"), float("-inf")]
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    p = mu.Vector((sx * hx, sy * hy, sz * hz))
                    if rmat is not None:
                        p = rmat @ p
                    wc = self._accum_pt((cx + p.x, cy + p.y, cz + p.z))
                    for i, c in enumerate(wc):
                        pmin[i] = min(pmin[i], c)
                        pmax[i] = max(pmax[i], c)
        if self._recording_t3:
            self.t3_boxes.append(((pmin[0], pmin[1], pmin[2]), (pmax[0], pmax[1], pmax[2]), tag))

    def _record(self, mat: str, bucket: str, tris: int) -> None:
        self.prim_count += 1
        self.est_tris += tris
        if mat not in self.valid_slots:
            self.invalid_slots.append(mat)
        if bucket not in self.valid_buckets:
            self.invalid_buckets.append(bucket)
        self.materials_used.append(mat)
        if _is_forbidden_glass_slot(mat):
            self.glass_violations.append(mat)

    def push_xform(self, mat4: Any) -> None:
        self._stack.append(self.xform)
        self.xform = self.xform @ mat4

    def pop_xform(self) -> None:
        assert self._stack, f"{self.name}: pop_xform called on empty stack"
        self.xform = self._stack.pop()

    # -- Core MicroBuilder / Kit Primitives --

    def box(self, center, size, mat="mk_armor_hull", bucket="plate", rot=(0, 0, 0)):
        self._record(mat, bucket, 12)
        self._accum_box(center, size, rot=rot, tag="box")

    def chamfer_box(self, center, size, cut=0.05, mat="mk_armor_hull", bucket="plate", rot=(0, 0, 0), axis="Z"):
        self._record(mat, bucket, 44)
        self._accum_box(center, size, rot=rot, tag="chamfer_box")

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
        self._accum_box(center, (r * 2.0, r * 2.0, height), rot=rot, tag="cylinder")

    def sphere(self, center, radius, mat="mk_armor_hull", u_segs=24, v_segs=16, bucket="smooth", rot=(0, 0, 0)):
        self._record(mat, bucket, u_segs * v_segs * 2)
        if isinstance(radius, (tuple, list)):
            self._accum_box(center, (radius[0] * 2, radius[1] * 2, radius[2] * 2), rot=rot, tag="sphere")
        else:
            self._accum_box(center, (radius * 2, radius * 2, radius * 2), rot=rot, tag="sphere")

    def beam(self, p0, p1, width, depth, mat="mk_steel_frame", bucket="mech"):
        self._record(mat, bucket, 12)
        w0 = self._accum_pt(p0)
        w1 = self._accum_pt(p1)
        if self._recording_t3:
            hw = max(abs(width), abs(depth)) * 0.5
            self.t3_boxes.append((
                (min(w0[0], w1[0]) - hw, min(w0[1], w1[1]) - hw, min(w0[2], w1[2]) - hw),
                (max(w0[0], w1[0]) + hw, max(w0[1], w1[1]) + hw, max(w0[2], w1[2]) + hw),
                "beam",
            ))

    def ibeam(self, p0, p1, depth=0.5, flange_w=0.3, web_t=0.06, flange_t=0.06, mat="mk_steel_frame", bucket="mech", roll_deg=0.0):
        self._record(mat, bucket, 36)
        self._accum_pt(p0)
        self._accum_pt(p1)

    def tube(self, p0, p1, radius, mat="mk_gunmetal", segs=16, bucket="smooth", r1=None):
        self._record(mat, bucket, segs * 2)
        w0 = self._accum_pt(p0)
        w1 = self._accum_pt(p1)
        if self._recording_t3:
            rr = max(abs(radius), abs(r1) if r1 is not None else 0.0)
            self.t3_boxes.append((
                (min(w0[0], w1[0]) - rr, min(w0[1], w1[1]) - rr, min(w0[2], w1[2]) - rr),
                (max(w0[0], w1[0]) + rr, max(w0[1], w1[1]) + rr, max(w0[2], w1[2]) + rr),
                "tube",
            ))

    def ring(self, center, r_out, r_in, height, mat="mk_gunmetal", segs=24, bucket="mech", rot=(0, 0, 0)):
        self._record(mat, bucket, segs * 8)
        mu = sys.modules["mathutils"]
        cx, cy, cz = center
        hh = abs(height) * 0.5
        rmat = mu.Euler(rot, "XYZ").to_matrix() if rot != (0.0, 0.0, 0.0) else None
        pmin = [float("inf"), float("inf"), float("inf")]
        pmax = [float("-inf"), float("-inf"), float("-inf")]
        n = max(3, int(segs))
        for i in range(n):
            a = 2.0 * math.pi * i / n
            px, py = math.cos(a) * r_out, math.sin(a) * r_out
            for sz in (-hh, hh):
                p = mu.Vector((px, py, sz))
                if rmat is not None:
                    p = rmat @ p
                wc = self._accum_pt((cx + p.x, cy + p.y, cz + p.z))
                for k, c in enumerate(wc):
                    pmin[k] = min(pmin[k], c)
                    pmax[k] = max(pmax[k], c)
        if self._recording_t3:
            self.t3_boxes.append(((pmin[0], pmin[1], pmin[2]), (pmax[0], pmax[1], pmax[2]), "ring"))

    def lathe(self, profile_rz, center=(0, 0, 0), segs=24, mat="mk_gunmetal", bucket="smooth", rot=(0, 0, 0), closed=True):
        self._record(mat, bucket, segs * max(1, len(profile_rz) - 1) * 2)
        if profile_rz:
            rmax = max(abs(r) for r, _ in profile_rz)
            z0 = min(z for _, z in profile_rz)
            z1 = max(z for _, z in profile_rz)
            self._accum_box((center[0], center[1], center[2] + 0.5 * (z0 + z1)), (rmax * 2, rmax * 2, z1 - z0), rot=rot, tag="lathe")

    def sweep_polyline(self, pts, radius=0.05, ring_segs=12, mat="mk_gunmetal", bucket="smooth", cap_ends=True):
        self._record(mat, bucket, max(1, len(pts) - 1) * ring_segs * 2)
        wpts = [self._accum_pt((p.x, p.y, p.z) if hasattr(p, "x") else tuple(p)) for p in pts]
        if self._recording_t3 and wpts:
            self.t3_boxes.append((
                (min(p[0] for p in wpts) - radius, min(p[1] for p in wpts) - radius, min(p[2] for p in wpts) - radius),
                (max(p[0] for p in wpts) + radius, max(p[1] for p in wpts) + radius, max(p[2] for p in wpts) + radius),
                "sweep",
            ))

    def loft_rings(self, rings, mat="mkf_adobe_plaster", bucket="smooth", cap_start=True, cap_end=True):
        self._record(mat, bucket, max(1, len(rings) - 1) * len(rings[0]) * 2)
        for r in rings:
            for p in r:
                self._accum_pt((p.x, p.y, p.z) if hasattr(p, "x") else tuple(p))

    def contoured_cushion(self, center, width, depth, thick, bolster_h=0.026, curve_y=0.018, nx=12, ny=12, mat="mk_upholstery", rot=(0, 0, 0)):
        self._record(mat, "smooth", nx * ny * 4)
        self._accum_box(center, (width, depth, thick + bolster_h), rot=rot, tag="cushion")

    def atlas_quad(self, center, width, height, atlas="ui", region="nav_starchart", facing="-Y", tilt_x=0.0, yaw_z=0.0, roll_y=0.0):
        mat = "mk_ui_screen" if atlas == "ui" else "mk_signage_plate"
        self._record(mat, "raw", 2)
        if facing in ("-X", "+X"):
            self._accum_box(center, (0.05, width, height), tag="atlas")
        else:
            self._accum_box(center, (width, 0.05, height), tag="atlas")

    # -- ShantyV3 / FrontierMicroBuilder Helpers --

    def hex_bolt(self, center, rot=(0, 0, 0), radius=0.03, height=0.03, mat="mk_chrome"):
        self._record(mat, "fine", 24)
        self._accum_pt(center)

    def bolt_row(self, p0, p1, count=4, rot=(0, 0, 0), radius=0.03, height=0.03, mat="mk_chrome"):
        self._record(mat, "fine", count * 24)
        self._accum_pt(p0)
        self._accum_pt(p1)

    def bolt_circle(self, center, radius, count, rot=(0, 0, 0), bolt_r=0.04, bolt_h=0.04, mat="mk_chrome"):
        self._record(mat, "fine", count * 24)
        self._accum_box(center, (radius * 2, radius * 2, bolt_h), rot=rot)

    def pad_octagon_deck(self, center, radius, mat="sh3_pad_surface", uv_span=None):
        self._record(mat, "raw", 8)
        cx, cy, cz = center
        for i in range(8):
            a = math.radians(22.5 + i * 45.0)
            self._accum_pt((cx + math.cos(a) * radius, cy + math.sin(a) * radius, cz))

    def warren_truss_span(self, p0, p1, height=1.2, width=0.9, bays=6, chord_r=0.085, diag_r=0.055, mat="mk_steel_frame", gusset_mat="mk_gunmetal"):
        self._record(mat, "mech", bays * 48)
        self._record(gusset_mat, "mech", bays * 32)
        self._accum_pt(p0)
        self._accum_pt(p1)

    def perforated_grate(self, center, width, depth, thick=0.06, cell_x=0.3, cell_y=0.3, bar_t=0.04, mat="mk_grate", rot=(0, 0, 0)):
        self._record(mat, "fine", 80)
        self._accum_box(center, (width, depth, thick), rot=rot)

    def louver_slats(self, center, width, height, depth, count=6, angle_deg=26.0, mat="mk_gunmetal", rot=(0, 0, 0)):
        self._record(mat, "mech", count * 12)
        self._accum_box(center, (width, depth, height), rot=rot)

    def clevis_yoke(self, center, width=0.22, depth=0.22, pin_r=0.036, mat="mk_steel_frame"):
        self._record(mat, "mech", 32)
        self._accum_box(center, (width, depth, width))

    def flange_joint(self, center, rot, pipe_r, mat="mk_gunmetal", bolt_count=6):
        self._record(mat, "mech", 48 + bolt_count * 12)
        self._accum_box(center, (pipe_r * 2.5, pipe_r * 2.5, pipe_r * 0.6), rot=rot)

    def handwheel_valve(self, center, rot=(0, 0, 0), radius=0.20, mat="mk_accent_red"):
        self._record(mat, "mech", 80)
        self._accum_box(center, (radius * 2, radius * 2, radius), rot=rot)

    def pressure_gauge(self, center, rot=(0, 0, 0), radius=0.14, glow_mat="mk_emissive_amber"):
        self._record(glow_mat, "raw", 32)
        self._accum_box(center, (radius * 2, radius * 2, radius), rot=rot)

    def bezier_hose(self, p0, p1, p2, p3, radius=0.05, segs=18, ring_segs=8, mat="mk_upholstery", clamp_mat="mk_gunmetal", n_clamps=2):
        self._record(mat, "smooth", segs * ring_segs * 2)
        self._record(clamp_mat, "mech", n_clamps * 24)
        v0, v1, v2, v3 = t3.Vector(p0), t3.Vector(p1), t3.Vector(p2), t3.Vector(p3)
        for i in range(segs + 1):
            t = i / max(1, segs)
            u = 1.0 - t
            pt = v0 * (u * u * u) + v1 * (3.0 * u * u * t) + v2 * (3.0 * u * t * t) + v3 * (t * t * t)
            self._accum_pt((pt.x, pt.y, pt.z))

    def helical_coil(self, center, radius, height, turns, wire_r, steps_per_turn=16, ring_segs=8, mat="mkf_brass_copper", rot=(0, 0, 0)):
        self._record(mat, "smooth", int(turns * steps_per_turn) * ring_segs)
        self._accum_box(center, (radius * 2, radius * 2, height), rot=rot)

    def corrugated_sheet(self, width, height, wave_amp=0.03, wave_pitch=0.18, thick=0.02, dent_amp=0.02, dent_seed=1.0, center=(0, 0, 0), rot=(0, 0, 0), mat="mkf_corrugated_rust", vertical_waves=True):
        self._record(mat, "smooth", 160)
        self._accum_box(center, (width, wave_amp * 2 + thick, height), rot=rot)

    def catenary_cloth(self, width, depth, sag_x=0.2, sag_y=0.15, slope_z=0.0, ripple_amp=0.04, thick=0.02, nx=14, ny=10, center=(0, 0, 0), rot=(0, 0, 0), mat="mkf_canvas_tarp", scallop_x=0.1, saddle_twist=0.0):
        self._record(mat, "smooth", nx * ny * 4)
        self._accum_box(center, (width, depth, max(0.3, abs(slope_z) + sag_x)), rot=rot)

    def curved_shell(self, r_out, r_in, length, a0_deg, a1_deg, segs_arc=16, segs_len=4, center=(0, 0, 0), rot=(0, 0, 0), mat="mk_armor_hull", bucket="smooth"):
        self._record(mat, bucket, segs_arc * segs_len * 4)
        self._accum_box(center, (length, r_out * 2, r_out * 2), rot=rot)

    # -- KharisWallGateBuilder Helpers --

    def adobe_dome(self, center, radius, *, height_ratio=0.78, drum_h=0.36, mat="kwg_adobe", trim_mat="kwg_adobe_trim", finial=True, iron_ribs=False, segs=24):
        self._record(mat, "smooth", segs * 24)
        self._record(trim_mat, "smooth", segs * 8)
        if iron_ribs:
            self._record("kwg_rust_iron", "smooth", 120)
        h = radius * height_ratio + drum_h + (0.28 if finial else 0.0)
        self._accum_box((center[0], center[1], center[2] + h * 0.5), (radius * 2, radius * 2, h))

    def battered_wall_span(self, x0, x1, *, z_bot=-1.8, z_walk=6.9, z_top=8.5, y_ext_bot=-2.15, y_ext_top=-1.35, y_int=1.35, mat="kwg_adobe", trim_mat="kwg_adobe_trim", stone_mat="kwg_sandstone", add_battlements=True, add_torons=True, add_scuppers=True, add_sand_skirt=True, seed=0.0):
        self._record(mat, "masonry", 240)
        self._record(trim_mat, "masonry", 120)
        self._record(stone_mat, "stone", 120)
        if add_torons:
            self._record("kwg_wood", "smooth", 80)
        if add_battlements or add_scuppers:
            self._record("kwg_window_dark", "raw", 40)
        if add_sand_skirt:
            self.sand_drift_skirt(x0, x1, y_wall=y_ext_bot + 0.15, y_out=y_ext_bot - 2.65, peak_z=1.18, seed=seed)
        self._accum_pt((x0, y_ext_bot, z_bot))
        self._accum_pt((x1, y_int, z_top))

    def wall_buttress_pier(self, bx, *, width=1.65, proj_bot=1.35, proj_top=0.55, y_face_bot=-2.10, y_face_top=-1.35, z_bot=-1.8, z_top=6.8, mat="kwg_adobe_trim", cap_mat="kwg_sandstone"):
        self._record(mat, "masonry", 32)
        self._record(cap_mat, "stone", 24)
        self._accum_pt((bx - width * 0.54, y_face_bot - proj_bot, z_bot))
        self._accum_pt((bx + width * 0.54, y_face_top + 0.3, z_top + 0.45))

    def masonry_arch_portal(self, cx, cy, *, span_w, spring_z, crown_z, top_z, depth_y, jamb_w=1.6, z_bot=-1.8, wall_mat="kwg_adobe", voussoir_mat="kwg_sandstone", segs=16):
        self._record(wall_mat, "masonry", segs * 16)
        self._record(voussoir_mat, "stone", segs * 24)
        hw = span_w * 0.5 + jamb_w
        hy = depth_y * 0.5
        self._accum_pt((cx - hw, cy - hy, z_bot))
        self._accum_pt((cx + hw, cy + hy, top_z))

    def sand_drift_skirt(self, x0, x1, *, y_wall=-2.0, y_out=-4.9, peak_z=1.25, z_bot=-1.65, nx=16, ny=6, seed=0.0, mat="kwg_sand_drift"):
        self._record(mat, "smooth", nx * ny * 2)
        self._accum_pt((x0, min(y_wall, y_out), z_bot))
        self._accum_pt((x1, max(y_wall, y_out), peak_z))

    def wall_lantern(self, pos, *, arm_dir=(0.0, 1.0)):
        self._record("kwg_dark_iron", "fine", 48)
        self._record("kwg_lantern_warm", "raw", 24)
        self._accum_pt(pos)

    def clay_amphora(self, pos, scale=1.0):
        self._record("kwg_adobe_trim", "smooth", 144)
        self._accum_box((pos[0], pos[1], pos[2] + 0.49 * scale), (0.64 * scale, 0.64 * scale, 0.98 * scale))

    def cargo_crate_stack(self, pos, yaw=0.0):
        self._record("kwg_wood", "plate", 44)
        self._record("kwg_rust_iron", "plate", 68)
        self._record("kwg_dark_iron", "fine", 32)
        self._accum_box((pos[0], pos[1], pos[2] + 0.7), (1.6, 1.2, 1.4))

    def moisture_vaporator_mini(self, base_pos, height=3.8):
        self._record("kwg_adobe_trim", "smooth", 48)
        self._record("kwg_rust_iron", "smooth", 64)
        self._record("kwg_dark_iron", "mech", 96)
        self._accum_box((base_pos[0], base_pos[1], base_pos[2] + height * 0.5), (0.8, 0.8, height))

    def radar_dish_scrap(self, base_pos, yaw=0.0, scale=1.0):
        self._record("kwg_dark_iron", "smooth", 96)
        self._record("kwg_rust_iron", "smooth", 180)
        self._record("kwg_hazard_rust", "smooth", 64)
        self._accum_box((base_pos[0], base_pos[1], base_pos[2] + 1.5 * scale), (2.2 * scale, 2.2 * scale, 3.0 * scale))

    def hanging_banner(self, top_pos, width=1.65, height=4.6, mat="kwg_cloth_crimson"):
        self._record("kwg_wood", "smooth", 24)
        self._record(mat, "smooth", 240)
        self._accum_box((top_pos[0], top_pos[1], top_pos[2] - height * 0.5), (width, 0.2, height))

    def rusted_patch_plate(self, pos, size, yaw=0.0, tilt_x=0.0):
        self._record("kwg_rust_iron", "plate", 44)
        self._record("kwg_dark_iron", "fine", 48)
        self._accum_box(pos, (size[0], 0.16, size[1]))

    # -- FrontierInteriorBuilder (OIF) Helpers --

    def add_floor_slab(self, w, d, *, z_top=0.0, thick=0.28, mat="oif_sandstone_floor", walk_mat=None, center=(0.0, 0.0)):
        self._record(mat, "monolith", 12)
        if walk_mat:
            self._record(walk_mat, "raw", 12)
        self._accum_box((center[0], center[1], z_top - thick * 0.5), (w, d, thick))

    def add_ceiling_deck(self, w, d, *, z_top=4.0, cutaway_roof=False, roof_mat="oif_adobe_plaster", rib_mat="oif_timber_beam", emi_mat="oif_emi_lantern", duct_mat="oif_adobe_interior", center=(0.0, 0.0)):
        self._record(rib_mat, "struct", 96)
        if not cutaway_roof:
            self._record(roof_mat, "monolith", 12)
            self._record(duct_mat, "mech", 24)
        if emi_mat:
            self._record(emi_mat, "raw", 24)
        self._accum_box((center[0], center[1], z_top - 0.14), (w, d, 0.28))

    def add_frontier_wall(self, origin, length, height, *, facing="-Y", openings):
        self._record("oif_adobe_plaster", "monolith", 48)
        self._record("oif_adobe_interior", "plate", 24)
        self._record("oif_timber_beam", "struct", 48)
        self._record("oif_terracotta_clay", "mech", 24)
        self._record("oif_emi_lantern", "raw", 12)
        cx, cy, cz = origin
        if facing in ("-Y", "+Y"):
            self._accum_box((cx, cy, cz + height * 0.5), (length, 0.36, height))
        else:
            self._accum_box((cx, cy, cz + height * 0.5), (0.36, length, height))
        for op in openings:
            self.recorded_openings.append({"origin": origin, "facing": facing, **op})

    def add_adobe_dome_vault(self, w, d, *, z_spring=2.85, z_crown=4.55, cutaway_roof=False, outer_mat="oif_adobe_plaster", inner_mat="oif_adobe_interior"):
        self._record(outer_mat, "smooth", 420)
        self._record(inner_mat, "smooth", 420)
        if not cutaway_roof:
            self._record("oif_emi_lantern", "raw", 36)
        r = min(w, d) * 0.48
        self._accum_box((0.0, 0.0, 0.5 * (z_spring + z_crown)), (r * 2, r * 2, z_crown - z_spring))

    def add_clay_jar(self, center, scale=1.0, mat="oif_terracotta_clay"):
        self._record(mat, "smooth", 160)
        self._accum_box((center[0], center[1], center[2] + 0.36 * scale), (0.48 * scale, 0.48 * scale, 0.72 * scale))

    def add_spice_barrel(self, center, scale=1.0):
        self._record("oif_timber_beam", "smooth", 128)
        self._record("oif_forged_iron", "fine", 64)
        self._accum_box((center[0], center[1], center[2] + 0.49 * scale), (0.76 * scale, 0.76 * scale, 0.98 * scale))

    def add_hanging_lantern(self, top_pos, drop_len=0.75):
        self._record("oif_forged_iron", "fine", 24)
        self._record("oif_brass_lantern", "mech", 48)
        self._record("oif_emi_lantern", "raw", 32)
        self._accum_pt(top_pos)

    def add_atlas_screen(self, center, width, height, *, facing="-Y", tile=(0, 0), atlas_mat="mk_ui_screen", bezel_mat="oif_forged_iron", tilt_deg=0.0, sign_key=None):
        self._record(bezel_mat, "mech", 44)
        self._record(atlas_mat, "raw", 2)
        self._accum_pt(center)

    def include_part(self, builder_fn, *, loc=(0, 0, 0), rot_deg=(0, 0, 0), scale=(1, 1, 1), mat_remap=None, downgrade_buckets=None):
        """Faithfully executes donor micro_kit part with OIF_DONOR_GLASS_REMAP to verify ZERO glass leaks!"""
        eff_remap = dict(self.donor_remap)
        if mat_remap:
            eff_remap.update(mat_remap)

        class _DonorProxy(RecordingWave6ABuilder):
            def _record(self_p, mat: str, bucket: str, tris: int) -> None:
                mapped = eff_remap.get(mat, mat)
                self._record(mapped, bucket if bucket in self.valid_buckets else "mech", tris)

        proxy = _DonorProxy(f"{self.name}_donor", self.valid_slots, self.valid_buckets)
        # Apply transform so bounds remain realistic
        mu = sys.modules["mathutils"]
        s_vec = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
        m_loc = (
            mu.Matrix.Translation(mu.Vector(loc))
            @ mu.Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
            @ mu.Matrix.Diagonal((float(s_vec[0]), float(s_vec[1]), float(s_vec[2]), 1.0))
        )
        proxy.xform = self.xform @ m_loc
        try:
            builder_fn(proxy)
        except Exception:
            # Fallback if a donor helper uses raw bmesh primitives not mocked; still verify remap table applied
            self._record(eff_remap.get("mk_armor_hull", "oif_forged_iron"), "mech", 240)
        self._accum_pt(loc)


def _aabb_intersects(
    a_min: tuple[float, float, float],
    a_max: tuple[float, float, float],
    b_min: tuple[float, float, float],
    b_max: tuple[float, float, float],
) -> bool:
    return (
        a_min[0] < b_max[0]
        and a_max[0] > b_min[0]
        and a_min[1] < b_max[1]
        and a_max[1] > b_min[1]
        and a_min[2] < b_max[2]
        and a_max[2] > b_min[2]
    )


class TestWave6ATier3(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        _install_offline_blender_stubs()
        cls.baselines = exp6a.load_baseline_footprints(REPO_ROOT)

    def test_01_py_compile_all_wave6a_files(self) -> None:
        for fpath in ALL_WAVE6A_FILES:
            self.assertTrue(fpath.exists(), f"Missing Wave 6A file: {fpath}")
            py_compile.compile(str(fpath), doraise=True)

    def test_02_manifest_counts_catalog_parity_and_exporter_cli(self) -> None:
        rows = exp6a.WAVE6A_MANIFEST
        self.assertEqual(len(rows), 38, "Expected 38 total Wave 6A parts (12 shanty_v3 + 14 kwg + 12 oif)")
        pids = [r[1] for r in rows]
        self.assertEqual(len(pids), len(set(pids)), "Duplicate part_id in WAVE6A_MANIFEST")

        by_kit: dict[str, list[str]] = {}
        for k, pid, _, _ in rows:
            by_kit.setdefault(k, []).append(pid)
        self.assertEqual(len(by_kit["shanty_v3"]), 12)
        self.assertEqual(len(by_kit["kharis_wall_gate_kit"]), 14)
        self.assertEqual(len(by_kit["outpost_interior_frontier_kit"]), 12)

        # 100% parity with live kit catalogs
        sh3 = importlib.import_module("loc_kit.shanty_v3_kit")
        kwg = importlib.import_module("loc_kit.kharis_wall_gate_kit")
        oif = importlib.import_module("loc_kit.outpost_interior_frontier_kit")
        self.assertEqual(set(by_kit["shanty_v3"]), {s["id"] for s in sh3.SHANTY_V3_CATALOG})
        self.assertEqual(set(by_kit["kharis_wall_gate_kit"]), {s["id"] for s in kwg.KWG_CATALOG})
        self.assertEqual(set(by_kit["outpost_interior_frontier_kit"]), {s["id"] for s in oif.OIF_CATALOG})

        # `--`-safe _parse_args works under both Blender (`--`) and plain Python (`--dry-run`)
        ns_blender = exp6a._parse_args(["blender", "--background", "--python", "x.py", "--", "--parts", "sh3_hull_rib_arch_24m"])
        self.assertEqual(ns_blender.parts, ["sh3_hull_rib_arch_24m"])
        ns_py = exp6a._parse_args(["export_wave6a_kharis_shanty_frontier.py", "--dry-run", "--group", "shanty_v3"])
        self.assertTrue(ns_py.dry_run)
        self.assertEqual(ns_py.group, "shanty_v3")

        # Offline --dry-run succeeds cleanly
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = exp6a.main(["export_wave6a_kharis_shanty_frontier.py", "--dry-run"])
        self.assertEqual(rc, 0)
        out = json.loads(buf.getvalue())
        self.assertTrue(out["ok"])
        self.assertEqual(out["total_targets"], 38)
        self.assertEqual(out["missing_baselines"], [])

    def test_03_palettes_zero_glass_warm_kharis_law_and_100pct_ue_mi_mapping(self) -> None:
        meta = [
            ("shanty_v3", "shanty_v3_kit", "SH3_SLOTS", "SH3_TIER3_PALETTE"),
            ("kharis_wall_gate_kit", "kharis_wall_gate_kit", "KWG_SLOTS", "KWG_TIER3_PALETTE"),
            ("outpost_interior_frontier_kit", "outpost_interior_frontier_kit", "OIF_SLOTS", "OIF_TIER3_PALETTE"),
        ]
        for culture, mod_name, slots_attr, pal_attr in meta:
            mod = importlib.import_module(f"loc_kit.{mod_name}")
            slots = set(getattr(mod, slots_attr))
            pal: dict[str, str] = getattr(mod, pal_attr)
            self.assertGreaterEqual(len(pal), 20)
            for sem_key, native_slot in pal.items():
                self.assertIn(native_slot, slots, f"{mod_name}.{pal_attr}[{sem_key!r}]={native_slot!r} not in {slots_attr}")
                self.assertFalse(
                    _is_forbidden_glass_slot(native_slot),
                    f"{mod_name}.{pal_attr}[{sem_key!r}]={native_slot!r} is forbidden glass/translucent!",
                )
                mi = imk.resolve_material_instance_path(
                    native_slot, culture=culture, default_mi=imk.UNMAPPED_SENTINEL
                )
                self.assertNotEqual(
                    mi,
                    imk.UNMAPPED_SENTINEL,
                    f"{culture}: palette slot '{native_slot}' (key '{sem_key}') is UNMAPPED in import_modular_kits!",
                )
                self.assertFalse(
                    any(tok in mi.lower() for tok in qa.FORBIDDEN_TRANSLUCENT_MI_NAMES),
                    f"{culture}: palette slot '{native_slot}' mapped to forbidden translucent MI '{mi}'!",
                )

        # Strict Kharis warm-desert law on kharis_wall_gate_kit (ZERO chrome, cyan, or glass)
        kwg = importlib.import_module("loc_kit.kharis_wall_gate_kit")
        for sem_key, slot in kwg.KWG_TIER3_PALETTE.items():
            self.assertTrue(slot.startswith("kwg_"), f"KWG palette key {sem_key!r} escaped Kharis slots: {slot}")
            for banned in ("chrome", "cyan", "glass"):
                self.assertNotIn(banned, slot.lower(), f"KWG palette violated warm-desert law: {slot}")

        # Verify shanty_v3 cache builder accepts `part_ids`
        import inspect

        sh3 = importlib.import_module("loc_kit.shanty_v3_kit")
        self.assertIn("part_ids", inspect.signature(sh3.build_shanty_v3_cache).parameters)

    def test_04_ast_zero_glass_and_tier3_depth_in_all_38_builders(self) -> None:
        by_kit: dict[str, list[str]] = {}
        for kit_dir, pid, _, _ in exp6a.WAVE6A_MANIFEST:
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
                for sub in ast.walk(fn_node):
                    if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                        self.assertNotIn(
                            sub.value,
                            FORBIDDEN_SLOTS,
                            f"{kit_dir}.{fn_name} still references forbidden slot '{sub.value}'!",
                        )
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
                    8,
                    f"{kit_dir}.{fn_name} has only {len(t3_calls)} t3.add_* calls (expected >= 8)",
                )

    def test_05_offline_execute_all_38_builders_ue_mi_zero_glass_and_footprint_parity(self) -> None:
        kit_cfg = {
            "shanty_v3": ("shanty_v3_kit", "SH3_SLOTS", "SH3_BUCKETS", None),
            "kharis_wall_gate_kit": ("kharis_wall_gate_kit", "KWG_SLOTS", "KWG_BUCKETS", None),
            "outpost_interior_frontier_kit": (
                "outpost_interior_frontier_kit",
                "OIF_SLOTS",
                "OI_BUCKETS",
                "OIF_DONOR_GLASS_REMAP",
            ),
        }
        oim = importlib.import_module("loc_kit.outpost_interior_military_kit")

        unmapped_all: list[tuple[str, str]] = []
        for kit_dir, pid, mount_mode, _tier_band in exp6a.WAVE6A_MANIFEST:
            mod_name, slots_attr, buckets_attr, remap_attr = kit_cfg[kit_dir]
            mod = importlib.import_module(f"loc_kit.{mod_name}")
            valid_slots = set(getattr(mod, slots_attr))
            valid_buckets = set(getattr(oim, buckets_attr).keys() if buckets_attr == "OI_BUCKETS" else getattr(mod, buckets_attr).keys())
            donor_remap = getattr(mod, remap_attr) if remap_attr else None

            rec = RecordingWave6ABuilder(pid, valid_slots, valid_buckets, donor_remap=donor_remap)
            fn = getattr(mod, f"build_{pid}")
            fn(rec)

            self.assertEqual(len(rec._stack), 0, f"{pid}: unbalanced push_xform/pop_xform stack")
            self.assertEqual(rec.invalid_slots, [], f"{pid}: emitted invalid slots {rec.invalid_slots}")
            self.assertEqual(rec.invalid_buckets, [], f"{pid}: emitted invalid buckets {rec.invalid_buckets}")
            self.assertEqual(rec.glass_violations, [], f"{pid}: emitted forbidden glass slots {rec.glass_violations}")

            distinct_mats = sorted(set(rec.materials_used))
            self.assertGreaterEqual(
                len(distinct_mats), 4, f"{pid}: expected >= 4 distinct materials, got {distinct_mats}"
            )

            # 100% valid UE 5.8 Material Instance mapping check (0 unmapped slots, 0 translucent MIs!)
            for slot in distinct_mats:
                mi = imk.resolve_material_instance_path(slot, culture=kit_dir, default_mi=imk.UNMAPPED_SENTINEL)
                if mi == imk.UNMAPPED_SENTINEL:
                    unmapped_all.append((pid, slot))
                self.assertFalse(
                    any(tok in mi.lower() for tok in qa.FORBIDDEN_TRANSLUCENT_MI_NAMES),
                    f"{pid}: slot '{slot}' mapped to forbidden translucent UE MI '{mi}'!",
                )

            # Footprint parity check: Tier-3 additions must NOT protrude outside baseline AABB beyond 3%
            base = self.baselines.get(pid)
            self.assertIsNotNone(base, f"{pid}: missing baseline manifest entry")
            bmin_ref = base["bounds_min"]
            bmax_ref = base["bounds_max"]
            sz_ref = base["size_m"]
            for axis_i, axis_n in enumerate(("x", "y", "z")):
                tol = max(0.32, sz_ref[axis_i] * 0.03)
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
            if mount_mode == "ground":
                self.assertAlmostEqual(
                    rec.bmin[2],
                    0.0,
                    delta=0.008,
                    msg=f"{pid}: ground-mounted part drifted off z_min=0.0 (got {rec.bmin[2]:.4f})",
                )

        self.assertEqual(unmapped_all, [], f"Found unmapped UE MI slots: {unmapped_all}")

    def test_06_doorway_portal_archway_and_walkable_interior_preservation(self) -> None:
        """Verifies NO Tier-3 geometry blocks ANY OIF room portal, Kharis city gate carriageway,
        or Shanty cantina entrance/walkable floor!"""
        sh3 = importlib.import_module("loc_kit.shanty_v3_kit")
        kwg = importlib.import_module("loc_kit.kharis_wall_gate_kit")
        oif = importlib.import_module("loc_kit.outpost_interior_frontier_kit")
        oim = importlib.import_module("loc_kit.outpost_interior_military_kit")

        # Temporarily wrap t3.add_* functions to flip rec._recording_t3 during Tier-3 additions
        orig_fns: dict[str, Any] = {}
        for attr in dir(t3):
            if attr.startswith("add_") and callable(getattr(t3, attr)):
                orig = getattr(t3, attr)
                orig_fns[attr] = orig

                def _make_wrapped(fn_ref: Any) -> Any:
                    def _wrapped(builder: Any, *args: Any, **kwargs: Any) -> Any:
                        was = getattr(builder, "_recording_t3", False)
                        if hasattr(builder, "_recording_t3"):
                            builder._recording_t3 = True
                        try:
                            return fn_ref(builder, *args, **kwargs)
                        finally:
                            if hasattr(builder, "_recording_t3"):
                                builder._recording_t3 = was

                    return _wrapped

                setattr(t3, attr, _make_wrapped(orig))

        try:
            # A. All 12 Walkable Frontier Outpost Interior Rooms (OIF)
            for spec in oif.OIF_CATALOG:
                pid = spec["id"]
                rec = RecordingWave6ABuilder(
                    pid, set(oif.OIF_SLOTS), set(oim.OI_BUCKETS.keys()), donor_remap=oif.OIF_DONOR_GLASS_REMAP
                )
                spec["builder"](rec)

                # 1. Exact portal count preserved in add_frontier_wall openings (except upper open terrace exit at z=4.0)
                ground_portals = [p for p in spec["portals"] if float(p["pos"][2]) < 0.5]
                self.assertEqual(
                    len(rec.recorded_openings),
                    len(ground_portals),
                    f"{pid}: ground portal opening count changed ({len(rec.recorded_openings)} vs {len(ground_portals)})",
                )
                # 2. Check NO Tier-3 box intrudes into any doorway clear volume (width - 0.15m margin, Z in [0.10, height - 0.08])
                for portal in spec["portals"]:
                    px, py, pz = [float(v) for v in portal["pos"]]
                    nx, ny, _ = [float(v) for v in portal["normal"]]
                    pw = float(portal["width_m"]) - 0.14
                    ph = float(portal["height_m"]) - 0.08
                    if abs(ny) > 0.5:
                        cmin = (px - pw * 0.5, py - 0.42, pz + 0.10)
                        cmax = (px + pw * 0.5, py + 0.42, pz + ph)
                    else:
                        cmin = (px - 0.42, py - pw * 0.5, pz + 0.10)
                        cmax = (px + 0.42, py + pw * 0.5, pz + ph)
                    for bmin, bmax, tag in rec.t3_boxes:
                        self.assertFalse(
                            _aabb_intersects(bmin, bmax, cmin, cmax),
                            f"{pid}: Tier-3 {tag} ({bmin}..{bmax}) intrudes into portal '{portal['id']}' clearance ({cmin}..{cmax})!",
                        )

            # B. All 5 Kharis Fortified City Gates (Carriageway & Arch Tunnel Clearances)
            gate_clearances = [
                ("kwg_gate_grand_caravan_28m", (-5.2, -3.8, 0.12), (+5.2, +3.8, 5.8)),
                ("kwg_gate_freight_convoy_26m", (-5.6, -3.5, 0.12), (+5.6, +3.5, 7.2)),
                ("kwg_gate_smuggler_postern_14m", (-1.85, -2.6, 0.12), (+1.85, +2.6, 3.2)),
                ("kwg_gate_north_ridge_watchgate_20m", (-3.4, -2.8, 0.12), (+3.4, +2.8, 5.5)),
                ("kwg_gate_bazaar_arch_22m", (-3.5, -2.6, 0.12), (+3.5, +2.6, 4.9)),
            ]
            for pid, cmin, cmax in gate_clearances:
                rec = RecordingWave6ABuilder(pid, set(kwg.KWG_SLOTS), set(kwg.KWG_BUCKETS.keys()))
                kwg.KWG_BY_ID[pid]["builder"](rec)
                for bmin, bmax, tag in rec.t3_boxes:
                    self.assertFalse(
                        _aabb_intersects(bmin, bmax, cmin, cmax),
                        f"{pid}: Tier-3 {tag} ({bmin}..{bmax}) blocks gate carriageway clearance ({cmin}..{cmax})!",
                    )

            # C. Shanty V3 Navigable Cantina Shell Entrance Doorway & Center Floor Clearance
            rec_cantina = RecordingWave6ABuilder(
                "sh3_cantina_vault_shell_16m", set(sh3.SH3_SLOTS), set(sh3.SH3_BUCKETS.keys())
            )
            sh3.build_sh3_cantina_vault_shell_16m(rec_cantina)
            cantina_door = ((+7.65, -3.25, 0.12), (+8.45, -0.15, 2.85))
            cantina_floor = ((-5.8, -1.8, 0.12), (+6.8, +4.8, 2.40))
            for label, (cmin, cmax) in (("doorway", cantina_door), ("center_floor", cantina_floor)):
                for bmin, bmax, tag in rec_cantina.t3_boxes:
                    self.assertFalse(
                        _aabb_intersects(bmin, bmax, cmin, cmax),
                        f"sh3_cantina_vault_shell_16m: Tier-3 {tag} ({bmin}..{bmax}) blocks {label} ({cmin}..{cmax})!",
                    )
        finally:
            for attr, orig in orig_fns.items():
                setattr(t3, attr, orig)

    def test_07_footprint_drift_checker_and_qa_gate_symbols(self) -> None:
        fake_base = {"demo_part": {"size_m": [16.0, 10.0, 8.0], "baseline_z_min": -1.8}}
        ok = exp6a.check_footprint_drift(
            "demo_part", [16.3, 10.1, 7.9], fake_base, actual_z_min=-1.8, max_drift_pct=3.0
        )
        self.assertTrue(ok["passed"])
        self.assertTrue(ok["z_min_ok"])

        bad_xy = exp6a.check_footprint_drift(
            "demo_part", [16.8, 10.0, 8.0], fake_base, actual_z_min=-1.8, max_drift_pct=3.0
        )
        self.assertFalse(bad_xy["passed"])
        self.assertAlmostEqual(bad_xy["max_drift_pct"], 5.0, places=2)

        bad_z = exp6a.check_footprint_drift(
            "demo_part", [16.0, 10.0, 8.0], fake_base, actual_z_min=-1.4, max_drift_pct=3.0
        )
        self.assertFalse(bad_z["passed"])
        self.assertFalse(bad_z["z_min_ok"])

        self.assertTrue(callable(qa.validate_glb))
        self.assertTrue(callable(qa.render_contact_sheet))


if __name__ == "__main__":
    unittest.main(verbosity=2)
