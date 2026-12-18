#!/usr/bin/env python3
"""Exports all 92 Wave 6G AAA Tier-3 Nanite MicroKit Core, Living Civic & Frontier GLBs
on AWS GPU Blender 5.2.1 — completing ALL THREE top-placed MicroKit packs (`micro_kit`,
`micro_kit_living_civic`, `micro_kit_frontier` — 10,351+ active in-game placements!) to
**100% AAA Tier-3 Nanite quality** (107/107 non-foliage parts at Tier-3)!

`Tools/blender/export_wave6g_microkits_core_civic_frontier.py`

Exports into a temporary staging folder and copies ONLY the upgraded `.glb` files into their
canonical `SourceAssets/generated/loc_kit/<kit>/` locations so existing full-kit
`*_manifest.json` files and the 15 Wave 1B-2 flagship props are never clobbered or regressed.

Wave 6G Upgraded Parts (92 total -> 107/107 non-foliage parts at 100% Tier-3):
  - micro_kit (47 Wave 6G + 3 Wave 1B-2 = 50/50 — 100% Tier-3)
  - micro_kit_living_civic (22 Wave 6G + 7 Wave 1B-2 = 29/29 non-foliage; 1 skipped natural foliage:
    `mkl_potted_palm_planter`)
  - micro_kit_frontier (23 Wave 6G + 5 Wave 1B-2 = 28/28 non-foliage; 2 skipped natural foliage:
    `mkf_sculpted_planter_tree`, `mkf_aeroponic_foliage_cluster`)

Usage (ALWAYS on AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave6g_microkits_core_civic_frontier.py \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_living_civic \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_frontier

Optional Blender script flags (passed after `--`):
  --dry-run                                    Print planned exports & baseline footprints without bpy
  --kit micro_kit micro_kit_frontier ...       Filter by one or more Wave 6G kit names
  --parts mk_ibeam_column_4m ...               Export a subset of Wave 6G part IDs
  --qa-json /path/to/wave6g_qa_report.json     Write full tier3_qa_gate + footprint drift report
  --contact-sheet /path/to/wave6g_sheet.jpg    Render 4-view Cycles OptiX contact sheet (<450 KB)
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

WAVE6G_KIT_DIRS: tuple[str, ...] = (
    "micro_kit",
    "micro_kit_living_civic",
    "micro_kit_frontier",
)

# 15 Flagship interior/civic props already upgraded in Wave 1B-2 (untouched by Wave 6G)
WAVE1B2_EXISTING_PART_IDS: tuple[str, ...] = (
    "mk_int_ergo_chair",
    "mk_int_wall_cabinet",
    "mk_int_tactical_console",
    "mkl_fire_suppression_cabinet",
    "mkl_recycling_compactor_bin",
    "mkl_personal_workstation_desk",
    "mkl_vending_dispenser_unit",
    "mkl_holo_directory_kiosk",
    "mkl_lounge_sofa_curved",
    "mkl_atrium_planter_bench_4m",
    "mkf_padded_booth_table_4m",
    "mkf_tool_workbench_4m",
    "mkf_street_kiosk_counter_4m",
    "mkf_holo_bounty_jukebox",
    "mkf_crew_bunk_pod_4m",
)

# 3 Pure natural botanical foliage/tree planters intentionally skipped (Megascans will replace)
WAVE6G_SKIPPED_FOLIAGE_IDS: tuple[str, ...] = (
    "mkl_potted_palm_planter",
    "mkf_sculpted_planter_tree",
    "mkf_aeroponic_foliage_cluster",
)

# Smart-Object registered Wave 6G parts (strict <= 3% bbox & z_min=0.0 ergonomic parity!)
WAVE6G_SMART_OBJECT_IDS: tuple[str, ...] = (
    "mkl_medbay_scanner_bed",
    "mkf_civic_planter_bench_4m",
)

# Canonical Wave 6G Manifest: (kit_dir, part_id, pivot_type)
WAVE6G_MANIFEST: tuple[tuple[str, str, str], ...] = (
    # micro_kit (47 Wave 6G parts -> 50/50 total 100% Tier-3)
    ("micro_kit", "mk_ibeam_column_4m", "base_center"),
    ("micro_kit", "mk_warren_truss_4m", "center"),
    ("micro_kit", "mk_diag_blast_brace_4m", "base_clevis"),
    ("micro_kit", "mk_gusset_node_cluster", "center"),
    ("micro_kit", "mk_column_collar_band", "center"),
    ("micro_kit", "mk_arch_rib_knee_4m", "base_left"),
    ("micro_kit", "mk_deck_curb_edge_4m", "base_center"),
    ("micro_kit", "mk_catwalk_grate_4m", "deck_top"),
    ("micro_kit", "mk_stair_flight_4m", "base_front"),
    ("micro_kit", "mk_safety_rail_4m", "base_center"),
    ("micro_kit", "mk_armor_panel_4m", "base_center"),
    ("micro_kit", "mk_hvac_louver_bay_4m", "base_center"),
    ("micro_kit", "mk_blast_shutter_4m", "base_center"),
    ("micro_kit", "mk_aero_shroud_fin_4m", "base_root"),
    ("micro_kit", "mk_ballistic_window_4m", "base_center"),
    ("micro_kit", "mk_maint_balcony_4m", "deck_wall"),
    ("micro_kit", "mk_ribbed_bulkhead_4m", "base_center"),
    ("micro_kit", "mk_thermal_tile_array", "center"),
    ("micro_kit", "mk_parapet_cap_4m", "base_center"),
    ("micro_kit", "mk_corner_bumper_4m", "base_center"),
    ("micro_kit", "mk_pipe_bundle_4m", "center"),
    ("micro_kit", "mk_pipe_elbow_manifold", "center"),
    ("micro_kit", "mk_hydraulic_actuator", "center"),
    ("micro_kit", "mk_switchgear_box", "base_center"),
    ("micro_kit", "mk_radiator_fin_bank", "base_center"),
    ("micro_kit", "mk_turbine_exhaust_unit", "center"),
    ("micro_kit", "mk_cryo_sphere_cluster", "base_center"),
    ("micro_kit", "mk_gantry_trolley_hoist", "rail_top"),
    ("micro_kit", "mk_maglock_deck_pit", "deck_flush"),
    ("micro_kit", "mk_conduit_riser_4m", "base_center"),
    ("micro_kit", "mk_floodlight_bank", "base_center"),
    ("micro_kit", "mk_light_cove_4m", "center"),
    ("micro_kit", "mk_laser_beacon_arm", "wall_mount"),
    ("micro_kit", "mk_phased_radar_panel", "base_center"),
    ("micro_kit", "mk_comms_dish_assembly", "base_center"),
    ("micro_kit", "mk_sensor_mast_tall", "base_center"),
    ("micro_kit", "mk_holo_sign_housing", "center"),
    ("micro_kit", "mk_deck_strobe_bollard", "base_center"),
    ("micro_kit", "mk_taxiway_guide_strip", "base_center"),
    ("micro_kit", "mk_pendant_cage_lamp", "ceiling_top"),
    ("micro_kit", "mk_int_seam_rib_pillar", "base_center"),
    ("micro_kit", "mk_int_access_hatch", "base_center"),
    ("micro_kit", "mk_int_ceiling_cassette", "ceiling_bot"),
    ("micro_kit", "mk_int_grate_trench_4m", "deck_top"),
    ("micro_kit", "mk_int_bulkhead_frame", "base_center"),
    ("micro_kit", "mk_int_pipe_chase_bay", "base_center"),
    ("micro_kit", "mk_int_holo_pedestal", "base_center"),
    # micro_kit_living_civic (22 Wave 6G parts -> 29/29 non-foliage 100% Tier-3)
    ("micro_kit_living_civic", "mkl_medbay_scanner_bed", "base_center"),
    ("micro_kit_living_civic", "mkl_cryo_stasis_pod", "base_center"),
    ("micro_kit_living_civic", "mkl_med_cabinet_wall_4m", "base_center"),
    ("micro_kit_living_civic", "mkl_surgical_instrument_trolley", "base_center"),
    ("micro_kit_living_civic", "mkl_decon_airlock_arch", "base_center"),
    ("micro_kit_living_civic", "mkl_bio_specimen_cylinder", "base_center"),
    ("micro_kit_living_civic", "mkl_sleep_bunk_pod_4m", "base_center"),
    ("micro_kit_living_civic", "mkl_hab_galley_kitchenette_4m", "base_center"),
    ("micro_kit_living_civic", "mkl_crew_locker_bank_4m", "base_center"),
    ("micro_kit_living_civic", "mkl_holo_coffee_table", "base_center"),
    ("micro_kit_living_civic", "mkl_hydro_wall_planter_4m", "base_center"),
    ("micro_kit_living_civic", "mkl_security_scanner_arch", "base_center"),
    ("micro_kit_living_civic", "mkl_curved_reception_counter_4m", "base_center"),
    ("micro_kit_living_civic", "mkl_glass_elevator_car_4m", "base_center"),
    ("micro_kit_living_civic", "mkl_ring_chandelier_4m", "ceiling_top"),
    ("micro_kit_living_civic", "mkl_hologram_ad_pylon_6m", "base_center"),
    ("micro_kit_living_civic", "mkl_transformer_substation_4m", "base_center"),
    ("micro_kit_living_civic", "mkl_rooftop_hvac_chiller_4m", "base_center"),
    ("micro_kit_living_civic", "mkl_folding_blast_shutter_4m", "base_center"),
    ("micro_kit_living_civic", "mkl_parking_stanchion_bollard", "base_center"),
    ("micro_kit_living_civic", "mkl_street_drain_curb_4m", "base_center"),
    ("micro_kit_living_civic", "mkl_crosswalk_beacon_post", "base_center"),
    # micro_kit_frontier (23 Wave 6G parts -> 28/28 non-foliage 100% Tier-3)
    ("micro_kit_frontier", "mkf_adobe_arch_rib_4m", "base_center"),
    ("micro_kit_frontier", "mkf_salvage_nacelle_shell_4m", "base_center"),
    ("micro_kit_frontier", "mkf_catenary_awning_4m", "base_center"),
    ("micro_kit_frontier", "mkf_corrugated_patch_4m", "base_center"),
    ("micro_kit_frontier", "mkf_shutter_window_4m", "base_center"),
    ("micro_kit_frontier", "mkf_stone_step_riser_4m", "base_center"),
    ("micro_kit_frontier", "mkf_skywalk_timber_steel_4m", "base_center"),
    ("micro_kit_frontier", "mkf_atmo_condenser_fin_unit", "base_center"),
    ("micro_kit_frontier", "mkf_solar_wing_panel_4m", "base_center"),
    ("micro_kit_frontier", "mkf_biodome_hex_rib_4m", "base_center"),
    ("micro_kit_frontier", "mkf_ceramic_aero_fin_4m", "base_center"),
    ("micro_kit_frontier", "mkf_curved_glass_bay_4m", "base_center"),
    ("micro_kit_frontier", "mkf_neon_blade_sign_unit", "wall_mount"),
    ("micro_kit_frontier", "mkf_civic_planter_bench_4m", "base_center"),
    ("micro_kit_frontier", "mkf_transit_totem_holo", "base_center"),
    ("micro_kit_frontier", "mkf_street_lamp_arch_4m", "base_center"),
    ("micro_kit_frontier", "mkf_storm_drain_curb_4m", "base_center"),
    ("micro_kit_frontier", "mkf_glass_balustrade_4m", "base_center"),
    ("micro_kit_frontier", "mkf_awning_membrane_civic_4m", "base_center"),
    ("micro_kit_frontier", "mkf_cantina_bar_module_4m", "base_center"),
    ("micro_kit_frontier", "mkf_strapped_cargo_cluster", "base_center"),
    ("micro_kit_frontier", "mkf_cable_reel_and_hoses", "base_center"),
    ("micro_kit_frontier", "mkf_water_cistern_pod", "base_center"),
)

WAVE6G_PART_IDS: tuple[str, ...] = tuple(row[1] for row in WAVE6G_MANIFEST)

# Representative 4-hero contact sheet picks spanning all 3 packs + Smart Objects
CONTACT_SHEET_PREFERRED_HEROES: tuple[str, ...] = (
    "mk_int_holo_pedestal",
    "mkl_medbay_scanner_bed",
    "mkf_civic_planter_bench_4m",
    "mkf_cantina_bar_module_4m",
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
        description=(
            "Export & QA-validate Wave 6G Tier-3 MicroKit Core, Living Civic & Frontier Packs (92 parts)."
        )
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate manifest & baseline footprints and print planned exports without invoking bpy.",
    )
    parser.add_argument(
        "--kit",
        nargs="*",
        choices=WAVE6G_KIT_DIRS,
        default=None,
        help="Optional kit filter: one or more of micro_kit, micro_kit_living_civic, micro_kit_frontier.",
    )
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of Wave 6G part IDs to export.")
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
        help="Max allowed AABB size drift %% vs canonical baseline manifest & Smart-Object registry (default: 3.0).",
    )
    parser.add_argument("--no-strict-glass", action="store_true", help="Disable strict raw *_glass rejection.")
    return parser.parse_args(raw)


def load_baseline_footprints(project_root: Path = PROJECT) -> dict[str, dict[str, Any]]:
    """Loads baseline size_m & bounds_min/max from canonical MicroKit manifests, live on-disk GLBs & Smart-Object registry."""
    baselines: dict[str, dict[str, Any]] = {}
    for kit_dir in WAVE6G_KIT_DIRS:
        mpath = project_root / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{kit_dir}_manifest.json"
        if not mpath.exists():
            continue
        data = json.loads(mpath.read_text(encoding="utf-8"))
        entries = data.get("parts") or data.get("modules") or []
        for mod in entries:
            mid = mod.get("id")
            if mid and "size_m" in mod:
                baselines[mid] = {
                    "kit": kit_dir,
                    "size_m": [float(v) for v in mod["size_m"]],
                    "bounds_min": [float(v) for v in mod.get("bounds_min", [0.0, 0.0, 0.0])],
                    "bounds_max": [float(v) for v in mod.get("bounds_max", [0.0, 0.0, 0.0])],
                    "baseline_tris": int(mod.get("triangles", mod.get("tris", 0))),
                }
    # Authoritative live on-disk GLB bounds supersede legacy manifest entries (e.g. parts previously upgraded in Wave 1A)
    for kit_dir, part_id, _pivot in WAVE6G_MANIFEST:
        glb_path = project_root / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{part_id}.glb"
        if glb_path.exists():
            res = qa.validate_glb(glb_path, mount_mode="floating", strict_glass=False)
            if res.size_zup and all(v > 0.0 for v in res.size_zup):
                entry = baselines.setdefault(part_id, {"kit": kit_dir, "bounds_min": [0.0, 0.0, 0.0], "bounds_max": [0.0, 0.0, 0.0]})
                entry["size_m"] = [round(float(v), 4) for v in res.size_zup]
                entry["bounds_min"][2] = round(float(res.z_min), 4)
                entry["baseline_tris"] = int(res.triangles)
    reg_path = project_root / "Content" / "Animation" / "SmartObjects" / "prop_interaction_registry.json"
    if reg_path.exists():
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        props_raw = reg.get("props") or []
        entries = props_raw.values() if isinstance(props_raw, dict) else props_raw
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            prop_id = entry.get("part_id")
            bm = entry.get("mesh_bounds_local_m") or entry.get("bounds_m") or {}
            if prop_id in baselines and isinstance(bm, dict):
                if "size" in bm:
                    baselines[prop_id]["smart_object_size_m"] = [float(v) for v in bm["size"]]
                if "min" in bm:
                    baselines[prop_id]["smart_object_min"] = [float(v) for v in bm["min"]]
                if "max" in bm:
                    baselines[prop_id]["smart_object_max"] = [float(v) for v in bm["max"]]
    return baselines


def check_footprint_drift(
    part_id: str,
    actual_size: list[float],
    baselines: dict[str, dict[str, Any]],
    max_drift_pct: float = 3.0,
) -> dict[str, Any]:
    """Checks X/Y/Z AABB footprint preservation (<= max_drift_pct) against baseline manifest & Smart-Object bounds."""
    base = baselines.get(part_id)
    if base is None:
        return {"checked": False, "passed": True, "max_drift_pct": 0.0, "axis_drift_pct": {}}

    ref_size = base.get("smart_object_size_m") or base["size_m"]
    axis_drift: dict[str, float] = {}
    for idx, axis in enumerate(("x", "y", "z")):
        exp = max(1e-4, float(ref_size[idx]))
        act = float(actual_size[idx])
        axis_drift[axis] = round(abs(act - exp) / exp * 100.0, 3)
    worst = max(axis_drift.values())
    return {
        "checked": True,
        "passed": worst <= max_drift_pct,
        "max_drift_pct": worst,
        "axis_drift_pct": axis_drift,
        "baseline_size_m": ref_size,
        "actual_size_m": actual_size,
        "is_smart_object": "smart_object_size_m" in base,
    }


def _export_kit_batch(
    kit_dir: str,
    part_ids: list[str],
    stage_dir: str,
) -> dict[str, Any]:
    """Builds and exports a single Wave 6G MicroKit batch into `stage_dir`, returning `{part_id: bpy.types.Mesh}`."""
    if kit_dir == "micro_kit":
        import micro_kit as mk

        return mk.build_micro_kit_cache(part_ids=part_ids, export_dir=stage_dir, verbose=True)
    if kit_dir == "micro_kit_living_civic":
        import micro_kit_living_civic as mkl

        return mkl.build_living_civic_cache(part_ids=part_ids, export_dir=stage_dir, verbose=True)
    if kit_dir == "micro_kit_frontier":
        import micro_kit_frontier as mkf

        return mkf.build_micro_kit_frontier_cache(part_ids=part_ids, export_dir=stage_dir, verbose=True)
    raise ValueError(f"Unknown Wave 6G kit_dir: {kit_dir}")


def _pick_contact_sheet_glbs(
    exported_records: list[dict[str, Any]],
    exported_glbs: list[Path],
) -> list[Path]:
    """Selects up to 4 representative hero GLBs spanning all 3 Wave 6G MicroKit packs."""
    by_id = {rec["part_id"]: glb_p for rec, glb_p in zip(exported_records, exported_glbs)}
    picks: list[Path] = []
    for hero_id in CONTACT_SHEET_PREFERRED_HEROES:
        if hero_id in by_id and by_id[hero_id] not in picks:
            picks.append(by_id[hero_id])
    if len(picks) < 4:
        seen_kits: set[str] = {
            rec["kit"] for rec, glb_p in zip(exported_records, exported_glbs) if glb_p in picks
        }
        for rec, glb_p in zip(exported_records, exported_glbs):
            if rec["kit"] not in seen_kits and glb_p not in picks:
                picks.append(glb_p)
                seen_kits.add(rec["kit"])
            if len(picks) == 4:
                break
    if len(picks) < 4:
        for glb_p in exported_glbs:
            if glb_p not in picks:
                picks.append(glb_p)
            if len(picks) == 4:
                break
    return picks[:4]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    baselines = load_baseline_footprints(PROJECT)

    wanted_kits = set(args.kit) if args.kit else set(WAVE6G_KIT_DIRS)
    wanted_parts = set(args.parts) if args.parts else set(WAVE6G_PART_IDS)
    targets = [
        row for row in WAVE6G_MANIFEST
        if row[0] in wanted_kits and row[1] in wanted_parts
    ]
    if not targets:
        raise ValueError(f"No matching Wave 6G parts for --kit={args.kit} --parts={args.parts}")

    by_kit: dict[str, list[tuple[str, str]]] = {}
    for kit_dir, part_id, pivot in targets:
        by_kit.setdefault(kit_dir, []).append((part_id, pivot))

    if args.dry_run:
        planned = []
        for kit_dir, part_id, pivot in targets:
            base = baselines.get(part_id)
            planned.append({
                "kit": kit_dir,
                "part_id": part_id,
                "pivot": pivot,
                "is_smart_object": part_id in WAVE6G_SMART_OBJECT_IDS,
                "dst_glb": f"SourceAssets/generated/loc_kit/{kit_dir}/{part_id}.glb",
                "baseline_size_m": (base.get("smart_object_size_m") or base["size_m"]) if base else None,
                "baseline_tris": base["baseline_tris"] if base else None,
            })
        payload = {
            "ok": True,
            "dry_run": True,
            "total_planned": len(planned),
            "kits": {k: len(v) for k, v in by_kit.items()},
            "wave1b2_untouched": len(WAVE1B2_EXISTING_PART_IDS),
            "skipped_natural_foliage": list(WAVE6G_SKIPPED_FOLIAGE_IDS),
            "max_drift_pct": args.max_drift_pct,
            "strict_glass": not args.no_strict_glass,
            "contact_sheet": args.contact_sheet,
            "planned": planned,
        }
        print(json.dumps(payload, indent=2), flush=True)
        return 0

    import bpy
    import micro_kit as mk

    exported_records: list[dict[str, Any]] = []
    exported_glbs: list[Path] = []
    drift_failures: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="wave6g_tier3_microkits_") as tmp_root:
        for kit_dir, kit_rows in by_kit.items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            part_ids = [r[0] for r in kit_rows]
            pivot_lookup = {r[0]: r[1] for r in kit_rows}

            stage_dir = os.path.join(tmp_root, kit_dir)
            cache = _export_kit_batch(kit_dir, part_ids, stage_dir)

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
                    "pivot": pivot_lookup[pid],
                    "is_smart_object": pid in WAVE6G_SMART_OBJECT_IDS,
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "bytes": dst_glb.stat().st_size,
                    "tris": tris,
                    "size_m": size_m,
                    "z_min": round(bmin[2], 4),
                    "footprint_drift": drift,
                }
                exported_records.append(rec)
                print(
                    f"[Wave6GExport] {pid:36s} | {tris:7,d} tris | "
                    f"size={size_m} | drift={drift['max_drift_pct']:.2f}% | {rec['bytes']:,d} bytes",
                    flush=True,
                )

    qa_summary = qa.validate_glbs(
        exported_glbs,
        tier="auto",
        mount_mode="floating",
        bbox_tol=args.max_drift_pct / 100.0,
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
        sheet_picks = _pick_contact_sheet_glbs(exported_records, exported_glbs)
        qa.render_contact_sheet(
            sheet_picks,
            args.contact_sheet,
            samples=32,
            qa_kwargs={"mount_mode": "floating", "strict_glass": not args.no_strict_glass},
        )
        sheet_bytes = Path(args.contact_sheet).stat().st_size
        print(f"[Wave6GExport] Contact sheet -> {args.contact_sheet} ({sheet_bytes:,d} bytes)", flush=True)

    print(
        json.dumps(
            {
                "ok": overall_ok,
                "exported_count": len(exported_records),
                "qa_passed": qa_summary["passed"],
                "qa_failed": qa_summary["failed"],
                "drift_failures": len(drift_failures),
            },
            indent=2,
        ),
        flush=True,
    )
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
