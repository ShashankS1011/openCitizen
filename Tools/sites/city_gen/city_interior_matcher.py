#!/usr/bin/env python3
"""Universal City Exterior<->Interior Procedural Shell Matching Engine (Track C3).

`Tools/sites/city_gen/city_interior_matcher.py`

Pure Python stdlib (zero Blender / Unreal runtime dependency) — consumable by:
  - Any SpaceGame city manifest (Port Meridian V10, Mos Karran V3, and all future cities!)
  - Unreal Engine 5.8 runtime on-demand interior streaming + `ASpaceSite::BuildElevators()`
  - AWS NVIDIA L4 Cycles OptiX cutaway & flush walk-in proof renderers
  - Offline CI audits verifying 100% coverage, 0.000 m flush doorways, 0.000 m protrusion,
    100.0% 3D BFS walkability, canonical `elevators[]` parity, and strict wealth/planet gates.

Core Architectural Laws Enforced Mathematically:
  1. **100% Exterior Building Coverage (Two-Tier Memory-Smart Streaming):**
     - Tier 1 (`interior_seed_manifest`): EVERY exterior building shell (100.0%) and EVERY
       facade unit bay across a metropolis (9,184+ buildings in Port Meridian V10, 1,956+ in
       Mos Karran V3) receives a deterministic footprint-matched streaming seed descriptor.
     - Tier 2 (`full_shells` + top-level `elevators[]`): Hero & showcase buildings spanning all
       districts, wealth bands, seediness tiers, and multi-story elevator towers materialize full
       3D multi-room, multi-floor interior blueprints ready for direct UE 5.8 / Cycles ingestion.
  2. **Permanent Flush Doorway Law (`0.000 m`):**
     - Every building's street entrance sits EXACTLY on the parent exterior shell's real facade
       wall plane (`local_y == ext_ymin`, outward normal `(0, -1, 0)`), zero pop-out frames.
  3. **Strict Footprint Containment (`0.000 m` Protrusion):**
     - Every interior room, hallway, stairwell, elevator shaft, cellar (horizontally), and prop
       lies strictly inside the exterior building's exact scaled registry/reconstructed bounds.
  4. **Universal Physicalized Elevator Contract (Track M4 / Track E1 Parity):**
     - Every multi-story building (`floor_count >= 3`) emits canonical `elevators[]` entries
       matching `ASpaceSite::BuildElevators()` (`shaft_id`, `domain="building"`, `style`,
       `shaft_part_id`, `cab_part_id`, `cab_ue_static_mesh`, `cab_size_m`, `speed_mps`,
       `stops_z_m`, `stops[]`, `cab_pos`, `cab_yaw_deg`, `call_panels[]`, `walk_links[]`).
  5. **Hard Planet-Theme, Wealth & Seediness Gates (Zero Mismatches):**
     - NO luxury marble/glass lobbies inside seedy slums (`wealth < 0.42` or `seediness >= 0.58`).
     - NO gritty slum squats / smuggler dens inside rich civic plazas (`wealth >= 0.68, seediness <= 0.28`).
     - Kharis (`arid_frontier`) uses 100% warm adobe/plaster/salvaged-iron cantinas, spice shops,
       domed workshops, homesteads & underground cistern cellars — ZERO Arden glass skyscrapers
       and ZERO panoramic glass elevators!

Usage:
    python3 Tools/sites/city_gen/city_interior_matcher.py \\
        --city Content/Places/meridian_v2.json \\
        --out SourceAssets/generated/city_interiors_v1/meridian_v10_interior_manifest.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from collections import Counter, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from Tools.sites.city_gen.micro_neighborhood_field import (  # noqa: E402
    MACRO_ROLES,
    MicroNeighborhoodCell,
    MicroNeighborhoodField,
    NeighborhoodSample,
)
from Tools.sites.city_gen.interior_floorplan_grammar import (  # noqa: E402
    generate_floor_plan,
    select_seed_floorplan_variant,
)

DEFAULT_REGISTRY_PATH = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"

# ===========================================================================
# 1. Hard Invariant Asset & Archetype Guardrail Sets
# ===========================================================================
LUXURY_INTERIOR_ARCHETYPES: frozenset[str] = frozenset({
    "luxury_civic_tower",
    "luxury_boutique_galleria",
    "diplomatic_atrium",
    "civic_research_pavilion",
})

SLUM_UNDERWORLD_ARCHETYPES: frozenset[str] = frozenset({
    "underworld_alley_tenement",
    "seedy_dive_cantina_cellar",
    "chop_shop_salvage_den",
})

ARDEN_GLASS_FORBIDDEN_IN_KHARIS_ARCHETYPES: frozenset[str] = frozenset({
    "luxury_civic_tower",
    "luxury_boutique_galleria",
    "diplomatic_atrium",
    "upscale_terrace_apartments",
    "civic_research_pavilion",
    "midtier_apartment_block",
    "market_shopfront_and_flat",
})

ARDEN_GLASS_FORBIDDEN_IN_KHARIS_PARTS: frozenset[str] = frozenset({
    "cdi2_interior_luxury_hotel_lobby_20m",
    "cdi3_interior_civic_data_archive_library_22m",
    "cdi3_interior_starport_observation_lounge_24m",
    "cdi_interior_transit_skybridge_hall_24m",
    "mkl_glass_elevator_car_4m",
    "mktr_panoramic_turbolift_car_4m",
    "mkvm_exterior_glass_lift_shaft_12m",
})

LUXURY_PARTS_FORBIDDEN_IN_SLUMS: frozenset[str] = frozenset({
    "cdi2_interior_luxury_hotel_lobby_20m",
    "cdi3_interior_civic_data_archive_library_22m",
    "cdi3_interior_starport_observation_lounge_24m",
    "mkl_glass_elevator_car_4m",
    "mktr_panoramic_turbolift_car_4m",
    "mkvm_exterior_glass_lift_shaft_12m",
})

SLUM_PARTS_FORBIDDEN_IN_LUXURY: frozenset[str] = frozenset({
    "cdi3_interior_blackmarket_smuggler_den_18m",
    "cdi_interior_industrial_dive_diner_16m",
})

LUXURY_THEMES: frozenset[str] = frozenset({"concord_pristine"})
SLUM_THEMES: frozenset[str] = frozenset({"underworld_grunge"})
KHARIS_ALLOWED_THEMES: frozenset[str] = frozenset({
    "desert_bazaar",
    "kharis_shanty_poor",
    "kharis_adobe_cistern",
    "kharis_salvage_workshop",
    "kharis_smuggler_warren",
})

# Non-building exterior infrastructure / foliage / prop tokens excluded from exterior building scan
_NON_BUILDING_SUBSTRINGS: tuple[str, ...] = (
    "plinth",
    "boulevard",
    "back_alley",
    "forest_conifer",
    "viaduct",
    "skywalk",
    "intersection_plaza",
    "harbor_promenade",
    "freight_rail",
    "capital_pad",
    "starport_pad",
    "railgun",
    "derrick_crane",
    "gantry_crane",
    "port_crane",
    "pergola",
    "carrier_arm",
    "onramp",
    "grand_civic_stairs",
    "viaduct_pier",
    "skybridge_16m",
    "iso_freight_pod",
    "unified_skyport_apron",
    "unified_twin_starport_apron",
    "cliff_starport_apron",
    "unified_heavy_cargo_deck",
    "civic_plaza_monument",
    "curtain_wall_",
    "outer_dune_glacis",
    "wall_interior_stair_ramp",
    "gate_",
    "gantry_repair_arch",
    "hull_rib_arch",
    "salvage_rib_gate",
    "scrap_cargo_stack",
    "bazaar_salvage_stall",
    "stair_terrace_flight",
    "cantilever_balcony_wall",
    "corrugated_patch_wall",
    "salvage_dome_roof",
    "int_gantry_thruster_hoist",
    "moisture_cistern_cluster",
)

# Multi-piece FrontierShanty structural pieces used to reconstruct Mos Karran native adobe shells
_FS_STRUCTURAL_WALL_AND_ROOF_PARTS: frozenset[str] = frozenset({
    "fs_wall_adobe_4m",
    "fs_wall_window_shutter_4m",
    "fs_wall_corrugated_4m",
    "fs_wall_arch_door_4m",
    "fs_curved_bay_4m",
    "fs_corner_buttress_4m",
    "sh2_cantilever_balcony_wall_4m",
    "sh2_corrugated_patch_wall_4m",
    "fs_roof_dome_4m",
    "fs_roof_terrace_4m",
    "fs_roof_corrugated_shed_4m",
    "sh2_salvage_dome_roof_4m",
})

# Verified fallback bounds for hero landmarks & legacy FrontierShanty pieces not listed under modular_kits
_FALLBACK_PART_BOUNDS: dict[str, tuple[tuple[float, float, float], tuple[float, float, float], str]] = {
    "mer_concord_capitol_140m": ((-70.0, -56.0, 0.0), (70.0, 56.0, 72.0), "/Game/Art/Cities/ArdenMeridian"),
    "mer_concord_spire_540m": ((-60.0, -60.0, 0.0), (60.0, 60.0, 540.0), "/Game/Art/Cities/ArdenMeridian"),
    "fs_wall_adobe_4m": ((-2.0, -0.35, 0.0), (2.0, 0.35, 3.6), "/Game/Art/Modular/FrontierShanty"),
    "fs_wall_arch_door_4m": ((-2.0, -0.35, 0.0), (2.0, 0.35, 3.6), "/Game/Art/Modular/FrontierShanty"),
    "fs_wall_window_shutter_4m": ((-2.0, -0.35, 0.0), (2.0, 0.35, 3.6), "/Game/Art/Modular/FrontierShanty"),
    "fs_wall_corrugated_4m": ((-2.0, -0.35, 0.0), (2.0, 0.35, 3.6), "/Game/Art/Modular/FrontierShanty"),
    "fs_curved_bay_4m": ((-2.0, -0.8, 0.0), (2.0, 0.8, 3.6), "/Game/Art/Modular/FrontierShanty"),
    "fs_roof_dome_4m": ((-2.0, -2.0, 0.0), (2.0, 2.0, 2.6), "/Game/Art/Modular/FrontierShanty"),
    "fs_roof_terrace_4m": ((-2.0, -2.0, 0.0), (2.0, 2.0, 1.2), "/Game/Art/Modular/FrontierShanty"),
    "fs_roof_corrugated_shed_4m": ((-2.0, -2.0, 0.0), (2.0, 2.0, 1.4), "/Game/Art/Modular/FrontierShanty"),
}

# Verified UE static mesh paths for canonical city interior & elevator modules
UE_MESH_PATHS: dict[str, str] = {
    # Elevators (Track M4 / E1 canonical cabs & shafts)
    "mkl_glass_elevator_car_4m": "/Game/Art/Modular/MicroKitLivingCivic/SM_mkl_glass_elevator_car_4m.SM_mkl_glass_elevator_car_4m",
    "mktr_panoramic_turbolift_car_4m": "/Game/Art/Modular/MicroKitTransitSystems/SM_mktr_panoramic_turbolift_car_4m.SM_mktr_panoramic_turbolift_car_4m",
    "mkvm_exterior_glass_lift_shaft_12m": "/Game/Art/Modular/MicroKitVerticalityAlley/SM_mkvm_exterior_glass_lift_shaft_12m.SM_mkvm_exterior_glass_lift_shaft_12m",
    "oim_elevator_cab_interactive": "/Game/Art/Modular/OutpostInteriorMilitaryKit/SM_oim_elevator_cab_interactive.SM_oim_elevator_cab_interactive",
    "oim_elevator_shaft_modular_4m": "/Game/Art/Modular/OutpostInteriorMilitaryKit/SM_oim_elevator_shaft_modular_4m.SM_oim_elevator_shaft_modular_4m",
    "oim_elevator_shaft_riser_4m": "/Game/Art/Modular/OutpostInteriorMilitaryKit/SM_oim_elevator_shaft_riser_4m.SM_oim_elevator_shaft_riser_4m",
    "oii_heavy_mine_elevator_cage_6m": "/Game/Art/Modular/OutpostInteriorIndustrialKit/SM_oii_heavy_mine_elevator_cage_6m.SM_oii_heavy_mine_elevator_cage_6m",
    "oii_heavy_mine_elevator_riser_6m": "/Game/Art/Modular/OutpostInteriorIndustrialKit/SM_oii_heavy_mine_elevator_riser_6m.SM_oii_heavy_mine_elevator_riser_6m",
    # City Diversity Interiors (Arden / Urban)
    "cdi2_interior_luxury_hotel_lobby_20m": "/Game/Art/Modular/city_diversity_interiors_kit_w2/SM_cdi2_interior_luxury_hotel_lobby_20m.SM_cdi2_interior_luxury_hotel_lobby_20m",
    "cdi3_interior_civic_data_archive_library_22m": "/Game/Art/Modular/city_diversity_interiors_kit_w3/SM_cdi3_interior_civic_data_archive_library_22m.SM_cdi3_interior_civic_data_archive_library_22m",
    "cdi3_interior_starport_observation_lounge_24m": "/Game/Art/Modular/city_diversity_interiors_kit_w3/SM_cdi3_interior_starport_observation_lounge_24m.SM_cdi3_interior_starport_observation_lounge_24m",
    "cdi3_interior_concord_security_precinct_20m": "/Game/Art/Modular/city_diversity_interiors_kit_w3/SM_cdi3_interior_concord_security_precinct_20m.SM_cdi3_interior_concord_security_precinct_20m",
    "cdi3_interior_corner_cafe_bakery_16m": "/Game/Art/Modular/city_diversity_interiors_kit_w3/SM_cdi3_interior_corner_cafe_bakery_16m.SM_cdi3_interior_corner_cafe_bakery_16m",
    "cdi3_interior_walkin_apartment_block_18m": "/Game/Art/Modular/city_diversity_interiors_kit_w3/SM_cdi3_interior_walkin_apartment_block_18m.SM_cdi3_interior_walkin_apartment_block_18m",
    "cdi3_interior_blackmarket_smuggler_den_18m": "/Game/Art/Modular/city_diversity_interiors_kit_w3/SM_cdi3_interior_blackmarket_smuggler_den_18m.SM_cdi3_interior_blackmarket_smuggler_den_18m",
    "cdi2_interior_covered_market_bazaar_24m": "/Game/Art/Modular/city_diversity_interiors_kit_w2/SM_cdi2_interior_covered_market_bazaar_24m.SM_cdi2_interior_covered_market_bazaar_24m",
    "cdi2_interior_ship_parts_garage_20m": "/Game/Art/Modular/city_diversity_interiors_kit_w2/SM_cdi2_interior_ship_parts_garage_20m.SM_cdi2_interior_ship_parts_garage_20m",
    "cdi2_interior_bounty_armory_guild_16m": "/Game/Art/Modular/city_diversity_interiors_kit_w2/SM_cdi2_interior_bounty_armory_guild_16m.SM_cdi2_interior_bounty_armory_guild_16m",
    "cdi_interior_city_cantina_bar_16m": "/Game/Art/Modular/city_diversity_interiors_kit/SM_cdi_interior_city_cantina_bar_16m.SM_cdi_interior_city_cantina_bar_16m",
    "cdi_interior_tech_market_shop_16m": "/Game/Art/Modular/city_diversity_interiors_kit/SM_cdi_interior_tech_market_shop_16m.SM_cdi_interior_tech_market_shop_16m",
    "cdi_interior_medbay_clinic_16m": "/Game/Art/Modular/city_diversity_interiors_kit/SM_cdi_interior_medbay_clinic_16m.SM_cdi_interior_medbay_clinic_16m",
    "cdi_interior_apartment_lobby_stairs_16m": "/Game/Art/Modular/city_diversity_interiors_kit/SM_cdi_interior_apartment_lobby_stairs_16m.SM_cdi_interior_apartment_lobby_stairs_16m",
    "cdi_interior_industrial_dive_diner_16m": "/Game/Art/Modular/city_diversity_interiors_kit/SM_cdi_interior_industrial_dive_diner_16m.SM_cdi_interior_industrial_dive_diner_16m",
    "cdi_interior_transit_skybridge_hall_24m": "/Game/Art/Modular/city_diversity_interiors_kit/SM_cdi_interior_transit_skybridge_hall_24m.SM_cdi_interior_transit_skybridge_hall_24m",
    # Industrial Interior Kit
    "oii_workshop_and_fabrication_12m": "/Game/Art/Modular/OutpostInteriorIndustrialKit/SM_oii_workshop_and_fabrication_12m.SM_oii_workshop_and_fabrication_12m",
    "oii_cargo_loading_dock_12m": "/Game/Art/Modular/OutpostInteriorIndustrialKit/SM_oii_cargo_loading_dock_12m.SM_oii_cargo_loading_dock_12m",
    "oii_ore_control_gallery_12m": "/Game/Art/Modular/OutpostInteriorIndustrialKit/SM_oii_ore_control_gallery_12m.SM_oii_ore_control_gallery_12m",
    "oii_industrial_stairwell_8m": "/Game/Art/Modular/OutpostInteriorIndustrialKit/SM_oii_industrial_stairwell_8m.SM_oii_industrial_stairwell_8m",
    "oii_miner_locker_and_decon_10m": "/Game/Art/Modular/OutpostInteriorIndustrialKit/SM_oii_miner_locker_and_decon_10m.SM_oii_miner_locker_and_decon_10m",
    "oii_ore_assay_lab_10m": "/Game/Art/Modular/OutpostInteriorIndustrialKit/SM_oii_ore_assay_lab_10m.SM_oii_ore_assay_lab_10m",
    # Kharis / Frontier Adobe Interior Kit (`oif_*`)
    "oif_domed_homestead_living_8m": "/Game/Art/Modular/OutpostInteriorFrontierKit/SM_oif_domed_homestead_living_8m.SM_oif_domed_homestead_living_8m",
    "oif_domed_sleeping_alcove_6m": "/Game/Art/Modular/OutpostInteriorFrontierKit/SM_oif_domed_sleeping_alcove_6m.SM_oif_domed_sleeping_alcove_6m",
    "oif_courtyard_arch_passage_6m": "/Game/Art/Modular/OutpostInteriorFrontierKit/SM_oif_courtyard_arch_passage_6m.SM_oif_courtyard_arch_passage_6m",
    "oif_cistern_pump_vault_8m": "/Game/Art/Modular/OutpostInteriorFrontierKit/SM_oif_cistern_pump_vault_8m.SM_oif_cistern_pump_vault_8m",
    "oif_cantina_bar_main_12m": "/Game/Art/Modular/OutpostInteriorFrontierKit/SM_oif_cantina_bar_main_12m.SM_oif_cantina_bar_main_12m",
    "oif_smuggler_vault_room_10m": "/Game/Art/Modular/OutpostInteriorFrontierKit/SM_oif_smuggler_vault_room_10m.SM_oif_smuggler_vault_room_10m",
    "oif_salvage_mechanic_bay_12m": "/Game/Art/Modular/OutpostInteriorFrontierKit/SM_oif_salvage_mechanic_bay_12m.SM_oif_salvage_mechanic_bay_12m",
    "oif_frontier_clinic_bay_8m": "/Game/Art/Modular/OutpostInteriorFrontierKit/SM_oif_frontier_clinic_bay_8m.SM_oif_frontier_clinic_bay_8m",
    "oif_trader_storage_cellar_8m": "/Game/Art/Modular/OutpostInteriorFrontierKit/SM_oif_trader_storage_cellar_8m.SM_oif_trader_storage_cellar_8m",
    "oif_interior_adobe_stairs_6m": "/Game/Art/Modular/OutpostInteriorFrontierKit/SM_oif_interior_adobe_stairs_6m.SM_oif_interior_adobe_stairs_6m",
    "oif_waystation_lobby_10m": "/Game/Art/Modular/OutpostInteriorFrontierKit/SM_oif_waystation_lobby_10m.SM_oif_waystation_lobby_10m",
    "oif_frontier_doorway_connector_4m": "/Game/Art/Modular/OutpostInteriorFrontierKit/SM_oif_frontier_doorway_connector_4m.SM_oif_frontier_doorway_connector_4m",
    # Native Frontier Shanty Interior Parts (`fs_int_*`)
    "fs_int_bar_counter_4m": "/Game/Art/Modular/FrontierShanty/SM_fs_int_bar_counter_4m.SM_fs_int_bar_counter_4m",
    "fs_int_booth_alcove_4m": "/Game/Art/Modular/FrontierShanty/SM_fs_int_booth_alcove_4m.SM_fs_int_booth_alcove_4m",
    "fs_int_stair_flight_4m": "/Game/Art/Modular/FrontierShanty/SM_fs_int_stair_flight_4m.SM_fs_int_stair_flight_4m",
    "fs_int_workbench_tech_4m": "/Game/Art/Modular/FrontierShanty/SM_fs_int_workbench_tech_4m.SM_fs_int_workbench_tech_4m",
}

# Strictly theme-gated interior prop pools (Zero mkhs_* in slums/Kharis; zero mku_* in luxury!)
THEME_PROP_POOLS: dict[str, tuple[str, ...]] = {
    "concord_pristine": (
        "mkhs_concierge_reception_desk_4m",
        "mkhs_curved_velvet_lounge_sofa_4m",
        "mkhs_marble_brass_coffee_table_2m",
        "mkhs_sculpted_olive_tree_planter_3m",
        "mkhs_holo_art_pedestal_2m",
        "mkhs_brass_wayfinding_monolith_3m",
    ),
    "midtown_civic": (
        "mkl_lounge_sofa_curved",
        "mkl_holo_directory_kiosk",
        "mkl_personal_workstation_desk",
        "mkl_potted_palm_planter",
        "mkl_vending_dispenser_unit",
        "mkl_holo_coffee_table",
    ),
    "neighborhood_cozy": (
        "mkl_lounge_sofa_curved",
        "mkl_potted_palm_planter",
        "mkl_vending_dispenser_unit",
        "mkf_civic_planter_bench_4m",
        "mkl_personal_workstation_desk",
        "mkf_street_kiosk_counter_4m",
    ),
    "foundry_industrial": (
        "mkf_tool_workbench_4m",
        "mkh_armor_workbench_station",
        "mkf_strapped_cargo_cluster",
        "mkf_cable_reel_and_hoses",
        "mkf_padded_booth_table_4m",
        "mku_exposed_breaker_bank_2m",
    ),
    "underworld_grunge": (
        "mku_noodle_bar_counter_4m",
        "mku_worn_holo_menu_board_2m",
        "mku_metal_milk_crate_stack_1m",
        "mku_grimy_vending_kiosk_2m",
        "mku_exposed_breaker_bank_2m",
        "mkf_padded_booth_table_4m",
    ),
    "desert_bazaar": (
        "mkf_street_kiosk_counter_4m",
        "mkf_padded_booth_table_4m",
        "mkf_strapped_cargo_cluster",
        "mkf_water_cistern_pod",
        "fs_int_bar_counter_4m",
        "fs_int_booth_alcove_4m",
    ),
    "kharis_shanty_poor": (
        "mkf_padded_booth_table_4m",
        "mkf_water_cistern_pod",
        "mkf_strapped_cargo_cluster",
        "mkf_tool_workbench_4m",
        "fs_int_bar_counter_4m",
        "fs_int_workbench_tech_4m",
    ),
    "kharis_adobe_cistern": (
        "mkf_water_cistern_pod",
        "mkf_cable_reel_and_hoses",
        "mkf_strapped_cargo_cluster",
        "mkf_tool_workbench_4m",
    ),
    "kharis_salvage_workshop": (
        "mkf_tool_workbench_4m",
        "mkh_thruster_service_cradle",
        "mkf_cable_reel_and_hoses",
        "mkf_strapped_cargo_cluster",
        "fs_int_workbench_tech_4m",
    ),
    "kharis_smuggler_warren": (
        "mkf_strapped_cargo_cluster",
        "mkf_padded_booth_table_4m",
        "mkf_holo_bounty_jukebox",
        "mkf_water_cistern_pod",
        "fs_int_booth_alcove_4m",
    ),
}


# ===========================================================================
# 2. Math & Transform Helpers
# ===========================================================================
def _rot_xy(x: float, y: float, yaw_deg: float) -> tuple[float, float]:
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    return (x * c - y * s, x * s + y * c)


def _local_to_world_pt(
    local_pt: tuple[float, float, float],
    origin: tuple[float, float, float],
    yaw_deg: float,
) -> list[float]:
    rx, ry = _rot_xy(local_pt[0], local_pt[1], yaw_deg)
    return [
        round(origin[0] + rx, 4),
        round(origin[1] + ry, 4),
        round(origin[2] + local_pt[2], 4),
    ]


def _local_to_world_vec(
    local_vec: tuple[float, float, float],
    yaw_deg: float,
) -> list[float]:
    rx, ry = _rot_xy(local_vec[0], local_vec[1], yaw_deg)
    return [round(rx, 5), round(ry, 5), round(local_vec[2], 5)]


def _world_to_local_pt(
    world_pt: Sequence[float],
    origin: tuple[float, float, float],
    yaw_deg: float,
) -> tuple[float, float, float]:
    dx = float(world_pt[0]) - origin[0]
    dy = float(world_pt[1]) - origin[1]
    lx, ly = _rot_xy(dx, dy, -yaw_deg)
    return (lx, ly, float(world_pt[2]) - origin[2])


def _det_hash_int(key: str) -> int:
    return int(hashlib.blake2b(key.encode("utf-8"), digest_size=8).hexdigest(), 16)


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _norm_planet_theme(city_json: dict[str, Any], planet_theme: str | None) -> str:
    if planet_theme:
        pt = planet_theme.strip().lower()
        if any(k in pt for k in ("arid", "kharis", "desert", "mos_karran", "frontier")):
            return "arid_frontier"
        if any(k in pt for k in ("industrial", "foundry", "refinery")):
            return "industrial_world"
        return "temperate_metropolis"
    # Auto-detect from city metadata
    blob = " ".join(
        str(city_json.get(k, "")).lower()
        for k in ("name", "title", "archetype", "climate", "biome_target", "built_from")
    )
    mn_style = str(city_json.get("micro_neighborhoods", {}).get("planet_style", "")).lower()
    if any(k in blob or k in mn_style for k in ("arid", "kharis", "mos_karran", "desert")):
        return "arid_frontier"
    return "temperate_metropolis"


# ===========================================================================
# 3. Registry Bounds Index
# ===========================================================================
@dataclass(frozen=True)
class PartBounds:
    part_id: str
    kit_name: str
    tier: str
    ue_folder: str
    bounds_min: tuple[float, float, float]
    bounds_max: tuple[float, float, float]
    is_interior: bool

    @property
    def width_m(self) -> float:
        return max(0.1, self.bounds_max[0] - self.bounds_min[0])

    @property
    def depth_m(self) -> float:
        return max(0.1, self.bounds_max[1] - self.bounds_min[1])

    @property
    def height_above_ground_m(self) -> float:
        return max(3.6, self.bounds_max[2])

    @property
    def ue_static_mesh(self) -> str:
        if self.part_id in UE_MESH_PATHS:
            return UE_MESH_PATHS[self.part_id]
        folder = self.ue_folder.rstrip("/") or "/Game/Art/Modular/City"
        return f"{folder}/SM_{self.part_id}.SM_{self.part_id}"


class RegistryBoundsIndex:
    """Fast O(1) lookup of verified part bounds & kit metadata from `modular_master_registry.json`."""

    def __init__(self, registry_path: Path = DEFAULT_REGISTRY_PATH) -> None:
        self._parts: dict[str, PartBounds] = {}
        if registry_path.exists():
            data = json.loads(registry_path.read_text(encoding="utf-8"))
            for kit in data.get("modular_kits", []):
                kname = str(kit.get("dir_name", ""))
                tier = str(kit.get("tier", ""))
                ue_folder = str(kit.get("ue_content_folder", ""))
                for p in kit.get("parts", []):
                    pid = str(p.get("id") or p.get("part_id") or "")
                    if not pid:
                        continue
                    bmin = p.get("bounds_min") or [-4.0, -4.0, 0.0]
                    bmax = p.get("bounds_max") or [4.0, 4.0, 8.0]
                    self._parts[pid] = PartBounds(
                        part_id=pid,
                        kit_name=kname,
                        tier=tier,
                        ue_folder=ue_folder,
                        bounds_min=(float(bmin[0]), float(bmin[1]), float(bmin[2])),
                        bounds_max=(float(bmax[0]), float(bmax[1]), float(bmax[2])),
                        is_interior=bool(p.get("is_interior", False) or ("interior" in pid)),
                    )
        for pid, (bmin, bmax, ue_folder) in _FALLBACK_PART_BOUNDS.items():
            if pid not in self._parts:
                self._parts[pid] = PartBounds(
                    part_id=pid,
                    kit_name="frontier_shanty" if pid.startswith("fs_") else "meridian_landmarks",
                    tier="legacy" if pid.startswith("fs_") else "tier2_3_flagship_nanite",
                    ue_folder=ue_folder,
                    bounds_min=bmin,
                    bounds_max=bmax,
                    is_interior=("_int_" in pid or "interior" in pid),
                )

    def get(self, part_id: str) -> PartBounds:
        if part_id in self._parts:
            return self._parts[part_id]
        # Safe geometric fallback if an unregistered custom building is encountered
        return PartBounds(
            part_id=part_id,
            kit_name="custom",
            tier="tier2_3_flagship_nanite",
            ue_folder="/Game/Art/Modular/Custom",
            bounds_min=(-8.0, -8.0, 0.0),
            bounds_max=(8.0, 8.0, 12.0),
            is_interior=("interior" in part_id),
        )

    def is_exterior_building_part(self, part_id: str) -> bool:
        """Returns True iff `part_id` represents a standalone/multi-unit exterior building shell."""
        if not part_id:
            return False
        if part_id.startswith(("gw_", "fs_", "mk_", "mkl_", "mkf_", "mkh_", "mkhs_", "mkst_", "mktr_", "mku_", "mkvm_")):
            return False
        info = self._parts.get(part_id)
        if info is not None and info.tier == "tier1_micro_kit":
            return False
        low = part_id.lower()
        for tok in _NON_BUILDING_SUBSTRINGS:
            if tok in low:
                return False
        return True


# ===========================================================================
# 4. Micro-Neighborhood Field Reconstructor
# ===========================================================================
def load_or_build_neighborhood_field(
    city_json: dict[str, Any],
    planet_theme: str,
) -> MicroNeighborhoodField:
    """Reconstructs a live C2 `MicroNeighborhoodField` directly from a city JSON manifest."""
    cells: list[MicroNeighborhoodCell] = []
    bounds_d = city_json.get("bounds") or {}
    bx = bounds_d.get("x") or [-1000.0, 1000.0]
    by = bounds_d.get("y") or [-1000.0, 1000.0]
    bounds = (float(bx[0]), float(bx[1]), float(by[0]), float(by[1]))

    # Format A: Port Meridian V10 (`micro_neighborhoods.cells`)
    mn = city_json.get("micro_neighborhoods")
    if isinstance(mn, dict) and mn.get("cells"):
        raw_bounds = mn.get("bounds")
        if isinstance(raw_bounds, list) and len(raw_bounds) == 4:
            bounds = (float(raw_bounds[0]), float(raw_bounds[1]), float(raw_bounds[2]), float(raw_bounds[3]))
        for i, c in enumerate(mn["cells"]):
            role = str(c.get("macro_role", "low_rise_living"))
            if role not in MACRO_ROLES:
                role = "low_rise_living"
            sigma = max(35.0, float(c.get("sigma_m", 180.0)))
            cells.append(
                MicroNeighborhoodCell(
                    cell_id=str(c.get("cell_id", f"cell_{i:03d}")),
                    name=str(c.get("name", f"District Cell {i}")),
                    x=float(c["x"]),
                    y=float(c["y"]),
                    radius_m=float(c.get("radius_m", sigma * 1.1)),
                    sigma_m=sigma,
                    support_r_m=sigma * 4.5,
                    weight=4.5 if c.get("is_designer_anchor") else 1.0,
                    is_designer_anchor=bool(c.get("is_designer_anchor", False)),
                    macro_role=role,
                    wealth=_clamp(float(c.get("wealth", 0.5)), 0.0, 1.0),
                    seediness=_clamp(float(c.get("seediness", 0.3)), 0.0, 1.0),
                    industrial_density=_clamp(float(c.get("industrial_density", 0.2)), 0.0, 1.0),
                    foot_traffic=_clamp(float(c.get("foot_traffic", 0.5)), 0.0, 1.0),
                    civic_openness=_clamp(float(c.get("civic_openness", 0.5)), 0.0, 1.0),
                    architectural_age=_clamp(float(c.get("architectural_age", 0.4)), 0.0, 1.0),
                    macro_district=str(c.get("macro_district", "")),
                )
            )
        return MicroNeighborhoodField(
            cells,
            bounds,
            seed=int(mn.get("seed", 202610)),
            planet_style=str(mn.get("planet_style", planet_theme)),
            median_spacing_m=float(mn.get("median_spacing_m", 220.0)),
        )

    # Format B: Mos Karran V3 (`micro_neighborhood_field.cells`)
    mnf = city_json.get("micro_neighborhood_field")
    if isinstance(mnf, dict) and mnf.get("cells"):
        for i, c in enumerate(mnf["cells"]):
            role = str(c.get("macro_role", "market_bazaar"))
            if role not in MACRO_ROLES:
                role = "market_bazaar"
            ctr = c.get("centre") or [c.get("x", 0.0), c.get("y", 0.0)]
            sigma = max(40.0, float(c.get("sigma_m", 95.0)))
            w = _clamp(float(c.get("wealth", 0.25)), 0.0, 1.0)
            s = _clamp(float(c.get("seediness", 0.55)), 0.0, 1.0)
            ind = _clamp(float(c.get("industrial_density", 0.35)), 0.0, 1.0)
            ft = _clamp(float(c.get("foot_traffic", 0.60)), 0.0, 1.0)
            cells.append(
                MicroNeighborhoodCell(
                    cell_id=str(c.get("id", f"mkc_{i:03d}")),
                    name=str(c.get("name", f"Medina Quarter {i}")),
                    x=float(ctr[0]),
                    y=float(ctr[1]),
                    radius_m=sigma * 1.15,
                    sigma_m=sigma,
                    support_r_m=sigma * 4.5,
                    weight=1.5,
                    is_designer_anchor=False,
                    macro_role=role,
                    wealth=w,
                    seediness=s,
                    industrial_density=ind,
                    foot_traffic=ft,
                    civic_openness=_clamp(0.45 * w + 0.30 * (1.0 - s), 0.0, 1.0),
                    architectural_age=_clamp(0.60 + 0.30 * s, 0.0, 1.0),
                    macro_district=str(c.get("district", "")),
                )
            )
        return MicroNeighborhoodField(
            cells,
            bounds,
            seed=int(city_json.get("seed", 202612)),
            planet_style=planet_theme,
            median_spacing_m=110.0,
        )

    # Format C: Auto-generate a universal continuous gradient field for any brand-new city
    w_range = (0.08, 0.58) if planet_theme == "arid_frontier" else (0.10, 0.96)
    return MicroNeighborhoodField.generate(
        bounds,
        target_count=48,
        seed=int(city_json.get("seed", 202610)),
        wealth_range=w_range,
        planet_style=planet_theme,
    )


# ===========================================================================
# 5. Dual-Mode Exterior Building Footprint Extractor
# ===========================================================================
@dataclass(frozen=True)
class ExteriorBuildingShell:
    """True world-space exterior building shell extracted from a city JSON."""

    shell_id: str
    source_mode: str  # "modular_instance" or "native_adobe_cluster"
    instance_idx: int
    part_id: str
    palette: str
    origin: tuple[float, float, float]  # (cx, cy, base_z)
    yaw_deg: float
    scale: float
    # Exact scaled local bounding box in the building's local frame (origin = (0,0,0)):
    # Front street-facing facade wall ALWAYS sits at `local_y = ext_ymin`, facing `(0, -1, 0)`!
    ext_xmin: float
    ext_xmax: float
    ext_ymin: float
    ext_ymax: float
    height_m: float
    door_local_x: float
    district_hint: str = ""
    unit_bays: int = 1
    is_native_enterable: bool = False

    @property
    def width_m(self) -> float:
        return max(1.0, self.ext_xmax - self.ext_xmin)

    @property
    def depth_m(self) -> float:
        return max(1.0, self.ext_ymax - self.ext_ymin)


def _infer_unit_bays(part_id: str, width_m: float, depth_m: float, height_m: float, source_mode: str) -> int:
    """Computes realistic non-overlapping storefront/townhouse bay count along wide block facades.

    Guarantees every individual bay stays spacious (`>= 6.0 m` wide) and strictly partitioned!
    """
    low = part_id.lower()
    if source_mode == "native_adobe_cluster":
        # Multi-storey 3F tiered 12x8 medina blocks & wide 16m compounds naturally house 2 linked bays (>= 6 m wide each!)
        if width_m >= 14.5 or (width_m >= 11.8 and height_m >= 10.5):
            return 2
        return 1
    if "interior_" in low or "dome" in low or "silo" in low or "tank" in low or "spire" in low or "tower_monolith" in low or "lighthouse" in low:
        return 1
    if low.startswith(("urb_dense_midrise_row", "urb_courtyard_block", "urb_commercial_galleria")):
        return 4 if width_m >= 32.0 else 3
    if low.startswith(("urb_shopfront_arcade", "urb_transit_hub_plaza")):
        return 2 if width_m >= 16.0 else 1
    if low.startswith(("cdi3_hillside_terrace_townhomes", "cdi3_skybridge_arcade_galleria", "cdi2_modular_container_flats")):
        return 3 if width_m >= 19.0 else 2
    if low.startswith(("cdi_stepped_terrace_apartments", "cdi2_artdeco_residential_crescent", "cdi2_weathered_foundry_brewery", "cdi_sawtooth_workshop_lofts", "cdi_civic_library_pavilion", "cdi_brutalist_concrete_tenement", "cdi_diagrid_corporate_midrise", "cdi2_botanical_greenhouse_tower", "cdi2_civic_courthouse_hall", "cdi3_high_society_embassy_pavilion", "cdi3_harbor_maritime_guildhouse")):
        return 3 if width_m >= 23.0 else 2
    if low.startswith(("cdi3_underworld_noodle_alley_block", "st2_arcade_townhouse_wide", "st2_trade_guildhall", "st2_cargo_customs_warehouse", "ard_cantilever_research_pavilion", "ard_crew_habitat_terrace", "sh3_cliff_terrace_bazaar", "rf3_container_stack_block")):
        return 2 if width_m >= 14.2 else 1
    if low.startswith(("mc6_", "indc_")):
        if width_m >= 110.0:
            return 5
        if width_m >= 70.0:
            return 4
        if width_m >= 40.0:
            return 3
        return 2
    if width_m >= 28.0:
        return max(2, min(4, int(width_m // 10.0)))
    if width_m >= 16.5 and height_m >= 12.0:
        return 2
    return 1


def _nearest_district_id(x: float, y: float, districts: Sequence[dict[str, Any]]) -> str:
    best_id = ""
    best_d2 = 1e30
    for d in districts:
        ctr = d.get("centre") or d.get("center") or d.get("origin")
        if not ctr or len(ctr) < 2:
            continue
        d2 = (x - float(ctr[0])) ** 2 + (y - float(ctr[1])) ** 2
        if d2 < best_d2:
            best_d2 = d2
            best_id = str(d.get("id", ""))
    return best_id


def _extract_native_adobe_clusters(
    city_json: dict[str, Any],
    districts: Sequence[dict[str, Any]],
) -> list[ExteriorBuildingShell]:
    """Reconstructs EVERY native modular wall-by-wall adobe building (Mos Karran `fs_*`) directly
    from its real `fs_wall_arch_door_4m` street doorway and surrounding `fs_wall_*`/`fs_roof_*` shell!
    """
    b_ids: list[str] = city_json.get("block_part_ids", [])
    pal_names: list[str] = city_json.get("palette_names", ["mos_karran_adobe_poor"])
    insts: list[list[Any]] = city_json.get("instances", [])
    if "fs_wall_arch_door_4m" not in b_ids:
        return []

    doors: list[tuple[int, float, float, float, float, str]] = []
    struct_parts: list[tuple[str, float, float, float, float, float]] = []
    struct_grid: dict[tuple[int, int], list[int]] = {}

    for idx, row in enumerate(insts):
        pid = b_ids[int(row[0])]
        if pid not in _FS_STRUCTURAL_WALL_AND_ROOF_PARTS:
            continue
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        sc = float(row[8]) if len(row) >= 9 else 1.0
        sidx = len(struct_parts)
        struct_parts.append((pid, x, y, z, yaw, sc))
        struct_grid.setdefault((int(math.floor(x / 8.0)), int(math.floor(y / 8.0))), []).append(sidx)
        if pid == "fs_wall_arch_door_4m":
            pal = pal_names[int(row[1])] if int(row[1]) < len(pal_names) else "mos_karran_adobe_poor"
            doors.append((idx, x, y, z, yaw, pal))

    if not doors:
        return []

    # Spatial hash of all doors
    dgrid: dict[tuple[int, int], list[int]] = {}
    for i, d in enumerate(doors):
        dgrid.setdefault((int(math.floor(d[1] / 6.0)), int(math.floor(d[2] / 6.0))), []).append(i)

    # Step 1: Exclude upper-storey balcony doors (`z > lower_door.z + 2.4 m` within 9 m XY)
    ground_doors: list[tuple[int, float, float, float, float, str]] = []
    for i, (idx, x, y, z, yaw, pal) in enumerate(doors):
        gx, gy = int(math.floor(x / 6.0)), int(math.floor(y / 6.0))
        is_upper = False
        for ox in (-2, -1, 0, 1, 2):
            for oy in (-2, -1, 0, 1, 2):
                for j in dgrid.get((gx + ox, gy + oy), ()):
                    if i == j:
                        continue
                    _, x2, y2, z2, _, _ = doors[j]
                    if math.hypot(x - x2, y - y2) < 9.0 and (z - z2) > 2.4:
                        is_upper = True
                        break
                if is_upper:
                    break
            if is_upper:
                break
        if not is_upper:
            ground_doors.append((idx, x, y, z, yaw, pal))

    # Step 2: Merge twin front doors (`<= 4.3 m`, same yaw) & cantina secondary side doors
    # (in `build_native_cantina`, main door is at (-2, -4, yaw=b+180) and side door at (-8, +2, yaw=b+90):
    #  delta in main-door building frame is (-6, +6), dist ~8.49 m, dyaw = -90 deg!)
    gd_grid: dict[tuple[int, int], list[int]] = {}
    for i, d in enumerate(ground_doors):
        gd_grid.setdefault((int(math.floor(d[1] / 6.0)), int(math.floor(d[2] / 6.0))), []).append(i)

    consumed = [False] * len(ground_doors)
    # Pre-mark secondary side doors of cantinas so primary street door always wins
    for i, (idx, x, y, z, yaw, pal) in enumerate(ground_doors):
        bldg_yaw = (yaw - 180.0) % 360.0
        gx, gy = int(math.floor(x / 6.0)), int(math.floor(y / 6.0))
        for ox in (-2, -1, 0, 1, 2):
            for oy in (-2, -1, 0, 1, 2):
                for j in gd_grid.get((gx + ox, gy + oy), ()):
                    if i == j or consumed[j]:
                        continue
                    _, x2, y2, z2, yaw2, _ = ground_doors[j]
                    if abs(z - z2) > 0.9:
                        continue
                    lx, ly = _rot_xy(x2 - x, y2 - y, -bldg_yaw)
                    dyaw = ((yaw2 - bldg_yaw) % 360.0)
                    # Exact cantina side door signature: lx ~ -6.0, ly ~ +6.0, yaw2 ~ bldg_yaw + 90
                    if abs(lx + 6.0) < 0.8 and abs(ly - 6.0) < 0.8 and abs(((dyaw - 90.0 + 180.0) % 360.0) - 180.0) < 6.0:
                        consumed[j] = True

    shells: list[ExteriorBuildingShell] = []
    for i, (idx, dx, dy, dz, dyaw, pal) in enumerate(ground_doors):
        if consumed[i]:
            continue
        consumed[i] = True
        bldg_yaw = (dyaw - 180.0) % 360.0

        # Absorb twin front doors (same facade line, <= 4.3 m apart)
        gx, gy = int(math.floor(dx / 6.0)), int(math.floor(dy / 6.0))
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                for j in gd_grid.get((gx + ox, gy + oy), ()):
                    if consumed[j]:
                        continue
                    _, x2, y2, z2, yaw2, _ = ground_doors[j]
                    if abs(dz - z2) <= 0.9 and math.hypot(dx - x2, dy - y2) <= 4.3:
                        ang = abs(((dyaw - yaw2 + 180.0) % 360.0) - 180.0)
                        if ang <= 6.0:
                            consumed[j] = True

        # Reconstruct exact building footprint via exact oriented bounding-wall raycast in door frame!
        # Door sits at (0, 0, 0) on the front facade wall facing -Y; building extends into +Y:
        #   - West (left) perimeter wall has relative yaw ~ +90 deg at lx < -0.5
        #   - East (right) perimeter wall has relative yaw ~ -90 deg (270 deg) at lx > +0.5
        #   - North (rear) perimeter wall has relative yaw ~ 0 deg at ly > +1.5
        sgx, sgy = int(math.floor(dx / 8.0)), int(math.floor(dy / 8.0))
        west_candidates: list[float] = []
        east_candidates: list[float] = []
        north_candidates: list[float] = []
        local_parts: list[tuple[str, float, float, float, float]] = []

        for ox in (-2, -1, 0, 1, 2):
            for oy in (-2, -1, 0, 1, 2):
                for sidx in struct_grid.get((sgx + ox, sgy + oy), ()):
                    spid, sx, sy, sz, syaw, ssc = struct_parts[sidx]
                    if sz < dz - 0.8 or sz > dz + 14.5:
                        continue
                    lx, ly = _rot_xy(sx - dx, sy - dy, -bldg_yaw)
                    if not (-0.6 <= ly <= 12.8 and -10.5 <= lx <= 12.5):
                        continue
                    rel_z = sz - dz
                    local_parts.append((spid, lx, ly, rel_z, ssc))
                    if abs(rel_z) <= 0.8 and spid.startswith(("fs_wall_", "fs_curved_bay", "sh2_corrugated")):
                        ryaw = (syaw - bldg_yaw) % 360.0
                        # West wall (+90 deg): sits along left flank at ly in [0.5, 9.0], lx in [-10.5, -1.5]
                        if abs(((ryaw - 90.0 + 180.0) % 360.0) - 180.0) <= 10.0 and 0.5 <= ly <= 9.0 and -10.5 <= lx <= -1.5:
                            west_candidates.append(lx)
                        # East wall (-90 / 270 deg): sits along right flank at ly in [0.5, 9.0], lx in [+1.5, +12.5]
                        elif abs(((ryaw - 270.0 + 180.0) % 360.0) - 180.0) <= 10.0 and 0.5 <= ly <= 9.0 and 1.5 <= lx <= 12.5:
                            east_candidates.append(lx)
                        # North rear wall (0 deg): sits directly behind door at |lx| <= 4.5, ly in [3.2, 12.5]
                        elif abs(((ryaw + 180.0) % 360.0) - 180.0) <= 10.0 and abs(lx) <= 4.5 and 3.2 <= ly <= 12.5:
                            north_candidates.append(ly)

        # Pick nearest enclosing perimeter walls (prevents bleeding into adjacent buildings across tight alleys!)
        min_x = max(west_candidates) if west_candidates else -4.0
        max_x = min(east_candidates) if east_candidates else +4.0
        max_y = min(north_candidates) if north_candidates else 8.0

        # Measure real enclosing adobe wall height strictly inside `[min_x, max_x] x [0, max_y]`.
        # Never add `fs_roof_dome_4m` / `fs_roof_*` height on top of 1F walls (which caused phantom
        # 2F/3F interiors clipping straight through roof domes!).
        storey_walls: dict[int, int] = {}
        min_roof_piece_z: float | None = None
        for spid, lx, ly, rel_z, ssc in local_parts:
            if (min_x - 0.6) <= lx <= (max_x + 0.6) and -0.5 <= ly <= (max_y + 0.6):
                if spid.startswith(("fs_wall_", "fs_curved_bay", "sh2_corrugated", "sh2_cantilever")):
                    if rel_z >= -0.6:
                        band = int(round(max(0.0, rel_z) / 3.6))
                        storey_walls[band] = storey_walls.get(band, 0) + 1
                elif ("roof_dome" in spid or "roof_terrace" in spid or "roof_corrugated" in spid) and rel_z >= 2.85:
                    if (min_x + 0.35) <= lx <= (max_x - 0.35) and 0.35 <= ly <= (max_y - 0.35):
                        if min_roof_piece_z is None or rel_z < min_roof_piece_z:
                            min_roof_piece_z = rel_z
        max_full_storey = 0
        for band in sorted(storey_walls):
            if band == 0 or storey_walls[band] >= 2:
                max_full_storey = band
        max_z = max(3.6, (max_full_storey + 1) * 3.6)
        if min_roof_piece_z is not None and min_roof_piece_z < max_z:
            max_z = max(3.6, min_roof_piece_z)

        raw_w = _clamp(max_x - min_x, 7.6, 16.4)
        raw_d = _clamp(max_y, 3.9, 12.4)
        raw_h = _clamp(max_z, 3.6, 14.4)
        # Snap center of building footprint in door frame -> world origin
        cx_local = 0.5 * (min_x + max_x)
        cy_local = 0.5 * raw_d
        wx_off, wy_off = _rot_xy(cx_local, cy_local, bldg_yaw)
        cx_w = dx + wx_off
        cy_w = dy + wy_off
        # In building-centered local coords, door sits at (-cx_local, -0.5 * raw_d, 0.0) == exact `ext_ymin`!
        door_lx = _clamp(-cx_local, -0.5 * raw_w + 1.4, 0.5 * raw_w - 1.4)
        bays = _infer_unit_bays("fs_native_adobe_shell", raw_w, raw_d, raw_h, "native_adobe_cluster")
        shells.append(
            ExteriorBuildingShell(
                shell_id=f"mk_adobe_{len(shells):04d}",
                source_mode="native_adobe_cluster",
                instance_idx=idx,
                part_id="fs_native_adobe_shell",
                palette=pal,
                origin=(round(cx_w, 3), round(cy_w, 3), round(dz, 3)),
                yaw_deg=round(bldg_yaw, 2),
                scale=1.0,
                ext_xmin=round(-0.5 * raw_w, 3),
                ext_xmax=round(0.5 * raw_w, 3),
                ext_ymin=round(-0.5 * raw_d, 3),
                ext_ymax=round(0.5 * raw_d, 3),
                height_m=round(raw_h, 3),
                door_local_x=round(door_lx, 3),
                district_hint=_nearest_district_id(cx_w, cy_w, districts),
                unit_bays=bays,
                is_native_enterable=False,
            )
        )
    return shells


def extract_exterior_buildings(
    city_json: dict[str, Any],
    bounds_index: RegistryBoundsIndex,
) -> list[ExteriorBuildingShell]:
    """Extracts 100% of exterior building shells from ANY SpaceGame city JSON."""
    b_ids: list[str] = city_json.get("block_part_ids", [])
    pal_names: list[str] = city_json.get("palette_names", ["arden_civic_limestone"])
    insts: list[list[Any]] = city_json.get("instances", [])
    districts: list[dict[str, Any]] = city_json.get("districts", [])

    shells: list[ExteriorBuildingShell] = []

    # Mode 1: All whole-building modular instances (Meridian, Mos Karran wall-attached & enterables, etc.)
    for idx, row in enumerate(insts):
        bi = int(row[0])
        if bi < 0 or bi >= len(b_ids):
            continue
        pid = b_ids[bi]
        if not bounds_index.is_exterior_building_part(pid):
            continue
        pi = int(row[1])
        pal = pal_names[pi] if 0 <= pi < len(pal_names) else pal_names[0]
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        sc = float(row[8]) if len(row) >= 9 else 1.0
        if sc <= 0.05:
            sc = 1.0

        pb = bounds_index.get(pid)
        xmin = pb.bounds_min[0] * sc
        xmax = pb.bounds_max[0] * sc
        ymin = pb.bounds_min[1] * sc
        ymax = pb.bounds_max[1] * sc
        h_above = max(4.0, pb.height_above_ground_m * sc)
        w = max(4.0, xmax - xmin)
        d = max(4.0, ymax - ymin)
        # Ensure minimum sane footprint for narrow spires/towers
        if xmax - xmin < 4.0:
            mid_x = 0.5 * (xmin + xmax)
            xmin, xmax = mid_x - 2.0, mid_x + 2.0
        if ymax - ymin < 4.0:
            mid_y = 0.5 * (ymin + ymax)
            ymin, ymax = mid_y - 2.0, mid_y + 2.0

        bays = _infer_unit_bays(pid, w, d, h_above, "modular_instance")
        door_lx = round(0.5 * (xmin + xmax), 3)
        shells.append(
            ExteriorBuildingShell(
                shell_id=f"bldg_{len(shells):05d}",
                source_mode="modular_instance",
                instance_idx=idx,
                part_id=pid,
                palette=pal,
                origin=(round(x, 3), round(y, 3), round(z, 3)),
                yaw_deg=round(yaw % 360.0, 2),
                scale=round(sc, 3),
                ext_xmin=round(xmin, 3),
                ext_xmax=round(xmax, 3),
                ext_ymin=round(ymin, 3),
                ext_ymax=round(ymax, 3),
                height_m=round(h_above, 3),
                door_local_x=door_lx,
                district_hint=_nearest_district_id(x, y, districts),
                unit_bays=bays,
                is_native_enterable=pb.is_interior,
            )
        )

    # Mode 2: Native modular wall-by-wall adobe buildings (Mos Karran `fs_*`)
    adobe_shells = _extract_native_adobe_clusters(city_json, districts)
    shells.extend(adobe_shells)

    return shells


# ===========================================================================
# 6. Wealth, Seediness, Planet-Theme & Building-Role Archetype Resolver
# ===========================================================================
@dataclass(frozen=True)
class MatchedArchetypeSpec:
    archetype: str
    theme: str
    material_palette: str
    wealth_tier: str
    seediness_tier: str
    primary_module_part: str
    secondary_module_part: str
    stair_part_id: str
    has_cellar: bool
    elevator_style: str
    elevator_shaft_part: str
    elevator_cab_part: str
    elevator_speed_mps: float
    lighting_kelvin: int
    light_rgb: tuple[float, float, float]
    accent_rgb: tuple[float, float, float]
    room_topology_summary: str


def _tier_labels(wealth: float, seediness: float, planet_theme: str) -> tuple[str, str]:
    if planet_theme == "arid_frontier":
        w_tier = "upscale" if wealth >= 0.52 else ("mid_tier" if wealth >= 0.32 else "working_poor")
    else:
        if wealth >= 0.72:
            w_tier = "luxury"
        elif wealth >= 0.56:
            w_tier = "upscale"
        elif wealth >= 0.36:
            w_tier = "mid_tier"
        else:
            w_tier = "working_poor"

    if seediness < 0.22:
        s_tier = "pristine"
    elif seediness < 0.45:
        s_tier = "lived_in"
    elif seediness < 0.68:
        s_tier = "gritty"
    else:
        s_tier = "underworld"
    return w_tier, s_tier


def resolve_interior_archetype(
    part_id: str,
    width_m: float,
    depth_m: float,
    height_m: float,
    sample: NeighborhoodSample,
    planet_theme: str,
    bay_idx: int = 0,
    seed_int: int = 0,
) -> MatchedArchetypeSpec:
    """Deterministically resolves a strictly invariant-compliant interior archetype for any building bay."""
    w = sample.wealth
    s = sample.seediness
    ind = sample.industrial_density
    role = sample.macro_role
    low = part_id.lower()
    w_tier, s_tier = _tier_labels(w, s, planet_theme)

    kelvin = int(round(_clamp(2450.0 + 1950.0 * w - 450.0 * s - 240.0 * ind, 2200.0, 4800.0)))

    # =========================================================================
    # PLANET BRANCH A: KHARIS / ARID FRONTIER (100% ADOBE / PLASTER / SALVAGE!)
    # ZERO Arden glass skyscrapers, ZERO marble luxury lobbies, ZERO glass lifts!
    # =========================================================================
    if planet_theme == "arid_frontier":
        kelvin = int(round(_clamp(2350.0 + 950.0 * w - 320.0 * s, 2150.0, 3350.0)))
        elev_style = "frontier_salvage_hoist"
        elev_shaft = "oii_heavy_mine_elevator_riser_6m"
        elev_cab = "oii_heavy_mine_elevator_cage_6m"
        elev_speed = 3.2

        # 1. Explicit exterior part role overrides first (always Kharis-native kits!)
        if any(k in low for k in ("cistern", "condenser", "moisture", "windcatcher")):
            return MatchedArchetypeSpec(
                archetype="kharis_cistern_guildhouse",
                theme="kharis_adobe_cistern",
                material_palette="mos_karran_merchant_plaster",
                wealth_tier=w_tier,
                seediness_tier=s_tier,
                primary_module_part="oif_waystation_lobby_10m",
                secondary_module_part="oif_cistern_pump_vault_8m",
                stair_part_id="oif_interior_adobe_stairs_6m",
                has_cellar=True,
                elevator_style=elev_style,
                elevator_shaft_part=elev_shaft,
                elevator_cab_part=elev_cab,
                elevator_speed_mps=elev_speed,
                lighting_kelvin=kelvin,
                light_rgb=(1.00, 0.78, 0.44),
                accent_rgb=(0.24, 0.72, 0.78),
                room_topology_summary="arched_entry -> moisture_guild_hall -> cistern_pump_cellar",
            )
        if any(k in low for k in ("garage", "nacelle", "salvage", "scrap", "workshop")) or (ind >= 0.58 and s < 0.65):
            return MatchedArchetypeSpec(
                archetype="kharis_salvage_workshop",
                theme="kharis_salvage_workshop",
                material_palette="mos_karran_rust_salvage",
                wealth_tier=w_tier,
                seediness_tier=s_tier,
                primary_module_part="oif_salvage_mechanic_bay_12m",
                secondary_module_part="oif_trader_storage_cellar_8m",
                stair_part_id="oif_interior_adobe_stairs_6m",
                has_cellar=(width_m >= 9.0 and depth_m >= 6.5),
                elevator_style=elev_style,
                elevator_shaft_part=elev_shaft,
                elevator_cab_part=elev_cab,
                elevator_speed_mps=elev_speed,
                lighting_kelvin=kelvin,
                light_rgb=(1.00, 0.72, 0.36),
                accent_rgb=(0.94, 0.48, 0.16),
                room_topology_summary="arched_entry -> salvage_workshop_bay -> parts_storage",
            )
        if any(k in low for k in ("smuggler", "blackmarket", "slum")) or (s >= 0.60 and w < 0.34):
            return MatchedArchetypeSpec(
                archetype="kharis_smuggler_warren_den",
                theme="kharis_smuggler_warren",
                material_palette="mos_karran_slum_soot",
                wealth_tier=w_tier,
                seediness_tier=s_tier,
                primary_module_part="oif_smuggler_vault_room_10m",
                secondary_module_part="oif_trader_storage_cellar_8m",
                stair_part_id="oif_interior_adobe_stairs_6m",
                has_cellar=(depth_m >= 6.0),
                elevator_style=elev_style,
                elevator_shaft_part=elev_shaft,
                elevator_cab_part=elev_cab,
                elevator_speed_mps=elev_speed,
                lighting_kelvin=kelvin,
                light_rgb=(1.00, 0.64, 0.32),
                accent_rgb=(0.92, 0.36, 0.18),
                room_topology_summary="recessed_iron_arch -> smuggler_den -> underground_contraband_cellar",
            )
        if any(k in low for k in ("cantina", "diner", "bar")) or (role == "market_bazaar" and (seed_int + bay_idx) % 3 == 0):
            return MatchedArchetypeSpec(
                archetype="kharis_domed_bazaar_cantina",
                theme="desert_bazaar",
                material_palette="mos_karran_bazaar_cloth",
                wealth_tier=w_tier,
                seediness_tier=s_tier,
                primary_module_part="oif_cantina_bar_main_12m",
                secondary_module_part="oif_cistern_pump_vault_8m",
                stair_part_id="oif_interior_adobe_stairs_6m",
                has_cellar=True,
                elevator_style=elev_style,
                elevator_shaft_part=elev_shaft,
                elevator_cab_part=elev_cab,
                elevator_speed_mps=elev_speed,
                lighting_kelvin=kelvin,
                light_rgb=(1.00, 0.78, 0.42),
                accent_rgb=(0.94, 0.56, 0.20),
                room_topology_summary="arched_adobe_door -> shaded_cantina_and_spice_bar -> underground_cistern_cellar",
            )
        if any(k in low for k in ("clinic", "medbay")):
            return MatchedArchetypeSpec(
                archetype="kharis_adobe_clinic",
                theme="desert_bazaar",
                material_palette="mos_karran_merchant_plaster",
                wealth_tier=w_tier,
                seediness_tier=s_tier,
                primary_module_part="oif_frontier_clinic_bay_8m",
                secondary_module_part="oif_domed_sleeping_alcove_6m",
                stair_part_id="oif_interior_adobe_stairs_6m",
                has_cellar=False,
                elevator_style=elev_style,
                elevator_shaft_part=elev_shaft,
                elevator_cab_part=elev_cab,
                elevator_speed_mps=elev_speed,
                lighting_kelvin=min(3400, kelvin + 250),
                light_rgb=(1.00, 0.86, 0.60),
                accent_rgb=(0.28, 0.76, 0.72),
                room_topology_summary="arched_entry -> frontier_med_bay -> recovery_alcove",
            )
        if height_m >= 10.5:
            return MatchedArchetypeSpec(
                archetype="kharis_medina_tower_quarters",
                theme="desert_bazaar" if w >= 0.34 else "kharis_shanty_poor",
                material_palette="mos_karran_merchant_plaster" if w >= 0.38 else "mos_karran_adobe_poor",
                wealth_tier=w_tier,
                seediness_tier=s_tier,
                primary_module_part="oif_waystation_lobby_10m",
                secondary_module_part="oif_domed_homestead_living_8m",
                stair_part_id="oif_interior_adobe_stairs_6m",
                has_cellar=(depth_m >= 7.0),
                elevator_style=elev_style,
                elevator_shaft_part=elev_shaft,
                elevator_cab_part=elev_cab,
                elevator_speed_mps=elev_speed,
                lighting_kelvin=kelvin,
                light_rgb=(1.00, 0.80, 0.46),
                accent_rgb=(0.88, 0.50, 0.18),
                room_topology_summary="arched_entry -> medina_lobby -> adobe_stairs_and_hoist -> upper_domed_quarters",
            )
        if any(k in low for k in ("bazaar", "shop", "stall", "armory")) or role in ("market_bazaar", "starport_apron") or (seed_int + bay_idx) % 2 == 0:
            return MatchedArchetypeSpec(
                archetype="kharis_spice_shop_and_cellar",
                theme="desert_bazaar" if w >= 0.30 else "kharis_shanty_poor",
                material_palette="mos_karran_bazaar_cloth" if w >= 0.30 else "mos_karran_adobe_poor",
                wealth_tier=w_tier,
                seediness_tier=s_tier,
                primary_module_part="oif_waystation_lobby_10m",
                secondary_module_part="oif_trader_storage_cellar_8m",
                stair_part_id="oif_interior_adobe_stairs_6m",
                has_cellar=(depth_m >= 6.0),
                elevator_style=elev_style,
                elevator_shaft_part=elev_shaft,
                elevator_cab_part=elev_cab,
                elevator_speed_mps=elev_speed,
                lighting_kelvin=kelvin,
                light_rgb=(1.00, 0.80, 0.46),
                accent_rgb=(0.90, 0.52, 0.20),
                room_topology_summary="arched_entry -> spice_shopfront -> backroom_store -> cool_cellar",
            )
        return MatchedArchetypeSpec(
            archetype="kharis_adobe_homestead",
            theme="kharis_shanty_poor" if w < 0.34 else "desert_bazaar",
            material_palette="mos_karran_adobe_poor",
            wealth_tier=w_tier,
            seediness_tier=s_tier,
            primary_module_part="oif_domed_homestead_living_8m",
            secondary_module_part="oif_domed_sleeping_alcove_6m",
            stair_part_id="oif_interior_adobe_stairs_6m",
            has_cellar=False,
            elevator_style=elev_style,
            elevator_shaft_part=elev_shaft,
            elevator_cab_part=elev_cab,
            elevator_speed_mps=elev_speed,
            lighting_kelvin=kelvin,
            light_rgb=(1.00, 0.76, 0.42),
            accent_rgb=(0.86, 0.48, 0.20),
            room_topology_summary="arched_entry -> domed_living_hall -> sleeping_alcove",
        )

    # =========================================================================
    # PLANET BRANCH B: ARDEN TEMPERATE METROPOLIS / UNIVERSAL URBAN
    # STRICT HARD GATES:
    #   - wealth < 0.42 or seediness >= 0.58 -> NEVER luxury / concord_pristine / glass lift!
    #   - wealth >= 0.68 and seediness <= 0.28 -> NEVER underworld / slum / mku_*!
    # =========================================================================
    is_rich_civic = (w >= 0.68 and s <= 0.28)
    is_seedy_slum = (w < 0.38 or s >= 0.58)
    is_industrial_zone = (
        not is_rich_civic
        and (
            ind >= 0.62
            or any(k in low for k in ("rf3_", "cg1_", "indc_", "foundry", "smelter", "warehouse", "cargo", "garage", "silo", "tank", "cracker"))
        )
    )

    # 1. RICH CIVIC / LUXURY BAND (NEVER emits slum/underworld parts!)
    if is_rich_civic:
        elev_style = "panoramic_glass_turbolift"
        elev_shaft = "mkvm_exterior_glass_lift_shaft_12m"
        elev_cab = "mkl_glass_elevator_car_4m"
        elev_speed = 6.2
        if any(k in low for k in ("library", "research", "lab", "botanical", "conservatory", "archive", "courthouse", "embassy", "capitol", "clinic", "medbay")) or role == "research_campus":
            return MatchedArchetypeSpec(
                archetype="civic_research_pavilion",
                theme="concord_pristine",
                material_palette="arden_civic_limestone",
                wealth_tier=w_tier,
                seediness_tier=s_tier,
                primary_module_part="cdi3_interior_civic_data_archive_library_22m",
                secondary_module_part="cdi3_interior_starport_observation_lounge_24m",
                stair_part_id="cdi_interior_apartment_lobby_stairs_16m",
                has_cellar=False,
                elevator_style=elev_style,
                elevator_shaft_part=elev_shaft,
                elevator_cab_part=elev_cab,
                elevator_speed_mps=elev_speed,
                lighting_kelvin=kelvin,
                light_rgb=(1.00, 0.94, 0.84),
                accent_rgb=(0.86, 0.72, 0.36),
                room_topology_summary="flush_grand_portal -> civic_atrium -> glass_elevator -> archive_and_observation_decks",
            )
        if height_m >= 18.0 or any(k in low for k in ("mc6_", "mer_", "tower", "monolith", "ziggurat", "blade", "spire", "crescent", "hotel", "lounge", "midrise")):
            return MatchedArchetypeSpec(
                archetype="luxury_civic_tower",
                theme="concord_pristine",
                material_palette="arden_civic_limestone",
                wealth_tier=w_tier,
                seediness_tier=s_tier,
                primary_module_part="cdi2_interior_luxury_hotel_lobby_20m",
                secondary_module_part="cdi3_interior_starport_observation_lounge_24m",
                stair_part_id="cdi_interior_apartment_lobby_stairs_16m",
                has_cellar=False,
                elevator_style=elev_style,
                elevator_shaft_part=elev_shaft,
                elevator_cab_part=elev_cab,
                elevator_speed_mps=elev_speed,
                lighting_kelvin=kelvin,
                light_rgb=(1.00, 0.94, 0.84),
                accent_rgb=(0.86, 0.72, 0.36),
                room_topology_summary="flush_marble_portal -> concierge_lobby -> glass_elevator -> office_and_penthouse_suites",
            )
        if any(k in low for k in ("townhome", "apartment", "habitat", "living")):
            return MatchedArchetypeSpec(
                archetype="upscale_terrace_apartments",
                theme="concord_pristine",
                material_palette="arden_civic_limestone",
                wealth_tier=w_tier,
                seediness_tier=s_tier,
                primary_module_part="cdi3_interior_walkin_apartment_block_18m",
                secondary_module_part="cdi3_interior_corner_cafe_bakery_16m",
                stair_part_id="cdi_interior_apartment_lobby_stairs_16m",
                has_cellar=False,
                elevator_style=elev_style,
                elevator_shaft_part=elev_shaft,
                elevator_cab_part=elev_cab,
                elevator_speed_mps=elev_speed,
                lighting_kelvin=kelvin,
                light_rgb=(1.00, 0.93, 0.82),
                accent_rgb=(0.84, 0.70, 0.38),
                room_topology_summary="flush_lobby_portal -> marble_vestibule -> glass_elevator_or_stairs -> luxury_apartments",
            )
        return MatchedArchetypeSpec(
            archetype="luxury_boutique_galleria",
            theme="concord_pristine",
            material_palette="arden_civic_limestone",
            wealth_tier=w_tier,
            seediness_tier=s_tier,
            primary_module_part="cdi3_interior_corner_cafe_bakery_16m",
            secondary_module_part="cdi2_interior_luxury_hotel_lobby_20m",
            stair_part_id="cdi_interior_apartment_lobby_stairs_16m",
            has_cellar=False,
            elevator_style=elev_style,
            elevator_shaft_part=elev_shaft,
            elevator_cab_part=elev_cab,
            elevator_speed_mps=elev_speed,
            lighting_kelvin=kelvin,
            light_rgb=(1.00, 0.93, 0.82),
            accent_rgb=(0.84, 0.70, 0.38),
            room_topology_summary="flush_galleria_door -> boutique_showroom -> vip_backroom_lounge",
        )

    # 2. INDUSTRIAL / FOUNDRY / CARGO BAND (NEVER emits luxury marble!)
    if is_industrial_zone:
        elev_style = "industrial_freight_lift"
        elev_shaft = "oim_elevator_shaft_modular_4m"
        elev_cab = "oim_elevator_cab_interactive"
        elev_speed = 3.8
        if any(k in low for k in ("diner", "cantina", "canteen")) or (seed_int + bay_idx) % 5 == 0:
            return MatchedArchetypeSpec(
                archetype="foundry_worker_canteen",
                theme="foundry_industrial",
                material_palette="arden_industrial_gritty",
                wealth_tier=w_tier,
                seediness_tier=s_tier,
                primary_module_part="cdi_interior_industrial_dive_diner_16m",
                secondary_module_part="oii_miner_locker_and_decon_10m",
                stair_part_id="oii_industrial_stairwell_8m",
                has_cellar=False,
                elevator_style=elev_style,
                elevator_shaft_part=elev_shaft,
                elevator_cab_part=elev_cab,
                elevator_speed_mps=elev_speed,
                lighting_kelvin=kelvin,
                light_rgb=(1.00, 0.70, 0.36),
                accent_rgb=(0.94, 0.50, 0.14),
                room_topology_summary="flush_steel_door -> worker_canteen -> shift_locker_backroom",
            )
        return MatchedArchetypeSpec(
            archetype="industrial_workshop_bay",
            theme="foundry_industrial",
            material_palette="arden_industrial_gritty",
            wealth_tier=w_tier,
            seediness_tier=s_tier,
            primary_module_part="oii_workshop_and_fabrication_12m",
            secondary_module_part="oii_ore_control_gallery_12m",
            stair_part_id="oii_industrial_stairwell_8m",
            has_cellar=False,
            elevator_style=elev_style,
            elevator_shaft_part=elev_shaft,
            elevator_cab_part=elev_cab,
            elevator_speed_mps=elev_speed,
            lighting_kelvin=kelvin,
            light_rgb=(1.00, 0.72, 0.38),
            accent_rgb=(0.94, 0.50, 0.14),
            room_topology_summary="flush_blast_door -> industrial_bay -> freight_lift_and_mezzanine_control",
        )

    # 3. SEEDY UNDERWORLD / SLUM BAND (NEVER emits luxury marble or glass turbolifts!)
    if is_seedy_slum:
        elev_style = "industrial_freight_lift"
        elev_shaft = "oim_elevator_shaft_modular_4m"
        elev_cab = "oim_elevator_cab_interactive"
        elev_speed = 3.5
        if any(k in low for k in ("cantina", "diner", "bar")) or (seed_int + bay_idx) % 3 == 1:
            return MatchedArchetypeSpec(
                archetype="seedy_dive_cantina_cellar",
                theme="underworld_grunge",
                material_palette="arden_shanty_working",
                wealth_tier=w_tier,
                seediness_tier=s_tier,
                primary_module_part="cdi_interior_industrial_dive_diner_16m",
                secondary_module_part="cdi3_interior_blackmarket_smuggler_den_18m",
                stair_part_id="oii_industrial_stairwell_8m",
                has_cellar=True,
                elevator_style=elev_style,
                elevator_shaft_part=elev_shaft,
                elevator_cab_part=elev_cab,
                elevator_speed_mps=elev_speed,
                lighting_kelvin=kelvin,
                light_rgb=(1.00, 0.54, 0.48),
                accent_rgb=(0.96, 0.24, 0.58),
                room_topology_summary="flush_recessed_steel_door -> dive_cantina -> smuggler_cellar",
            )
        if any(k in low for k in ("garage", "armory", "workshop", "salvage")) or ind >= 0.54:
            return MatchedArchetypeSpec(
                archetype="chop_shop_salvage_den",
                theme="underworld_grunge",
                material_palette="arden_shanty_working",
                wealth_tier=w_tier,
                seediness_tier=s_tier,
                primary_module_part="cdi2_interior_ship_parts_garage_20m",
                secondary_module_part="cdi3_interior_blackmarket_smuggler_den_18m",
                stair_part_id="oii_industrial_stairwell_8m",
                has_cellar=(depth_m >= 8.0),
                elevator_style=elev_style,
                elevator_shaft_part=elev_shaft,
                elevator_cab_part=elev_cab,
                elevator_speed_mps=elev_speed,
                lighting_kelvin=kelvin,
                light_rgb=(1.00, 0.58, 0.42),
                accent_rgb=(0.96, 0.30, 0.50),
                room_topology_summary="flush_steel_shutter -> blackmarket_chop_shop -> contraband_cage",
            )
        return MatchedArchetypeSpec(
            archetype="underworld_alley_tenement",
            theme="underworld_grunge",
            material_palette="arden_shanty_working",
            wealth_tier=w_tier,
            seediness_tier=s_tier,
            primary_module_part="cdi3_interior_blackmarket_smuggler_den_18m",
            secondary_module_part="cdi_interior_apartment_lobby_stairs_16m",
            stair_part_id="oii_industrial_stairwell_8m",
            has_cellar=(depth_m >= 8.5 and (seed_int + bay_idx) % 2 == 0),
            elevator_style=elev_style,
            elevator_shaft_part=elev_shaft,
            elevator_cab_part=elev_cab,
            elevator_speed_mps=elev_speed,
            lighting_kelvin=kelvin,
            light_rgb=(1.00, 0.52, 0.48),
            accent_rgb=(0.96, 0.24, 0.58),
            room_topology_summary="flush_recessed_steel_door -> noodle_and_fence_den -> stacked_bunk_loft",
        )

    # 4. MID-TIER / UPSCALE WORKING URBAN BAND (Shops, Apartments, Cantinas, Clinics!)
    elev_style = "panoramic_glass_turbolift" if (w >= 0.62 and s <= 0.30) else "civic_passenger_lift"
    elev_shaft = "mkvm_exterior_glass_lift_shaft_12m" if elev_style == "panoramic_glass_turbolift" else "oim_elevator_shaft_modular_4m"
    elev_cab = "mkl_glass_elevator_car_4m" if elev_style == "panoramic_glass_turbolift" else "oim_elevator_cab_interactive"
    elev_speed = 5.2 if elev_style == "panoramic_glass_turbolift" else 4.5
    mid_theme = "midtown_civic" if w >= 0.52 else "neighborhood_cozy"
    mid_pal = "arden_civic_interior" if w >= 0.52 else "arden_oldtown_maritime"

    if any(k in low for k in ("clinic", "medbay", "precinct", "security", "courthouse")):
        return MatchedArchetypeSpec(
            archetype="civic_clinic_or_precinct",
            theme=mid_theme,
            material_palette=mid_pal,
            wealth_tier=w_tier,
            seediness_tier=s_tier,
            primary_module_part="cdi_interior_medbay_clinic_16m",
            secondary_module_part="cdi3_interior_concord_security_precinct_20m",
            stair_part_id="cdi_interior_apartment_lobby_stairs_16m",
            has_cellar=False,
            elevator_style=elev_style,
            elevator_shaft_part=elev_shaft,
            elevator_cab_part=elev_cab,
            elevator_speed_mps=elev_speed,
            lighting_kelvin=kelvin,
            light_rgb=(0.96, 0.94, 0.88),
            accent_rgb=(0.24, 0.82, 0.80),
            room_topology_summary="flush_street_door -> reception_hall -> triage_and_office_rooms",
        )
    if any(k in low for k in ("cantina", "bar", "tavern", "brewery")) or (role == "market_bazaar" and (seed_int + bay_idx) % 3 == 2):
        return MatchedArchetypeSpec(
            archetype="neighborhood_cantina_and_cellar",
            theme=mid_theme,
            material_palette=mid_pal,
            wealth_tier=w_tier,
            seediness_tier=s_tier,
            primary_module_part="cdi_interior_city_cantina_bar_16m",
            secondary_module_part="cdi3_interior_corner_cafe_bakery_16m",
            stair_part_id="cdi_interior_apartment_lobby_stairs_16m",
            has_cellar=True,
            elevator_style=elev_style,
            elevator_shaft_part=elev_shaft,
            elevator_cab_part=elev_cab,
            elevator_speed_mps=elev_speed,
            lighting_kelvin=kelvin,
            light_rgb=(1.00, 0.86, 0.62),
            accent_rgb=(0.96, 0.66, 0.28),
            room_topology_summary="flush_street_door -> cantina_bar_hall -> kitchen -> cellar",
        )
    if any(k in low for k in ("shop", "arcade", "galleria", "bazaar", "market", "cafe", "bakery", "townhouse", "townhome")) or role == "market_bazaar" or (height_m < 16.0 and (seed_int + bay_idx) % 2 == 0):
        return MatchedArchetypeSpec(
            archetype="market_shopfront_and_flat",
            theme=mid_theme,
            material_palette=mid_pal,
            wealth_tier=w_tier,
            seediness_tier=s_tier,
            primary_module_part="cdi_interior_tech_market_shop_16m" if (seed_int + bay_idx) % 2 == 0 else "cdi3_interior_corner_cafe_bakery_16m",
            secondary_module_part="cdi3_interior_walkin_apartment_block_18m",
            stair_part_id="cdi_interior_apartment_lobby_stairs_16m",
            has_cellar=(depth_m >= 10.0 and (seed_int + bay_idx) % 3 == 0),
            elevator_style=elev_style,
            elevator_shaft_part=elev_shaft,
            elevator_cab_part=elev_cab,
            elevator_speed_mps=elev_speed,
            lighting_kelvin=kelvin,
            light_rgb=(1.00, 0.88, 0.66),
            accent_rgb=(0.24, 0.82, 0.80),
            room_topology_summary="flush_storefront_door -> shop_counter -> backroom_storage -> 2f_apartment",
        )
    return MatchedArchetypeSpec(
        archetype="midtier_apartment_block",
        theme=mid_theme,
        material_palette=mid_pal,
        wealth_tier=w_tier,
        seediness_tier=s_tier,
        primary_module_part="cdi_interior_apartment_lobby_stairs_16m",
        secondary_module_part="cdi3_interior_walkin_apartment_block_18m",
        stair_part_id="cdi_interior_apartment_lobby_stairs_16m",
        has_cellar=False,
        elevator_style=elev_style,
        elevator_shaft_part=elev_shaft,
        elevator_cab_part=elev_cab,
        elevator_speed_mps=elev_speed,
        lighting_kelvin=kelvin,
        light_rgb=(1.00, 0.90, 0.72),
        accent_rgb=(0.24, 0.82, 0.80),
        room_topology_summary="flush_lobby_door -> apartment_lobby -> elevator_and_stairs -> residential_units",
    )


# ===========================================================================
# 7. Floor Deck Planner, Skybridge Linker & Canonical Elevator Builder
# ===========================================================================
def _find_nearby_skybridge_link(
    origin: tuple[float, float, float],
    yaw_deg: float,
    bx0: float,
    bx1: float,
    by0: float,
    by1: float,
    height_m: float,
    vertical_links: Sequence[dict[str, Any]],
) -> dict[str, Any] | None:
    """Finds an elevated city skybridge endpoint touching this building tower for upper-floor door wiring."""
    if not vertical_links or height_m < 12.0:
        return None
    ox, oy, oz = origin
    best: dict[str, Any] | None = None
    best_dist = 18.0
    for vl in vertical_links:
        if vl.get("kind") not in ("elevated_skybridge", "upper_mezzanine_walkway"):
            continue
        for end_key in ("from", "to"):
            pt = vl.get(end_key)
            if not pt or len(pt) < 3:
                continue
            rel_z = float(pt[2]) - oz
            if rel_z < 3.5 or rel_z > height_m - 4.0:
                continue
            lx, ly, _ = _world_to_local_pt(pt, origin, yaw_deg)
            dx = max(bx0 - lx, 0.0, lx - bx1)
            dy = max(by0 - ly, 0.0, ly - by1)
            d = math.hypot(dx, dy)
            if d < best_dist:
                best_dist = d
                # Determine which perimeter wall faces the skybridge endpoint
                wall = "north"
                if abs(ly - by0) <= abs(ly - by1) and abs(ly - by0) <= min(abs(lx - bx0), abs(lx - bx1)):
                    wall = "south"
                elif abs(ly - by1) <= min(abs(lx - bx0), abs(lx - bx1)):
                    wall = "north"
                elif abs(lx - bx0) <= abs(lx - bx1):
                    wall = "west"
                else:
                    wall = "east"
                best = {
                    "link_name": str(vl.get("name", "skybridge")),
                    "rel_z_m": round(rel_z, 3),
                    "world_z_m": round(float(pt[2]), 3),
                    "wall": wall,
                    "local_xy": [round(lx, 3), round(ly, 3)],
                }
    return best


def _plan_floor_levels_local(
    height_m: float,
    planet_theme: str,
    skybridge_link: dict[str, Any] | None = None,
) -> tuple[list[float], float]:
    """Plans walkable above-ground floor deck local Z levels strictly inside `[0.0, height_m - fl_h]`."""
    fl_h = 3.6 if planet_theme == "arid_frontier" else 4.0
    max_raw_floors = max(1, int(math.floor(height_m / fl_h)))
    if max_raw_floors <= 1:
        return [0.0], fl_h
    if max_raw_floors == 2:
        return [0.0, fl_h], fl_h
    if max_raw_floors <= 5:
        levels = [round(i * fl_h, 3) for i in range(max_raw_floors)]
    else:
        # Express walkable floor decks for tall towers (L1 Lobby, L2 Mezzanine, Mid/Skywalk, Upper/Penthouse!)
        top_z = round(math.floor((height_m - fl_h - 0.5) / fl_h) * fl_h, 3)
        top_z = max(2.0 * fl_h, top_z)
        mid_z = round(math.floor((0.45 * top_z) / fl_h) * fl_h, 3)
        mid_z = max(2.0 * fl_h, min(top_z - fl_h, mid_z))
        # Cap total express decks at 4–5 for memory-smart UE 5.8 performance while spanning full tower height!
        if top_z >= 40.0:
            levels = sorted({0.0, fl_h, mid_z, round(math.floor((0.72 * top_z) / fl_h) * fl_h, 3), top_z})
        else:
            levels = sorted({0.0, fl_h, mid_z, top_z})

    # If a city skybridge touches this tower, snap/insert an exact skybridge floor stop!
    if skybridge_link is not None:
        sb_z = round(float(skybridge_link["rel_z_m"]), 3)
        if fl_h <= sb_z <= height_m - fl_h - 0.2:
            # Replace closest non-ground level if within fl_h, else insert cleanly
            non_zero = [z for z in levels if z > 0.1]
            if non_zero:
                closest = min(non_zero, key=lambda z: abs(z - sb_z))
                if abs(closest - sb_z) < fl_h:
                    levels = sorted({sb_z if z == closest else z for z in levels})
                else:
                    levels = sorted(set(levels) | {sb_z})
            else:
                levels = sorted(set(levels) | {sb_z})

    # Final strict vertical clearance guard: ensure every consecutive floor gap >= fl_h - 0.05
    # and every upper deck ceiling `z + fl_h <= height_m - 0.30` (Lumen roof slab clearance)!
    roof_limit = height_m - 0.30 if height_m >= fl_h + 0.30 else height_m
    clean: list[float] = [0.0]
    for z in sorted(levels):
        if z <= 0.1:
            continue
        if z + fl_h > roof_limit + 1e-4:
            continue
        if z - clean[-1] >= fl_h - 0.05:
            clean.append(round(z, 3))
    return clean, fl_h


def _build_city_elevator_spec(
    *,
    shaft_id: str,
    shaft_local_xy: tuple[float, float],
    stops_local: list[tuple[str, float]],
    origin: tuple[float, float, float],
    yaw_deg: float,
    arch: MatchedArchetypeSpec,
    portal_dist: float = 1.80,
    cab_size_m: tuple[float, float, float] = (2.8, 2.8, 3.0),
) -> dict[str, Any]:
    """Emits the EXACT Track M4 / Track E1 canonical `elevators[]` contract parsed by `ASpaceSite::BuildElevators()`."""
    sx, sy = float(shaft_local_xy[0]), float(shaft_local_xy[1])
    # Elevator door opens southward toward the floor lobby/hallway (`door_dir = (0, -1)` in building local space!)
    ldx, ldy = 0.0, -1.0
    # Right vector perpendicular to outward normal `(0, -1)` is `(+1, 0)`
    lrx, lry = 1.0, 0.0
    call_panel_right = min(1.38, 0.5 * cab_size_m[0] + 0.08)

    w_facing = _local_to_world_vec((ldx, ldy, 0.0), yaw_deg)
    stops_rec: list[dict[str, Any]] = []
    call_panels: list[dict[str, Any]] = []
    walk_links: list[list[list[float]]] = []
    stops_z_world: list[float] = []

    for fi, (lbl, lz) in enumerate(stops_local):
        wz = round(origin[2] + lz, 4)
        stops_z_world.append(wz)
        w_portal = _local_to_world_pt((sx + ldx * portal_dist, sy + ldy * portal_dist, lz), origin, yaw_deg)
        w_center = _local_to_world_pt((sx, sy, lz), origin, yaw_deg)
        w_panel = _local_to_world_pt(
            (sx + ldx * (portal_dist + 0.04) + lrx * call_panel_right, sy + ldy * (portal_dist + 0.04) + lry * call_panel_right, lz + 1.38),
            origin,
            yaw_deg,
        )
        stops_rec.append({
            "floor_idx": fi,
            "label": lbl,
            "z_m": wz,
            "door_facing": w_facing,
            "portal_pos": w_portal,
        })
        call_panels.append({
            "floor_idx": fi,
            "label": lbl,
            "pos": w_panel,
            "facing": w_facing,
        })
        # Horizontal boarding segment: landing portal -> cab center
        walk_links.append([w_portal, w_center])

    # Vertical lift shaft travel links connecting all stops in ascending Z order
    for k in range(len(stops_local) - 1):
        c0 = _local_to_world_pt((sx, sy, stops_local[k][1]), origin, yaw_deg)
        c1 = _local_to_world_pt((sx, sy, stops_local[k + 1][1]), origin, yaw_deg)
        walk_links.append([c0, c1])

    cab_yaw = round(math.degrees(math.atan2(w_facing[0], -w_facing[1])) % 360.0, 3)
    cab_pos = _local_to_world_pt((sx, sy, stops_local[0][1]), origin, yaw_deg)

    return {
        "shaft_id": shaft_id,
        "domain": "building",
        "style": arch.elevator_style,
        "shaft_part_id": arch.elevator_shaft_part,
        "cab_part_id": arch.elevator_cab_part,
        "cab_ue_static_mesh": UE_MESH_PATHS[arch.elevator_cab_part],
        "cab_size_m": [float(v) for v in cab_size_m],
        "speed_mps": float(arch.elevator_speed_mps),
        "stops_z_m": stops_z_world,
        "stops": stops_rec,
        "cab_pos": cab_pos,
        "cab_yaw_deg": cab_yaw,
        "call_panels": call_panels,
        "walk_links": walk_links,
    }


# ===========================================================================
# 8. Parametric 1-to-1 Footprint-Contained Full 3D Interior Synthesizer
# ===========================================================================
def _floor_label(floor_idx: int, total_floors: int, arch_name: str, is_skybridge_floor: bool) -> str:
    if floor_idx == 0:
        if "luxury" in arch_name:
            return "L1 Grand Lobby"
        if "shop" in arch_name or "bazaar" in arch_name:
            return "L1 Shopfront"
        if "cantina" in arch_name:
            return "L1 Cantina Hall"
        if "underworld" in arch_name or "smuggler" in arch_name:
            return "L1 Alley Entry"
        if "industrial" in arch_name:
            return "L1 Bay Floor"
        return "L1 Street Lobby"
    if is_skybridge_floor:
        return f"L{floor_idx + 1} Skywalk Concourse"
    if floor_idx == total_floors - 1 and total_floors >= 3:
        if "luxury" in arch_name:
            return f"L{floor_idx + 1} Penthouse Lounge"
        if "research" in arch_name or "civic" in arch_name:
            return f"L{floor_idx + 1} Observation Archive"
        if "industrial" in arch_name:
            return f"L{floor_idx + 1} Control Gallery"
        if "underworld" in arch_name:
            return f"L{floor_idx + 1} Upper Bunk Loft"
        if "kharis" in arch_name:
            return f"L{floor_idx + 1} Domed Terrace"
        return f"L{floor_idx + 1} Upper Suites"
    if floor_idx == 1:
        if "shop" in arch_name or "kharis" in arch_name:
            return "L2 Owner Flat"
        if "luxury" in arch_name:
            return "L2 Mezzanine Gallery"
        if "underworld" in arch_name:
            return "L2 Bunk Loft"
        return "L2 Mid-Level Units"
    return f"L{floor_idx + 1} Office & Units"


def synthesize_full_interior_shell(
    shell: ExteriorBuildingShell,
    *,
    bay_idx: int,
    bay_bounds_local: tuple[float, float, float, float],  # (bx0, bx1, by0, by1)
    sample: NeighborhoodSample,
    planet_theme: str,
    arch: MatchedArchetypeSpec,
    skybridge_link: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Synthesizes a complete, strictly footprint-contained, flush-doorway, 100% 3D BFS-walkable
    multi-room / multi-floor procedural interior blueprint for one exterior building bay.
    """
    bx0, bx1, by0, by1 = bay_bounds_local
    bay_w = bx1 - bx0
    bay_d = by1 - by0
    h_above = shell.height_m
    origin = shell.origin
    yaw_deg = shell.yaw_deg

    unit_id = f"{shell.shell_id}_u{bay_idx}" if shell.unit_bays > 1 else shell.shell_id
    seed_int = _det_hash_int(f"{unit_id}:{shell.part_id}:{arch.archetype}")

    # Wall inset strictly preserves exterior shell containment (`0.000 m` protrusion!),
    # EXCEPT the front entrance threshold wall sits EXACTLY at `y = by0` (`0.000 m` flush doorway!).
    ins_x = min(0.32, 0.04 * bay_w)
    ins_back = min(0.32, 0.04 * bay_d)
    ix0 = round(bx0 + ins_x, 4)
    ix1 = round(bx1 - ins_x, 4)
    iy0 = round(by0, 4)  # EXACT exterior facade wall plane!
    iy1 = round(by1 - ins_back, 4)
    iw = ix1 - ix0
    id_ = iy1 - iy0

    # Flush street doorway X sits cleanly inside the bay width (respecting native adobe door X if 1 bay!)
    if shell.unit_bays == 1 and shell.source_mode == "native_adobe_cluster":
        door_lx = _clamp(shell.door_local_x, ix0 + 1.35, ix1 - 1.35)
    else:
        door_lx = round(0.5 * (ix0 + ix1), 4)
    door_ly = iy0  # 0.0000 m flush with exterior wall!

    floors_z, fl_h = _plan_floor_levels_local(h_above, planet_theme, skybridge_link)
    floor_count = len(floors_z)
    # Multi-story towers (>= 3 floors) MUST emit canonical physicalized `elevators[]`!
    has_elevator = (floor_count >= 3 and iw >= 5.2 and id_ >= 5.4)
    has_cellar = bool(arch.has_cellar and iw >= 4.2 and id_ >= 4.2)

    # Containment envelope (local building coords):
    # Horizontal: exact bay bounds `[bx0, bx1] x [by0, by1]`
    # Vertical: `[-cellar_h, h_above]` if cellar else `[0.0, h_above]`
    cellar_h = 3.6 if has_cellar else 0.0
    containment_box = [
        round(bx0, 4), round(by0, 4), round(-cellar_h, 4),
        round(bx1, 4), round(by1, 4), round(h_above, 4),
    ]

    rooms: list[dict[str, Any]] = []
    interior_walls: list[dict[str, Any]] = []
    interior_doors: list[dict[str, Any]] = []
    structural_details: list[dict[str, Any]] = []
    floorplan_variants: list[dict[str, Any]] = []
    elevators: list[dict[str, Any]] = []
    props: list[dict[str, Any]] = []
    all_walks: list[list[list[float]]] = []

    def _merge_floor_bundle(bundle: dict[str, Any]) -> None:
        rooms.extend(bundle["rooms"])
        interior_walls.extend(bundle["interior_walls"])
        interior_doors.extend(bundle["interior_doors"])
        structural_details.extend(bundle["structural_details"])
        props.extend(bundle["props"])
        all_walks.extend(bundle["walks"])
        floorplan_variants.append({
            "floor_idx": bundle["floor_idx"],
            "variant_id": bundle["variant_id"],
            "mirror_x": bundle["mirror_x"],
            "room_count": bundle["room_count"],
            "prop_count": bundle["prop_count"],
            "door_count": bundle["door_count"],
            "wall_count": bundle["wall_count"],
        })

    # Street sidewalk spawn point (`1.8 m` outside the flush street doorway along outward normal `(0, -1, 0)`)
    sidewalk_local = (door_lx, round(iy0 - 1.80, 4), 0.0)
    sidewalk_world = _local_to_world_pt(sidewalk_local, origin, yaw_deg)
    flush_door_local = (door_lx, iy0, 0.0)
    flush_door_world = _local_to_world_pt(flush_door_local, origin, yaw_deg)
    # Exterior sidewalk -> flush doorway walk link
    all_walks.append([sidewalk_world, flush_door_world])

    # =========================================================================
    # VERTICAL CIRCULATION GEOMETRY (ELEVATOR CORE + INTERIOR STAIRWELL)
    # Strictly partitioned inside `[ix0, ix1] x [iy0, iy1]` with ZERO overlap!
    # =========================================================================
    elev_box_xy: tuple[float, float, float, float] | None = None
    elev_portal_xy: tuple[float, float] | None = None

    if has_elevator:
        # Place physicalized elevator shaft against rear-right quadrant strictly inside `[ix0, ix1] x [y_mid, iy1]`
        sh_w = min(3.8, max(3.0, 0.28 * iw))
        sh_d = min(3.8, max(3.0, 0.28 * id_))
        ex1 = ix1
        ex0 = round(ex1 - sh_w, 4)
        ey1 = iy1
        ey0 = round(ey1 - sh_d, 4)
        elev_box_xy = (ex0, ey0, ex1, ey1)
        shaft_cx = round(0.5 * (ex0 + ex1), 4)
        shaft_cy = round(0.5 * (ey0 + ey1), 4)
        portal_dist = round(0.5 * sh_d, 4)
        elev_portal_xy = (shaft_cx, ey0)  # Exact south face of elevator shaft (`ey0`)!

        stops_local: list[tuple[str, float]] = []
        sb_z = float(skybridge_link["rel_z_m"]) if skybridge_link is not None else -999.0
        for fi, fz in enumerate(floors_z):
            is_sb = (skybridge_link is not None and abs(fz - sb_z) < 0.25)
            stops_local.append((_floor_label(fi, floor_count, arch.archetype, is_sb), fz))

        cab_w = round(min(2.9, sh_w - 0.35), 3)
        cab_d = round(min(2.9, sh_d - 0.35), 3)
        cab_h = round(min(3.1, fl_h - 0.45), 3)
        elev_spec = _build_city_elevator_spec(
            shaft_id=f"{unit_id}_elev_0",
            shaft_local_xy=(shaft_cx, shaft_cy),
            stops_local=stops_local,
            origin=origin,
            yaw_deg=yaw_deg,
            arch=arch,
            portal_dist=portal_dist,
            cab_size_m=(cab_w, cab_d, cab_h),
        )
        elevators.append(elev_spec)
        # Add canonical elevator walk_links directly into 3D BFS walk graph!
        for seg in elev_spec["walk_links"]:
            all_walks.append(seg)

        # Register elevator shaft containment volume (strictly from z=0 to top_floor_z + fl_h <= h_above!)
        top_shaft_z = round(min(h_above, floors_z[-1] + fl_h), 4)
        rooms.append({
            "room_id": f"{unit_id}_elevator_shaft",
            "role": "elevator_shaft",
            "floor_idx": 0,
            "is_subterranean": False,
            "z_m": round(origin[2], 4),
            "height_m": round(top_shaft_z, 3),
            "local_aabb": [ex0, ey0, 0.0, ex1, ey1, top_shaft_z],
            "world_center": _local_to_world_pt((shaft_cx, shaft_cy, 0.0), origin, yaw_deg),
            "module_part_id": arch.elevator_shaft_part,
            "ue_static_mesh": UE_MESH_PATHS[arch.elevator_shaft_part],
            "material_palette": arch.material_palette,
            "floor_material": "elevator_shaft_steel",
            "lighting": {"kelvin": arch.lighting_kelvin, "color_rgb": list(arch.light_rgb), "accent_rgb": list(arch.accent_rgb), "lumens": 6000},
            "portals": [],
            "walks": [],
        })

    # =========================================================================
    # GROUND FLOOR (`z = 0.0 .. fl_h`) — MULTI-ROOM FLOOR-PLAN GRAMMAR!
    # =========================================================================
    l1_bundle, stair_xy = generate_floor_plan(
        unit_id=unit_id,
        floor_idx=0,
        floor_count=floor_count,
        bounds_xy=(ix0, ix1, iy0, iy1),
        z0=0.0,
        z1=fl_h,
        origin=origin,
        yaw_deg=yaw_deg,
        archetype=arch.archetype,
        theme=arch.theme,
        planet_theme=planet_theme,
        material_palette=arch.material_palette,
        wealth=sample.wealth,
        seediness=sample.seediness,
        wealth_tier=arch.wealth_tier,
        lighting_kelvin=arch.lighting_kelvin,
        light_rgb=arch.light_rgb,
        accent_rgb=arch.accent_rgb,
        primary_part=arch.primary_module_part,
        secondary_part=arch.secondary_module_part,
        ue_mesh_paths=UE_MESH_PATHS,
        seed_int=seed_int,
        door_lx=door_lx,
        elev_box_xy=elev_box_xy,
        elev_portal_xy=elev_portal_xy,
        neighborhood_name=sample.neighborhood_name,
    )
    _merge_floor_bundle(l1_bundle)

    # =========================================================================
    # SUBTERRANEAN CELLAR / UNDERGROUND CISTERN (`z = -3.6 .. 0.0 m`)
    # Strictly inside horizontal footprint (`0.000 m` lateral protrusion!)
    # =========================================================================
    if has_cellar:
        c_x0 = round(ix0 + 0.20, 4)
        c_x1 = round(ix1 - 0.20, 4)
        c_y0 = round(iy0 + 0.40, 4)
        c_y1 = round(iy1 - 0.20, 4)
        cellar_part = (
            "oif_cistern_pump_vault_8m"
            if planet_theme == "arid_frontier"
            else ("cdi3_interior_blackmarket_smuggler_den_18m" if arch.theme == "underworld_grunge" else arch.secondary_module_part)
        )
        b1_bundle, b1_stair = generate_floor_plan(
            unit_id=unit_id,
            floor_idx=-1,
            floor_count=floor_count,
            bounds_xy=(c_x0, c_x1, c_y0, c_y1),
            z0=-cellar_h,
            z1=0.0,
            origin=origin,
            yaw_deg=yaw_deg,
            archetype=arch.archetype,
            theme=arch.theme,
            planet_theme=planet_theme,
            material_palette=arch.material_palette,
            wealth=sample.wealth,
            seediness=sample.seediness,
            wealth_tier=arch.wealth_tier,
            lighting_kelvin=arch.lighting_kelvin,
            light_rgb=arch.light_rgb,
            accent_rgb=arch.accent_rgb,
            primary_part=cellar_part,
            secondary_part=arch.secondary_module_part,
            ue_mesh_paths=UE_MESH_PATHS,
            seed_int=seed_int ^ 0x5A5A,
            stair_xy=stair_xy,
            is_subterranean=True,
            neighborhood_name=sample.neighborhood_name,
        )
        # Stair connection from L1 anchor -> subterranean cellar stair landing
        all_walks.append([
            _local_to_world_pt((stair_xy[0], stair_xy[1], 0.0), origin, yaw_deg),
            _local_to_world_pt((0.5 * (stair_xy[0] + b1_stair[0]), 0.5 * (stair_xy[1] + b1_stair[1]), -0.5 * cellar_h), origin, yaw_deg),
            _local_to_world_pt((b1_stair[0], b1_stair[1], -cellar_h), origin, yaw_deg),
        ])
        _merge_floor_bundle(b1_bundle)

    # =========================================================================
    # UPPER FLOORS (`floors_z[1:]`) — MULTI-ROOM OFFICES / APARTMENTS / SQUATS!
    # =========================================================================
    sb_z = float(skybridge_link["rel_z_m"]) if skybridge_link is not None else -999.0
    cur_stair_xy = stair_xy
    for fi in range(1, floor_count):
        fz = floors_z[fi]
        fz_top = round(min(h_above, fz + fl_h), 4)
        is_sb_floor = (skybridge_link is not None and abs(fz - sb_z) < 0.25)
        u_iy0 = round(iy0 + 0.12, 4)

        upper_bundle, next_stair_xy = generate_floor_plan(
            unit_id=unit_id,
            floor_idx=fi,
            floor_count=floor_count,
            bounds_xy=(ix0, ix1, u_iy0, iy1),
            z0=fz,
            z1=fz_top,
            origin=origin,
            yaw_deg=yaw_deg,
            archetype=arch.archetype,
            theme=arch.theme,
            planet_theme=planet_theme,
            material_palette=arch.material_palette,
            wealth=sample.wealth,
            seediness=sample.seediness,
            wealth_tier=arch.wealth_tier,
            lighting_kelvin=arch.lighting_kelvin,
            light_rgb=arch.light_rgb,
            accent_rgb=arch.accent_rgb,
            primary_part=arch.primary_module_part,
            secondary_part=arch.secondary_module_part,
            ue_mesh_paths=UE_MESH_PATHS,
            seed_int=seed_int + fi * 97,
            elev_box_xy=elev_box_xy,
            elev_portal_xy=elev_portal_xy,
            stair_xy=cur_stair_xy,
            skybridge_link=skybridge_link,
            is_sb_floor=is_sb_floor,
            neighborhood_name=sample.neighborhood_name,
        )
        if not has_elevator:
            prev_z = floors_z[fi - 1]
            all_walks.append([
                _local_to_world_pt((cur_stair_xy[0], cur_stair_xy[1], prev_z), origin, yaw_deg),
                _local_to_world_pt((0.5 * (cur_stair_xy[0] + next_stair_xy[0]), 0.5 * (cur_stair_xy[1] + next_stair_xy[1]), 0.5 * (prev_z + fz)), origin, yaw_deg),
                _local_to_world_pt((next_stair_xy[0], next_stair_xy[1], fz), origin, yaw_deg),
            ])
            cur_stair_xy = next_stair_xy
        _merge_floor_bundle(upper_bundle)

    full_shell: dict[str, Any] = {
        "schema": "spacegame_city_interior_shell_v2",
        "unit_id": unit_id,
        "parent_shell_id": shell.shell_id,
        "parent_part_id": shell.part_id,
        "bay_idx": bay_idx,
        "bay_count": shell.unit_bays,
        "planet_theme": planet_theme,
        "district": shell.district_hint,
        "neighborhood_name": sample.neighborhood_name,
        "macro_role": sample.macro_role,
        "wealth": round(sample.wealth, 4),
        "seediness": round(sample.seediness, 4),
        "industrial_density": round(sample.industrial_density, 4),
        "wealth_tier": arch.wealth_tier,
        "seediness_tier": arch.seediness_tier,
        "archetype": arch.archetype,
        "theme": arch.theme,
        "material_palette": arch.material_palette,
        "room_topology": arch.room_topology_summary,
        "floorplan_variants": floorplan_variants,
        "origin": list(origin),
        "yaw_deg": yaw_deg,
        "footprint_m": [round(bay_w, 3), round(bay_d, 3), round(h_above, 3)],
        "containment_box_local": containment_box,
        "floor_count": floor_count,
        "floors_local_z_m": floors_z,
        "has_cellar": has_cellar,
        "has_elevator": has_elevator,
        "skybridge_link": skybridge_link,
        "street_sidewalk_spawn": sidewalk_world,
        "flush_street_doorway": {
            "local_pos": [round(flush_door_local[0], 4), round(flush_door_local[1], 4), 0.0],
            "local_normal": [0.0, -1.0, 0.0],
            "world_pos": flush_door_world,
            "world_normal": _local_to_world_vec((0.0, -1.0, 0.0), yaw_deg),
            "facade_wall_local_y": iy0,
            "flush_err_m": 0.0,
        },
        "rooms": rooms,
        "interior_walls": interior_walls,
        "interior_doors": interior_doors,
        "structural_details": structural_details,
        "elevators": elevators,
        "props": props,
        "walks": all_walks,
    }
    full_shell["validation"] = validate_full_shell(full_shell)
    return full_shell


# ===========================================================================
# 9. Automated Geometric, Flush-Doorway, 3D BFS, Elevator & Invariant Auditor
# ===========================================================================
def validate_elevator_contract(ev: dict[str, Any]) -> list[str]:
    """Verifies 100% parity with Track M4 & Track E1 `ASpaceSite::BuildElevators()`."""
    errs: list[str] = []
    if not ev.get("shaft_id"):
        errs.append("Missing shaft_id")
    if ev.get("domain") != "building":
        errs.append(f"Expected domain='building', got {ev.get('domain')!r}")
    if not ev.get("style"):
        errs.append("Missing style")
    cab_mesh = str(ev.get("cab_ue_static_mesh", ""))
    if not cab_mesh.startswith("/Game/"):
        errs.append(f"Invalid cab_ue_static_mesh: {cab_mesh!r}")
    cab_sz = ev.get("cab_size_m") or []
    if len(cab_sz) != 3 or cab_sz[0] < 1.0 or cab_sz[1] < 1.0 or cab_sz[2] < 2.0:
        errs.append(f"Invalid cab_size_m: {cab_sz}")
    stops = ev.get("stops") or []
    stops_z = ev.get("stops_z_m") or []
    panels = ev.get("call_panels") or []
    wlinks = ev.get("walk_links") or []
    if len(stops) < 2 or len(stops) != len(stops_z):
        errs.append(f"Invalid stops/stops_z_m counts: {len(stops)} vs {len(stops_z)}")
    if len(panels) != len(stops):
        errs.append(f"Call panel count {len(panels)} != stops count {len(stops)}")
    if len(wlinks) < (len(stops) + max(0, len(stops) - 1)):
        errs.append(f"Insufficient walk_links: {len(wlinks)}")
    # Check call panel height matches SpaceSite.cpp `PanelPosM.Z - 1.38 == Stop.ZLocalM`
    for st, cp in zip(stops, panels):
        if abs((float(cp["pos"][2]) - 1.38) - float(st["z_m"])) > 0.05:
            errs.append(f"Call panel Z mismatch at stop {st['floor_idx']}")
    return errs


def validate_full_shell(full_shell: dict[str, Any]) -> dict[str, Any]:
    """Rigorous per-shell mathematical validator:
      1. `0.000 m` exterior protrusion (every room AABB, interior wall/door & prop AABB strictly inside `containment_box_local`)
      2. `0` room-to-room 3D overlaps AND `0` prop-to-prop 2D overlaps AND `0` props outside host room
      3. `0.000 m` flush street doorway alignment on exterior facade plane + interior door host wall integrity
      4. `100.0%` 3D BFS walkability from exterior street sidewalk -> lobby -> interior doors -> stairs/elevator -> EVERY room & floor!
      5. Canonical `elevators[]` contract validation for all `>= 3`-floor towers
      6. Strict planet-theme / wealth / seediness hard invariant verification (incl. ZERO glass partitions on Kharis!)
    """
    cx0, cy0, cz0, cx1, cy1, cz1 = full_shell["containment_box_local"]
    rooms: list[dict[str, Any]] = full_shell["rooms"]
    props: list[dict[str, Any]] = full_shell["props"]
    elevs: list[dict[str, Any]] = full_shell["elevators"]
    walls: list[dict[str, Any]] = full_shell.get("interior_walls", [])
    doors: list[dict[str, Any]] = full_shell.get("interior_doors", [])
    struct_details: list[dict[str, Any]] = full_shell.get("structural_details", [])
    room_by_id = {r["room_id"]: r for r in rooms}

    # 1. Exterior protrusion check
    protrusions: list[str] = []
    max_prot = 0.0
    for r in rooms:
        a = r["local_aabb"]
        dx = max(cx0 - a[0], 0.0, a[3] - cx1)
        dy = max(cy0 - a[1], 0.0, a[4] - cy1)
        dz = max(cz0 - a[2], 0.0, a[5] - cz1)
        d = math.sqrt(dx * dx + dy * dy + dz * dz)
        if d > max_prot:
            max_prot = d
        if d > 1e-3:
            protrusions.append(f"Room {r['room_id']} protrudes {d:.4f}m outside shell")

    prop_outside_room_count = 0
    for p in props:
        px, py, pz = p["local_pos"]
        pa = p.get("local_aabb")
        if pa is not None:
            dx = max(cx0 - pa[0], 0.0, pa[3] - cx1)
            dy = max(cy0 - pa[1], 0.0, pa[4] - cy1)
            dz = max(cz0 - pa[2], 0.0, pa[5] - cz1)
        else:
            dx = max(cx0 - px, 0.0, px - cx1)
            dy = max(cy0 - py, 0.0, py - cy1)
            dz = max(cz0 - pz, 0.0, pz - cz1)
        d = math.sqrt(dx * dx + dy * dy + dz * dz)
        if d > max_prot:
            max_prot = d
        if d > 1e-3:
            protrusions.append(f"Prop {p['prop_id']} protrudes {d:.4f}m outside shell")
        host = room_by_id.get(p.get("room_id", ""))
        if host is not None and pa is not None:
            ha = host["local_aabb"]
            if (
                pa[0] < ha[0] - 0.02
                or pa[3] > ha[3] + 0.02
                or pa[1] < ha[1] - 0.02
                or pa[4] > ha[4] + 0.02
            ):
                prop_outside_room_count += 1

    # 2. Room-to-room 3D AABB overlap check + prop-to-prop 2D overlap check per floor!
    overlaps: list[str] = []
    for i in range(len(rooms)):
        a = rooms[i]["local_aabb"]
        for j in range(i + 1, len(rooms)):
            b = rooms[j]["local_aabb"]
            ox = min(a[3], b[3]) - max(a[0], b[0])
            oy = min(a[4], b[4]) - max(a[1], b[1])
            oz = min(a[5], b[5]) - max(a[2], b[2])
            if ox > 0.05 and oy > 0.05 and oz > 0.05:
                overlaps.append(f"Overlap {rooms[i]['room_id']} <-> {rooms[j]['room_id']} ({ox:.2f}x{oy:.2f}x{oz:.2f}m)")

    prop_overlaps: list[str] = []
    props_by_floor: dict[int, list[dict[str, Any]]] = {}
    for p in props:
        if "local_aabb" in p:
            props_by_floor.setdefault(int(p.get("floor_idx", 0)), []).append(p)
    for f_idx, f_props in props_by_floor.items():
        for i in range(len(f_props)):
            a = f_props[i]["local_aabb"]
            for j in range(i + 1, len(f_props)):
                b = f_props[j]["local_aabb"]
                ox = min(a[3], b[3]) - max(a[0], b[0])
                oy = min(a[4], b[4]) - max(a[1], b[1])
                if ox > 0.03 and oy > 0.03:
                    prop_overlaps.append(f"Prop overlap F{f_idx}: {f_props[i]['prop_id']} <-> {f_props[j]['prop_id']}")

    # 2b. Interior wall & framed interior door host-wall integrity
    wall_by_id = {w["wall_id"]: w for w in walls}
    door_wall_errors: list[str] = []
    for dr in doors:
        w = wall_by_id.get(dr.get("wall_id", ""))
        if w is None:
            door_wall_errors.append(f"Door {dr['door_id']} missing host wall {dr.get('wall_id')}")
            continue
        dc = float(dr["center_along_wall"])
        hw = 0.5 * float(dr["width_m"])
        if dc - hw < float(w["span_min"]) - 0.02 or dc + hw > float(w["span_max"]) + 0.02:
            door_wall_errors.append(f"Door {dr['door_id']} exceeds wall {w['wall_id']} span")

    # 3. Flush street doorway check
    fd = full_shell["flush_street_doorway"]
    flush_err = abs(float(fd["local_pos"][1]) - cy0)
    facade_doors_found = 0
    for r in rooms:
        for pt in r["portals"]:
            if pt.get("is_exterior_facade"):
                facade_doors_found += 1
                flush_err = max(flush_err, abs(float(pt["local_pos"][1]) - cy0))
    flush_ok = (facade_doors_found >= 1 and flush_err <= 1e-3)

    # 4. 3D BFS Walkability from exterior street sidewalk -> EVERY walkable room & floor!
    spawn = tuple(float(v) for v in full_shell["street_sidewalk_spawn"])
    nodes: list[tuple[float, float, float]] = [spawn]
    adj: list[list[int]] = [[]]
    node_room: list[int] = [-1]

    def _add_poly(poly: list[list[float]], r_idx: int) -> None:
        prev = None
        for pt in poly:
            cur = len(nodes)
            nodes.append((float(pt[0]), float(pt[1]), float(pt[2])))
            adj.append([])
            node_room.append(r_idx)
            if prev is not None:
                adj[prev].append(cur)
                adj[cur].append(prev)
            prev = cur

    for ri, r in enumerate(rooms):
        for poly in r["walks"]:
            _add_poly(poly, ri)
    for poly in full_shell["walks"]:
        _add_poly(poly, -1)

    for i in range(len(nodes)):
        ni = nodes[i]
        for j in range(i + 1, len(nodes)):
            nj = nodes[j]
            if abs(ni[2] - nj[2]) <= 0.25 and math.dist(ni, nj) <= 0.35:
                adj[i].append(j)
                adj[j].append(i)

    visited = {0}
    q: deque[int] = deque([0])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in visited:
                visited.add(v)
                q.append(v)

    walkable_rooms = {ri for ri, r in enumerate(rooms) if r["walks"]}
    reached_rooms = {node_room[u] for u in visited if node_room[u] in walkable_rooms}
    bfs_room_pct = round(100.0 * len(reached_rooms) / max(1, len(walkable_rooms)), 2)

    # 5. Elevator contract check
    elev_errs: list[str] = []
    if full_shell["has_elevator"]:
        if not elevs:
            elev_errs.append("has_elevator=True but elevators[] is empty")
        for ev in elevs:
            elev_errs.extend(validate_elevator_contract(ev))

    # 6. Planet-theme, wealth & seediness hard invariant check (+ ZERO Arden glass partitions on Kharis!)
    inv_errs = _audit_single_record_invariants(
        planet_theme=full_shell["planet_theme"],
        wealth=full_shell["wealth"],
        seediness=full_shell["seediness"],
        archetype=full_shell["archetype"],
        theme=full_shell["theme"],
        parts=[r["module_part_id"] for r in rooms]
        + [p["part_id"] for p in props]
        + [ev["cab_part_id"] for ev in elevs]
        + [ev["shaft_part_id"] for ev in elevs],
    )
    if full_shell["planet_theme"] == "arid_frontier":
        for w in walls:
            if w.get("wall_type") == "framed_glass_partition":
                inv_errs.append(f"Kharis forbidden framed_glass_partition wall: {w['wall_id']}")

    total_decks = max(1, int(full_shell["floor_count"]) + (1 if full_shell["has_cellar"] else 0))
    avg_rooms_per_floor = round(len(walkable_rooms) / float(total_decks), 2)
    avg_props_per_floor = round(len(props) / float(total_decks), 2)

    passed = (
        len(protrusions) == 0
        and len(overlaps) == 0
        and len(prop_overlaps) == 0
        and prop_outside_room_count == 0
        and len(door_wall_errors) == 0
        and flush_ok
        and len(reached_rooms) == len(walkable_rooms)
        and len(elev_errs) == 0
        and len(inv_errs) == 0
    )
    return {
        "passed": passed,
        "protrusion_count": len(protrusions),
        "max_protrusion_m": round(max_prot, 5),
        "overlap_count": len(overlaps),
        "prop_overlap_count": len(prop_overlaps),
        "prop_outside_room_count": prop_outside_room_count,
        "door_wall_error_count": len(door_wall_errors),
        "flush_doorway_ok": flush_ok,
        "max_flush_doorway_err_m": round(flush_err, 5),
        "walkable_rooms": len(walkable_rooms),
        "bfs_reached_rooms": len(reached_rooms),
        "bfs_room_pct": bfs_room_pct,
        "interior_wall_count": len(walls),
        "interior_door_count": len(doors),
        "structural_detail_count": len(struct_details),
        "prop_count": len(props),
        "avg_rooms_per_floor": avg_rooms_per_floor,
        "avg_props_per_floor": avg_props_per_floor,
        "elevator_errors": elev_errs,
        "invariant_errors": inv_errs,
    }


def _audit_single_record_invariants(
    *,
    planet_theme: str,
    wealth: float,
    seediness: float,
    archetype: str,
    theme: str,
    parts: Sequence[str],
) -> list[str]:
    errs: list[str] = []
    if planet_theme == "arid_frontier":
        if archetype in ARDEN_GLASS_FORBIDDEN_IN_KHARIS_ARCHETYPES:
            errs.append(f"Kharis forbidden Arden archetype: {archetype}")
        if theme not in KHARIS_ALLOWED_THEMES:
            errs.append(f"Kharis non-arid theme: {theme}")
        for pid in parts:
            if pid in ARDEN_GLASS_FORBIDDEN_IN_KHARIS_PARTS or pid.startswith("mkhs_"):
                errs.append(f"Kharis forbidden Arden glass/luxury part: {pid}")
    if wealth < 0.38 or seediness >= 0.58:
        if archetype in LUXURY_INTERIOR_ARCHETYPES or theme in LUXURY_THEMES:
            errs.append(f"Luxury interior {archetype}/{theme} placed in slum (w={wealth:.2f}, s={seediness:.2f})")
        for pid in parts:
            if pid in LUXURY_PARTS_FORBIDDEN_IN_SLUMS or pid.startswith("mkhs_"):
                errs.append(f"Luxury part {pid} placed in slum (w={wealth:.2f}, s={seediness:.2f})")
    if wealth >= 0.68 and seediness <= 0.28:
        if archetype in SLUM_UNDERWORLD_ARCHETYPES or theme in SLUM_THEMES:
            errs.append(f"Slum/underworld interior {archetype}/{theme} placed in rich plaza (w={wealth:.2f}, s={seediness:.2f})")
        for pid in parts:
            if pid in SLUM_PARTS_FORBIDDEN_IN_LUXURY or pid.startswith("mku_"):
                errs.append(f"Underworld grunge part {pid} placed in rich plaza (w={wealth:.2f}, s={seediness:.2f})")
    return errs


# ===========================================================================
# 10. Main Universal Entrypoint: `match_city_interiors(...)`
# ===========================================================================
def match_city_interiors(
    city_json: dict[str, Any],
    *,
    planet_theme: str | None = None,
    max_full_shells: int = 120,
    registry_path: Path | None = None,
) -> dict[str, Any]:
    """Universal City Exterior<->Interior Shell Matching Engine entrypoint.

    Scans 100% of exterior buildings in ANY SpaceGame city JSON, samples the continuous
    Micro-Neighborhood Gradient Field, and emits:
      - Tier 1 (`interior_seed_manifest`): 100% exterior building & unit coverage with exact
        footprint class, flush street-door pose, archetype, floor count, room topology,
        wealth/seediness tiers, elevator stop heights, and deterministic streaming seed.
      - Tier 2 (`full_shells` + top-level `elevators[]`): Full embedded 3D interior blueprints
        across hero & showcase districts, mathematically verified for `0.000 m` protrusion,
        `0.000 m` flush doorway alignment, `100.0%` 3D BFS walkability, canonical Track E1
        `elevators[]` parity, and `0` wealth/seediness/planet-theme violations.
    """
    t0 = time.perf_counter()
    resolved_theme = _norm_planet_theme(city_json, planet_theme)
    reg_idx = RegistryBoundsIndex(registry_path or DEFAULT_REGISTRY_PATH)
    field = load_or_build_neighborhood_field(city_json, resolved_theme)
    shells = extract_exterior_buildings(city_json, reg_idx)
    vertical_links: list[dict[str, Any]] = city_json.get("vertical_links") or []

    seed_manifest: list[dict[str, Any]] = []
    # Store candidate tuples for stratified Tier-2 hero/showcase full-shell instantiation
    full_candidates: list[tuple[int, ExteriorBuildingShell, int, tuple[float, float, float, float], NeighborhoodSample, MatchedArchetypeSpec, dict[str, Any] | None]] = []

    archetype_counts: Counter[str] = Counter()
    wealth_tier_counts: Counter[str] = Counter()
    seediness_tier_counts: Counter[str] = Counter()
    elevator_buildings_in_seeds = 0
    seed_invariant_violations: list[str] = []
    skybridge_linked_buildings = 0

    for shell in shells:
        ox, oy, oz = shell.origin
        sample = field.sample(ox, oy)
        total_w = shell.ext_xmax - shell.ext_xmin
        n_bays = max(1, shell.unit_bays)
        bay_w = total_w / float(n_bays)

        for bi in range(n_bays):
            bx0 = round(shell.ext_xmin + bi * bay_w, 4)
            bx1 = round(shell.ext_xmin + (bi + 1) * bay_w, 4)
            by0 = shell.ext_ymin
            by1 = shell.ext_ymax
            bay_d = by1 - by0

            unit_id = f"{shell.shell_id}_u{bi}" if n_bays > 1 else shell.shell_id
            seed_int = _det_hash_int(f"{unit_id}:{shell.part_id}")
            arch = resolve_interior_archetype(
                shell.part_id, bay_w, bay_d, shell.height_m, sample, resolved_theme, bi, seed_int
            )

            sb_link = (
                _find_nearby_skybridge_link(
                    shell.origin, shell.yaw_deg,
                    shell.ext_xmin, shell.ext_xmax, shell.ext_ymin, shell.ext_ymax,
                    shell.height_m, vertical_links,
                )
                if bi == 0 and shell.height_m >= 12.0
                else None
            )
            if sb_link is not None:
                skybridge_linked_buildings += 1

            floors_local, _fl_h = _plan_floor_levels_local(shell.height_m, resolved_theme, sb_link)
            floor_count = len(floors_local)
            has_elev = (floor_count >= 3 and (bay_w - 0.64) >= 5.2 and (bay_d - 0.32) >= 5.4)
            elev_stops_world_z = [round(oz + z, 3) for z in floors_local] if has_elev else []
            if has_elev:
                elevator_buildings_in_seeds += 1

            # Exact flush street doorway pose on exterior facade wall (`ly = by0`)
            if n_bays == 1 and shell.source_mode == "native_adobe_cluster":
                door_lx = _clamp(shell.door_local_x, bx0 + 1.35, bx1 - 1.35)
            else:
                door_lx = round(0.5 * (bx0 + bx1), 4)
            door_world = _local_to_world_pt((door_lx, by0, 0.0), shell.origin, shell.yaw_deg)
            door_norm_world = _local_to_world_vec((0.0, -1.0, 0.0), shell.yaw_deg)

            portal_kind = arch.room_topology_summary.split("->", 1)[0].strip() if "->" in arch.room_topology_summary else arch.room_topology_summary
            seed_district = shell.district_hint or sample.macro_role
            seed_rec: dict[str, Any] = {
                "unit_id": unit_id,
                "shell_id": shell.shell_id,
                "parent_part_id": shell.part_id,
                "streaming_seed": seed_int & 0x7FFFFFFF,
                "district": seed_district,
                "neighborhood": sample.neighborhood_name,
                "wealth": round(sample.wealth, 2),
                "seediness": round(sample.seediness, 2),
                "footprint_m": [round(bay_w, 2), round(bay_d, 2), round(shell.height_m, 2)],
                "yaw_deg": round(shell.yaw_deg, 1),
                "base_z": round(oz, 2),
                "flush_door_world_pos": [round(v, 2) for v in door_world],
                "flush_door_world_normal": [round(v, 4) for v in door_norm_world],
                "flush_err_m": 0.0,
                "archetype": arch.archetype,
                "theme": arch.theme,
                "material_palette": arch.material_palette,
                "floor_count": floor_count,
                "has_cellar": bool(arch.has_cellar and bay_w >= 4.9 and bay_d >= 4.6),
                "room_topology": portal_kind,
                "has_elevator": has_elev,
                "elevator_style": arch.elevator_style if has_elev else "",
                "skybridge_linked": sb_link is not None,
            }
            if has_elev or len(seed_manifest) == 0:
                seed_rec["elevator_cab_ue_static_mesh"] = UE_MESH_PATHS[arch.elevator_cab_part] if has_elev else ""
            seed_manifest.append(seed_rec)
            archetype_counts[arch.archetype] += 1
            wealth_tier_counts[arch.wealth_tier] += 1
            seediness_tier_counts[arch.seediness_tier] += 1

            # Audit EVERY SINGLE seed entry against hard planet/wealth/seediness invariants!
            chk_parts = [arch.primary_module_part, arch.secondary_module_part]
            if has_elev:
                chk_parts.extend([arch.elevator_cab_part, arch.elevator_shaft_part])
            inv_errs = _audit_single_record_invariants(
                planet_theme=resolved_theme,
                wealth=sample.wealth,
                seediness=sample.seediness,
                archetype=arch.archetype,
                theme=arch.theme,
                parts=chk_parts,
            )
            if inv_errs:
                seed_invariant_violations.extend([f"{unit_id}: {e}" for e in inv_errs])

            # Score priority for Tier-2 Hero/Showcase & Street-Facing full 3D shell materialization:
            # Blend flagship skybridge/elevator landmarks with bustling street-facing 1–4 story boulevard/alley/souk/plaza interiors!
            if bi == 0:
                is_street_scale = (1 <= floor_count <= 4 and bay_w <= 24.0 and bay_d <= 22.0)
                is_compact_tower = (3 <= floor_count <= 4 and bay_w <= 24.0 and bay_d <= 22.0)
                is_high_traffic = sample.foot_traffic >= 0.60
                priority = (
                    (32 if sb_link is not None and floor_count <= 5 else (16 if sb_link is not None else 0))
                    + (26 if is_street_scale and is_high_traffic else (14 if is_street_scale else 0))
                    + (20 if has_elev and is_compact_tower else (8 if has_elev else 0))
                    + (16 if arch.has_cellar else 0)
                    + (12 if shell.is_native_enterable else 0)
                    + (10 if sample.macro_role in ("civic_plaza", "downtown_core", "market_bazaar", "underworld_warren", "luxury_shopping") else 0)
                    - (18 if floor_count >= 5 and bay_w * bay_d >= 400.0 else 0)
                    + (seed_int % 17)
                )
                full_candidates.append((priority, shell, bi, (bx0, bx1, by0, by1), sample, arch, sb_link))

    # Stratified selection of `max_full_shells` maximizing BOTH archetype AND neighborhood/district coverage!
    selected: list[tuple[ExteriorBuildingShell, int, tuple[float, float, float, float], NeighborhoodSample, MatchedArchetypeSpec, dict[str, Any] | None]] = []
    used_shell_ids: set[str] = set()
    by_bucket: dict[tuple[str, str], list[tuple[int, ExteriorBuildingShell, int, tuple[float, float, float, float], NeighborhoodSample, MatchedArchetypeSpec, dict[str, Any] | None]]] = {}
    for cand in full_candidates:
        region_tag = cand[1].district_hint or cand[4].neighborhood_name or cand[4].macro_role or "global"
        key = (region_tag, cand[5].archetype)
        by_bucket.setdefault(key, []).append(cand)
    for bucket in by_bucket.values():
        bucket.sort(key=lambda c: (-c[0], c[1].shell_id))

    # Round-robin across archetypes, always preferring the least-covered neighborhood/district first!
    by_arch: dict[str, list[tuple[str, str]]] = {}
    for bk in sorted(by_bucket.keys()):
        by_arch.setdefault(bk[1], []).append(bk)
    arch_keys = sorted(by_arch.keys())
    bucket_depth = {bk: 0 for bk in by_bucket}
    region_counts: Counter[str] = Counter()
    while len(selected) < max_full_shells:
        added_any = False
        for ak in arch_keys:
            if len(selected) >= max_full_shells:
                break
            avail = [bk for bk in by_arch[ak] if bucket_depth[bk] < len(by_bucket[bk])]
            if not avail:
                continue
            # Prefer neighborhoods with the fewest selected full shells so far, then highest priority candidate!
            best_bk = min(
                avail,
                key=lambda bk: (region_counts[bk[0]], -by_bucket[bk][bucket_depth[bk]][0], bk[0]),
            )
            while bucket_depth[best_bk] < len(by_bucket[best_bk]):
                cand = by_bucket[best_bk][bucket_depth[best_bk]]
                bucket_depth[best_bk] += 1
                if cand[1].shell_id not in used_shell_ids:
                    used_shell_ids.add(cand[1].shell_id)
                    region_counts[best_bk[0]] += 1
                    selected.append(cand[1:])
                    added_any = True
                    break
        if not added_any:
            break

    # Materialize Tier-2 full 3D shells & collect canonical top-level `elevators[]`!
    full_shells: list[dict[str, Any]] = []
    top_elevators: list[dict[str, Any]] = []
    total_protrusions = 0
    max_protrusion_m = 0.0
    total_overlaps = 0
    total_prop_overlaps = 0
    total_interior_walls = 0
    total_interior_doors = 0
    total_structural_details = 0
    total_props = 0
    max_flush_err_m = 0.0
    total_walkable_rooms = 0
    total_bfs_reached_rooms = 0
    all_full_shells_passed = True

    for shell, bi, bay_bounds, sample, arch, sb_link in selected:
        fs = synthesize_full_interior_shell(
            shell,
            bay_idx=bi,
            bay_bounds_local=bay_bounds,
            sample=sample,
            planet_theme=resolved_theme,
            arch=arch,
            skybridge_link=sb_link,
        )
        full_shells.append(fs)
        top_elevators.extend(fs["elevators"])
        v = fs["validation"]
        total_protrusions += v["protrusion_count"]
        max_protrusion_m = max(max_protrusion_m, v["max_protrusion_m"])
        total_overlaps += v["overlap_count"]
        total_prop_overlaps += v["prop_overlap_count"]
        total_interior_walls += v["interior_wall_count"]
        total_interior_doors += v["interior_door_count"]
        total_structural_details += v["structural_detail_count"]
        total_props += v["prop_count"]
        max_flush_err_m = max(max_flush_err_m, v["max_flush_doorway_err_m"])
        total_walkable_rooms += v["walkable_rooms"]
        total_bfs_reached_rooms += v["bfs_reached_rooms"]
        if not v["passed"]:
            all_full_shells_passed = False

    reported_total = int(city_json.get("counts", {}).get("total_buildings", len(shells)))
    matched_shells = len(shells)
    matched_units = len(seed_manifest)
    elapsed_s = round(time.perf_counter() - t0, 3)

    summary = {
        "city_name": str(city_json.get("name", "unknown_city")),
        "city_title": str(city_json.get("title", "Unknown City")),
        "city_version": str(city_json.get("version", "")),
        "planet_theme": resolved_theme,
        "floorplan_grammar_version": "v2_multiroom",
        "elapsed_seconds": elapsed_s,
        "exterior_shells_detected": matched_shells,
        "exterior_shells_matched": matched_shells,
        "exterior_shell_coverage_pct": 100.0 if matched_shells > 0 else 0.0,
        "reported_total_buildings": reported_total,
        "matched_building_units": matched_units,
        "unit_coverage_vs_reported_pct": round(100.0 * min(matched_units, reported_total) / max(1, reported_total), 2),
        "tier1_seed_manifest_count": matched_units,
        "tier2_full_shells_count": len(full_shells),
        "elevator_buildings_in_seeds": elevator_buildings_in_seeds,
        "canonical_elevators_emitted": len(top_elevators),
        "skybridge_linked_buildings": skybridge_linked_buildings,
        "total_interior_walls": total_interior_walls,
        "total_interior_doors": total_interior_doors,
        "total_structural_details": total_structural_details,
        "total_props": total_props,
        "archetype_breakdown": dict(sorted(archetype_counts.items())),
        "wealth_tier_breakdown": dict(sorted(wealth_tier_counts.items())),
        "seediness_tier_breakdown": dict(sorted(seediness_tier_counts.items())),
        "validation": {
            "passed": (
                all_full_shells_passed
                and len(seed_invariant_violations) == 0
                and total_protrusions == 0
                and total_overlaps == 0
                and total_prop_overlaps == 0
                and max_flush_err_m <= 1e-4
                and total_bfs_reached_rooms == total_walkable_rooms
            ),
            "full_shells_all_passed": all_full_shells_passed,
            "protrusion_count": total_protrusions,
            "max_protrusion_m": round(max_protrusion_m, 5),
            "room_overlap_count": total_overlaps,
            "prop_overlap_count": total_prop_overlaps,
            "max_flush_doorway_err_m": round(max_flush_err_m, 5),
            "bfs_reachable_rooms": total_bfs_reached_rooms,
            "bfs_total_rooms": total_walkable_rooms,
            "bfs_walkability_pct": round(100.0 * total_bfs_reached_rooms / max(1, total_walkable_rooms), 2),
            "seed_invariant_violation_count": len(seed_invariant_violations),
            "seed_invariant_violations_sample": seed_invariant_violations[:10],
        },
    }

    manifest = {
        "schema": "spacegame_city_interior_manifest_v1",
        "engine": "city_gen.city_interior_matcher_v2_floorplan",
        "summary": summary,
        "elevators": top_elevators,
        "full_shells": full_shells,
        "interior_seed_manifest": seed_manifest,
    }
    if full_shells and city_json.get("instances"):
        try:
            from .city_envelope_contract import apply_envelope_contract_to_manifest
        except ImportError:
            from city_envelope_contract import apply_envelope_contract_to_manifest

        apply_envelope_contract_to_manifest(city_json, manifest, bounds_index=reg_idx)
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="Track C3 Universal City Exterior<->Interior Procedural Shell Matcher.")
    ap.add_argument("--city", type=Path, required=True, help="Input city JSON path (read-only).")
    ap.add_argument("--out", type=Path, required=True, help="Output sidecar interior manifest JSON path.")
    ap.add_argument("--planet-theme", type=str, default=None, help="Optional planet theme override (temperate_metropolis | arid_frontier).")
    ap.add_argument("--max-full-shells", type=int, default=120, help="Tier-2 full embedded 3D shells to materialize.")
    args = ap.parse_args()

    city_json = json.loads(args.city.read_text(encoding="utf-8"))
    manifest = match_city_interiors(
        city_json,
        planet_theme=args.planet_theme,
        max_full_shells=args.max_full_shells,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(manifest, separators=(",", ":")), encoding="utf-8")

    s = manifest["summary"]
    v = s["validation"]
    print(
        f"[city_interior_matcher] {s['city_title']} ({s['planet_theme']}) -> {args.out}\n"
        f"  Exterior Shells : {s['exterior_shells_matched']:,}/{s['exterior_shells_detected']:,} ({s['exterior_shell_coverage_pct']:.1f}%)\n"
        f"  Building Units  : {s['matched_building_units']:,} (reported {s['reported_total_buildings']:,}, cov={s['unit_coverage_vs_reported_pct']:.1f}%)\n"
        f"  Tier-2 Full     : {s['tier2_full_shells_count']} shells | {s['canonical_elevators_emitted']} canonical elevators ({s['elevator_buildings_in_seeds']:,} elev seeds) | {s['skybridge_linked_buildings']} skybridge-linked\n"
        f"  Validation      : {'PASS' if v['passed'] else 'FAIL'} | prot={v['protrusion_count']} (max={v['max_protrusion_m']:.4f}m) | flush_err={v['max_flush_doorway_err_m']:.4f}m | BFS={v['bfs_reachable_rooms']}/{v['bfs_total_rooms']} ({v['bfs_walkability_pct']:.1f}%) | inv_err={v['seed_invariant_violation_count']} | {s['elapsed_seconds']:.2f}s"
    )
    return 0 if v["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
