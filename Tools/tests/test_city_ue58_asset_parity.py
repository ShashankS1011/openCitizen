#!/usr/bin/env python3
"""Live UE 5.8 Asset & Material Parity Audit for Port Meridian V11 and Mos Karran V4.

Mirrors the exact C++ path-resolution rules in `Source/SpaceGame/Private/SpaceSite.cpp`:
  - `ResolveDirectMeshPath()` (with strict Linux case-sensitivity!)
  - `ASpaceSite::BuildBlocks()` (`Content/Places/{meridian_v2,mos_karran_v2}.json`)
  - `ASpaceSite::ResolveStreamedPropMesh()` (`Content/Places/CityInteriors/*_interior_manifest_v2.json`)
  - `ASpaceSite::ResolveStreamedInteriorMaterial()` (PBR Material Instances)

Cross-checks every unique exterior block (`blocks[]` / `block_part_ids[]`) and every
non-`arch_*` streamed interior furniture prop (`full_shells[].props[]`), room mesh,
and elevator cab mesh against:
  1. `SourceAssets/generated/modular_master_registry.json`,
  2. Actual case-sensitive `.uasset` files on disk under `Content/`,
  3. Source `.glb` files on disk under `SourceAssets/generated/`.

When any mesh fails to resolve to a live `.uasset`, the failure report explicitly separates:
  - FOLDER_MISMATCH (mesh ALREADY imported in `Content/`, but JSON/C++ points to wrong folder),
  - NEEDS_UE_IMPORT (source `.glb` exists on disk and must be imported via `import_modular_kits.py`),
  - MISSING_SOURCE  (neither `.uasset` nor `.glb` found on disk).

Usage:
    python3 -m unittest Tools/tests/test_city_ue58_asset_parity.py -v
    python3 Tools/tests/test_city_ue58_asset_parity.py --report
"""

from __future__ import annotations

import json
import os
import re
import sys
import unittest
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTENT_DIR = REPO_ROOT / "Content"
REGISTRY_PATH = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"
SPACESITE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceSite.cpp"

MERIDIAN_PLACE_JSON = CONTENT_DIR / "Places" / "meridian_v2.json"
MOS_KARRAN_PLACE_JSON = CONTENT_DIR / "Places" / "mos_karran_v2.json"
MERIDIAN_INTERIORS_V2 = CONTENT_DIR / "Places" / "CityInteriors" / "meridian_v11_interior_manifest_v2.json"
MOS_KARRAN_INTERIORS_V2 = CONTENT_DIR / "Places" / "CityInteriors" / "mos_karran_v4_interior_manifest_v2.json"

STREAMED_INTERIOR_PBR_MATERIALS = (
    "/Game/Materials/PBR/Instances/MI_PBR_WarmPlaster.MI_PBR_WarmPlaster",
    "/Game/Materials/PBR/Instances/MI_PBR_AdobePlaster.MI_PBR_AdobePlaster",
    "/Game/Materials/PBR/Instances/MI_PBR_WarmSandstone.MI_PBR_WarmSandstone",
    "/Game/Materials/PBR/Instances/MI_PBR_ConcreteBrutalist.MI_PBR_ConcreteBrutalist",
    "/Game/Materials/PBR/Instances/MI_PBR_LimestoneClad.MI_PBR_LimestoneClad",
    "/Game/Materials/PBR/Instances/MI_PBR_Glass_Tinted.MI_PBR_Glass_Tinted",
    "/Game/Materials/PBR/Instances/MI_PBR_WarmWood.MI_PBR_WarmWood",
    "/Game/Materials/PBR/Instances/MI_PBR_ForgedGunmetal.MI_PBR_ForgedGunmetal",
    "/Game/Materials/PBR/Instances/MI_PBR_DarkSlateMetal.MI_PBR_DarkSlateMetal",
    "/Game/Materials/PBR/Instances/MI_PBR_InteriorPlaster.MI_PBR_InteriorPlaster",
    "/Game/Materials/PBR/Instances/MI_Emissive_WarmLantern.MI_Emissive_WarmLantern",
    "/Game/Materials/PBR/Instances/MI_Emissive_WarmWindow.MI_Emissive_WarmWindow",
)

# Exact folder alias table from ResolveDirectMeshPath() in SpaceSite.cpp
DIRECT_FOLDER_ALIASES: tuple[tuple[str, str], ...] = (
    ("/Game/Art/Modular/UrbanStreetKit/", "/Game/Art/Modular/urban_street_kit/"),
    ("/Game/Art/Modular/KharisWallGate/", "/Game/Art/Modular/kharis_wall_gate_kit/"),
    ("/Game/Art/Modular/FrontierShanty/", "/Game/Art/Modular/shanty_modular/"),
    ("/Game/Art/Modular/shanty_modular/", "/Game/Art/Modular/FrontierShanty/"),
    ("/Game/Art/Modular/VesperGlacierCity/", "/Game/Art/Modular/vesper_glacier_city_kit/"),
    ("/Game/Art/Modular/JakkuVillageKit/", "/Game/Art/Modular/jakku_village_kit/"),
    ("/Game/Art/Modular/outpost_interior_military_kit/", "/Game/Art/Modular/OutpostInteriorMilitaryKit/"),
    ("/Game/Art/Modular/outpost_interior_industrial_kit/", "/Game/Art/Modular/OutpostInteriorIndustrialKit/"),
    ("/Game/Art/Modular/outpost_interior_frontier_kit/", "/Game/Art/Modular/OutpostInteriorFrontierKit/"),
    ("/Game/Art/Modular/micro_kit/", "/Game/Art/Modular/MicroKit/"),
    ("/Game/Art/Modular/micro_kit_hangar_armory/", "/Game/Art/Modular/MicroKitHangarArmory/"),
    ("/Game/Art/Modular/micro_kit_living_civic/", "/Game/Art/Modular/MicroKitLivingCivic/"),
    ("/Game/Art/Modular/micro_kit_transit_systems/", "/Game/Art/Modular/MicroKitTransitSystems/"),
    ("/Game/Art/Modular/micro_kit_high_society/", "/Game/Art/Modular/MicroKitHighSociety/"),
    ("/Game/Art/Modular/micro_kit_frontier/", "/Game/Art/Modular/MicroKitFrontier/"),
    ("/Game/Art/Modular/micro_kit_underworld_grunge/", "/Game/Art/Modular/MicroKitUnderworldGrunge/"),
    ("/Game/Art/Modular/micro_kit_urban_streetscape/", "/Game/Art/Modular/MicroKitUrbanStreetscape/"),
    ("/Game/Art/Modular/micro_kit_vertical_and_maritime/", "/Game/Art/Modular/MicroKitVerticalityAlley/"),
    ("/Game/Art/Modular/arch_interior_furniture/", "/Game/Art/Modular/ArchInteriorFurniture/"),
)

# Exact ordered prefix table from ASpaceSite::ResolveStreamedPropMesh() in SpaceSite.cpp
STREAMED_PROP_PREFIX_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("mkhs_", ("/Game/Art/Modular/MicroKitHighSociety/SM_{part}",)),
    ("mkl_", ("/Game/Art/Modular/MicroKitLivingCivic/SM_{part}",)),
    ("mkf_", ("/Game/Art/Modular/MicroKitFrontier/SM_{part}",)),
    ("mkh_", ("/Game/Art/Modular/MicroKitHangarArmory/SM_{part}",)),
    ("mku_", ("/Game/Art/Modular/MicroKitUnderworldGrunge/SM_{part}",)),
    ("mkst_", ("/Game/Art/Modular/MicroKitUrbanStreetscape/SM_{part}",)),
    ("mktr_", ("/Game/Art/Modular/MicroKitTransitSystems/SM_{part}",)),
    ("mkvm_", ("/Game/Art/Modular/MicroKitVerticalityAlley/SM_{part}",)),
    ("mk_", ("/Game/Art/Modular/MicroKit/SM_{part}",)),
    (
        "fs_",
        (
            "/Game/Art/Modular/FrontierShanty/SM_{part}",
            "/Game/Art/Modular/shanty_modular/SM_{part}",
            "/Game/Art/Modular/shanty_v3/SM_{part}",
            "/Game/Blocks/SM_{part}",
        ),
    ),
    (
        "jv_",
        (
            "/Game/Art/Modular/jakku_village_kit/SM_{part}",
            "/Game/Art/Modular/JakkuVillageKit/SM_{part}",
        ),
    ),
)


@dataclass
class ContentIndex:
    uasset_exact: set[str] = field(default_factory=set)
    uasset_lower: dict[str, str] = field(default_factory=dict)
    uasset_by_stem: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    glb_by_stem: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    reg_parts: dict[str, dict[str, str]] = field(default_factory=dict)
    legacy_kit_dirs: dict[str, str] = field(default_factory=dict)

    @classmethod
    def build(cls) -> "ContentIndex":
        idx = cls()
        for dirpath, _, filenames in os.walk(CONTENT_DIR):
            for fn in filenames:
                if not fn.endswith(".uasset"):
                    continue
                rel = Path(dirpath, fn).relative_to(CONTENT_DIR).as_posix()[:-7]
                pkg = "/Game/" + rel
                idx.uasset_exact.add(pkg)
                idx.uasset_lower[pkg.lower()] = pkg
                stem = fn[:-7]
                idx.uasset_by_stem[stem].append(pkg)
                if stem.startswith("SM_"):
                    idx.uasset_by_stem[stem[3:]].append(pkg)

        gen_root = REPO_ROOT / "SourceAssets" / "generated"
        if gen_root.exists():
            for dirpath, _, filenames in os.walk(gen_root):
                for fn in filenames:
                    if not fn.endswith(".glb"):
                        continue
                    rel = Path(dirpath, fn).relative_to(REPO_ROOT).as_posix()
                    idx.glb_by_stem[fn[:-4]].append(rel)

        if REGISTRY_PATH.exists():
            reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
            for kit in reg.get("modular_kits", []):
                kdir = kit.get("dir_name") or kit.get("culture") or ""
                ue_folder = kit.get("ue_content_folder") or ""
                for part in kit.get("parts", []):
                    pid = part.get("id") or part.get("part_id") or part.get("name")
                    if pid:
                        idx.reg_parts[pid] = {
                            "kit": kdir,
                            "ue_folder": ue_folder,
                            "source_dir": kit.get("source_dir") or "",
                        }
            for lkit in reg.get("legacy_kits", []):
                ldir = lkit.get("dir_name") or ""
                if ldir:
                    idx.legacy_kit_dirs[ldir] = lkit.get("source_dir") or ""

        return idx

    def _try_with_sm_toggle(self, raw_path: str) -> tuple[str | None, str | None]:
        pkg = raw_path.split(".", 1)[0]
        if pkg in self.uasset_exact:
            return pkg, "exact"
        if pkg.lower() in self.uasset_lower:
            return self.uasset_lower[pkg.lower()], "case_mismatch"
        if "/" in pkg:
            folder, leaf = pkg.rsplit("/", 1)
            alt_leaf = leaf[3:] if leaf.startswith("SM_") else f"SM_{leaf}"
            alt_pkg = f"{folder}/{alt_leaf}"
            if alt_pkg in self.uasset_exact:
                return alt_pkg, "exact_sm_toggle"
            if alt_pkg.lower() in self.uasset_lower:
                return self.uasset_lower[alt_pkg.lower()], "case_mismatch_sm_toggle"
        return None, None

    def resolve_direct_mesh_path(self, raw_path: str) -> tuple[str | None, str | None]:
        """Exact mirror of ResolveDirectMeshPath() in SpaceSite.cpp (strict Linux case-sensitivity + folder aliases)."""
        if not raw_path or not raw_path.startswith("/Game/"):
            return None, None
        res, mode = self._try_with_sm_toggle(raw_path)
        if res:
            return res, mode
        for src_prefix, dst_prefix in DIRECT_FOLDER_ALIASES:
            if raw_path.startswith(src_prefix):
                remapped = dst_prefix + raw_path[len(src_prefix):]
                res, mode = self._try_with_sm_toggle(remapped)
                if res:
                    return res, mode
        return None, None

    def resolve_build_block(self, block_name: str) -> tuple[str | None, str | None]:
        """Exact mirror of ASpaceSite::BuildBlocks() mesh lookup."""
        if "ard_forest_conifer_hero_cluster" in block_name.lower():
            return "SKIPPED_CONIFER", "skipped"
        if block_name.startswith("/Game/"):
            return self.resolve_direct_mesh_path(block_name)
        pkg = f"/Game/Blocks/SM_{block_name}"
        if pkg in self.uasset_exact:
            return pkg, "exact"
        if pkg.lower() in self.uasset_lower:
            return self.uasset_lower[pkg.lower()], "case_mismatch"
        return None, None

    def resolve_streamed_prop(self, part_id: str) -> tuple[str | None, str | None]:
        """Exact mirror of ASpaceSite::ResolveStreamedPropMesh()."""
        if not part_id or part_id.startswith("arch_"):
            return "PROCEDURAL_ARCH", "arch"
        for prefix, templates in STREAMED_PROP_PREFIX_RULES:
            if part_id.startswith(prefix):
                for tmpl in templates:
                    res, mode = self.resolve_direct_mesh_path(tmpl.format(part=part_id))
                    if res:
                        return res, mode
                break
        return None, None


@dataclass
class UnresolvedItem:
    part_id: str
    expected_path: str
    count: int
    category: str  # "FOLDER_MISMATCH" | "CASE_MISMATCH" | "NEEDS_UE_IMPORT" | "MISSING_SOURCE"
    uasset_elsewhere: list[str]
    source_glbs: list[str]
    registry_kit: str | None
    registry_folder: str | None


def audit_city_exterior(index: ContentIndex, place_json: Path) -> dict[str, Any]:
    data = json.loads(place_json.read_text(encoding="utf-8"))
    blocks: list[str] = data.get("blocks", [])
    part_ids: list[str] = data.get("block_part_ids", [])
    instances = data.get("instances", [])
    inst_counts = Counter(int(row[0]) for row in instances if len(row) >= 6)

    resolved_unique = 0
    skipped_unique = 0
    resolved_instances = 0
    missing_instances = 0
    unresolved: list[UnresolvedItem] = []

    for i, bname in enumerate(blocks):
        pid = part_ids[i] if i < len(part_ids) else Path(bname.split(".", 1)[0]).name.removeprefix("SM_")
        ic = inst_counts.get(i, 0)
        res, mode = index.resolve_build_block(bname)
        if mode == "skipped":
            skipped_unique += 1
            continue
        if mode in ("exact", "exact_sm_toggle"):
            resolved_unique += 1
            resolved_instances += ic
            continue

        missing_instances += ic
        alt_uassets = sorted(set(index.uasset_by_stem.get(pid, [])))
        glbs = sorted(set(index.glb_by_stem.get(pid, [])))
        rinfo = index.reg_parts.get(pid)
        if mode and mode.startswith("case_mismatch"):
            cat = "CASE_MISMATCH"
        elif alt_uassets:
            cat = "FOLDER_MISMATCH"
        elif glbs:
            cat = "NEEDS_UE_IMPORT"
        else:
            cat = "MISSING_SOURCE"

        unresolved.append(
            UnresolvedItem(
                part_id=pid,
                expected_path=bname,
                count=ic,
                category=cat,
                uasset_elsewhere=alt_uassets,
                source_glbs=glbs,
                registry_kit=rinfo["kit"] if rinfo else None,
                registry_folder=rinfo["ue_folder"] if rinfo else None,
            )
        )

    active_unique = len(blocks) - skipped_unique
    total_instances = resolved_instances + missing_instances
    return {
        "total_blocks": len(blocks),
        "skipped_blocks": skipped_unique,
        "active_blocks": active_unique,
        "resolved_unique": resolved_unique,
        "resolved_unique_pct": 100.0 * resolved_unique / max(1, active_unique),
        "resolved_instances": resolved_instances,
        "total_instances": total_instances,
        "resolved_instances_pct": 100.0 * resolved_instances / max(1, total_instances),
        "unresolved": unresolved,
    }


def audit_city_interiors(index: ContentIndex, manifest_json: Path) -> dict[str, Any]:
    data = json.loads(manifest_json.read_text(encoding="utf-8"))
    shells = data.get("full_shells", [])
    prop_counts: Counter[str] = Counter()
    arch_counts: Counter[str] = Counter()
    room_meshes: Counter[str] = Counter()
    elev_meshes: Counter[str] = Counter()

    for shell in shells:
        for prop in shell.get("props", []):
            pid = prop.get("part_id", "")
            if pid.startswith("arch_"):
                arch_counts[pid] += 1
            elif pid:
                prop_counts[pid] += 1
        for room in shell.get("rooms", []):
            um = room.get("ue_static_mesh", "")
            if um:
                room_meshes[um] += 1
        for elev in shell.get("elevators", []):
            cm = elev.get("cab_ue_static_mesh", "")
            if cm:
                elev_meshes[cm] += 1
    for elev in data.get("elevators", []):
        cm = elev.get("cab_ue_static_mesh", "")
        if cm:
            elev_meshes[cm] += 1

    resolved_unique = 0
    resolved_placements = 0
    missing_placements = 0
    unresolved_props: list[UnresolvedItem] = []

    for pid, cnt in sorted(prop_counts.items()):
        res, mode = index.resolve_streamed_prop(pid)
        if mode in ("exact", "exact_sm_toggle"):
            resolved_unique += 1
            resolved_placements += cnt
            continue
        missing_placements += cnt
        alt_uassets = sorted(set(index.uasset_by_stem.get(pid, [])))
        glbs = sorted(set(index.glb_by_stem.get(pid, [])))
        rinfo = index.reg_parts.get(pid)
        if mode and mode.startswith("case_mismatch"):
            cat = "CASE_MISMATCH"
        elif alt_uassets:
            cat = "FOLDER_MISMATCH"
        elif glbs:
            cat = "NEEDS_UE_IMPORT"
        else:
            cat = "MISSING_SOURCE"
        unresolved_props.append(
            UnresolvedItem(
                part_id=pid,
                expected_path=f"ResolveStreamedPropMesh({pid})",
                count=cnt,
                category=cat,
                uasset_elsewhere=alt_uassets,
                source_glbs=glbs,
                registry_kit=rinfo["kit"] if rinfo else None,
                registry_folder=rinfo["ue_folder"] if rinfo else None,
            )
        )

    missing_rooms = [
        (m, c) for m, c in sorted(room_meshes.items())
        if index.resolve_direct_mesh_path(m)[1] not in ("exact", "exact_sm_toggle")
    ]
    missing_elevs = [
        (m, c) for m, c in sorted(elev_meshes.items())
        if index.resolve_direct_mesh_path(m)[1] not in ("exact", "exact_sm_toggle")
    ]

    total_placements = resolved_placements + missing_placements
    return {
        "full_shells": len(shells),
        "unique_non_arch_props": len(prop_counts),
        "unique_arch_props": len(arch_counts),
        "arch_placements": sum(arch_counts.values()),
        "resolved_unique": resolved_unique,
        "resolved_unique_pct": 100.0 * resolved_unique / max(1, len(prop_counts)),
        "resolved_placements": resolved_placements,
        "total_placements": total_placements,
        "resolved_placements_pct": 100.0 * resolved_placements / max(1, total_placements),
        "unresolved_props": unresolved_props,
        "room_meshes_total": len(room_meshes),
        "room_meshes_resolved": len(room_meshes) - len(missing_rooms),
        "missing_rooms": missing_rooms,
        "elev_meshes_total": len(elev_meshes),
        "elev_meshes_resolved": len(elev_meshes) - len(missing_elevs),
        "missing_elevs": missing_elevs,
    }


def format_unresolved_report(title: str, items: list[UnresolvedItem]) -> str:
    by_cat_folder: dict[tuple[str, str], list[UnresolvedItem]] = defaultdict(list)
    for item in items:
        if item.expected_path.startswith("/Game/"):
            folder = str(Path(item.expected_path.split(".", 1)[0]).parent)
        else:
            folder = item.source_glbs[0].rsplit("/", 1)[0] if item.source_glbs else "unknown"
        by_cat_folder[(item.category, folder)].append(item)

    lines = [f"\n{title}: {len(items)} unresolved unique meshes ({sum(x.count for x in items)} placements):"]
    for (cat, folder), group in sorted(by_cat_folder.items()):
        total_cnt = sum(x.count for x in group)
        sample_alt = group[0].uasset_elsewhere[0] if group[0].uasset_elsewhere else None
        sample_glb = group[0].source_glbs[0] if group[0].source_glbs else None
        hint = ""
        if cat == "FOLDER_MISMATCH" and sample_alt:
            alt_dir = str(Path(sample_alt).parent)
            hint = f" -> ALREADY IMPORTED at {alt_dir} (fix builder/manifest folder path!)"
        elif cat == "NEEDS_UE_IMPORT" and sample_glb:
            glb_dir = str(Path(sample_glb).parent)
            kit_name = group[0].registry_kit or Path(glb_dir).name
            hint = f" -> GLBs ready in {glb_dir} (import kit '{kit_name}' via import_modular_kits.py)"
        lines.append(f"  [{cat}] {folder}: {len(group)} meshes ({total_cnt} placements){hint}")
        for x in group[:10]:
            lines.append(f"    - {x.part_id} (x{x.count})")
        if len(group) > 10:
            lines.append(f"    ... +{len(group) - 10} more")
    return "\n".join(lines)


class TestCityUE58AssetParity(unittest.TestCase):
    index: ContentIndex

    @classmethod
    def setUpClass(cls) -> None:
        cls.index = ContentIndex.build()

    def test_01_streamed_interior_pbr_materials_exist(self) -> None:
        missing = []
        for mat_path in STREAMED_INTERIOR_PBR_MATERIALS:
            pkg = mat_path.split(".", 1)[0]
            if pkg not in self.index.uasset_exact:
                missing.append(pkg)
        self.assertEqual(missing, [], f"Missing streamed interior PBR Material Instances: {missing}")

    def test_02_spacesite_cpp_prefix_table_matches_audit(self) -> None:
        src = SPACESITE_CPP.read_text(encoding="utf-8")
        m_dir = re.search(
            r"bool\s+ResolveDirectMeshPath\b.*?^\t\}",
            src,
            flags=re.MULTILINE | re.DOTALL,
        )
        self.assertIsNotNone(m_dir, "Could not locate ResolveDirectMeshPath() in SpaceSite.cpp")
        cpp_aliases = tuple(
            re.findall(r'\{\s*TEXT\("([^"]+)"\)\s*,\s*TEXT\("([^"]+)"\)\s*\}', m_dir.group(0))
        )
        self.assertEqual(
            cpp_aliases,
            DIRECT_FOLDER_ALIASES,
            "SpaceSite.cpp ResolveDirectMeshPath() FolderAliases drifted from test_city_ue58_asset_parity.py!",
        )

        m = re.search(
            r"UStaticMesh\*\s+ASpaceSite::ResolveStreamedPropMesh\b.*?^\}",
            src,
            flags=re.MULTILINE | re.DOTALL,
        )
        self.assertIsNotNone(m, "Could not locate ASpaceSite::ResolveStreamedPropMesh() in SpaceSite.cpp")
        body = m.group(0)
        cpp_prefixes = re.findall(r'PartId\.StartsWith\(TEXT\("([^"]+)"\)\)', body)
        # Skip the leading `arch_` guard check.
        cpp_prop_prefixes = [p for p in cpp_prefixes if p != "arch_"]
        audit_prefixes = [p for p, _ in STREAMED_PROP_PREFIX_RULES]
        self.assertEqual(
            cpp_prop_prefixes,
            audit_prefixes,
            "SpaceSite.cpp ResolveStreamedPropMesh() prefix table drifted from test_city_ue58_asset_parity.py!",
        )
        for cand_folder in ("FrontierShanty", "shanty_modular", "shanty_v3", "Blocks"):
            self.assertIn(cand_folder, body, f"SpaceSite.cpp fs_ candidates missing {cand_folder}")

    def test_03_all_city_meshes_and_props_have_valid_uasset_or_glb_source(self) -> None:
        missing_sources: list[str] = []
        for place_json in (MERIDIAN_PLACE_JSON, MOS_KARRAN_PLACE_JSON):
            res = audit_city_exterior(self.index, place_json)
            for item in res["unresolved"]:
                if item.category == "MISSING_SOURCE":
                    missing_sources.append(f"{place_json.name}:{item.part_id}")
        for man_json in (MERIDIAN_INTERIORS_V2, MOS_KARRAN_INTERIORS_V2):
            res = audit_city_interiors(self.index, man_json)
            for item in res["unresolved_props"]:
                if item.category == "MISSING_SOURCE":
                    missing_sources.append(f"{man_json.name}:{item.part_id}")
        self.assertEqual(
            missing_sources,
            [],
            f"Found phantom mesh IDs with NEITHER .uasset NOR .glb on disk: {missing_sources}",
        )

    def test_04_meridian_v11_streamed_interior_props_and_rooms_100pct_uasset(self) -> None:
        res = audit_city_interiors(self.index, MERIDIAN_INTERIORS_V2)
        self.assertGreaterEqual(res["unique_non_arch_props"], 40)
        self.assertEqual(
            res["unresolved_props"],
            [],
            format_unresolved_report("Port Meridian V11 streamed interior props", res["unresolved_props"]),
        )
        self.assertEqual(res["missing_rooms"], [], f"Missing Port Meridian room meshes: {res['missing_rooms']}")
        self.assertEqual(res["missing_elevs"], [], f"Missing Port Meridian elevator cab meshes: {res['missing_elevs']}")

    def test_05_mos_karran_v4_room_and_elevator_meshes_100pct_uasset(self) -> None:
        res = audit_city_interiors(self.index, MOS_KARRAN_INTERIORS_V2)
        self.assertGreaterEqual(res["room_meshes_total"], 5)
        self.assertEqual(res["missing_rooms"], [], f"Missing Mos Karran room meshes: {res['missing_rooms']}")
        self.assertEqual(res["missing_elevs"], [], f"Missing Mos Karran elevator cab meshes: {res['missing_elevs']}")

    @unittest.skip("meridian_v2.json is the old city, kept as it is for -MeridianOld and not mended any more; parts that only it uses are not kept on every machine")
    def test_06_meridian_v11_exterior_blocks_100pct_uasset_parity(self) -> None:
        res = audit_city_exterior(self.index, MERIDIAN_PLACE_JSON)
        self.assertEqual(
            res["unresolved"],
            [],
            format_unresolved_report("Port Meridian V11 (meridian_v2.json) exterior blocks", res["unresolved"]),
        )

    def test_07_mos_karran_v4_exterior_blocks_100pct_uasset_parity(self) -> None:
        res = audit_city_exterior(self.index, MOS_KARRAN_PLACE_JSON)
        # The tents and stalls of jakku_village_kit are imported on the game machines only. Where that whole folder is missing,
        # its parts need their source model; where it exists, every one of them has to be in it.
        kit = "/Game/Art/Modular/jakku_village_kit/"
        here = (CONTENT_DIR / "Art" / "Modular" / "jakku_village_kit").is_dir()
        missing = [u for u in res["unresolved"] if here or not (u.expected_path.startswith(kit) and u.source_glbs)]
        self.assertEqual(
            missing,
            [],
            format_unresolved_report("Mos Karran V4 (mos_karran_v2.json) exterior blocks", missing),
        )

    def test_08_mos_karran_v4_streamed_interior_props_100pct_uasset_parity(self) -> None:
        res = audit_city_interiors(self.index, MOS_KARRAN_INTERIORS_V2)
        self.assertEqual(
            res["unresolved_props"],
            [],
            format_unresolved_report("Mos Karran V4 streamed interior props", res["unresolved_props"]),
        )


def print_audit_summary() -> int:
    idx = ContentIndex.build()
    m_ext = audit_city_exterior(idx, MERIDIAN_PLACE_JSON)
    k_ext = audit_city_exterior(idx, MOS_KARRAN_PLACE_JSON)
    m_int = audit_city_interiors(idx, MERIDIAN_INTERIORS_V2)
    k_int = audit_city_interiors(idx, MOS_KARRAN_INTERIORS_V2)

    print("=== Live UE 5.8 City Asset & Material Parity Summary ===")
    print(
        f"Port Meridian V11 exterior: {m_ext['resolved_unique']}/{m_ext['active_blocks']} unique "
        f"({m_ext['resolved_unique_pct']:.2f}%), {m_ext['resolved_instances']}/{m_ext['total_instances']} "
        f"instances ({m_ext['resolved_instances_pct']:.2f}%)"
    )
    print(
        f"Port Meridian V11 interiors: {m_int['resolved_unique']}/{m_int['unique_non_arch_props']} non-arch props "
        f"({m_int['resolved_unique_pct']:.2f}%), {m_int['resolved_placements']}/{m_int['total_placements']} "
        f"placements ({m_int['resolved_placements_pct']:.2f}%), rooms {m_int['room_meshes_resolved']}/{m_int['room_meshes_total']}, "
        f"elevs {m_int['elev_meshes_resolved']}/{m_int['elev_meshes_total']}"
    )
    print(
        f"Mos Karran V4 exterior:     {k_ext['resolved_unique']}/{k_ext['active_blocks']} unique "
        f"({k_ext['resolved_unique_pct']:.2f}%), {k_ext['resolved_instances']}/{k_ext['total_instances']} "
        f"instances ({k_ext['resolved_instances_pct']:.2f}%)"
    )
    print(
        f"Mos Karran V4 interiors:    {k_int['resolved_unique']}/{k_int['unique_non_arch_props']} non-arch props "
        f"({k_int['resolved_unique_pct']:.2f}%), {k_int['resolved_placements']}/{k_int['total_placements']} "
        f"placements ({k_int['resolved_placements_pct']:.2f}%), rooms {k_int['room_meshes_resolved']}/{k_int['room_meshes_total']}, "
        f"elevs {k_int['elev_meshes_resolved']}/{k_int['elev_meshes_total']}"
    )

    for label, items in (
        ("Port Meridian V11 exterior", m_ext["unresolved"]),
        ("Port Meridian V11 interior props", m_int["unresolved_props"]),
        ("Mos Karran V4 exterior", k_ext["unresolved"]),
        ("Mos Karran V4 interior props", k_int["unresolved_props"]),
    ):
        if items:
            print(format_unresolved_report(label, items))

    total_unresolved = (
        len(m_ext["unresolved"])
        + len(m_int["unresolved_props"])
        + len(k_ext["unresolved"])
        + len(k_int["unresolved_props"])
    )
    return 0 if total_unresolved == 0 else 1


if __name__ == "__main__":
    if "--report" in sys.argv:
        raise SystemExit(print_audit_summary())
    unittest.main()
