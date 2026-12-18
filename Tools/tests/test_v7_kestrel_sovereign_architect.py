#!/usr/bin/env python3
"""Offline Verification Suite for Track Q3C-Sculpt — Kestrel V7 & Sovereign V7 Bespoke Architecture.

Runs 100% offline in pure stdlib Python 3 (ZERO Blender invocation, ZERO AWS GPU calls) to validate:
  1. AST syntax, `py_compile`, `symtable` zero-undefined-symbols audit, and Blender 5.2 API hygiene
     across `varda_aurelian_v7_bespoke_kit.py`, `build_kestrel_v7.py`, and `build_sovereign_v7.py`
  2. 16-part Varda & Aurelian V7 bespoke exterior kit (`varda_aurelian_v7_ext`) contract:
     exact 8 Kestrel-specific (`vdv7_kes_*`) + 8 Sovereign-specific (`auv7_sov_*`), 100% disjoint,
     4K Herringbone-Torus UV projection (`cylindrical_wrap=True` on Sovereign vaulted saucer), Coat=0.0
  3. Anti-procedural-stamping gate: proves Kestrel V7 and Sovereign V7 use 100% distinct ship-specific
     bespoke assemblies (0% overlap, 0 legacy `sc_ext_*` procedural stamps!) across 4 engineered zones,
     and every Varda (`va_*`) / Aurelian (`aw_*`) interior & core part exists in its kit manifest
  4. 100% UE 5.8 Material Instance mapping via `import_modular_kits.resolve_material_instance_path()`
     across ALL slots of `varda_aurelian_v7_ext`, `kestrel_v7`, and `sovereign_v7`:
     `0` unmapped slots, `0` `MI_PBR_IndustrialAmber` (toy orange), `0` `MI_PBR_OliveArmor` (olive camo)
  5. Strict zero-clearcoat (`Coat Weight = 0.0`) & dead-matte aerospace roughness (`rough_min >= 0.55`)
  6. Mathematical pilot / offset-bridge sightline clearance (`-6 deg` downward & `+14 deg` upward)
     on BOTH Kestrel V7 (frameless tandem F-22 canopy) and Sovereign V7 (offset starboard bridge brow)
  7. 6-angle brutal visual inspection studio contract (`6` named JPEGs + `sheet_6up`, `< 240 KB`,
     `--export-kit` & `--samples`, visual + `_c.glb` collision + `_report.json`)
  8. Full `ESpaceBay` C++ parity against `Source/SpaceGame/Public/SpaceItems.h` &
     `Source/SpaceGame/Private/SpaceShipSystems.cpp` + walkable interior BFS connectivity!

Run:
    python3 -m unittest Tools/tests/test_v7_kestrel_sovereign_architect.py -v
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
from ships_v7 import build_kestrel_v7 as kes7  # noqa: E402
from ships_v7 import build_sovereign_v7 as sov7  # noqa: E402
from ships_v7 import varda_aurelian_v7_bespoke_kit as vakit7  # noqa: E402

SHIPS_V7_DIR = REPO_ROOT / "Tools" / "blender" / "ships_v7"
KIT_SCRIPT = SHIPS_V7_DIR / "varda_aurelian_v7_bespoke_kit.py"
KESTREL_SCRIPT = SHIPS_V7_DIR / "build_kestrel_v7.py"
SOVEREIGN_SCRIPT = SHIPS_V7_DIR / "build_sovereign_v7.py"

SPACE_ITEMS_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceItems.h"
SPACE_SHIP_SYSTEMS_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShipSystems.cpp"
VA_MANIFEST = REPO_ROOT / "SourceAssets" / "generated" / "ship_kits" / "varda_aerospace" / "varda_aerospace_manifest.json"
AW_MANIFEST = REPO_ROOT / "SourceAssets" / "generated" / "ship_kits" / "aurelian_concord" / "aurelian_concord_manifest.json"

EXPECTED_KESTREL_PARTS: tuple[str, ...] = (
    "vdv7_kes_asymmetric_boom_intake",
    "vdv7_kes_twin_boom_crossbrace_trough",
    "vdv7_kes_heavy_autocannon_chin_pod",
    "vdv7_kes_stealth_missilerack_bay",
    "vdv7_kes_dorsal_thermal_sink_bay",
    "vdv7_kes_canted_tail_stabilizer_root",
    "vdv7_kes_sawtooth_twin_exhaust_trough",
    "vdv7_kes_ew_recon_sensor_cheek",
)

EXPECTED_SOVEREIGN_PARTS: tuple[str, ...] = (
    "auv7_sov_vaulted_saucer_arch_rib",
    "auv7_sov_split_carapace_truss_bay",
    "auv7_sov_offset_bridge_brow_housing",
    "auv7_sov_salvage_keel_gantry_rib",
    "auv7_sov_parabolic_ion_cowling",
    "auv7_sov_radial_docking_airlock_ring",
    "auv7_sov_dorsal_sensor_rotodome_cradle",
    "auv7_sov_defensive_turret_ring",
)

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


class TestV7KestrelSovereignASTAndBlender52Hygiene(unittest.TestCase):
    """Validates py_compile, AST hygiene, zero undefined symbols & Blender 5.2 cleanliness."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.files = {
            "kit": KIT_SCRIPT,
            "kestrel": KESTREL_SCRIPT,
            "sovereign": SOVEREIGN_SCRIPT,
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

    def test_zero_undefined_symbols_across_all_scripts(self) -> None:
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

    def test_bespoke_kit_defines_all_16_exact_builders_and_uv_projection(self) -> None:
        self.assertEqual(len(vakit7.BESPOKE_PART_ORDER), 16)
        self.assertEqual(tuple(vakit7.KESTREL_BESPOKE_PARTS), EXPECTED_KESTREL_PARTS)
        self.assertEqual(tuple(vakit7.SOVEREIGN_BESPOKE_PARTS), EXPECTED_SOVEREIGN_PARTS)
        self.assertEqual(set(vakit7.KESTREL_BESPOKE_PARTS) & set(vakit7.SOVEREIGN_BESPOKE_PARTS), set())

        kit_funcs = _collect_defined_funcs(self.trees["kit"])
        for part_id in vakit7.BESPOKE_PART_ORDER:
            expected_fn = f"build_{part_id}"
            self.assertIn(expected_fn, kit_funcs, f"{KIT_SCRIPT.name} missing builder function '{expected_fn}'")

        # Confirm 4K Herringbone-Torus UV projection + arch wrap on Sovereign V7 & curved arch rib
        self.assertEqual(
            vakit7.BESPOKE_KIT_SPECS["auv7_sov_vaulted_saucer_arch_rib"]["uv_mode"],
            "cylindrical_arch_wrap",
        )
        self.assertIn("project_herringbone_torus_uvs(", self.sources["kit"])
        self.assertIn("project_herringbone_torus_uvs(", self.sources["kestrel"])
        self.assertIn("cylindrical_wrap=True", self.sources["sovereign"])

    def test_interior_kit_part_ids_exist_in_varda_and_aurelian_manifests(self) -> None:
        va_ids = _load_manifest_part_ids(VA_MANIFEST)
        va_calls = _collect_call_first_str_args(self.trees["kestrel"], {"place_va"})
        self.assertGreaterEqual(len(va_calls), 25, "kestrel_v7 must place rich walkable Varda interior & core parts")
        for pid in va_calls:
            self.assertIn(pid, va_ids, f"kestrel_v7 references unknown Varda kit part '{pid}'")

        aw_ids = _load_manifest_part_ids(AW_MANIFEST)
        aw_calls = _collect_call_first_str_args(self.trees["sovereign"], {"place_aw"})
        self.assertGreaterEqual(len(aw_calls), 30, "sovereign_v7 must place rich walkable 2-deck Aurelian interior parts")
        for pid in aw_calls:
            self.assertIn(pid, aw_ids, f"sovereign_v7 references unknown Aurelian kit part '{pid}'")


class TestV7KestrelSovereignBespokePlacementRules(unittest.TestCase):
    """Anti-procedural-stamping gate: proves bespoke ship-specific exteriors with 0 generic sc_ext_* stamps."""

    def test_kestrel_and_sovereign_use_100pct_distinct_ship_specific_bespoke_parts(self) -> None:
        kes_ids = set(kes7.get_kestrel_v7_bespoke_part_ids())
        sov_ids = set(sov7.get_sovereign_v7_bespoke_part_ids())

        # Every Kestrel bespoke part used on Kestrel V7 and ZERO Sovereign parts
        self.assertEqual(kes_ids, set(EXPECTED_KESTREL_PARTS))
        self.assertEqual(kes_ids & set(EXPECTED_SOVEREIGN_PARTS), set())

        # Every Sovereign bespoke part used on Sovereign V7 and ZERO Kestrel parts
        self.assertEqual(sov_ids, set(EXPECTED_SOVEREIGN_PARTS))
        self.assertEqual(sov_ids & set(EXPECTED_KESTREL_PARTS), set())

        # 100% disjoint between Kestrel V7 and Sovereign V7!
        self.assertEqual(kes_ids & sov_ids, set(), "Kestrel V7 and Sovereign V7 must NOT share exterior stamps!")

    def test_zero_legacy_sc_ext_procedural_stamping_in_v7_builders(self) -> None:
        forbidden_stamping = (
            "load_sc_ext_glb_mesh",
            "place_sc_greeble_on_surface",
            "snap_sc_ext_on_bvh",
            "sc_ext_truss_cutout_bay_4m",
            "sc_ext_stepped_glacis_plate_4m",
            "sc_ext_dorsal_pipe_trench_4m",
            "sc_ext_cooling_slit_trench_4m",
            "sc_ext_rcs_quad_cluster_1m",
            "sc_ext_vent_exhaust_grille_2m",
        )
        for name, path in (("kestrel_v7", KESTREL_SCRIPT), ("sovereign_v7", SOVEREIGN_SCRIPT)):
            src = path.read_text(encoding="utf-8")
            with self.subTest(ship=name):
                for bad in forbidden_stamping:
                    self.assertNotIn(bad, src, f"{name} must not perform legacy procedural stamping '{bad}'!")
                self.assertIn("get_varda_aurelian_bespoke_part_mesh(", src)

    def test_engineered_zones_cover_all_bespoke_placements_and_recess_depths(self) -> None:
        for name, zones, placements in (
            ("kestrel_v7", kes7.KESTREL_V7_ENGINEERED_ZONES, kes7.KESTREL_V7_BESPOKE_PLACEMENTS),
            ("sovereign_v7", sov7.SOVEREIGN_V7_ENGINEERED_ZONES, sov7.SOVEREIGN_V7_BESPOKE_PLACEMENTS),
        ):
            with self.subTest(ship=name):
                self.assertEqual(len(zones), 4, f"{name} must organize exterior detail into 4 engineered zones")
                valid_zones = {z["zone"] for z in zones}
                used_zones = set()
                for p in placements:
                    self.assertIn(p["zone"], valid_zones)
                    self.assertIn(p["part_id"], vakit7.BESPOKE_KIT_SPECS)
                    used_zones.add(p["zone"])
                self.assertEqual(used_zones, valid_zones, f"{name} has an empty engineered zone!")

        # Verify Sovereign's split curved carapace zone uses >= 0.30 m genuine recess depth
        saucer_zone = sov7.SOVEREIGN_V7_ENGINEERED_ZONES[0]
        self.assertGreaterEqual(saucer_zone["recess_depth_m"], 0.30)


class TestV7KestrelSovereignMaterialsAndZeroClearcoat(unittest.TestCase):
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

    def test_all_kit_kestrel_and_sovereign_slots_map_cleanly_in_ue58(self) -> None:
        # 1. All 40 Varda + Aurelian kit slots
        kit_res = self._audit_material_list(vakit7.get_v7_bespoke_kit_material_slots(), "varda_aurelian_v7_ext")
        self.assertEqual(len(kit_res), 40)
        self.assertTrue(kit_res["vdv7_sc_ext_armor_dark"].endswith("/MI_PBR_SCHull_HaveGlassStealth"))
        self.assertTrue(kit_res["vdv7_sc_ext_armor_stripe_blue"].endswith("/MI_PBR_SCHull_PolarisBlue"))
        self.assertTrue(kit_res["vdv7_sc_ext_greeble_trim"].endswith("/MI_PBR_SCGreeble_Trim"))
        self.assertTrue(kit_res["auv7_sc_ext_armor_light"].endswith("/MI_PBR_SCHull_AurelianChalk"))
        self.assertTrue(kit_res["auv7_sc_ext_greeble_trim"].endswith("/MI_PBR_SCGreeble_Trim"))

        # 2. All Kestrel V7 slots under culture="kestrel_v7"
        kes_res = self._audit_material_list(kes7.get_kestrel_v7_material_slots(), "kestrel_v7")
        self.assertGreaterEqual(len(kes_res), 57)
        self.assertTrue(kes_res["KES7_sc_ext_va_hull_stealth_carbon"].endswith("/MI_PBR_SCHull_HaveGlassStealth"))
        self.assertTrue(kes_res["KES7_sc_ext_va_hull_obsidian_slate"].endswith("/MI_PBR_SCHull_HaveGlassStealth"))
        self.assertTrue(kes_res["KES7_ti_sc_ext_armor_light"].endswith("/MI_PBR_SCHull_ChalkLight"))
        self.assertTrue(kes_res["KES7_cobalt_sc_ext_armor_stripe_blue"].endswith("/MI_PBR_SCHull_PolarisBlue"))
        self.assertTrue(kes_res["KES7_mark_sc_ext_armor_stripe_blue"].endswith("/MI_PBR_SCHull_PolarisBlue"))
        self.assertTrue(kes_res["KES7_ram_sc_ext_greeble_trim"].endswith("/MI_PBR_SCGreeble_Trim"))
        self.assertTrue(kes_res["KES7_va_kestrel_registry"].endswith("/MI_PBR_SCGreeble_Trim"))
        self.assertTrue(kes_res["vdv7_sc_ext_armor_dark"].endswith("/MI_PBR_SCHull_HaveGlassStealth"))
        self.assertTrue(kes_res["vdv7_sc_ext_armor_light"].endswith("/MI_PBR_SCHull_ChalkLight"))

        # 3. All Sovereign V7 slots under culture="sovereign_v7"
        sov_res = self._audit_material_list(sov7.get_sovereign_v7_material_slots(), "sovereign_v7")
        self.assertGreaterEqual(len(sov_res), 60)
        self.assertTrue(sov_res["SOV7_sc_ext_aw_hull_pearl_titanium"].endswith("/MI_PBR_SCHull_AurelianChalk"))
        self.assertTrue(sov_res["SOV7_sc_ext_aw_hull_battleship_grey"].endswith("/MI_PBR_SCHull_TitaniumSlate"))
        self.assertTrue(sov_res["SOV7_sc_ext_aw_hull_naval_slate"].endswith("/MI_PBR_SCHull_TitaniumSlate"))
        self.assertTrue(sov_res["SOV7_sc_ext_aw_hull_tactical_charcoal"].endswith("/MI_PBR_SCHull_GunshipDark"))
        self.assertTrue(sov_res["SOV7_carbon_sc_ext_greeble_trim"].endswith("/MI_PBR_SCGreeble_Trim"))
        self.assertTrue(sov_res["SOV7_teal_sc_ext_armor_stripe_blue"].endswith("/MI_PBR_SCHull_PolarisBlue"))
        self.assertTrue(sov_res["SOV7_aw_sovereign_registry"].endswith("/MI_PBR_SCGreeble_Trim"))
        self.assertTrue(sov_res["auv7_sc_ext_armor_light"].endswith("/MI_PBR_SCHull_AurelianChalk"))
        self.assertTrue(sov_res["auv7_sc_ext_armor_slate"].endswith("/MI_PBR_SCHull_TitaniumSlate"))
        self.assertTrue(sov_res["auv7_sc_ext_armor_dark"].endswith("/MI_PBR_SCHull_GunshipDark"))

    def test_zero_clearcoat_and_dead_matte_roughness_enforced_everywhere(self) -> None:
        self.assertEqual(vakit7.BESPOKE_KIT_CONTRACT["coat_weight"], 0.0)
        self.assertEqual(kes7.KESTREL_V7_SPEC["coat_weight"], 0.0)
        self.assertEqual(sov7.SOVEREIGN_V7_SPEC["coat_weight"], 0.0)

        for path in (KIT_SCRIPT, KESTREL_SCRIPT, SOVEREIGN_SCRIPT):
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
                    self.assertGreaterEqual(float(rmin), 0.55, f"{path.name}: glossy hull rough_min={rmin}")


class TestV7KestrelSovereignSightlinesAndInspectionStudio(unittest.TestCase):
    """Audits mathematical pilot & bridge sightline clearance and 6-angle brutal inspection studios."""

    def test_kestrel_v7_pilot_sightline_clears_port_nose_and_windscreen_foot_at_minus_6_deg(self) -> None:
        ex, ey, ez = kes7.PILOT_EYE_POS
        # 1. Every forward Port Nose station crown + flush nose chevron band clears -6 deg downward ray!
        for x, _ylo, _ych, _ysh, _zbel, _zch, _zsh, z_crown in kes7.PORT_NOSE_STATIONS:
            chevron_lift = 0.014 if 13.4 <= x <= 14.9 else 0.0
            ray_z = ez - (x - ex) * math.tan(math.radians(6.0))
            self.assertLess(
                z_crown + chevron_lift,
                ray_z,
                f"Kestrel V7 nose at x={x:.2f} (z={z_crown + chevron_lift:.3f}) blocks -6 deg ray ({ray_z:.3f})!",
            )

        # 2. Forward canopy windscreen foot seal sits strictly below -6 deg downward ray!
        foot = kes7.CANOPY_STATIONS[-1]
        fx, fz = foot[0], foot[7] + 0.024
        foot_ray_z = ez - (fx - ex) * math.tan(math.radians(6.0))
        self.assertLess(fz, foot_ray_z, f"Kestrel V7 windscreen foot ({fz:.3f}) blocks -6 deg ray ({foot_ray_z:.3f})!")

        # 3. ZERO bespoke vdv7_kes_* exterior placements intrude into pilot's forward sightline cone!
        for p in kes7.KESTREL_V7_BESPOKE_PLACEMENTS:
            px, py, pz = p["pos"]
            if px > ex - 0.5 and abs(py - ey) < 2.2:
                self.fail(f"Kestrel V7 bespoke part '{p['name']}' intrudes into Port Boom pilot sightline corridor!")

    def test_sovereign_v7_offset_bridge_sightline_clears_minus_6_and_plus_14_deg_and_brow_housing(self) -> None:
        ex, ey, ez = sov7.BRIDGE_EYE_POS
        # 1. Every forward Bridge Chin sill strictly BELOW -6 deg downward sightline!
        for x, _yo, _yi, z_sill in sov7.BRIDGE_CHIN_STATIONS:
            if x <= ex:
                continue
            ray_down_z = ez - (x - ex) * math.tan(math.radians(6.0))
            self.assertLess(
                z_sill,
                ray_down_z,
                f"Sovereign V7 bridge chin at x={x:.2f} (z={z_sill:.3f}) blocks -6 deg ray ({ray_down_z:.3f})!",
            )

        # 2. Every forward Bridge Roof underside strictly ABOVE +14 deg upward sightline!
        for x, _yo, _yi, z_under, _zc in sov7.BRIDGE_ROOF_STATIONS:
            if x <= ex:
                continue
            ray_up_z = ez + (x - ex) * math.tan(math.radians(14.0))
            self.assertGreater(
                z_under,
                ray_up_z,
                f"Sovereign V7 bridge roof brow at x={x:.2f} (z={z_under:.3f}) blocks +14 deg ray ({ray_up_z:.3f})!",
            )

        # 3. Bespoke `auv7_sov_offset_bridge_brow_housing` rests strictly ABOVE bridge roof underside!
        brow_parts = [
            p for p in sov7.SOVEREIGN_V7_BESPOKE_PLACEMENTS if p["part_id"] == "auv7_sov_offset_bridge_brow_housing"
        ]
        self.assertEqual(len(brow_parts), 1)
        bx, by, bz = brow_parts[0]["pos"]
        self.assertAlmostEqual(by, ey, places=2)
        self.assertGreater(bz, 7.20, "Sovereign V7 bridge brow housing must sit strictly above panoramic bridge roof!")
        self.assertLess(bx + 3.2 * brow_parts[0]["scale"][0], 23.3, "Bridge brow housing must not overhang past bridge tip!")

    def test_both_builders_export_glb_collision_report_cli_flags_and_sub240kb_studio(self) -> None:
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
            ("kestrel_v7", KESTREL_SCRIPT, kes7.KESTREL_V7_INSPECTION_RENDERS),
            ("sovereign_v7", SOVEREIGN_SCRIPT, sov7.SOVEREIGN_V7_INSPECTION_RENDERS),
        ):
            src = path.read_text(encoding="utf-8")
            with self.subTest(ship=ship_id):
                self.assertEqual(set(renders.keys()), required_keys)
                self.assertIn(f'"{ship_id}.glb"', src)
                self.assertIn(f'"{ship_id}_c.glb"', src)
                self.assertIn(f'"{ship_id}_report.json"', src)
                self.assertIn("--export-kit", src)
                self.assertIn("--samples", src)
                self.assertIn("compose_6up_inspection_sheet(", src)
                self.assertIn("save_jpeg_under_limit(", src)
                limits = [
                    int(m.replace("_", ""))
                    for m in re.findall(r'\("(?:[1-6]_[^"]+|sheet_6up)",\s*[a-zA-Z0-9_]+,\s*(\d+_\d+)\)', src)
                ]
                self.assertEqual(len(limits), 7, f"{ship_id}: expected 6 renders + 6-up sheet size limits, got {limits}")
                for lim in limits:
                    self.assertLess(lim, 240_000, f"{ship_id}: JPEG limit {lim} must be < 240 KB!")


class TestV7KestrelSovereignReportsESpaceBayCppParity(unittest.TestCase):
    """Validates Kestrel V7 & Sovereign V7 report JSON contracts against live C++ ESpaceBay & KindOf()."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.enum_vals = _parse_espace_bay_enum()
        cls.cpp_kindof = set(_parse_cpp_kindof_names())

    def test_espace_bay_cpp_enum_and_kindof_contract(self) -> None:
        self.assertEqual(len(self.enum_vals), 13)
        for req in CORE_REQUIRED_BAYS:
            self.assertIn(req, self.cpp_kindof)

    def test_kestrel_v7_and_sovereign_v7_reports_pass_cpp_parity_and_walk_connectivity(self) -> None:
        cases = (
            ("kestrel_v7", "Varda Aerospace", "KESTREL // VA-711", 34.0, 30.0, 7.4, kes7.build_kestrel_v7_report_dict()),
            ("sovereign_v7", "Aurelian Works", "SOVEREIGN // AW-703", 47.3, 28.4, 15.0, sov7.build_sovereign_v7_report_dict()),
        )
        for ship_id, mfg, reg, exp_l, exp_w, exp_h, rep in cases:
            with self.subTest(ship=ship_id):
                self.assertEqual(rep["name"], ship_id)
                self.assertEqual(rep["manufacturer"], mfg)
                self.assertEqual(rep["hull_registry"], reg)
                self.assertAlmostEqual(rep["length"], exp_l, delta=0.5)
                self.assertAlmostEqual(rep["width"], exp_w, delta=0.5)
                self.assertAlmostEqual(rep["height"], exp_h, delta=0.5)
                self.assertEqual(_find_non_finite(rep), [])
                self.assertTrue(rep["clearcoat_audit"]["zero_clearcoat_pass"])
                self.assertTrue(rep["cockpit_sightline_audit"]["center_cone_clear"])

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
                self.assertGreaterEqual(len(rep["engine_nozzles"]), 2)
                self.assertTrue(
                    _is_walk_graph_connected(rep["walk_graph"]),
                    f"{ship_id}: walk_graph is disconnected!",
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
