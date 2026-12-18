#!/usr/bin/env python3
"""Exports the remaining 18 Wave 6B Tier-3 upgraded Outpost, Refinery, Cargo Hub & Starport Town
Architectural Kit GLBs on AWS GPU Blender 5.2.1 — completing ALL FOUR Wave 5A architectural kits
to **100% AAA Tier-3 Nanite quality** (42/42 modules across `refinery_v3`, `cargo_hub_v1`,
`arden_outpost_v1`, and `starport_town_v2`)!

`Tools/blender/export_wave6b_complete_outpost_kits.py`

Exports into a temporary staging folder and copies ONLY the 18 upgraded `.glb` files (plus any
emitted paired `*_c.glb` collision hulls) into their canonical `SourceAssets/generated/loc_kit/<kit>/`
locations so existing full-kit `*_manifest.json` files and existing `*_c.glb` colliders are never
clobbered.

Upgraded Remaining Modules (18 total -> 42/42 100% Tier-3 across all 4 kits):
  refinery_v3 (remaining 6/12 -> 12/12 100%):
    1. rf3_cracker_monolith_150m
    2. rf3_plasma_bore_headframe_56m
    3. rf3_container_stack_block_16m
    4. rf3_ore_hopper_silo_24m
    5. rf3_smelter_hall_interior_40m          (walkable interior + 18m freighter bay preserved)
    6. rf3_refinery_control_bridge_20m        (walkable interior + zero-glass panoramic frame)
  cargo_hub_v1 (remaining 4/10 -> 10/10 100%):
    7. cg1_unified_heavy_cargo_deck_76m
    8. cg1_bulk_cryo_transfer_bay_28m
    9. cg1_sorting_warehouse_interior_44m     (walkable interior + 16m freighter bay preserved)
   10. cg1_dispatch_control_interior_20m      (walkable interior + zero-glass panoramic frame)
  arden_outpost_v1 (remaining 4/10 -> 10/10 100%):
   11. ard_botanical_conservatory_dome_18m    (zero-glass open-ribbed geodesic canopy)
   12. ard_river_suspension_walkway_24m       (zero-glass cedar/titanium balustrade)
   13. ard_hydro_generator_weir_20m
   14. ard_forest_conifer_hero_cluster        (frontier ecological survey micro-beacon)
  starport_town_v2 (remaining 4/10 -> 10/10 100%):
   15. st2_unified_twin_starport_apron_64m
   16. st2_control_tower_monolith_36m         (zero-glass armored ATC viewport shell)
   17. st2_civic_plaza_monument_16m           (zero-water-shader condenser catchment grate)
   18. st2_customs_trade_hall_interior_32m    (walkable interior + zero-glass skylights & arcade)

Usage (ALWAYS on AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave6b_complete_outpost_kits.py \\
    --sync-out SourceAssets/generated/loc_kit/refinery_v3 \\
    --sync-out SourceAssets/generated/loc_kit/cargo_hub_v1 \\
    --sync-out SourceAssets/generated/loc_kit/arden_outpost_v1 \\
    --sync-out SourceAssets/generated/loc_kit/starport_town_v2

Optional Blender script flags (passed after `--`):
  --parts rf3_cracker_monolith_150m ...        Export a subset of Wave 6B modules
  --qa-json /path/to/wave6b_qa_report.json     Write full tier3_qa_gate + footprint drift report
  --contact-sheet /path/to/wave6b_sheet.jpg    Render 4-view Cycles OptiX contact sheet (<450 KB)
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

try:
    import bpy as _bpy_probe  # type: ignore[import-not-found]
except ImportError:
    _bpy_probe = None

# Canonical Wave 6B Outpost/Industrial Completion Manifest: (kit_dir, part_id, theme_name, is_interior)
WAVE6B_OUTPOST_MANIFEST: tuple[tuple[str, str, str, bool], ...] = (
    # refinery_v3 (remaining 6/12 -> 12/12 100% Tier-3)
    ("refinery_v3", "rf3_cracker_monolith_150m", "megarefinery", False),
    ("refinery_v3", "rf3_plasma_bore_headframe_56m", "megarefinery", False),
    ("refinery_v3", "rf3_container_stack_block_16m", "megarefinery", False),
    ("refinery_v3", "rf3_ore_hopper_silo_24m", "megarefinery", False),
    ("refinery_v3", "rf3_smelter_hall_interior_40m", "megarefinery", True),
    ("refinery_v3", "rf3_refinery_control_bridge_20m", "megarefinery", True),
    # cargo_hub_v1 (remaining 4/10 -> 10/10 100% Tier-3)
    ("cargo_hub_v1", "cg1_unified_heavy_cargo_deck_76m", "harbor_port", False),
    ("cargo_hub_v1", "cg1_bulk_cryo_transfer_bay_28m", "harbor_port", False),
    ("cargo_hub_v1", "cg1_sorting_warehouse_interior_44m", "harbor_port", True),
    ("cargo_hub_v1", "cg1_dispatch_control_interior_20m", "harbor_port", True),
    # arden_outpost_v1 (remaining 4/10 -> 10/10 100% Tier-3)
    ("arden_outpost_v1", "ard_botanical_conservatory_dome_18m", "morning", False),
    ("arden_outpost_v1", "ard_river_suspension_walkway_24m", "morning", False),
    ("arden_outpost_v1", "ard_hydro_generator_weir_20m", "morning", False),
    ("arden_outpost_v1", "ard_forest_conifer_hero_cluster", "morning", False),
    # starport_town_v2 (remaining 4/10 -> 10/10 100% Tier-3)
    ("starport_town_v2", "st2_unified_twin_starport_apron_64m", "frontier_civic", False),
    ("starport_town_v2", "st2_control_tower_monolith_36m", "frontier_civic", False),
    ("starport_town_v2", "st2_civic_plaza_monument_16m", "frontier_civic", False),
    ("starport_town_v2", "st2_customs_trade_hall_interior_32m", "frontier_civic", True),
)

WAVE6B_PART_IDS: tuple[str, ...] = tuple(row[1] for row in WAVE6B_OUTPOST_MANIFEST)

WAVE6B_KIT_DIRS: tuple[str, ...] = (
    "refinery_v3",
    "cargo_hub_v1",
    "arden_outpost_v1",
    "starport_town_v2",
)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    args_in = sys.argv if argv is None else argv
    bpy = _bpy_probe
    if "--" in args_in:
        raw = args_in[args_in.index("--") + 1 :]
    elif bpy is not None:
        raw = []
    else:
        raw = args_in[1:]
    parser = argparse.ArgumentParser(
        description="Export & QA-validate Wave 6B Tier-3 Outpost/Industrial Completion Kits (18 remaining parts)."
    )
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of Wave 6B part IDs to export.")
    parser.add_argument("--qa-json", default=None, help="Optional output path for tier3_qa_gate JSON report.")
    parser.add_argument(
        "--contact-sheet",
        default=None,
        help="Optional output JPEG path for 4-view Cycles OptiX studio contact sheet (<450 KB).",
    )
    parser.add_argument(
        "--max-drift-pct",
        type=float,
        default=3.0,
        help="Max allowed AABB size drift %% vs canonical baseline manifest (default: 3.0).",
    )
    parser.add_argument("--no-strict-glass", action="store_true", help="Disable strict raw *_glass rejection.")
    return parser.parse_args(raw)


def _kit_builders() -> dict[str, tuple[Any, Any]]:
    import arden_outpost_v1_kit as ard
    import cargo_hub_v1_kit as cg1
    import refinery_v3_kit as rf3
    import starport_town_v2_kit as st2

    return {
        "refinery_v3": (rf3.build_refinery_v3_materials, rf3.build_refinery_v3_kit_cache),
        "cargo_hub_v1": (cg1.build_cargo_hub_v1_materials, cg1.build_cargo_hub_v1_kit_cache),
        "arden_outpost_v1": (ard.build_arden_palette, ard.build_arden_kit_cache),
        "starport_town_v2": (st2.build_starport_town_v2_materials, st2.build_starport_town_v2_kit_cache),
    }


def load_baseline_footprints(project_root: Path = PROJECT) -> dict[str, dict[str, Any]]:
    """Loads baseline size_m & bounds_min/max from canonical kit manifests for <=3% drift gating."""
    baselines: dict[str, dict[str, Any]] = {}
    for kit_dir in WAVE6B_KIT_DIRS:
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
    args = _parse_args(argv)

    import bpy
    import micro_kit as mk

    kit_map = _kit_builders()
    baselines = load_baseline_footprints(PROJECT)
    wanted = set(args.parts) if args.parts else set(WAVE6B_PART_IDS)
    targets = [row for row in WAVE6B_OUTPOST_MANIFEST if row[1] in wanted]
    if not targets:
        raise ValueError(f"No matching Wave 6B parts for --parts={args.parts}")

    by_kit: dict[str, list[tuple[str, str, bool]]] = {}
    for kit_dir, part_id, theme_name, is_int in targets:
        by_kit.setdefault(kit_dir, []).append((part_id, theme_name, is_int))

    exported_records: list[dict[str, Any]] = []
    exported_glbs: list[Path] = []
    copied_colliders: list[str] = []
    drift_failures: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="wave6b_tier3_arch_") as tmp_root:
        for kit_dir, kit_rows in by_kit.items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            mat_fn, cache_fn = kit_map[kit_dir]
            theme_name = kit_rows[0][1]
            part_ids = [r[0] for r in kit_rows]
            int_lookup = {r[0]: r[2] for r in kit_rows}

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

                # Copy paired `<part>_c.glb` collider if generated in stage_dir (never clobbering existing ones!)
                src_col = Path(stage_dir) / f"{pid}_c.glb"
                dst_col = dst_dir / f"{pid}_c.glb"
                col_rel: str | None = None
                if src_col.exists():
                    shutil.copy2(src_col, dst_col)
                    col_rel = str(dst_col.relative_to(PROJECT))
                    copied_colliders.append(col_rel)
                elif dst_col.exists():
                    col_rel = str(dst_col.relative_to(PROJECT))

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
                    "is_interior": int_lookup[pid],
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "collision_glb": col_rel,
                    "bytes": dst_glb.stat().st_size,
                    "tris": tris,
                    "size_m": size_m,
                    "z_min": round(bmin[2], 4),
                    "footprint_drift": drift,
                }
                exported_records.append(rec)
                print(
                    f"[Wave6BExport] {pid:40s} | {tris:7,d} tris | "
                    f"size={size_m} | drift={drift['max_drift_pct']:.2f}% | {rec['bytes']:,d} bytes",
                    flush=True,
                )

    # Architectural outpost/industrial shells intentionally have terrain-embedding foundation skirts (z_min < 0)
    # while walkable floors remain at Z=0.0; validate exact <=3% footprint preservation via check_footprint_drift().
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
                    "copied_colliders": copied_colliders,
                    "qa": qa_summary,
                    "drift_failures": drift_failures,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    if args.contact_sheet:
        # Pick 1 representative hero module from each of the 4 kits when exporting the full batch
        sheet_picks: list[Path] = []
        seen_kits: set[str] = set()
        for rec, glb_p in zip(exported_records, exported_glbs):
            if rec["kit"] not in seen_kits:
                sheet_picks.append(glb_p)
                seen_kits.add(rec["kit"])
        if len(sheet_picks) < 4:
            for glb_p in exported_glbs:
                if glb_p not in sheet_picks:
                    sheet_picks.append(glb_p)
                if len(sheet_picks) == 4:
                    break
        qa.render_contact_sheet(
            sheet_picks[:4],
            args.contact_sheet,
            samples=32,
            qa_kwargs={"mount_mode": "floating", "strict_glass": not args.no_strict_glass},
        )

    payload = {
        "ok": overall_ok,
        "total_exported": len(exported_records),
        "copied_colliders": copied_colliders,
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
