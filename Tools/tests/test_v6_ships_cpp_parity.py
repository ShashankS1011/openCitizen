#!/usr/bin/env python3
"""C++ Physicalized Ship Systems Parity & UE 5.8 Importer Verification Suite for V6 Fleet.

Audits ALL 6 approved V6 Star-Citizen Polaris-grade hero ships across all 3 ship manufacturers:
  - Tessel Yards:     wyvern_v6 (courier), halcyon_v6 (corvette), bastion_v6 (carrier)
  - Varda Aerospace:  shrike_v6 (stealth fighter, non-walkable), kestrel_v6 (stealth gunship)
  - Aurelian Works:   sovereign_v6 (2-deck exploration & salvage frigate)
and all 4 Ship Modular Kits (136 parts: tessel_yards, varda_aerospace, aurelian_concord, exterior_paneling_kit)
against:
  - `Source/SpaceGame/Public/SpaceItems.h` (`ESpaceBay`)
  - `Source/SpaceGame/Public/SpaceShipSystems.h` & `SpaceShipSystems.cpp` (`KindOf()`, `ParseSpec()`, bay kinds, conduits, V6 mesh/report resolution, multi-deck elevator specs)
  - `Source/SpaceGame/Public/SpaceShip.h`, `SpaceShip.cpp`, `SpaceShipParts.cpp` (`FShipElevatorRuntime`, `FindNearbyShipElevator()`, `ActivateShipElevator()`, `StepShipElevators()`)
  - `Source/SpaceGame/Private/Tests/SpaceShipV6Test.cpp` (`SpaceGame.Ship.V6Parity`)
  - `SourceAssets/generated/modular_master_registry.json`
  - `Tools/unreal/import_modular_kits.py` (0 unmapped slots, zero toy-orange on ships, clearcoat=0)

Run:
    python3 -m unittest Tools/tests/test_v6_ships_cpp_parity.py -v
"""

from __future__ import annotations

import json
import math
import re
import struct
import sys
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "Tools" / "unreal") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "Tools" / "unreal"))

import import_modular_kits as imk  # noqa: E402

SHIPS_V6_DIR = REPO_ROOT / "SourceAssets" / "generated" / "ships_v6"
SHIP_KITS_DIR = REPO_ROOT / "SourceAssets" / "generated" / "ship_kits"
REGISTRY_PATH = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"
SPACE_ITEMS_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceItems.h"
SPACE_SHIP_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceShip.h"
SPACE_SHIP_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShip.cpp"
SPACE_SHIP_PARTS_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShipParts.cpp"
SPACE_SHIP_SYSTEMS_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceShipSystems.h"
SPACE_SHIP_SYSTEMS_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShipSystems.cpp"
SPACE_SHIP_V6_TEST_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "Tests" / "SpaceShipV6Test.cpp"

V6_SHIPS = (
    "wyvern_v6",
    "shrike_v6",
    "halcyon_v6",
    "bastion_v6",
    "kestrel_v6",
    "sovereign_v6",
)

V6_UE_FOLDERS: dict[str, str] = {
    "wyvern_v6": "/Game/Art/Ships/V6/Wyvern",
    "shrike_v6": "/Game/Art/Ships/V6/Shrike",
    "halcyon_v6": "/Game/Art/Ships/V6/Halcyon",
    "bastion_v6": "/Game/Art/Ships/V6/Bastion",
    "kestrel_v6": "/Game/Art/Ships/V6/Kestrel",
    "sovereign_v6": "/Game/Art/Ships/V6/Sovereign",
}

SHIP_KITS: dict[str, tuple[str, int]] = {
    "ship_kit_tessel_yards": ("tessel_yards", 40),
    "ship_kit_varda_aerospace": ("varda_aerospace", 36),
    "ship_kit_aurelian_concord": ("aurelian_concord", 36),
    "ship_kit_exterior_paneling": ("exterior_paneling_kit", 24),
}

# Canonical C++ KindOf() short aliases supported by SpaceShipSystems.cpp::KindOf()
CPP_BAY_KIND_ALIASES: dict[str, str] = {
    "shield": "shield_generator",
    "capacitor": "weapons_capacitor",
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


def _parse_glb(path: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    if len(raw) < 20:
        raise AssertionError(f"Truncated GLB header: {path}")
    magic, version, total_len = struct.unpack_from("<4sII", raw, 0)
    if magic != b"glTF" or version != 2:
        raise AssertionError(f"Invalid glTF 2.0 magic/version in {path}: {magic!r} v{version}")
    if total_len != len(raw):
        raise AssertionError(f"GLB length mismatch in {path}: header={total_len}, actual={len(raw)}")
    chunk_len, chunk_type = struct.unpack_from("<II", raw, 12)
    if chunk_type != 0x4E4F534A or 20 + chunk_len > len(raw):
        raise AssertionError(f"Invalid JSON chunk in {path}")

    gltf = json.loads(raw[20 : 20 + chunk_len].decode("utf-8"))
    accessors = gltf.get("accessors", [])
    mesh_tris: list[int] = []
    for mesh in gltf.get("meshes", []):
        mt = 0
        for prim in mesh.get("primitives", []):
            if "indices" in prim:
                mt += int(accessors[prim["indices"]]["count"]) // 3
            elif "POSITION" in prim.get("attributes", {}):
                mt += int(accessors[prim["attributes"]["POSITION"]]["count"]) // 3
        mesh_tris.append(mt)

    mesh_nodes = [n for n in gltf.get("nodes", []) if isinstance(n, dict) and "mesh" in n]
    scene_tris = sum(mesh_tris[int(n["mesh"])] for n in mesh_nodes) or sum(mesh_tris)
    mats = [str(m.get("name", f"mat_{i}")) for i, m in enumerate(gltf.get("materials", []))]
    return {
        "file_bytes": len(raw),
        "mesh_count": len(mesh_tris),
        "mesh_node_count": len(mesh_nodes),
        "unique_mesh_triangles": sum(mesh_tris),
        "scene_triangles": scene_tris,
        "materials": mats,
    }


def _parse_cpp_point(val: Any) -> tuple[float, float, float] | None:
    """Matches SpaceShipSystems.cpp::Point() — accepts [f, r, u] list OR {'f':..., 'r':..., 'u':...} object."""
    if isinstance(val, dict) and all(k in val for k in ("f", "r", "u")):
        return (float(val["f"]), float(val["r"]), float(val["u"]))
    if isinstance(val, list) and len(val) >= 3:
        return (float(val[0]), float(val[1]), float(val[2]))
    return None


def _parse_cpp_box(val: Any) -> tuple[tuple[float, float], tuple[float, float], tuple[float, float]] | None:
    """Matches SpaceShipSystems.cpp::Box() — expects {'f': [a, b], 'r': [a, b], 'u': [a, b]}."""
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


class TestCppV6HeaderAndSystemsContract(unittest.TestCase):
    """Validates UE 5.8 C++ SpaceShipSystems, ASpaceShip V6 mesh/report & multi-deck elevator contracts."""

    def test_espace_bay_matches_kindof_table_and_aliases(self) -> None:
        enum_vals = _parse_espace_bay_enum()
        kindof_names = _parse_cpp_kindof_names()
        self.assertEqual(len(enum_vals), 13, f"Expected 13 ESpaceBay values, found {enum_vals}")
        self.assertEqual(
            len(kindof_names),
            len(enum_vals),
            f"KindOf() count ({len(kindof_names)}) != ESpaceBay count ({len(enum_vals)})",
        )
        for req in CORE_REQUIRED_BAYS:
            self.assertIn(req, kindof_names)
        src = SPACE_SHIP_SYSTEMS_CPP.read_text(encoding="utf-8")
        for alias in CPP_BAY_KIND_ALIASES:
            self.assertIn(f'TEXT("{alias}")', src, f"KindOf() missing alias '{alias}'")

    def test_required_v6_and_elevator_cpp_contracts_declared(self) -> None:
        sys_h = SPACE_SHIP_SYSTEMS_H.read_text(encoding="utf-8")
        sys_cpp = SPACE_SHIP_SYSTEMS_CPP.read_text(encoding="utf-8")
        ship_h = SPACE_SHIP_H.read_text(encoding="utf-8")
        ship_cpp = SPACE_SHIP_CPP.read_text(encoding="utf-8")
        parts_cpp = SPACE_SHIP_PARTS_CPP.read_text(encoding="utf-8")

        for struct_name in (
            "FSpaceBaySpec",
            "FSpaceConduitSpec",
            "FSpacePostSpec",
            "FSpaceRoomSpec",
            "FSpaceTurretSpec",
            "FSpacePartSpec",
            "FSpaceDeckBay",
            "FSpaceShipElevatorStopSpec",
            "FSpaceShipElevatorSpec",
            "FSpaceShipParseResult",
            "FSpaceShipClass",
        ):
            self.assertRegex(sys_h, rf"\bstruct\s+{struct_name}\b", f"Missing C++ struct {struct_name}")

        for fn_name in (
            "ParseSpec",
            "ParseSpecFromFile",
            "ResolveReportPath",
            "ResolveMeshPath",
            "ResolveHullStaticMeshObjectPath",
            "ParseShipElevators",
            "V6FleetIds",
            "BayKindOf",
        ):
            self.assertIn(fn_name, sys_h, f"SpaceShipSystems.h missing {fn_name}")
            self.assertIn(f"SpaceShips::{fn_name}", sys_cpp, f"SpaceShipSystems.cpp missing SpaceShips::{fn_name}")

        for ship_id in V6_SHIPS:
            self.assertIn(f'TEXT("{ship_id}")', sys_cpp, f"SpaceShipSystems.cpp missing V6 ship registration '{ship_id}'")
        self.assertIn("/Game/Art/Ships/V6/", sys_cpp)
        self.assertIn("SourceAssets", sys_cpp)

        # Multi-deck ship elevator runtime on ASpaceShip
        for sym in (
            "struct FShipElevatorStop",
            "struct FShipElevatorRuntime",
            "FindNearbyShipElevator",
            "ActivateShipElevator",
            "StepShipElevators",
            "HasMovingShipElevator",
            "IsInsideShipElevator",
            "BuildShipElevatorsFromReport",
        ):
            self.assertIn(sym, ship_h, f"SpaceShip.h missing {sym}")

        for sym in (
            "ASpaceShip::FindNearbyShipElevator",
            "ASpaceShip::ActivateShipElevator",
            "ASpaceShip::StepShipElevators",
            "ASpaceShip::BuildShipElevatorsFromReport",
        ):
            self.assertIn(sym, parts_cpp, f"SpaceShipParts.cpp missing {sym}")

        self.assertIn("ResolveHullStaticMeshObjectPath", ship_cpp)
        self.assertIn("StepShipElevators", ship_cpp)
        self.assertIn("FindNearbyShipElevator", ship_cpp)

        # C++ automation test
        self.assertTrue(SPACE_SHIP_V6_TEST_CPP.exists(), f"Missing C++ test: {SPACE_SHIP_V6_TEST_CPP}")
        test_src = SPACE_SHIP_V6_TEST_CPP.read_text(encoding="utf-8")
        self.assertIn('IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceShipV6ParityTest, "SpaceGame.Ship.V6Parity"', test_src)


class TestV6ShipGLBsClearcoatAndMaterials(unittest.TestCase):
    """Validates all 6 V6 ship GLBs, clearcoat=0 audits, multi-material embeds, and UE 5.8 MI mapping."""

    def test_all_six_v6_glbs_valid_multimat_and_zero_clearcoat(self) -> None:
        for ship_id in V6_SHIPS:
            with self.subTest(ship=ship_id):
                glb_path = SHIPS_V6_DIR / ship_id / f"{ship_id}.glb"
                rep_path = SHIPS_V6_DIR / ship_id / f"{ship_id}_report.json"
                self.assertTrue(glb_path.exists(), f"Missing GLB: {glb_path}")
                self.assertTrue(rep_path.exists(), f"Missing report: {rep_path}")

                glb = _parse_glb(glb_path)
                rep = json.loads(rep_path.read_text(encoding="utf-8"))

                # Clearcoat = 0 audit
                cc = rep.get("clearcoat_audit", {})
                self.assertTrue(cc.get("zero_clearcoat_pass"), f"{ship_id}: clearcoat_audit failed: {cc}")
                self.assertEqual(cc.get("clearcoat_violations", ["missing"]), [], f"{ship_id}: clearcoat violations found")
                self.assertGreaterEqual(int(cc.get("checked_bsdf", 0)), 40, f"{ship_id}: suspiciously low BSDF count")

                # Multi-material GLB verification
                glb_meta = rep.get("glb_verification") or (rep.get("glb") if isinstance(rep.get("glb"), dict) else {})
                self.assertTrue(glb_meta.get("valid_multi_material"), f"{ship_id}: report missing valid_multi_material=True")
                self.assertGreaterEqual(
                    len(glb["materials"]),
                    40,
                    f"{ship_id}: expected >=40 embedded GLB materials at V6 standard, got {len(glb['materials'])}",
                )
                self.assertEqual(
                    glb["scene_triangles"],
                    int(rep["triangles"]),
                    f"{ship_id}: GLB scene tris ({glb['scene_triangles']}) != report triangles ({rep['triangles']})",
                )
                self.assertGreaterEqual(glb["scene_triangles"], 700_000, f"{ship_id}: below V6 Polaris poly density")

                # Zero unmapped slots and zero bright toy-orange mappings
                for slot in glb["materials"]:
                    mi = imk.resolve_material_instance_path(
                        slot, culture=ship_id, default_mi=imk.UNMAPPED_SENTINEL
                    )
                    self.assertNotEqual(
                        mi,
                        imk.UNMAPPED_SENTINEL,
                        f"{ship_id}: material slot '{slot}' fell back to default!",
                    )
                    self.assertNotIn(
                        "MI_PBR_IndustrialAmber",
                        mi,
                        f"{ship_id}: material slot '{slot}' mapped to bright industrial orange ({mi})!",
                    )

    def test_v6_manufacturer_palette_rules(self) -> None:
        # Tessel Yards Wyvern V6 muted Polaris steel-blue 4K panel accent (ZERO toy orange, ZERO olive camo!)
        self.assertTrue(
            imk.resolve_material_instance_path(
                "WYV6_ty_hull_accent_amber", culture="wyvern_v6", default_mi=imk.UNMAPPED_SENTINEL
            ).endswith("/MI_PBR_SCHull_PolarisBlue")
        )
        # Varda Aerospace Shrike V6 stealth accent teal & Have-Glass V 4K stealth armor
        self.assertTrue(
            imk.resolve_material_instance_path(
                "SHK6_ty_hull_accent_amber", culture="shrike_v6", default_mi=imk.UNMAPPED_SENTINEL
            ).endswith("/MI_PBR_AccentTeal")
        )
        self.assertTrue(
            imk.resolve_material_instance_path(
                "SHK6_ty_hull_gunmetal", culture="shrike_v6", default_mi=imk.UNMAPPED_SENTINEL
            ).endswith("/MI_PBR_SCHull_HaveGlassStealth")
        )
        # Varda Aerospace Kestrel V6 stealth gold busbar & HUD green (no 'stealth'/'teal' collision!)
        self.assertTrue(
            imk.resolve_material_instance_path(
                "KES6_va_accent_gold", culture="kestrel_v6", default_mi=imk.UNMAPPED_SENTINEL
            ).endswith("/MI_PBR_CopperBrass")
        )
        self.assertTrue(
            imk.resolve_material_instance_path(
                "KES6_va_emi_hud_green", culture="kestrel_v6", default_mi=imk.UNMAPPED_SENTINEL
            ).endswith("/MI_Emissive_Green")
        )
        # Aurelian Works Sovereign V6 champagne bronze & 4K warm-chalk ceramic carapace
        self.assertTrue(
            imk.resolve_material_instance_path(
                "SOV6_aw_accent_champagne_bronze", culture="sovereign_v6", default_mi=imk.UNMAPPED_SENTINEL
            ).endswith("/MI_PBR_CopperBrass")
        )
        self.assertTrue(
            imk.resolve_material_instance_path(
                "SOV6_aw_hull_pearl_titanium", culture="sovereign_v6", default_mi=imk.UNMAPPED_SENTINEL
            ).endswith("/MI_PBR_SCHull_AurelianChalk")
        )

    def test_all_four_ship_kits_136_glbs_valid_and_mapped(self) -> None:
        total_glbs = 0
        for culture, (dirname, expected_count) in SHIP_KITS.items():
            kit_dir = SHIP_KITS_DIR / dirname
            self.assertTrue(kit_dir.is_dir(), f"Missing ship kit dir: {kit_dir}")
            glbs = sorted(kit_dir.glob("*.glb"))
            self.assertEqual(len(glbs), expected_count, f"{culture}: expected {expected_count} GLBs, got {len(glbs)}")
            total_glbs += len(glbs)
            for gp in glbs:
                info = _parse_glb(gp)
                self.assertGreater(len(info["materials"]), 0, f"{gp.name}: 0 embedded materials")
                for slot in info["materials"]:
                    mi = imk.resolve_material_instance_path(
                        slot, culture=culture, default_mi=imk.UNMAPPED_SENTINEL
                    )
                    self.assertNotEqual(mi, imk.UNMAPPED_SENTINEL, f"{culture}:{gp.name}:{slot} unmapped!")
                    self.assertNotIn("MI_PBR_IndustrialAmber", mi, f"{culture}:{gp.name}:{slot} mapped to orange!")
        self.assertEqual(total_glbs, 136)


class TestV6ShipReportsCppParity(unittest.TestCase):
    """Validates ALL 6 V6 ship reports against SpaceShipSystems.cpp structs, sightlines, and walkability rules."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.cpp_kindof = set(_parse_cpp_kindof_names())
        cls.reports: dict[str, dict[str, Any]] = {}
        for ship_id in V6_SHIPS:
            rp = SHIPS_V6_DIR / ship_id / f"{ship_id}_report.json"
            cls.reports[ship_id] = json.loads(rp.read_text(encoding="utf-8"))
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        cls.reg_ships = {s["ship_id"]: s for s in cls.registry["hero_ships"]}

    def test_zero_nans_or_infs(self) -> None:
        for ship_id, rep in self.reports.items():
            with self.subTest(ship=ship_id):
                self.assertEqual(_find_non_finite(rep, ship_id), [])

    def test_bounds_dimensions_and_fleet_scale_hierarchy(self) -> None:
        lengths: dict[str, float] = {}
        for ship_id, rep in self.reports.items():
            with self.subTest(ship=ship_id):
                bounds = _parse_cpp_box(rep.get("bounds"))
                self.assertIsNotNone(bounds, f"{ship_id}: invalid bounds box")
                assert bounds is not None
                (f0, f1), (r0, r1), (u0, u1) = bounds
                self.assertGreater(f1, f0)
                self.assertGreater(r1, r0)
                self.assertGreater(u1, u0)

                length = float(rep["length"])
                width = float(rep["width"])
                height = float(rep["height"])
                lengths[ship_id] = length
                self.assertAlmostEqual(f1 - f0, length, delta=0.1)
                self.assertAlmostEqual(r1 - r0, width, delta=0.1)
                self.assertAlmostEqual(u1 - u0, height, delta=0.1)

                hb = rep.get("hull_box", {})
                mid = _parse_cpp_point(hb.get("middle"))
                half = _parse_cpp_point(hb.get("half"))
                self.assertIsNotNone(mid)
                self.assertIsNotNone(half)
                assert half is not None
                self.assertTrue(all(h > 0.0 for h in half), f"{ship_id}: non-positive hull_box.half {half}")
                self.assertAlmostEqual(half[0] * 2.0, length, delta=0.15)
                self.assertAlmostEqual(half[1] * 2.0, width, delta=0.15)
                self.assertAlmostEqual(half[2] * 2.0, height, delta=0.15)

                self.assertGreater(float(rep["gear_m"]), 0.5)
                seat = _parse_cpp_point(rep.get("seat"))
                eye = _parse_cpp_point(rep.get("pilot_eye"))
                self.assertIsNotNone(seat)
                self.assertIsNotNone(eye)
                assert seat is not None and eye is not None
                self.assertGreater(eye[2], seat[2] + 0.8, f"{ship_id}: pilot_eye must be above seat floor")

        # Realistic V6 fleet scale hierarchy:
        # Fighter < Courier < Gunship < Frigate < Corvette < Capital Carrier
        self.assertLess(lengths["shrike_v6"], lengths["wyvern_v6"])
        self.assertLess(lengths["wyvern_v6"], lengths["kestrel_v6"])
        self.assertLess(lengths["kestrel_v6"], lengths["sovereign_v6"])
        self.assertLess(lengths["sovereign_v6"], lengths["halcyon_v6"])
        self.assertLess(lengths["halcyon_v6"], lengths["bastion_v6"])

    def test_cockpit_and_bridge_bvh_unobstructed_sightline_audit(self) -> None:
        for ship_id, rep in self.reports.items():
            with self.subTest(ship=ship_id):
                if "sightline_audit" in rep:
                    sa = rep["sightline_audit"]
                    self.assertTrue(sa.get("pass_100pct_clear"), f"{ship_id}: sightline_audit failed: {sa}")
                    self.assertEqual(int(sa.get("blocked_rays", -1)), 0, f"{ship_id}: blocked rays in sightline_audit")
                    self.assertGreaterEqual(float(sa.get("unobstructed_pct", 0.0)), 100.0)
                    self.assertGreaterEqual(int(sa.get("total_rays", 0)), 42)
                    self.assertIsNotNone(_parse_cpp_point(sa.get("eye_pos")))
                else:
                    csa = rep.get("cockpit_sightline_audit") or rep.get("bridge_sightline_audit")
                    self.assertIsNotNone(csa, f"{ship_id}: missing BVH cockpit/bridge sightline audit")
                    assert csa is not None
                    self.assertTrue(csa.get("center_cone_clear"), f"{ship_id}: center sightline cone obstructed: {csa}")
                    self.assertEqual(csa.get("center_blocked", ["missing"]), [])
                    self.assertGreaterEqual(float(csa.get("clear_pct", 0.0)), 90.0)
                    self.assertGreaterEqual(int(csa.get("total_rays", 0)), 42)
                    self.assertIsNotNone(_parse_cpp_point(csa.get("eye_pos")))
                if ship_id == "sovereign_v6":
                    bsa = rep.get("bridge_sightline_audit")
                    self.assertIsNotNone(bsa, "sovereign_v6 must publish bridge_sightline_audit")
                    assert bsa is not None
                    self.assertTrue(bsa.get("center_cone_clear"))

    def test_physicalized_bays_and_conduits_parity(self) -> None:
        for ship_id, rep in self.reports.items():
            with self.subTest(ship=ship_id):
                comps = rep.get("components", [])
                self.assertGreaterEqual(len(comps), 9, f"{ship_id}: expected >=9 physicalized component bays")

                comp_names: set[str] = set()
                resolved_kinds: set[str] = set()
                for c in comps:
                    name = str(c.get("name", ""))
                    self.assertTrue(name, f"{ship_id}: component missing name")
                    self.assertNotIn(name, comp_names, f"{ship_id}: duplicate component name '{name}'")
                    comp_names.add(name)

                    raw_kind = str(c.get("kind", ""))
                    canonical_kind = CPP_BAY_KIND_ALIASES.get(raw_kind, raw_kind)
                    self.assertIn(
                        canonical_kind,
                        self.cpp_kindof,
                        f"{ship_id}: component '{name}' has unknown ESpaceBay kind '{raw_kind}'",
                    )
                    resolved_kinds.add(canonical_kind)

                    pt = _parse_cpp_point(c.get("point"))
                    stand = _parse_cpp_point(c.get("stand"))
                    size = _parse_cpp_point(c.get("size"))
                    self.assertIsNotNone(pt, f"{ship_id}:{name}: invalid point")
                    self.assertIsNotNone(stand, f"{ship_id}:{name}: invalid stand")
                    self.assertIsNotNone(size, f"{ship_id}:{name}: invalid size")
                    assert size is not None
                    self.assertTrue(all(v > 0.0 for v in size), f"{ship_id}:{name}: non-positive size {size}")

                missing_core = CORE_REQUIRED_BAYS - resolved_kinds
                self.assertEqual(missing_core, set(), f"{ship_id}: missing core ESpaceBay kinds: {missing_core}")

                # Verify 'systems' mirror when present (halcyon_v6 / bastion_v6)
                if "systems" in rep:
                    self.assertEqual(len(rep["systems"]), len(comps), f"{ship_id}: systems[] != components[] count")

                # Conduits (FSpaceConduitSpec)
                conduits = rep.get("conduits", [])
                self.assertGreaterEqual(len(conduits), 3, f"{ship_id}: expected >=3 conduits with junctions")
                for idx, cond in enumerate(conduits):
                    src = str(cond.get("from", ""))
                    dst = str(cond.get("to", ""))
                    self.assertIn(src, comp_names, f"{ship_id}: conduit[{idx}] unknown from='{src}'")
                    self.assertIn(dst, comp_names, f"{ship_id}: conduit[{idx}] unknown to='{dst}'")
                    self.assertNotEqual(src, dst, f"{ship_id}: conduit[{idx}] self-loop '{src}'")
                    junc = cond.get("junction", {})
                    self.assertIsNotNone(_parse_cpp_point(junc.get("point")), f"{ship_id}: conduit[{idx}] missing junction.point")
                    self.assertIsNotNone(_parse_cpp_point(junc.get("stand")), f"{ship_id}: conduit[{idx}] missing junction.stand")

    def test_engines_thrusters_weapons_and_turrets(self) -> None:
        for ship_id, rep in self.reports.items():
            with self.subTest(ship=ship_id):
                nozzles = rep.get("engine_nozzles", [])
                self.assertGreaterEqual(len(nozzles), 2, f"{ship_id}: expected >=2 engine nozzles")
                for nz in nozzles:
                    pt = _parse_cpp_point(nz.get("point"))
                    d = _parse_cpp_point(nz.get("direction"))
                    self.assertIsNotNone(pt)
                    self.assertIsNotNone(d)
                    assert d is not None
                    self.assertLess(d[0], 0.0, f"{ship_id}: nozzle '{nz.get('name')}' must face aft (-f)")
                    self.assertGreater(float(nz.get("radius", 0.0)), 0.05)

                guns = rep.get("guns", [])
                turrets = rep.get("turrets", [])
                if ship_id == "sovereign_v6":
                    # Exploration/salvage frigate: twin heavy turrets + dual articulated salvage arms
                    self.assertGreaterEqual(len(turrets), 2)
                    self.assertGreaterEqual(len(rep.get("salvage_arms", [])), 2)
                else:
                    self.assertGreaterEqual(len(guns), 2, f"{ship_id}: expected >=2 forward weapon mounts")
                for gun in guns:
                    self.assertIsNotNone(_parse_cpp_point(gun.get("point")))
                    d = _parse_cpp_point(gun.get("direction"))
                    self.assertIsNotNone(d)
                    assert d is not None
                    self.assertGreater(d[0], 0.0, f"{ship_id}: gun '{gun.get('name')}' must face forward (+f)")

                station_names = {str(s.get("name")) for s in rep.get("stations", [])}
                for tur in turrets:
                    self.assertIsNotNone(_parse_cpp_point(tur.get("mount")))
                    self.assertIsNotNone(_parse_cpp_point(tur.get("up")))
                    self.assertIsNotNone(_parse_cpp_point(tur.get("forward")))
                    g_st = str(tur.get("gunner_station", ""))
                    self.assertIn(
                        g_st,
                        station_names,
                        f"{ship_id}: turret '{tur.get('name')}' references unknown gunner_station '{g_st}'",
                    )

                if ship_id in ("halcyon_v6", "bastion_v6"):
                    self.assertEqual(len(rep.get("engines", [])), len(nozzles))
                    self.assertGreaterEqual(len(rep.get("thrusters", [])), 4)

    def test_kinematic_parts_specs(self) -> None:
        for ship_id in ("wyvern_v6", "shrike_v6", "kestrel_v6", "sovereign_v6"):
            with self.subTest(ship=ship_id):
                rep = self.reports[ship_id]
                parts = rep.get("parts", [])
                self.assertGreaterEqual(len(parts), 4, f"{ship_id}: expected >=4 kinematic FSpacePartSpec entries")
                drives = {str(p.get("drive")) for p in parts}
                self.assertIn("gear", drives)
                if ship_id in ("wyvern_v6", "shrike_v6", "sovereign_v6"):
                    self.assertIn("ramp", drives)
                for p in parts:
                    self.assertTrue(p.get("name"))
                    win = p.get("window", [])
                    self.assertEqual(len(win), 2)
                    self.assertGreaterEqual(float(win[0]), 0.0)
                    self.assertLess(float(win[0]), float(win[1]))
                    self.assertLessEqual(float(win[1]), 1.0)
                    has_motion = ("slide" in p and _parse_cpp_point(p["slide"]) is not None) or bool(p.get("turns"))
                    self.assertTrue(has_motion, f"{ship_id}: part '{p.get('name')}' has neither slide nor turns")

    def test_walkability_and_multi_deck_interior_rules_all_six_ships(self) -> None:
        # 1. Shrike V6: single-seat stealth fighter — walkable=False, ZERO interior rooms, exterior ground service!
        shk = self.reports["shrike_v6"]
        self.assertEqual(shk.get("class"), "fighter")
        self.assertEqual(int(shk.get("seats", 0)), 1)
        self.assertEqual(shk.get("rooms", []), [], "shrike_v6 fighter must NOT have walkable interior rooms")
        self.assertFalse(self.reg_ships["shrike_v6"]["walkable_interior"]["verified"])
        self.assertEqual(self.reg_ships["shrike_v6"]["walkable_interior"]["decks"], 0)
        self.assertIsNotNone(_parse_cpp_box(shk.get("cockpit")))
        bp = _parse_cpp_point(shk.get("boarding_point"))
        self.assertIsNotNone(bp)
        assert bp is not None
        self.assertAlmostEqual(bp[2], -float(shk["gear_m"]), delta=0.1)
        for comp in shk["components"]:
            st = _parse_cpp_point(comp["stand"])
            assert st is not None
            self.assertLess(st[2], 0.0, f"shrike_v6 component '{comp['name']}' must be serviced from exterior ground")

        # All other 5 V6 ships MUST have verified walkable interiors!
        for walkable_id in ("wyvern_v6", "halcyon_v6", "bastion_v6", "kestrel_v6", "sovereign_v6"):
            self.assertTrue(
                self.reg_ships[walkable_id]["walkable_interior"]["verified"],
                f"{walkable_id} must have walkable_interior.verified == True",
            )
            self.assertGreaterEqual(
                len(self.reports[walkable_id].get("rooms", [])),
                3,
                f"{walkable_id} must define >=3 walkable interior rooms",
            )

        # 2. Wyvern V6: compact single-deck courier with airlock, cargo, hab/systems, cockpit & walk_graph
        wyv = self.reports["wyvern_v6"]
        self.assertEqual(wyv.get("class"), "courier")
        wyv_rooms = {r["name"]: r for r in wyv.get("rooms", [])}
        for req_room in ("airlock", "cargo", "engineering", "cockpit"):
            self.assertIn(req_room, wyv_rooms)
            box = _parse_cpp_box(wyv_rooms[req_room]["box"])
            self.assertIsNotNone(box)
            assert box is not None
            self.assertLessEqual(box[1][1] - box[1][0], 3.0)
            self.assertLessEqual(box[2][1] - box[2][0], 3.0)
        self.assertGreaterEqual(len(wyv.get("bunks", [])), 1)
        self.assertGreaterEqual(len(wyv.get("doors", [])), 3)
        wg = wyv.get("walk_graph", {})
        self.assertGreaterEqual(len(wg.get("nodes", [])), 5)
        self.assertGreaterEqual(len(wg.get("edges", [])), 4)

        # 3. Kestrel V6: asymmetric twin-boom stealth gunship with walkable ops cabin & tandem cockpit
        kes = self.reports["kestrel_v6"]
        self.assertEqual(kes.get("class"), "gunship")
        self.assertEqual(kes.get("manufacturer"), "Varda Aerospace")
        kes_rooms = {r["name"]: _parse_cpp_box(r["box"]) for r in kes.get("rooms", [])}
        for req_room in ("stealth_ops_cabin", "aft_engineering", "airlock_vestibule", "tandem_cockpit"):
            self.assertIn(req_room, kes_rooms)
            self.assertIsNotNone(kes_rooms[req_room])
        self.assertGreaterEqual(len(kes.get("doors", [])), 2)
        kes_wg = kes.get("walk_graph", {})
        self.assertGreaterEqual(len(kes_wg.get("nodes", [])), 5)
        self.assertGreaterEqual(len(kes_wg.get("edges", [])), 4)

        # 4. Sovereign V6: asymmetric 2-deck frigate with reactor cathedral, mess, ready room & starboard bridge
        sov = self.reports["sovereign_v6"]
        self.assertEqual(sov.get("class"), "frigate")
        self.assertEqual(sov.get("manufacturer"), "Aurelian Works")
        self.assertGreaterEqual(len(sov.get("decks", {})), 2)
        sov_rooms = {r["name"]: _parse_cpp_box(r["box"]) for r in sov.get("rooms", [])}
        for req_room in ("engineering_reactor", "spine_corridor", "officers_mess", "captains_ready_room", "command_bridge"):
            self.assertIn(req_room, sov_rooms)
            self.assertIsNotNone(sov_rooms[req_room])
        eng_sov = sov_rooms["engineering_reactor"]
        br_sov = sov_rooms["command_bridge"]
        assert eng_sov is not None and br_sov is not None
        self.assertGreaterEqual(eng_sov[2][1] - eng_sov[2][0], 5.5, "sovereign_v6 must have 2-story reactor cathedral")
        self.assertGreaterEqual(br_sov[2][0], 3.0, "sovereign_v6 command_bridge must sit on upper deck")
        self.assertGreaterEqual(len(sov.get("doors", [])), 3)
        self.assertGreaterEqual(len(sov.get("walk_graph", {}).get("nodes", [])), 7)

        # 5. Halcyon V6: 2-deck corvette with 2-story engine room, 6 crew berths & 5-seat elevated cockpit
        hal = self.reports["halcyon_v6"]
        self.assertEqual(hal.get("class"), "corvette")
        self.assertGreaterEqual(len(hal.get("decks", {})), 2)
        self.assertIsNotNone(_parse_cpp_box(hal.get("walk_bounds", {}).get("overall")))
        hal_rooms = {r["name"]: _parse_cpp_box(r["box"]) for r in hal.get("rooms", [])}
        for req_room in ("cargo", "engineering", "quarters", "mezzanine", "tactical_spine", "cockpit"):
            self.assertIn(req_room, hal_rooms)
            self.assertIsNotNone(hal_rooms[req_room])
        eng_hal = hal_rooms["engineering"]
        ck_hal = hal_rooms["cockpit"]
        assert eng_hal is not None and ck_hal is not None
        self.assertGreaterEqual(eng_hal[2][1] - eng_hal[2][0], 5.0, "halcyon_v6 must have a 2-story engine room")
        self.assertGreaterEqual(ck_hal[2][0], 3.0, "halcyon_v6 5-seat cockpit must sit on upper deck")
        self.assertEqual(len(hal.get("seats", [])), 5)
        self.assertEqual(len(hal.get("bunks", [])), 6)
        self.assertGreaterEqual(len(hal.get("stairs", [])), 1)
        self.assertGreaterEqual(len(hal.get("turrets", [])), 2)

        # 6. Bastion V6: 5-deck capital carrier with through-deck 8-fighter hangar, reactor cathedral & island bridge
        bas = self.reports["bastion_v6"]
        self.assertEqual(bas.get("class"), "carrier")
        self.assertIn("bastion", bas.get("serves_classes", []))
        self.assertIn("citadel", bas.get("serves_classes", []))
        self.assertEqual(len(bas.get("decks", {})), 5)
        self.assertIsNotNone(_parse_cpp_box(bas.get("walk_bounds", {}).get("overall")))
        bas_rooms = {r["name"]: _parse_cpp_box(r["box"]) for r in bas.get("rooms", [])}
        for req_room in ("hangar", "engineering", "bridge"):
            self.assertIn(req_room, bas_rooms)
            self.assertIsNotNone(bas_rooms[req_room])
        hangar_box = bas_rooms["hangar"]
        bridge_box = bas_rooms["bridge"]
        assert hangar_box is not None and bridge_box is not None
        self.assertGreaterEqual(hangar_box[0][1] - hangar_box[0][0], 80.0, "bastion_v6 hangar must span >=80m")
        self.assertGreaterEqual(bridge_box[2][0], 15.0, "bastion_v6 command bridge must sit on elevated island deck")
        self.assertEqual(len(bas.get("fighter_bays", [])), 8)
        for fb in bas["fighter_bays"]:
            self.assertIsNotNone(_parse_cpp_point(fb.get("point")))
            self.assertIsNotNone(_parse_cpp_point(fb.get("nose")))
            self.assertGreaterEqual(len(fb.get("launch_path", [])), 2)
        openings = {o.get("use"): o for o in bas.get("deck_openings", [])}
        self.assertIn("launch", openings)
        self.assertIn("recovery", openings)
        self.assertGreaterEqual(len(bas.get("turrets", [])), 12)


class TestV6MasterRegistrySync(unittest.TestCase):
    """Verifies modular_master_registry.json & dry-run importer are 100% synced for the 6-ship V6 fleet."""

    def test_master_registry_v6_fleet_counts_and_paths(self) -> None:
        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        s = reg["summary"]
        self.assertGreaterEqual(s["hero_ship_count"], 6)
        self.assertGreaterEqual(s["ship_modular_kit_count"], 4)
        self.assertGreaterEqual(s["ship_modular_kit_parts"], 136)
        self.assertGreaterEqual(s["flagship_kit_count"], 45)
        self.assertGreaterEqual(s["flagship_total_parts"], 961)
        self.assertTrue(s["all_approved_ship_glbs_valid"])
        self.assertTrue(s["all_flagship_glbs_valid"])
        self.assertTrue(s["all_zero_helicopter_h_passed"])
        self.assertTrue(s["all_pbr_and_decals_ready"])

        approved = {sh["ship_id"]: sh for sh in reg["hero_ships"] if sh.get("import_approved")}
        for sid in V6_SHIPS:
            self.assertIn(sid, approved)
            sh = approved[sid]
            self.assertEqual(sh["ue_content_folder"], V6_UE_FOLDERS[sid])
            self.assertEqual(len(sh["variants"]), 1)
            self.assertEqual(sh["variants"][0]["id"], sid)
            self.assertTrue(sh["variants"][0]["valid_glb"])

    def test_importer_dry_run_zero_errors_zero_unmapped(self) -> None:
        res = imk.import_all(dry_run=True)
        self.assertTrue(res["ok"], f"Dry-run failed: errors={res['errors']}, unmapped={res['unmapped_slots']}")
        self.assertEqual(res["errors"], [])
        self.assertEqual(res["unmapped_slot_count"], 0)
        self.assertGreaterEqual(res["ships_checked"], 6)
        self.assertGreaterEqual(res["kits_checked"], 45)
        self.assertGreaterEqual(res["total_modular_parts"], 961)

    def test_v7_parity_cpp_expectations_match_v7_reports(self) -> None:
        """Guards SpaceGame.Ship.V7Parity C++ tables against drift from Content/Ships/V7/*_v7_report.json."""
        cpp = SPACE_SHIP_V6_TEST_CPP.read_text(encoding="utf-8")
        deck_re = re.compile(
            r'\{\s*TEXT\("([a-z0-9_]+_v7)"\)\s*,\s*TEXT\("[^"]+"\)\s*,\s*\d+\s*,\s*(?:true|false)\s*,\s*(\d+)\s*,'
        )
        eye_re = re.compile(
            r'\{\s*TEXT\("([a-z0-9_]+_v7)"\)\s*,\s*TEXT\("[^"]+"\)\s*,\s*FVector\(\s*([-0-9.]+)\s*,\s*([-0-9.]+)\s*,\s*([-0-9.]+)\s*\)\s*,\s*([-0-9.]+)\s*,'
        )
        cpp_decks = {m.group(1): int(m.group(2)) for m in deck_re.finditer(cpp)}
        cpp_eyes = {
            m.group(1): (float(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5)))
            for m in eye_re.finditer(cpp)
        }
        v7_dir = REPO_ROOT / "Content" / "Ships" / "V7"
        v7_reports = sorted(v7_dir.glob("*_v7_report.json"))
        self.assertEqual(len(v7_reports), 8)
        for rep_path in v7_reports:
            ship_id = rep_path.name.replace("_report.json", "")
            rep = json.loads(rep_path.read_text(encoding="utf-8"))
            self.assertIn(ship_id, cpp_decks, f"Missing {ship_id} in V7FleetExpectations")
            self.assertIn(ship_id, cpp_eyes, f"Missing {ship_id} in V7LiveChecks")
            actual_decks = len(rep.get("decks") or {})
            self.assertEqual(
                cpp_decks[ship_id],
                actual_decks,
                f"{ship_id}: V7FleetExpectations ExpectedDecks={cpp_decks[ship_id]} != report decks={actual_decks}",
            )
            pe = rep["pilot_eye"]
            ex, ey, ez, egear = cpp_eyes[ship_id]
            self.assertAlmostEqual(ex, float(pe["f"]), delta=0.005, msg=f"{ship_id} pilot_eye.f drift")
            self.assertAlmostEqual(ey, float(pe["r"]), delta=0.005, msg=f"{ship_id} pilot_eye.r drift")
            self.assertAlmostEqual(ez, float(pe["u"]), delta=0.005, msg=f"{ship_id} pilot_eye.u drift")
            self.assertAlmostEqual(egear, float(rep["gear_m"]), delta=0.01, msg=f"{ship_id} gear_m drift")


if __name__ == "__main__":
    unittest.main()
