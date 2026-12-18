#!/usr/bin/env python3
"""Exports ONLY the 24 Wave 5A Tier-3 upgraded Arden Outpost, Cargo Hub, Refinery & Starport Town
Architectural Kit GLBs on AWS GPU Blender 5.2.1 and validates every exported GLB with
`tier3_qa_gate.py` + `<= 3%` architectural footprint drift checks against canonical manifests.

`Tools/blender/export_wave5a_outpost_kits.py`

Exports into a temporary staging folder and copies ONLY the 24 `.glb` files into their canonical
`SourceAssets/generated/loc_kit/<kit>/` locations so existing full-kit `*_manifest.json` files
are never clobbered.

Upgraded Hero Architectural Modules (24 total — covering 3,607 world instances across Arden,
Kharis, Port Meridian & Coruscant sectors; natural rock/forest clusters skipped):
  arden_outpost_v1 (6 modules — 306 instances):
    1. ard_field_supply_depot_16m             ( 81)
    2. ard_atmo_sensor_spire_34m              ( 72)
    3. ard_crew_habitat_terrace_18m           ( 60)
    4. ard_cliff_starport_apron_28m           ( 42)
    5. ard_cantilever_biolab_interior_24m     ( 33)
    6. ard_cantilever_research_pavilion_32m   ( 18)
  cargo_hub_v1 (6 modules — 999 instances):
    7. cg1_automated_container_vault_44m      (606)
    8. cg1_intermodal_magrail_viaduct_48m     (140)
    9. cg1_cantilever_port_crane_48m          ( 96)
   10. cg1_freight_dispatch_tower_38m         ( 78)
   11. cg1_iso_freight_pod_cluster_16m        ( 61)
   12. cg1_customs_inspection_arch_28m        ( 18)
  refinery_v3 (6 modules — 957 instances):
   13. rf3_smelter_bastion_96m                (504)
   14. rf3_cryo_tank_monolith_32m             (180)
   15. rf3_ore_conveyor_viaduct_48m           (113)
   16. rf3_cargo_pad_apron_36m                ( 84)
   17. rf3_straddle_gantry_crane_42m          ( 58)
   18. rf3_frontier_drill_outpost_core_28m    ( 18)
  starport_town_v2 (6 modules — 1,345 instances):
   19. st2_arcade_townhouse_wide_20m          (630)
   20. st2_street_skybridge_arcade_16m        (186)
   21. st2_arcade_townhouse_narrow_12m        (180)
   22. st2_cargo_customs_warehouse_28m        (157)
   23. st2_trade_guildhall_32m                (109)
   24. st2_perimeter_gatehouse_24m            ( 83)

Usage (ALWAYS on AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave5a_outpost_kits.py \\
    --sync-out SourceAssets/generated/loc_kit/arden_outpost_v1 \\
    --sync-out SourceAssets/generated/loc_kit/cargo_hub_v1 \\
    --sync-out SourceAssets/generated/loc_kit/refinery_v3 \\
    --sync-out SourceAssets/generated/loc_kit/starport_town_v2

Optional Blender script flags (passed after `--`):
  --parts ard_field_supply_depot_16m ...       Export a subset of Wave 5A modules
  --qa-json /path/to/wave5a_qa_report.json     Write full tier3_qa_gate + footprint drift report
  --contact-sheet /path/to/wave5a_sheet.jpg    Render 4-view studio contact sheet (<450 KB)
  --max-drift-pct 3.0                          Maximum allowed footprint size drift % (default: 3.0)
  --no-strict-glass                            Disable strict raw *_glass rejection (default: strict)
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

# Canonical Wave 5A Outpost/Industrial Architectural Manifest: (kit_dir, part_id, theme_name, world_instances)
WAVE5A_OUTPOST_MANIFEST: tuple[tuple[str, str, str, int], ...] = (
    # arden_outpost_v1 (6 hero architectural modules — 306 instances; forest/rock cluster skipped)
    ("arden_outpost_v1", "ard_field_supply_depot_16m", "morning", 81),
    ("arden_outpost_v1", "ard_atmo_sensor_spire_34m", "morning", 72),
    ("arden_outpost_v1", "ard_crew_habitat_terrace_18m", "morning", 60),
    ("arden_outpost_v1", "ard_cliff_starport_apron_28m", "morning", 42),
    ("arden_outpost_v1", "ard_cantilever_biolab_interior_24m", "morning", 33),
    ("arden_outpost_v1", "ard_cantilever_research_pavilion_32m", "morning", 18),
    # cargo_hub_v1 (6 hero architectural modules — 999 instances)
    ("cargo_hub_v1", "cg1_automated_container_vault_44m", "harbor_port", 606),
    ("cargo_hub_v1", "cg1_intermodal_magrail_viaduct_48m", "harbor_port", 140),
    ("cargo_hub_v1", "cg1_cantilever_port_crane_48m", "harbor_port", 96),
    ("cargo_hub_v1", "cg1_freight_dispatch_tower_38m", "harbor_port", 78),
    ("cargo_hub_v1", "cg1_iso_freight_pod_cluster_16m", "harbor_port", 61),
    ("cargo_hub_v1", "cg1_customs_inspection_arch_28m", "harbor_port", 18),
    # refinery_v3 (6 hero architectural modules — 957 instances)
    ("refinery_v3", "rf3_smelter_bastion_96m", "megarefinery", 504),
    ("refinery_v3", "rf3_cryo_tank_monolith_32m", "megarefinery", 180),
    ("refinery_v3", "rf3_ore_conveyor_viaduct_48m", "megarefinery", 113),
    ("refinery_v3", "rf3_cargo_pad_apron_36m", "megarefinery", 84),
    ("refinery_v3", "rf3_straddle_gantry_crane_42m", "megarefinery", 58),
    ("refinery_v3", "rf3_frontier_drill_outpost_core_28m", "megarefinery", 18),
    # starport_town_v2 (6 hero architectural modules — 1,345 instances)
    ("starport_town_v2", "st2_arcade_townhouse_wide_20m", "frontier_civic", 630),
    ("starport_town_v2", "st2_street_skybridge_arcade_16m", "frontier_civic", 186),
    ("starport_town_v2", "st2_arcade_townhouse_narrow_12m", "frontier_civic", 180),
    ("starport_town_v2", "st2_cargo_customs_warehouse_28m", "frontier_civic", 157),
    ("starport_town_v2", "st2_trade_guildhall_32m", "frontier_civic", 109),
    ("starport_town_v2", "st2_perimeter_gatehouse_24m", "frontier_civic", 83),
)

WAVE5A_PART_IDS: tuple[str, ...] = tuple(row[1] for row in WAVE5A_OUTPOST_MANIFEST)

WAVE5A_KIT_DIRS: tuple[str, ...] = (
    "arden_outpost_v1",
    "cargo_hub_v1",
    "refinery_v3",
    "starport_town_v2",
)


def _parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="Export & QA-validate Wave 5A Tier-3 Outpost/Industrial Architectural Kits.")
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of part IDs to export.")
    parser.add_argument("--qa-json", default=None, help="Optional output path for tier3_qa_gate JSON report.")
    parser.add_argument("--contact-sheet", default=None, help="Optional output JPEG path for 4-view studio contact sheet.")
    parser.add_argument("--max-drift-pct", type=float, default=3.0, help="Max allowed AABB size drift % vs baseline manifest.")
    parser.add_argument("--no-strict-glass", action="store_true", help="Disable strict raw *_glass rejection.")
    return parser.parse_args(argv)


def _kit_builders() -> dict[str, tuple[Any, Any]]:
    import arden_outpost_v1_kit as ard
    import cargo_hub_v1_kit as cg1
    import refinery_v3_kit as rf3
    import starport_town_v2_kit as st2

    return {
        "arden_outpost_v1": (ard.build_arden_palette, ard.build_arden_kit_cache),
        "cargo_hub_v1": (cg1.build_cargo_hub_v1_materials, cg1.build_cargo_hub_v1_kit_cache),
        "refinery_v3": (rf3.build_refinery_v3_materials, rf3.build_refinery_v3_kit_cache),
        "starport_town_v2": (st2.build_starport_town_v2_materials, st2.build_starport_town_v2_kit_cache),
    }


def load_baseline_footprints(project_root: Path = PROJECT) -> dict[str, dict[str, Any]]:
    """Loads baseline size_m & bounds_min from existing canonical kit manifests for <=3% drift gating."""
    baselines: dict[str, dict[str, Any]] = {}
    for kit_dir in WAVE5A_KIT_DIRS:
        mpath = project_root / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{kit_dir}_manifest.json"
        if not mpath.exists():
            continue
        data = json.loads(mpath.read_text(encoding="utf-8"))
        for mod in data.get("modules", []):
            mid = mod.get("id")
            if mid and "size_m" in mod:
                baselines[mid] = {
                    "kit": kit_dir,
                    "size_m": [float(v) for v in mod["size_m"]],
                    "bounds_min": [float(v) for v in mod.get("bounds_min", [0.0, 0.0, 0.0])],
                    "bounds_max": [float(v) for v in mod.get("bounds_max", [0.0, 0.0, 0.0])],
                    "baseline_tris": int(mod.get("tris", 0)),
                }
    return baselines


def check_footprint_drift(
    part_id: str,
    actual_size: list[float],
    baselines: dict[str, dict[str, Any]],
    max_drift_pct: float = 3.0,
) -> dict[str, Any]:
    """Checks X/Y/Z AABB footprint preservation (<= max_drift_pct) against baseline manifest."""
    base = baselines.get(part_id)
    if base is None:
        return {"checked": False, "passed": True, "max_drift_pct": 0.0, "axis_drift_pct": {}}
    axis_drift: dict[str, float] = {}
    for idx, axis in enumerate(("x", "y", "z")):
        exp = max(1e-4, float(base["size_m"][idx]))
        act = float(actual_size[idx])
        axis_drift[axis] = round(abs(act - exp) / exp * 100.0, 3)
    worst = max(axis_drift.values())
    return {
        "checked": True,
        "passed": worst <= max_drift_pct,
        "max_drift_pct": worst,
        "axis_drift_pct": axis_drift,
        "baseline_size_m": base["size_m"],
        "actual_size_m": actual_size,
    }


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(sys.argv if argv is None else argv)

    import bpy
    import micro_kit as mk

    kit_map = _kit_builders()
    baselines = load_baseline_footprints(PROJECT)
    wanted = set(args.parts) if args.parts else set(WAVE5A_PART_IDS)
    targets = [row for row in WAVE5A_OUTPOST_MANIFEST if row[1] in wanted]
    if not targets:
        raise ValueError(f"No matching Wave 5A parts for --parts={args.parts}")

    by_kit: dict[str, list[tuple[str, str, int]]] = {}
    for kit_dir, part_id, theme_name, inst_cnt in targets:
        by_kit.setdefault(kit_dir, []).append((part_id, theme_name, inst_cnt))

    exported_records: list[dict[str, Any]] = []
    exported_glbs: list[Path] = []
    drift_failures: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="wave5a_tier3_arch_") as tmp_root:
        for kit_dir, kit_rows in by_kit.items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            mat_fn, cache_fn = kit_map[kit_dir]
            theme_name = kit_rows[0][1]
            part_ids = [r[0] for r in kit_rows]
            inst_lookup = {r[0]: r[2] for r in kit_rows}

            stage_dir = os.path.join(tmp_root, kit_dir)
            theme_mats = mat_fn(theme_name)
            cache, _ = cache_fn(theme_mats, part_ids=part_ids, export_dir=stage_dir, verbose=True)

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
                size_m = [round(bmax[i] - bmin[i], 4) for i in range(3)]
                drift = check_footprint_drift(pid, size_m, baselines, max_drift_pct=args.max_drift_pct)
                if not drift["passed"]:
                    drift_failures.append({"part_id": pid, **drift})
                rec = {
                    "kit": kit_dir,
                    "part_id": pid,
                    "world_instances": inst_lookup[pid],
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "bytes": dst_glb.stat().st_size,
                    "tris": tris,
                    "size_m": size_m,
                    "z_min": round(bmin[2], 4),
                    "footprint_drift": drift,
                }
                exported_records.append(rec)
                print(
                    f"[Wave5AExport] {pid:40s} | {tris:7,d} tris | "
                    f"size={size_m} | drift={drift['max_drift_pct']:.2f}% | {rec['bytes']:,d} bytes",
                    flush=True,
                )

    # Architectural outpost/industrial shells intentionally have terrain-embedding foundation skirts (z_min < 0)
    # while walkable floors remain at Z=0.0, so pass mount_mode="floating" to tier3_qa_gate and validate exact
    # <=3% footprint preservation via check_footprint_drift() above.
    qa_summary = qa.validate_glbs(
        exported_glbs,
        tier="auto",
        mount_mode="floating",
        bbox_tol=0.03,
        min_materials=3,
        strict_glass=not args.no_strict_glass,
    )

    overall_ok = bool(qa_summary["ok"]) and len(drift_failures) == 0

    if args.qa_json:
        qa_path = Path(args.qa_json)
        qa_path.parent.mkdir(parents=True, exist_ok=True)
        qa_path.write_text(
            json.dumps(
                {
                    "ok": overall_ok,
                    "exported": exported_records,
                    "qa": qa_summary,
                    "drift_failures": drift_failures,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    if args.contact_sheet:
        qa.render_contact_sheet(
            exported_glbs[:4],
            args.contact_sheet,
            samples=32,
            qa_kwargs={"mount_mode": "floating", "strict_glass": not args.no_strict_glass},
        )

    payload = {
        "ok": overall_ok,
        "total_exported": len(exported_records),
        "total_world_instances_covered": sum(r["world_instances"] for r in exported_records),
        "qa_passed": qa_summary["passed"],
        "qa_failed": qa_summary["failed"],
        "drift_failures": drift_failures,
        "exported": exported_records,
        "qa_results": qa_summary["results"],
    }
    print(json.dumps(payload, indent=2), flush=True)
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
