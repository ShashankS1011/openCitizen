#!/usr/bin/env python3
"""Exports ONLY the 18 Wave 4A Tier-3 upgraded Hangar/Armory, Transit Systems & Vertical/Maritime
MicroKit GLBs on AWS GPU Blender 5.2.1 and validates every exported GLB with `tier3_qa_gate.py`.

`Tools/blender/export_wave4a_microkits.py`

Exports into a temporary staging folder and copies ONLY the 18 `.glb` files into their canonical
`SourceAssets/generated/loc_kit/<kit>/` locations so existing full-kit `*_manifest.json` files
are never clobbered.

Upgraded Props (18 total — covering 3,158 world instances across Port Meridian, Mos Karran,
Cloudspire Garrison, Cinder Obsidian, Vesper Frostveil, Kharis Prime, CityInteriors & outposts):
  MicroKitHangarArmory (6 props — 922 instances):
    1. mkh_ammo_magazine_crate_bank            (235 — SmartObject registered)
    2. mkh_mobile_power_apu_cart               (217)
    3. mkh_welding_bot_arm_pedestal            (192)
    4. mkh_armor_workbench_station             (130 — SmartObject registered)
    5. mkh_deployable_cover_barricade          ( 83)
    6. mkh_field_comms_uplink_case             ( 65)
  MicroKitTransitSystems (6 props — 960 instances):
    7. mktr_platform_bench_and_shelter_6m      (448 — SmartObject registered)
    8. mktr_ticket_holo_kiosk_2m               (310 — SmartObject registered)
    9. mktr_station_escalator_bank_8m          (107)
   10. mktr_magrail_power_collector_pylon_6m   ( 35)
   11. mktr_panoramic_turbolift_car_4m         ( 30 — SmartObject registered)
   12. mktr_emergency_comm_pillar_2m           ( 30)
  MicroKitVerticalAndMaritime (6 props — 1,276 instances):
   13. mkvm_open_mezzanine_catwalk_6m          (368)
   14. mkvm_alley_crate_barrel_alcove_3m       (349 — SmartObject registered)
   15. mkvm_enclosed_glass_skybridge_8m        (209)
   16. mkvm_narrow_alley_stair_flight_4m       (125)
   17. mkvm_dock_shore_power_pedestal_2m       (120)
   18. mkvm_armored_service_door_intercom_3m   (105 — SmartObject registered)

Usage (ALWAYS on AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave4a_microkits.py \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_hangar_armory \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_transit_systems \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_vertical_and_maritime

Optional Blender script flags (passed after `--`):
  --parts mktr_platform_bench_and_shelter_6m ...   Export a subset of Wave 4A parts
  --qa-json /path/to/wave4a_qa_report.json         Write full tier3_qa_gate JSON report
  --contact-sheet /path/to/wave4a_sheet.jpg        Render 4-view studio contact sheet (<450 KB)
  --no-strict-glass                                Disable strict raw *_glass rejection (default: strict)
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

# Canonical Wave 4A MicroKit manifest: (kit_dir, part_id, theme_name, world_instances)
WAVE4A_MICROKIT_MANIFEST: tuple[tuple[str, str, str, int], ...] = (
    # MicroKitHangarArmory (6 props — 922 instances)
    ("micro_kit_hangar_armory", "mkh_ammo_magazine_crate_bank", "studio", 235),
    ("micro_kit_hangar_armory", "mkh_mobile_power_apu_cart", "studio", 217),
    ("micro_kit_hangar_armory", "mkh_welding_bot_arm_pedestal", "studio", 192),
    ("micro_kit_hangar_armory", "mkh_armor_workbench_station", "studio", 130),
    ("micro_kit_hangar_armory", "mkh_deployable_cover_barricade", "studio", 83),
    ("micro_kit_hangar_armory", "mkh_field_comms_uplink_case", "studio", 65),
    # MicroKitTransitSystems (6 props — 960 instances)
    ("micro_kit_transit_systems", "mktr_platform_bench_and_shelter_6m", "concord_transit", 448),
    ("micro_kit_transit_systems", "mktr_ticket_holo_kiosk_2m", "concord_transit", 310),
    ("micro_kit_transit_systems", "mktr_station_escalator_bank_8m", "concord_transit", 107),
    ("micro_kit_transit_systems", "mktr_magrail_power_collector_pylon_6m", "concord_transit", 35),
    ("micro_kit_transit_systems", "mktr_panoramic_turbolift_car_4m", "concord_transit", 30),
    ("micro_kit_transit_systems", "mktr_emergency_comm_pillar_2m", "concord_transit", 30),
    # MicroKitVerticalAndMaritime (6 props — 1,276 instances)
    ("micro_kit_vertical_and_maritime", "mkvm_open_mezzanine_catwalk_6m", "harbor_vertical", 368),
    ("micro_kit_vertical_and_maritime", "mkvm_alley_crate_barrel_alcove_3m", "harbor_vertical", 349),
    ("micro_kit_vertical_and_maritime", "mkvm_enclosed_glass_skybridge_8m", "harbor_vertical", 209),
    ("micro_kit_vertical_and_maritime", "mkvm_narrow_alley_stair_flight_4m", "harbor_vertical", 125),
    ("micro_kit_vertical_and_maritime", "mkvm_dock_shore_power_pedestal_2m", "harbor_vertical", 120),
    ("micro_kit_vertical_and_maritime", "mkvm_armored_service_door_intercom_3m", "harbor_vertical", 105),
)

WAVE4A_PART_IDS: tuple[str, ...] = tuple(row[1] for row in WAVE4A_MICROKIT_MANIFEST)


def _parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="Export & QA-validate Wave 4A Tier-3 MicroKit props.")
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of part IDs to export.")
    parser.add_argument("--qa-json", default=None, help="Optional output path for tier3_qa_gate JSON report.")
    parser.add_argument("--contact-sheet", default=None, help="Optional output JPEG path for 4-view studio contact sheet.")
    parser.add_argument("--no-strict-glass", action="store_true", help="Disable strict raw *_glass rejection.")
    return parser.parse_args(argv)


def _kit_builders() -> dict[str, tuple[Any, Any]]:
    import micro_kit_hangar_armory as mkh
    import micro_kit_transit_systems as mktr
    import micro_kit_vertical_and_maritime as mkvm

    return {
        "micro_kit_hangar_armory": (mkh.build_theme_materials, mkh.build_hangar_armory_cache),
        "micro_kit_transit_systems": (mktr.build_theme_materials, mktr.build_transit_cache),
        "micro_kit_vertical_and_maritime": (mkvm.build_theme_materials, mkvm.build_vert_maritime_cache),
    }


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(sys.argv if argv is None else argv)

    import bpy
    import micro_kit as mk

    kit_map = _kit_builders()
    wanted = set(args.parts) if args.parts else set(WAVE4A_PART_IDS)
    targets = [row for row in WAVE4A_MICROKIT_MANIFEST if row[1] in wanted]
    if not targets:
        raise ValueError(f"No matching Wave 4A parts for --parts={args.parts}")

    # Group by kit so theme materials are built once per kit inside a clean Blender factory scene
    by_kit: dict[str, list[tuple[str, str, int]]] = {}
    for kit_dir, part_id, theme_name, inst_cnt in targets:
        by_kit.setdefault(kit_dir, []).append((part_id, theme_name, inst_cnt))

    exported_records: list[dict[str, Any]] = []
    exported_glbs: list[Path] = []

    with tempfile.TemporaryDirectory(prefix="wave4a_tier3_mk_") as tmp_root:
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
                    f"[Wave4AExport] {pid:42s} | {tris:6,d} tris | "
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
