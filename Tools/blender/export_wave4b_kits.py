#!/usr/bin/env python3
"""Exports ONLY the 24 Wave 4B Tier-3 upgraded Sci-Fi Architectural, Streetscape, Civic &
Groundworks GLBs on AWS GPU Blender 5.2.1 and validates every exported GLB with `tier3_qa_gate.py`
plus strict <=3.0% footprint parity against baseline placed city/outpost bounds.

`Tools/blender/export_wave4b_kits.py`

Exports into a temporary staging folder and copies ONLY the 24 `.glb` files into their canonical
`SourceAssets/generated/loc_kit/<kit>/` locations so existing full-kit `*_manifest.json` files
are never clobbered.

Upgraded Assets (24 total — covering 15,336 world instances across Port Meridian, Mos Karran,
Cloudspire Garrison, Cinder Obsidian, Vesper Frostveil, Kharis Prime & frontier outposts):
  micro_kit_variants (6 parts — 1,596 instances):
    1. mk_ballistic_window_4m__core_luxury         (388)
    2. mk_maint_balcony_4m__core_luxury            (376)
    3. mk_int_bulkhead_frame__core_luxury          (244)
    4. mk_armor_panel_4m__core_luxury              (244)
    5. mk_floodlight_bank__core_luxury             (184)
    6. mk_comms_dish_assembly__core_luxury         (160)
  micro_kit_variants_w2 (6 parts — 1,449 instances):
    7. mk_hvac_louver_bay_4m__frontier_salvage     (625)
    8. mk_stair_flight_4m__core_luxury             (370)
    9. mk_corner_bumper_4m__core_luxury            (208)
   10. mk_catwalk_grate_4m__core_luxury            (124)
   11. mk_int_holo_pedestal__core_luxury           ( 64)
   12. mk_int_ergo_chair__industrial_heavy         ( 58)
  urban_street_kit (6 parts — 11,521 instances):
   13. urb_side_street_24m                         (7,352)
   14. urb_dense_midrise_row_48m                   (1,713)
   15. urb_shopfront_arcade_24m                    (1,116)
   16. urb_courtyard_block_48m                     (  919)
   17. urb_commercial_galleria_48m                 (  411)
   18. urb_back_alley_16m                          (   10)
  groundworks_kit (6 parts — 770 instances):
   19. gw_retaining_embankment_wall_16m            (189)
   20. gw_concrete_terrace_pad_12m                 (154)
   21. gw_access_ramp_12m                          (130)
   22. gw_metal_walkway_deck_8m                    (109)
   23. gw_industrial_deckway_16m                   (103)
   24. gw_perimeter_security_fence_12m             ( 85)

Skipped Natural / Megascans Elements (per Art Direction Directive):
  - gw_gravel_dirt_track_16m (organic gravel/logs/stones -> Megascans)
  - gw_frontier_boardwalk_12m (organic cedar-timber frontier boardwalk -> Megascans)
  - urb_planter_foliage hedges/trees (natural flora inside streetscape planters -> Megascans)

Usage (ALWAYS on AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave4b_kits.py \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_variants \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_variants_w2 \\
    --sync-out SourceAssets/generated/loc_kit/urban_street_kit \\
    --sync-out SourceAssets/generated/loc_kit/groundworks_kit

Optional Blender script flags (passed after `--`):
  --parts urb_side_street_24m ...          Export a subset of Wave 4B parts
  --qa-json /path/to/wave4b_qa_report.json Write full tier3_qa_gate + footprint JSON report
  --contact-sheet /path/to/wave4b.jpg      Render 4-view studio contact sheet (<450 KB)
  --no-strict-glass                        Disable strict raw *_glass rejection (default: strict)
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
LOC_KIT = HERE / "loc_kit"
PROJECT = HERE.parents[1]
if str(LOC_KIT) not in sys.path:
    sys.path.insert(0, str(LOC_KIT))

import tier3_qa_gate as qa  # noqa: E402

# Canonical Wave 4B manifest:
# (kit_dir, part_id, mount_mode, world_instances, baseline_size_xyz, baseline_z_min)
WAVE4B_MANIFEST: tuple[tuple[str, str, str, int, tuple[float, float, float], float], ...] = (
    # micro_kit_variants (6 parts — 1,596 instances)
    ("micro_kit_variants", "mk_ballistic_window_4m__core_luxury",    "ground",   388, (4.080, 0.962, 2.659),   0.000),
    ("micro_kit_variants", "mk_maint_balcony_4m__core_luxury",       "floating", 376, (4.100, 1.769, 2.374),  -1.200),
    ("micro_kit_variants", "mk_int_bulkhead_frame__core_luxury",     "ground",   244, (4.060, 0.947, 3.620),   0.000),
    ("micro_kit_variants", "mk_armor_panel_4m__core_luxury",         "ground",   244, (4.000, 0.630, 3.600),   0.000),
    ("micro_kit_variants", "mk_floodlight_bank__core_luxury",        "ground",   184, (1.740, 0.698, 1.172),   0.000),
    ("micro_kit_variants", "mk_comms_dish_assembly__core_luxury",    "ground",   160, (2.280, 2.074, 2.750),   0.000),
    # micro_kit_variants_w2 (6 parts — 1,449 instances)
    ("micro_kit_variants_w2", "mk_hvac_louver_bay_4m__frontier_salvage", "ground",   625, (4.053, 1.346, 2.405),  0.000),
    ("micro_kit_variants_w2", "mk_stair_flight_4m__core_luxury",         "ground",   370, (1.600, 3.838, 4.789),  0.000),
    ("micro_kit_variants_w2", "mk_corner_bumper_4m__core_luxury",        "floating", 208, (1.100, 1.100, 4.042), -0.021),
    ("micro_kit_variants_w2", "mk_catwalk_grate_4m__core_luxury",        "floating", 124, (4.000, 1.512, 1.932), -0.822),
    ("micro_kit_variants_w2", "mk_int_holo_pedestal__core_luxury",       "ground",    64, (2.000, 2.000, 1.534),  0.000),
    ("micro_kit_variants_w2", "mk_int_ergo_chair__industrial_heavy",     "ground",    58, (0.880, 0.659, 1.385),  0.000),
    # urban_street_kit (6 parts — 11,521 instances)
    ("urban_street_kit", "urb_side_street_24m",           "floating", 7352, (24.000, 12.000, 17.990), -12.000),
    ("urban_street_kit", "urb_dense_midrise_row_48m",     "floating", 1713, (49.182, 27.666, 62.200), -12.000),
    ("urban_street_kit", "urb_shopfront_arcade_24m",      "floating", 1116, (24.200,  8.000, 13.040),  -6.100),
    ("urban_street_kit", "urb_courtyard_block_48m",       "floating",  919, (49.974, 49.974, 51.100), -14.000),
    ("urban_street_kit", "urb_commercial_galleria_48m",   "floating",  411, (49.974, 49.974, 45.940), -14.000),
    ("urban_street_kit", "urb_back_alley_16m",            "floating",   10, (16.000,  6.000, 13.274),  -8.100),
    # groundworks_kit (6 parts — 770 instances)
    ("groundworks_kit", "gw_retaining_embankment_wall_16m", "floating", 189, (16.000,  8.176,  8.860), -7.500),
    ("groundworks_kit", "gw_concrete_terrace_pad_12m",      "floating", 154, (15.167, 15.167,  6.920), -6.000),
    ("groundworks_kit", "gw_access_ramp_12m",               "floating", 130, (12.397,  7.154,  9.920), -5.000),
    ("groundworks_kit", "gw_metal_walkway_deck_8m",         "floating", 109, ( 8.120,  3.360,  7.200), -6.000),
    ("groundworks_kit", "gw_industrial_deckway_16m",        "floating", 103, (16.010,  9.768,  3.840), -3.500),
    ("groundworks_kit", "gw_perimeter_security_fence_12m",  "floating",  85, (12.000,  1.542,  6.540), -1.600),
)

WAVE4B_PART_IDS: tuple[str, ...] = tuple(row[1] for row in WAVE4B_MANIFEST)

WAVE4B_SKIPPED_MEGASCANS: tuple[tuple[str, str, str], ...] = (
    ("groundworks_kit", "gw_gravel_dirt_track_16m", "Organic gravel/stone/log path deferred to Megascans"),
    ("groundworks_kit", "gw_frontier_boardwalk_12m", "Organic weathered cedar-timber boardwalk deferred to Megascans"),
    ("urban_street_kit", "urb_planter_foliage", "Natural planter hedges/trees excluded from procedural Tier-3 detail budget (Megascans)"),
)


def _parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="Export & QA-validate Wave 4B Tier-3 Kit assets.")
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of Wave 4B part IDs to export.")
    parser.add_argument("--qa-json", default=None, help="Optional output path for tier3_qa_gate JSON report.")
    parser.add_argument("--contact-sheet", default=None, help="Optional output JPEG path for 4-view studio contact sheet.")
    parser.add_argument("--no-strict-glass", action="store_true", help="Disable strict raw *_glass rejection.")
    return parser.parse_args(argv)


def _export_kit_subset(kit_dir: str, part_ids: list[str], stage_dir: str) -> None:
    """Exports ONLY `part_ids` for one of the 4 Wave 4B kits into `stage_dir`."""
    if kit_dir == "micro_kit_variants":
        import micro_kit_variants as mkv
        mkv.build_variant_kit_cache(
            export_dir=stage_dir,
            include_bases=False,
            part_ids=part_ids,
            verbose=True,
        )
    elif kit_dir == "micro_kit_variants_w2":
        import micro_kit_variants_wave2 as mkv2
        mkv2.build_variant_w2_kit_cache(
            export_dir=stage_dir,
            include_bases=False,
            part_ids=part_ids,
            verbose=True,
        )
    elif kit_dir == "urban_street_kit":
        import urban_street_kit as urb
        urb.export_all_urban_street_kit(out_dir=stage_dir, part_ids=part_ids)
    elif kit_dir == "groundworks_kit":
        import groundworks_kit as gw
        mats = gw.build_groundworks_materials()
        gw.build_groundworks_kit_cache(mats, export_dir=stage_dir, part_ids=part_ids, verbose=True)
    else:
        raise ValueError(f"Unsupported Wave 4B kit_dir: {kit_dir}")


def _check_footprint_drift(
    actual_size: tuple[float, float, float],
    baseline_size: tuple[float, float, float],
    max_drift_frac: float = 0.03,
) -> tuple[bool, dict[str, float], list[str]]:
    deltas: dict[str, float] = {}
    errs: list[str] = []
    ok = True
    for i, ax in enumerate(("x", "y", "z")):
        base_v = float(baseline_size[i])
        act_v = float(actual_size[i])
        rel = abs(act_v - base_v) / base_v if base_v > 1e-5 else abs(act_v - base_v)
        deltas[ax] = round(rel * 100.0, 2)
        if rel > max_drift_frac:
            ok = False
            errs.append(
                f"footprint_drift_{ax}: actual={act_v:.4f}m vs baseline={base_v:.4f}m "
                f"({rel * 100.0:.2f}% > {max_drift_frac * 100.0:.1f}%)"
            )
    return ok, deltas, errs


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(sys.argv if argv is None else argv)

    import bpy

    wanted = set(args.parts) if args.parts else set(WAVE4B_PART_IDS)
    targets = [row for row in WAVE4B_MANIFEST if row[1] in wanted]
    if not targets:
        raise ValueError(f"No matching Wave 4B parts for --parts={args.parts}")

    by_kit: dict[str, list[tuple[str, str, int, tuple[float, float, float], float]]] = {}
    for kit_dir, part_id, mount_mode, inst_cnt, base_size, base_zmin in targets:
        by_kit.setdefault(kit_dir, []).append((part_id, mount_mode, inst_cnt, base_size, base_zmin))

    exported_records: list[dict[str, Any]] = []
    exported_glbs: list[Path] = []
    qa_results: list[dict[str, Any]] = []
    qa_passed = 0
    qa_failed = 0

    with tempfile.TemporaryDirectory(prefix="wave4b_tier3_") as tmp_root:
        for kit_dir, kit_rows in by_kit.items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            part_ids = [r[0] for r in kit_rows]
            stage_dir = os.path.join(tmp_root, kit_dir)
            os.makedirs(stage_dir, exist_ok=True)

            _export_kit_subset(kit_dir, part_ids, stage_dir)

            dst_dir = PROJECT / "SourceAssets" / "generated" / "loc_kit" / kit_dir
            dst_dir.mkdir(parents=True, exist_ok=True)

            for pid, mount_mode, inst_cnt, base_size, base_zmin in kit_rows:
                src_glb = Path(stage_dir) / f"{pid}.glb"
                if not src_glb.is_file():
                    raise FileNotFoundError(f"Expected staged GLB missing: {src_glb}")
                dst_glb = dst_dir / f"{pid}.glb"
                shutil.copy2(src_glb, dst_glb)
                exported_glbs.append(dst_glb)

                res = qa.validate_glb(
                    dst_glb,
                    tier="auto",
                    mount_mode=mount_mode,
                    z_tol=0.008,
                    bbox_tol=0.03,
                    min_materials=3,
                    strict_glass=not args.no_strict_glass,
                )
                fp_ok, fp_deltas, fp_errs = _check_footprint_drift(res.size_zup, base_size, max_drift_frac=0.03)
                res_dict = asdict(res)
                res_dict["checks"]["footprint_parity_3pct"] = fp_ok
                res_dict["footprint_delta_pct"] = fp_deltas
                res_dict["baseline_size_m"] = list(base_size)
                res_dict["baseline_z_min"] = base_zmin
                if fp_errs:
                    res_dict["errors"].extend(fp_errs)
                    res_dict["passed"] = False

                if res_dict["passed"]:
                    qa_passed += 1
                else:
                    qa_failed += 1
                qa_results.append(res_dict)

                rec = {
                    "kit": kit_dir,
                    "part_id": pid,
                    "mount_mode": mount_mode,
                    "world_instances": inst_cnt,
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "bytes": dst_glb.stat().st_size,
                    "tris": res.triangles,
                    "tier_band": res.tier_band,
                    "size_m": [round(v, 4) for v in res.size_zup],
                    "z_min": round(res.z_min, 4),
                    "material_count": res.material_count,
                    "footprint_delta_pct": fp_deltas,
                    "qa_passed": res_dict["passed"],
                }
                exported_records.append(rec)
                status = "PASS" if res_dict["passed"] else "FAIL"
                print(
                    f"[Wave4BExport] [{status}] {pid:42s} | {res.triangles:6,d} tris ({res.tier_band:6s}) | "
                    f"size={rec['size_m']} | drift={max(fp_deltas.values()):.2f}% | z_min={rec['z_min']:+.4f} | "
                    f"mats={res.material_count} | {rec['bytes']:,d} bytes",
                    flush=True,
                )

    all_ok = qa_failed == 0 and qa_passed == len(exported_records)
    qa_summary = {
        "ok": all_ok,
        "passed": qa_passed,
        "failed": qa_failed,
        "results": qa_results,
    }

    if args.qa_json:
        qa_path = Path(args.qa_json)
        qa_path.parent.mkdir(parents=True, exist_ok=True)
        qa_path.write_text(
            json.dumps({"exported": exported_records, "qa": qa_summary}, indent=2),
            encoding="utf-8",
        )

    if args.contact_sheet:
        qa.render_contact_sheet(
            exported_glbs[:4],
            args.contact_sheet,
            samples=32,
            qa_kwargs={"strict_glass": not args.no_strict_glass},
        )

    payload = {
        "ok": all_ok,
        "total_exported": len(exported_records),
        "total_world_instances_covered": sum(r["world_instances"] for r in exported_records),
        "qa_passed": qa_passed,
        "qa_failed": qa_failed,
        "skipped_megascans": [
            {"kit": k, "asset": a, "reason": r} for k, a, r in WAVE4B_SKIPPED_MEGASCANS
        ],
        "exported": exported_records,
        "qa_results": qa_results,
    }
    print(json.dumps(payload, indent=2), flush=True)
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
