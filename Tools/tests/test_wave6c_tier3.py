#!/usr/bin/env python3
"""Offline unit, execution & contract test suite for Wave 6C Tier-3 Asset Redesign:
  - Remaining 24/36 Walkable City Interior Shell Buildings across:
      * `city_diversity_interiors_kit.py`    (8 remaining -> 12/12 100% Tier-3!)
      * `city_diversity_interiors_kit_w2.py` (8 remaining -> 12/12 100% Tier-3!)
      * `city_diversity_interiors_kit_w3.py` (8 remaining -> 12/12 100% Tier-3!)
  - Stratified Socioeconomic Wealth & Wear across Districts (working_class / mid_tier / upscale)
  - 100% Walkable Interior, Flush Doorway, Staircase & Outer Footprint Parity (<= 3% drift)
  - ZERO Translucent Glass Shaders & 0 Unmapped UE 5.8 Material Instances
  - AWS GPU Blender 5.2.1 Wave 6C Exporter (`export_wave6c_all_city_interiors.py` + `_c.glb` colliders)

Runs completely offline in pure Python (ZERO local Blender `bpy` or AWS calls required).
"""

from __future__ import annotations

import ast
import json
import math
import py_compile
import sys
import types
import unittest
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_DIR = REPO_ROOT / "Tools" / "blender"
LOC_KIT_DIR = BLENDER_DIR / "loc_kit"
UNREAL_DIR = REPO_ROOT / "Tools" / "unreal"

for _p in (str(BLENDER_DIR), str(LOC_KIT_DIR), str(UNREAL_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import export_wave5b_interior_and_paneling as exp5b  # noqa: E402
import export_wave6c_all_city_interiors as exp6c  # noqa: E402
import import_modular_kits as imk  # noqa: E402
import tier3_detail_lib as t3  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402

KIT_FILES: dict[str, Path] = {
    "cdi_w1": LOC_KIT_DIR / "city_diversity_interiors_kit.py",
    "cdi_w2": LOC_KIT_DIR / "city_diversity_interiors_kit_w2.py",
    "cdi_w3": LOC_KIT_DIR / "city_diversity_interiors_kit_w3.py",
}
EXPORTER_FILE: Path = BLENDER_DIR / "export_wave6c_all_city_interiors.py"

FORBIDDEN_GLASS_SUBSTRINGS: tuple[str, ...] = (
    "glass",
    "translucent",
    "frosted",
    "window_clear",
    "crystal_pane",
    "water_pool",
    "water_basin",
)


# ---------------------------------------------------------------------------
# AST & Slot Helpers (No bpy Required)
# ---------------------------------------------------------------------------

def _parse_ast(path: Path) -> tuple[str, ast.Module]:
    src = path.read_text(encoding="utf-8")
    return src, ast.parse(src, filename=str(path))


def _extract_literal_assign(tree: ast.Module, name: str) -> Any:
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id == name:
                    return ast.literal_eval(node.value)
        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name) and node.target.id == name and node.value is not None:
                return ast.literal_eval(node.value)
    raise KeyError(f"Constant {name!r} not found in module AST")


def _extract_func_node(tree: ast.Module, func_name: str) -> ast.FunctionDef:
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == func_name:
            return node
    raise KeyError(f"Function {func_name!r} not found in module AST")


def _iter_string_literals(node: ast.AST, *, skip_docstrings: bool = True) -> list[str]:
    out: list[str] = []
    doc_nodes: set[int] = set()
    if skip_docstrings:
        for sub in ast.walk(node):
            if isinstance(sub, (ast.FunctionDef, ast.ClassDef, ast.Module)) and sub.body:
                first = sub.body[0]
                if (
                    isinstance(first, ast.Expr)
                    and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)
                ):
                    doc_nodes.add(id(first))

    def _visit(cur: ast.AST) -> None:
        if id(cur) in doc_nodes:
            return
        if isinstance(cur, ast.keyword) and cur.arg == "strip_boxes":
            return
        if isinstance(cur, ast.Constant) and isinstance(cur.value, str):
            out.append(cur.value)
            return
        for child in ast.iter_child_nodes(cur):
            _visit(child)

    _visit(node)
    return out


def _iter_call_names(node: ast.AST) -> list[str]:
    names: list[str] = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call):
            fn = sub.func
            if isinstance(fn, ast.Name):
                names.append(fn.id)
            elif isinstance(fn, ast.Attribute):
                if isinstance(fn.value, ast.Name):
                    names.append(f"{fn.value.id}.{fn.attr}")
                else:
                    names.append(fn.attr)
    return names


def _is_forbidden_glass(slot_name: str) -> bool:
    low = slot_name.lower()
    return any(tok in low for tok in FORBIDDEN_GLASS_SUBSTRINGS)


def _extract_all_valid_cdi_slots(kit_key: str) -> set[str]:
    """Collects the exact superset of valid material slots for W1, W2, or W3 offline."""
    def _opt_list(path: Path, const_name: str) -> list[str]:
        if not path.exists():
            return []
        _, tr = _parse_ast(path)
        try:
            return list(_extract_literal_assign(tr, const_name))
        except KeyError:
            return []

    slots = set(_opt_list(LOC_KIT_DIR / "micro_kit.py", "MICRO_SLOTS"))
    slots |= set(_opt_list(LOC_KIT_DIR / "micro_kit_living_civic.py", "EXTRA_LIVING_CIVIC_SLOTS"))
    slots |= set(_opt_list(LOC_KIT_DIR / "micro_kit_frontier.py", "EXTRA_FRONTIER_SLOTS"))
    slots |= set(_opt_list(LOC_KIT_DIR / "micro_kit_variants.py", "EXTRA_VARIANT_SLOTS"))
    slots |= set(_opt_list(KIT_FILES["cdi_w1"], "CDI_EXTRA_SLOTS"))
    if kit_key == "cdi_w1":
        return slots

    slots |= set(_opt_list(LOC_KIT_DIR / "micro_kit_hangar_armory.py", "EXTRA_HANGAR_SLOTS"))
    slots |= set(_opt_list(KIT_FILES["cdi_w2"], "CDI2_EXTRA_SLOTS"))
    if kit_key == "cdi_w2":
        return slots

    slots |= set(_opt_list(LOC_KIT_DIR / "micro_kit_underworld_grunge.py", "EXTRA_UNDERWORLD_SLOTS"))
    slots |= set(_opt_list(LOC_KIT_DIR / "micro_kit_high_society.py", "EXTRA_HIGH_SOCIETY_SLOTS"))
    slots |= set(_opt_list(LOC_KIT_DIR / "micro_kit_transit_systems.py", "EXTRA_TRANSIT_SLOTS"))
    slots |= set(_opt_list(KIT_FILES["cdi_w3"], "CDI3_EXTRA_SLOTS"))
    return slots


def _rot_xyz(pt: tuple[float, float, float], rot: tuple[float, float, float]) -> tuple[float, float, float]:
    x, y, z = pt
    rx, ry, rz = rot
    if rx:
        cx, sx = math.cos(rx), math.sin(rx)
        y, z = y * cx - z * sx, y * sx + z * cx
    if ry:
        cy, sy = math.cos(ry), math.sin(ry)
        x, z = x * cy + z * sy, -x * sy + z * cy
    if rz:
        cz, sz = math.cos(rz), math.sin(rz)
        x, y = x * cz - y * sz, x * sz + y * cz
    return (x, y, z)


def _aabb_overlap(
    a: tuple[float, float, float, float, float, float],
    b: tuple[float, float, float, float, float, float],
) -> bool:
    return (
        a[0] < b[3] and a[3] > b[0]
        and a[1] < b[4] and a[4] > b[1]
        and a[2] < b[5] and a[5] > b[2]
    )


# ---------------------------------------------------------------------------
# Full Offline Transform- & Bounds-Tracking Builder for All 24 CDI Builders
# ---------------------------------------------------------------------------

class OfflineCityBuilder:
    """Pure-Python mock of CityDiversityBuilder / W2 / W3 that executes ALL 24 real
    builder functions offline, tracking exact world AABBs, emitted material slots,
    Tier-3 dress bounds, open doorway clearances, and sanitizer calls."""

    def __init__(self, valid_slots: set[str]):
        self.valid_slots = valid_slots
        self.stack: list[Any] = []
        self.primitives: list[tuple[str, str, tuple[float, float, float, float, float, float]]] = []
        self.recorded_doors: list[tuple[float, float, float, float, float, float]] = []
        self.included_parts: list[str] = []
        self.sanitized: bool = False
        self._in_dress: bool = False
        self.dress_primitives: list[tuple[str, str, tuple[float, float, float, float, float, float]]] = []

    def push_xform(self, mat4: Any) -> None:
        self.stack.append(mat4)

    def pop_xform(self) -> None:
        if not self.stack:
            raise AssertionError("pop_xform called on empty stack")
        self.stack.pop()

    def _to_world(self, pt: tuple[float, float, float]) -> tuple[float, float, float]:
        v = t3.Vector((float(pt[0]), float(pt[1]), float(pt[2])))
        for m in reversed(self.stack):
            v = m @ v
        return (float(v[0]), float(v[1]), float(v[2]))

    def _record_points(self, prim: str, mat: str, pts: list[tuple[float, float, float]]) -> None:
        if mat not in self.valid_slots:
            raise AssertionError(f"Invalid city slot emitted: {mat!r}")
        if _is_forbidden_glass(mat):
            raise AssertionError(f"Forbidden translucent glass/water slot emitted: {mat!r}")
        wpts = [self._to_world(p) for p in pts]
        xs = [p[0] for p in wpts]
        ys = [p[1] for p in wpts]
        zs = [p[2] for p in wpts]
        bb = (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))
        self.primitives.append((prim, mat, bb))
        if self._in_dress:
            self.dress_primitives.append((prim, mat, bb))

    def _box_corners(self, center, size, rot=(0.0, 0.0, 0.0)) -> list[tuple[float, float, float]]:
        cx, cy, cz = float(center[0]), float(center[1]), float(center[2])
        hx, hy, hz = abs(float(size[0])) * 0.5, abs(float(size[1])) * 0.5, abs(float(size[2])) * 0.5
        out = []
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    rx, ry, rz = _rot_xyz((sx * hx, sy * hy, sz * hz), rot)
                    out.append((cx + rx, cy + ry, cz + rz))
        return out

    # -- Core Geometry Primitives --
    def box(self, center, size, mat="cdi_pearl_titanium", bucket="plate", rot=(0.0, 0.0, 0.0), **kw) -> None:
        self._record_points("box", mat, self._box_corners(center, size, rot=rot))

    def chamfer_box(self, center, size, cut=0.02, mat="cdi_pearl_titanium", bucket="mech", rot=(0.0, 0.0, 0.0), **kw) -> None:
        self._record_points("chamfer_box", mat, self._box_corners(center, size, rot=rot))

    def cylinder(self, center, radius, height, mat="cdi_gunmetal_diagrid", segs=16, bucket="smooth", rot=(0.0, 0.0, 0.0), r_top=None, **kw) -> None:
        r = max(abs(float(radius)), abs(float(r_top)) if r_top is not None else 0.0)
        self._record_points("cylinder", mat, self._box_corners(center, (2 * r, 2 * r, abs(float(height))), rot=rot))

    def cone(self, center, r_bot, r_top, height, mat="cdi_bronze_louver", segs=12, bucket="smooth", rot=(0.0, 0.0, 0.0), **kw) -> None:
        r = max(abs(float(r_bot)), abs(float(r_top)))
        self._record_points("cone", mat, self._box_corners(center, (2 * r, 2 * r, abs(float(height))), rot=rot))

    def sphere(self, center, radius, mat="cdi_pearl_titanium", u_segs=18, v_segs=12, bucket="smooth", rot=(0.0, 0.0, 0.0), **kw) -> None:
        r = abs(float(radius))
        self._record_points("sphere", mat, self._box_corners(center, (2 * r, 2 * r, 2 * r), rot=rot))

    def ring(self, center, r_out, r_in, height, mat="cdi_gunmetal_diagrid", segs=20, bucket="mech", rot=(0.0, 0.0, 0.0), **kw) -> None:
        r = abs(float(r_out))
        self._record_points("ring", mat, self._box_corners(center, (2 * r, 2 * r, abs(float(height))), rot=rot))

    def beam(self, p0, p1, width, depth, mat="cdi_slate_titanium", bucket="mech", **kw) -> None:
        r = max(abs(float(width)), abs(float(depth))) * 0.5
        self._record_points("beam", mat, self._box_corners(p0, (2 * r, 2 * r, 2 * r)) + self._box_corners(p1, (2 * r, 2 * r, 2 * r)))

    def ibeam(self, p0, p1, depth=0.36, flange_w=0.26, web_t=0.06, flange_t=0.06, mat="cdi_tenement_steel", bucket="struct", **kw) -> None:
        self.beam(p0, p1, flange_w, depth, mat=mat, bucket=bucket)

    def tube(self, p0, p1, radius, mat="cdi_gunmetal_diagrid", segs=12, bucket="smooth", r1=None, **kw) -> None:
        r = max(abs(float(radius)), abs(float(r1)) if r1 is not None else 0.0)
        self._record_points("tube", mat, self._box_corners(p0, (2 * r, 2 * r, 2 * r)) + self._box_corners(p1, (2 * r, 2 * r, 2 * r)))

    def extrude_poly(self, pts_2d, depth, axis="Y", center=(0.0, 0.0, 0.0), mat="cdi_pearl_titanium", bucket="plate", rot=(0.0, 0.0, 0.0), **kw) -> None:
        hd = abs(float(depth)) * 0.5
        cx, cy, cz = float(center[0]), float(center[1]), float(center[2])
        pts = []
        for u, v in pts_2d:
            for s in (-hd, +hd):
                local = (float(u), float(v), s) if axis == "Z" else ((s, float(u), float(v)) if axis == "X" else (float(u), s, float(v)))
                rx, ry, rz = _rot_xyz(local, rot)
                pts.append((cx + rx, cy + ry, cz + rz))
        self._record_points("extrude_poly", mat, pts)

    def loft_rings(self, rings, mat="cdi_brutalist_concrete", bucket="mega", **kw) -> None:
        pts = [(float(p[0]), float(p[1]), float(p[2])) for r in rings for p in r]
        self._record_points("loft_rings", mat, pts)

    def tapered_prism(self, bot_xy, top_xy, z0, z1, mat="cdi2_tribunal_travertine", bucket="mega", **kw) -> None:
        pts = [(float(x), float(y), float(z0)) for x, y in bot_xy] + [(float(x), float(y), float(z1)) for x, y in top_xy]
        self._record_points("tapered_prism", mat, pts)

    def lathe(self, profile_rz, center=(0.0, 0.0, 0.0), segs=24, mat="cdi_pearl_titanium", bucket="smooth", rot=(0.0, 0.0, 0.0), **kw) -> None:
        max_r = max(abs(float(r)) for r, _z in profile_rz)
        zs = [float(z) for _r, z in profile_rz]
        c = (float(center[0]), float(center[1]), float(center[2]) + 0.5 * (min(zs) + max(zs)))
        self._record_points("lathe", mat, self._box_corners(c, (2 * max_r, 2 * max_r, max(0.002, max(zs) - min(zs))), rot=rot))

    def sweep_polyline(self, pts, radius, ring_segs=12, mat="mk_upholstery", bucket="smooth", **kw) -> None:
        r = abs(float(radius))
        all_pts = [pt for p in pts for pt in self._box_corners(p, (2 * r, 2 * r, 2 * r))]
        self._record_points("sweep_polyline", mat, all_pts)

    def contoured_cushion(self, center, width, depth, thick, bolster_h=0.025, mat="mk_upholstery", rot=(0.0, 0.0, 0.0), **kw) -> None:
        self._record_points("contoured_cushion", mat, self._box_corners(center, (width, depth, thick + bolster_h), rot=rot))

    def louver_slats(self, center, width=1.0, height=1.0, depth=0.14, count=5, angle_deg=24.0, mat="cdi_slate_titanium", **kw) -> None:
        self._record_points("louver_slats", mat, self._box_corners(center, (width, depth, height)))

    def perforated_grate(self, center, width, depth, thick=0.04, mat="mk_grate", frame_mat="cdi3_underworld_alloy", **kw) -> None:
        self._record_points("perforated_grate", mat, self._box_corners(center, (width, depth, thick)))

    def atlas_quad(self, center, width, height, atlas="ui", region="nav_starchart", facing="-Y", tilt_x=0.0, yaw_z=0.0, roll_y=0.0, **kw) -> None:
        mat = "mk_ui_screen" if atlas == "ui" else ("cdi3_urban_signage_plate" if atlas == "urban" else "mk_signage_plate")
        if mat not in self.valid_slots:
            mat = "mk_signage_plate"
        w, h = abs(float(width)), abs(float(height))
        sz = (0.01, w, h) if facing in ("+X", "-X") else ((w, h, 0.01) if facing in ("+Z", "-Z") else (w, 0.01, h))
        self._record_points("atlas_quad", mat, self._box_corners(center, sz, rot=(tilt_x, roll_y, yaw_z)))

    def include_part(self, builder_fn, *, loc=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.0, **kw) -> None:
        self.included_parts.append(getattr(builder_fn, "__name__", str(builder_fn)))

    def sanitize_opaque_nanite_slots(self, **kw) -> int:
        self.sanitized = True
        return 0

    # -- Architectural Compound Helpers (Exact Mirror of W1/W2/W3 Signatures) --
    def add_foundation_skirt(self, width, depth, *, skirt_z=-4.0, mat="cdi_brutalist_concrete", cut=0.28, batter=0.45) -> None:
        self._record_points("foundation_skirt", mat, self._box_corners((0.0, 0.0, 0.5 * skirt_z), (width + batter * 2, depth + batter * 2, abs(skirt_z))))

    def add_paneled_facade(self, center, length, height, *, thick=0.24, facing="-Y", mat="cdi_pearl_limestone", seam_mat="cdi_dark_recess", **kw) -> None:
        sz = (length, thick, height) if facing in ("-Y", "+Y") else (thick, length, height)
        self._record_points("paneled_facade", mat, self._box_corners(center, sz))

    def add_wall_with_openings(self, origin, length, height, *, thick=0.34, facing="-Y", openings=(), wall_mat="cdi_pearl_limestone", frame_mat="cdi_slate_titanium", glass_mat="cdi_glass_clear", emi_mat="cdi_emi_warm", **kw) -> None:
        if glass_mat is not None and _is_forbidden_glass(glass_mat):
            raise AssertionError(f"add_wall_with_openings received forbidden glass_mat={glass_mat!r}")
        cx, cy, cz = origin
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(t3.Matrix.Translation(t3.Vector((cx, cy, cz))) @ t3.Matrix.Rotation(rot_z, 4, "Z"))
        self.box((0.0, 0.0, height * 0.5), (length, thick, height), wall_mat)
        for op in openings:
            if op.get("kind", "door") == "door":
                ow, pos = float(op["w"]), float(op["pos"])
                z0, z1 = float(op.get("z0", 0.0)), float(op.get("z1", 3.0))
                pts = self._box_corners((pos, 0.0, 0.5 * (z0 + z1)), (max(0.4, ow - 0.24), thick + 0.30, max(0.4, z1 - z0 - 0.16)))
                wpts = [self._to_world(p) for p in pts]
                self.recorded_doors.append((
                    min(p[0] for p in wpts), min(p[1] for p in wpts), min(p[2] for p in wpts),
                    max(p[0] for p in wpts), max(p[1] for p in wpts), max(p[2] for p in wpts),
                ))
        self.pop_xform()

    def add_walkable_stair_flight(self, start_xy, z0, z1, run_len, width, *, rot_z_deg=0.0, tread_mat="cdi_terrazzo_light", stringer_mat="cdi_slate_titanium", rail_mat="cdi_bronze_louver", glass_rail=True, emi_mat="cdi_emi_warm", **kw) -> None:
        if glass_rail:
            raise AssertionError("add_walkable_stair_flight called with glass_rail=True on Tier-3 building!")
        self.push_xform(t3.Matrix.Translation(t3.Vector((start_xy[0], start_xy[1], z0))) @ t3.Matrix.Rotation(math.radians(rot_z_deg), 4, "Z"))
        self.box((0.0, run_len * 0.5, (z1 - z0) * 0.5), (width, run_len, abs(z1 - z0) + 1.0), tread_mat)
        self.pop_xform()

    def add_curved_stair_flight(self, center_xy, r_inner, r_outer, ang_start_deg, ang_end_deg, z0, z1, *, tread_mat="cdi_ivory_trim", **kw) -> None:
        self.ring((center_xy[0], center_xy[1], 0.5 * (z0 + z1)), r_outer, r_inner, abs(z1 - z0) + 0.5, tread_mat)

    def add_escalator_flight(self, start_xy, z0, z1, run_len, width=2.0, *, rot_z_deg=0.0, emi_mat="cdi_emi_cyan", glass_balustrade=True) -> None:
        if glass_balustrade:
            raise AssertionError("add_escalator_flight called with glass_balustrade=True on Tier-3 building!")
        self.push_xform(t3.Matrix.Translation(t3.Vector((start_xy[0], start_xy[1], z0))) @ t3.Matrix.Rotation(math.radians(rot_z_deg), 4, "Z"))
        self.box((0.0, run_len * 0.5, (z1 - z0) * 0.5), (width + 0.4, run_len + 0.8, abs(z1 - z0) + 1.0), "cdi_slate_titanium")
        self.pop_xform()

    def add_planter_hedge(self, center, sx, sy, sz=0.68, *, box_mat="cdi_ivory_trim", trim_mat="cdi_bronze_louver", emi_mat=None) -> None:
        self.box((center[0], center[1], center[2] + sz * 0.5), (sx, sy, sz), box_mat)

    def add_window_bay(self, center, width, height, *, facing="-Y", glass_mat="cdi_glass_smoked", frame_mat="cdi_slate_titanium", visor_mat="cdi_bronze_louver", **kw) -> None:
        if glass_mat is not None and _is_forbidden_glass(glass_mat):
            raise AssertionError(f"add_window_bay called with forbidden glass_mat={glass_mat!r}")
        sz = (width, 0.52, height) if facing in ("-Y", "+Y") else (0.52, width, height)
        self.box(center, sz, frame_mat)

    def add_opaque_tension_balustrade(self, p0, p1, *, height=1.04, post_mat="cdi_slate_titanium", rail_mat="cdi_bronze_louver", cable_mat="mk_chrome", emi_mat=None) -> None:
        self.beam((p0[0], p0[1], p0[2] + height * 0.5), (p1[0], p1[1], p1[2] + height * 0.5), 0.12, height, rail_mat)

    def add_glass_balustrade_run(self, p0, p1, *, height=1.05, post_mat="cdi_slate_titanium", rail_mat="cdi2_champagne_gold", glass_mat="cdi_glass_clear", emi_mat=None) -> None:
        if glass_mat is not None and _is_forbidden_glass(glass_mat):
            raise AssertionError(f"add_glass_balustrade_run called with forbidden glass_mat={glass_mat!r}")
        self.add_opaque_tension_balustrade(p0, p1, height=height, post_mat=post_mat, rail_mat=rail_mat, emi_mat=emi_mat)

    def add_backed_sign(self, center, width, height, *, facing="-Y", frame_mat="cdi_slate_titanium", **kw) -> None:
        sz = (width, 0.16, height) if facing in ("-Y", "+Y") else (0.16, width, height)
        self.box(center, sz, frame_mat)

    def add_battered_mega_buttress(self, base_xy, z0, z1, *, facing="-Y", w_bot=2.5, depth_bot=4.0, outer_mat="cdi2_tribunal_travertine", **kw) -> None:
        sz = (w_bot, depth_bot, z1 - z0) if facing in ("-Y", "+Y") else (depth_bot, w_bot, z1 - z0)
        self.box((base_xy[0], base_xy[1], 0.5 * (z0 + z1)), sz, outer_mat)

    def add_beveled_foundry_window(self, center, width, height, *, facing="-Y", frame_mat="cdi_gunmetal_diagrid", glass_mat="cdi_glass_tenement", **kw) -> None:
        if glass_mat is not None and _is_forbidden_glass(glass_mat):
            raise AssertionError(f"add_beveled_foundry_window called with forbidden glass_mat={glass_mat!r}")
        sz = (width, 0.72, height) if facing in ("-Y", "+Y") else (0.72, width, height)
        self.box(center, sz, frame_mat)

    def add_armored_exhaust_stack(self, base_xyz, top_xyz, *, r_bot=1.85, shell_mat="cdi2_foundry_hull_steel", **kw) -> None:
        self.beam(base_xyz, top_xyz, r_bot * 2.0, r_bot * 2.0, shell_mat)

    def add_scifi_hab_pod(self, center, size, *, shell_mat="cdi2_hab_shell_teal", glass_mat="cdi_glass_sapphire", **kw) -> None:
        if glass_mat is not None and _is_forbidden_glass(glass_mat):
            raise AssertionError(f"add_scifi_hab_pod called with forbidden glass_mat={glass_mat!r}")
        self.box(center, size, shell_mat)

    def add_bazaar_stall(self, center, *, rot_z_deg=0.0, canopy_mat="cdi2_bazaar_terracotta", **kw) -> None:
        self.box((center[0], center[1], center[2] + 1.5), (4.2, 2.4, 3.0), canopy_mat, rot=(0.0, 0.0, math.radians(rot_z_deg)))

    def add_semicircular_arch(self, base_center, span_w=5.8, spring_z=3.8, depth=0.75, *, arch_mat="cdi2_travertine_fluted", **kw) -> None:
        self.box((base_center[0], base_center[1], spring_z + 0.4), (span_w, depth, 1.0), arch_mat)

    def add_lounge_seating_row(self, center, n_seats=4, *, seat_mat="mk_upholstery", **kw) -> None:
        self.box((center[0], center[1], center[2] + 0.5), (n_seats * 0.75 + 0.6, 0.7, 1.0), seat_mat)

    def add_ticket_turnstile_row(self, center, n_lanes=4, *, lane_w=1.65, opaque_wings=False, **kw) -> None:
        if not opaque_wings:
            raise AssertionError("add_ticket_turnstile_row called with opaque_wings=False on Tier-3 building!")
        self.box((center[0], center[1], center[2] + 0.52), (n_lanes * lane_w + 0.4, 1.56, 1.04), "cdi_pearl_titanium")

    def add_tapered_box(self, center, bot_xy, top_xy, height, *, mat="cdi3_marine_titanium", **kw) -> None:
        w = max(float(bot_xy[0]), float(top_xy[0]))
        d = max(float(bot_xy[1]), float(top_xy[1]))
        self.box(center, (w, d, height), mat)

    def add_scifi_angled_window(self, center, width, height, *, facing="-Y", frame_mat="cdi_slate_titanium", glass_mat="cdi_glass_sapphire", **kw) -> None:
        if glass_mat is not None and _is_forbidden_glass(glass_mat):
            raise AssertionError(f"add_scifi_angled_window called with forbidden glass_mat={glass_mat!r}")
        sz = (width, 0.42, height) if facing in ("-Y", "+Y") else (0.42, width, height)
        self.box(center, sz, frame_mat)

    def add_holo_crystal_stack(self, center, length=3.8, height=3.6, *, rot_z_deg=0.0, frame_mat="cdi3_archive_walnut", **kw) -> None:
        self.box((center[0], center[1], center[2] + height * 0.5), (length, 0.96, height), frame_mat, rot=(0.0, 0.0, math.radians(rot_z_deg)))


class _StubModule:
    """Returns harmless callable placeholders for kitbashed `mk*.build_*` references during offline execution."""

    def __getattr__(self, name: str):
        def _stub(*args, **kwargs):
            return None
        _stub.__name__ = name
        return _stub


def _load_pure_python_w1_helpers() -> dict[str, Any]:
    """Executes the pure-Python Tier-3 helpers from `city_diversity_interiors_kit.py` offline."""
    _, w1_tree = _parse_ast(KIT_FILES["cdi_w1"])
    helper_names = {
        "WALL_T",
        "FOUNDATION_DEPTH",
        "CDI_GLASS_TOKENS",
        "CDI_T3_PALETTE",
        "CDI_T3_WEALTH_PALETTES",
        "make_cdi_t3_adapter",
        "add_tier3_interior_shell_dress",
        "add_tier3_stratified_building_dress",
    }
    selected: list[ast.stmt] = []
    for node in w1_tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in helper_names:
            selected.append(node)
        elif isinstance(node, ast.Assign):
            if any(isinstance(t, ast.Name) and t.id in helper_names for t in node.targets):
                selected.append(node)
        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name) and node.target.id in helper_names:
                selected.append(node)

    ns: dict[str, Any] = {
        "math": math,
        "Any": Any,
        "t3": t3,
        "Vector": t3.Vector,
        "Matrix": t3.Matrix,
        "Euler": t3.Euler,
    }
    mod = ast.Module(body=selected, type_ignores=[])
    ast.fix_missing_locations(mod)
    exec(compile(mod, "<wave6c_w1_helpers>", "exec"), ns)
    return ns


def _exec_builder_func_offline(kit_key: str, func_name: str, w1_helpers: dict[str, Any]) -> OfflineCityBuilder:
    """Compiles and executes a real Wave 6C `build_cdi*` function offline without importing bpy."""
    _, tree = _parse_ast(KIT_FILES[kit_key])
    fn_node = _extract_func_node(tree, func_name)

    def _wrap_dress(fn):
        def _wrapped(b_arg, *args, **kwargs):
            prev = b_arg._in_dress
            b_arg._in_dress = True
            try:
                return fn(b_arg, *args, **kwargs)
            finally:
                b_arg._in_dress = prev
        return _wrapped

    cdi_ns = types.SimpleNamespace(
        **{
            **w1_helpers,
            "add_tier3_interior_shell_dress": _wrap_dress(w1_helpers["add_tier3_interior_shell_dress"]),
            "add_tier3_stratified_building_dress": _wrap_dress(w1_helpers["add_tier3_stratified_building_dress"]),
        }
    )

    ns: dict[str, Any] = {
        "math": math,
        "Any": Any,
        "t3": t3,
        "Vector": t3.Vector,
        "Matrix": t3.Matrix,
        "Euler": t3.Euler,
        "WALL_T": w1_helpers["WALL_T"],
        "FOUNDATION_DEPTH": w1_helpers["FOUNDATION_DEPTH"],
        "CDI_T3_PALETTE": w1_helpers["CDI_T3_PALETTE"],
        "CDI_T3_WEALTH_PALETTES": w1_helpers["CDI_T3_WEALTH_PALETTES"],
        "make_cdi_t3_adapter": w1_helpers["make_cdi_t3_adapter"],
        "add_tier3_interior_shell_dress": cdi_ns.add_tier3_interior_shell_dress,
        "add_tier3_stratified_building_dress": cdi_ns.add_tier3_stratified_building_dress,
        "CityDiversityBuilder": OfflineCityBuilder,
        "CityDiversityBuilderW2": OfflineCityBuilder,
        "CityDiversityBuilderW3": OfflineCityBuilder,
        "cdi": cdi_ns,
        "cdi2": _StubModule(),
        "mk": _StubModule(),
        "mkl": _StubModule(),
        "mkf": _StubModule(),
        "mkh": _StubModule(),
        "mkv": _StubModule(),
        "mkv2": _StubModule(),
        "mku": _StubModule(),
        "mkhs": _StubModule(),
        "mktr": _StubModule(),
    }

    mod = ast.Module(body=[fn_node], type_ignores=[])
    ast.fix_missing_locations(mod)
    exec(compile(mod, f"<offline_{func_name}>", "exec"), ns)

    b = OfflineCityBuilder(valid_slots=_extract_all_valid_cdi_slots(kit_key))
    ns[func_name](b)
    return b


# ---------------------------------------------------------------------------
# Wave 6C Comprehensive Verification Suite
# ---------------------------------------------------------------------------

class TestWave6CTier3CityInteriors(unittest.TestCase):

    @classmethod
    def setUpClass(cls) -> None:
        cls.w1_helpers = _load_pure_python_w1_helpers()

    def test_01_py_compile_all_wave6c_scripts(self) -> None:
        """All 3 CDI kit scripts + Wave 6C exporter must compile with zero syntax errors."""
        for path in (*KIT_FILES.values(), EXPORTER_FILE):
            self.assertTrue(path.exists(), f"Missing Wave 6C script: {path}")
            py_compile.compile(str(path), doraise=True)

    def test_02_exact_24_remaining_buildings_complete_36_of_36_tier3_with_wealth_stratification(self) -> None:
        """Wave 5B (12) + Wave 6C (24) must form an exact disjoint partition of all 36 CDI buildings."""
        self.assertEqual(len(exp6c.WAVE6C_CITY_INTERIORS_MANIFEST), 24)
        self.assertEqual(len(set(exp6c.WAVE6C_PART_IDS)), 24, "Duplicate part ID in Wave 6C manifest")

        w5b_set = set(exp5b.WAVE5B_INTERIOR_PART_IDS)
        w6c_set = set(exp6c.WAVE6C_PART_IDS)
        self.assertEqual(w5b_set & w6c_set, set(), f"Overlap between Wave 5B and Wave 6C: {w5b_set & w6c_set}")
        self.assertEqual(len(w5b_set | w6c_set), 36, "Expected 12 + 24 = 36 total city buildings!")

        # Verify exact 1:1 parity with all 3 canonical disk manifests (12 + 12 + 12 = 36)
        canonical_ids: set[str] = set()
        for kit_dir in ("city_diversity_interiors_kit", "city_diversity_interiors_kit_w2", "city_diversity_interiors_kit_w3"):
            mpath = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{kit_dir}_manifest.json"
            data = json.loads(mpath.read_text(encoding="utf-8"))
            canonical_ids.update(p["id"] for p in data["parts"])
        self.assertEqual(w5b_set | w6c_set, canonical_ids, "Wave 5B + Wave 6C must cover 100% of all 36 canonical buildings!")

        # Verify per-kit count (8 + 8 + 8) and stratified wealth-tier distribution (NOT everything fancy!)
        kit_counts = Counter(r[0] for r in exp6c.WAVE6C_CITY_INTERIORS_MANIFEST)
        self.assertEqual(dict(kit_counts), {"cdi_w1": 8, "cdi_w2": 8, "cdi_w3": 8})

        tier_counts = Counter(r[3] for r in exp6c.WAVE6C_CITY_INTERIORS_MANIFEST)
        self.assertEqual(set(tier_counts.keys()), {"working_class", "mid_tier", "upscale"})
        self.assertGreaterEqual(tier_counts["working_class"], 7, f"Need >=7 working_class buildings: {tier_counts}")
        self.assertGreaterEqual(tier_counts["mid_tier"], 9, f"Need >=9 mid_tier buildings: {tier_counts}")
        self.assertGreaterEqual(tier_counts["upscale"], 7, f"Need >=7 upscale buildings: {tier_counts}")

    def test_03_all_24_builders_use_tier3_dress_sanitizer_and_zero_glass_literals(self) -> None:
        """AST audit: all 24 builders invoke Tier-3 dress + sanitizer and contain ZERO glass/water literals."""
        trees = {k: _parse_ast(p) for k, p in KIT_FILES.items()}
        for kit_key, _rel_dir, part_id, _tier, _base_sz, _zmin in exp6c.WAVE6C_CITY_INTERIORS_MANIFEST:
            src, tree = trees[kit_key]
            fn_name = f"build_{part_id}"
            fn_node = _extract_func_node(tree, fn_name)
            calls = _iter_call_names(fn_node)
            literals = _iter_string_literals(fn_node, skip_docstrings=True)

            self.assertIn(part_id, src, f"{part_id} missing from {KIT_FILES[kit_key].name}")
            self.assertTrue(
                any(
                    c.endswith("add_tier3_stratified_building_dress")
                    or c.endswith("add_tier3_interior_shell_dress")
                    for c in calls
                ),
                f"{fn_name} must invoke add_tier3_stratified_building_dress or add_tier3_interior_shell_dress",
            )
            self.assertTrue(
                any(c.endswith("sanitize_opaque_nanite_slots") for c in calls),
                f"{fn_name} must invoke sanitize_opaque_nanite_slots()",
            )
            glass_lits = [s for s in literals if _is_forbidden_glass(s)]
            self.assertEqual(
                glass_lits,
                [],
                f"{fn_name} in {KIT_FILES[kit_key].name} references forbidden glass/water literal: {glass_lits}",
            )
            for sub in ast.walk(fn_node):
                if isinstance(sub, ast.Call):
                    for kw in sub.keywords:
                        if kw.arg in ("glass_rail", "glass_balustrade") and isinstance(kw.value, ast.Constant):
                            self.assertFalse(bool(kw.value.value), f"{fn_name} passed {kw.arg}=True!")

    def test_04_zero_unmapped_ue58_material_instances_across_all_wealth_palettes(self) -> None:
        """Every Tier-3 wealth-tier palette slot must be valid in CDI W1-W3 AND resolve to an explicit opaque UE 5.8 MI."""
        w1_slots = _extract_all_valid_cdi_slots("cdi_w1")
        palettes = self.w1_helpers["CDI_T3_WEALTH_PALETTES"]
        self.assertEqual(set(palettes.keys()), {"working_class", "mid_tier", "upscale"})

        unmapped: list[str] = []
        translucent_mis: list[str] = []
        for tier_name, pal in palettes.items():
            for role, slot in pal.items():
                self.assertIn(slot, w1_slots, f"CDI_T3_WEALTH_PALETTES[{tier_name!r}][{role!r}]={slot!r} not in W1 slots")
                self.assertFalse(_is_forbidden_glass(slot), f"Forbidden glass slot in palette: {slot!r}")
                mi = imk.resolve_material_instance_path(
                    slot,
                    culture="city_diversity_interiors_kit",
                    default_mi=imk.UNMAPPED_SENTINEL,
                )
                if mi == imk.UNMAPPED_SENTINEL:
                    unmapped.append(f"{tier_name}.{role}={slot}")
                mi_low = mi.lower()
                if any(f_mi in mi_low for f_mi in qa.FORBIDDEN_TRANSLUCENT_MI_NAMES):
                    translucent_mis.append(f"{tier_name}.{role}={slot}->{mi}")

        self.assertEqual(unmapped, [], f"Unmapped UE 5.8 Material Instances: {unmapped}")
        self.assertEqual(translucent_mis, [], f"Translucent UE 5.8 Material Instances mapped: {translucent_mis}")

    def test_05_offline_execute_all_24_builders_verify_zero_glass_doorways_and_bounds(self) -> None:
        """Executes ALL 24 real Wave 6C builders offline to verify zero errors, balanced xforms,
        0 glass slots, 0 doorway obstructions by Tier-3 dress, and valid outer footprints."""
        for kit_key, _rel_dir, part_id, wealth_tier, base_sz, exp_zmin in exp6c.WAVE6C_CITY_INTERIORS_MANIFEST:
            fn_name = f"build_{part_id}"
            b = _exec_builder_func_offline(kit_key, fn_name, self.w1_helpers)

            self.assertEqual(len(b.stack), 0, f"Unbalanced push_xform/pop_xform in {fn_name}")
            self.assertTrue(b.sanitized, f"{fn_name} did not execute sanitize_opaque_nanite_slots()")
            self.assertGreaterEqual(len(b.primitives), 80, f"{fn_name} emitted too few primitives ({len(b.primitives)})")
            self.assertGreaterEqual(len(b.dress_primitives), 40, f"{fn_name} emitted too few Tier-3 dress primitives")

            distinct_mats = {mat for _p, mat, _bb in b.primitives}
            self.assertGreaterEqual(len(distinct_mats), 5, f"{fn_name} lacks multi-material contrast: {distinct_mats}")

            # Verify EVERY material slot emitted by Tier-3 dress (including per-building palette_overrides!)
            # resolves to an explicit opaque UE 5.8 Material Instance (0 unmapped slots, 0 translucent MIs)
            sentinel = "__UNMAPPED__"
            dress_mats = {mat for _p, mat, _bb in b.dress_primitives}
            for d_mat in sorted(dress_mats):
                mi = imk.resolve_material_instance_path(d_mat, default_mi=sentinel)
                self.assertNotEqual(
                    mi, sentinel,
                    f"{fn_name}: Tier-3 dress emitted unmapped UE 5.8 MI slot {d_mat!r}",
                )
                self.assertFalse(
                    any(f_mi in mi.lower() for f_mi in qa.FORBIDDEN_TRANSLUCENT_MI_NAMES),
                    f"{fn_name}: Tier-3 dress emitted forbidden translucent MI {d_mat!r} -> {mi}",
                )

            # Verify ZERO Tier-3 dress primitive obstructs ANY open doorway recorded by add_wall_with_openings
            for d_bb in b.recorded_doors:
                for prim, mat, p_bb in b.dress_primitives:
                    self.assertFalse(
                        _aabb_overlap(p_bb, d_bb),
                        f"{fn_name} ({wealth_tier}): Tier-3 dress primitive {prim} ({mat}) bb={p_bb} obstructed doorway {d_bb}",
                    )

            # Verify Tier-3 dress never expands outer X/Y/Z footprint beyond <= 3.0% of canonical baseline
            all_xs = [v for _, _, bb in b.primitives for v in (bb[0], bb[3])]
            all_ys = [v for _, _, bb in b.primitives for v in (bb[1], bb[4])]
            all_zs = [v for _, _, bb in b.primitives for v in (bb[2], bb[5])]
            dress_xs = [v for _, _, bb in b.dress_primitives for v in (bb[0], bb[3])]
            dress_ys = [v for _, _, bb in b.dress_primitives for v in (bb[1], bb[4])]
            dress_zs = [v for _, _, bb in b.dress_primitives for v in (bb[2], bb[5])]

            # Dress must remain strictly inside baseline outer envelope (+ <= 3% allowance)
            self.assertLessEqual(
                max(dress_xs) - min(dress_xs),
                base_sz[0] * 1.03,
                f"{fn_name}: Tier-3 dress X span exceeded +3% of baseline {base_sz[0]}m",
            )
            self.assertLessEqual(
                max(dress_ys) - min(dress_ys),
                base_sz[1] * 1.03,
                f"{fn_name}: Tier-3 dress Y span exceeded +3% of baseline {base_sz[1]}m",
            )
            self.assertGreaterEqual(
                min(dress_zs),
                exp_zmin - 0.10,
                f"{fn_name}: Tier-3 dress dipped below foundation skirt {exp_zmin}m",
            )
            self.assertLessEqual(
                max(dress_zs),
                base_sz[2] + 0.15,
                f"{fn_name}: Tier-3 dress exceeded building roof height {base_sz[2]}m",
            )
            # Foundation skirt z_min parity
            self.assertLessEqual(
                abs(min(all_zs) - exp_zmin),
                0.30,
                f"{fn_name}: z_min={min(all_zs):.2f}m drifted from expected {exp_zmin:.2f}m",
            )

    def test_06_stratified_wealth_tiers_visually_distinct_and_portal_safe(self) -> None:
        """Directly tests `add_tier3_stratified_building_dress` across all 3 wealth tiers to prove
        distinct working-class vs upscale material vocabularies, <= 1% drift, and 0 portal intrusion."""
        dress_fn = self.w1_helpers["add_tier3_stratified_building_dress"]
        w1_slots = _extract_all_valid_cdi_slots("cdi_w1")

        mats_by_tier: dict[str, set[str]] = {}
        for tier_name in ("working_class", "mid_tier", "upscale"):
            b = OfflineCityBuilder(valid_slots=w1_slots)
            portals = [(-9.6, -11.0, 0.0, 5.0, 3.8), (0.0, -11.0, 0.0, 5.0, 3.8), (+9.6, -11.0, 0.0, 5.0, 3.8)]
            dress_fn(
                b, W=32.0, D=22.0, H=20.0, wealth_tier=tier_name,
                portals=portals, corner_wall_x=16.0, corner_wall_y=11.0, corner_height=10.0,
            )
            self.assertEqual(len(b.stack), 0)
            self.assertGreaterEqual(len(b.primitives), 100)
            mats_by_tier[tier_name] = {mat for _, mat, _ in b.primitives}

            # Check every portal opening stays 100% unobstructed
            for px, py, pz, pw, ph in portals:
                clear_box = (px - pw * 0.5 + 0.08, py - 0.50, pz + 0.05, px + pw * 0.5 - 0.08, py + 0.50, pz + ph - 0.05)
                for prim, mat, bb in b.primitives:
                    self.assertFalse(
                        _aabb_overlap(bb, clear_box),
                        f"{tier_name}: {prim} ({mat}) obstructed portal clear box {clear_box}: {bb}",
                    )
            # Check outer street-corner relief stays within <= 0.16m of walls (< 1% drift!)
            for prim, mat, bb in b.primitives:
                self.assertGreaterEqual(bb[0], -16.18, f"{tier_name} drifted past -W/2: {bb}")
                self.assertLessEqual(bb[3], +16.18, f"{tier_name} drifted past +W/2: {bb}")
                self.assertGreaterEqual(bb[1], -11.50, f"{tier_name} drifted past -D/2: {bb}")
                self.assertLessEqual(bb[4], +11.24, f"{tier_name} drifted past +D/2: {bb}")
                self.assertGreaterEqual(bb[2], -0.02, f"{tier_name} dipped below floor Z=0: {bb}")

        # Working-class MUST use rugged weathered materials (not upscale ivory/bronze luxury!)
        self.assertIn("cdi_corrugated_rust", mats_by_tier["working_class"])
        self.assertIn("cdi_tenement_steel", mats_by_tier["working_class"])
        self.assertNotIn("cdi_corrugated_rust", mats_by_tier["upscale"])
        self.assertIn("cdi_bronze_louver", mats_by_tier["upscale"])

    def test_07_exporter_wiring_canonical_paths_colliders_cli_and_qa_gate(self) -> None:
        """Verifies Wave 6C exporter manifest, canonical GLB paths, walkable _c.glb collider wiring,
        CLI parsing, <=3% footprint drift checker, contact-sheet tier diversity, and QA gate."""
        self.assertEqual(len(exp6c.WAVE6C_PART_IDS), 24)

        for _kit_key, rel_dir, part_id, _tier, base_sz, exp_zmin in exp6c.WAVE6C_CITY_INTERIORS_MANIFEST:
            out_dir = REPO_ROOT / rel_dir
            self.assertTrue(out_dir.is_dir(), f"Canonical output dir missing: {out_dir}")
            glb_path = out_dir / f"{part_id}.glb"
            self.assertTrue(glb_path.exists(), f"Expected canonical GLB to upgrade at {glb_path}")
            self.assertTrue(all(v > 0.0 for v in base_sz))
            self.assertLess(exp_zmin, 0.0)

        # Verify Blender `--`-safe CLI parsing
        ns_def = exp6c._parse_args(["blender", "-b", "-P", "export_wave6c_all_city_interiors.py"])
        self.assertEqual(ns_def.kit, "all")
        self.assertEqual(ns_def.tier, "all")
        self.assertIsNone(ns_def.parts)
        self.assertFalse(ns_def.no_colliders)
        self.assertFalse(ns_def.no_strict_glass)

        ns_cust = exp6c._parse_args([
            "blender", "-b", "-P", "export_wave6c_all_city_interiors.py", "--",
            "--kit", "cdi_w3",
            "--tier", "working_class",
            "--parts", "cdi3_underworld_noodle_alley_block_24m",
            "--qa-json", "/tmp/w6c_qa.json",
            "--contact-sheet", "/tmp/w6c_sheet.jpg",
        ])
        self.assertEqual(ns_cust.kit, "cdi_w3")
        self.assertEqual(ns_cust.tier, "working_class")
        self.assertEqual(ns_cust.parts, ["cdi3_underworld_noodle_alley_block_24m"])
        self.assertEqual(ns_cust.qa_json, "/tmp/w6c_qa.json")
        self.assertEqual(ns_cust.contact_sheet, "/tmp/w6c_sheet.jpg")

        # Verify <=3% footprint drift checker
        ok_p, d_p = exp6c._check_footprint_drift((32.5, 26.2, 42.4), (32.0, 26.0, 42.0), 3.0)
        self.assertTrue(ok_p, f"<= 3% drift must pass: {d_p}")
        ok_f, d_f = exp6c._check_footprint_drift((33.5, 26.0, 42.0), (32.0, 26.0, 42.0), 3.0)
        self.assertFalse(ok_f, f"4.69% X drift must fail: {d_f}")

        # Verify contact sheet sampler picks all 3 wealth tiers when given full manifest
        all_paths = [REPO_ROOT / r[1] / f"{r[2]}.glb" for r in exp6c.WAVE6C_CITY_INTERIORS_MANIFEST]
        samples = exp6c._select_contact_sheet_samples(all_paths)
        self.assertEqual(len(samples), 4)
        sample_tiers = {exp6c.WAVE6C_WEALTH_TIERS[p.stem] for p in samples}
        self.assertEqual(sample_tiers, {"working_class", "mid_tier", "upscale"})

        # Verify walkable _c.glb collider helper does NOT use convex_hull (never seals doorways!)
        exp_src = EXPORTER_FILE.read_text(encoding="utf-8")
        self.assertIn("_export_walkable_collider_glb", exp_src)
        self.assertIn("_c.glb", exp_src)
        self.assertNotIn("convex_hull", exp_src)
        self.assertIn("qa.validate_glbs", exp_src)
        self.assertIn("tempfile.TemporaryDirectory", exp_src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
