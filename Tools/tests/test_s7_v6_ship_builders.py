#!/usr/bin/env python3
"""Offline Verification Suite for Track S7 V6 Fleet Expansion (#7 Nightjar V6 & #8 Foundry V6).

Runs 100% offline in pure stdlib Python 3 (ZERO Blender invocation, ZERO AWS GPU calls) to validate:
  1. AST syntax & Blender 5.2 API hygiene across build_nightjar_v6.py, build_foundry_v6.py, compose_s7_sheet.py
  2. Exact manifest existence for every referenced `sc_ext_*`, `va_*`, and `aw_*` kit part ID
  3. 100% UE 5.8 Material Instance mapping via `import_modular_kits.resolve_material_instance_path()`
     (0 unmapped, 0 `MI_PBR_IndustrialAmber` toy orange, 0 `MI_PBR_OliveArmor` olive camo)
  4. Strict zero-clearcoat (`Coat Weight = 0.0`) & matte aerospace roughness enforcement
  5. Permanent Flush & Recessed Relief Law (Nightjar 0.18-0.24 m & Foundry 0.28-0.38 m pockets +
     compressed surface overlay Z-ratios) and mathematical pilot/bridge sightline cone clearance
  6. Canonical Track E2 multi-deck `elevators[]` JSON schema on Foundry V6 (`foundry_main_lift`,
     stops 0.0/4.2 m, call_panels at z+1.38 m, `SM_oim_elevator_cab_interactive`)
  7. Full `ESpaceBay` C++ parity (all 9 core bays present & mapped in `SpaceShipSystems.cpp::KindOf()`),
     valid conduits, rooms, doors, walk_graph, collision `_c.glb` export & 6-up master sheet contract

Run:
    python3 -m unittest Tools/tests/test_s7_v6_ship_builders.py -v
"""

from __future__ import annotations

import ast
import json
import math
import re
import sys
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
for extra in (
    REPO_ROOT,
    REPO_ROOT / "Tools" / "unreal",
    REPO_ROOT / "Tools" / "blender",
    REPO_ROOT / "Tools" / "blender" / "ships_v6",
):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

import import_modular_kits as imk  # noqa: E402
import build_foundry_v6 as fnd6  # noqa: E402
import build_nightjar_v6 as nj6  # noqa: E402
import compose_s7_sheet as s7sheet  # noqa: E402

SHIPS_V6_TOOLS_DIR = REPO_ROOT / "Tools" / "blender" / "ships_v6"
NIGHTJAR_SCRIPT = SHIPS_V6_TOOLS_DIR / "build_nightjar_v6.py"
FOUNDRY_SCRIPT = SHIPS_V6_TOOLS_DIR / "build_foundry_v6.py"
SHEET_SCRIPT = SHIPS_V6_TOOLS_DIR / "compose_s7_sheet.py"

SPACE_ITEMS_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceItems.h"
SPACE_SHIP_SYSTEMS_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShipSystems.cpp"

EXT_MANIFEST = REPO_ROOT / "SourceAssets" / "generated" / "ship_kits" / "exterior_paneling_kit" / "exterior_paneling_manifest.json"
VA_MANIFEST = REPO_ROOT / "SourceAssets" / "generated" / "ship_kits" / "varda_aerospace" / "varda_aerospace_manifest.json"
AW_MANIFEST = REPO_ROOT / "SourceAssets" / "generated" / "ship_kits" / "aurelian_concord" / "aurelian_concord_manifest.json"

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

FORBIDDEN_BLENDER_LEGACY_TOKENS: tuple[str, ...] = (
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


class TestS7BuildersASTAndBlender52Hygiene(unittest.TestCase):
    """Validates AST/syntax, Blender 5.2 API hygiene, kit part IDs & export contracts."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.ext_ids = _load_manifest_part_ids(EXT_MANIFEST)
        cls.va_ids = _load_manifest_part_ids(VA_MANIFEST)
        cls.aw_ids = _load_manifest_part_ids(AW_MANIFEST)
        cls.scripts = {
            "nightjar": (NIGHTJAR_SCRIPT, NIGHTJAR_SCRIPT.read_text(encoding="utf-8")),
            "foundry": (FOUNDRY_SCRIPT, FOUNDRY_SCRIPT.read_text(encoding="utf-8")),
            "sheet": (SHEET_SCRIPT, SHEET_SCRIPT.read_text(encoding="utf-8")),
        }
        cls.trees = {k: ast.parse(src, filename=str(p)) for k, (p, src) in cls.scripts.items()}

    def test_all_three_scripts_parse_cleanly_and_pass_blender52_hygiene(self) -> None:
        for key, (path, src) in self.scripts.items():
            with self.subTest(script=path.name):
                self.assertIsInstance(self.trees[key], ast.Module)
                for bad_tok in FORBIDDEN_BLENDER_LEGACY_TOKENS:
                    self.assertNotIn(
                        bad_tok,
                        src,
                        f"{path.name} uses deprecated pre-Blender 5.2 API '{bad_tok}'!",
                    )
                # Ensure zero references to old V5/S6 olive camo or toy orange materials
                self.assertNotIn("MI_PBR_IndustrialAmber", src)
                self.assertNotIn("MI_PBR_OliveArmor", src)

    def test_nightjar_kit_and_sc_ext_part_ids_exist_in_manifests(self) -> None:
        tree = self.trees["nightjar"]
        va_calls = _collect_call_first_str_args(tree, {"place_va"})
        sc_calls = _collect_call_first_str_args(tree, {"place_sc_direct", "snap_sc"})
        self.assertGreaterEqual(len(va_calls), 25, "Nightjar V6 must place rich Varda Aerospace modular kit parts")
        self.assertGreaterEqual(len(sc_calls), 20, "Nightjar V6 must place extensive sc_ext_* recessed/flush greebles")
        for pid in va_calls:
            self.assertIn(pid, self.va_ids, f"Nightjar V6 references unknown Varda kit part '{pid}'")
        for pid in sc_calls:
            self.assertIn(pid, self.ext_ids, f"Nightjar V6 references unknown sc_ext_* part '{pid}'")

    def test_foundry_kit_and_sc_ext_part_ids_exist_in_manifests(self) -> None:
        tree = self.trees["foundry"]
        aw_calls = _collect_call_first_str_args(tree, {"place_aw"})
        sc_calls = _collect_call_first_str_args(tree, {"place_sc_direct", "snap_sc"})
        self.assertGreaterEqual(len(aw_calls), 30, "Foundry V6 must place rich Aurelian Works modular kit parts")
        self.assertGreaterEqual(len(sc_calls), 24, "Foundry V6 must place extensive sc_ext_* recessed/flush greebles")
        for pid in aw_calls:
            self.assertIn(pid, self.aw_ids, f"Foundry V6 references unknown Aurelian kit part '{pid}'")
        for pid in sc_calls:
            self.assertIn(pid, self.ext_ids, f"Foundry V6 references unknown sc_ext_* part '{pid}'")

    def test_both_builders_export_visual_glb_collision_glb_report_and_sub240kb_jpegs(self) -> None:
        for key, ship_id in (("nightjar", "nightjar_v6"), ("foundry", "foundry_v6")):
            _path, src = self.scripts[key]
            with self.subTest(ship=ship_id):
                self.assertIn(f'"{ship_id}.glb"', src)
                self.assertIn(f'"{ship_id}_c.glb"', src)
                self.assertIn(f'"{ship_id}_report.json"', src)
                self.assertIn("audit_scene_clearcoat(", src)
                self.assertIn("audit_cockpit_sightline(", src)
                self.assertIn("save_jpeg_under_limit(", src)
                # Ensure all save_jpeg_under_limit max_bytes arguments are strictly < 240_000
                limits = [int(m.replace("_", "")) for m in re.findall(r"max_bytes\s*=\s*([0-9_]+)", src)]
                self.assertGreaterEqual(len(limits), 3, f"{ship_id}: expected 3 proof JPEG saves")
                for lim in limits:
                    self.assertLess(lim, 240_000, f"{ship_id}: proof JPEG max_bytes={lim} must be < 240 KB")


class TestS7MaterialsAndZeroClearcoat(unittest.TestCase):
    """Validates UE 5.8 MI mapping (0 unmapped, 0 orange, 0 olive) & strict Coat Weight = 0.0."""

    def test_nightjar_all_materials_map_cleanly_with_zero_orange_zero_olive(self) -> None:
        slots = nj6.get_nightjar_v6_material_slots()
        self.assertGreaterEqual(len(slots), 50)
        for slot in slots:
            mi = imk.resolve_material_instance_path(
                slot, culture="nightjar_v6", default_mi=imk.UNMAPPED_SENTINEL
            )
            self.assertNotEqual(mi, imk.UNMAPPED_SENTINEL, f"nightjar_v6: unmapped slot '{slot}'")
            self.assertNotIn("MI_PBR_IndustrialAmber", mi, f"nightjar_v6: slot '{slot}' mapped to toy orange ({mi})")
            self.assertNotIn("MI_PBR_OliveArmor", mi, f"nightjar_v6: slot '{slot}' mapped to olive camo ({mi})")

        # Manufacturer-authentic Varda Have-Glass V 4K MI checks
        self.assertTrue(
            imk.resolve_material_instance_path(
                "va_nj6_va_hull_stealth_carbon", culture="nightjar_v6", default_mi=imk.UNMAPPED_SENTINEL
            ).endswith("/MI_PBR_SCHull_HaveGlassStealth")
        )
        self.assertTrue(
            imk.resolve_material_instance_path(
                "va_nj6_sc_ext_armor_dark", culture="nightjar_v6", default_mi=imk.UNMAPPED_SENTINEL
            ).endswith("/MI_PBR_SCHull_HaveGlassStealth")
        )
        self.assertTrue(
            imk.resolve_material_instance_path(
                "va_nj6_va_nightjar_registry", culture="nightjar_v6", default_mi=imk.UNMAPPED_SENTINEL
            ).endswith("/MI_PBR_SCGreeble_Trim")  # plain trim: the plate is a building's sign, "HANGAR BAY 01", and hulls wear no lettering
        )

    def test_foundry_all_materials_map_cleanly_with_zero_orange_zero_olive(self) -> None:
        slots = fnd6.get_foundry_v6_material_slots()
        self.assertGreaterEqual(len(slots), 54)
        for slot in slots:
            mi = imk.resolve_material_instance_path(
                slot, culture="foundry_v6", default_mi=imk.UNMAPPED_SENTINEL
            )
            self.assertNotEqual(mi, imk.UNMAPPED_SENTINEL, f"foundry_v6: unmapped slot '{slot}'")
            self.assertNotIn("MI_PBR_IndustrialAmber", mi, f"foundry_v6: slot '{slot}' mapped to toy orange ({mi})")
            self.assertNotIn("MI_PBR_OliveArmor", mi, f"foundry_v6: slot '{slot}' mapped to olive camo ({mi})")

        # Manufacturer-authentic Aurelian Warm-Chalk / Gunship-Slate / Aged-Bronze 4K MI checks
        self.assertTrue(
            imk.resolve_material_instance_path(
                "aw_fnd6_aw_hull_pearl_titanium", culture="foundry_v6", default_mi=imk.UNMAPPED_SENTINEL
            ).endswith("/MI_PBR_SCHull_AurelianChalk")
        )
        self.assertTrue(
            imk.resolve_material_instance_path(
                "aw_fnd6_aw_hull_battleship_grey", culture="foundry_v6", default_mi=imk.UNMAPPED_SENTINEL
            ).endswith("/MI_PBR_SCHull_TitaniumSlate")
        )
        self.assertTrue(
            imk.resolve_material_instance_path(
                "aw_fnd6_aw_accent_champagne_bronze", culture="foundry_v6", default_mi=imk.UNMAPPED_SENTINEL
            ).endswith("/MI_PBR_CopperBrass")
        )
        self.assertTrue(
            imk.resolve_material_instance_path(
                "aw_fnd6_aw_foundry_registry", culture="foundry_v6", default_mi=imk.UNMAPPED_SENTINEL
            ).endswith("/MI_PBR_SCGreeble_Trim")  # plain trim: the plate is a building's sign, "HANGAR BAY 01", and hulls wear no lettering
        )

    def test_zero_clearcoat_and_matte_roughness_law_enforced_in_both_builders(self) -> None:
        self.assertEqual(nj6.NIGHTJAR_V6_SPEC["coat_weight"], 0.0)
        self.assertEqual(fnd6.FOUNDRY_V6_SPEC["coat_weight"], 0.0)
        self.assertGreaterEqual(nj6.NIGHTJAR_V6_SPEC["roughness_range"][0], 0.56)
        self.assertLessEqual(nj6.NIGHTJAR_V6_SPEC["roughness_range"][1], 0.78)
        self.assertGreaterEqual(fnd6.FOUNDRY_V6_SPEC["roughness_range"][0], 0.54)
        self.assertLessEqual(fnd6.FOUNDRY_V6_SPEC["roughness_range"][1], 0.78)

        for script_path in (NIGHTJAR_SCRIPT, FOUNDRY_SCRIPT):
            src = script_path.read_text(encoding="utf-8")
            with self.subTest(script=script_path.name):
                self.assertIn("_zero_all_clearcoat(", src)
                self.assertIn('if not cc_audit["zero_clearcoat_pass"]:', src)
                # Verify zero non-zero Coat Weight assignments anywhere
                bad_coat = re.findall(r'Coat Weight["\']?\s*\]\s*\.default_value\s*=\s*([0-9.]+)', src)
                for val in bad_coat:
                    self.assertEqual(float(val), 0.0, f"{script_path.name}: non-zero Coat Weight {val}")
                # Check all make_sc_4k_panel_material rough_min/rough_max values stay dead-matte (>=0.54)
                for rmin in re.findall(r"rough_min\s*=\s*([0-9.]+)", src):
                    self.assertGreaterEqual(float(rmin), 0.54, f"{script_path.name}: glossy rough_min={rmin}")
                for rmax in re.findall(r"rough_max\s*=\s*([0-9.]+)", src):
                    self.assertLessEqual(float(rmax), 0.82, f"{script_path.name}: rough_max={rmax}")


class TestS7RecessedGreeblesAndPilotSightlineMath(unittest.TestCase):
    """Audits recessed pocket depth laws (Nightjar 0.18-0.24 m, Foundry 0.28-0.38 m) & sightline geometry."""

    def test_nightjar_recessed_pockets_and_flush_surface_overlay_constraints(self) -> None:
        ext_ids = _load_manifest_part_ids(EXT_MANIFEST)
        va_ids = _load_manifest_part_ids(VA_MANIFEST)
        pockets = nj6.get_nightjar_v6_recessed_pockets()
        self.assertGreaterEqual(len(pockets), 5)
        for p in pockets:
            d = float(p["depth_m"])
            self.assertGreaterEqual(d, 0.18, f"Nightjar pocket {p['id']} depth {d}m < 0.18m")
            self.assertLessEqual(d, 0.24, f"Nightjar pocket {p['id']} depth {d}m > 0.24m")
            self.assertTrue(p["hosted_greebles"], f"Nightjar pocket {p['id']} has no hosted greebles")
            for gid in p["hosted_greebles"]:
                self.assertIn(gid, ext_ids | va_ids, f"Unknown hosted greeble '{gid}' in {p['id']}")

        for part_id, zr in nj6.NIGHTJAR_SURFACE_OVERLAY_Z_RATIOS.items():
            self.assertIn(part_id, ext_ids)
            self.assertGreater(zr, 0.10)
            self.assertLessEqual(zr, 0.36, f"Nightjar surface overlay {part_id} z_ratio={zr} too proud!")

    def test_foundry_recessed_pockets_and_flush_surface_overlay_constraints(self) -> None:
        ext_ids = _load_manifest_part_ids(EXT_MANIFEST)
        pockets = fnd6.get_foundry_v6_recessed_pockets()
        self.assertGreaterEqual(len(pockets), 6)
        for p in pockets:
            d = float(p["depth_m"])
            self.assertGreaterEqual(d, 0.28, f"Foundry pocket {p['id']} depth {d}m < 0.28m")
            self.assertLessEqual(d, 0.38, f"Foundry pocket {p['id']} depth {d}m > 0.38m")
            self.assertTrue(p["hosted_greebles"], f"Foundry pocket {p['id']} has no hosted greebles")
            for gid in p["hosted_greebles"]:
                self.assertIn(gid, ext_ids, f"Unknown hosted greeble '{gid}' in {p['id']}")

        for part_id, zr in fnd6.FOUNDRY_SURFACE_OVERLAY_Z_RATIOS.items():
            self.assertIn(part_id, ext_ids)
            self.assertGreater(zr, 0.10)
            self.assertLessEqual(zr, 0.38, f"Foundry surface overlay {part_id} z_ratio={zr} too proud!")

    def test_nightjar_pilot_sightline_clears_nose_and_sensor_cheeks_at_minus_6_deg(self) -> None:
        ex, _ey, ez = nj6.PILOT_EYE_POS
        # Check every forward geometry crown along X against the -6 deg downward pitch ray!
        check_points = [
            ("canopy_nose_foot", 13.65, 1.16),
            ("depressed_apron_mid", 16.10, 0.68),
            ("depressed_apron_tip", 18.20, 0.29),
            ("sensor_cheek_mid_17_8", 17.80, 0.64),
            ("sensor_cheek_tip_21_5", 21.50, 0.31),
        ]
        for label, px, pz in check_points:
            ray_z = ez - (px - ex) * math.tan(math.radians(6.0))
            self.assertLess(
                pz,
                ray_z,
                f"Nightjar {label} (x={px}, z={pz}) blocks pilot -6 deg ray (ray_z={ray_z:.3f})!",
            )

    def test_foundry_bridge_sightline_clears_helm_and_mining_booms_at_minus_6_deg(self) -> None:
        ex, _ey, ez = fnd6.BRIDGE_EYE_POS
        check_points = [
            ("bridge_window_sill", 24.65, fnd6.DECK1_Z + 0.65),
            ("mining_boom_mid", 26.00, 3.35),
            ("mining_laser_tip", 36.00, 3.00),
            ("crusher_mandible_tip", 33.15, 2.85),
        ]
        for label, px, pz in check_points:
            ray_z = ez - (px - ex) * math.tan(math.radians(6.0))
            self.assertLess(
                pz,
                ray_z,
                f"Foundry {label} (x={px}, z={pz}) blocks bridge -6 deg ray (ray_z={ray_z:.3f})!",
            )


class TestFoundryTrackE2ElevatorSchema(unittest.TestCase):
    """Validates Foundry V6 canonical Track E2 physicalized multi-deck `elevators[]` contract."""

    def test_foundry_elevators_canonical_track_e2_schema(self) -> None:
        rep = fnd6.build_foundry_v6_report_dict()
        elevs = rep.get("elevators", [])
        self.assertEqual(len(elevs), 1, "Foundry V6 must emit foundry_main_lift in elevators[]")
        ev = elevs[0]

        self.assertEqual(ev["shaft_id"], "foundry_main_lift")
        self.assertEqual(ev["domain"], "ship")
        self.assertEqual(ev["stops_z_m"], [0.0, 4.2])
        self.assertAlmostEqual(float(ev["speed_mps"]), 2.8, places=3)
        self.assertEqual(
            ev["cab_ue_static_mesh"],
            "/Game/Art/Modular/outpost_interior_military_kit/SM_oim_elevator_cab_interactive.SM_oim_elevator_cab_interactive",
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
        self.assertEqual(len(stops), 2)
        self.assertEqual(stops[0]["label"], "Deck 0 — Ore Engineering & Airlock")
        self.assertAlmostEqual(float(stops[0]["z_m"]), 0.0, places=3)
        self.assertEqual(stops[1]["label"], "Deck 1 — Crew Hab & Mining Bridge")
        self.assertAlmostEqual(float(stops[1]["z_m"]), 4.2, places=3)

        panels = ev.get("call_panels", [])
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

        walk_links = ev.get("walk_links", [])
        self.assertGreaterEqual(len(walk_links), 3, "Elevator walk_links must connect portals and vertical shaft")

        # Verify Foundry models the actual open elevator shaft cutout in Deck 1 slab
        fnd_src = FOUNDRY_SCRIPT.read_text(encoding="utf-8")
        self.assertIn("foundry_main_lift", fnd_src)
        self.assertIn("ELEVATOR_SHAFT_BL_XY", fnd_src)
        self.assertIn("DECK1_Z", fnd_src)


class TestS7ESpaceBayAndCppReportParity(unittest.TestCase):
    """Validates both Nightjar V6 and Foundry V6 reports against SpaceItems.h & SpaceShipSystems.cpp."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.enum_vals = _parse_espace_bay_enum()
        cls.cpp_kindof = set(_parse_cpp_kindof_names())
        cls.reports = {
            "nightjar_v6": nj6.build_nightjar_v6_report_dict(),
            "foundry_v6": fnd6.build_foundry_v6_report_dict(),
        }

    def test_both_ships_have_zero_nans_valid_bounds_and_expected_dimensions(self) -> None:
        nj = self.reports["nightjar_v6"]
        fnd = self.reports["foundry_v6"]

        for ship_id, rep in self.reports.items():
            with self.subTest(ship=ship_id):
                self.assertEqual(_find_non_finite(rep, ship_id), [])
                bounds = _parse_cpp_box(rep.get("bounds"))
                self.assertIsNotNone(bounds)
                assert bounds is not None
                (f0, f1), (r0, r1), (u0, u1) = bounds
                self.assertAlmostEqual(f1 - f0, float(rep["length"]), delta=0.05)
                self.assertAlmostEqual(r1 - r0, float(rep["width"]), delta=0.05)
                self.assertAlmostEqual(u1 - u0, float(rep["height"]), delta=0.05)

                seat = _parse_cpp_point(rep.get("seat"))
                eye = _parse_cpp_point(rep.get("pilot_eye"))
                self.assertIsNotNone(seat)
                self.assertIsNotNone(eye)
                assert seat is not None and eye is not None
                self.assertGreater(eye[2], seat[2] + 0.8)

        # Target dimension verification (Nightjar ~39x28x8.2 m, Foundry ~68x34x17.5 m)
        self.assertAlmostEqual(nj["length"], 39.0, delta=1.5)
        self.assertAlmostEqual(nj["width"], 28.0, delta=1.5)
        self.assertAlmostEqual(nj["height"], 8.2, delta=0.8)
        self.assertAlmostEqual(fnd["length"], 68.0, delta=2.0)
        self.assertAlmostEqual(fnd["width"], 34.0, delta=2.0)
        self.assertAlmostEqual(fnd["height"], 17.5, delta=1.2)
        self.assertLess(nj["length"], fnd["length"])

    def test_all_9_core_espace_bays_and_conduits_valid_on_both_ships(self) -> None:
        self.assertEqual(len(self.enum_vals), 13)
        for ship_id, rep in self.reports.items():
            with self.subTest(ship=ship_id):
                comps = rep.get("components", [])
                self.assertGreaterEqual(len(comps), 9)
                names: set[str] = set()
                kinds: set[str] = set()
                for c in comps:
                    nm = str(c["name"])
                    self.assertNotIn(nm, names, f"{ship_id}: duplicate component '{nm}'")
                    names.add(nm)
                    kd = str(c["kind"])
                    self.assertIn(kd, self.cpp_kindof, f"{ship_id}: '{nm}' kind '{kd}' not in KindOf()")
                    kinds.add(kd)
                    self.assertIsNotNone(_parse_cpp_point(c.get("point")))
                    self.assertIsNotNone(_parse_cpp_point(c.get("stand")))
                    sz = _parse_cpp_point(c.get("size"))
                    self.assertIsNotNone(sz)
                    assert sz is not None
                    self.assertTrue(all(v > 0.0 for v in sz))

                missing = CORE_REQUIRED_BAYS - kinds
                self.assertEqual(missing, set(), f"{ship_id}: missing core ESpaceBay kinds {missing}")

                conduits = rep.get("conduits", [])
                self.assertGreaterEqual(len(conduits), 4)
                for cd in conduits:
                    self.assertIn(cd["from"], names)
                    self.assertIn(cd["to"], names)
                    self.assertNotEqual(cd["from"], cd["to"])
                    self.assertIsNotNone(_parse_cpp_point(cd["junction"].get("point")))
                    self.assertIsNotNone(_parse_cpp_point(cd["junction"].get("stand")))

    def test_rooms_doors_stations_nozzles_and_walk_graph_parity(self) -> None:
        for ship_id, rep in self.reports.items():
            with self.subTest(ship=ship_id):
                rooms = {r["name"]: _parse_cpp_box(r["box"]) for r in rep.get("rooms", [])}
                self.assertGreaterEqual(len(rooms), 4)
                for rname, rbox in rooms.items():
                    self.assertIsNotNone(rbox, f"{ship_id}: invalid box for room '{rname}'")

                for d in rep.get("doors", []):
                    self.assertIsNotNone(_parse_cpp_point(d.get("at")))
                    b0, b1 = d["between"]
                    for end in (b0, b1):
                        if end != "outside":
                            self.assertIn(end, rooms, f"{ship_id}: door '{d['name']}' references unknown room '{end}'")

                station_names = {s["name"] for s in rep.get("stations", [])}
                for tur in rep.get("turrets", []):
                    self.assertIn(tur["gunner_station"], station_names)

                nozzles = rep.get("engine_nozzles", [])
                self.assertGreaterEqual(len(nozzles), 2)
                for nz in nozzles:
                    dvec = _parse_cpp_point(nz.get("direction"))
                    self.assertIsNotNone(dvec)
                    assert dvec is not None
                    self.assertLess(dvec[0], 0.0, f"{ship_id}: nozzle must face aft (-f)")

                wg = rep.get("walk_graph", {})
                nodes = wg.get("nodes", [])
                edges = wg.get("edges", [])
                self.assertGreaterEqual(len(nodes), 8)
                self.assertGreaterEqual(len(edges), 7)
                for a, b in edges:
                    self.assertTrue(0 <= a < len(nodes) and 0 <= b < len(nodes))


class TestS7MasterSheetCompositorContract(unittest.TestCase):
    """Validates compose_s7_sheet.py layout bounds (< 245 KB, <= 1400x920) & input tile alignment."""

    def test_sheet_geometry_limits_and_tile_filename_parity(self) -> None:
        geom = s7sheet.compute_s7_sheet_geometry()
        self.assertLessEqual(geom["width"], 1400)
        self.assertLessEqual(geom["height"], 920)
        self.assertLess(geom["max_bytes"], 245_000)
        self.assertTrue(s7sheet.S7_MASTER_SHEET_PATH.endswith("SourceAssets/generated/ships_v6/ships_s7_master_sheet_6up.jpg"))

        tiles = s7sheet.S7_SHEET_TILES
        self.assertEqual(len(tiles), 6)
        nj_files = set(nj6.NIGHTJAR_PROOF_RENDERS.values())
        fnd_files = set(fnd6.FOUNDRY_PROOF_RENDERS.values())
        sheet_nj_files = {t["filename"] for t in tiles if t["ship_id"] == "nightjar_v6"}
        sheet_fnd_files = {t["filename"] for t in tiles if t["ship_id"] == "foundry_v6"}
        self.assertEqual(sheet_nj_files, nj_files)
        self.assertEqual(sheet_fnd_files, fnd_files)

        sub = s7sheet.format_s7_header_subtitle(
            nj6.build_nightjar_v6_report_dict(),
            fnd6.build_foundry_v6_report_dict(),
        )
        self.assertIn("COAT=0.0 PASS", sub)
        self.assertIn("1 LIFT", sub)


if __name__ == "__main__":
    unittest.main()
