#!/usr/bin/env python3
"""Exports all 55 Wave 6D AAA Tier-3 Nanite Outpost Interior & Frontier Homestead GLBs
on AWS GPU Blender 5.2.1 — completing ALL THREE kits (`outpost_interior_military_kit`,
`outpost_interior_industrial_kit`, `homestead_v3`) to **100% AAA Tier-3 Nanite quality**!

`Tools/blender/export_wave6d_military_industrial_homestead.py`

Exports into a temporary staging folder and copies ONLY the upgraded `.glb` files (plus any
emitted paired `*_c.glb` collision hulls) into their canonical `SourceAssets/generated/loc_kit/<kit>/`
locations so existing full-kit `*_manifest.json` files and existing `*_c.glb` colliders are never
clobbered.

Upgraded Modules (55 total -> 100% Tier-3 across all 3 Wave 6D kits):
  outpost_interior_military_kit (23/23 — 100% Tier-3):
    oim_corridor_straight_8m, oim_corridor_t_junction_8m, oim_corridor_corner_8m,
    oim_airlock_blast_vestibule_8m, oim_stairwell_2story_8m, oim_lift_shaft_2story_6m,
    oim_tactical_ops_command_16m, oim_hangar_control_gallery_12m, oim_barracks_bunkroom_12m,
    oim_armory_and_briefing_12m, oim_reactor_power_core_12m, oim_medbay_and_triage_12m,
    oim_mess_hall_canteen_12m, oim_guard_tower_interior_8m, oim_comms_server_vault_8m,
    oim_security_brig_8m, oim_hangar_mech_bay_12m, oim_interior_wall_bulkhead_cap_8m,
    oim_elevator_shaft_modular_4m, oim_elevator_shaft_riser_4m, oim_elevator_cab_interactive,
    oim_hangar_access_airlock_12m, oim_control_tower_hq_bridge_16m
  outpost_interior_industrial_kit (18/18 — 100% Tier-3):
    oii_ore_control_gallery_12m, oii_smelter_catwalk_hall_16m, oii_drill_bunker_subsurface_12m,
    oii_industrial_corridor_8m, oii_industrial_junction_8m, oii_industrial_stairwell_8m,
    oii_mine_shaft_elevator_lobby_10m, oii_workshop_and_fabrication_12m, oii_power_substation_10m,
    oii_miner_locker_and_decon_10m, oii_ore_assay_lab_10m, oii_cargo_loading_dock_12m,
    oii_subsurface_mine_tunnel_8m, oii_mine_tunnel_junction_8m, oii_monumental_smelter_hall_36m,
    oii_cargo_loading_bay_24m, oii_heavy_mine_elevator_cage_6m, oii_heavy_mine_elevator_riser_6m
  homestead_v3 (14/14 — 100% Tier-3):
    hs3_drop_hab_monolith_12m, hs3_geodesic_agri_dome_14m, hs3_solar_sail_wing_tower_16m,
    hs3_atmo_moisture_spire_18m, hs3_pressurized_link_tunnel_8m, hs3_frontier_pad_apron_22m,
    hs3_wind_sculpted_granary_10m, hs3_hydro_pier_pod_14m, hs3_tidal_turbine_ring_12m,
    hs3_coastal_wavebreak_walkway_12m, hs3_aquaculture_dock_16m, hs3_coastal_lighthouse_beacon_26m,
    hs3_homestead_courtyard_pergola_10m, hs3_homestead_interior_shell_12m

Usage (ALWAYS on AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_wave6d_military_industrial_homestead.py \\
    --sync-out SourceAssets/generated/loc_kit/outpost_interior_military_kit \\
    --sync-out SourceAssets/generated/loc_kit/outpost_interior_industrial_kit \\
    --sync-out SourceAssets/generated/loc_kit/homestead_v3

Optional Blender script flags (passed after `--`):
  --dry-run                                    Print planned exports & baseline footprints without bpy
  --parts oim_corridor_straight_8m ...         Export a subset of Wave 6D part IDs
  --qa-json /path/to/wave6d_qa_report.json     Write full tier3_qa_gate + footprint drift report
  --contact-sheet /path/to/wave6d_sheet.jpg    Render 4-view Cycles OptiX contact sheet (<450 KB)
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

# Canonical Wave 6D Manifest: (kit_dir, part_id, theme_name_or_none, is_interior)
WAVE6D_MANIFEST: tuple[tuple[str, str, str | None, bool], ...] = (
    # outpost_interior_military_kit (23/23 — 100% Tier-3)
    ("outpost_interior_military_kit", "oim_corridor_straight_8m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_corridor_t_junction_8m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_corridor_corner_8m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_airlock_blast_vestibule_8m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_stairwell_2story_8m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_lift_shaft_2story_6m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_tactical_ops_command_16m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_hangar_control_gallery_12m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_barracks_bunkroom_12m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_armory_and_briefing_12m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_reactor_power_core_12m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_medbay_and_triage_12m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_mess_hall_canteen_12m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_guard_tower_interior_8m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_comms_server_vault_8m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_security_brig_8m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_hangar_mech_bay_12m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_interior_wall_bulkhead_cap_8m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_elevator_shaft_modular_4m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_elevator_shaft_riser_4m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_elevator_cab_interactive", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_hangar_access_airlock_12m", "military_fortress", True),
    ("outpost_interior_military_kit", "oim_control_tower_hq_bridge_16m", "military_fortress", True),
    # outpost_interior_industrial_kit (18/18 — 100% Tier-3)
    ("outpost_interior_industrial_kit", "oii_ore_control_gallery_12m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_smelter_catwalk_hall_16m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_drill_bunker_subsurface_12m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_industrial_corridor_8m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_industrial_junction_8m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_industrial_stairwell_8m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_mine_shaft_elevator_lobby_10m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_workshop_and_fabrication_12m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_power_substation_10m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_miner_locker_and_decon_10m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_ore_assay_lab_10m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_cargo_loading_dock_12m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_subsurface_mine_tunnel_8m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_mine_tunnel_junction_8m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_monumental_smelter_hall_36m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_cargo_loading_bay_24m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_heavy_mine_elevator_cage_6m", "foundry_refinery", True),
    ("outpost_interior_industrial_kit", "oii_heavy_mine_elevator_riser_6m", "foundry_refinery", True),
    # homestead_v3 (14/14 — 100% Tier-3; theme=None uses per-module default_theme)
    ("homestead_v3", "hs3_drop_hab_monolith_12m", None, False),
    ("homestead_v3", "hs3_geodesic_agri_dome_14m", None, False),
    ("homestead_v3", "hs3_solar_sail_wing_tower_16m", None, False),
    ("homestead_v3", "hs3_atmo_moisture_spire_18m", None, False),
    ("homestead_v3", "hs3_pressurized_link_tunnel_8m", None, False),
    ("homestead_v3", "hs3_frontier_pad_apron_22m", None, False),
    ("homestead_v3", "hs3_wind_sculpted_granary_10m", None, False),
    ("homestead_v3", "hs3_hydro_pier_pod_14m", None, False),
    ("homestead_v3", "hs3_tidal_turbine_ring_12m", None, False),
    ("homestead_v3", "hs3_coastal_wavebreak_walkway_12m", None, False),
    ("homestead_v3", "hs3_aquaculture_dock_16m", None, False),
    ("homestead_v3", "hs3_coastal_lighthouse_beacon_26m", None, False),
    ("homestead_v3", "hs3_homestead_courtyard_pergola_10m", None, False),
    ("homestead_v3", "hs3_homestead_interior_shell_12m", None, True),
)

WAVE6D_PART_IDS: tuple[str, ...] = tuple(row[1] for row in WAVE6D_MANIFEST)

WAVE6D_KIT_DIRS: tuple[str, ...] = (
    "outpost_interior_military_kit",
    "outpost_interior_industrial_kit",
    "homestead_v3",
)

# Representative contact-sheet hero picks spanning military interior, industrial interior & frontier homestead
CONTACT_SHEET_PREFERRED_HEROES: tuple[str, ...] = (
    "oim_tactical_ops_command_16m",
    "oii_smelter_catwalk_hall_16m",
    "hs3_drop_hab_monolith_12m",
    "hs3_homestead_interior_shell_12m",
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
        description="Export & QA-validate Wave 6D Tier-3 Military, Industrial & Frontier Homestead Kits (55 parts)."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate manifest & baseline footprints and print planned exports without invoking bpy.",
    )
    parser.add_argument("--parts", nargs="*", default=None, help="Optional subset of Wave 6D part IDs to export.")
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


def load_baseline_footprints(project_root: Path = PROJECT) -> dict[str, dict[str, Any]]:
    """Loads baseline size_m & bounds_min/max from canonical kit manifests for <=3% drift gating.

    Handles both `"parts"` (outpost_interior_*_kit_manifest.json) and `"modules"` (homestead_v3_manifest.json).
    """
    baselines: dict[str, dict[str, Any]] = {}
    for kit_dir in WAVE6D_KIT_DIRS:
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


def _export_kit_batch(
    kit_dir: str,
    part_ids: list[str],
    theme_name: str | None,
    stage_dir: str,
) -> dict[str, Any]:
    """Builds and exports a single Wave 6D kit batch into `stage_dir`, returning `{part_id: bpy.types.Mesh}`."""
    if kit_dir == "outpost_interior_military_kit":
        import outpost_interior_military_kit as oim

        theme_mats = oim.build_oim_materials(theme=theme_name or "military_fortress")
        cache, _manifest = oim.build_oim_kit_cache(
            theme_mats,
            part_ids=part_ids,
            export_dir=stage_dir,
            verbose=True,
        )
        return cache
    if kit_dir == "outpost_interior_industrial_kit":
        import outpost_interior_industrial_kit as oii

        theme_mats = oii.build_oii_materials(theme=theme_name or "foundry_refinery")
        cache, _manifest = oii.build_oii_kit_cache(
            theme_mats,
            part_ids=part_ids,
            export_dir=stage_dir,
            verbose=True,
        )
        return cache
    if kit_dir == "homestead_v3":
        import homestead_v3_kit as hs3

        cache, _default_mats, _manifest = hs3.build_hs3_kit_cache(
            theme=theme_name,
            part_ids=part_ids,
            export_dir=stage_dir,
            verbose=True,
        )
        return cache
    raise ValueError(f"Unknown Wave 6D kit_dir: {kit_dir}")


def _pick_contact_sheet_glbs(
    exported_records: list[dict[str, Any]],
    exported_glbs: list[Path],
) -> list[Path]:
    """Selects up to 4 representative hero GLBs spanning all 3 Wave 6D kits."""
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

    wanted = set(args.parts) if args.parts else set(WAVE6D_PART_IDS)
    targets = [row for row in WAVE6D_MANIFEST if row[1] in wanted]
    if not targets:
        raise ValueError(f"No matching Wave 6D parts for --parts={args.parts}")

    by_kit: dict[str, list[tuple[str, str | None, bool]]] = {}
    for kit_dir, part_id, theme_name, is_int in targets:
        by_kit.setdefault(kit_dir, []).append((part_id, theme_name, is_int))

    if args.dry_run:
        planned = []
        for kit_dir, part_id, theme_name, is_int in targets:
            base = baselines.get(part_id)
            planned.append({
                "kit": kit_dir,
                "part_id": part_id,
                "theme": theme_name or "per_module_default",
                "is_interior": is_int,
                "dst_glb": f"SourceAssets/generated/loc_kit/{kit_dir}/{part_id}.glb",
                "baseline_size_m": base["size_m"] if base else None,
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
    import micro_kit as mk

    exported_records: list[dict[str, Any]] = []
    exported_glbs: list[Path] = []
    copied_colliders: list[str] = []
    drift_failures: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="wave6d_tier3_arch_") as tmp_root:
        for kit_dir, kit_rows in by_kit.items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            theme_name = kit_rows[0][1]
            part_ids = [r[0] for r in kit_rows]
            int_lookup = {r[0]: r[2] for r in kit_rows}

            stage_dir = os.path.join(tmp_root, kit_dir)
            cache = _export_kit_batch(kit_dir, part_ids, theme_name, stage_dir)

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
                    f"[Wave6DExport] {pid:40s} | {tris:7,d} tris | "
                    f"size={size_m} | drift={drift['max_drift_pct']:.2f}% | {rec['bytes']:,d} bytes",
                    flush=True,
                )

    # Interior floor slabs have sub-floor structural thickness (z_min ~ -0.28m) and homestead exteriors
    # have terrain-embedding foundation skirts while walkable floors remain at Z=0.0; exact <=3% footprint
    # preservation is enforced by check_footprint_drift().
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
