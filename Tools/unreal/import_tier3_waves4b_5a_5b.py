#!/usr/bin/env python3
"""Unified Batch Nanite UE 5.8 Importer for all 84 upgraded Tier-3 Wave 4B (24), Wave 5A (24)
& Wave 5B (36) GLB assets.

`Tools/unreal/import_tier3_waves4b_5a_5b.py`

Waves & Kits Covered (84 unique upgraded Tier-3 parts):
  - Wave 4B (24 assets):
      * micro_kit_variants          (6) -> /Game/Art/Modular/MicroKitVariantsW1
      * micro_kit_variants_w2       (6) -> /Game/Art/Modular/MicroKitVariantsW2
      * urban_street_kit            (6) -> /Game/Art/Modular/urban_street_kit
      * groundworks_kit             (6) -> /Game/Art/Modular/groundworks_kit
  - Wave 5A (24 assets):
      * arden_outpost_v1            (6) -> /Game/Art/Modular/arden_outpost_v1
      * cargo_hub_v1                (6) -> /Game/Art/Modular/cargo_hub_v1
      * refinery_v3                 (6) -> /Game/Art/Modular/refinery_v3
      * starport_town_v2            (6) -> /Game/Art/Modular/starport_town_v2
  - Wave 5B (36 assets):
      * city_diversity_interiors_kit    (4)  -> /Game/Art/Modular/city_diversity_interiors_kit
      * city_diversity_interiors_kit_w2 (4)  -> /Game/Art/Modular/city_diversity_interiors_kit_w2
      * city_diversity_interiors_kit_w3 (4)  -> /Game/Art/Modular/city_diversity_interiors_kit_w3
      * ship_kits/exterior_paneling_kit (24) -> /Game/Art/Ships/Kits/ExteriorPaneling

Guarantees:
  - Uses canonical `import_modular_kits._import_kit_ue(..., force=True)` multi-material + Nanite pipeline.
  - Skips any GLB not yet on disk cleanly with a log warning rather than crashing.
  - Restores full kit UE manifests after subset re-import so non-upgraded parts remain registered.
  - Enforces ZERO translucent glass slots on any imported Nanite mesh (remapping to `MI_PBR_ArchGlass_CurtainWall`).
  - Emits `[script] done` at completion.

Usage (AWS GPU Unreal Editor 5.8.4):
  python3 Tools/cloud_ue.py script Tools/unreal/import_tier3_waves4b_5a_5b.py
  python3 Tools/cloud_ue.py script Tools/unreal/import_tier3_waves4b_5a_5b.py --env SPACEGAME_IMPORT_WAVE=4b
  UnrealEditor-Cmd ... -ExecutePythonScript="Tools/unreal/import_tier3_waves4b_5a_5b.py --wave 5b"

Offline Dry-Run (no Unreal Editor required):
  python3 Tools/unreal/import_tier3_waves4b_5a_5b.py --wave all --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    import unreal
except ImportError:
    unreal = None

# ---------------------------------------------------------------------------
# Canonical Target Part IDs (exact parity with export_wave4b/5a/5b exporters)
# ---------------------------------------------------------------------------

WAVE4B_PART_IDS: frozenset[str] = frozenset(
    {
        # micro_kit_variants (6)
        "mk_ballistic_window_4m__core_luxury",
        "mk_maint_balcony_4m__core_luxury",
        "mk_int_bulkhead_frame__core_luxury",
        "mk_armor_panel_4m__core_luxury",
        "mk_floodlight_bank__core_luxury",
        "mk_comms_dish_assembly__core_luxury",
        # micro_kit_variants_w2 (6)
        "mk_hvac_louver_bay_4m__frontier_salvage",
        "mk_stair_flight_4m__core_luxury",
        "mk_corner_bumper_4m__core_luxury",
        "mk_catwalk_grate_4m__core_luxury",
        "mk_int_holo_pedestal__core_luxury",
        "mk_int_ergo_chair__industrial_heavy",
        # urban_street_kit (6)
        "urb_side_street_24m",
        "urb_dense_midrise_row_48m",
        "urb_shopfront_arcade_24m",
        "urb_courtyard_block_48m",
        "urb_commercial_galleria_48m",
        "urb_back_alley_16m",
        # groundworks_kit (6)
        "gw_retaining_embankment_wall_16m",
        "gw_concrete_terrace_pad_12m",
        "gw_access_ramp_12m",
        "gw_metal_walkway_deck_8m",
        "gw_industrial_deckway_16m",
        "gw_perimeter_security_fence_12m",
    }
)

WAVE5A_PART_IDS: frozenset[str] = frozenset(
    {
        # arden_outpost_v1 (6)
        "ard_field_supply_depot_16m",
        "ard_atmo_sensor_spire_34m",
        "ard_crew_habitat_terrace_18m",
        "ard_cliff_starport_apron_28m",
        "ard_cantilever_biolab_interior_24m",
        "ard_cantilever_research_pavilion_32m",
        # cargo_hub_v1 (6)
        "cg1_automated_container_vault_44m",
        "cg1_intermodal_magrail_viaduct_48m",
        "cg1_cantilever_port_crane_48m",
        "cg1_freight_dispatch_tower_38m",
        "cg1_iso_freight_pod_cluster_16m",
        "cg1_customs_inspection_arch_28m",
        # refinery_v3 (6)
        "rf3_smelter_bastion_96m",
        "rf3_cryo_tank_monolith_32m",
        "rf3_ore_conveyor_viaduct_48m",
        "rf3_cargo_pad_apron_36m",
        "rf3_straddle_gantry_crane_42m",
        "rf3_frontier_drill_outpost_core_28m",
        # starport_town_v2 (6)
        "st2_arcade_townhouse_wide_20m",
        "st2_street_skybridge_arcade_16m",
        "st2_arcade_townhouse_narrow_12m",
        "st2_cargo_customs_warehouse_28m",
        "st2_trade_guildhall_32m",
        "st2_perimeter_gatehouse_24m",
    }
)

WAVE5B_PART_IDS: frozenset[str] = frozenset(
    {
        # city_diversity_interiors_kit (4)
        "cdi_interior_city_cantina_bar_16m",
        "cdi_interior_apartment_lobby_stairs_16m",
        "cdi_interior_industrial_dive_diner_16m",
        "cdi_interior_tech_market_shop_16m",
        # city_diversity_interiors_kit_w2 (4)
        "cdi2_interior_luxury_hotel_lobby_20m",
        "cdi2_interior_ship_parts_garage_20m",
        "cdi2_interior_bounty_armory_guild_16m",
        "cdi2_interior_starport_customs_lounge_24m",
        # city_diversity_interiors_kit_w3 (4)
        "cdi3_interior_walkin_apartment_block_18m",
        "cdi3_interior_starport_observation_lounge_24m",
        "cdi3_interior_blackmarket_smuggler_den_18m",
        "cdi3_interior_corner_cafe_bakery_16m",
        # ship_kits/exterior_paneling_kit (24)
        "sc_ext_truss_cutout_bay_4m",
        "sc_ext_dorsal_pipe_trench_4m",
        "sc_ext_cooling_slit_trench_4m",
        "sc_ext_armor_notch_rib_3m",
        "sc_ext_service_bay_hatch_2m",
        "sc_ext_ventral_manifold_bay_3m",
        "sc_ext_stepped_glacis_plate_4m",
        "sc_ext_chine_edge_rib_4m",
        "sc_ext_spine_fairing_ridge_4m",
        "sc_ext_intake_louver_cheek_3m",
        "sc_ext_wing_flap_actuator_2m",
        "sc_ext_hull_bumper_strake_3m",
        "sc_ext_rcs_quad_cluster_1m",
        "sc_ext_rcs_linear_bank_2m",
        "sc_ext_comms_needle_array_3m",
        "sc_ext_phased_radar_plate_2m",
        "sc_ext_optical_sensor_blister_1m",
        "sc_ext_slit_nav_light_amber_1m",
        "sc_ext_slit_nav_light_red_green_1m",
        "sc_ext_dorsal_floodlight_pod_1m",
        "sc_ext_chaff_flare_dispenser_1m",
        "sc_ext_hardpoint_recess_collar_2m",
        "sc_ext_cargo_tie_hoist_lug_1m",
        "sc_ext_vent_exhaust_grille_2m",
    }
)

WAVE_PART_SETS: dict[str, frozenset[str]] = {
    "4b": WAVE4B_PART_IDS,
    "5a": WAVE5A_PART_IDS,
    "5b": WAVE5B_PART_IDS,
}

ALL_TARGET_PART_IDS: frozenset[str] = WAVE4B_PART_IDS | WAVE5A_PART_IDS | WAVE5B_PART_IDS

WAVE_CHOICES: tuple[str, ...] = ("4b", "5a", "5b", "all")

MI_ARCH_GLASS_CURTAINWALL_PATH = "/Game/Materials/PBR/Instances/MI_PBR_ArchGlass_CurtainWall"


def _log(msg: str) -> None:
    if unreal is not None:
        unreal.log(msg)
    else:
        print(msg, flush=True)


def _log_warning(msg: str) -> None:
    if unreal is not None:
        unreal.log_warning(msg)
    else:
        print(f"WARNING: {msg}", flush=True)


def resolve_target_part_ids(wave: str) -> frozenset[str]:
    """Returns the canonical frozenset of Tier-3 part IDs for `--wave 4b|5a|5b|all`."""
    norm = wave.strip().lower()
    if norm == "all":
        return ALL_TARGET_PART_IDS
    if norm in WAVE_PART_SETS:
        return WAVE_PART_SETS[norm]
    raise ValueError(f"Unsupported wave '{wave}'. Expected one of: {', '.join(WAVE_CHOICES)}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    raw = list(sys.argv[1:] if argv is None else argv)
    env_wave = os.environ.get("SPACEGAME_IMPORT_WAVE", "all").strip().lower()
    default_wave = env_wave if env_wave in WAVE_CHOICES else "all"

    parser = argparse.ArgumentParser(
        description="Unified UE 5.8 Nanite importer for Tier-3 Waves 4B (24), 5A (24) & 5B (36) GLBs."
    )
    parser.add_argument(
        "--wave",
        type=str.lower,
        choices=WAVE_CHOICES,
        default=default_wave,
        help="Wave selection to import: 4b, 5a, 5b, or all (default: all).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Verify registry resolution & on-disk GLB discovery without requiring Unreal Editor.",
    )
    args, _unknown = parser.parse_known_args(raw)
    return args


def _enforce_zero_translucent_glass(
    imported_mesh_paths: list[str],
    curtain_mi_path: str,
    translucent_mi_names: frozenset[str],
) -> int:
    """Remaps any translucent glass material slot on imported Nanite meshes to MI_PBR_ArchGlass_CurtainWall."""
    if unreal is None:
        return 0
    curtain_mi = unreal.EditorAssetLibrary.load_asset(curtain_mi_path)
    if curtain_mi is None:
        _log_warning(f"[Waves4B_5A_5BImport] Could not load opaque glass MI: {curtain_mi_path}")
        return 0

    remapped = 0
    for mesh_path in imported_mesh_paths:
        mesh = unreal.EditorAssetLibrary.load_asset(mesh_path)
        if not isinstance(mesh, unreal.StaticMesh):
            continue
        mats = mesh.get_editor_property("static_materials")
        changed = False
        for idx, sm in enumerate(mats):
            mi = sm.get_editor_property("material_interface")
            if mi is not None and mi.get_name() in translucent_mi_names:
                mesh.set_material(idx, curtain_mi)
                changed = True
                remapped += 1
        if changed:
            unreal.EditorAssetLibrary.save_asset(mesh_path, only_if_is_dirty=False)
    return remapped


def run_import(wave: str = "all", *, dry_run: bool = False) -> dict[str, Any]:
    """Imports upgraded Wave 4B/5A/5B GLBs into UE 5.8 via canonical `_import_kit_ue(..., force=True)`."""
    target_ids = resolve_target_part_ids(wave)
    if not dry_run and unreal is None:
        raise RuntimeError("Run import_tier3_waves4b_5a_5b.py inside Unreal Editor 5.8 Python (or pass --dry-run).")

    import import_modular_kits as imk

    reg = imk.load_registry()
    imported_kits: list[dict[str, Any]] = []
    skipped_missing: list[dict[str, str]] = []
    imported_mesh_paths: list[str] = []
    matched_registry_ids: set[str] = set()
    imported_total = 0

    for kit in reg.get("modular_kits", []):
        matching = [p for p in kit.get("parts", []) if p.get("id") in target_ids]
        if not matching:
            continue

        kit_id = str(kit.get("id") or kit.get("culture") or "")
        ue_folder = str(kit.get("ue_content_folder", ""))

        present_parts: list[dict[str, Any]] = []
        for part in matching:
            pid = str(part.get("id", ""))
            matched_registry_ids.add(pid)
            rel_glb = str(part.get("visual_glb", ""))
            vis_glb = (imk.PROJECT / rel_glb) if rel_glb else None
            if vis_glb is None or not vis_glb.is_file():
                _log_warning(
                    f"[Waves4B_5A_5BImport] Skipping GLB not yet on disk for {kit_id}/{pid}: {rel_glb or '<unset>'}"
                )
                skipped_missing.append({"kit": kit_id, "part_id": pid, "visual_glb": rel_glb})
                continue
            present_parts.append(part)

        if not present_parts:
            imported_kits.append(
                {
                    "kit": kit_id,
                    "ue_folder": ue_folder,
                    "requested": len(matching),
                    "on_disk": 0,
                    "imported": 0,
                }
            )
            continue

        if dry_run:
            _log(
                f"[Waves4B_5A_5BImport] [dry-run] Would import {len(present_parts)}/{len(matching)} "
                f"Tier-3 assets into {ue_folder} ({kit_id})"
            )
            for p in present_parts:
                imported_mesh_paths.append(f"{ue_folder}/SM_{p['id']}")
            imported_kits.append(
                {
                    "kit": kit_id,
                    "ue_folder": ue_folder,
                    "requested": len(matching),
                    "on_disk": len(present_parts),
                    "imported": len(present_parts),
                }
            )
            imported_total += len(present_parts)
        else:
            sub_kit = dict(kit)
            sub_kit["parts"] = present_parts
            _log(
                f"[Waves4B_5A_5BImport] Importing {len(present_parts)}/{len(matching)} "
                f"Tier-3 assets into {ue_folder} ({kit_id})..."
            )
            res = imk._import_kit_ue(sub_kit, fallback_pct=imk.DEFAULT_NANITE_FALLBACK_PCT, force=True)
            # Restore full kit UE manifest so non-upgraded sibling parts remain intact in Content/Data/ModularKits/
            imk.write_kit_manifest_file(kit, fallback_pct=imk.DEFAULT_NANITE_FALLBACK_PCT)
            kit_imported = int(res.get("imported", 0))
            imported_total += kit_imported
            for p in present_parts:
                imported_mesh_paths.append(f"{ue_folder}/SM_{p['id']}")
            imported_kits.append(
                {
                    "kit": kit_id,
                    "ue_folder": ue_folder,
                    "requested": len(matching),
                    "on_disk": len(present_parts),
                    "imported": kit_imported,
                }
            )

    unmatched_in_registry = sorted(target_ids - matched_registry_ids)
    for pid in unmatched_in_registry:
        _log_warning(f"[Waves4B_5A_5BImport] Target part_id missing from modular_master_registry.json: {pid}")

    remapped_glass = 0
    if not dry_run:
        import polish_city_pbr_materials as pcpm

        curtain_path = getattr(pcpm, "MI_ARCH_GLASS_CURTAINWALL", MI_ARCH_GLASS_CURTAINWALL_PATH)
        translucent_names = getattr(
            pcpm,
            "TRANSLUCENT_GLASS_MI_NAMES",
            frozenset({"MI_Glass_Clear", "MI_PBR_Glass_Tinted"}),
        )
        remapped_glass = _enforce_zero_translucent_glass(imported_mesh_paths, curtain_path, translucent_names)

    summary = {
        "wave": wave.strip().lower(),
        "dry_run": dry_run,
        "target_count": len(target_ids),
        "imported": imported_total,
        "skipped_missing_count": len(skipped_missing),
        "skipped_missing": skipped_missing,
        "unmatched_in_registry": unmatched_in_registry,
        "remapped_glass": remapped_glass,
        "kits": imported_kits,
    }
    _log(
        f"[Waves4B_5A_5BImport] Complete: wave={summary['wave']}, imported={imported_total}/{len(target_ids)}, "
        f"skipped_missing={len(skipped_missing)}, remapped_glass={remapped_glass}, "
        f"kits={json.dumps(imported_kits)}"
    )
    _log("[script] done")
    return summary


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    run_import(wave=args.wave, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
