#!/usr/bin/env python3
"""Exports all 88 Wave 6I AAA Tier-3 Nanite Final MicroKit GLBs on AWS GPU Blender 5.2.1 —
completing the FINAL 4 MicroKit packs (`micro_kit_transit_systems`,
`micro_kit_vertical_and_maritime`, `micro_kit_variants`, `micro_kit_variants_w2`) to
**100% AAA Tier-3 Nanite quality**, achieving **100% Tier-3 coverage across ALL 11
MicroKit packs in SpaceGame**!

`Tools/blender/export_wave6i_final_microkits.py`

Exports into a temporary staging folder and copies ONLY the upgraded `.glb` files into their
canonical `SourceAssets/generated/loc_kit/<kit>/` locations so existing full-kit
`*_manifest.json` files and the 24 Wave 4A/4B flagship props are never clobbered or regressed.

Wave 6I Upgraded Parts (88 total -> 112/112 = 100% Tier-3 across these 4 packs):
  - micro_kit_transit_systems (18 Wave 6I + 6 Wave 4A = 24/24 — 100% Tier-3)
  - micro_kit_vertical_and_maritime (18 Wave 6I + 6 Wave 4A = 24/24 — 100% Tier-3)
  - micro_kit_variants (26 Wave 6I + 6 Wave 4B = 32/32 — 100% Tier-3)
  - micro_kit_variants_w2 (26 Wave 6I + 6 Wave 4B = 32/32 — 100% Tier-3)

Usage (ALWAYS on AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave6i_final_microkits.py \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_transit_systems \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_vertical_and_maritime \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_variants \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_variants_w2

Optional Blender script flags (passed after `--`):
  --dry-run                                    Print planned exports & baseline footprints without bpy
  --kit micro_kit_transit_systems ...          Filter by one or more Wave 6I kit names
  --parts mktr_maglev_lead_cab_car_14m ...     Export a subset of Wave 6I part IDs
  --qa-json /path/to/wave6i_qa_report.json     Write full tier3_qa_gate + footprint drift report
  --contact-sheet /path/to/wave6i_sheet.jpg    Render 4-view Cycles OptiX contact sheet (<450 KB)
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

WAVE6I_KIT_DIRS: tuple[str, ...] = (
    "micro_kit_transit_systems",
    "micro_kit_vertical_and_maritime",
    "micro_kit_variants",
    "micro_kit_variants_w2",
)

# 12 Flagship transit & maritime props already upgraded in Wave 4A (untouched by Wave 6I)
WAVE4A_EXISTING_PART_IDS: tuple[str, ...] = (
    # micro_kit_transit_systems (6)
    "mktr_platform_bench_and_shelter_6m",
    "mktr_ticket_holo_kiosk_2m",
    "mktr_station_escalator_bank_8m",
    "mktr_magrail_power_collector_pylon_6m",
    "mktr_panoramic_turbolift_car_4m",
    "mktr_emergency_comm_pillar_2m",
    # micro_kit_vertical_and_maritime (6)
    "mkvm_open_mezzanine_catwalk_6m",
    "mkvm_alley_crate_barrel_alcove_3m",
    "mkvm_enclosed_glass_skybridge_8m",
    "mkvm_narrow_alley_stair_flight_4m",
    "mkvm_dock_shore_power_pedestal_2m",
    "mkvm_armored_service_door_intercom_3m",
)

# 12 Flagship variant props already upgraded in Wave 4B (untouched by Wave 6I)
WAVE4B_EXISTING_PART_IDS: tuple[str, ...] = (
    # micro_kit_variants (6)
    "mk_armor_panel_4m__core_luxury",
    "mk_ballistic_window_4m__core_luxury",
    "mk_int_bulkhead_frame__core_luxury",
    "mk_maint_balcony_4m__core_luxury",
    "mk_floodlight_bank__core_luxury",
    "mk_comms_dish_assembly__core_luxury",
    # micro_kit_variants_w2 (6)
    "mk_corner_bumper_4m__core_luxury",
    "mk_stair_flight_4m__core_luxury",
    "mk_catwalk_grate_4m__core_luxury",
    "mk_hvac_louver_bay_4m__frontier_salvage",
    "mk_int_holo_pedestal__core_luxury",
    "mk_int_ergo_chair__industrial_heavy",
)

# Pure natural foliage/rocks skipped in Wave 6I (0 — all 112 parts across these 4 packs are architectural/mechanical/cultural!)
WAVE6I_SKIPPED_FOLIAGE_IDS: tuple[str, ...] = ()

# Smart-Object registered Wave 6I parts (strict <= 3% bbox parity!)
WAVE6I_SMART_OBJECT_IDS: tuple[str, ...] = (
    "mktr_maglev_passenger_coach_14m",
    "mktr_street_tram_articulated_car_12m",
)

# Canonical Wave 6I Manifest: (kit_dir, part_id, pivot_type)
WAVE6I_MANIFEST: tuple[tuple[str, str, str], ...] = (
    # micro_kit_transit_systems (18 Wave 6I parts -> 24/24 total 100% Tier-3)
    ("micro_kit_transit_systems", "mktr_maglev_lead_cab_car_14m", "rail_datum"),
    ("micro_kit_transit_systems", "mktr_maglev_passenger_coach_14m", "rail_datum"),
    ("micro_kit_transit_systems", "mktr_elevated_magrail_track_beam_16m", "base_center"),
    ("micro_kit_transit_systems", "mktr_guideway_switch_junction_16m", "base_center"),
    ("micro_kit_transit_systems", "mktr_acoustic_glass_noise_barrier_8m", "base_center"),
    ("micro_kit_transit_systems", "mktr_street_tram_articulated_car_12m", "rail_datum"),
    ("micro_kit_transit_systems", "mktr_monorail_tunnel_portal_12m", "base_center"),
    ("micro_kit_transit_systems", "mktr_platform_screen_door_bay_8m", "base_center"),
    ("micro_kit_transit_systems", "mktr_contactless_fare_gate_bank_6m", "base_center"),
    ("micro_kit_transit_systems", "mktr_overhead_departure_gantry_8m", "base_center"),
    ("micro_kit_transit_systems", "mktr_tactile_platform_edge_strip_8m", "base_center"),
    ("micro_kit_transit_systems", "mktr_rail_buffer_stop_and_signal_6m", "base_center"),
    ("micro_kit_transit_systems", "mktr_tram_boarding_canopy_shelter_10m", "base_center"),
    ("micro_kit_transit_systems", "mktr_transit_route_map_wall_4m", "base_center"),
    ("micro_kit_transit_systems", "mktr_pedestrian_concourse_arch_8m", "base_center"),
    ("micro_kit_transit_systems", "mktr_luggage_security_scanner_3m", "base_center"),
    ("micro_kit_transit_systems", "mktr_suspended_direction_sign_4m", "ceiling_top"),
    ("micro_kit_transit_systems", "mktr_charging_dock_bollard_2m", "base_center"),
    # micro_kit_vertical_and_maritime (18 Wave 6I parts -> 24/24 total 100% Tier-3)
    ("micro_kit_vertical_and_maritime", "mkvm_exterior_glass_lift_shaft_12m", "base_center"),
    ("micro_kit_vertical_and_maritime", "mkvm_rooftop_skygarden_pergola_6m", "base_center"),
    ("micro_kit_vertical_and_maritime", "mkvm_cantilever_balcony_rail_planter_4m", "deck_wall"),
    ("micro_kit_vertical_and_maritime", "mkvm_vertical_district_address_pylon_5m", "base_center"),
    ("micro_kit_vertical_and_maritime", "mkvm_tram_overhead_catenary_arch_10m", "base_center"),
    ("micro_kit_vertical_and_maritime", "mkvm_terraced_retaining_planter_wall_6m", "base_center"),
    ("micro_kit_vertical_and_maritime", "mkvm_pedestrian_underpass_arch_rib_8m", "base_center"),
    ("micro_kit_vertical_and_maritime", "mkvm_wall_hvac_condenser_stack_3m", "base_center"),
    ("micro_kit_vertical_and_maritime", "mkvm_alley_folding_noodle_table_2m", "base_center"),
    ("micro_kit_vertical_and_maritime", "mkvm_wall_utility_meter_cabinet_3m", "wall_mount"),
    ("micro_kit_vertical_and_maritime", "mkvm_alley_overhead_lantern_span_6m", "suspended"),
    ("micro_kit_vertical_and_maritime", "mkvm_holo_alley_directory_wall_3m", "base_center"),
    ("micro_kit_vertical_and_maritime", "mkvm_exterior_rain_downspout_pipe_6m", "wall_mount"),
    ("micro_kit_vertical_and_maritime", "mkvm_quay_mooring_bollard_ropes_2m", "base_center"),
    ("micro_kit_vertical_and_maritime", "mkvm_harbor_hydro_market_stall_4m", "base_center"),
    ("micro_kit_vertical_and_maritime", "mkvm_coastal_hydrofoil_commuter_boat_12m", "waterline"),
    ("micro_kit_vertical_and_maritime", "mkvm_dockside_davit_cargo_hoist_4m", "base_center"),
    ("micro_kit_vertical_and_maritime", "mkvm_harbor_nav_beacon_piling_5m", "base_center"),
    # micro_kit_variants (26 Wave 6I parts -> 32/32 total 100% Tier-3)
    ("micro_kit_variants", "mk_armor_panel_4m__military_heavy", "base_center"),
    ("micro_kit_variants", "mk_armor_panel_4m__frontier_salvage", "base_center"),
    ("micro_kit_variants", "mk_armor_panel_4m__industrial_heavy", "base_center"),
    ("micro_kit_variants", "mk_ballistic_window_4m__military_heavy", "base_center"),
    ("micro_kit_variants", "mk_ballistic_window_4m__frontier_salvage", "base_center"),
    ("micro_kit_variants", "mk_ballistic_window_4m__industrial_heavy", "base_center"),
    ("micro_kit_variants", "mk_int_bulkhead_frame__military_heavy", "base_center"),
    ("micro_kit_variants", "mk_int_bulkhead_frame__frontier_salvage", "base_center"),
    ("micro_kit_variants", "mk_int_bulkhead_frame__industrial_heavy", "base_center"),
    ("micro_kit_variants", "mk_warren_truss_4m__core_luxury", "center"),
    ("micro_kit_variants", "mk_warren_truss_4m__military_heavy", "center"),
    ("micro_kit_variants", "mk_warren_truss_4m__frontier_salvage", "center"),
    ("micro_kit_variants", "mk_warren_truss_4m__industrial_heavy", "center"),
    ("micro_kit_variants", "mk_maint_balcony_4m__military_heavy", "deck_wall"),
    ("micro_kit_variants", "mk_maint_balcony_4m__frontier_salvage", "deck_wall"),
    ("micro_kit_variants", "mk_maint_balcony_4m__industrial_heavy", "deck_wall"),
    ("micro_kit_variants", "mk_int_tactical_console__core_luxury", "base_center"),
    ("micro_kit_variants", "mk_int_tactical_console__military_heavy", "base_center"),
    ("micro_kit_variants", "mk_int_tactical_console__frontier_salvage", "base_center"),
    ("micro_kit_variants", "mk_int_tactical_console__industrial_heavy", "base_center"),
    ("micro_kit_variants", "mk_floodlight_bank__military_heavy", "base_center"),
    ("micro_kit_variants", "mk_floodlight_bank__frontier_salvage", "base_center"),
    ("micro_kit_variants", "mk_floodlight_bank__industrial_heavy", "base_center"),
    ("micro_kit_variants", "mk_comms_dish_assembly__military_heavy", "base_center"),
    ("micro_kit_variants", "mk_comms_dish_assembly__frontier_salvage", "base_center"),
    ("micro_kit_variants", "mk_comms_dish_assembly__industrial_heavy", "base_center"),
    # micro_kit_variants_w2 (26 Wave 6I parts -> 32/32 total 100% Tier-3)
    ("micro_kit_variants_w2", "mk_corner_bumper_4m__military_heavy", "base_center"),
    ("micro_kit_variants_w2", "mk_corner_bumper_4m__frontier_salvage", "base_center"),
    ("micro_kit_variants_w2", "mk_corner_bumper_4m__industrial_heavy", "base_center"),
    ("micro_kit_variants_w2", "mk_stair_flight_4m__military_heavy", "base_front"),
    ("micro_kit_variants_w2", "mk_stair_flight_4m__frontier_salvage", "base_front"),
    ("micro_kit_variants_w2", "mk_stair_flight_4m__industrial_heavy", "base_front"),
    ("micro_kit_variants_w2", "mk_catwalk_grate_4m__military_heavy", "deck_top"),
    ("micro_kit_variants_w2", "mk_catwalk_grate_4m__frontier_salvage", "deck_top"),
    ("micro_kit_variants_w2", "mk_catwalk_grate_4m__industrial_heavy", "deck_top"),
    ("micro_kit_variants_w2", "mk_hvac_louver_bay_4m__core_luxury", "base_center"),
    ("micro_kit_variants_w2", "mk_hvac_louver_bay_4m__military_heavy", "base_center"),
    ("micro_kit_variants_w2", "mk_hvac_louver_bay_4m__industrial_heavy", "base_center"),
    ("micro_kit_variants_w2", "mk_int_holo_pedestal__military_heavy", "base_center"),
    ("micro_kit_variants_w2", "mk_int_holo_pedestal__frontier_salvage", "base_center"),
    ("micro_kit_variants_w2", "mk_int_holo_pedestal__industrial_heavy", "base_center"),
    ("micro_kit_variants_w2", "mk_int_ergo_chair__core_luxury", "base_center"),
    ("micro_kit_variants_w2", "mk_int_ergo_chair__military_heavy", "base_center"),
    ("micro_kit_variants_w2", "mk_int_ergo_chair__frontier_salvage", "base_center"),
    ("micro_kit_variants_w2", "mk_int_wall_cabinet__core_luxury", "base_center"),
    ("micro_kit_variants_w2", "mk_int_wall_cabinet__military_heavy", "base_center"),
    ("micro_kit_variants_w2", "mk_int_wall_cabinet__frontier_salvage", "base_center"),
    ("micro_kit_variants_w2", "mk_int_wall_cabinet__industrial_heavy", "base_center"),
    ("micro_kit_variants_w2", "mk_pipe_bundle_4m__core_luxury", "center"),
    ("micro_kit_variants_w2", "mk_pipe_bundle_4m__military_heavy", "center"),
    ("micro_kit_variants_w2", "mk_pipe_bundle_4m__frontier_salvage", "center"),
    ("micro_kit_variants_w2", "mk_pipe_bundle_4m__industrial_heavy", "center"),
)

WAVE6I_PART_IDS: tuple[str, ...] = tuple(row[1] for row in WAVE6I_MANIFEST)

# Representative 4-hero contact sheet picks spanning all 4 Wave 6I packs + Smart Objects
CONTACT_SHEET_PREFERRED_HEROES: tuple[str, ...] = (
    "mktr_maglev_passenger_coach_14m",
    "mkvm_coastal_hydrofoil_commuter_boat_12m",
    "mk_int_tactical_console__military_heavy",
    "mk_int_wall_cabinet__industrial_heavy",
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
            "Export & QA-validate Wave 6I Tier-3 Final 4 MicroKit Packs (88 parts -> 100% across all 11 packs)."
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
        choices=WAVE6I_KIT_DIRS,
        default=None,
        help="Optional kit filter: one or more of the 4 Wave 6I kit directory names.",
    )
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of Wave 6I part IDs to export.")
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
    for kit_dir in WAVE6I_KIT_DIRS:
        mpath = project_root / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{kit_dir}_manifest.json"
        if not mpath.exists():
            continue
        data = json.loads(mpath.read_text(encoding="utf-8"))
        entries = data.get("parts") or data.get("variants") or data.get("modules") or []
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
    # Fall back to live on-disk GLB bounds only when an entry is absent from its canonical manifest
    for kit_dir, part_id, _pivot in WAVE6I_MANIFEST:
        if part_id in baselines:
            continue
        glb_path = project_root / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{part_id}.glb"
        if glb_path.exists():
            res = qa.validate_glb(glb_path, mount_mode="floating", strict_glass=False)
            if res.size_zup and all(v > 0.0 for v in res.size_zup):
                baselines[part_id] = {
                    "kit": kit_dir,
                    "size_m": [round(float(v), 4) for v in res.size_zup],
                    "bounds_min": [0.0, 0.0, round(float(res.z_min), 4)],
                    "bounds_max": [0.0, 0.0, 0.0],
                    "baseline_tris": int(res.triangles),
                }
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
    """Builds and exports a single Wave 6I MicroKit batch into `stage_dir`, returning `{part_id: bpy.types.Mesh}`."""
    if kit_dir == "micro_kit_transit_systems":
        import micro_kit_transit_systems as mktr

        mats = mktr.build_theme_materials("concord_transit")
        return mktr.build_transit_cache(mats, part_ids=part_ids, export_dir=stage_dir, verbose=True)
    if kit_dir == "micro_kit_vertical_and_maritime":
        import micro_kit_vertical_and_maritime as mkvm

        mats = mkvm.build_theme_materials("harbor_vertical")
        return mkvm.build_vert_maritime_cache(mats, part_ids=part_ids, export_dir=stage_dir, verbose=True)
    if kit_dir == "micro_kit_variants":
        import micro_kit_variants as mkv

        cache, _mats, _manifest = mkv.build_variant_kit_cache(
            export_dir=stage_dir, include_bases=False, part_ids=part_ids, verbose=True
        )
        return cache
    if kit_dir == "micro_kit_variants_w2":
        import micro_kit_variants_wave2 as mkvw2

        cache, _mats, _manifest = mkvw2.build_variant_w2_kit_cache(
            export_dir=stage_dir, include_bases=False, part_ids=part_ids, verbose=True
        )
        return cache
    raise ValueError(f"Unknown Wave 6I kit_dir: {kit_dir}")


def _pick_contact_sheet_glbs(
    exported_records: list[dict[str, Any]],
    exported_glbs: list[Path],
) -> list[Path]:
    """Selects up to 4 representative hero GLBs spanning all 4 Wave 6I MicroKit packs."""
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

    wanted_kits = set(args.kit) if args.kit else set(WAVE6I_KIT_DIRS)
    wanted_parts = set(args.parts) if args.parts else set(WAVE6I_PART_IDS)
    targets = [
        row for row in WAVE6I_MANIFEST
        if row[0] in wanted_kits and row[1] in wanted_parts
    ]
    if not targets:
        raise ValueError(f"No matching Wave 6I parts for --kit={args.kit} --parts={args.parts}")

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
                "is_smart_object": part_id in WAVE6I_SMART_OBJECT_IDS,
                "dst_glb": f"SourceAssets/generated/loc_kit/{kit_dir}/{part_id}.glb",
                "baseline_size_m": (base.get("smart_object_size_m") or base["size_m"]) if base else None,
                "baseline_tris": base["baseline_tris"] if base else None,
            })
        payload = {
            "ok": True,
            "dry_run": True,
            "total_planned": len(planned),
            "kits": {k: len(v) for k, v in by_kit.items()},
            "wave4a_untouched": len(WAVE4A_EXISTING_PART_IDS),
            "wave4b_untouched": len(WAVE4B_EXISTING_PART_IDS),
            "skipped_natural_foliage": list(WAVE6I_SKIPPED_FOLIAGE_IDS),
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

    with tempfile.TemporaryDirectory(prefix="wave6i_tier3_microkits_") as tmp_root:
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
                    "is_smart_object": pid in WAVE6I_SMART_OBJECT_IDS,
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "bytes": dst_glb.stat().st_size,
                    "tris": tris,
                    "size_m": size_m,
                    "z_min": round(bmin[2], 4),
                    "footprint_drift": drift,
                }
                exported_records.append(rec)
                print(
                    f"[Wave6IExport] {pid:46s} | {tris:7,d} tris | "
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
        print(f"[Wave6IExport] Contact sheet -> {args.contact_sheet} ({sheet_bytes:,d} bytes)", flush=True)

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
