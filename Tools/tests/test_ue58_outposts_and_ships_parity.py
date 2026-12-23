#!/usr/bin/env python3
"""Full Project Live UE 5.8 Outpost, Ship & Legacy Nanite Material Parity Audit.

Covers everything outside the two flagship cities (`meridian_v2.json` and
`mos_karran_v2.json`, which are audited by `test_city_ue58_asset_parity.py`):
  1. All 50 Arden modular V2 locations (`Content/Places/arden_loc_01..50.json`),
  2. All remaining modular V2 places (`kharis_loc_*`, `kharis_prime_v1`,
     `mos_karran_v1`, `cinder_obsidian_v1`, `vesper_frostveil_v1`),
  3. All 30 legacy block places (`Content/Places/trial_*.json`, `world_*.json`),
  4. All 6 monolithic places (`anchorage`, `kiln`, `meridian`, `outpost`, `station`, `tycho`),
  5. All 8 V7 hero ships under `Content/Art/Ships/V7/` (visual + `_c` collision `.uasset`s),
  6. Every legacy `M_*.uasset` folder under `Content/Places/` and `Content/Ships/`,
     cross-checked against `LEGACY_NANITE_MATERIAL_FOLDERS` in
     `Tools/unreal/remap_v6_ships_inplace.py`.

Usage:
    python3 -m unittest Tools/tests/test_ue58_outposts_and_ships_parity.py -v
    python3 Tools/tests/test_ue58_outposts_and_ships_parity.py --report
"""

from __future__ import annotations

import ast
import json
import os
import sys
import unittest
from collections import defaultdict
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from test_city_ue58_asset_parity import (  # noqa: E402
    CONTENT_DIR,
    REPO_ROOT,
    ContentIndex,
    UnresolvedItem,
    audit_city_exterior,
)

PLACES_DIR = CONTENT_DIR / "Places"
REMAP_SCRIPT = REPO_ROOT / "Tools" / "unreal" / "remap_v6_ships_inplace.py"
SHIP_SYSTEMS_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShipSystems.cpp"

FLAGSHIP_CITY_JSONS = frozenset({"meridian_v2.json", "mos_karran_v2.json"})

MONOLITHIC_PLACES: tuple[str, ...] = (
    "anchorage",
    "kiln",
    "meridian",
    "outpost",
    "station",
    "tycho",
)

# Exact 8 V7 fleet hulls matching SpaceShipSystems.cpp BuildCandidateMeshPaths()
V7_FLEET_SHIPS: tuple[tuple[str, str], ...] = (
    ("Bastion", "bastion"),
    ("Foundry", "foundry"),
    ("Halcyon", "halcyon"),
    ("Kestrel", "kestrel"),
    ("Nightjar", "nightjar"),
    ("Shrike", "shrike"),
    ("Sovereign", "sovereign"),
    ("Wyvern", "wyvern"),
)


def classify_place_jsons() -> dict[str, list[Path]]:
    """Groups all Content/Places/*.json (excluding flagship cities) by schema."""
    groups: dict[str, list[Path]] = {
        "arden_v2": [],
        "other_v2": [],
        "legacy_blocks": [],
        "non_block_metadata": [],
    }
    for path in sorted(PLACES_DIR.glob("*.json")):
        if path.name in FLAGSHIP_CITY_JSONS:
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not data.get("blocks") or not data.get("instances"):
            groups["non_block_metadata"].append(path)
            continue
        if data.get("schema") == "spacegame_modular_site_v2":
            if path.name.startswith("arden_loc_"):
                groups["arden_v2"].append(path)
            else:
                groups["other_v2"].append(path)
        else:
            groups["legacy_blocks"].append(path)
    return groups


def discover_legacy_material_folders() -> dict[str, list[str]]:
    """Finds every folder under Content/Places/ and Content/Ships/ containing M_*.uasset."""
    found: dict[str, list[str]] = {}
    for top in ("Places", "Ships"):
        top_dir = CONTENT_DIR / top
        if not top_dir.is_dir():
            continue
        for dirpath, _, filenames in os.walk(top_dir):
            mats = sorted(fn[:-7] for fn in filenames if fn.startswith("M_") and fn.endswith(".uasset"))
            if mats:
                rel = Path(dirpath).relative_to(CONTENT_DIR).as_posix()
                found[f"/Game/{rel}"] = mats
    return dict(sorted(found.items()))


def load_remap_nanite_folders() -> tuple[str, ...]:
    """Parses LEGACY_NANITE_MATERIAL_FOLDERS from remap_v6_ships_inplace.py via AST (no unreal import)."""
    tree = ast.parse(REMAP_SCRIPT.read_text(encoding="utf-8"), filename=str(REMAP_SCRIPT))
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if node.target.id == "LEGACY_NANITE_MATERIAL_FOLDERS" and node.value is not None:
                val = ast.literal_eval(node.value)
                return tuple(str(x) for x in val)
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "LEGACY_NANITE_MATERIAL_FOLDERS":
                    val = ast.literal_eval(node.value)
                    return tuple(str(x) for x in val)
    raise AssertionError(f"LEGACY_NANITE_MATERIAL_FOLDERS not found in {REMAP_SCRIPT}")


def audit_place_group(index: ContentIndex, paths: list[Path]) -> dict[str, Any]:
    per_place: dict[str, dict[str, Any]] = {}
    clean_places = 0
    total_instances = 0
    resolved_instances = 0
    missing_by_folder: dict[str, dict[str, Any]] = {}

    for path in paths:
        res = audit_city_exterior(index, path)
        per_place[path.name] = res
        total_instances += res["total_instances"]
        resolved_instances += res["resolved_instances"]
        if not res["unresolved"]:
            clean_places += 1
            continue
        for item in res["unresolved"]:
            pkg = item.expected_path.split(".", 1)[0]
            folder = pkg.rsplit("/", 1)[0] if "/" in pkg else "/Game/Blocks"
            entry = missing_by_folder.setdefault(
                folder,
                {
                    "category": item.category,
                    "places": set(),
                    "unique_parts": set(),
                    "instances": 0,
                    "registry_kits": set(),
                    "registry_folders": set(),
                    "sample_glbs": [],
                },
            )
            entry["places"].add(path.name)
            entry["unique_parts"].add(item.part_id)
            entry["instances"] += item.count
            if item.registry_kit:
                entry["registry_kits"].add(item.registry_kit)
            if item.registry_folder:
                entry["registry_folders"].add(item.registry_folder)
            if item.source_glbs and len(entry["sample_glbs"]) < 3:
                entry["sample_glbs"].append(item.source_glbs[0])

    return {
        "total_places": len(paths),
        "clean_places": clean_places,
        "resolved_instances": resolved_instances,
        "total_instances": total_instances,
        "resolved_instances_pct": 100.0 * resolved_instances / max(1, total_instances),
        "per_place": per_place,
        "missing_by_folder": missing_by_folder,
    }


def format_group_failures(label: str, audit: dict[str, Any]) -> str:
    lines = [
        f"{label}: {audit['clean_places']}/{audit['total_places']} places at 100% "
        f"({audit['resolved_instances']}/{audit['total_instances']} instances = "
        f"{audit['resolved_instances_pct']:.2f}%)"
    ]
    for folder, info in sorted(audit["missing_by_folder"].items()):
        kits = sorted(info["registry_kits"]) or ["<not in modular_master_registry.json>"]
        reg_folders = sorted(info["registry_folders"])
        folder_note = ""
        if reg_folders and folder not in reg_folders:
            folder_note = f" [NOTE: registry imports to {', '.join(reg_folders)} != JSON folder {folder}]"
        lines.append(
            f"  [{info['category']}] {folder}: "
            f"{len(info['unique_parts'])} unique meshes, {info['instances']} instances "
            f"across {sorted(info['places'])} | registry_kit={kits}{folder_note}"
        )
    return "\n".join(lines)


# Kits are imported on the Linux build machine and stay there; a working copy elsewhere holds only a part of them, so there
# these three would fail however sound the places are. SG_JUDGE_ASSETS=1 judges anyway.
where_assets_are = unittest.skipUnless(
    sys.platform.startswith("linux") or os.environ.get("SG_JUDGE_ASSETS") == "1",
    "the imported kits are on the build machine: run this test there",
)


class TestUE58OutpostsAndShipsParity(unittest.TestCase):
    index: ContentIndex
    place_groups: dict[str, list[Path]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.index = ContentIndex.build()
        cls.place_groups = classify_place_jsons()

    @where_assets_are
    def test_all_50_arden_locations_100pct_live_uasset_parity(self) -> None:
        arden_paths = self.place_groups["arden_v2"]
        self.assertEqual(len(arden_paths), 50, f"Expected 50 arden_loc_*.json files, found {len(arden_paths)}")
        audit = audit_place_group(self.index, arden_paths)
        self.assertEqual(
            audit["clean_places"],
            len(arden_paths),
            format_group_failures("Arden Modular V2 Locations", audit),
        )

    @where_assets_are
    def test_all_30_legacy_places_100pct_live_uasset_parity(self) -> None:
        legacy_paths = self.place_groups["legacy_blocks"]
        self.assertGreaterEqual(len(legacy_paths), 30, f"Expected >=30 legacy block JSONs, found {len(legacy_paths)}")
        audit = audit_place_group(self.index, legacy_paths)
        self.assertEqual(
            audit["clean_places"],
            len(legacy_paths),
            format_group_failures("Legacy Block Places (trial_*/world_*)", audit),
        )

    def test_all_6_monolithic_places_have_visual_and_collision_uassets(self) -> None:
        missing: list[str] = []
        for name in MONOLITHIC_PLACES:
            for suffix in ("", "_collision"):
                pkg = f"/Game/Places/{name}/SM_{name}{suffix}"
                if pkg not in self.index.uasset_exact:
                    missing.append(pkg)
        self.assertEqual(missing, [], f"Missing monolithic place .uassets: {missing}")

    def test_all_8_v7_ships_have_visual_and_collision_uassets_matching_cpp(self) -> None:
        cpp_text = SHIP_SYSTEMS_CPP.read_text(encoding="utf-8")
        self.assertIn('/Game/Art/Ships/V7/%s/SM_%s_v7', cpp_text)
        missing: list[str] = []
        for title, base in V7_FLEET_SHIPS:
            for suffix in ("", "_c"):
                pkg = f"/Game/Art/Ships/V7/{title}/SM_{base}_v7{suffix}"
                if pkg not in self.index.uasset_exact:
                    missing.append(pkg)
        self.assertEqual(missing, [], f"Missing V7 ship .uassets (case-sensitive): {missing}")

    def test_legacy_nanite_material_sweep_covers_every_place_and_ship_folder(self) -> None:
        on_disk = discover_legacy_material_folders()
        configured = set(load_remap_nanite_folders())
        uncovered = sorted(set(on_disk.keys()) - configured)
        stale = sorted(configured - set(on_disk.keys()))
        self.assertEqual(
            uncovered,
            [],
            f"Legacy M_* material folders missing from LEGACY_NANITE_MATERIAL_FOLDERS in "
            f"{REMAP_SCRIPT.name}: {uncovered}",
        )
        self.assertEqual(
            stale,
            [],
            f"Stale entries in LEGACY_NANITE_MATERIAL_FOLDERS with no M_*.uasset on disk: {stale}",
        )

    @where_assets_are
    def test_all_other_modular_v2_places_100pct_live_uasset_parity(self) -> None:
        other_paths = self.place_groups["other_v2"]
        self.assertGreater(len(other_paths), 0)
        audit = audit_place_group(self.index, other_paths)
        self.assertEqual(
            audit["clean_places"],
            len(other_paths),
            format_group_failures("Other Modular V2 Places (Kharis / Cinder / Vesper)", audit),
        )


def print_full_report() -> None:
    index = ContentIndex.build()
    groups = classify_place_jsons()
    legacy_mats = discover_legacy_material_folders()
    remap_folders = set(load_remap_nanite_folders())

    print("=== Live UE 5.8 Outpost, Ship & Legacy Nanite Parity Report ===")
    for label, key in (
        ("Arden Modular V2 Locations", "arden_v2"),
        ("Other Modular V2 Places", "other_v2"),
        ("Legacy Block Places", "legacy_blocks"),
    ):
        audit = audit_place_group(index, groups[key])
        print(format_group_failures(label, audit))

    mono_ok = sum(
        1
        for n in MONOLITHIC_PLACES
        if f"/Game/Places/{n}/SM_{n}" in index.uasset_exact
        and f"/Game/Places/{n}/SM_{n}_collision" in index.uasset_exact
    )
    print(f"Monolithic Places (visual + collision): {mono_ok}/{len(MONOLITHIC_PLACES)} (100.00% if equal)")

    v7_vis = sum(1 for t, b in V7_FLEET_SHIPS if f"/Game/Art/Ships/V7/{t}/SM_{b}_v7" in index.uasset_exact)
    v7_col = sum(1 for t, b in V7_FLEET_SHIPS if f"/Game/Art/Ships/V7/{t}/SM_{b}_v7_c" in index.uasset_exact)
    print(f"V7 Fleet Ships: {v7_vis}/{len(V7_FLEET_SHIPS)} visual, {v7_col}/{len(V7_FLEET_SHIPS)} collision")

    total_legacy_mats = sum(len(v) for v in legacy_mats.values())
    covered = sum(1 for f in legacy_mats if f in remap_folders)
    print(f"Legacy M_* Material Folders (Places + Ships): {covered}/{len(legacy_mats)} covered ({total_legacy_mats} total materials)")
    for folder, mats in legacy_mats.items():
        status = "COVERED" if folder in remap_folders else "UNCOVERED"
        print(f"  [{status}] {folder} ({len(mats)} materials)")


if __name__ == "__main__":
    if "--report" in sys.argv:
        print_full_report()
        sys.exit(0)
    unittest.main()
