#!/usr/bin/env python3
"""Offline unit & contract test suite for Wave 5B Tier-3 Asset Redesign:
  - City Interior Shell Diversity Kits (W1, W2, W3 — 12 highest-impact walkable interiors)
  - Ship Exterior Paneling Kit (all 24 flush-snap hull greeble tiles)
  - AWS GPU Blender 5.2.1 Wave 5B batch exporter (`export_wave5b_interior_and_paneling.py`)

Runs completely offline in pure Python (ZERO local Blender `bpy` or AWS calls required).
"""

from __future__ import annotations

import ast
import math
import py_compile
import sys
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_DIR = REPO_ROOT / "Tools" / "blender"
LOC_KIT_DIR = BLENDER_DIR / "loc_kit"
SHIP_KITS_DIR = BLENDER_DIR / "ship_kits"

for _p in (str(BLENDER_DIR), str(LOC_KIT_DIR), str(SHIP_KITS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import export_wave5b_interior_and_paneling as exp5b  # noqa: E402
import tier3_detail_lib as t3  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402

KIT_FILES: dict[str, Path] = {
    "cdi_w1": LOC_KIT_DIR / "city_diversity_interiors_kit.py",
    "cdi_w2": LOC_KIT_DIR / "city_diversity_interiors_kit_w2.py",
    "cdi_w3": LOC_KIT_DIR / "city_diversity_interiors_kit_w3.py",
    "ext_panel": SHIP_KITS_DIR / "exterior_paneling_kit.py",
}
EXPORTER_FILE: Path = BLENDER_DIR / "export_wave5b_interior_and_paneling.py"

FORBIDDEN_GLASS_SUBSTRINGS: tuple[str, ...] = (
    "glass",
    "translucent",
    "frosted",
    "window_clear",
    "crystal_pane",
)


# ---------------------------------------------------------------------------
# AST Helpers (Extract Constant Definitions & Functions Without Importing bpy)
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


def _iter_string_literals(node: ast.AST, *, skip_docstring: bool = False, skip_strip_boxes: bool = False) -> list[str]:
    out: list[str] = []
    doc_node: ast.AST | None = None
    if (
        skip_docstring
        and isinstance(node, ast.FunctionDef)
        and node.body
        and isinstance(node.body[0], ast.Expr)
        and isinstance(node.body[0].value, ast.Constant)
        and isinstance(node.body[0].value.value, str)
    ):
        doc_node = node.body[0]

    def _visit(cur: ast.AST) -> None:
        if cur is doc_node:
            return
        if skip_strip_boxes and isinstance(cur, ast.keyword) and cur.arg == "strip_boxes":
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


def _extract_cdi_slots_for_kit(kit_key: str) -> set[str]:
    """Computes the exact valid material slot set for W1, W2, or W3 without importing bpy."""
    _, mk_tree = _parse_ast(LOC_KIT_DIR / "micro_kit.py")
    mk_slots: list[str] = list(_extract_literal_assign(mk_tree, "MICRO_SLOTS"))

    _, w1_tree = _parse_ast(KIT_FILES["cdi_w1"])
    w1_own: list[str] = list(_extract_literal_assign(w1_tree, "CDI_EXTRA_SLOTS"))
    w1_all = set(mk_slots) | set(w1_own)
    if kit_key == "cdi_w1":
        return w1_all

    _, w2_tree = _parse_ast(KIT_FILES["cdi_w2"])
    w2_own: list[str] = list(_extract_literal_assign(w2_tree, "CDI2_EXTRA_SLOTS"))
    w2_all = w1_all | set(w2_own)
    if kit_key == "cdi_w2":
        return w2_all

    _, w3_tree = _parse_ast(KIT_FILES["cdi_w3"])
    w3_own: list[str] = list(_extract_literal_assign(w3_tree, "CDI3_EXTRA_SLOTS"))
    return w2_all | set(w3_own)


def _extract_ext_panel_registry(tree: ast.Module) -> dict[str, str]:
    """Extracts `{part_id: builder_func_name}` from `EXTERIOR_PANELING_PARTS` in AST."""
    for node in tree.body:
        val = None
        if isinstance(node, ast.Assign):
            if any(isinstance(t, ast.Name) and t.id == "EXTERIOR_PANELING_PARTS" for t in node.targets):
                val = node.value
        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name) and node.target.id == "EXTERIOR_PANELING_PARTS":
                val = node.value
        if isinstance(val, ast.Dict):
            out: dict[str, str] = {}
            for k, v in zip(val.keys, val.values):
                if (
                    isinstance(k, ast.Constant)
                    and isinstance(k.value, str)
                    and isinstance(v, ast.Tuple)
                    and v.elts
                    and isinstance(v.elts[0], ast.Name)
                ):
                    out[k.value] = v.elts[0].id
            return out
    raise KeyError("EXTERIOR_PANELING_PARTS registry dict not found in exterior_paneling_kit.py")


# ---------------------------------------------------------------------------
# Transform-Aware Offline Mock Builders (Verify Bounds, Clearances, & Slots)
# ---------------------------------------------------------------------------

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


def _aabb_overlap(a: tuple[float, float, float, float, float, float], b: tuple[float, float, float, float, float, float]) -> bool:
    return (
        a[0] < b[3] and a[3] > b[0]
        and a[1] < b[4] and a[4] > b[1]
        and a[2] < b[5] and a[5] > b[2]
    )


class BoundsTrackingCityBuilder:
    """Offline mock of `CityDiversityBuilder` / `MicroBuilder` that tracks exact world-space AABBs."""

    def __init__(self, valid_slots: set[str]):
        self.valid_slots = valid_slots
        self.stack: list[Any] = []
        self.primitives: list[tuple[str, str, tuple[float, float, float, float, float, float]]] = []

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
            raise AssertionError(f"Invalid city slot {mat!r}")
        if _is_forbidden_glass(mat):
            raise AssertionError(f"Forbidden glass slot emitted: {mat!r}")
        wpts = [self._to_world(p) for p in pts]
        xs = [p[0] for p in wpts]
        ys = [p[1] for p in wpts]
        zs = [p[2] for p in wpts]
        self.primitives.append((prim, mat, (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))))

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

    def box(self, center, size, mat="cdi_pearl_titanium", bucket="plate", rot=(0.0, 0.0, 0.0), **kwargs) -> None:
        self._record_points("box", mat, self._box_corners(center, size, rot=rot))

    def chamfer_box(self, center, size, cut=0.01, mat="cdi_pearl_titanium", bucket="mech", rot=(0.0, 0.0, 0.0), **kwargs) -> None:
        self._record_points("chamfer_box", mat, self._box_corners(center, size, rot=rot))

    def cylinder(self, center, radius, height, mat="cdi_gunmetal_diagrid", segs=16, bucket="smooth", rot=(0.0, 0.0, 0.0), r_top=None, **kwargs) -> None:
        r = max(abs(float(radius)), abs(float(r_top)) if r_top is not None else 0.0)
        h = abs(float(height))
        self._record_points("cylinder", mat, self._box_corners(center, (2 * r, 2 * r, h), rot=rot))

    def sphere(self, center, radius, mat="cdi_pearl_titanium", u_segs=20, v_segs=14, bucket="smooth", rot=(0.0, 0.0, 0.0), **kwargs) -> None:
        r = abs(float(radius))
        self._record_points("sphere", mat, self._box_corners(center, (2 * r, 2 * r, 2 * r), rot=rot))

    def ring(self, center, r_out, r_in, height, mat="cdi_gunmetal_diagrid", segs=20, bucket="mech", rot=(0.0, 0.0, 0.0), **kwargs) -> None:
        r = abs(float(r_out))
        h = abs(float(height))
        self._record_points("ring", mat, self._box_corners(center, (2 * r, 2 * r, h), rot=rot))

    def beam(self, p0, p1, width, depth, mat="cdi_slate_titanium", bucket="mech", **kwargs) -> None:
        r = max(abs(float(width)), abs(float(depth))) * 0.5
        pts = self._box_corners(p0, (2 * r, 2 * r, 2 * r)) + self._box_corners(p1, (2 * r, 2 * r, 2 * r))
        self._record_points("beam", mat, pts)

    def tube(self, p0, p1, radius, mat="cdi_gunmetal_diagrid", segs=12, bucket="smooth", r1=None, **kwargs) -> None:
        r = max(abs(float(radius)), abs(float(r1)) if r1 is not None else 0.0)
        pts = self._box_corners(p0, (2 * r, 2 * r, 2 * r)) + self._box_corners(p1, (2 * r, 2 * r, 2 * r))
        self._record_points("tube", mat, pts)

    def extrude_poly(self, pts_2d, depth, axis="Y", center=(0.0, 0.0, 0.0), mat="cdi_pearl_titanium", bucket="plate", rot=(0.0, 0.0, 0.0), **kwargs) -> None:
        hd = abs(float(depth)) * 0.5
        cx, cy, cz = float(center[0]), float(center[1]), float(center[2])
        pts = []
        for u, v in pts_2d:
            for s in (-hd, +hd):
                if axis == "Z":
                    local = (float(u), float(v), s)
                elif axis == "X":
                    local = (s, float(u), float(v))
                else:
                    local = (float(u), s, float(v))
                rx, ry, rz = _rot_xyz(local, rot)
                pts.append((cx + rx, cy + ry, cz + rz))
        self._record_points("extrude_poly", mat, pts)

    def lathe(self, profile_rz, center=(0.0, 0.0, 0.0), segs=24, mat="cdi_pearl_titanium", bucket="smooth", rot=(0.0, 0.0, 0.0), **kwargs) -> None:
        max_r = max(abs(float(r)) for r, _z in profile_rz)
        zs = [float(z) for _r, z in profile_rz]
        cz = (min(zs) + max(zs)) * 0.5
        hz = max(0.002, max(zs) - min(zs))
        c = (float(center[0]), float(center[1]), float(center[2]) + cz)
        self._record_points("lathe", mat, self._box_corners(c, (2 * max_r, 2 * max_r, hz), rot=rot))

    def sweep_polyline(self, pts, radius, ring_segs=12, mat="mk_upholstery", bucket="smooth", **kwargs) -> None:
        r = abs(float(radius))
        all_pts = []
        for p in pts:
            all_pts.extend(self._box_corners(p, (2 * r, 2 * r, 2 * r)))
        self._record_points("sweep_polyline", mat, all_pts)

    def contoured_cushion(self, center, width, depth, thick, bolster_h=0.025, curve_y=0.02, nx=8, ny=8, mat="mk_upholstery", rot=(0.0, 0.0, 0.0), **kwargs) -> None:
        self._record_points("contoured_cushion", mat, self._box_corners(center, (width, depth, thick + bolster_h), rot=rot))

    def atlas_quad(self, center, width, height, atlas="ui", region="nav_starchart", facing="-Y", tilt_x=0.0, yaw_z=0.0, roll_y=0.0, **kwargs) -> None:
        mat = "mk_ui_screen" if atlas == "ui" else "mk_signage_plate"
        w, h = abs(float(width)), abs(float(height))
        sz = (0.01, w, h) if facing in ("+X", "-X") else ((w, h, 0.01) if facing in ("+Z", "-Z") else (w, 0.01, h))
        self._record_points("atlas_quad", mat, self._box_corners(center, sz, rot=(tilt_x, roll_y, yaw_z)))


class MockShipPanelBuilder:
    """Offline mock of `ship_geom.ShipKitBuilder` validating every slot against `SC_EXT_SLOTS`."""

    def __init__(self, valid_slots: set[str]):
        self.slots = list(valid_slots)
        self.valid_slots = valid_slots
        self.stack_depth = 0
        self.calls: list[tuple[str, str]] = []

    def push_xform(self, mat4: Any) -> None:
        self.stack_depth += 1

    def pop_xform(self) -> None:
        if self.stack_depth <= 0:
            raise AssertionError("pop_xform called on empty stack")
        self.stack_depth -= 1

    def push_tr(self, pos=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0), scale=1.0) -> None:
        self.stack_depth += 1

    def _rec(self, prim: str, mat: str) -> None:
        if mat not in self.valid_slots:
            raise AssertionError(f"Invalid SC_EXT slot {mat!r}")
        if _is_forbidden_glass(mat):
            raise AssertionError(f"Forbidden glass slot in ship paneling: {mat!r}")
        self.calls.append((prim, mat))

    def box(self, center, size, mat="sc_ext_armor_light", bucket="plate", rot=(0, 0, 0), **kwargs) -> None:
        self._rec("box", mat)

    def chamfer_box(self, center, size, cut=0.01, mat="sc_ext_armor_light", bucket="plate", rot=(0, 0, 0), **kwargs) -> None:
        self._rec("chamfer_box", mat)

    def cylinder(self, center, radius, height, mat="sc_ext_truss_steel", segs=16, bucket="smooth", rot=(0, 0, 0), **kwargs) -> None:
        self._rec("cylinder", mat)

    def sphere(self, center, radius, mat="sc_ext_armor_light", **kwargs) -> None:
        self._rec("sphere", mat)

    def ring(self, center, r_out, r_in, height, mat="sc_ext_truss_steel", **kwargs) -> None:
        self._rec("ring", mat)

    def beam(self, p0, p1, width, depth, mat="sc_ext_truss_steel", **kwargs) -> None:
        self._rec("beam", mat)

    def tube(self, p0, p1, radius, mat="sc_ext_truss_steel", **kwargs) -> None:
        self._rec("tube", mat)

    def torus(self, center, major_r, minor_r, mat="sc_ext_copper_pipe", **kwargs) -> None:
        self._rec("torus", mat)

    def extrude_poly(self, pts_2d, depth, axis="Y", center=(0, 0, 0), mat="sc_ext_armor_light", **kwargs) -> None:
        self._rec("extrude_poly", mat)

    def lathe(self, profile_rz, center=(0, 0, 0), segs=24, mat="sc_ext_armor_light", **kwargs) -> None:
        self._rec("lathe", mat)

    def sweep_polyline(self, pts, radius, ring_segs=12, mat="sc_ext_hose_rubber", **kwargs) -> None:
        self._rec("sweep_polyline", mat)

    def contoured_cushion(self, center, width, depth, thick, mat="sc_ext_hose_rubber", **kwargs) -> None:
        self._rec("contoured_cushion", mat)


# ---------------------------------------------------------------------------
# Wave 5B Test Suite
# ---------------------------------------------------------------------------

class TestWave5BTier3(unittest.TestCase):

    def test_01_py_compile_all_wave5b_scripts(self) -> None:
        """All 5 Wave 5B Blender scripts must compile cleanly with zero syntax errors."""
        targets = [*KIT_FILES.values(), EXPORTER_FILE]
        for path in targets:
            self.assertTrue(path.exists(), f"Missing Wave 5B file: {path}")
            py_compile.compile(str(path), doraise=True)

    def test_02_tier3_detail_lib_imports_and_opaque_palettes(self) -> None:
        """Every Wave 5B kit must import `tier3_detail_lib` and map only valid, 0%-glass slots."""
        for kit_key, path in KIT_FILES.items():
            src, tree = _parse_ast(path)
            self.assertIn(
                "tier3_detail_lib",
                src,
                f"{path.name} must import tier3_detail_lib",
            )
            # Check CDI palette validity across W1, W2, W3
            if kit_key == "cdi_w1":
                pal: dict[str, str] = _extract_literal_assign(tree, "CDI_T3_PALETTE")
                self.assertGreaterEqual(len(pal), 18)
                for cdi_k in ("cdi_w1", "cdi_w2", "cdi_w3"):
                    valid = _extract_cdi_slots_for_kit(cdi_k)
                    for role, slot in pal.items():
                        self.assertIn(slot, valid, f"CDI_T3_PALETTE[{role!r}]={slot!r} missing from {cdi_k}")
                        self.assertFalse(_is_forbidden_glass(slot), f"Forbidden glass slot in CDI_T3_PALETTE: {slot!r}")
            elif kit_key == "ext_panel":
                sc_slots = set(_extract_literal_assign(tree, "SC_EXT_SLOTS"))
                sc_pal: dict[str, str] = _extract_literal_assign(tree, "_SC_EXT_T3_PALETTE")
                self.assertGreaterEqual(len(sc_pal), 15)
                for role, slot in sc_pal.items():
                    self.assertIn(slot, sc_slots, f"_SC_EXT_T3_PALETTE[{role!r}]={slot!r} missing from SC_EXT_SLOTS")
                    self.assertFalse(_is_forbidden_glass(slot), f"Forbidden glass slot in _SC_EXT_T3_PALETTE: {slot!r}")

    def test_03_all_12_upgraded_interiors_tier3_and_zero_glass(self) -> None:
        """All 12 upgraded City Interior Shells must exist, use Tier-3 dress + sanitizer, and emit ZERO glass."""
        self.assertEqual(len(exp5b.WAVE5B_INTERIOR_MANIFEST), 12)
        trees = {k: _parse_ast(KIT_FILES[k]) for k in ("cdi_w1", "cdi_w2", "cdi_w3")}

        for kit_key, _rel_dir, part_id, _baseline, _inst in exp5b.WAVE5B_INTERIOR_MANIFEST:
            src, tree = trees[kit_key]
            fn_name = f"build_{part_id}"
            fn_node = _extract_func_node(tree, fn_name)
            calls = _iter_call_names(fn_node)
            literals = _iter_string_literals(fn_node, skip_docstring=True, skip_strip_boxes=True)

            self.assertIn(
                part_id,
                src,
                f"{part_id} must be registered in {KIT_FILES[kit_key].name}",
            )
            self.assertTrue(
                any(c.endswith("add_tier3_interior_shell_dress") for c in calls)
                or any(c.startswith("t3.add_") for c in calls),
                f"{fn_name} must invoke add_tier3_interior_shell_dress or tier3_detail_lib sub-assemblies",
            )
            self.assertTrue(
                any(c.endswith("sanitize_opaque_nanite_slots") for c in calls),
                f"{fn_name} must call sanitize_opaque_nanite_slots() to enforce 0% glass shaders",
            )
            glass_literals = [s for s in literals if _is_forbidden_glass(s)]
            self.assertEqual(
                glass_literals,
                [],
                f"{fn_name} in {KIT_FILES[kit_key].name} still references glass literals: {glass_literals}",
            )
            # Ensure no stair flight enables glass_rail=True inside upgraded shells
            for sub in ast.walk(fn_node):
                if isinstance(sub, ast.Call):
                    for kw in sub.keywords:
                        if kw.arg == "glass_rail" and isinstance(kw.value, ast.Constant):
                            self.assertFalse(
                                bool(kw.value.value),
                                f"{fn_name} passed glass_rail=True!",
                            )

    def test_04_all_24_exterior_paneling_tiles_tier3_zero_glass_zero_clearcoat(self) -> None:
        """All 24 `sc_ext_*` paneling tiles must invoke Tier-3 sub-assemblies, use 0 glass, and keep Coat Weight = 0.0."""
        self.assertEqual(len(exp5b.WAVE5B_PANELING_MANIFEST), 24)
        src, tree = _parse_ast(KIT_FILES["ext_panel"])

        # Verify matte-satin ship hull shader contract (Coat Weight == 0.0)
        self.assertIn('"Coat Weight"', src)
        self.assertNotIn('"Coat Weight"].default_value = 0.2', src)
        self.assertNotIn('"Coat Weight"].default_value = 0.5', src)

        registry = _extract_ext_panel_registry(tree)
        self.assertEqual(len(registry), 24, f"Expected 24 exterior paneling parts in registry, found {len(registry)}")

        for _kit_key, _rel_dir, part_id, _baseline, _grp in exp5b.WAVE5B_PANELING_MANIFEST:
            self.assertIn(part_id, registry, f"{part_id} missing from EXTERIOR_PANELING_PARTS")
            fn_name = registry[part_id]
            fn_node = _extract_func_node(tree, fn_name)
            calls = _iter_call_names(fn_node)
            literals = _iter_string_literals(fn_node, skip_docstring=True, skip_strip_boxes=True)

            t3_calls = [c for c in calls if c.startswith("t3.add_")]
            self.assertGreaterEqual(
                len(t3_calls),
                2,
                f"{fn_name} must invoke >= 2 tier3_detail_lib sub-assemblies (found {t3_calls})",
            )
            self.assertIn("_sc_ad", calls, f"{fn_name} must wrap ShipKitBuilder with _sc_ad(b)")

            glass_literals = [s for s in literals if _is_forbidden_glass(s)]
            self.assertEqual(
                glass_literals,
                [],
                f"{fn_name} in exterior_paneling_kit.py references forbidden glass slot: {glass_literals}",
            )

    def test_05_mock_interior_dress_preserves_footprint_floor_and_doorways(self) -> None:
        """Executes real `add_tier3_interior_shell_dress` offline against a bounds-tracking mock builder
        to prove ZERO doorway obstruction, ZERO walkable floor shrinkage, floor Z >= 0, and <= 1.5% drift."""
        _, w1_tree = _parse_ast(KIT_FILES["cdi_w1"])
        # Execute only the pure-Python Tier-3 helper definitions (no bpy needed!)
        helper_names = {"WALL_T", "CDI_GLASS_TOKENS", "CDI_T3_PALETTE", "make_cdi_t3_adapter", "add_tier3_interior_shell_dress"}
        selected_nodes: list[ast.stmt] = []
        for node in w1_tree.body:
            if isinstance(node, ast.FunctionDef) and node.name in helper_names:
                selected_nodes.append(node)
            elif isinstance(node, ast.Assign):
                if any(isinstance(t, ast.Name) and t.id in helper_names for t in node.targets):
                    selected_nodes.append(node)
            elif isinstance(node, ast.AnnAssign):
                if isinstance(node.target, ast.Name) and node.target.id in helper_names:
                    selected_nodes.append(node)

        ns: dict[str, Any] = {"math": math, "Any": Any, "t3": t3}
        mod = ast.Module(body=selected_nodes, type_ignores=[])
        ast.fix_missing_locations(mod)
        exec(compile(mod, "<wave5b_cdi_helpers>", "exec"), ns)

        dress_fn = ns["add_tier3_interior_shell_dress"]
        valid_slots = _extract_cdi_slots_for_kit("cdi_w1")

        configs = [
            dict(W=16.0, D=16.0, H=8.0, Z2=None, cutaway_roof=False, front_door=(0.0, 3.4, 3.2), rear_door=None, industrial_beacons=False),
            dict(W=20.0, D=16.0, H=8.5, Z2=4.2, cutaway_roof=False, front_door=(0.0, 3.6, 3.3), rear_door=(0.0, 3.0, 3.0), industrial_beacons=True),
            dict(W=24.0, D=20.0, H=11.0, Z2=4.6, cutaway_roof=True, front_door=(-2.0, 3.8, 3.4), rear_door=None, industrial_beacons=False),
        ]

        for cfg in configs:
            b = BoundsTrackingCityBuilder(valid_slots=valid_slots)
            dress_fn(b, **cfg)
            self.assertEqual(len(b.stack), 0, f"Unbalanced push_xform/pop_xform in config {cfg}")
            self.assertGreaterEqual(len(b.primitives), 100, f"Too few Tier-3 primitives emitted for {cfg}")

            W, D, H = cfg["W"], cfg["D"], cfg["H"]
            hw, hd = W * 0.5, D * 0.5

            # 1. Floor Z=0 & outer footprint <= 1.5% drift check
            for prim, mat, bb in b.primitives:
                self.assertGreaterEqual(bb[2], -0.02, f"{prim} ({mat}) dipped below floor Z=0: {bb}")
                self.assertLessEqual(bb[5], H + 0.08, f"{prim} ({mat}) exceeded roof H={H}: {bb}")
                self.assertGreaterEqual(bb[0], -hw - 0.16, f"{prim} ({mat}) drifted past -W/2: {bb}")
                self.assertLessEqual(bb[3], +hw + 0.16, f"{prim} ({mat}) drifted past +W/2: {bb}")
                self.assertGreaterEqual(bb[1], -hd - 0.16, f"{prim} ({mat}) drifted past -D/2: {bb}")
                self.assertLessEqual(bb[4], +hd + 0.16, f"{prim} ({mat}) drifted past +D/2: {bb}")

            # 2. Front doorway clear opening check (player/NPC walkable portal)
            fdx, fdw, fdh = cfg["front_door"]
            front_clear = (fdx - fdw * 0.5 + 0.06, -hd - 0.20, 0.05, fdx + fdw * 0.5 - 0.06, -hd + 1.25, fdh - 0.05)
            for prim, mat, bb in b.primitives:
                self.assertFalse(
                    _aabb_overlap(bb, front_clear),
                    f"Tier-3 dress primitive {prim} ({mat}) obstructed front doorway clear box {front_clear}: {bb}",
                )

            # 3. Rear doorway clear opening check (when present)
            if cfg["rear_door"] is not None:
                rdx, rdw, rdh = cfg["rear_door"]
                rear_clear = (rdx - rdw * 0.5 + 0.06, +hd - 1.25, 0.05, rdx + rdw * 0.5 - 0.06, +hd + 0.20, rdh - 0.05)
                for prim, mat, bb in b.primitives:
                    self.assertFalse(
                        _aabb_overlap(bb, rear_clear),
                        f"Tier-3 dress primitive {prim} ({mat}) obstructed rear doorway clear box {rear_clear}: {bb}",
                    )

            # 4. Walkable central interior floor clearance check (eye-level Z=0.05..2.40m, >=0.75m off walls)
            walkable_core = (-hw + 0.75, -hd + 0.75, 0.05, +hw - 0.75, +hd - 0.75, 2.40)
            for prim, mat, bb in b.primitives:
                self.assertFalse(
                    _aabb_overlap(bb, walkable_core),
                    f"Tier-3 dress primitive {prim} ({mat}) intruded into walkable central floor {walkable_core}: {bb}",
                )

    def test_06_mock_exterior_paneling_palette_subassemblies(self) -> None:
        """Exercises `_SC_EXT_T3_PALETTE` via `Tier3Adapter` across all paneling sub-assemblies offline."""
        _, tree = _parse_ast(KIT_FILES["ext_panel"])
        sc_slots = set(_extract_literal_assign(tree, "SC_EXT_SLOTS"))
        sc_pal = _extract_literal_assign(tree, "_SC_EXT_T3_PALETTE")

        b = MockShipPanelBuilder(valid_slots=sc_slots)
        ad = t3.Tier3Adapter(b, palette=sc_pal)

        t3.add_recessed_hex_bolt_plate(ad, center=(0.0, 0.0, 0.1), width=0.5, height=0.4, thick=0.02)
        t3.add_rivet_seam_strip(ad, p0=(-1.0, 0.0, 0.1), p1=(1.0, 0.0, 0.1))
        t3.add_gusset_bracket_rib(ad, center=(0.0, 0.0, 0.1), length=0.3, height=0.2)
        t3.add_machined_anchor_flange(ad, center=(0.0, 0.0, 0.1), outer_r=0.2, inner_r=0.1)
        t3.add_hinge_knuckle_pin(ad, center=(0.0, 0.0, 0.1), length=0.3)
        t3.add_compression_latch_handle(ad, center=(0.0, 0.0, 0.1))
        t3.add_telescoping_hydraulic_piston(ad, p0=(0.0, 0.0, 0.1), p1=(0.5, 0.0, 0.2))
        t3.add_braided_hose_loom(ad, p0=(0.0, 0.0, 0.1), p1=(0.2, 0.1, 0.15), p2=(0.4, 0.1, 0.15), p3=(0.6, 0.0, 0.1))
        t3.add_flanged_pipe_elbow_manifold(ad, center=(0.0, 0.0, 0.1))
        t3.add_rotary_handwheel_valve(ad, center=(0.0, 0.0, 0.1))
        t3.add_cooling_fin_heatsink_block(ad, center=(0.0, 0.0, 0.1))
        t3.add_angled_louver_vent_grille(ad, center=(0.0, 0.0, 0.1))
        t3.add_holo_projector_emitter_lens(ad, center=(0.0, 0.0, 0.1))
        t3.add_cable_gland_junction_box(ad, center=(0.0, 0.0, 0.1))
        t3.add_fresnel_strobe_beacon(ad, center=(0.0, 0.0, 0.1))
        t3.add_ballistic_reactive_armor_tile(ad, center=(0.0, 0.0, 0.1))
        t3.add_tie_down_d_ring_recess(ad, center=(0.0, 0.0, 0.1))

        self.assertEqual(b.stack_depth, 0, "Unbalanced push_tr/pop_tr on MockShipPanelBuilder")
        self.assertGreater(len(b.calls), 250, "Expected rich primitive output across paneling sub-assemblies")

    def test_07_exporter_wiring_canonical_paths_cli_and_qa_gate(self) -> None:
        """Verifies Wave 5B exporter manifest, canonical GLB paths, CLI parsing, drift check, and QA gate wiring."""
        self.assertEqual(len(exp5b.WAVE5B_INTERIOR_PART_IDS), 12)
        self.assertEqual(len(exp5b.WAVE5B_PANELING_PART_IDS), 24)
        self.assertEqual(len(exp5b.WAVE5B_ALL_PART_IDS), 36)
        self.assertEqual(len(set(exp5b.WAVE5B_ALL_PART_IDS)), 36, "Duplicate part ID in Wave 5B manifest")

        # Verify every canonical output directory and existing GLB filename on disk
        for _kit_key, rel_dir, part_id, baseline_xyz, _meta in (
            *exp5b.WAVE5B_INTERIOR_MANIFEST,
            *exp5b.WAVE5B_PANELING_MANIFEST,
        ):
            out_dir = REPO_ROOT / rel_dir
            self.assertTrue(out_dir.is_dir(), f"Canonical output dir missing: {out_dir}")
            glb_path = out_dir / f"{part_id}.glb"
            self.assertTrue(glb_path.exists(), f"Expected canonical GLB to upgrade at {glb_path}")
            self.assertTrue(all(v > 0.0 for v in baseline_xyz), f"Invalid baseline size for {part_id}: {baseline_xyz}")

        # Verify CLI parser handles Blender `--` argument forwarding
        ns_default = exp5b._parse_args(["blender", "-b", "-P", "export.py"])
        self.assertEqual(ns_default.group, "all")
        self.assertIsNone(ns_default.parts)
        self.assertFalse(ns_default.no_strict_glass)

        ns_custom = exp5b._parse_args([
            "blender", "-b", "-P", "export.py", "--",
            "--group", "paneling",
            "--parts", "sc_ext_truss_cutout_bay_4m", "sc_ext_rcs_quad_cluster_1m",
            "--qa-json", "/tmp/w5b_qa.json",
            "--contact-sheet", "/tmp/w5b.jpg",
        ])
        self.assertEqual(ns_custom.group, "paneling")
        self.assertEqual(ns_custom.parts, ["sc_ext_truss_cutout_bay_4m", "sc_ext_rcs_quad_cluster_1m"])
        self.assertEqual(ns_custom.qa_json, "/tmp/w5b_qa.json")
        self.assertEqual(ns_custom.contact_sheet, "/tmp/w5b.jpg")

        # Verify <= 3% footprint drift checker
        ok_pass, deltas_pass = exp5b._check_footprint_drift((16.40, 16.00, 10.20), (16.00, 16.00, 10.00))
        self.assertTrue(ok_pass, f"2.5% drift should pass: {deltas_pass}")
        ok_fail, deltas_fail = exp5b._check_footprint_drift((16.60, 16.00, 10.00), (16.00, 16.00, 10.00))
        self.assertFalse(ok_fail, f"3.75% X drift must fail: {deltas_fail}")

        # Verify tier3_qa_gate integration & staging protection of existing manifests
        exp_src = EXPORTER_FILE.read_text(encoding="utf-8")
        self.assertIn("qa.validate_glbs", exp_src)
        self.assertIn("strict_glass=", exp_src)
        self.assertIn("tempfile.TemporaryDirectory", exp_src)
        self.assertTrue(callable(qa.validate_glbs))


if __name__ == "__main__":
    unittest.main(verbosity=2)
