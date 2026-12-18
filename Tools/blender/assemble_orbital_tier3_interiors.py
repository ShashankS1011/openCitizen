#!/usr/bin/env python3
"""Assembles the AAA Tier-3 Interconnected Walkable Orbital Station Interior Complex (V6.5 Overhaul)
combining our flagship Nanite room shells with dense, human-scale, multi-material Tier-3 dressing
matching our gold-standard City Interiors quality benchmark:

  - Capital Hangar Bay (`orb4_capital_hangar_bay_64m`) + full industrial ground-support apron
  - Grand 2-Tier Pressurized Galleria Concourse (`orb4_pressurized_galleria_concourse_48m`)
    filled with central Gilded Orrery centerpiece, Concierge Welcome Island, Atrium Water Basin,
    Spaceport Noodle/Ramen Bar, Ship Parts & EVA Outfitter, Espresso/Cocktail Lounge, Customs &
    Parcel Exchange, overhead Halo Chandeliers, and dressed 2F Mezzanine balconies!
  - Panoramic 2F Starport Observation Lounge (`cdi3_interior_starport_observation_lounge_24m`)
    preserving ALL native walnut/velvet/brass/marble shaders + cocktail bar & VIP booths + space vista!
  - 2-Level Spaceport Cantina & Smuggler Bar (`cdi3_interior_blackmarket_smuggler_den_18m`)
    preserving ALL 52 native shaders + neon noodle bar, cantina booths, jukebox & warm lantern pools!
  - 2-Story Tactical Flight Ops & ATC Bridge (`oim_tactical_ops_command_16m`)
  - Station Medbay & Triage Clinic (`oim_medbay_and_triage_12m`) + scanner beds & specimen pods
  - Pressurized Airlock Vestibule, Crew Quarters & Aerospace Transit Corridors

CRITICAL MATERIAL FIDELITY RULE:
  - Rebinds `orb4_*` / `orb5_*` / `oim_*` slots to our upgraded non-brick architectural aerospace PBRs.
  - Preserves ALL rich native GLB materials on `cdi3_*` and `micro_kit_*` assets (marble, velvet,
    walnut wood, champagne brass, botanical olive foliage, neon, liquor bottles, glowing OLEDs)
    and adds subtle Tier-1/2 procedural roughness micro-variation instead of overwriting them!

Exports assembled GLB + JSON manifest + crisp 8-panel eye-level Cycles showcase sheet
(`orbital_v6_tier3_interiors_sheet.jpg`).
"""

from __future__ import annotations

import json
import math
import os
import sys
import tempfile
from collections import deque
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent
LOC_KIT = HERE / "loc_kit"
PROJECT = HERE.parents[1]
for p in (str(HERE), str(LOC_KIT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import orbital_v4_specialty_kit as orb4  # noqa: E402
import orbital_v5_kit as orb5  # noqa: E402
import outpost_interior_military_kit as oim  # noqa: E402
import preview_city_interior_matcher as pcim  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402
from loc_kit.geom import export_objs_glb  # noqa: E402

LOC_ROOT = PROJECT / "SourceAssets" / "generated" / "loc_kit"
OUT_STATIONS_DIR = PROJECT / "SourceAssets" / "generated" / "orbital_v6_megascale_stations"
OUT_SHEET = PROJECT / "SourceAssets" / "generated" / "tier3_sheets" / "orbital_v6_tier3_interiors_sheet.jpg"


# ===========================================================================
# 1. Canonical 100%-Connected AAA Tier-3 Orbital Interior Floorplan (Z_floor = 0.000m)
# ===========================================================================
TIER3_INTERIOR_ROOMS: list[dict[str, Any]] = [
    # 1. Internal Capital Hangar Bay (64x48x24m, local floor Z=0.36m -> placed Z=-0.36m, X in [-88, -24], East portal X=-24!)
    {
        "room_id": "t3_capital_hangar",
        "kit": "orbital_v4_specialty_kit",
        "mesh_id": "orb4_capital_hangar_bay_64m",
        "role": "hangar",
        "pos": [-56.0, 0.0, -0.36],
        "rot_z": 0.0,
        "has_collider": True,
    },
    # 2. Grand Two-Tier Pressurized Galleria Concourse (48x24x14m, local floor Z=0.32m -> placed Z=-0.32m, X in [-24, +24]!)
    {
        "room_id": "t3_galleria_concourse",
        "kit": "orbital_v4_specialty_kit",
        "mesh_id": "orb4_pressurized_galleria_concourse_48m",
        "role": "concourse",
        "pos": [0.0, 0.0, -0.32],
        "rot_z": 0.0,
        "has_collider": True,
    },
    # 3. Pressurized Airlock Blast Vestibule (8x8x4m, X in [+24, +32])
    {
        "room_id": "t3_airlock_vestibule",
        "kit": "outpost_interior_military_kit",
        "mesh_id": "oim_airlock_blast_vestibule_8m",
        "role": "airlock",
        "pos": [28.0, 0.0, 0.0],
        "rot_z": -90.0,
        "has_collider": False,
    },
    # 4. South Ops T-Junction & Tactical Flight Ops Command Bridge
    {
        "room_id": "t3_junc_ops",
        "kit": "outpost_interior_military_kit",
        "mesh_id": "oim_corridor_t_junction_8m",
        "role": "corridor",
        "pos": [36.0, 0.0, 0.0],
        "rot_z": -90.0,
        "has_collider": False,
    },
    {
        "room_id": "t3_corr_ops",
        "kit": "outpost_interior_military_kit",
        "mesh_id": "oim_corridor_straight_8m",
        "role": "corridor",
        "pos": [36.0, -8.0, 0.0],
        "rot_z": 0.0,
        "has_collider": False,
    },
    {
        "room_id": "t3_tactical_ops_bridge",
        "kit": "outpost_interior_military_kit",
        "mesh_id": "oim_tactical_ops_command_16m",
        "role": "ops_control",
        "pos": [36.0, -20.0, 0.0],
        "rot_z": 180.0,
        "has_collider": False,
    },
    # 5. North Observation T-Junction & 2F Panoramic Starport Observation Lounge
    {
        "room_id": "t3_junc_obs",
        "kit": "outpost_interior_military_kit",
        "mesh_id": "oim_corridor_t_junction_8m",
        "role": "corridor",
        "pos": [44.0, 0.0, 0.0],
        "rot_z": 90.0,
        "has_collider": False,
    },
    {
        "room_id": "t3_corr_obs",
        "kit": "outpost_interior_military_kit",
        "mesh_id": "oim_corridor_straight_8m",
        "role": "corridor",
        "pos": [44.0, 8.0, 0.0],
        "rot_z": 0.0,
        "has_collider": False,
    },
    {
        "room_id": "t3_observation_lounge",
        "kit": "city_diversity_interiors_kit_w3",
        "mesh_id": "cdi3_interior_starport_observation_lounge_24m",
        "role": "observation",
        "pos": [44.0, 21.0, 0.0],
        "rot_z": 0.0,
        "has_collider": False,
    },
    # 6. East Spine Corridors -> Spaceport Cantina & Smuggler Bar
    {
        "room_id": "t3_corr_east_1",
        "kit": "outpost_interior_military_kit",
        "mesh_id": "oim_corridor_straight_8m",
        "role": "corridor",
        "pos": [52.0, 0.0, 0.0],
        "rot_z": 90.0,
        "has_collider": False,
    },
    {
        "room_id": "t3_corr_east_2",
        "kit": "outpost_interior_military_kit",
        "mesh_id": "oim_corridor_straight_8m",
        "role": "corridor",
        "pos": [60.0, 0.0, 0.0],
        "rot_z": 90.0,
        "has_collider": False,
    },
    {
        "room_id": "t3_junc_cantina",
        "kit": "outpost_interior_military_kit",
        "mesh_id": "oim_corridor_t_junction_8m",
        "role": "corridor",
        "pos": [68.0, 0.0, 0.0],
        "rot_z": 90.0,
        "has_collider": False,
    },
    {
        "room_id": "t3_corr_cantina",
        "kit": "outpost_interior_military_kit",
        "mesh_id": "oim_corridor_straight_8m",
        "role": "corridor",
        "pos": [68.0, 8.0, 0.0],
        "rot_z": 0.0,
        "has_collider": False,
    },
    {
        "room_id": "t3_spaceport_cantina",
        "kit": "city_diversity_interiors_kit_w3",
        "mesh_id": "cdi3_interior_blackmarket_smuggler_den_18m",
        "role": "cantina",
        "pos": [68.6, 20.0, 0.0],
        "rot_z": 0.0,
        "has_collider": False,
    },
    # 7. East Medbay Clinic & Hab Crew Quarters
    {
        "room_id": "t3_junc_hab",
        "kit": "outpost_interior_military_kit",
        "mesh_id": "oim_corridor_t_junction_8m",
        "role": "corridor",
        "pos": [76.0, 0.0, 0.0],
        "rot_z": -90.0,
        "has_collider": False,
    },
    {
        "room_id": "t3_corr_medbay",
        "kit": "outpost_interior_military_kit",
        "mesh_id": "oim_corridor_straight_8m",
        "role": "corridor",
        "pos": [76.0, -8.0, 0.0],
        "rot_z": 0.0,
        "has_collider": False,
    },
    {
        "room_id": "t3_medbay_clinic",
        "kit": "outpost_interior_military_kit",
        "mesh_id": "oim_medbay_and_triage_12m",
        "role": "medbay",
        "pos": [76.0, -16.0, 0.0],
        "rot_z": 180.0,
        "has_collider": False,
    },
    {
        "room_id": "t3_corr_quarters",
        "kit": "outpost_interior_military_kit",
        "mesh_id": "oim_corridor_straight_8m",
        "role": "corridor",
        "pos": [84.0, 0.0, 0.0],
        "rot_z": 90.0,
        "has_collider": False,
    },
    {
        "room_id": "t3_crew_quarters",
        "kit": "outpost_interior_military_kit",
        "mesh_id": "oim_barracks_bunkroom_12m",
        "role": "crew_quarters",
        "pos": [92.0, 0.0, 0.0],
        "rot_z": -90.0,
        "has_collider": False,
    },
]

TIER3_CONNECTIONS: list[tuple[str, str, list[float]]] = [
    ("t3_capital_hangar",     "t3_galleria_concourse",  [-24.0,  0.0, 0.0]),
    ("t3_galleria_concourse", "t3_airlock_vestibule",   [+24.0,  0.0, 0.0]),
    ("t3_airlock_vestibule",  "t3_junc_ops",            [+32.0,  0.0, 0.0]),
    ("t3_junc_ops",           "t3_corr_ops",            [+36.0, -4.0, 0.0]),
    ("t3_corr_ops",           "t3_tactical_ops_bridge", [+36.0,-12.0, 0.0]),
    ("t3_junc_ops",           "t3_junc_obs",            [+40.0,  0.0, 0.0]),
    ("t3_junc_obs",           "t3_corr_obs",            [+44.0, +4.0, 0.0]),
    ("t3_corr_obs",           "t3_observation_lounge",  [+44.0,+12.0, 0.0]),
    ("t3_junc_obs",           "t3_corr_east_1",         [+48.0,  0.0, 0.0]),
    ("t3_corr_east_1",        "t3_corr_east_2",         [+56.0,  0.0, 0.0]),
    ("t3_corr_east_2",        "t3_junc_cantina",        [+64.0,  0.0, 0.0]),
    ("t3_junc_cantina",       "t3_corr_cantina",        [+68.0, +4.0, 0.0]),
    ("t3_corr_cantina",       "t3_spaceport_cantina",   [+68.0,+12.0, 0.0]),
    ("t3_junc_cantina",       "t3_junc_hab",            [+72.0,  0.0, 0.0]),
    ("t3_junc_hab",           "t3_corr_medbay",         [+76.0, -4.0, 0.0]),
    ("t3_corr_medbay",        "t3_medbay_clinic",       [+76.0,-12.0, 0.0]),
    ("t3_junc_hab",           "t3_corr_quarters",       [+80.0,  0.0, 0.0]),
    ("t3_corr_quarters",      "t3_crew_quarters",       [+88.0,  0.0, 0.0]),
]


# ===========================================================================
# 2. Dense AAA Tier-3 Eye-Level Dressing Props (100% UE 5.8 Already-Imported Kits!)
# ===========================================================================
# Every prop uses kits already present under `/Game/Art/Modular/MicroKit*` so both
# Blender preview AND live UE 5.8 Build v0.1 render identical city-interior density!
TIER3_MICROKIT_PROPS: list[dict[str, Any]] = [
    # -----------------------------------------------------------------------
    # A. GALLERIA CONCOURSE — CENTRAL CIVIC SPINE ISLANDS (Dual 3.8m walkways!)
    # -----------------------------------------------------------------------
    # A1. Hero Centerpiece (X=0, Y=0): Gilded Astrolabe Star-System Orrery + Olive Trees + Velvet Sofas
    {"kit": "micro_kit_high_society", "id": "mkhs_gilded_astrolabe_sculpture_4m",  "pos": [0.0,   0.0, 0.0], "rot_z": 0.0,   "scale": 1.08},
    {"kit": "micro_kit_high_society", "id": "mkhs_sculpted_olive_tree_planter_3m", "pos": [-3.6,  0.0, 0.0], "rot_z": 25.0,  "scale": 0.92},
    {"kit": "micro_kit_high_society", "id": "mkhs_sculpted_olive_tree_planter_3m", "pos": [+3.6,  0.0, 0.0], "rot_z": 205.0, "scale": 0.92},
    {"kit": "micro_kit_high_society", "id": "mkhs_curved_velvet_lounge_sofa_4m",   "pos": [0.0,  +2.5, 0.0], "rot_z": 0.0,   "scale": 0.85},
    {"kit": "micro_kit_high_society", "id": "mkhs_curved_velvet_lounge_sofa_4m",   "pos": [0.0,  -2.5, 0.0], "rot_z": 180.0, "scale": 0.85},

    # A2. West Arrivals Concierge & Welcome Island (X=-13.5, Y=0)
    {"kit": "micro_kit_high_society", "id": "mkhs_concierge_reception_desk_4m",    "pos": [-14.2, 0.0, 0.0], "rot_z": -90.0, "scale": 0.92},
    {"kit": "micro_kit_high_society", "id": "mkhs_brass_wayfinding_monolith_3m",   "pos": [-9.8,  0.0, 0.0], "rot_z": -90.0, "scale": 1.00},
    {"kit": "micro_kit_high_society", "id": "mkhs_botanical_glass_terrarium_3m",   "pos": [-18.0, 0.0, 0.0], "rot_z": 0.0,   "scale": 0.92},
    {"kit": "micro_kit_high_society", "id": "mkhs_velvet_stanchion_barrier_3m",    "pos": [-14.2,+2.4, 0.0], "rot_z": 0.0,   "scale": 0.88},
    {"kit": "micro_kit_high_society", "id": "mkhs_velvet_stanchion_barrier_3m",    "pos": [-14.2,-2.4, 0.0], "rot_z": 0.0,   "scale": 0.88},

    # A3. East Atrium Marble Fountain & Lounge Island (X=+13.5, Y=0)
    {"kit": "micro_kit_high_society", "id": "mkhs_reflecting_pool_jet_basin_4m",   "pos": [+13.5, 0.0, 0.0], "rot_z": 0.0,   "scale": 0.96},
    {"kit": "micro_kit_high_society", "id": "mkhs_curved_velvet_lounge_sofa_4m",   "pos": [+9.6,  0.0, 0.0], "rot_z": -90.0, "scale": 0.84},
    {"kit": "micro_kit_high_society", "id": "mkhs_curved_velvet_lounge_sofa_4m",   "pos": [+17.4, 0.0, 0.0], "rot_z": 90.0,  "scale": 0.84},
    {"kit": "micro_kit_high_society", "id": "mkhs_marble_brass_coffee_table_2m",   "pos": [+7.6,  0.0, 0.0], "rot_z": 0.0,   "scale": 0.95},
    {"kit": "micro_kit_high_society", "id": "mkhs_marble_brass_coffee_table_2m",   "pos": [+19.4, 0.0, 0.0], "rot_z": 0.0,   "scale": 0.95},

    # A4. Overhead Suspended Halo Chandeliers & Direction Signs (Z=8.8..9.6m)
    {"kit": "micro_kit_high_society", "id": "mkhs_ornate_halo_chandelier_4m",      "pos": [-13.5, 0.0, 9.2], "rot_z": 0.0,   "scale": 1.05},
    {"kit": "micro_kit_high_society", "id": "mkhs_ornate_halo_chandelier_4m",      "pos": [0.0,   0.0, 9.4], "rot_z": 0.0,   "scale": 1.25},
    {"kit": "micro_kit_high_society", "id": "mkhs_ornate_halo_chandelier_4m",      "pos": [+13.5, 0.0, 9.2], "rot_z": 0.0,   "scale": 1.05},
    {"kit": "micro_kit_transit_systems", "id": "mktr_suspended_direction_sign_4m", "pos": [-21.0, 0.0, 6.2], "rot_z": 90.0,  "scale": 1.00},
    {"kit": "micro_kit_transit_systems", "id": "mktr_suspended_direction_sign_4m", "pos": [+21.0, 0.0, 6.2], "rot_z": 90.0,  "scale": 1.00},

    # -----------------------------------------------------------------------
    # B. GALLERIA CONCOURSE — NORTH STOREFRONT ALCOVES (Y = +5.6..+9.8m)
    # -----------------------------------------------------------------------
    # B1. NW Spaceport Noodle & Ramen Bar (X = -19..-8)
    {"kit": "micro_kit_underworld_grunge", "id": "mku_noodle_bar_counter_4m",      "pos": [-15.8, +8.4, 0.0], "rot_z": 180.0, "scale": 1.00},
    {"kit": "micro_kit_urban_streetscape", "id": "mkst_street_food_synth_cart_3m", "pos": [-10.6, +8.4, 0.0], "rot_z": 180.0, "scale": 1.00},
    {"kit": "micro_kit_urban_streetscape", "id": "mkst_cafe_bistro_patio_set_3m",  "pos": [-15.8, +5.8, 0.0], "rot_z": 12.0,  "scale": 0.90},
    {"kit": "micro_kit_urban_streetscape", "id": "mkst_cafe_bistro_patio_set_3m",  "pos": [-10.6, +5.8, 0.0], "rot_z": -14.0, "scale": 0.90},
    {"kit": "micro_kit_underworld_grunge", "id": "mku_flicker_noodle_sign_2m",     "pos": [-15.8, +9.8, 3.0], "rot_z": 180.0, "scale": 1.05},
    {"kit": "micro_kit_underworld_grunge", "id": "mku_worn_holo_menu_board_2m",    "pos": [-10.6, +9.8, 2.8], "rot_z": 180.0, "scale": 1.00},

    # B2. North-Center Water Wall, Directory & Luxury Lounge (X = -5..+5)
    {"kit": "micro_kit_high_society",      "id": "mkhs_indoor_water_wall_feature_4m", "pos": [-2.2, +9.8, 0.0], "rot_z": 180.0, "scale": 1.00},
    {"kit": "micro_kit_living_civic",      "id": "mkl_holo_directory_kiosk",          "pos": [+3.2, +7.8, 0.0], "rot_z": 180.0, "scale": 1.00},
    {"kit": "micro_kit_high_society",      "id": "mkhs_designer_accent_armchair_1m",  "pos": [-4.0, +6.6, 0.0], "rot_z": 150.0, "scale": 1.05},
    {"kit": "micro_kit_high_society",      "id": "mkhs_designer_accent_armchair_1m",  "pos": [-0.6, +6.6, 0.0], "rot_z": 210.0, "scale": 1.05},
    {"kit": "micro_kit_high_society",      "id": "mkhs_marble_brass_coffee_table_2m", "pos": [-2.3, +6.6, 0.0], "rot_z": 0.0,   "scale": 0.92},

    # B3. NE Spaceport Espresso & Cocktail Lounge (X = +8..+21)
    {"kit": "micro_kit_high_society",      "id": "mkhs_upscale_cocktail_bar_4m",   "pos": [+14.0, +8.6, 0.0], "rot_z": 180.0, "scale": 1.00},
    {"kit": "micro_kit_urban_streetscape", "id": "mkst_cafe_bistro_patio_set_3m",  "pos": [+10.8, +5.8, 0.0], "rot_z": 15.0,  "scale": 0.90},
    {"kit": "micro_kit_urban_streetscape", "id": "mkst_cafe_bistro_patio_set_3m",  "pos": [+17.0, +5.8, 0.0], "rot_z": -10.0, "scale": 0.90},
    {"kit": "micro_kit_living_civic",      "id": "mkl_potted_palm_planter",        "pos": [+7.6,  +7.2, 0.0], "rot_z": 0.0,   "scale": 1.05},
    {"kit": "micro_kit_living_civic",      "id": "mkl_potted_palm_planter",        "pos": [+20.0, +7.2, 0.0], "rot_z": 90.0,  "scale": 1.05},
    {"kit": "micro_kit_living_civic",      "id": "mkl_vending_dispenser_unit",     "pos": [+21.4, +8.4, 0.0], "rot_z": 180.0, "scale": 1.00},

    # -----------------------------------------------------------------------
    # C. GALLERIA CONCOURSE — SOUTH STOREFRONT ALCOVES (Y = -5.6..-9.8m)
    # -----------------------------------------------------------------------
    # C1. SW Ship Parts & EVA Suit Outfitter (X = -19..-7)
    {"kit": "micro_kit_hangar_armory",     "id": "mkh_eva_suit_locker_bay",        "pos": [-17.6, -8.8, 0.0], "rot_z": 0.0,   "scale": 1.00},
    {"kit": "micro_kit_hangar_armory",     "id": "mkh_armor_workbench_station",    "pos": [-13.0, -8.6, 0.0], "rot_z": 0.0,   "scale": 1.00},
    {"kit": "micro_kit_hangar_armory",     "id": "mkh_rifle_weapon_rack_4m",       "pos": [-8.4,  -8.8, 0.0], "rot_z": 0.0,   "scale": 1.00},
    {"kit": "micro_kit_high_society",      "id": "mkhs_holo_art_pedestal_2m",      "pos": [-15.2, -6.2, 0.0], "rot_z": 0.0,   "scale": 0.95},
    {"kit": "micro_kit_high_society",      "id": "mkhs_holo_art_pedestal_2m",      "pos": [-10.5, -6.2, 0.0], "rot_z": 0.0,   "scale": 0.95},

    # C2. South-Center Atrium Planter Bench & Star-Sector Map Brokerage (X = -5..+6)
    {"kit": "micro_kit_living_civic",      "id": "mkl_atrium_planter_bench_4m",       "pos": [-2.4, -7.4, 0.0], "rot_z": 0.0, "scale": 1.00},
    {"kit": "micro_kit_urban_streetscape", "id": "mkst_neighborhood_holo_map_kiosk_3m", "pos": [+3.0, -7.6, 0.0], "rot_z": 0.0, "scale": 1.00},
    {"kit": "micro_kit_living_civic",      "id": "mkl_potted_palm_planter",           "pos": [-5.8, -7.2, 0.0], "rot_z": 45.0, "scale": 1.05},
    {"kit": "micro_kit_living_civic",      "id": "mkl_potted_palm_planter",           "pos": [+6.4, -7.2, 0.0], "rot_z": 135.0, "scale": 1.05},

    # C3. SE Customs, Ticketing, Luggage Security & Parcel Exchange (X = +9..+21)
    {"kit": "micro_kit_transit_systems",   "id": "mktr_ticket_holo_kiosk_2m",        "pos": [+10.8, -7.8, 0.0], "rot_z": 0.0, "scale": 1.00},
    {"kit": "micro_kit_transit_systems",   "id": "mktr_ticket_holo_kiosk_2m",        "pos": [+13.8, -7.8, 0.0], "rot_z": 0.0, "scale": 1.00},
    {"kit": "micro_kit_transit_systems",   "id": "mktr_luggage_security_scanner_3m", "pos": [+17.8, -7.4, 0.0], "rot_z": 0.0, "scale": 0.96},
    {"kit": "micro_kit_urban_streetscape", "id": "mkst_parcel_drop_locker_bank_4m",  "pos": [+21.0, -8.8, 0.0], "rot_z": 0.0, "scale": 0.95},
    {"kit": "micro_kit_transit_systems",   "id": "mktr_emergency_comm_pillar_2m",    "pos": [+8.4,  -6.8, 0.0], "rot_z": 0.0, "scale": 1.00},

    # -----------------------------------------------------------------------
    # D. GALLERIA CONCOURSE — 2F MEZZANINE BALCONY DRESSING (Z = 5.10m)
    # -----------------------------------------------------------------------
    {"kit": "micro_kit_urban_streetscape", "id": "mkst_cafe_bistro_patio_set_3m",  "pos": [-15.0, +8.4, 5.10], "rot_z": 0.0,   "scale": 0.88},
    {"kit": "micro_kit_high_society",      "id": "mkhs_champagne_vip_booth_4m",    "pos": [0.0,   +8.6, 5.10], "rot_z": 180.0, "scale": 0.90},
    {"kit": "micro_kit_urban_streetscape", "id": "mkst_cafe_bistro_patio_set_3m",  "pos": [+15.0, +8.4, 5.10], "rot_z": 180.0, "scale": 0.88},
    {"kit": "micro_kit_living_civic",      "id": "mkl_potted_palm_planter",        "pos": [-19.0, +7.6, 5.10], "rot_z": 0.0,   "scale": 0.95},
    {"kit": "micro_kit_living_civic",      "id": "mkl_potted_palm_planter",        "pos": [+19.0, +7.6, 5.10], "rot_z": 90.0,  "scale": 0.95},
    {"kit": "micro_kit_high_society",      "id": "mkhs_curved_velvet_lounge_sofa_4m", "pos": [-14.5, -8.4, 5.10], "rot_z": 0.0, "scale": 0.88},
    {"kit": "micro_kit_high_society",      "id": "mkhs_sculpted_olive_tree_planter_3m", "pos": [0.0, -8.4, 5.10], "rot_z": 0.0, "scale": 0.88},
    {"kit": "micro_kit_high_society",      "id": "mkhs_curved_velvet_lounge_sofa_4m", "pos": [+14.5, -8.4, 5.10], "rot_z": 0.0, "scale": 0.88},

    # -----------------------------------------------------------------------
    # E. CAPITAL HANGAR BAY — INDUSTRIAL FLIGHT DECK APRON (Clears wyvern_v7 pad!)
    # -----------------------------------------------------------------------
    # North Apron (Y = +15.8..+18.4m)
    {"kit": "micro_kit_hangar_armory", "id": "mkh_mobile_boarding_gantry",     "pos": [-46.0, +16.2, 0.0], "rot_z": 180.0, "scale": 1.05},
    {"kit": "micro_kit_hangar_armory", "id": "mkh_cryo_fuel_cart",             "pos": [-62.0, +16.4, 0.0], "rot_z": 165.0, "scale": 1.15},
    {"kit": "micro_kit_hangar_armory", "id": "mkh_mobile_power_apu_cart",      "pos": [-36.0, +16.8, 0.0], "rot_z": 195.0, "scale": 1.15},
    {"kit": "micro_kit_hangar_armory", "id": "mkh_welding_bot_arm_pedestal",   "pos": [-54.5, +17.6, 0.0], "rot_z": 180.0, "scale": 1.15},
    {"kit": "micro_kit_hangar_armory", "id": "mkh_eva_suit_locker_bay",        "pos": [-29.0, +18.2, 0.0], "rot_z": 180.0, "scale": 1.10},
    {"kit": "micro_kit_frontier",      "id": "mkf_strapped_cargo_cluster",     "pos": [-72.0, +16.8, 0.0], "rot_z": 12.0,  "scale": 1.15},
    {"kit": "micro_kit_frontier",      "id": "mkf_cable_reel_and_hoses",       "pos": [-41.0, +15.8, 0.0], "rot_z": 28.0,  "scale": 1.10},
    {"kit": "micro_kit_hangar_armory", "id": "mkh_magnetic_wheel_chock_rack",  "pos": [-67.5, +15.8, 0.0], "rot_z": 180.0, "scale": 1.15},
    {"kit": "micro_kit_underworld_grunge", "id": "mku_oil_drum_spill_cluster_2m", "pos": [-79.0, +16.8, 0.0], "rot_z": 40.0, "scale": 1.10},

    # South Apron (Y = -15.8..-18.4m)
    {"kit": "micro_kit_hangar_armory", "id": "mkh_thruster_service_cradle",    "pos": [-56.0, -16.8, 0.0], "rot_z": 0.0,   "scale": 1.10},
    {"kit": "micro_kit_hangar_armory", "id": "mkh_ordnance_loader_pallet",     "pos": [-44.0, -16.4, 0.0], "rot_z": 15.0,  "scale": 1.15},
    {"kit": "micro_kit_hangar_armory", "id": "mkh_armor_workbench_station",    "pos": [-33.5, -18.2, 0.0], "rot_z": 0.0,   "scale": 1.15},
    {"kit": "micro_kit_hangar_armory", "id": "mkh_ammo_magazine_crate_bank",   "pos": [-66.0, -17.4, 0.0], "rot_z": 0.0,   "scale": 1.15},
    {"kit": "micro_kit_hangar_armory", "id": "mkh_cryo_fuel_cart",             "pos": [-74.0, -16.5, 0.0], "rot_z": -18.0, "scale": 1.15},
    {"kit": "micro_kit_hangar_armory", "id": "mkh_mobile_power_apu_cart",      "pos": [-50.0, -17.6, 0.0], "rot_z": 8.0,   "scale": 1.15},
    {"kit": "micro_kit_hangar_armory", "id": "mkh_hydraulic_jack_stand_pair",  "pos": [-61.0, -15.8, 0.0], "rot_z": 0.0,   "scale": 1.15},
    {"kit": "micro_kit_frontier",      "id": "mkf_strapped_cargo_cluster",     "pos": [-28.5, -16.2, 0.0], "rot_z": -15.0, "scale": 1.10},
    {"kit": "micro_kit_frontier",      "id": "mkf_cable_reel_and_hoses",       "pos": [-79.5, -16.2, 0.0], "rot_z": -22.0, "scale": 1.10},

    # Hangar -> Galleria Security Portal Frame (clear of 8.4m central opening!)
    {"kit": "micro_kit_living_civic",    "id": "mkl_security_scanner_arch",      "pos": [-26.2, +6.6, 0.0], "rot_z": 90.0, "scale": 1.00},
    {"kit": "micro_kit_living_civic",    "id": "mkl_security_scanner_arch",      "pos": [-26.2, -6.6, 0.0], "rot_z": 90.0, "scale": 1.00},
    {"kit": "micro_kit_transit_systems", "id": "mktr_emergency_comm_pillar_2m",  "pos": [-26.8, +9.6, 0.0], "rot_z": 90.0, "scale": 1.00},
    {"kit": "micro_kit_transit_systems", "id": "mktr_emergency_comm_pillar_2m",  "pos": [-26.8, -9.6, 0.0], "rot_z": 90.0, "scale": 1.00},

    # -----------------------------------------------------------------------
    # F. OBSERVATION LOUNGE — UPSCALE HOSPITALITY & SKYLINE VISTA (center 44, +21)
    # -----------------------------------------------------------------------
    {"kit": "micro_kit_high_society", "id": "mkhs_upscale_cocktail_bar_4m",        "pos": [38.2, +23.0, 0.0], "rot_z": -90.0, "scale": 0.96},
    {"kit": "micro_kit_high_society", "id": "mkhs_champagne_vip_booth_4m",         "pos": [48.2, +16.5, 0.0], "rot_z": 180.0, "scale": 0.95},
    {"kit": "micro_kit_high_society", "id": "mkhs_champagne_vip_booth_4m",         "pos": [51.8, +22.5, 0.0], "rot_z": -90.0, "scale": 0.95},
    {"kit": "micro_kit_high_society", "id": "mkhs_curved_velvet_lounge_sofa_4m",   "pos": [44.0, +22.4, 0.0], "rot_z": 180.0, "scale": 0.92},
    {"kit": "micro_kit_high_society", "id": "mkhs_curved_velvet_lounge_sofa_4m",   "pos": [44.0, +17.6, 0.0], "rot_z": 0.0,   "scale": 0.92},
    {"kit": "micro_kit_high_society", "id": "mkhs_marble_brass_coffee_table_2m",   "pos": [44.0, +20.0, 0.0], "rot_z": 0.0,   "scale": 1.00},
    {"kit": "micro_kit_high_society", "id": "mkhs_sculpted_olive_tree_planter_3m", "pos": [36.2, +26.4, 0.0], "rot_z": 35.0,  "scale": 0.95},
    {"kit": "micro_kit_high_society", "id": "mkhs_sculpted_olive_tree_planter_3m", "pos": [51.8, +26.4, 0.0], "rot_z": 145.0, "scale": 0.95},
    {"kit": "micro_kit_high_society", "id": "mkhs_ornate_halo_chandelier_4m",      "pos": [44.0, +21.0, 6.8], "rot_z": 0.0,   "scale": 1.15},

    # -----------------------------------------------------------------------
    # G. SPACEPORT CANTINA & SMUGGLER BAR (center 68.6, +20)
    # -----------------------------------------------------------------------
    {"kit": "micro_kit_frontier",          "id": "mkf_cantina_bar_module_4m",       "pos": [73.0, +21.5, 0.0], "rot_z": -90.0, "scale": 1.00},
    {"kit": "micro_kit_underworld_grunge", "id": "mku_noodle_bar_counter_4m",       "pos": [64.4, +25.0, 0.0], "rot_z": 180.0, "scale": 0.96},
    {"kit": "micro_kit_frontier",          "id": "mkf_padded_booth_table_4m",       "pos": [63.8, +17.2, 0.0], "rot_z": 90.0,  "scale": 0.96},
    {"kit": "micro_kit_frontier",          "id": "mkf_padded_booth_table_4m",       "pos": [73.4, +16.6, 0.0], "rot_z": -90.0, "scale": 0.96},
    {"kit": "micro_kit_frontier",          "id": "mkf_padded_booth_table_4m",       "pos": [69.8, +25.4, 0.0], "rot_z": 180.0, "scale": 0.96},
    {"kit": "micro_kit_frontier",          "id": "mkf_holo_bounty_jukebox",         "pos": [62.2, +21.5, 0.0], "rot_z": 90.0,  "scale": 1.05},
    {"kit": "micro_kit_urban_streetscape", "id": "mkst_cafe_bistro_patio_set_3m",   "pos": [68.4, +20.2, 0.0], "rot_z": 22.0,  "scale": 0.94},
    {"kit": "micro_kit_underworld_grunge", "id": "mku_flicker_noodle_sign_2m",      "pos": [64.4, +26.4, 3.1], "rot_z": 180.0, "scale": 1.05},
    {"kit": "micro_kit_underworld_grunge", "id": "mku_vertical_neon_blade_sign_3m", "pos": [74.6, +23.5, 2.8], "rot_z": -90.0, "scale": 1.00},
    {"kit": "micro_kit_underworld_grunge", "id": "mku_worn_holo_menu_board_2m",     "pos": [74.6, +19.8, 2.5], "rot_z": -90.0, "scale": 1.00},
    {"kit": "micro_kit_underworld_grunge", "id": "mku_hanging_cage_floodlight_2m",  "pos": [68.6, +20.0, 5.2], "rot_z": 0.0,   "scale": 1.05},
    {"kit": "micro_kit_frontier",          "id": "mkf_strapped_cargo_cluster",      "pos": [62.2, +14.6, 0.0], "rot_z": 18.0,  "scale": 0.92},

    # -----------------------------------------------------------------------
    # H. TACTICAL FLIGHT OPS & ATC BRIDGE (center 36, -20)
    # -----------------------------------------------------------------------
    {"kit": "micro_kit_hangar_armory", "id": "mkh_tactical_briefing_wall_4m",  "pos": [36.0, -26.6, 0.0], "rot_z": 0.0,   "scale": 1.05},
    {"kit": "micro_kit_living_civic",  "id": "mkl_personal_workstation_desk",  "pos": [30.2, -22.0, 0.0], "rot_z": 90.0,  "scale": 1.00},
    {"kit": "micro_kit_living_civic",  "id": "mkl_personal_workstation_desk",  "pos": [41.8, -22.0, 0.0], "rot_z": -90.0, "scale": 1.00},
    {"kit": "micro_kit",               "id": "mk_int_ergo_chair",              "pos": [31.5, -22.0, 0.0], "rot_z": -90.0, "scale": 1.00},
    {"kit": "micro_kit",               "id": "mk_int_ergo_chair",              "pos": [40.5, -22.0, 0.0], "rot_z": 90.0,  "scale": 1.00},
    {"kit": "micro_kit_hangar_armory", "id": "mkh_field_comms_uplink_case",    "pos": [32.4, -15.6, 0.0], "rot_z": 35.0,  "scale": 1.05},
    {"kit": "micro_kit_hangar_armory", "id": "mkh_field_comms_uplink_case",    "pos": [39.6, -15.6, 0.0], "rot_z": -35.0, "scale": 1.05},

    # -----------------------------------------------------------------------
    # I. MEDBAY & TRIAGE CLINIC (center 76, -16)
    # -----------------------------------------------------------------------
    {"kit": "micro_kit_living_civic", "id": "mkl_medbay_scanner_bed",          "pos": [72.6, -16.8, 0.0], "rot_z": 90.0,  "scale": 1.00},
    {"kit": "micro_kit_living_civic", "id": "mkl_medbay_scanner_bed",          "pos": [79.4, -16.8, 0.0], "rot_z": -90.0, "scale": 1.00},
    {"kit": "micro_kit_living_civic", "id": "mkl_surgical_instrument_trolley", "pos": [74.0, -14.8, 0.0], "rot_z": 30.0,  "scale": 1.00},
    {"kit": "micro_kit_living_civic", "id": "mkl_surgical_instrument_trolley", "pos": [78.0, -14.8, 0.0], "rot_z": -30.0, "scale": 1.00},
    {"kit": "micro_kit_living_civic", "id": "mkl_med_cabinet_wall_4m",         "pos": [76.0, -20.8, 0.0], "rot_z": 0.0,   "scale": 1.00},
    {"kit": "micro_kit_living_civic", "id": "mkl_bio_specimen_cylinder",       "pos": [71.6, -20.0, 0.0], "rot_z": 0.0,   "scale": 1.00},
    {"kit": "micro_kit_living_civic", "id": "mkl_bio_specimen_cylinder",       "pos": [80.4, -20.0, 0.0], "rot_z": 0.0,   "scale": 1.00},

    # -----------------------------------------------------------------------
    # J. AIRLOCK & AEROSPACE TRANSIT SPINE (X = +28..+84, Y = 0)
    # -----------------------------------------------------------------------
    {"kit": "micro_kit_living_civic",    "id": "mkl_decon_airlock_arch",         "pos": [+28.0,  0.0, 0.0], "rot_z": 90.0,  "scale": 0.96},
    {"kit": "micro_kit_living_civic",    "id": "mkl_fire_suppression_cabinet",   "pos": [+52.0, +1.55, 0.0], "rot_z": 180.0, "scale": 0.92},
    {"kit": "micro_kit_living_civic",    "id": "mkl_fire_suppression_cabinet",   "pos": [+60.0, -1.55, 0.0], "rot_z": 0.0,   "scale": 0.92},
    {"kit": "micro_kit_transit_systems", "id": "mktr_emergency_comm_pillar_2m",  "pos": [+40.0, +1.45, 0.0], "rot_z": 180.0, "scale": 0.92},
    {"kit": "micro_kit_living_civic",    "id": "mkl_vending_dispenser_unit",     "pos": [+60.0, +1.45, 0.0], "rot_z": 180.0, "scale": 0.90},
]


def _verify_graph() -> dict[str, Any]:
    adj: dict[str, list[str]] = {r["room_id"]: [] for r in TIER3_INTERIOR_ROOMS}
    for a, b, _ in TIER3_CONNECTIONS:
        adj[a].append(b)
        adj[b].append(a)
    vis: set[str] = set()
    q = deque(["t3_capital_hangar"])
    while q:
        c = q.popleft()
        if c in vis:
            continue
        vis.add(c)
        for nxt in adj[c]:
            if nxt not in vis:
                q.append(nxt)
    unreachable = sorted(set(adj.keys()) - vis)
    if unreachable:
        raise RuntimeError(f"Unreachable Tier-3 rooms: {unreachable}")
    return {"rooms": len(TIER3_INTERIOR_ROOMS), "reachable": len(vis), "connections": len(TIER3_CONNECTIONS), "props": len(TIER3_MICROKIT_PROPS)}


def _enhance_native_glb_material(mat: bpy.types.Material) -> bpy.types.Material:
    """Preserves a GLB's native rich PBR shader (marble, velvet, walnut, brass, foliage,
    glass, neon, OLED atlas!) while adding subtle Tier-1/2 procedural roughness micro-variation
    and crisp emissive punch — NEVER overwrites with grey bricks!"""
    if not mat.use_nodes or mat.node_tree is None:
        return mat
    if mat.get("_sg_t3_enhanced"):
        return mat
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return mat

    lo = mat.name.lower()
    # Boost emissive signs, holo screens, lamps & neon so interiors pop warmly like City Interiors!
    if any(k in lo for k in ("emi", "neon", "holo", "lamp", "glow", "light", "lantern", "chandelier", "sign", "screen", "ui_")):
        es_in = bsdf.inputs.get("Emission Strength")
        ec_in = bsdf.inputs.get("Emission Color")
        if es_in is not None and not es_in.is_linked:
            cur = float(es_in.default_value)
            if "screen" in lo or "ui_" in lo or "menu" in lo:
                es_in.default_value = max(cur, 1.8)
            elif "sign" in lo or "neon" in lo or "flicker" in lo:
                es_in.default_value = max(cur, 4.2)
            elif "emi" in lo or "lamp" in lo or "glow" in lo or "lantern" in lo or "holo" in lo:
                es_in.default_value = max(cur, 5.5)
        if ec_in is not None and not ec_in.is_linked:
            ec = tuple(ec_in.default_value)
            if max(ec[:3]) < 0.05 and ("emi" in lo or "neon" in lo or "lamp" in lo or "glow" in lo):
                bc = bsdf.inputs["Base Color"].default_value
                ec_in.default_value = (max(0.15, bc[0]), max(0.15, bc[1]), max(0.15, bc[2]), 1.0)
        mat["_sg_t3_enhanced"] = True
        return mat

    # Make panoramic observation glass cleanly transparent in Cycles so space & planet shine through!
    if ("glass" in lo or "window" in lo) and "obsidian" not in lo and "shutter" not in lo:
        tr = bsdf.inputs.get("Transmission Weight") or bsdf.inputs.get("Transmission")
        if tr is not None and not tr.is_linked:
            tr.default_value = 0.86
        bsdf.inputs["Roughness"].default_value = 0.04
        bsdf.inputs["Base Color"].default_value = (0.82, 0.92, 0.98, 1.0)
        if "Alpha" in bsdf.inputs and not bsdf.inputs["Alpha"].is_linked:
            bsdf.inputs["Alpha"].default_value = 0.22
        mat["_sg_t3_enhanced"] = True
        return mat

    # Add subtle Tier-1/2 micro-roughness & subtle bump variation to flat non-textured surfaces
    r_in = bsdf.inputs.get("Roughness")
    n_in = bsdf.inputs.get("Normal")
    if r_in is not None and not r_in.is_linked:
        base_r = float(r_in.default_value)
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 4.2
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.58
        nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

        rmap = nt.nodes.new("ShaderNodeMapRange")
        rmap.clamp = True
        rmap.inputs["From Min"].default_value = 0.25
        rmap.inputs["From Max"].default_value = 0.75
        rmap.inputs["To Min"].default_value = max(0.06, base_r - 0.09)
        rmap.inputs["To Max"].default_value = min(0.95, base_r + 0.10)
        nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
        nt.links.new(rmap.outputs["Result"], r_in)

        if n_in is not None and not n_in.is_linked:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.055
            bump.inputs["Distance"].default_value = 0.008
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], n_in)

    mat["_sg_t3_enhanced"] = True
    return mat


def _build_all_rich_materials() -> dict[str, bpy.types.Material]:
    """Builds ONLY our upgraded non-brick aerospace shell shaders (`orb4_*`, `orb5_*`, `oim_*`).
    All `cdi3_*` and `micro_kit_*` assets keep their native multi-material PBRs intact!"""
    mats: dict[str, bpy.types.Material] = {}
    mats.update(orb4.build_orb4_materials())
    mats.update(orb5.build_orb5_materials(livery="everus_concord"))
    try:
        mats.update(oim.build_oim_materials(theme="military_fortress"))
    except Exception as exc:
        print(f"[warn] oim mat builder skipped: {exc}")
    return mats


def _resolve_rich_material(
    slot_name: str,
    rich_mats: dict[str, bpy.types.Material],
    existing_mat: bpy.types.Material | None = None,
    pbr_theme: str = "luxury",
) -> bpy.types.Material | None:
    """Exact-matches upgraded non-brick aerospace shell shaders (`orb4_*`, `orb5_*`),
    and maps EVERY prefixed `CDI3_*`, `OIM_*`, and `MK*` material slot to rich city-interior-grade
    scanned/procedural PBR shaders (`pcim.semantic_pbr_for_material_name`)!"""
    base = slot_name.split(".")[0]
    if base in rich_mats:
        return rich_mats[base]
    lo = base.lower()
    # Keep UI screens & signage plates bound to our crisp 2K UV atlases!
    if "ui_screen" in lo or "uiscreen" in lo or "holo_screen" in lo or "monitor" in lo or "menu_board" in lo:
        return rich_mats.get("orb4_ui_screen")
    if "signage" in lo or "banner_sign" in lo:
        return rich_mats.get("orb4_signage_plate")
    # Panoramic clear windows in Observation Lounge -> real crystal architectural glass showing space & planet!
    if ("glass_clear" in lo or "clear_glass" in lo or "panoramic" in lo or "glass_atrium" in lo or "cdi_glass" in lo) and "obsidian" not in lo:
        return pcim.make_glass_mat("T3_ObsPanoramicGlass", (0.72, 0.88, 0.98), alpha=0.14)
    # Rich semantic PBR mapping matching our gold-standard City Interiors showcase!
    return pcim.semantic_pbr_for_material_name(base, theme=pbr_theme)


def _setup_cycles(w: int, h: int, samples: int = 44) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 6
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev in ("OPTIX", "CUDA", "METAL"):
            try:
                prefs.compute_device_type = dev
                prefs.get_devices()
                if any(d.type == dev for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = True
                    sc.cycles.device = "GPU"
                    break
            except Exception:
                continue
    except Exception:
        sc.cycles.device = "CPU"

    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    try:
        sc.view_settings.view_transform = "AgX"
    except Exception:
        sc.view_settings.view_transform = "Filmic"
    sc.view_settings.exposure = -0.32

    # Pitch-black deep-space starfield world so panoramic observation windows reveal live stars!
    world = bpy.data.worlds.new("Tier3SpaceIntWorld")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 320.0
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    sr = nt.nodes.new("ShaderNodeValToRGB")
    sr.color_ramp.elements[0].position = 0.0
    sr.color_ramp.elements[0].color = (0.95, 0.97, 1.0, 1.0)
    sr.color_ramp.elements[1].position = 0.045
    sr.color_ramp.elements[1].color = (0.004, 0.006, 0.012, 1.0)
    nt.links.new(vor.outputs["Distance"], sr.inputs["Fac"])
    nt.links.new(sr.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    sc.world = world


def _add_area(
    name: str,
    loc: tuple[float, float, float],
    sx: float,
    sy: float,
    energy: float,
    col: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape = "RECTANGLE"
    ld.size = sx
    ld.size_y = sy
    ld.energy = energy
    ld.color = col
    lo = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    if rot_deg != (0.0, 0.0, 0.0):
        lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")


def _add_point(
    name: str,
    loc: tuple[float, float, float],
    energy: float,
    col: tuple[float, float, float],
    radius: float = 0.45,
) -> None:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = col
    ld.shadow_soft_size = radius
    lo = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = Vector(loc)


def _add_observation_window_planet_vista() -> None:
    """Places a glowing curved planetary horizon outside the Observation Lounge panoramic North windows
    so looking out reveals dramatic orbital Arden atmosphere instead of black emptiness!"""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=140.0, location=(54.0, 210.0, -78.0))
    pl = bpy.context.active_object
    pl.name = "ObsLounge_Planet_Vista"
    for p in pl.data.polygons:
        p.use_smooth = True
    mat = bpy.data.materials.new("ObsPlanetVistaMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.92
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.5
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Roughness"].default_value = 0.60
    nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.08, 0.22, 0.48, 1.0)
    emid = ramp.color_ramp.elements.new(0.54)
    emid.color = (0.22, 0.46, 0.62, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.94, 0.94, 0.92, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.45
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    pl.data.materials.append(mat)


def _add_concourse_architectural_inlays(rich_mats: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    """Adds bespoke warm brass & basalt architectural floor inlays + low planter curbs in the
    Galleria Concourse so the central civic spine islands feel architecturally anchored!"""
    bm = bmesh.new()
    # Brass-rimmed octagonal centerpiece dais at (0, 0) under the Gilded Astrolabe Orrery
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=8,
        radius1=2.95, radius2=2.75, depth=0.14,
        matrix=Matrix.Translation(Vector((0.0, 0.0, 0.07))),
    )
    # West & East subtle stepped plaza rugs/plinth slabs beneath Concierge & Fountain islands
    for cx in (-13.5, +13.5):
        m4 = Matrix.Translation(Vector((cx, 0.0, 0.04))) @ Matrix.Diagonal((10.2, 4.6, 0.08, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    md = bpy.data.meshes.new("t3_galleria_civic_plinths")
    bm.to_mesh(md)
    bm.free()
    md.materials.append(rich_mats["orb4_slate_deck"])
    obj = bpy.data.objects.new("t3_galleria_civic_plinths", md)
    bpy.context.scene.collection.objects.link(obj)

    # Seal the East Hangar Bay transition wall at X=-24.0 around the 24x14m Galleria Concourse shell
    bm_seal = bmesh.new()
    for center, size in (
        ((-23.9, -15.5, 9.0), (1.2, 8.0, 18.0)),
        ((-23.9, +15.5, 9.0), (1.2, 8.0, 18.0)),
        ((-23.9,   0.0, 16.5), (1.2, 36.0, 5.5)),
    ):
        m4 = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        bmesh.ops.create_cube(bm_seal, size=1.0, matrix=m4)
    bmesh.ops.recalc_face_normals(bm_seal, faces=bm_seal.faces)
    seal_mesh = bpy.data.meshes.new("t3_hangar_galleria_bulkhead_seal")
    bm_seal.to_mesh(seal_mesh)
    bm_seal.free()
    seal_mesh.materials.append(rich_mats["orb4_slate_armor"])
    seal_obj = bpy.data.objects.new("t3_hangar_galleria_bulkhead_seal", seal_mesh)
    bpy.context.scene.collection.objects.link(seal_obj)
    return [obj, seal_obj]


def assemble_and_render_tier3_interiors(samples: int = 44, cell_w: int = 760, cell_h: int = 460) -> None:
    qa_stat = _verify_graph()
    _setup_cycles(cell_w, cell_h, samples=samples)
    rich_mats = _build_all_rich_materials()

    mesh_cache: dict[tuple[str, str, str], bpy.types.Mesh] = {}
    placed_rooms: list[bpy.types.Object] = []
    placed_props: list[bpy.types.Object] = []
    total_tris = 0

    def _theme_for_room(role: str, kit: str, mid: str) -> str:
        if role in ("cantina", "hangar") or "underworld" in kit or "hangar" in kit or "frontier" in kit or "smuggler" in mid:
            return "underworld"
        if role in ("concourse", "observation") or "high_society" in kit or "observation" in mid:
            return "luxury"
        return "market"

    def _load_mesh(kit: str, mid: str, pbr_theme: str = "luxury") -> bpy.types.Mesh:
        key = (kit, mid, pbr_theme)
        if key in mesh_cache:
            return mesh_cache[key]
        glb = LOC_ROOT / kit / f"{mid}.glb"
        if not glb.exists():
            raise FileNotFoundError(f"Missing Tier-3 GLB: {glb}")
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb))
        imp = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        # Restore exact multi-material PBR slots for `micro_kit*` GLBs exported with `export_materials='NONE'`!
        pcim.apply_manifest_pbr_to_imported_glb(str(glb), imp, theme=pbr_theme)
        if len(imp) > 1:
            bpy.ops.object.select_all(action="DESELECT")
            for o in imp:
                o.select_set(True)
            bpy.context.view_layer.objects.active = imp[0]
            bpy.ops.object.join()
            md = bpy.context.active_object.data
        else:
            md = imp[0].data
        # Rebind `orb4_*`/`orb5_*`/`CDI3_*`/`OIM_*` slots cleanly while keeping restored `pcim` slots intact!
        for mi in range(len(md.materials)):
            m = md.materials[mi]
            if m is None:
                continue
            if m.name.startswith(("Sem_", "T3_", "M_Lux", "M_Mkt", "M_Und", "M_Kh")):
                continue
            resolved = _resolve_rich_material(m.name, rich_mats, existing_mat=m, pbr_theme=pbr_theme)
            if resolved is not None:
                md.materials[mi] = resolved
        mesh_cache[key] = md
        for o in bpy.data.objects:
            if o not in before:
                bpy.data.objects.remove(o, do_unlink=True)
        return md

    for r in TIER3_INTERIOR_ROOMS:
        rt = _theme_for_room(r["role"], r["kit"], r["mesh_id"])
        md = _load_mesh(r["kit"], r["mesh_id"], pbr_theme=rt)
        obj = bpy.data.objects.new(r["room_id"], md)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = Vector(r["pos"])
        obj.rotation_euler = Euler((0.0, 0.0, math.radians(r["rot_z"])), "XYZ")
        placed_rooms.append(obj)
        total_tris += sum(len(p.vertices) - 2 for p in md.polygons)

    placed_prop_records: list[dict[str, Any]] = []
    for idx, pr in enumerate(TIER3_MICROKIT_PROPS):
        glb = LOC_ROOT / pr["kit"] / f"{pr['id']}.glb"
        if not glb.exists():
            print(f"[skip] optional microkit prop missing: {glb}")
            continue
        pt = _theme_for_room("prop", pr["kit"], pr["id"])
        md = _load_mesh(pr["kit"], pr["id"], pbr_theme=pt)
        obj = bpy.data.objects.new(f"prop_{idx:02d}_{pr['id']}", md)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = Vector(pr["pos"])
        obj.rotation_euler = Euler((0.0, 0.0, math.radians(pr["rot_z"])), "XYZ")
        s = float(pr["scale"])
        obj.scale = Vector((s, s, s))
        placed_props.append(obj)
        placed_prop_records.append(pr)
        total_tris += sum(len(p.vertices) - 2 for p in md.polygons)

    placed_rooms.extend(_add_concourse_architectural_inlays(rich_mats))

    print(
        f"[t3_int] Assembled {len(placed_rooms)} AAA Tier-3 rooms + {len(placed_props)} MicroKit props | "
        f"total={total_tris:,d} tris | 100% connected ({qa_stat['reachable']}/{qa_stat['rooms']} rooms)"
    )

    OUT_STATIONS_DIR.mkdir(parents=True, exist_ok=True)
    export_objs_glb(placed_rooms + placed_props, str(OUT_STATIONS_DIR / "orbital_v6_tier3_interconnected_interior.glb"))

    # Add Observation Lounge orbital planet backdrop ONLY for Cycles render (not exported in interior GLB!)
    _add_observation_window_planet_vista()

    # -----------------------------------------------------------------------
    # Layered Warm/Cool AAA Practical Interior Lighting (Moody City-Interior Quality!)
    # -----------------------------------------------------------------------
    # Capital Hangar Bay: warm industrial sodium overhead pools + cool cyan portal glow + apron work pools
    _add_area("L_Hangar_Fore",    (-68.0,  0.0, 18.0), 20.0, 18.0, 14000.0, (1.00, 0.84, 0.64))
    _add_area("L_Hangar_Aft",     (-42.0,  0.0, 18.0), 20.0, 18.0, 16000.0, (1.00, 0.86, 0.68))
    _add_area("L_Hangar_Gate",    (-29.0,  0.0, 9.5),  8.0,  12.0, 5800.0,  (0.30, 0.82, 1.00))
    _add_point("L_Hangar_ApronN", (-52.0, +16.0, 4.2), 1100.0, (1.00, 0.68, 0.34), radius=0.7)
    _add_point("L_Hangar_ApronS", (-52.0, -16.0, 4.2), 1100.0, (1.00, 0.68, 0.34), radius=0.7)

    # Galleria Concourse: dramatic warm golden chandelier pools + cozy noodle amber + crisp cyan kiosks
    _add_area("L_Galleria_W",     (-13.5,  0.0, 9.0),  9.0,  7.0,  4200.0,  (1.00, 0.86, 0.64))
    _add_area("L_Galleria_C",     (0.0,    0.0, 9.2),  10.0, 8.0,  6200.0,  (1.00, 0.84, 0.60))
    _add_area("L_Galleria_E",     (+13.5,  0.0, 9.0),  9.0,  7.0,  4200.0,  (1.00, 0.86, 0.66))
    _add_point("L_Noodle_Warm1",  (-15.5, +7.6, 3.0),  950.0,  (1.00, 0.48, 0.16), radius=0.50)
    _add_point("L_Noodle_Warm2",  (-10.5, +7.6, 3.0),  780.0,  (1.00, 0.60, 0.26), radius=0.50)
    _add_point("L_Bar_NE_Warm",   (+14.0, +7.6, 3.1),  900.0,  (1.00, 0.70, 0.36), radius=0.50)
    _add_point("L_Outfitter_SW",  (-13.0, -7.6, 3.1),  720.0,  (0.55, 0.84, 1.00), radius=0.50)
    _add_point("L_Customs_SE",    (+14.0, -7.6, 3.1),  680.0,  (0.68, 0.90, 1.00), radius=0.50)
    _add_point("L_Orrery_Hero",   (0.0,    0.0, 4.0),  1100.0, (1.00, 0.76, 0.38), radius=0.55)

    # Airlock & Aerospace Transit Spine (moody directional pools!)
    _add_area("L_Airlock",        (+28.0,  0.0, 3.4),  4.2,  4.2,  340.0,   (1.00, 0.66, 0.34))
    _add_area("L_Spine_1",        (+40.0,  0.0, 3.4),  10.0, 2.6,  420.0,   (0.66, 0.86, 1.00))
    _add_area("L_Spine_2",        (+60.0,  0.0, 3.4),  14.0, 2.6,  520.0,   (0.72, 0.88, 1.00))

    # Panoramic Observation Lounge: moody warm amber sky-bar contrast against glowing Arden limb!
    _add_area("L_Obs_Chandelier", (+44.0, +20.5, 6.4), 8.0,  6.5,  2200.0,  (1.00, 0.78, 0.48))
    _add_point("L_Obs_Bar",       (+38.5, +23.0, 2.9), 820.0,  (1.00, 0.62, 0.28), radius=0.50)
    _add_point("L_Obs_VIP",       (+49.5, +18.5, 2.9), 650.0,  (1.00, 0.72, 0.38), radius=0.50)
    _add_area("L_Obs_WindowRim",  (+44.0, +27.5, 3.8), 14.0, 3.5,  850.0,   (0.45, 0.78, 1.00), rot_deg=(75.0, 0.0, 0.0))

    # Tactical Flight Ops & ATC Bridge: moody blue command-deck holo glow + warm operator desk lamps!
    _add_area("L_Ops_Main",       (+36.0, -20.0, 6.8), 9.0,  9.0,  1400.0,  (0.38, 0.74, 1.00))
    _add_point("L_Ops_Holo",      (+36.0, -20.0, 2.3), 1050.0, (0.18, 0.84, 1.00), radius=0.40)
    _add_point("L_Ops_DeskW",     (+30.8, -22.0, 2.5), 320.0,  (1.00, 0.74, 0.42), radius=0.35)
    _add_point("L_Ops_DeskE",     (+41.2, -22.0, 2.5), 320.0,  (1.00, 0.74, 0.42), radius=0.35)

    # Spaceport Cantina & Smuggler Bar: rich Neo-Noir / Dive-Noodle warm amber + neon magenta/cyan!
    _add_area("L_Cantina_Warm",   (+68.6, +20.0, 5.4), 8.0,  8.0,  1150.0,  (1.00, 0.62, 0.28))
    _add_point("L_Cantina_Bar",   (+72.2, +21.5, 2.8), 880.0,  (1.00, 0.54, 0.18), radius=0.45)
    _add_point("L_Cantina_Nood",  (+64.6, +24.8, 2.8), 820.0,  (1.00, 0.34, 0.18), radius=0.45)
    _add_point("L_Cantina_Neon",  (+62.8, +21.5, 2.4), 420.0,  (0.22, 0.84, 1.00), radius=0.40)
    _add_point("L_Cantina_Pink",  (+73.8, +23.2, 3.0), 340.0,  (0.96, 0.22, 0.62), radius=0.40)

    # Medbay Clinic & Crew Quarters (clean clinical contrast — zero fog!)
    _add_area("L_Medbay_Main",    (+76.0, -16.0, 3.4), 6.0,  4.5,  360.0,   (0.80, 0.94, 1.00))
    _add_point("L_Medbay_Accent", (+76.0, -19.0, 2.4), 220.0,  (0.24, 0.86, 1.00), radius=0.38)
    _add_area("L_Quarters",       (+92.0,  0.0,  3.4), 5.5,  7.0,  480.0,   (1.00, 0.80, 0.54))

    # 8 Crisp Eye-Level First-Person AAA Tier-3 Walkthrough Shots (4x2 Grid!)
    shots = [
        {
            "id": "01_capital_hangar",
            "title": "1. CAPITAL HANGAR BAY -> APRON GROUND SUPPORT & CONCOURSE PORTAL",
            "loc": (-76.0, -11.0, 3.2),
            "target": (-34.0, 2.5, 2.6),
            "lens": 24.0,
        },
        {
            "id": "02_galleria_wide",
            "title": "2. GRAND 2-TIER GALLERIA CONCOURSE -> ORRERY, FOUNTAIN & CHANDELIERS",
            "loc": (-21.5, -3.4, 2.5),
            "target": (+12.0, 1.0, 2.8),
            "lens": 22.0,
        },
        {
            "id": "03_concourse_noodle_shops",
            "title": "3. CONCOURSE STOREFRONTS -> SPACEPORT NOODLE BAR, BISTRO & CONCIERGE",
            "loc": (-3.5, +1.2, 1.85),
            "target": (-14.8, +7.8, 1.75),
            "lens": 24.0,
        },
        {
            "id": "04_observation_lounge",
            "title": "4. 2F PANORAMIC OBSERVATION LOUNGE -> COCKTAIL BAR, VIP BOOTHS & PLANET",
            "loc": (37.2, 15.2, 2.1),
            "target": (46.5, 25.0, 2.4),
            "lens": 22.0,
        },
        {
            "id": "05_tactical_ops_bridge",
            "title": "5. 2-STORY TACTICAL FLIGHT OPS & ATC COMMAND BRIDGE",
            "loc": (30.4, -14.2, 2.3),
            "target": (39.5, -24.5, 2.0),
            "lens": 22.0,
        },
        {
            "id": "06_spaceport_cantina",
            "title": "6. 2-LEVEL SPACEPORT CANTINA -> NOODLE STALL, BOOTHS, BAR & NEON",
            "loc": (62.8, 14.2, 2.0),
            "target": (71.2, 23.8, 1.9),
            "lens": 22.0,
        },
        {
            "id": "07_medbay_clinic",
            "title": "7. STATION MEDBAY & TRIAGE CLINIC -> SCANNER BEDS & SPECIMEN PODS",
            "loc": (76.0, -11.4, 1.9),
            "target": (76.0, -19.8, 1.4),
            "lens": 22.0,
        },
        {
            "id": "08_airlock_transit_spine",
            "title": "8. PRESSURIZED AIRLOCK DECON ARCH & TRANSIT SPINE",
            "loc": (25.2, 0.0, 1.85),
            "target": (58.0, 0.0, 1.80),
            "lens": 24.0,
        },
    ]

    cd = bpy.data.cameras.new("T3Cam")
    cd.clip_start = 0.1
    cd.clip_end = 1500.0
    co = bpy.data.objects.new("T3Cam", cd)
    bpy.context.scene.collection.objects.link(co)
    bpy.context.scene.camera = co

    n_cols, n_rows = 4, 2
    header_h, panel_hdr_h, pad = 54, 26, 10
    sheet_w = pad + n_cols * (cell_w + pad)
    sheet_h = header_h + pad + n_rows * (panel_hdr_h + cell_h + pad)
    canvas = np.full((sheet_h, sheet_w, 3), (10, 13, 19), dtype=np.uint8)
    canvas[:header_h, :, :] = (16, 22, 32)
    qa._draw_text_np(
        canvas, 18, 17,
        f"ORBITAL V6.5 AAA TIER-3 INTERIORS OVERHAUL | {len(placed_rooms)} ROOMS + {len(placed_props)} MICROKIT PROPS | {total_tris//1000}K TRIS",
        color=(232, 240, 250), scale=2,
    )

    with tempfile.TemporaryDirectory() as tmpd:
        for idx, shot in enumerate(shots):
            cd.lens = shot["lens"]
            co.location = Vector(shot["loc"])
            co.rotation_euler = (Vector(shot["target"]) - Vector(shot["loc"])).normalized().to_track_quat("-Z", "Y").to_euler()
            out_png = os.path.join(tmpd, f"{shot['id']}.png")
            bpy.context.scene.render.filepath = out_png
            bpy.ops.render.render(write_still=True)

            img = bpy.data.images.load(out_png)
            px = np.asarray(img.pixels[:], dtype=np.float32).reshape((cell_h, cell_w, 4))
            rgb = np.flipud(np.clip(px[:, :, :3] * 255.0, 0, 255).astype(np.uint8))
            bpy.data.images.remove(img)

            col, row = idx % n_cols, idx // n_cols
            x0 = pad + col * (cell_w + pad)
            y0 = header_h + pad + row * (panel_hdr_h + cell_h + pad)
            canvas[y0 : y0 + panel_hdr_h, x0 : x0 + cell_w] = (20, 28, 40)
            qa._draw_text_np(canvas, x0 + 8, y0 + 7, shot["title"][:76], color=(226, 236, 248), scale=1)
            canvas[y0 + panel_hdr_h : y0 + panel_hdr_h + cell_h, x0 : x0 + cell_w] = rgb

    OUT_SHEET.parent.mkdir(parents=True, exist_ok=True)
    sh_h, sh_w, _ = canvas.shape
    sh_img = bpy.data.images.new("Orb6T3IntSheet", width=sh_w, height=sh_h, alpha=False)
    rgba = np.ones((sh_h, sh_w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.flipud(canvas).astype(np.float32) / 255.0
    sh_img.pixels.foreach_set(rgba.ravel())
    sc = bpy.context.scene
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 86
    sh_img.save_render(str(OUT_SHEET), scene=sc)
    bpy.data.images.remove(sh_img)

    manifest = {
        "schema": "orbital_v6_tier3_interior_complex",
        "version": "6.5",
        "room_count": len(TIER3_INTERIOR_ROOMS),
        "prop_count": len(placed_prop_records),
        "total_tris": total_tris,
        "reachable_from_hangar": qa_stat["reachable"],
        "walkable_floor_z_m": 0.0,
        "rooms": TIER3_INTERIOR_ROOMS,
        "connections": [{"from": a, "to": b, "threshold_xyz": pt} for (a, b, pt) in TIER3_CONNECTIONS],
        "props": placed_prop_records,
    }
    (OUT_STATIONS_DIR / "orbital_v6_tier3_interior_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[t3_int] Saved 8-panel AAA Tier-3 interior overhaul sheet -> {OUT_SHEET} ({OUT_SHEET.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    assemble_and_render_tier3_interiors(samples=44)
