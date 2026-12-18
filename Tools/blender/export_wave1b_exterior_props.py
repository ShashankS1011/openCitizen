#!/usr/bin/env python3
"""Exports ONLY the 15 Wave 1B-1 Tier-3 upgraded exterior street & plaza prop GLBs on AWS GPU Blender 5.2.1
and validates every exported GLB with `tier3_qa_gate.py`.

`Tools/blender/export_wave1b_exterior_props.py`

Exports into a temporary staging folder and copies ONLY the 15 `.glb` files into their canonical
`SourceAssets/generated/loc_kit/<kit>/` locations so existing full-kit `*_manifest.json` files
are never clobbered.

Upgraded Props (15 total — covering 14,844 exterior world instances across Meridian, Mos Karran,
Kharis Prime, Cinder Obsidian, Vesper Frostveil & outposts):
  MicroKitUrbanStreetscape (7 props — 8,410 instances):
    1. mkst_cafe_bistro_patio_set_3m         (2,032)
    2. mkst_recessed_trench_drain_grate_4m   (1,669)
    3. mkst_tree_grate_planter_bed_4m        (1,471)
    4. mkst_solar_shade_pergola_6m           (  979)
    5. mkst_neighborhood_holo_map_kiosk_3m   (  916 — SmartObject registered)
    6. mkst_tall_civic_streetlamp_7m         (  672)
    7. mkst_terraced_flowerbed_divider_6m    (  671)
  MicroKitHighSociety (4 props — 3,824 instances):
    8. mkhs_sculpted_olive_tree_planter_3m   (2,052)
    9. mkhs_illuminated_arch_portal_4m       (  682)
   10. mkhs_brass_wayfinding_monolith_3m     (  625)
   11. mkhs_curved_brass_glass_balustrade_4m (  465)
  MicroKitUnderworldGrunge (4 props — 2,610 exterior instances; 1,179 SmartObject total on milk crates):
   12. mku_corrugated_alley_awning_4m        (  735)
   13. mku_oil_drum_spill_cluster_2m         (  709)
   14. mku_metal_milk_crate_stack_1m         (  623 — SmartObject registered)
   15. mku_worn_holo_menu_board_2m           (  543)

Usage (ALWAYS on AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave1b_exterior_props.py \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_urban_streetscape \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_high_society \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_underworld_grunge

Optional Blender script flags (passed after `--`):
  --parts mkst_cafe_bistro_patio_set_3m ...   Export a subset of Wave 1B-1 parts
  --qa-json /path/to/wave1b_qa_report.json    Write full tier3_qa_gate JSON report
  --contact-sheet /path/to/wave1b_sheet.jpg   Render 4-view studio contact sheet (<450 KB)
  --strict-glass                              Fail QA on any raw *_glass material slot (default: enabled)
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
LOC_KIT = HERE / "loc_kit"
PROJECT = HERE.parents[1]
if str(LOC_KIT) not in sys.path:
    sys.path.insert(0, str(LOC_KIT))

import tier3_qa_gate as qa  # noqa: E402

# Canonical Wave 1B-1 exterior prop manifest: (kit_dir, part_id, theme_name, world_instances)
WAVE1B_EXTERIOR_MANIFEST: tuple[tuple[str, str, str, int], ...] = (
    # MicroKitUrbanStreetscape (7 props — 8,410 instances)
    ("micro_kit_urban_streetscape", "mkst_cafe_bistro_patio_set_3m", "arden_civic", 2032),
    ("micro_kit_urban_streetscape", "mkst_recessed_trench_drain_grate_4m", "arden_civic", 1669),
    ("micro_kit_urban_streetscape", "mkst_tree_grate_planter_bed_4m", "arden_civic", 1471),
    ("micro_kit_urban_streetscape", "mkst_solar_shade_pergola_6m", "arden_civic", 979),
    ("micro_kit_urban_streetscape", "mkst_neighborhood_holo_map_kiosk_3m", "arden_civic", 916),
    ("micro_kit_urban_streetscape", "mkst_tall_civic_streetlamp_7m", "arden_civic", 672),
    ("micro_kit_urban_streetscape", "mkst_terraced_flowerbed_divider_6m", "arden_civic", 671),
    # MicroKitHighSociety (4 props — 3,824 instances)
    ("micro_kit_high_society", "mkhs_sculpted_olive_tree_planter_3m", "concord_capitol", 2052),
    ("micro_kit_high_society", "mkhs_illuminated_arch_portal_4m", "concord_capitol", 682),
    ("micro_kit_high_society", "mkhs_brass_wayfinding_monolith_3m", "concord_capitol", 625),
    ("micro_kit_high_society", "mkhs_curved_brass_glass_balustrade_4m", "concord_capitol", 465),
    # MicroKitUnderworldGrunge (4 props — 2,610 exterior instances)
    ("micro_kit_underworld_grunge", "mku_corrugated_alley_awning_4m", "underworld_alley", 735),
    ("micro_kit_underworld_grunge", "mku_oil_drum_spill_cluster_2m", "underworld_alley", 709),
    ("micro_kit_underworld_grunge", "mku_metal_milk_crate_stack_1m", "underworld_alley", 623),
    ("micro_kit_underworld_grunge", "mku_worn_holo_menu_board_2m", "underworld_alley", 543),
)

WAVE1B_PART_IDS: tuple[str, ...] = tuple(row[1] for row in WAVE1B_EXTERIOR_MANIFEST)


def _parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="Export & QA-validate Wave 1B-1 Tier-3 exterior props.")
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of part IDs to export.")
    parser.add_argument("--qa-json", default=None, help="Optional output path for tier3_qa_gate JSON report.")
    parser.add_argument("--contact-sheet", default=None, help="Optional output JPEG path for 4-view studio contact sheet.")
    parser.add_argument("--no-strict-glass", action="store_true", help="Disable strict raw *_glass rejection.")
    return parser.parse_args(argv)


def _kit_builders() -> dict[str, tuple[Any, Any]]:
    import micro_kit_high_society as mkhs
    import micro_kit_underworld_grunge as mku
    import micro_kit_urban_streetscape as mkst

    return {
        "micro_kit_urban_streetscape": (mkst.build_theme_materials, mkst.build_streetscape_cache),
        "micro_kit_high_society": (mkhs.build_theme_materials, mkhs.build_high_society_cache),
        "micro_kit_underworld_grunge": (mku.build_theme_materials, mku.build_underworld_cache),
    }


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(sys.argv if argv is None else argv)

    import bpy
    import micro_kit as mk

    kit_map = _kit_builders()
    wanted = set(args.parts) if args.parts else set(WAVE1B_PART_IDS)
    targets = [row for row in WAVE1B_EXTERIOR_MANIFEST if row[1] in wanted]
    if not targets:
        raise ValueError(f"No matching Wave 1B-1 parts for --parts={args.parts}")

    # Group by kit so theme materials are built once per kit inside a clean Blender factory scene
    by_kit: dict[str, list[tuple[str, str, int]]] = {}
    for kit_dir, part_id, theme_name, inst_cnt in targets:
        by_kit.setdefault(kit_dir, []).append((part_id, theme_name, inst_cnt))

    exported_records: list[dict[str, Any]] = []
    exported_glbs: list[Path] = []

    with tempfile.TemporaryDirectory(prefix="wave1b_tier3_ext_") as tmp_root:
        for kit_dir, kit_rows in by_kit.items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            mat_fn, cache_fn = kit_map[kit_dir]
            theme_name = kit_rows[0][1]
            part_ids = [r[0] for r in kit_rows]
            inst_lookup = {r[0]: r[2] for r in kit_rows}

            stage_dir = os.path.join(tmp_root, kit_dir)
            theme_mats = mat_fn(theme_name)
            cache = cache_fn(theme_mats, part_ids=part_ids, export_dir=stage_dir, verbose=True)

            dst_dir = PROJECT / "SourceAssets" / "generated" / "loc_kit" / kit_dir
            dst_dir.mkdir(parents=True, exist_ok=True)
            for pid in part_ids:
                src_glb = Path(stage_dir) / f"{pid}.glb"
                dst_glb = dst_dir / f"{pid}.glb"
                shutil.copy2(src_glb, dst_glb)
                exported_glbs.append(dst_glb)

                mesh = cache[pid]
                tris = mk._mesh_tri_count(mesh)
                bmin, bmax = mk._mesh_bounds(mesh)
                rec = {
                    "kit": kit_dir,
                    "part_id": pid,
                    "world_instances": inst_lookup[pid],
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "bytes": dst_glb.stat().st_size,
                    "tris": tris,
                    "size_m": [round(bmax[i] - bmin[i], 4) for i in range(3)],
                    "z_min": round(bmin[2], 4),
                }
                exported_records.append(rec)
                print(
                    f"[Wave1BExport] {pid:40s} | {tris:6,d} tris | "
                    f"size={rec['size_m']} | z_min={rec['z_min']:+.4f} | {rec['bytes']:,d} bytes",
                    flush=True,
                )

    # Validate every exported GLB through tier3_qa_gate.py (strict zero-glass, z_min, SmartObject bbox, tri band, mats>=3)
    qa_summary = qa.validate_glbs(
        exported_glbs,
        tier="auto",
        mount_mode="ground",
        z_tol=0.008,
        bbox_tol=0.05,
        min_materials=3,
        strict_glass=not args.no_strict_glass,
    )

    if args.qa_json:
        qa_path = Path(args.qa_json)
        qa_path.parent.mkdir(parents=True, exist_ok=True)
        qa_path.write_text(json.dumps({"exported": exported_records, "qa": qa_summary}, indent=2), encoding="utf-8")

    if args.contact_sheet:
        qa.render_contact_sheet(
            exported_glbs[:4],
            args.contact_sheet,
            samples=32,
            qa_kwargs={"strict_glass": not args.no_strict_glass},
        )

    payload = {
        "ok": bool(qa_summary["ok"]),
        "total_exported": len(exported_records),
        "total_world_instances_covered": sum(r["world_instances"] for r in exported_records),
        "qa_passed": qa_summary["passed"],
        "qa_failed": qa_summary["failed"],
        "exported": exported_records,
        "qa_results": qa_summary["results"],
    }
    print(json.dumps(payload, indent=2), flush=True)
    return 0 if qa_summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
