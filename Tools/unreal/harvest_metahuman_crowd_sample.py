#!/usr/bin/env python3
"""Deterministic MetaHuman Crowd Sample (UE 5.8) Asset Harvester for SpaceGame.

`Tools/unreal/harvest_metahuman_crowd_sample.py`

Inspects Epic's downloaded `MetaHumanCrowdSample_5.8` Marketplace plugin (10.6 GB raw)
and harvests ONLY the essential runtime subset into a clean, Linux-safe project plugin at
`Plugins/MetaHumanCrowdContent/` (preserving the exact `/MetaHumanCrowdContent/` UE mount
point so zero `.uasset` binary import references break!) while excluding multi-gigabyte
unused demo content (`Characters/Heads/` 1.8 GB, `CrowdCollection.uasset` 1.2 GB,
`Outfits/**/OA_*.uasset` 1.8 GB, `Outfits/**/meshes/*_CombinedSkelMesh.uasset` 1.0 GB,
`Animations/` 411 MB, `MAP_Plaza.umap`, `AI/`, `Actor_BPs/`, `Levels/`, `UI/`).

Also writes:
  - `Plugins/MetaHumanCrowdContent/MetaHumanCrowdContent.uplugin` (runtime-safe descriptor
    stripped of `MetaHumanCrowd`, `DrawDebugLibrary`, and `MovieSceneAnimMixer`)
  - `Content/MetaHumans/crowd_sample_manifest.json` (catalog of all 16 assembled MetaHumans
    and harvested 3-piece outfits with exact Linux case-sensitive UE package paths)
  - `Saved/Reports/metahuman_crowd_harvest_report.json` (exact byte/file breakdown)

Usage:
    # Safe default: dry-run analysis, dependency closure, Linux case audit & size report
    python3 Tools/unreal/harvest_metahuman_crowd_sample.py --dry-run

    # Compare outfit tiers: core6 (~3.49 GB), curated10 (~3.96 GB, default), all16 (~4.56 GB)
    python3 Tools/unreal/harvest_metahuman_crowd_sample.py --dry-run --outfit-tier core6
    python3 Tools/unreal/harvest_metahuman_crowd_sample.py --dry-run --outfit-tier curated10
    python3 Tools/unreal/harvest_metahuman_crowd_sample.py --dry-run --outfit-tier all16

    # Copy the harvested subset into Plugins/MetaHumanCrowdContent/ (idempotent, mtime+size skip)
    python3 Tools/unreal/harvest_metahuman_crowd_sample.py --apply --outfit-tier curated10
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from collections import deque
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = Path(
    "/Users/Shared/Epic Games/UE_5.8/Engine/Plugins/Marketplace/MetaHumanCrowdSample_5.8"
)
DEFAULT_DEST = REPO_ROOT / "Plugins" / "MetaHumanCrowdContent"
DEFAULT_MANIFEST = REPO_ROOT / "Content" / "MetaHumans" / "crowd_sample_manifest.json"
DEFAULT_REPORT = REPO_ROOT / "Saved" / "Reports" / "metahuman_crowd_harvest_report.json"

MOUNT_PREFIX = "/MetaHumanCrowdContent/"
PACKAGE_REF_RE = re.compile(rb"/MetaHumanCrowdContent/([A-Za-z0-9_/-]+)", re.IGNORECASE)

# Outfit tier presets: trade off total rsync footprint vs garment silhouette diversity.
OUTFIT_TIERS: dict[str, tuple[str, ...]] = {
    "core6": (
        # 3 Tops + 2 Bottoms + 1 Boots (~630 MB outfits -> ~3.49 GB total)
        "OA_Hoodie",
        "OA_Sweater",
        "OA_TshirtLngSlv",
        "OA_Cargopants",
        "OA_Jeans",
        "OA_Boots",
    ),
    "curated10": (
        # 4 Tops + 3 Bottoms + 3 Shoes (~1.10 GB outfits -> ~3.96 GB total)
        "OA_Hoodie",
        "OA_Sweater",
        "OA_TshirtLngSlv",
        "OA_TshirtTkPushCufSlv",
        "OA_Cargopants",
        "OA_Jeans",
        "OA_Jeans_slm",
        "OA_Boots",
        "OA_CasualSneakers",
        "OA_Hightop",
    ),
    "all16": (
        # All 5 Tops + 5 Bottoms + 6 Shoes (~1.70 GB outfits -> ~4.56 GB total)
        "OA_Customt",
        "OA_Hoodie",
        "OA_Sweater",
        "OA_TshirtLngSlv",
        "OA_TshirtTkPushCufSlv",
        "OA_Cargopants",
        "OA_Jeans",
        "OA_Jeans_slm",
        "OA_Shorts",
        "OA_Yogaful",
        "OA_Boots",
        "OA_CasualSneakers",
        "OA_Hightop",
        "OA_Loafers",
        "OA_Oxfords",
        "OA_Runningshoes",
    ),
}

# Clean Linux-safe .uplugin descriptor: keeps /MetaHumanCrowdContent mount point intact
# while stripping demo-only editor plugins (MetaHumanCrowd, DrawDebugLibrary, MovieSceneAnimMixer)
# that are not referenced by Characters/Assembled/* or Outfits/**/CA_*.uasset.
RUNTIME_UPLUGIN_DESCRIPTOR: dict[str, Any] = {
    "FileVersion": 3,
    "Version": 1,
    "VersionName": "1.0-SpaceGameTrimmed",
    "FriendlyName": "MetaHumanCrowdContent",
    "Description": (
        "Trimmed runtime harvest of Epic's UE 5.8 MetaHuman Crowd Sample "
        "(16 assembled MetaHumans + layered ChaosCloth outfits) for SpaceGame."
    ),
    "Category": "Characters",
    "CreatedBy": "Epic Games, Inc. (Harvested by SpaceGame)",
    "CreatedByURL": "",
    "DocsURL": "",
    "MarketplaceURL": "",
    "SupportURL": "",
    "EngineVersion": "5.8.0",
    "CanContainContent": True,
    "IsBetaVersion": False,
    "Installed": False,
    "EnabledByDefault": True,
    "Plugins": [
        {"Name": "HairStrands", "Enabled": True},
        {"Name": "ChaosClothAsset", "Enabled": True},
        {"Name": "ChaosOutfitAsset", "Enabled": True},
        {"Name": "RigLogic", "Enabled": True},
        {"Name": "ControlRig", "Enabled": True},
        {"Name": "MetaHumanCoreTech", "Enabled": True},
    ],
}


def fmt_bytes(num_bytes: int) -> str:
    val = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if val < 1024.0 or unit == "TB":
            return f"{val:.2f} {unit}"
        val /= 1024.0
    return f"{val:.2f} TB"


def _infer_body_build(folder_name: str) -> tuple[bool, str]:
    """Maps a CrowdSample folder name (e.g. HeavysetFemale_Head01) to (is_female, build_key)."""
    lower = folder_name.lower()
    is_female = "female" in lower
    is_overweight = "heavyset" in lower
    prefix = "f" if is_female else "m"
    weight = "ovw" if is_overweight else "nrw"
    return is_female, f"{prefix}_med_{weight}"


def _infer_preset_role_key(folder_name: str) -> str:
    """Deterministic lowercase role key matching SpaceMetaHuman.cpp (e.g. crowd_average_female_01)."""
    m = re.match(r"^(Average|Heavyset|Short|Tall)(Female|Male)_Head(\d+)$", folder_name, re.IGNORECASE)
    if not m:
        return f"crowd_{folder_name.lower()}"
    build, gender, num = m.groups()
    return f"crowd_{build.lower()}_{gender.lower()}_{num}"


def _is_skipped_editor_only(path: Path) -> bool:
    """Excludes multi-GB editor-only Dataflow graphs, unskinned CombinedSkelMesh sources, and OA_* assets."""
    name = path.name
    stem = path.stem
    if stem.startswith("DF_") or stem.endswith("_Dataflow"):
        return True
    if stem.startswith("OA_") and path.parent.name == stem:
        return True
    if "CombinedSkelMesh" in stem:
        return True
    return False


def build_source_index(content_root: Path) -> tuple[dict[str, Path], dict[str, str]]:
    """Indexes all `.uasset` packages under `content_root` with exact and case-folded lookup tables."""
    exact_paths: dict[str, Path] = {}
    lower_to_exact: dict[str, str] = {}
    for uasset in sorted(content_root.rglob("*.uasset")):
        rel_no_ext = uasset.relative_to(content_root).with_suffix("").as_posix()
        exact_paths[rel_no_ext] = uasset
        lower_to_exact[rel_no_ext.lower()] = rel_no_ext
    return exact_paths, lower_to_exact


def trace_closure(
    seed_files: list[Path],
    content_root: Path,
    exact_paths: dict[str, Path],
    lower_to_exact: dict[str, str],
) -> tuple[set[Path], list[dict[str, str]], list[str]]:
    """Traces transitive `/MetaHumanCrowdContent/...` `.uasset` references, skipping editor-only bloat."""
    visited: set[Path] = set()
    case_mismatches: list[dict[str, str]] = []
    unresolved_refs: set[str] = set()
    queue: deque[Path] = deque(seed_files)

    while queue:
        cur = queue.popleft()
        if cur in visited or not cur.exists() or _is_skipped_editor_only(cur):
            continue
        visited.add(cur)
        data = cur.read_bytes()
        src_rel = cur.relative_to(content_root).as_posix()
        for match in PACKAGE_REF_RE.findall(data):
            ref = match.decode("ascii", "ignore").rstrip("/")
            if not ref:
                continue
            target = exact_paths.get(ref)
            if target is None:
                folded = lower_to_exact.get(ref.lower())
                if folded is not None:
                    target = exact_paths[folded]
                    case_mismatches.append({"source": src_rel, "reference": ref, "disk": folded})
                else:
                    # Only report non-skipped unresolved references (ignore intentional DF_/OA_/CombinedSkelMesh skips).
                    tail = ref.rsplit("/", 1)[-1]
                    if not (
                        tail.startswith("DF_")
                        or tail.endswith("_Dataflow")
                        or tail.startswith("OA_")
                        or "CombinedSkelMesh" in tail
                    ):
                        unresolved_refs.add(ref)
                    continue
            if target not in visited and not _is_skipped_editor_only(target):
                queue.append(target)

    return visited, case_mismatches, sorted(unresolved_refs)


def discover_characters(content_root: Path) -> tuple[list[dict[str, Any]], list[Path]]:
    """Discovers all 16 assembled MetaHumans under `Content/Characters/Assembled/`."""
    assembled_root = content_root / "Characters" / "Assembled"
    if not assembled_root.is_dir():
        raise FileNotFoundError(f"Expected Characters/Assembled directory under {content_root}")

    characters: list[dict[str, Any]] = []
    seeds: list[Path] = []

    for char_dir in sorted(assembled_root.iterdir()):
        if not char_dir.is_dir() or char_dir.name == "Common":
            continue
        bp_file = next(iter(sorted(char_dir.glob("BP_*.uasset"))), None)
        body_file = next(iter(sorted((char_dir / "Body").glob("SKM_*_BodyMesh.uasset"))), None)
        face_file = next(iter(sorted((char_dir / "Face").glob("SKM_*_FaceMesh.uasset"))), None)
        if not body_file or not face_file:
            continue

        for p in (bp_file, body_file, face_file):
            if p is not None:
                seeds.append(p)

        is_female, body_build = _infer_body_build(char_dir.name)
        role_key = _infer_preset_role_key(char_dir.name)

        def to_ue_object_path(file_path: Path | None) -> str:
            if file_path is None:
                return ""
            rel = file_path.relative_to(content_root).with_suffix("").as_posix()
            return f"{MOUNT_PREFIX}{rel}.{file_path.stem}"

        characters.append(
            {
                "role_key": role_key,
                "folder": char_dir.name,
                "gender": "female" if is_female else "male",
                "body_build": body_build,
                "blueprint": to_ue_object_path(bp_file),
                "body": to_ue_object_path(body_file),
                "face": to_ue_object_path(face_file),
            }
        )

    return characters, seeds


def _classify_ca_build(stem: str) -> str | None:
    lower = stem.lower()
    for key in ("f_med_nrw", "f_med_ovw", "m_med_nrw", "m_med_ovw"):
        if key in lower:
            return key
    return None


def discover_outfits(
    content_root: Path,
    outfit_tier: str,
) -> tuple[list[dict[str, Any]], list[Path]]:
    """Discovers selected 3-piece ChaosCloth outfits (`CA_*.uasset` + `MI_crowd_*.uasset`)."""
    outfits_root = content_root / "Outfits"
    if not outfits_root.is_dir():
        raise FileNotFoundError(f"Expected Outfits directory under {content_root}")

    allowed_folders = set(OUTFIT_TIERS[outfit_tier])
    outfits: list[dict[str, Any]] = []
    seeds: list[Path] = []

    # Shared crowd fabric master material
    shared_mats = content_root / "Materials"
    if shared_mats.is_dir():
        for mf in sorted(shared_mats.glob("*.uasset")):
            seeds.append(mf)

    for category in ("Tops", "Bottoms", "Shoes"):
        cat_dir = outfits_root / category
        if not cat_dir.is_dir():
            continue
        slot_name = {"Tops": "top", "Bottoms": "bottom", "Shoes": "shoes"}[category]
        for sub in sorted(cat_dir.iterdir()):
            if not sub.is_dir() or sub.name not in allowed_folders:
                continue

            ca_by_build: dict[str, str] = {}
            for ca_file in sorted(sub.rglob("CA_*.uasset")):
                if _is_skipped_editor_only(ca_file):
                    continue
                build_key = _classify_ca_build(ca_file.stem)
                if not build_key:
                    continue
                rel = ca_file.relative_to(content_root).with_suffix("").as_posix()
                ca_by_build[build_key] = f"{MOUNT_PREFIX}{rel}.{ca_file.stem}"
                seeds.append(ca_file)

            crowd_mats: list[str] = []
            for mi_file in sorted(sub.rglob("MI_crowd_*.uasset")):
                rel = mi_file.relative_to(content_root).with_suffix("").as_posix()
                crowd_mats.append(f"{MOUNT_PREFIX}{rel}.{mi_file.stem}")
                seeds.append(mi_file)

            outfits.append(
                {
                    "outfit_id": sub.name,
                    "slot": slot_name,
                    "cloth_assets": ca_by_build,
                    "crowd_materials": crowd_mats,
                    "primary_crowd_material": crowd_mats[0] if crowd_mats else "",
                }
            )

    return outfits, seeds


def _bucket_file(rel_posix: str) -> str:
    if rel_posix.startswith("Characters/Assembled/Common/"):
        return "characters_common"
    if rel_posix.startswith("Characters/Assembled/") and "/Body/Baked/" in rel_posix:
        return "characters_body_baked_vt"
    if rel_posix.startswith("Characters/Assembled/") and "/Face/" in rel_posix:
        return "characters_face_meshes_and_textures"
    if rel_posix.startswith("Characters/Assembled/"):
        return "characters_body_meshes_and_bps"
    if rel_posix.startswith("Outfits/") and "/ClothAssets/" in rel_posix:
        return "outfits_cloth_assets"
    if rel_posix.startswith("Outfits/"):
        return "outfits_materials_and_textures"
    if rel_posix.startswith("Materials/"):
        return "shared_crowd_materials"
    return "other"


def copy_if_needed(src: Path, dst: Path) -> tuple[bool, int]:
    """Idempotent file copy skipping files with identical size and mtime."""
    st = src.stat()
    if dst.exists():
        dst_st = dst.stat()
        if dst_st.st_size == st.st_size and int(dst_st.st_mtime) == int(st.st_mtime):
            return False, st.st_size
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True, st.st_size


def run_harvest(
    *,
    source_root: Path = DEFAULT_SOURCE,
    dest_root: Path = DEFAULT_DEST,
    outfit_tier: str = "curated10",
    manifest_out: Path | None = DEFAULT_MANIFEST,
    report_out: Path | None = DEFAULT_REPORT,
    apply_changes: bool = False,
) -> dict[str, Any]:
    if outfit_tier not in OUTFIT_TIERS:
        raise ValueError(f"Unsupported outfit tier '{outfit_tier}' (expected one of {sorted(OUTFIT_TIERS)})")

    content_root = source_root / "Content"
    if not content_root.is_dir():
        raise FileNotFoundError(f"MetaHumanCrowdSample Content/ not found at {content_root}")

    raw_total_bytes = sum(f.stat().st_size for f in content_root.rglob("*") if f.is_file())
    exact_paths, lower_to_exact = build_source_index(content_root)

    characters, char_seeds = discover_characters(content_root)
    outfits, outfit_seeds = discover_outfits(content_root, outfit_tier)

    char_files, char_case_issues, char_unresolved = trace_closure(
        char_seeds, content_root, exact_paths, lower_to_exact
    )
    outfit_files, outfit_case_issues, outfit_unresolved = trace_closure(
        outfit_seeds, content_root, exact_paths, lower_to_exact
    )
    all_files = sorted(char_files | outfit_files)

    # Size breakdown by category
    buckets: dict[str, dict[str, Any]] = {}
    total_harvest_bytes = 0
    for f in all_files:
        sz = f.stat().st_size
        total_harvest_bytes += sz
        rel = f.relative_to(content_root).as_posix()
        bname = _bucket_file(rel)
        entry = buckets.setdefault(bname, {"file_count": 0, "bytes": 0})
        entry["file_count"] += 1
        entry["bytes"] += sz

    for entry in buckets.values():
        entry["human"] = fmt_bytes(entry["bytes"])

    char_bytes = sum(f.stat().st_size for f in char_files)
    outfit_bytes = sum(f.stat().st_size for f in outfit_files)
    savings_pct = (1.0 - (total_harvest_bytes / raw_total_bytes)) * 100.0 if raw_total_bytes > 0 else 0.0

    copied_count = 0
    skipped_uptodate_count = 0
    copied_bytes = 0
    uplugin_written = False

    if apply_changes:
        dest_content = dest_root / "Content"
        dest_content.mkdir(parents=True, exist_ok=True)
        for src_file in all_files:
            rel = src_file.relative_to(content_root)
            dst_file = dest_content / rel
            did_copy, sz = copy_if_needed(src_file, dst_file)
            if did_copy:
                copied_count += 1
                copied_bytes += sz
            else:
                skipped_uptodate_count += 1

        uplugin_path = dest_root / "MetaHumanCrowdContent.uplugin"
        uplugin_text = json.dumps(RUNTIME_UPLUGIN_DESCRIPTOR, indent=2) + "\n"
        if not uplugin_path.exists() or uplugin_path.read_text(encoding="utf-8") != uplugin_text:
            uplugin_path.write_text(uplugin_text, encoding="utf-8")
            uplugin_written = True

    manifest_doc: dict[str, Any] = {
        "schema": "spacegame_metahuman_crowd_sample_v1",
        "mount_point": "/MetaHumanCrowdContent",
        "plugin_dest": str(dest_root.relative_to(REPO_ROOT)) if dest_root.is_relative_to(REPO_ROOT) else str(dest_root),
        "outfit_tier": outfit_tier,
        "character_count": len(characters),
        "outfit_count": len(outfits),
        "harvest_file_count": len(all_files),
        "harvest_total_bytes": total_harvest_bytes,
        "harvest_total_human": fmt_bytes(total_harvest_bytes),
        "characters": characters,
        "outfits": outfits,
    }

    if apply_changes and manifest_out is not None:
        manifest_out.parent.mkdir(parents=True, exist_ok=True)
        manifest_out.write_text(json.dumps(manifest_doc, indent=2) + "\n", encoding="utf-8")

    report: dict[str, Any] = {
        "schema": "spacegame_metahuman_crowd_harvest_report_v1",
        "mode": "apply" if apply_changes else "dry_run",
        "source_root": str(source_root),
        "dest_root": str(dest_root),
        "outfit_tier": outfit_tier,
        "raw_plugin_bytes": raw_total_bytes,
        "raw_plugin_human": fmt_bytes(raw_total_bytes),
        "harvest_file_count": len(all_files),
        "harvest_total_bytes": total_harvest_bytes,
        "harvest_total_human": fmt_bytes(total_harvest_bytes),
        "size_reduction_pct": round(savings_pct, 1),
        "characters_summary": {
            "count": len(characters),
            "file_count": len(char_files),
            "bytes": char_bytes,
            "human": fmt_bytes(char_bytes),
        },
        "outfits_summary": {
            "tier": outfit_tier,
            "count": len(outfits),
            "file_count": len(outfit_files),
            "bytes": outfit_bytes,
            "human": fmt_bytes(outfit_bytes),
        },
        "size_buckets": buckets,
        "linux_case_mismatch_count": len(char_case_issues) + len(outfit_case_issues),
        "linux_case_mismatches": (char_case_issues + outfit_case_issues)[:25],
        "unresolved_internal_refs": sorted(set(char_unresolved + outfit_unresolved)),
        "apply_stats": {
            "copied_files": copied_count,
            "skipped_uptodate_files": skipped_uptodate_count,
            "copied_bytes": copied_bytes,
            "copied_human": fmt_bytes(copied_bytes),
            "uplugin_written": uplugin_written,
            "manifest_written": bool(apply_changes and manifest_out is not None),
        },
        "characters": characters,
        "outfits": outfits,
    }

    if report_out is not None:
        report_out.parent.mkdir(parents=True, exist_ok=True)
        report_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic UE 5.8 MetaHuman Crowd Sample asset harvester for SpaceGame."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Analyze dependencies, Linux case-sensitivity, and disk budget without copying files (default).",
    )
    mode.add_argument(
        "--apply",
        action="store_true",
        help="Copy harvested runtime assets into Plugins/MetaHumanCrowdContent/ and write manifest.",
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE,
        help=f"Path to downloaded MetaHumanCrowdSample_5.8 plugin (default: {DEFAULT_SOURCE}).",
    )
    parser.add_argument(
        "--dest",
        type=Path,
        default=DEFAULT_DEST,
        help=f"Destination project plugin folder (default: {DEFAULT_DEST}).",
    )
    parser.add_argument(
        "--outfit-tier",
        choices=tuple(OUTFIT_TIERS.keys()),
        default="curated10",
        help="Outfit harvest tier: core6 (~3.49 GB), curated10 (~3.96 GB, default), or all16 (~4.56 GB).",
    )
    parser.add_argument(
        "--manifest-out",
        type=Path,
        default=DEFAULT_MANIFEST,
        help=f"Output crowd manifest JSON path (default: {DEFAULT_MANIFEST}).",
    )
    parser.add_argument(
        "--report-out",
        type=Path,
        default=DEFAULT_REPORT,
        help=f"Output harvest size/audit JSON report path (default: {DEFAULT_REPORT}).",
    )
    args = parser.parse_args(argv)

    apply_mode = bool(args.apply)
    report = run_harvest(
        source_root=args.source,
        dest_root=args.dest,
        outfit_tier=args.outfit_tier,
        manifest_out=args.manifest_out,
        report_out=args.report_out,
        apply_changes=apply_mode,
    )

    print("=== SpaceGame MetaHuman Crowd Sample Harvester ===")
    print(f"  Mode              : {report['mode']}")
    print(f"  Source            : {report['source_root']}")
    print(f"  Destination       : {report['dest_root']}")
    print(f"  Outfit Tier       : {report['outfit_tier']} ({report['outfits_summary']['count']} outfits)")
    print(
        f"  16 Characters     : {report['characters_summary']['count']} assembled MetaHumans | "
        f"{report['characters_summary']['file_count']} files | {report['characters_summary']['human']}"
    )
    print(
        f"  Harvested Outfits : {report['outfits_summary']['count']} ChaosCloth outfits | "
        f"{report['outfits_summary']['file_count']} files | {report['outfits_summary']['human']}"
    )
    print(
        f"  Total Harvest     : {report['harvest_file_count']} files | {report['harvest_total_human']} "
        f"(vs {report['raw_plugin_human']} raw -> -{report['size_reduction_pct']}%)"
    )
    print(f"  Linux Case Audit  : {report['linux_case_mismatch_count']} mismatches")
    print(f"  Size Breakdown    :")
    for bname, info in sorted(report["size_buckets"].items(), key=lambda kv: -kv[1]["bytes"]):
        print(f"    - {bname:36s}: {info['file_count']:4d} files | {info['human']:>10s}")
    if apply_mode:
        st = report["apply_stats"]
        print(
            f"  Applied           : copied={st['copied_files']} ({st['copied_human']}), "
            f"up_to_date={st['skipped_uptodate_files']}, uplugin={st['uplugin_written']}"
        )
    print(f"  Report            : {args.report_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
