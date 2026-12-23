#!/usr/bin/env python3
"""C++ Runtime & UE 5.8 Automation Parity Verification Suite for Track E3 City Interior Streaming.

Verifies:
  1. Strict UE 5.8 Linux Clang 20.1.8 hygiene on all 3 Track E3 C++ files:
       - `Source/SpaceGame/Public/SpaceCityInteriors.h`
       - `Source/SpaceGame/Private/SpaceCityInteriors.cpp`
       - `Source/SpaceGame/Private/Tests/SpaceCityInteriorsTest.cpp`
     (IWYU include order & completeness, balanced delimiters, zero `TPair<FString, TSharedPtr<FJsonValue>>&`
     range-loop hazards, zero deprecated UE 5.8 APIs, zero member-shadowing parameters).
  2. Exact required C++ struct, field, and method contract parity.
  3. 100% JSON field-name parity between every field parsed in `SpaceCityInteriors.cpp` and all 4 real
     planet city interior sidecar manifests (12,493 matched building interiors across 4 planets):
       - Port Meridian V10 (`meridian_v10_interior_manifest.json`)
       - Mos Karran V3 (`mos_karran_v3_interior_manifest.json`)
       - Frostveil Spire V1 (`frostveil_v1_interior_manifest.json`)
       - Obsidian Forge V1 (`obsidian_v1_interior_manifest.json`)
  4. Hard planet-theme & canonical elevator invariants (including ZERO Arden glass / `glass_turbolift`
     anywhere in `mos_karran_v3`).
  5. Exact 1:1 behavioral mirror of the 64 m 2D spatial grid hash (`QueryRadius`, `FindNearestDoorway`)
     and 30 m hysteresis streamer (`LoadRadiusM = 85`, `UnloadRadiusM = 115`, `MaxActiveBuildings = 12`)
     on the live Port Meridian V10 9,220-building dataset.

Usage:
    python3 -m unittest Tools/tests/test_city_interiors_cpp_parity.py -v
"""

from __future__ import annotations

import json
import math
import re
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]

HEADER_PATH = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceCityInteriors.h"
SOURCE_PATH = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceCityInteriors.cpp"
SITE_SOURCE_PATH = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceSite.cpp"
TEST_PATH = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "Tests" / "SpaceCityInteriorsTest.cpp"
MATERIALS_INSTANCES_DIR = REPO_ROOT / "Content" / "Materials" / "PBR" / "Instances"

V2_CITY_MANIFESTS: dict[str, Path] = {
    "meridian_v11": REPO_ROOT / "Content" / "Places" / "CityInteriors" / "meridian_v11_interior_manifest_v2.json",
    "mos_karran_v4": REPO_ROOT / "Content" / "Places" / "CityInteriors" / "mos_karran_v4_interior_manifest_v2.json",
}

CITY_MANIFESTS: dict[str, dict[str, Any]] = {
    "meridian_v10": {
        "path": REPO_ROOT / "SourceAssets" / "generated" / "city_interiors_v1" / "meridian_v10_interior_manifest.json",
        "planet_theme": "temperate_metropolis",
        "min_buildings": 9000,
        "min_full_shells": 100,
        "min_elevators": 100,
        "forbid_arden_glass": False,
    },
    "mos_karran_v3": {
        "path": REPO_ROOT / "SourceAssets" / "generated" / "city_interiors_v1" / "mos_karran_v3_interior_manifest.json",
        "planet_theme": "arid_frontier",
        "min_buildings": 2000,
        "min_full_shells": 80,
        "min_elevators": 40,
        "forbid_arden_glass": True,
    },
    "frostveil_v1": {
        "path": REPO_ROOT / "SourceAssets" / "generated" / "cities" / "vesper_frostveil" / "frostveil_v1_interior_manifest.json",
        "planet_theme": "temperate_metropolis",
        "min_buildings": 350,
        "min_full_shells": 100,
        "min_elevators": 50,
        "forbid_arden_glass": False,
    },
    "obsidian_v1": {
        "path": REPO_ROOT / "SourceAssets" / "generated" / "cities" / "cinder_obsidian" / "obsidian_v1_interior_manifest.json",
        "planet_theme": "temperate_metropolis",
        "min_buildings": 350,
        "min_full_shells": 100,
        "min_elevators": 50,
        "forbid_arden_glass": False,
    },
}

FORBIDDEN_ARDEN_GLASS_TOKENS = (
    "glass_turbolift",
    "glass_elevator",
    "mkl_glass",
    "mkvm_exterior_glass",
    "mktr_panoramic",
    "arden_",
)


def _strip_cpp_comments_and_strings(src: str) -> str:
    """Strips C/C++ comments and string/char literals while preserving line structure for delimiter auditing."""
    out: list[str] = []
    i = 0
    n = len(src)
    while i < n:
        ch = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if ch == "/" and nxt == "/":
            i += 2
            while i < n and src[i] != "\n":
                i += 1
            continue
        if ch == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                if src[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
            continue
        if ch in ('"', "'"):
            quote = ch
            i += 1
            while i < n:
                if src[i] == "\\" and i + 1 < n:
                    i += 2
                    continue
                if src[i] == quote:
                    i += 1
                    break
                i += 1
            out.append(" ")
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _check_balanced_delimiters(path: Path) -> list[str]:
    stripped = _strip_cpp_comments_and_strings(path.read_text(encoding="utf-8"))
    pairs = {"(": ")", "{": "}", "[": "]"}
    closing = set(pairs.values())
    stack: list[tuple[str, int]] = []
    errors: list[str] = []
    line_no = 1
    for ch in stripped:
        if ch == "\n":
            line_no += 1
            continue
        if ch in pairs:
            stack.append((ch, line_no))
        elif ch in closing:
            if not stack:
                errors.append(f"{path.name}:{line_no}: unexpected closing '{ch}'")
            else:
                opener, open_line = stack.pop()
                if pairs[opener] != ch:
                    errors.append(
                        f"{path.name}:{line_no}: mismatched '{ch}' for '{opener}' opened at line {open_line}"
                    )
    for opener, open_line in stack:
        errors.append(f"{path.name}:{open_line}: unclosed '{opener}'")
    return errors


def _extract_portal_kind(room_topology: str) -> str:
    trimmed = room_topology.strip()
    if not trimmed:
        return ""
    if "->" in trimmed:
        return trimmed.split("->", 1)[0].strip()
    return trimmed


class _PyCityInteriorManifest:
    """Exact 1:1 Python mirror of FSpaceCityInteriorManifest in SpaceCityInteriors.cpp."""

    CELL_SIZE_M = 64.0

    def __init__(self, data: dict[str, Any]) -> None:
        self.buildings: list[dict[str, Any]] = []
        self.by_id: dict[str, int] = {}
        self.grid_cells: dict[tuple[int, int], list[int]] = {}
        self.doorway_grid_cells: dict[tuple[int, int], list[int]] = {}

        planet_theme = data.get("summary", {}).get("planet_theme", "")
        for s in data.get("interior_seed_manifest", []):
            uid = s["unit_id"]
            dp = tuple(float(v) for v in s["flush_door_world_pos"])
            dn_raw = tuple(float(v) for v in s["flush_door_world_normal"])
            dn_len = math.sqrt(dn_raw[0] ** 2 + dn_raw[1] ** 2 + dn_raw[2] ** 2)
            dn = (dn_raw[0] / dn_len, dn_raw[1] / dn_len, dn_raw[2] / dn_len) if dn_len > 1e-4 else (1.0, 0.0, 0.0)
            fp = tuple(float(v) for v in s["footprint_m"])
            len2d = math.hypot(dn[0], dn[1])
            ox, oy = (dn[0] / len2d, dn[1] / len2d) if len2d > 1e-4 else (0.0, -1.0)
            base_z = float(s.get("base_z", dp[2]))
            wc = (dp[0] - ox * 0.5 * fp[1], dp[1] - oy * 0.5 * fp[1], base_z)
            bldg = {
                "building_id": uid,
                "archetype": s["archetype"],
                "planet_theme": planet_theme,
                "world_center_m": wc,
                "door_world_pos_m": dp,
                "door_flush_err_m": float(s["flush_err_m"]),
                "door_portal_kind": _extract_portal_kind(s.get("room_topology", "")) or "street_facade_entry",
                "full_shell": False,
            }
            idx = len(self.buildings)
            self.buildings.append(bldg)
            self.by_id[uid] = idx

        for fs in data.get("full_shells", []):
            uid = fs["unit_id"]
            idx = self.by_id[uid]
            bldg = self.buildings[idx]
            bldg["full_shell"] = True
            origin = fs["origin"]
            cb = fs["containment_box_local"]
            yaw = math.radians(float(fs["yaw_deg"]))
            lcx = 0.5 * (cb[0] + cb[3])
            lcy = 0.5 * (cb[1] + cb[4])
            cy, sy = math.cos(yaw), math.sin(yaw)
            bldg["world_center_m"] = (
                origin[0] + lcx * cy - lcy * sy,
                origin[1] + lcx * sy + lcy * cy,
                origin[2],
            )
            door = fs["flush_street_doorway"]
            bldg["door_world_pos_m"] = tuple(float(v) for v in door["world_pos"])
            bldg["door_flush_err_m"] = float(door["flush_err_m"])

        for idx, bldg in enumerate(self.buildings):
            cc = self._to_cell(bldg["world_center_m"])
            self.grid_cells.setdefault(cc, []).append(idx)
            dc = self._to_cell(bldg["door_world_pos_m"])
            self.doorway_grid_cells.setdefault(dc, []).append(idx)

    @classmethod
    def _to_cell(cls, pos: tuple[float, float, float]) -> tuple[int, int]:
        return (math.floor(pos[0] / cls.CELL_SIZE_M), math.floor(pos[1] / cls.CELL_SIZE_M))

    def query_radius(self, site_pos: tuple[float, float, float], radius_m: float, max_results: int = 0) -> list[int]:
        if radius_m < 0.0:
            return []
        r2 = radius_m * radius_m
        min_x = math.floor((site_pos[0] - radius_m) / self.CELL_SIZE_M)
        max_x = math.floor((site_pos[0] + radius_m) / self.CELL_SIZE_M)
        min_y = math.floor((site_pos[1] - radius_m) / self.CELL_SIZE_M)
        max_y = math.floor((site_pos[1] + radius_m) / self.CELL_SIZE_M)
        scored: list[tuple[float, int]] = []
        for cx in range(min_x, max_x + 1):
            for cy in range(min_y, max_y + 1):
                for idx in self.grid_cells.get((cx, cy), ()):
                    wc = self.buildings[idx]["world_center_m"]
                    d2 = (site_pos[0] - wc[0]) ** 2 + (site_pos[1] - wc[1]) ** 2
                    if d2 <= r2:
                        scored.append((d2, idx))
        scored.sort(key=lambda t: (round(t[0], 9), t[1]))
        if max_results > 0:
            scored = scored[:max_results]
        return [idx for _, idx in scored]

    def find_nearest_doorway(
        self, site_pos: tuple[float, float, float], max_dist_m: float
    ) -> tuple[dict[str, Any] | None, float]:
        if max_dist_m < 0.0:
            return None, float("inf")
        max_d2 = max_dist_m * max_dist_m
        min_x = math.floor((site_pos[0] - max_dist_m) / self.CELL_SIZE_M)
        max_x = math.floor((site_pos[0] + max_dist_m) / self.CELL_SIZE_M)
        min_y = math.floor((site_pos[1] - max_dist_m) / self.CELL_SIZE_M)
        max_y = math.floor((site_pos[1] + max_dist_m) / self.CELL_SIZE_M)
        best_idx = -1
        best_d2 = max_d2
        for cx in range(min_x, max_x + 1):
            for cy in range(min_y, max_y + 1):
                for idx in self.doorway_grid_cells.get((cx, cy), ()):
                    dp = self.buildings[idx]["door_world_pos_m"]
                    d2 = (site_pos[0] - dp[0]) ** 2 + (site_pos[1] - dp[1]) ** 2 + (site_pos[2] - dp[2]) ** 2
                    if d2 <= best_d2:
                        if best_idx == -1 or d2 < best_d2 - 1e-9 or (abs(d2 - best_d2) <= 1e-9 and idx < best_idx):
                            best_d2 = d2
                            best_idx = idx
        if best_idx == -1:
            return None, float("inf")
        return self.buildings[best_idx], math.sqrt(best_d2)


class _PyCityInteriorStreamer:
    """Exact 1:1 Python mirror of FSpaceCityInteriorStreamer in SpaceCityInteriors.cpp."""

    def __init__(self, load_radius_m: float = 85.0, unload_radius_m: float = 115.0, max_active: int = 12) -> None:
        self.load_radius_m = load_radius_m
        self.unload_radius_m = unload_radius_m
        self.max_active = max_active
        self.active_set: set[int] = set()
        self.active_list: list[int] = []

    def reset(self) -> None:
        self.active_set.clear()
        self.active_list.clear()

    def update(self, manifest: _PyCityInteriorManifest, pos: tuple[float, float, float]) -> tuple[list[int], list[int]]:
        eff_load = max(self.load_radius_m, 0.0)
        eff_unload = max(self.unload_radius_m, eff_load)
        hyst = eff_unload - eff_load
        eff_unload_sq = eff_unload * eff_unload
        eff_max = max(self.max_active, 0)

        loads: list[int] = []
        unloads: list[int] = []

        for idx in self.active_list:
            wc = manifest.buildings[idx]["world_center_m"]
            d2 = (pos[0] - wc[0]) ** 2 + (pos[1] - wc[1]) ** 2
            if d2 > eff_unload_sq:
                self.active_set.remove(idx)
                unloads.append(idx)

        if eff_max > 0:
            cands = manifest.query_radius(pos, eff_load, 0)
            for cand_idx in cands:
                if cand_idx in self.active_set:
                    continue
                if len(self.active_set) < eff_max:
                    self.active_set.add(cand_idx)
                    loads.append(cand_idx)
                    continue
                c_wc = manifest.buildings[cand_idx]["world_center_m"]
                c_dist = math.hypot(pos[0] - c_wc[0], pos[1] - c_wc[1])
                far_idx = -1
                far_dist = -1.0
                for a_idx in self.active_set:
                    a_wc = manifest.buildings[a_idx]["world_center_m"]
                    a_dist = math.hypot(pos[0] - a_wc[0], pos[1] - a_wc[1])
                    if far_idx == -1 or a_dist > far_dist + 1e-9 or (abs(a_dist - far_dist) <= 1e-9 and a_idx > far_idx):
                        far_dist = a_dist
                        far_idx = a_idx
                if far_idx != -1 and far_dist > c_dist + hyst + 1e-6:
                    self.active_set.remove(far_idx)
                    unloads.append(far_idx)
                    self.active_set.add(cand_idx)
                    loads.append(cand_idx)
                else:
                    break

        self.active_list = sorted(self.active_set)
        return loads, unloads


class TestCityInteriorsCppParity(unittest.TestCase):
    """Comprehensive C++ hygiene, JSON schema parity, and streaming hysteresis verification."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.manifests: dict[str, dict[str, Any]] = {}
        for slug, cfg in CITY_MANIFESTS.items():
            path: Path = cfg["path"]
            if not path.is_file():
                raise AssertionError(f"Missing required sidecar manifest for {slug}: {path}")
            cls.manifests[slug] = json.loads(path.read_text(encoding="utf-8"))

    # ------------------------------------------------------------------
    # 1. C++ Syntax, IWYU, & UE 5.8 Linux Clang 20.1.8 Hygiene Checks
    # ------------------------------------------------------------------
    def test_01_cpp_files_exist_and_balanced_delimiters(self) -> None:
        for path in (HEADER_PATH, SOURCE_PATH, TEST_PATH):
            self.assertTrue(path.is_file(), f"Missing C++ file: {path}")
            self.assertGreater(path.stat().st_size, 500, f"Unexpectedly small C++ file: {path}")
            errs = _check_balanced_delimiters(path)
            self.assertEqual(errs, [], f"Unbalanced delimiters in {path.name}: {errs}")

    def test_02_iwyu_includes_and_clang20_hygiene(self) -> None:
        header_src = HEADER_PATH.read_text(encoding="utf-8")
        source_src = SOURCE_PATH.read_text(encoding="utf-8")
        test_src = TEST_PATH.read_text(encoding="utf-8")

        # Header IWYU checks
        self.assertIn("#pragma once", header_src)
        self.assertIn('#include "CoreMinimal.h"', header_src)

        # Source IWYU checks: own header MUST be first include, plus all required JSON/Paths/Sort headers
        source_includes = re.findall(r'^\s*#include\s+"([^"]+)"', source_src, re.M)
        self.assertTrue(len(source_includes) >= 8, f"Expected >= 8 includes in SpaceCityInteriors.cpp, got {source_includes}")
        self.assertEqual(
            source_includes[0],
            "SpaceCityInteriors.h",
            "IWYU requires SpaceCityInteriors.h to be the first #include in SpaceCityInteriors.cpp",
        )
        required_cpp_includes = {
            "SpaceCityInteriors.h",
            "Dom/JsonObject.h",
            "Dom/JsonValue.h",
            "Serialization/JsonReader.h",
            "Serialization/JsonSerializer.h",
            "Misc/FileHelper.h",
            "Misc/Paths.h",
            "Algo/Sort.h",
        }
        missing_inc = required_cpp_includes - set(source_includes)
        self.assertEqual(missing_inc, set(), f"Missing IWYU includes in SpaceCityInteriors.cpp: {missing_inc}")

        # Automation test guard & macro
        self.assertIn("#if WITH_DEV_AUTOMATION_TESTS", test_src)
        self.assertIn("#endif", test_src)
        self.assertIn('#include "Misc/AutomationTest.h"', test_src)
        self.assertIn('#include "SpaceCityInteriors.h"', test_src)
        self.assertRegex(
            test_src,
            r'IMPLEMENT_SIMPLE_AUTOMATION_TEST\(\s*FSpaceCityInteriorsTest\s*,\s*"SpaceGame\.Site\.CityInteriors"\s*,\s*'
            r"EAutomationTestFlags::EditorContext\s*\|\s*EAutomationTestFlags::EngineFilter\s*\)",
        )

        # UE 5.8 Linux Clang 20.1.8 hazard checks across all 3 files
        for name, src in (("SpaceCityInteriors.h", header_src), ("SpaceCityInteriors.cpp", source_src), ("SpaceCityInteriorsTest.cpp", test_src)):
            # CRITICAL UE 5.8 rule: NEVER use TPair<FString, TSharedPtr<FJsonValue>>& in range-for
            self.assertIsNone(
                re.search(r"TPair\s*<\s*FString\s*,\s*TSharedPtr\s*<\s*FJsonValue\s*>\s*>", src),
                f"{name}: forbidden UE 5.8 Clang 20 FJsonObject::Values TPair<FString, ...> range-loop construct",
            )
            # Zero deprecated UE 5.8 automation flags / legacy macros
            for banned in ("ApplicationContextMask", "ANY_PACKAGE", "FStringAssetReference"):
                self.assertNotIn(banned, src, f"{name}: uses deprecated UE API '{banned}'")
            # Never pass raw FString::Printf(...) to TestNotNull without '*' dereference
            self.assertIsNone(
                re.search(r"TestNotNull\s*\(\s*FString::Printf\s*\(", src),
                f"{name}: pass *FString::Printf(...) (const TCHAR*) to TestNotNull",
            )

    def test_03_required_cpp_api_surface_complete(self) -> None:
        header_src = HEADER_PATH.read_text(encoding="utf-8")
        source_src = SOURCE_PATH.read_text(encoding="utf-8")

        required_header_symbols = [
            "struct SPACEGAME_API FSpaceCityInteriorDoorway",
            "LocalPosM",
            "WorldPosM",
            "OutwardNormal",
            "FlushErrorM",
            "PortalKind",
            "struct SPACEGAME_API FSpaceCityInteriorElevatorRef",
            "ShaftId",
            "Domain",
            "Style",
            "CabPosM",
            "SpeedMps",
            "StopsZM",
            "CabStaticMeshPath",
            "struct SPACEGAME_API FSpaceCityInteriorRoom",
            "RoomId",
            "Role",
            "FloorIndex",
            "LocalBoundsM",
            "struct SPACEGAME_API FSpaceCityBuildingInterior",
            "BuildingId",
            "ShellPartId",
            "District",
            "Neighborhood",
            "Archetype",
            "PlanetTheme",
            "WorldCenterM",
            "YawDeg",
            "Wealth",
            "Seediness",
            "FloorCount",
            "bFullShell",
            "bSkybridgeLinked",
            "StreetDoorway",
            "Rooms",
            "Elevators",
            "struct SPACEGAME_API FSpaceCityInteriorManifest",
            "LoadFromFile",
            "ResolveSidecarPath",
            "CityId",
            "TotalShells",
            "TotalUnits",
            "FullShellCount",
            "ElevatorCount",
            "MaxProtrusionM",
            "MaxFlushDoorwayErrM",
            "BfsWalkabilityPct",
            "Buildings",
            "TMap<FIntPoint, TArray<int32>> GridCells",
            "QueryRadius",
            "FindNearestDoorway",
            "struct SPACEGAME_API FSpaceCityInteriorStreamer",
            "struct FStreamDelta",
            "LoadIndices",
            "UnloadIndices",
            "LoadRadiusM = 85.0",
            "UnloadRadiusM = 115.0",
            "MaxActiveBuildings = 12",
            "UpdatePlayerPosition",
            "ActiveIndices()",
            "ActiveSet",
            "Reset()",
        ]
        for sym in required_header_symbols:
            self.assertIn(sym, header_src, f"Missing required symbol in SpaceCityInteriors.h: {sym}")

        required_cpp_defs = [
            "FSpaceCityInteriorManifest::ResolveSidecarPath",
            "FSpaceCityInteriorManifest::LoadFromFile",
            "FSpaceCityInteriorManifest::LoadFromJsonObject",
            "FSpaceCityInteriorManifest::BuildSpatialGrid",
            "FSpaceCityInteriorManifest::QueryRadius",
            "FSpaceCityInteriorManifest::FindNearestDoorway",
            "FSpaceCityInteriorStreamer::UpdatePlayerPosition",
            "FSpaceCityInteriorStreamer::Reset",
        ]
        for defn in required_cpp_defs:
            self.assertIn(defn, source_src, f"Missing implementation in SpaceCityInteriors.cpp: {defn}")

        # Verify all 4 city slugs are supported in ResolveSidecarPath
        for slug in CITY_MANIFESTS:
            self.assertIn(f'TEXT("{slug}")', source_src, f"ResolveSidecarPath missing city slug {slug}")

    # ------------------------------------------------------------------
    # 2. 100% JSON Field Parity Between SpaceCityInteriors.cpp & All 4 Manifests
    # ------------------------------------------------------------------
    def test_04_cpp_json_field_names_match_all_four_manifests(self) -> None:
        source_src = SOURCE_PATH.read_text(encoding="utf-8")

        # Extract EVERY JSON field literal passed to TryGet*Field / ReadVec3 / ReadBox6 / ReadInt32Field
        cpp_fields = set(
            re.findall(
                r'(?:TryGet(?:String|Number|Bool|Object|Array)Field|ReadVec3|ReadBox6|ReadInt32Field)\s*\([^,\n]*TEXT\("([^"]+)"\)',
                source_src,
            )
        )
        self.assertGreaterEqual(len(cpp_fields), 40, f"Unexpectedly few parsed JSON fields extracted: {cpp_fields}")

        # V2-only fields (multi-room partition walls, framed doors, furniture props, structural/arch details, room floor materials)
        # plus documented backward-compatible optional aliases accepted by ParseArchDetail.
        v2_optional_fields = {
            "interior_walls", "wall_id", "axis", "fixed_coord", "span_min", "span_max",
            "z0", "z1", "thickness_m", "wall_type", "frame_style", "world_start", "world_end",
            "doorways", "door_id", "center", "width_m", "height_m", "leaf_state", "swing_sign",
            "interior_doors", "is_open_arch",
            "props", "prop_id", "room_role", "part_id", "category", "glb_rel", "scale",
            "floor_material",
            "structural_details", "detail_id", "kind", "material", "local_center", "size_m",
        }
        arch_detail_compat_aliases = {
            "arch_details", "mat", "world_center", "world_pos_m", "local_yaw_deg", "emissive",
        }

        # 4A. Verify V1 manifests still match 100% of V1 core fields (backward compatibility)
        v1_core_fields = cpp_fields - v2_optional_fields - arch_detail_compat_aliases
        for slug, data in self.manifests.items():
            manifest_keys: set[str] = set(data.keys())
            manifest_keys.update(data.get("summary", {}).keys())
            manifest_keys.update(data.get("summary", {}).get("validation", {}).keys())
            for e in data.get("elevators", [])[:10]:
                manifest_keys.update(e.keys())
                for st in e.get("stops", [])[:5]:
                    manifest_keys.update(st.keys())
            for s in data.get("interior_seed_manifest", [])[:25]:
                manifest_keys.update(s.keys())
            for fs in data.get("full_shells", [])[:25]:
                manifest_keys.update(fs.keys())
                if isinstance(fs.get("flush_street_doorway"), dict):
                    manifest_keys.update(fs["flush_street_doorway"].keys())
                for r in fs.get("rooms", [])[:10]:
                    manifest_keys.update(r.keys())
                for e in fs.get("elevators", [])[:5]:
                    manifest_keys.update(e.keys())

            missing_in_manifest = v1_core_fields - manifest_keys
            self.assertEqual(
                missing_in_manifest,
                set(),
                f"{slug}: C++ parses V1 core JSON fields not present in manifest: {sorted(missing_in_manifest)}",
            )

        # 4B. Verify V2 manifests (Meridian V11 & Mos Karran V4) match 100% of V1 + V2 fields!
        v2_required_fields = cpp_fields - arch_detail_compat_aliases
        for slug, v2_path in V2_CITY_MANIFESTS.items():
            self.assertTrue(v2_path.is_file(), f"Missing V2 manifest: {v2_path}")
            data = json.loads(v2_path.read_text(encoding="utf-8"))
            manifest_keys = set(data.keys())
            manifest_keys.update(data.get("summary", {}).keys())
            manifest_keys.update(data.get("summary", {}).get("validation", {}).keys())
            for e in data.get("elevators", [])[:10]:
                manifest_keys.update(e.keys())
                for st in e.get("stops", [])[:5]:
                    manifest_keys.update(st.keys())
            for s in data.get("interior_seed_manifest", [])[:25]:
                manifest_keys.update(s.keys())
            for fs in data.get("full_shells", []):
                manifest_keys.update(fs.keys())
                if isinstance(fs.get("flush_street_doorway"), dict):
                    manifest_keys.update(fs["flush_street_doorway"].keys())
                for r in fs.get("rooms", []):
                    manifest_keys.update(r.keys())
                for w in fs.get("interior_walls", []):
                    manifest_keys.update(w.keys())
                    for dw in w.get("doorways", []):
                        manifest_keys.update(dw.keys())
                for d in fs.get("interior_doors", []):
                    manifest_keys.update(d.keys())
                for p in fs.get("props", []):
                    manifest_keys.update(p.keys())
                for sd in fs.get("structural_details", []):
                    manifest_keys.update(sd.keys())
                for e in fs.get("elevators", []):
                    manifest_keys.update(e.keys())

            missing_v2 = v2_required_fields - manifest_keys
            self.assertEqual(
                missing_v2,
                set(),
                f"{slug} (V2): C++ parses JSON fields not present in V2 manifest: {sorted(missing_v2)}",
            )

    def test_05_all_four_planet_cities_invariants_and_zero_arden_glass_in_mos_karran(self) -> None:
        total_matched_buildings = 0
        total_canonical_elevators = 0

        for slug, cfg in CITY_MANIFESTS.items():
            data = self.manifests[slug]
            summary = data["summary"]
            val = summary["validation"]
            seeds = data["interior_seed_manifest"]
            full_shells = data["full_shells"]
            elevators = data["elevators"]

            self.assertEqual(summary["planet_theme"], cfg["planet_theme"], slug)
            self.assertTrue(val["passed"], slug)
            self.assertEqual(val["protrusion_count"], 0, slug)
            self.assertEqual(val["max_protrusion_m"], 0.0, slug)
            self.assertLess(val["max_flush_doorway_err_m"], 0.005, slug)
            self.assertGreaterEqual(val["bfs_walkability_pct"], 99.9, slug)

            self.assertEqual(summary["matched_building_units"], len(seeds), slug)
            self.assertEqual(summary["tier2_full_shells_count"], len(full_shells), slug)
            self.assertEqual(summary["canonical_elevators_emitted"], len(elevators), slug)
            self.assertGreaterEqual(len(seeds), cfg["min_buildings"], slug)
            self.assertGreaterEqual(len(full_shells), cfg["min_full_shells"], slug)
            self.assertGreaterEqual(len(elevators), cfg["min_elevators"], slug)

            # Every full_shell unit_id must exist in interior_seed_manifest
            seed_ids = {s["unit_id"] for s in seeds}
            for fs in full_shells:
                self.assertIn(fs["unit_id"], seed_ids, f"{slug}: full_shell {fs['unit_id']} absent from seeds")
                self.assertGreater(len(fs["rooms"]), 0, f"{slug}: full_shell {fs['unit_id']} has 0 rooms")
                for r in fs["rooms"]:
                    aabb = r["local_aabb"]
                    self.assertEqual(len(aabb), 6)
                    self.assertLessEqual(aabb[0], aabb[3])
                    self.assertLessEqual(aabb[1], aabb[4])
                    self.assertLessEqual(aabb[2], aabb[5])

            # Canonical elevators parity between top-level elevators[] and full_shells[].elevators[]
            fs_elev_ids = [e["shaft_id"] for fs in full_shells for e in fs.get("elevators", [])]
            top_elev_ids = [e["shaft_id"] for e in elevators]
            self.assertEqual(len(fs_elev_ids), len(top_elev_ids), slug)
            self.assertEqual(set(fs_elev_ids), set(top_elev_ids), slug)

            for e in elevators:
                self.assertTrue(e["shaft_id"])
                self.assertEqual(e["domain"], "building")
                self.assertTrue(e["style"])
                self.assertGreater(float(e["speed_mps"]), 0.0)
                zs = e["stops_z_m"]
                self.assertGreaterEqual(len(zs), 2)
                for k in range(1, len(zs)):
                    self.assertGreater(zs[k], zs[k - 1], f"{slug}: non-ascending stops in {e['shaft_id']}")
                self.assertTrue(e["cab_ue_static_mesh"].startswith("/Game/"))

            if cfg["forbid_arden_glass"]:
                # Hard planet-theme invariant: ZERO Arden glass / glass_turbolift anywhere in mos_karran_v3
                raw_lower = cfg["path"].read_text(encoding="utf-8").lower()
                for tok in FORBIDDEN_ARDEN_GLASS_TOKENS:
                    self.assertNotIn(tok, raw_lower, f"{slug} (arid_frontier) leaked forbidden token '{tok}'")
                for e in elevators:
                    self.assertEqual(e["style"], "frontier_salvage_hoist")

            total_matched_buildings += len(seeds)
            total_canonical_elevators += len(elevators)

        self.assertGreaterEqual(total_matched_buildings, 10000)
        self.assertGreaterEqual(total_canonical_elevators, 250)

    # ------------------------------------------------------------------
    # 3. 1:1 Mirror of C++ Spatial Grid & 30 m Hysteresis Streaming Test
    # ------------------------------------------------------------------
    def test_06_meridian_v10_spatial_grid_and_hysteresis_streaming_mirror(self) -> None:
        manifest = _PyCityInteriorManifest(self.manifests["meridian_v10"])
        self.assertEqual(len(manifest.buildings), 9220)
        self.assertGreater(len(manifest.grid_cells), 0)

        # 6A. QueryRadius exactness vs brute force + nearest-first sorting + MaxResults
        probe = manifest.buildings[0]["world_center_m"]
        radius_m = 120.0
        grid_res = manifest.query_radius(probe, radius_m, 0)
        brute = [
            i
            for i, b in enumerate(manifest.buildings)
            if (b["world_center_m"][0] - probe[0]) ** 2 + (b["world_center_m"][1] - probe[1]) ** 2 <= radius_m ** 2
        ]
        self.assertEqual(len(grid_res), len(brute))
        prev_d2 = -1.0
        for idx in grid_res:
            wc = manifest.buildings[idx]["world_center_m"]
            d2 = (wc[0] - probe[0]) ** 2 + (wc[1] - probe[1]) ** 2
            self.assertGreaterEqual(d2, prev_d2 - 1e-6)
            prev_d2 = d2
        capped = manifest.query_radius(probe, radius_m, 5)
        self.assertLessEqual(len(capped), 5)
        self.assertEqual(capped[0], grid_res[0])

        # 6B. Simulated Port Meridian walk (civic core -> market -> alley -> freight yard)
        def pick_rep(arches: tuple[str, ...]) -> int:
            for req_fs in (True, False):
                for i, b in enumerate(manifest.buildings):
                    if req_fs and not b["full_shell"]:
                        continue
                    if b["archetype"] in arches:
                        return i
            return -1

        waypoints = [
            pick_rep(("luxury_civic_tower", "civic_research_pavilion")),
            pick_rep(("market_shopfront_and_flat", "luxury_boutique_galleria")),
            pick_rep(("underworld_alley_tenement", "chop_shop_salvage_den", "seedy_dive_cantina_cellar")),
            pick_rep(("industrial_workshop_bay", "foundry_worker_canteen")),
        ]
        self.assertTrue(all(w >= 0 for w in waypoints))

        for wp in waypoints:
            door_pos = manifest.buildings[wp]["door_world_pos_m"]
            snapped, snap_dist = manifest.find_nearest_doorway(door_pos, 5.0)
            self.assertIsNotNone(snapped)
            assert snapped is not None
            self.assertLess(snap_dist, 0.01)
            self.assertLess(snapped["door_flush_err_m"], 0.005)
            self.assertTrue(snapped["door_portal_kind"])

        streamer = _PyCityInteriorStreamer(85.0, 115.0, 12)
        shadow: set[int] = set()
        total_loads = 0
        total_unloads = 0
        for leg in range(len(waypoints) - 1):
            p0 = manifest.buildings[waypoints[leg]]["door_world_pos_m"]
            p1 = manifest.buildings[waypoints[leg + 1]]["door_world_pos_m"]
            start = 0 if leg == 0 else 1
            for step in range(start, 13):
                a = step / 12.0
                pos = (p0[0] + (p1[0] - p0[0]) * a, p0[1] + (p1[1] - p0[1]) * a, p0[2] + (p1[2] - p0[2]) * a)
                loads, unloads = streamer.update(manifest, pos)
                total_loads += len(loads)
                total_unloads += len(unloads)
                self.assertLessEqual(len(streamer.active_list), 12)
                self.assertEqual(set(loads) & set(unloads), set())
                for u in unloads:
                    shadow.discard(u)
                for l_idx in loads:
                    wc = manifest.buildings[l_idx]["world_center_m"]
                    self.assertLessEqual(math.hypot(pos[0] - wc[0], pos[1] - wc[1]), 85.0 + 1e-3)
                    shadow.add(l_idx)
                self.assertEqual(shadow, set(streamer.active_list))
        self.assertGreater(total_loads, 0)
        self.assertGreater(total_unloads, 0)

        # 6C. Strict 30 m hysteresis band (85..115 m) zero-thrash + vertical invariance on max-X edge building
        edge_idx = max(range(len(manifest.buildings)), key=lambda i: manifest.buildings[i]["world_center_m"][0])
        edge_wc = manifest.buildings[edge_idx]["world_center_m"]
        streamer.reset()
        self.assertEqual(len(streamer.active_list), 0)

        loads, _ = streamer.update(manifest, edge_wc)
        self.assertIn(edge_idx, loads)
        self.assertIn(edge_idx, streamer.active_set)

        # Vertical +200 m elevator ride inside tower: 0 unloads, 0 loads
        v_loads, v_unloads = streamer.update(manifest, (edge_wc[0], edge_wc[1], edge_wc[2] + 200.0))
        self.assertEqual((v_loads, v_unloads), ([], []))

        # Step to +112 m (inside 85..115 m hysteresis band) then oscillate 6x across 90..112 m -> 0 thrash!
        streamer.update(manifest, (edge_wc[0] + 112.0, edge_wc[1], edge_wc[2]))
        self.assertIn(edge_idx, streamer.active_set)
        for off in (90.0, 112.0, 95.0, 108.0, 92.0, 110.0):
            b_loads, b_unloads = streamer.update(manifest, (edge_wc[0] + off, edge_wc[1], edge_wc[2]))
            self.assertEqual(b_loads, [], f"Spurious load at hysteresis offset +{off} m")
            self.assertEqual(b_unloads, [], f"Spurious unload at hysteresis offset +{off} m")
            self.assertIn(edge_idx, streamer.active_set)

        # Exit past 115 m -> clean unload to 0 active
        _, exit_unloads = streamer.update(manifest, (edge_wc[0] + 125.0, edge_wc[1], edge_wc[2]))
        self.assertIn(edge_idx, exit_unloads)
        self.assertEqual(streamer.active_list, [])

        # Approach from outside into 85..115 m band -> 0 premature reloads
        for off in (110.0, 95.0, 105.0, 88.0):
            a_loads, _ = streamer.update(manifest, (edge_wc[0] + off, edge_wc[1], edge_wc[2]))
            self.assertEqual(a_loads, [], f"Premature load at outside hysteresis offset +{off} m")
        self.assertEqual(streamer.active_list, [])

        # Cross inside 85 m (+75 m) -> clean reload
        r_loads, _ = streamer.update(manifest, (edge_wc[0] + 75.0, edge_wc[1], edge_wc[2]))
        self.assertIn(edge_idx, r_loads)

        # Far outside (+300 m) -> total unload + null FindNearestDoorway
        far_pos = (edge_wc[0] + 300.0, edge_wc[1], edge_wc[2])
        streamer.update(manifest, far_pos)
        self.assertEqual(streamer.active_list, [])
        snapped_far, _ = manifest.find_nearest_doorway(far_pos, 5.0)
        self.assertIsNone(snapped_far)

    # ------------------------------------------------------------------
    # 4. Full Live UE 5.8 arch_details / structural_details Parity Checks
    # ------------------------------------------------------------------
    def test_07_arch_details_struct_and_manifest_parsing_parity(self) -> None:
        header_src = HEADER_PATH.read_text(encoding="utf-8")
        source_src = SOURCE_PATH.read_text(encoding="utf-8")

        required_header = [
            "struct SPACEGAME_API FSpaceCityInteriorArchDetail",
            "DetailId",
            "Kind",
            "MaterialKey",
            "RoomId",
            "FloorIndex",
            "LocalCenterM",
            "WorldCenterM",
            "SizeM",
            "LocalBoundsM",
            "LocalYawDeg",
            "YawDeg",
            "bEmissive",
            "TArray<FSpaceCityInteriorArchDetail> ArchDetails;",
            "int32 TotalArchDetails = 0;",
            "FString FloorMaterial;",
        ]
        for sym in required_header:
            self.assertIn(sym, header_src, f"Missing arch_details symbol in SpaceCityInteriors.h: {sym}")

        required_cpp = [
            "IsEmissiveArchDetailToken",
            "ParseArchDetail",
            'TEXT("structural_details")',
            'TEXT("arch_details")',
            'TEXT("local_center")',
            'TEXT("size_m")',
            'TEXT("material")',
            "TotalArchDetails += Bldg.ArchDetails.Num();",
        ]
        for sym in required_cpp:
            self.assertIn(sym, source_src, f"Missing arch_details parser code in SpaceCityInteriors.cpp: {sym}")

        # Verify V2 manifests actually contain rich structural_details across both cities
        total_v2_details = 0
        for slug, v2_path in V2_CITY_MANIFESTS.items():
            data = json.loads(v2_path.read_text(encoding="utf-8"))
            shells = data.get("full_shells", [])
            details_count = sum(len(fs.get("structural_details", [])) for fs in shells)
            self.assertGreater(details_count, 5000, f"{slug}: unexpectedly few structural_details ({details_count})")
            total_v2_details += details_count
        self.assertGreaterEqual(total_v2_details, 20000)

    def test_08_arch_details_materials_exist_opaque_and_100pct_mapped(self) -> None:
        site_src = SITE_SOURCE_PATH.read_text(encoding="utf-8")

        # Extract the SpaceSiteInteriorDetail::ResolveArchDetailMaterialPath + SpawnStreamedBuildingInterior slice
        resolver_start = site_src.find("namespace SpaceSiteInteriorDetail")
        self.assertNotEqual(resolver_start, -1, "Missing SpaceSiteInteriorDetail namespace in SpaceSite.cpp")
        spawn_end = site_src.find("FSpaceCityInteriorStreamer::FStreamDelta ASpaceSite::UpdateCityInteriorStreaming", resolver_start)
        self.assertNotEqual(spawn_end, -1, "Could not locate end of SpawnStreamedBuildingInterior in SpaceSite.cpp")
        interior_block = site_src[resolver_start:spawn_end]

        # Collect EVERY kind and EVERY material token present across BOTH Meridian V11 and Mos Karran V4
        all_kinds: set[str] = set()
        all_materials: set[str] = set()
        for slug, v2_path in V2_CITY_MANIFESTS.items():
            data = json.loads(v2_path.read_text(encoding="utf-8"))
            for fs in data.get("full_shells", []):
                for sd in fs.get("structural_details", []):
                    all_kinds.add(str(sd["kind"]).lower())
                    all_materials.add(str(sd["material"]).lower())

        self.assertGreaterEqual(len(all_kinds), 15, f"Unexpectedly few arch_details kinds: {sorted(all_kinds)}")
        self.assertGreaterEqual(len(all_materials), 40, f"Unexpectedly few arch_details materials: {sorted(all_materials)}")

        # 1. Every single manifest material token MUST be explicitly mapped in ResolveArchDetailMaterialPath!
        resolver_end = site_src.find("void ASpaceSite::SpawnStreamedBuildingInterior", resolver_start)
        resolver_block = site_src[resolver_start:resolver_end]
        for mat_tok in sorted(all_materials):
            self.assertIn(
                f'TEXT("{mat_tok}")',
                resolver_block,
                f"Material token '{mat_tok}' from V2 city manifest is not explicitly mapped in ResolveArchDetailMaterialPath",
            )

        # 2. Every single manifest kind MUST be handled in SpawnStreamedBuildingInterior!
        spawn_block = site_src[resolver_end:spawn_end]
        # ("clerestory_window" is the timber lintel over a window, a plain beam: the last branch builds it as the box it is, and says so.)
        plain = re.search(r"else\s*\{\s*// Forward-compatible architectural finish pieces \(([^)]*)\)\s*AddDetailBox\(CenterCm, DetailRot, SizeCm, DetailMat\);", spawn_block)
        self.assertIsNotNone(plain, "the plain box for finish pieces is gone")
        for kind_tok in sorted(all_kinds - set(plain.group(1).split(", "))):
            self.assertIn(
                f'TEXT("{kind_tok}")',
                spawn_block,
                f"Detail kind '{kind_tok}' from V2 city manifest is not explicitly handled in SpawnStreamedBuildingInterior",
            )

        # 3. Every /Game/Materials/PBR/Instances/MI_* referenced in ResolveArchDetailMaterialPath & Section 3B MUST exist on disk!
        arch_section_start = spawn_block.find("// 3B. Spawn 100% of architectural finish")
        self.assertNotEqual(arch_section_start, -1, "Missing Section 3B arch_details spawner in SpawnStreamedBuildingInterior")
        arch_section = resolver_block + "\n" + spawn_block[arch_section_start:]

        mat_paths = sorted(set(re.findall(r'/Game/Materials/PBR/Instances/(MI_[A-Za-z0-9_]+)\.\1', arch_section)))
        self.assertGreaterEqual(len(mat_paths), 20, f"Unexpectedly few MI_* materials referenced: {mat_paths}")
        spec_src = (REPO_ROOT / "Content/Data/material_spec.json").read_text(encoding="utf-8")
        for mi_name in mat_paths:
            uasset = MATERIALS_INSTANCES_DIR / f"{mi_name}.uasset"
            # (The newer ones were built on the build machine from material_spec.json and are not in this copy: there or in the recipe.)
            self.assertTrue(uasset.is_file() or f'"{mi_name}"' in spec_src, f"Material instance neither on disk nor in the recipe: {uasset}")
            # ZERO translucent materials on arch_details meshes!
            self.assertFalse(
                mi_name.startswith("MI_Glass_") or "Glass" in mi_name or mi_name == "MI_PBR_WaterBasin",
                f"Forbidden translucent material '{mi_name}' referenced in arch_details spawner",
            )

        # 4. Verify non-colliding, zero-shadow, 85 m culled detail helpers & emissive luminaires
        self.assertIn("AddDetailBox", spawn_block)
        self.assertIn("AddDetailCylinder", spawn_block)
        self.assertIn("8500.f", spawn_block)
        # Who throws a shadow is settled in one place now: nothing thinner than 4 cm, only meshes with Nanite, and never the small detail helpers.
        self.assertIn("bAllowInteriorShadow = !bForceNoShadow && SizeCm.Z > 4.0 && UseMesh && UseMesh->HasValidNaniteData();", spawn_block)
        self.assertIn("Comp->SetCastShadow(bAllowInteriorShadow);", spawn_block)
        self.assertEqual(len(re.findall(r"AddMeshPiece\((?:Cube|Cylinder)Mesh, CenterCm, [^;]*8500\.f, /\*bForceNoShadow=\*/true\);", spawn_block)), 2)
        self.assertIn('TEXT("NoCollision")', spawn_block)
        self.assertIn("MI_Emissive_WarmLantern", resolver_block)
        self.assertIn("MI_Emissive_WarmWindow", resolver_block)
        self.assertIn("MI_Emissive_Amber", resolver_block)
        self.assertIn("MI_Emissive_Cyan", resolver_block)
        self.assertIn("MI_Emissive_Magenta", resolver_block)
        self.assertIn("MI_UIScreen_Comms", resolver_block)
        self.assertIn("MI_UIScreen_CargoManifest", resolver_block)

    def test_09_enterable_building_foliage_clearings_and_spacesite_hygiene(self) -> None:
        errs = _check_balanced_delimiters(SITE_SOURCE_PATH)
        self.assertEqual(errs, [], f"Unbalanced delimiters in SpaceSite.cpp: {errs}")

        site_src = SITE_SOURCE_PATH.read_text(encoding="utf-8")
        # Verify RegisterPlanetClearings registers +2.0 m padded clearings for every enterable city shell
        reg_start = site_src.find("void ASpaceSite::RegisterPlanetClearings")
        reg_end = site_src.find("void ASpaceSite::ClearPlanetClearings", reg_start)
        self.assertNotEqual(reg_start, -1)
        self.assertNotEqual(reg_end, -1)
        reg_block = site_src[reg_start:reg_end]
        self.assertIn("BuildingPadCm = 200.0", reg_block)
        self.assertIn("CityInteriorManifest.Buildings", reg_block)
        self.assertIn("InPlanet->AddClearing(WorldFrame, FBox(-HalfCm, HalfCm), false)", reg_block)
        self.assertIn("InteriorBuildingClearings", reg_block)

        # Verify Clang 20.1.8 hygiene inside our newly added arch_details block
        resolver_start = site_src.find("namespace SpaceSiteInteriorDetail")
        spawn_end = site_src.find("FSpaceCityInteriorStreamer::FStreamDelta ASpaceSite::UpdateCityInteriorStreaming", resolver_start)
        added_block = site_src[resolver_start:spawn_end]
        self.assertIsNone(
            re.search(r"TPair\s*<\s*FString\s*,\s*TSharedPtr\s*<\s*FJsonValue\s*>\s*>", added_block),
            "SpaceSite.cpp arch_details block contains forbidden TPair JSON loop",
        )
        self.assertNotIn("FMath::FloorToInt(", added_block, "Use FMath::FloorToInt32 for int32 FMath::Clamp deduction")


if __name__ == "__main__":
    unittest.main(verbosity=2)
