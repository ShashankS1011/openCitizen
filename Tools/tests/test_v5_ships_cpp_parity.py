#!/usr/bin/env python3
"""C++ Physicalized Ship Systems Parity & UE 5.8 Importer Verification Suite for V5.5 Fleet.

Audits all 4 approved V5.5 ships (`wyvern_v5`, `shrike_v5`, `halcyon_v5`, `bastion_v5`)
and all 3 Ship Company Modular Kits (`tessel_yards`, `varda_aerospace`, `aurelian_concord`)
against:
  - `Source/SpaceGame/Public/SpaceItems.h` (`ESpaceBay`)
  - `Source/SpaceGame/Public/SpaceShipSystems.h` (`FSpaceBaySpec`, `FSpaceConduitSpec`,
    `FSpacePostSpec`, `FSpaceRoomSpec`, `FSpaceTurretSpec`, `FSpacePartSpec`, `FSpaceDeckBay`)
  - `Source/SpaceGame/Private/SpaceShipSystems.cpp` (`KindOf()`, `ReadReport()`, `ReadParts()`)
  - `SourceAssets/generated/modular_master_registry.json`
  - `Tools/unreal/import_modular_kits.py` (0 unmapped slots, zero toy-orange on ships)

Run:
    python3 -m unittest Tools/tests/test_v5_ships_cpp_parity.py -v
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

SHIPS_V5_DIR = REPO_ROOT / "SourceAssets" / "generated" / "ships_v5"
SHIP_KITS_DIR = REPO_ROOT / "SourceAssets" / "generated" / "ship_kits"
REGISTRY_PATH = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"
SPACE_ITEMS_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceItems.h"
SPACE_SHIP_SYSTEMS_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceShipSystems.h"
SPACE_SHIP_SYSTEMS_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShipSystems.cpp"

V5_SHIPS = ("wyvern_v5", "shrike_v5", "halcyon_v5", "bastion_v5")
SHIP_KITS = {
    "ship_kit_tessel_yards": ("tessel_yards", 40),
    "ship_kit_varda_aerospace": ("varda_aerospace", 36),
    "ship_kit_aurelian_concord": ("aurelian_concord", 36),
}

# Canonical C++ KindOf() names in SpaceShipSystems.cpp + short ESpaceBay enum aliases
# emitted by halcyon_v5 / bastion_v5 ("shield" -> "shield_generator", "capacitor" -> "weapons_capacitor").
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


class TestCppHeaderContract(unittest.TestCase):
    """Validates C++ SpaceShipSystems.h / SpaceShipSystems.cpp / SpaceItems.h contracts."""

    def test_espace_bay_matches_kindof_table(self) -> None:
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

    def test_required_cpp_structs_declared(self) -> None:
        hdr = SPACE_SHIP_SYSTEMS_H.read_text(encoding="utf-8")
        for struct_name in (
            "FSpaceBaySpec",
            "FSpaceConduitSpec",
            "FSpacePostSpec",
            "FSpaceRoomSpec",
            "FSpaceTurretSpec",
            "FSpacePartSpec",
            "FSpaceDeckBay",
            "FSpaceShipClass",
        ):
            self.assertRegex(hdr, rf"\bstruct\s+{struct_name}\b", f"Missing C++ struct {struct_name}")


class TestV5ShipGLBsAndMaterials(unittest.TestCase):
    """Validates all 4 V5.5 ship GLBs, embedded materials, and UE 5.8 deterministic MI mapping."""

    def test_all_four_v5_glbs_valid_multimat(self) -> None:
        for ship_id in V5_SHIPS:
            with self.subTest(ship=ship_id):
                glb_path = SHIPS_V5_DIR / ship_id / f"{ship_id}.glb"
                rep_path = SHIPS_V5_DIR / ship_id / f"{ship_id}_report.json"
                self.assertTrue(glb_path.exists(), f"Missing GLB: {glb_path}")
                self.assertTrue(rep_path.exists(), f"Missing report: {rep_path}")

                glb = _parse_glb(glb_path)
                rep = json.loads(rep_path.read_text(encoding="utf-8"))

                self.assertGreaterEqual(
                    len(glb["materials"]),
                    25,
                    f"{ship_id}: expected >=25 embedded GLB materials, got {len(glb['materials'])}",
                )
                self.assertEqual(
                    glb["scene_triangles"],
                    int(rep["triangles"]),
                    f"{ship_id}: GLB scene tris ({glb['scene_triangles']}) != report triangles ({rep['triangles']})",
                )
                # Verify zero unmapped slots and zero bright toy-orange mappings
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

    def test_ship_specific_matte_palette_rules(self) -> None:
        # Wyvern / Halcyon / Bastion / Tessel matte olive-drab (NOT toy orange!)
        for cult, slot in [
            ("wyvern_v5", "WYV55_ty_hull_accent_amber"),
            ("halcyon_v5", "TY_standard_14_hull_accent_amber"),
            ("bastion_v5", "TY_standard_14_hull_accent_amber"),
            ("ship_kit_tessel_yards", "TY_standard_14_hull_accent_amber"),
        ]:
            mi = imk.resolve_material_instance_path(slot, culture=cult, default_mi=imk.UNMAPPED_SENTINEL)
            self.assertTrue(mi.endswith("/MI_PBR_OliveArmor"), f"{cult}:{slot} -> {mi}")

        # Shrike V5.5 low-vis steel-blue stealth trim (NOT orange, NOT olive!)
        mi_shk = imk.resolve_material_instance_path(
            "SHK55_ty_hull_accent_amber", culture="shrike_v5", default_mi=imk.UNMAPPED_SENTINEL
        )
        self.assertTrue(mi_shk.endswith("/MI_PBR_AccentTeal"), f"shrike_v5 accent -> {mi_shk}")

        # Varda Aerospace stealth emissives must NOT collide with "teal" inside "stealth"!
        self.assertTrue(
            imk.resolve_material_instance_path(
                "VA_stealth_14_emi_hud_green", culture="ship_kit_varda_aerospace"
            ).endswith("/MI_Emissive_Green")
        )
        self.assertTrue(
            imk.resolve_material_instance_path(
                "VA_stealth_14_emi_ice_cyan", culture="ship_kit_varda_aerospace"
            ).endswith("/MI_Emissive_Cyan")
        )
        self.assertTrue(
            imk.resolve_material_instance_path(
                "VA_stealth_14_emi_white", culture="ship_kit_varda_aerospace"
            ).endswith("/MI_Emissive_WarmWindow")
        )

    def test_all_three_ship_kits_112_glbs_valid_and_mapped(self) -> None:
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
        self.assertEqual(total_glbs, 112)


class TestV5ShipReportsCppParity(unittest.TestCase):
    """Validates all 4 V5.5 ship reports against C++ SpaceShipSystems structs & gameplay rules."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.cpp_kindof = set(_parse_cpp_kindof_names())
        cls.reports: dict[str, dict[str, Any]] = {}
        for ship_id in V5_SHIPS:
            rp = SHIPS_V5_DIR / ship_id / f"{ship_id}_report.json"
            cls.reports[ship_id] = json.loads(rp.read_text(encoding="utf-8"))

    def test_zero_nans_or_infs(self) -> None:
        for ship_id, rep in self.reports.items():
            with self.subTest(ship=ship_id):
                self.assertEqual(_find_non_finite(rep, ship_id), [])

    def test_bounds_dimensions_and_cockpit_geometry(self) -> None:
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

        # Realistic fleet scale hierarchy: Fighter < Courier < Corvette < Capital Carrier
        self.assertLess(lengths["shrike_v5"], lengths["wyvern_v5"])
        self.assertLess(lengths["wyvern_v5"], lengths["halcyon_v5"])
        self.assertLess(lengths["halcyon_v5"], lengths["bastion_v5"])

    def test_physicalized_bays_and_conduits_parity(self) -> None:
        for ship_id, rep in self.reports.items():
            with self.subTest(ship=ship_id):
                comps = rep.get("components", [])
                self.assertGreaterEqual(len(comps), 10, f"{ship_id}: expected >=10 physicalized component bays")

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

    def test_engine_nozzles_weapons_and_turrets(self) -> None:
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
                self.assertGreaterEqual(len(guns), 2, f"{ship_id}: expected >=2 forward weapon mounts")
                for gun in guns:
                    self.assertIsNotNone(_parse_cpp_point(gun.get("point")))
                    d = _parse_cpp_point(gun.get("direction"))
                    self.assertIsNotNone(d)
                    assert d is not None
                    self.assertGreater(d[0], 0.0, f"{ship_id}: gun '{gun.get('name')}' must face forward (+f)")

                station_names = {str(s.get("name")) for s in rep.get("stations", [])}
                for tur in rep.get("turrets", []):
                    self.assertIsNotNone(_parse_cpp_point(tur.get("mount")))
                    self.assertIsNotNone(_parse_cpp_point(tur.get("up")))
                    self.assertIsNotNone(_parse_cpp_point(tur.get("forward")))
                    g_st = str(tur.get("gunner_station", ""))
                    self.assertIn(
                        g_st,
                        station_names,
                        f"{ship_id}: turret '{tur.get('name')}' references unknown gunner_station '{g_st}'",
                    )

    def test_kinematic_parts_specs(self) -> None:
        for ship_id in ("wyvern_v5", "shrike_v5"):
            rep = self.reports[ship_id]
            parts = rep.get("parts", [])
            self.assertGreaterEqual(len(parts), 4, f"{ship_id}: expected >=4 kinematic FSpacePartSpec entries")
            drives = {str(p.get("drive")) for p in parts}
            self.assertIn("gear", drives)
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

    def test_realistic_small_ship_and_capital_interior_rules(self) -> None:
        # 1. Shrike V5.5: single-seat fighter — NO walkable interior rooms or engine room; exterior hatch service!
        shk = self.reports["shrike_v5"]
        self.assertEqual(shk.get("class"), "fighter")
        self.assertEqual(int(shk.get("seats", 0)), 1)
        self.assertEqual(shk.get("rooms", []), [], "Shrike fighter must NOT have walkable interior rooms/engine room")
        self.assertIsNotNone(_parse_cpp_box(shk.get("cockpit")))
        bp = _parse_cpp_point(shk.get("boarding_point"))
        self.assertIsNotNone(bp)
        assert bp is not None
        self.assertAlmostEqual(bp[2], -float(shk["gear_m"]), delta=0.1)
        for comp in shk["components"]:
            st = _parse_cpp_point(comp["stand"])
            assert st is not None
            self.assertLess(st[2], 0.0, f"Shrike component '{comp['name']}' must be serviced from exterior ground")

        # 2. Wyvern V5.5: compact single-deck courier with hab/utility bays, cargo hold, ramp & walk_graph
        wyv = self.reports["wyvern_v5"]
        self.assertEqual(wyv.get("class"), "courier")
        wyv_rooms = {r["name"]: r for r in wyv.get("rooms", [])}
        for req_room in ("airlock", "cargo", "engineering", "cockpit"):
            self.assertIn(req_room, wyv_rooms)
            box = _parse_cpp_box(wyv_rooms[req_room]["box"])
            self.assertIsNotNone(box)
            assert box is not None
            # Small-ship compact fuselage clearance (<= 3.0m wide, single deck <= 3.0m tall)
            self.assertLessEqual(box[1][1] - box[1][0], 3.0, f"Wyvern room '{req_room}' too wide for courier")
            self.assertLessEqual(box[2][1] - box[2][0], 3.0, f"Wyvern room '{req_room}' must remain single-deck")
        self.assertIn("HAB", str(wyv_rooms["engineering"].get("label", "")).upper())
        self.assertGreaterEqual(len(wyv.get("bunks", [])), 1)
        self.assertGreaterEqual(len(wyv.get("doors", [])), 3)
        wg = wyv.get("walk_graph", {})
        nodes = wg.get("nodes", [])
        edges = wg.get("edges", [])
        self.assertGreaterEqual(len(nodes), 5)
        self.assertGreaterEqual(len(edges), 4)
        for u, v in edges:
            self.assertTrue(0 <= u < len(nodes) and 0 <= v < len(nodes))

        # 3. Halcyon V5.5: multi-deck corvette with 2-story engine room, quarters & upper panoramic bridge
        hal = self.reports["halcyon_v5"]
        self.assertEqual(hal.get("class"), "corvette")
        self.assertGreaterEqual(len(hal.get("decks", {})), 2)
        hal_rooms = {r["name"]: _parse_cpp_box(r["box"]) for r in hal.get("rooms", [])}
        for req_room in ("cargo", "engineering", "quarters", "mezzanine", "bridge"):
            self.assertIn(req_room, hal_rooms)
            self.assertIsNotNone(hal_rooms[req_room])
        eng_box = hal_rooms["engineering"]
        br_box = hal_rooms["bridge"]
        assert eng_box is not None and br_box is not None
        self.assertGreaterEqual(eng_box[2][1] - eng_box[2][0], 5.0, "Halcyon must have a full 2-story engine room")
        self.assertGreaterEqual(br_box[2][0], 3.0, "Halcyon bridge must sit on the upper deck")
        self.assertGreaterEqual(len(hal.get("turrets", [])), 2)

        # 4. Bastion V5.5: multi-deck capital carrier with through-deck 8-fighter hangar, reactor cathedral & island bridge
        bas = self.reports["bastion_v5"]
        self.assertEqual(bas.get("class"), "carrier")
        self.assertIn("bastion", bas.get("serves_classes", []))
        self.assertIn("citadel", bas.get("serves_classes", []))
        self.assertGreaterEqual(len(bas.get("decks", {})), 4)
        bas_rooms = {r["name"]: _parse_cpp_box(r["box"]) for r in bas.get("rooms", [])}
        for req_room in ("hangar", "engineering", "bridge"):
            self.assertIn(req_room, bas_rooms)
            self.assertIsNotNone(bas_rooms[req_room])
        hangar_box = bas_rooms["hangar"]
        bridge_box = bas_rooms["bridge"]
        assert hangar_box is not None and bridge_box is not None
        self.assertGreaterEqual(hangar_box[0][1] - hangar_box[0][0], 80.0, "Bastion hangar must span >=80m")
        self.assertGreaterEqual(bridge_box[2][0], 15.0, "Bastion command bridge must sit on elevated island deck")
        self.assertEqual(len(bas.get("fighter_bays", [])), 8)
        for fb in bas["fighter_bays"]:
            self.assertIsNotNone(_parse_cpp_point(fb.get("point")))
            self.assertIsNotNone(_parse_cpp_point(fb.get("nose")))
            self.assertGreaterEqual(len(fb.get("launch_path", [])), 2)
        openings = {o.get("use"): o for o in bas.get("deck_openings", [])}
        self.assertIn("launch", openings)
        self.assertIn("recovery", openings)
        self.assertGreaterEqual(len(bas.get("turrets", [])), 12)


class TestMasterRegistrySync(unittest.TestCase):
    """Verifies modular_master_registry.json & dry-run importer are 100% synced and valid."""

    def test_master_registry_counts_and_gates(self) -> None:
        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        s = reg["summary"]
        # (Fixed numbers went stale with every new kit and make. The summary has to agree with its own lists, and nothing may vanish.)
        self.assertEqual(s["flagship_kit_count"], len(reg["modular_kits"]))
        self.assertEqual(s["flagship_kit_count"], s["tier1_micro_kit_count"] + s["tier2_3_culture_kit_count"] + s["ship_modular_kit_count"])
        self.assertEqual(s["flagship_total_parts"], s["tier1_micro_kit_parts"] + s["tier2_3_culture_parts"] + s["ship_modular_kit_parts"])
        self.assertGreaterEqual(s["flagship_kit_count"], 51)
        self.assertGreaterEqual(s["flagship_total_parts"], 1055)
        self.assertTrue(s["all_flagship_glbs_valid"])
        self.assertTrue(s["all_zero_helicopter_h_passed"])
        self.assertTrue(s["all_pbr_and_decals_ready"])

        approved_ids = [sh["ship_id"] for sh in reg["hero_ships"] if sh.get("import_approved")]
        # The fifth series is archived: only the sixth and seventh may be imported.
        self.assertEqual(s["hero_ship_count"], len(approved_ids))
        self.assertTrue({"wyvern_v7", "shrike_v7", "halcyon_v7", "bastion_v7", "kestrel_v7", "sovereign_v7", "nightjar_v7", "foundry_v7"} <= set(approved_ids))
        self.assertEqual([ship for ship in approved_ids if not ship.endswith(("_v6", "_v7"))], [])

    def test_importer_dry_run_zero_errors_zero_unmapped(self) -> None:
        res = imk.import_all(dry_run=True)
        self.assertTrue(res["ok"], f"Dry-run failed: errors={res['errors']}, unmapped={res['unmapped_slots']}")
        self.assertEqual(res["errors"], [])
        self.assertEqual(res["unmapped_slot_count"], 0)
        # Every kit and ship of the registry is checked; the importer knows a few kits more that are not listed there.
        summary = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))["summary"]
        self.assertGreaterEqual(res["kits_checked"], summary["flagship_kit_count"])
        self.assertGreaterEqual(res["total_modular_parts"], summary["flagship_total_parts"])
        self.assertEqual(res["ships_checked"], summary["hero_ship_count"])


if __name__ == "__main__":
    unittest.main()
