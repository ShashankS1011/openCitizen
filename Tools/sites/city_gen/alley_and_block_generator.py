#!/usr/bin/env python3
"""Universal Procedural Back-Alley, Walkable Block Subdivider & Hillside Stair Generator.

Planet-agnostic, config/theme-driven engine under `Tools/sites/city_gen/`:
  - Subdivides urban blocks across EVERY district into walkable `3.8–6.0 m` back-alleys,
    covered conduit passages (`cdi3_underworld_noodle_alley_block_24m`, `cdi3_skybridge_arcade_galleria_28m`),
    and enterable ground-floor interiors (using `EnterableInteriorPlacer` + 180-variant catalog).
  - Dresses every alley & pedestrian lane with district-matched Tier-1 hyper-detail micro-kit props
    (`mku_*`, `mkhs_*`, `mkf_*`, `mkl_*`, `mkh_*`, `mktr_*`) tucked strictly along side edges so a
    `>= 2.6 m` central walking lane remains 100% unobstructed!
  - Automatically connects stepped hillside elevation terraces with properly aligned
    `gw_concrete_grand_stairs_8m` (`4.0 m` rise along `+X`) or `gw_access_ramp_12m` (`3.6 m` rise along `+X`).
  - Builds multi-building continuous back-alley corridors and maritime harbor walkway strips for ANY city.

Zero hardcoded city coordinates — driven purely by caller-supplied origins, yaws, themes & terrain callbacks!
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable


def _l2w(lx: float, ly: float, origin: tuple[float, float], yaw_deg: float) -> tuple[float, float]:
    r = math.radians(yaw_deg)
    c, s = math.cos(r), math.sin(r)
    return (origin[0] + lx * c - ly * s, origin[1] + lx * s + ly * c)


# All 24 Tier-1 `micro_kit_urban_streetscape` (`mkst_*`) parts (planet-agnostic, registered in modular_master_registry.json)
MICRO_KIT_URBAN_STREETSCAPE_PARTS: dict[str, list[str]] = {
    "plaza_shade_seating": [
        "mkst_solar_shade_pergola_6m",
        "mkst_cafe_bistro_patio_set_3m",
        "mkst_terraced_amphitheater_bench_6m",
        "mkst_rain_shelter_walkway_canopy_8m",
        "mkst_kinetic_plaza_wind_sculpture_5m",
    ],
    "lighting_and_wayfinding": [
        "mkst_tall_civic_streetlamp_7m",
        "mkst_low_path_bollard_cluster_4m",
        "mkst_wall_alley_sconce_pair_2m",
        "mkst_neighborhood_holo_map_kiosk_3m",
        "mkst_pedestrian_overhead_wayfinding_arch_8m",
    ],
    "street_amenities": [
        "mkst_parcel_drop_locker_bank_4m",
        "mkst_street_food_synth_cart_3m",
        "mkst_smart_recycling_compactor_2m",
        "mkst_public_comm_booth_pod_3m",
        "mkst_civic_water_fountain_dispenser_2m",
        "mkst_fire_suppression_hydrant_pylon_2m",
    ],
    "botanicals_and_stairs": [
        "mkst_tree_grate_planter_bed_4m",
        "mkst_terraced_flowerbed_divider_6m",
        "mkst_hillside_stair_railing_flight_4m",
    ],
    "drainage_and_utilities": [
        "mkst_recessed_trench_drain_grate_4m",
        "mkst_exterior_conduit_cable_tray_6m",
    ],
    "rooftop_infrastructure": [
        "mkst_rooftop_solar_fin_array_6m",
        "mkst_rooftop_hvac_air_handler_4m",
        "mkst_rooftop_access_bulkhead_4m",
    ],
}

# Canonical legacy-signage -> 2K `urban_storefront_signage_atlas.png` remap rules consumed by city previews & UE pipelines
URBAN_SIGNAGE_REMAP_RULES: dict[str, dict[str, str]] = {
    "cdi2_interior_covered_market_bazaar_24m": {
        "legacy_region": "hydro_dome_a",
        "atlas": "SourceAssets/pbr_library/ui_decals/urban_storefront_signage_atlas.png",
        "target_region": "grand_bazaar",
        "label": "GRAND BAZAAR",
    },
}


# District-style -> default enterable interior archetype pools & theme mapping (reusable on ANY planet!)
DISTRICT_STYLE_PROFILES: dict[str, dict[str, Any]] = {
    "civic_capitol": {
        "theme": "concord_pristine",
        "palette": "arden_civic_limestone",
        "plinth_palette": "arden_urban_street",
        "enterable_archetypes": [
            "cdi2_interior_luxury_hotel_lobby_20m",
            "cdi3_interior_civic_data_archive_library_22m",
            "cdi3_interior_concord_security_precinct_20m",
            "cdi3_interior_starport_observation_lounge_24m",
            "cdi_interior_transit_skybridge_hall_24m",
            "cdi_interior_city_cantina_bar_16m",
            "cdi3_interior_corner_cafe_bakery_16m",
            "cdi_interior_tech_market_shop_16m",
            "cdi_interior_medbay_clinic_16m",
            "cdi3_interior_walkin_apartment_block_18m",
            "cdi_interior_apartment_lobby_stairs_16m",
            "cdi2_interior_covered_market_bazaar_24m",
        ],
        "wave23_silhouettes": [
            "cdi2_civic_courthouse_hall_36m",
            "cdi2_artdeco_residential_crescent_32m",
            "cdi2_botanical_greenhouse_tower_32m",
            "cdi3_high_society_embassy_pavilion_32m",
            "cdi3_skybridge_arcade_galleria_28m",
            "cdi_stepped_terrace_apartments_32m",
            "cdi_cylindrical_atrium_tower_32m",
            "cdi_diagrid_corporate_midrise_32m",
            "cdi_civic_library_pavilion_32m",
        ],
    },
    "civic_midtown": {
        "theme": "midtown_civic",
        "palette": "arden_civic_limestone",
        "plinth_palette": "arden_urban_street",
        "enterable_archetypes": [
            "cdi3_interior_walkin_apartment_block_18m",
            "cdi_interior_apartment_lobby_stairs_16m",
            "cdi3_interior_corner_cafe_bakery_16m",
            "cdi_interior_tech_market_shop_16m",
            "cdi_interior_medbay_clinic_16m",
            "cdi2_interior_covered_market_bazaar_24m",
            "cdi_interior_city_cantina_bar_16m",
            "cdi3_interior_civic_data_archive_library_22m",
            "cdi3_interior_concord_security_precinct_20m",
            "cdi2_interior_luxury_hotel_lobby_20m",
            "cdi_interior_transit_skybridge_hall_24m",
            "cdi2_interior_underground_tram_station_24m",
        ],
        "wave23_silhouettes": [
            "cdi2_artdeco_residential_crescent_32m",
            "cdi2_botanical_greenhouse_tower_32m",
            "cdi2_cantilever_research_lab_32m",
            "cdi3_skybridge_arcade_galleria_28m",
            "cdi3_hillside_terrace_townhomes_24m",
            "cdi3_high_society_embassy_pavilion_32m",
            "cdi_stepped_terrace_apartments_32m",
            "cdi_cylindrical_atrium_tower_32m",
            "cdi_diagrid_corporate_midrise_32m",
        ],
    },
    "foundry": {
        "theme": "foundry_industrial",
        "palette": "arden_industrial_gritty",
        "plinth_palette": "arden_industrial_gritty",
        "enterable_archetypes": [
            "cdi2_interior_ship_parts_garage_20m",
            "cdi_interior_industrial_dive_diner_16m",
            "cdi3_interior_blackmarket_smuggler_den_18m",
            "cdi2_interior_bounty_armory_guild_16m",
            "cdi2_interior_starport_customs_lounge_24m",
            "cdi3_interior_starport_observation_lounge_24m",
            "cdi2_interior_underground_tram_station_24m",
            "cdi_interior_city_cantina_bar_16m",
            "cdi_interior_apartment_lobby_stairs_16m",
            "cdi3_interior_walkin_apartment_block_18m",
            "cdi_interior_medbay_clinic_16m",
            "cdi_interior_tech_market_shop_16m",
            "cdi3_interior_concord_security_precinct_20m",
        ],
        "wave23_silhouettes": [
            "cdi2_weathered_foundry_brewery_32m",
            "cdi2_modular_container_flats_32m",
            "cdi3_underworld_noodle_alley_block_24m",
            "cdi_brutalist_concrete_tenement_32m",
            "cdi_sawtooth_workshop_lofts_32m",
        ],
    },
    "refinery": {
        "theme": "underworld_grunge",
        "palette": "arden_industrial_gritty",
        "plinth_palette": "arden_industrial_gritty",
        "enterable_archetypes": [
            "cdi_interior_industrial_dive_diner_16m",
            "cdi2_interior_ship_parts_garage_20m",
            "cdi3_interior_blackmarket_smuggler_den_18m",
            "cdi2_interior_bounty_armory_guild_16m",
            "cdi_interior_apartment_lobby_stairs_16m",
            "cdi_interior_medbay_clinic_16m",
            "cdi_interior_city_cantina_bar_16m",
        ],
        "wave23_silhouettes": [
            "cdi2_weathered_foundry_brewery_32m",
            "cdi2_modular_container_flats_32m",
            "cdi3_underworld_noodle_alley_block_24m",
            "cdi_brutalist_concrete_tenement_32m",
            "cdi_sawtooth_workshop_lofts_32m",
        ],
    },
    "valley_town": {
        "theme": "neighborhood_cozy",
        "palette": "arden_civic_limestone",
        "plinth_palette": "arden_urban_street",
        "enterable_archetypes": [
            "cdi3_interior_corner_cafe_bakery_16m",
            "cdi3_interior_walkin_apartment_block_18m",
            "cdi2_interior_covered_market_bazaar_24m",
            "cdi_interior_medbay_clinic_16m",
            "cdi_interior_tech_market_shop_16m",
            "cdi3_interior_civic_data_archive_library_22m",
            "cdi_interior_city_cantina_bar_16m",
            "cdi_interior_apartment_lobby_stairs_16m",
            "cdi3_interior_concord_security_precinct_20m",
            "cdi2_interior_underground_tram_station_24m",
        ],
        "wave23_silhouettes": [
            "cdi3_hillside_terrace_townhomes_24m",
            "cdi3_skybridge_arcade_galleria_28m",
            "cdi2_artdeco_residential_crescent_32m",
            "cdi2_botanical_greenhouse_tower_32m",
            "cdi_stepped_terrace_apartments_32m",
            "cdi_civic_library_pavilion_32m",
        ],
    },
    "alpine_research": {
        "theme": "concord_pristine",
        "palette": "arden_alpine_research",
        "plinth_palette": "arden_alpine_research",
        "enterable_archetypes": [
            "cdi3_interior_civic_data_archive_library_22m",
            "cdi_interior_medbay_clinic_16m",
            "cdi_interior_tech_market_shop_16m",
            "cdi3_interior_starport_observation_lounge_24m",
            "cdi3_interior_corner_cafe_bakery_16m",
            "cdi3_interior_walkin_apartment_block_18m",
            "cdi_interior_transit_skybridge_hall_24m",
            "cdi2_interior_luxury_hotel_lobby_20m",
        ],
        "wave23_silhouettes": [
            "cdi2_cantilever_research_lab_32m",
            "cdi2_botanical_greenhouse_tower_32m",
            "cdi3_hillside_terrace_townhomes_24m",
            "cdi3_skybridge_arcade_galleria_28m",
            "cdi_stepped_terrace_apartments_32m",
            "cdi_cylindrical_atrium_tower_32m",
        ],
    },
    "cove_maritime": {
        "theme": "harbor_maritime",
        "palette": "arden_oldtown_maritime",
        "plinth_palette": "arden_oldtown_maritime",
        "enterable_archetypes": [
            "cdi2_interior_covered_market_bazaar_24m",
            "cdi3_interior_corner_cafe_bakery_16m",
            "cdi2_interior_ship_parts_garage_20m",
            "cdi_interior_city_cantina_bar_16m",
            "cdi3_interior_walkin_apartment_block_18m",
            "cdi_interior_medbay_clinic_16m",
            "cdi3_interior_concord_security_precinct_20m",
            "cdi_interior_industrial_dive_diner_16m",
            "cdi_interior_tech_market_shop_16m",
        ],
        "wave23_silhouettes": [
            "cdi3_harbor_maritime_guildhouse_28m",
            "cdi3_hillside_terrace_townhomes_24m",
            "cdi3_skybridge_arcade_galleria_28m",
            "cdi2_weathered_foundry_brewery_32m",
            "cdi_sawtooth_workshop_lofts_32m",
            "cdi_civic_library_pavilion_32m",
        ],
    },
    # Planet-agnostic Arid Desert Frontier / Mos Eisley Shanty-Town profiles (Kharis Prime & outer-rim desert worlds!)
    # Strictly low-slung 1–3 story adobe domes, shaded bazaars, salvage alleys & weathered trade halls (ZERO skyscrapers!)
    "desert_oasis_civic": {
        "theme": "desert_bazaar",
        "palette": "kharis_sandstone_civic",
        "plinth_palette": "kharis_ochre_terrace",
        "enterable_archetypes": [
            "cdi2_interior_covered_market_bazaar_24m",
            "cdi_interior_city_cantina_bar_16m",
            "cdi3_interior_corner_cafe_bakery_16m",
            "cdi_interior_tech_market_shop_16m",
            "cdi_interior_medbay_clinic_16m",
            "cdi3_interior_walkin_apartment_block_18m",
            "cdi_interior_apartment_lobby_stairs_16m",
            "cdi2_interior_bounty_armory_guild_16m",
            "cdi_interior_industrial_dive_diner_16m",
            "cdi3_interior_blackmarket_smuggler_den_18m",
        ],
        "wave23_silhouettes": [
            "sh3_cantina_vault_shell_16m",
            "sh3_cliff_terrace_bazaar_16m",
            "sh3_bazaar_canopy_vault_12m",
            "sh3_windcatcher_adobe_tower_16m",
            "st2_arcade_townhouse_wide_20m",
            "st2_arcade_townhouse_narrow_12m",
            "hs3_homestead_interior_shell_12m",
            "hs3_wind_sculpted_granary_10m",
        ],
    },
    "desert_bazaar": {
        "theme": "desert_bazaar",
        "palette": "kharis_terracotta_bazaar",
        "plinth_palette": "kharis_ochre_terrace",
        "enterable_archetypes": [
            "cdi2_interior_covered_market_bazaar_24m",
            "cdi_interior_city_cantina_bar_16m",
            "cdi_interior_industrial_dive_diner_16m",
            "cdi3_interior_blackmarket_smuggler_den_18m",
            "cdi2_interior_bounty_armory_guild_16m",
            "cdi2_interior_ship_parts_garage_20m",
            "cdi_interior_tech_market_shop_16m",
            "cdi_interior_medbay_clinic_16m",
            "cdi3_interior_corner_cafe_bakery_16m",
            "cdi3_interior_walkin_apartment_block_18m",
            "cdi_interior_apartment_lobby_stairs_16m",
        ],
        "wave23_silhouettes": [
            "sh3_cliff_terrace_bazaar_16m",
            "sh3_cantina_vault_shell_16m",
            "sh3_bazaar_canopy_vault_12m",
            "sh3_windcatcher_adobe_tower_16m",
            "sh3_crashed_nacelle_hab_16m",
            "st2_arcade_townhouse_wide_20m",
            "st2_arcade_townhouse_narrow_12m",
            "hs3_drop_hab_monolith_12m",
        ],
    },
    "desert_citadel": {
        "theme": "desert_bazaar",
        "palette": "kharis_sandstone_civic",
        "plinth_palette": "kharis_ochre_terrace",
        "enterable_archetypes": [
            "cdi_interior_city_cantina_bar_16m",
            "cdi2_interior_bounty_armory_guild_16m",
            "cdi_interior_medbay_clinic_16m",
            "cdi_interior_tech_market_shop_16m",
            "cdi3_interior_walkin_apartment_block_18m",
            "cdi3_interior_corner_cafe_bakery_16m",
            "cdi_interior_apartment_lobby_stairs_16m",
        ],
        "wave23_silhouettes": [
            "st2_trade_guildhall_32m",
            "st2_arcade_townhouse_wide_20m",
            "sh3_cliff_terrace_bazaar_16m",
            "sh3_windcatcher_adobe_tower_16m",
            "sh3_cantina_vault_shell_16m",
            "hs3_wind_sculpted_granary_10m",
        ],
    },
    "desert_starport_refinery": {
        "theme": "foundry_industrial",
        "palette": "kharis_ore_refinery",
        "plinth_palette": "kharis_basalt_apron",
        "enterable_archetypes": [
            "cdi2_interior_starport_customs_lounge_24m",
            "cdi2_interior_ship_parts_garage_20m",
            "cdi_interior_industrial_dive_diner_16m",
            "cdi2_interior_bounty_armory_guild_16m",
            "cdi3_interior_blackmarket_smuggler_den_18m",
            "cdi_interior_city_cantina_bar_16m",
            "cdi_interior_medbay_clinic_16m",
            "cdi_interior_tech_market_shop_16m",
        ],
        "wave23_silhouettes": [
            "sh3_crashed_nacelle_hab_16m",
            "sh3_cantina_vault_shell_16m",
            "sh3_gantry_repair_arch_16m",
            "sh3_water_cistern_silo_14m",
            "st2_cargo_customs_warehouse_28m",
            "rf3_container_stack_block_16m",
        ],
    },
    "desert_canyon_slum": {
        "theme": "underworld_grunge",
        "palette": "kharis_canyon_shanty",
        "plinth_palette": "kharis_ochre_terrace",
        "enterable_archetypes": [
            "cdi3_interior_blackmarket_smuggler_den_18m",
            "cdi_interior_industrial_dive_diner_16m",
            "cdi2_interior_ship_parts_garage_20m",
            "cdi2_interior_bounty_armory_guild_16m",
            "cdi_interior_city_cantina_bar_16m",
            "cdi_interior_apartment_lobby_stairs_16m",
            "cdi3_interior_walkin_apartment_block_18m",
            "cdi_interior_tech_market_shop_16m",
        ],
        "wave23_silhouettes": [
            "sh3_crashed_nacelle_hab_16m",
            "sh3_cliff_terrace_bazaar_16m",
            "sh3_cantina_vault_shell_16m",
            "sh3_bazaar_canopy_vault_12m",
            "sh3_windcatcher_adobe_tower_16m",
            "hs3_homestead_interior_shell_12m",
        ],
    },
    # Poor, sun-scorched Outer Rim Tatooine / Mos Eisley domed-adobe shanty town profile (ZERO trams/glass apartments!)
    "kharis_shanty_poor": {
        "theme": "kharis_shanty_poor",
        "palette": "mos_karran_adobe_poor",
        "plinth_palette": "mos_karran_sandstone_dust",
        "enterable_archetypes": [
            "cdi2_interior_covered_market_bazaar_24m",
            "cdi_interior_city_cantina_bar_16m",
            "cdi_interior_industrial_dive_diner_16m",
            "cdi2_interior_ship_parts_garage_20m",
            "cdi3_interior_blackmarket_smuggler_den_18m",
            "cdi2_interior_bounty_armory_guild_16m",
            "cdi_interior_medbay_clinic_16m",
            "cdi_interior_tech_market_shop_16m",
        ],
        "wave23_silhouettes": [
            "sh3_crashed_nacelle_hab_16m",
            "sh3_water_cistern_silo_14m",
        ],
    },
}


# Tier-1 micro-kit prop sets per alley theme (100% verified registered parts, now upgraded with `mkst_*` streetscape kit!)
ALLEY_PROP_THEMES: dict[str, dict[str, list[str]]] = {
    "underworld_grunge": {
        "overhead": ["mku_overhead_cable_festoon_6m", "mku_hanging_cage_floodlight_2m"],
        "wall_signs": ["mku_vertical_neon_blade_sign_3m", "mku_flicker_noodle_sign_2m", "mku_worn_holo_menu_board_2m"],
        "wall_fixtures": ["mkst_wall_alley_sconce_pair_2m", "mkst_exterior_conduit_cable_tray_6m"],
        "floor_drains": ["mkst_recessed_trench_drain_grate_4m"],
        "edge_stalls": ["mku_noodle_bar_counter_4m", "mku_blackmarket_stall_canopy_4m", "mku_corrugated_alley_awning_4m", "mku_grimy_vending_kiosk_2m", "mkst_street_food_synth_cart_3m"],
        "edge_clutter": ["mku_tangled_pipe_manifold_4m", "mku_alley_dumpster_compactor_3m", "mku_oil_drum_spill_cluster_2m", "mku_metal_milk_crate_stack_1m", "mku_chained_roll_shutter_4m", "mku_exposed_breaker_bank_2m", "mku_security_camera_turret_1m", "mkst_fire_suppression_hydrant_pylon_2m", "mkst_smart_recycling_compactor_2m"],
    },
    "foundry_industrial": {
        "overhead": ["mku_overhead_cable_festoon_6m", "mku_hanging_cage_floodlight_2m"],
        "wall_signs": ["mku_vertical_neon_blade_sign_3m", "mku_worn_holo_menu_board_2m", "mkf_neon_blade_sign_unit"],
        "wall_fixtures": ["mkst_wall_alley_sconce_pair_2m", "mkst_exterior_conduit_cable_tray_6m"],
        "floor_drains": ["mkst_recessed_trench_drain_grate_4m"],
        "edge_stalls": ["mku_noodle_bar_counter_4m", "mku_grimy_vending_kiosk_2m", "mku_corrugated_alley_awning_4m", "mkf_street_kiosk_counter_4m", "mkst_street_food_synth_cart_3m", "mkst_parcel_drop_locker_bank_4m"],
        "edge_clutter": ["mku_tangled_pipe_manifold_4m", "mku_alley_dumpster_compactor_3m", "mku_oil_drum_spill_cluster_2m", "mku_metal_milk_crate_stack_1m", "mku_chained_roll_shutter_4m", "mku_salvaged_generator_skid_3m", "mkf_cable_reel_and_hoses", "mkst_fire_suppression_hydrant_pylon_2m", "mkst_public_comm_booth_pod_3m"],
    },
    "concord_pristine": {
        "overhead": ["mkhs_illuminated_arch_portal_4m", "mkst_pedestrian_overhead_wayfinding_arch_8m"],
        "wall_signs": ["mkhs_brass_wayfinding_monolith_3m", "mkhs_ceremonial_banner_pylon_6m", "mkst_neighborhood_holo_map_kiosk_3m"],
        "wall_fixtures": ["mkst_wall_alley_sconce_pair_2m"],
        "floor_drains": ["mkst_recessed_trench_drain_grate_4m"],
        "edge_stalls": ["mkst_cafe_bistro_patio_set_3m", "mkst_solar_shade_pergola_6m", "mkhs_sculpted_olive_tree_planter_3m", "mkhs_curved_velvet_lounge_sofa_4m", "mkst_public_comm_booth_pod_3m"],
        "edge_clutter": ["mkst_tree_grate_planter_bed_4m", "mkst_terraced_flowerbed_divider_6m", "mkst_civic_water_fountain_dispenser_2m", "mkst_low_path_bollard_cluster_4m", "mkst_tall_civic_streetlamp_7m", "mkst_smart_recycling_compactor_2m", "mkhs_sculpted_olive_tree_planter_3m"],
    },
    "midtown_civic": {
        "overhead": ["mkst_pedestrian_overhead_wayfinding_arch_8m", "mkhs_illuminated_arch_portal_4m", "mktr_pedestrian_concourse_arch_8m"],
        "wall_signs": ["mkst_neighborhood_holo_map_kiosk_3m", "mkhs_brass_wayfinding_monolith_3m", "mkf_transit_totem_holo"],
        "wall_fixtures": ["mkst_wall_alley_sconce_pair_2m", "mkst_exterior_conduit_cable_tray_6m"],
        "floor_drains": ["mkst_recessed_trench_drain_grate_4m"],
        "edge_stalls": ["mkst_street_food_synth_cart_3m", "mkst_cafe_bistro_patio_set_3m", "mkst_parcel_drop_locker_bank_4m", "mkst_public_comm_booth_pod_3m", "mkf_street_kiosk_counter_4m", "mktr_ticket_holo_kiosk_2m"],
        "edge_clutter": ["mkst_tree_grate_planter_bed_4m", "mkst_terraced_flowerbed_divider_6m", "mkst_civic_water_fountain_dispenser_2m", "mkst_smart_recycling_compactor_2m", "mkst_low_path_bollard_cluster_4m", "mkst_fire_suppression_hydrant_pylon_2m", "mkst_tall_civic_streetlamp_7m"],
    },
    "harbor_maritime": {
        "overhead": ["mku_overhead_cable_festoon_6m", "mkst_pedestrian_overhead_wayfinding_arch_8m", "mku_hanging_cage_floodlight_2m"],
        "wall_signs": ["mku_worn_holo_menu_board_2m", "mkst_neighborhood_holo_map_kiosk_3m", "mkhs_brass_wayfinding_monolith_3m"],
        "wall_fixtures": ["mkst_wall_alley_sconce_pair_2m", "mkst_exterior_conduit_cable_tray_6m"],
        "floor_drains": ["mkst_recessed_trench_drain_grate_4m"],
        "edge_stalls": ["mkst_street_food_synth_cart_3m", "mkst_cafe_bistro_patio_set_3m", "mkf_street_kiosk_counter_4m", "mku_noodle_bar_counter_4m", "mkst_parcel_drop_locker_bank_4m"],
        "edge_clutter": ["mkf_strapped_cargo_cluster", "mkf_cable_reel_and_hoses", "mkst_civic_water_fountain_dispenser_2m", "mkst_smart_recycling_compactor_2m", "mkst_fire_suppression_hydrant_pylon_2m", "mkf_civic_planter_bench_4m", "mkst_low_path_bollard_cluster_4m"],
    },
    "neighborhood_cozy": {
        "overhead": ["mkst_pedestrian_overhead_wayfinding_arch_8m", "mkhs_illuminated_arch_portal_4m"],
        "wall_signs": ["mkst_neighborhood_holo_map_kiosk_3m", "mkhs_brass_wayfinding_monolith_3m", "mktr_ticket_holo_kiosk_2m"],
        "wall_fixtures": ["mkst_wall_alley_sconce_pair_2m"],
        "floor_drains": ["mkst_recessed_trench_drain_grate_4m"],
        "edge_stalls": ["mkst_cafe_bistro_patio_set_3m", "mkst_street_food_synth_cart_3m", "mkst_parcel_drop_locker_bank_4m", "mkst_solar_shade_pergola_6m"],
        "edge_clutter": ["mkst_tree_grate_planter_bed_4m", "mkst_terraced_flowerbed_divider_6m", "mkst_civic_water_fountain_dispenser_2m", "mkst_smart_recycling_compactor_2m", "mkst_low_path_bollard_cluster_4m", "mkst_fire_suppression_hydrant_pylon_2m", "mkst_tall_civic_streetlamp_7m"],
    },
    "desert_bazaar": {
        "overhead": ["sh2_multilayer_catenary_canopy_8m", "mku_overhead_cable_festoon_6m", "mku_hanging_cage_floodlight_2m", "mkst_pedestrian_overhead_wayfinding_arch_8m"],
        "wall_signs": ["mku_vertical_neon_blade_sign_3m", "mku_worn_holo_menu_board_2m", "mkf_neon_blade_sign_unit", "sh2_holo_banner_pylon"],
        "wall_fixtures": ["mkst_wall_alley_sconce_pair_2m", "mkst_exterior_conduit_cable_tray_6m"],
        "floor_drains": ["mkst_recessed_trench_drain_grate_4m"],
        "edge_stalls": ["sh2_bazaar_salvage_stall_4m", "mkf_catenary_awning_4m", "mku_blackmarket_stall_canopy_4m", "mkst_street_food_synth_cart_3m", "mkf_street_kiosk_counter_4m", "mkst_cafe_bistro_patio_set_3m", "mkst_solar_shade_pergola_6m"],
        "edge_clutter": ["sh2_moisture_cistern_cluster", "sh2_scrap_cargo_stack", "mkf_water_cistern_pod", "mkf_atmo_condenser_fin_unit", "mkf_strapped_cargo_cluster", "mkf_corrugated_patch_4m", "mku_metal_milk_crate_stack_1m", "mku_oil_drum_spill_cluster_2m", "mkst_fire_suppression_hydrant_pylon_2m", "mkst_civic_water_fountain_dispenser_2m"],
    },
    "kharis_shanty_poor": {
        "overhead": ["fs_awning_canopy_4m", "fs_pipe_gantry_4m", "sh2_multilayer_catenary_canopy_8m", "mku_overhead_cable_festoon_6m", "mku_hanging_cage_floodlight_2m"],
        "wall_signs": ["mku_worn_holo_menu_board_2m"],
        "wall_fixtures": ["mkst_wall_alley_sconce_pair_2m", "mkst_exterior_conduit_cable_tray_6m"],
        "floor_drains": ["mkst_recessed_trench_drain_grate_4m"],
        "edge_stalls": ["fs_market_stall_4m", "sh2_bazaar_salvage_stall_4m", "mku_blackmarket_stall_canopy_4m", "mku_corrugated_alley_awning_4m", "mkst_street_food_synth_cart_3m"],
        "edge_clutter": ["fs_crate_cluster_a", "fs_junk_generator", "sh2_scrap_cargo_stack", "sh2_moisture_cistern_cluster", "mkf_water_cistern_pod", "mkf_strapped_cargo_cluster", "mkf_cable_reel_and_hoses", "mku_oil_drum_spill_cluster_2m", "mku_metal_milk_crate_stack_1m", "mku_tangled_pipe_manifold_4m", "mku_salvaged_generator_skid_3m"],
    },
}


@dataclass
class AlleyBlockStats:
    procedural_back_alleys: int = 0
    alley_segments: int = 0
    noodle_alley_conduits: int = 0
    skybridge_galleria_passages: int = 0
    hillside_stairs_placed: int = 0
    hillside_ramps_placed: int = 0
    mkst_stair_flights_placed: int = 0
    alley_micro_props_placed: int = 0
    mkst_props_placed: int = 0
    rooftop_assemblies_placed: int = 0
    alleys_by_district: dict[str, int] = field(default_factory=dict)
    topology_counts: dict[str, int] = field(default_factory=dict)
    vibe_counts: dict[str, int] = field(default_factory=dict)
    topology_samples: dict[str, list[dict[str, Any]]] = field(default_factory=dict)


class AlleyAndBlockGenerator:
    """Reusable procedural back-alley, walkable block subdivider & hillside stair engine for ANY SpaceGame city."""

    def __init__(self, seed: int = 202607) -> None:
        self.rng = random.Random(seed)
        self.stats = AlleyBlockStats()
        self.alley_waypoints: list[dict[str, Any]] = []

    def _track_prop(self, pid: str) -> None:
        self.stats.alley_micro_props_placed += 1
        if pid.startswith("mkst_"):
            self.stats.mkst_props_placed += 1

    def dress_rooftop_deck(
        self,
        arch: Any,
        cx: float,
        cy: float,
        roof_z: float,
        yaw_deg: float,
        *,
        district: str,
        palette: str,
        ring: int = 2,
        include_bulkhead: bool = True,
    ) -> int:
        """Dresses any flat civic/commercial/bazaar rooftop cleanly with `mkst_` solar fins, HVAC scrubbers & access bulkheads."""
        placed = 0
        # Solar photovoltaic fin array facing sun
        sx, sy = _l2w(-4.2, +2.4, (cx, cy), yaw_deg)
        arch.place("mkst_rooftop_solar_fin_array_6m", sx, sy, roof_z, yaw=yaw_deg, scale=0.95, palette=palette, ring=ring, district=district)
        self._track_prop("mkst_rooftop_solar_fin_array_6m")
        placed += 1
        # Atmospheric scrubber / HVAC heat-exchanger unit
        hx, hy = _l2w(+4.4, +2.8, (cx, cy), yaw_deg)
        arch.place("mkst_rooftop_hvac_air_handler_4m", hx, hy, roof_z, yaw=(yaw_deg + 90.0) % 360.0, scale=0.95, palette=palette, ring=ring, district=district)
        self._track_prop("mkst_rooftop_hvac_air_handler_4m")
        placed += 1
        if include_bulkhead:
            bx, by = _l2w(0.0, -3.6, (cx, cy), yaw_deg)
            arch.place("mkst_rooftop_access_bulkhead_4m", bx, by, roof_z, yaw=yaw_deg, scale=0.95, palette=palette, ring=ring, district=district)
            self._track_prop("mkst_rooftop_access_bulkhead_4m")
            placed += 1
        self.stats.rooftop_assemblies_placed += 1
        return placed

    def dress_civic_plaza(
        self,
        arch: Any,
        cx: float,
        cy: float,
        surf_z: float,
        yaw_deg: float,
        *,
        district: str,
        palette: str,
        ring: int = 1,
        span_x: float = 28.0,
        span_y: float = 18.0,
        include_wind_sculpture: bool = True,
        include_wayfinding_arch: bool = True,
    ) -> int:
        """Dresses a civic plaza, bazaar court, or promenade node with `micro_kit_urban_streetscape` (`mkst_*`)
        pergolas, cafe patios, amphitheater benches, lockers, kiosks, comm booths, trees, fountains & wind sculpture
        while preserving a wide unobstructed central pedestrian axis!"""
        hx = max(10.0, span_x * 0.45)
        hy = max(7.0, span_y * 0.45)
        items: list[tuple[str, float, float, float, float, float]] = [
            # Shaded solar pergolas & bistro cafe patio sets along sunny north/south margins
            ("mkst_solar_shade_pergola_6m",        -hx * 0.65, +hy * 0.80, 0.0,   0.0, 1.00),
            ("mkst_cafe_bistro_patio_set_3m",      -hx * 0.65, +hy * 0.56, 0.0,   0.0, 0.98),
            ("mkst_solar_shade_pergola_6m",        +hx * 0.65, +hy * 0.80, 0.0,   0.0, 1.00),
            ("mkst_cafe_bistro_patio_set_3m",      +hx * 0.65, +hy * 0.56, 0.0,  15.0, 0.98),
            # Terraced amphitheater seating & curved rain/sun walkway shelter on opposite edge
            ("mkst_terraced_amphitheater_bench_6m", -hx * 0.55, -hy * 0.82, 0.0, 180.0, 1.00),
            ("mkst_rain_shelter_walkway_canopy_8m", +hx * 0.50, -hy * 0.85, 0.0, 180.0, 0.96),
            # Civic amenities tucked neatly along perimeter piers
            ("mkst_neighborhood_holo_map_kiosk_3m", -hx * 0.92, -hy * 0.15, 0.0,  90.0, 1.00),
            ("mkst_parcel_drop_locker_bank_4m",     +hx * 0.95, +hy * 0.25, 0.0, -90.0, 0.96),
            ("mkst_street_food_synth_cart_3m",      -hx * 0.20, +hy * 0.82, 0.0,   0.0, 0.98),
            ("mkst_public_comm_booth_pod_3m",       +hx * 0.92, -hy * 0.32, 0.0, -90.0, 0.96),
            ("mkst_civic_water_fountain_dispenser_2m", -hx * 0.20, -hy * 0.72, 0.0, 180.0, 1.00),
            ("mkst_smart_recycling_compactor_2m",   +hx * 0.18, -hy * 0.82, 0.0, 180.0, 0.96),
            ("mkst_fire_suppression_hydrant_pylon_2m", -hx * 0.95, +hy * 0.55, 0.0, 0.0, 1.00),
            # Street botanicals, bollards, flush trench drains & twin-arm 7m streetlamps
            ("mkst_tree_grate_planter_bed_4m",      -hx * 0.90, +hy * 0.82, 0.0,  20.0, 0.96),
            ("mkst_tree_grate_planter_bed_4m",      +hx * 0.90, +hy * 0.82, 0.0, -20.0, 0.96),
            ("mkst_terraced_flowerbed_divider_6m",   0.0,       +hy * 0.92, 0.0,   0.0, 0.96),
            ("mkst_low_path_bollard_cluster_4m",    -hx * 0.38, -hy * 0.42, 0.0,   0.0, 0.96),
            ("mkst_low_path_bollard_cluster_4m",    +hx * 0.38, -hy * 0.42, 0.0,   0.0, 0.96),
            ("mkst_tall_civic_streetlamp_7m",       -hx * 0.82, -hy * 0.65, 0.0,   0.0, 1.00),
            ("mkst_tall_civic_streetlamp_7m",       +hx * 0.82, -hy * 0.65, 0.0,   0.0, 1.00),
            ("mkst_recessed_trench_drain_grate_4m", -hx * 0.35,  0.0,      -0.19,  0.0, 1.00),
            ("mkst_recessed_trench_drain_grate_4m", +hx * 0.35,  0.0,      -0.19,  0.0, 1.00),
        ]
        if include_wind_sculpture:
            items.append(("mkst_kinetic_plaza_wind_sculpture_5m", 0.0, +hy * 0.12, 0.0, 0.0, 1.00))
        if include_wayfinding_arch:
            items.append(("mkst_pedestrian_overhead_wayfinding_arch_8m", -hx * 0.96, 0.0, 0.0, 90.0, 1.00))

        placed = 0
        for pid, lx, ly, dz, ryaw, sc in items:
            px, py = _l2w(lx, ly, (cx, cy), yaw_deg)
            arch.place(pid, px, py, surf_z + dz, yaw=(yaw_deg + ryaw) % 360.0, scale=sc, palette=palette, ring=ring, district=district)
            self._track_prop(pid)
            placed += 1
        return placed

    def dress_alley_segment(
        self,
        arch: Any,
        cx: float,
        cy: float,
        z: float,
        yaw_deg: float,
        *,
        theme: str,
        district: str,
        length_m: float = 16.0,
        half_width_m: float = 2.6,
        ring: int = 2,
        palette: str = "arden_urban_street",
        dense: bool = False,
    ) -> int:
        """Dresses a `length_m` × `2*half_width_m` procedural alley cleanly along BOTH side edges,
        leaving a `>= 2.6 m` unobstructed central pedestrian lane with flush `mkst_` trench drains & wall sconces!"""
        tprops = ALLEY_PROP_THEMES.get(theme, ALLEY_PROP_THEMES["midtown_civic"])
        placed = 0
        edge_y = max(1.85, half_width_m - 0.55)

        # 1. Overhead cable festoon, wayfinding arch, or illuminated portal spanning across the alley
        ov_part = self.rng.choice(tprops["overhead"])
        if ov_part == "mku_overhead_cable_festoon_6m":
            arch.place(ov_part, cx, cy, z + 2.35, yaw=(yaw_deg + 90.0) % 360.0, scale=1.05, palette=palette, ring=ring, district=district)
            self._track_prop(ov_part)
            placed += 1
        elif ov_part == "mku_hanging_cage_floodlight_2m":
            arch.place(ov_part, cx, cy, z + 3.85, yaw=yaw_deg, scale=1.0, palette=palette, ring=ring, district=district)
            self._track_prop(ov_part)
            placed += 1
        elif ov_part == "mkhs_illuminated_arch_portal_4m":
            arch.place(ov_part, cx, cy, z, yaw=(yaw_deg + 90.0) % 360.0, scale=1.18, palette=palette, ring=ring, district=district)
            self._track_prop(ov_part)
            placed += 1
        elif ov_part == "sh2_multilayer_catenary_canopy_8m":
            arch.place(ov_part, cx, cy, z + 0.65, yaw=(yaw_deg + 90.0) % 360.0, scale=0.88, palette=palette, ring=ring, district=district)
            self._track_prop(ov_part)
            placed += 1
        elif ov_part == "fs_awning_canopy_4m":
            arch.place(ov_part, cx, cy, z, yaw=(yaw_deg + 90.0) % 360.0, scale=0.98, palette=palette, ring=ring, district=district)
            self._track_prop(ov_part)
            placed += 1
        elif ov_part == "fs_pipe_gantry_4m":
            arch.place(ov_part, cx, cy, z + 0.35, yaw=(yaw_deg + 90.0) % 360.0, scale=1.05, palette=palette, ring=ring, district=district)
            self._track_prop(ov_part)
            placed += 1
        elif ov_part == "mkst_pedestrian_overhead_wayfinding_arch_8m":
            arch.place(ov_part, cx, cy, z, yaw=(yaw_deg + 90.0) % 360.0, scale=0.76, palette=palette, ring=ring, district=district)
            self._track_prop(ov_part)
            placed += 1
        else:
            arch.place(ov_part, cx, cy, z, yaw=(yaw_deg + 90.0) % 360.0, scale=0.82, palette=palette, ring=ring, district=district)
            self._track_prop(ov_part)
            placed += 1

        # 1B. Flush recessed trench drainage grate centered cleanly along the walking lane (replaces bulky raised vents!)
        drain_pid = self.rng.choice(tprops.get("floor_drains", ["mkst_recessed_trench_drain_grate_4m"]))
        dx_d, dy_d = _l2w(0.0, 0.0, (cx, cy), yaw_deg)
        arch.place(drain_pid, dx_d, dy_d, z - 0.19, yaw=yaw_deg, scale=0.95, palette=palette, ring=ring, district=district)
        self._track_prop(drain_pid)
        placed += 1

        # 2. Left & right edge props staggered cleanly along alley walls
        xs = (-0.34 * length_m, +0.26 * length_m) if not dense else (-0.38 * length_m, -0.05 * length_m, +0.34 * length_m)
        for side_i, sy in enumerate((-edge_y, +edge_y)):
            # Wall-mounted objects with -Y front face (stalls, sconces, conduit trays, lockers):
            #   North side (sy > 0) -> yaw_deg (faces -Y into alley); South side (sy < 0) -> yaw_deg + 180 (faces +Y into alley)
            face_yaw = (yaw_deg + (180.0 if sy < 0 else 0.0)) % 360.0
            for xi, lx in enumerate(xs):
                if (not dense) and (xi + side_i) % 2 == 1 and self.rng.random() > 0.55:
                    continue
                px, py = _l2w(lx, sy, (cx, cy), yaw_deg)
                pool = tprops["edge_stalls"] if (xi == 0 and side_i == 0) else tprops["edge_clutter"]
                pid = self.rng.choice(pool)
                pz = z
                sc = 0.88 if pid in (
                    "mku_noodle_bar_counter_4m", "mku_blackmarket_stall_canopy_4m",
                    "mkf_street_kiosk_counter_4m", "mkst_solar_shade_pergola_6m",
                    "mkst_parcel_drop_locker_bank_4m", "mkst_terraced_flowerbed_divider_6m",
                ) else 0.94
                arch.place(pid, px, py, pz, yaw=face_yaw, scale=sc, palette=palette, ring=ring, district=district)
                self._track_prop(pid)
                placed += 1

        # 2B. Wall-mounted armored downward alley sconces & exterior conduit trays along side walls!
        wall_fixtures = tprops.get("wall_fixtures", ["mkst_wall_alley_sconce_pair_2m"])
        if wall_fixtures:
            wf_side = +edge_y if (int(abs(cx)) % 2 == 0) else -edge_y
            wf_yaw = (yaw_deg + (180.0 if wf_side < 0 else 0.0)) % 360.0
            wx_s, wy_s = _l2w(-0.18 * length_m, wf_side * 1.06, (cx, cy), yaw_deg)
            arch.place("mkst_wall_alley_sconce_pair_2m", wx_s, wy_s, z + 2.45, yaw=wf_yaw, scale=0.96, palette=palette, ring=ring, district=district)
            self._track_prop("mkst_wall_alley_sconce_pair_2m")
            placed += 1
            if "mkst_exterior_conduit_cable_tray_6m" in wall_fixtures and (dense or self.rng.random() < 0.60):
                opp_side = -wf_side
                opp_yaw = (yaw_deg + (180.0 if opp_side < 0 else 0.0)) % 360.0
                wx_c, wy_c = _l2w(+0.14 * length_m, opp_side * 1.08, (cx, cy), yaw_deg)
                arch.place("mkst_exterior_conduit_cable_tray_6m", wx_c, wy_c, z + 0.55, yaw=opp_yaw, scale=0.92, palette=palette, ring=ring, district=district)
                self._track_prop("mkst_exterior_conduit_cable_tray_6m")
                placed += 1

        # 3. High mounted wall neon blade sign / wayfinding accent
        if dense or self.rng.random() < 0.72:
            sign_pid = self.rng.choice(tprops["wall_signs"])
            s_side = -edge_y if self.rng.random() < 0.5 else +edge_y
            sx, sy = _l2w(self.rng.uniform(-3.0, 3.0), s_side, (cx, cy), yaw_deg)
            sz = z + (2.6 if "blade" in sign_pid or "noodle_sign" in sign_pid else 0.0)
            syaw = (yaw_deg + (90.0 if s_side < 0 else -90.0)) % 360.0
            arch.place(sign_pid, sx, sy, sz, yaw=syaw, scale=0.95, palette=palette, ring=ring, district=district)
            self._track_prop(sign_pid)
            placed += 1

        return placed

    def build_walkable_alley_block(
        self,
        arch: Any,
        enterable_placer: Any,
        cx: float,
        cy: float,
        z: float,
        yaw_deg: float,
        *,
        style: str,
        district: str,
        ring: int = 2,
        band: str = "band1_core",
        allow_conduit_variant: bool = True,
        palette_override: str | None = None,
        plinth_palette_override: str | None = None,
        omit_block_plinth: bool = False,
        variant_hash: int = 0,
    ) -> dict[str, Any]:
        """Subdivides a `48 × 48 m` urban block into a walkable procedural back-alley / cut-through
        flanked by 1–2 enterable variant buildings + Tier-1 alley dressing! Works for ANY district/city."""
        prof = DISTRICT_STYLE_PROFILES.get(style, DISTRICT_STYLE_PROFILES["civic_midtown"])
        theme = prof["theme"]
        pal = palette_override or prof["palette"]
        plinth_pal = plinth_palette_override or prof["plinth_palette"]
        ent_pal_ovr = pal if not pal.startswith("arden_") else None

        # Only place full 48 m block plinth on legacy/desert cities; modern flat-terrace cities omit
        # protruding giant beige slabs so buildings sit flush directly on sidewalks & granite plazas!
        if not omit_block_plinth:
            arch.place("urb_city_block_plinth_48m", cx, cy, z, yaw=yaw_deg, palette=plinth_pal, ring=ring, district=district)
        deck_z = z + 0.22

        roll = self.rng.random()
        placed_enterables: list[dict[str, Any]] = []

        # Option A (~26% in foundry/refinery/desert_canyon_slum/desert_starport_refinery): Full covered Noodle/Bazaar Conduit + dense 3-flank packing!
        if allow_conduit_variant and style in ("foundry", "refinery", "desert_canyon_slum", "desert_starport_refinery") and roll < 0.26:
            ax, ay = _l2w(-10.5, +1.0, (cx, cy), yaw_deg)
            arch.place(
                "cdi3_underworld_noodle_alley_block_24m",
                ax, ay, deck_z,
                yaw=(yaw_deg + 90.0) % 360.0,
                scale=1.0,
                palette=pal, ring=ring, district=district,
                is_building=True, building_weight=3, band=band,
            )
            self.stats.noodle_alley_conduits += 1
            # NE flanking enterable facing straight into the alley exit!
            ex, ey = _l2w(+13.0, +13.0, (cx, cy), yaw_deg)
            ent = enterable_placer.place_variant(
                arch, ex, ey, deck_z, yaw_deg,
                district=district, theme=theme,
                archetype_ids=prof["enterable_archetypes"],
                max_footprint_m=18.0, ring=ring, band=band,
                add_interior_light=True,
                palette_override=ent_pal_ovr,
            )
            placed_enterables.append(ent)
            # SE tightly-packed flanking tenement/workshop closing the south edge of the alley (ZERO empty concrete!)
            sx_e, sy_e = _l2w(+12.5, -13.5, (cx, cy), yaw_deg)
            se_pid = "sh3_cantina_vault_shell_16m" if style.startswith("desert_") else self.rng.choice(["cdi2_modular_container_flats_32m", "cdi_brutalist_concrete_tenement_32m", "cdi_sawtooth_workshop_lofts_32m"])
            se_sc = 0.96 if "16m" in se_pid else 0.72
            arch.place(
                se_pid, sx_e, sy_e, deck_z,
                yaw=(yaw_deg + 180.0) % 360.0, scale=se_sc,
                palette=pal, ring=ring, district=district,
                is_building=True, building_weight=2, band=band,
            )
            # SW compact workshop annex anchoring the southwest corner behind the conduit!
            swx, swy = _l2w(-13.0, -16.5, (cx, cy), yaw_deg)
            sw_pid = "sh3_bazaar_canopy_vault_12m" if style.startswith("desert_") else "rf3_container_stack_block_16m"
            arch.place(
                sw_pid, swx, swy, deck_z,
                yaw=yaw_deg, scale=0.96,
                palette=pal, ring=ring, district=district,
                is_building=True, building_weight=1, band=band,
            )
            # Dress alley mouth with gritty underworld micro-props
            mx, my = _l2w(+11.5, -0.5, (cx, cy), yaw_deg)
            self.dress_alley_segment(arch, mx, my, deck_z, yaw_deg, theme=theme, district=district, length_m=16.0, half_width_m=2.5, ring=ring, palette=pal)

        # Option B (~22% in civic/valley/alpine/cove/desert_oasis_civic/desert_bazaar/desert_citadel): Skybridge Arcade Galleria + dense 3-flank packing!
        elif allow_conduit_variant and style in (
            "civic_capitol", "civic_midtown", "valley_town", "alpine_research", "cove_maritime",
            "desert_oasis_civic", "desert_bazaar", "desert_citadel",
        ) and roll < 0.22:
            gx, gy = _l2w(-9.0, +0.5, (cx, cy), yaw_deg)
            arch.place(
                "cdi3_skybridge_arcade_galleria_28m",
                gx, gy, deck_z,
                yaw=yaw_deg,
                scale=0.96,
                palette=pal, ring=ring, district=district,
                is_building=True, building_weight=3, band=band,
            )
            self.stats.skybridge_galleria_passages += 1
            ex, ey = _l2w(+13.5, +13.0, (cx, cy), yaw_deg)
            ent = enterable_placer.place_variant(
                arch, ex, ey, deck_z, yaw_deg,
                district=district, theme=theme,
                archetype_ids=prof["enterable_archetypes"],
                max_footprint_m=18.0, ring=ring, band=band,
                add_interior_light=True,
                palette_override=ent_pal_ovr,
            )
            placed_enterables.append(ent)
            # SE perimeter townhouse / arcade closing the block face cleanly (>= 66% built!)
            sx_b, sy_b = _l2w(+13.0, -13.5, (cx, cy), yaw_deg)
            se_pid_b = "st2_arcade_townhouse_wide_20m" if not style.startswith("desert_") else "sh3_cliff_terrace_bazaar_16m"
            arch.place(
                se_pid_b, sx_b, sy_b, deck_z,
                yaw=(yaw_deg + 180.0) % 360.0, scale=0.96,
                palette=pal, ring=ring, district=district,
                is_building=True, building_weight=2, band=band,
            )
            # NW & SW compact corner infill annexes flanking the Galleria
            for c_lx, c_ly, c_ry in ((-12.0, +16.5, 0.0), (-12.0, -16.5, 180.0)):
                cbx, cby = _l2w(c_lx, c_ly, (cx, cy), yaw_deg)
                arch.place(
                    "st2_arcade_townhouse_narrow_12m" if not style.startswith("desert_") else "sh3_bazaar_canopy_vault_12m",
                    cbx, cby, deck_z,
                    yaw=(yaw_deg + c_ry) % 360.0, scale=0.94,
                    palette=pal, ring=ring, district=district,
                    is_building=True, building_weight=1, band=band,
                )
            mx, my = _l2w(+12.0, -0.5, (cx, cy), yaw_deg)
            self.dress_alley_segment(arch, mx, my, deck_z, yaw_deg, theme=theme, district=district, length_m=16.0, half_width_m=2.6, ring=ring, palette=pal)

        # Option C (Primary Universal Pattern!): Dense 4-Building Perimeter Block bisected by a central 5 m
        # winding pedestrian alley — packs ALL FOUR quadrants tightly (>= 68% built footprint, ZERO bare concrete!)
        else:
            for alx in (-15.5, 0.0, +15.5):
                ax, ay = _l2w(alx, 0.0, (cx, cy), yaw_deg)
                arch.place("urb_back_alley_16m", ax, ay, deck_z, yaw=yaw_deg, palette=plinth_pal, ring=ring, district=district)
                self.stats.alley_segments += 1

            is_gritty = style in ("foundry", "refinery", "desert_canyon_slum", "desert_starport_refinery")
            is_desert = style.startswith(("desert_", "kharis_"))
            flank_pool = (
                ["sh3_cantina_vault_shell_16m", "sh3_cliff_terrace_bazaar_16m", "st2_arcade_townhouse_wide_20m"]
                if is_desert
                else (
                    ["cdi3_underworld_noodle_alley_block_24m", "cdi_sawtooth_workshop_lofts_32m", "cdi2_modular_container_flats_32m"]
                    if is_gritty
                    else ["cdi3_hillside_terrace_townhomes_24m", "st2_arcade_townhouse_wide_20m", "ard_crew_habitat_terrace_18m", "urb_shopfront_arcade_24m"]
                )
            )

            # Quadrant 1 (NW): Enterable interior opening SOUTH onto central alley
            nwx, nwy = _l2w(-11.5, +13.5, (cx, cy), yaw_deg)
            ent_n = enterable_placer.place_variant(
                arch, nwx, nwy, deck_z, yaw_deg,
                district=district, theme=theme,
                archetype_ids=prof["enterable_archetypes"],
                max_footprint_m=20.0, scale=0.95, ring=ring, band=band,
                add_interior_light=True,
                palette_override=ent_pal_ovr,
            )
            placed_enterables.append(ent_n)

            # Quadrant 2 (NE): Tight flanking perimeter building abutting NW (1-2 m side gap!)
            nex, ney = _l2w(+12.2, +13.8, (cx, cy), yaw_deg)
            ne_pid = self.rng.choice(flank_pool)
            ne_sc = 0.68 if "32m" in ne_pid else (0.86 if "24m" in ne_pid else 0.98)
            arch.place(
                ne_pid, nex, ney, deck_z,
                yaw=yaw_deg, scale=ne_sc,
                palette=pal, ring=ring, district=district,
                is_building=True, building_weight=2, band=band,
            )

            # Quadrant 3 (SE): Enterable interior opening NORTH onto central alley
            sex, sey = _l2w(+11.5, -13.5, (cx, cy), yaw_deg)
            if self.rng.random() < 0.78:
                ent_s = enterable_placer.place_variant(
                    arch, sex, sey, deck_z, (yaw_deg + 180.0) % 360.0,
                    district=district, theme=theme,
                    archetype_ids=prof["enterable_archetypes"],
                    max_footprint_m=18.0, scale=0.95, ring=ring, band=band,
                    add_interior_light=True,
                    palette_override=ent_pal_ovr,
                )
                placed_enterables.append(ent_s)
            else:
                se_pid = self.rng.choice(flank_pool)
                se_sc = 0.68 if "32m" in se_pid else (0.86 if "24m" in se_pid else 0.98)
                arch.place(
                    se_pid, sex, sey, deck_z,
                    yaw=(yaw_deg + 180.0) % 360.0, scale=se_sc,
                    palette=pal, ring=ring, district=district,
                    is_building=True, building_weight=2, band=band,
                )

            # Quadrant 4 (SW): Tight flanking perimeter building closing SW block corner cleanly!
            swx, swy = _l2w(-12.2, -13.8, (cx, cy), yaw_deg)
            sw_pid = self.rng.choice(flank_pool)
            sw_sc = 0.68 if "32m" in sw_pid else (0.86 if "24m" in sw_pid else 0.98)
            arch.place(
                sw_pid, swx, swy, deck_z,
                yaw=(yaw_deg + 180.0) % 360.0, scale=sw_sc,
                palette=pal, ring=ring, district=district,
                is_building=True, building_weight=2, band=band,
            )

            # Dress the central alley with district-matched Tier-1 micro-kit props (`mkst_*` + theme props)!
            self.dress_alley_segment(
                arch, cx, cy, deck_z, yaw_deg,
                theme=theme, district=district,
                length_m=36.0, half_width_m=2.6,
                ring=ring, palette=pal, dense=True,
            )

        self.stats.procedural_back_alleys += 1
        self.stats.alleys_by_district[district] = self.stats.alleys_by_district.get(district, 0) + 1
        p0 = _l2w(-22.0, 0.0, (cx, cy), yaw_deg)
        p1 = _l2w(+22.0, 0.0, (cx, cy), yaw_deg)
        self.alley_waypoints.append({
            "district": district,
            "theme": theme,
            "points": [[round(p0[0], 2), round(p0[1], 2), round(deck_z, 2)], [round(p1[0], 2), round(p1[1], 2), round(deck_z, 2)]],
        })
        return {"enterables": placed_enterables, "center": (cx, cy, deck_z)}

    def build_back_alley_corridor(
        self,
        arch: Any,
        enterable_placer: Any,
        origin: tuple[float, float],
        yaw_deg: float,
        deck_z: float,
        *,
        theme: str = "underworld_grunge",
        district: str = "industrial_alley",
        palette: str = "arden_industrial_gritty",
        ring: int = 2,
        flank_north_archetypes: list[str] | None = None,
        flank_south_archetypes: list[str] | None = None,
        backdrop_silhouettes: list[str] | None = None,
        include_terminus_conduit: bool = True,
        corridor_name: str = "back_alley_corridor",
    ) -> dict[str, Any]:
        """Procedurally constructs a full, continuous ~85 m walkable multi-building back-alley corridor
        with wet drain-trench pavement (`urb_back_alley_16m`), optional covered noodle-conduit terminus
        (`cdi3_underworld_noodle_alley_block_24m`), 4 facing enterable interiors on BOTH flanks,
        overhead cable festoons, neon blade signs, noodle/blackmarket stalls, pipes, vents & backdrop towers!

        Zero hardcoded coordinates — placeable in ANY gritty/market/dockside district of ANY city!
        """
        # 1. Seal solid plinth deck recessed cleanly beneath the alley corridor (top at deck_z+0.06 -> ZERO plinth-curb z-fighting!)
        for plx in (-24.0, +24.0):
            px, py = _l2w(plx, 0.0, origin, yaw_deg)
            arch.place("urb_city_block_plinth_48m", px, py, deck_z - 0.16, yaw=yaw_deg, palette=palette, ring=ring, district=district)
            if hasattr(arch, "occ"):
                arch.occ.add(px, py, 25.0)

        surf_z = deck_z + 0.22

        # 2. Seamless paved dark industrial alley floor (`gw_plaza_courtyard_tile_16m` top Z=0.0 -> placed at surf_z -> 100% clean,
        #    leaving both flanking enterable doorways WIDE OPEN instead of walling them off behind service-pipe walls!)
        for alx in (-32.0, -16.0, 0.0, +16.0):
            ax, ay = _l2w(alx, 0.0, origin, yaw_deg)
            arch.place("gw_plaza_courtyard_tile_16m", ax, ay, surf_z, yaw=yaw_deg, palette=palette, ring=ring, district=district)
            self.stats.alley_segments += 1
        # Service-entry `urb_back_alley_16m` cleanly continuing the alley behind the open storefront stretch
        sbx, sby = _l2w(-48.0, 0.0, origin, yaw_deg)
        arch.place("urb_back_alley_16m", sbx, sby, surf_z, yaw=yaw_deg, palette=palette, ring=ring, district=district)
        self.stats.alley_segments += 1

        # 3. Covered Noodle Alley Conduit Terminus aligned straight onto our alley axis (`X=0` pass-through -> rot +90°!)
        if include_terminus_conduit:
            tx, ty = _l2w(+32.0, 0.0, origin, yaw_deg)
            arch.place(
                "cdi3_underworld_noodle_alley_block_24m",
                tx, ty, surf_z,
                yaw=(yaw_deg + 90.0) % 360.0,
                scale=1.0,
                palette=palette, ring=ring, district=district,
                is_building=True, building_weight=3, band="band1_core",
            )
            if hasattr(arch, "occ"):
                arch.occ.add(tx, ty, 18.0)
            self.stats.noodle_alley_conduits += 1

        # 4. 4 Enterable Interiors flanking BOTH sides of the alley with WIDE-OPEN doorways opening straight INWARD!
        #    Alley canyon runs along Y in [-3.8, +3.8]; Dive Diner front wall is at local Y=-6.83 -> place at ly=+10.9 m;
        #    Ship-Parts Garage / Blackmarket Den / Bounty Armory fronts are at local Y=-7.83 -> place at ly=±11.6 m!
        n_archs = flank_north_archetypes or [
            "cdi_interior_industrial_dive_diner_16m",
            "cdi2_interior_ship_parts_garage_20m",
        ]
        s_archs = flank_south_archetypes or [
            "cdi3_interior_blackmarket_smuggler_den_18m",
            "cdi2_interior_bounty_armory_guild_16m",
        ]
        ent_records: list[dict[str, Any]] = []
        ent_pal_ovr = palette if not palette.startswith("arden_") else None
        # North flank (yaw = yaw_deg -> -Y portal opens SOUTH straight into alley!)
        for idx_n, (lx_n, ly_n, aid) in enumerate(zip((-13.0, +10.5), (+10.9, +11.6), n_archs)):
            ex, ey = _l2w(lx_n, ly_n, origin, yaw_deg)
            rec = enterable_placer.place_variant(
                arch, ex, ey, surf_z, yaw_deg,
                district=district, theme=theme,
                archetype_ids=[aid], ring=ring, band="band1_core",
                add_portal_npc=True, add_interior_light=True,
                reserve_occ_radius=12.0,
                palette_override=ent_pal_ovr,
            )
            ent_records.append(rec)
        # South flank (yaw = yaw_deg + 180 -> -Y portal opens NORTH straight into alley!)
        for idx_s, (lx_s, ly_s, aid) in enumerate(zip((-12.0, +11.0), (-11.6, -11.6), s_archs)):
            ex, ey = _l2w(lx_s, ly_s, origin, yaw_deg)
            rec = enterable_placer.place_variant(
                arch, ex, ey, surf_z, (yaw_deg + 180.0) % 360.0,
                district=district, theme=theme,
                archetype_ids=[aid], ring=ring, band="band1_core",
                add_portal_npc=True, add_interior_light=True,
                reserve_occ_radius=12.0,
                palette_override=ent_pal_ovr,
            )
            ent_records.append(rec)

        # 5. Dense Hyper-Detail Tier-1 Alley Dressing (`mkst_*` + `mku_*` + `mkf_*`) placed STRICTLY on solid wall piers & overhead!
        #    Open doorways kept 100% UNOBSTRUCTED:
        #      North: lx in [-15.8..-11.8], lx in [+5.5..+13.0]
        #      South: lx in [-13.8..-9.2], lx in [+8.8..+13.2]
        #    Central pedestrian lane Y in [-2.1, +2.1] kept 100% CLEAR with FLUSH `mkst_recessed_trench_drain_grate_4m`!
        is_desert = (theme == "desert_bazaar")
        hero_props = [
            # Overhead spanning cable festoons & hanging industrial cage floodlights (ZERO head clip!)
            ("mku_overhead_cable_festoon_6m", -21.0, 0.0, 2.45,  90.0, 1.15),
            ("mku_overhead_cable_festoon_6m",  -7.0, 0.0, 2.65,  90.0, 1.15),
            ("mku_overhead_cable_festoon_6m",  +6.5, 0.0, 2.55,  90.0, 1.15),
            ("mku_overhead_cable_festoon_6m", +19.0, 0.0, 2.45,  90.0, 1.15),
            ("mku_hanging_cage_floodlight_2m", -14.0, 0.0, 4.30,  0.0, 1.05),
            ("mku_hanging_cage_floodlight_2m",  +1.0, 0.0, 4.35, 180.0, 1.05),
            ("mku_hanging_cage_floodlight_2m", +14.0, 0.0, 4.25,  0.0, 1.05),
            # Foreground solid piers (lx = -24..-20)
            ("mkst_street_food_synth_cart_3m" if is_desert else "mku_noodle_bar_counter_4m", -24.0, +2.85, 0.0, 0.0, 0.94),
            ("mku_flicker_noodle_sign_2m",      -24.0, +2.85, 2.34 if is_desert else 2.95,  0.0, 1.00),
            ("mku_blackmarket_stall_canopy_4m", -24.0, -2.85, 0.0, 180.0, 0.92),
            ("mku_worn_holo_menu_board_2m",     -19.6, -3.10, 0.0, 155.0, 0.94),
            ("mku_metal_milk_crate_stack_1m",   -20.4, +3.10, 0.0,  22.0, 1.00),
            # Midground solid piers BETWEEN enterable doorways (lx in [-5..+3])
            ("mkf_catenary_awning_4m" if is_desert else "mku_corrugated_alley_awning_4m", -2.4, +3.10, 0.35, 0.0, 0.96),
            ("mkst_cafe_bistro_patio_set_3m" if is_desert else "mku_oil_drum_spill_cluster_2m", -2.8, +2.70 if is_desert else +2.90, 0.0, 0.0 if is_desert else 35.0, 0.86 if is_desert else 0.92),
            ("mkst_parcel_drop_locker_bank_4m" if is_desert else "mku_grimy_vending_kiosk_2m", -2.6, -3.25 if is_desert else -3.05, 0.0, 180.0, 0.88 if is_desert else 0.96),
            ("mkst_civic_water_fountain_dispenser_2m" if is_desert else "mku_alley_dumpster_compactor_3m", +2.0, -3.10, 0.0, 180.0, 0.94 if is_desert else 0.88),
            ("mku_metal_milk_crate_stack_1m",    +3.8, -3.00, 0.0, -35.0, 1.00),
            # Far solid piers leading into Underworld / Bazaar Conduit (lx in [+16..+22])
            ("mkst_exterior_conduit_cable_tray_6m", +19.0, +3.58, 0.65,   0.0, 0.96),
            ("mku_chained_roll_shutter_4m",         +18.5, -3.55, 0.0,  180.0, 0.95),
            ("mkst_exterior_conduit_cable_tray_6m", -28.0, -3.58, 0.65, 180.0, 0.96),
            # Wall-mounted armored downward alley sconces (`mkst_wall_alley_sconce_pair_2m`) lining BOTH solid piers!
            ("mkst_wall_alley_sconce_pair_2m", -18.8, +3.55, 2.50,   0.0, 1.00),
            ("mkst_wall_alley_sconce_pair_2m",  -3.2, -3.55, 2.50, 180.0, 1.00),
            ("mkst_wall_alley_sconce_pair_2m",  +3.2, +3.55, 2.50,   0.0, 1.00),
            ("mkst_wall_alley_sconce_pair_2m", +17.8, -3.55, 2.50, 180.0, 1.00),
            # Dramatic vertical neon blade signs mounted FLUSH to upper alley walls (Z = +3.0..3.6 m, clear of doorways!)
            ("mku_vertical_neon_blade_sign_3m", -18.5, +3.48, 3.05, -90.0, 1.02),
            ("mku_vertical_neon_blade_sign_3m",  -5.5, -3.48, 3.25, +90.0, 1.02),
            ("mku_vertical_neon_blade_sign_3m",  +3.5, +3.48, 3.15, -90.0, 1.02),
            ("mku_vertical_neon_blade_sign_3m", +17.5, -3.48, 3.25, +90.0, 1.02),
            # FLUSH linear trench drainage grates down the center lane (`dz = -0.19` -> ZERO bulky tripping hazards!)
            ("mkst_recessed_trench_drain_grate_4m", -19.0,  0.0, -0.19, 0.0, 1.00),
            ("mkst_recessed_trench_drain_grate_4m",  -4.0,  0.0, -0.19, 0.0, 1.00),
            ("mkst_recessed_trench_drain_grate_4m", +12.0,  0.0, -0.19, 0.0, 1.00),
            # Street fire-suppression hydrant & overhead security turrets / fire-escape landings
            ("mkst_fire_suppression_hydrant_pylon_2m", -18.0, -3.15, 0.0, 180.0, 0.94),
            ("mku_security_camera_turret_1m",   -17.2, +3.35, 3.85, -45.0, 1.00),
            ("mku_security_camera_turret_1m",    +4.8, -3.35, 3.95, +135.0, 1.00),
            ("mku_rusted_fire_escape_landing_4m", -2.5, +3.55, 4.35,   0.0, 1.00),
            ("mku_rusted_fire_escape_landing_4m", +16.5, -3.55, 4.45, 180.0, 1.00),
        ]
        if is_desert:
            # Tatooine / Mos Eisley overhead draped multilayer cloth sun-tarps, salvage bazaar stalls & moisture gear!
            hero_props.extend([
                ("sh2_multilayer_catenary_canopy_8m", -14.0,  0.0, 0.72,  90.0, 0.96),
                ("sh2_multilayer_catenary_canopy_8m",  +0.5,  0.0, 0.80,  90.0, 0.96),
                ("sh2_multilayer_catenary_canopy_8m", +13.5,  0.0, 0.70,  90.0, 0.96),
                ("sh2_bazaar_salvage_stall_4m",        -2.2, -3.15, 0.0, 180.0, 0.90),
                ("sh2_moisture_cistern_cluster",      +19.2, -3.20, 0.0, 160.0, 0.85),
                ("sh2_scrap_cargo_stack",             -19.8, +3.10, 0.0,  18.0, 0.85),
                ("mkf_atmo_condenser_fin_unit",        +4.2, +3.25, 0.0,   0.0, 0.94),
                ("mkst_pedestrian_overhead_wayfinding_arch_8m", -27.5, 0.0, 0.0, 90.0, 0.92),
                ("mkst_solar_shade_pergola_6m",        -1.5, +2.85, 0.0,   0.0, 0.88),
            ])
        for pid, lx, ly, dz, ryaw, sc in hero_props:
            px, py = _l2w(lx, ly, origin, yaw_deg)
            arch.place(pid, px, py, surf_z + dz, yaw=(yaw_deg + ryaw) % 360.0, scale=sc, palette=palette, ring=ring, district=district)
            self._track_prop(pid)

        # 6. Warm/Neon Practical Alley Lights down the corridor (UE 5.8 + Cycles!)
        for lx_l, col_l in ((-22.0, [1.0, 0.56, 0.24]), (-6.0, [1.0, 0.26, 0.58]), (+10.0, [0.24, 0.92, 0.98]), (+26.0, [1.0, 0.62, 0.22])):
            px, py = _l2w(lx_l, 0.0, origin, yaw_deg)
            arch.add_light("alley_neon_lamp", px, py, surf_z + 4.4, col_l, 18000, 16.0)

        # 7. Rising Sci-Fi Backdrop Silhouettes framing the alley canyon behind the enterables!
        backdrops = backdrop_silhouettes or [
            "cdi2_weathered_foundry_brewery_32m",
            "cdi2_modular_container_flats_32m",
            "cdi_brutalist_concrete_tenement_32m",
        ]
        for b_i, (blx, bly, byaw_off) in enumerate(((-8.0, +38.0, 0.0), (+24.0, +38.0, 90.0), (+6.0, -38.0, 180.0), (+58.0, +8.0, -90.0))):
            bx, by = _l2w(blx, bly, origin, yaw_deg)
            if not (hasattr(arch, "occ") and arch.occ.overlaps(bx, by, 14.0)):
                arch.place("urb_city_block_plinth_48m", bx, by, deck_z, yaw=yaw_deg, palette=palette, ring=ring, district=district)
                arch.place(
                    backdrops[b_i % len(backdrops)],
                    bx, by, surf_z,
                    yaw=(yaw_deg + byaw_off) % 360.0,
                    scale=1.0, palette=palette, ring=ring, district=district,
                    is_building=True, building_weight=3, band="band1_core",
                )
                if hasattr(arch, "occ"):
                    arch.occ.add(bx, by, 22.0)

        self.stats.procedural_back_alleys += 1
        self.stats.alleys_by_district[district] = self.stats.alleys_by_district.get(district, 0) + 1

        # Record clean continuous walk-path straight through the alley!
        wp_pts = []
        for lx_w in (-40.0, -24.0, -8.0, +8.0, +24.0, +42.0):
            wx, wy = _l2w(lx_w, 0.0, origin, yaw_deg)
            wp_pts.append([round(wx, 2), round(wy, 2), round(surf_z, 2)])
        self.alley_waypoints.append({"name": corridor_name, "district": district, "theme": theme, "points": wp_pts})

        return {
            "origin": origin,
            "yaw_deg": yaw_deg,
            "surf_z": surf_z,
            "enterables": ent_records,
            "walk_points": wp_pts,
        }

    def connect_stepped_terraces_with_stairs(
        self,
        arch: Any,
        tile_map: dict[tuple[int, int], tuple[float, float, float]],
        *,
        pitch_m: float,
        palette: str,
        district: str,
        ring: int = 3,
        prefer_ramp: bool = False,
        max_stairs: int = 12,
        stair_style: str = "auto",
    ) -> int:
        """Automatically scans adjacent stepped paved terrace tiles `(ix, iy) -> (wx, wy, tz)` and stamps
        properly aligned `gw_concrete_grand_stairs_8m` (`4.0 m` rise along `+X`), `gw_access_ramp_12m`
        (`3.6 m` rise along `+X`), and/or illuminated `mkst_hillside_stair_railing_flight_4m`
        (`1.6 m` rise along `+Y` -> `yaw = ang - 90°`) bridging every `1.2–5.2 m` elevation step cleanly!"""
        placed = 0
        seen_pairs: set[tuple[tuple[int, int], tuple[int, int]]] = set()
        for (ix, iy), (wx, wy, tz) in sorted(tile_map.items()):
            for dx, dy in ((1, 0), (0, 1)):
                nb = (ix + dx, iy + dy)
                if nb not in tile_map:
                    continue
                pair = ((ix, iy), nb)
                if pair in seen_pairs:
                    continue
                seen_pairs.add(pair)
                nwx, nwy, ntz = tile_map[nb]
                dz = ntz - tz
                adz = abs(dz)
                if not (1.2 <= adz <= 5.2):
                    continue
                if placed >= max_stairs:
                    return placed

                # Direction from LOWER tile -> UPPER tile
                if dz > 0:
                    lo_x, lo_y, lo_z = wx, wy, tz
                    hi_x, hi_y, hi_z = nwx, nwy, ntz
                else:
                    lo_x, lo_y, lo_z = nwx, nwy, ntz
                    hi_x, hi_y, hi_z = wx, wy, tz

                ang = math.degrees(math.atan2(hi_y - lo_y, hi_x - lo_x))
                dist_xy = max(1.0, math.hypot(hi_x - lo_x, hi_y - lo_y))
                ux, uy = (hi_x - lo_x) / dist_xy, (hi_y - lo_y) / dist_xy
                edge_dist = 0.5 * pitch_m

                if adz < 2.4:
                    # Sleek single `mkst_hillside_stair_railing_flight_4m` (climbs 1.6m along +Y -> yaw = ang - 90°!)
                    sx = lo_x + ux * (edge_dist - 2.0)
                    sy = lo_y + uy * (edge_dist - 2.0)
                    arch.place(
                        "mkst_hillside_stair_railing_flight_4m",
                        sx, sy, lo_z + 0.14,
                        yaw=(ang - 90.0) % 360.0, scale=1.0,
                        palette=palette, ring=ring, district=district,
                    )
                    self._track_prop("mkst_hillside_stair_railing_flight_4m")
                    self.stats.mkst_stair_flights_placed += 1
                    placed += 1
                elif (not prefer_ramp) and (stair_style == "railing_flight" or (stair_style == "auto" and adz <= 3.6 and (ix + iy) % 2 == 1)):
                    # Twin continuous `mkst_hillside_stair_railing_flight_4m` cascade bridging 2.8–3.6 m smoothly!
                    for fi, (f_dist, f_z) in enumerate(((edge_dist - 4.0, lo_z + 0.14), (edge_dist, lo_z + 1.74))):
                        sx = lo_x + ux * f_dist
                        sy = lo_y + uy * f_dist
                        arch.place(
                            "mkst_hillside_stair_railing_flight_4m",
                            sx, sy, f_z,
                            yaw=(ang - 90.0) % 360.0, scale=1.0,
                            palette=palette, ring=ring, district=district,
                        )
                        self._track_prop("mkst_hillside_stair_railing_flight_4m")
                        self.stats.mkst_stair_flights_placed += 1
                    placed += 1
                else:
                    # Place grand stair / ramp tucked cleanly along the seam shifted toward the lower side!
                    sx = lo_x + ux * (edge_dist - 4.2)
                    sy = lo_y + uy * (edge_dist - 4.2)
                    part_id = "gw_access_ramp_12m" if prefer_ramp else "gw_concrete_grand_stairs_8m"
                    arch.place(part_id, sx, sy, lo_z + 0.12, yaw=ang, scale=1.0, palette=palette, ring=ring, district=district)
                    placed += 1
                    if prefer_ramp:
                        self.stats.hillside_ramps_placed += 1
                    else:
                        self.stats.hillside_stairs_placed += 1
        return placed

    def build_dense_packed_city_block(
        self,
        arch: Any,
        cx: float,
        cy: float,
        z: float,
        yaw_deg: float,
        *,
        tier_label: str,
        district: str,
        palette_primary: str,
        palette_secondary: str,
        plinth_palette: str,
        street_props: tuple[str, ...] | list[str],
        hero_parts: tuple[str, ...] | list[str],
        tower_parts: tuple[str, ...] | list[str] = (),
        allow_luxury_towers: bool = False,
        height_multiplier: float = 1.0,
        ring: int = 2,
        band: str = "band1_core",
        variant_hash: int = 0,
        is_civic_pocket_plaza: bool = False,
        in_sightline_cone: bool = False,
        pathway_theme: str = "midtown_civic",
        omit_block_plinth: bool = False,
        is_hillside_block: bool = False,
    ) -> dict[str, Any]:
        """Packs a `48 × 48 m` city-block parcel to `>= 62–78%` built building footprint with
        perimeter buildings flush along street edges, non-uniform organic street-to-street alleys
        (6 topologies × 4 vibe variants), or lush landscaped pocket courtyards (ZERO giant beige plinths!)."""
        deck_z = z + 0.22
        rot = (yaw_deg + [0.0, 90.0, 180.0, -90.0][variant_hash % 4]) % 360.0
        placed_bldgs = 0
        block_kind = "perimeter_pack"

        def _p(pid: str, lx: float, ly: float, ryaw: float = 0.0, sc: float = 1.0,
               pal: str | None = None, is_b: bool = True, bw: int = 2, dz: float = 0.0) -> None:
            nonlocal placed_bldgs
            wx, wy = _l2w(lx, ly, (cx, cy), yaw_deg)
            arch.place(
                pid, wx, wy, deck_z + dz,
                yaw=(yaw_deg + ryaw) % 360.0, scale=sc,
                palette=pal or palette_primary, ring=ring, district=district,
                is_building=is_b, building_weight=bw if is_b else 0, band=band,
            )
            if is_b:
                placed_bldgs += bw

        def _emit_nonuniform_organic_alley(
            bldg_pool: list[str],
            vibe_default: str,
            seed_idx: int,
        ) -> str:
            """Carves a true non-uniform street-to-street alley across this 48×48 m parcel using
            6 distinct organic topologies (dogleg_z, l_corner, t_junction_branch, micro_courtyard_pass,
            short_cut, stepped_hillside_lane) and 4 district vibe variants."""
            if is_hillside_block and (seed_idx % 4 == 0):
                topo = "stepped_hillside_lane"
            else:
                topo = (
                    "dogleg_z",
                    "l_corner",
                    "t_junction_branch",
                    "micro_courtyard_pass",
                    "short_cut",
                    "stepped_hillside_lane",
                )[seed_idx % 6]

            # Pick 1 of 4 distinct district vibe variants
            if tier_label == "seedy_tenement" or pathway_theme in ("underworld_grunge",):
                vibe = "night_market" if (seed_idx % 2 == 0) else "industrial_service"
            elif tier_label == "industrial_yard":
                vibe = "industrial_service"
            elif topo == "stepped_hillside_lane":
                vibe = "stepped_stone"
            elif pathway_theme in ("concord_pristine", "neighborhood_cozy"):
                vibe = "leafy_courtyard" if (seed_idx % 3 != 0) else "night_market"
            else:
                vibe = vibe_default

            def _b_sc(pid_q: str, tight: float = 0.86) -> float:
                return tight if "24m" in pid_q else (0.72 if "32m" in pid_q else 0.94)

            if topo == "dogleg_z":
                # Classic Z-bend / Dog-leg alley (48-56 m total path):
                # Enters West at ly=-9.5 -> jogs 90° through center (lx=0) -> exits East at ly=+9.5!
                # Flanking buildings nestle tightly into the offset Z-pockets!
                p_nw = self.rng.choice(bldg_pool)
                p_se = self.rng.choice(bldg_pool)
                p_ne = self.rng.choice(bldg_pool)
                p_sw = self.rng.choice(bldg_pool)
                _p(p_nw, -12.5, +11.5, 0.0, _b_sc(p_nw, 0.88), pal=palette_primary, bw=3)
                _p(p_se, +12.5, -11.5, 180.0, _b_sc(p_se, 0.88), pal=palette_secondary, bw=3)
                _p(p_ne, +13.8, +18.2, 0.0, _b_sc(p_ne, 0.72), pal=palette_secondary, bw=2)
                _p(p_sw, -13.8, -18.2, 180.0, _b_sc(p_sw, 0.72), pal=palette_primary, bw=2)
                # Strictly non-overlapping Z-bend arms meeting at clean open corner landing plazas:
                # West arm x=[-23.18..-7.82], y=[-11.88..-6.12]; Center jog x=[-2.22..+2.22], y=[-5.92..+5.92];
                # East arm x=[+7.82..+23.18], y=[+6.12..+11.88] -> ZERO overlap & ZERO gantry intrusion!
                _p("urb_back_alley_16m", -15.5, -9.0, 0.0, 0.96, pal=plinth_palette, is_b=False, dz=-0.10)
                _p("urb_back_alley_16m", 0.0, 0.0, 90.0, 0.74, pal=plinth_palette, is_b=False, dz=-0.10)
                _p("urb_back_alley_16m", +15.5, +9.0, 0.0, 0.96, pal=plinth_palette, is_b=False, dz=-0.10)
                alley_len_m, alley_w_m = 54.0, 4.8
            elif topo == "l_corner":
                # L-turn alley (36-40 m): enters West street (ly=-1.5) -> turns 90° around corner landmark -> exits cross-street!
                flip_y = 1.0 if (seed_idx % 2 == 0) else -1.0
                p_hero = self.rng.choice(hero_parts) if hero_parts else self.rng.choice(bldg_pool)
                _p(p_hero, +10.5, -10.5 * flip_y, 90.0, 0.84, pal=palette_primary, bw=3)
                _p(self.rng.choice(bldg_pool), -13.0, +13.5 * flip_y, 0.0, 0.84, pal=palette_secondary, bw=2)
                _p(self.rng.choice(bldg_pool), -13.0, -14.5 * flip_y, 180.0, 0.84, pal=palette_primary, bw=2)
                _p(self.rng.choice(bldg_pool), +14.5, +13.5 * flip_y, -90.0, 0.82, pal=palette_secondary, bw=2)
                _p("urb_back_alley_16m", -13.5, -1.5 * flip_y, 0.0, 0.96, pal=plinth_palette, is_b=False, dz=-0.10)
                _p("urb_back_alley_16m", +1.5, +13.0 * flip_y, 90.0, 1.04, pal=plinth_palette, is_b=False, dz=-0.10)
                alley_len_m, alley_w_m = 38.0, 5.2
            elif topo == "micro_courtyard_pass":
                # Widened open-air interior 11x12 m pocket micro-courtyard connected to bounding streets by offset alleys!
                for qlx, qly, qry, pal_q in (
                    (-13.4, +13.4, 0.0, palette_primary),
                    (+13.4, +13.4, 90.0, palette_secondary),
                    (-13.4, -13.4, -90.0, palette_secondary),
                    (+13.4, -13.4, 180.0, palette_primary),
                ):
                    pid_q = self.rng.choice(bldg_pool)
                    _p(pid_q, qlx, qly, qry, _b_sc(pid_q, 0.86), pal=pal_q, bw=2)
                # Offset entry/exit arms opening cleanly into an UNOBSTRUCTED open-air interior courtyard!
                _p("urb_back_alley_16m", -16.2, -2.5, 0.0, 0.92, pal=plinth_palette, is_b=False, dz=-0.10)
                _p("urb_back_alley_16m", +16.2, +2.5, 0.0, 0.92, pal=plinth_palette, is_b=False, dz=-0.10)
                # Micro-courtyard centerpiece matched to vibe!
                if vibe == "leafy_courtyard":
                    _p("mkhs_sculpted_olive_tree_planter_3m", 0.0, +1.5, 0.0, 1.08, is_b=False)
                    _p("mkst_cafe_bistro_patio_set_3m", -3.2, -2.2, 0.0, 0.92, is_b=False)
                    _p("mkf_civic_planter_bench_4m", +3.4, -2.6, 180.0, 0.92, is_b=False)
                elif vibe == "night_market":
                    _p("mku_noodle_bar_counter_4m", -2.8, +3.2, 0.0, 0.95, is_b=False)
                    _p("mkvm_alley_overhead_lantern_span_6m", 0.0, 0.0, 90.0, 1.35, is_b=False, dz=4.2)
                    _p("mkst_street_food_synth_cart_3m", +3.0, -3.0, 180.0, 0.95, is_b=False)
                else:
                    _p("mkst_kinetic_plaza_wind_sculpture_5m", 0.0, 0.0, 0.0, 0.85, is_b=False)
                    _p("mkst_tall_civic_streetlamp_7m", +4.0, +4.0, 0.0, 0.92, is_b=False)
                alley_len_m, alley_w_m = 46.0, 6.8
            elif topo == "short_cut":
                # Tight 22 m service cut through a staggered twin-block layout (4.0 m narrow lane!)
                p_main = self.rng.choice(hero_parts) if hero_parts else self.rng.choice(bldg_pool)
                _p(p_main, -11.5, 0.0, 0.0, 0.88, pal=palette_primary, bw=4)
                _p(self.rng.choice(bldg_pool), +13.5, +13.2, 0.0, 0.84, pal=palette_secondary, bw=2)
                _p(self.rng.choice(bldg_pool), +13.5, -13.2, 180.0, 0.84, pal=palette_primary, bw=2)
                _p("urb_back_alley_16m", +11.5, 0.0, 0.0, 0.90, pal=plinth_palette, is_b=False, dz=-0.10)
                _p("urb_back_alley_16m", +2.5, +14.5, 90.0, 0.92, pal=plinth_palette, is_b=False, dz=-0.10)
                _p("urb_back_alley_16m", +2.5, -14.5, 90.0, 0.92, pal=plinth_palette, is_b=False, dz=-0.10)
                alley_len_m, alley_w_m = 24.0, 4.0
            elif topo == "stepped_hillside_lane":
                # Stepped stone hillside alley with illuminated stair flight + trench drains!
                for qlx, qly, qry, pal_q in (
                    (-13.0, +13.6, 0.0, palette_primary),
                    (+13.0, +13.6, 0.0, palette_secondary),
                    (-13.0, -13.6, 180.0, palette_secondary),
                    (+13.0, -13.6, 180.0, palette_primary),
                ):
                    pid_q = self.rng.choice(bldg_pool)
                    _p(pid_q, qlx, qly, qry, _b_sc(pid_q, 0.84), pal=pal_q, bw=2)
                for alx in (-16.0, 0.0, +16.0):
                    _p("urb_back_alley_16m", alx, 0.0, 0.0, 1.0, pal=plinth_palette, is_b=False, dz=-0.10)
                _p("mkvm_narrow_alley_stair_flight_4m", 0.0, 0.0, 0.0, 0.96, pal=palette_primary, is_b=False, dz=-0.04)
                _p("mkst_pedestrian_overhead_wayfinding_arch_8m", -18.5, 0.0, 90.0, 0.82, pal=palette_primary, is_b=False)
                alley_len_m, alley_w_m = 48.0, 5.4
            else:
                # `t_junction_branch`: Wide 5.8 m market lane + perpendicular side-street T-branch + entry arch!
                for qlx, qly, qry, pal_q in (
                    (-13.2, +14.0, 0.0, palette_primary),
                    (+13.2, +14.0, 0.0, palette_secondary),
                    (-13.2, -14.0, 180.0, palette_secondary),
                    (+13.2, -14.0, 180.0, palette_primary),
                ):
                    pid_q = self.rng.choice(bldg_pool)
                    _p(pid_q, qlx, qly, qry, _b_sc(pid_q, 0.84), pal=pal_q, bw=2)
                for alx in (-16.0, 0.0, +16.0):
                    _p("urb_back_alley_16m", alx, 0.0, 0.0, 1.0, pal=plinth_palette, is_b=False, dz=-0.10)
                branch_y = +16.0 if (seed_idx % 2 == 0) else -16.0
                _p("urb_back_alley_16m", 0.0, branch_y, 90.0, 1.0, pal=plinth_palette, is_b=False, dz=-0.10)
                _p("mkhs_illuminated_arch_portal_4m", -19.0, 0.0, 90.0, 1.08, pal=palette_primary, is_b=False)
                alley_len_m, alley_w_m = 48.0, 6.0

            # Vibe-specific mouth & interior dressing (anchored squarely over each topology's open lane!)
            dress_x, dress_y = (-15.5, -9.0) if topo == "dogleg_z" else ((-13.5, -1.5) if topo == "l_corner" else (-14.0, 0.0))
            sign_x, sign_y = (+15.5, +12.4) if topo == "dogleg_z" else (+12.0, +3.6)
            if vibe == "night_market":
                _p("mkvm_alley_overhead_lantern_span_6m", dress_x, dress_y, 90.0, 1.24, is_b=False, dz=4.1)
                _p("mku_vertical_neon_blade_sign_3m", sign_x, sign_y, 180.0, 1.0, is_b=False, dz=3.2)
            elif vibe == "industrial_service":
                _p("mku_overhead_cable_festoon_6m", dress_x, dress_y, 90.0, 1.35, is_b=False, dz=3.8)
                _p("mku_tangled_pipe_manifold_4m", sign_x, -sign_y, 0.0, 0.92, is_b=False)
            elif vibe == "leafy_courtyard":
                _p("mkhs_sculpted_olive_tree_planter_3m", dress_x, dress_y + 3.2, 0.0, 0.92, is_b=False)
                _p("mkst_wall_alley_sconce_pair_2m", sign_x, -sign_y, 0.0, 1.0, is_b=False, dz=2.6)
            else:
                _p("mkst_recessed_trench_drain_grate_4m", -8.0 if topo != "dogleg_z" else -15.5, 0.0 if topo != "dogleg_z" else -9.0, 0.0, 1.0, is_b=False, dz=-0.02)
                _p("mkst_recessed_trench_drain_grate_4m", +8.0 if topo != "dogleg_z" else +15.5, 0.0 if topo != "dogleg_z" else +9.0, 0.0, 1.0, is_b=False, dz=-0.02)

            self.stats.topology_counts[topo] = self.stats.topology_counts.get(topo, 0) + 1
            self.stats.vibe_counts[vibe] = self.stats.vibe_counts.get(vibe, 0) + 1
            samp_list = self.stats.topology_samples.setdefault(topo, [])
            if len(samp_list) < 12:
                samp_list.append({
                    "x": round(cx, 1), "y": round(cy, 1), "z": round(deck_z, 2),
                    "yaw": round(yaw_deg, 1), "district": district, "vibe": vibe,
                    "length_m": alley_len_m, "width_m": alley_w_m,
                })
            return topo

        # --- 1. INDUSTRIAL CARGO / LOGISTICS BLOCKS (>= 60% packed depots, silos, stacks & gantries!) ---
        if tier_label == "industrial_yard":
            if not omit_block_plinth:
                arch.place("urb_city_block_plinth_48m", cx, cy, z, yaw=yaw_deg, palette=plinth_palette, ring=ring, district=district)
            mode = variant_hash % 4
            if mode == 0:
                # Heavy Container Vault / Warehouse + flanking Container Stacks + Ore Silo + Pipework
                _p(self.rng.choice(["cg1_automated_container_vault_44m", "cg1_sorting_warehouse_interior_44m"]), -3.0, +9.0, 0.0, 0.90, bw=3)
                _p("rf3_container_stack_block_16m", -14.0, -14.5, 0.0, 1.04, bw=2)
                _p("rf3_container_stack_block_16m", +4.0, -14.5, 0.0, 1.02, bw=2)
                _p("rf3_ore_hopper_silo_24m", +17.5, -13.0, 90.0, 0.68, bw=2)
                _p("gw_industrial_deckway_16m", 0.0, -4.5, 0.0, 1.0, is_b=False)
                _p(self.rng.choice(street_props), +16.0, -2.5, 0.0, 1.0, is_b=False)
            elif mode == 1:
                # Straddle Gantry Crane straddling twin stacked container rows + workshop hall!
                _p("rf3_straddle_gantry_crane_42m", 0.0, -7.0, 0.0, 0.88, bw=2)
                _p("rf3_container_stack_block_16m", -10.0, -7.0, 0.0, 1.04, bw=2)
                _p("rf3_container_stack_block_16m", +10.0, -7.0, 0.0, 1.04, bw=2)
                _p("cdi2_weathered_foundry_brewery_32m", -7.0, +13.0, 0.0, 0.84, bw=3)
                _p("rf3_ore_hopper_silo_24m", +15.0, +13.0, 0.0, 0.72, bw=2)
            elif mode == 2:
                # Cryo Tank Monolith + Sawtooth Workshop + Freight Depot + Container Stacks
                _p("rf3_cryo_tank_monolith_32m", -6.5, +10.0, 0.0, 0.88, bw=3)
                _p("cdi_sawtooth_workshop_lofts_32m", +6.5, -12.0, 180.0, 0.84, bw=3)
                _p("rf3_container_stack_block_16m", -15.5, -14.0, 90.0, 1.02, bw=2)
                _p("rf3_container_stack_block_16m", +16.5, +12.0, 90.0, 0.98, bw=2)
            else:
                # Dense Freight Rail Yard + Flanking Warehouse & Stacked Pods
                arch.place("urb_freight_rail_yard_48m", cx, cy, z, yaw=rot, palette=palette_primary, ring=ring, district=district, is_building=True, building_weight=4, band=band)
                _p("rf3_container_stack_block_16m", -15.5, +15.5, 0.0, 0.96, bw=2)
                _p("rf3_container_stack_block_16m", +15.5, -15.5, 0.0, 0.96, bw=2)
                _p("sh3_gantry_repair_arch_16m", +14.5, +14.5, 90.0, 0.95, bw=1)
            block_kind = "industrial_dense"
            return {"kind": block_kind, "buildings": placed_bldgs}

        # --- 2. SEEDY UNDERWORLD / TENEMENT BLOCKS (ZERO luxury towers, 70%+ packed canyon density!) ---
        if tier_label == "seedy_tenement":
            if not omit_block_plinth:
                arch.place("urb_city_block_plinth_48m", cx, cy, z, yaw=yaw_deg, palette=plinth_palette, ring=ring, district=district)
            seedy_large = [
                "cdi2_modular_container_flats_32m",
                "cdi_brutalist_concrete_tenement_32m",
                "cdi2_weathered_foundry_brewery_32m",
                "cdi_sawtooth_workshop_lofts_32m",
            ]
            seedy_med = [
                "cdi3_underworld_noodle_alley_block_24m",
                "sh3_cantina_vault_shell_16m",
                "sh3_cliff_terrace_bazaar_16m",
                "sh3_crashed_nacelle_hab_16m",
            ]
            mode = variant_hash % 3
            if mode == 0 and (not pathway_theme.startswith("desert_")):
                topo_used = _emit_nonuniform_organic_alley(seedy_med, "night_market", variant_hash)
                block_kind = f"seedy_alley_{topo_used}"
                return {"kind": block_kind, "buildings": placed_bldgs}
            elif mode == 0:
                # Desert/legacy fallback (Mos Karran untouched)
                for qlx, qly, qry, pal_q in (
                    (-12.8, +13.0, 0.0, palette_primary),
                    (+12.8, +13.0, 90.0, palette_secondary),
                    (-12.8, -13.0, -90.0, palette_secondary),
                    (+12.8, -13.0, 180.0, palette_primary),
                ):
                    pid_q = self.rng.choice(seedy_med)
                    sc_q = 0.86 if "24m" in pid_q else 1.06
                    _p(pid_q, qlx, qly, qry, sc_q, pal=pal_q, bw=2)
                self.dress_alley_segment(arch, cx, cy, deck_z, yaw_deg, theme="underworld_grunge", district=district, length_m=42.0, half_width_m=2.3, ring=ring, palette=palette_primary)
            elif mode == 1:
                # L-packed Brutalist Tenement + Noodle Alley Block + Shanty Bazaar Annexes
                _p(self.rng.choice(seedy_large), -7.5, +10.0, 0.0, 0.88, pal=palette_primary, bw=3)
                _p("cdi3_underworld_noodle_alley_block_24m", +12.0, -11.5, 180.0, 0.90, pal=palette_secondary, bw=3)
                _p(self.rng.choice(["sh3_cantina_vault_shell_16m", "sh3_cliff_terrace_bazaar_16m"]), -13.5, -13.5, 180.0, 1.08, pal=palette_secondary, bw=2)
                _p("sh3_bazaar_canopy_vault_12m", +15.5, +13.0, -90.0, 1.05, pal=palette_primary, bw=1)
                _p(self.rng.choice(street_props), +2.0, -2.0, 0.0, 0.96, is_b=False)
            else:
                # Twin parallel weathered tenement slabs framing a continuous 48 m street-to-street service alley!
                _p(self.rng.choice(seedy_large), -6.5, +13.2, 0.0, 0.85, pal=palette_primary, bw=3)
                _p(self.rng.choice(seedy_large), +6.5, -13.2, 180.0, 0.85, pal=palette_secondary, bw=3)
                _p("sh3_water_cistern_silo_14m", +16.5, +13.5, 0.0, 0.92, pal=palette_secondary, bw=1)
                _p("sh3_gantry_repair_arch_16m", -16.5, -13.5, 90.0, 0.92, pal=palette_primary, bw=1)
                for alx in (-16.0, 0.0, +16.0):
                    _p("urb_back_alley_16m", alx, 0.0, 0.0, 1.0, pal=plinth_palette, is_b=False, dz=-0.10)
                self.dress_alley_segment(arch, cx, cy, deck_z, yaw_deg, theme="underworld_grunge", district=district, length_m=42.0, half_width_m=2.3, ring=ring, palette=palette_primary)
            block_kind = "seedy_dense"
            return {"kind": block_kind, "buildings": placed_bldgs}

        # --- 3. DELIBERATE RICH LANDSCAPED CIVIC POCKET PLAZA (strictly framed & richly landscaped, ZERO barren grey!) ---
        if is_civic_pocket_plaza:
            if not omit_block_plinth:
                arch.place("urb_city_block_plinth_48m", cx, cy, z, yaw=yaw_deg, palette=plinth_palette, ring=ring, district=district)
            # Frame North & East edges with crisp colonnaded shopfront arcades & conservatory dome so plaza feels enclosed!
            _p("urb_shopfront_arcade_24m", -10.0, +19.0, 0.0, 0.98, pal=palette_primary, bw=2)
            _p("urb_shopfront_arcade_24m", +12.0, +19.0, 0.0, 0.96, pal=palette_primary, bw=2)
            _p("ard_botanical_conservatory_dome_18m", -13.5, -12.5, 25.0, 0.92, pal=palette_primary, bw=2)
            # Landscaped stone court + fountain + reflecting basins + lush trees + pergolas + cafe patios!
            for gx in (-8.0, +8.0):
                for gy in (-6.0, +6.0):
                    _p("gw_plaza_courtyard_tile_16m", gx, gy, 0.0, 1.0, pal=plinth_palette, is_b=False)
            _p("mkhs_tiered_marble_fountain_6m", +4.0, -2.0, 0.0, 1.0, pal=palette_primary, is_b=False)
            _p("mkhs_reflecting_pool_jet_basin_4m", +4.0, +6.5, 0.0, 1.0, pal=palette_primary, is_b=False)
            _p("mkhs_reflecting_pool_jet_basin_4m", +12.5, -2.0, 90.0, 1.0, pal=palette_primary, is_b=False)
            for tlx, tly, tsc in ((-15.5, +4.0, 1.15), (+16.0, +8.5, 1.15), (+16.0, -12.5, 1.15), (-4.0, -15.5, 1.12)):
                _p("mkhs_sculpted_olive_tree_planter_3m", tlx, tly, tlx * 3.0, tsc, pal=palette_primary, is_b=False)
            _p("mkst_solar_shade_pergola_6m", +13.0, -12.0, 180.0, 1.0, pal=palette_primary, is_b=False)
            _p("mkst_cafe_bistro_patio_set_3m", +13.0, -9.5, 180.0, 1.0, pal=palette_primary, is_b=False)
            _p("mkst_terraced_amphitheater_bench_6m", -4.0, -9.0, 45.0, 1.0, pal=palette_primary, is_b=False)
            _p("mkst_tall_civic_streetlamp_7m", -5.0, +9.0, 0.0, 1.0, pal=palette_primary, is_b=False)
            _p("mkst_tall_civic_streetlamp_7m", +14.5, +4.5, 0.0, 1.0, pal=palette_primary, is_b=False)
            block_kind = "civic_landscaped_plaza"
            return {"kind": block_kind, "buildings": placed_bldgs}

        # --- 4. URBAN CORE / RESIDENTIAL / COMMERCIAL / RESEARCH BLOCKS (>= 66–80% built footprint!) ---
        # A. Classic 48 m full-block perimeter architecture (already 72-82% built, ZERO empty grey!)
        if variant_hash % 10 in (0, 1) and tier_label not in ("research_campus",):
            arch.place("urb_courtyard_block_48m", cx, cy, z, yaw=rot, palette=palette_primary, ring=ring, district=district, is_building=True, building_weight=5, band=band)
            # Dress inner courtyard with sculpted trees, pergola & seating so aerials NEVER see bare grey court!
            _p("mkhs_sculpted_olive_tree_planter_3m", -4.5, -4.5, 15.0, 1.10, is_b=False)
            _p("mkhs_sculpted_olive_tree_planter_3m", +4.5, +4.5, 110.0, 1.10, is_b=False)
            _p("mkst_cafe_bistro_patio_set_3m", 0.0, 0.0, 20.0, 0.96, is_b=False)
            return {"kind": "courtyard_block_48m", "buildings": 5}

        if variant_hash % 10 == 2 and tier_label not in ("research_campus", "working_mixed"):
            arch.place("urb_commercial_galleria_48m", cx, cy, z, yaw=rot, palette=palette_primary, ring=ring, district=district, is_building=True, building_weight=5, band=band)
            return {"kind": "commercial_galleria_48m", "buildings": 5}

        if variant_hash % 10 in (3, 4) and tier_label not in ("research_campus",):
            p1 = _l2w(0.0, -11.5, (cx, cy), yaw_deg)
            p2 = _l2w(0.0, +11.5, (cx, cy), yaw_deg)
            arch.place("urb_dense_midrise_row_48m", p1[0], p1[1], z, yaw=yaw_deg, palette=palette_primary, ring=ring, district=district, is_building=True, building_weight=4, band=band)
            arch.place("urb_dense_midrise_row_48m", p2[0], p2[1], z, yaw=(yaw_deg + 180.0) % 360.0, palette=palette_secondary, ring=ring, district=district, is_building=True, building_weight=4, band=band)
            return {"kind": "dense_midrise_twin_row", "buildings": 8}

        # B. Luxury Tower / Civic Landmark + Tight L-Shaped Perimeter Annexes + Landscaped Pocket Courtyard!
        if not omit_block_plinth:
            arch.place("urb_city_block_plinth_48m", cx, cy, z, yaw=yaw_deg, palette=plinth_palette, ring=ring, district=district)

        annex_wide = (
            ["ard_crew_habitat_terrace_18m", "st2_arcade_townhouse_wide_20m"]
            if tier_label == "research_campus"
            else ["cdi3_hillside_terrace_townhomes_24m", "st2_arcade_townhouse_wide_20m", "urb_shopfront_arcade_24m", "ard_crew_habitat_terrace_18m"]
        )
        annex_narrow = (
            ["hs3_geodesic_agri_dome_14m", "st2_arcade_townhouse_narrow_12m"]
            if tier_label == "research_campus"
            else ["st2_arcade_townhouse_narrow_12m", "ard_crew_habitat_terrace_18m", "hs3_drop_hab_monolith_12m"]
        )

        want_tower = (
            allow_luxury_towers
            and bool(tower_parts)
            and (not in_sightline_cone)
            and band == "band1_core"
            and (variant_hash % 10 in (5, 6))
        )
        if want_tower:
            t_pid = self.rng.choice(tower_parts)
            sc_t = self.rng.uniform(0.68, 0.92) * max(0.76, min(1.12, height_multiplier))
            pal_t = palette_primary if variant_hash % 2 == 0 else palette_secondary
            # Anchor tower firmly in NW/W half and pack E & S street faces with flanking podium annexes!
            _p(t_pid, -6.5, +5.5, rot - yaw_deg, sc_t, pal=pal_t, bw=3, dz=-0.22)
            _p("urb_shopfront_arcade_24m", +17.5, -2.0, -90.0, 0.96, pal=palette_primary, bw=2)
            _p(self.rng.choice(annex_wide), -4.0, -16.5, 180.0, 0.92, pal=palette_secondary, bw=2)
            _p("mkhs_sculpted_olive_tree_planter_3m", +13.5, +15.0, 20.0, 1.05, is_b=False)
            _p("mkst_solar_shade_pergola_6m", +13.0, -15.5, 0.0, 0.94, is_b=False)
            block_kind = "tower_with_podium_annexes"
        elif variant_hash % 10 in (7, 8):
            # Hero Wave 1–3 architectural centerpiece + L-shaped perimeter annexes + green pocket garden!
            c_pid = "cdi_civic_library_pavilion_32m" if in_sightline_cone else self.rng.choice(hero_parts)
            pal_c = palette_primary if variant_hash % 2 == 0 else palette_secondary
            _p(c_pid, -7.5, +8.0, 0.0, 0.90, pal=pal_c, bw=3)
            _p(self.rng.choice(annex_wide), +11.5, -13.5, 180.0, 0.94, pal=palette_secondary, bw=2)
            _p(self.rng.choice(annex_narrow), -14.5, -14.5, 180.0, 0.96, pal=palette_primary, bw=2)
            _p(self.rng.choice(annex_narrow), +15.5, +12.5, -90.0, 0.94, pal=palette_primary, bw=2)
            # Lush pocket courtyard nestled between buildings (ZERO grey void!)
            _p("mkst_tree_grate_planter_bed_4m", +11.5, +1.0, 20.0, 1.0, is_b=False)
            _p("mkst_cafe_bistro_patio_set_3m", +15.5, -1.5, -90.0, 0.96, is_b=False)
            _p("mkst_tall_civic_streetlamp_7m", +6.5, -4.5, 0.0, 0.96, is_b=False)
            block_kind = "hero_with_annexes"
        else:
            # Non-uniform organic street-to-street alley block (6 topologies × 4 vibe variants!)
            if not pathway_theme.startswith("desert_"):
                topo_used = _emit_nonuniform_organic_alley(annex_wide, "leafy_courtyard", variant_hash)
                block_kind = f"organic_alley_{topo_used}"
            else:
                # Desert/legacy fallback (Mos Karran untouched)
                for qlx, qly, qry, pal_q in (
                    (-12.8, +13.6, 0.0, palette_primary),
                    (+12.8, +13.6, 0.0, palette_secondary),
                    (-12.8, -13.6, 180.0, palette_secondary),
                    (+12.8, -13.6, 180.0, palette_primary),
                ):
                    pid_q = self.rng.choice(annex_wide)
                    sc_q = 0.85 if "24m" in pid_q else 0.94
                    _p(pid_q, qlx, qly, qry, sc_q, pal=pal_q, bw=2)
                self.dress_alley_segment(arch, cx, cy, deck_z, yaw_deg, theme=pathway_theme, district=district, length_m=42.0, half_width_m=2.5, ring=ring, palette=palette_primary)
                block_kind = "quad_row_with_alley"

        return {"kind": block_kind, "buildings": placed_bldgs}

    def build_coastal_promenade_strip(
        self,
        arch: Any,
        enterable_placer: Any,
        origin: tuple[float, float],
        yaw_deg: float,
        deck_z: float,
        *,
        district: str,
        theme: str = "harbor_maritime",
        palette: str = "arden_oldtown_maritime",
        ring: int = 3,
        include_tram: bool = False,
    ) -> dict[str, Any]:
        """Builds a cohesive, walkable coastal/harbor promenade strip along ANY waterfront:
          - Paved granite/boardwalk marine walkway + glass-brass seawall balustrade
          - Sci-Fi Harbor Maritime Guildhouse (`cdi3_harbor_maritime_guildhouse_28m`)
          - Open Enterable Covered Market Bazaar (`cdi2_interior_covered_market_bazaar_24m`)
          - Open Enterable Corner Cafe & Cantina (`cdi3_interior_corner_cafe_bakery_16m`, `cdi_interior_city_cantina_bar_16m`)
          - Pure Sci-Fi Coastal Street Tram + Boarding Canopy Shelter (`mktr_`)
          - Maritime Tier-1 props (lamps, benches, planters, cargo clusters, cable reels)!
        """
        # 1. Continuous solid marine quay foundation slabs along local X in [-48..+64], Y in [-12..+26]
        for plx in (-24.0, +24.0, +68.0):
            px, py = _l2w(plx, +6.0, origin, yaw_deg)
            arch.place("urb_city_block_plinth_48m", px, py, deck_z, yaw=yaw_deg, palette=palette, ring=ring, district=district)
            if hasattr(arch, "occ"):
                arch.occ.add(px, py, 24.0)

        surf_z = deck_z + 0.22
        # Cedar boardwalk & stone courtyard paving right along the waterfront walkway (ly = -6.0..+2.0)
        for bx in (-42.0, -30.0, -18.0, -6.0, +6.0, +18.0, +30.0, +42.0, +54.0, +66.0):
            wx, wy = _l2w(bx, -6.5, origin, yaw_deg)
            arch.place("gw_frontier_boardwalk_12m", wx, wy, surf_z, yaw=yaw_deg, palette=palette, ring=ring, district=district)
        for qx in (-24.0, -8.0, +8.0, +24.0, +40.0, +56.0):
            wx, wy = _l2w(qx, +2.0, origin, yaw_deg)
            arch.place("gw_plaza_courtyard_tile_16m", wx, wy, deck_z + 0.06, yaw=yaw_deg, palette=palette, ring=ring, district=district)

        # 2. Inland waterfront buildings facing straight SOUTH (-Y) onto the harbor promenade!
        #    A. Sci-Fi Harbor Maritime Guildhouse (`28×22 m`, orange hydro-cargo gantry + hydrofoil drydock!)
        gx, gy = _l2w(+8.0, +18.5, origin, yaw_deg)
        arch.place(
            "cdi3_harbor_maritime_guildhouse_28m",
            gx, gy, surf_z,
            yaw=yaw_deg, scale=1.0,
            palette=palette, ring=ring, district=district,
            is_building=True, building_weight=3, band="band1_core",
        )
        if hasattr(arch, "occ"):
            arch.occ.add(gx, gy, 18.0)

        #    B. Open Enterable Covered Market Bazaar right beside the Guildhouse (5.4 × 4.0 m open portal!)
        bzx, bzy = _l2w(-20.0, +18.0, origin, yaw_deg)
        ent_bazaar = enterable_placer.place_variant(
            arch, bzx, bzy, surf_z, yaw_deg,
            district=district, theme=theme,
            archetype_ids=["cdi2_interior_covered_market_bazaar_24m"],
            ring=ring, band="band1_core",
            add_portal_npc=True, add_interior_light=True,
            reserve_occ_radius=16.0,
        )

        #    C. Open Enterable Harbor Corner Cafe & Bakery flanking east of the Guildhouse!
        cfx, cfy = _l2w(+34.0, +16.5, origin, yaw_deg)
        ent_cafe = enterable_placer.place_variant(
            arch, cfx, cfy, surf_z, yaw_deg,
            district=district, theme=theme,
            archetype_ids=["cdi3_interior_corner_cafe_bakery_16m"],
            ring=ring, band="band1_core",
            add_portal_npc=True, add_interior_light=True,
            reserve_occ_radius=12.0,
        )

        #    D. Open Enterable Cove Waterfront Cantina further east!
        cnx, cny = _l2w(+54.0, +16.5, origin, yaw_deg)
        ent_cantina = enterable_placer.place_variant(
            arch, cnx, cny, surf_z, yaw_deg,
            district=district, theme=theme,
            archetype_ids=["cdi_interior_city_cantina_bar_16m"],
            ring=ring, band="band1_core",
            add_portal_npc=True, add_interior_light=True,
            reserve_occ_radius=12.0,
        )

        # 3. Pure Sci-Fi Coastal Street Tram Boarding Shelter (trams ONLY spawned by TransitNetworkGenerator on continuous rails!)
        shx, shy = _l2w(-2.0, -1.8, origin, yaw_deg)
        arch.place("mktr_tram_boarding_canopy_shelter_10m", shx, shy, surf_z, yaw=yaw_deg, scale=0.95, palette=palette, ring=ring, district=district)
        if include_tram:
            trx, try_ = _l2w(+20.0, -4.6, origin, yaw_deg)
            arch.place("mktr_street_tram_articulated_car_12m", trx, try_, surf_z, yaw=yaw_deg, scale=0.98, palette="arden_civic_slate_tower", ring=ring, district=district)
        tkx, tky = _l2w(-8.5, -1.5, origin, yaw_deg)
        arch.place("mktr_ticket_holo_kiosk_2m", tkx, tky, surf_z, yaw=(yaw_deg + 180.0) % 360.0, palette=palette, ring=ring, district=district)
        rmx, rmy = _l2w(+4.8, -1.5, origin, yaw_deg)
        arch.place("mktr_transit_route_map_wall_4m", rmx, rmy, surf_z, yaw=yaw_deg, palette=palette, ring=ring, district=district)

        # 4. Crisp Maritime Promenade Tier-1 Dressing (streetlamps, benches, planters, balustrades, cargo clusters)
        for blx in range(-40, 68, 8):
            bx, by = _l2w(float(blx), -9.2, origin, yaw_deg)
            arch.place("mkhs_curved_brass_glass_balustrade_4m", bx, by, surf_z, yaw=yaw_deg, scale=1.0, palette=palette, ring=ring, district=district)
            self.stats.alley_micro_props_placed += 1
        for lx_l in (-34.0, -14.0, +6.0, +26.0, +46.0):
            px, py = _l2w(lx_l, -8.2, origin, yaw_deg)
            arch.place("mkf_street_lamp_arch_4m", px, py, surf_z, yaw=(yaw_deg + 180.0) % 360.0, palette=palette, ring=ring, district=district)
            arch.add_light("harbor_lamp", px, py, surf_z + 4.4, [1.0, 0.84, 0.58], 16000, 18.0)
            self.stats.alley_micro_props_placed += 1
        for pid, lx, ly, ryaw in (
            ("mkf_civic_planter_bench_4m", -28.0, -7.2, 180.0),
            ("mkf_sculpted_planter_tree",  -31.0, +5.2, 20.0),
            ("mkhs_sculpted_olive_tree_planter_3m", -8.0, +5.5, 45.0),
            ("mkf_strapped_cargo_cluster", +16.0, +5.2, 25.0),
            ("mkf_cable_reel_and_hoses",   +19.0, +5.8, -30.0),
            ("mkf_civic_planter_bench_4m", +34.0, -7.2, 180.0),
            ("mkhs_brass_wayfinding_monolith_3m", -14.0, +4.8, 0.0),
            ("mkf_sculpted_planter_tree",  +44.0, +5.2, 110.0),
        ):
            px, py = _l2w(lx, ly, origin, yaw_deg)
            arch.place(pid, px, py, surf_z, yaw=(yaw_deg + ryaw) % 360.0, palette=palette, ring=ring, district=district)
            self.stats.alley_micro_props_placed += 1

        # Record continuous walk points along the harbor promenade
        wp = []
        for lx_w in (-42.0, -24.0, -8.0, +8.0, +24.0, +42.0, +62.0):
            wx, wy = _l2w(lx_w, -2.5, origin, yaw_deg)
            wp.append([round(wx, 2), round(wy, 2), round(surf_z, 2)])
        self.alley_waypoints.append({"name": f"coastal_promenade_{district}", "district": district, "theme": theme, "points": wp})
        return {"origin": origin, "yaw_deg": yaw_deg, "surf_z": surf_z, "enterables": [ent_bazaar, ent_cafe, ent_cantina], "walk_points": wp}
