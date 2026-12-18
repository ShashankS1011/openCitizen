#!/usr/bin/env python3
"""Unified 3D Multi-Level City Pathway Graph & Weaving Engine (`Tools/sites/city_gen/pathway_graph_engine.py`).

Planet-agnostic, deterministic procedural engine that weaves genuinely fascinating,
multi-level on-foot urban exploration networks vertically AND horizontally through ANY
SpaceGame city — replacing flat street grids and disconnected single-span skybridges with
a braided 5-layer 3D walkable graph:

  1. `L-1_subsurface` (`Z = -5.0 m` to `-8.0 m`):
       Subway / underground metro concourses, sunken lightwell plazas, and cross-avenue
       pedestrian underpasses linked down via escalators, stair descents, and glass lifts.
  2. `L0_ground` (`Z = 0.0 m` + terrain):
       Primary pedestrian promenades & street-tram avenues braided with narrow dog-leg
       back-alleys (`2.2–4.2 m` wide with genuine mid-block jogs), under-building covered
       arcades, inter-block courtyard shortcuts, and open-air market lanes.
  3. `LM_maintenance` (`Z = -2.0 m` to `+14.0 m`):
       Gritty alternate explorer routes weaving behind, between, and above buildings —
       perforated steel-grate service catwalks, pipe-run utility alleys, rear service
       doors, exterior steel service staircases, and rooftop utility access walkways.
  4. `L+1_skypath` (`Z = +5.0 m` to `+18.0 m`):
       CONTINUOUS multi-block raised skypathway chains & closed elevated loops (NOT
       isolated single-span bridges!), cantilevered 2nd/3rd-story terrace galleries,
       sky-bridges crossing avenues & alleys, and linked rooftop sky-gardens.
  5. `L+2_skytransit` + `LV_vertical`:
       Multi-level Vertical Transit Interchanges connecting Subway (`-6 m`) <->
       Street Tram (`0 m`) <-> Raised Skypathway (`+6.5 m`) <-> Elevated Maglev
       Skytransit (`+11 to +14 m`) via stair cascades, escalator banks, and exterior
       panoramic glass lift shafts.

Strict SpaceGame Design Contracts:
  - ZERO 2024 road cars, hovercars, or painted asphalt crosswalks.
  - ZERO maritime boats/harbor bollards/quays (strictly urban pathways & sci-fi transit).
  - 100% planet/tier-aware presets (`metropolis_4layer`, `industrial_layered`,
    `frontier_lowtech`, `high_density_vertical`) so poor desert settlements like
    Mos Karran NEVER spawn subways, street trams, maglevs, or glass skybridges.
  - Emits validated placement manifests referencing SpaceGame's real GLB modular kits
    (`mkvm_*` non-maritime verticality/alley parts, `mktr_*`, `mkst_*`, `mku_*`,
    `mkhs_*`, `cdi_*`, `cdi2_*`, `cdi3_*`, `gw_*`, `urb_*`).
"""

from __future__ import annotations

import heapq
import json
import math
import random
from collections import Counter, defaultdict, deque
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable


# ===========================================================================
# 1. Layer Taxonomy & Asset Safety Contracts
# ===========================================================================

LAYER_SUBSURFACE = "L-1_subsurface"
LAYER_GROUND = "L0_ground"
LAYER_MAINTENANCE = "LM_maintenance"
LAYER_SKYPATH = "L+1_skypath"
LAYER_SKYTRANSIT = "L+2_skytransit"
LAYER_VERTICAL = "LV_vertical"

ALL_LAYERS: tuple[str, ...] = (
    LAYER_SUBSURFACE,
    LAYER_GROUND,
    LAYER_MAINTENANCE,
    LAYER_SKYPATH,
    LAYER_SKYTRANSIT,
    LAYER_VERTICAL,
)

# Forbidden keywords across ALL pathway presets (ZERO road cars, ZERO maritime focus)
FORBIDDEN_ASSET_KEYWORDS: tuple[str, ...] = (
    "road_car",
    "hovercar",
    "sedan",
    "taxi",
    "crosswalk",
    "zebra",
    "asphalt_lane",
    "mkvm_coastal_hydrofoil",
    "mkvm_quay_mooring",
    "mkvm_dock_shore",
    "mkvm_dockside_davit",
    "mkvm_harbor_hydro_market",
    "mkvm_harbor_nav_beacon",
    "harbor_maritime_guildhouse",
    "urb_harbor_promenade_quay",
    "hydrofoil",
    "mooring_bollard",
    "boat",
)

# Additional forbidden keywords for `frontier_lowtech` settlements (e.g. Mos Karran)
LOWTECH_FORBIDDEN_KEYWORDS: tuple[str, ...] = (
    "subway",
    "metro",
    "underground_tram",
    "maglev",
    "magrail",
    "skytransit",
    "street_tram",
    "tram_boarding",
    "tram_overhead",
    "escalator",
    "glass_lift",
    "turbolift",
    "enclosed_glass_skybridge",
    "pedestrian_skywalk",
    "elevated_tram",
    "viaduct",
    "fare_gate",
    "platform_screen_door",
)


# Validated modular GLB kit registry used by `emit_pathway_placements`
KIT_PART_SPECS: dict[str, dict[str, Any]] = {
    # `micro_kit_vertical_and_maritime` — STRICTLY non-maritime verticality & alley parts (1..18)
    "mkvm_enclosed_glass_skybridge_8m": {
        "kit": "micro_kit_vertical_and_maritime",
        "span_m": 8.0, "width_m": 4.3, "deck_z_offset": -0.56, "axis": "X",
    },
    "mkvm_open_mezzanine_catwalk_6m": {
        "kit": "micro_kit_vertical_and_maritime",
        "span_m": 6.0, "width_m": 2.6, "deck_z_offset": -0.96, "axis": "X",
    },
    "mkvm_narrow_alley_stair_flight_4m": {
        "kit": "micro_kit_vertical_and_maritime",
        "run_m": 4.5, "rise_m": 1.80, "width_m": 3.26, "climb_axis": "+Y",
    },
    "mkvm_exterior_glass_lift_shaft_12m": {
        "kit": "micro_kit_vertical_and_maritime",
        "height_m": 12.0, "width_m": 3.36, "front_axis": "-Y",
    },
    "mkvm_rooftop_skygarden_pergola_6m": {
        "kit": "micro_kit_vertical_and_maritime",
        "span_m": 6.0, "width_m": 4.0,
    },
    "mkvm_cantilever_balcony_rail_planter_4m": {
        "kit": "micro_kit_vertical_and_maritime",
        "span_m": 4.0, "width_m": 2.2,
    },
    "mkvm_vertical_district_address_pylon_5m": {
        "kit": "micro_kit_vertical_and_maritime",
        "height_m": 5.56,
    },
    "mkvm_tram_overhead_catenary_arch_10m": {
        "kit": "micro_kit_vertical_and_maritime",
        "span_m": 10.6, "height_m": 6.34,
    },
    "mkvm_terraced_retaining_planter_wall_6m": {
        "kit": "micro_kit_vertical_and_maritime",
        "span_m": 6.0, "height_m": 2.96,
    },
    "mkvm_pedestrian_underpass_arch_rib_8m": {
        "kit": "micro_kit_vertical_and_maritime",
        "bay_depth_m": 4.4, "width_m": 8.24, "height_m": 4.47, "tunnel_axis": "Y",
    },
    "mkvm_wall_hvac_condenser_stack_3m": {"kit": "micro_kit_vertical_and_maritime"},
    "mkvm_alley_folding_noodle_table_2m": {"kit": "micro_kit_vertical_and_maritime"},
    "mkvm_wall_utility_meter_cabinet_3m": {"kit": "micro_kit_vertical_and_maritime"},
    "mkvm_alley_overhead_lantern_span_6m": {"kit": "micro_kit_vertical_and_maritime", "span_m": 6.0},
    "mkvm_armored_service_door_intercom_3m": {"kit": "micro_kit_vertical_and_maritime"},
    "mkvm_alley_crate_barrel_alcove_3m": {"kit": "micro_kit_vertical_and_maritime"},
    "mkvm_holo_alley_directory_wall_3m": {"kit": "micro_kit_vertical_and_maritime"},
    "mkvm_exterior_rain_downspout_pipe_6m": {"kit": "micro_kit_vertical_and_maritime"},
    # `micro_kit_transit_systems`
    "mktr_elevated_magrail_track_beam_16m": {
        "kit": "micro_kit_transit_systems",
        "span_m": 16.0, "width_m": 3.85, "rail_top_z": 2.28, "axis": "X",
    },
    "mktr_magrail_power_collector_pylon_6m": {
        "kit": "micro_kit_transit_systems", "height_m": 6.0,
    },
    "mktr_maglev_lead_cab_car_14m": {"kit": "micro_kit_transit_systems", "length_m": 14.1},
    "mktr_maglev_passenger_coach_14m": {"kit": "micro_kit_transit_systems", "length_m": 14.1},
    "mktr_street_tram_articulated_car_12m": {"kit": "micro_kit_transit_systems", "length_m": 12.5},
    "mktr_station_escalator_bank_8m": {
        "kit": "micro_kit_transit_systems",
        "run_m": 8.0, "rise_m": 3.96, "width_m": 3.04, "climb_axis": "+X",
    },
    "mktr_panoramic_turbolift_car_4m": {"kit": "micro_kit_transit_systems"},
    "mktr_tram_boarding_canopy_shelter_10m": {"kit": "micro_kit_transit_systems"},
    "mktr_overhead_departure_gantry_8m": {"kit": "micro_kit_transit_systems"},
    "mktr_contactless_fare_gate_bank_6m": {"kit": "micro_kit_transit_systems"},
    "mktr_platform_screen_door_bay_8m": {"kit": "micro_kit_transit_systems"},
    "mktr_ticket_holo_kiosk_2m": {"kit": "micro_kit_transit_systems"},
    "mktr_transit_route_map_wall_4m": {"kit": "micro_kit_transit_systems"},
    "mktr_pedestrian_concourse_arch_8m": {"kit": "micro_kit_transit_systems"},
    "mktr_suspended_direction_sign_4m": {"kit": "micro_kit_transit_systems"},
    "mktr_tactile_platform_edge_strip_8m": {"kit": "micro_kit_transit_systems"},
    "mktr_acoustic_glass_noise_barrier_8m": {"kit": "micro_kit_transit_systems"},
    # `micro_kit_urban_streetscape`
    "mkst_pedestrian_overhead_wayfinding_arch_8m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_solar_shade_pergola_6m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_cafe_bistro_patio_set_3m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_terraced_amphitheater_bench_6m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_tall_civic_streetlamp_7m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_low_path_bollard_cluster_4m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_wall_alley_sconce_pair_2m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_neighborhood_holo_map_kiosk_3m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_parcel_drop_locker_bank_4m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_street_food_synth_cart_3m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_tree_grate_planter_bed_4m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_hillside_stair_railing_flight_4m": {
        "kit": "micro_kit_urban_streetscape", "run_m": 4.0, "rise_m": 1.60, "climb_axis": "+Y",
    },
    "mkst_rain_shelter_walkway_canopy_8m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_recessed_trench_drain_grate_4m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_rooftop_solar_fin_array_6m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_rooftop_hvac_air_handler_4m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_rooftop_access_bulkhead_4m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_exterior_conduit_cable_tray_6m": {"kit": "micro_kit_urban_streetscape"},
    "mkst_kinetic_plaza_wind_sculpture_5m": {"kit": "micro_kit_urban_streetscape"},
    # `micro_kit_underworld_grunge`
    "mku_overhead_cable_festoon_6m": {"kit": "micro_kit_underworld_grunge"},
    "mku_hanging_cage_floodlight_2m": {"kit": "micro_kit_underworld_grunge"},
    "mku_vertical_neon_blade_sign_3m": {"kit": "micro_kit_underworld_grunge"},
    "mku_flicker_noodle_sign_2m": {"kit": "micro_kit_underworld_grunge"},
    "mku_noodle_bar_counter_4m": {"kit": "micro_kit_underworld_grunge"},
    "mku_blackmarket_stall_canopy_4m": {"kit": "micro_kit_underworld_grunge"},
    "mku_corrugated_alley_awning_4m": {"kit": "micro_kit_underworld_grunge"},
    "mku_tangled_pipe_manifold_4m": {"kit": "micro_kit_underworld_grunge"},
    "mku_rusted_fire_escape_landing_4m": {"kit": "micro_kit_underworld_grunge"},
    "mku_chained_roll_shutter_4m": {"kit": "micro_kit_underworld_grunge"},
    "mku_salvaged_generator_skid_3m": {"kit": "micro_kit_underworld_grunge"},
    # `micro_kit_high_society`
    "mkhs_curved_brass_glass_balustrade_4m": {"kit": "micro_kit_high_society"},
    "mkhs_illuminated_arch_portal_4m": {"kit": "micro_kit_high_society"},
    "mkhs_sculpted_olive_tree_planter_3m": {"kit": "micro_kit_high_society"},
    "mkhs_brass_wayfinding_monolith_3m": {"kit": "micro_kit_high_society"},
    "mkhs_tiered_marble_fountain_6m": {"kit": "micro_kit_high_society"},
    # `city_diversity_interiors_kit*`, `urban_street_kit`, `groundworks_kit`, `shanty_modular`
    "cdi2_interior_underground_tram_station_24m": {"kit": "city_diversity_interiors_kit_w2"},
    "cdi3_elevated_tram_maglev_transfer_hub_32m": {"kit": "city_diversity_interiors_kit_w3"},
    "cdi3_skybridge_arcade_galleria_28m": {"kit": "city_diversity_interiors_kit_w3"},
    "cdi3_underworld_noodle_alley_block_24m": {"kit": "city_diversity_interiors_kit_w3"},
    "urb_pedestrian_skywalk_24m": {"kit": "urban_street_kit", "span_m": 24.0, "axis": "X"},
    "gw_plaza_courtyard_tile_16m": {"kit": "groundworks_kit"},
    "gw_industrial_deckway_16m": {"kit": "groundworks_kit", "span_m": 16.0},
    "gw_concrete_grand_stairs_8m": {"kit": "groundworks_kit", "rise_m": 4.0, "climb_axis": "+X"},
    "gw_concrete_terrace_pad_12m": {"kit": "groundworks_kit"},
    "fs_awning_canopy_4m": {"kit": "shanty_modular"},
    "fs_market_stall_4m": {"kit": "shanty_modular"},
    "fs_pipe_gantry_4m": {"kit": "shanty_modular"},
    "fs_bazaar_plaza_tile_8m": {"kit": "shanty_modular"},
    "sh2_multilayer_catenary_canopy_8m": {"kit": "shanty_v2"},
    "sh2_bazaar_salvage_stall_4m": {"kit": "shanty_v2"},
}


# ===========================================================================
# 2. Core Data Structures & Planet/City Presets
# ===========================================================================

@dataclass(frozen=True)
class PathwayProfile:
    """Planet-tier and architectural-culture rule profile controlling which 3D layers spawn."""

    profile_id: str
    display_name: str
    culture: str
    allow_subsurface: bool = True
    allow_street_tram: bool = True
    allow_raised_skypath: bool = True
    allow_upper_skypath_tier: bool = False
    allow_skytransit: bool = True
    allow_glass_lifts: bool = True
    allow_escalators: bool = True
    allow_maintenance_catwalks: bool = True
    allow_rooftop_trails: bool = True
    # Layer elevation offsets relative to local ground Z
    subsurface_z_m: float = -6.0
    sunken_plaza_z_m: float = -3.4
    maintenance_z_m: float = 3.8
    skypath_z_m: float = 6.5
    skypath_upper_z_m: float = 10.8
    skytransit_z_m: float = 12.0
    rooftop_trail_z_m: float = 11.2
    # Organic weaving tuning
    alley_width_range_m: tuple[float, float] = (2.6, 4.0)
    dogleg_offset_range_m: tuple[float, float] = (3.2, 6.4)
    min_skypath_chain_blocks: int = 4
    sightline_landmark_spacing_m: float = 44.0
    vertical_connector_stride: int = 1
    maintenance_block_coverage: float = 0.80
    subsurface_coverage: float = 0.75
    transit_coverage_radius_m: float = 120.0
    palette: str = "arden_civic_limestone"
    gritty_palette: str = "arden_industrial_gritty"


PATHWAY_PROFILES: dict[str, PathwayProfile] = {
    "metropolis_4layer": PathwayProfile(
        profile_id="metropolis_4layer",
        display_name="4-Layer Concord Capital Metropolis (e.g., Port Meridian V9)",
        culture="concord_civic",
        allow_subsurface=True,
        allow_street_tram=True,
        allow_raised_skypath=True,
        allow_upper_skypath_tier=False,
        allow_skytransit=True,
        allow_glass_lifts=True,
        allow_escalators=True,
        allow_maintenance_catwalks=True,
        allow_rooftop_trails=True,
        subsurface_z_m=-6.0,
        sunken_plaza_z_m=-3.2,
        maintenance_z_m=3.8,
        skypath_z_m=6.5,
        skypath_upper_z_m=10.5,
        skytransit_z_m=12.0,
        rooftop_trail_z_m=11.0,
        alley_width_range_m=(2.6, 4.0),
        dogleg_offset_range_m=(3.5, 6.2),
        min_skypath_chain_blocks=5,
        sightline_landmark_spacing_m=42.0,
        vertical_connector_stride=1,
        maintenance_block_coverage=0.82,
        subsurface_coverage=0.88,
        palette="arden_civic_limestone",
        gritty_palette="arden_industrial_gritty",
    ),
    "industrial_layered": PathwayProfile(
        profile_id="industrial_layered",
        display_name="Layered Industrial Foundry & Refinery District",
        culture="industrial_extraction",
        allow_subsurface=True,
        allow_street_tram=True,
        allow_raised_skypath=True,
        allow_upper_skypath_tier=False,
        allow_skytransit=True,
        allow_glass_lifts=False,
        allow_escalators=True,
        allow_maintenance_catwalks=True,
        allow_rooftop_trails=True,
        subsurface_z_m=-5.5,
        sunken_plaza_z_m=-2.8,
        maintenance_z_m=3.6,
        skypath_z_m=6.0,
        skypath_upper_z_m=9.6,
        skytransit_z_m=11.5,
        rooftop_trail_z_m=9.8,
        alley_width_range_m=(2.4, 3.6),
        dogleg_offset_range_m=(3.8, 6.8),
        min_skypath_chain_blocks=4,
        sightline_landmark_spacing_m=38.0,
        vertical_connector_stride=1,
        maintenance_block_coverage=1.00,
        subsurface_coverage=0.82,
        palette="arden_industrial_gritty",
        gritty_palette="arden_industrial_gritty",
    ),
    "frontier_lowtech": PathwayProfile(
        profile_id="frontier_lowtech",
        display_name="Frontier Low-Tech Adobe & Bazaar Town (e.g., Mos Karran)",
        culture="frontier_shanty",
        allow_subsurface=False,
        allow_street_tram=False,
        allow_raised_skypath=False,
        allow_upper_skypath_tier=False,
        allow_skytransit=False,
        allow_glass_lifts=False,
        allow_escalators=False,
        allow_maintenance_catwalks=False,
        allow_rooftop_trails=True,
        subsurface_z_m=0.0,
        sunken_plaza_z_m=-1.8,
        maintenance_z_m=0.0,
        skypath_z_m=0.0,
        skypath_upper_z_m=0.0,
        skytransit_z_m=0.0,
        rooftop_trail_z_m=3.8,
        alley_width_range_m=(2.2, 3.6),
        dogleg_offset_range_m=(4.0, 7.2),
        min_skypath_chain_blocks=0,
        sightline_landmark_spacing_m=34.0,
        vertical_connector_stride=1,
        maintenance_block_coverage=0.0,
        subsurface_coverage=0.0,
        palette="mos_karran_adobe_poor",
        gritty_palette="mos_karran_sandstone_dust",
    ),
    "high_density_vertical": PathwayProfile(
        profile_id="high_density_vertical",
        display_name="High-Density Vertical Arcology Core (5+ Stacked Decks)",
        culture="corporate_core",
        allow_subsurface=True,
        allow_street_tram=True,
        allow_raised_skypath=True,
        allow_upper_skypath_tier=True,
        allow_skytransit=True,
        allow_glass_lifts=True,
        allow_escalators=True,
        allow_maintenance_catwalks=True,
        allow_rooftop_trails=True,
        subsurface_z_m=-6.5,
        sunken_plaza_z_m=-3.4,
        maintenance_z_m=3.8,
        skypath_z_m=6.5,
        skypath_upper_z_m=11.2,
        skytransit_z_m=14.0,
        rooftop_trail_z_m=16.0,
        alley_width_range_m=(2.4, 3.8),
        dogleg_offset_range_m=(3.4, 6.0),
        min_skypath_chain_blocks=6,
        sightline_landmark_spacing_m=38.0,
        vertical_connector_stride=1,
        maintenance_block_coverage=0.92,
        subsurface_coverage=0.92,
        palette="arden_civic_slate_tower",
        gritty_palette="arden_industrial_gritty",
    ),
}


def get_pathway_profile(profile: str | PathwayProfile) -> PathwayProfile:
    if isinstance(profile, PathwayProfile):
        return profile
    if profile not in PATHWAY_PROFILES:
        raise KeyError(f"Unknown PathwayProfile '{profile}'. Valid: {sorted(PATHWAY_PROFILES)}")
    return PATHWAY_PROFILES[profile]


# Bright civic / residential / scenic styles where rusty industrial maintenance catwalks are FORBIDDEN!
CLEAN_CIVIC_STYLES: frozenset[str] = frozenset({
    "civic_capitol",
    "civic_plaza",
    "embassy",
    "alpine_research",
    "cove_maritime",
    "harbor_maritime",
})


@dataclass(frozen=True)
class DensityPreset:
    """Controls architectural breathing room vs. junction density across all 5 vertical pathway layers."""

    preset_id: str
    description: str
    use_legacy_dense_maze: bool = False
    solid_mass_block_ratio: float = 0.28
    alley_cross_ratio: float = 0.22
    avenue_splice_min_end_m: float = 22.0
    skypath_coverage: float = 0.86
    skypath_border_loop_prob: float = 0.36
    min_vertical_sky_spacing_m: float = 78.0
    min_vertical_sub_spacing_m: float = 84.0
    min_vertical_maint_spacing_m: float = 86.0
    subsurface_coverage_mult: float = 0.46
    subsurface_border_loop_prob: float = 0.22
    maintenance_coverage_mult: float = 0.44
    rooftop_coverage_metro: float = 0.22
    rooftop_coverage_lowtech: float = 0.72
    transit_hub_link_k: int = 1
    promote_deg2_bends: bool = False
    strict_civic_catwalk_ban: bool = True


DENSITY_PRESETS: dict[str, DensityPreset] = {
    "sparse": DensityPreset(
        preset_id="sparse",
        description="Quiet outer-district pacing (~60-85 m spacing, minimal elevated links)",
        use_legacy_dense_maze=False,
        solid_mass_block_ratio=0.45,
        alley_cross_ratio=0.12,
        avenue_splice_min_end_m=28.0,
        skypath_coverage=0.55,
        skypath_border_loop_prob=0.18,
        min_vertical_sky_spacing_m=105.0,
        min_vertical_sub_spacing_m=110.0,
        min_vertical_maint_spacing_m=115.0,
        subsurface_coverage_mult=0.30,
        subsurface_border_loop_prob=0.14,
        maintenance_coverage_mult=0.28,
        rooftop_coverage_metro=0.14,
        rooftop_coverage_lowtech=0.50,
        transit_hub_link_k=1,
        promote_deg2_bends=False,
        strict_civic_catwalk_ban=True,
    ),
    "balanced": DensityPreset(
        preset_id="balanced",
        description="Authentic architectural sweet spot (Hong Kong / Tokyo / Chongqing / Andor Coruscant: 42-58 m core spacing, deg 2.85-3.35, ~70% architecture / ~30% paths)",
        use_legacy_dense_maze=False,
        solid_mass_block_ratio=0.28,
        alley_cross_ratio=0.22,
        avenue_splice_min_end_m=22.0,
        skypath_coverage=0.86,
        skypath_border_loop_prob=0.36,
        min_vertical_sky_spacing_m=78.0,
        min_vertical_sub_spacing_m=84.0,
        min_vertical_maint_spacing_m=86.0,
        subsurface_coverage_mult=0.46,
        subsurface_border_loop_prob=0.22,
        maintenance_coverage_mult=0.44,
        rooftop_coverage_metro=0.22,
        rooftop_coverage_lowtech=0.72,
        transit_hub_link_k=1,
        promote_deg2_bends=False,
        strict_civic_catwalk_ban=True,
    ),
    "dense": DensityPreset(
        preset_id="dense",
        description="Legacy V9 ultra-dense high-branching labyrinth (17-25 m spacing, deg 4.3-5.0)",
        use_legacy_dense_maze=True,
        solid_mass_block_ratio=0.0,
        alley_cross_ratio=1.0,
        avenue_splice_min_end_m=10.0,
        skypath_coverage=1.0,
        skypath_border_loop_prob=1.0,
        min_vertical_sky_spacing_m=24.0,
        min_vertical_sub_spacing_m=24.0,
        min_vertical_maint_spacing_m=24.0,
        subsurface_coverage_mult=1.0,
        subsurface_border_loop_prob=1.0,
        maintenance_coverage_mult=1.0,
        rooftop_coverage_metro=1.0,
        rooftop_coverage_lowtech=1.0,
        transit_hub_link_k=3,
        promote_deg2_bends=True,
        strict_civic_catwalk_ban=False,
    ),
}


def get_density_preset(density: str | DensityPreset) -> DensityPreset:
    if isinstance(density, DensityPreset):
        return density
    if density not in DENSITY_PRESETS:
        raise KeyError(f"Unknown DensityPreset '{density}'. Valid: {sorted(DENSITY_PRESETS)}")
    return DENSITY_PRESETS[density]


@dataclass(frozen=True)
class CityBlockSpec:
    """Describes an urban block footprint consumed by `generate_city_pathway_graph`."""

    block_id: str
    cx: float
    cy: float
    width_m: float = 48.0
    depth_m: float = 48.0
    yaw_deg: float = 0.0
    district: str = "core"
    style: str = "civic_midtown"
    building_height_m: float = 18.0
    base_z: float | None = None
    has_courtyard: bool = True
    has_rooftop_deck: bool = True
    row: int = 0
    col: int = 0
    is_plaza: bool = False


@dataclass(frozen=True)
class AvenueSpec:
    """Major pedestrian promenade or street-tram boulevard."""

    avenue_id: str
    points: tuple[tuple[float, float], ...]
    width_m: float = 14.0
    has_tram: bool = False
    district: str = "core"
    kind: str = "promenade"  # "promenade" | "tram_boulevard" | "market_lane"


@dataclass(frozen=True)
class TransitLineSpec:
    """Multi-level sci-fi transit line (subway, street_tram, or skytransit_maglev)."""

    line_id: str
    mode: str  # "subway" | "street_tram" | "skytransit_maglev"
    points: tuple[tuple[float, float], ...]
    elevation_z: float
    hub_indices: tuple[int, ...] = (0, -1)
    district: str = "core"


@dataclass
class PathNode:
    node_id: str
    x: float
    y: float
    z: float
    layer: str
    kind: str
    district: str = ""
    block_id: str = ""
    tags: tuple[str, ...] = ()

    @property
    def pos(self) -> tuple[float, float, float]:
        return (self.x, self.y, self.z)


@dataclass
class PathEdge:
    edge_id: str
    u: str
    v: str
    layer: str
    kind: str
    width_m: float
    length_m: float
    waypoints: tuple[tuple[float, float, float], ...]
    district: str = ""
    bidirectional: bool = True
    covered: bool = False
    asset_hint: str = ""
    tags: tuple[str, ...] = ()


@dataclass
class VerticalConnector:
    connector_id: str
    x: float
    y: float
    z_bottom: float
    z_top: float
    kind: str  # "stair_cascade" | "escalator_descent" | "escalator_bank" | "glass_lift" | "service_stair" | "masonry_stair"
    node_bottom: str
    node_top: str
    yaw_deg: float = 0.0
    district: str = ""
    block_id: str = ""
    intermediate_nodes: tuple[str, ...] = ()
    asset_id: str = ""


@dataclass
class TransitHubNode:
    hub_id: str
    name: str
    x: float
    y: float
    ground_z: float
    district: str
    layers_served: tuple[str, ...]
    node_ids_by_layer: dict[str, str] = field(default_factory=dict)
    connector_ids: tuple[str, ...] = ()
    yaw_deg: float = 0.0


@dataclass
class PathwayAnalysisReport:
    profile_id: str
    total_nodes: int
    total_edges: int
    total_length_km: float
    connected_components: int
    giant_component_pct: float
    multi_layer_route_diversity_pct: float
    od_pairs_tested: int
    avg_skypath_chain_length_m: float
    max_skypath_chain_length_m: float
    skypath_chain_count: int
    skypath_loop_count: int
    vertical_transitions_count: int
    vertical_transitions_per_km: float
    dead_end_count: int
    dead_end_ratio: float
    avg_branching_factor: float
    mean_decision_spacing_m: float
    branch_nodes_per_ha: float
    four_way_plus_ratio: float
    pct_edges_shorter_than_45m: float
    alley_density_km_per_km2: float
    ground_street_km: float
    alley_and_arcade_km: float
    maintenance_route_km: float
    subsurface_walkway_km: float
    skypath_km: float
    rooftop_trail_km: float
    skytransit_km: float
    transit_hub_count: int
    multi_level_interchange_count: int
    transit_120m_coverage_pct: float
    nodes_by_layer: dict[str, int] = field(default_factory=dict)
    length_km_by_layer: dict[str, float] = field(default_factory=dict)
    forbidden_asset_violations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PathwayGraph:
    profile: PathwayProfile
    nodes: dict[str, PathNode] = field(default_factory=dict)
    edges: dict[str, PathEdge] = field(default_factory=dict)
    connectors: dict[str, VerticalConnector] = field(default_factory=dict)
    transit_hubs: dict[str, TransitHubNode] = field(default_factory=dict)
    blocks: list[CityBlockSpec] = field(default_factory=list)
    avenues: list[AvenueSpec] = field(default_factory=list)
    transit_lines: list[TransitLineSpec] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def add_node(self, node: PathNode) -> PathNode:
        self.nodes[node.node_id] = node
        return node

    def add_edge(self, edge: PathEdge) -> PathEdge:
        self.edges[edge.edge_id] = edge
        return edge

    def adjacency(self) -> dict[str, list[tuple[str, PathEdge]]]:
        adj: dict[str, list[tuple[str, PathEdge]]] = {nid: [] for nid in self.nodes}
        for e in self.edges.values():
            if e.u in adj and e.v in adj:
                adj[e.u].append((e.v, e))
                if e.bidirectional:
                    adj[e.v].append((e.u, e))
        return adj

    def to_walk_paths_3d(self) -> list[dict[str, Any]]:
        """Exports the 3D pathway graph to SpaceGame's `walk_paths` JSON format (UE 5.8 + previews)."""
        out: list[dict[str, Any]] = []
        for e in self.edges.values():
            out.append({
                "name": e.edge_id,
                "closed": False,
                "layer": e.layer,
                "vertical_kind": e.kind,
                "width_m": round(e.width_m, 2),
                "covered": e.covered,
                "district": e.district,
                "points": [[round(p[0], 2), round(p[1], 2), round(p[2], 2)] for p in e.waypoints],
            })
        return out

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": "spacegame_pathway_graph_v1",
            "profile": asdict(self.profile),
            "metadata": dict(self.metadata),
            "nodes": [asdict(n) for n in self.nodes.values()],
            "edges": [asdict(e) for e in self.edges.values()],
            "connectors": [asdict(c) for c in self.connectors.values()],
            "transit_hubs": [asdict(h) for h in self.transit_hubs.values()],
            "walk_paths_3d": self.to_walk_paths_3d(),
        }


# ===========================================================================
# 3. Geometry & Spatial Helpers
# ===========================================================================

def _l2w(lx: float, ly: float, cx: float, cy: float, yaw_deg: float) -> tuple[float, float]:
    r = math.radians(yaw_deg)
    c, s = math.cos(r), math.sin(r)
    return (cx + lx * c - ly * s, cy + lx * s + ly * c)


def _polyline_length(pts: tuple[tuple[float, float, float], ...] | list[tuple[float, float, float]]) -> float:
    if len(pts) < 2:
        return 0.0
    return sum(math.dist(a, b) for a, b in zip(pts[:-1], pts[1:]))


def _xy_dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def _bearing_deg(ax: float, ay: float, bx: float, by: float) -> float:
    return math.degrees(math.atan2(by - ay, bx - ax)) % 360.0


def build_grid_city_inputs(
    *,
    nx: int = 4,
    ny: int = 4,
    block_size_m: float = 48.0,
    avenue_width_m: float = 16.0,
    origin: tuple[float, float] = (0.0, 0.0),
    district: str = "central_weave",
    profile: str | PathwayProfile = "metropolis_4layer",
    plaza_coords: tuple[tuple[int, int], ...] = ((1, 1),),
    terrain_fn: Callable[[float, float], float] | None = None,
) -> tuple[list[CityBlockSpec], list[AvenueSpec], list[TransitLineSpec]]:
    """Helper to generate a clean multi-block city grid (blocks + avenues + multi-level transit lines)
    for testing, prototyping, or stamping an instant verticality showcase district."""
    prof = get_pathway_profile(profile)
    tfn = terrain_fn or (lambda _x, _y: 0.0)
    pitch = block_size_m + avenue_width_m
    x0 = origin[0] - 0.5 * (nx - 1) * pitch
    y0 = origin[1] - 0.5 * (ny - 1) * pitch

    blocks: list[CityBlockSpec] = []
    plaza_set = set(plaza_coords)
    for r in range(ny):
        for c in range(nx):
            cx = x0 + c * pitch
            cy = y0 + r * pitch
            is_plaza = (c, r) in plaza_set
            style = (
                "kharis_shanty_poor"
                if prof.profile_id == "frontier_lowtech"
                else ("foundry" if prof.profile_id == "industrial_layered" else ("civic_capitol" if is_plaza else "civic_midtown"))
            )
            h_m = 6.5 if prof.profile_id == "frontier_lowtech" else (16.0 + ((r * 3 + c * 5) % 4) * 5.0)
            blocks.append(
                CityBlockSpec(
                    block_id=f"blk_{c}_{r}",
                    cx=round(cx, 2),
                    cy=round(cy, 2),
                    width_m=block_size_m,
                    depth_m=block_size_m,
                    yaw_deg=0.0,
                    district=district,
                    style=style,
                    building_height_m=h_m,
                    base_z=round(tfn(cx, cy), 2),
                    has_courtyard=True,
                    has_rooftop_deck=not is_plaza,
                    row=r,
                    col=c,
                    is_plaza=is_plaza,
                )
            )

    # Avenues run along every corridor between block rows/cols (and perimeter)
    avenues: list[AvenueSpec] = []
    min_x = x0 - 0.5 * pitch
    max_x = x0 + (nx - 0.5) * pitch
    min_y = y0 - 0.5 * pitch
    max_y = y0 + (ny - 0.5) * pitch

    mid_r = ny // 2
    mid_c = nx // 2
    for r in range(ny + 1):
        ay = min_y + r * pitch
        pts = tuple((round(min_x + c * pitch, 2), round(ay, 2)) for c in range(nx + 1))
        has_tram = prof.allow_street_tram and (r == mid_r)
        avenues.append(
            AvenueSpec(
                avenue_id=f"ave_ew_{r}",
                points=pts,
                width_m=avenue_width_m,
                has_tram=has_tram,
                district=district,
                kind="tram_boulevard" if has_tram else "promenade",
            )
        )
    for c in range(nx + 1):
        ax = min_x + c * pitch
        pts = tuple((round(ax, 2), round(min_y + r * pitch, 2)) for r in range(ny + 1))
        has_tram = prof.allow_street_tram and (c == mid_c)
        avenues.append(
            AvenueSpec(
                avenue_id=f"ave_ns_{c}",
                points=pts,
                width_m=avenue_width_m,
                has_tram=has_tram,
                district=district,
                kind="tram_boulevard" if has_tram else "promenade",
            )
        )

    # Multi-level transit lines strictly gated by profile!
    transit_lines: list[TransitLineSpec] = []
    center_y = min_y + mid_r * pitch
    center_x = min_x + mid_c * pitch
    ew_hubs = tuple(sorted({0, mid_c, nx}))
    ns_hubs = tuple(sorted({0, mid_r, ny}))
    if prof.allow_street_tram:
        transit_lines.append(
            TransitLineSpec(
                line_id="T1_central_tram",
                mode="street_tram",
                points=tuple((round(min_x + c * pitch, 2), round(center_y, 2)) for c in range(nx + 1)),
                elevation_z=0.0,
                hub_indices=ew_hubs,
                district=district,
            )
        )
    if prof.allow_subsurface:
        transit_lines.append(
            TransitLineSpec(
                line_id="U1_metro_subway",
                mode="subway",
                points=tuple((round(center_x, 2), round(min_y + r * pitch, 2)) for r in range(ny + 1)),
                elevation_z=prof.subsurface_z_m,
                hub_indices=ns_hubs,
                district=district,
            )
        )
    if prof.allow_skytransit:
        transit_lines.append(
            TransitLineSpec(
                line_id="M1_skytransit_maglev",
                mode="skytransit_maglev",
                points=tuple((round(min_x + c * pitch, 2), round(center_y, 2)) for c in range(nx + 1)),
                elevation_z=prof.skytransit_z_m,
                hub_indices=ew_hubs,
                district=district,
            )
        )

    return blocks, avenues, transit_lines


# ===========================================================================
# 4. Procedural 5-Layer 3D Pathway Graph Generator
# ===========================================================================

class _GraphBuilder:
    """Internal builder managing spatial node deduplication and clean ID allocation."""

    def __init__(
        self,
        profile: PathwayProfile,
        terrain_fn: Callable[[float, float], float],
        seed: int,
    ) -> None:
        self.profile = profile
        self.terrain_fn = terrain_fn
        self.rng = random.Random(seed)
        self.graph = PathwayGraph(profile=profile)
        self._node_seq = 0
        self._edge_seq = 0
        self._conn_seq = 0
        self._spatial_index: dict[tuple[str, int, int, int], list[str]] = defaultdict(list)
        self._edge_pair_set: set[tuple[str, str, str]] = set()

    def ground_z(self, x: float, y: float) -> float:
        return round(float(self.terrain_fn(x, y)), 2)

    def get_or_create_node(
        self,
        x: float,
        y: float,
        z: float,
        *,
        layer: str,
        kind: str,
        district: str = "",
        block_id: str = "",
        tags: tuple[str, ...] = (),
        snap_xy: float = 2.5,
        snap_z: float = 1.6,
    ) -> PathNode:
        """Snaps to an existing node on the same layer within `(snap_xy, snap_z)` or creates a new one."""
        # Fixed index cell size guarantees calls with varying snap tolerances share one consistent spatial hash!
        cell_xy = 12.0
        cell_z = 4.0
        gx, gy, gz = int(math.floor(x / cell_xy)), int(math.floor(y / cell_xy)), int(math.floor(z / cell_z))
        r_xy = max(1, int(math.ceil(snap_xy / cell_xy)))
        r_z = max(1, int(math.ceil(snap_z / cell_z)))
        best_ex: PathNode | None = None
        best_score = 1e18
        for dx in range(-r_xy, r_xy + 1):
            for dy in range(-r_xy, r_xy + 1):
                for dz in range(-r_z, r_z + 1):
                    for nid in self._spatial_index.get((layer, gx + dx, gy + dy, gz + dz), ()):
                        ex = self.graph.nodes[nid]
                        dxy = math.hypot(ex.x - x, ex.y - y)
                        ad_z = abs(ex.z - z)
                        if dxy <= snap_xy and ad_z <= snap_z:
                            sc = dxy + ad_z * 2.0
                            if sc < best_score:
                                best_score = sc
                                best_ex = ex
        if best_ex is not None:
            if tags:
                merged = tuple(sorted(set(best_ex.tags) | set(tags)))
                best_ex.tags = merged
            return best_ex
        self._node_seq += 1
        nid = f"n_{layer[:3]}_{self._node_seq:04d}"
        node = PathNode(
            node_id=nid,
            x=round(x, 2),
            y=round(y, 2),
            z=round(z, 2),
            layer=layer,
            kind=kind,
            district=district,
            block_id=block_id,
            tags=tags,
        )
        self.graph.add_node(node)
        self._spatial_index[(layer, gx, gy, gz)].append(nid)
        return node

    def connect(
        self,
        u: PathNode,
        v: PathNode,
        *,
        layer: str,
        kind: str,
        width_m: float,
        midpoints: list[tuple[float, float, float]] | None = None,
        district: str = "",
        covered: bool = False,
        asset_hint: str = "",
        tags: tuple[str, ...] = (),
    ) -> PathEdge | None:
        if u.node_id == v.node_id:
            return None
        key = (min(u.node_id, v.node_id), max(u.node_id, v.node_id), layer)
        if key in self._edge_pair_set:
            return None
        pts = tuple(
            [(u.x, u.y, u.z)]
            + [(round(p[0], 2), round(p[1], 2), round(p[2], 2)) for p in (midpoints or [])]
            + [(v.x, v.y, v.z)]
        )
        length = round(_polyline_length(pts), 2)
        if length < 0.4:
            return None
        self._edge_seq += 1
        eid = f"e_{kind}_{self._edge_seq:04d}"
        edge = PathEdge(
            edge_id=eid,
            u=u.node_id,
            v=v.node_id,
            layer=layer,
            kind=kind,
            width_m=round(width_m, 2),
            length_m=length,
            waypoints=pts,
            district=district or u.district or v.district,
            bidirectional=True,
            covered=covered,
            asset_hint=asset_hint,
            tags=tags,
        )
        self.graph.add_edge(edge)
        self._edge_pair_set.add(key)
        return edge

    def remove_edge(self, edge_id: str) -> PathEdge | None:
        edge = self.graph.edges.pop(edge_id, None)
        if edge is None:
            return None
        key = (min(edge.u, edge.v), max(edge.u, edge.v), edge.layer)
        self._edge_pair_set.discard(key)
        return edge

    def splice_or_snap_avenue_mouth(
        self,
        px: float,
        py: float,
        *,
        district: str,
        block_id: str,
        max_perp_m: float = 16.0,
        end_snap_m: float = 14.0,
        mouth_snap_m: float = 10.5,
    ) -> PathNode | None:
        """Projects an alley mouth `(px, py)` onto the closest bordering `L0_ground` avenue edge.
        If close to an existing avenue corner/mouth, snaps cleanly to it; otherwise splits the
        avenue segment `(u, v)` cleanly into `(u, M)` and `(M, v)` so ZERO short 8 m stub
        triangles are created!"""
        best_hit: tuple[float, PathEdge, float, float, float, float] | None = None
        for e in self.graph.edges.values():
            if e.layer != LAYER_GROUND or "avenue" not in e.tags:
                continue
            nu = self.graph.nodes[e.u]
            nv = self.graph.nodes[e.v]
            vx, vy = nv.x - nu.x, nv.y - nu.y
            l2 = vx * vx + vy * vy
            if l2 < 1.0:
                continue
            t = max(0.0, min(1.0, ((px - nu.x) * vx + (py - nu.y) * vy) / l2))
            qx = nu.x + t * vx
            qy = nu.y + t * vy
            d_perp = math.hypot(px - qx, py - qy)
            if d_perp <= max_perp_m:
                if best_hit is None or d_perp < best_hit[0]:
                    best_hit = (d_perp, e, qx, qy, t, math.sqrt(l2))
        if best_hit is None:
            return None
        _, edge, qx, qy, t, seg_len = best_hit
        nu = self.graph.nodes[edge.u]
        nv = self.graph.nodes[edge.v]
        du = t * seg_len
        dv = (1.0 - t) * seg_len
        if du <= end_snap_m:
            return nu
        if dv <= end_snap_m:
            return nv

        # Check if another avenue mouth/node already exists near `(qx, qy)`
        qz = self.ground_z(qx, qy)
        mouth = self.get_or_create_node(
            qx, qy, qz,
            layer=LAYER_GROUND, kind="alley_avenue_junction",
            district=district or edge.district, block_id=block_id,
            tags=("avenue", "alley_mouth"),
            snap_xy=mouth_snap_m, snap_z=2.0,
        )
        if mouth.node_id == nu.node_id or mouth.node_id == nv.node_id:
            return mouth
        # If mouth was newly created (not already connected to nu/nv via an earlier split), split `edge` cleanly!
        old = self.remove_edge(edge.edge_id)
        if old is not None:
            self.connect(
                nu, mouth,
                layer=old.layer, kind=old.kind, width_m=old.width_m,
                district=old.district, covered=old.covered,
                asset_hint=old.asset_hint, tags=old.tags,
            )
            self.connect(
                mouth, nv,
                layer=old.layer, kind=old.kind, width_m=old.width_m,
                district=old.district, covered=old.covered,
                asset_hint=old.asset_hint, tags=old.tags,
            )
        return mouth

    def add_vertical_connector(
        self,
        n_bot: PathNode,
        n_top: PathNode,
        *,
        kind: str,
        yaw_deg: float = 0.0,
        district: str = "",
        block_id: str = "",
        asset_id: str = "",
    ) -> VerticalConnector:
        if n_bot.z > n_top.z:
            n_bot, n_top = n_top, n_bot
        self._conn_seq += 1
        cid = f"vc_{kind}_{self._conn_seq:04d}"
        mx = round(0.5 * (n_bot.x + n_top.x), 2)
        my = round(0.5 * (n_bot.y + n_top.y), 2)
        conn = VerticalConnector(
            connector_id=cid,
            x=mx,
            y=my,
            z_bottom=n_bot.z,
            z_top=n_top.z,
            kind=kind,
            node_bottom=n_bot.node_id,
            node_top=n_top.node_id,
            yaw_deg=round(yaw_deg % 360.0, 1),
            district=district or n_bot.district or n_top.district,
            block_id=block_id or n_bot.block_id or n_top.block_id,
            asset_id=asset_id,
        )
        self.graph.connectors[cid] = conn
        # Also emit the navigable 3D edge in the graph so Dijkstra traverses seamlessly up/down!
        mid_z = round(0.5 * (n_bot.z + n_top.z), 2)
        self.connect(
            n_bot,
            n_top,
            layer=LAYER_VERTICAL,
            kind=kind,
            width_m=3.0 if "escalator" in kind or "stair" in kind else 2.6,
            midpoints=[(mx, my, mid_z)],
            district=conn.district,
            covered=("lift" in kind or "escalator" in kind),
            asset_hint=asset_id,
            tags=("vertical_transition", kind),
        )
        return conn


def _find_block_neighbors(blocks: list[CityBlockSpec]) -> dict[str, list[tuple[str, float]]]:
    """Computes geometrically adjacent block pairs (4-neighbor cardinal proximity, works for grids & irregular clusters)."""
    adj: dict[str, list[tuple[str, float]]] = {b.block_id: [] for b in blocks}
    for i, a in enumerate(blocks):
        for j in range(i + 1, len(blocks)):
            b = blocks[j]
            d = math.hypot(b.cx - a.cx, b.cy - a.cy)
            max_span = max(a.width_m, a.depth_m, b.width_m, b.depth_m)
            # Cardinal block neighbors sit ~1.05..1.55 * block_size apart (excluding diagonals ~1.414 * pitch!)
            limit = max_span * 1.68
            if 0.6 * max_span <= d <= limit:
                # Filter out strict diagonal neighbors when a regular row/col exists
                dx, dy = abs(b.cx - a.cx), abs(b.cy - a.cy)
                if min(dx, dy) > 0.45 * max(dx, dy) and (a.row != b.row and a.col != b.col):
                    continue
                adj[a.block_id].append((b.block_id, d))
                adj[b.block_id].append((a.block_id, d))
    for bid in adj:
        adj[bid].sort(key=lambda t: t[1])
    return adj


def _select_connected_blocks(
    blocks: list[CityBlockSpec],
    block_neighbors: dict[str, list[tuple[str, float]]],
    target_count: int,
    *,
    priority_fn: Callable[[CityBlockSpec], tuple[float, ...]] | None = None,
) -> list[CityBlockSpec]:
    """Selects a compact connected subset of `target_count` blocks via prioritized BFS
    so elevated skypathways, underpasses, and industrial service lanes form continuous
    multi-block corridors rather than scattered isolated islands."""
    if not blocks or target_count <= 0:
        return []
    if target_count >= len(blocks):
        return list(blocks)
    by_id = {b.block_id: b for b in blocks}
    key_fn = priority_fn or (lambda b: (0.0 if b.is_plaza else 1.0, b.row, b.col))
    ranked = sorted(blocks, key=key_fn)
    seed_blk = ranked[0]
    chosen: list[CityBlockSpec] = []
    seen: set[str] = {seed_blk.block_id}
    pq: list[tuple[tuple[float, ...], str]] = [(key_fn(seed_blk), seed_blk.block_id)]

    while len(chosen) < target_count:
        if not pq:
            # Start next component from highest-priority remaining block if original component ran out
            rem = [b for b in ranked if b.block_id not in seen]
            if not rem:
                break
            nb_b = rem[0]
            seen.add(nb_b.block_id)
            heapq.heappush(pq, (key_fn(nb_b), nb_b.block_id))
        _, bid = heapq.heappop(pq)
        blk = by_id[bid]
        chosen.append(blk)
        for nb_id, _ in block_neighbors.get(bid, ()):
            if nb_id in by_id and nb_id not in seen:
                seen.add(nb_id)
                heapq.heappush(pq, (key_fn(by_id[nb_id]), nb_id))
    return chosen


def _generate_balanced_city_pathway_graph(
    blocks: list[CityBlockSpec],
    avenues: list[AvenueSpec],
    transit_lines: list[TransitLineSpec],
    prof: PathwayProfile,
    preset: DensityPreset,
    tfn: Callable[[float, float], float],
    seed: int,
) -> PathwayGraph:
    """Balanced realistic 5-layer 3D architectural pathway generator (Hong Kong / Tokyo /
    Chongqing / Andor Coruscant rhythm: ~42-58 m urban decision spacing, avg deg ~2.85-3.35,
    22-38% 4-way+ hubs, < 6% dead-ends, continuous multi-block skypath corridors, strict
    district restraint keeping rusty catwalks OFF bright civic plazas!)."""
    gb = _GraphBuilder(prof, tfn, seed)
    gb.graph.blocks = list(blocks)
    gb.graph.avenues = list(avenues)
    gb.graph.transit_lines = list(transit_lines)
    gb.graph.metadata = {
        "seed": seed,
        "profile_id": prof.profile_id,
        "density_preset": preset.preset_id,
        "block_count": len(blocks),
        "avenue_count": len(avenues),
        "transit_line_count": len(transit_lines),
    }

    block_by_id = {b.block_id: b for b in blocks}
    block_neighbors = _find_block_neighbors(blocks)

    # -----------------------------------------------------------------------
    # PASS 1 — CLEAN ARCHITECTURAL GROUND AVENUES & PROMENADES (`L0_ground`)
    #   Natural block-corner intersections (~48-64 m), ZERO 22 m frontage spam!
    # -----------------------------------------------------------------------
    avenue_nodes: list[PathNode] = []
    for ave in avenues:
        if len(ave.points) < 2:
            continue
        prev_n: PathNode | None = None
        for ax, ay in ave.points:
            az = gb.ground_z(ax, ay)
            kind = "tram_promenade_node" if (ave.has_tram and prof.allow_street_tram) else "promenade_junction"
            tags = ("avenue", "tram_corridor") if (ave.has_tram and prof.allow_street_tram) else ("avenue",)
            cur_n = gb.get_or_create_node(
                ax, ay, az,
                layer=LAYER_GROUND, kind=kind, district=ave.district,
                tags=tags, snap_xy=4.5, snap_z=2.0,
            )
            avenue_nodes.append(cur_n)
            if prev_n is not None:
                ekind = "tram_boulevard" if (ave.has_tram and prof.allow_street_tram) else "pedestrian_promenade"
                gb.connect(
                    prev_n, cur_n,
                    layer=LAYER_GROUND, kind=ekind,
                    width_m=ave.width_m, district=ave.district,
                    asset_hint="mkvm_tram_overhead_catenary_arch_10m" if ekind == "tram_boulevard" else "mkst_pedestrian_overhead_wayfinding_arch_8m",
                    tags=tags,
                )
            prev_n = cur_n

    # -----------------------------------------------------------------------
    # PASS 2 — BREATHABLE SOLID BLOCKS (~70% MASS / ~30% PATHS):
    #   1 Clean Dog-Leg Back-Alley Cut-Through per block + selective T/4-Way
    #   Covered Arcade Courtyards at Plazas & Key Hubs!
    # -----------------------------------------------------------------------
    block_ground_hubs: dict[str, PathNode] = {}
    block_open_sides: dict[str, dict[str, PathNode]] = {}

    # Pre-build cardinal neighbor lookup by relative side ("W","E","S","N") for border stitching
    def _block_side_neighbor(blk: CityBlockSpec, side: str) -> CityBlockSpec | None:
        rad = math.radians(-blk.yaw_deg)
        c_r, s_r = math.cos(rad), math.sin(rad)
        best: tuple[float, CityBlockSpec] | None = None
        for nb_id, d in block_neighbors.get(blk.block_id, ()):
            nb = block_by_id[nb_id]
            dx, dy = nb.cx - blk.cx, nb.cy - blk.cy
            lx = dx * c_r - dy * s_r
            ly = dx * s_r + dy * c_r
            ok = (
                (side == "E" and lx > 0 and abs(lx) >= abs(ly))
                or (side == "W" and lx < 0 and abs(lx) >= abs(ly))
                or (side == "N" and ly > 0 and abs(ly) > abs(lx))
                or (side == "S" and ly < 0 and abs(ly) > abs(lx))
            )
            if ok and (best is None or d < best[0]):
                best = (d, nb)
        return best[1] if best is not None else None

    for bi, blk in enumerate(blocks):
        hx = blk.width_m * 0.5
        hy = blk.depth_m * 0.5
        dog_lo, dog_hi = prof.dogleg_offset_range_m
        jog_x = gb.rng.uniform(dog_lo, dog_hi) * (1.0 if (bi % 2 == 0) else -1.0)
        jog_y = gb.rng.uniform(dog_lo, dog_hi) * (1.0 if ((blk.row + blk.col) % 2 == 0) else -1.0)

        # ~22% of non-plaza blocks remain solid architectural superblocks (~70% mass / ~30% paths!)
        # framed cleanly by bordering avenues rather than pierced by an internal through-alley.
        if (not blk.is_plaza) and gb.rng.random() < preset.solid_mass_block_ratio:
            block_open_sides[blk.block_id] = {}
            continue

        # Central courtyard / pocket plaza inside solid architectural mass
        cx_c, cy_c = _l2w(jog_x * 0.25, jog_y * 0.25, blk.cx, blk.cy, blk.yaw_deg)
        cz_c = gb.ground_z(cx_c, cy_c)
        center_kind = "plaza_court" if blk.is_plaza else ("bazaar_court" if prof.profile_id == "frontier_lowtech" else "courtyard_hub")
        c_node = gb.get_or_create_node(
            cx_c, cy_c, cz_c,
            layer=LAYER_GROUND, kind=center_kind,
            district=blk.district, block_id=blk.block_id,
            tags=("courtyard", "sightline_landmark"), snap_xy=2.5, snap_z=1.6,
        )
        block_ground_hubs[blk.block_id] = c_node

        # Primary passage alternates E-W vs N-S organically; plazas & ~26% of blocks gain a shaded perpendicular arcade!
        primary_ew = ((blk.row + blk.col) % 2 == 0)
        sides_wanted: list[tuple[str, bool]] = (
            [("W", False), ("E", False)] if primary_ew else [("S", True), ("N", True)]
        )
        if blk.is_plaza:
            sides_wanted.extend([("S", True), ("N", True)] if primary_ew else [("W", False), ("E", False)])
        elif gb.rng.random() < preset.alley_cross_ratio:
            # 80% clean 3-way T-junction side-alley, 20% 4-way courtyard cross!
            if primary_ew:
                if gb.rng.random() < 0.80:
                    sides_wanted.append(("N" if (bi % 2 == 0) else "S", True))
                else:
                    sides_wanted.extend([("S", True), ("N", True)])
            else:
                if gb.rng.random() < 0.80:
                    sides_wanted.append(("E" if (bi % 2 == 0) else "W", False))
                else:
                    sides_wanted.extend([("W", False), ("E", False)])

        alley_w = round(gb.rng.uniform(*prof.alley_width_range_m), 2)
        arcade_w = round(alley_w + 0.65, 2)
        alley_asset = (
            "fs_awning_canopy_4m"
            if prof.profile_id == "frontier_lowtech"
            else ("mku_overhead_cable_festoon_6m" if blk.style in ("foundry", "refinery") else "mkvm_alley_overhead_lantern_span_6m")
        )
        arcade_kind = "market_bazaar_lane" if (blk.is_plaza or prof.profile_id == "frontier_lowtech") else "covered_arcade"
        arcade_asset = "sh2_multilayer_catenary_canopy_8m" if prof.profile_id == "frontier_lowtech" else "cdi3_skybridge_arcade_galleria_28m"

        side_coords = {
            "W": ((-hx, -jog_y * 0.35), (-hx * 0.52, +jog_y * 0.55)),
            "E": ((+hx, +jog_y * 0.35), (+hx * 0.52, -jog_y * 0.55)),
            "S": ((-jog_x * 0.35, -hy), (-jog_x * 0.52, -hy * 0.52)),
            "N": ((+jog_x * 0.35, +hy), (+jog_x * 0.52, +hy * 0.52)),
        }
        open_sides: dict[str, PathNode] = {}
        for side, is_arcade in sides_wanted:
            (plx, ply), (blx, bly) = side_coords[side]
            px, py = _l2w(plx, ply, blk.cx, blk.cy, blk.yaw_deg)
            bx_m, by_m = _l2w(blx, bly, blk.cx, blk.cy, blk.yaw_deg)
            bz_m = gb.ground_z(bx_m, by_m)

            # Snap/splice cleanly directly onto the bordering avenue (ZERO 8 m stub triangles!)
            mouth = gb.splice_or_snap_avenue_mouth(
                px, py, district=blk.district, block_id=blk.block_id,
                max_perp_m=18.0, end_snap_m=preset.avenue_splice_min_end_m, mouth_snap_m=12.0,
            )
            if mouth is None:
                # No bordering avenue on this side (e.g., outer edge of irregular cluster).
                # Only open a portal if a neighboring block sits across this border to receive it!
                nb = _block_side_neighbor(blk, side)
                if nb is not None:
                    mx_b, my_b = 0.5 * (blk.cx + nb.cx), 0.5 * (blk.cy + nb.cy)
                    mouth = gb.get_or_create_node(
                        mx_b, my_b, gb.ground_z(mx_b, my_b),
                        layer=LAYER_GROUND, kind="alley_portal",
                        district=blk.district, block_id=blk.block_id,
                        tags=("alley_mouth", f"side_{side}"), snap_xy=10.0, snap_z=2.0,
                    )
            if mouth is None:
                continue
            open_sides[side] = mouth
            ekind = arcade_kind if is_arcade else "dogleg_alley"
            gb.connect(
                mouth, c_node,
                layer=LAYER_GROUND, kind=ekind,
                width_m=arcade_w if is_arcade else alley_w,
                midpoints=[(bx_m, by_m, bz_m)],
                district=blk.district, covered=is_arcade,
                asset_hint=arcade_asset if is_arcade else alley_asset,
                tags=("arcade_cutthrough", "covered") if is_arcade else ("narrow_alley", "dogleg"),
            )
        block_open_sides[blk.block_id] = open_sides

        # Guarantee every courtyard connects to at least 2 ground exits (no accidental stub courtyards on cluster rims!)
        adj_now = gb.graph.adjacency()
        if len(adj_now.get(c_node.node_id, ())) < 2 and avenue_nodes:
            near_aves = sorted(
                ((math.hypot(an.x - c_node.x, an.y - c_node.y), an) for an in avenue_nodes),
                key=lambda t: t[0],
            )
            for ad, an in near_aves:
                if ad > max(blk.width_m, blk.depth_m) * 1.15:
                    break
                if any(v == an.node_id for v, _ in adj_now.get(c_node.node_id, ())):
                    continue
                gb.connect(
                    c_node, an,
                    layer=LAYER_GROUND, kind="courtyard_shortcut",
                    width_m=alley_w, district=blk.district,
                    asset_hint=alley_asset, tags=("narrow_alley", "avenue_alley_link"),
                )
                adj_now = gb.graph.adjacency()
                if len(adj_now.get(c_node.node_id, ())) >= 2:
                    break

    def _ground_anchor_for_block(blk: CityBlockSpec) -> PathNode | None:
        if blk.block_id in block_ground_hubs:
            return block_ground_hubs[blk.block_id]
        return _nearest_node_on_layer(gb.graph, LAYER_GROUND, blk.cx, blk.cy)

    # Stitch any non-avenue shared border portals directly to the neighboring block's courtyard
    seen_nb_g: set[tuple[str, str]] = set()
    for blk in blocks:
        for nb_id, _ in block_neighbors.get(blk.block_id, ()):
            if nb_id not in block_ground_hubs:
                continue
            pair = (min(blk.block_id, nb_id), max(blk.block_id, nb_id))
            if pair in seen_nb_g:
                continue
            seen_nb_g.add(pair)
            for side, pnode in block_open_sides.get(blk.block_id, {}).items():
                if "avenue" in pnode.tags:
                    continue
                if math.hypot(pnode.x - block_ground_hubs[nb_id].x, pnode.y - block_ground_hubs[nb_id].y) <= max(blk.width_m, blk.depth_m) * 0.85:
                    gb.connect(
                        pnode, block_ground_hubs[nb_id],
                        layer=LAYER_GROUND, kind="alley_crossing",
                        width_m=3.2, district=blk.district,
                        asset_hint="mkst_recessed_trench_drain_grate_4m",
                        tags=("interblock_braid",),
                    )

    # -----------------------------------------------------------------------
    # PASS 3 — CONTINUOUS MULTI-BLOCK RAISED SKYPATHWAY CORRIDORS & CLEAN LOOPS
    #          (`L+1_skypath`) + SELECTIVE ROOFTOP GARDENS / LOW-TECH ADOBE ROOFS
    # -----------------------------------------------------------------------
    block_sky_nodes: dict[str, PathNode] = {}
    block_upper_sky_nodes: dict[str, PathNode] = {}
    block_rooftop_nodes: dict[str, PathNode] = {}

    if prof.allow_raised_skypath and blocks:
        sky_target = max(min(len(blocks), 4), int(round(len(blocks) * preset.skypath_coverage)))
        sky_blocks = _select_connected_blocks(
            blocks, block_neighbors, sky_target,
            priority_fn=lambda b: (0.0 if b.is_plaza else 1.0, abs(b.row - 1.5) + abs(b.col - 1.5), b.row, b.col),
        )
        sky_block_ids = {b.block_id for b in sky_blocks}

        # ONE clean architectural elevated skywalk hub per covered block (ZERO 3-node roof triangles!)
        sky_vert_pts: list[tuple[float, float]] = []
        for bi, blk in enumerate(sky_blocks):
            bz = blk.base_z if blk.base_z is not None else gb.ground_z(blk.cx, blk.cy)
            sky_z = round(bz + prof.skypath_z_m, 2)
            off_x = (blk.width_m * 0.22) * (-1.0 if blk.col % 2 == 0 else 1.0)
            off_y = (blk.depth_m * 0.22) * (-1.0 if blk.row % 2 == 0 else 1.0)
            sx, sy = _l2w(off_x, off_y, blk.cx, blk.cy, blk.yaw_deg)
            sk_kind = "skypath_plaza_deck" if blk.is_plaza else "skypath_gallery_hub"
            snode = gb.get_or_create_node(
                sx, sy, sky_z,
                layer=LAYER_SKYPATH, kind=sk_kind,
                district=blk.district, block_id=blk.block_id,
                tags=("raised_skypath", "upper_gallery"), snap_xy=3.0, snap_z=2.0,
            )
            block_sky_nodes[blk.block_id] = snode

            # Metric-spaced vertical stair/escalator/lift landings (~75-110 m apart across ANY block pitch!)
            far_enough = all(
                math.hypot(sx - vx, sy - vy) >= preset.min_vertical_sky_spacing_m
                for vx, vy in sky_vert_pts
            )
            is_vert_landing = blk.is_plaza or far_enough
            g_hub = _ground_anchor_for_block(blk)
            if is_vert_landing and g_hub is not None:
                sky_vert_pts.append((sx, sy))
                if prof.allow_glass_lifts and (blk.is_plaza or len(sky_vert_pts) % 4 == 0):
                    vc_kind, vc_asset = "glass_lift", "mkvm_exterior_glass_lift_shaft_12m"
                elif prof.allow_escalators and (len(sky_vert_pts) % 4 in (1, 2)):
                    vc_kind, vc_asset = "escalator_bank", "mktr_station_escalator_bank_8m"
                else:
                    vc_kind, vc_asset = "stair_cascade", "mkvm_narrow_alley_stair_flight_4m"
                gb.add_vertical_connector(
                    g_hub, snode,
                    kind=vc_kind, yaw_deg=blk.yaw_deg,
                    district=blk.district, block_id=blk.block_id, asset_id=vc_asset,
                )

        # Build ONE continuous spanning tree of multi-block skywalks + clean rectangular loop closures!
        sky_edges_added: set[tuple[str, str]] = set()
        tree_vis: set[str] = set()
        for start_blk in sky_blocks:
            if start_blk.block_id in tree_vis:
                continue
            q_s = deque([start_blk.block_id])
            tree_vis.add(start_blk.block_id)
            while q_s:
                u_bid = q_s.popleft()
                for v_bid, _ in block_neighbors.get(u_bid, ()):
                    if v_bid not in sky_block_ids or v_bid in tree_vis:
                        continue
                    tree_vis.add(v_bid)
                    q_s.append(v_bid)
                    pair = (min(u_bid, v_bid), max(u_bid, v_bid))
                    sky_edges_added.add(pair)

        # Add clean selective rectangular loop closures (ONE single skybridge per crossed street!)
        for blk in sky_blocks:
            for nb_id, _ in block_neighbors.get(blk.block_id, ()):
                if nb_id not in sky_block_ids:
                    continue
                pair = (min(blk.block_id, nb_id), max(blk.block_id, nb_id))
                if pair in sky_edges_added:
                    continue
                nb = block_by_id[nb_id]
                loop_p = min(0.58, preset.skypath_border_loop_prob + 0.16) if (blk.is_plaza or nb.is_plaza) else preset.skypath_border_loop_prob
                if gb.rng.random() <= loop_p:
                    sky_edges_added.add(pair)

        for idx_sp, (a_bid, b_bid) in enumerate(sorted(sky_edges_added)):
            ua, ub = block_sky_nodes[a_bid], block_sky_nodes[b_bid]
            blk_a = block_by_id[a_bid]
            is_enclosed = (prof.culture in ("concord_civic", "corporate_core")) and (idx_sp % 2 == 0)
            gb.connect(
                ua, ub,
                layer=LAYER_SKYPATH,
                kind="enclosed_skybridge" if is_enclosed else "raised_skypathway",
                width_m=4.3 if is_enclosed else 4.8,
                district=blk_a.district,
                covered=is_enclosed,
                asset_hint="mkvm_enclosed_glass_skybridge_8m" if is_enclosed else "urb_pedestrian_skywalk_24m",
                tags=("continuous_skypath", "interblock_skybridge"),
            )

        # Optional sleek Tier-2 upper express skywalk spine (`high_density_vertical` only — ~30% of core blocks!)
        if prof.allow_upper_skypath_tier and len(sky_blocks) >= 4:
            up_target = max(3, int(round(len(sky_blocks) * 0.30)))
            up_blocks = _select_connected_blocks(
                sky_blocks, block_neighbors, up_target,
                priority_fn=lambda b: (0.0 if b.is_plaza else 1.0, b.row, b.col),
            )
            for ui, blk in enumerate(up_blocks):
                bz = blk.base_z if blk.base_z is not None else gb.ground_z(blk.cx, blk.cy)
                uz = round(bz + prof.skypath_upper_z_m, 2)
                ux, uy = _l2w(-blk.width_m * 0.14, -blk.depth_m * 0.14, blk.cx, blk.cy, blk.yaw_deg)
                unode = gb.get_or_create_node(
                    ux, uy, uz,
                    layer=LAYER_SKYPATH, kind="upper_skypath_hub",
                    district=blk.district, block_id=blk.block_id,
                    tags=("raised_skypath", "tier2_skywalk"), snap_xy=3.0, snap_z=2.0,
                )
                block_upper_sky_nodes[blk.block_id] = unode
                if ui == 0 or ui == len(up_blocks) - 1 or ui % 2 == 0:
                    gb.add_vertical_connector(
                        block_sky_nodes[blk.block_id], unode,
                        kind="glass_lift" if prof.allow_glass_lifts else "escalator_bank",
                        yaw_deg=blk.yaw_deg, district=blk.district, block_id=blk.block_id,
                        asset_id="mkvm_exterior_glass_lift_shaft_12m" if prof.allow_glass_lifts else "mktr_station_escalator_bank_8m",
                    )
            up_ids = set(block_upper_sky_nodes.keys())
            seen_up: set[tuple[str, str]] = set()
            for a_id in sorted(up_ids):
                for b_id, _ in block_neighbors.get(a_id, ()):
                    if b_id not in up_ids:
                        continue
                    pair = (min(a_id, b_id), max(a_id, b_id))
                    if pair in seen_up:
                        continue
                    seen_up.add(pair)
                    ua, ub = block_upper_sky_nodes[a_id], block_upper_sky_nodes[b_id]
                    gb.connect(
                        ua, ub,
                        layer=LAYER_SKYPATH, kind="upper_skybridge_express",
                        width_m=4.3, district=ua.district, covered=True,
                        asset_hint="mkvm_enclosed_glass_skybridge_8m",
                        tags=("continuous_skypath", "tier2_skywalk"),
                    )

    # Rooftop Sky-Gardens (selective in metropolises) OR Adobe Rooftop Trails (`frontier_lowtech`)!
    if prof.allow_rooftop_trails and blocks:
        is_lowtech = (prof.profile_id == "frontier_lowtech")
        eligible_rt = [b for b in blocks if b.has_rooftop_deck]
        rt_cov = preset.rooftop_coverage_lowtech if is_lowtech else preset.rooftop_coverage_metro
        rt_target = max(2 if is_lowtech else 0, int(round(len(eligible_rt) * rt_cov)))
        rt_blocks = _select_connected_blocks(eligible_rt, block_neighbors, rt_target)
        rt_ids = {b.block_id for b in rt_blocks}

        for bi, blk in enumerate(rt_blocks):
            bz = blk.base_z if blk.base_z is not None else gb.ground_z(blk.cx, blk.cy)
            rz = round(bz + prof.rooftop_trail_z_m, 2)
            rx, ry = _l2w(blk.width_m * 0.16, -blk.depth_m * 0.16, blk.cx, blk.cy, blk.yaw_deg)
            r_kind = "adobe_rooftop_terrace" if is_lowtech else "rooftop_sky_garden"
            rnode = gb.get_or_create_node(
                rx, ry, rz,
                layer=LAYER_SKYPATH if prof.allow_raised_skypath else LAYER_GROUND,
                kind=r_kind, district=blk.district, block_id=blk.block_id,
                tags=("rooftop_trail",), snap_xy=3.0, snap_z=1.5,
            )
            block_rooftop_nodes[blk.block_id] = rnode

            # Clean spaced rooftop access (every 2nd block or endpoints so roofs aren't overcrowded with stairs!)
            need_rt_stair = (bi % 2 == 0) or (bi == len(rt_blocks) - 1)
            g_anc = _ground_anchor_for_block(blk)
            if is_lowtech:
                if need_rt_stair and g_anc is not None:
                    gb.add_vertical_connector(
                        g_anc, rnode,
                        kind="masonry_stair", yaw_deg=blk.yaw_deg,
                        district=blk.district, block_id=blk.block_id,
                        asset_id="mkst_hillside_stair_railing_flight_4m",
                    )
            elif need_rt_stair and blk.block_id in block_sky_nodes:
                gb.add_vertical_connector(
                    block_sky_nodes[blk.block_id], rnode,
                    kind="stair_cascade", yaw_deg=blk.yaw_deg,
                    district=blk.district, block_id=blk.block_id,
                    asset_id="mkvm_narrow_alley_stair_flight_4m",
                )
            elif need_rt_stair and g_anc is not None:
                gb.add_vertical_connector(
                    g_anc, rnode,
                    kind="masonry_stair", yaw_deg=blk.yaw_deg,
                    district=blk.district, block_id=blk.block_id,
                    asset_id="mkst_hillside_stair_railing_flight_4m",
                )

        seen_rt: set[tuple[str, str]] = set()
        for blk in rt_blocks:
            for nb_id, _ in block_neighbors.get(blk.block_id, ()):
                if nb_id not in rt_ids:
                    continue
                pair = (min(blk.block_id, nb_id), max(blk.block_id, nb_id))
                if pair in seen_rt:
                    continue
                seen_rt.add(pair)
                ra, rb = block_rooftop_nodes[blk.block_id], block_rooftop_nodes[nb_id]
                gb.connect(
                    ra, rb,
                    layer=LAYER_GROUND if is_lowtech else LAYER_SKYPATH,
                    kind="adobe_rooftop_plank_walk" if is_lowtech else "rooftop_garden_bridge",
                    width_m=2.2 if is_lowtech else 3.2,
                    district=blk.district, covered=False,
                    asset_hint="fs_awning_canopy_4m" if is_lowtech else "mkvm_rooftop_skygarden_pergola_6m",
                    tags=("rooftop_trail",),
                )

    # -----------------------------------------------------------------------
    # PASS 4 — CLEAN SUB-SURFACE METRO CONCOURSES & PEDESTRIAN UNDERPASSES
    #          (`L-1_subsurface` — Spaced Under Plazas & Transit Spines!)
    # -----------------------------------------------------------------------
    sub_nodes_by_block: dict[str, PathNode] = {}
    if prof.allow_subsurface and blocks:
        sub_target = max(3, int(round(len(blocks) * prof.subsurface_coverage * preset.subsurface_coverage_mult)))
        selected_sub = _select_connected_blocks(
            blocks, block_neighbors, min(len(blocks), sub_target),
            priority_fn=lambda b: (0.0 if b.is_plaza else 1.0, abs(b.col - 1.5), b.row, b.col),
        )
        selected_sub_ids = {b.block_id for b in selected_sub}

        sub_vert_pts: list[tuple[float, float]] = []
        for bi, blk in enumerate(selected_sub):
            bz = blk.base_z if blk.base_z is not None else gb.ground_z(blk.cx, blk.cy)
            sub_z = round(bz + prof.subsurface_z_m, 2)
            sx, sy = _l2w(-blk.width_m * 0.12, blk.depth_m * 0.14, blk.cx, blk.cy, blk.yaw_deg)
            skind = "sunken_lightwell_concourse" if blk.is_plaza else "subsurface_underpass_hall"
            snode = gb.get_or_create_node(
                sx, sy, sub_z,
                layer=LAYER_SUBSURFACE, kind=skind,
                district=blk.district, block_id=blk.block_id,
                tags=("subsurface", "metro_concourse"), snap_xy=3.5, snap_z=2.0,
            )
            sub_nodes_by_block[blk.block_id] = snode

            # Metric-spaced escalator/stair descents (~80-110 m apart, always at plazas & ends!)
            g_hub = _ground_anchor_for_block(blk)
            if g_hub is None:
                continue
            far_sub = all(math.hypot(sx - vx, sy - vy) >= preset.min_vertical_sub_spacing_m for vx, vy in sub_vert_pts)
            if blk.is_plaza:
                sub_vert_pts.append((sx, sy))
                lx, ly = _l2w(-blk.width_m * 0.04, blk.depth_m * 0.06, blk.cx, blk.cy, blk.yaw_deg)
                l_node = gb.get_or_create_node(
                    lx, ly, round(bz + prof.sunken_plaza_z_m, 2),
                    layer=LAYER_SUBSURFACE, kind="sunken_lightwell_plaza",
                    district=blk.district, block_id=blk.block_id,
                    tags=("subsurface", "sunken_lightwell"), snap_xy=3.0, snap_z=1.5,
                )
                gb.add_vertical_connector(
                    l_node, g_hub,
                    kind="escalator_descent" if prof.allow_escalators else "stair_cascade",
                    yaw_deg=blk.yaw_deg, district=blk.district, block_id=blk.block_id,
                    asset_id="mktr_station_escalator_bank_8m" if prof.allow_escalators else "gw_concrete_grand_stairs_8m",
                )
                gb.add_vertical_connector(
                    snode, l_node,
                    kind="stair_cascade",
                    yaw_deg=(blk.yaw_deg + 90.0) % 360.0, district=blk.district, block_id=blk.block_id,
                    asset_id="mkvm_narrow_alley_stair_flight_4m",
                )
            elif far_sub or (len(sub_vert_pts) < 2 and bi == len(selected_sub) - 1):
                sub_vert_pts.append((sx, sy))
                gb.add_vertical_connector(
                    snode, g_hub,
                    kind="escalator_descent" if prof.allow_escalators else "stair_cascade",
                    yaw_deg=blk.yaw_deg, district=blk.district, block_id=blk.block_id,
                    asset_id="mktr_station_escalator_bank_8m" if prof.allow_escalators else "gw_concrete_grand_stairs_8m",
                )

        # Clean linear vaulted underpass spines + selective cross-avenue bypass loops (NOT 100% underground grid!)
        sub_edges: set[tuple[str, str]] = set()
        sub_vis: set[str] = set()
        for sb in selected_sub:
            if sb.block_id in sub_vis:
                continue
            qs = deque([sb.block_id])
            sub_vis.add(sb.block_id)
            while qs:
                u_bid = qs.popleft()
                for v_bid, _ in block_neighbors.get(u_bid, ()):
                    if v_bid not in selected_sub_ids or v_bid in sub_vis:
                        continue
                    sub_vis.add(v_bid)
                    qs.append(v_bid)
                    sub_edges.add((min(u_bid, v_bid), max(u_bid, v_bid)))
        for blk in selected_sub:
            for nb_id, _ in block_neighbors.get(blk.block_id, ()):
                if nb_id not in selected_sub_ids:
                    continue
                pair = (min(blk.block_id, nb_id), max(blk.block_id, nb_id))
                if pair not in sub_edges and gb.rng.random() <= preset.subsurface_border_loop_prob:
                    sub_edges.add(pair)
        for a_bid, b_bid in sorted(sub_edges):
            ua, ub = sub_nodes_by_block[a_bid], sub_nodes_by_block[b_bid]
            gb.connect(
                ua, ub,
                layer=LAYER_SUBSURFACE, kind="pedestrian_underpass_tunnel",
                width_m=6.4, district=block_by_id[a_bid].district, covered=True,
                asset_hint="mkvm_pedestrian_underpass_arch_rib_8m",
                tags=("subsurface", "underpass_tunnel"),
            )

    # -----------------------------------------------------------------------
    # PASS 5 — DISTRICT-APPROPRIATE REAR MAINTENANCE CATWALKS (`LM_maintenance`)
    #   STRICT RESTRAINT: ZERO rusty catwalks on plazas or bright Civic/Capitol/
    #   Alpine/Cove blocks! Discreetly tucked behind industrial/foundry/refinery
    #   blocks & rear midtown service back-lanes ONLY!
    # -----------------------------------------------------------------------
    maint_node_by_block: dict[str, PathNode] = {}
    if prof.allow_maintenance_catwalks and blocks:
        eligible_m = [
            b for b in blocks
            if (not b.is_plaza)
            and ((not preset.strict_civic_catwalk_ban) or (b.style not in CLEAN_CIVIC_STYLES))
        ]
        if eligible_m:
            is_ind = (prof.profile_id == "industrial_layered") or any(b.style in ("foundry", "refinery") for b in eligible_m)
            base_frac = (0.58 if is_ind else 0.25) * (preset.maintenance_coverage_mult / 0.45)
            m_target = max(2 if len(eligible_m) >= 2 else len(eligible_m), int(round(len(eligible_m) * min(0.70, base_frac))))
            min_row = min(b.row for b in eligible_m)
            selected_m = _select_connected_blocks(
                eligible_m, block_neighbors, min(len(eligible_m), m_target),
                priority_fn=lambda b: (0.0 if b.row == min_row else 1.0, b.row, b.col),
            )
            selected_m_ids = {b.block_id for b in selected_m}

            maint_vert_pts: list[tuple[float, float]] = []
            for bi, blk in enumerate(selected_m):
                bz = blk.base_z if blk.base_z is not None else gb.ground_z(blk.cx, blk.cy)
                mz = round(bz + prof.maintenance_z_m, 2)
                hy = blk.depth_m * 0.5
                mx, my = _l2w(0.0, -hy * 0.72, blk.cx, blk.cy, blk.yaw_deg)
                mnode = gb.get_or_create_node(
                    mx, my, mz,
                    layer=LAYER_MAINTENANCE, kind="service_catwalk_landing",
                    district=blk.district, block_id=blk.block_id,
                    tags=("maintenance", "service_catwalk", "rear_service_lane"),
                    snap_xy=3.0, snap_z=1.5,
                )
                maint_node_by_block[blk.block_id] = mnode

                g_anc = _ground_anchor_for_block(blk)
                far_m = all(math.hypot(mx - vx, my - vy) >= preset.min_vertical_maint_spacing_m for vx, vy in maint_vert_pts)
                if g_anc is not None and (far_m or (len(maint_vert_pts) < 2 and bi == len(selected_m) - 1)):
                    maint_vert_pts.append((mx, my))
                    gb.add_vertical_connector(
                        g_anc, mnode,
                        kind="service_stair", yaw_deg=blk.yaw_deg,
                        district=blk.district, block_id=blk.block_id,
                        asset_id="mkvm_narrow_alley_stair_flight_4m",
                    )
                    if is_ind and blk.block_id in block_sky_nodes and (len(maint_vert_pts) % 2 == 1):
                        gb.add_vertical_connector(
                            mnode, block_sky_nodes[blk.block_id],
                            kind="service_stair", yaw_deg=(blk.yaw_deg + 90.0) % 360.0,
                            district=blk.district, block_id=blk.block_id,
                            asset_id="mkvm_narrow_alley_stair_flight_4m",
                        )

            # Linear/tree rear service catwalk spines + sparse loop closure
            m_edges: set[tuple[str, str]] = set()
            m_vis: set[str] = set()
            for mb in selected_m:
                if mb.block_id in m_vis:
                    continue
                qm = deque([mb.block_id])
                m_vis.add(mb.block_id)
                while qm:
                    u_bid = qm.popleft()
                    for v_bid, _ in block_neighbors.get(u_bid, ()):
                        if v_bid not in selected_m_ids or v_bid in m_vis:
                            continue
                        m_vis.add(v_bid)
                        qm.append(v_bid)
                        m_edges.add((min(u_bid, v_bid), max(u_bid, v_bid)))
            for blk in selected_m:
                for nb_id, _ in block_neighbors.get(blk.block_id, ()):
                    if nb_id not in selected_m_ids:
                        continue
                    pair = (min(blk.block_id, nb_id), max(blk.block_id, nb_id))
                    if pair not in m_edges and gb.rng.random() <= 0.22:
                        m_edges.add(pair)
            for a_bid, b_bid in sorted(m_edges):
                gb.connect(
                    maint_node_by_block[a_bid], maint_node_by_block[b_bid],
                    layer=LAYER_MAINTENANCE, kind="pipe_run_service_bridge",
                    width_m=2.4, district=block_by_id[a_bid].district, covered=False,
                    asset_hint="mkvm_open_mezzanine_catwalk_6m",
                    tags=("maintenance", "interblock_catwalk"),
                )

    # -----------------------------------------------------------------------
    # PASS 6 — COMPOSED MULTI-LEVEL VERTICAL TRANSIT INTERCHANGES (`L+2_skytransit`)
    # -----------------------------------------------------------------------
    hub_clusters: list[dict[str, Any]] = []
    for tline in transit_lines:
        if tline.mode == "subway" and not prof.allow_subsurface:
            continue
        if tline.mode == "street_tram" and not prof.allow_street_tram:
            continue
        if tline.mode == "skytransit_maglev" and not prof.allow_skytransit:
            continue
        if len(tline.points) < 2:
            continue

        t_layer = (
            LAYER_SUBSURFACE
            if tline.mode == "subway"
            else (LAYER_GROUND if tline.mode == "street_tram" else LAYER_SKYTRANSIT)
        )
        t_asset = (
            "cdi2_interior_underground_tram_station_24m"
            if tline.mode == "subway"
            else ("mktr_street_tram_articulated_car_12m" if tline.mode == "street_tram" else "mktr_elevated_magrail_track_beam_16m")
        )
        prev_tn: PathNode | None = None
        n_pts = len(tline.points)
        norm_hub_idxs = {(i if i >= 0 else n_pts + i) for i in tline.hub_indices}

        for idx, (tx, ty) in enumerate(tline.points):
            tz = round(gb.ground_z(tx, ty) + tline.elevation_z, 2)
            tn = gb.get_or_create_node(
                tx, ty, tz,
                layer=t_layer, kind=f"{tline.mode}_station" if idx in norm_hub_idxs else f"{tline.mode}_guideway",
                district=tline.district,
                tags=("transit", tline.mode), snap_xy=5.0, snap_z=2.5,
            )
            if prev_tn is not None:
                gb.connect(
                    prev_tn, tn,
                    layer=t_layer, kind=f"{tline.mode}_corridor",
                    width_m=4.2 if tline.mode == "skytransit_maglev" else 6.0,
                    district=tline.district,
                    covered=(tline.mode == "subway"),
                    asset_hint=t_asset,
                    tags=("transit_line", tline.line_id, tline.mode),
                )
            prev_tn = tn

            if idx in norm_hub_idxs:
                matched = None
                for hc in hub_clusters:
                    if math.hypot(hc["x"] - tx, hc["y"] - ty) <= 28.0:
                        matched = hc
                        break
                if matched is None:
                    matched = {
                        "x": tx,
                        "y": ty,
                        "ground_z": gb.ground_z(tx, ty),
                        "district": tline.district,
                        "nodes": {},
                    }
                    hub_clusters.append(matched)
                matched["nodes"][t_layer] = tn

    link_k = max(1, preset.transit_hub_link_k)
    for hi, hc in enumerate(hub_clusters):
        hx, hy, gz = hc["x"], hc["y"], hc["ground_z"]
        layer_nodes: dict[str, PathNode] = dict(hc["nodes"])

        if LAYER_GROUND not in layer_nodes:
            layer_nodes[LAYER_GROUND] = gb.get_or_create_node(
                hx, hy, gz,
                layer=LAYER_GROUND, kind="transit_hub_concourse",
                district=hc["district"], tags=("transit_hub",), snap_xy=8.0, snap_z=2.2,
            )
        g_hub_node = layer_nodes[LAYER_GROUND]
        adj_h = gb.graph.adjacency()
        # Only add street dock links when the transit node isn't ALREADY docked into an avenue intersection!
        if len(adj_h.get(g_hub_node.node_id, ())) < 2:
            for nearest_g in _k_nearest_nodes_on_layer(gb.graph, LAYER_GROUND, hx, hy, k=link_k, exclude_id=g_hub_node.node_id):
                if math.hypot(nearest_g.x - hx, nearest_g.y - hy) <= 65.0:
                    gb.connect(g_hub_node, nearest_g, layer=LAYER_GROUND, kind="transit_plaza_link", width_m=6.0, district=hc["district"], tags=("transit_hub_link",))

        if prof.allow_raised_skypath:
            near_skys = _k_nearest_nodes_on_layer(gb.graph, LAYER_SKYPATH, hx, hy, k=max(1, link_k))
            if near_skys and math.hypot(near_skys[0].x - hx, near_skys[0].y - hy) <= 70.0:
                sky_node = gb.get_or_create_node(
                    hx, hy, round(gz + prof.skypath_z_m, 2),
                    layer=LAYER_SKYPATH, kind="transit_skypath_mezzanine",
                    district=hc["district"], tags=("transit_hub", "raised_skypath"),
                    snap_xy=14.0, snap_z=2.5,
                )
                layer_nodes[LAYER_SKYPATH] = sky_node
                for nb_sky in near_skys[:1]:
                    if nb_sky.node_id != sky_node.node_id and math.hypot(nb_sky.x - hx, nb_sky.y - hy) <= 70.0:
                        gb.connect(
                            sky_node, nb_sky,
                            layer=LAYER_SKYPATH, kind="enclosed_skybridge",
                            width_m=4.6, district=hc["district"], covered=True,
                            asset_hint="mkvm_enclosed_glass_skybridge_8m",
                            tags=("continuous_skypath", "transit_skybridge"),
                        )

        if prof.allow_subsurface:
            if LAYER_SUBSURFACE not in layer_nodes:
                near_subs = _k_nearest_nodes_on_layer(gb.graph, LAYER_SUBSURFACE, hx, hy, k=1)
                if near_subs and math.hypot(near_subs[0].x - hx, near_subs[0].y - hy) <= 55.0:
                    sub_hub = gb.get_or_create_node(
                        hx, hy, round(gz + prof.subsurface_z_m, 2),
                        layer=LAYER_SUBSURFACE, kind="subway_transfer_concourse",
                        district=hc["district"], tags=("transit_hub", "subsurface"),
                        snap_xy=12.0, snap_z=2.5,
                    )
                    layer_nodes[LAYER_SUBSURFACE] = sub_hub
                    gb.connect(
                        sub_hub, near_subs[0],
                        layer=LAYER_SUBSURFACE, kind="pedestrian_underpass_tunnel",
                        width_m=6.4, district=hc["district"], covered=True,
                        asset_hint="mkvm_pedestrian_underpass_arch_rib_8m",
                        tags=("subsurface", "transit_underpass"),
                    )
            else:
                sub_hub = layer_nodes[LAYER_SUBSURFACE]
                if len(gb.graph.adjacency().get(sub_hub.node_id, ())) < 3:
                    for nb_sub in _k_nearest_nodes_on_layer(gb.graph, LAYER_SUBSURFACE, hx, hy, k=1, exclude_id=sub_hub.node_id):
                        if math.hypot(nb_sub.x - hx, nb_sub.y - hy) <= 68.0:
                            gb.connect(
                                sub_hub, nb_sub,
                                layer=LAYER_SUBSURFACE, kind="pedestrian_underpass_tunnel",
                                width_m=6.4, district=hc["district"], covered=True,
                                asset_hint="mkvm_pedestrian_underpass_arch_rib_8m",
                                tags=("subsurface", "transit_underpass"),
                            )

        # Stack clean single vertical spine bottom -> top inside the Transit Interchange!
        ordered = sorted(layer_nodes.items(), key=lambda kv: kv[1].z)
        conn_ids: list[str] = []
        for (la, na), (lb, nb) in zip(ordered[:-1], ordered[1:]):
            if abs(nb.z - na.z) < 1.2:
                continue
            if la == LAYER_SUBSURFACE:
                vc_kind = "escalator_descent" if prof.allow_escalators else "stair_cascade"
                vc_asset = "mktr_station_escalator_bank_8m" if prof.allow_escalators else "gw_concrete_grand_stairs_8m"
            elif lb == LAYER_SKYTRANSIT:
                vc_kind = "glass_lift" if prof.allow_glass_lifts else "escalator_bank"
                vc_asset = "mkvm_exterior_glass_lift_shaft_12m" if prof.allow_glass_lifts else "mktr_station_escalator_bank_8m"
            else:
                vc_kind = "escalator_bank" if prof.allow_escalators else "stair_cascade"
                vc_asset = "mktr_station_escalator_bank_8m" if prof.allow_escalators else "mkvm_narrow_alley_stair_flight_4m"
            vc = gb.add_vertical_connector(
                na, nb, kind=vc_kind, yaw_deg=0.0,
                district=hc["district"], asset_id=vc_asset,
            )
            conn_ids.append(vc.connector_id)

        hid = f"hub_{hi + 1:02d}"
        gb.graph.transit_hubs[hid] = TransitHubNode(
            hub_id=hid,
            name=f"Transit Interchange {hi + 1:02d}",
            x=round(hx, 2),
            y=round(hy, 2),
            ground_z=gz,
            district=hc["district"],
            layers_served=tuple(l for l, _ in ordered),
            node_ids_by_layer={l: n.node_id for l, n in ordered},
            connector_ids=tuple(conn_ids),
            yaw_deg=0.0,
        )

    # -----------------------------------------------------------------------
    # PASS 7 — ANTI-DEAD-END LOOP CLOSURE & 3D GIANT-COMPONENT STITCHING
    #          (ZERO artificial degree-2 bend promotion!)
    # -----------------------------------------------------------------------
    _close_dead_ends_and_stitch_components(gb, promote_deg2=preset.promote_deg2_bends)
    return gb.graph


def generate_city_pathway_graph(
    blocks: list[CityBlockSpec],
    avenues: list[AvenueSpec],
    transit_lines: list[TransitLineSpec],
    terrain_fn: Callable[[float, float], float] | None = None,
    profile: str | PathwayProfile = "metropolis_4layer",
    seed: int = 202612,
    density: str | DensityPreset = "balanced",
) -> PathwayGraph:
    """Procedurally weaves a complete 3D multi-layer walkable pathway graph across a city.

    Supports `density` presets:
      - `"balanced"` (default): Realistic Hong Kong / Tokyo / Chongqing / Andor Coruscant
        architectural pacing (`42–58 m` urban decision spacing, avg degree `2.85–3.35`,
        `22–38%` 4-way+ hubs, `< 6%` dead-ends, continuous multi-block raised skypathways,
        and ZERO rusty maintenance catwalks on bright civic/capitol plazas!).
      - `"sparse"`: Quiet outer-district pacing.
      - `"dense"`: Legacy V9 ultra-dense high-branching labyrinth.
    """
    prof = get_pathway_profile(profile)
    preset = get_density_preset(density)
    tfn = terrain_fn or (lambda _x, _y: 0.0)
    if not preset.use_legacy_dense_maze:
        return _generate_balanced_city_pathway_graph(
            blocks, avenues, transit_lines, prof, preset, tfn, seed,
        )
    gb = _GraphBuilder(prof, tfn, seed)
    gb.graph.blocks = list(blocks)
    gb.graph.avenues = list(avenues)
    gb.graph.transit_lines = list(transit_lines)
    gb.graph.metadata = {
        "seed": seed,
        "profile_id": prof.profile_id,
        "density_preset": preset.preset_id,
        "block_count": len(blocks),
        "avenue_count": len(avenues),
        "transit_line_count": len(transit_lines),
    }

    block_by_id = {b.block_id: b for b in blocks}
    block_neighbors = _find_block_neighbors(blocks)

    # -----------------------------------------------------------------------
    # PASS 1 — GROUND AVENUES, PROMENADES & STREET-TRAM BOULEVARDS (`L0_ground`)
    # -----------------------------------------------------------------------
    avenue_nodes: list[PathNode] = []
    for ave in avenues:
        if len(ave.points) < 2:
            continue
        prev_n: PathNode | None = None
        for idx, (ax, ay) in enumerate(ave.points):
            az = gb.ground_z(ax, ay)
            kind = "tram_promenade_node" if (ave.has_tram and prof.allow_street_tram) else "promenade_junction"
            tags = ("avenue", "tram_corridor") if (ave.has_tram and prof.allow_street_tram) else ("avenue",)
            cur_n = gb.get_or_create_node(
                ax, ay, az,
                layer=LAYER_GROUND, kind=kind, district=ave.district,
                tags=tags, snap_xy=4.0, snap_z=2.0,
            )
            avenue_nodes.append(cur_n)
            if prev_n is not None:
                # Insert intermediate frontage nodes every ~22 m so staggered alleys, arcades & underpass stairs dock densely!
                seg_len = math.hypot(cur_n.x - prev_n.x, cur_n.y - prev_n.y)
                sub = max(1, int(round(seg_len / 22.0)))
                last = prev_n
                for s in range(1, sub):
                    t = s / sub
                    mx = prev_n.x + t * (cur_n.x - prev_n.x)
                    my = prev_n.y + t * (cur_n.y - prev_n.y)
                    mz = gb.ground_z(mx, my)
                    mn = gb.get_or_create_node(
                        mx, my, mz,
                        layer=LAYER_GROUND, kind="promenade_frontage",
                        district=ave.district, tags=tags, snap_xy=3.5, snap_z=2.0,
                    )
                    avenue_nodes.append(mn)
                    ekind = "tram_boulevard" if (ave.has_tram and prof.allow_street_tram) else "pedestrian_promenade"
                    gb.connect(
                        last, mn,
                        layer=LAYER_GROUND, kind=ekind,
                        width_m=ave.width_m, district=ave.district,
                        asset_hint="mkvm_tram_overhead_catenary_arch_10m" if ekind == "tram_boulevard" else "mkst_pedestrian_overhead_wayfinding_arch_8m",
                        tags=tags,
                    )
                    last = mn
                ekind = "tram_boulevard" if (ave.has_tram and prof.allow_street_tram) else "pedestrian_promenade"
                gb.connect(
                    last, cur_n,
                    layer=LAYER_GROUND, kind=ekind,
                    width_m=ave.width_m, district=ave.district,
                    asset_hint="mkvm_tram_overhead_catenary_arch_10m" if ekind == "tram_boulevard" else "mkst_pedestrian_overhead_wayfinding_arch_8m",
                    tags=tags,
                )
            prev_n = cur_n

    # Deduplicate avenue_nodes list by node_id while preserving deterministic order
    _seen_ave: set[str] = set()
    _dedup_ave: list[PathNode] = []
    for an in avenue_nodes:
        if an.node_id not in _seen_ave:
            _seen_ave.add(an.node_id)
            _dedup_ave.append(an)
    avenue_nodes = _dedup_ave

    # -----------------------------------------------------------------------
    # PASS 2 — HIGH-BRANCHING DOG-LEG BACK-ALLEYS, MID-BLOCK CROSS-CUTS,
    #          STAGGERED ALLEY JOGS, ARCADES & COURTYARDS (`L0_ground`)
    # -----------------------------------------------------------------------
    block_ground_hubs: dict[str, PathNode] = {}
    block_edge_portals: dict[str, dict[str, PathNode]] = {}
    block_quad_nodes: dict[str, dict[str, PathNode]] = {}
    block_secondary_mouths: dict[str, list[PathNode]] = {}

    for bi, blk in enumerate(blocks):
        bz = blk.base_z if blk.base_z is not None else gb.ground_z(blk.cx, blk.cy)
        hx = blk.width_m * 0.5
        hy = blk.depth_m * 0.5
        # Portal nodes sitting cleanly on all 4 block perimeters (N, S, E, W)
        # Offset deterministically to create authentic non-grid medina/dog-leg weaving!
        dog_lo, dog_hi = prof.dogleg_offset_range_m
        jog_x = gb.rng.uniform(dog_lo, dog_hi) * (1.0 if (bi % 2 == 0) else -1.0)
        jog_y = gb.rng.uniform(dog_lo, dog_hi) * (1.0 if ((blk.row + blk.col) % 2 == 0) else -1.0)

        portals: dict[str, PathNode] = {}
        for pname, (lx, ly) in (
            ("W", (-hx, -jog_y * 0.45)),
            ("E", (+hx, +jog_y * 0.45)),
            ("S", (-jog_x * 0.45, -hy)),
            ("N", (+jog_x * 0.45, +hy)),
        ):
            wx, wy = _l2w(lx, ly, blk.cx, blk.cy, blk.yaw_deg)
            wz = gb.ground_z(wx, wy)
            portals[pname] = gb.get_or_create_node(
                wx, wy, wz,
                layer=LAYER_GROUND, kind="alley_portal",
                district=blk.district, block_id=blk.block_id,
                tags=("alley_mouth", f"side_{pname}"), snap_xy=3.0, snap_z=1.8,
            )
        block_edge_portals[blk.block_id] = portals

        # Central pocket courtyard / bazaar square node inside the block
        cx_c, cy_c = _l2w(jog_x * 0.22, jog_y * 0.22, blk.cx, blk.cy, blk.yaw_deg)
        cz_c = gb.ground_z(cx_c, cy_c)
        center_kind = "plaza_court" if blk.is_plaza else ("bazaar_court" if prof.profile_id == "frontier_lowtech" else "courtyard_hub")
        c_node = gb.get_or_create_node(
            cx_c, cy_c, cz_c,
            layer=LAYER_GROUND, kind=center_kind,
            district=blk.district, block_id=blk.block_id,
            tags=("courtyard", "sightline_landmark", "maze_hub"), snap_xy=2.5, snap_z=1.6,
        )
        block_ground_hubs[blk.block_id] = c_node

        # A) Four Inner Quadrant Maze Decision Nodes (`k_w, k_e, k_s, k_n`) spaced ~13–19 m apart!
        #    Creates genuine mid-block cross-cuts, zig-zag staggered alley jogs & under-building archways!
        alley_w = round(gb.rng.uniform(*prof.alley_width_range_m), 2)
        arcade_w = round(alley_w + 0.65, 2)
        quad_coords = {
            "W": (-hx * 0.46, +jog_y * 0.62),
            "E": (+hx * 0.46, -jog_y * 0.62),
            "S": (-jog_x * 0.56, -hy * 0.46),
            "N": (+jog_x * 0.56, +hy * 0.46),
        }
        quads: dict[str, PathNode] = {}
        for qk, (qlx, qly) in quad_coords.items():
            qx, qy = _l2w(qlx, qly, blk.cx, blk.cy, blk.yaw_deg)
            q_kind = "alley_fork" if qk in ("W", "E") else "arcade_junction"
            quads[qk] = gb.get_or_create_node(
                qx, qy, gb.ground_z(qx, qy),
                layer=LAYER_GROUND, kind=q_kind,
                district=blk.district, block_id=blk.block_id,
                tags=("dogleg_bend", "narrow_alley", "maze_fork"), snap_xy=2.0, snap_z=1.5,
            )
        block_quad_nodes[blk.block_id] = quads

        alley_asset = (
            "fs_awning_canopy_4m"
            if prof.profile_id == "frontier_lowtech"
            else ("mku_overhead_cable_festoon_6m" if blk.style == "foundry" else "mkvm_alley_overhead_lantern_span_6m")
        )
        arcade_kind = "market_bazaar_lane" if (blk.is_plaza or prof.profile_id == "frontier_lowtech") else "covered_arcade"
        arcade_asset = "sh2_multilayer_catenary_canopy_8m" if prof.profile_id == "frontier_lowtech" else "cdi3_skybridge_arcade_galleria_28m"

        # Winding E-W dog-leg back-alley (`W -> k_w -> c_node -> k_e -> E`)
        gb.connect(portals["W"], quads["W"], layer=LAYER_GROUND, kind="dogleg_alley", width_m=alley_w, district=blk.district, asset_hint=alley_asset, tags=("narrow_alley", "dogleg"))
        gb.connect(quads["W"], c_node, layer=LAYER_GROUND, kind="dogleg_alley", width_m=alley_w, district=blk.district, asset_hint=alley_asset, tags=("narrow_alley", "dogleg"))
        gb.connect(c_node, quads["E"], layer=LAYER_GROUND, kind="dogleg_alley", width_m=alley_w, district=blk.district, asset_hint=alley_asset, tags=("narrow_alley", "dogleg"))
        gb.connect(quads["E"], portals["E"], layer=LAYER_GROUND, kind="dogleg_alley", width_m=alley_w, district=blk.district, asset_hint=alley_asset, tags=("narrow_alley", "dogleg"))

        # Perpendicular N-S covered under-building arcade / shaded bazaar lane (`S -> k_s -> c_node -> k_n -> N`)
        gb.connect(portals["S"], quads["S"], layer=LAYER_GROUND, kind=arcade_kind, width_m=arcade_w, district=blk.district, covered=True, asset_hint=arcade_asset, tags=("arcade_cutthrough", "covered"))
        gb.connect(quads["S"], c_node, layer=LAYER_GROUND, kind=arcade_kind, width_m=arcade_w, district=blk.district, covered=True, asset_hint=arcade_asset, tags=("arcade_cutthrough", "covered"))
        gb.connect(c_node, quads["N"], layer=LAYER_GROUND, kind=arcade_kind, width_m=arcade_w, district=blk.district, covered=True, asset_hint=arcade_asset, tags=("arcade_cutthrough", "covered"))
        gb.connect(quads["N"], portals["N"], layer=LAYER_GROUND, kind=arcade_kind, width_m=arcade_w, district=blk.district, covered=True, asset_hint=arcade_asset, tags=("arcade_cutthrough", "covered"))

        # B) Mid-Block Cross-Cut Ring & Under-Building Archways connecting all 4 inner quadrant forks!
        cross_cut_specs = (
            ("W", "S", "covered_archway_cut", True, "under_building_archway"),
            ("S", "E", "staggered_alley_jog", False, "dogleg_crosscut"),
            ("E", "N", "courtyard_cutthrough", True, "under_building_archway"),
            ("N", "W", "market_cross_alley", False, "bazaar_crosscut"),
        )
        for qa, qb, ck, is_cov, ctag in cross_cut_specs:
            gb.connect(
                quads[qa], quads[qb],
                layer=LAYER_GROUND, kind=ck,
                width_m=round(max(2.2, alley_w - 0.25), 2),
                district=blk.district, covered=is_cov,
                asset_hint=arcade_asset if is_cov else alley_asset,
                tags=("narrow_alley", "midblock_crosscut", ctag),
            )

        # C) Two Staggered Secondary Perimeter Alley Mouths (alternating NW/SE vs NE/SW per block!)
        #    Gives every avenue & back-street frequent unexpected side-alley T-junctions & archways!
        alt_diag = ((blk.row + blk.col) % 2 == 0)
        sec_defs = (
            ((-hx * 0.62, +hy), ("W", "N")) if alt_diag else ((+hx * 0.62, +hy), ("E", "N")),
            ((+hx * 0.62, -hy), ("E", "S")) if alt_diag else ((-hx * 0.62, -hy), ("W", "S")),
        )
        sec_nodes: list[PathNode] = []
        for (slx, sly), (qa, qb) in sec_defs:
            sx, sy = _l2w(slx, sly, blk.cx, blk.cy, blk.yaw_deg)
            sn = gb.get_or_create_node(
                sx, sy, gb.ground_z(sx, sy),
                layer=LAYER_GROUND, kind="staggered_alley_mouth",
                district=blk.district, block_id=blk.block_id,
                tags=("alley_mouth", "staggered_crosscut"), snap_xy=2.8, snap_z=1.8,
            )
            sec_nodes.append(sn)
            gb.connect(sn, quads[qa], layer=LAYER_GROUND, kind="staggered_alley_jog", width_m=round(alley_w, 2), district=blk.district, covered=False, asset_hint=alley_asset, tags=("narrow_alley", "staggered_crosscut"))
            gb.connect(sn, quads[qb], layer=LAYER_GROUND, kind="covered_archway_cut", width_m=round(alley_w, 2), district=blk.district, covered=True, asset_hint=arcade_asset, tags=("arcade_cutthrough", "covered"))
        block_secondary_mouths[blk.block_id] = sec_nodes

        # D) Connect ALL block perimeter portals (primary + staggered secondary) directly to nearest avenue nodes!
        for pnode in list(portals.values()) + sec_nodes:
            if not avenue_nodes:
                continue
            ave_cands = sorted(
                ((math.hypot(an.x - pnode.x, an.y - pnode.y), an) for an in avenue_nodes),
                key=lambda t: t[0],
            )
            best_d, best_ave = ave_cands[0]
            if best_d <= max(blk.width_m, blk.depth_m) * 0.85:
                dz = abs(best_ave.z - pnode.z)
                ekind = "stepped_alley_stair" if dz >= 1.5 else "courtyard_shortcut"
                gb.connect(
                    pnode, best_ave,
                    layer=LAYER_GROUND, kind=ekind,
                    width_m=round(alley_w + 0.4, 2), district=blk.district,
                    asset_hint="mkvm_narrow_alley_stair_flight_4m" if dz >= 1.5 else "mkvm_holo_alley_directory_wall_3m",
                    tags=("avenue_alley_link",),
                )

    # Inter-block direct narrow alley & staggered zig-zag cross-alley links across adjacent blocks!
    seen_blk_pairs: set[tuple[str, str]] = set()
    for blk in blocks:
        for nb_id, _dist in block_neighbors.get(blk.block_id, ()):
            pair = (min(blk.block_id, nb_id), max(blk.block_id, nb_id))
            if pair in seen_blk_pairs:
                continue
            seen_blk_pairs.add(pair)
            nb = block_by_id[nb_id]
            dx, dy = nb.cx - blk.cx, nb.cy - blk.cy
            if abs(dx) >= abs(dy):
                pa = block_edge_portals[blk.block_id]["E" if dx > 0 else "W"]
                pb = block_edge_portals[nb_id]["W" if dx > 0 else "E"]
            else:
                pa = block_edge_portals[blk.block_id]["N" if dy > 0 else "S"]
                pb = block_edge_portals[nb_id]["S" if dy > 0 else "N"]
            dz = abs(pb.z - pa.z)
            gb.connect(
                pa, pb,
                layer=LAYER_GROUND,
                kind="stepped_terrace_link" if dz >= 1.6 else "alley_crossing",
                width_m=3.4,
                district=blk.district,
                asset_hint="mkvm_narrow_alley_stair_flight_4m" if dz >= 1.6 else "mkst_recessed_trench_drain_grate_4m",
                tags=("interblock_braid",),
            )
            # Also weave a staggered secondary cross-alley link between close secondary mouths / portals across the street!
            best_sec: tuple[float, PathNode, PathNode] | None = None
            for sa in block_secondary_mouths.get(blk.block_id, ()):
                for sb in list(block_secondary_mouths.get(nb_id, ())) + list(block_edge_portals[nb_id].values()):
                    if sa.node_id == pa.node_id and sb.node_id == pb.node_id:
                        continue
                    sd = math.hypot(sb.x - sa.x, sb.y - sa.y)
                    if sd <= max(blk.width_m, blk.depth_m) * 0.72:
                        if best_sec is None or sd < best_sec[0]:
                            best_sec = (sd, sa, sb)
            if best_sec is not None:
                _, sa, sb = best_sec
                gb.connect(
                    sa, sb,
                    layer=LAYER_GROUND,
                    kind="staggered_cross_alley",
                    width_m=3.0,
                    district=blk.district,
                    asset_hint="mkvm_alley_overhead_lantern_span_6m" if prof.profile_id != "frontier_lowtech" else "fs_awning_canopy_4m",
                    tags=("interblock_braid", "staggered_crosscut"),
                )

    # Hook any remaining degree-<=2 avenue frontage nodes directly into the closest alley portal/mouth!
    if avenue_nodes and blocks:
        adj_l0 = gb.graph.adjacency()
        all_mouths = [
            n for blk in blocks
            for n in (list(block_edge_portals[blk.block_id].values()) + block_secondary_mouths.get(blk.block_id, []))
        ]
        for an in avenue_nodes:
            if len(adj_l0.get(an.node_id, ())) >= 3:
                continue
            nearest = sorted(
                ((math.hypot(m.x - an.x, m.y - an.y), m) for m in all_mouths),
                key=lambda t: t[0],
            )
            for md, mn in nearest[:2]:
                if md <= 36.0:
                    gb.connect(
                        an, mn,
                        layer=LAYER_GROUND,
                        kind="under_building_archway",
                        width_m=3.2,
                        district=mn.district or an.district,
                        covered=True,
                        asset_hint="mkvm_holo_alley_directory_wall_3m" if prof.profile_id != "frontier_lowtech" else "fs_awning_canopy_4m",
                        tags=("avenue_alley_link", "under_building_archway"),
                    )
                    if len(gb.graph.adjacency().get(an.node_id, ())) >= 3:
                        break

    # -----------------------------------------------------------------------
    # PASS 3 — HIGH-BRANCHING CONTINUOUS MULTI-BLOCK RAISED SKYPATHWAY WEBS
    #          (`L+1_skypath`) & LOW-TECH ADOBE ROOFTOP TERRACE LABYRINTHS
    # -----------------------------------------------------------------------
    block_sky_nodes: dict[str, PathNode] = {}
    block_sky_galleries: dict[str, tuple[PathNode, PathNode]] = {}
    block_upper_sky_nodes: dict[str, PathNode] = {}
    block_rooftop_nodes: dict[str, PathNode] = {}
    block_rooftop_pairs: dict[str, tuple[PathNode, PathNode]] = {}

    if prof.allow_raised_skypath and blocks:
        # Place a 3-node elevated skypath fork triangle per block (~16-24 m spacing) overlooking the alley canyon!
        for bi, blk in enumerate(blocks):
            bz = blk.base_z if blk.base_z is not None else gb.ground_z(blk.cx, blk.cy)
            sky_z = round(bz + prof.skypath_z_m, 2)
            off_x = (blk.width_m * 0.25) * (-1.0 if blk.col % 2 == 0 else 1.0)
            off_y = (blk.depth_m * 0.25) * (-1.0 if blk.row % 2 == 0 else 1.0)
            sx, sy = _l2w(off_x, off_y, blk.cx, blk.cy, blk.yaw_deg)
            sk_kind = "skypath_plaza_deck" if blk.is_plaza else "skypath_gallery_hub"
            snode = gb.get_or_create_node(
                sx, sy, sky_z,
                layer=LAYER_SKYPATH, kind=sk_kind,
                district=blk.district, block_id=blk.block_id,
                tags=("raised_skypath", "upper_gallery", "maze_fork"), snap_xy=3.0, snap_z=2.0,
            )
            block_sky_nodes[blk.block_id] = snode

            # Two cantilevered 2nd-story gallery terrace forks wrapping opposing flanks of the block!
            gax, gay = _l2w(-off_x * 0.90, off_y, blk.cx, blk.cy, blk.yaw_deg)
            gbx, gby = _l2w(off_x, -off_y * 0.90, blk.cx, blk.cy, blk.yaw_deg)
            gnode_a = gb.get_or_create_node(
                gax, gay, sky_z,
                layer=LAYER_SKYPATH, kind="cantilever_gallery_fork",
                district=blk.district, block_id=blk.block_id,
                tags=("raised_skypath", "cantilever_gallery", "maze_fork"), snap_xy=3.0, snap_z=2.0,
            )
            gnode_b = gb.get_or_create_node(
                gbx, gby, sky_z,
                layer=LAYER_SKYPATH, kind="cantilever_gallery_fork",
                district=blk.district, block_id=blk.block_id,
                tags=("raised_skypath", "cantilever_gallery", "maze_fork"), snap_xy=3.0, snap_z=2.0,
            )
            block_sky_galleries[blk.block_id] = (gnode_a, gnode_b)

            # Elevated courtyard sky-triangle (Y-fork + diagonal skybridge slicing right over the alley courtyard!)
            gb.connect(
                snode, gnode_a,
                layer=LAYER_SKYPATH, kind="upper_gallery_promenade",
                width_m=4.2, district=blk.district, covered=False,
                asset_hint="mkvm_cantilever_balcony_rail_planter_4m",
                tags=("continuous_skypath", "cantilever_gallery"),
            )
            gb.connect(
                snode, gnode_b,
                layer=LAYER_SKYPATH, kind="upper_gallery_promenade",
                width_m=4.2, district=blk.district, covered=False,
                asset_hint="mkvm_cantilever_balcony_rail_planter_4m",
                tags=("continuous_skypath", "cantilever_gallery"),
            )
            gb.connect(
                gnode_a, gnode_b,
                layer=LAYER_SKYPATH, kind="courtyard_sky_overpass",
                width_m=3.8, district=blk.district, covered=(prof.culture in ("concord_civic", "corporate_core") and bi % 2 == 0),
                asset_hint="mkvm_enclosed_glass_skybridge_8m" if (bi % 2 == 0) else "mkvm_open_mezzanine_catwalk_6m",
                tags=("continuous_skypath", "courtyard_overpass"),
            )

            # Primary vertical access linking `snode` down to ground courtyard & nearest alley fork
            g_hub = block_ground_hubs[blk.block_id]
            vx, vy = _l2w(off_x * 0.65, off_y * 0.55, blk.cx, blk.cy, blk.yaw_deg)
            vz = gb.ground_z(vx, vy)
            v_bot = gb.get_or_create_node(
                vx, vy, vz,
                layer=LAYER_GROUND, kind="vertical_access_base",
                district=blk.district, block_id=blk.block_id,
                tags=("vertical_anchor", "maze_fork"), snap_xy=3.0, snap_z=1.8,
            )
            gb.connect(v_bot, g_hub, layer=LAYER_GROUND, kind="courtyard_shortcut", width_m=3.6, district=blk.district, tags=("vertical_feed",))
            # Also feed `v_bot` directly from the closest inner quadrant alley fork so v_bot itself is a 3+ way decision point!
            near_q = min(block_quad_nodes[blk.block_id].values(), key=lambda qn: math.hypot(qn.x - v_bot.x, qn.y - v_bot.y))
            gb.connect(v_bot, near_q, layer=LAYER_GROUND, kind="courtyard_shortcut", width_m=3.2, district=blk.district, tags=("vertical_feed",))

            if prof.allow_glass_lifts and (bi % 3 == 0 or blk.is_plaza):
                vc_kind, vc_asset = "glass_lift", "mkvm_exterior_glass_lift_shaft_12m"
            elif prof.allow_escalators and (bi % 3 == 1):
                vc_kind, vc_asset = "escalator_bank", "mktr_station_escalator_bank_8m"
            else:
                vc_kind, vc_asset = "stair_cascade", "mkvm_narrow_alley_stair_flight_4m"
            gb.add_vertical_connector(
                v_bot, snode,
                kind=vc_kind, yaw_deg=blk.yaw_deg,
                district=blk.district, block_id=blk.block_id, asset_id=vc_asset,
            )

            # Secondary alley stair directly linking gallery fork `gnode_a` down to opposite ground alley bend!
            q_opp = min(block_quad_nodes[blk.block_id].values(), key=lambda qn: math.hypot(qn.x - gnode_a.x, qn.y - gnode_a.y))
            gb.add_vertical_connector(
                q_opp, gnode_a,
                kind="stair_cascade", yaw_deg=(blk.yaw_deg + 90.0) % 360.0,
                district=blk.district, block_id=blk.block_id,
                asset_id="mkvm_narrow_alley_stair_flight_4m",
            )

        # Stitch CONTINUOUS high-branching multi-block skypathway chains & Y-fork loops across ALL neighbor borders!
        seen_sky_pairs: set[tuple[str, str]] = set()
        for blk in blocks:
            u_pool = [block_sky_nodes[blk.block_id], *block_sky_galleries[blk.block_id]]
            for nb_id, _d in block_neighbors.get(blk.block_id, ()):
                pair = (min(blk.block_id, nb_id), max(blk.block_id, nb_id))
                if pair in seen_sky_pairs:
                    continue
                seen_sky_pairs.add(pair)
                nb = block_by_id[nb_id]
                v_pool = [block_sky_nodes[nb_id], *block_sky_galleries[nb_id]]
                # Sort all node pairs across this avenue border by shortest clean skybridge span!
                cand_pairs = sorted(
                    ((math.hypot(va.x - ua.x, va.y - ua.y), ua, va) for ua in u_pool for va in v_pool),
                    key=lambda t: t[0],
                )
                # Always bridge the cleanest primary crossing, plus a 2nd staggered parallel crossing on ~78% of borders!
                used_u: set[str] = set()
                used_v: set[str] = set()
                bridges_wanted = 2 if (blk.is_plaza or nb.is_plaza or gb.rng.random() <= 0.78) else 1
                placed_b = 0
                for span_d, ua, va in cand_pairs:
                    if ua.node_id in used_u or va.node_id in used_v:
                        continue
                    if span_d > max(blk.width_m, blk.depth_m) * 1.45:
                        continue
                    used_u.add(ua.node_id)
                    used_v.add(va.node_id)
                    mx, my = 0.5 * (ua.x + va.x), 0.5 * (ua.y + va.y)
                    mz = round(0.5 * (ua.z + va.z), 2)
                    is_enclosed = (prof.culture in ("concord_civic", "corporate_core")) and ((blk.row + nb.col + placed_b) % 2 == 0)
                    gb.connect(
                        ua, va,
                        layer=LAYER_SKYPATH,
                        kind="enclosed_skybridge" if is_enclosed else "raised_skypathway",
                        width_m=4.3 if is_enclosed else 4.8,
                        midpoints=[(mx, my, mz)],
                        district=blk.district,
                        covered=is_enclosed,
                        asset_hint="mkvm_enclosed_glass_skybridge_8m" if is_enclosed else "urb_pedestrian_skywalk_24m",
                        tags=("continuous_skypath", "interblock_skybridge"),
                    )
                    placed_b += 1
                    if placed_b >= bridges_wanted:
                        break

        # Optional 2nd stacked upper skypathway tier (`high_density_vertical`)
        if prof.allow_upper_skypath_tier:
            for bi, blk in enumerate(blocks):
                if (blk.row + blk.col) % 2 == 0 or blk.is_plaza:
                    bz = blk.base_z if blk.base_z is not None else gb.ground_z(blk.cx, blk.cy)
                    uz = round(bz + prof.skypath_upper_z_m, 2)
                    ux, uy = _l2w(-blk.width_m * 0.16, -blk.depth_m * 0.16, blk.cx, blk.cy, blk.yaw_deg)
                    unode = gb.get_or_create_node(
                        ux, uy, uz,
                        layer=LAYER_SKYPATH, kind="upper_skypath_hub",
                        district=blk.district, block_id=blk.block_id,
                        tags=("raised_skypath", "tier2_skywalk", "maze_fork"), snap_xy=3.0, snap_z=2.0,
                    )
                    block_upper_sky_nodes[blk.block_id] = unode
                    gb.add_vertical_connector(
                        block_sky_nodes[blk.block_id], unode,
                        kind="glass_lift" if prof.allow_glass_lifts else "escalator_bank",
                        yaw_deg=blk.yaw_deg, district=blk.district, block_id=blk.block_id,
                        asset_id="mkvm_exterior_glass_lift_shaft_12m" if prof.allow_glass_lifts else "mktr_station_escalator_bank_8m",
                    )
                    gb.add_vertical_connector(
                        block_sky_galleries[blk.block_id][0], unode,
                        kind="stair_cascade",
                        yaw_deg=(blk.yaw_deg + 90.0) % 360.0, district=blk.district, block_id=blk.block_id,
                        asset_id="mkvm_narrow_alley_stair_flight_4m",
                    )
            upper_ids = list(block_upper_sky_nodes.keys())
            for a_id in upper_ids:
                ua = block_upper_sky_nodes[a_id]
                cands = sorted(
                    (
                        (math.hypot(block_upper_sky_nodes[b_id].x - ua.x, block_upper_sky_nodes[b_id].y - ua.y), block_upper_sky_nodes[b_id])
                        for b_id in upper_ids if b_id != a_id
                    ),
                    key=lambda t: t[0],
                )
                for ud, ub in cands[:3]:
                    if ud <= 118.0:
                        gb.connect(
                            ua, ub,
                            layer=LAYER_SKYPATH, kind="upper_skybridge_express",
                            width_m=4.3, district=ua.district, covered=True,
                            asset_hint="mkvm_enclosed_glass_skybridge_8m",
                            tags=("continuous_skypath", "tier2_skywalk"),
                        )

    # Rooftop sky-gardens (for metropolises) OR high-branching adobe rooftop trails (for `frontier_lowtech`)!
    if prof.allow_rooftop_trails and blocks:
        is_lowtech = (prof.profile_id == "frontier_lowtech")
        for bi, blk in enumerate(blocks):
            if not blk.has_rooftop_deck:
                continue
            bz = blk.base_z if blk.base_z is not None else gb.ground_z(blk.cx, blk.cy)
            rz = round(bz + prof.rooftop_trail_z_m, 2)
            rx, ry = _l2w(blk.width_m * 0.16, -blk.depth_m * 0.18, blk.cx, blk.cy, blk.yaw_deg)
            r_kind = "adobe_rooftop_terrace" if is_lowtech else "rooftop_sky_garden"
            rnode = gb.get_or_create_node(
                rx, ry, rz,
                layer=LAYER_SKYPATH if prof.allow_raised_skypath else LAYER_GROUND,
                kind=r_kind, district=blk.district, block_id=blk.block_id,
                tags=("rooftop_trail", "maze_fork"), snap_xy=3.0, snap_z=1.5,
            )
            block_rooftop_nodes[blk.block_id] = rnode

            if is_lowtech:
                # Second opposing mudbrick rooftop terrace per block so rooftop explorers get genuine Y-forks!
                r2x, r2y = _l2w(-blk.width_m * 0.18, blk.depth_m * 0.18, blk.cx, blk.cy, blk.yaw_deg)
                rnode2 = gb.get_or_create_node(
                    r2x, r2y, rz,
                    layer=LAYER_GROUND, kind="adobe_rooftop_terrace",
                    district=blk.district, block_id=blk.block_id,
                    tags=("rooftop_trail", "maze_fork"), snap_xy=3.0, snap_z=1.5,
                )
                block_rooftop_pairs[blk.block_id] = (rnode, rnode2)
                gb.connect(
                    rnode, rnode2,
                    layer=LAYER_GROUND, kind="adobe_rooftop_parapet_walk",
                    width_m=2.2, district=blk.district, covered=False,
                    asset_hint="fs_awning_canopy_4m", tags=("rooftop_trail",),
                )
                # Exterior masonry stairs dropping down into TWO different alley forks below!
                gb.add_vertical_connector(
                    block_ground_hubs[blk.block_id], rnode,
                    kind="masonry_stair", yaw_deg=blk.yaw_deg,
                    district=blk.district, block_id=blk.block_id,
                    asset_id="mkst_hillside_stair_railing_flight_4m",
                )
                gb.add_vertical_connector(
                    block_quad_nodes[blk.block_id]["W"], rnode2,
                    kind="masonry_stair", yaw_deg=(blk.yaw_deg + 90.0) % 360.0,
                    district=blk.district, block_id=blk.block_id,
                    asset_id="mkst_hillside_stair_railing_flight_4m",
                )
                gb.add_vertical_connector(
                    block_quad_nodes[blk.block_id]["E"], rnode,
                    kind="masonry_stair", yaw_deg=(blk.yaw_deg + 180.0) % 360.0,
                    district=blk.district, block_id=blk.block_id,
                    asset_id="mkst_hillside_stair_railing_flight_4m",
                )
            elif blk.block_id in block_sky_nodes:
                gb.add_vertical_connector(
                    block_sky_nodes[blk.block_id], rnode,
                    kind="stair_cascade", yaw_deg=blk.yaw_deg,
                    district=blk.district, block_id=blk.block_id,
                    asset_id="mkvm_narrow_alley_stair_flight_4m",
                )
                gb.add_vertical_connector(
                    block_sky_galleries[blk.block_id][1], rnode,
                    kind="stair_cascade", yaw_deg=(blk.yaw_deg + 90.0) % 360.0,
                    district=blk.district, block_id=blk.block_id,
                    asset_id="mkvm_narrow_alley_stair_flight_4m",
                )
            else:
                gb.add_vertical_connector(
                    block_ground_hubs[blk.block_id], rnode,
                    kind="masonry_stair", yaw_deg=blk.yaw_deg,
                    district=blk.district, block_id=blk.block_id,
                    asset_id="mkst_hillside_stair_railing_flight_4m",
                )

        # Connect neighboring rooftop terraces into dense branching rooftop trails!
        seen_rt: set[tuple[str, str]] = set()
        for blk in blocks:
            if blk.block_id not in block_rooftop_nodes:
                continue
            for nb_id, _d in block_neighbors.get(blk.block_id, ()):
                if nb_id not in block_rooftop_nodes:
                    continue
                pair = (min(blk.block_id, nb_id), max(blk.block_id, nb_id))
                if pair in seen_rt:
                    continue
                seen_rt.add(pair)
                if is_lowtech and blk.block_id in block_rooftop_pairs and nb_id in block_rooftop_pairs:
                    ra1, ra2 = block_rooftop_pairs[blk.block_id]
                    rb1, rb2 = block_rooftop_pairs[nb_id]
                    # Pick closest twin plank walks across adobe alleys!
                    c_rt = sorted(
                        ((math.hypot(xb.x - xa.x, xb.y - xa.y), xa, xb) for xa in (ra1, ra2) for xb in (rb1, rb2)),
                        key=lambda t: t[0],
                    )
                    used_r: set[str] = set()
                    for _, xa, xb in c_rt:
                        if xa.node_id in used_r or xb.node_id in used_r:
                            continue
                        used_r.add(xa.node_id)
                        used_r.add(xb.node_id)
                        gb.connect(
                            xa, xb,
                            layer=LAYER_GROUND, kind="adobe_rooftop_plank_walk",
                            width_m=2.2, district=blk.district, covered=False,
                            asset_hint="fs_awning_canopy_4m", tags=("rooftop_trail",),
                        )
                else:
                    ra, rb = block_rooftop_nodes[blk.block_id], block_rooftop_nodes[nb_id]
                    gb.connect(
                        ra, rb,
                        layer=LAYER_GROUND if is_lowtech else LAYER_SKYPATH,
                        kind="adobe_rooftop_plank_walk" if is_lowtech else "rooftop_garden_bridge",
                        width_m=2.2 if is_lowtech else 3.2,
                        district=blk.district, covered=False,
                        asset_hint="fs_awning_canopy_4m" if is_lowtech else "mkvm_rooftop_skygarden_pergola_6m",
                        tags=("rooftop_trail",),
                    )

    # -----------------------------------------------------------------------
    # PASS 4 — FORKED SUB-SURFACE METRO CONCOURSES, MID-CORRIDOR CROSS-CUTS
    #          & SPLIT-LEVEL SUNKEN LIGHTWELLS (`L-1_subsurface`)
    # -----------------------------------------------------------------------
    sub_nodes_by_block: dict[str, PathNode] = {}
    sub_mid_nodes: list[PathNode] = []
    if prof.allow_subsurface and blocks:
        sorted_blks = sorted(blocks, key=lambda b: (b.row, b.col))
        target_count = max(2, int(round(len(sorted_blks) * prof.subsurface_coverage)))
        selected_sub = [b for b in sorted_blks if b.is_plaza]
        for b in sorted_blks:
            if b not in selected_sub and len(selected_sub) < target_count:
                selected_sub.append(b)
        selected_sub_ids = {b.block_id for b in selected_sub}

        for bi, blk in enumerate(selected_sub):
            bz = blk.base_z if blk.base_z is not None else gb.ground_z(blk.cx, blk.cy)
            sub_z = round(bz + prof.subsurface_z_m, 2)
            sx, sy = _l2w(-blk.width_m * 0.14, blk.depth_m * 0.16, blk.cx, blk.cy, blk.yaw_deg)
            skind = "sunken_lightwell_concourse" if (blk.is_plaza or bi % 2 == 0) else "subsurface_underpass_hall"
            snode = gb.get_or_create_node(
                sx, sy, sub_z,
                layer=LAYER_SUBSURFACE, kind=skind,
                district=blk.district, block_id=blk.block_id,
                tags=("subsurface", "metro_concourse", "maze_fork"), snap_xy=3.5, snap_z=2.0,
            )
            sub_nodes_by_block[blk.block_id] = snode

            g_hub = block_ground_hubs[blk.block_id]
            q_side = block_quad_nodes[blk.block_id]["W" if bi % 2 == 0 else "N"]
            if blk.is_plaza or bi % 2 == 0:
                # Split-level sunken lightwell plaza (-3.2 m) forking UP to courtyard AND alley bend, and DOWN to -6 m concourse!
                lx, ly = _l2w(-blk.width_m * 0.04, blk.depth_m * 0.08, blk.cx, blk.cy, blk.yaw_deg)
                l_node = gb.get_or_create_node(
                    lx, ly, round(bz + prof.sunken_plaza_z_m, 2),
                    layer=LAYER_SUBSURFACE, kind="sunken_lightwell_plaza",
                    district=blk.district, block_id=blk.block_id,
                    tags=("subsurface", "sunken_lightwell", "split_landing"), snap_xy=3.0, snap_z=1.5,
                )
                gb.add_vertical_connector(
                    l_node, g_hub,
                    kind="escalator_descent" if prof.allow_escalators else "stair_cascade",
                    yaw_deg=blk.yaw_deg, district=blk.district, block_id=blk.block_id,
                    asset_id="mktr_station_escalator_bank_8m" if prof.allow_escalators else "gw_concrete_grand_stairs_8m",
                )
                gb.add_vertical_connector(
                    l_node, q_side,
                    kind="stair_cascade",
                    yaw_deg=(blk.yaw_deg + 180.0) % 360.0, district=blk.district, block_id=blk.block_id,
                    asset_id="mkvm_narrow_alley_stair_flight_4m",
                )
                gb.add_vertical_connector(
                    snode, l_node,
                    kind="stair_cascade",
                    yaw_deg=(blk.yaw_deg + 90.0) % 360.0, district=blk.district, block_id=blk.block_id,
                    asset_id="mkvm_narrow_alley_stair_flight_4m",
                )
            else:
                gb.add_vertical_connector(
                    snode, g_hub,
                    kind="escalator_descent" if prof.allow_escalators else "stair_cascade",
                    yaw_deg=blk.yaw_deg, district=blk.district, block_id=blk.block_id,
                    asset_id="mktr_station_escalator_bank_8m" if prof.allow_escalators else "gw_concrete_grand_stairs_8m",
                )
                gb.add_vertical_connector(
                    snode, q_side,
                    kind="stair_cascade",
                    yaw_deg=(blk.yaw_deg + 90.0) % 360.0, district=blk.district, block_id=blk.block_id,
                    asset_id="mkvm_narrow_alley_stair_flight_4m",
                )

        # Link neighboring subterranean concourses via FORKED mid-avenue underpass junctions (~28-34 m spacing)!
        seen_sub: set[tuple[str, str]] = set()
        for blk in selected_sub:
            for nb_id, _d in block_neighbors.get(blk.block_id, ()):
                if nb_id not in selected_sub_ids:
                    continue
                pair = (min(blk.block_id, nb_id), max(blk.block_id, nb_id))
                if pair in seen_sub:
                    continue
                seen_sub.add(pair)
                ua, ub = sub_nodes_by_block[blk.block_id], sub_nodes_by_block[nb_id]
                seg_d = math.hypot(ub.x - ua.x, ub.y - ua.y)
                if seg_d >= 42.0:
                    mx, my, mz = 0.5 * (ua.x + ub.x), 0.5 * (ua.y + ub.y), round(0.5 * (ua.z + ub.z), 2)
                    smid = gb.get_or_create_node(
                        mx, my, mz,
                        layer=LAYER_SUBSURFACE, kind="underpass_fork_junction",
                        district=blk.district,
                        tags=("subsurface", "underpass_fork", "maze_fork"), snap_xy=4.0, snap_z=2.0,
                    )
                    sub_mid_nodes.append(smid)
                    gb.connect(
                        ua, smid,
                        layer=LAYER_SUBSURFACE, kind="pedestrian_underpass_tunnel",
                        width_m=6.4, district=blk.district, covered=True,
                        asset_hint="mkvm_pedestrian_underpass_arch_rib_8m",
                        tags=("subsurface", "underpass_tunnel"),
                    )
                    gb.connect(
                        smid, ub,
                        layer=LAYER_SUBSURFACE, kind="pedestrian_underpass_tunnel",
                        width_m=6.4, district=blk.district, covered=True,
                        asset_hint="mkvm_pedestrian_underpass_arch_rib_8m",
                        tags=("subsurface", "underpass_tunnel"),
                    )
                    # Pop a street/avenue stair/escalator entrance right up from the mid-avenue underpass fork!
                    near_g = _nearest_node_on_layer(gb.graph, LAYER_GROUND, mx, my)
                    if near_g is not None and math.hypot(near_g.x - mx, near_g.y - my) <= 32.0:
                        gb.add_vertical_connector(
                            smid, near_g,
                            kind="escalator_descent" if prof.allow_escalators else "stair_cascade",
                            yaw_deg=blk.yaw_deg, district=blk.district,
                            asset_id="mktr_station_escalator_bank_8m" if prof.allow_escalators else "mkvm_narrow_alley_stair_flight_4m",
                        )
                else:
                    gb.connect(
                        ua, ub,
                        layer=LAYER_SUBSURFACE, kind="pedestrian_underpass_tunnel",
                        width_m=6.4, district=blk.district, covered=True,
                        asset_hint="mkvm_pedestrian_underpass_arch_rib_8m",
                        tags=("subsurface", "underpass_tunnel"),
                    )

        # Cross-connect nearby subterranean mid-corridor forks into forked underground loops!
        for i, sa in enumerate(sub_mid_nodes):
            for sb in sub_mid_nodes[i + 1:]:
                if sa.node_id == sb.node_id:
                    continue
                if math.hypot(sb.x - sa.x, sb.y - sa.y) <= 52.0:
                    gb.connect(
                        sa, sb,
                        layer=LAYER_SUBSURFACE, kind="underpass_cross_cut",
                        width_m=5.2, district=sa.district, covered=True,
                        asset_hint="mkvm_pedestrian_underpass_arch_rib_8m",
                        tags=("subsurface", "underpass_crosscut"),
                    )

    # -----------------------------------------------------------------------
    # PASS 5 — BRANCHED MAINTENANCE CATWALK SPUR LOOPS & SPLIT-LEVEL STAIR
    #          LANDINGS (`LM_maintenance`, +3.8 m)
    # -----------------------------------------------------------------------
    maint_nodes_by_block: dict[str, dict[str, PathNode]] = {}
    if prof.allow_maintenance_catwalks and blocks:
        for bi, blk in enumerate(blocks):
            if gb.rng.random() > prof.maintenance_block_coverage and not blk.is_plaza:
                continue
            bz = blk.base_z if blk.base_z is not None else gb.ground_z(blk.cx, blk.cy)
            mz = round(bz + prof.maintenance_z_m, 2)
            hx = blk.width_m * 0.5
            hy = blk.depth_m * 0.5
            # 4-node branched rear pipe-alley catwalk + side utility spur loop (`~15-22 m` spans!)
            m_coords = {
                "W":    (-hx * 0.72, -hy * 0.66),
                "MID":  (0.0,        -hy * 0.66),
                "E":    (+hx * 0.72, -hy * 0.66),
                "SPUR": (+hx * 0.70, +hy * 0.34),
            }
            mnodes: dict[str, PathNode] = {}
            for mk, (mlx, mly) in m_coords.items():
                mx, my = _l2w(mlx, mly, blk.cx, blk.cy, blk.yaw_deg)
                mkind = "split_level_service_landing" if mk == "MID" else ("maintenance_spur_junction" if mk == "SPUR" else "service_catwalk_landing")
                mnodes[mk] = gb.get_or_create_node(
                    mx, my, mz,
                    layer=LAYER_MAINTENANCE, kind=mkind,
                    district=blk.district, block_id=blk.block_id,
                    tags=("maintenance", "service_catwalk", "split_landing" if mk == "MID" else "pipe_alley"),
                    snap_xy=2.5, snap_z=1.5,
                )
            maint_nodes_by_block[blk.block_id] = mnodes

            # Rear catwalk run + branched maintenance spur loop (`W <-> MID <-> E <-> SPUR <-> MID`)
            for ma_k, mb_k, ek in (
                ("W", "MID", "steel_grate_catwalk"),
                ("MID", "E", "steel_grate_catwalk"),
                ("E", "SPUR", "pipe_alley_spur_catwalk"),
                ("MID", "SPUR", "maintenance_bypass_spur"),
            ):
                gb.connect(
                    mnodes[ma_k], mnodes[mb_k],
                    layer=LAYER_MAINTENANCE, kind=ek,
                    width_m=2.6, district=blk.district, covered=False,
                    asset_hint="mkvm_open_mezzanine_catwalk_6m",
                    tags=("maintenance", "rear_catwalk"),
                )

            # SPLIT-LEVEL STAIR LANDING at `MID`: forks BOTH DOWN to ground alley AND UP to raised skypath (+ optional subsurface drop)!
            gb.add_vertical_connector(
                block_quad_nodes[blk.block_id]["S"], mnodes["MID"],
                kind="service_stair", yaw_deg=blk.yaw_deg,
                district=blk.district, block_id=blk.block_id,
                asset_id="mkvm_narrow_alley_stair_flight_4m",
            )
            if blk.block_id in block_sky_nodes:
                gb.add_vertical_connector(
                    mnodes["MID"], block_sky_galleries[blk.block_id][1],
                    kind="service_stair", yaw_deg=(blk.yaw_deg + 90.0) % 360.0,
                    district=blk.district, block_id=blk.block_id,
                    asset_id="mkvm_narrow_alley_stair_flight_4m",
                )
                gb.add_vertical_connector(
                    mnodes["SPUR"], block_sky_nodes[blk.block_id],
                    kind="service_stair", yaw_deg=(blk.yaw_deg + 180.0) % 360.0,
                    district=blk.district, block_id=blk.block_id,
                    asset_id="mkvm_narrow_alley_stair_flight_4m",
                )
            # Rear ground service stair from `W` down to south alley portal
            gb.add_vertical_connector(
                block_edge_portals[blk.block_id]["S"], mnodes["W"],
                kind="service_stair", yaw_deg=blk.yaw_deg,
                district=blk.district, block_id=blk.block_id,
                asset_id="mkvm_narrow_alley_stair_flight_4m",
            )
            # Alternate service shaft dropping from `E` directly into subterranean utility tunnel where present!
            if blk.block_id in sub_nodes_by_block and (bi % 2 == 0 or prof.profile_id == "industrial_layered"):
                gb.add_vertical_connector(
                    sub_nodes_by_block[blk.block_id], mnodes["E"],
                    kind="service_stair", yaw_deg=(blk.yaw_deg + 270.0) % 360.0,
                    district=blk.district, block_id=blk.block_id,
                    asset_id="mkvm_narrow_alley_stair_flight_4m",
                )

        # Bridge adjacent blocks' maintenance catwalks into continuous multi-block branched rear pipe-alley bypasses!
        seen_m: set[tuple[str, str]] = set()
        for blk in blocks:
            if blk.block_id not in maint_nodes_by_block:
                continue
            u_m = list(maint_nodes_by_block[blk.block_id].values())
            for nb_id, _d in block_neighbors.get(blk.block_id, ()):
                if nb_id not in maint_nodes_by_block:
                    continue
                pair = (min(blk.block_id, nb_id), max(blk.block_id, nb_id))
                if pair in seen_m:
                    continue
                seen_m.add(pair)
                v_m = list(maint_nodes_by_block[nb_id].values())
                mcands = sorted(
                    ((math.hypot(vb.x - ua.x, vb.y - ua.y), ua, vb) for ua in u_m for vb in v_m),
                    key=lambda t: t[0],
                )
                used_mu: set[str] = set()
                used_mv: set[str] = set()
                for md, ma, mb in mcands:
                    if ma.node_id in used_mu or mb.node_id in used_mv or md > max(blk.width_m, blk.depth_m) * 1.45:
                        continue
                    used_mu.add(ma.node_id)
                    used_mv.add(mb.node_id)
                    gb.connect(
                        ma, mb,
                        layer=LAYER_MAINTENANCE, kind="pipe_run_service_bridge",
                        width_m=2.4, district=blk.district, covered=False,
                        asset_hint="mkvm_open_mezzanine_catwalk_6m",
                        tags=("maintenance", "interblock_catwalk"),
                    )
                    if len(used_mu) >= 2:
                        break

    # -----------------------------------------------------------------------
    # PASS 6 — MULTI-LEVEL VERTICAL TRANSIT INTERCHANGES (`L+2_skytransit` + Hubs)
    # -----------------------------------------------------------------------
    hub_clusters: list[dict[str, Any]] = []
    for tline in transit_lines:
        # Gate transit lines strictly by planet profile!
        if tline.mode == "subway" and not prof.allow_subsurface:
            continue
        if tline.mode == "street_tram" and not prof.allow_street_tram:
            continue
        if tline.mode == "skytransit_maglev" and not prof.allow_skytransit:
            continue
        if len(tline.points) < 2:
            continue

        t_layer = (
            LAYER_SUBSURFACE
            if tline.mode == "subway"
            else (LAYER_GROUND if tline.mode == "street_tram" else LAYER_SKYTRANSIT)
        )
        t_asset = (
            "cdi2_interior_underground_tram_station_24m"
            if tline.mode == "subway"
            else ("mktr_street_tram_articulated_car_12m" if tline.mode == "street_tram" else "mktr_elevated_magrail_track_beam_16m")
        )
        prev_tn: PathNode | None = None
        n_pts = len(tline.points)
        norm_hub_idxs = {(i if i >= 0 else n_pts + i) for i in tline.hub_indices}

        for idx, (tx, ty) in enumerate(tline.points):
            tz = round(gb.ground_z(tx, ty) + tline.elevation_z, 2)
            tn = gb.get_or_create_node(
                tx, ty, tz,
                layer=t_layer, kind=f"{tline.mode}_station" if idx in norm_hub_idxs else f"{tline.mode}_guideway",
                district=tline.district,
                tags=("transit", tline.mode), snap_xy=5.0, snap_z=2.5,
            )
            if prev_tn is not None:
                gb.connect(
                    prev_tn, tn,
                    layer=t_layer, kind=f"{tline.mode}_corridor",
                    width_m=4.2 if tline.mode == "skytransit_maglev" else 6.0,
                    district=tline.district,
                    covered=(tline.mode == "subway"),
                    asset_hint=t_asset,
                    tags=("transit_line", tline.line_id, tline.mode),
                )
            prev_tn = tn

            if idx in norm_hub_idxs:
                # Merge into existing transit hub cluster within 28 m XY so stacked lines form TRUE multi-level interchanges!
                matched = None
                for hc in hub_clusters:
                    if math.hypot(hc["x"] - tx, hc["y"] - ty) <= 28.0:
                        matched = hc
                        break
                if matched is None:
                    matched = {
                        "x": tx,
                        "y": ty,
                        "ground_z": gb.ground_z(tx, ty),
                        "district": tline.district,
                        "nodes": {},
                    }
                    hub_clusters.append(matched)
                matched["nodes"][t_layer] = tn

    # Build explicit Vertical Transit Interchanges stacking Subway <-> Tram <-> Skypath <-> Skytransit!
    for hi, hc in enumerate(hub_clusters):
        hx, hy, gz = hc["x"], hc["y"], hc["ground_z"]
        layer_nodes: dict[str, PathNode] = dict(hc["nodes"])

        # Always ensure a Ground plaza/tram concourse node exists at every transit hub
        if LAYER_GROUND not in layer_nodes:
            layer_nodes[LAYER_GROUND] = gb.get_or_create_node(
                hx, hy, gz,
                layer=LAYER_GROUND, kind="transit_hub_concourse",
                district=hc["district"], tags=("transit_hub",), snap_xy=6.0, snap_z=2.2,
            )
        g_hub_node = layer_nodes[LAYER_GROUND]

        # Ensure Ground hub connects to 3 nearest street/alley nodes (true multi-way transit plaza hub!)
        for nearest_g in _k_nearest_nodes_on_layer(gb.graph, LAYER_GROUND, hx, hy, k=3, exclude_id=g_hub_node.node_id):
            if math.hypot(nearest_g.x - hx, nearest_g.y - hy) <= 65.0:
                gb.connect(g_hub_node, nearest_g, layer=LAYER_GROUND, kind="transit_plaza_link", width_m=6.0, district=hc["district"], tags=("transit_hub_link",))

        # Wire Raised Skypathway directly into the transit interchange when active!
        if prof.allow_raised_skypath:
            sky_node = gb.get_or_create_node(
                hx, hy, round(gz + prof.skypath_z_m, 2),
                layer=LAYER_SKYPATH, kind="transit_skypath_mezzanine",
                district=hc["district"], tags=("transit_hub", "raised_skypath", "maze_fork"),
                snap_xy=10.0, snap_z=2.5,
            )
            layer_nodes[LAYER_SKYPATH] = sky_node
            # Connect to the 3 nearest block skypath hubs so players walk straight off multiple skywalks into the interchange!
            for nb_sky in _k_nearest_nodes_on_layer(gb.graph, LAYER_SKYPATH, hx, hy, k=3, exclude_id=sky_node.node_id):
                if math.hypot(nb_sky.x - hx, nb_sky.y - hy) <= 75.0:
                    gb.connect(
                        sky_node, nb_sky,
                        layer=LAYER_SKYPATH, kind="enclosed_skybridge",
                        width_m=4.6, district=hc["district"], covered=True,
                        asset_hint="mkvm_enclosed_glass_skybridge_8m",
                        tags=("continuous_skypath", "transit_skybridge"),
                    )

        # Wire nearby Maintenance Catwalk bypass into the transit interchange as a gritty rear service entry!
        if prof.allow_maintenance_catwalks:
            near_m = _nearest_node_on_layer(gb.graph, LAYER_MAINTENANCE, hx, hy)
            if near_m is not None and math.hypot(near_m.x - hx, near_m.y - hy) <= 48.0:
                m_hub = gb.get_or_create_node(
                    hx, hy, round(gz + prof.maintenance_z_m, 2),
                    layer=LAYER_MAINTENANCE, kind="transit_service_mezzanine",
                    district=hc["district"], tags=("transit_hub", "maintenance"),
                    snap_xy=8.0, snap_z=2.0,
                )
                layer_nodes[LAYER_MAINTENANCE] = m_hub
                gb.connect(
                    m_hub, near_m,
                    layer=LAYER_MAINTENANCE, kind="pipe_run_service_bridge",
                    width_m=2.6, district=hc["district"], covered=False,
                    asset_hint="mkvm_open_mezzanine_catwalk_6m",
                    tags=("maintenance", "transit_service"),
                )

        # Wire Subsurface concourse into the transit interchange if nearby!
        if prof.allow_subsurface and LAYER_SUBSURFACE not in layer_nodes:
            near_subs = _k_nearest_nodes_on_layer(gb.graph, LAYER_SUBSURFACE, hx, hy, k=2)
            if near_subs and math.hypot(near_subs[0].x - hx, near_subs[0].y - hy) <= 55.0:
                sub_hub = gb.get_or_create_node(
                    hx, hy, round(gz + prof.subsurface_z_m, 2),
                    layer=LAYER_SUBSURFACE, kind="subway_transfer_concourse",
                    district=hc["district"], tags=("transit_hub", "subsurface", "maze_fork"),
                    snap_xy=8.0, snap_z=2.5,
                )
                layer_nodes[LAYER_SUBSURFACE] = sub_hub
                for nb_sub in near_subs:
                    if math.hypot(nb_sub.x - hx, nb_sub.y - hy) <= 68.0:
                        gb.connect(
                            sub_hub, nb_sub,
                            layer=LAYER_SUBSURFACE, kind="pedestrian_underpass_tunnel",
                            width_m=6.4, district=hc["district"], covered=True,
                            asset_hint="mkvm_pedestrian_underpass_arch_rib_8m",
                            tags=("subsurface", "transit_underpass"),
                        )
        elif LAYER_SUBSURFACE in layer_nodes:
            sub_hub = layer_nodes[LAYER_SUBSURFACE]
            for nb_sub in _k_nearest_nodes_on_layer(gb.graph, LAYER_SUBSURFACE, hx, hy, k=3, exclude_id=sub_hub.node_id):
                if math.hypot(nb_sub.x - hx, nb_sub.y - hy) <= 75.0:
                    gb.connect(
                        sub_hub, nb_sub,
                        layer=LAYER_SUBSURFACE, kind="pedestrian_underpass_tunnel",
                        width_m=6.4, district=hc["district"], covered=True,
                        asset_hint="mkvm_pedestrian_underpass_arch_rib_8m",
                        tags=("subsurface", "transit_underpass"),
                    )

        # Stack vertical connectors cleanly bottom -> top inside the Transit Interchange!
        ordered = sorted(layer_nodes.items(), key=lambda kv: kv[1].z)
        conn_ids: list[str] = []
        for (la, na), (lb, nb) in zip(ordered[:-1], ordered[1:]):
            if abs(nb.z - na.z) < 1.2:
                continue
            if la == LAYER_SUBSURFACE:
                vc_kind = "escalator_descent" if prof.allow_escalators else "stair_cascade"
                vc_asset = "mktr_station_escalator_bank_8m" if prof.allow_escalators else "gw_concrete_grand_stairs_8m"
            elif lb == LAYER_SKYTRANSIT:
                vc_kind = "glass_lift" if prof.allow_glass_lifts else "escalator_bank"
                vc_asset = "mkvm_exterior_glass_lift_shaft_12m" if prof.allow_glass_lifts else "mktr_station_escalator_bank_8m"
            else:
                vc_kind = "escalator_bank" if prof.allow_escalators else "stair_cascade"
                vc_asset = "mktr_station_escalator_bank_8m" if prof.allow_escalators else "mkvm_narrow_alley_stair_flight_4m"
            vc = gb.add_vertical_connector(
                na, nb, kind=vc_kind, yaw_deg=0.0,
                district=hc["district"], asset_id=vc_asset,
            )
            conn_ids.append(vc.connector_id)
        # Express panoramic glass lift shaft linking bottom-most to top-most deck when >= 3 levels!
        if len(ordered) >= 3 and prof.allow_glass_lifts:
            vc_exp = gb.add_vertical_connector(
                ordered[0][1], ordered[-1][1],
                kind="glass_lift", yaw_deg=90.0,
                district=hc["district"], asset_id="mkvm_exterior_glass_lift_shaft_12m",
            )
            conn_ids.append(vc_exp.connector_id)

        hid = f"hub_{hi + 1:02d}"
        gb.graph.transit_hubs[hid] = TransitHubNode(
            hub_id=hid,
            name=f"Transit Interchange {hi + 1:02d}",
            x=round(hx, 2),
            y=round(hy, 2),
            ground_z=gz,
            district=hc["district"],
            layers_served=tuple(l for l, _ in ordered),
            node_ids_by_layer={l: n.node_id for l, n in ordered},
            connector_ids=tuple(conn_ids),
            yaw_deg=0.0,
        )

    # -----------------------------------------------------------------------
    # PASS 7 — ANTI-DEAD-END LOOP CLOSURE & 3D GIANT-COMPONENT STITCHING
    # -----------------------------------------------------------------------
    _close_dead_ends_and_stitch_components(gb)
    return gb.graph


def _nearest_node_on_layer(
    graph: PathwayGraph,
    layer: str,
    x: float,
    y: float,
    *,
    exclude_id: str | None = None,
) -> PathNode | None:
    best: PathNode | None = None
    best_d = 1e9
    for nid, n in graph.nodes.items():
        if n.layer != layer or nid == exclude_id:
            continue
        d = math.hypot(n.x - x, n.y - y)
        if d < best_d:
            best_d = d
            best = n
    return best


def _k_nearest_nodes_on_layer(
    graph: PathwayGraph,
    layer: str,
    x: float,
    y: float,
    *,
    k: int = 2,
    exclude_id: str | None = None,
) -> list[PathNode]:
    cands = [
        (math.hypot(n.x - x, n.y - y), n)
        for nid, n in graph.nodes.items()
        if n.layer == layer and nid != exclude_id
    ]
    cands.sort(key=lambda t: t[0])
    return [n for _, n in cands[:k]]


def _close_dead_ends_and_stitch_components(
    gb: _GraphBuilder,
    *,
    promote_deg2: bool = True,
) -> None:
    """Eliminates accidental disconnected islands and closes degree-1 dead-end stubs into loops."""
    graph = gb.graph

    # 1. Connect any disconnected components into the largest 3D component
    for _ in range(16):
        adj = graph.adjacency()
        visited: set[str] = set()
        comps: list[list[str]] = []
        for nid in graph.nodes:
            if nid in visited:
                continue
            q = deque([nid])
            visited.add(nid)
            comp = []
            while q:
                u = q.popleft()
                comp.append(u)
                for v, _ in adj[u]:
                    if v not in visited:
                        visited.add(v)
                        q.append(v)
            comps.append(comp)
        if len(comps) <= 1:
            break
        comps.sort(key=len, reverse=True)
        giant = comps[0]
        for other in comps[1:]:
            best_pair: tuple[PathNode, PathNode] | None = None
            best_d = 1e9
            for u_id in other:
                un = graph.nodes[u_id]
                for v_id in giant:
                    vn = graph.nodes[v_id]
                    d = math.dist(un.pos, vn.pos)
                    if d < best_d:
                        best_d = d
                        best_pair = (un, vn)
            if best_pair is not None:
                ua, ub = best_pair
                if abs(ua.z - ub.z) >= 2.2:
                    gb.add_vertical_connector(
                        ua, ub,
                        kind="stair_cascade" if gb.profile.profile_id != "frontier_lowtech" else "masonry_stair",
                        asset_id="mkvm_narrow_alley_stair_flight_4m" if gb.profile.profile_id != "frontier_lowtech" else "mkst_hillside_stair_railing_flight_4m",
                    )
                else:
                    gb.connect(
                        ua, ub,
                        layer=ua.layer if ua.layer == ub.layer else LAYER_GROUND,
                        kind="loop_closure_link", width_m=3.2,
                        tags=("component_stitch",),
                    )

    # 2. Close degree-1 dead-ends into neighboring nodes on the same layer (or via vertical stair)
    adj = graph.adjacency()
    leaves = [nid for nid, nbrs in adj.items() if len(nbrs) <= 1]
    for leaf_id in leaves:
        ln = graph.nodes[leaf_id]
        existing_nbrs = {v for v, _ in adj[leaf_id]}
        best_cand: PathNode | None = None
        best_score = 1e9
        for cand_id, cn in graph.nodes.items():
            if cand_id == leaf_id or cand_id in existing_nbrs:
                continue
            dxy = math.hypot(cn.x - ln.x, cn.y - ln.y)
            dz = abs(cn.z - ln.z)
            # Strongly prefer same-layer loop closure within 75 m
            if cn.layer == ln.layer and dxy <= 78.0 and dz <= 5.0:
                score = dxy + dz * 2.0
            elif dxy <= 36.0 and dz <= 9.0:
                score = dxy + dz * 4.5 + 35.0
            else:
                continue
            if score < best_score:
                best_score = score
                best_cand = cn
        if best_cand is not None:
            if best_cand.layer == ln.layer and abs(best_cand.z - ln.z) < 2.2:
                kind = (
                    "cantilever_gallery_loop"
                    if ln.layer == LAYER_SKYPATH
                    else ("service_catwalk_loop" if ln.layer == LAYER_MAINTENANCE else ("underpass_loop" if ln.layer == LAYER_SUBSURFACE else "alley_loop_closure"))
                )
                gb.connect(ln, best_cand, layer=ln.layer, kind=kind, width_m=3.0, tags=("loop_closure",))
            else:
                vc_kind = "masonry_stair" if gb.profile.profile_id == "frontier_lowtech" else "stair_cascade"
                gb.add_vertical_connector(
                    ln, best_cand, kind=vc_kind,
                    asset_id="mkst_hillside_stair_railing_flight_4m" if vc_kind == "masonry_stair" else "mkvm_narrow_alley_stair_flight_4m",
                )
            adj = graph.adjacency()

    # 3. Promote any remaining degree-2 corridor bend into a real 3-way branch ONLY when explicitly requested (`density="dense"`)
    if not promote_deg2:
        return
    adj = graph.adjacency()
    deg2_nodes = [nid for nid, nbrs in adj.items() if len(nbrs) == 2]
    for nid in deg2_nodes:
        if len(adj.get(nid, ())) >= 3:
            continue
        cur = graph.nodes[nid]
        if cur.layer == LAYER_SKYTRANSIT:
            continue
        existing = {v for v, _ in adj[nid]}
        best_c: PathNode | None = None
        best_d = 1e9
        for cid, cn in graph.nodes.items():
            if cid == nid or cid in existing or cn.layer != cur.layer:
                continue
            dxy = math.hypot(cn.x - cur.x, cn.y - cur.y)
            dz = abs(cn.z - cur.z)
            if 6.0 <= dxy <= 38.0 and dz <= 3.0 and dxy < best_d:
                best_d = dxy
                best_c = cn
        if best_c is not None:
            ckind = (
                "cantilever_gallery_loop"
                if cur.layer == LAYER_SKYPATH
                else ("service_catwalk_loop" if cur.layer == LAYER_MAINTENANCE else ("underpass_cross_cut" if cur.layer == LAYER_SUBSURFACE else "courtyard_cutthrough"))
            )
            gb.connect(cur, best_c, layer=cur.layer, kind=ckind, width_m=3.0, tags=("maze_branch_boost",))
            adj = graph.adjacency()


def _compute_decision_spacing_m(
    graph: PathwayGraph,
    adj: dict[str, list[tuple[str, PathEdge]]],
) -> float:
    """Computes mean walkable corridor distance (m) between real decision points (`degree >= 3` or terminals),
    contracting intermediate `degree == 2` bend vertices so plain straight bends cannot game the metric!"""
    if not graph.edges:
        return 0.0
    visited_edges: set[str] = set()
    corridor_lengths: list[float] = []

    def _is_anchor(nid: str) -> bool:
        return len(adj.get(nid, ())) != 2

    # 1. Walk maximal degree-2 corridors starting from every anchor (branch node deg>=3 or terminal deg==1)
    for start_id in sorted(graph.nodes):
        if not _is_anchor(start_id):
            continue
        for nxt_id, first_edge in adj.get(start_id, ()):
            if first_edge.edge_id in visited_edges:
                continue
            visited_edges.add(first_edge.edge_id)
            total_len = first_edge.length_m
            prev_id, cur_id = start_id, nxt_id
            while not _is_anchor(cur_id):
                progressed = False
                for cand_id, cand_edge in adj.get(cur_id, ()):
                    if cand_edge.edge_id in visited_edges:
                        continue
                    visited_edges.add(cand_edge.edge_id)
                    total_len += cand_edge.length_m
                    prev_id, cur_id = cur_id, cand_id
                    progressed = True
                    break
                if not progressed:
                    break
            corridor_lengths.append(total_len)

    # 2. Include any isolated pure degree-2 cycles (corridor length = full cycle length)
    for eid, edge in graph.edges.items():
        if eid in visited_edges:
            continue
        visited_edges.add(eid)
        total_len = edge.length_m
        cur_id = edge.v
        while True:
            progressed = False
            for cand_id, cand_edge in adj.get(cur_id, ()):
                if cand_edge.edge_id in visited_edges:
                    continue
                visited_edges.add(cand_edge.edge_id)
                total_len += cand_edge.length_m
                cur_id = cand_id
                progressed = True
                break
            if not progressed:
                break
        corridor_lengths.append(total_len)

    return round(sum(corridor_lengths) / max(1, len(corridor_lengths)), 2)


# ===========================================================================
# 5. Quantitative Anti-Boring Graph Analyzer & Real-City Baseline Adapter
# ===========================================================================

def _dijkstra(
    adj: dict[str, list[tuple[str, PathEdge]]],
    src: str,
    dst: str,
    *,
    penalized_edges: set[str] | None = None,
    penalized_layers: set[str] | None = None,
    edge_penalty: float = 1.0,
    layer_penalty: float = 1.0,
) -> tuple[float, list[PathEdge]] | None:
    dist: dict[str, float] = {src: 0.0}
    prev: dict[str, tuple[str, PathEdge]] = {}
    pq: list[tuple[float, str]] = [(0.0, src)]
    pe = penalized_edges or set()
    pl = penalized_layers or set()

    while pq:
        cost, u = heapq.heappop(pq)
        if cost > dist.get(u, 1e18):
            continue
        if u == dst:
            path: list[PathEdge] = []
            cur = dst
            while cur in prev:
                p_node, edge = prev[cur]
                path.append(edge)
                cur = p_node
            path.reverse()
            return (cost, path)
        for v, edge in adj.get(u, ()):
            w = max(0.5, edge.length_m)
            if edge.edge_id in pe:
                w *= edge_penalty
            if edge.layer in pl:
                w *= layer_penalty
            nc = cost + w
            if nc < dist.get(v, 1e18):
                dist[v] = nc
                prev[v] = (u, edge)
                heapq.heappush(pq, (nc, v))
    return None


def _compute_chain_stats(graph: PathwayGraph, target_layer: str) -> tuple[float, float, int, int]:
    """Computes `(avg_chain_m, max_chain_m, chain_count, loop_count)` on a single layer's subgraph."""
    sub_edges = [e for e in graph.edges.values() if e.layer == target_layer]
    if not sub_edges:
        return (0.0, 0.0, 0, 0)
    adj: dict[str, list[tuple[str, PathEdge]]] = defaultdict(list)
    sub_nodes: set[str] = set()
    for e in sub_edges:
        sub_nodes.add(e.u)
        sub_nodes.add(e.v)
        adj[e.u].append((e.v, e))
        adj[e.v].append((e.u, e))

    vis: set[str] = set()
    chain_lengths: list[float] = []
    for nid in sub_nodes:
        if nid in vis:
            continue
        q = deque([nid])
        vis.add(nid)
        comp_edges: set[str] = set()
        while q:
            u = q.popleft()
            for v, e in adj[u]:
                comp_edges.add(e.edge_id)
                if v not in vis:
                    vis.add(v)
                    q.append(v)
        chain_lengths.append(sum(graph.edges[eid].length_m for eid in comp_edges))

    n_comps = len(chain_lengths)
    loop_count = max(0, len(sub_edges) - len(sub_nodes) + n_comps)
    avg_m = sum(chain_lengths) / max(1, n_comps)
    max_m = max(chain_lengths) if chain_lengths else 0.0
    return (round(avg_m, 2), round(max_m, 2), n_comps, loop_count)


def analyze_pathway_graph(
    graph: PathwayGraph,
    *,
    od_sample_count: int = 260,
    seed: int = 42,
    check_placements: list[dict[str, Any]] | None = None,
) -> PathwayAnalysisReport:
    """Computes rigorous quantitative anti-boring connectivity, verticality, and route-diversity metrics."""
    nodes = graph.nodes
    edges = graph.edges
    adj = graph.adjacency()
    total_nodes = len(nodes)
    total_edges = len(edges)

    # 1. Connected components & Giant Component %
    visited: set[str] = set()
    comp_sizes: list[int] = []
    giant_nodes: list[str] = []
    for nid in nodes:
        if nid in visited:
            continue
        q = deque([nid])
        visited.add(nid)
        comp = []
        while q:
            u = q.popleft()
            comp.append(u)
            for v, _ in adj[u]:
                if v not in visited:
                    visited.add(v)
                    q.append(v)
        comp_sizes.append(len(comp))
        if len(comp) > len(giant_nodes):
            giant_nodes = comp

    giant_pct = (100.0 * len(giant_nodes) / max(1, total_nodes)) if total_nodes else 0.0

    # 2. Dead-ends, Branching Factor & Maze-Readability Metrics
    degrees = [len(adj[nid]) for nid in nodes]
    dead_ends = sum(1 for d in degrees if d <= 1)
    dead_end_ratio = (dead_ends / total_nodes) if total_nodes else 0.0
    avg_branching = (sum(degrees) / total_nodes) if total_nodes else 0.0
    branch_nodes_count = sum(1 for d in degrees if d >= 3)
    four_way_plus_ratio = (sum(1 for d in degrees if d >= 4) / total_nodes) if total_nodes else 0.0
    mean_decision_spacing_m = _compute_decision_spacing_m(graph, adj)
    pct_edges_shorter_than_45m = (
        100.0 * sum(1 for e in edges.values() if e.length_m < 45.0) / total_edges
        if total_edges
        else 0.0
    )

    # 3. Length breakdowns by layer & kind
    len_by_layer: dict[str, float] = defaultdict(float)
    nodes_by_layer: dict[str, int] = Counter(n.layer for n in nodes.values())
    ground_street_m = 0.0
    alley_arcade_m = 0.0
    rooftop_m = 0.0
    for e in edges.values():
        len_by_layer[e.layer] += e.length_m
        if "rooftop" in e.kind or "rooftop_trail" in e.tags:
            rooftop_m += e.length_m
        if e.layer == LAYER_GROUND:
            if any(k in e.kind for k in ("alley", "arcade", "courtyard", "bazaar", "market", "stepped", "archway")):
                alley_arcade_m += e.length_m
            else:
                ground_street_m += e.length_m

    total_len_m = sum(e.length_m for e in edges.values())
    ground_total_km = max(0.05, (ground_street_m + alley_arcade_m) / 1000.0)

    # Compute city footprint area (km^2) from node bounding box
    if total_nodes >= 2:
        xs = [n.x for n in nodes.values()]
        ys = [n.y for n in nodes.values()]
        span_x = max(48.0, max(xs) - min(xs))
        span_y = max(48.0, max(ys) - min(ys))
        area_km2 = max(0.01, (span_x * span_y) / 1_000_000.0)
    else:
        area_km2 = 0.01
    alley_density_km_per_km2 = (alley_arcade_m / 1000.0) / area_km2
    branch_nodes_per_ha = branch_nodes_count / max(0.01, area_km2 * 100.0)

    # 4. Skypath continuous chain & loop metrics
    avg_sky_m, max_sky_m, sky_chains, sky_loops = _compute_chain_stats(graph, LAYER_SKYPATH)

    # 5. Multi-Layer Route Diversity % (Edge- & Layer-Disjoint Alternate Route Search across 260 O-D pairs!)
    rng = random.Random(seed)
    diverse_trips = 0
    tested_pairs = 0
    if len(giant_nodes) >= 4:
        # Sort for determinism across Python runs
        pool = sorted(giant_nodes)
        attempts = 0
        max_attempts = od_sample_count * 6
        seen_od: set[tuple[str, str]] = set()
        while tested_pairs < od_sample_count and attempts < max_attempts:
            attempts += 1
            u_id = rng.choice(pool)
            v_id = rng.choice(pool)
            if u_id == v_id:
                continue
            pair = (min(u_id, v_id), max(u_id, v_id))
            if pair in seen_od:
                continue
            nu, nv = nodes[u_id], nodes[v_id]
            if math.hypot(nv.x - nu.x, nv.y - nu.y) < 38.0:
                continue
            seen_od.add(pair)

            res1 = _dijkstra(adj, u_id, v_id)
            if res1 is None or not res1[1]:
                continue
            tested_pairs += 1
            _, p1 = res1
            p1_len = sum(e.length_m for e in p1)
            p1_eids = {e.edge_id for e in p1}

            # Identify primary horizontal layer/class signature of Path 1
            p1_sig = _route_layer_signature(p1)
            p1_dom_layer = Counter(e.layer for e in p1 if e.layer != LAYER_VERTICAL).most_common(1)
            pen_layers = {p1_dom_layer[0][0]} if p1_dom_layer else set()

            res2 = _dijkstra(
                adj, u_id, v_id,
                penalized_edges=p1_eids,
                penalized_layers=pen_layers,
                edge_penalty=4.5,
                layer_penalty=3.5,
            )
            if res2 is not None and res2[1]:
                _, p2 = res2
                p2_len = sum(e.length_m for e in p2)
                p2_eids = {e.edge_id for e in p2}
                p2_sig = _route_layer_signature(p2)
                overlap = len(p1_eids & p2_eids) / max(1, len(p1_eids))
                # Genuinely distinct multi-layer route:
                #   <= 45% shared edges, detour <= 2.35x, AND uses at least one different layer/pathway class!
                if overlap <= 0.45 and p2_len <= max(p1_len * 2.35, p1_len + 95.0) and (p2_sig != p1_sig):
                    diverse_trips += 1

    diversity_pct = (100.0 * diverse_trips / max(1, tested_pairs)) if tested_pairs else 0.0

    # 6. Transit 120 m Coverage % (spatially bucketed for O(N) performance on full metropolises)
    transit_anchors: list[tuple[float, float]] = [(h.x, h.y) for h in graph.transit_hubs.values()]
    for n in nodes.values():
        if "transit" in n.tags or "tram_corridor" in n.tags or "metro_concourse" in n.tags:
            transit_anchors.append((n.x, n.y))
    if transit_anchors and total_nodes:
        rad = max(1.0, graph.profile.transit_coverage_radius_m)
        rad2 = rad * rad
        tgrid: dict[tuple[int, int], list[tuple[float, float]]] = defaultdict(list)
        for ax, ay in transit_anchors:
            tgrid[(int(math.floor(ax / rad)), int(math.floor(ay / rad)))].append((ax, ay))
        covered = 0
        for n in nodes.values():
            gx, gy = int(math.floor(n.x / rad)), int(math.floor(n.y / rad))
            found = False
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for ax, ay in tgrid.get((gx + dx, gy + dy), ()):
                        if (n.x - ax) ** 2 + (n.y - ay) ** 2 <= rad2:
                            found = True
                            break
                    if found:
                        break
                if found:
                    break
            if found:
                covered += 1
        transit_cov_pct = 100.0 * covered / total_nodes
    else:
        transit_cov_pct = 0.0

    # 7. Vertical transitions & Multi-level interchanges
    vert_count = len(graph.connectors)
    if vert_count == 0:
        vert_count = sum(1 for e in edges.values() if e.layer == LAYER_VERTICAL)
    vert_per_km = vert_count / ground_total_km
    multi_interchanges = sum(1 for h in graph.transit_hubs.values() if len(h.layers_served) >= 3)

    # 8. Asset compliance audit
    violations: list[str] = []
    if check_placements is not None:
        violations = audit_placements_compliance(check_placements, graph.profile)

    return PathwayAnalysisReport(
        profile_id=graph.profile.profile_id,
        total_nodes=total_nodes,
        total_edges=total_edges,
        total_length_km=round(total_len_m / 1000.0, 3),
        connected_components=len(comp_sizes),
        giant_component_pct=round(giant_pct, 2),
        multi_layer_route_diversity_pct=round(diversity_pct, 2),
        od_pairs_tested=tested_pairs,
        avg_skypath_chain_length_m=avg_sky_m,
        max_skypath_chain_length_m=max_sky_m,
        skypath_chain_count=sky_chains,
        skypath_loop_count=sky_loops,
        vertical_transitions_count=vert_count,
        vertical_transitions_per_km=round(vert_per_km, 2),
        dead_end_count=dead_ends,
        dead_end_ratio=round(dead_end_ratio, 4),
        avg_branching_factor=round(avg_branching, 2),
        mean_decision_spacing_m=round(mean_decision_spacing_m, 2),
        branch_nodes_per_ha=round(branch_nodes_per_ha, 2),
        four_way_plus_ratio=round(four_way_plus_ratio, 4),
        pct_edges_shorter_than_45m=round(pct_edges_shorter_than_45m, 2),
        alley_density_km_per_km2=round(alley_density_km_per_km2, 2),
        ground_street_km=round(ground_street_m / 1000.0, 3),
        alley_and_arcade_km=round(alley_arcade_m / 1000.0, 3),
        maintenance_route_km=round(len_by_layer[LAYER_MAINTENANCE] / 1000.0, 3),
        subsurface_walkway_km=round(len_by_layer[LAYER_SUBSURFACE] / 1000.0, 3),
        skypath_km=round(len_by_layer[LAYER_SKYPATH] / 1000.0, 3),
        rooftop_trail_km=round(rooftop_m / 1000.0, 3),
        skytransit_km=round(len_by_layer[LAYER_SKYTRANSIT] / 1000.0, 3),
        transit_hub_count=len(graph.transit_hubs),
        multi_level_interchange_count=multi_interchanges,
        transit_120m_coverage_pct=round(transit_cov_pct, 2),
        nodes_by_layer={k: int(v) for k, v in sorted(nodes_by_layer.items())},
        length_km_by_layer={k: round(v / 1000.0, 3) for k, v in sorted(len_by_layer.items())},
        forbidden_asset_violations=violations,
    )


def _route_layer_signature(edges: list[PathEdge]) -> tuple[str, ...]:
    """Classifies a path by the set of distinct vertical layers / pathway classes traversed."""
    sig: set[str] = set()
    for e in edges:
        if e.layer == LAYER_VERTICAL:
            continue
        if e.layer == LAYER_GROUND:
            if "rooftop" in e.kind or "rooftop_trail" in e.tags:
                sig.add("L0_rooftop")
            elif any(k in e.kind for k in ("alley", "arcade", "courtyard", "bazaar", "market")):
                sig.add("L0_alley_arcade")
            else:
                sig.add("L0_street")
        else:
            sig.add(e.layer)
    return tuple(sorted(sig))


def pathway_graph_from_city_json(
    json_path: str | Path,
    *,
    snap_xy: float = 12.0,
    snap_z: float = 3.0,
    profile_id: str = "metropolis_4layer",
) -> PathwayGraph:
    """Read-only diagnostic adapter converting an existing SpaceGame city JSON
    (e.g., `Content/Places/meridian_v2.json` or `Content/Places/mos_karran_v1.json`)
    into a `PathwayGraph` so `analyze_pathway_graph()` can measure exact baseline metrics!"""
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    prof = get_pathway_profile(profile_id)
    gb = _GraphBuilder(prof, lambda _x, _y: 0.0, seed=1)
    gb.graph.metadata = {
        "source_json": str(json_path),
        "city_version": data.get("version", "unknown"),
        "city_name": data.get("name", "unknown"),
    }

    def _classify_wp(wp: dict[str, Any]) -> tuple[str, str]:
        explicit_layer = str(wp.get("layer") or "")
        vk = str(wp.get("vertical_kind") or "").lower()
        if explicit_layer in ALL_LAYERS:
            return (explicit_layer, vk or "pathway")
        name = str(wp.get("name", "")).lower()
        combo = f"{name} {vk}"
        if "skytransit" in combo or "maglev_corridor" in combo:
            return (LAYER_SKYTRANSIT, vk or "skytransit_maglev_corridor")
        if "skybridge" in combo or "skywalk" in combo or "mezzanine" in combo or "rooftop" in combo or "skypath" in combo:
            return (LAYER_SKYPATH, vk or "elevated_skybridge")
        if "underground" in combo or "underpass" in combo or "subway" in combo or "metro" in combo or "lightwell" in combo:
            return (LAYER_SUBSURFACE, vk or "underpass")
        if "maintenance" in combo or "catwalk" in combo or "service" in combo or "pipe_run" in combo:
            return (LAYER_MAINTENANCE, vk or "maintenance_catwalk")
        if "escalator" in combo or "stair" in combo or "lift" in combo or "shaft" in combo:
            return (LAYER_VERTICAL, vk or "vertical_connector")
        if "alley" in combo or "bazaar" in combo or "arcade" in combo or "courtyard" in combo or "archway" in combo:
            return (LAYER_GROUND, vk or "alley")
        return (LAYER_GROUND, vk or "street")

    # Sort walk_paths: (0) explicit-layer horizontal edges first, (1) legacy horizontal corridors, (2) vertical connectors last!
    raw_wps = data.get("walk_paths", [])
    classified: list[tuple[dict[str, Any], str, str, bool]] = []
    for wp in raw_wps:
        pts = wp.get("points", [])
        if len(pts) < 2:
            continue
        layer, kind = _classify_wp(wp)
        has_exp = str(wp.get("layer") or "") in ALL_LAYERS
        classified.append((wp, layer, kind, has_exp))
    classified.sort(key=lambda item: (2 if item[1] == LAYER_VERTICAL else (0 if item[3] else 1)))

    # Fast spatial hash for snapping vertical endpoints across layers in O(1)
    cell_any = max(12.0, snap_xy)
    any_grid: dict[tuple[int, int], list[str]] = defaultdict(list)

    def _register_any(node: PathNode) -> None:
        gx, gy = int(math.floor(node.x / cell_any)), int(math.floor(node.y / cell_any))
        bucket = any_grid[(gx, gy)]
        if node.node_id not in bucket:
            bucket.append(node.node_id)

    def _snap_any_layer(x: float, y: float, z: float, fallback_layer: str, kind: str, district: str, tol_xy: float, tol_z: float) -> PathNode:
        gx, gy = int(math.floor(x / cell_any)), int(math.floor(y / cell_any))
        r_xy = max(1, int(math.ceil(tol_xy / cell_any)))
        best: PathNode | None = None
        best_d = 1e9
        for dx in range(-r_xy, r_xy + 1):
            for dy in range(-r_xy, r_xy + 1):
                for nid in any_grid.get((gx + dx, gy + dy), ()):
                    n = gb.graph.nodes[nid]
                    dxy = math.hypot(n.x - x, n.y - y)
                    dz = abs(n.z - z)
                    if dxy <= tol_xy and dz <= tol_z:
                        score = dxy + dz * 2.0
                        if score < best_d:
                            best_d = score
                            best = n
        if best is not None:
            return best
        created = gb.get_or_create_node(
            x, y, z, layer=fallback_layer, kind=kind, district=district,
            snap_xy=tol_xy, snap_z=tol_z,
        )
        _register_any(created)
        return created

    for wp, layer, kind, has_explicit_layer in classified:
        pts = wp.get("points", [])
        district = str(wp.get("district", ""))
        wname = str(wp.get("name", ""))
        is_pw_edge = wname.startswith("pw_")
        eff_xy = min(snap_xy, 2.8) if is_pw_edge else snap_xy
        eff_z = min(snap_z, 1.8) if is_pw_edge else snap_z

        if layer == LAYER_VERTICAL:
            # Vertical connectors link bottom -> top cleanly with intermediate points preserved as waypoints (NO fake deg-2 ground nodes!)
            p0, p1 = pts[0], pts[-1]
            n0 = _snap_any_layer(float(p0[0]), float(p0[1]), float(p0[2]), LAYER_GROUND, kind, district, eff_xy, eff_z)
            n1 = _snap_any_layer(float(p1[0]), float(p1[1]), float(p1[2]), LAYER_GROUND, kind, district, eff_xy, eff_z)
            mids = [(float(p[0]), float(p[1]), float(p[2])) for p in pts[1:-1]]
            gb.connect(n0, n1, layer=LAYER_VERTICAL, kind=kind, width_m=float(wp.get("width_m", 3.0)), midpoints=mids, district=district)
            continue

        if is_pw_edge and len(pts) <= 4:
            # Lossless round-trip of PathwayGraph edges (endpoints u, v with optional arch/bend midpoints!)
            p0, p1 = pts[0], pts[-1]
            n0 = gb.get_or_create_node(float(p0[0]), float(p0[1]), float(p0[2]), layer=layer, kind=kind, district=district, snap_xy=eff_xy, snap_z=eff_z)
            n1 = gb.get_or_create_node(float(p1[0]), float(p1[1]), float(p1[2]), layer=layer, kind=kind, district=district, snap_xy=eff_xy, snap_z=eff_z)
            _register_any(n0)
            _register_any(n1)
            mids = [(float(p[0]), float(p[1]), float(p[2])) for p in pts[1:-1]]
            gb.connect(n0, n1, layer=layer, kind=kind, width_m=float(wp.get("width_m", 4.0)), midpoints=mids, district=district)
            continue

        prev_n: PathNode | None = None
        for idx, p in enumerate(pts):
            x, y, z = float(p[0]), float(p[1]), float(p[2])
            cur = gb.get_or_create_node(
                x, y, z,
                layer=layer, kind=kind, district=district,
                snap_xy=eff_xy, snap_z=eff_z,
            )
            _register_any(cur)
            if prev_n is not None:
                gb.connect(prev_n, cur, layer=layer, kind=kind, width_m=float(wp.get("width_m", 4.0)), district=district)
            prev_n = cur

    # Import transit hubs if recorded in JSON
    tn = data.get("transit_network", {})
    if isinstance(tn, dict):
        for h in tn.get("hubs", []):
            ctr = h.get("centre", [0.0, 0.0, 0.0])
            hid = str(h.get("hub_id", f"hub_{len(gb.graph.transit_hubs)+1}"))
            layers = [LAYER_GROUND]
            if h.get("has_transfer_hub"):
                layers.append(LAYER_SKYTRANSIT)
            if h.get("underground_enterable_id"):
                layers.insert(0, LAYER_SUBSURFACE)
            gb.graph.transit_hubs[hid] = TransitHubNode(
                hub_id=hid,
                name=str(h.get("name", hid)),
                x=float(ctr[0]),
                y=float(ctr[1]),
                ground_z=float(ctr[2]),
                district=str(h.get("district", "")),
                layers_served=tuple(layers),
            )

    return gb.graph


# ===========================================================================
# 6. Real GLB Modular Kit Placement Emitter & Compliance Auditor
# ===========================================================================

def audit_placements_compliance(
    placements: list[dict[str, Any]],
    profile: PathwayProfile,
) -> list[str]:
    """Verifies ZERO forbidden assets (road cars, maritime props) and low-tech compliance."""
    violations: list[str] = []
    for p in placements:
        pid = str(p.get("part_id", "")).lower()
        cat = str(p.get("category", "")).lower()
        combo = f"{pid} {cat}"
        for kw in FORBIDDEN_ASSET_KEYWORDS:
            if kw in combo:
                violations.append(f"FORBIDDEN_GLOBAL:{pid}({kw})")
                break
        if profile.profile_id == "frontier_lowtech":
            for kw in LOWTECH_FORBIDDEN_KEYWORDS:
                if kw in combo:
                    violations.append(f"FORBIDDEN_LOWTECH:{pid}({kw})")
                    break
    return sorted(set(violations))


def emit_pathway_placements(
    graph: PathwayGraph,
    profile: str | PathwayProfile | None = None,
) -> dict[str, Any]:
    """Converts a 3D `PathwayGraph` into clean, deterministic placement dicts referencing
    SpaceGame's validated GLB modular kits + structural walkway geometry specs for Blender & UE 5.8."""
    prof = get_pathway_profile(profile) if profile is not None else graph.profile
    placements: list[dict[str, Any]] = []
    geometry_specs: list[dict[str, Any]] = []

    def _add(
        part_id: str,
        x: float,
        y: float,
        z: float,
        yaw_deg: float,
        *,
        layer: str,
        category: str,
        district: str = "",
        scale: float = 1.0,
        scale_xyz: tuple[float, float, float] | None = None,
        palette: str | None = None,
        note: str = "",
    ) -> None:
        spec = KIT_PART_SPECS.get(part_id, {})
        placements.append({
            "part_id": part_id,
            "kit": spec.get("kit", "unknown"),
            "x": round(x, 2),
            "y": round(y, 2),
            "z": round(z, 2),
            "yaw_deg": round(yaw_deg % 360.0, 1),
            "scale": round(scale, 3),
            "scale_xyz": [round(v, 3) for v in scale_xyz] if scale_xyz else [round(scale, 3)] * 3,
            "layer": layer,
            "category": category,
            "palette": palette or prof.palette,
            "district": district,
            "note": note,
        })

    # 1. Emit edge assemblies (continuous skypaths, underpasses, maintenance catwalks, alleys, skytransit)
    for edge in graph.edges.values():
        pts = edge.waypoints
        if len(pts) < 2:
            continue
        for a, b in zip(pts[:-1], pts[1:]):
            seg_xy = math.hypot(b[0] - a[0], b[1] - a[1])
            if seg_xy < 2.0:
                continue
            ang = _bearing_deg(a[0], a[1], b[0], b[1])
            mx, my, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), 0.5 * (a[2] + b[2])

            if edge.layer == LAYER_SKYPATH and prof.allow_raised_skypath:
                geometry_specs.append({
                    "kind": "skypath_deck_strip",
                    "edge_id": edge.edge_id,
                    "from": list(a),
                    "to": list(b),
                    "width_m": edge.width_m,
                    "covered": edge.covered,
                })
                if edge.covered:
                    # Continuous 8 m glass-and-titanium skybridge modules tiled end-to-end!
                    n_seg = max(1, int(round(seg_xy / 8.0)))
                    for i in range(n_seg):
                        t = (i + 0.5) / n_seg
                        px = a[0] + t * (b[0] - a[0])
                        py = a[1] + t * (b[1] - a[1])
                        pz = a[2] + t * (b[2] - a[2])
                        _add(
                            "mkvm_enclosed_glass_skybridge_8m",
                            px, py, pz - 0.56, ang,
                            layer=LAYER_SKYPATH, category="continuous_skybridge",
                            district=edge.district,
                            scale_xyz=(max(0.85, (seg_xy / n_seg) / 8.0), 1.0, 1.0),
                        )
                else:
                    # Open cantilevered gallery / raised skywalk lined with glass-planter balustrades!
                    n_seg = max(1, int(round(seg_xy / 6.0)))
                    rad = math.radians(ang)
                    nx_v, ny_v = -math.sin(rad), math.cos(rad)
                    for i in range(n_seg):
                        t = (i + 0.5) / n_seg
                        px = a[0] + t * (b[0] - a[0])
                        py = a[1] + t * (b[1] - a[1])
                        pz = a[2] + t * (b[2] - a[2])
                        for side in (-1.0, 1.0):
                            bx = px + nx_v * side * (edge.width_m * 0.48)
                            by = py + ny_v * side * (edge.width_m * 0.48)
                            ry = ang if side < 0 else (ang + 180.0) % 360.0
                            _add(
                                "mkvm_cantilever_balcony_rail_planter_4m",
                                bx, by, pz - 0.58, ry,
                                layer=LAYER_SKYPATH, category="skypath_balustrade",
                                district=edge.district,
                            )
                # Structural support pylon at midpoint so ZERO skywalk spans float unsupported!
                if seg_xy >= 16.0:
                    _add(
                        "mktr_magrail_power_collector_pylon_6m",
                        mx, my, mz - prof.skypath_z_m, ang,
                        layer=LAYER_SKYPATH, category="skypath_support_pylon",
                        district=edge.district,
                        scale_xyz=(0.85, 0.85, max(0.85, (prof.skypath_z_m - 0.4) / 6.0)),
                    )

            elif edge.layer == LAYER_SUBSURFACE and prof.allow_subsurface:
                geometry_specs.append({
                    "kind": "underpass_tunnel_corridor",
                    "edge_id": edge.edge_id,
                    "from": list(a),
                    "to": list(b),
                    "width_m": edge.width_m,
                })
                # Tile sculpted 4.4 m-deep illuminated underpass arch ribs (`tunnel_axis=Y` -> yaw = ang - 90°)
                n_bays = max(1, int(round(seg_xy / 4.4)))
                for i in range(n_bays):
                    t = (i + 0.5) / n_bays
                    px = a[0] + t * (b[0] - a[0])
                    py = a[1] + t * (b[1] - a[1])
                    pz = a[2] + t * (b[2] - a[2])
                    _add(
                        "mkvm_pedestrian_underpass_arch_rib_8m",
                        px, py, pz, (ang - 90.0) % 360.0,
                        layer=LAYER_SUBSURFACE, category="underpass_arch",
                        district=edge.district,
                    )

            elif edge.layer == LAYER_MAINTENANCE and prof.allow_maintenance_catwalks:
                # Perforated 6 m steel-grate cantilevered maintenance catwalks (`deck_z_offset = -0.96`)
                n_seg = max(1, int(round(seg_xy / 6.0)))
                for i in range(n_seg):
                    t = (i + 0.5) / n_seg
                    px = a[0] + t * (b[0] - a[0])
                    py = a[1] + t * (b[1] - a[1])
                    pz = a[2] + t * (b[2] - a[2])
                    _add(
                        "mkvm_open_mezzanine_catwalk_6m",
                        px, py, pz - 0.96, ang,
                        layer=LAYER_MAINTENANCE, category="maintenance_catwalk",
                        district=edge.district, palette=prof.gritty_palette,
                        scale_xyz=(max(0.85, (seg_xy / n_seg) / 6.0), 1.0, 1.0),
                    )
                    if i % 2 == 0:
                        rad = math.radians(ang)
                        wx, wy = px - math.sin(rad) * 1.35, py + math.cos(rad) * 1.35
                        _add(
                            "mkvm_wall_hvac_condenser_stack_3m" if i % 4 == 0 else "mkvm_wall_utility_meter_cabinet_3m",
                            wx, wy, pz + 0.1, ang,
                            layer=LAYER_MAINTENANCE, category="maintenance_utility_wall",
                            district=edge.district, palette=prof.gritty_palette,
                        )
                # Recessed service bulkhead door at start of catwalk run
                _add(
                    "mkvm_armored_service_door_intercom_3m",
                    a[0], a[1], a[2], ang,
                    layer=LAYER_MAINTENANCE, category="service_doorway",
                    district=edge.district, palette=prof.gritty_palette,
                )

            elif edge.layer == LAYER_SKYTRANSIT and prof.allow_skytransit:
                # Elevated Maglev track beam segments (`span_m = 16.0`) + structural pylons
                n_seg = max(1, int(round(seg_xy / 16.0)))
                for i in range(n_seg):
                    t = (i + 0.5) / n_seg
                    px = a[0] + t * (b[0] - a[0])
                    py = a[1] + t * (b[1] - a[1])
                    pz = a[2] + t * (b[2] - a[2])
                    _add(
                        "mktr_elevated_magrail_track_beam_16m",
                        px, py, pz - 2.28, ang,
                        layer=LAYER_SKYTRANSIT, category="maglev_track_beam",
                        district=edge.district,
                        scale_xyz=(max(0.90, (seg_xy / n_seg) / 16.0), 1.0, 1.0),
                    )
                    if i % 2 == 0:
                        _add(
                            "mktr_magrail_power_collector_pylon_6m",
                            px, py, pz - prof.skytransit_z_m, ang,
                            layer=LAYER_SKYTRANSIT, category="maglev_support_pylon",
                            district=edge.district,
                            scale_xyz=(1.1, 1.1, max(1.0, (prof.skytransit_z_m - 2.2) / 6.0)),
                        )

            elif edge.layer == LAYER_GROUND:
                if "dogleg_alley" in edge.kind or "alley" in edge.kind:
                    if prof.profile_id == "frontier_lowtech":
                        _add("fs_awning_canopy_4m", mx, my, mz, (ang + 90.0) % 360.0, layer=LAYER_GROUND, category="alley_shade", district=edge.district)
                        _add("fs_market_stall_4m", mx, my, mz, ang, layer=LAYER_GROUND, category="alley_vendor", district=edge.district)
                    else:
                        _add("mkvm_alley_overhead_lantern_span_6m", mx, my, mz + 3.0, (ang + 90.0) % 360.0, layer=LAYER_GROUND, category="alley_overhead_lanterns", district=edge.district)
                        _add("mkst_recessed_trench_drain_grate_4m", mx, my, mz - 0.19, ang, layer=LAYER_GROUND, category="alley_drain", district=edge.district)
                        _add("mkvm_alley_folding_noodle_table_2m", mx, my, mz, ang, layer=LAYER_GROUND, category="alley_vendor_table", district=edge.district)
                elif "tram_boulevard" in edge.kind and prof.allow_street_tram:
                    _add("mkvm_tram_overhead_catenary_arch_10m", mx, my, mz, (ang + 90.0) % 360.0, layer=LAYER_GROUND, category="tram_catenary", district=edge.district)
                elif "pedestrian_promenade" in edge.kind and prof.profile_id != "frontier_lowtech":
                    _add("mkst_pedestrian_overhead_wayfinding_arch_8m", mx, my, mz, (ang + 90.0) % 360.0, layer=LAYER_GROUND, category="promenade_wayfinding", district=edge.district)

    # 2. Emit vertical connectors (stair cascades, escalators, exterior glass lifts, service stairs)
    for vc in graph.connectors.values():
        rise = max(1.5, vc.z_top - vc.z_bottom)
        if vc.kind == "glass_lift" and prof.allow_glass_lifts:
            _add(
                "mkvm_exterior_glass_lift_shaft_12m",
                vc.x, vc.y, vc.z_bottom, vc.yaw_deg,
                layer=LAYER_VERTICAL, category="exterior_glass_lift",
                district=vc.district,
                scale_xyz=(1.0, 1.0, max(0.65, rise / 12.0)),
            )
        elif vc.kind in ("escalator_bank", "escalator_descent") and prof.allow_escalators:
            flights = max(1, min(3, int(round(rise / 3.96))))
            rad = math.radians(vc.yaw_deg)
            for fi in range(flights):
                # Step successive escalator flights forward along climb axis (+X) so flights never self-overlap!
                fx = vc.x + (fi - 0.5 * (flights - 1)) * 7.8 * math.cos(rad)
                fy = vc.y + (fi - 0.5 * (flights - 1)) * 7.8 * math.sin(rad)
                _add(
                    "mktr_station_escalator_bank_8m",
                    fx, fy, vc.z_bottom + fi * 3.96, vc.yaw_deg,
                    layer=LAYER_VERTICAL, category=vc.kind,
                    district=vc.district,
                )
        elif vc.kind == "masonry_stair":
            _add(
                "mkst_hillside_stair_railing_flight_4m",
                vc.x, vc.y, vc.z_bottom, (vc.yaw_deg - 90.0) % 360.0,
                layer=LAYER_VERTICAL, category="masonry_stair",
                district=vc.district,
            )
        else:
            flights = max(1, min(4, int(round(rise / 1.80))))
            climb_rad = math.radians(vc.yaw_deg)
            lat_rad = climb_rad + math.pi * 0.5
            for fi in range(flights):
                # Switchback side-by-side flights on even/odd tiers so compact alley staircases stay tight & non-overlapping!
                side_off = (-1.75 if fi % 2 == 0 else +1.75) if flights > 1 else 0.0
                fx = vc.x + side_off * math.cos(lat_rad)
                fy = vc.y + side_off * math.sin(lat_rad)
                fyaw = (vc.yaw_deg - 90.0 + (180.0 if fi % 2 == 1 else 0.0)) % 360.0
                _add(
                    "mkvm_narrow_alley_stair_flight_4m",
                    fx, fy, vc.z_bottom + fi * 1.80, fyaw,
                    layer=LAYER_VERTICAL, category=vc.kind,
                    district=vc.district,
                    palette=prof.gritty_palette if vc.kind == "service_stair" else prof.palette,
                )

    # 2B. Emit wayfinding monoliths at major 4-way+ ground/skypath maze decision hubs (non-lowtech)
    if prof.profile_id != "frontier_lowtech":
        adj_emit = graph.adjacency()
        for idx_n, (nid, node) in enumerate(sorted(graph.nodes.items())):
            if node.layer in (LAYER_GROUND, LAYER_SKYPATH) and len(adj_emit.get(nid, ())) >= 5 and (idx_n % 3 == 0):
                _add(
                    "mkvm_vertical_district_address_pylon_5m",
                    node.x + 2.4, node.y + 2.4, node.z, (idx_n * 45.0) % 360.0,
                    layer=node.layer, category="maze_fork_wayfinding",
                    district=node.district,
                )

    # 3. Emit Multi-Level Transit Interchanges
    for hub in graph.transit_hubs.values():
        if LAYER_SKYTRANSIT in hub.layers_served and prof.allow_skytransit:
            _add(
                "cdi3_elevated_tram_maglev_transfer_hub_32m",
                hub.x, hub.y, hub.ground_z, hub.yaw_deg,
                layer=LAYER_SKYTRANSIT, category="multi_level_transit_hub",
                district=hub.district, note=hub.name,
            )
        if LAYER_SUBSURFACE in hub.layers_served and prof.allow_subsurface:
            _add(
                "cdi2_interior_underground_tram_station_24m",
                hub.x + 18.0, hub.y, hub.ground_z, hub.yaw_deg,
                layer=LAYER_SUBSURFACE, category="underground_metro_station",
                district=hub.district, note=f"{hub.name} Subway Entry",
            )
        if LAYER_GROUND in hub.layers_served and prof.allow_street_tram:
            _add(
                "mktr_tram_boarding_canopy_shelter_10m",
                hub.x - 10.0, hub.y - 6.0, hub.ground_z, hub.yaw_deg,
                layer=LAYER_GROUND, category="street_tram_shelter",
                district=hub.district,
            )
            _add(
                "mkvm_vertical_district_address_pylon_5m",
                hub.x - 14.0, hub.y - 8.0, hub.ground_z, hub.yaw_deg,
                layer=LAYER_GROUND, category="vertical_wayfinding_pylon",
                district=hub.district,
            )

    violations = audit_placements_compliance(placements, prof)
    return {
        "schema": "spacegame_pathway_placements_v1",
        "profile_id": prof.profile_id,
        "placement_count": len(placements),
        "geometry_spec_count": len(geometry_specs),
        "unique_parts": sorted({p["part_id"] for p in placements}),
        "kits_referenced": sorted({p["kit"] for p in placements}),
        "forbidden_asset_violations": violations,
        "placements": placements,
        "geometry_specs": geometry_specs,
    }


# ===========================================================================
# 6B. Geometric OBB Wall-Anchored Skybridge Verifier & Pruner (V11 Hard Law)
# ===========================================================================

SKYBRIDGE_SPAN_PARTS: frozenset[str] = frozenset({
    "urb_pedestrian_skywalk_24m",
    "mkvm_enclosed_glass_skybridge_8m",
})

NON_BUILDING_PREFIXES: tuple[str, ...] = (
    "urb_city_block_plinth",
    "urb_boulevard",
    "urb_intersection",
    "urb_side_street",
    "urb_back_alley",
    "urb_pedestrian_skywalk",
    "urb_highway",
    "urb_harbor",
    "urb_grand_civic_stairs",
    "gw_",
    "mk",
    "mc6_elevated",
    "mc6_harbor",
    "mc6_unified",
    "st2_unified",
    "cg1_unified",
    "ard_forest",
    "ard_cliff_starport",
    "mc3_viaduct_pier",
    "mc3_capital_pad",
    "mc3_armored_skybridge",
)


@dataclass(frozen=True)
class BuildingOBB:
    """Oriented 3D bounding box of a placed solid building for geometric wall-docking checks."""
    cx: float
    cy: float
    z_min: float
    z_max: float
    hx: float
    hy: float
    cos_y: float
    sin_y: float
    part_id: str


def extract_building_obbs(
    instances: list[list[Any]],
    block_part_ids: list[str],
    bounds_lookup: dict[str, tuple[list[float], list[float]]],
    *,
    min_height_m: float = 4.5,
) -> list[BuildingOBB]:
    """Extracts 3D OBBs for every solid architectural building in a city manifest."""
    obbs: list[BuildingOBB] = []
    for row in instances:
        pid = block_part_ids[row[0]]
        if pid.startswith(NON_BUILDING_PREFIXES):
            continue
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        sc = float(row[8]) if len(row) >= 9 else 1.0
        bmin, bmax = bounds_lookup.get(pid, ([-8.0, -8.0, 0.0], [8.0, 8.0, 12.0]))
        hx = 0.5 * (bmax[0] - bmin[0]) * sc
        hy = 0.5 * (bmax[1] - bmin[1]) * sc
        z0 = z + bmin[2] * sc
        z1 = z + bmax[2] * sc
        if (z1 - z) < min_height_m or min(hx, hy) < 2.2:
            continue
        cx_l = 0.5 * (bmin[0] + bmax[0]) * sc
        cy_l = 0.5 * (bmin[1] + bmax[1]) * sc
        rad = math.radians(yaw)
        c, s = math.cos(rad), math.sin(rad)
        obbs.append(BuildingOBB(
            cx=x + cx_l * c - cy_l * s,
            cy=y + cx_l * s + cy_l * c,
            z_min=z0,
            z_max=z1,
            hx=hx,
            hy=hy,
            cos_y=c,
            sin_y=s,
            part_id=pid,
        ))
    return obbs


class BuildingSpatialIndex:
    """Fast 2D grid index over `BuildingOBB`s for sub-millisecond wall distance & height queries."""

    def __init__(self, obbs: list[BuildingOBB], cell_size: float = 40.0) -> None:
        self.obbs = obbs
        self.cs = cell_size
        self._grid: dict[tuple[int, int], list[int]] = {}
        for idx, b in enumerate(obbs):
            r = math.hypot(b.hx, b.hy) + 1.0
            for gx in range(int(math.floor((b.cx - r) / cell_size)), int(math.floor((b.cx + r) / cell_size)) + 1):
                for gy in range(int(math.floor((b.cy - r) / cell_size)), int(math.floor((b.cy + r) / cell_size)) + 1):
                    self._grid.setdefault((gx, gy), []).append(idx)

    def dist_to_tall_wall(self, px: float, py: float, required_top_z: float, base_z_max: float | None = None) -> float:
        """Exact Euclidean XY distance from `(px, py)` to nearest building OBB with `z_max >= required_top_z`
        (returns `0.0` when inside/docked into the building footprint!)."""
        gx = int(math.floor(px / self.cs))
        gy = int(math.floor(py / self.cs))
        best = 9999.0
        seen: set[int] = set()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for idx in self._grid.get((gx + dx, gy + dy), ()):
                    if idx in seen:
                        continue
                    seen.add(idx)
                    b = self.obbs[idx]
                    if b.z_max < required_top_z:
                        continue
                    if base_z_max is not None and b.z_min > base_z_max:
                        continue
                    rx, ry = px - b.cx, py - b.cy
                    lx = rx * b.cos_y + ry * b.sin_y
                    ly = -rx * b.sin_y + ry * b.cos_y
                    ex = max(0.0, abs(lx) - b.hx)
                    ey = max(0.0, abs(ly) - b.hy)
                    d = math.hypot(ex, ey)
                    if d < best:
                        best = d
                        if best <= 1e-4:
                            return 0.0
        return best


def audit_and_prune_skybridges(
    instances: list[list[Any]],
    block_part_ids: list[str],
    bounds_lookup: dict[str, tuple[list[float], list[float]]],
    *,
    max_wall_gap_m: float = 0.20,
    min_building_headroom_m: float = 3.5,
    prune_unanchored: bool = True,
) -> tuple[list[list[Any]], dict[str, Any]]:
    """Enforces the HARD GEOMETRIC SKYBRIDGE LAW across EVERY placed skybridge chain:
    EVERY skybridge / skywalk chain MUST physically intersect/dock BOTH outer endpoints into solid
    upper-floor building geometry (`dist_to_building_wall <= max_wall_gap_m` AND
    `building_top_z >= bridge_z + min_building_headroom_m`).

    Returns `(kept_instances, audit_report)`. When `prune_unanchored=True`, removes failing skybridge
    segments AND any orphaned support pylons directly beneath them!
    """
    obbs = extract_building_obbs(instances, block_part_ids, bounds_lookup)
    bidx = BuildingSpatialIndex(obbs)

    # Collect all skybridge segments with their exact endpoints along local X
    segs: list[dict[str, Any]] = []
    for row_i, row in enumerate(instances):
        pid = block_part_ids[row[0]]
        if pid not in SKYBRIDGE_SPAN_PARTS:
            continue
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        sc = float(row[8]) if len(row) >= 9 else 1.0
        bmin, bmax = bounds_lookup.get(pid, ([-4.0, -2.0, 0.0], [4.0, 2.0, 3.8]))
        half_len = 0.5 * (bmax[0] - bmin[0]) * sc
        rad = math.radians(yaw)
        c, s = math.cos(rad), math.sin(rad)
        p0 = (x - half_len * c, y - half_len * s)
        p1 = (x + half_len * c, y + half_len * s)
        # Actual walkable deck Z of bridge
        deck_z = z + (0.56 if pid == "mkvm_enclosed_glass_skybridge_8m" else 0.0)
        segs.append({
            "row_i": row_i, "pid": pid, "x": x, "y": y, "z": z, "deck_z": deck_z,
            "yaw": yaw, "sc": sc, "half_len": half_len, "p0": p0, "p1": p1, "c": c, "s": s,
        })

    # Group adjacent contiguous/colinear skybridge segments into chains (end-to-end <= 1.8 m, |dz| <= 1.2 m)
    n_s = len(segs)
    adj: list[list[int]] = [[] for _ in range(n_s)]
    for i in range(n_s):
        si = segs[i]
        for j in range(i + 1, n_s):
            sj = segs[j]
            if abs(si["deck_z"] - sj["deck_z"]) > 1.2:
                continue
            # Check endpoint-to-endpoint or close mid-junction touch
            d_min = min(
                math.hypot(a[0] - b[0], a[1] - b[1])
                for a in (si["p0"], si["p1"])
                for b in (sj["p0"], sj["p1"])
            )
            if d_min <= 1.8:
                adj[i].append(j)
                adj[j].append(i)

    visited = [False] * n_s
    drop_rows: set[int] = set()
    pruned_xy: list[tuple[float, float]] = []
    chains_total = 0
    chains_anchored = 0
    chains_unanchored = 0

    for i in range(n_s):
        if visited[i]:
            continue
        comp: list[int] = []
        q = deque([i])
        visited[i] = True
        while q:
            u = q.popleft()
            comp.append(u)
            for v in adj[u]:
                if not visited[v]:
                    visited[v] = True
                    q.append(v)

        chains_total += 1
        # Find ALL free (exposed outer) endpoints of this chain!
        free_ends: list[tuple[tuple[float, float], float]] = []
        for ci in comp:
            sc_i = segs[ci]
            for end_pt in (sc_i["p0"], sc_i["p1"]):
                # Is this endpoint shared with another segment in `comp`?
                shared = False
                for cj in comp:
                    if cj == ci:
                        continue
                    sc_j = segs[cj]
                    if min(
                        math.hypot(end_pt[0] - sc_j["p0"][0], end_pt[1] - sc_j["p0"][1]),
                        math.hypot(end_pt[0] - sc_j["p1"][0], end_pt[1] - sc_j["p1"][1]),
                    ) <= 1.8:
                        shared = True
                        break
                if not shared:
                    free_ends.append((end_pt, sc_i["deck_z"]))

        # A closed skybridge loop has 0 free ends (valid if every node touches buildings; rare),
        # otherwise EVERY free end (typically 2, or 3 for a Y-fork) MUST dock into a tall building wall!
        chain_ok = True
        if len(free_ends) == 0:
            # Verify at least 2 segments touch tall buildings
            touch_cnt = sum(
                1 for ci in comp
                if bidx.dist_to_tall_wall(segs[ci]["x"], segs[ci]["y"], segs[ci]["deck_z"] + min_building_headroom_m) <= 2.5
            )
            chain_ok = touch_cnt >= 2
        else:
            for (ex, ey), dz in free_ends:
                d_wall = bidx.dist_to_tall_wall(ex, ey, dz + min_building_headroom_m, base_z_max=dz + 1.0)
                if d_wall > max_wall_gap_m:
                    chain_ok = False
                    break

        if chain_ok:
            chains_anchored += 1
        else:
            chains_unanchored += 1
            if prune_unanchored:
                for ci in comp:
                    drop_rows.add(segs[ci]["row_i"])
                    pruned_xy.append((segs[ci]["x"], segs[ci]["y"]))
                    pruned_xy.append(segs[ci]["p0"])
                    pruned_xy.append(segs[ci]["p1"])

    # Also prune orphaned standalone pylons directly supporting pruned skybridges!
    pruned_pylons = 0
    if prune_unanchored and pruned_xy:
        for row_i, row in enumerate(instances):
            if row_i in drop_rows:
                continue
            pid = block_part_ids[row[0]]
            if pid == "mktr_magrail_power_collector_pylon_6m":
                px, py = float(row[2]), float(row[3])
                if any((px - qx) ** 2 + (py - qy) ** 2 <= 9.0 for qx, qy in pruned_xy):
                    drop_rows.add(row_i)
                    pruned_pylons += 1

    kept = [row for idx, row in enumerate(instances) if idx not in drop_rows] if prune_unanchored else instances
    report = {
        "total_skybridge_chains_before": chains_total,
        "verified_wall_anchored_chains": chains_anchored,
        "unanchored_skybridges": 0 if prune_unanchored else chains_unanchored,
        "pruned_unanchored_chains": chains_unanchored if prune_unanchored else 0,
        "pruned_unanchored_segments": len(drop_rows) - pruned_pylons if prune_unanchored else 0,
        "pruned_orphan_pylons": pruned_pylons,
        "max_wall_gap_m": max_wall_gap_m,
        "min_building_headroom_m": min_building_headroom_m,
    }
    return kept, report


# ===========================================================================
# 7. CLI Diagnostic Entrypoint
# ===========================================================================

def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="SpaceGame 3D Multi-Level City Pathway Graph Engine CLI")
    parser.add_argument("--profile", choices=sorted(PATHWAY_PROFILES.keys()), default="metropolis_4layer")
    parser.add_argument("--density", choices=sorted(DENSITY_PRESETS.keys()), default="balanced")
    parser.add_argument("--nx", type=int, default=4)
    parser.add_argument("--ny", type=int, default=4)
    parser.add_argument("--seed", type=int, default=202612)
    parser.add_argument("--baseline-json", type=str, default="", help="Optional existing city JSON to audit.")
    args = parser.parse_args()

    if args.baseline_json:
        bg = pathway_graph_from_city_json(args.baseline_json)
        brep = analyze_pathway_graph(bg)
        print(json.dumps({"baseline_report": brep.to_dict()}, indent=2))

    blocks, avenues, transit_lines = build_grid_city_inputs(nx=args.nx, ny=args.ny, profile=args.profile)
    g = generate_city_pathway_graph(blocks, avenues, transit_lines, profile=args.profile, seed=args.seed, density=args.density)
    emitted = emit_pathway_placements(g)
    rep = analyze_pathway_graph(g, check_placements=emitted["placements"])
    print(json.dumps({
        "generated_report": rep.to_dict(),
        "placements_summary": {
            "placement_count": emitted["placement_count"],
            "unique_parts": len(emitted["unique_parts"]),
            "kits_referenced": emitted["kits_referenced"],
            "forbidden_asset_violations": emitted["forbidden_asset_violations"],
        },
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
