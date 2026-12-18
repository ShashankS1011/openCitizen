#!/usr/bin/env python3
"""Batch Nanite UE 5.8.4 importer for all 48 upgraded Wave 1B-1 (15), Wave 1B-2 (15) & Wave 4A (18) MicroKits.

Uses the canonical `import_modular_kits._import_kit_ue(..., force=True)` multi-material + Nanite pipeline
and guarantees zero translucent glass material slots on any imported Nanite mesh.

Usage (AWS GPU Unreal Editor 5.8.4):
  python3 Tools/cloud_ue.py script Tools/unreal/import_tier3_wave1_and_4a_microkits.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    import unreal
except ImportError:
    unreal = None

TARGET_PART_IDS: frozenset[str] = frozenset(
    {
        # Wave 1B-1 Exterior Streetscape / High-Society / Underworld (15)
        "mkst_cafe_bistro_patio_set_3m",
        "mkst_recessed_trench_drain_grate_4m",
        "mkst_tree_grate_planter_bed_4m",
        "mkst_solar_shade_pergola_6m",
        "mkst_neighborhood_holo_map_kiosk_3m",
        "mkst_tall_civic_streetlamp_7m",
        "mkst_terraced_flowerbed_divider_6m",
        "mkhs_sculpted_olive_tree_planter_3m",
        "mkhs_illuminated_arch_portal_4m",
        "mkhs_brass_wayfinding_monolith_3m",
        "mkhs_curved_brass_glass_balustrade_4m",
        "mku_corrugated_alley_awning_4m",
        "mku_oil_drum_spill_cluster_2m",
        "mku_metal_milk_crate_stack_1m",
        "mku_worn_holo_menu_board_2m",
        # Wave 1B-2 Interior & Civic Smart-Object Heroes (15)
        "mkf_padded_booth_table_4m",
        "mkf_tool_workbench_4m",
        "mkf_street_kiosk_counter_4m",
        "mkf_holo_bounty_jukebox",
        "mkf_crew_bunk_pod_4m",
        "mkl_fire_suppression_cabinet",
        "mkl_recycling_compactor_bin",
        "mkl_personal_workstation_desk",
        "mkl_vending_dispenser_unit",
        "mkl_holo_directory_kiosk",
        "mkl_lounge_sofa_curved",
        "mkl_atrium_planter_bench_4m",
        "mk_int_ergo_chair",
        "mk_int_wall_cabinet",
        "mk_int_tactical_console",
        # Wave 4A Hangar/Armory, Transit Systems & Vertical/Maritime (18)
        "mkh_ammo_magazine_crate_bank",
        "mkh_mobile_power_apu_cart",
        "mkh_welding_bot_arm_pedestal",
        "mkh_armor_workbench_station",
        "mkh_deployable_cover_barricade",
        "mkh_field_comms_uplink_case",
        "mktr_platform_bench_and_shelter_6m",
        "mktr_ticket_holo_kiosk_2m",
        "mktr_station_escalator_bank_8m",
        "mktr_magrail_power_collector_pylon_6m",
        "mktr_panoramic_turbolift_car_4m",
        "mktr_emergency_comm_pillar_2m",
        "mkvm_open_mezzanine_catwalk_6m",
        "mkvm_alley_crate_barrel_alcove_3m",
        "mkvm_enclosed_glass_skybridge_8m",
        "mkvm_narrow_alley_stair_flight_4m",
        "mkvm_dock_shore_power_pedestal_2m",
        "mkvm_armored_service_door_intercom_3m",
    }
)


def main() -> None:
    if unreal is None:
        raise RuntimeError("Run import_tier3_wave1_and_4a_microkits.py inside Unreal Editor 5.8 Python.")

    import import_modular_kits as imk
    import polish_city_pbr_materials as pcpm

    reg = imk.load_registry()
    imported_kits = []
    imported_total = 0

    for kit in reg.get("modular_kits", []):
        matching = [p for p in kit.get("parts", []) if p.get("id") in TARGET_PART_IDS]
        if not matching:
            continue
        sub_kit = dict(kit)
        sub_kit["parts"] = matching
        unreal.log(f"[Wave1_4AImport] Importing {len(matching)} Tier-3 props into {kit.get('ue_content_folder', '')}...")
        res = imk._import_kit_ue(sub_kit, fallback_pct=imk.DEFAULT_NANITE_FALLBACK_PCT, force=True)
        imported_kits.append({"kit": kit.get("id", kit.get("culture", "")), "count": len(matching), "imported": res.get("imported", 0)})
        imported_total += int(res.get("imported", 0))

    # Guarantee zero translucent glass on any imported Nanite mesh
    curtain_mi = unreal.EditorAssetLibrary.load_asset(pcpm.MI_ARCH_GLASS_CURTAINWALL)
    remapped_glass = 0
    if curtain_mi is not None:
        for kit in reg.get("modular_kits", []):
            ue_folder = kit.get("ue_content_folder", "")
            for p in kit.get("parts", []):
                pid = p.get("id", "")
                if pid not in TARGET_PART_IDS:
                    continue
                mesh_path = f"{ue_folder}/SM_{pid}"
                mesh = unreal.EditorAssetLibrary.load_asset(mesh_path)
                if not isinstance(mesh, unreal.StaticMesh):
                    continue
                mats = mesh.get_editor_property("static_materials")
                changed = False
                for idx, sm in enumerate(mats):
                    mi = sm.get_editor_property("material_interface")
                    if mi is not None and mi.get_name() in pcpm.TRANSLUCENT_GLASS_MI_NAMES:
                        mesh.set_material(idx, curtain_mi)
                        changed = True
                        remapped_glass += 1
                if changed:
                    unreal.EditorAssetLibrary.save_asset(mesh_path, only_if_is_dirty=False)

    unreal.log(
        f"[Wave1_4AImport] Complete: imported={imported_total}/{len(TARGET_PART_IDS)}, "
        f"remapped_glass={remapped_glass}, summary={json.dumps(imported_kits)}"
    )
    unreal.log("[script] done")


if __name__ == "__main__":
    main()
