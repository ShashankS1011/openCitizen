#!/usr/bin/env python3
"""Exports all 75 Wave 6H AAA Tier-3 Nanite MicroKit Urban Streetscape, High Society,
Underworld Grunge & Hangar Armory GLBs on AWS GPU Blender 5.2.1 — completing ALL FOUR
remaining exterior/hospitality/underworld/military MicroKit packs to **100% AAA Tier-3
Nanite quality** (96/96 parts at Tier-3)!

`Tools/blender/export_wave6h_microkits_street_underworld_hangar.py`

Exports into a temporary staging folder and copies ONLY the upgraded `.glb` files into their
canonical `SourceAssets/generated/loc_kit/<kit>/` locations so existing full-kit
`*_manifest.json` files and the 21 Wave 1B-1 / Wave 4A flagship props are never clobbered
or regressed.

Wave 6H Upgraded Parts (75 total -> 96/96 parts across all 4 packs at 100% Tier-3):
  - micro_kit_urban_streetscape (17 Wave 6H + 7 Wave 1B-1 = 24/24 — 100% Tier-3)
  - micro_kit_high_society      (20 Wave 6H + 4 Wave 1B-1 = 24/24 — 100% Tier-3)
  - micro_kit_underworld_grunge (20 Wave 6H + 4 Wave 1B-1 = 24/24 — 100% Tier-3)
  - micro_kit_hangar_armory     (18 Wave 6H + 6 Wave 4A   = 24/24 — 100% Tier-3)

Usage (ALWAYS on AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave6h_microkits_street_underworld_hangar.py \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_urban_streetscape \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_high_society \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_underworld_grunge \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_hangar_armory

Optional Blender script flags (passed after `--`):
  --dry-run                                          Print planned exports & baseline footprints without bpy
  --kit micro_kit_urban_streetscape ...              Filter by one or more Wave 6H kit names
  --parts mkst_terraced_amphitheater_bench_6m ...    Export a subset of Wave 6H part IDs
  --qa-json /path/to/wave6h_qa_report.json           Write full tier3_qa_gate + footprint drift report
  --contact-sheet /path/to/wave6h_sheet.jpg          Render 4-view Cycles OptiX contact sheet (<450 KB)
  --max-drift-pct 3.0                                Maximum allowed footprint size drift % (default: 3.0)
  --no-strict-glass                                  Disable strict raw *_glass rejection (default: strict)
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

WAVE6H_KIT_DIRS: tuple[str, ...] = (
    "micro_kit_urban_streetscape",
    "micro_kit_high_society",
    "micro_kit_underworld_grunge",
    "micro_kit_hangar_armory",
)

# 21 Flagship props already upgraded in Wave 1B-1 (15) & Wave 4A (6) — left completely intact by Wave 6H
WAVE1B1_WAVE4A_EXISTING_PART_IDS: tuple[str, ...] = (
    # Wave 1B-1 Urban Streetscape (7)
    "mkst_cafe_bistro_patio_set_3m",
    "mkst_recessed_trench_drain_grate_4m",
    "mkst_tree_grate_planter_bed_4m",
    "mkst_solar_shade_pergola_6m",
    "mkst_neighborhood_holo_map_kiosk_3m",
    "mkst_tall_civic_streetlamp_7m",
    "mkst_terraced_flowerbed_divider_6m",
    # Wave 1B-1 High Society (4)
    "mkhs_sculpted_olive_tree_planter_3m",
    "mkhs_illuminated_arch_portal_4m",
    "mkhs_brass_wayfinding_monolith_3m",
    "mkhs_curved_brass_glass_balustrade_4m",
    # Wave 1B-1 Underworld Grunge (4)
    "mku_corrugated_alley_awning_4m",
    "mku_oil_drum_spill_cluster_2m",
    "mku_metal_milk_crate_stack_1m",
    "mku_worn_holo_menu_board_2m",
    # Wave 4A Hangar Armory (6)
    "mkh_ammo_magazine_crate_bank",
    "mkh_mobile_power_apu_cart",
    "mkh_welding_bot_arm_pedestal",
    "mkh_armor_workbench_station",
    "mkh_deployable_cover_barricade",
    "mkh_field_comms_uplink_case",
)

# 9 Smart-Object registered Wave 6H parts (strict <= 3% bbox & z_min=0.0 ergonomic parity!)
WAVE6H_SMART_OBJECT_IDS: tuple[str, ...] = (
    "mkst_terraced_amphitheater_bench_6m",
    "mkst_public_comm_booth_pod_3m",
    "mkhs_curved_velvet_lounge_sofa_4m",
    "mkhs_upscale_cocktail_bar_4m",
    "mkhs_designer_accent_armchair_1m",
    "mkhs_executive_conference_table_5m",
    "mku_grimy_vending_kiosk_2m",
    "mku_blackmarket_stall_canopy_4m",
    "mku_noodle_bar_counter_4m",
)

# Canonical Wave 6H Manifest: (kit_dir, part_id, pivot_type)
WAVE6H_MANIFEST: tuple[tuple[str, str, str], ...] = (
    # micro_kit_urban_streetscape (17 Wave 6H + 7 Wave 1B-1 = 24/24)
    ("micro_kit_urban_streetscape", "mkst_terraced_amphitheater_bench_6m", "base_center"),
    ("micro_kit_urban_streetscape", "mkst_low_path_bollard_cluster_4m", "base_center"),
    ("micro_kit_urban_streetscape", "mkst_wall_alley_sconce_pair_2m", "wall_back"),
    ("micro_kit_urban_streetscape", "mkst_parcel_drop_locker_bank_4m", "base_center"),
    ("micro_kit_urban_streetscape", "mkst_street_food_synth_cart_3m", "base_center"),
    ("micro_kit_urban_streetscape", "mkst_smart_recycling_compactor_2m", "base_center"),
    ("micro_kit_urban_streetscape", "mkst_public_comm_booth_pod_3m", "base_center"),
    ("micro_kit_urban_streetscape", "mkst_civic_water_fountain_dispenser_2m", "base_center"),
    ("micro_kit_urban_streetscape", "mkst_hillside_stair_railing_flight_4m", "base_center"),
    ("micro_kit_urban_streetscape", "mkst_pedestrian_overhead_wayfinding_arch_8m", "base_center"),
    ("micro_kit_urban_streetscape", "mkst_rain_shelter_walkway_canopy_8m", "base_center"),
    ("micro_kit_urban_streetscape", "mkst_rooftop_solar_fin_array_6m", "base_center"),
    ("micro_kit_urban_streetscape", "mkst_rooftop_hvac_air_handler_4m", "base_center"),
    ("micro_kit_urban_streetscape", "mkst_rooftop_access_bulkhead_4m", "base_center"),
    ("micro_kit_urban_streetscape", "mkst_exterior_conduit_cable_tray_6m", "wall_back"),
    ("micro_kit_urban_streetscape", "mkst_fire_suppression_hydrant_pylon_2m", "base_center"),
    ("micro_kit_urban_streetscape", "mkst_kinetic_plaza_wind_sculpture_5m", "base_center"),
    # micro_kit_high_society (20 Wave 6H + 4 Wave 1B-1 = 24/24)
    ("micro_kit_high_society", "mkhs_tiered_marble_fountain_6m", "base_center"),
    ("micro_kit_high_society", "mkhs_gilded_astrolabe_sculpture_4m", "base_center"),
    ("micro_kit_high_society", "mkhs_reflecting_pool_jet_basin_4m", "base_center"),
    ("micro_kit_high_society", "mkhs_floating_glass_stair_flight_4m", "base_center"),
    ("micro_kit_high_society", "mkhs_ornate_halo_chandelier_4m", "ceiling_top"),
    ("micro_kit_high_society", "mkhs_fluted_travertine_column_6m", "base_center"),
    ("micro_kit_high_society", "mkhs_curved_velvet_lounge_sofa_4m", "base_center"),
    ("micro_kit_high_society", "mkhs_marble_brass_coffee_table_2m", "base_center"),
    ("micro_kit_high_society", "mkhs_concierge_reception_desk_4m", "base_center"),
    ("micro_kit_high_society", "mkhs_upscale_cocktail_bar_4m", "base_center"),
    ("micro_kit_high_society", "mkhs_designer_accent_armchair_1m", "base_center"),
    ("micro_kit_high_society", "mkhs_champagne_vip_booth_4m", "base_center"),
    ("micro_kit_high_society", "mkhs_sculptural_pendant_lamp_2m", "ceiling_top"),
    ("micro_kit_high_society", "mkhs_indoor_water_wall_feature_4m", "base_center"),
    ("micro_kit_high_society", "mkhs_holo_art_pedestal_2m", "base_center"),
    ("micro_kit_high_society", "mkhs_velvet_stanchion_barrier_3m", "base_center"),
    ("micro_kit_high_society", "mkhs_botanical_glass_terrarium_3m", "base_center"),
    ("micro_kit_high_society", "mkhs_executive_conference_table_5m", "base_center"),
    ("micro_kit_high_society", "mkhs_luxury_terrace_pergola_6m", "base_center"),
    ("micro_kit_high_society", "mkhs_ceremonial_banner_pylon_6m", "base_center"),
    # micro_kit_underworld_grunge (20 Wave 6H + 4 Wave 1B-1 = 24/24)
    ("micro_kit_underworld_grunge", "mku_steam_vent_grate_2m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_tangled_pipe_manifold_4m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_dripping_condenser_unit_2m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_alley_dumpster_compactor_3m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_exposed_breaker_bank_2m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_storm_gutter_culvert_4m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_chained_roll_shutter_4m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_rusted_fire_escape_landing_4m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_vertical_neon_blade_sign_3m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_flicker_noodle_sign_2m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_overhead_cable_festoon_6m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_battered_concrete_bollard_row_4m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_grimy_vending_kiosk_2m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_industrial_air_scrubber_3m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_alley_steam_chimney_4m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_blackmarket_stall_canopy_4m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_noodle_bar_counter_4m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_hanging_cage_floodlight_2m", "ceiling_top"),
    ("micro_kit_underworld_grunge", "mku_security_camera_turret_1m", "base_center"),
    ("micro_kit_underworld_grunge", "mku_salvaged_generator_skid_3m", "base_center"),
    # micro_kit_hangar_armory (18 Wave 6H + 6 Wave 4A = 24/24)
    ("micro_kit_hangar_armory", "mkh_cryo_fuel_cart", "base_center"),
    ("micro_kit_hangar_armory", "mkh_mobile_boarding_gantry", "base_center"),
    ("micro_kit_hangar_armory", "mkh_thruster_service_cradle", "base_center"),
    ("micro_kit_hangar_armory", "mkh_hydraulic_jack_stand_pair", "base_center"),
    ("micro_kit_hangar_armory", "mkh_ordnance_loader_pallet", "base_center"),
    ("micro_kit_hangar_armory", "mkh_magnetic_wheel_chock_rack", "base_center"),
    ("micro_kit_hangar_armory", "mkh_rifle_weapon_rack_4m", "base_center"),
    ("micro_kit_hangar_armory", "mkh_eva_suit_locker_bay", "base_center"),
    ("micro_kit_hangar_armory", "mkh_tactical_briefing_wall_4m", "base_center"),
    ("micro_kit_hangar_armory", "mkh_automated_point_turret", "base_center"),
    ("micro_kit_hangar_armory", "mkh_rooftop_sensor_mast_8m", "base_center"),
    ("micro_kit_hangar_armory", "mkh_facade_cooling_fin_bank_4m", "base_center"),
    ("micro_kit_hangar_armory", "mkh_heavy_conduit_elbow_4m", "base_center"),
    ("micro_kit_hangar_armory", "mkh_rooftop_maintenance_hatch", "base_center"),
    ("micro_kit_hangar_armory", "mkh_exterior_exhaust_hood_4m", "base_center"),
    ("micro_kit_hangar_armory", "mkh_rooftop_solar_bank_4m", "base_center"),
    ("micro_kit_hangar_armory", "mkh_building_corner_bumper_4m", "base_center"),
    ("micro_kit_hangar_armory", "mkh_facade_maintenance_davit", "base_center"),
)

WAVE6H_PART_IDS: tuple[str, ...] = tuple(row[1] for row in WAVE6H_MANIFEST)

# Representative 4-hero contact sheet picks (1 flagship per MicroKit pack!)
CONTACT_SHEET_PREFERRED_HEROES: tuple[str, ...] = (
    "mkst_public_comm_booth_pod_3m",
    "mkhs_upscale_cocktail_bar_4m",
    "mku_noodle_bar_counter_4m",
    "mkh_rifle_weapon_rack_4m",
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
            "Export & QA-validate Wave 6H Tier-3 MicroKit Urban Streetscape, High Society, "
            "Underworld Grunge & Hangar Armory Packs (75 parts)."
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
        choices=WAVE6H_KIT_DIRS,
        default=None,
        help="Optional kit filter: one or more Wave 6H MicroKit names.",
    )
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of Wave 6H part IDs to export.")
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
    for kit_dir in WAVE6H_KIT_DIRS:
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
    # Authoritative live on-disk GLB bounds supersede legacy manifest entries where present
    for kit_dir, part_id, _pivot in WAVE6H_MANIFEST:
        glb_path = project_root / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{part_id}.glb"
        if glb_path.exists():
            res = qa.validate_glb(glb_path, mount_mode="floating", strict_glass=False)
            if res.size_zup and all(v > 0.0 for v in res.size_zup):
                entry = baselines.setdefault(
                    part_id,
                    {"kit": kit_dir, "bounds_min": [0.0, 0.0, 0.0], "bounds_max": [0.0, 0.0, 0.0]},
                )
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
    """Builds and exports a single Wave 6H MicroKit batch into `stage_dir`, returning `{part_id: bpy.types.Mesh}`."""
    if kit_dir == "micro_kit_urban_streetscape":
        import micro_kit_urban_streetscape as mkst

        return mkst.build_streetscape_cache(part_ids=part_ids, export_dir=stage_dir, verbose=True)
    if kit_dir == "micro_kit_high_society":
        import micro_kit_high_society as mkhs

        return mkhs.build_high_society_cache(part_ids=part_ids, export_dir=stage_dir, verbose=True)
    if kit_dir == "micro_kit_underworld_grunge":
        import micro_kit_underworld_grunge as mku

        return mku.build_underworld_cache(part_ids=part_ids, export_dir=stage_dir, verbose=True)
    if kit_dir == "micro_kit_hangar_armory":
        import micro_kit_hangar_armory as mkh

        return mkh.build_hangar_armory_cache(part_ids=part_ids, export_dir=stage_dir, verbose=True)
    raise ValueError(f"Unknown Wave 6H kit_dir: {kit_dir}")


def _pick_contact_sheet_glbs(
    exported_records: list[dict[str, Any]],
    exported_glbs: list[Path],
) -> list[Path]:
    """Selects up to 4 representative hero GLBs spanning all 4 Wave 6H MicroKit packs."""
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

    wanted_kits = set(args.kit) if args.kit else set(WAVE6H_KIT_DIRS)
    wanted_parts = set(args.parts) if args.parts else set(WAVE6H_PART_IDS)
    targets = [
        row for row in WAVE6H_MANIFEST
        if row[0] in wanted_kits and row[1] in wanted_parts
    ]
    if not targets:
        raise ValueError(f"No matching Wave 6H parts for --kit={args.kit} --parts={args.parts}")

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
                "is_smart_object": part_id in WAVE6H_SMART_OBJECT_IDS,
                "dst_glb": f"SourceAssets/generated/loc_kit/{kit_dir}/{part_id}.glb",
                "baseline_size_m": (base.get("smart_object_size_m") or base["size_m"]) if base else None,
                "baseline_tris": base["baseline_tris"] if base else None,
            })
        payload = {
            "ok": True,
            "dry_run": True,
            "total_planned": len(planned),
            "kits": {k: len(v) for k, v in by_kit.items()},
            "wave1b1_wave4a_untouched": len(WAVE1B1_WAVE4A_EXISTING_PART_IDS),
            "smart_objects_in_wave6h": list(WAVE6H_SMART_OBJECT_IDS),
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

    with tempfile.TemporaryDirectory(prefix="wave6h_tier3_microkits_") as tmp_root:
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
                    "is_smart_object": pid in WAVE6H_SMART_OBJECT_IDS,
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "bytes": dst_glb.stat().st_size,
                    "tris": tris,
                    "size_m": size_m,
                    "z_min": round(bmin[2], 4),
                    "footprint_drift": drift,
                }
                exported_records.append(rec)
                print(
                    f"[Wave6HExport] {pid:42s} | {tris:7,d} tris | "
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
        print(f"[Wave6HExport] Contact sheet -> {args.contact_sheet} ({sheet_bytes:,d} bytes)", flush=True)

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
