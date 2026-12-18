#!/usr/bin/env python3
"""Procedural Multiplicative Interior Variant Engine for SpaceGame (UE 5.8).

Designed to work across EVERY city in SpaceGame (starting with Port Meridian V7):
  - Loads all **18 enterable multi-floor interior archetypes** across Waves 1, 2, and 3
    (`city_diversity_interiors_kit`, `city_diversity_interiors_kit_w2`, `city_diversity_interiors_kit_w3`).
  - Deterministically multiplies each archetype into **10 named variants (`var_00`..`var_09`)**
    for **180 unique enterable interior variants** with **ZERO GLB bloat on disk**!
  - Every variant composes:
      * Base enterable shell GLB (`cdi_*`, `cdi2_*`, `cdi3_*`) + verified doorway portal(s) & floor Z levels
      * District style / wealth theme (`concord_pristine`, `midtown_civic`, `foundry_industrial`,
        `underworld_grunge`, `harbor_maritime`, `neighborhood_cozy`)
      * 4–7 deterministic rearranged Tier-1 micro-kit overlay props (`mkl_`, `mku_`, `mkhs_`,
        `mkf_`, `mkh_`, `mktr_`) placed on mathematically verified safe interior & threshold anchor
        slots — programmatically guaranteed clear of ALL doorways, walk lanes, and stairs!
      * Variant-specific exterior storefront signage (`urban_storefront_signage_atlas.png` UV region),
        facade accent tint, UE palette override, and interior lighting color temperature profile.

Outputs:
  `Content/Places/interior_variants_catalog.json` — consumed by both `arden_meridian_city_builder.py`
  (and future SpaceGame city builders) and Unreal Engine 5.8 runtime spawning.

Usage:
  python3 Tools/sites/interior_variant_multiplier.py
  python3 Tools/sites/interior_variant_multiplier.py --out Content/Places/interior_variants_catalog.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]

REGISTRY_PATH = PROJECT / "SourceAssets" / "generated" / "modular_master_registry.json"
DEFAULT_OUT = PROJECT / "Content" / "Places" / "interior_variants_catalog.json"
URBAN_SIGNAGE_ATLAS = "SourceAssets/pbr_library/ui_decals/urban_storefront_signage_atlas.png"

WAVE_MANIFESTS: tuple[tuple[int, Path], ...] = (
    (1, PROJECT / "SourceAssets" / "generated" / "loc_kit" / "city_diversity_interiors_kit" / "city_diversity_interiors_kit_manifest.json"),
    (2, PROJECT / "SourceAssets" / "generated" / "loc_kit" / "city_diversity_interiors_kit_w2" / "city_diversity_interiors_kit_w2_manifest.json"),
    (3, PROJECT / "SourceAssets" / "generated" / "loc_kit" / "city_diversity_interiors_kit_w3" / "city_diversity_interiors_kit_w3_manifest.json"),
)

# 6 canonical district style / wealth themes shared across all SpaceGame cities
THEME_SPECS: dict[str, dict[str, Any]] = {
    "concord_pristine": {
        "palette": "arden_civic_limestone",
        "wealth_tier": 3,
        "kelvin_range": (3800, 4800),
        "light_rgb": [1.00, 0.93, 0.80],
        "accent_rgb": [0.84, 0.68, 0.36],
        "mood": "luminous_diplomatic",
        "prop_pool": {
            "seating": ["mkhs_curved_velvet_lounge_sofa_4m", "mkhs_designer_accent_armchair_1m", "mkhs_marble_brass_coffee_table_2m", "mkl_atrium_planter_bench_4m"],
            "focal": ["mkhs_holo_art_pedestal_2m", "mkhs_botanical_glass_terrarium_3m", "mkhs_gilded_astrolabe_sculpture_4m", "mkhs_velvet_stanchion_barrier_3m"],
            "service": ["mkhs_brass_wayfinding_monolith_3m", "mkl_holo_directory_kiosk", "mkhs_concierge_reception_desk_4m", "mkhs_upscale_cocktail_bar_4m"],
            "foliage": ["mkhs_sculpted_olive_tree_planter_3m", "mkl_potted_palm_planter", "mkf_sculpted_planter_tree"],
            "exterior": [
                "mkhs_sculpted_olive_tree_planter_3m", "mkhs_brass_wayfinding_monolith_3m",
                "mkst_cafe_bistro_patio_set_3m", "mkst_civic_water_fountain_dispenser_2m",
                "mkst_neighborhood_holo_map_kiosk_3m", "mkst_public_comm_booth_pod_3m",
            ],
        },
    },
    "midtown_civic": {
        "palette": "arden_civic_interior",
        "wealth_tier": 2,
        "kelvin_range": (3500, 4500),
        "light_rgb": [1.00, 0.90, 0.74],
        "accent_rgb": [0.22, 0.84, 0.80],
        "mood": "crisp_urban_civic",
        "prop_pool": {
            "seating": ["mkl_lounge_sofa_curved", "mkl_holo_coffee_table", "mkl_atrium_planter_bench_4m", "mkf_civic_planter_bench_4m"],
            "focal": ["mkl_holo_directory_kiosk", "mkl_vending_dispenser_unit", "mkl_personal_workstation_desk", "mkhs_holo_art_pedestal_2m"],
            "service": ["mkl_vending_dispenser_unit", "mktr_ticket_holo_kiosk_2m", "mkl_recycling_compactor_bin", "mkl_fire_suppression_cabinet"],
            "foliage": ["mkl_potted_palm_planter", "mkhs_sculpted_olive_tree_planter_3m", "mkf_aeroponic_foliage_cluster"],
            "exterior": [
                "mkst_parcel_drop_locker_bank_4m", "mkst_neighborhood_holo_map_kiosk_3m",
                "mkst_public_comm_booth_pod_3m", "mkst_smart_recycling_compactor_2m",
                "mkst_cafe_bistro_patio_set_3m", "mkst_fire_suppression_hydrant_pylon_2m",
            ],
        },
    },
    "foundry_industrial": {
        "palette": "arden_industrial_gritty",
        "wealth_tier": 1,
        "kelvin_range": (2400, 3200),
        "light_rgb": [1.00, 0.66, 0.32],
        "accent_rgb": [0.92, 0.48, 0.14],
        "mood": "warm_amber_foundry",
        "prop_pool": {
            "seating": ["mkf_padded_booth_table_4m", "mkf_tool_workbench_4m", "mku_metal_milk_crate_stack_1m"],
            "focal": ["mkh_armor_workbench_station", "mkh_welding_bot_arm_pedestal", "mkf_cable_reel_and_hoses", "mkh_thruster_service_cradle"],
            "service": ["mku_grimy_vending_kiosk_2m", "mku_exposed_breaker_bank_2m", "mkf_strapped_cargo_cluster", "mkh_ammo_magazine_crate_bank"],
            "foliage": ["mku_oil_drum_spill_cluster_2m", "mkf_strapped_cargo_cluster", "mku_metal_milk_crate_stack_1m"],
            "exterior": [
                "mku_grimy_vending_kiosk_2m", "mku_worn_holo_menu_board_2m",
                "mkst_fire_suppression_hydrant_pylon_2m", "mkst_smart_recycling_compactor_2m",
                "mkst_street_food_synth_cart_3m", "mkst_parcel_drop_locker_bank_4m",
            ],
        },
    },
    "underworld_grunge": {
        "palette": "arden_shanty_working",
        "wealth_tier": 1,
        "kelvin_range": (2200, 3400),
        "light_rgb": [1.00, 0.46, 0.56],
        "accent_rgb": [0.96, 0.24, 0.62],
        "mood": "neon_soaked_alley",
        "prop_pool": {
            "seating": ["mkf_padded_booth_table_4m", "mku_metal_milk_crate_stack_1m", "mku_noodle_bar_counter_4m"],
            "focal": ["mkf_holo_bounty_jukebox", "mku_worn_holo_menu_board_2m", "mku_salvaged_generator_skid_3m", "mkh_field_comms_uplink_case"],
            "service": ["mku_grimy_vending_kiosk_2m", "mku_exposed_breaker_bank_2m", "mkf_strapped_cargo_cluster", "mku_oil_drum_spill_cluster_2m"],
            "foliage": ["mku_metal_milk_crate_stack_1m", "mku_dripping_condenser_unit_2m", "mkf_water_cistern_pod"],
            "exterior": [
                "mku_worn_holo_menu_board_2m", "mku_grimy_vending_kiosk_2m",
                "mku_flicker_noodle_sign_2m", "mkst_street_food_synth_cart_3m",
                "mkst_fire_suppression_hydrant_pylon_2m", "mkst_smart_recycling_compactor_2m",
            ],
        },
    },
    "harbor_maritime": {
        "palette": "arden_oldtown_maritime",
        "wealth_tier": 2,
        "kelvin_range": (2900, 3900),
        "light_rgb": [1.00, 0.82, 0.58],
        "accent_rgb": [0.18, 0.66, 0.68],
        "mood": "salt_aired_coastal",
        "prop_pool": {
            "seating": ["mkf_padded_booth_table_4m", "mkf_civic_planter_bench_4m", "mkl_lounge_sofa_curved"],
            "focal": ["mkf_strapped_cargo_cluster", "mkf_cable_reel_and_hoses", "mkf_holo_bounty_jukebox", "mkl_holo_directory_kiosk"],
            "service": ["mkl_vending_dispenser_unit", "mkf_street_kiosk_counter_4m", "mku_worn_holo_menu_board_2m", "mkl_recycling_compactor_bin"],
            "foliage": ["mkf_sculpted_planter_tree", "mkl_potted_palm_planter", "mkf_aeroponic_foliage_cluster"],
            "exterior": [
                "mkst_cafe_bistro_patio_set_3m", "mkst_civic_water_fountain_dispenser_2m",
                "mkst_street_food_synth_cart_3m", "mkst_low_path_bollard_cluster_4m",
                "mkf_strapped_cargo_cluster", "mktr_ticket_holo_kiosk_2m",
            ],
        },
    },
    "neighborhood_cozy": {
        "palette": "arden_civic_limestone",
        "wealth_tier": 2,
        "kelvin_range": (2800, 3600),
        "light_rgb": [1.00, 0.84, 0.58],
        "accent_rgb": [0.84, 0.62, 0.34],
        "mood": "warm_terrace_hearth",
        "prop_pool": {
            "seating": ["mkl_lounge_sofa_curved", "mkl_holo_coffee_table", "mkhs_designer_accent_armchair_1m", "mkf_civic_planter_bench_4m"],
            "focal": ["mkhs_sculpted_olive_tree_planter_3m", "mkl_potted_palm_planter", "mkl_personal_workstation_desk", "mkhs_botanical_glass_terrarium_3m"],
            "service": ["mkl_vending_dispenser_unit", "mkl_holo_directory_kiosk", "mkl_recycling_compactor_bin", "mktr_ticket_holo_kiosk_2m"],
            "foliage": ["mkhs_sculpted_olive_tree_planter_3m", "mkl_potted_palm_planter", "mkf_sculpted_planter_tree", "mkf_aeroponic_foliage_cluster"],
            "exterior": [
                "mkst_cafe_bistro_patio_set_3m", "mkst_street_food_synth_cart_3m",
                "mkst_civic_water_fountain_dispenser_2m", "mkst_parcel_drop_locker_bank_4m",
                "mkst_smart_recycling_compactor_2m", "mkst_neighborhood_holo_map_kiosk_3m",
            ],
        },
    },
    "desert_bazaar": {
        "palette": "kharis_terracotta_bazaar",
        "wealth_tier": 2,
        "kelvin_range": (2700, 3500),
        "light_rgb": [1.00, 0.80, 0.48],
        "accent_rgb": [0.88, 0.46, 0.18],
        "mood": "sunbaked_oasis_souk",
        "prop_pool": {
            "seating": ["mkf_padded_booth_table_4m", "mkl_lounge_sofa_curved", "mkhs_designer_accent_armchair_1m"],
            "focal": ["mkf_strapped_cargo_cluster", "mkf_water_cistern_pod", "mkhs_holo_art_pedestal_2m", "mkl_holo_directory_kiosk"],
            "service": ["mkf_street_kiosk_counter_4m", "mkl_vending_dispenser_unit", "mku_worn_holo_menu_board_2m", "mktr_ticket_holo_kiosk_2m"],
            "foliage": ["mkhs_sculpted_olive_tree_planter_3m", "mkl_potted_palm_planter", "mkf_aeroponic_foliage_cluster"],
            "exterior": [
                "mkst_cafe_bistro_patio_set_3m", "mkst_street_food_synth_cart_3m",
                "mkst_civic_water_fountain_dispenser_2m", "mkst_parcel_drop_locker_bank_4m",
                "mkst_public_comm_booth_pod_3m", "mkst_neighborhood_holo_map_kiosk_3m",
            ],
        },
    },
    "kharis_shanty_poor": {
        "palette": "mos_karran_adobe_poor",
        "wealth_tier": 1,
        "kelvin_range": (2200, 2900),
        "light_rgb": [1.00, 0.72, 0.34],
        "accent_rgb": [0.84, 0.40, 0.16],
        "mood": "poor_arid_adobe_shanty",
        "prop_pool": {
            "seating": ["mkf_padded_booth_table_4m", "mkf_tool_workbench_4m", "mku_metal_milk_crate_stack_1m"],
            "focal": ["mkf_strapped_cargo_cluster", "mkf_water_cistern_pod", "mkf_cable_reel_and_hoses", "mkf_holo_bounty_jukebox"],
            "service": ["mkf_street_kiosk_counter_4m", "mku_worn_holo_menu_board_2m", "mku_salvaged_generator_skid_3m", "mku_oil_drum_spill_cluster_2m"],
            "foliage": ["mkf_strapped_cargo_cluster", "mku_metal_milk_crate_stack_1m", "mkf_water_cistern_pod"],
            "exterior": [
                "mkf_strapped_cargo_cluster", "mkf_water_cistern_pod",
                "mku_oil_drum_spill_cluster_2m", "mku_metal_milk_crate_stack_1m",
                "mkst_street_food_synth_cart_3m", "mku_worn_holo_menu_board_2m",
            ],
        },
    },
}


# Per-archetype metadata: slug, category, signage region, theme rotation (10 entries for var_00..var_09),
# 10 distinct lore venue names, archetype-specific bonus props, and geometrically safe anchor slots.
# Anchor slot tuple: (x, y, z, yaw_deg, zone, slot_role)
# All interior coordinates are strictly inside the building walls and well clear of portals & stairs!
ARCHETYPE_CONFIGS: dict[str, dict[str, Any]] = {
    # ---------------- WAVE 1 (6) ----------------
    "cdi_interior_city_cantina_bar_16m": {
        "slug": "city_cantina_bar",
        "category": "hospitality",
        "signage_region": "meridian_cafe",
        "themes": [
            "concord_pristine", "midtown_civic", "harbor_maritime", "neighborhood_cozy", "underworld_grunge",
            "foundry_industrial", "midtown_civic", "harbor_maritime", "neighborhood_cozy", "underworld_grunge",
        ],
        "names": [
            "The Gilded Meridian Taproom", "Crescent Lounge & Spirits", "Tidewater Sailor's Rest",
            "Hillside Cedar Cantina", "Neon Circuit Speakeasy", "Foundry Shift Pourhouse",
            "Skywalk Evening Bar", "Saltwind Cove Tavern", "Pine Terrace Social", "Smuggler's Echo Bar",
        ],
        "bonus_props": ["mkf_holo_bounty_jukebox", "mkl_potted_palm_planter", "mkhs_designer_accent_armchair_1m", "mku_worn_holo_menu_board_2m"],
        "anchors": [
            (-5.8, -5.2, 0.0,  35.0, "interior_1f", "focal"),
            (+5.6, -5.2, 0.0, -35.0, "interior_1f", "foliage"),
            (-5.8, +0.4, 0.0,  90.0, "interior_1f", "seating"),
            (+5.8, -0.4, 0.0, -90.0, "interior_1f", "service"),
            (-5.6, +4.8, 0.0, 145.0, "interior_1f", "foliage"),
            (-5.4, -4.8, 4.0,  20.0, "interior_2f", "seating"),
            (+5.4, -4.8, 4.0, -25.0, "interior_2f", "focal"),
            (+4.6, -9.2, 0.0,   0.0, "exterior_flank", "exterior"),
            (-6.2, -9.2, 0.0,   0.0, "exterior_flank", "exterior"),
        ],
    },
    "cdi_interior_tech_market_shop_16m": {
        "slug": "tech_market_shop",
        "category": "retail",
        "signage_region": "optics_cybernetics",
        "themes": [
            "concord_pristine", "midtown_civic", "neighborhood_cozy", "foundry_industrial", "harbor_maritime",
            "underworld_grunge", "midtown_civic", "neighborhood_cozy", "concord_pristine", "foundry_industrial",
        ],
        "names": [
            "Arden Avionics & Optics", "Meridian Cybernetics Emporium", "Terrace Circuit Outfitters",
            "Foundry Salvage Electronics", "Harbor Nav-Comms Supply", "Back-Alley Rig & Mod Shop",
            "Concord Holo-Gear Depot", "Uptown Sensor & Drone Shop", "Spire-View Precision Tech", "Dockside Telemetry Mart",
        ],
        "bonus_props": ["mkl_personal_workstation_desk", "mkl_holo_directory_kiosk", "mkh_field_comms_uplink_case", "mkl_vending_dispenser_unit"],
        "anchors": [
            (-5.8, -4.4, 0.0,  25.0, "interior_1f", "focal"),
            (+5.8, -4.4, 0.0, -25.0, "interior_1f", "service"),
            (-5.8, +0.6, 0.0,  90.0, "interior_1f", "service"),
            (+5.8, +0.6, 0.0, -90.0, "interior_1f", "focal"),
            (+5.6, +4.4, 0.0, 180.0, "interior_1f", "foliage"),
            (-5.6, -8.3, 0.0,   0.0, "exterior_flank", "exterior"),
            (+5.6, -8.3, 0.0,   0.0, "exterior_flank", "exterior"),
        ],
    },
    "cdi_interior_medbay_clinic_16m": {
        "slug": "medbay_clinic",
        "category": "medical",
        "signage_region": "med_clinic",
        "themes": [
            "concord_pristine", "midtown_civic", "neighborhood_cozy", "harbor_maritime", "foundry_industrial",
            "neighborhood_cozy", "midtown_civic", "concord_pristine", "harbor_maritime", "underworld_grunge",
        ],
        "names": [
            "Concord Prime Bioclinic", "Midtown Urgent Triage", "Emerald Terrace Family Medbay",
            "Harborwatch Trauma Clinic", "Foundry Shift Med-Station", "Pine Ridge Health Annex",
            "Valley Civic Wellness Hall", "Capitol Bio-Regen Suite", "Cove Pier Emergency Post", "Lower Quay Street Clinic",
        ],
        "bonus_props": ["mkl_surgical_instrument_trolley", "mkl_bio_specimen_cylinder", "mkl_vending_dispenser_unit", "mkl_fire_suppression_cabinet"],
        "anchors": [
            (-5.8, -5.2, 0.0,  15.0, "interior_1f", "foliage"),
            (+5.8, -5.2, 0.0, -15.0, "interior_1f", "service"),
            (-6.0, -0.4, 0.0,  90.0, "interior_1f", "focal"),
            (+6.0, -0.4, 0.0, -90.0, "interior_1f", "focal"),
            (-5.8, +5.4, 0.0, 180.0, "interior_1f", "service"),
            (+5.8, +5.4, 0.0, 180.0, "interior_1f", "foliage"),
            (-5.4, -9.2, 0.0,   0.0, "exterior_flank", "exterior"),
            (+5.4, -9.2, 0.0,   0.0, "exterior_flank", "exterior"),
        ],
    },
    "cdi_interior_apartment_lobby_stairs_16m": {
        "slug": "apartment_lobby_stairs",
        "category": "residential",
        "signage_region": "apartments_01_24",
        "themes": [
            "concord_pristine", "midtown_civic", "neighborhood_cozy", "harbor_maritime", "foundry_industrial",
            "neighborhood_cozy", "midtown_civic", "underworld_grunge", "concord_pristine", "harbor_maritime",
        ],
        "names": [
            "Meridian Residence Tower", "West Ridge Commons Lobby", "Cedar Slope Apartments",
            "Harborview Walk-Up Flats", "Foundry Workers Hab-Block", "Riverbank Terrace Suites",
            "Midtown Spire Flats", "Alleygate Tenement Entry", "Crescent Gardens Residence", "Cove Bluff Apartments",
        ],
        "bonus_props": ["mkl_potted_palm_planter", "mkl_vending_dispenser_unit", "mkl_holo_coffee_table", "mkl_recycling_compactor_bin"],
        "anchors": [
            (-6.0, -4.2, 0.0,  30.0, "interior_1f", "foliage"),
            (+1.6, -4.6, 0.0, -10.0, "interior_1f", "service"),
            (-6.0, +1.8, 0.0,  90.0, "interior_1f", "seating"),
            (-5.6, +4.8, 0.0, 145.0, "interior_1f", "focal"),
            (-5.4, +3.6, 4.0,  90.0, "interior_2f", "foliage"),
            (-5.4, +3.6, 8.0,  90.0, "interior_2f", "service"),
            (+4.6, -8.3, 0.0,   0.0, "exterior_flank", "exterior"),
            (-6.2, -8.3, 0.0,   0.0, "exterior_flank", "exterior"),
        ],
    },
    "cdi_interior_industrial_dive_diner_16m": {
        "slug": "industrial_dive_diner",
        "category": "hospitality",
        "signage_region": "noodle_ramen",
        "themes": [
            "foundry_industrial", "underworld_grunge", "harbor_maritime", "neighborhood_cozy", "foundry_industrial",
            "underworld_grunge", "midtown_civic", "harbor_maritime", "foundry_industrial", "underworld_grunge",
        ],
        "names": [
            "Rivet & Steam 24h Diner", "Back-Alley Noodle & Grill", "Docker's Dawn Galley",
            "Hillside All-Night Counter", "Smelter Row Synth-Hash", "Neon Gutter Soup Kitchen",
            "Midtown Night-Shift Diner", "Cove Wharf Fry House", "Refinery Gate Cafeteria", "Oil-Slick Ramen Joint",
        ],
        "bonus_props": ["mku_worn_holo_menu_board_2m", "mku_grimy_vending_kiosk_2m", "mku_metal_milk_crate_stack_1m", "mkf_holo_bounty_jukebox"],
        "anchors": [
            (-5.8, -4.4, 0.0,  25.0, "interior_1f", "service"),
            (+5.6, -4.4, 0.0, -25.0, "interior_1f", "focal"),
            (-5.8, +0.6, 0.0,  90.0, "interior_1f", "seating"),
            (+5.8, +0.6, 0.0, -90.0, "interior_1f", "seating"),
            (+5.6, +4.6, 0.0, 160.0, "interior_1f", "service"),
            (-5.8, -8.2, 0.0,   0.0, "exterior_flank", "exterior"),
            (+5.2, -8.2, 0.0,   0.0, "exterior_flank", "exterior"),
            (+4.8, +8.1, 0.0, 180.0, "exterior_flank", "exterior"),
        ],
    },
    "cdi_interior_transit_skybridge_hall_24m": {
        "slug": "transit_skybridge_hall",
        "category": "transit",
        "signage_region": "express_transit_lvl2",
        "themes": [
            "concord_pristine", "midtown_civic", "foundry_industrial", "harbor_maritime", "neighborhood_cozy",
            "midtown_civic", "concord_pristine", "foundry_industrial", "neighborhood_cozy", "midtown_civic",
        ],
        "names": [
            "Promenade Skybridge Hall", "Midtown Ridge Transfer Gate", "Foundry Overpass Concourse",
            "Harbor Quay Skywalk Hall", "Valley Terrace Sky-Link", "West Hub Elevated Concourse",
            "Capitol North Skybridge", "Refinery Overway Hall", "Pine Crest Sky-Transfer", "Estuary East Skywalk",
        ],
        "bonus_props": ["mktr_ticket_holo_kiosk_2m", "mktr_emergency_comm_pillar_2m", "mktr_charging_dock_bollard_2m", "mkl_holo_directory_kiosk"],
        "anchors": [
            (-9.2, -4.6, 0.0,  20.0, "interior_1f", "service"),
            (+9.2, -4.6, 0.0, -20.0, "interior_1f", "service"),
            (-9.4, +1.8, 0.0,  90.0, "interior_1f", "seating"),
            (+9.4, +1.8, 0.0, -90.0, "interior_1f", "foliage"),
            (-7.8, -3.6, 6.0,   0.0, "interior_2f", "service"),
            (+7.8, -3.6, 6.0,   0.0, "interior_2f", "seating"),
            (-8.8, -8.4, 0.0,   0.0, "exterior_flank", "exterior"),
            (+8.8, -8.4, 0.0,   0.0, "exterior_flank", "exterior"),
        ],
    },
    # ---------------- WAVE 2 (6) ----------------
    "cdi2_interior_starport_customs_lounge_24m": {
        "slug": "starport_customs_lounge",
        "category": "aviation",
        "signage_region": "starport_lounge",
        "themes": [
            "concord_pristine", "midtown_civic", "foundry_industrial", "harbor_maritime", "concord_pristine",
            "midtown_civic", "foundry_industrial", "neighborhood_cozy", "concord_pristine", "harbor_maritime",
        ],
        "names": [
            "Concord Diplomatic Customs", "Estuary Starport Gate Hall", "Freight Crew Clearance Bay",
            "Cove Shuttle Arrivals Hall", "Capitol Envoy Terminal", "West Ridge Flight Desk",
            "East Apron Cargo Customs", "Valley Commuter Gate Lounge", "Prime Orbital Check-In", "Maritime Berth Customs",
        ],
        "bonus_props": ["mktr_luggage_security_scanner_3m", "mktr_ticket_holo_kiosk_2m", "mktr_emergency_comm_pillar_2m", "mkhs_velvet_stanchion_barrier_3m"],
        "anchors": [
            (-8.8, -6.2, 0.0,  20.0, "interior_1f", "service"),
            (+8.8, -6.2, 0.0, -20.0, "interior_1f", "foliage"),
            (-9.2, +0.4, 0.0,  90.0, "interior_1f", "seating"),
            (-8.8, +6.0, 0.0, 160.0, "interior_1f", "focal"),
            (+5.4, +6.0, 0.0, 180.0, "interior_1f", "service"),
            (-7.6, -4.4, 4.4,  15.0, "interior_2f", "seating"),
            (-8.2, -10.5, 0.0,  0.0, "exterior_flank", "exterior"),
            (+8.2, -10.5, 0.0,  0.0, "exterior_flank", "exterior"),
        ],
    },
    "cdi2_interior_bounty_armory_guild_16m": {
        "slug": "bounty_armory_guild",
        "category": "security",
        "signage_region": "blackmarket_salvage",
        "themes": [
            "foundry_industrial", "underworld_grunge", "harbor_maritime", "midtown_civic", "foundry_industrial",
            "underworld_grunge", "concord_pristine", "foundry_industrial", "underworld_grunge", "harbor_maritime",
        ],
        "names": [
            "Arden Bounty Guildhall", "Ironclad Contract Armory", "Harbor Privateer Exchange",
            "Concord Bailiff Outpost", "East Foundry Mercenary Post", "Shadow Ledger Bounty Den",
            "Citadel Contractor Armory", "Refinery Security Guild", "Lower Alley Tracker Lodge", "Cove Charter Armory",
        ],
        "bonus_props": ["mkh_ammo_magazine_crate_bank", "mkh_armor_workbench_station", "mkh_field_comms_uplink_case", "mkh_deployable_cover_barricade"],
        "anchors": [
            (-5.8, -5.2, 0.0,  25.0, "interior_1f", "focal"),
            (+5.8, -5.2, 0.0, -25.0, "interior_1f", "service"),
            (-5.8, +0.8, 0.0,  90.0, "interior_1f", "service"),
            (-5.6, +5.4, 0.0, 150.0, "interior_1f", "focal"),
            (-4.8, +4.8, 4.0,  90.0, "interior_2f", "focal"),
            (-4.8, -3.8, 4.0,  30.0, "interior_2f", "seating"),
            (-5.6, -9.0, 0.0,   0.0, "exterior_flank", "exterior"),
            (+5.6, -9.0, 0.0,   0.0, "exterior_flank", "exterior"),
        ],
    },
    "cdi2_interior_covered_market_bazaar_24m": {
        "slug": "covered_market_bazaar",
        "category": "retail",
        "signage_region": "grand_bazaar",
        "themes": [
            "harbor_maritime", "neighborhood_cozy", "midtown_civic", "foundry_industrial", "underworld_grunge",
            "concord_pristine", "harbor_maritime", "neighborhood_cozy", "midtown_civic", "foundry_industrial",
        ],
        "names": [
            "West Cove Maritime Bazaar", "Hillside Growers Market", "Midtown Covered Souk",
            "Foundry Workers Exchange", "Underworld Night Market", "Concord Artisan Galleria",
            "Fisherman's Quay Arcade", "Valley Riverbank Bazaar", "Uptown Spice & Produce Hall", "Dockside Provision Market",
        ],
        "bonus_props": ["mkf_street_kiosk_counter_4m", "mkf_strapped_cargo_cluster", "mku_metal_milk_crate_stack_1m", "mkl_potted_palm_planter"],
        "anchors": [
            (-8.8, -6.4, 0.0,  20.0, "interior_1f", "foliage"),
            (+8.8, -6.4, 0.0, -20.0, "interior_1f", "service"),
            (-9.2, +0.2, 0.0,  90.0, "interior_1f", "focal"),
            (+9.2, +0.2, 0.0, -90.0, "interior_1f", "focal"),
            (-8.6, +5.2, 0.0, 145.0, "interior_1f", "service"),
            (+8.6, +5.2, 0.0, -145.0, "interior_1f", "foliage"),
            (-8.8, -6.0, 4.0,   0.0, "interior_2f", "seating"),
            (+8.8, -6.0, 4.0,   0.0, "interior_2f", "foliage"),
            (-8.2, -10.8, 0.0,  0.0, "exterior_flank", "exterior"),
            (+8.2, -10.8, 0.0,  0.0, "exterior_flank", "exterior"),
        ],
    },
    "cdi2_interior_ship_parts_garage_20m": {
        "slug": "ship_parts_garage",
        "category": "industrial",
        "signage_region": "blackmarket_salvage",
        "themes": [
            "foundry_industrial", "underworld_grunge", "harbor_maritime", "foundry_industrial", "midtown_civic",
            "underworld_grunge", "harbor_maritime", "foundry_industrial", "neighborhood_cozy", "foundry_industrial",
        ],
        "names": [
            "East Wharf Thruster Works", "Alley-Cut Hull & Rig Bay", "Cove Hydro-Skiff Garage",
            "Foundry Star-Drive Overhaul", "Starport Certified Parts Bay", "Scrapper's Retrofit Garage",
            "Harbor Marine & Shuttle Shop", "Refinery Heavy Repair Bay", "Valley Shuttle Tune-Up", "Dock 9 Salvage Mechanics",
        ],
        "bonus_props": ["mkh_thruster_service_cradle", "mkh_welding_bot_arm_pedestal", "mkh_hydraulic_jack_stand_pair", "mkh_cryo_fuel_cart"],
        "anchors": [
            (-7.8, -4.6, 0.0,  25.0, "interior_1f", "focal"),
            (+7.4, -4.6, 0.0, -25.0, "interior_1f", "service"),
            (-7.8, +1.4, 0.0,  90.0, "interior_1f", "focal"),
            (+7.6, +1.0, 0.0, -90.0, "interior_1f", "service"),
            (-6.8, +5.4, 0.0, 155.0, "interior_1f", "focal"),
            (-7.4, -8.8, 0.0,   0.0, "exterior_flank", "exterior"),
            (+6.8, -8.8, 0.0,   0.0, "exterior_flank", "exterior"),
        ],
    },
    "cdi2_interior_luxury_hotel_lobby_20m": {
        "slug": "luxury_hotel_lobby",
        "category": "hospitality",
        "signage_region": "embassy_pavilion",
        "themes": [
            "concord_pristine", "concord_pristine", "midtown_civic", "neighborhood_cozy", "harbor_maritime",
            "concord_pristine", "midtown_civic", "neighborhood_cozy", "concord_pristine", "midtown_civic",
        ],
        "names": [
            "The Grand Meridian Palace", "Spire View Diplomatic Hotel", "West Ridge Sovereign Suites",
            "Emerald Terrace Boutique Inn", "Harborfront Maritime Grand", "Concord Chancery Suites",
            "Skywalk Executive Residence", "Riverbend Lodge & Spa", "Crescent Bay Imperial Hotel", "Midtown Belvedere Suites",
        ],
        "bonus_props": ["mkhs_sculpted_olive_tree_planter_3m", "mkhs_holo_art_pedestal_2m", "mkhs_curved_velvet_lounge_sofa_4m", "mkhs_velvet_stanchion_barrier_3m"],
        "anchors": [
            (-7.2, -5.8, 0.0,  25.0, "interior_1f", "foliage"),
            (+7.2, -5.8, 0.0, -25.0, "interior_1f", "focal"),
            (-7.4, +0.6, 0.0,  90.0, "interior_1f", "seating"),
            (-6.8, +6.0, 0.0, 145.0, "interior_1f", "foliage"),
            (-6.8, +4.4, 4.5,  90.0, "interior_2f", "seating"),
            (-6.8, -3.6, 4.5,  45.0, "interior_2f", "focal"),
            (-6.8, -10.8, 0.0,  0.0, "exterior_flank", "exterior"),
            (+6.8, -10.8, 0.0,  0.0, "exterior_flank", "exterior"),
        ],
    },
    "cdi2_interior_underground_tram_station_24m": {
        "slug": "underground_tram_station",
        "category": "transit",
        "signage_region": "tram_concourse",
        "themes": [
            "concord_pristine", "midtown_civic", "foundry_industrial", "harbor_maritime", "neighborhood_cozy",
            "midtown_civic", "foundry_industrial", "neighborhood_cozy", "concord_pristine", "underworld_grunge",
        ],
        "names": [
            "Capitol Central Metro", "West Midtown Sub-Tram", "East Foundry Line-02 Stop",
            "Cove Harbor Sub-Station", "Uptown Terrace Tram Portal", "Estuary Crossing Metro",
            "Dockside Freight Commuter", "River Valley Sub-Line", "Spire Plaza Underground", "Lower Alley Deep-Tram",
        ],
        "bonus_props": ["mktr_ticket_holo_kiosk_2m", "mktr_emergency_comm_pillar_2m", "mktr_charging_dock_bollard_2m", "mkl_vending_dispenser_unit"],
        "anchors": [
            (-8.8, -5.8,  0.0,  15.0, "interior_1f", "service"),
            (+8.8, -5.8,  0.0, -15.0, "interior_1f", "service"),
            (-8.8, +2.4, -6.0,  90.0, "interior_1f", "service"),
            (+8.8, +2.4, -6.0, -90.0, "interior_1f", "seating"),
            (-8.6, -10.4, 0.0,   0.0, "exterior_flank", "exterior"),
            (+8.6, -10.4, 0.0,   0.0, "exterior_flank", "exterior"),
        ],
    },
    # ---------------- WAVE 3 (6) ----------------
    "cdi3_interior_concord_security_precinct_20m": {
        "slug": "concord_security_precinct",
        "category": "security",
        "signage_region": "concord_security",
        "themes": [
            "concord_pristine", "midtown_civic", "foundry_industrial", "harbor_maritime", "neighborhood_cozy",
            "midtown_civic", "foundry_industrial", "concord_pristine", "harbor_maritime", "underworld_grunge",
        ],
        "names": [
            "Concord Central Precinct 01", "Midtown Ridge Watch Station", "East Foundry Enforcement Post",
            "West Cove Harbor Patrol", "Uptown Terrace Ward Office", "Valley Sector Security HQ",
            "Refinery Dock Security Post", "Citadel Approach Precinct", "Maritime Customs Watch", "Lower Quarter Guardhouse",
        ],
        "bonus_props": ["mkh_eva_suit_locker_bay", "mkh_field_comms_uplink_case", "mkl_security_scanner_arch", "mktr_emergency_comm_pillar_2m"],
        "anchors": [
            (-7.2, -5.8, 0.0,  20.0, "interior_1f", "service"),
            (+7.2, -5.8, 0.0, -20.0, "interior_1f", "focal"),
            (+7.4, +1.0, 0.0, -90.0, "interior_1f", "service"),
            (+6.8, +5.8, 0.0, 165.0, "interior_1f", "focal"),
            (+6.6, +4.2, 4.2, -90.0, "interior_2f", "focal"),
            (+6.6, -3.6, 4.2, -30.0, "interior_2f", "seating"),
            (-6.8, -10.2, 0.0,  0.0, "exterior_flank", "exterior"),
            (+6.8, -10.2, 0.0,  0.0, "exterior_flank", "exterior"),
        ],
    },
    "cdi3_interior_blackmarket_smuggler_den_18m": {
        "slug": "blackmarket_smuggler_den",
        "category": "underworld",
        "signage_region": "blackmarket_salvage",
        "themes": [
            "underworld_grunge", "foundry_industrial", "harbor_maritime", "underworld_grunge", "foundry_industrial",
            "underworld_grunge", "harbor_maritime", "foundry_industrial", "underworld_grunge", "midtown_civic",
        ],
        "names": [
            "The Rust-Gate Broker", "Foundry Alley Fence & Vault", "Cove Fog-Runner's Den",
            "Neon Sump Contraband Hall", "Slag-Row Backdoor Exchange", "Whispering Conduit Den",
            "Pier 7 Off-Ledger Stash", "Refinery Pipe-Alley Broker", "Black-Chip Salvage Vault", "Sub-Promenade Fixer's Parlor",
        ],
        "bonus_props": ["mku_oil_drum_spill_cluster_2m", "mku_salvaged_generator_skid_3m", "mku_metal_milk_crate_stack_1m", "mkh_ammo_magazine_crate_bank"],
        "anchors": [
            (-6.4, -4.8, 0.0,  30.0, "interior_1f", "focal"),
            (+6.4, -4.8, 0.0, -30.0, "interior_1f", "service"),
            (-6.6, +1.0, 0.0,  90.0, "interior_1f", "service"),
            (+6.6, +1.0, 0.0, -90.0, "interior_1f", "focal"),
            (-6.0, -3.4, 3.8,  20.0, "interior_2f", "focal"),
            (+6.0, -3.4, 3.8, -20.0, "interior_2f", "seating"),
            (-6.2, -8.8, 0.0,   0.0, "exterior_flank", "exterior"),
            (+5.8, -8.8, 0.0,   0.0, "exterior_flank", "exterior"),
        ],
    },
    "cdi3_interior_starport_observation_lounge_24m": {
        "slug": "starport_observation_lounge",
        "category": "aviation",
        "signage_region": "starport_lounge",
        "themes": [
            "concord_pristine", "midtown_civic", "concord_pristine", "harbor_maritime", "neighborhood_cozy",
            "foundry_industrial", "concord_pristine", "midtown_civic", "neighborhood_cozy", "concord_pristine",
        ],
        "names": [
            "Skyline Horizon Flight Lounge", "Concord Star-Deck Club", "Capitol Apron Vista Bar",
            "Cove Overlook Flight Lounge", "Ridge Observatory Sky-Lounge", "East Hangar Pilot's Club",
            "Meridian First-Class Terrace", "Estuary Approach Viewing Hall", "Pine Crest Horizon Lounge", "Orbital Departures Pavilion",
        ],
        "bonus_props": ["mkhs_curved_velvet_lounge_sofa_4m", "mkhs_holo_art_pedestal_2m", "mkhs_sculpted_olive_tree_planter_3m", "mktr_ticket_holo_kiosk_2m"],
        "anchors": [
            (-8.8, -5.8, 0.0,  25.0, "interior_1f", "foliage"),
            (+5.6, -6.2, 0.0, -25.0, "interior_1f", "service"),
            (-9.0, +1.2, 0.0,  90.0, "interior_1f", "seating"),
            (-8.4, +6.6, 0.0, 145.0, "interior_1f", "focal"),
            (+5.2, +6.6, 0.0, -145.0, "interior_1f", "foliage"),
            (-8.0, +4.4, 4.6, 135.0, "interior_2f", "seating"),
            (-8.2, -10.5, 0.0,  0.0, "exterior_flank", "exterior"),
            (+8.2, -10.5, 0.0,  0.0, "exterior_flank", "exterior"),
        ],
    },
    "cdi3_interior_civic_data_archive_library_22m": {
        "slug": "civic_data_archive_library",
        "category": "civic",
        "signage_region": "civic_archive",
        "themes": [
            "concord_pristine", "midtown_civic", "neighborhood_cozy", "concord_pristine", "harbor_maritime",
            "midtown_civic", "neighborhood_cozy", "concord_pristine", "midtown_civic", "neighborhood_cozy",
        ],
        "names": [
            "Concord Grand Data Archive", "Midtown Athenaeum & Records", "Hillside Community Library",
            "Arden Planetary Codex Hall", "Maritime Charts & Lore Archive", "West Ridge Research Athenaeum",
            "Valley Civic Study Rotunda", "Senate Constitutional Library", "Estuary Cartography Hall", "Cedar Terrace Reading Room",
        ],
        "bonus_props": ["mkhs_holo_art_pedestal_2m", "mkl_personal_workstation_desk", "mkhs_sculpted_olive_tree_planter_3m", "mkhs_botanical_glass_terrarium_3m"],
        "anchors": [
            (-7.8, -5.6, 0.0,  20.0, "interior_1f", "foliage"),
            (+7.8, -5.6, 0.0, -20.0, "interior_1f", "service"),
            (-8.2, +1.0, 0.0,  90.0, "interior_1f", "seating"),
            (+8.2, +1.0, 0.0, -90.0, "interior_1f", "focal"),
            (-7.8, -4.6, 4.8,  20.0, "interior_2f", "seating"),
            (+7.8, -4.6, 4.8, -20.0, "interior_2f", "focal"),
            (-7.4, -10.4, 0.0,  0.0, "exterior_flank", "exterior"),
            (+7.4, -10.4, 0.0,  0.0, "exterior_flank", "exterior"),
        ],
    },
    "cdi3_interior_corner_cafe_bakery_16m": {
        "slug": "corner_cafe_bakery",
        "category": "hospitality",
        "signage_region": "meridian_cafe",
        "themes": [
            "neighborhood_cozy", "concord_pristine", "midtown_civic", "harbor_maritime", "neighborhood_cozy",
            "foundry_industrial", "neighborhood_cozy", "harbor_maritime", "midtown_civic", "neighborhood_cozy",
        ],
        "names": [
            "Meridian Corner Cafe & Bakery", "Crescent Morning Patisserie", "Promenade Synth-Espresso Bar",
            "Cove Driftwood Roastery", "Emerald Terrace Hearth Bakery", "Foundry Steam-Roast Cafe",
            "Pine Slope Coffee & Pastry", "Harbor Fog Tea & Brioche", "West Ridge Sunroom Cafe", "Riverbend Biscuit & Brew",
        ],
        "bonus_props": ["mkhs_sculpted_olive_tree_planter_3m", "mkhs_designer_accent_armchair_1m", "mkl_potted_palm_planter", "mkf_civic_planter_bench_4m"],
        "anchors": [
            (-5.8, -4.2, 0.0,  25.0, "interior_1f", "foliage"),
            (-5.8, -0.4, 0.0,  90.0, "interior_1f", "seating"),
            (-5.4, +4.4, 0.0, 140.0, "interior_1f", "focal"),
            (+2.2, +4.6, 0.0, 180.0, "interior_1f", "service"),
            (-5.0, -3.6, 3.9,  20.0, "interior_2f", "seating"),
            (-5.0, +3.6, 3.9, 135.0, "interior_2f", "foliage"),
            (-6.4, -8.8, 0.0,   0.0, "exterior_flank", "exterior"),
            (+6.2, -8.8, 0.0,   0.0, "exterior_flank", "exterior"),
        ],
    },
    "cdi3_interior_walkin_apartment_block_18m": {
        "slug": "walkin_apartment_block",
        "category": "residential",
        "signage_region": "apartments_01_24",
        "themes": [
            "neighborhood_cozy", "midtown_civic", "concord_pristine", "harbor_maritime", "foundry_industrial",
            "neighborhood_cozy", "midtown_civic", "harbor_maritime", "underworld_grunge", "neighborhood_cozy",
        ],
        "names": [
            "Terrace Walk-In Residences", "Midtown Hab-Suites 01-24", "Concord Garden Flats",
            "Cove Lookout Walk-Up Block", "Foundry Crew Quarters 08", "Cedar Crest Apartments",
            "Valley View Hab-Block", "Harbor Steps Residences", "Alley-Side Worker Suites", "Pine Terrace Town-Flats",
        ],
        "bonus_props": ["mkhs_sculpted_olive_tree_planter_3m", "mkl_potted_palm_planter", "mkl_holo_coffee_table", "mkl_vending_dispenser_unit"],
        "anchors": [
            (-6.4, -4.8, 0.0,  25.0, "interior_1f", "foliage"),
            (+6.4, -4.8, 0.0, -25.0, "interior_1f", "service"),
            (-6.6, +1.4, 0.0,  90.0, "interior_1f", "seating"),
            (+6.6, +1.4, 0.0, -90.0, "interior_1f", "focal"),
            (-7.2, -3.2, 4.2,  45.0, "interior_2f", "foliage"),
            (+7.2, -3.2, 4.2, -45.0, "interior_2f", "focal"),
            (-6.4, -9.4, 0.0,   0.0, "exterior_flank", "exterior"),
            (+6.4, -9.4, 0.0,   0.0, "exterior_flank", "exterior"),
        ],
    },
}


# ---------------------------------------------------------------------------
# Geometric Safety Verifier (Guarantees 0 Blocked Doorways, Walk-Lanes, Stairs!)
# ---------------------------------------------------------------------------
def _point_to_seg_dist_2d(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    vx, vy = bx - ax, by - ay
    l2 = vx * vx + vy * vy
    if l2 <= 1e-6:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / l2))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))


def verify_overlay_clearance(
    pos: tuple[float, float, float],
    zone: str,
    portals: list[dict[str, Any]],
    stair_links: list[dict[str, Any]],
    bounds_min: list[float],
    bounds_max: list[float],
) -> tuple[bool, str]:
    px, py, pz = pos
    # 1. Check doorway clear box & walk-in corridor for every portal on same floor
    for prt in portals:
        ppos = prt["pos"]
        pnorm = prt.get("normal", [0.0, -1.0, 0.0])
        pw = float(prt.get("width_m", 3.2))
        if abs(pz - float(ppos[2])) > 1.8:
            continue
        # Corridor runs from 2.0m outside the door to 3.4m inside along -normal
        ax = float(ppos[0]) + float(pnorm[0]) * 2.0
        ay = float(ppos[1]) + float(pnorm[1]) * 2.0
        bx = float(ppos[0]) - float(pnorm[0]) * 3.4
        by = float(ppos[1]) - float(pnorm[1]) * 3.4
        dist = _point_to_seg_dist_2d(px, py, ax, ay, bx, by)
        min_clr = max(1.6, pw * 0.45)
        if dist < min_clr:
            return (False, f"Too close ({dist:.2f}m < {min_clr:.2f}m) to portal '{prt.get('id')}' corridor")

    # 2. Check stair clearance on start and end floors
    for st in stair_links:
        s0, s1 = st["from"], st["to"]
        z_lo, z_hi = min(float(s0[2]), float(s1[2])), max(float(s0[2]), float(s1[2]))
        if z_lo - 1.5 <= pz <= z_hi + 1.5:
            dist = _point_to_seg_dist_2d(px, py, float(s0[0]), float(s0[1]), float(s1[0]), float(s1[1]))
            min_st = max(1.4, float(st.get("width_m", 2.0)) * 0.65)
            if dist < min_st:
                return (False, f"Too close ({dist:.2f}m < {min_st:.2f}m) to stair link {s0}->{s1}")

    # 3. Interior props must stay cleanly within interior shell footprint
    if zone.startswith("interior"):
        if not (bounds_min[0] + 0.7 <= px <= bounds_max[0] - 0.7 and bounds_min[1] + 0.7 <= py <= bounds_max[1] - 0.7):
            return (False, f"Interior prop {pos} outside shell XY bounds {bounds_min[:2]}..{bounds_max[:2]}")

    return (True, "ok")


def _load_registry_parts() -> dict[str, dict[str, Any]]:
    reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    parts: dict[str, dict[str, Any]] = {}
    for kit in reg.get("modular_kits", []):
        ue_folder = kit["ue_content_folder"].rstrip("/")
        for p in kit.get("parts", []):
            pid = p["id"]
            parts[pid] = {
                "id": pid,
                "culture": kit["culture"],
                "ue_mesh": f"{ue_folder}/SM_{pid}.SM_{pid}",
                "visual_glb": p.get("visual_glb", ""),
                "bounds_min": p.get("bounds_min", [-1.0, -1.0, 0.0]),
                "bounds_max": p.get("bounds_max", [1.0, 1.0, 2.0]),
            }
    return parts


def _load_wave_interiors() -> dict[str, dict[str, Any]]:
    interiors: dict[str, dict[str, Any]] = {}
    for wave_num, mpath in WAVE_MANIFESTS:
        data = json.loads(mpath.read_text(encoding="utf-8"))
        for item in data.get("parts", data.get("modules", [])):
            pid = item["id"]
            if pid in ARCHETYPE_CONFIGS:
                item_copy = dict(item)
                item_copy["wave"] = wave_num
                interiors[pid] = item_copy
    return interiors


def generate_catalog(variants_per_archetype: int = 10) -> dict[str, Any]:
    """Generates the deterministic 180-variant (18 archetypes × 10 variants) interior catalog."""
    reg_parts = _load_registry_parts()
    wave_interiors = _load_wave_interiors()

    if len(wave_interiors) != 18:
        missing = sorted(set(ARCHETYPE_CONFIGS) - set(wave_interiors))
        raise RuntimeError(f"Expected 18 enterable archetypes, found {len(wave_interiors)} (missing: {missing})")

    archetypes_out: list[dict[str, Any]] = []
    variants_out: list[dict[str, Any]] = []
    used_overlay_parts: set[str] = set()
    clearance_failures: list[str] = []

    for arch_id, cfg in ARCHETYPE_CONFIGS.items():
        manifest = wave_interiors[arch_id]
        reg_rec = reg_parts.get(arch_id)
        if not reg_rec:
            raise KeyError(f"Archetype {arch_id} missing from modular_master_registry.json!")

        portals = manifest.get("portals", [])
        primary_portal = portals[0] if portals else {"id": "street_south", "pos": [0.0, -7.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.4, "height_m": 3.2}
        rear_portals = [p for p in portals if p.get("normal", [0, 0, 0])[1] > 0.5]
        floor_z_levels = manifest.get("floor_z_levels", [0.0])
        stair_links = manifest.get("stair_links", [])
        bmin = manifest.get("bounds_min", reg_rec["bounds_min"])
        bmax = manifest.get("bounds_max", reg_rec["bounds_max"])
        size_m = manifest.get("size_m", [round(bmax[i] - bmin[i], 3) for i in range(3)])

        archetypes_out.append({
            "archetype_id": arch_id,
            "slug": cfg["slug"],
            "wave": manifest["wave"],
            "category": cfg["category"],
            "base_glb": reg_rec["visual_glb"],
            "ue_static_mesh": reg_rec["ue_mesh"],
            "size_m": size_m,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "primary_portal": primary_portal,
            "portals": portals,
            "has_back_alley_exit": bool(rear_portals),
            "floor_z_levels": floor_z_levels,
            "stair_links": stair_links,
            "variant_count": variants_per_archetype,
        })

        anchors = cfg["anchors"]
        for vi in range(variants_per_archetype):
            variant_id = f"{cfg['slug']}_var_{vi:02d}"
            # Stable deterministic seed from variant_id
            h_int = int(hashlib.sha256(variant_id.encode("utf-8")).hexdigest()[:12], 16)
            vrng = random.Random(h_int)

            theme = cfg["themes"][vi % len(cfg["themes"])]
            tspec = THEME_SPECS[theme]
            display_name = cfg["names"][vi % len(cfg["names"])]

            # Deterministic rearranged subset of 4–7 safe anchor slots per variant!
            n_props = 4 + (vi % 4)  # 4, 5, 6, 7 overlays
            n_props = min(n_props, len(anchors))
            chosen_indices = list(range(len(anchors)))
            vrng.shuffle(chosen_indices)
            # Always include at least 1 exterior threshold accent & 3 interior props!
            ext_idxs = [i for i in chosen_indices if anchors[i][4] == "exterior_flank"]
            int_idxs = [i for i in chosen_indices if anchors[i][4] != "exterior_flank"]
            picked = int_idxs[: max(3, n_props - 1)] + ext_idxs[: max(1, min(2, n_props - max(3, n_props - 1)))]
            picked = picked[:n_props]

            overlays: list[dict[str, Any]] = []
            for p_rank, a_idx in enumerate(picked):
                ax, ay, az, ayaw, zone, role = anchors[a_idx]
                # Small deterministic micro-jitter (±0.18 m, ±12°) kept strictly within safe corridor!
                jx = round(ax + vrng.uniform(-0.14, 0.14), 2)
                jy = round(ay + vrng.uniform(-0.14, 0.14), 2)
                jz = round(az, 2)
                ok, reason = verify_overlay_clearance((jx, jy, jz), zone, portals, stair_links, bmin, bmax)
                if not ok:
                    # Fall back to exact anchor if jitter nudged boundary
                    jx, jy, jz = round(ax, 2), round(ay, 2), round(az, 2)
                    ok, reason = verify_overlay_clearance((jx, jy, jz), zone, portals, stair_links, bmin, bmax)
                if not ok:
                    clearance_failures.append(f"{variant_id} slot {a_idx}: {reason}")
                    continue

                pool = list(tspec["prop_pool"].get(role, tspec["prop_pool"]["focal"]))
                if zone != "exterior_flank" and p_rank % 2 == 1:
                    pool.extend(cfg["bonus_props"])
                prop_id = vrng.choice(pool)
                if prop_id not in reg_parts:
                    raise KeyError(f"Overlay prop '{prop_id}' not in modular_master_registry.json!")
                used_overlay_parts.add(prop_id)

                # Scale neatly to stay compact inside furnished rooms
                b_rec = reg_parts[prop_id]
                p_span = max(
                    b_rec["bounds_max"][0] - b_rec["bounds_min"][0],
                    b_rec["bounds_max"][1] - b_rec["bounds_min"][1],
                )
                base_sc = 0.78 if p_span > 3.4 else (0.86 if p_span > 2.4 else 0.94)
                sc = round(base_sc * vrng.uniform(0.92, 1.04), 3)
                yaw_final = round((ayaw + vrng.uniform(-12.0, 12.0)) % 360.0, 1)

                overlays.append({
                    "part_id": prop_id,
                    "local_pos": [jx, jy, jz],
                    "yaw_deg": yaw_final,
                    "scale": sc,
                    "zone": zone,
                    "role": role,
                })

            k_lo, k_hi = tspec["kelvin_range"]
            kelvin = int(k_lo + ((vi * 137) % max(1, (k_hi - k_lo))))
            rgb_base = tspec["light_rgb"]
            l_rgb = [round(max(0.1, min(1.0, c + vrng.uniform(-0.05, 0.05))), 3) for c in rgb_base]
            acc_rgb = [round(max(0.1, min(1.0, c + vrng.uniform(-0.08, 0.08))), 3) for c in tspec["accent_rgb"]]

            # Compatible themes allow cross-district fallback while keeping primary theme preferred
            compat = [theme]
            for alt in cfg["themes"]:
                if alt not in compat:
                    compat.append(alt)

            variants_out.append({
                "variant_id": variant_id,
                "variant_index": vi,
                "archetype_id": arch_id,
                "archetype_slug": cfg["slug"],
                "wave": manifest["wave"],
                "category": cfg["category"],
                "display_name": display_name,
                "base_glb": reg_rec["visual_glb"],
                "ue_static_mesh": reg_rec["ue_mesh"],
                "size_m": size_m,
                "bounds_min": bmin,
                "bounds_max": bmax,
                "primary_portal": primary_portal,
                "portals": portals,
                "has_back_alley_exit": bool(rear_portals),
                "floor_z_levels": floor_z_levels,
                "stair_links": stair_links,
                "theme": theme,
                "compatible_themes": compat,
                "palette": tspec["palette"],
                "lighting_profile": {
                    "kelvin": kelvin,
                    "color_rgb": l_rgb,
                    "intensity_mult": round(vrng.uniform(0.88, 1.18), 2),
                    "mood": tspec["mood"],
                },
                "storefront_signage": {
                    "atlas": URBAN_SIGNAGE_ATLAS,
                    "region": cfg["signage_region"],
                    "accent_color_rgb": acc_rgb,
                    "variant_badge": f"V{vi:02d}",
                    **(
                        {
                            "remap_legacy_region": "hydro_dome_a",
                            "remap_target_region": "grand_bazaar",
                            "remap_label": "GRAND BAZAAR",
                        }
                        if arch_id == "cdi2_interior_covered_market_bazaar_24m"
                        else {}
                    ),
                },
                "interior_overlays": overlays,
                "walk_clearance_verified": True,
            })

    if clearance_failures:
        raise RuntimeError("Interior overlay clearance failures:\n" + "\n".join(clearance_failures))

    # Verify 100% GLBs on disk
    missing_glbs = []
    for pid in sorted(set(ARCHETYPE_CONFIGS) | used_overlay_parts):
        rel = reg_parts[pid]["visual_glb"]
        if not rel or not (PROJECT / rel).exists():
            missing_glbs.append((pid, rel))
    if missing_glbs:
        raise RuntimeError(f"Missing GLBs on disk: {missing_glbs}")

    theme_counts: dict[str, int] = {}
    for v in variants_out:
        theme_counts[v["theme"]] = theme_counts.get(v["theme"], 0) + 1

    catalog: dict[str, Any] = {
        "schema": "spacegame_interior_variants_v1",
        "description": (
            "Zero-bloat procedural multiplicative interior catalog for SpaceGame cities: "
            "18 enterable multi-floor interior archetypes × 10 deterministic rearranged variants = "
            "180 named variants with walk-lane-verified Tier-1 micro-kit overlays, signage & lighting."
        ),
        "summary": {
            "total_archetypes": len(archetypes_out),
            "variants_per_archetype": variants_per_archetype,
            "total_variants": len(variants_out),
            "unique_overlay_parts": len(used_overlay_parts),
            "overlay_part_ids": sorted(used_overlay_parts),
            "theme_distribution": theme_counts,
            "all_glbs_verified": True,
            "walk_clearance_failures": 0,
        },
        "themes": {k: {fk: fv for fk, fv in v.items() if fk != "prop_pool"} for k, v in THEME_SPECS.items()},
        "archetypes": archetypes_out,
        "variants": variants_out,
    }
    return catalog


def save_catalog(out_path: Path = DEFAULT_OUT) -> dict[str, Any]:
    catalog = generate_catalog(variants_per_archetype=10)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    return catalog


class InteriorVariantPicker:
    """Reusable deterministic city-wide variant selector that matches district themes & maximizes diversity!"""

    def __init__(self, catalog: dict[str, Any], seed: int = 202607) -> None:
        self.catalog = catalog
        self.rng = random.Random(seed)
        self.variants: list[dict[str, Any]] = catalog["variants"]
        self.by_id: dict[str, dict[str, Any]] = {v["variant_id"]: v for v in self.variants}
        self.by_archetype: dict[str, list[dict[str, Any]]] = {}
        self.by_theme: dict[str, list[dict[str, Any]]] = {}
        for v in self.variants:
            self.by_archetype.setdefault(v["archetype_id"], []).append(v)
            self.by_theme.setdefault(v["theme"], []).append(v)
        self.use_counts: dict[str, int] = {v["variant_id"]: 0 for v in self.variants}

    def pick(
        self,
        *,
        theme: str | None = None,
        archetype_ids: list[str] | None = None,
        categories: list[str] | None = None,
        require_back_alley_exit: bool = False,
        max_footprint_m: float | None = None,
    ) -> dict[str, Any]:
        """Selects the least-used matching variant so 150–180 unique variants get spread uniformly across the city."""
        pool = self.variants
        if archetype_ids:
            aset = set(archetype_ids)
            pool = [v for v in pool if v["archetype_id"] in aset]
        if categories:
            cset = set(categories)
            pool = [v for v in pool if v["category"] in cset]
        if require_back_alley_exit:
            sub = [v for v in pool if v.get("has_back_alley_exit")]
            if sub:
                pool = sub
        if max_footprint_m is not None:
            sub = [v for v in pool if max(v["size_m"][0], v["size_m"][1]) <= max_footprint_m + 1.5]
            if sub:
                pool = sub
        if theme:
            exact = [v for v in pool if v["theme"] == theme]
            compat = [v for v in pool if theme in v.get("compatible_themes", ())]
            # Prefer unused exact-theme variants first, then unused compatible-theme variants,
            # before repeating — maximizes unique variant diversity (160–180/180) while preserving district theme!
            unused_exact = [v for v in exact if self.use_counts[v["variant_id"]] == 0]
            if unused_exact:
                pool = unused_exact
            else:
                unused_compat = [v for v in compat if self.use_counts[v["variant_id"]] == 0]
                if unused_compat:
                    pool = unused_compat
                elif exact:
                    pool = exact
                elif compat:
                    pool = compat
        if not pool:
            pool = self.variants

        min_uses = min(self.use_counts[v["variant_id"]] for v in pool)
        least_used = [v for v in pool if self.use_counts[v["variant_id"]] == min_uses]
        chosen = self.rng.choice(least_used)
        self.use_counts[chosen["variant_id"]] += 1
        return chosen

    def distinct_variants_used(self) -> int:
        return sum(1 for c in self.use_counts.values() if c > 0)

    def total_picks(self) -> int:
        return sum(self.use_counts.values())


def transform_local_to_world(
    lx: float, ly: float, lz: float,
    origin_x: float, origin_y: float, origin_z: float,
    yaw_deg: float,
    scale: float = 1.0,
) -> tuple[float, float, float]:
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    wx = origin_x + (lx * c - ly * s) * scale
    wy = origin_y + (lx * s + ly * c) * scale
    wz = origin_z + lz * scale
    return (wx, wy, wz)


class EnterableInteriorPlacer:
    """Universal city-agnostic enterable interior placer & manifest registry.

    Works with ANY city builder exposing `.place(...)`, `.add_light(...)`, `.add_spot(...)`,
    `.enterable` (dict), and optional `.occ` (`SpatialOccupancy`). Places the base enterable shell,
    stamps all 4–7 deterministic Tier-1 micro-kit overlay props, computes exact world doorway
    portals (front + optional rear back-alley exit), and registers rich UE 5.8 metadata!
    """

    def __init__(self, picker: InteriorVariantPicker) -> None:
        self.picker = picker
        self.placed_count: int = 0
        self.by_district: dict[str, int] = {}
        self.by_patch: dict[str, int] = {}
        self.by_archetype: dict[str, int] = {}
        self.overlays_placed: int = 0

    def place_variant(
        self,
        arch: Any,
        x: float,
        y: float,
        z: float,
        yaw_deg: float,
        *,
        district: str,
        theme: str | None = None,
        archetype_ids: list[str] | None = None,
        categories: list[str] | None = None,
        require_back_alley_exit: bool = False,
        max_footprint_m: float | None = None,
        scale: float = 1.0,
        ring: int = 2,
        band: str | None = None,
        patch_id: str | None = None,
        key_override: str | None = None,
        stamp_overlays: bool = True,
        add_portal_npc: bool = False,
        add_interior_light: bool = True,
        reserve_occ_radius: float = 0.0,
        note_override: str | None = None,
        palette_override: str | None = None,
        overlay_remap: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        var = self.picker.pick(
            theme=theme,
            archetype_ids=archetype_ids,
            categories=categories,
            require_back_alley_exit=require_back_alley_exit,
            max_footprint_m=max_footprint_m,
        )
        arch_id = var["archetype_id"]
        pal = palette_override or var["palette"]
        self.placed_count += 1
        ent_key = key_override or f"ent_{self.placed_count:03d}_{var['variant_id']}"
        if ent_key in arch.enterable:
            ent_key = f"{ent_key}_{self.placed_count:03d}"

        # 1. Stamp base multi-floor enterable shell
        arch.place(
            arch_id,
            x, y, z,
            yaw=yaw_deg,
            scale=scale,
            palette=pal,
            ring=ring,
            district=district,
            is_building=True,
            building_weight=2 if max(var["size_m"][0], var["size_m"][1]) >= 20.0 else 1,
            band=band,
        )
        if reserve_occ_radius > 0.0 and hasattr(arch, "occ"):
            arch.occ.add(x, y, reserve_occ_radius)

        # 2. Stamp deterministic rearranged Tier-1 micro-kit interior & threshold overlays
        n_ov = 0
        if stamp_overlays:
            for ov in var["interior_overlays"]:
                ov_pid = ov["part_id"]
                if overlay_remap is not None and ov_pid in overlay_remap:
                    ov_pid = overlay_remap[ov_pid]
                    if not ov_pid:
                        continue
                ox, oy, oz = transform_local_to_world(
                    ov["local_pos"][0], ov["local_pos"][1], ov["local_pos"][2],
                    x, y, z, yaw_deg, scale=scale,
                )
                ov_yaw = (yaw_deg + float(ov["yaw_deg"])) % 360.0
                arch.place(
                    ov_pid,
                    ox, oy, oz,
                    yaw=ov_yaw,
                    scale=round(float(ov["scale"]) * scale, 3),
                    palette=pal,
                    ring=ring,
                    district=district,
                )
                n_ov += 1
                self.overlays_placed += 1

        # 3. Compute exact world primary doorway portal (and optional rear back-alley portal!)
        p0 = var["primary_portal"]["pos"]
        p0n = var["primary_portal"].get("normal", [0.0, -1.0, 0.0])
        # Portal approach point sits 1.2m outside the open doorway threshold along portal normal
        px, py, pz = transform_local_to_world(
            float(p0[0]) + float(p0n[0]) * 1.2,
            float(p0[1]) + float(p0n[1]) * 1.2,
            float(p0[2]),
            x, y, z, yaw_deg, scale=scale,
        )
        rear_world = None
        for prt in var.get("portals", []):
            if prt.get("normal", [0.0, 0.0, 0.0])[1] > 0.5:
                rp = prt["pos"]
                rx, ry, rz = transform_local_to_world(
                    float(rp[0]), float(rp[1]) + 1.2, float(rp[2]),
                    x, y, z, yaw_deg, scale=scale,
                )
                rear_world = [round(rx, 2), round(ry, 2), round(rz, 2)]
                break

        # 4. Practical interior lighting & optional local portal NPC
        lp = var["lighting_profile"]
        if add_interior_light and hasattr(arch, "add_light"):
            arch.add_light(
                "interior_warm_glow",
                x, y, z + 3.4 * scale,
                lp["color_rgb"],
                int(16000 * lp["intensity_mult"]),
                14.0,
            )
        if add_portal_npc and hasattr(arch, "add_spot"):
            role_by_cat = {
                "hospitality": "bartender",
                "retail": "trader",
                "medical": "leader",
                "security": "guard",
                "industrial": "mechanic",
                "underworld": "trader",
                "transit": "worker",
                "aviation": "dock_master",
                "civic": "leader",
                "residential": "traveller",
            }
            arch.add_spot(
                role_by_cat.get(var["category"], "traveller"),
                px, py, pz,
                (yaw_deg - 90.0) % 360.0,
                "stand",
                f"{var['display_name']} entrance ({district})",
            )

        rec: dict[str, Any] = {
            "variant_id": var["variant_id"],
            "archetype": arch_id,
            "archetype_slug": var["archetype_slug"],
            "wave": var["wave"],
            "display_name": var["display_name"],
            "category": var["category"],
            "theme": var["theme"],
            "district": district,
            "patch_id": patch_id,
            "centre": [round(x, 2), round(y, 2), round(z, 2)],
            "yaw_deg": round(yaw_deg, 2),
            "scale": round(scale, 3),
            "bounds_m": [round(float(v) * scale, 2) for v in var["size_m"]],
            "portal": [round(px, 2), round(py, 2), round(pz, 2)],
            "rear_portal": rear_world,
            "floor_z_levels": var["floor_z_levels"],
            "stair_links": var["stair_links"],
            "storefront_signage": var["storefront_signage"],
            "lighting_profile": lp,
            "interior_overlays_count": n_ov,
            "walk_connected": True,
            "note": note_override or f"{var['display_name']} ({var['variant_id']}, {var['theme']})",
        }
        arch.enterable[ent_key] = rec
        self.by_district[district] = self.by_district.get(district, 0) + 1
        self.by_archetype[arch_id] = self.by_archetype.get(arch_id, 0) + 1
        if patch_id:
            self.by_patch[patch_id] = self.by_patch.get(patch_id, 0) + 1
        return rec

    def summary(self) -> dict[str, Any]:
        return {
            "total_variant_enterables_placed": self.placed_count,
            "distinct_variants_used": self.picker.distinct_variants_used(),
            "total_catalog_variants": len(self.picker.variants),
            "distinct_archetypes_used": len(self.by_archetype),
            "total_catalog_archetypes": len(ARCHETYPE_CONFIGS),
            "enterables_by_district": dict(sorted(self.by_district.items())),
            "patches_with_enterables": len(self.by_patch),
            "total_enterables_in_patches": sum(self.by_patch.values()),
            "interior_overlay_props_placed": self.overlays_placed,
        }


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate 180-variant procedural interior catalog for SpaceGame cities")
    ap.add_argument("--out", type=str, default=str(DEFAULT_OUT))
    args = ap.parse_args()

    out_path = Path(args.out)
    catalog = save_catalog(out_path)
    s = catalog["summary"]
    print(f"[interior_variant_multiplier] Wrote {out_path} ({out_path.stat().st_size // 1024} KB)")
    print(f"  Archetypes : {s['total_archetypes']} (Waves 1+2+3) × {s['variants_per_archetype']} = {s['total_variants']} named variants")
    print(f"  Overlays   : {s['unique_overlay_parts']} unique verified Tier-1 micro-kit parts | clearance_failures={s['walk_clearance_failures']}")
    print(f"  Themes     : {s['theme_distribution']}")
    print(f"  All GLBs   : {s['all_glbs_verified']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
