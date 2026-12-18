#!/usr/bin/env python3
"""Offline Verification Suite for Track Q3D-Sculpt V7 Bespoke Exterior Architecture (Nightjar V7 & Foundry V7).

Runs 100% offline in pure stdlib Python 3 (ZERO Blender invocation, ZERO AWS GPU calls) to validate:
  1. `py_compile`, AST syntax, Python `symtable` undefined-symbol audit & Blender 5.2 API hygiene across:
       - `Tools/blender/ships_v7/varda_aurelian_heavy_v7_bespoke_kit.py`
       - `Tools/blender/ships_v7/build_nightjar_v7.py`
       - `Tools/blender/ships_v7/build_foundry_v7.py`
     (`0` `BLENDER_EEVEE_NEXT`, `0` `use_auto_smooth`, `0` `calc_normals_split`, `0` `ShaderNodeMixRGB`,
      `0` `ShaderNodeSeparateRGB`, `0` `ShaderNodeCombineRGB`, `0` `vertex_colors`, `0` undefined symbols!)
  2. 16-part bespoke exterior kit (`varda_aurelian_heavy_v7_ext`) contract:
       - Exact 8 Nightjar V7 Varda Diamond-Faceted Stealth Corvette assemblies (`vdv7_njr_*`)
       - Exact 8 Foundry V7 Aurelian Heavy Mining & Refinery Leviathan assemblies (`auv7_fnd_*`)
       - `100%` disjoint sets, every `build_<part_id>` defined, 4K Herringbone-Torus UV projection wired
  3. Anti-procedural-stamping gate:
       - ZERO legacy `sc_ext_*` procedural stamping (`0` `load_sc_ext_glb_mesh`, `0` `place_sc_greeble_on_surface`,
         `0` `snap_sc_ext_on_bvh`, `0` `sc_ext_truss_cutout_bay_4m`, etc.)
       - 4 engineered zones on Nightjar V7 & 5 engineered zones on Foundry V7 (all non-empty)
       - Every Varda / Aurelian interior & core kit ID validated against live JSON manifests
  4. 100% UE 5.8 Material Instance mapping via `import_modular_kits.resolve_material_instance_path()`
     across ALL slots of `varda_aurelian_heavy_v7_ext`, `nightjar_v7`, and `foundry_v7`:
       - `0` unmapped slots, `0` `MI_PBR_IndustrialAmber` (toy orange), `0` `MI_PBR_OliveArmor` (olive camo)
       - Every slot suffix referenced inside kit/ship geometry builders exists in its declared slot table!
  5. Strict zero-clearcoat (`Coat Weight = 0.0`) & dead-matte aerospace roughness (`0.55-0.80`) enforcement
  6. Mathematical pilot / bridge sightline clearance (`-6 deg` downward & `+14 deg` upward) on BOTH
     Nightjar V7 (frameless 3-seat stealth canopy + turret behind eye) and Foundry V7 (cantilevered Mining
     Bridge cowl strictly above glazing + both mining booms clearly visible below `-6 deg`!)
  7. 6-angle brutal inspection studio contract (`6` named JPEGs + `sheet_6up`, `< 240 KB`, `--export-kit`, `--samples`)
  8. Foundry V7 canonical Track E2 multi-deck ship elevator `foundry_main_lift` matching `SpaceShipSystems.cpp`
  9. Full `ESpaceBay` C++ parity against `SpaceItems.h` & `SpaceShipSystems.cpp::KindOf()`, target dimensions
     (`~39.8 x 28.1 x 8.4 m` & `~66.3 x 34.5 x 17.7 m`), zero NaNs/Infs & connected `walk_graph` BFS!

Run:
    python3 -m unittest Tools/tests/test_v7_nightjar_foundry_architect.py -v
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
from ships_v7 import build_foundry_v7 as fnd7  # noqa: E402
from ships_v7 import build_nightjar_v7 as nj7  # noqa: E402
from ships_v7 import varda_aurelian_heavy_v7_bespoke_kit as kit7h  # noqa: E402

SHIPS_V7_DIR = REPO_ROOT / "Tools" / "blender" / "ships_v7"
KIT_SCRIPT = SHIPS_V7_DIR / "varda_aurelian_heavy_v7_bespoke_kit.py"
NIGHTJAR_SCRIPT = SHIPS_V7_DIR / "build_nightjar_v7.py"
FOUNDRY_SCRIPT = SHIPS_V7_DIR / "build_foundry_v7.py"

SPACE_ITEMS_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceItems.h"
SPACE_SHIP_SYSTEMS_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShipSystems.cpp"
VA_MANIFEST = REPO_ROOT / "SourceAssets" / "generated" / "ship_kits" / "varda_aerospace" / "varda_aerospace_manifest.json"
AW_MANIFEST = REPO_ROOT / "SourceAssets" / "generated" / "ship_kits" / "aurelian_concord" / "aurelian_concord_manifest.json"

EXPECTED_NIGHTJAR_PARTS: set[str] = {
    "vdv7_njr_sensor_cheek_scoop",
    "vdv7_njr_diamond_dorsal_truss_bay",
    "vdv7_njr_cranked_wingtip_ew_pod",
    "vdv7_njr_flush_specops_airlock_hatch",
    "vdv7_njr_recessed_dorsal_turret_cap",
    "vdv7_njr_ventral_drop_ramp_fairing",
    "vdv7_njr_sawtooth_vector_trough",
    "vdv7_njr_stealth_wingroot_baffle",
}

EXPECTED_FOUNDRY_PARTS: set[str] = {
    "auv7_fnd_mining_laser_mandible_boom",
    "auv7_fnd_split_carapace_refinery_trench",
    "auv7_fnd_ore_hopper_silo_pod",
    "auv7_fnd_hydraulic_landing_leg_strut",
    "auv7_fnd_outrigger_quad_thruster_pod",
    "auv7_fnd_cantilever_mining_bridge_cowl",
    "auv7_fnd_industrial_ore_conveyor_spine",
    "auv7_fnd_foundry_exhaust_scrubber_stack",
}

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

FORBIDDEN_LEGACY_SC_EXT_TOKENS: tuple[str, ...] = (
    "load_sc_ext_glb_mesh",
    "place_sc_greeble_on_surface",
    "snap_sc_ext_on_bvh",
    "sc_ext_truss_cutout_bay_4m",
    "sc_ext_stepped_glacis_plate_4m",
    "sc_ext_dorsal_pipe_trench_4m",
    "sc_ext_cooling_slit_trench_4m",
    "sc_ext_vent_exhaust_grille_2m",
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


def _parse_cpp_point(val: Any) -> tuple[float, float, float] | None:
    if isinstance(val, dict) and all(k in val for k in ("f", "r", "u")):
        return (float(val["f"]), float(val["r"]), float(val["u"]))
    if isinstance(val, list) and len(val) >= 3:
        return (float(val[0]), float(val[1]), float(val[2]))
    return None


def _parse_cpp_box(val: Any) -> tuple[tuple[float, float], tuple[float, float], tuple[float, float]] | None:
    if not isinstance(val, dict):
        return None
    for axis in ("f", "r", "u"):
        arr = val.get(axis)
        if not isinstance(arr, list) or len(arr) < 2:
            return None
    return (
        (float(val["f"][0]), float(val["f"][1])),
        (float(val["r"][0]), float(val["r"][1])),
        (float(val["u"][0]), float(val["u"][1])),
    )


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


class TestV7HeavyASTSymtableAndBlender52Hygiene(unittest.TestCase):
    """Validates py_compile, AST hygiene, symtable undefined symbols & Blender 5.2 cleanliness."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.files = {
            "kit": KIT_SCRIPT,
            "nightjar": NIGHTJAR_SCRIPT,
            "foundry": FOUNDRY_SCRIPT,
        }
        cls.sources = {k: p.read_text(encoding="utf-8") for k, p in cls.files.items()}
        cls.trees = {k: ast.parse(src, filename=str(cls.files[k])) for k, src in cls.sources.items()}

    def test_all_scripts_compile_cleanly_and_pass_blender52_hygiene(self) -> None:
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

    def test_zero_undefined_symbols_via_symtable_across_all_scripts(self) -> None:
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

    def test_bespoke_kit_defines_all_16_exact_builders_and_uv_projection(self) -> None:
        self.assertEqual(len(kit7h.BESPOKE_PART_ORDER), 16)
        self.assertEqual(set(kit7h.NIGHTJAR_BESPOKE_PARTS), EXPECTED_NIGHTJAR_PARTS)
        self.assertEqual(set(kit7h.FOUNDRY_BESPOKE_PARTS), EXPECTED_FOUNDRY_PARTS)
        self.assertEqual(set(kit7h.NIGHTJAR_BESPOKE_PARTS) & set(kit7h.FOUNDRY_BESPOKE_PARTS), set())

        kit_funcs = _collect_defined_funcs(self.trees["kit"])
        for part_id in kit7h.BESPOKE_PART_ORDER:
            expected_fn = f"build_{part_id}"
            self.assertIn(expected_fn, kit_funcs, f"{KIT_SCRIPT.name} missing builder function '{expected_fn}'")
            self.assertIn(f'"{part_id}": {expected_fn}', self.sources["kit"])

        # Confirm every kit slot suffix used via f"{p}<suffix>" inside build_* exists in _SLOT_SUFFIXES
        valid_suffixes = set(kit7h._SLOT_SUFFIXES)
        for suf in re.findall(r'f"\{p\}([a-z0-9_]+)"', self.sources["kit"]):
            self.assertIn(suf, valid_suffixes, f"{KIT_SCRIPT.name} references unknown kit slot suffix '{suf}'!")

        # Confirm 4K Herringbone-Torus UV projection is wired across kit, Nightjar V7 & Foundry V7
        self.assertIn("project_herringbone_torus_uvs(", self.sources["kit"])
        self.assertIn("project_herringbone_torus_uvs(", self.sources["nightjar"])
        self.assertIn("project_herringbone_torus_uvs(", self.sources["foundry"])

    def test_interior_kit_part_ids_exist_in_varda_and_aurelian_manifests(self) -> None:
        va_ids = _load_manifest_part_ids(VA_MANIFEST)
        aw_ids = _load_manifest_part_ids(AW_MANIFEST)

        nj_calls = _collect_call_first_str_args(self.trees["nightjar"], {"place_va"})
        self.assertGreaterEqual(len(nj_calls), 30, "Nightjar V7 must place rich walkable Varda interior kit parts")
        for pid in nj_calls:
            self.assertIn(pid, va_ids, f"build_nightjar_v7.py references unknown Varda kit part '{pid}'")

        fnd_calls = _collect_call_first_str_args(self.trees["foundry"], {"place_aw"})
        self.assertGreaterEqual(len(fnd_calls), 30, "Foundry V7 must place rich walkable Aurelian interior kit parts")
        for pid in fnd_calls:
            self.assertIn(pid, aw_ids, f"build_foundry_v7.py references unknown Aurelian kit part '{pid}'")


class TestV7HeavyBespokeHullConformedPlacementRules(unittest.TestCase):
    """Anti-procedural-stamping gate: proves 100% bespoke exteriors with 0 generic sc_ext_* stamps."""

    def test_nightjar_and_foundry_use_100pct_disjoint_ship_specific_bespoke_parts(self) -> None:
        nj_ids = set(nj7.get_nightjar_v7_bespoke_part_ids())
        fnd_ids = set(fnd7.get_foundry_v7_bespoke_part_ids())

        self.assertEqual(nj_ids, EXPECTED_NIGHTJAR_PARTS)
        self.assertEqual(nj_ids & EXPECTED_FOUNDRY_PARTS, set())

        self.assertEqual(fnd_ids, EXPECTED_FOUNDRY_PARTS)
        self.assertEqual(fnd_ids & EXPECTED_NIGHTJAR_PARTS, set())

        self.assertEqual(nj_ids & fnd_ids, set(), "Nightjar V7 and Foundry V7 must NOT share exterior parts!")

    def test_zero_legacy_sc_ext_procedural_stamping_in_v7_builders(self) -> None:
        for name, path in (("nightjar_v7", NIGHTJAR_SCRIPT), ("foundry_v7", FOUNDRY_SCRIPT)):
            src = path.read_text(encoding="utf-8")
            with self.subTest(ship=name):
                for bad in FORBIDDEN_LEGACY_SC_EXT_TOKENS:
                    self.assertNotIn(bad, src, f"{name} must NOT use legacy procedural stamping '{bad}'!")
                self.assertIn("get_varda_aurelian_heavy_bespoke_part_mesh(", src)

    def test_engineered_zones_cover_all_bespoke_placements(self) -> None:
        for name, expected_zones, zones, placements in (
            ("nightjar_v7", 4, nj7.NIGHTJAR_V7_ENGINEERED_ZONES, nj7.NIGHTJAR_V7_BESPOKE_PLACEMENTS),
            ("foundry_v7", 5, fnd7.FOUNDRY_V7_ENGINEERED_ZONES, fnd7.FOUNDRY_V7_BESPOKE_PLACEMENTS),
        ):
            with self.subTest(ship=name):
                self.assertEqual(len(zones), expected_zones)
                valid_zones = {z["zone"] for z in zones}
                used_zones: set[str] = set()
                for p in placements:
                    self.assertIn(p["zone"], valid_zones)
                    self.assertIn(p["part_id"], kit7h.BESPOKE_KIT_SPECS)
                    used_zones.add(p["zone"])
                self.assertEqual(used_zones, valid_zones, f"{name} has an empty engineered zone!")


class TestV7HeavyMaterialsZeroClearcoatAndNoOrangeNoOlive(unittest.TestCase):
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
            if "_emi_" not in slot.lower():
                self.assertNotIn(
                    "MI_Emissive_", mi, f"{culture}: non-emissive slot '{slot}' accidentally mapped to emissive ({mi})!"
                )
            resolved[slot] = mi
        return resolved

    def test_all_heavy_kit_nightjar_and_foundry_slots_map_cleanly_in_ue58(self) -> None:
        kit_res = self._audit_material_list(
            kit7h.get_v7_bespoke_kit_material_slots(), "varda_aurelian_heavy_v7_ext"
        )
        self.assertEqual(len(kit_res), 40)
        self.assertTrue(kit_res["va_vdv7_sc_ext_armor_dark"].endswith("/MI_PBR_SCHull_HaveGlassStealth"))
        self.assertTrue(kit_res["va_vdv7_sc_ext_armor_stripe_blue"].endswith("/MI_PBR_SCHull_PolarisBlue"))
        self.assertTrue(kit_res["va_vdv7_sc_ext_greeble_trim"].endswith("/MI_PBR_SCGreeble_Trim"))
        self.assertTrue(kit_res["aw_auv7_sc_ext_armor_light"].endswith("/MI_PBR_SCHull_AurelianChalk"))
        self.assertTrue(kit_res["aw_auv7_sc_ext_greeble_trim"].endswith("/MI_PBR_SCGreeble_Trim"))
        self.assertTrue(kit_res["aw_auv7_sc_ext_pipe_copper"].endswith("/MI_PBR_CopperBrass"))

        nj_res = self._audit_material_list(nj7.get_nightjar_v7_material_slots(), "nightjar_v7")
        self.assertGreaterEqual(len(nj_res), 56)
        self.assertTrue(nj_res["va_nj7_sc_ext_va_hull_stealth_carbon"].endswith("/MI_PBR_SCHull_HaveGlassStealth"))
        self.assertTrue(nj_res["va_nj7_sc_ext_va_hull_obsidian_slate"].endswith("/MI_PBR_SCHull_HaveGlassStealth"))
        self.assertTrue(nj_res["va_nj7_sc_ext_armor_light"].endswith("/MI_PBR_SCHull_ChalkLight"))
        self.assertTrue(nj_res["va_nj7_sc_ext_armor_stripe_blue_cobalt"].endswith("/MI_PBR_SCHull_PolarisBlue"))
        self.assertTrue(nj_res["va_nj7_sc_ext_greeble_trim_ram_dark"].endswith("/MI_PBR_SCGreeble_Trim"))
        self.assertTrue(nj_res["va_nj7_va_nightjar_registry"].endswith("/MI_PBR_SCGreeble_Trim"))
        self.assertTrue(nj_res["va_vdv7_sc_ext_armor_dark"].endswith("/MI_PBR_SCHull_HaveGlassStealth"))

        fnd_res = self._audit_material_list(fnd7.get_foundry_v7_material_slots(), "foundry_v7")
        self.assertGreaterEqual(len(fnd_res), 59)
        self.assertTrue(fnd_res["aw_fnd7_sc_ext_aw_hull_pearl_titanium"].endswith("/MI_PBR_SCHull_AurelianChalk"))
        self.assertTrue(fnd_res["aw_fnd7_sc_ext_aw_hull_battleship_grey"].endswith("/MI_PBR_SCHull_TitaniumSlate"))
        self.assertTrue(fnd_res["aw_fnd7_sc_ext_aw_hull_tactical_charcoal"].endswith("/MI_PBR_SCHull_GunshipDark"))
        self.assertTrue(fnd_res["aw_fnd7_sc_ext_greeble_trim_carbon"].endswith("/MI_PBR_SCGreeble_Trim"))
        self.assertTrue(fnd_res["aw_fnd7_aw_accent_champagne_bronze"].endswith("/MI_PBR_CopperBrass"))
        self.assertTrue(fnd_res["aw_fnd7_aw_foundry_registry"].endswith("/MI_PBR_SCGreeble_Trim"))
        self.assertTrue(fnd_res["aw_auv7_sc_ext_armor_light"].endswith("/MI_PBR_SCHull_AurelianChalk"))
        self.assertTrue(fnd_res["aw_auv7_sc_ext_armor_slate"].endswith("/MI_PBR_SCHull_TitaniumSlate"))
        self.assertTrue(fnd_res["aw_auv7_sc_ext_armor_dark"].endswith("/MI_PBR_SCHull_GunshipDark"))

    def test_zero_clearcoat_and_dead_matte_roughness_enforced_everywhere(self) -> None:
        self.assertEqual(kit7h.BESPOKE_KIT_CONTRACT["coat_weight"], 0.0)
        self.assertEqual(nj7.NIGHTJAR_V7_SPEC["coat_weight"], 0.0)
        self.assertEqual(fnd7.FOUNDRY_V7_SPEC["coat_weight"], 0.0)
        self.assertGreaterEqual(nj7.NIGHTJAR_V7_SPEC["roughness_range"][0], 0.55)
        self.assertLessEqual(nj7.NIGHTJAR_V7_SPEC["roughness_range"][1], 0.80)
        self.assertGreaterEqual(fnd7.FOUNDRY_V7_SPEC["roughness_range"][0], 0.55)
        self.assertLessEqual(fnd7.FOUNDRY_V7_SPEC["roughness_range"][1], 0.80)

        for path in (KIT_SCRIPT, NIGHTJAR_SCRIPT, FOUNDRY_SCRIPT):
            src = path.read_text(encoding="utf-8")
            with self.subTest(script=path.name):
                self.assertIn("enforce_zero_clearcoat_material", src)
                bad_coat = re.findall(r'Coat Weight["\']?\s*\]\s*\.default_value\s*=\s*([0-9.]+)', src)
                for val in bad_coat:
                    self.assertEqual(float(val), 0.0, f"{path.name}: non-zero Coat Weight {val}")
                for rmin in re.findall(r"rough_min\s*=\s*([0-9.]+)", src):
                    if path == KIT_SCRIPT and float(rmin) <= 0.48:
                        # bare machined titanium / aged bronze / chrome piston rods allowed in kit sub-metals
                        continue
                    self.assertGreaterEqual(float(rmin), 0.55, f"{path.name}: glossy hull rough_min={rmin}")


class TestV7HeavyPilotBridgeSightlinesAndInspectionStudio(unittest.TestCase):
    """Audits mathematical pilot & Mining Bridge sightlines + 6-angle brutal inspection studio."""

    def test_nightjar_v7_pilot_sightline_clears_prow_sensor_cheeks_and_dorsal_turret(self) -> None:
        ex, _ey, ez = nj7.PILOT_EYE_POS
        for label, px, pz in nj7.NIGHTJAR_V7_BOW_SIGHTLINE_STATIONS:
            ray_z = ez - (px - ex) * math.tan(math.radians(6.0))
            self.assertLess(
                pz,
                ray_z,
                f"Nightjar V7 {label} (x={px}, z={pz:.3f}) blocks -6 deg pilot ray (ray_z={ray_z:.3f})!",
            )
        # Confirm recessed dorsal stealth turret sits strictly aft of pilot eye!
        turrets = [p for p in nj7.NIGHTJAR_V7_BESPOKE_PLACEMENTS if p["part_id"] == "vdv7_njr_recessed_dorsal_turret_cap"]
        self.assertEqual(len(turrets), 1)
        self.assertLess(turrets[0]["pos"][0], ex - 5.0, "Nightjar V7 dorsal turret must sit well aft of canopy!")

    def test_foundry_v7_mining_bridge_sightline_clears_sill_cowl_and_both_mining_booms(self) -> None:
        ex, _ey, ez = fnd7.BRIDGE_EYE_POS
        # 1. Downward -6 deg ray clears window sill, gantry cross-tie & BOTH mining booms!
        for label, px, pz in fnd7.FOUNDRY_V7_BRIDGE_SIGHTLINE_STATIONS:
            ray_z = ez - (px - ex) * math.tan(math.radians(6.0))
            self.assertLess(
                pz,
                ray_z,
                f"Foundry V7 {label} (x={px}, z={pz:.3f}) blocks -6 deg bridge ray (ray_z={ray_z:.3f})!",
            )

        # 2. Upward +14 deg ray clears panoramic glazing head & bespoke Mining Bridge Cowl base!
        front_glass_x = 24.65
        up_ray_z = ez + (front_glass_x - ex) * math.tan(math.radians(14.0))
        self.assertGreater(
            fnd7.BRIDGE_GLAZING_HEAD_Z,
            up_ray_z,
            f"Foundry V7 glazing head ({fnd7.BRIDGE_GLAZING_HEAD_Z}) blocks +14 deg bridge ray ({up_ray_z:.3f})!",
        )
        cowls = [p for p in fnd7.FOUNDRY_V7_BESPOKE_PLACEMENTS if p["part_id"] == "auv7_fnd_cantilever_mining_bridge_cowl"]
        self.assertEqual(len(cowls), 1)
        self.assertGreaterEqual(
            cowls[0]["pos"][2],
            fnd7.BRIDGE_GLAZING_HEAD_Z,
            "Foundry V7 bespoke Mining Bridge cowl must sit strictly ABOVE bridge glazing!",
        )

    def test_both_builders_export_glb_collision_report_cli_flags_and_6_angle_sub240kb_studio(self) -> None:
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
            ("nightjar_v7", NIGHTJAR_SCRIPT, nj7.NIGHTJAR_V7_INSPECTION_RENDERS),
            ("foundry_v7", FOUNDRY_SCRIPT, fnd7.FOUNDRY_V7_INSPECTION_RENDERS),
        ):
            src = path.read_text(encoding="utf-8")
            with self.subTest(ship=ship_id):
                self.assertEqual(set(renders.keys()), required_keys)
                self.assertIn(f'"{ship_id}.glb"', src)
                self.assertIn(f'"{ship_id}_c.glb"', src)
                self.assertIn(f'"{ship_id}_report.json"', src)
                self.assertIn('"--export-kit"', src)
                self.assertIn('"--samples"', src)
                self.assertIn("compose_6up_inspection_sheet(", src)
                self.assertIn("save_jpeg_under_limit(", src)
                self.assertIn("audit_cockpit_sightline(", src)
                limits = [
                    int(m.replace("_", ""))
                    for m in re.findall(r'\("(?:[1-6]_[^"]+|sheet_6up)",\s*[a-zA-Z0-9_]+,\s*(\d+_\d+)\)', src)
                ]
                self.assertEqual(len(limits), 7, f"{ship_id}: expected 6 renders + 6-up sheet size limits, got {limits}")
                for lim in limits:
                    self.assertLess(lim, 240_000, f"{ship_id}: JPEG limit {lim} must be < 240 KB!")


class TestFoundryV7TrackE2ElevatorParity(unittest.TestCase):
    """Validates Foundry V7 canonical Track E2 multi-deck ship elevator (`foundry_main_lift`)."""

    def test_foundry_v7_elevator_matches_spaceshipsystems_cpp_contract(self) -> None:
        cpp_src = SPACE_SHIP_SYSTEMS_CPP.read_text(encoding="utf-8")
        self.assertIn("ParseShipElevators(", cpp_src)
        self.assertIn('TEXT("shaft_id")', cpp_src)

        rep = fnd7.build_foundry_v7_report_dict()
        elevs = rep.get("elevators", [])
        self.assertEqual(len(elevs), 1)
        ev = elevs[0]

        self.assertEqual(ev["shaft_id"], "foundry_main_lift")
        self.assertEqual(ev["domain"], "ship")
        self.assertEqual(ev["stops_z_m"], [0.0, 4.2])
        self.assertAlmostEqual(float(ev["speed_mps"]), 2.8, places=3)
        self.assertEqual(
            ev["cab_ue_static_mesh"],
            "/Game/Art/Modular/OutpostInteriorMilitaryKit/SM_oim_elevator_cab_interactive.SM_oim_elevator_cab_interactive",
        )

        cab_pos = _parse_cpp_point(ev.get("cab_pos"))
        cab_size = _parse_cpp_point(ev.get("cab_size_m"))
        self.assertIsNotNone(cab_pos)
        self.assertIsNotNone(cab_size)
        assert cab_pos is not None and cab_size is not None
        self.assertAlmostEqual(cab_pos[2], 0.0, places=3)
        self.assertGreaterEqual(cab_size[0], 2.0)
        self.assertGreaterEqual(cab_size[1], 2.0)
        self.assertGreaterEqual(cab_size[2], 2.4)

        stops = ev.get("stops", [])
        panels = ev.get("call_panels", [])
        self.assertEqual(len(stops), 2)
        self.assertEqual(len(panels), 2)
        for idx, (st, cp) in enumerate(zip(stops, panels)):
            self.assertEqual(int(st["floor_idx"]), idx)
            self.assertEqual(int(cp["floor_idx"]), idx)
            ppos = _parse_cpp_point(cp.get("pos"))
            self.assertIsNotNone(ppos)
            assert ppos is not None
            self.assertAlmostEqual(ppos[2], float(st["z_m"]) + 1.38, places=3)
            facing = _parse_cpp_point(cp.get("facing"))
            self.assertIsNotNone(facing)
            assert facing is not None
            self.assertAlmostEqual(math.hypot(facing[0], facing[1]), 1.0, places=3)

        self.assertGreaterEqual(len(ev.get("walk_links", [])), 3)
        fnd_src = FOUNDRY_SCRIPT.read_text(encoding="utf-8")
        self.assertIn("foundry_main_lift", fnd_src)
        self.assertIn("ELEVATOR_SHAFT_BL_XY", fnd_src)


class TestV7HeavyReportsESpaceBayCppParityAndWalkBFS(unittest.TestCase):
    """Validates Nightjar V7 & Foundry V7 reports against C++ ESpaceBay, KindOf() & walk_graph BFS."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.enum_vals = _parse_espace_bay_enum()
        cls.cpp_kindof = set(_parse_cpp_kindof_names())
        cls.reports = {
            "nightjar_v7": nj7.build_nightjar_v7_report_dict(),
            "foundry_v7": fnd7.build_foundry_v7_report_dict(),
        }

    def test_espace_bay_cpp_enum_and_kindof_contract(self) -> None:
        self.assertEqual(len(self.enum_vals), 13)
        for req in CORE_REQUIRED_BAYS:
            self.assertIn(req, self.cpp_kindof)

    def test_both_reports_pass_dimensions_cpp_parity_and_walk_graph_bfs(self) -> None:
        nj = self.reports["nightjar_v7"]
        fnd = self.reports["foundry_v7"]

        self.assertEqual(nj["manufacturer"], "Varda Aerospace")
        self.assertEqual(nj["hull_registry"], "NIGHTJAR // VA-719")
        self.assertAlmostEqual(nj["length"], 39.8, delta=0.5)
        self.assertAlmostEqual(nj["width"], 28.1, delta=0.5)
        self.assertAlmostEqual(nj["height"], 8.4, delta=0.4)

        self.assertEqual(fnd["manufacturer"], "Aurelian Works")
        self.assertEqual(fnd["hull_registry"], "FOUNDRY // AW-709")
        self.assertAlmostEqual(fnd["length"], 66.3, delta=0.6)
        self.assertAlmostEqual(fnd["width"], 34.5, delta=0.6)
        self.assertAlmostEqual(fnd["height"], 17.7, delta=0.5)

        for ship_id, rep in self.reports.items():
            with self.subTest(ship=ship_id):
                self.assertEqual(rep["name"], ship_id)
                self.assertEqual(_find_non_finite(rep, ship_id), [])
                self.assertTrue(rep["clearcoat_audit"]["zero_clearcoat_pass"])

                bounds = _parse_cpp_box(rep.get("bounds"))
                self.assertIsNotNone(bounds)
                assert bounds is not None
                (f0, f1), (r0, r1), (u0, u1) = bounds
                self.assertAlmostEqual(f1 - f0, float(rep["length"]), delta=0.05)
                self.assertAlmostEqual(r1 - r0, float(rep["width"]), delta=0.05)
                self.assertAlmostEqual(u1 - u0, float(rep["height"]), delta=0.05)

                comp_names: set[str] = set()
                comp_kinds: set[str] = set()
                for c in rep["components"]:
                    nm = str(c["name"])
                    self.assertNotIn(nm, comp_names, f"{ship_id}: duplicate component '{nm}'")
                    comp_names.add(nm)
                    kd = str(c["kind"])
                    self.assertIn(kd, self.cpp_kindof, f"{ship_id}: unknown C++ ESpaceBay kind '{kd}'")
                    comp_kinds.add(kd)
                for req in CORE_REQUIRED_BAYS:
                    self.assertIn(req, comp_kinds, f"{ship_id}: missing required core ESpaceBay '{req}'")

                self.assertGreaterEqual(len(rep["conduits"]), 5)
                for cd in rep["conduits"]:
                    self.assertIn(cd["from"], comp_names, f"{ship_id}: conduit 'from' unknown: {cd['from']}")
                    self.assertIn(cd["to"], comp_names, f"{ship_id}: conduit 'to' unknown: {cd['to']}")

                self.assertGreaterEqual(len(rep["rooms"]), 4)
                self.assertGreaterEqual(len(rep["doors"]), 4)
                self.assertGreaterEqual(len(rep["stations"]), 4)
                self.assertGreaterEqual(len(rep["turrets"]), 1)
                self.assertGreaterEqual(len(rep["engine_nozzles"]), 2)
                self.assertTrue(
                    _is_walk_graph_connected(rep["walk_graph"]),
                    f"{ship_id}: walk_graph is disconnected!",
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
