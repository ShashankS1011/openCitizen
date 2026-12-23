#!/usr/bin/env python3
"""Offline Verification Suite for Track Q3B-Sculpt Shrike V7 & Bastion V7 Bespoke Exterior Architecture.

Runs 100% offline in pure stdlib Python 3 (ZERO Blender invocation, ZERO AWS GPU calls) to validate:
  1. AST syntax, `py_compile`, Python `symtable` undefined-symbol audit (`0` errors), and Blender 5.2
     API hygiene across `varda_concord_v7_bespoke_kit.py`, `build_shrike_v7.py`, and `build_bastion_v7.py`
     (`0` `BLENDER_EEVEE_NEXT`, `0` `use_auto_smooth`, `0` `calc_normals_split`, `0` `ShaderNodeMixRGB`,
      `0` `ShaderNodeSeparateRGB`, `0` `ShaderNodeCombineRGB`, `0` `vertex_colors`)
  2. 16-part Varda-Concord V7 bespoke exterior kit (`varda_concord_v7_ext`) contract:
     8 Shrike-specific (`vdv7_shr_*`) + 8 Bastion-specific (`cdv7_bst_*`), 4K Herringbone-Torus UV
     projection (`project_herringbone_torus_uvs`), strict `Coat Weight = 0.0`, and 0% overlap with
     `tessel_v7_bespoke_kit` (`tyv7_wyv_*`, `tyv7_hal_*`)
  3. Anti-procedural-stamping gate: confirms Shrike V7 and Bastion V7 use 100% distinct ship-specific
     bespoke assemblies (0% overlap, 0 legacy `sc_ext_*` procedural stamping!) organized into 4 zones
     (Shrike V7) and 5 zones (Bastion V7), and every `place_va(...)` / `place_ty(...)` kit ID exists in
     its real manifest JSON (`varda_aerospace_manifest.json` / `tessel_yards_manifest.json`)
  4. 100% UE 5.8 Material Instance mapping via `import_modular_kits.resolve_material_instance_path()`
     across ALL slots of `varda_concord_v7_ext` (40), `shrike_v7` (56), and `bastion_v7` (55):
     `0` unmapped slots, `0` `MI_PBR_IndustrialAmber` (toy orange), `0` `MI_PBR_OliveArmor` (olive camo)
  5. Strict zero-clearcoat (`Coat Weight = 0.0`) & dead-matte military aerospace roughness (`0.55-0.80`)
  6. Mathematical pilot / Capital Bridge sightline clearance on BOTH Shrike V7 (frameless bubble canopy
     clearing fuselage crown, EOTS prism & downward-raked twin mandibles at `-6 deg`) and Bastion V7
     (starboard armored bridge clearing sill/brow, flight deck & sunken prow railgun barbette)
  7. 6-angle brutal visual inspection studio contract (`6` named JPEGs + labeled `sheet_6up`, `< 240 KB`),
     GLB + collision GLB + report JSON outputs, and `--export-kit` / `--samples` CLI flags
  8. Full `ESpaceBay` C++ parity against `Source/SpaceGame/Public/SpaceItems.h` &
     `Source/SpaceGame/Private/SpaceShipSystems.cpp`, Shrike V7 NO-walkable-interior + hinged S1 bay,
     Bastion V7 full 5-room multi-deck interior + Track E2 `bastion_main_lift` elevator schema &
     100% connected `walk_graph` BFS!

Run:
    python3 -m unittest Tools/tests/test_v7_shrike_bastion_architect.py -v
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
from ships_v7 import build_bastion_v7 as bst7  # noqa: E402
from ships_v7 import build_shrike_v7 as shk7  # noqa: E402
from ships_v7 import tessel_v7_bespoke_kit as tessel_kit7  # noqa: E402
from ships_v7 import varda_concord_v7_bespoke_kit as vc_kit7  # noqa: E402

SHIPS_V7_DIR = REPO_ROOT / "Tools" / "blender" / "ships_v7"
VC_KIT_SCRIPT = SHIPS_V7_DIR / "varda_concord_v7_bespoke_kit.py"
SHRIKE_SCRIPT = SHIPS_V7_DIR / "build_shrike_v7.py"
BASTION_SCRIPT = SHIPS_V7_DIR / "build_bastion_v7.py"

SPACE_ITEMS_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceItems.h"
SPACE_SHIP_SYSTEMS_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShipSystems.cpp"
VA_MANIFEST = REPO_ROOT / "SourceAssets" / "generated" / "ship_kits" / "varda_aerospace" / "varda_aerospace_manifest.json"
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

EXPECTED_SHRIKE_BESPOKE_PARTS: tuple[str, ...] = (
    "vdv7_shr_sawtooth_mandible_intake",
    "vdv7_shr_faceted_chin_cannon_bay",
    "vdv7_shr_hinged_s1_maintenance_deck",
    "vdv7_shr_sawtooth_spine_louver_trough",
    "vdv7_shr_chined_wingroot_strake",
    "vdv7_shr_recessed_elevon_actuator_pod",
    "vdv7_shr_stealth_2d_vector_nozzle",
    "vdv7_shr_dorsal_sensor_eots_prism",
)

EXPECTED_BASTION_BESPOKE_PARTS: tuple[str, ...] = (
    "cdv7_bst_prow_heavy_turret_barbette",
    "cdv7_bst_flightdeck_recessed_catapult_trench",
    "cdv7_bst_starboard_bridge_island_tier",
    "cdv7_bst_flank_ciws_casemate_gallery",
    "cdv7_bst_broadside_hangar_blast_portal",
    "cdv7_bst_dorsal_radiator_spine_bay",
    "cdv7_bst_stern_hex_drive_cowling",
    "cdv7_bst_armored_comms_cic_array",
)

FORBIDDEN_BLENDER52_TOKENS: tuple[str, ...] = (
    "BLENDER_EEVEE_NEXT",
    "use_auto_smooth",
    "calc_normals_split",
    "ShaderNodeMixRGB",
    "ShaderNodeSeparateRGB",
    "ShaderNodeCombineRGB",
    "vertex_colors",
)

FORBIDDEN_LEGACY_SC_EXT_STAMPERS: tuple[str, ...] = (
    "load_sc_ext_glb_mesh",
    "place_sc_greeble_on_surface",
    "build_sc_ext_part",
    "_snap_sc_ext_on_bvh",
    "sc_ext_truss_cutout_bay_4m",
    "sc_ext_stepped_glacis_plate_4m",
    "build_ship_sc_greeble_materials",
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
        ai, bi = int(a), int(b)
        if not (0 <= ai < len(nodes) and 0 <= bi < len(nodes)):
            return False
        adj[ai].append(bi)
        adj[bi].append(ai)
    visited: set[int] = {0}
    q = collections.deque([0])
    while q:
        cur = q.popleft()
        for nxt in adj[cur]:
            if nxt not in visited:
                visited.add(nxt)
                q.append(nxt)
    return len(visited) == len(nodes)


class TestV7ShrikeBastionASTSyntaxAndBlender52Hygiene(unittest.TestCase):
    """Validates py_compile, AST/symtable hygiene, Blender 5.2 APIs, 16 builders & kit manifests."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.files = {
            "kit": VC_KIT_SCRIPT,
            "shrike": SHRIKE_SCRIPT,
            "bastion": BASTION_SCRIPT,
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

    def test_zero_undefined_symbols_across_all_three_scripts(self) -> None:
        """Uses Python symtable to confirm zero undefined global/free symbols inside Blender paths."""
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

    def test_varda_concord_kit_defines_all_16_exact_builders_and_uv_projection(self) -> None:
        self.assertEqual(len(vc_kit7.BESPOKE_PART_ORDER), 16)
        self.assertEqual(tuple(vc_kit7.SHRIKE_BESPOKE_PARTS), EXPECTED_SHRIKE_BESPOKE_PARTS)
        self.assertEqual(tuple(vc_kit7.BASTION_BESPOKE_PARTS), EXPECTED_BASTION_BESPOKE_PARTS)
        self.assertEqual(set(vc_kit7.SHRIKE_BESPOKE_PARTS) & set(vc_kit7.BASTION_BESPOKE_PARTS), set())
        self.assertEqual(vc_kit7.BESPOKE_KIT_CONTRACT["part_count"], 16)
        self.assertEqual(
            vc_kit7.BESPOKE_KIT_CONTRACT["out_dir_rel"],
            "SourceAssets/generated/ship_kits/varda_concord_v7_ext",
        )

        kit_funcs = _collect_defined_funcs(self.trees["kit"])
        for part_id in vc_kit7.BESPOKE_PART_ORDER:
            expected_fn = f"build_{part_id}"
            self.assertIn(
                expected_fn,
                kit_funcs,
                f"varda_concord_v7_bespoke_kit.py missing builder function '{expected_fn}'!",
            )

        # Confirm 4K Herringbone-Torus UV projection is imported & wired across kit, Shrike V7 & Bastion V7
        self.assertIn("project_herringbone_torus_uvs", self.sources["kit"])
        self.assertIn("project_herringbone_torus_uvs(", self.sources["shrike"])
        self.assertIn("project_herringbone_torus_uvs(", self.sources["bastion"])
        self.assertIn("set_v7_warship_atmospheric_sky", kit_funcs)
        self.assertIn("set_v7_warship_atmospheric_sky(", self.sources["bastion"])

    def test_interior_and_s1_kit_part_ids_exist_in_real_manifests(self) -> None:
        va_ids = _load_manifest_part_ids(VA_MANIFEST)
        shrike_va_calls = _collect_call_first_str_args(self.trees["shrike"], {"place_va"})
        self.assertGreaterEqual(
            len(shrike_va_calls),
            6,
            "build_shrike_v7.py must place physicalized Varda Aerospace S1/cockpit modules",
        )
        for pid in shrike_va_calls:
            self.assertIn(pid, va_ids, f"shrike_v7 references unknown Varda Aerospace part '{pid}'")

        ty_ids = _load_manifest_part_ids(TY_MANIFEST)
        bastion_ty_calls = _collect_call_first_str_args(self.trees["bastion"], {"place_ty"})
        self.assertGreaterEqual(
            len(bastion_ty_calls),
            20,
            "build_bastion_v7.py must place rich walkable Tessel Yards interior kit assemblies",
        )
        for pid in bastion_ty_calls:
            self.assertIn(pid, ty_ids, f"bastion_v7 references unknown Tessel Yards part '{pid}'")


class TestV7ShrikeBastionBespokePlacementAndAntiStamping(unittest.TestCase):
    """Anti-procedural-stamping gate: 100% disjoint bespoke assemblies & 0 legacy sc_ext_* stamping."""

    def test_shrike_and_bastion_use_100pct_disjoint_bespoke_assemblies_with_zero_tessel_overlap(self) -> None:
        shk_ids = set(shk7.get_shrike_v7_bespoke_part_ids())
        bst_ids = set(bst7.get_bastion_v7_bespoke_part_ids())
        tessel_ids = set(tessel_kit7.BESPOKE_KIT_SPECS.keys())

        # Shrike V7 uses ALL 8 vdv7_shr_* parts and ZERO cdv7_bst_* or tyv7_* parts
        self.assertEqual(shk_ids, set(vc_kit7.SHRIKE_BESPOKE_PARTS))
        self.assertEqual(shk_ids & set(vc_kit7.BASTION_BESPOKE_PARTS), set())
        self.assertEqual(shk_ids & tessel_ids, set())

        # Bastion V7 uses ALL 8 cdv7_bst_* parts and ZERO vdv7_shr_* or tyv7_* parts
        self.assertEqual(bst_ids, set(vc_kit7.BASTION_BESPOKE_PARTS))
        self.assertEqual(bst_ids & set(vc_kit7.SHRIKE_BESPOKE_PARTS), set())
        self.assertEqual(bst_ids & tessel_ids, set())

        # ZERO overlap between Shrike V7 and Bastion V7, and 32 unique bespoke V7 assemblies total!
        self.assertEqual(shk_ids & bst_ids, set())
        self.assertEqual(len(shk_ids | bst_ids | tessel_ids), 32)

    def test_zero_legacy_sc_ext_procedural_stamping_in_shrike_and_bastion_v7(self) -> None:
        for name, path in (("shrike_v7", SHRIKE_SCRIPT), ("bastion_v7", BASTION_SCRIPT)):
            src = path.read_text(encoding="utf-8")
            with self.subTest(ship=name):
                for bad_fn in FORBIDDEN_LEGACY_SC_EXT_STAMPERS:
                    self.assertNotIn(
                        bad_fn, src, f"{name} must NOT use legacy sc_ext_* stamper '{bad_fn}'!"
                    )
                self.assertIn("get_varda_concord_bespoke_part_mesh(", src)

    def test_engineered_zones_cover_all_bespoke_placements_and_deep_capital_recesses(self) -> None:
        for name, expected_zones, zones, placements, expected_class in (
            ("shrike_v7", 4, shk7.SHRIKE_V7_ENGINEERED_ZONES, shk7.SHRIKE_V7_BESPOKE_PLACEMENTS, "shrike_v7"),
            ("bastion_v7", 5, bst7.BASTION_V7_ENGINEERED_ZONES, bst7.BASTION_V7_BESPOKE_PLACEMENTS, "bastion_v7"),
        ):
            with self.subTest(ship=name):
                self.assertEqual(
                    len(zones), expected_zones, f"{name} must organize exterior detail into {expected_zones} zones"
                )
                valid_zones = {z["zone"] for z in zones}
                used_zones: set[str] = set()
                for p in placements:
                    self.assertIn(p["zone"], valid_zones)
                    self.assertIn(p["part_id"], vc_kit7.BESPOKE_KIT_SPECS)
                    self.assertEqual(
                        vc_kit7.BESPOKE_KIT_SPECS[p["part_id"]]["ship_class"],
                        expected_class,
                        f"{name} placed wrong-ship bespoke part '{p['part_id']}'!",
                    )
                    used_zones.add(p["zone"])
                self.assertEqual(used_zones, valid_zones, f"{name} has an empty engineered zone!")

        # Bastion V7 capital radiator canyon recess depth >= 0.55 m
        rad_spec = vc_kit7.BESPOKE_KIT_SPECS["cdv7_bst_dorsal_radiator_spine_bay"]
        self.assertGreaterEqual(rad_spec["dims"][2], 0.55)
        rad_zone = [
            z for z in bst7.BASTION_V7_ENGINEERED_ZONES if "cdv7_bst_dorsal_radiator_spine_bay" in z["bespoke_parts"]
        ][0]
        self.assertGreaterEqual(rad_zone["recess_depth_m"], 0.55)


class TestV7ShrikeBastionMaterialsZeroClearcoat(unittest.TestCase):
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

    def test_all_varda_concord_kit_shrike_and_bastion_slots_map_cleanly_in_ue58(self) -> None:
        # 1. All 40 kit slots (`20 vdv7_sc_ext_*` + `20 cdv7_sc_ext_*`)
        kit_res = self._audit_material_list(
            vc_kit7.get_v7_bespoke_kit_material_slots(), "varda_concord_v7_ext"
        )
        self.assertEqual(len(kit_res), 40)
        self.assertEqual(len(vc_kit7.get_varda_v7_kit_material_slots()), 20)
        self.assertEqual(len(vc_kit7.get_concord_v7_kit_material_slots()), 20)
        self.assertTrue(kit_res["vdv7_sc_ext_armor_dark"].endswith("/MI_PBR_SCHull_HaveGlassStealth"))
        self.assertTrue(kit_res["vdv7_sc_ext_greeble_trim"].endswith("/MI_PBR_SCGreeble_Trim"))
        self.assertTrue(kit_res["cdv7_sc_ext_armor_light"].endswith("/MI_PBR_SCHull_ChalkLight"))
        self.assertTrue(kit_res["cdv7_sc_ext_armor_stripe_blue"].endswith("/MI_PBR_SCHull_PolarisBlue"))
        self.assertTrue(kit_res["cdv7_sc_ext_greeble_trim"].endswith("/MI_PBR_SCGreeble_Trim"))

        # 2. All Shrike V7 slots (56 slots — Varda Have-Glass V Stealth palette!)
        shk_res = self._audit_material_list(shk7.get_shrike_v7_material_slots(), "shrike_v7")
        self.assertGreaterEqual(len(shk_res), 56)
        self.assertTrue(shk_res["SHK7_sc_ext_ty_hull_gunmetal"].endswith("/MI_PBR_SCHull_HaveGlassStealth"))
        self.assertTrue(shk_res["SHK7_sc_ext_ty_hull_slate"].endswith("/MI_PBR_SCHull_HaveGlassStealth"))
        self.assertTrue(shk_res["vdv7_sc_ext_armor_dark"].endswith("/MI_PBR_SCHull_HaveGlassStealth"))
        self.assertTrue(shk_res["SHK7_sc_ext_ty_hull_ceramic_white"].endswith("/MI_PBR_SCHull_ChalkLight"))
        self.assertTrue(shk_res["SHK7_sc_ext_greeble_trim_carbon"].endswith("/MI_PBR_SCGreeble_Trim"))

        # 3. All Bastion V7 slots (55 slots — Concord Gunship Dark + Titanium Slate + Chalk + Polaris Blue!)
        bst_res = self._audit_material_list(bst7.get_bastion_v7_material_slots(), "bastion_v7")
        self.assertGreaterEqual(len(bst_res), 55)
        self.assertTrue(bst_res["cdv7_sc_ext_armor_dark"].endswith("/MI_PBR_SCHull_GunshipDark"))
        self.assertTrue(bst_res["cdv7_sc_ext_armor_slate"].endswith("/MI_PBR_SCHull_TitaniumSlate"))
        self.assertTrue(bst_res["cdv7_sc_ext_armor_light"].endswith("/MI_PBR_SCHull_ChalkLight"))
        self.assertTrue(bst_res["cdv7_sc_ext_armor_stripe_blue"].endswith("/MI_PBR_SCHull_PolarisBlue"))
        self.assertTrue(bst_res["cdv7_sc_ext_greeble_trim"].endswith("/MI_PBR_SCGreeble_Trim"))
        self.assertTrue(bst_res["BST7_sc_ext_ty_hull_gunmetal"].endswith("/MI_PBR_SCHull_GunshipDark"))
        self.assertTrue(bst_res["BST7_sc_ext_ty_hull_slate"].endswith("/MI_PBR_SCHull_TitaniumSlate"))
        self.assertTrue(bst_res["BST7_sc_ext_ty_hull_ceramic_white"].endswith("/MI_PBR_SCHull_ChalkLight"))
        self.assertTrue(bst_res["BST7_sc_ext_ty_hull_accent_amber"].endswith("/MI_PBR_SCHull_PolarisBlue"))
        self.assertTrue(bst_res["BST7_sc_ext_greeble_trim_carbon"].endswith("/MI_PBR_SCGreeble_Trim"))
        self.assertTrue(bst_res["BST7_ty_ship_registry"].endswith("/MI_PBR_SCGreeble_Trim"))

    def test_zero_clearcoat_and_dead_matte_armor_roughness_enforced_everywhere(self) -> None:
        self.assertEqual(vc_kit7.BESPOKE_KIT_CONTRACT["coat_weight"], 0.0)
        self.assertEqual(shk7.SHRIKE_V7_SPEC["coat_weight"], 0.0)
        self.assertEqual(bst7.BASTION_V7_SPEC["coat_weight"], 0.0)

        for path in (VC_KIT_SCRIPT, SHRIKE_SCRIPT, BASTION_SCRIPT):
            src = path.read_text(encoding="utf-8")
            with self.subTest(script=path.name):
                self.assertIn("enforce_zero_clearcoat_material", src)
                coat_vals = re.findall(
                    r'(?:Coat Weight|Clearcoat)["\']?\s*\]\s*\.default_value\s*=\s*([0-9.]+)', src
                )
                for val in coat_vals:
                    self.assertEqual(float(val), 0.0, f"{path.name}: non-zero Coat Weight {val}!")
                for rmin in re.findall(r"rough_min\s*=\s*([0-9.]+)", src):
                    if path == VC_KIT_SCRIPT and float(rmin) <= 0.48:
                        # Bare machined titanium / copper / chrome piston sub-metals allowed in kit
                        continue
                    self.assertGreaterEqual(
                        float(rmin), 0.55, f"{path.name}: overly glossy hull rough_min={rmin} (< 0.55)"
                    )


class TestV7ShrikeBastionSightlineAndInspectionStudio(unittest.TestCase):
    """Audits mathematical pilot & Capital Bridge sightlines + 6-angle < 240 KB studio + CLI."""

    def test_shrike_v7_pilot_sightline_clears_crown_eots_and_mandibles_at_minus_6_deg(self) -> None:
        ex, _ey, ez = shk7.PILOT_EYE_POS

        # 1. Forward opaque cockpit structures ahead of open bubble canopy (bow hoop + nose bulkhead)
        #    Note: Cockpit tub is open on top from X=-0.60..+4.15 under the frameless bubble canopy!
        for label, fx, fz in (
            ("forward_canopy_bow_hoop", 4.06, 0.68 + 0.022),
            ("forward_nose_bulkhead",   4.22, 0.34 + 0.090),
            ("cockpit_sill_x2_40",      2.40, shk7._shrike_v7_half_profile(2.40)[3][1]),
            ("cockpit_sill_x3_65",      3.65, shk7._shrike_v7_half_profile(3.65)[3][1]),
        ):
            ray_z = ez - (fx - ex) * math.tan(math.radians(6.0))
            self.assertLess(
                fz,
                ray_z,
                f"Shrike V7 {label} at x={fx:.2f} (z={fz:.3f}) blocks -6 deg ray (ray_z={ray_z:.3f})!",
            )

        # 2. Recessed nose EOTS prism strictly below -6 deg downward sightline
        eots_pl = [p for p in shk7.SHRIKE_V7_BESPOKE_PLACEMENTS if p["part_id"] == "vdv7_shr_dorsal_sensor_eots_prism"][0]
        eots_x = float(eots_pl["pos"][0])
        eots_z_top = float(eots_pl["pos"][2]) + vc_kit7.BESPOKE_KIT_SPECS["vdv7_shr_dorsal_sensor_eots_prism"]["dims"][2] * float(eots_pl["scale"][2])
        eots_ray_z = ez - (eots_x - ex) * math.tan(math.radians(6.0))
        self.assertLess(
            eots_z_top,
            eots_ray_z,
            f"Shrike V7 EOTS prism (x={eots_x:.2f}, z_top={eots_z_top:.3f}) blocks -6 deg ray ({eots_ray_z:.3f})!",
        )

        # 3. Every downward-raked mandible station (+ 0.03 m shingle plate thickness) clears -6 deg ray!
        stations = shk7.MANDIBLE_STATIONS
        for i in range(len(stations) - 1):
            self.assertLess(stations[i][0], stations[i + 1][0])
            self.assertGreaterEqual(
                stations[i][5],
                stations[i + 1][5],
                f"Shrike V7 mandible rose forward between x={stations[i][0]} and x={stations[i + 1][0]}!",
            )
        for x, _yi, _yo, _zb, _zmo, zto, zti in stations:
            z_peak = max(zto, zti) + 0.030
            ray_z = ez - (x - ex) * math.tan(math.radians(6.0))
            self.assertLess(
                z_peak,
                ray_z,
                f"Shrike V7 mandible at x={x:.2f} (z_peak={z_peak:.3f}) blocks -6 deg ray (ray_z={ray_z:.3f})!",
            )

        self.assertIn("audit_cockpit_sightline(", SHRIKE_SCRIPT.read_text(encoding="utf-8"))

    def test_bastion_v7_capital_bridge_sightline_clears_sill_brow_deck_and_prow_barbettes(self) -> None:
        ex, ey, ez = bst7.BRIDGE_EYE_POS

        # 1. Windshield sill (X=16.75, Z=16.76) clears -7 deg downward sightline
        sill_x, sill_z = 16.75, 16.76
        sill_ray_down = ez - (sill_x - ex) * math.tan(math.radians(7.0))
        self.assertLess(sill_z, sill_ray_down, "Bastion V7 bridge windshield sill blocks -7 deg downward ray!")

        # 2. Armored bridge brow (X=16.45, Z=19.58) clears +16 deg upward sightline
        brow_x, brow_z = 16.45, 19.58
        brow_ray_up = ez + (brow_x - ex) * math.tan(math.radians(16.0))
        self.assertGreater(brow_z, brow_ray_up, "Bastion V7 armored bridge brow blocks +16 deg upward ray!")

        # 3. Flight deck roof (Z=10.68) clears -7 deg downward sightline across full deck length
        for deck_x in (20.0, 32.0, 48.0):
            ray_down = ez - (deck_x - ex) * math.tan(math.radians(7.0))
            self.assertLess(10.68, ray_down, f"Bastion V7 flight deck blocks -7 deg bridge ray at x={deck_x}!")

        # 4. Sunken starboard prow railgun barbette (+56.0, -15.4) clears -6 deg ray & lies past 35 m clear horizon
        stbd_prow = [p for p in bst7.BASTION_V7_BESPOKE_PLACEMENTS if p["name"] == "prow_railgun_barbette_stbd"][0]
        bx, by, bz = stbd_prow["pos"]
        barb_h = vc_kit7.BESPOKE_KIT_SPECS["cdv7_bst_prow_heavy_turret_barbette"]["dims"][2] * float(stbd_prow["scale"][2])
        barb_top_z = bz + barb_h
        dist_xy = math.hypot(bx - ex, by - ey)
        self.assertGreater(dist_xy, 35.0, "Starboard prow barbette must sit past 35.0 m BVH clear horizon")
        ray_at_barb = ez - (bx - ex) * math.tan(math.radians(6.0))
        self.assertLess(
            barb_top_z,
            ray_at_barb,
            f"Bastion V7 prow barbette (z_top={barb_top_z:.2f}) blocks -6 deg bridge ray ({ray_at_barb:.2f})!",
        )

        self.assertIn("audit_pilot_sightline(", BASTION_SCRIPT.read_text(encoding="utf-8"))

    def test_both_builders_export_glb_collision_report_sub240kb_studio_and_cli_flags(self) -> None:
        for ship_id, path, renders in (
            ("shrike_v7", SHRIKE_SCRIPT, shk7.SHRIKE_V7_INSPECTION_RENDERS),
            ("bastion_v7", BASTION_SCRIPT, bst7.BASTION_V7_INSPECTION_RENDERS),
        ):
            src = path.read_text(encoding="utf-8")
            with self.subTest(ship=ship_id):
                self.assertEqual(len(renders), 7)
                self.assertIn("sheet_6up", renders)
                numbered = [k for k in renders if re.match(r"^[1-6]_", k)]
                self.assertEqual(len(numbered), 6)
                self.assertIn(f'"{ship_id}.glb"', src)
                self.assertIn(f'"{ship_id}_c.glb"', src)
                self.assertIn(f'"{ship_id}_report.json"', src)
                self.assertIn("compose_6up_inspection_sheet(", src)
                self.assertIn("save_jpeg_under_limit(", src)
                self.assertIn('"--export-kit"', src)
                self.assertIn('"--samples"', src)
                limits = [
                    int(m.replace("_", ""))
                    for m in re.findall(r'\("(?:[1-6]_[^"]+|sheet_6up)",\s*[a-zA-Z0-9_]+,\s*(\d+_\d+)\)', src)
                ]
                self.assertEqual(
                    len(limits), 7, f"{ship_id}: expected 6 renders + 6-up sheet byte limits, got {limits}"
                )
                for lim in limits:
                    self.assertLess(lim, 240_000, f"{ship_id}: JPEG byte limit {lim} must be < 240 KB!")


class TestV7ShrikeBastionCppParityElevatorAndWalkGraph(unittest.TestCase):
    """Validates C++ ESpaceBay parity, Shrike S1 bay/no-interior & Bastion multi-deck elevator + walk_graph."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.enum_vals = _parse_espace_bay_enum()
        cls.cpp_kindof = set(_parse_cpp_kindof_names())

    def test_espace_bay_cpp_enum_and_kindof_contract(self) -> None:
        self.assertEqual(len(self.enum_vals), 13)
        for req in CORE_REQUIRED_BAYS:
            self.assertIn(req, self.cpp_kindof)

    def test_shrike_v7_report_cpp_parity_no_walkable_interior_and_hinged_s1_bay(self) -> None:
        rep = shk7.build_shrike_v7_report_dict()
        self.assertEqual(rep["name"], "shrike_v7")
        self.assertEqual(rep["hull_registry"], "SHRIKE // VA-701")
        self.assertEqual(rep["manufacturer"], "Varda Aerospace")
        self.assertEqual(rep["class"], "fighter")
        self.assertEqual(_find_non_finite(rep), [])
        self.assertTrue(rep["clearcoat_audit"]["zero_clearcoat_pass"])
        self.assertEqual(rep["cockpit_sightline_audit"]["clear_pct"], 100.0)

        # Target fighter dimensions (~16.5 m L x 15.6 m W x 3.85 m H; blunt jaws since 2026-12)
        self.assertAlmostEqual(rep["length"], 16.5, delta=0.4)
        self.assertAlmostEqual(rep["width"], 15.6, delta=0.4)
        self.assertAlmostEqual(rep["height"], 3.85, delta=0.2)

        # Tiny stealth interceptor: NO walkable interior, single seat, hinged S1 service bay!
        self.assertFalse(rep["walkable_interior"])
        self.assertEqual(rep["rooms"], [])
        self.assertEqual(rep["seats"], 1)
        part_names = {p["name"] for p in rep["parts"]}
        self.assertIn("service_hatch_port", part_names)
        self.assertIn("ladder", part_names)
        self.assertTrue({"gear_nose", "gear_port", "gear_stbd"}.issubset(part_names))
        self.assertEqual(len(rep["guns"]), 4)
        self.assertEqual(len(rep["engine_nozzles"]), 2)

        # Full C++ ESpaceBay KindOf() parity + valid conduits
        comp_kinds = {c["kind"] for c in rep["components"]}
        for kind in comp_kinds:
            self.assertIn(kind, self.cpp_kindof, f"shrike_v7: unknown C++ ESpaceBay kind '{kind}'")
        for req in CORE_REQUIRED_BAYS:
            self.assertIn(req, comp_kinds, f"shrike_v7: missing core ESpaceBay '{req}'")
        comp_names = {c["name"] for c in rep["components"]}
        self.assertGreaterEqual(len(rep["conduits"]), 5)
        for cd in rep["conduits"]:
            self.assertIn(cd["from"], comp_names)
            self.assertIn(cd["to"], comp_names)

    def test_bastion_v7_report_cpp_parity_multideck_elevator_and_walk_graph_bfs(self) -> None:
        rep = bst7.build_bastion_v7_report_dict()
        self.assertEqual(rep["name"], "bastion_v7")
        self.assertEqual(rep["hull_registry"], "BASTION // CD-701")
        self.assertEqual(rep["manufacturer"], "Concord Naval Yards")
        self.assertEqual(rep["class"], "carrier")
        self.assertEqual(rep["serves_classes"], ["bastion", "citadel"])
        self.assertEqual(_find_non_finite(rep), [])
        self.assertTrue(rep["clearcoat_audit"]["zero_clearcoat_pass"])
        self.assertTrue(rep["sightline_audit"]["pass_100pct_clear"])

        # Target capital carrier dimensions (~156 m L x 77 m W x 43.7 m H)
        self.assertAlmostEqual(rep["length"], 156.0, delta=1.5)
        self.assertAlmostEqual(rep["width"], 77.0, delta=1.5)
        self.assertAlmostEqual(rep["height"], 43.7, delta=1.0)

        # Full walkable 5-room multi-deck interior
        self.assertTrue(rep["walkable_interior"])
        room_names = {r["name"] for r in rep["rooms"]}
        self.assertEqual(room_names, {"hangar", "mess", "medbay", "engineering", "bridge"})
        self.assertGreaterEqual(len(rep["doors"]), 6)
        self.assertGreaterEqual(len(rep["stations"]), 6)
        self.assertEqual(len(rep["engine_nozzles"]), 6)
        self.assertEqual(len(rep["deck_openings"]), 2)

        # Full C++ ESpaceBay KindOf() parity + valid conduits
        comp_kinds = {c["kind"] for c in rep["components"]}
        for kind in comp_kinds:
            self.assertIn(kind, self.cpp_kindof, f"bastion_v7: unknown C++ ESpaceBay kind '{kind}'")
        for req in CORE_REQUIRED_BAYS:
            self.assertIn(req, comp_kinds, f"bastion_v7: missing core ESpaceBay '{req}'")
        comp_names = {c["name"] for c in rep["components"]}
        self.assertGreaterEqual(len(rep["conduits"]), 6)
        for cd in rep["conduits"]:
            self.assertIn(cd["from"], comp_names)
            self.assertIn(cd["to"], comp_names)

        # Canonical Track E2 multi-deck ship elevator (`bastion_main_lift`) matching SpaceShipSystems.cpp!
        elevators = rep["elevators"]
        self.assertEqual(len(elevators), 1)
        ev = elevators[0]
        self.assertEqual(ev["shaft_id"], "bastion_main_lift")
        self.assertEqual(ev["domain"], "ship")
        self.assertGreaterEqual(float(ev["speed_mps"]), 0.5)
        self.assertTrue(ev["cab_ue_static_mesh"].startswith("/Game/Art/"))
        self.assertEqual(len(ev["cab_size_m"]), 3)
        self.assertGreaterEqual(ev["cab_size_m"][0], 1.0)
        self.assertGreaterEqual(ev["cab_size_m"][1], 1.0)
        self.assertGreaterEqual(ev["cab_size_m"][2], 2.0)
        self.assertEqual(ev["stops_z_m"], [0.0, 10.4, 16.2])
        self.assertEqual(len(ev["stops"]), 3)
        self.assertEqual(len(ev["call_panels"]), 3)
        for stop, panel in zip(ev["stops"], ev["call_panels"]):
            self.assertEqual(stop["floor_idx"], panel["floor_idx"])
            self.assertAlmostEqual(panel["pos"][2], stop["z_m"] + 1.38, places=3)
            self.assertEqual(len(stop["portal_pos"]), 3)
            self.assertEqual(len(stop["door_facing"]), 3)
        self.assertGreaterEqual(len(ev["walk_links"]), 5)

        # Verify `walk_graph` covers all 3 decks and is 100% connected via BFS!
        wg = rep["walk_graph"]
        self.assertGreaterEqual(len(wg["nodes"]), 16)
        deck_zs = {round(float(n["at"][2]), 2) for n in wg["nodes"]}
        for required_z in (0.0, 10.4, 16.2):
            self.assertIn(required_z, deck_zs, f"bastion_v7 walk_graph missing deck Z={required_z}")
        self.assertTrue(
            _is_walk_graph_connected(wg),
            "bastion_v7 walk_graph is disconnected across Hangar / Mess / Medbay / Reactor / Bridge!",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
