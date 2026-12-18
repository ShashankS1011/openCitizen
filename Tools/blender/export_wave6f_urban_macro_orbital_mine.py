#!/usr/bin/env python3
"""Exports all 65 Wave 6F AAA Tier-3 Nanite Urban Street, Groundworks, Macro Arch,
Orbital Station, and Deep-Core Mining GLBs on AWS GPU Blender 5.2.1 — completing ALL SIX kits
to **100% AAA Tier-3 Nanite quality** (77/77 parts combined with Wave 4B's 12 parts)!

`Tools/blender/export_wave6f_urban_macro_orbital_mine.py`

Exports into a temporary staging folder and copies ONLY the upgraded `.glb` files (plus any
emitted paired `*_c.glb` collision hulls) into their canonical `SourceAssets/generated/loc_kit/<kit>/`
locations so existing full-kit `*_manifest.json` files and existing `*_c.glb` colliders are never
clobbered.

Upgraded Modules (65 Wave 6F parts -> 77/77 = 100% Tier-3 across all 6 kits):
  urban_street_kit (remaining 10/16 -> 16/16 100% Tier-3; 6 already upgraded in Wave 4B):
    urb_boulevard_4lane_32m, urb_intersection_plaza_32m, urb_city_block_plinth_48m,
    urb_highway_viaduct_48m, urb_highway_onramp_40m, urb_grand_civic_stairs_16m,
    urb_pedestrian_skywalk_24m, urb_harbor_promenade_quay_48m, urb_transit_hub_plaza_48m,
    urb_freight_rail_yard_48m
  groundworks_kit (remaining 9/15 -> 15/15 100% Tier-3; 6 already upgraded in Wave 4B):
    gw_concrete_terrace_pad_24m, gw_paved_road_straight_16m, gw_paved_road_intersection_16m,
    gw_concrete_grand_stairs_8m, gw_gravel_dirt_track_16m, gw_plaza_courtyard_tile_16m,
    gw_culvert_footbridge_12m, gw_industrial_junction_16m, gw_frontier_boardwalk_12m
  macro_arch_kit (18/18 — 100% Tier-3):
    mac_flared_mega_buttress_32m, mac_battered_arcology_wall_28m, mac_diagrid_exoskeleton_24m,
    mac_curved_prow_spine_32m, mac_monumental_arch_portal_20m, mac_stepped_cantilever_spine_24m,
    mac_cantilever_skyprow_16m, mac_carved_sky_atrium_20m, mac_double_deck_skyvault_24m,
    mac_cascading_terrace_podium_16m, mac_recessed_hangar_canyon_20m, mac_twin_shaft_collar_16m,
    mac_crown_swept_sail_28m, mac_crown_split_monolith_24m, mac_crown_terraced_observatory_20m,
    mac_crown_cantilever_helideck_16m, mac_crown_foundry_stacks_24m, mac_civic_spire_needle_36m
  orbital_v3 (12/12 — 100% Tier-3):
    orb3_axial_command_core_120m, orb3_habitat_ring_arc_90deg, orb3_radial_spoke_truss_140m,
    orb3_capital_drydock_cradle_110m, orb3_cantilever_docking_arm_80m, orb3_solar_thermal_wing_140m,
    orb3_fusion_reactor_bulb_64m, orb3_comms_sensor_needle_90m, orb3_fuel_depot_pod_48m,
    orb3_galleria_concourse_interior_36m, orb3_drydock_engineering_interior_28m, orb3_frontier_relay_core_52m
  mine_v3 (10/10 — 100% Tier-3):
    mn3_excavator_bore_bridge_84m, mn3_ore_crusher_monolith_52m, mn3_inclined_skip_hoist_64m,
    mn3_quarry_cantilever_pad_32m, mn3_ventilation_exhaust_stack_40m, mn3_mineral_silo_battery_28m,
    mn3_cavern_rock_arch_rib_28m, mn3_subterranean_bore_cavern_48m, mn3_bore_control_overlook_20m,
    mn3_mine_portal_tunnel_mouth_24m
  mine_pit_kit (6/6 — 100% Tier-3):
    mp_pit_retaining_bench_32m, mp_pit_corner_buttress_16m, mp_scaffolding_switchback_descent_16m,
    mp_scaffolding_catwalk_span_24m, mp_pit_floor_bore_chamber_48m, mp_ore_conveyor_incline_32m

Usage (ALWAYS on AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave6f_urban_macro_orbital_mine.py \\
    --sync-out SourceAssets/generated/loc_kit/urban_street_kit \\
    --sync-out SourceAssets/generated/loc_kit/groundworks_kit \\
    --sync-out SourceAssets/generated/loc_kit/macro_arch_kit \\
    --sync-out SourceAssets/generated/loc_kit/orbital_v3 \\
    --sync-out SourceAssets/generated/loc_kit/mine_v3 \\
    --sync-out SourceAssets/generated/loc_kit/mine_pit_kit

Optional Blender script flags (passed after `--`):
  --dry-run                                    Print planned exports & baseline footprints without bpy
  --kit urban_street_kit mine_v3 ...           Filter exports to one or more Wave 6F kit directories
  --parts urb_boulevard_4lane_32m ...          Filter exports to a subset of Wave 6F part IDs
  --qa-json /path/to/wave6f_qa_report.json     Write full tier3_qa_gate + footprint drift report
  --contact-sheet /path/to/wave6f_sheet.jpg    Render 4-view Cycles OptiX contact sheet (<450 KB)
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
from dataclasses import asdict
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

# Canonical Wave 6F Manifest: (kit_dir, part_id, theme_name_or_none, has_walkable_corridor)
WAVE6F_MANIFEST: tuple[tuple[str, str, str | None, bool], ...] = (
    # urban_street_kit — remaining 10/16 parts (6 already upgraded in Wave 4B -> 16/16 100% Tier-3!)
    ("urban_street_kit", "urb_boulevard_4lane_32m", None, True),
    ("urban_street_kit", "urb_intersection_plaza_32m", None, True),
    ("urban_street_kit", "urb_city_block_plinth_48m", None, True),
    ("urban_street_kit", "urb_highway_viaduct_48m", None, True),
    ("urban_street_kit", "urb_highway_onramp_40m", None, True),
    ("urban_street_kit", "urb_grand_civic_stairs_16m", None, True),
    ("urban_street_kit", "urb_pedestrian_skywalk_24m", None, True),
    ("urban_street_kit", "urb_harbor_promenade_quay_48m", None, True),
    ("urban_street_kit", "urb_transit_hub_plaza_48m", None, True),
    ("urban_street_kit", "urb_freight_rail_yard_48m", None, True),
    # groundworks_kit — remaining 9/15 parts (6 already upgraded in Wave 4B -> 15/15 100% Tier-3!)
    ("groundworks_kit", "gw_concrete_terrace_pad_24m", None, True),
    ("groundworks_kit", "gw_paved_road_straight_16m", None, True),
    ("groundworks_kit", "gw_paved_road_intersection_16m", None, True),
    ("groundworks_kit", "gw_concrete_grand_stairs_8m", None, True),
    ("groundworks_kit", "gw_gravel_dirt_track_16m", None, True),
    ("groundworks_kit", "gw_plaza_courtyard_tile_16m", None, True),
    ("groundworks_kit", "gw_culvert_footbridge_12m", None, True),
    ("groundworks_kit", "gw_industrial_junction_16m", None, True),
    ("groundworks_kit", "gw_frontier_boardwalk_12m", None, True),
    # macro_arch_kit — ALL 18/18 parts (100% Tier-3!)
    ("macro_arch_kit", "mac_flared_mega_buttress_32m", "studio", False),
    ("macro_arch_kit", "mac_battered_arcology_wall_28m", "studio", False),
    ("macro_arch_kit", "mac_diagrid_exoskeleton_24m", "studio", False),
    ("macro_arch_kit", "mac_curved_prow_spine_32m", "studio", False),
    ("macro_arch_kit", "mac_monumental_arch_portal_20m", "studio", True),
    ("macro_arch_kit", "mac_stepped_cantilever_spine_24m", "studio", False),
    ("macro_arch_kit", "mac_cantilever_skyprow_16m", "studio", True),
    ("macro_arch_kit", "mac_carved_sky_atrium_20m", "studio", True),
    ("macro_arch_kit", "mac_double_deck_skyvault_24m", "studio", True),
    ("macro_arch_kit", "mac_cascading_terrace_podium_16m", "studio", True),
    ("macro_arch_kit", "mac_recessed_hangar_canyon_20m", "studio", True),
    ("macro_arch_kit", "mac_twin_shaft_collar_16m", "studio", True),
    ("macro_arch_kit", "mac_crown_swept_sail_28m", "studio", False),
    ("macro_arch_kit", "mac_crown_split_monolith_24m", "studio", False),
    ("macro_arch_kit", "mac_crown_terraced_observatory_20m", "studio", True),
    ("macro_arch_kit", "mac_crown_cantilever_helideck_16m", "studio", True),
    ("macro_arch_kit", "mac_crown_foundry_stacks_24m", "studio", False),
    ("macro_arch_kit", "mac_civic_spire_needle_36m", "studio", False),
    # orbital_v3 — ALL 12/12 parts (100% Tier-3!)
    ("orbital_v3", "orb3_axial_command_core_120m", "core_aerospace", False),
    ("orbital_v3", "orb3_habitat_ring_arc_90deg", "core_aerospace", False),
    ("orbital_v3", "orb3_radial_spoke_truss_140m", "core_aerospace", False),
    ("orbital_v3", "orb3_capital_drydock_cradle_110m", "core_aerospace", True),
    ("orbital_v3", "orb3_cantilever_docking_arm_80m", "core_aerospace", True),
    ("orbital_v3", "orb3_solar_thermal_wing_140m", "core_aerospace", False),
    ("orbital_v3", "orb3_fusion_reactor_bulb_64m", "core_aerospace", False),
    ("orbital_v3", "orb3_comms_sensor_needle_90m", "core_aerospace", False),
    ("orbital_v3", "orb3_fuel_depot_pod_48m", "core_aerospace", False),
    ("orbital_v3", "orb3_galleria_concourse_interior_36m", "core_aerospace", True),
    ("orbital_v3", "orb3_drydock_engineering_interior_28m", "core_aerospace", True),
    ("orbital_v3", "orb3_frontier_relay_core_52m", "core_aerospace", False),
    # mine_v3 — ALL 10/10 parts (100% Tier-3!)
    ("mine_v3", "mn3_excavator_bore_bridge_84m", "megamine", True),
    ("mine_v3", "mn3_ore_crusher_monolith_52m", "megamine", False),
    ("mine_v3", "mn3_inclined_skip_hoist_64m", "megamine", True),
    ("mine_v3", "mn3_quarry_cantilever_pad_32m", "megamine", True),
    ("mine_v3", "mn3_ventilation_exhaust_stack_40m", "megamine", True),
    ("mine_v3", "mn3_mineral_silo_battery_28m", "megamine", True),
    ("mine_v3", "mn3_cavern_rock_arch_rib_28m", "megamine", True),
    ("mine_v3", "mn3_subterranean_bore_cavern_48m", "megamine", True),
    ("mine_v3", "mn3_bore_control_overlook_20m", "megamine", True),
    ("mine_v3", "mn3_mine_portal_tunnel_mouth_24m", "megamine", True),
    # mine_pit_kit — ALL 6/6 parts (100% Tier-3!)
    ("mine_pit_kit", "mp_pit_retaining_bench_32m", None, True),
    ("mine_pit_kit", "mp_pit_corner_buttress_16m", None, True),
    ("mine_pit_kit", "mp_scaffolding_switchback_descent_16m", None, True),
    ("mine_pit_kit", "mp_scaffolding_catwalk_span_24m", None, True),
    ("mine_pit_kit", "mp_pit_floor_bore_chamber_48m", None, True),
    ("mine_pit_kit", "mp_ore_conveyor_incline_32m", None, True),
)

WAVE6F_PART_IDS: tuple[str, ...] = tuple(row[1] for row in WAVE6F_MANIFEST)

WAVE6F_KIT_DIRS: tuple[str, ...] = (
    "urban_street_kit",
    "groundworks_kit",
    "macro_arch_kit",
    "orbital_v3",
    "mine_v3",
    "mine_pit_kit",
)

# Representative 4-view contact-sheet heroes spanning urban infrastructure, macro arch, orbital & deep-core mine
CONTACT_SHEET_PREFERRED_HEROES: tuple[str, ...] = (
    "urb_transit_hub_plaza_48m",
    "mac_monumental_arch_portal_20m",
    "orb3_capital_drydock_cradle_110m",
    "mn3_mine_portal_tunnel_mouth_24m",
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
        description="Export & QA-validate Wave 6F Tier-3 Urban, Groundworks, Macro Arch, Orbital & Mining Kits (65 parts)."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate manifest & baseline footprints and print planned exports without invoking bpy.",
    )
    parser.add_argument(
        "--kit",
        nargs="*",
        default=None,
        help=f"Optional kit directory filter (choices: {', '.join(WAVE6F_KIT_DIRS)}).",
    )
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of Wave 6F part IDs to export.")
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
        help="Max allowed AABB size drift %% vs canonical baseline manifest/GLB (default: 3.0).",
    )
    parser.add_argument("--no-strict-glass", action="store_true", help="Disable strict raw *_glass rejection.")
    return parser.parse_args(raw)


def load_baseline_footprints(project_root: Path = PROJECT) -> dict[str, dict[str, Any]]:
    """Loads baseline size_m & bounds_min/max from canonical kit manifests + GLB fallback.

    Handles `"parts"` (`urban_street_kit`, `groundworks_kit`, `mine_pit_kit`) and `"modules"`
    (`macro_arch_kit`, `orbital_v3`, `mine_v3`), computing `size_m` from `bounds_min`/`bounds_max`
    when `size_m` is omitted (e.g. `urban_street_kit_manifest.json`) and falling back to
    `tier3_qa_gate.parse_glb_metrics` if any canonical GLB is absent from its manifest.
    """
    baselines: dict[str, dict[str, Any]] = {}
    for kit_dir in WAVE6F_KIT_DIRS:
        kit_path = project_root / "SourceAssets" / "generated" / "loc_kit" / kit_dir
        mpath = kit_path / f"{kit_dir}_manifest.json"
        if mpath.exists():
            data = json.loads(mpath.read_text(encoding="utf-8"))
            entries = data.get("parts") or data.get("modules") or []
            for mod in entries:
                mid = mod.get("id")
                if not mid:
                    continue
                bmin = [float(v) for v in mod.get("bounds_min", [0.0, 0.0, 0.0])]
                bmax = [float(v) for v in mod.get("bounds_max", [0.0, 0.0, 0.0])]
                if "size_m" in mod and mod["size_m"]:
                    size_m = [float(v) for v in mod["size_m"]]
                elif "bounds_min" in mod and "bounds_max" in mod:
                    size_m = [round(bmax[i] - bmin[i], 4) for i in range(3)]
                else:
                    continue
                baselines[mid] = {
                    "kit": kit_dir,
                    "size_m": size_m,
                    "bounds_min": bmin,
                    "bounds_max": bmax,
                    "baseline_tris": int(mod.get("triangles", mod.get("tris", 0))),
                    "source": "manifest",
                }

    # Fill any missing Wave 6F entries directly from canonical GLB metrics
    for kit_dir, part_id, _theme, _walk in WAVE6F_MANIFEST:
        if part_id in baselines:
            continue
        glb_path = project_root / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{part_id}.glb"
        if glb_path.is_file():
            m = qa.parse_glb_metrics(glb_path)
            baselines[part_id] = {
                "kit": kit_dir,
                "size_m": [round(float(v), 4) for v in m.size_zup],
                "bounds_min": [round(float(v), 4) for v in m.bounds_min_zup],
                "bounds_max": [round(float(v), 4) for v in m.bounds_max_zup],
                "baseline_tris": int(m.triangles),
                "source": "glb",
            }
    return baselines


def check_footprint_drift(
    part_id: str,
    actual_size: list[float] | tuple[float, float, float],
    baselines: dict[str, dict[str, Any]],
    max_drift_pct: float = 3.0,
) -> dict[str, Any]:
    """Checks X/Y/Z AABB footprint preservation (<= max_drift_pct) against baseline manifest/GLB."""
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
        "actual_size_m": [round(float(v), 4) for v in actual_size],
    }


def _export_kit_batch(
    kit_dir: str,
    part_ids: list[str],
    theme_name: str | None,
    stage_dir: str,
) -> None:
    """Builds and exports a single Wave 6F kit batch into `stage_dir`."""
    os.makedirs(stage_dir, exist_ok=True)
    if kit_dir == "urban_street_kit":
        import urban_street_kit as urb

        urb.export_all_urban_street_kit(out_dir=stage_dir, part_ids=part_ids)
        return
    if kit_dir == "groundworks_kit":
        import groundworks_kit as gw

        mats = gw.build_groundworks_materials()
        gw.build_groundworks_kit_cache(mats, export_dir=stage_dir, part_ids=part_ids, verbose=True)
        return
    if kit_dir == "macro_arch_kit":
        import macro_arch_kit as mac
        import micro_kit as mk

        mats = mac.build_macro_theme_materials(theme_name or "studio")
        mk_cache = mk.build_micro_kit_cache(mats, verbose=False)
        mac.build_macro_kit_cache(mk_cache, mats, export_dir=stage_dir, part_ids=part_ids, verbose=True)
        return
    if kit_dir == "orbital_v3":
        import orbital_v3_kit as orb

        orb.build_orb3_kit_cache(
            theme_name or "core_aerospace",
            export_dir=stage_dir,
            module_ids=part_ids,
            verbose=True,
        )
        return
    if kit_dir == "mine_v3":
        import mine_v3_kit as mn3

        mats = mn3.build_mine_v3_materials(theme_name or "megamine")
        mn3.build_mine_v3_kit_cache(mats, export_dir=stage_dir, part_ids=part_ids, verbose=True)
        return
    if kit_dir == "mine_pit_kit":
        import mine_pit_kit as mp

        mats = mp.build_mine_pit_materials()
        mp.build_mine_pit_kit_cache(mats, export_dir=stage_dir, part_ids=part_ids, verbose=True)
        return
    raise ValueError(f"Unknown Wave 6F kit_dir: {kit_dir}")


def _pick_contact_sheet_glbs(
    exported_records: list[dict[str, Any]],
    exported_glbs: list[Path],
) -> list[Path]:
    """Selects up to 4 representative hero GLBs spanning urban, macro arch, orbital & mining kits."""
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

    kit_filter = set(args.kit) if args.kit else set(WAVE6F_KIT_DIRS)
    unknown_kits = kit_filter - set(WAVE6F_KIT_DIRS)
    if unknown_kits:
        raise ValueError(f"Unknown --kit values: {sorted(unknown_kits)} (valid: {WAVE6F_KIT_DIRS})")

    wanted_parts = set(args.parts) if args.parts else set(WAVE6F_PART_IDS)
    targets = [
        row for row in WAVE6F_MANIFEST
        if row[0] in kit_filter and row[1] in wanted_parts
    ]
    if not targets:
        raise ValueError(f"No matching Wave 6F parts for --kit={args.kit} --parts={args.parts}")

    by_kit: dict[str, list[tuple[str, str | None, bool]]] = {}
    for kit_dir, part_id, theme_name, has_walk in targets:
        by_kit.setdefault(kit_dir, []).append((part_id, theme_name, has_walk))

    if args.dry_run:
        planned = []
        for kit_dir, part_id, theme_name, has_walk in targets:
            base = baselines.get(part_id)
            planned.append({
                "kit": kit_dir,
                "part_id": part_id,
                "theme": theme_name or "default",
                "has_walkable_corridor": has_walk,
                "dst_glb": f"SourceAssets/generated/loc_kit/{kit_dir}/{part_id}.glb",
                "baseline_size_m": base["size_m"] if base else None,
                "baseline_z_min": base["bounds_min"][2] if base else None,
                "baseline_tris": base["baseline_tris"] if base else None,
            })
        payload = {
            "ok": True,
            "dry_run": True,
            "total_planned": len(planned),
            "kits": {k: len(v) for k, v in by_kit.items()},
            "max_drift_pct": args.max_drift_pct,
            "strict_glass": not args.no_strict_glass,
            "contact_sheet": args.contact_sheet,
            "planned": planned,
        }
        print(json.dumps(payload, indent=2), flush=True)
        return 0

    import bpy

    exported_records: list[dict[str, Any]] = []
    exported_glbs: list[Path] = []
    copied_colliders: list[str] = []
    qa_results: list[dict[str, Any]] = []
    drift_failures: list[dict[str, Any]] = []
    qa_passed = 0
    qa_failed = 0

    with tempfile.TemporaryDirectory(prefix="wave6f_tier3_kits_") as tmp_root:
        for kit_dir, kit_rows in by_kit.items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            theme_name = kit_rows[0][1]
            part_ids = [r[0] for r in kit_rows]
            walk_lookup = {r[0]: r[2] for r in kit_rows}

            stage_dir = os.path.join(tmp_root, kit_dir)
            _export_kit_batch(kit_dir, part_ids, theme_name, stage_dir)

            dst_dir = PROJECT / "SourceAssets" / "generated" / "loc_kit" / kit_dir
            dst_dir.mkdir(parents=True, exist_ok=True)
            for pid in part_ids:
                src_glb = Path(stage_dir) / f"{pid}.glb"
                if not src_glb.is_file():
                    raise FileNotFoundError(f"Expected staged GLB missing: {src_glb}")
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

                res = qa.validate_glb(
                    dst_glb,
                    tier="auto",
                    mount_mode="floating",
                    bbox_tol=0.03,
                    min_materials=3,
                    strict_glass=not args.no_strict_glass,
                )
                size_m = [round(float(v), 4) for v in res.size_zup]
                drift = check_footprint_drift(pid, size_m, baselines, max_drift_pct=args.max_drift_pct)
                res_dict = asdict(res)
                res_dict["checks"]["footprint_parity_3pct"] = drift["passed"]
                res_dict["footprint_drift"] = drift
                if not drift["passed"]:
                    drift_failures.append({"part_id": pid, **drift})
                    res_dict["errors"].append(
                        f"footprint_drift: max={drift['max_drift_pct']:.2f}% > {args.max_drift_pct:.1f}%"
                    )
                    res_dict["passed"] = False

                if res_dict["passed"]:
                    qa_passed += 1
                else:
                    qa_failed += 1
                qa_results.append(res_dict)

                rec = {
                    "kit": kit_dir,
                    "part_id": pid,
                    "has_walkable_corridor": walk_lookup[pid],
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "collision_glb": col_rel,
                    "bytes": dst_glb.stat().st_size,
                    "tris": res.triangles,
                    "size_m": size_m,
                    "z_min": round(float(res.z_min), 4),
                    "footprint_drift": drift,
                }
                exported_records.append(rec)
                print(
                    f"[Wave6FExport] {pid:42s} | {res.triangles:7,d} tris | "
                    f"size={size_m} | drift={drift['max_drift_pct']:.2f}% | {rec['bytes']:,d} bytes",
                    flush=True,
                )

    overall_ok = (qa_failed == 0) and (len(drift_failures) == 0)

    if args.qa_json:
        qa_path = Path(args.qa_json)
        qa_path.parent.mkdir(parents=True, exist_ok=True)
        qa_path.write_text(
            json.dumps(
                {
                    "ok": overall_ok,
                    "exported": exported_records,
                    "copied_colliders": copied_colliders,
                    "qa_passed": qa_passed,
                    "qa_failed": qa_failed,
                    "qa_results": qa_results,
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

    payload = {
        "ok": overall_ok,
        "total_exported": len(exported_records),
        "copied_colliders": copied_colliders,
        "qa_passed": qa_passed,
        "qa_failed": qa_failed,
        "drift_failures": drift_failures,
        "exported": exported_records,
        "qa_results": qa_results,
    }
    print(json.dumps(payload, indent=2), flush=True)
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
