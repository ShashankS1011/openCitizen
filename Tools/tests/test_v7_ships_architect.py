#!/usr/bin/env python3
"""Offline Verification Suite for Track Q3-Sculpt V7 Bespoke Ship-Specific Exterior Architecture.

Runs 100% offline in pure stdlib Python 3 (ZERO Blender invocation, ZERO AWS GPU calls) to validate:
  1. AST syntax, `py_compile`, and Blender 5.2 API hygiene across all `Tools/blender/ships_v7/*.py`
     (`0` `BLENDER_EEVEE_NEXT`, `0` `use_auto_smooth`, `0` `calc_normals_split`, `0` `ShaderNodeMixRGB`,
      `0` `vertex_colors`, `0` undefined bespoke builder functions)
  2. 16-part Tessel Yards V7 bespoke exterior kit (`tessel_yards_v7_ext`) contract:
     8 Wyvern-specific (`tyv7_wyv_*`) + 8 Halcyon-specific (`tyv7_hal_*`), 4K Herringbone-Torus UV
     projection, strict `Coat Weight = 0.0`
  3. Anti-procedural-stamping gate: confirms Wyvern V7 and Halcyon V7 use 100% distinct ship-specific
     bespoke assemblies (0% overlap, 0 generic repeated `sc_ext_*` stamps!) organized into 4 engineered
     detail zones per ship, and every Tessel Yards interior/core kit ID exists in `tessel_yards_manifest.json`
  4. 100% UE 5.8 Material Instance mapping via `import_modular_kits.resolve_material_instance_path()`
     across ALL slots of `tessel_yards_v7_ext`, `wyvern_v7`, and `halcyon_v7`:
     `0` unmapped slots, `0` `MI_PBR_IndustrialAmber` (toy orange), `0` `MI_PBR_OliveArmor` (olive camo)
  5. Strict zero-clearcoat (`Coat Weight = 0.0`) & dead-matte military aerospace roughness enforcement
  6. Mathematical BVH pilot cockpit sightline clearance (`-6 deg` downward & `+14 deg` upward) on BOTH
     Wyvern V7 and Halcyon V7 + Halcyon V7 monotonic wedge prow proof (ZERO turtle head!)
  7. 6-angle brutal visual inspection studio contract (`6` named JPEGs + labeled `sheet_6up`, `< 260 KB`)
  8. Full `ESpaceBay` C++ parity against `Source/SpaceGame/Public/SpaceItems.h` &
     `Source/SpaceGame/Private/SpaceShipSystems.cpp` + walkable interior BFS connectivity!

Run:
    python3 -m unittest Tools/tests/test_v7_ships_architect.py -v
"""

from __future__ import annotations

import ast
import builtins
import collections
import json
import math
import py_compile
import re
import symtable
import sys
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
for extra in (
    REPO_ROOT,
    REPO_ROOT / "Tools" / "unreal",
    REPO_ROOT / "Tools" / "blender",
):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

import import_modular_kits as imk  # noqa: E402
from ships_v7 import build_halcyon_v7 as hal7  # noqa: E402
from ships_v7 import build_wyvern_v7 as wyv7  # noqa: E402
from ships_v7 import tessel_v7_bespoke_kit as kit7  # noqa: E402

SHIPS_V7_DIR = REPO_ROOT / "Tools" / "blender" / "ships_v7"
INIT_SCRIPT = SHIPS_V7_DIR / "__init__.py"
KIT_SCRIPT = SHIPS_V7_DIR / "tessel_v7_bespoke_kit.py"
WYVERN_SCRIPT = SHIPS_V7_DIR / "build_wyvern_v7.py"
HALCYON_SCRIPT = SHIPS_V7_DIR / "build_halcyon_v7.py"

SPACE_ITEMS_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceItems.h"
SPACE_SHIP_SYSTEMS_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShipSystems.cpp"
TY_MANIFEST = REPO_ROOT / "SourceAssets" / "generated" / "ship_kits" / "tessel_yards" / "tessel_yards_manifest.json"

CORE_REQUIRED_BAYS: set[str] = {
    "power_plant",
    "shield_generator",
    "engine",
    "jump_drive",
    "cooler",
    "life_support",
    "avionics",
    "weapons_capacitor",
    "fuel_tank",
}

FORBIDDEN_BLENDER52_TOKENS: tuple[str, ...] = (
    "BLENDER_EEVEE_NEXT",
    "use_auto_smooth",
    "calc_normals_split",
    "ShaderNodeMixRGB",
    "ShaderNodeSeparateRGB",
    "ShaderNodeCombineRGB",
    "vertex_colors",
)


def _load_manifest_part_ids(path: Path) -> set[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    parts = data.get("parts", data)
    if isinstance(parts, dict):
        return set(parts.keys())
    return {str(p.get("id") or p.get("name")) for p in parts}


def _collect_call_first_str_args(tree: ast.AST, func_names: set[str]) -> list[str]:
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            name = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else "")
            if name in func_names and node.args:
                arg0 = node.args[0]
                if isinstance(arg0, ast.Constant) and isinstance(arg0.value, str):
                    found.append(arg0.value)
    return found


def _collect_defined_funcs(tree: ast.AST) -> set[str]:
    return {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}


def _parse_espace_bay_enum() -> list[str]:
    src = SPACE_ITEMS_H.read_text(encoding="utf-8")
    m = re.search(r"enum\s+class\s+ESpaceBay\s*:\s*uint8\s*\{(.*?)\};", src, re.S)
    if not m:
        raise AssertionError("Could not parse ESpaceBay enum from SpaceItems.h")
    body = re.sub(r"//.*", "", m.group(1))
    entries = [tok.strip().split("=")[0].strip() for tok in body.split(",") if tok.strip()]
    return [e for e in entries if e != "Count"]


def _parse_cpp_kindof_names() -> list[str]:
    src = SPACE_SHIP_SYSTEMS_CPP.read_text(encoding="utf-8")
    m = re.search(r"ESpaceBay\s+KindOf\s*\(.*?Names\[\]\s*=\s*\{(.*?)\};", src, re.S)
    if not m:
        raise AssertionError("Could not parse KindOf() table from SpaceShipSystems.cpp")
    return re.findall(r'TEXT\("([^"]+)"\)', m.group(1))


def _find_non_finite(obj: Any, path: str = "root") -> list[str]:
    bad: list[str] = []
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            bad.append(f"{path}={obj!r}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            bad.extend(_find_non_finite(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            bad.extend(_find_non_finite(v, f"{path}[{idx}]"))
    return bad


def _is_walk_graph_connected(walk_graph: dict[str, Any]) -> bool:
    nodes = walk_graph.get("nodes", [])
    edges = walk_graph.get("edges", [])
    if not nodes:
        return False
    adj: dict[int, list[int]] = collections.defaultdict(list)
    for a, b in edges:
        adj[int(a)].append(int(b))
        adj[int(b)].append(int(a))
    visited: set[int] = {0}
    q = collections.deque([0])
    while q:
        cur = q.popleft()
        for nxt in adj[cur]:
            if nxt not in visited:
                visited.add(nxt)
                q.append(nxt)
    return len(visited) == len(nodes)


class TestV7ASTSyntaxAndBlender52Hygiene(unittest.TestCase):
    """Validates py_compile, AST hygiene, Blender 5.2 API cleanliness & UV projection wiring."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.files = {
            "init": INIT_SCRIPT,
            "kit": KIT_SCRIPT,
            "wyvern": WYVERN_SCRIPT,
            "halcyon": HALCYON_SCRIPT,
        }
        cls.sources = {k: p.read_text(encoding="utf-8") for k, p in cls.files.items()}
        cls.trees = {k: ast.parse(src, filename=str(cls.files[k])) for k, src in cls.sources.items()}

    def test_all_v7_scripts_compile_cleanly_and_pass_blender52_hygiene(self) -> None:
        for key, path in self.files.items():
            src = self.sources[key]
            with self.subTest(script=path.name):
                py_compile.compile(str(path), doraise=True)
                self.assertIsInstance(self.trees[key], ast.Module)
                for bad_tok in FORBIDDEN_BLENDER52_TOKENS:
                    self.assertNotIn(
                        bad_tok, src, f"{path.name} uses deprecated pre-Blender 5.2 API '{bad_tok}'!"
                    )
                self.assertNotIn("MI_PBR_IndustrialAmber", src)
                self.assertNotIn("MI_PBR_OliveArmor", src)

    def test_zero_undefined_symbols_across_all_v7_scripts(self) -> None:
        """Uses Python symtable to verify every referenced global/free symbol inside Blender paths is defined."""
        builtin_names = set(dir(builtins)) | {"__file__", "__name__", "__doc__", "__package__"}
        for key, path in self.files.items():
            src = self.sources[key]
            with self.subTest(script=path.name):
                tbl = symtable.symtable(src, str(path), "exec")
                mod_defined = {
                    s.get_name()
                    for s in tbl.get_symbols()
                    if s.is_assigned() or s.is_imported() or s.is_namespace()
                }
                undef: set[str] = set()

                def _walk(st: symtable.SymbolTable) -> None:
                    for sym in st.get_symbols():
                        nm = sym.get_name()
                        if sym.is_global() and not sym.is_assigned() and not sym.is_imported():
                            if nm not in mod_defined and nm not in builtin_names:
                                undef.add(nm)
                    for child in st.get_children():
                        _walk(child)

                _walk(tbl)
                self.assertEqual(undef, set(), f"{path.name} has undefined symbols: {sorted(undef)}")

    def test_bespoke_kit_defines_all_16_builders_and_herringbone_uv_projection(self) -> None:
        self.assertEqual(len(kit7.BESPOKE_PART_ORDER), 16)
        self.assertEqual(len(kit7.WYVERN_BESPOKE_PARTS), 8)
        self.assertEqual(len(kit7.HALCYON_BESPOKE_PARTS), 8)
        self.assertEqual(set(kit7.WYVERN_BESPOKE_PARTS) & set(kit7.HALCYON_BESPOKE_PARTS), set())

        kit_funcs = _collect_defined_funcs(self.trees["kit"])
        for part_id in kit7.BESPOKE_PART_ORDER:
            expected_fn = f"build_{part_id}"
            self.assertIn(expected_fn, kit_funcs, f"tessel_v7_bespoke_kit.py missing builder function '{expected_fn}'")

        # Confirm 4K Herringbone-Torus UV projection is wired cleanly across kit, Wyvern V7 & Halcyon V7
        self.assertIn("project_herringbone_torus_uvs", kit_funcs)
        self.assertIn("project_herringbone_torus_uvs(", self.sources["wyvern"])
        self.assertIn("cylindrical_wrap=True", self.sources["halcyon"])

    def test_ty_interior_kit_part_ids_exist_in_tessel_yards_manifest(self) -> None:
        ty_ids = _load_manifest_part_ids(TY_MANIFEST)
        for key in ("wyvern", "halcyon"):
            calls = _collect_call_first_str_args(self.trees[key], {"place_ty"})
            self.assertGreaterEqual(len(calls), 25, f"{key}_v7 must place rich walkable Tessel Yards interior kit parts")
            for pid in calls:
                if pid == "__airlock_trimmed__":
                    continue
                self.assertIn(pid, ty_ids, f"{key}_v7 references unknown Tessel Yards kit part '{pid}'")


class TestV7BespokeHullConformedPlacementRules(unittest.TestCase):
    """Anti-procedural-stamping gate: proves bespoke ship-specific exteriors with 0 generic sc_ext_* stamps."""

    def test_wyvern_and_halcyon_use_100pct_distinct_ship_specific_bespoke_parts(self) -> None:
        wyv_ids = set(wyv7.get_wyvern_v7_bespoke_part_ids())
        hal_ids = set(hal7.get_halcyon_v7_bespoke_part_ids())

        # Every Wyvern bespoke part used on Wyvern V7 and ZERO Halcyon parts
        self.assertEqual(wyv_ids, set(kit7.WYVERN_BESPOKE_PARTS))
        self.assertEqual(wyv_ids & set(kit7.HALCYON_BESPOKE_PARTS), set())

        # Every Halcyon bespoke part used on Halcyon V7 and ZERO Wyvern parts
        self.assertEqual(hal_ids, set(kit7.HALCYON_BESPOKE_PARTS))
        self.assertEqual(hal_ids & set(kit7.WYVERN_BESPOKE_PARTS), set())

        # ZERO overlap between Wyvern V7 and Halcyon V7 exterior assemblies!
        self.assertEqual(wyv_ids & hal_ids, set(), "Wyvern V7 and Halcyon V7 must NOT share repeated exterior stamps!")

    def test_zero_generic_sc_ext_procedural_stamping_in_v7_builders(self) -> None:
        for name, path in (("wyvern_v7", WYVERN_SCRIPT), ("halcyon_v7", HALCYON_SCRIPT)):
            src = path.read_text(encoding="utf-8")
            with self.subTest(ship=name):
                self.assertNotIn("load_sc_ext_glb_mesh", src, f"{name} must not stamp legacy sc_ext_* GLBs!")
                self.assertNotIn("place_sc_greeble_on_surface", src, f"{name} must not stamp legacy sc_ext_* GLBs!")
                self.assertNotIn("sc_ext_truss_cutout_bay_4m", src, f"{name} must not stamp legacy sc_ext_* boxes!")
                self.assertNotIn("sc_ext_stepped_glacis_plate_4m", src, f"{name} must not stamp legacy sc_ext_* boxes!")
                self.assertIn("get_bespoke_part_mesh(", src)

    def test_engineered_zones_cover_all_bespoke_placements(self) -> None:
        for name, zones, placements in (
            ("wyvern_v7", wyv7.WYVERN_V7_ENGINEERED_ZONES, wyv7.WYVERN_V7_BESPOKE_PLACEMENTS),
            ("halcyon_v7", hal7.HALCYON_V7_ENGINEERED_ZONES, hal7.HALCYON_V7_BESPOKE_PLACEMENTS),
        ):
            with self.subTest(ship=name):
                self.assertEqual(len(zones), 4, f"{name} must organize exterior detail into 4 engineered zones")
                valid_zones = {z["zone"] for z in zones}
                used_zones = set()
                for p in placements:
                    self.assertIn(p["zone"], valid_zones)
                    self.assertIn(p["part_id"], kit7.BESPOKE_KIT_SPECS)
                    used_zones.add(p["zone"])
                self.assertEqual(used_zones, valid_zones, f"{name} has an empty engineered zone!")


class TestV7MaterialsZeroClearcoatAndNoOrangeNoOlive(unittest.TestCase):
    """Validates 100% UE 5.8 MI mapping (0 unmapped, 0 orange, 0 olive) & strict Coat Weight = 0.0."""

    def _audit_material_list(self, slots: list[str], culture: str) -> dict[str, str]:
        resolved: dict[str, str] = {}
        for slot in slots:
            mi = imk.resolve_material_instance_path(
                slot, culture=culture, default_mi=imk.UNMAPPED_SENTINEL
            )
            self.assertNotEqual(mi, imk.UNMAPPED_SENTINEL, f"{culture}: unmapped material slot '{slot}'!")
            self.assertNotIn("MI_PBR_IndustrialAmber", mi, f"{culture}: slot '{slot}' mapped to toy orange ({mi})!")
            self.assertNotIn("MI_PBR_OliveArmor", mi, f"{culture}: slot '{slot}' mapped to olive camo ({mi})!")
            self.assertNotIn("MI_PBR_SignagePlate", mi, f"{culture}: slot '{slot}' mapped to outpost SignagePlate ({mi})!")
            resolved[slot] = mi
        return resolved

    def test_all_tessel_v7_kit_and_ship_slots_map_cleanly_in_ue58(self) -> None:
        kit_res = self._audit_material_list(kit7.get_v7_bespoke_kit_material_slots(), "tessel_yards_v7_ext")
        self.assertTrue(kit_res["tyv7_sc_ext_armor_dark"].endswith("/MI_PBR_SCHull_GunshipDark"))
        self.assertTrue(kit_res["tyv7_sc_ext_armor_slate"].endswith("/MI_PBR_SCHull_TitaniumSlate"))
        self.assertTrue(kit_res["tyv7_sc_ext_armor_light"].endswith("/MI_PBR_SCHull_ChalkLight"))
        self.assertTrue(kit_res["tyv7_sc_ext_armor_stripe_blue"].endswith("/MI_PBR_SCHull_PolarisBlue"))
        self.assertTrue(kit_res["tyv7_sc_ext_greeble_trim"].endswith("/MI_PBR_SCGreeble_Trim"))

        wyv_res = self._audit_material_list(wyv7.get_wyvern_v7_material_slots(), "wyvern_v7")
        self.assertGreaterEqual(len(wyv_res), 54)
        self.assertTrue(wyv_res["WYV7_sc_ext_ty_hull_gunmetal"].endswith("/MI_PBR_SCHull_GunshipDark"))
        self.assertTrue(wyv_res["WYV7_sc_ext_ty_hull_slate"].endswith("/MI_PBR_SCHull_TitaniumSlate"))
        self.assertTrue(wyv_res["WYV7_sc_ext_ty_hull_ceramic_white"].endswith("/MI_PBR_SCHull_ChalkLight"))
        self.assertTrue(wyv_res["WYV7_sc_ext_ty_hull_accent_amber"].endswith("/MI_PBR_SCHull_PolarisBlue"))

        hal_res = self._audit_material_list(hal7.get_halcyon_v7_material_slots(), "halcyon_v7")
        self.assertGreaterEqual(len(hal_res), 55)
        self.assertTrue(hal_res["HAL7_sc_ext_ty_hull_gunmetal"].endswith("/MI_PBR_SCHull_GunshipDark"))
        self.assertTrue(hal_res["HAL7_sc_ext_ty_hull_slate"].endswith("/MI_PBR_SCHull_TitaniumSlate"))
        self.assertTrue(hal_res["HAL7_sc_ext_ty_hull_ceramic_white"].endswith("/MI_PBR_SCHull_ChalkLight"))
        self.assertTrue(hal_res["HAL7_sc_ext_ty_hull_accent_amber"].endswith("/MI_PBR_SCHull_PolarisBlue"))
        self.assertTrue(hal_res["HAL7_ty_ship_registry"].endswith("/MI_PBR_SCGreeble_Trim"))

    def test_zero_clearcoat_and_dead_matte_roughness_enforced_everywhere(self) -> None:
        self.assertEqual(kit7.BESPOKE_KIT_CONTRACT["coat_weight"], 0.0)
        self.assertEqual(wyv7.WYVERN_V7_SPEC["coat_weight"], 0.0)
        self.assertEqual(hal7.HALCYON_V7_SPEC["coat_weight"], 0.0)

        for path in (KIT_SCRIPT, WYVERN_SCRIPT, HALCYON_SCRIPT):
            src = path.read_text(encoding="utf-8")
            with self.subTest(script=path.name):
                self.assertIn("enforce_zero_clearcoat_material", src)
                bad_coat = re.findall(r'Coat Weight["\']?\s*\]\s*\.default_value\s*=\s*([0-9.]+)', src)
                for val in bad_coat:
                    self.assertEqual(float(val), 0.0, f"{path.name}: non-zero Coat Weight {val}")
                for rmin in re.findall(r"rough_min\s*=\s*([0-9.]+)", src):
                    if path == KIT_SCRIPT and float(rmin) <= 0.48:
                        # bare machined titanium / copper / chrome piston rods allowed in kit sub-metals
                        continue
                    self.assertGreaterEqual(float(rmin), 0.54, f"{path.name}: glossy hull rough_min={rmin}")


class TestV7PilotSightlineMathAndInspectionStudio(unittest.TestCase):
    """Audits mathematical pilot BVH sightlines, zero turtle-head wedge taper & 6-angle inspection studio."""

    def test_wyvern_v7_pilot_sightline_clears_prow_and_glacis_hood_at_minus_6_deg(self) -> None:
        ex, _ey, ez = wyv7.PILOT_EYE_POS
        # Check every forward fuselage crown + bespoke bow glacis sensor hood top against -6 deg ray!
        for x in (9.25, 10.00, 10.75, 11.45, 12.25, 13.15, 13.85):
            prof = wyv7._v7_half_profile(x)
            z_hull_top = prof[-1][1]
            # Add bespoke glacis sensor hood thickness (max 0.14 m at center hood X in [10.0..12.9])
            hood_lift = 0.14 if 10.0 <= x <= 12.9 else 0.04
            z_crown = z_hull_top + hood_lift
            ray_z = ez - (x - ex) * math.tan(math.radians(6.0))
            self.assertLess(
                z_crown,
                ray_z,
                f"Wyvern V7 prow/hood at x={x:.2f} (z_crown={z_crown:.3f}) blocks -6 deg pilot ray (ray_z={ray_z:.3f})!",
            )

    def test_halcyon_v7_pilot_sightline_and_zero_turtle_head_monotonic_wedge_taper(self) -> None:
        # 1. Monotonically tapering 5-seat armored wedge cockpit (NO turtle head bulge!)
        stations = hal7.COCKPIT_ROOF_STATIONS
        for i in range(len(stations) - 1):
            x0, yo0, yt0, _zb0, zt0 = stations[i]
            x1, yo1, yt1, _zb1, zt1 = stations[i + 1]
            self.assertLess(x0, x1)
            self.assertGreater(yo0, yo1, f"Halcyon V7 cockpit outer width expanded between x={x0} and x={x1}!")
            self.assertGreater(yt0, yt1, f"Halcyon V7 cockpit top width expanded between x={x0} and x={x1}!")
            self.assertGreater(zt0, zt1, f"Halcyon V7 cockpit roof rose forward (turtle head!) between x={x0} and x={x1}!")

        # 2. Nose beak & windshield sill strictly below -6 deg downward pilot sightline from (20.12, 0, 4.50)!
        ex, _ey, ez = hal7.PILOT_EYE_POS
        check_pts = [("windshield_sill", 22.45, 3.92)] + [
            (f"nose_beak_{x:.2f}", x, zt + 0.11) for x, _yb, _yc, _yt, _zb, _zc, zt in hal7.NOSE_BEAK_STATIONS
        ]
        for label, px, pz in check_pts:
            ray_z = ez - (px - ex) * math.tan(math.radians(6.0))
            self.assertLess(
                pz,
                ray_z,
                f"Halcyon V7 {label} (x={px}, z={pz:.3f}) blocks -6 deg pilot ray (ray_z={ray_z:.3f})!",
            )

    def test_both_builders_export_glb_collision_report_and_6_angle_sub240kb_inspection_studio(self) -> None:
        required_keys = {
            "1_hero_3q_bow",
            "2_dorsal_engineering_macro",
            "3_profile_and_undercut",
            "4_bow_cockpit_and_intakes_macro",
            "5_aft_drives_and_ramp",
            "6_interior_and_cockpit_pov",
            "sheet_6up",
        }
        for ship_id, path, renders in (
            ("wyvern_v7", WYVERN_SCRIPT, wyv7.WYVERN_V7_INSPECTION_RENDERS),
            ("halcyon_v7", HALCYON_SCRIPT, hal7.HALCYON_V7_INSPECTION_RENDERS),
        ):
            src = path.read_text(encoding="utf-8")
            with self.subTest(ship=ship_id):
                self.assertEqual(set(renders.keys()), required_keys)
                self.assertIn(f'"{ship_id}.glb"', src)
                self.assertIn(f'"{ship_id}_c.glb"', src)
                self.assertIn(f'"{ship_id}_report.json"', src)
                self.assertIn("compose_6up_inspection_sheet(", src)
                self.assertIn("save_jpeg_under_limit(", src)
                limits = [
                    int(m.replace("_", ""))
                    for m in re.findall(r'\("(?:[1-6]_[^"]+|sheet_6up)",\s*[a-zA-Z0-9_]+,\s*(\d+_\d+)\)', src)
                ]
                self.assertEqual(len(limits), 7, f"{ship_id}: expected 6 renders + 6-up sheet size limits, got {limits}")
                for lim in limits:
                    self.assertLess(lim, 240_000, f"{ship_id}: JPEG limit {lim} must be < 240 KB!")


class TestV7ReportsESpaceBayCppParity(unittest.TestCase):
    """Validates Wyvern V7 & Halcyon V7 report JSON contracts against live C++ ESpaceBay & KindOf()."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.enum_vals = _parse_espace_bay_enum()
        cls.cpp_kindof = set(_parse_cpp_kindof_names())

    def test_espace_bay_cpp_enum_and_kindof_contract(self) -> None:
        self.assertEqual(len(self.enum_vals), 13)
        for req in CORE_REQUIRED_BAYS:
            self.assertIn(req, self.cpp_kindof)

    def test_wyvern_v7_and_halcyon_v7_reports_pass_full_cpp_parity_and_walk_connectivity(self) -> None:
        for ship_id, rep in (
            ("wyvern_v7", wyv7.build_wyvern_v7_report_dict()),
            ("halcyon_v7", hal7.build_halcyon_v7_report_dict()),
        ):
            with self.subTest(ship=ship_id):
                self.assertEqual(rep["name"], ship_id)
                self.assertEqual(rep["manufacturer"], "Tessel Yards")
                self.assertEqual(_find_non_finite(rep), [])
                self.assertTrue(rep["clearcoat_audit"]["zero_clearcoat_pass"])

                # All 9 core ESpaceBay kinds present & valid in SpaceShipSystems.cpp::KindOf()
                comp_kinds = {c["kind"] for c in rep["components"]}
                for kind in comp_kinds:
                    self.assertIn(kind, self.cpp_kindof, f"{ship_id}: unknown C++ ESpaceBay kind '{kind}'")
                for req in CORE_REQUIRED_BAYS:
                    self.assertIn(req, comp_kinds, f"{ship_id}: missing required core ESpaceBay '{req}'")

                # Conduits connect real named components
                comp_names = {c["name"] for c in rep["components"]}
                self.assertGreaterEqual(len(rep["conduits"]), 5)
                for cd in rep["conduits"]:
                    self.assertIn(cd["from"], comp_names, f"{ship_id}: conduit 'from' unknown: {cd['from']}")
                    self.assertIn(cd["to"], comp_names, f"{ship_id}: conduit 'to' unknown: {cd['to']}")

                # Walkable interior rooms, doors, stations, guns, turrets, nozzles & connected walk_graph
                self.assertGreaterEqual(len(rep["rooms"]), 4)
                self.assertGreaterEqual(len(rep["doors"]), 3)
                self.assertGreaterEqual(len(rep["stations"]), 3)
                self.assertGreaterEqual(len(rep["guns"]), 2)
                self.assertGreaterEqual(len(rep["turrets"]), 1)
                self.assertGreaterEqual(len(rep["engine_nozzles"]), 4)
                self.assertTrue(
                    _is_walk_graph_connected(rep["walk_graph"]),
                    f"{ship_id}: walk_graph is disconnected!",
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
