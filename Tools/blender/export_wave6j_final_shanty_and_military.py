#!/usr/bin/env python3
"""Exports all 102 Wave 6J AAA Tier-3 Nanite Architectural Assets across the Final 4 Active Kits
on AWS GPU Blender 5.2.1 — bringing 100.0% of ALL active non-natural modular building & prop kits
in SpaceGame to AAA Tier-3 Nanite quality!

`Tools/blender/export_wave6j_final_shanty_and_military.py`

Exports into a temporary staging folder and copies ONLY the upgraded visual `.glb` (and matching
`_c.glb` collision) files into their canonical `SourceAssets/generated/loc_kit/<kit>/` locations
so existing manifests and untouched assets are never clobbered.

Wave 6J Upgraded Assets (102 total — 100% AAA Tier-3):
  - shanty_modular (`shanty_components.py`):      32/32 `fs_*` parts + 32 `_c.glb` colliders
  - shanty_v2      (`shanty_v2_components.py`):   26/26 `sh2_*` parts + 26 `_c.glb` colliders
  - military_v3    (`military_v3_components.py`): 26/26 `mc3_*` parts + 26 `_c.glb` colliders
  - military_v4_5  (`military_v4_5_composer.py`): 18/18 hero megastructures & garrisons

Usage (ALWAYS on AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave6j_final_shanty_and_military.py \\
    --sync-out SourceAssets/generated/loc_kit/shanty_modular \\
    --sync-out SourceAssets/generated/loc_kit/shanty_v2 \\
    --sync-out SourceAssets/generated/loc_kit/military_v3 \\
    --sync-out SourceAssets/generated/loc_kit/military_v4_5

Optional Blender script flags (passed after `--`):
  --dry-run                                    Print planned exports & baseline footprints without bpy
  --kit shanty_modular military_v4_5 ...       Filter by one or more Wave 6J kit names
  --parts fs_wall_arch_door_4m ...             Export a subset of Wave 6J part IDs
  --qa-json /path/to/wave6j_qa_report.json     Write full tier3_qa_gate + footprint drift report
  --contact-sheet /path/to/wave6j_sheet.jpg    Render 4-view Cycles OptiX contact sheet (<450 KB)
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
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import tier3_qa_gate as qa  # noqa: E402

try:
    import bpy as _bpy_probe  # type: ignore[import-not-found]
except ImportError:
    _bpy_probe = None

WAVE6J_KIT_DIRS: tuple[str, ...] = (
    "shanty_modular",
    "shanty_v2",
    "military_v3",
    "military_v4_5",
)

# Canonical Wave 6J Manifest: (kit_dir, part_id, has_collider)
WAVE6J_MANIFEST: tuple[tuple[str, str, bool], ...] = (
    # ------------------------------------------------------------------
    # 1. shanty_modular (`shanty_components.py` — 32/32 active parts)
    # ------------------------------------------------------------------
    ("shanty_modular", "fs_awning_canopy_4m", True),
    ("shanty_modular", "fs_bazaar_plaza_tile_8m", True),
    ("shanty_modular", "fs_comms_dish_scrap", True),
    ("shanty_modular", "fs_corner_buttress_4m", True),
    ("shanty_modular", "fs_courtyard_arch_8m", True),
    ("shanty_modular", "fs_crate_cluster_a", True),
    ("shanty_modular", "fs_curved_bay_4m", True),
    ("shanty_modular", "fs_foundation_skirt_4m", True),
    ("shanty_modular", "fs_fuel_skid_hose", True),
    ("shanty_modular", "fs_int_arch_partition_4m", True),
    ("shanty_modular", "fs_int_bar_counter_4m", True),
    ("shanty_modular", "fs_int_blast_door_frame_4m", True),
    ("shanty_modular", "fs_int_booth_alcove_4m", True),
    ("shanty_modular", "fs_int_floor_4m", True),
    ("shanty_modular", "fs_int_stair_flight_4m", True),
    ("shanty_modular", "fs_int_vault_ceiling_4m", True),
    ("shanty_modular", "fs_int_workbench_tech_4m", True),
    ("shanty_modular", "fs_junk_generator", True),
    ("shanty_modular", "fs_market_stall_4m", True),
    ("shanty_modular", "fs_moisture_vaporator", True),
    ("shanty_modular", "fs_pad_blast_wall_4m", True),
    ("shanty_modular", "fs_pipe_gantry_4m", True),
    ("shanty_modular", "fs_roof_corrugated_shed_4m", True),
    ("shanty_modular", "fs_roof_dome_4m", True),
    ("shanty_modular", "fs_roof_terrace_4m", True),
    ("shanty_modular", "fs_starport_pad_12m", True),
    ("shanty_modular", "fs_street_lantern_post", True),
    ("shanty_modular", "fs_wall_adobe_4m", True),
    ("shanty_modular", "fs_wall_arch_door_4m", True),
    ("shanty_modular", "fs_wall_corrugated_4m", True),
    ("shanty_modular", "fs_wall_window_shutter_4m", True),
    ("shanty_modular", "fs_water_cistern_tank", True),
    # ------------------------------------------------------------------
    # 2. shanty_v2 (`shanty_v2_components.py` — 26/26 active parts)
    # ------------------------------------------------------------------
    ("shanty_v2", "sh2_terrace_foundation_8m", True),
    ("shanty_v2", "sh2_hull_adobe_wall_4m", True),
    ("shanty_v2", "sh2_hull_arch_portal_4m", True),
    ("shanty_v2", "sh2_cantilever_balcony_wall_4m", True),
    ("shanty_v2", "sh2_salvage_nacelle_bay_8m", True),
    ("shanty_v2", "sh2_corrugated_patch_wall_4m", True),
    ("shanty_v2", "sh2_stair_terrace_flight_4m", True),
    ("shanty_v2", "sh2_salvage_rib_gate_8m", True),
    ("shanty_v2", "sh2_atmo_condenser_spire_32m", True),
    ("shanty_v2", "sh2_rusted_skybridge_8m", True),
    ("shanty_v2", "sh2_salvage_dome_roof_4m", True),
    ("shanty_v2", "sh2_corrugated_cantilever_roof_8m", True),
    ("shanty_v2", "sh2_multilayer_catenary_canopy_8m", True),
    ("shanty_v2", "sh2_starport_pad_24m", True),
    ("shanty_v2", "sh2_int_hull_vault_ceiling_4m", True),
    ("shanty_v2", "sh2_int_floor_grate_deck_4m", True),
    ("shanty_v2", "sh2_int_cantina_bar_4m", True),
    ("shanty_v2", "sh2_int_smuggler_booth_4m", True),
    ("shanty_v2", "sh2_int_holo_bounty_jukebox", True),
    ("shanty_v2", "sh2_int_gantry_thruster_hoist", True),
    ("shanty_v2", "sh2_int_repair_workbench_4m", True),
    ("shanty_v2", "sh2_bazaar_salvage_stall_4m", True),
    ("shanty_v2", "sh2_holo_banner_pylon", True),
    ("shanty_v2", "sh2_salvage_power_skid", True),
    ("shanty_v2", "sh2_moisture_cistern_cluster", True),
    ("shanty_v2", "sh2_scrap_cargo_stack", True),
    # ------------------------------------------------------------------
    # 3. military_v3 (`military_v3_components.py` — 26/26 active parts)
    # ------------------------------------------------------------------
    ("military_v3", "mc3_viaduct_pier_60m", True),
    ("military_v3", "mc3_cantilever_deck_16m", True),
    ("military_v3", "mc3_cantilever_nose_16m", True),
    ("military_v3", "mc3_capital_pad_24m", True),
    ("military_v3", "mc3_hangar_trench_arch_24m", True),
    ("military_v3", "mc3_hangar_roof_truss_24m", True),
    ("military_v3", "mc3_control_monolith_48m", True),
    ("military_v3", "mc3_garrison_block_16m", True),
    ("military_v3", "mc3_angled_hangar_bay_24m", True),
    ("military_v3", "mc3_armored_skybridge_16m", True),
    ("military_v3", "mc3_laser_approach_emitter", True),
    ("military_v3", "mc3_skybeam_emitter_tower", True),
    ("military_v3", "mc3_orbital_railgun_turret", True),
    ("military_v3", "mc3_fuel_coolant_farm_16m", True),
    ("military_v3", "mc3_blast_deflector_16m", True),
    ("military_v3", "mc3_deck_gantry_flood_mast", True),
    ("military_v3", "mc3_int_hangar_vault_rib_16m", True),
    ("military_v3", "mc3_int_hangar_wall_8m", True),
    ("military_v3", "mc3_int_blast_gate_16m", True),
    ("military_v3", "mc3_int_catwalk_stair_8m", True),
    ("military_v3", "mc3_int_deck_floor_8m", True),
    ("military_v3", "mc3_int_cove_ceiling_8m", True),
    ("military_v3", "mc3_int_warroom_viewport_8m", True),
    ("military_v3", "mc3_int_fleet_holo_table", True),
    ("military_v3", "mc3_int_tactical_console", True),
    ("military_v3", "mc3_int_armory_corridor_4m", True),
    # ------------------------------------------------------------------
    # 4. military_v4_5 (`military_v4_5_composer.py` — 18/18 hero builds)
    # ------------------------------------------------------------------
    ("military_v4_5", "m45_single_wide_carrier_arm_144m", False),
    ("military_v4_5", "m45_single_wide_carrier_arm_84m", False),
    ("military_v4_5", "m45_double_wide_carrier_arm_144m", False),
    ("military_v4_5", "m45_viaduct_pier_64m", False),
    ("military_v4_5", "m45_pier_bent_tie_32m", False),
    ("military_v4_5", "m45_grand_bastion_monolith_320m", False),
    ("military_v4_5", "m45_grand_upper_citadel_220m", False),
    ("military_v4_5", "m45_command_monolith_56m", False),
    ("military_v4_5", "m45_garrison_control_tower_32m", False),
    ("military_v4_5", "m45_squadron_hangar_34m", False),
    ("military_v4_5", "m45_outpost_command_bunker", False),
    ("military_v4_5", "m45_garrison_hangar_monolith", False),
    ("military_v4_5", "m45_outpost_barricade_16m", False),
    ("military_v4_5", "m4_hangar_trench_cowl_64m", False),
    ("military_v4_5", "m4_carrier_deck_32m", False),
    ("military_v4_5", "m4_carrier_prow_32m", False),
    ("military_v4_5", "m4_skyvault_bridge_48m", False),
    ("military_v4_5", "m4_orbital_railgun_barbette", False),
)

WAVE6J_PART_IDS: tuple[str, ...] = tuple(row[1] for row in WAVE6J_MANIFEST)

# Representative 4-hero contact sheet picks spanning all 4 Wave 6J kits!
CONTACT_SHEET_PREFERRED_HEROES: tuple[str, ...] = (
    "fs_wall_arch_door_4m",
    "sh2_hull_arch_portal_4m",
    "mc3_garrison_block_16m",
    "m45_outpost_command_bunker",
)

MANIFEST_FILENAMES: dict[str, str] = {
    "shanty_modular": "shanty_components.json",
    "shanty_v2": "shanty_v2_components.json",
    "military_v3": "military_v3_components.json",
    "military_v4_5": "military_v4_5_hero_manifest.json",
}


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
            "Export & QA-validate Wave 6J Tier-3 Final Shanty & Military Architectural Kits (102 parts)."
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
        choices=WAVE6J_KIT_DIRS,
        default=None,
        help="Optional kit filter: one or more of shanty_modular, shanty_v2, military_v3, military_v4_5.",
    )
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of Wave 6J part IDs to export.")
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
        help="Max allowed AABB size drift %% vs canonical baseline manifest & live GLB bounds (default: 3.0).",
    )
    parser.add_argument("--no-strict-glass", action="store_true", help="Disable strict raw *_glass rejection.")
    return parser.parse_args(raw)


def load_baseline_footprints(project_root: Path = PROJECT) -> dict[str, dict[str, Any]]:
    """Loads baseline size_m & bounds_min/max from canonical manifests + live on-disk GLBs."""
    baselines: dict[str, dict[str, Any]] = {}
    for kit_dir, mf_name in MANIFEST_FILENAMES.items():
        mpath = project_root / "SourceAssets" / "generated" / "loc_kit" / kit_dir / mf_name
        if not mpath.exists():
            continue
        data = json.loads(mpath.read_text(encoding="utf-8"))
        raw_entries = data.get("components") or data.get("parts") or data.get("heroes") or data.get("modules") or []
        entries_iter = (
            [{"name": k, **v} for k, v in raw_entries.items() if isinstance(v, dict)]
            if isinstance(raw_entries, dict)
            else [e for e in raw_entries if isinstance(e, dict)]
        )
        for mod in entries_iter:
            mid = mod.get("name") or mod.get("id")
            if not mid:
                continue
            bmin = mod.get("bounds_min")
            bmax = mod.get("bounds_max")
            size_m = mod.get("size") or mod.get("size_m")
            if size_m is None and bmin and bmax:
                size_m = [round(float(bmax[i]) - float(bmin[i]), 4) for i in range(3)]
            if size_m:
                baselines[mid] = {
                    "kit": kit_dir,
                    "size_m": [float(v) for v in size_m],
                    "bounds_min": [float(v) for v in (bmin or [0.0, 0.0, 0.0])],
                    "bounds_max": [float(v) for v in (bmax or [0.0, 0.0, 0.0])],
                    "baseline_tris": int(mod.get("triangles", mod.get("tris", 0))),
                }
    # Authoritative live on-disk GLB bounds supersede legacy manifest entries
    for kit_dir, part_id, _has_col in WAVE6J_MANIFEST:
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
    return baselines


def check_footprint_drift(
    part_id: str,
    actual_size: list[float],
    baselines: dict[str, dict[str, Any]],
    max_drift_pct: float = 3.0,
) -> dict[str, Any]:
    """Checks X/Y/Z AABB footprint preservation (<= max_drift_pct) against baseline bounds."""
    base = baselines.get(part_id)
    if base is None:
        return {"checked": False, "passed": True, "max_drift_pct": 0.0, "axis_drift_pct": {}}

    ref_size = base["size_m"]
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
    }


def _export_kit_batch(
    kit_dir: str,
    part_ids: list[str],
    stage_dir: str,
) -> dict[str, dict[str, Any]]:
    """Builds and exports a Wave 6J kit batch into `stage_dir`, returning `{part_id: meta_dict}`."""
    os.makedirs(stage_dir, exist_ok=True)
    import bpy
    from loc_kit.geom import clear_scene, export_glb

    out_meta: dict[str, dict[str, Any]] = {}

    if kit_dir == "shanty_modular":
        from loc_kit import shanty_components as sh1

        for pid in part_ids:
            clear_scene()
            vis_obj, col_obj, _sockets = sh1.build_shanty_component(pid, theme_id="kharis_mos_karran")
            export_glb(vis_obj, os.path.join(stage_dir, f"{pid}.glb"))
            has_col = col_obj is not None
            if has_col:
                export_glb(col_obj, os.path.join(stage_dir, f"{pid}_c.glb"))
            mesh = vis_obj.data
            mesh.calc_loop_triangles()
            xs = [v.co.x for v in mesh.vertices] or [0.0]
            ys = [v.co.y for v in mesh.vertices] or [0.0]
            zs = [v.co.z for v in mesh.vertices] or [0.0]
            out_meta[pid] = {
                "tris": len(mesh.loop_triangles),
                "size_m": [round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4), round(max(zs) - min(zs), 4)],
                "z_min": round(min(zs), 4),
                "has_collider": has_col,
            }
        return out_meta

    if kit_dir == "shanty_v2":
        from loc_kit import shanty_v2_components as sh2

        for pid in part_ids:
            clear_scene()
            vis_obj, col_obj, meta = sh2.build_sh2_component(pid, biome="kharis")
            export_glb(vis_obj, os.path.join(stage_dir, f"{pid}.glb"))
            export_glb(col_obj, os.path.join(stage_dir, f"{pid}_c.glb"))
            bmin, bmax = meta["bounds_min"], meta["bounds_max"]
            out_meta[pid] = {
                "tris": int(meta["triangles"]),
                "size_m": [round(float(bmax[i]) - float(bmin[i]), 4) for i in range(3)],
                "z_min": round(float(bmin[2]), 4),
                "has_collider": True,
            }
        return out_meta

    if kit_dir == "military_v3":
        from loc_kit import military_v3_components as mc3

        mc3.ensure_military_v3_ui_textures()
        for pid in part_ids:
            clear_scene()
            vis_obj, col_obj, meta = mc3.build_component(pid, biome="vesper")
            export_glb(vis_obj, os.path.join(stage_dir, f"{pid}.glb"))
            has_col = col_obj is not None
            if has_col:
                export_glb(col_obj, os.path.join(stage_dir, f"{pid}_c.glb"))
            bmin, bmax = meta["bounds_min"], meta["bounds_max"]
            out_meta[pid] = {
                "tris": int(meta["tris"]),
                "size_m": [round(float(bmax[i]) - float(bmin[i]), 4) for i in range(3)],
                "z_min": round(float(bmin[2]), 4),
                "has_collider": has_col,
            }
        return out_meta

    if kit_dir == "military_v4_5":
        from loc_kit import micro_kit as mk
        from loc_kit import military_v4_5_composer as m45
        from loc_kit import preview_arden_v35_hero_megastructures as ard

        clear_scene()
        mats = ard.build_arden_mil45_palette_v35()
        cache = m45.build_mil45_cache(mats, export_dir=None)
        for pid in part_ids:
            mesh = cache[pid]
            tmp_obj = bpy.data.objects.new(pid, mesh)
            bpy.context.scene.collection.objects.link(tmp_obj)
            export_glb(tmp_obj, os.path.join(stage_dir, f"{pid}.glb"))
            bpy.data.objects.remove(tmp_obj, do_unlink=True)
            tris = mk._mesh_tri_count(mesh)
            bmin, bmax = mk._mesh_bounds(mesh)
            out_meta[pid] = {
                "tris": int(tris),
                "size_m": [round(float(bmax[i]) - float(bmin[i]), 4) for i in range(3)],
                "z_min": round(float(bmin[2]), 4),
                "has_collider": False,
            }
        return out_meta

    raise ValueError(f"Unknown Wave 6J kit_dir: {kit_dir}")


def _pick_contact_sheet_glbs(
    exported_records: list[dict[str, Any]],
    exported_glbs: list[Path],
) -> list[Path]:
    """Selects up to 4 representative hero GLBs spanning all 4 Wave 6J kits."""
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

    wanted_kits = set(args.kit) if args.kit else set(WAVE6J_KIT_DIRS)
    wanted_parts = set(args.parts) if args.parts else set(WAVE6J_PART_IDS)
    targets = [
        row for row in WAVE6J_MANIFEST
        if row[0] in wanted_kits and row[1] in wanted_parts
    ]
    if not targets:
        raise ValueError(f"No matching Wave 6J parts for --kit={args.kit} --parts={args.parts}")

    by_kit: dict[str, list[tuple[str, bool]]] = {}
    for kit_dir, part_id, has_col in targets:
        by_kit.setdefault(kit_dir, []).append((part_id, has_col))

    if args.dry_run:
        planned = []
        for kit_dir, part_id, has_col in targets:
            base = baselines.get(part_id)
            planned.append({
                "kit": kit_dir,
                "part_id": part_id,
                "has_collider": has_col,
                "dst_glb": f"SourceAssets/generated/loc_kit/{kit_dir}/{part_id}.glb",
                "dst_col_glb": f"SourceAssets/generated/loc_kit/{kit_dir}/{part_id}_c.glb" if has_col else None,
                "baseline_size_m": base["size_m"] if base else None,
                "baseline_z_min": base["bounds_min"][2] if base else None,
                "baseline_tris": base["baseline_tris"] if base else None,
            })
        payload = {
            "ok": True,
            "dry_run": True,
            "total_planned": len(planned),
            "kits": {k: len(v) for k, v in by_kit.items()},
            "colliders_planned": sum(1 for row in targets if row[2]),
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
    drift_failures: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="wave6j_tier3_final_") as tmp_root:
        for kit_dir, kit_rows in by_kit.items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            part_ids = [r[0] for r in kit_rows]
            col_lookup = {r[0]: r[1] for r in kit_rows}

            stage_dir = os.path.join(tmp_root, kit_dir)
            batch_meta = _export_kit_batch(kit_dir, part_ids, stage_dir)

            dst_dir = PROJECT / "SourceAssets" / "generated" / "loc_kit" / kit_dir
            dst_dir.mkdir(parents=True, exist_ok=True)
            for pid in part_ids:
                src_glb = Path(stage_dir) / f"{pid}.glb"
                dst_glb = dst_dir / f"{pid}.glb"
                shutil.copy2(src_glb, dst_glb)
                exported_glbs.append(dst_glb)

                col_rel = None
                if col_lookup[pid]:
                    src_col = Path(stage_dir) / f"{pid}_c.glb"
                    if src_col.exists():
                        dst_col = dst_dir / f"{pid}_c.glb"
                        shutil.copy2(src_col, dst_col)
                        col_rel = str(dst_col.relative_to(PROJECT))

                m = batch_meta[pid]
                drift = check_footprint_drift(pid, m["size_m"], baselines, max_drift_pct=args.max_drift_pct)
                if not drift["passed"]:
                    drift_failures.append({"part_id": pid, **drift})
                rec = {
                    "kit": kit_dir,
                    "part_id": pid,
                    "glb": str(dst_glb.relative_to(PROJECT)),
                    "col_glb": col_rel,
                    "bytes": dst_glb.stat().st_size,
                    "tris": m["tris"],
                    "size_m": m["size_m"],
                    "z_min": m["z_min"],
                    "footprint_drift": drift,
                }
                exported_records.append(rec)
                print(
                    f"[Wave6JExport] {pid:36s} | {m['tris']:7,d} tris | "
                    f"size={m['size_m']} | drift={drift['max_drift_pct']:.2f}% | {rec['bytes']:,d} bytes",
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
        print(f"[Wave6JExport] Contact sheet -> {args.contact_sheet} ({sheet_bytes:,d} bytes)", flush=True)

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
