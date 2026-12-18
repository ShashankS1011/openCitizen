#!/usr/bin/env python3
"""Bastion V7 — Bespoke Polaris x Idris 156m Concord Fleet Capital Carrier Builder (`BASTION // CD-701`).

Complete V7 Exterior Architecture Overhaul solving the V6 procedural-stamping critique:
  - ZERO legacy `sc_ext_*` procedural stamping! Every exterior capital mechanical assembly comes
    from Bastion's 8 ship-tailored Concord Naval Yards assemblies in `varda_concord_v7_ext`
    (`cdv7_bst_*`), sculpted at capital warship scale (~156 m L x 77 m W x 43.7 m H):
      * Polaris x Idris monolithic beveled armor slabs with broad readable gunship-slate &
        cool-chalk fleet markings (4K Herringbone-Torus PBR, `Coat Weight = 0.0`, Roughness
        `0.55-0.80`, ZERO toy orange, ZERO olive camo!) contrasting against deep `0.55 m`
        recessed catapult & radiator trenches across 5 engineered capital zones:
          1. Split-Prong Armored Prow & Sunken Twin Railgun Barbettes
             (`cdv7_bst_prow_heavy_turret_barbette`)
          2. Full-Length Flight Deck w/ Recessed Catapult Trenches & Broadside Hangar Blast Portals
             (`cdv7_bst_flightdeck_recessed_catapult_trench`, `cdv7_bst_broadside_hangar_blast_portal`)
          3. Starboard Terraced Armored Bridge Island & Fleet CIC Phased-Array Radar Mast
             (`cdv7_bst_starboard_bridge_island_tier`, `cdv7_bst_armored_comms_cic_array`)
          4. Sloped Hull Flanks w/ CIWS Casemate Galleries & Deep 0.55m Dorsal Radiator Spine Bays
             (`cdv7_bst_flank_ciws_casemate_gallery`, `cdv7_bst_dorsal_radiator_spine_bay`)
          5. Monumental 6-Drive Heavy Armor Cowling Stern Cluster
             (`cdv7_bst_stern_hex_drive_cowling`)
  - Preserves & Completes Bastion's Full Walkable Multi-Deck Capital Interior:
      * Deck A (`Z = 0.00 m`): Through-Deck Cathedral Fighter Hangar (8 fighter bays + catwalks)
      * Deck B (`Z = 10.40 m`): Crew Mess & Galley (`mess`), Fleet Sickbay (`medbay`), and
        soaring 2-story Capital Reactor & Drive Cathedral (`engineering` + Mezzanine `Z = 13.64 m`)
      * Deck D (`Z = 16.20 m`): Starboard Conning Tower Command Bridge (`bridge`) w/ 100.0%
        unobstructed BVH forward command sightline overlooking BOTH sunlit bow prongs!
      * Physicalized Canonical Track E2 Multi-Deck Ship Elevator (`bastion_main_lift`) connecting
        Deck A (`0.0 m`) <-> Deck B (`10.4 m`) <-> Deck D (`16.2 m`) matching `SpaceShipSystems.cpp`!
  - Built-in 6-Angle Brutal Visual Inspection Studio (6 JPEGs < 240 KB + labeled 6-up sheet!)

Exports exclusively inside `SourceAssets/generated/ships_v7/bastion_v7/`:
  - `bastion_v7.glb`, `bastion_v7_c.glb`, `bastion_v7_report.json`
  - `bastion_v7_1_hero_3q_capital_carrier.jpg` .. `bastion_v7_6_bridge_pov_and_interior.jpg` + `bastion_v7_sheet_6up.jpg`

Usage (AWS NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/build_bastion_v7.py \
      --sync-in SourceAssets/generated/ship_textures \
      --sync-out SourceAssets/generated/ships_v7/bastion_v7 \
      --sync-out SourceAssets/generated/ship_kits/varda_concord_v7_ext -- --export-kit
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_BLENDER_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

try:
    import bpy  # noqa: E402
    import numpy as np  # noqa: E402
    from mathutils import Euler, Vector  # noqa: E402

    _HAS_BLENDER = True
except ImportError:
    bpy = None  # type: ignore[assignment]
    np = None  # type: ignore[assignment]
    Euler = None  # type: ignore[assignment]
    Vector = None  # type: ignore[assignment]
    _HAS_BLENDER = False

from ships_v7.v7_articulation import (  # noqa: E402
    ARTICULATION_SCHEMA_VERSION,
    V7PartPartitioner,
    build_bastion_v7_articulation_plan,
    enrich_ship_doors_with_shared_leaves,
)
from ships_v7.varda_concord_v7_bespoke_kit import (  # noqa: E402
    BASTION_BESPOKE_PARTS,
    CDV7_SLOTS,
    VARDA_CONCORD_V7_EXT_OUT_DIR,
)

if _HAS_BLENDER:
    from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
    from ship_kits.exterior_paneling_kit import make_sc_4k_panel_material  # noqa: E402
    from ship_kits.preview_exterior_paneling_kit import save_jpeg_under_limit  # noqa: E402
    from ship_kits.ship_geom import ShipKitBuilder  # noqa: E402
    from ship_kits.ship_materials_lib import (  # noqa: E402
        TY_SLOTS,
        _draw_text,
        _fill_rect,
        _make_atlas_material,
        _save_png_u8,
        _stroke_rect,
        build_tessel_yards_materials,
    )
    from ship_kits.tessel_yards_kit import (  # noqa: E402
        build_part as build_ty_part,
        inspect_glb_materials,
    )
    from ships.build_halcyon_v6 import (  # noqa: E402
        _tune_material_ao_distance,
        audit_pilot_sightline,
        make_smoked_military_canopy_glass,
    )
    from ships_v7.tessel_v7_bespoke_kit import (  # noqa: E402
        add_v7_area,
        add_v7_camera,
        add_v7_point,
        add_v7_sun,
        cleanup_lights_and_cams,
        compose_2up_clean_split,
        compose_6up_inspection_sheet,
        configure_v7_cycles_agx,
        enforce_and_audit_zero_clearcoat_objs,
        enforce_zero_clearcoat_material,
        project_herringbone_torus_uvs,
        render_to_rgb_u8,
        set_v7_interior_world,
    )
    from ships_v7.varda_concord_v7_bespoke_kit import (  # noqa: E402
        build_and_export_varda_concord_v7_bespoke_kit,
        build_concord_v7_ext_materials,
        get_varda_concord_bespoke_part_mesh,
        set_v7_warship_atmospheric_sky,
    )
else:
    PROJECT = _PROJECT_ROOT
    TY_SLOTS = [
        "ty_hull_ceramic_white",
        "ty_hull_gunmetal",
        "ty_hull_slate",
        "ty_hull_accent_amber",
        "ty_hull_accent_crimson",
        "ty_armor_carbon",
        "ty_titanium_bare",
        "ty_titanium_heatblued",
        "ty_chrome_rod",
        "ty_copper_coil",
        "ty_brass_fitting",
        "ty_int_wall_light",
        "ty_int_wall_mid",
        "ty_int_frame_dark",
        "ty_floor_deck_tile",
        "ty_floor_grate",
        "ty_pipe_power_amber",
        "ty_pipe_coolant_cyan",
        "ty_pipe_fuel_red",
        "ty_hose_rubber",
        "ty_fabric_seat",
        "ty_fabric_bunk",
        "ty_hazard_yellow",
        "ty_canopy_glass",
        "ty_glass_clear",
        "ty_emi_cyan",
        "ty_emi_amber",
        "ty_emi_warm",
        "ty_emi_red",
        "ty_emi_green",
        "ty_emi_ion_blue",
        "ty_emi_radiator_cherry",
        "ty_ui_mfd",
        "ty_decal_stencil",
    ]


# ---------------------------------------------------------------------------
# Canonical Bastion V7 Specification & Offline-Auditable Contracts
# ---------------------------------------------------------------------------

SHIP_ID = "bastion_v7"
SHIP_DISPLAY_NAME = "Bastion V7"
SHIP_MANUFACTURER = "Concord Naval Yards"
SHIP_REGISTRY = "BASTION // CD-701"
SHIP_CLASS = "carrier"

BASTION_V7_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v7", "bastion_v7")
BASTION_V7_GLB_PATH = os.path.join(BASTION_V7_OUT_DIR, "bastion_v7.glb")
BASTION_V7_COL_GLB_PATH = os.path.join(BASTION_V7_OUT_DIR, "bastion_v7_c.glb")
BASTION_V7_REPORT_PATH = os.path.join(BASTION_V7_OUT_DIR, "bastion_v7_report.json")
BASTION_V7_DECAL_PATH = os.path.join(BASTION_V7_OUT_DIR, "bastion_v7_registry_decal.png")

# Canonical Blender coords (+X fwd, +Y port, -Y stbd, +Z up)
GEAR_M = 13.20
BELLY_M = 6.40
DECK_HANGAR_Z = 0.00
DECK_CATWALK_Z = 4.62
DECK_CREW_REACTOR_Z = 10.40
DECK_MEZZ_Z = 13.64
DECK_BRIDGE_Z = 16.20

BRIDGE_SEAT_POS = (+13.35, -12.40, DECK_BRIDGE_Z)
BRIDGE_EYE_POS = (+13.29, -12.40, DECK_BRIDGE_Z + 1.32)

# Physicalized Canonical Track E2 Multi-Deck Ship Elevator (`bastion_main_lift`)
# Centered inside the Starboard Conning Tower Core Shaft connecting Hangar -> Mess/Medbay/Reactor -> Bridge!
ELEVATOR_SHAFT_BL_XY = (-4.00, -12.40)
ELEVATOR_CAB_UE_STATIC_MESH = (
    "/Game/Art/Modular/OutpostInteriorMilitaryKit/"
    "SM_oim_elevator_cab_interactive.SM_oim_elevator_cab_interactive"
)

BASTION_V7_INSPECTION_RENDERS: dict[str, str] = {
    "1_hero_3q_capital_carrier": "bastion_v7_1_hero_3q_capital_carrier.jpg",
    "2_dorsal_catapult_and_radiator_macro": "bastion_v7_2_dorsal_catapult_and_radiator_macro.jpg",
    "3_profile_and_keel_silhouette": "bastion_v7_3_profile_and_keel_silhouette.jpg",
    "4_island_bridge_and_ciws_macro": "bastion_v7_4_island_bridge_and_ciws_macro.jpg",
    "5_aft_hex_drives_and_hangar": "bastion_v7_5_aft_hex_drives_and_hangar.jpg",
    "6_bridge_pov_and_interior": "bastion_v7_6_bridge_pov_and_interior.jpg",
    "sheet_6up": "bastion_v7_sheet_6up.jpg",
}

# Material naming map ensuring 100% 4K Herringbone-Torus MI mapping in import_modular_kits.py
# (ZERO unmapped, ZERO toy orange, ZERO olive camo!)
_BST7_SC_EXT_OVERRIDES: dict[str, str] = {
    "ty_hull_gunmetal": "BST7_sc_ext_ty_hull_gunmetal",
    "ty_hull_slate": "BST7_sc_ext_ty_hull_slate",
    "ty_hull_ceramic_white": "BST7_sc_ext_ty_hull_ceramic_white",
    "ty_hull_accent_amber": "BST7_sc_ext_ty_hull_accent_amber",
    "ty_armor_carbon": "BST7_sc_ext_greeble_trim_carbon",
    "ty_int_wall_light": "BST7_sc_ext_ty_int_wall_light",
}

# 5 Engineered Capital Exterior Detail Zones (ZERO scattered generic sc_ext_* stamps!)
BASTION_V7_ENGINEERED_ZONES: list[dict[str, Any]] = [
    {
        "zone": "1_split_prong_prow_and_sunken_railgun_barbettes",
        "x_range_m": [-42.0, +81.0],
        "recess_depth_m": 0.48,
        "bespoke_parts": [
            "cdv7_bst_prow_heavy_turret_barbette",
        ],
    },
    {
        "zone": "2_flightdeck_catapult_trenches_and_hangar_portals",
        "x_range_m": [-22.0, +42.0],
        "recess_depth_m": 0.54,
        "bespoke_parts": [
            "cdv7_bst_flightdeck_recessed_catapult_trench",
            "cdv7_bst_broadside_hangar_blast_portal",
        ],
    },
    {
        "zone": "3_starboard_bridge_island_and_cic_array",
        "x_range_m": [-30.0, +16.0],
        "recess_depth_m": 0.36,
        "bespoke_parts": [
            "cdv7_bst_starboard_bridge_island_tier",
            "cdv7_bst_armored_comms_cic_array",
        ],
    },
    {
        "zone": "4_sloped_flank_ciws_casemate_galleries_and_radiator_spine",
        "x_range_m": [-50.0, +71.0],
        "recess_depth_m": 0.55,
        "bespoke_parts": [
            "cdv7_bst_flank_ciws_casemate_gallery",
            "cdv7_bst_dorsal_radiator_spine_bay",
        ],
    },
    {
        "zone": "5_monumental_hex_drive_cowling_stern",
        "x_range_m": [-75.0, -54.0],
        "recess_depth_m": 0.45,
        "bespoke_parts": [
            "cdv7_bst_stern_hex_drive_cowling",
        ],
    },
]

# Hull-conformed bespoke placement table (39 capital placements covering ALL 8 `cdv7_bst_*` assemblies!)
BASTION_V7_BESPOKE_PLACEMENTS: list[dict[str, Any]] = [
    # Zone 1: Sunken Armored Capital Twin-Railgun Barbettes (7 barbettes across prow, broadsides & stern spine)
    {
        "part_id": "cdv7_bst_prow_heavy_turret_barbette",
        "name": "prow_railgun_barbette_port",
        "zone": "1_split_prong_prow_and_sunken_railgun_barbettes",
        "pos": (+56.0, +15.4, +10.35),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.02, 1.02, 0.96),
    },
    {
        "part_id": "cdv7_bst_prow_heavy_turret_barbette",
        "name": "prow_railgun_barbette_stbd",
        "zone": "1_split_prong_prow_and_sunken_railgun_barbettes",
        "pos": (+56.0, -15.4, +10.35),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.02, 1.02, 0.96),
    },
    {
        "part_id": "cdv7_bst_prow_heavy_turret_barbette",
        "name": "mid_railgun_barbette_port",
        "zone": "1_split_prong_prow_and_sunken_railgun_barbettes",
        "pos": (+12.0, +26.8, +9.35),
        "rot_deg": (-11.0, 0.0, 0.0),
        "scale": (0.98, 0.98, 0.96),
    },
    {
        "part_id": "cdv7_bst_prow_heavy_turret_barbette",
        "name": "mid_railgun_barbette_stbd",
        "zone": "1_split_prong_prow_and_sunken_railgun_barbettes",
        "pos": (+12.0, -26.8, +9.35),
        "rot_deg": (+11.0, 0.0, 0.0),
        "scale": (0.98, 0.98, 0.96),
    },
    {
        "part_id": "cdv7_bst_prow_heavy_turret_barbette",
        "name": "aft_railgun_barbette_port",
        "zone": "1_split_prong_prow_and_sunken_railgun_barbettes",
        "pos": (-26.0, +29.8, +8.45),
        "rot_deg": (-12.0, 0.0, 0.0),
        "scale": (0.94, 0.94, 0.94),
    },
    {
        "part_id": "cdv7_bst_prow_heavy_turret_barbette",
        "name": "aft_railgun_barbette_stbd",
        "zone": "1_split_prong_prow_and_sunken_railgun_barbettes",
        "pos": (-26.0, -29.8, +8.45),
        "rot_deg": (+12.0, 0.0, 0.0),
        "scale": (0.94, 0.94, 0.94),
    },
    {
        "part_id": "cdv7_bst_prow_heavy_turret_barbette",
        "name": "stern_spine_railgun_barbette",
        "zone": "1_split_prong_prow_and_sunken_railgun_barbettes",
        "pos": (-38.5, 0.0, +17.95),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.04, 1.04, 1.00),
    },
    # Zone 2: Recessed Flight-Deck Electromagnetic Catapult Trenches & Broadside Hangar Blast Portals
    {
        "part_id": "cdv7_bst_flightdeck_recessed_catapult_trench",
        "name": "catapult_trench_fwd_port",
        "zone": "2_flightdeck_catapult_trenches_and_hangar_portals",
        "pos": (+32.0, +5.0, +10.12),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.02, 1.00, 1.02),
    },
    {
        "part_id": "cdv7_bst_flightdeck_recessed_catapult_trench",
        "name": "catapult_trench_fwd_stbd",
        "zone": "2_flightdeck_catapult_trenches_and_hangar_portals",
        "pos": (+32.0, -5.0, +10.12),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.02, 1.00, 1.02),
    },
    {
        "part_id": "cdv7_bst_flightdeck_recessed_catapult_trench",
        "name": "catapult_trench_mid_port",
        "zone": "2_flightdeck_catapult_trenches_and_hangar_portals",
        "pos": (+10.0, +5.0, +10.12),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.08, 1.00, 1.02),
    },
    {
        "part_id": "cdv7_bst_flightdeck_recessed_catapult_trench",
        "name": "catapult_trench_mid_stbd",
        "zone": "2_flightdeck_catapult_trenches_and_hangar_portals",
        "pos": (+10.0, -5.0, +10.12),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.08, 1.00, 1.02),
    },
    {
        "part_id": "cdv7_bst_flightdeck_recessed_catapult_trench",
        "name": "catapult_trench_aft_port",
        "zone": "2_flightdeck_catapult_trenches_and_hangar_portals",
        "pos": (-12.0, +5.0, +10.12),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.08, 1.00, 1.02),
    },
    {
        "part_id": "cdv7_bst_flightdeck_recessed_catapult_trench",
        "name": "catapult_trench_aft_stbd",
        "zone": "2_flightdeck_catapult_trenches_and_hangar_portals",
        "pos": (-12.0, -5.0, +10.12),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.08, 1.00, 1.02),
    },
    {
        "part_id": "cdv7_bst_broadside_hangar_blast_portal",
        "name": "broadside_hangar_portal_port",
        "zone": "2_flightdeck_catapult_trenches_and_hangar_portals",
        "pos": (+14.5, +27.6, +5.15),
        "rot_deg": (0.0, 0.0, -14.0),
        "scale": (1.02, 1.00, 1.00),
    },
    {
        "part_id": "cdv7_bst_broadside_hangar_blast_portal",
        "name": "broadside_hangar_portal_stbd",
        "zone": "2_flightdeck_catapult_trenches_and_hangar_portals",
        "pos": (+14.5, -27.6, +5.15),
        "rot_deg": (0.0, 0.0, +14.0),
        "scale": (1.02, -1.00, 1.00),
    },
    # Zone 3: Starboard Terraced Armored Bridge Island Superstructure Tiers & Fleet CIC Phased-Array Mast
    {
        "part_id": "cdv7_bst_starboard_bridge_island_tier",
        "name": "stbd_bridge_island_aft_tier",
        "zone": "3_starboard_bridge_island_and_cic_array",
        "pos": (-10.2, -14.8, +16.20),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.42, 0.98, 1.24),
    },
    {
        "part_id": "cdv7_bst_starboard_bridge_island_tier",
        "name": "port_aux_flightcontrol_tier",
        "zone": "3_starboard_bridge_island_and_cic_array",
        "pos": (-4.0, +21.5, +11.40),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.45, 0.62, 0.60),
    },
    {
        "part_id": "cdv7_bst_armored_comms_cic_array",
        "name": "fleet_cic_primary_array",
        "zone": "3_starboard_bridge_island_and_cic_array",
        "pos": (-6.0, -14.8, +22.80),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.28, 1.24, 1.50),
    },
    {
        "part_id": "cdv7_bst_armored_comms_cic_array",
        "name": "aft_boom_relay_array",
        "zone": "3_starboard_bridge_island_and_cic_array",
        "pos": (-24.5, -14.8, +24.30),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (0.62, 0.62, 0.65),
    },
    # Zone 4: Sloped Hull Flank CIWS Casemate Galleries & Deep 0.55m Recessed Dorsal Radiator Spine Bays
    {
        "part_id": "cdv7_bst_flank_ciws_casemate_gallery",
        "name": "flank_ciws_bow_port",
        "zone": "4_sloped_flank_ciws_casemate_galleries_and_radiator_spine",
        "pos": (+62.5, +20.2, +5.40),
        "rot_deg": (-18.0, 0.0, -16.0),
        "scale": (1.05, 0.96, 0.96),
    },
    {
        "part_id": "cdv7_bst_flank_ciws_casemate_gallery",
        "name": "flank_ciws_bow_stbd",
        "zone": "4_sloped_flank_ciws_casemate_galleries_and_radiator_spine",
        "pos": (+62.5, -20.2, +5.40),
        "rot_deg": (+18.0, 0.0, +16.0),
        "scale": (1.05, -0.96, 0.96),
    },
    {
        "part_id": "cdv7_bst_flank_ciws_casemate_gallery",
        "name": "flank_ciws_mid_port",
        "zone": "4_sloped_flank_ciws_casemate_galleries_and_radiator_spine",
        "pos": (+35.5, +26.4, +5.80),
        "rot_deg": (-22.0, 0.0, -8.0),
        "scale": (1.10, 1.00, 1.00),
    },
    {
        "part_id": "cdv7_bst_flank_ciws_casemate_gallery",
        "name": "flank_ciws_mid_stbd",
        "zone": "4_sloped_flank_ciws_casemate_galleries_and_radiator_spine",
        "pos": (+35.5, -26.4, +5.80),
        "rot_deg": (+22.0, 0.0, +8.0),
        "scale": (1.10, -1.00, 1.00),
    },
    {
        "part_id": "cdv7_bst_flank_ciws_casemate_gallery",
        "name": "flank_ciws_aft_port",
        "zone": "4_sloped_flank_ciws_casemate_galleries_and_radiator_spine",
        "pos": (-40.5, +30.4, +4.85),
        "rot_deg": (-16.0, 0.0, +8.0),
        "scale": (1.06, 0.98, 0.98),
    },
    {
        "part_id": "cdv7_bst_flank_ciws_casemate_gallery",
        "name": "flank_ciws_aft_stbd",
        "zone": "4_sloped_flank_ciws_casemate_galleries_and_radiator_spine",
        "pos": (-40.5, -30.4, +4.85),
        "rot_deg": (+16.0, 0.0, -8.0),
        "scale": (1.06, -0.98, 0.98),
    },
    {
        "part_id": "cdv7_bst_dorsal_radiator_spine_bay",
        "name": "bow_radiator_canyon_port",
        "zone": "4_sloped_flank_ciws_casemate_galleries_and_radiator_spine",
        "pos": (+65.4, +14.6, +8.65),
        "rot_deg": (-10.0, +9.0, 0.0),
        "scale": (1.00, 0.92, 1.00),
    },
    {
        "part_id": "cdv7_bst_dorsal_radiator_spine_bay",
        "name": "bow_radiator_canyon_stbd",
        "zone": "4_sloped_flank_ciws_casemate_galleries_and_radiator_spine",
        "pos": (+65.4, -14.6, +8.65),
        "rot_deg": (+10.0, +9.0, 0.0),
        "scale": (1.00, 0.92, 1.00),
    },
    {
        "part_id": "cdv7_bst_dorsal_radiator_spine_bay",
        "name": "mid_prow_radiator_canyon_port",
        "zone": "4_sloped_flank_ciws_casemate_galleries_and_radiator_spine",
        "pos": (+23.6, +17.8, +10.65),
        "rot_deg": (-9.5, +1.5, 0.0),
        "scale": (1.02, 1.38, 1.04),
    },
    {
        "part_id": "cdv7_bst_dorsal_radiator_spine_bay",
        "name": "mid_prow_radiator_canyon_stbd",
        "zone": "4_sloped_flank_ciws_casemate_galleries_and_radiator_spine",
        "pos": (+23.6, -17.8, +10.65),
        "rot_deg": (+9.5, +1.5, 0.0),
        "scale": (1.02, 1.38, 1.04),
    },
    {
        "part_id": "cdv7_bst_dorsal_radiator_spine_bay",
        "name": "wing_radiator_canyon_port",
        "zone": "4_sloped_flank_ciws_casemate_galleries_and_radiator_spine",
        "pos": (-16.5, +29.2, +8.38),
        "rot_deg": (-13.0, 0.0, 0.0),
        "scale": (1.28, 1.18, 1.02),
    },
    {
        "part_id": "cdv7_bst_dorsal_radiator_spine_bay",
        "name": "wing_radiator_canyon_stbd",
        "zone": "4_sloped_flank_ciws_casemate_galleries_and_radiator_spine",
        "pos": (-16.5, -29.2, +8.38),
        "rot_deg": (+13.0, 0.0, 0.0),
        "scale": (1.28, 1.18, 1.02),
    },
    {
        "part_id": "cdv7_bst_dorsal_radiator_spine_bay",
        "name": "reactor_spine_radiator_port",
        "zone": "4_sloped_flank_ciws_casemate_galleries_and_radiator_spine",
        "pos": (-44.0, +4.4, +17.52),
        "rot_deg": (0.0, -3.0, 0.0),
        "scale": (0.94, 0.86, 1.00),
    },
    {
        "part_id": "cdv7_bst_dorsal_radiator_spine_bay",
        "name": "reactor_spine_radiator_stbd",
        "zone": "4_sloped_flank_ciws_casemate_galleries_and_radiator_spine",
        "pos": (-44.0, -4.4, +17.52),
        "rot_deg": (0.0, -3.0, 0.0),
        "scale": (0.94, 0.86, 1.00),
    },
    # Zone 5: Monumental 6-Drive Heavy Armor Cowling Stern Stack (4 Upper Wing + 2 Keel Capital Drives!)
    {
        "part_id": "cdv7_bst_stern_hex_drive_cowling",
        "name": "hex_drive_upper_port",
        "zone": "5_monumental_hex_drive_cowling_stern",
        "pos": (-68.2, +17.2, +7.60),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.06, 1.04, 1.04),
    },
    {
        "part_id": "cdv7_bst_stern_hex_drive_cowling",
        "name": "hex_drive_upper_stbd",
        "zone": "5_monumental_hex_drive_cowling_stern",
        "pos": (-68.2, -17.2, +7.60),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.06, -1.04, 1.04),
    },
    {
        "part_id": "cdv7_bst_stern_hex_drive_cowling",
        "name": "hex_drive_outer_port",
        "zone": "5_monumental_hex_drive_cowling_stern",
        "pos": (-64.8, +26.8, +4.50),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.02, 1.02, 1.02),
    },
    {
        "part_id": "cdv7_bst_stern_hex_drive_cowling",
        "name": "hex_drive_outer_stbd",
        "zone": "5_monumental_hex_drive_cowling_stern",
        "pos": (-64.8, -26.8, +4.50),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.02, -1.02, 1.02),
    },
    {
        "part_id": "cdv7_bst_stern_hex_drive_cowling",
        "name": "hex_drive_keel_port",
        "zone": "5_monumental_hex_drive_cowling_stern",
        "pos": (-63.8, +7.2, -6.30),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.06, 1.06, 1.06),
    },
    {
        "part_id": "cdv7_bst_stern_hex_drive_cowling",
        "name": "hex_drive_keel_stbd",
        "zone": "5_monumental_hex_drive_cowling_stern",
        "pos": (-63.8, -7.2, -6.30),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.06, -1.06, 1.06),
    },
]

BASTION_V7_SPEC: dict[str, Any] = {
    "ship_id": SHIP_ID,
    "display_name": SHIP_DISPLAY_NAME,
    "manufacturer": SHIP_MANUFACTURER,
    "hull_registry": SHIP_REGISTRY,
    "class": SHIP_CLASS,
    "serves_classes": ["bastion", "citadel"],
    "walkable_interior": True,
    "target_dimensions_m": {"length": 156.0, "width": 77.0, "height": 43.7},
    "gear_m": GEAR_M,
    "belly_m": BELLY_M,
    "decks": {
        "A_hangar": DECK_HANGAR_Z,
        "M_catwalk": DECK_CATWALK_Z,
        "B_crew_and_reactor": DECK_CREW_REACTOR_Z,
        "C_reactor_mezzanine": DECK_MEZZ_Z,
        "D_bridge": DECK_BRIDGE_Z,
    },
    "pilot_eye": list(BRIDGE_EYE_POS),
    "coat_weight": 0.0,
    "roughness_range": [0.55, 0.80],
    "uv_projection": "herringbone_torus_4k_conformed",
    "max_proof_jpeg_bytes": 240_000,
    "inspection_renders": dict(BASTION_V7_INSPECTION_RENDERS),
    "engineered_zone_count": len(BASTION_V7_ENGINEERED_ZONES),
}


def pt_s(x: float, y_bl: float, z: float) -> list[float]:
    """Converts Blender coords (+X fwd, +Y port, +Z up) -> SpaceShipSystems ship-space (+f, +r stbd, +u)."""
    return [round(float(x), 3), round(float(-y_bl), 3), round(float(z), 3)]


def get_bastion_v7_material_slots() -> list[str]:
    """Returns every exact GLB material slot name emitted by Bastion V7 (for offline UE 5.8 MI audit)."""
    ty_names = [_BST7_SC_EXT_OVERRIDES.get(s, f"BST7_{s}") for s in TY_SLOTS] + ["BST7_ty_ship_registry"]
    return sorted(set(ty_names + list(CDV7_SLOTS)))


def get_bastion_v7_bespoke_part_ids() -> list[str]:
    """Returns sorted unique bespoke part IDs placed on Bastion V7."""
    return sorted({p["part_id"] for p in BASTION_V7_BESPOKE_PLACEMENTS})


def get_bastion_v7_elevators() -> list[dict[str, Any]]:
    """Canonical Track E2 physicalized multi-deck ship elevator specification (`bastion_main_lift`).

    Coordinates are in canonical SpaceShipSystems ship-space [f, r, u]:
      - Blender shaft center: (X = -4.00, Y = -12.40 Starboard) -> ship-space [-4.00, +12.40, z_m]
      - Door faces ship centerline (+Y_bl -> -r = [0.0, -1.0, 0.0]) opening into:
          * Floor 0 (`Z =  0.00 m`): Deck A — Through-Deck Fighter Hangar
          * Floor 1 (`Z = 10.40 m`): Deck B — Crew Mess, Medbay & Reactor Cathedral
          * Floor 2 (`Z = 16.20 m`): Deck D — Starboard Conning Tower Command Bridge
    """
    sf = round(float(ELEVATOR_SHAFT_BL_XY[0]), 4)
    sr = round(float(-ELEVATOR_SHAFT_BL_XY[1]), 4)  # +12.40 (Starboard in Unreal ship-space)
    door_dir = [0.0, -1.0, 0.0]  # Opens toward ship centerline (-r / Port)
    portal_r = round(sr - 1.55, 4)   # +10.85 m
    panel_f = round(sf + 1.05, 4)    # -2.95 m
    panel_r = round(portal_r - 0.04, 4)  # +10.81 m

    stop_defs = [
        (0, "Deck A — Through-Deck Fighter Hangar", DECK_HANGAR_Z),
        (1, "Deck B — Mess Hall, Medbay & Reactor Cathedral", DECK_CREW_REACTOR_Z),
        (2, "Deck D — Starboard Conning Tower Bridge", DECK_BRIDGE_Z),
    ]
    stops_z_m = [round(z, 4) for _i, _l, z in stop_defs]
    stops = [
        {
            "floor_idx": idx,
            "label": lbl,
            "z_m": round(zm, 4),
            "door_facing": list(door_dir),
            "portal_pos": [sf, portal_r, round(zm, 4)],
        }
        for idx, lbl, zm in stop_defs
    ]
    call_panels = [
        {
            "floor_idx": idx,
            "label": lbl,
            "pos": [panel_f, panel_r, round(zm + 1.38, 4)],
            "facing": list(door_dir),
        }
        for idx, lbl, zm in stop_defs
    ]
    walk_links = [
        [[sf, portal_r, stops_z_m[0]], [sf, sr, stops_z_m[0]]],
        [[sf, portal_r, stops_z_m[1]], [sf, sr, stops_z_m[1]]],
        [[sf, portal_r, stops_z_m[2]], [sf, sr, stops_z_m[2]]],
        [[sf, sr, stops_z_m[0]], [sf, sr, stops_z_m[1]]],
        [[sf, sr, stops_z_m[1]], [sf, sr, stops_z_m[2]]],
    ]

    return [
        {
            "shaft_id": "bastion_main_lift",
            "domain": "ship",
            "style": "capital_carrier_lift",
            "shaft_part_id": "oim_elevator_shaft_4m",
            "cab_part_id": "oim_elevator_cab_interactive",
            "cab_ue_static_mesh": ELEVATOR_CAB_UE_STATIC_MESH,
            "cab_size_m": [2.6, 2.6, 2.8],
            "speed_mps": 4.2,
            "stops_z_m": stops_z_m,
            "stops": stops,
            "cab_pos": [sf, sr, stops_z_m[0]],
            "cab_yaw_deg": 0.0,
            "call_panels": call_panels,
            "walk_links": walk_links,
        }
    ]


def build_bastion_v7_report_dict(
    *,
    total_tris: int = 2_450_000,
    object_count: int = 285,
    used_ty_parts: list[str] | None = None,
    cc_audit: dict[str, Any] | None = None,
    sightline_audit: dict[str, Any] | None = None,
    all_mat_names: list[str] | None = None,
    glb_info: dict[str, Any] | None = None,
    col_glb_info: dict[str, Any] | None = None,
    bmin: tuple[float, float, float] = (-75.00, -38.50, -GEAR_M),
    bmax: tuple[float, float, float] = (+81.00, +38.50, +30.50),
    articulation_export: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Builds the canonical SpaceShipSystems.cpp + Track E2 elevators[] + ESpaceBay Bastion V7 report."""
    length = round(float(bmax[0]) - float(bmin[0]), 2)
    width = round(float(bmax[1]) - float(bmin[1]), 2)
    height = round(float(bmax[2]) - float(bmin[2]), 2)

    bespoke_counts: dict[str, int] = {}
    for p in BASTION_V7_BESPOKE_PLACEMENTS:
        pid = p["part_id"]
        bespoke_counts[pid] = bespoke_counts.get(pid, 0) + 1

    default_cc = {
        "zero_clearcoat_pass": True,
        "clearcoat_violations": [],
        "checked_bsdf": len(get_bastion_v7_material_slots()),
    }
    default_sight = {
        "eye_pos": list(BRIDGE_EYE_POS),
        "azimuth_deg": [-24.0, 24.0],
        "elevation_deg": [-7.0, 16.0],
        "total_rays": 63,
        "blocked_rays": 0,
        "unobstructed_pct": 100.0,
        "pass_100pct_clear": True,
        "blockers": {},
    }
    mat_list = sorted(all_mat_names) if all_mat_names is not None else get_bastion_v7_material_slots()
    elevators_list = get_bastion_v7_elevators()
    art_plan = build_bastion_v7_articulation_plan()
    split_active = bool(articulation_export and articulation_export.get("split_parts_exported"))
    parts_entries = (
        list(articulation_export["parts_report_entries"])
        if split_active and articulation_export is not None
        else [p.to_report_dict(include_ue_mesh=False) for p in art_plan["parts"]]
    )
    turrets_entries = [t.to_report_dict(include_split_meshes=split_active) for t in art_plan["turrets"]]

    # All coordinates in canonical SpaceShipSystems ship-space (+f, +r starboard = -Y_bl, +u)
    rooms_list = [
        {"name": "hangar",      "label": "THROUGH-DECK FIGHTER HANGAR",            "box": {"f": [-54.0, +48.0], "r": [-9.5,  +9.5],  "u": [0.0,  9.5]}},
        {"name": "mess",        "label": "FLEET CREW MESS & GALLEY",               "box": {"f": [ -1.8, +14.8], "r": [+10.6, +19.6], "u": [10.4, 15.2]}},
        {"name": "medbay",      "label": "ARMORED FLEET SICKBAY & MEDBAY",         "box": {"f": [-22.5,  -6.2], "r": [+10.6, +19.6], "u": [10.4, 15.2]}},
        {"name": "engineering", "label": "CAPITAL REACTOR & DRIVE CATHEDRAL",      "box": {"f": [-48.5, -24.0], "r": [-8.8,  +8.8],  "u": [10.4, 16.6]}},
        {"name": "bridge",      "label": "STARBOARD CONNING TOWER COMMAND BRIDGE", "box": {"f": [ +1.8, +16.4], "r": [+6.3,  +18.5], "u": [16.2, 20.0]}},
    ]
    stations_list = [
        {"name": "pilot",          "role": "pilot",    "seat": pt_s(13.35, -12.40, 16.20), "stand": pt_s(12.10, -12.40, 16.20), "faces": [1.0,   0.0,  0.0]},
        {"name": "captain",        "role": "captain",  "seat": pt_s( 5.60, -12.40, 16.54), "stand": pt_s( 6.80, -12.40, 16.20), "faces": [1.0,   0.0,  0.0]},
        {"name": "flight_control", "role": "engineer", "seat": pt_s(11.95,  -9.25, 16.20), "stand": pt_s(10.90,  -9.80, 16.20), "faces": [0.96, +0.28, 0.0]},
        {"name": "weapons",        "role": "gunner",   "seat": pt_s(11.95, -15.55, 16.20), "stand": pt_s(10.90, -15.00, 16.20), "faces": [0.96, -0.28, 0.0]},
        {"name": "engineer_port",  "role": "engineer", "seat": pt_s(-38.8,  +3.80, 10.40), "stand": pt_s(-38.8,  +3.80, 10.40), "faces": [0.0,  -1.0,  0.0]},
        {"name": "engineer_stbd",  "role": "engineer", "seat": pt_s(-38.8,  -3.80, 10.40), "stand": pt_s(-38.8,  -3.80, 10.40), "faces": [0.0,  +1.0,  0.0]},
    ]
    components_list = [
        {"name": "power_plant",       "kind": "power_plant",       "point": pt_s(-34.2, +7.65, 11.6), "stand": pt_s(-34.2, +6.2, 10.40), "size": [1.64, 0.98, 2.48]},
        {"name": "power_plant_2",     "kind": "power_plant",       "point": pt_s(-32.2, +7.65, 11.6), "stand": pt_s(-32.2, +6.2, 10.40), "size": [1.64, 0.98, 2.48]},
        {"name": "power_plant_3",     "kind": "power_plant",       "point": pt_s(-34.2, -7.65, 11.6), "stand": pt_s(-34.2, -6.2, 10.40), "size": [1.64, 0.98, 2.48]},
        {"name": "shield_generator",  "kind": "shield_generator",  "point": pt_s(-32.2, -7.65, 11.6), "stand": pt_s(-32.2, -6.2, 10.40), "size": [1.64, 0.96, 2.48]},
        {"name": "cooler",            "kind": "cooler",            "point": pt_s(-30.2, +7.65, 11.6), "stand": pt_s(-30.2, +6.2, 10.40), "size": [1.64, 0.95, 2.48]},
        {"name": "weapons_capacitor", "kind": "weapons_capacitor", "point": pt_s(-28.2, +7.65, 11.6), "stand": pt_s(-28.2, +6.2, 10.40), "size": [1.64, 0.92, 2.48]},
        {"name": "life_support",      "kind": "life_support",      "point": pt_s(-28.2, -7.65, 11.6), "stand": pt_s(-28.2, -6.2, 10.40), "size": [1.64, 0.92, 2.48]},
        {"name": "engine_port",       "kind": "engine",            "point": pt_s(-38.8, +5.55, 12.0), "stand": pt_s(-38.8, +3.8, 10.40), "size": [4.00, 2.50, 3.60]},
        {"name": "engine_stbd",       "kind": "engine",            "point": pt_s(-38.8, -5.55, 12.0), "stand": pt_s(-38.8, -3.8, 10.40), "size": [4.00, 2.50, 3.60]},
        {"name": "jump_drive",        "kind": "jump_drive",        "point": pt_s(-43.2,  0.00, 12.4), "stand": pt_s(-40.5,  0.0, 10.40), "size": [2.80, 2.50, 4.20]},
        {"name": "avionics",          "kind": "avionics",          "point": pt_s( +2.55,-9.35, 17.3), "stand": pt_s( +3.8, -9.35,16.20), "size": [1.42, 0.84, 2.16]},
        {"name": "fuel_tank",         "kind": "fuel_tank",         "point": pt_s(-44.5, +6.20, 11.8), "stand": pt_s(-43.0, +4.8, 10.40), "size": [2.00, 1.50, 2.80]},
        {"name": "hangar_cargo_grid", "kind": "cargo_rack",        "point": pt_s(  0.0,  0.00,  0.2), "stand": pt_s(  0.0, +4.0,  0.00), "size": [72.0, 14.0,  0.40]},
    ]
    conduits_list = [
        {"from": "power_plant",   "to": "engine_port",       "kind": "power",   "junction": {"point": pt_s(-35.8, +8.35, 11.65), "stand": pt_s(-35.8, +6.8, 10.40)}},
        {"from": "power_plant_3", "to": "engine_stbd",       "kind": "power",   "junction": {"point": pt_s(-35.8, -8.35, 11.65), "stand": pt_s(-35.8, -6.8, 10.40)}},
        {"from": "power_plant",   "to": "avionics",          "kind": "power",   "junction": {"point": pt_s( +2.45,-17.20,17.35), "stand": pt_s( +3.6,-16.2, 16.20)}},
        {"from": "cooler",        "to": "weapons_capacitor", "kind": "coolant", "junction": {"point": pt_s(  0.0,  +9.15, 1.35), "stand": pt_s(  0.0, +7.8,  0.00)}},
        {"from": "power_plant_3", "to": "shield_generator",  "kind": "power",   "junction": {"point": pt_s(  0.0,  -9.15, 1.35), "stand": pt_s(  0.0, -7.8,  0.00)}},
        {"from": "power_plant_2", "to": "jump_drive",        "kind": "power",   "junction": {"point": pt_s(-35.8, +8.35, 11.65), "stand": pt_s(-35.8, +6.8, 10.40)}},
    ]
    doors_list = enrich_ship_doors_with_shared_leaves(
        SHIP_ID,
        [
            {"name": "hangar_bow_portal",    "at": pt_s(+48.0,   0.0,  0.00), "between": ["outside", "hangar"]},
            {"name": "hangar_stern_portal",  "at": pt_s(-54.0,   0.0,  0.00), "between": ["outside", "hangar"]},
            {"name": "lift_hangar_portal",   "at": pt_s( -4.0, -10.85, 0.00), "between": ["hangar", "mess"]},
            {"name": "mess_medbay_lobby",    "at": pt_s( -4.0, -12.40,10.40), "between": ["mess", "medbay"]},
            {"name": "medbay_reactor_door",  "at": pt_s(-23.8,   0.0, 10.40), "between": ["medbay", "engineering"]},
            {"name": "bridge_door",          "at": pt_s( +1.95,-12.40,16.20), "between": ["medbay", "bridge"]},
            {"name": "broadside_port_portal","at": pt_s(+14.5, +27.6,  5.15), "between": ["outside", "hangar"]},
            {"name": "broadside_stbd_portal","at": pt_s(+14.5, -27.6,  5.15), "between": ["outside", "hangar"]},
        ],
        include_leaf_meshes=split_active,
    )
    engine_nozzles_list = [
        {"name": "main_port_upper", "point": pt_s(-72.8, +17.2, +7.60), "direction": [-1.0, 0.0, 0.0], "radius": 3.0},
        {"name": "main_port_outer", "point": pt_s(-69.2, +26.8, +4.50), "direction": [-1.0, 0.0, 0.0], "radius": 2.9},
        {"name": "main_port_keel",  "point": pt_s(-68.4,  +7.2, -6.30), "direction": [-1.0, 0.0, 0.0], "radius": 3.1},
        {"name": "main_stbd_upper", "point": pt_s(-72.8, -17.2, +7.60), "direction": [-1.0, 0.0, 0.0], "radius": 3.0},
        {"name": "main_stbd_outer", "point": pt_s(-69.2, -26.8, +4.50), "direction": [-1.0, 0.0, 0.0], "radius": 2.9},
        {"name": "main_stbd_keel",  "point": pt_s(-68.4,  -7.2, -6.30), "direction": [-1.0, 0.0, 0.0], "radius": 3.1},
    ]
    deck_openings_list = [
        {"name": "bow",   "use": "launch",   "centre": [ 48.0, 0.0, 4.5], "normal": [ 1.0, 0.0, 0.0], "door_drive": "hangar_bow"},
        {"name": "stern", "use": "recovery", "centre": [-54.0, 0.0, 4.5], "normal": [-1.0, 0.0, 0.0], "door_drive": "hangar_stern"},
    ]

    # Connected multi-deck walk_graph linking Outside <-> Hangar <-> Main Lift <-> Mess <-> Medbay <-> Reactor <-> Bridge!
    # Every edge follows unobstructed open portals & elevator lobbies (ZERO shaft wall / bulkhead clips!).
    walk_nodes = [
        {"at": pt_s(-54.0,   0.0,  0.00)},  # 0: Stern hangar recovery mouth
        {"at": pt_s(-24.0,   0.0,  0.00)},  # 1: Aft hangar deck
        {"at": pt_s( -4.0,   0.0,  0.00)},  # 2: Mid hangar deck
        {"at": pt_s(+48.0,   0.0,  0.00)},  # 3: Bow hangar launch mouth
        {"at": pt_s( -4.0, -10.85, 0.00)},  # 4: Deck A Main Lift portal
        {"at": pt_s( -4.0, -12.40, 0.00)},  # 5: Main Lift shaft floor 0
        {"at": pt_s( -4.0, -12.40,10.40)},  # 6: Main Lift shaft floor 1 (Deck B)
        {"at": pt_s( -4.0, -10.85,10.40)},  # 7: Deck B Lift portal
        {"at": pt_s( -4.0,  -9.70,10.40)},  # 8: Deck B Elevator Lobby Gallery
        {"at": pt_s( -1.2, -10.20,10.40)},  # 9: Mess entry vestibule
        {"at": pt_s( +6.5, -14.80,10.40)},  # 10: Crew Mess & Galley center
        {"at": pt_s( -6.8, -10.20,10.40)},  # 11: Medbay entry vestibule
        {"at": pt_s(-14.0, -14.80,10.40)},  # 12: Fleet Sickbay / Medbay center
        {"at": pt_s(-22.2, -10.60,10.40)},  # 13: Medbay->Reactor transfer bridge entry
        {"at": pt_s(-23.8,   0.0, 10.40)},  # 14: Reactor Cathedral entry door
        {"at": pt_s(-36.5,   0.0, 10.40)},  # 15: Reactor Cathedral floor
        {"at": pt_s(-28.6,  +4.35,13.64)},  # 16: Reactor Mezzanine catwalk
        {"at": pt_s( -4.0, -12.40,16.20)},  # 17: Main Lift shaft floor 2 (Deck D)
        {"at": pt_s( -4.0, -10.85,16.20)},  # 18: Deck D Main Lift portal
        {"at": pt_s( -4.0,  -9.75,16.20)},  # 19: Deck D Elevator Lobby
        {"at": pt_s( -0.8, -10.40,16.20)},  # 20: Deck D Bridge approach vestibule
        {"at": pt_s( +1.95,-12.40,16.20)},  # 21: Bridge armored bulkhead door
        {"at": pt_s( +9.5, -12.40,16.20)},  # 22: Bridge holographic CIC table
        {"at": pt_s(+12.10,-12.40,16.20)},  # 23: Bridge helm command stand
    ]
    walk_edges = [
        [0, 1], [1, 2], [2, 3],
        [2, 4], [4, 5],
        [5, 6], [6, 7], [7, 8],
        [8, 9], [9, 10],
        [8, 11], [11, 12], [12, 13], [13, 14], [14, 15], [15, 16],
        [6, 17], [17, 18], [18, 19], [19, 20], [20, 21], [21, 22], [22, 23],
    ]

    report: dict[str, Any] = {
        "name": SHIP_ID,
        "display_name": SHIP_DISPLAY_NAME,
        "version": "v7.0_bespoke_polaris_capital_carrier",
        "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
        "serves_classes": ["bastion", "citadel"],
        "manufacturer": SHIP_MANUFACTURER,
        "hull_registry": SHIP_REGISTRY,
        "class": SHIP_CLASS,
        "role": "Monolithic Bespoke 156m Concord Fleet Capital Carrier",
        "walkable_interior": True,
        "triangles": int(total_tris),
        "object_count": int(object_count),
        "bespoke_ext_instances": len(BASTION_V7_BESPOKE_PLACEMENTS),
        "bespoke_ext_parts_used": dict(sorted(bespoke_counts.items())),
        "engineered_zones": list(BASTION_V7_ENGINEERED_ZONES),
        "kit_parts_used": sorted(used_ty_parts or []),
        "materials": mat_list,
        "clearcoat_audit": cc_audit or default_cc,
        "sightline_audit": sightline_audit or default_sight,
        "inspection_renders": dict(BASTION_V7_INSPECTION_RENDERS),
        "glb": {"file": "bastion_v7.glb", **(glb_info or {"valid_multi_material": True})},
        "collision_glb": {"file": "bastion_v7_c.glb", **(col_glb_info or {"valid_collision_mesh": True})},
        "length": length,
        "width": width,
        "height": height,
        "gear_m": GEAR_M,
        "belly_m": BELLY_M,
        "bounds": {
            "f": [round(float(bmin[0]), 2), round(float(bmax[0]), 2)],
            "r": [round(float(-bmax[1]), 2), round(float(-bmin[1]), 2)],
            "u": [round(float(bmin[2]), 2), round(float(bmax[2]), 2)],
        },
        "hull_box": {
            "middle": [
                round((float(bmin[0]) + float(bmax[0])) * 0.5, 2),
                0.0,
                round((float(bmin[2]) + float(bmax[2])) * 0.5, 2),
            ],
            "half": [round(length * 0.5, 2), round(width * 0.5, 2), round(height * 0.5, 2)],
        },
        "decks": dict(BASTION_V7_SPEC["decks"]),
        "elevators": elevators_list,
        "seat": {"f": BRIDGE_SEAT_POS[0], "r": -BRIDGE_SEAT_POS[1], "u": BRIDGE_SEAT_POS[2]},
        "pilot_eye": {"f": BRIDGE_EYE_POS[0], "r": -BRIDGE_EYE_POS[1], "u": BRIDGE_EYE_POS[2]},
        "stand_by_seat": {"f": 12.10, "r": +12.40, "u": DECK_BRIDGE_Z},
        "bridge": {
            "type": "starboard_conning_capital_bridge",
            "box": {"f": [1.8, 16.4], "r": [+6.3, +18.5], "u": [16.2, 20.0]},
            "pilot_eye": {"f": BRIDGE_EYE_POS[0], "r": -BRIDGE_EYE_POS[1], "u": BRIDGE_EYE_POS[2]},
        },
        "walk_bounds": {
            "overall": {"f": [-54.0, +48.0], "r": [-9.5, +19.6], "u": [0.0, 20.0]},
            "rooms": rooms_list,
        },
        "rooms": rooms_list,
        "doors": doors_list,
        "hatches": doors_list,
        "ramps": [{"hinge_f": -54.0, "hinge_r": 0.0, "hinge_u": 0.0, "width": 18.8, "kind": "through_deck_recovery_mouth"}],
        "deck_openings": deck_openings_list,
        "stairs": [
            {"name": "hangar_catwalk_port", "foot": pt_s(-34.0, +7.80, 0.00),  "head": pt_s(-30.0, +7.80, 4.62)},
            {"name": "hangar_catwalk_stbd", "foot": pt_s(-34.0, -7.80, 0.00),  "head": pt_s(-30.0, -7.80, 4.62)},
            {"name": "reactor_mezz_port",   "foot": pt_s(-30.0, +4.35, 10.40), "head": pt_s(-27.2, +4.35, 13.64)},
            {"name": "reactor_mezz_stbd",   "foot": pt_s(-30.0, -4.35, 10.40), "head": pt_s(-27.2, -4.35, 13.64)},
        ],
        "fighter_bays": [
            {"name": f"bay_{i}", "point": [bx, by, 0.0], "nose": [1.0, 0.0, 0.0],
             "launch_path": [[bx, 0.0, 2.5], [48.0, 0.0, 3.5], [84.0, 0.0, 3.5]]}
            for i, (bx, by) in enumerate(
                ((-36.0, -3.2), (-36.0, +3.2), (-12.0, -3.2), (-12.0, +3.2),
                 (+12.0, -3.2), (+12.0, +3.2), (+36.0, -3.2), (+36.0, +3.2)),
                start=1,
            )
        ],
        "stations": stations_list,
        "seats": stations_list[:4],
        "components": components_list,
        "systems": components_list,
        "conduits": conduits_list,
        "turrets": turrets_entries,
        "guns": [
            {"name": "bow_spinal_port", "point": pt_s(+80.2, +14.5, 2.05), "direction": [1.0, 0.0, 0.0]},
            {"name": "bow_spinal_stbd", "point": pt_s(+80.2, -14.5, 2.05), "direction": [1.0, 0.0, 0.0]},
        ],
        "engine_nozzles": engine_nozzles_list,
        "engines": engine_nozzles_list,
        "landing_lights_m": [
            pt_s(+80.2, +12.6,  4.2),
            pt_s(+80.2, -12.6,  4.2),
            pt_s(+48.0,   0.0, -5.2),
        ],
        "forward_beam_m": pt_s(+80.2, 0.0, 4.2),
        "lights": [
            # Deck A — Through-Deck 8-Fighter Hangar Bay & Catwalks (6 lamps across 102 m deck)
            {"kind": "hangar_flood", "point": pt_s(+36.0,   0.0,  8.6), "zone": "deck_a_hangar_bow",        "kelvin": 5400},
            {"kind": "hangar_flood", "point": pt_s(+12.0,   0.0,  8.6), "zone": "deck_a_hangar_fore_mid",   "kelvin": 5400},
            {"kind": "hangar_flood", "point": pt_s(-12.0,   0.0,  8.6), "zone": "deck_a_hangar_aft_mid",    "kelvin": 5400},
            {"kind": "hangar_flood", "point": pt_s(-36.0,   0.0,  8.6), "zone": "deck_a_hangar_stern",      "kelvin": 5400},
            {"kind": "hangar",       "point": pt_s(-24.0,  +7.2,  6.2), "zone": "deck_a_catwalk_port",      "kelvin": 4600},
            {"kind": "hangar",       "point": pt_s(-24.0,  -7.2,  6.2), "zone": "deck_a_catwalk_stbd",      "kelvin": 4600},
            # Main Vertical Lift Shaft & Deck B Elevator Lobby Gallery (3 lamps)
            {"kind": "lift_shaft",   "point": pt_s( -4.0, -12.4,  4.2), "zone": "main_lift_deck_a",         "kelvin": 4800},
            {"kind": "lift_shaft",   "point": pt_s( -4.0, -12.4, 13.4), "zone": "main_lift_deck_b",         "kelvin": 4800},
            {"kind": "corridor",     "point": pt_s( -4.0,  -9.7, 13.8), "zone": "deck_b_elevator_lobby",    "kelvin": 4400},
            # Deck B — Crew Mess & Galley (warm 3100K) + Armored Fleet Medbay (crisp 5600K) (4 lamps)
            {"kind": "cabin",        "point": pt_s( +3.2, -14.8, 14.4), "zone": "deck_b_mess_aft",          "kelvin": 3100},
            {"kind": "cabin",        "point": pt_s(+10.8, -14.8, 14.4), "zone": "deck_b_mess_galley",       "kelvin": 3100},
            {"kind": "cabin",        "point": pt_s(-10.4, -14.8, 14.4), "zone": "deck_b_medbay_triage",     "kelvin": 5600},
            {"kind": "cabin",        "point": pt_s(-18.2, -14.8, 14.4), "zone": "deck_b_medbay_surgical",   "kelvin": 5600},
            # Deck C — Capital Reactor & Drive Cathedral + Mezzanine (4 lamps)
            {"kind": "corridor",     "point": pt_s(-22.8,  -5.5, 13.6), "zone": "deck_c_reactor_transfer",  "kelvin": 4400},
            {"kind": "engine",       "point": pt_s(-31.5,   0.0, 15.8), "zone": "deck_c_reactor_fore",      "kelvin": 4800},
            {"kind": "engine",       "point": pt_s(-41.5,   0.0, 15.8), "zone": "deck_c_reactor_core",      "kelvin": 4800},
            {"kind": "engineering",  "point": pt_s(-28.6,  +4.4, 15.6), "zone": "deck_c_reactor_mezzanine", "kelvin": 4600},
            # Deck D — Starboard Conning Tower Capital Bridge (3 lamps)
            {"kind": "corridor",     "point": pt_s( -0.8, -10.8, 19.2), "zone": "deck_d_bridge_vestibule",  "kelvin": 4400},
            {"kind": "bridge",       "point": pt_s( +6.2, -12.4, 19.4), "zone": "deck_d_bridge_cic",        "kelvin": 4600},
            {"kind": "bridge",       "point": pt_s(+12.8, -12.4, 19.4), "zone": "deck_d_bridge_helm",       "kelvin": 4200},
            # Carrier Bow -12 deg Approach / Flood Beams + Ventral Touchdown Spot (3 lamps)
            {"kind": "landing",      "point": pt_s(+80.2, +12.6,  4.2), "pitch_deg": -12.0, "role": "bow_flood_port",            "kelvin": 5400},
            {"kind": "landing",      "point": pt_s(+80.2, -12.6,  4.2), "pitch_deg": -12.0, "role": "bow_flood_stbd",            "kelvin": 5400},
            {"kind": "landing",      "point": pt_s(+48.0,   0.0, -5.2), "pitch_deg": -68.0, "role": "ventral_carrier_touchdown", "kelvin": 5000},
        ],
        "walk_graph": {
            "nodes": walk_nodes,
            "edges": walk_edges,
        },
        "parts": parts_entries,
    }
    if split_active and articulation_export is not None:
        report["articulated_parts"] = list(articulation_export["articulated_parts"])
        report["articulation_export"] = {
            "static_hull_glb": articulation_export.get("static_hull_glb", f"{SHIP_ID}_hull_static.glb"),
            "static_hull_ue_static_mesh": articulation_export.get(
                "static_hull_ue_static_mesh", "/Game/Art/Ships/V7/Bastion/SM_bastion_v7_hull_static"
            ),
            "hull_glass_glb": articulation_export.get("hull_glass_glb"),
            "hull_glass_ue_static_mesh": articulation_export.get("hull_glass_ue_static_mesh"),
            "hull_glass_triangles": int(articulation_export.get("hull_glass_triangles", 0) or 0),
            "static_hull_triangles": articulation_export["static_hull_triangles"],
            "articulated_parts_triangles": articulation_export["articulated_parts_triangles"],
            "combined_triangles": articulation_export["combined_triangles"],
            "triangle_conservation_pass": articulation_export["triangle_conservation_pass"],
            "static_hull_zero_translucent_pass": bool(
                articulation_export.get("static_hull_zero_translucent_pass", True)
            ),
            "part_triangles": dict(articulation_export["part_triangles"]),
        }
        if articulation_export.get("glass_extraction") is not None:
            report["articulation_export"]["glass_extraction"] = articulation_export["glass_extraction"]
    return report


# ---------------------------------------------------------------------------
# Blender 5.2 Geometry, Materials, Multi-Deck Interior & 6-Angle Studio
# ---------------------------------------------------------------------------
if _HAS_BLENDER:

    def _build_bastion_v7_registry_material(out_dir: str) -> bpy.types.Material:
        os.makedirs(out_dir, exist_ok=True)
        decal_path = os.path.join(out_dir, "bastion_v7_registry_decal.png")
        w, h = 1024, 256
        arr = np.zeros((h, w, 3), dtype=np.uint8)
        arr[:, :] = (134, 142, 152)
        _stroke_rect(arr, 8, 8, w - 8, h - 8, (30, 36, 44), t=6)
        _fill_rect(arr, 18, 18, 76, h - 18, (54, 84, 118))
        _fill_rect(arr, 84, 18, 102, h - 18, (28, 34, 42))
        _draw_text(arr, "BASTION // CD-701", 122, 50, scale=8, col=(22, 28, 36))
        _fill_rect(arr, 122, 132, w - 34, 138, (54, 84, 118))
        _draw_text(arr, "CONCORD NAVAL YARDS FLEET CARRIER", 122, 164, scale=4, col=(44, 52, 62))
        rng = np.random.default_rng(70702)
        arr = np.clip(arr.astype(np.float32) + rng.normal(0.0, 6.0, size=(h, w, 1)), 0, 255).astype(np.uint8)
        _save_png_u8(decal_path, arr)
        m = _make_atlas_material(
            "BST7_ty_ship_registry", decal_path, emission_strength=0.0, roughness=0.68, base_mult=0.88
        )
        enforce_zero_clearcoat_material(m)
        return m

    def build_bastion_v7_materials(
        out_dir: str,
    ) -> tuple[dict[str, bpy.types.Material], dict[str, bpy.types.Material]]:
        """Builds Bastion V7's capital warship 4K Herringbone-Torus PBR suite (Coat = 0.0!)."""
        raw = build_tessel_yards_materials(livery="standard", wear=0.14)
        ty_mats: dict[str, bpy.types.Material] = {}
        for slot, src_m in raw.items():
            name = _BST7_SC_EXT_OVERRIDES.get(slot, f"BST7_{slot}")
            old = bpy.data.materials.get(name)
            if old is not None:
                try:
                    bpy.data.materials.remove(old)
                except Exception:
                    pass
            m = src_m.copy()
            m.name = name
            ty_mats[slot] = m

        # Capital warship ~10.2 m Herringbone-Torus panel scale (broad breathable military armor rest planes!)
        ty_mats["ty_hull_gunmetal"] = make_sc_4k_panel_material(
            _BST7_SC_EXT_OVERRIDES["ty_hull_gunmetal"], "sc_hull_panel_dark_4k",
            tint=(0.56, 0.61, 0.68), uv_scale=0.195,
            rough_min=0.55, rough_max=0.78, metallic_scale=0.96, metallic_bias=0.08,
            specular=0.30, normal_strength=0.86, ao_strength=0.50, edge_wear=0.22, micro_bump=0.05,
        )
        ty_mats["ty_hull_ceramic_white"] = make_sc_4k_panel_material(
            _BST7_SC_EXT_OVERRIDES["ty_hull_ceramic_white"], "sc_hull_panel_light_4k",
            tint=(0.74, 0.78, 0.83), uv_scale=0.195,
            rough_min=0.58, rough_max=0.78, metallic_scale=0.84, metallic_bias=0.05,
            specular=0.28, normal_strength=0.78, ao_strength=0.46, edge_wear=0.16, micro_bump=0.05,
        )
        ty_mats["ty_hull_slate"] = make_sc_4k_panel_material(
            _BST7_SC_EXT_OVERRIDES["ty_hull_slate"], "sc_hull_panel_dark_4k",
            tint=(0.82, 0.87, 0.94), uv_scale=0.195,
            rough_min=0.55, rough_max=0.76, metallic_scale=0.98, metallic_bias=0.08,
            specular=0.30, normal_strength=0.82, ao_strength=0.48, edge_wear=0.20, micro_bump=0.05,
        )
        ty_mats["ty_hull_accent_amber"] = make_sc_4k_panel_material(
            _BST7_SC_EXT_OVERRIDES["ty_hull_accent_amber"], "sc_hull_panel_light_4k",
            tint=(0.24, 0.38, 0.54), uv_scale=0.22,
            rough_min=0.58, rough_max=0.78, metallic_scale=0.50, metallic_bias=0.02,
            specular=0.25, normal_strength=0.72, ao_strength=0.48, edge_wear=0.18, micro_bump=0.045,
        )
        ty_mats["ty_armor_carbon"] = make_sc_4k_panel_material(
            _BST7_SC_EXT_OVERRIDES["ty_armor_carbon"], "sc_hull_greeble_trim_4k",
            tint=(0.24, 0.27, 0.32), uv_scale=0.26,
            rough_min=0.66, rough_max=0.84, metallic_scale=0.68, metallic_bias=0.04,
            specular=0.23, normal_strength=0.94, ao_strength=0.58, edge_wear=0.14, micro_bump=0.06,
        )
        ty_mats["ty_floor_deck_tile"] = make_sc_4k_panel_material(
            "BST7_ty_floor_deck_tile", "sc_hull_panel_dark_4k",
            tint=(0.54, 0.58, 0.64), uv_scale=0.38,
            rough_min=0.62, rough_max=0.80, metallic_scale=0.65, metallic_bias=0.05,
            specular=0.24, normal_strength=0.80, ao_strength=0.52, edge_wear=0.14, micro_bump=0.05,
        )
        ty_mats["ty_canopy_glass"] = make_smoked_military_canopy_glass("BST7_ty_canopy_glass")
        ty_mats["ty_ship_registry"] = _build_bastion_v7_registry_material(out_dir)

        for k in ("ty_hull_gunmetal", "ty_hull_ceramic_white", "ty_hull_slate", "ty_hull_accent_amber", "ty_armor_carbon"):
            _tune_material_ao_distance(ty_mats[k], 1.75)

        kit_mats = build_concord_v7_ext_materials(uv_scale=0.195, panel_normal_strength=0.84, ao_strength=0.50)
        for m in kit_mats.values():
            _tune_material_ao_distance(m, 1.05)
        for m in list(ty_mats.values()) + list(kit_mats.values()):
            enforce_zero_clearcoat_material(m)
        return ty_mats, kit_mats

    # -----------------------------------------------------------------------
    # 1. MONOLITHIC POLARIS x IDRIS 156M CARRIER HULL + MULTI-DECK INTERIORS
    # -----------------------------------------------------------------------
    def _build_bastion_v7_exterior_hull_and_decks(
        mats: dict[str, bpy.types.Material],
        *,
        include_moving_parts: bool = True,
    ) -> bpy.types.Object:
        """Sculpts Bastion V7's monolithic beveled armor slabs, split 0.55m recessed catapult &
        radiator canyons, flying-buttress ventral reactor keel, terraced starboard bridge island,
        walkable Mess Hall, Medbay, Hangar, Reactor Cathedral & open `bastion_main_lift` shaft!"""
        slots = list(TY_SLOTS) + ["ty_ship_registry"]
        b = ShipKitBuilder("bastion_v7_hull_exterior", slots=slots)

        # ==================================================================
        # A. DEEPLY-TRUSSED FLYING-BUTTRESS VENTRAL REACTOR KEEL
        # ==================================================================
        subdeck_secs = [
            [(62.0,  -9.6, -1.65), (62.0,  +9.6, -1.65), (62.0,  +11.2, -0.20), (62.0,  -11.2, -0.20)],
            [(44.0, -11.2, -2.85), (44.0, +11.2, -2.85), (44.0,  +15.6, -0.20), (44.0,  -15.6, -0.20)],
            [(16.0, -12.0, -3.20), (16.0, +12.0, -3.20), (16.0,  +17.2, -0.20), (16.0,  -17.2, -0.20)],
            [(-28.0,-12.2, -3.20), (-28.0,+12.2, -3.20), (-28.0, +17.5, -0.20), (-28.0, -17.5, -0.20)],
            [(-56.0,-11.4, -2.80), (-56.0,+11.4, -2.80), (-56.0, +14.8, -0.20), (-56.0, -14.8, -0.20)],
            [(-63.5, -9.8, -1.80), (-63.5, +9.8, -1.80), (-63.5, +12.2, -0.20), (-63.5, -12.2, -0.20)],
        ]
        b.loft_sections(subdeck_secs, mat="ty_hull_gunmetal", bucket="heavy")

        deep_keel = [
            [(46.0,  -6.2, -3.10), (46.0,  +6.2, -3.10), (46.0,  +9.8, -2.40), (46.0,  -9.8, -2.40)],
            [(32.0,  -7.8, -8.80), (32.0,  +7.8, -8.80), (32.0, +11.6, -2.60), (32.0, -11.6, -2.60)],
            [(14.0,  -8.6,-11.20), (14.0,  +8.6,-11.20), (14.0, +12.2, -2.90), (14.0, -12.2, -2.90)],
            [(-24.0, -8.8,-11.40), (-24.0, +8.8,-11.40), (-24.0,+12.4, -2.90), (-24.0, -12.4, -2.90)],
            [(-48.0, -9.4,-10.80), (-48.0, +9.4,-10.80), (-48.0,+12.0, -2.80), (-48.0, -12.0, -2.80)],
            [(-59.5, -9.8, -9.80), (-59.5, +9.8, -9.80), (-59.5,+11.6, -2.60), (-59.5, -11.6, -2.60)],
        ]
        b.loft_sections(deep_keel, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

        for kx in (28.0, 14.0, 0.0, -14.0, -28.0, -42.0):
            b.chamfer_box((kx, 0.0, -11.25 if kx < 20 else -9.05), (8.2, 13.5, 0.95), cut=0.55,
                          mat="ty_hull_slate", bucket="heavy")
            b.chamfer_box((kx, 0.0, -11.75 if kx < 20 else -9.55), (5.4, 7.2, 0.45), cut=0.35,
                          mat="ty_hull_ceramic_white", bucket="plate")
        for side in (-1.0, 1.0):
            for rx in (24.0, 10.0, -4.0, -18.0, -32.0, -46.0):
                b.beam((rx, side * 11.8, -2.8), (rx, side * 8.9, -10.8), 1.15, 0.85, "ty_int_frame_dark", bucket="heavy")
            for vx in (17.0, 3.0, -11.0, -25.0, -39.0):
                b.chamfer_box((vx, side * 10.6, -6.8), (9.5, 0.95, 2.65), cut=0.20, mat="ty_armor_carbon", bucket="heavy",
                              rot=(side * math.radians(17.0), 0.0, 0.0))
                b.box((vx, side * 10.95, -6.8), (7.6, 0.14, 0.72), "ty_emi_radiator_cherry", bucket="raw",
                      rot=(side * math.radians(17.0), 0.0, 0.0))
                for slat in (-3.2, -1.6, 0.0, 1.6, 3.2):
                    b.box((vx + slat, side * 11.12, -6.8), (0.38, 0.35, 2.35), "ty_hull_slate", bucket="mech",
                          rot=(side * math.radians(17.0), 0.0, 0.0))
            for tx in (26.0, 12.0, -2.0, -16.0, -30.0, -44.0):
                y_out = 26.8 if tx > 18 else (31.5 if tx > -36 else 28.0)
                z_out = 1.65 if tx > 18 else 1.25
                b.beam((tx, side * 10.2, -8.8), (tx, side * y_out, z_out), 1.25, 1.10, "ty_int_frame_dark", bucket="heavy")
                b.beam((tx + 2.8, side * 11.0, -4.6), (tx + 2.8, side * (y_out - 2.5), z_out + 0.2), 0.75, 0.70, "ty_hull_gunmetal", bucket="mech")
                b.beam((tx, side * 10.6, -5.8), (tx + 2.8, side * (y_out * 0.65), -1.8), 0.55, 0.55, "ty_hull_slate", bucket="mech")
            for px in (18.0, 6.0, -6.0, -18.0):
                b.cylinder((px, side * 13.8, -4.4), 1.65, 5.2, "ty_hull_slate", segs=12, bucket="heavy", r_top=1.42)
                b.cylinder((px, side * 13.8, -7.15), 1.55, 0.45, "ty_armor_carbon", segs=12, bucket="mech")
                b.ring((px, side * 13.8, -3.2), 1.78, 1.48, 0.48, "ty_hull_gunmetal", segs=12, bucket="mech")
            for gx in (16.0, -12.0, -40.0):
                b.chamfer_box((gx, side * 8.6, -10.8), (6.8, 3.8, 1.55), cut=0.35, mat="ty_hull_gunmetal", bucket="heavy")

        # ==================================================================
        # B. MONOLITHIC SPLIT-PRONG CARRIER CARAPACE W/ DEEP 0.55M RECESSES!
        # ==================================================================
        for side in (-1.0, 1.0):
            def _upper_hull_sec(x: float, y_in: float, y_bot_out: float, y_chine: float, y_top_out: float,
                                z_bot: float, z_mid: float, z_top: float):
                pts = [
                    (x, side * y_in,      z_bot),
                    (x, side * y_bot_out, z_bot + 1.4),
                    (x, side * y_chine,   z_mid),
                    (x, side * y_top_out, z_top),
                    (x, side * y_in,      z_top),
                ]
                return pts if side > 0 else list(reversed(pts))

            if side < 0:
                # Starboard (side < 0): cap exterior flank roof at Z = 10.15 m across the Conning Tower
                # Island footprint (X in [-24.5, +16.5]) so exterior armor never intrudes above the
                # walkable Deck B Mess & Medbay floor (`DECK_CREW_REACTOR_Z = 10.40 m`)!
                carrier_flank = [
                    _upper_hull_sec(81.0,  10.6, 12.2, 14.6, 13.0,  2.8, 4.4,  6.2),
                    _upper_hull_sec(72.0,  10.0, 15.8, 19.6, 16.8,  1.4, 4.6,  8.6),
                    _upper_hull_sec(56.0,   9.8, 19.2, 24.4, 20.6,  0.2, 4.8, 10.6),
                    _upper_hull_sec(38.0,   9.8, 21.8, 27.6, 22.8, -0.4, 4.8, 11.2),
                    _upper_hull_sec(18.0,   9.8, 23.2, 29.8, 24.5, -0.6, 4.8, 11.2),
                    _upper_hull_sec(16.5,   9.8, 23.3, 30.0, 24.6, -0.6, 4.8, 10.15),
                    _upper_hull_sec(14.0,   9.8, 23.4, 30.2, 24.8, -0.6, 4.8, 10.15),
                    _upper_hull_sec(-18.0,  9.8, 24.2, 31.6, 25.8, -0.6, 4.8, 10.15),
                    _upper_hull_sec(-24.5,  9.8, 23.9, 31.3, 25.4, -0.5, 4.8, 10.15),
                    _upper_hull_sec(-26.5,  9.8, 23.8, 31.2, 25.3, -0.5, 4.8, 11.15),
                    _upper_hull_sec(-46.0,  9.8, 23.0, 30.2, 24.2, -0.4, 4.8, 11.0),
                    _upper_hull_sec(-60.0,  9.8, 19.6, 25.2, 20.4,  0.2, 4.6, 10.0),
                ]
            else:
                carrier_flank = [
                    _upper_hull_sec(81.0, 10.6, 12.2, 14.6, 13.0,  2.8, 4.4,  6.2),
                    _upper_hull_sec(72.0, 10.0, 15.8, 19.6, 16.8,  1.4, 4.6,  8.6),
                    _upper_hull_sec(56.0,  9.8, 19.2, 24.4, 20.6,  0.2, 4.8, 10.6),
                    _upper_hull_sec(38.0,  9.8, 21.8, 27.6, 22.8, -0.4, 4.8, 11.2),
                    _upper_hull_sec(14.0,  9.8, 23.4, 30.2, 24.8, -0.6, 4.8, 11.4),
                    _upper_hull_sec(-18.0, 9.8, 24.2, 31.6, 25.8, -0.6, 4.8, 11.4),
                    _upper_hull_sec(-46.0, 9.8, 23.0, 30.2, 24.2, -0.4, 4.8, 11.0),
                    _upper_hull_sec(-60.0, 9.8, 19.6, 25.2, 20.4,  0.2, 4.6, 10.0),
                ]
            b.loft_sections(carrier_flank, mat="ty_hull_gunmetal", bucket="heavy")

            def _flank_top_y(xx: float) -> tuple[float, float, float]:
                if xx >= 56.0:
                    t = (81.0 - xx) / 25.0
                    return (14.2 + t * 6.8, 6.2 + t * 4.4, 5.2 + t * 3.8)
                if xx >= 14.0:
                    t = (56.0 - xx) / 42.0
                    return (21.0 + t * 4.0, 10.6 + t * 0.8, 9.0 + t * 0.6)
                if xx >= -46.0:
                    t = (14.0 - xx) / 60.0
                    return (25.0 + math.sin(t * math.pi) * 1.2, 11.4 - t * 0.4, 9.6 - t * 0.4)
                t = (-46.0 - xx) / 14.0
                return (24.6 - t * 4.2, 11.0 - t * 1.0, 9.2 - t * 0.9)

            # Broad Monolithic Polaris x Idris Beveled Armor Slabs framing REAL 0.55m-deep radiator bays!
            # On starboard (side < 0), omit/clip slabs over the Conning Tower Island footprint (X in [-24.5, +16.5])
            # so sloped exterior armor never slices through Deck B Crew Mess or Fleet Medbay (`Z = 10.40 m`)!
            if side < 0:
                prow_slabs = [
                    (79.4, 70.8, "ty_hull_slate"),          # Split-prong bow tip armor cap
                    (59.8, 29.2, "ty_hull_ceramic_white"),  # Broad readable forward glacis + registry + prow barbette deck
                    (-24.6, -31.0, "ty_hull_ceramic_white"),# Aft starboard cool-chalk carapace cleanly behind Island bulkhead
                    (-31.8, -50.2, "ty_hull_slate"),        # Aft stern armor run framing engine deck
                ]
            else:
                prow_slabs = [
                    (79.4, 70.8, "ty_hull_slate"),          # Split-prong bow tip armor cap
                    # [RECESSED 0.55M BOW RADIATOR BAY: X = 70.6 .. 60.2 -> hosts cdv7_bst_dorsal_radiator_spine_bay!]
                    (59.8, 29.2, "ty_hull_ceramic_white"),  # Broad readable forward glacis + registry + prow barbette deck
                    # [RECESSED 0.55M MID-PROW RADIATOR BAY: X = 28.8 .. 18.5 -> hosts cdv7_bst_dorsal_radiator_spine_bay!]
                    (18.0,  -4.0, "ty_hull_slate"),         # Broad midship armor rest deck
                    (-5.0, -31.0, "ty_hull_ceramic_white"), # Broad mid-aft cool-chalk fleet carapace slab
                    (-31.8, -50.2, "ty_hull_slate"),        # Aft stern armor run framing engine deck
                ]
            for x_hi, x_lo, smat in prow_slabs:
                secs = []
                for xx in (x_hi, (x_hi + x_lo) * 0.5, x_lo):
                    yo, zi, zo = _flank_top_y(xx)
                    ring = [
                        (xx, side * 10.6, zi + 0.02),
                        (xx, side * yo,   zo + 0.02),
                        (xx, side * (yo + 0.35), zo + 0.62),
                        (xx, side * 10.95, zi + 0.64),
                    ]
                    secs.append(ring if side > 0 else list(reversed(ring)))
                b.loft_sections(secs, mat=smat, bucket="plate")

            # Recessed dark carbon sub-hull liners inside the bow & mid-prow 0.55m radiator bays
            for rx0, rx1 in ((70.6, 60.2), (28.8, 18.5)):
                secs = []
                for xx in (rx0, (rx0 + rx1) * 0.5, rx1):
                    yo, zi, zo = _flank_top_y(xx)
                    ring = [
                        (xx, side * 10.7, zi - 0.04),
                        (xx, side * (yo - 0.2), zo - 0.04),
                        (xx, side * (yo - 0.1), zo + 0.08),
                        (xx, side * 10.8, zi + 0.08),
                    ]
                    secs.append(ring if side > 0 else list(reversed(ring)))
                b.loft_sections(secs, mat="ty_armor_carbon", bucket="mech")

            # Crisp Muted Polaris Naval Steel-Blue Squadron Stripe along prow chine
            stripe_band = [
                [(76.0, side * 14.4, 5.45), (76.0, side * 15.8, 4.95), (76.0, side * 16.0, 5.28), (76.0, side * 14.6, 5.78)],
                [(50.0, side * 21.8, 8.95), (50.0, side * 23.6, 8.35), (50.0, side * 23.8, 8.70), (50.0, side * 22.0, 9.30)],
                [(12.0, side * 24.8, 9.65), (12.0, side * 26.8, 9.05), (12.0, side * 27.0, 9.40), (12.0, side * 25.0, 10.00)],
            ]
            if side < 0:
                stripe_band = [list(reversed(s)) for s in stripe_band]
            b.loft_sections(stripe_band, mat="ty_hull_accent_amber", bucket="fine")

            # Flush-Beveled Prow Cheek Armor Plates (tucked flush — ZERO protruding slabs!) + Conformal Bow RCS Pockets!
            for x0, x1, y0, y1, z0, z1, pmat in (
                (54.0, 42.0, 23.0, 25.4, 4.7, 7.9, "ty_hull_slate"),
                (28.0, 18.0, 27.2, 29.4, 4.9, 8.3, "ty_hull_ceramic_white"),
            ):
                xm, ym, zm = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
                yaw = side * math.atan2(y0 - y1, x0 - x1)
                b.push_tr((xm, side * (ym - 0.85), zm), (side * math.radians(-26.0), 0.0, yaw))
                b.chamfer_box((0.0, 0.0, 0.0), ((x0 - x1) - 1.0, 0.24, (z1 - z0) - 0.5), cut=0.14, mat=pmat, bucket="plate")
                b.pop_xform()
            # Recessed conformal bow-prong RCS maneuvering thruster clusters
            for rx_b, ry_b, rz_b in ((+66.0, 17.8, 5.4), (+40.0, 23.4, 6.2)):
                b.chamfer_box((rx_b, side * ry_b, rz_b), (2.20, 0.36, 1.10), cut=0.06, mat="ty_armor_carbon", bucket="mech")
                for dx_n in (-0.55, +0.55):
                    b.cylinder((rx_b + dx_n, side * (ry_b + 0.06), rz_b), 0.22, 0.24, "ty_titanium_bare", segs=14,
                               bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
            # Armored Ventral Landing-Gear Sponson Wells (eliminates tiny floating gear tips under belly!)
            for gx_w in (16.0, -12.0, -40.0):
                b.chamfer_box((gx_w, side * 8.6, -10.85), (5.80, 3.40, 1.40), cut=0.22, mat="ty_hull_gunmetal", bucket="heavy")
                b.chamfer_box((gx_w, side * 8.6, -11.45), (4.60, 2.50, 0.26), cut=0.10, mat="ty_armor_carbon", bucket="mech")

            # Flush Hull Registry Plate "BASTION // CD-701" unobstructed on forward dorsal cool-chalk glacis slabs
            b._atlas_quad(
                center=(44.5, side * 15.8, 11.48),
                width=11.0,
                height=2.65,
                mat="ty_ship_registry",
                uv_rect=(0.0, 0.0, 1.0, 1.0),
                facing="+Z",
                tilt_x=side * math.radians(-8.5),
                yaw_z=0.0,
                roll_y=0.0,
            )

            # Broad Cantilevered Swept Wing Sponsons (Y = ±23 .. ±38.5 m -> 77 m full beam!)
            sponson_secs = [
                [(-56.0, side * 23.2, 1.6), (+28.0, side * 23.2, 2.0), (+30.0, side * 23.2, 5.2), (+16.0, side * 23.2, 9.6), (-52.0, side * 23.2, 9.5)],
                [(-59.5, side * 31.2, 1.2), ( +8.0, side * 31.2, 1.8), (+10.5, side * 31.2, 4.6), ( -2.0, side * 31.2, 8.2), (-56.5, side * 31.2, 8.1)],
                [(-61.5, side * 37.6, 1.0), (-16.0, side * 37.6, 1.6), (-13.0, side * 37.6, 3.8), (-20.0, side * 37.6, 6.2), (-58.8, side * 37.6, 6.1)],
            ]
            if side < 0:
                sponson_secs = [list(reversed(s)) for s in sponson_secs]
            b.loft_sections(sponson_secs, mat="ty_hull_slate", bucket="heavy")

            # Split Wing Sponson Upper Slabs carving genuine 0.55m-deep wing radiator bay at X = -23 .. -10!
            wcap_fwd = [
                [(-9.5, side * 24.4, 9.55), (+13.0, side * 24.4, 9.62), (+11.5, side * 24.4, 10.08), (-9.0, side * 24.4, 10.02)],
                [(-9.5, side * 31.6, 8.12), ( -3.0, side * 31.6, 8.20), ( -4.2, side * 31.6,  8.62), (-9.0, side * 31.6,  8.56)],
            ]
            wcap_aft = [
                [(-50.0, side * 24.4, 9.55), (-23.5, side * 24.4, 9.56), (-24.0, side * 24.4, 10.02), (-49.0, side * 24.4, 9.98)],
                [(-54.0, side * 31.6, 8.12), (-23.5, side * 31.6, 8.14), (-24.0, side * 31.6,  8.58), (-53.0, side * 31.6, 8.50)],
                [(-56.5, side * 36.8, 6.22), (-23.5, side * 36.8, 6.26), (-24.0, side * 36.8,  6.64), (-55.5, side * 36.8, 6.54)],
            ]
            if side < 0:
                wcap_fwd = [list(reversed(s)) for s in wcap_fwd]
                wcap_aft = [list(reversed(s)) for s in wcap_aft]
            b.loft_sections(wcap_fwd, mat="ty_hull_ceramic_white", bucket="plate")
            b.loft_sections(wcap_aft, mat="ty_hull_ceramic_white", bucket="plate")

            # Armored Wingtip Monolith Bumper & Nav Slit (Y = ±38.5 m!)
            tip_poly = [(-62.5, 0.4), (-15.5, 1.2), (-12.0, 3.8), (-21.5, 8.0), (-61.5, 7.2)]
            b.extrude_poly(tip_poly, 1.75, axis="Y", center=(0.0, side * 37.62, 0.0), mat="ty_hull_gunmetal", bucket="heavy")
            b.box((-14.0, side * 38.50, 3.6), (2.4, 0.32, 0.52), "ty_emi_red" if side > 0 else "ty_emi_green", bucket="raw")
            b.box((-38.0, side * 38.48, 4.8), (18.0, 0.22, 0.65), "ty_hull_accent_amber", bucket="fine")

            # Aft Engine Wing Bridge & Canted Twin Dorsal Stabilizer Fins framing bespoke 6-drive cowlings!
            eng_wing_top = [
                [(-51.0, side * 11.4, 11.0), (-51.0, side * 29.8, 7.8), (-51.0, side * 28.5, 9.6), (-51.0, side * 12.4, 12.2)],
                [(-62.5, side * 11.8, 11.6), (-62.5, side * 31.0, 8.4), (-62.5, side * 29.5, 10.0), (-62.5, side * 13.0, 12.6)],
                [(-71.5, side * 12.8, 11.4), (-71.5, side * 28.6, 8.8), (-71.5, side * 27.0, 10.0), (-71.5, side * 13.8, 12.2)],
            ]
            if side < 0:
                eng_wing_top = [list(reversed(s)) for s in eng_wing_top]
            b.loft_sections(eng_wing_top, mat="ty_hull_gunmetal", bucket="heavy")
            eng_cap_top = [
                [(-53.0, side * 13.4, 12.25), (-53.0, side * 26.8, 9.85), (-53.0, side * 26.4, 10.30), (-53.0, side * 13.8, 12.70)],
                [(-63.5, side * 13.8, 12.55), (-63.5, side * 27.6, 10.25), (-63.5, side * 27.2, 10.70), (-63.5, side * 14.2, 13.00)],
                [(-69.5, side * 14.6, 12.15), (-69.5, side * 25.8, 10.15), (-69.5, side * 25.4, 10.50), (-69.5, side * 15.0, 12.50)],
            ]
            if side < 0:
                eng_cap_top = [list(reversed(s)) for s in eng_cap_top]
            b.loft_sections(eng_cap_top, mat="ty_hull_ceramic_white", bucket="plate")

            b.push_tr((-60.5, side * 20.5, 11.8), (side * math.radians(22.0), 0.0, 0.0))
            tfin = [(-11.5, 0.0), (+9.0, 0.0), (+3.6, 8.8), (-9.0, 8.2)]
            b.extrude_poly(tfin, 1.25, axis="Y", center=(0.0, 0.0, 0.0), mat="ty_hull_gunmetal", bucket="heavy")
            b.extrude_poly([(-9.4, 1.0), (+6.4, 1.0), (+2.2, 7.4), (-7.4, 7.0)], 1.45, axis="Y",
                           center=(0.0, 0.0, 0.0), mat="ty_hull_slate", bucket="plate")
            b.box((-2.5, side * 0.76, 5.4), (9.6, 0.14, 0.72), "ty_hull_accent_amber", bucket="fine")
            b.box((-8.2, 0.0, 8.25), (1.1, 0.35, 0.35), "ty_emi_warm", bucket="raw")
            b.pop_xform()

            # Launch jaw guide chevrons & bow landing floodlights
            for ax in (54.0, 60.0, 66.0, 72.0):
                b.box((ax, side * 9.72, 4.0), (1.35, 0.18, 2.40), "ty_hull_gunmetal", bucket="mech")
                b.box((ax + 0.15, side * 9.60, 4.6), (0.36, 0.12, 1.65), "ty_emi_amber", bucket="raw", rot=(0.0, math.radians(-28.0), 0.0))
                b.box((ax + 0.15, side * 9.60, 3.2), (0.36, 0.12, 1.65), "ty_emi_amber", bucket="raw", rot=(0.0, math.radians(+28.0), 0.0))
            b.box((80.2, side * 12.6, 4.2), (0.55, 1.35, 0.45), "ty_emi_warm", bucket="raw")
            b.chamfer_box((69.5, side * 14.5, 1.8), (11.5, 3.4, 2.6), cut=0.45, mat="ty_hull_gunmetal", bucket="heavy")

            # Keel drive flanking structural pylons cradling bespoke `cdv7_bst_stern_hex_drive_cowling`
            b.chamfer_box((-60.5, side * 7.2, -3.4), (13.5, 6.8, 1.15), cut=0.35, mat="ty_armor_carbon", bucket="heavy")
            b.chamfer_box((-60.5, side * 7.2, -9.8), (13.0, 6.4, 0.95), cut=0.35, mat="ty_hull_gunmetal", bucket="heavy")
            b.chamfer_box((-60.5, side * 11.0, -6.5), (12.0, 1.10, 6.4), cut=0.30, mat="ty_hull_slate", bucket="heavy")

        # ==================================================================
        # C. FULL-LENGTH FLIGHT DECK ROOF W/ SPLIT 0.55M CATAPULT TRENCHES!
        # ==================================================================
        b.chamfer_box((-3.0, 0.0, 9.80), (102.0, 22.8, 0.64), cut=0.35, mat="ty_armor_carbon", bucket="heavy")
        # Split flight-deck armor slabs along Y = ±5.0 across X in [-22..+42] framing ALL 6 bespoke
        # `cdv7_bst_flightdeck_recessed_catapult_trench` channels flush w/ cool-chalk armor!
        for dx in (-12.0, +10.0, +32.0):
            for side in (-1.0, 1.0):
                b.chamfer_box((dx, side * 2.15, 10.42), (19.6, 2.50, 0.54), cut=0.26, mat="ty_hull_ceramic_white", bucket="plate")
                b.chamfer_box((dx, side * 8.10, 10.42), (19.6, 2.80, 0.54), cut=0.26, mat="ty_hull_ceramic_white", bucket="plate")
                b.box((dx, side * 9.25, 10.48), (18.2, 0.55, 0.24), "ty_hull_slate", bucket="mech")
            b.box((dx, 0.0, 10.38), (19.8, 1.85, 0.28), "ty_hull_gunmetal", bucket="mech")
            b.box((dx, 0.0, 10.56), (13.5, 0.55, 0.08), "ty_hull_accent_amber", bucket="fine")
            b.box((dx, 0.0, 10.60), (4.2,  0.16, 0.06), "ty_emi_warm", bucket="raw")

        # Through-Deck Cathedral Hangar Ceiling Ribs, Overhead Gantry Crane, Deck Floor & Side Catwalks
        for rx in range(-48, 49, 12):
            b.box((float(rx), 0.0, 9.20), (1.15, 19.2, 0.60), "ty_int_frame_dark", bucket="heavy")
            b.box((float(rx), 0.0, 8.88), (0.45, 14.5, 0.12), "ty_emi_warm", bucket="raw")
            for side in (-1.0, 1.0):
                b.beam((float(rx), side * 9.5, 6.2), (float(rx), side * 7.2, 9.25), 0.95, 0.75, "ty_int_frame_dark", bucket="heavy")
                if not (side < 0 and abs(rx - (-4)) <= 4):
                    b.box((float(rx), side * 9.5, 4.6), (0.95, 0.60, 9.2), "ty_hull_gunmetal", bucket="heavy")

        b.chamfer_box((14.0, 0.0, 8.15), (2.2, 18.6, 0.85), cut=0.18, mat="ty_hazard_yellow", bucket="heavy")
        b.chamfer_box((14.0, 2.2, 7.55), (2.6, 3.2, 0.95), cut=0.16, mat="ty_hull_gunmetal", bucket="heavy")
        b.box((14.0, 2.2, 7.05), (0.95, 1.20, 0.25), "ty_emi_warm", bucket="raw")

        b.box((0.5, 0.0, -0.14), (126.0, 19.8, 0.28), "ty_floor_deck_tile", bucket="heavy")
        for lx in range(-58, 63, 6):
            b.box((float(lx), 0.0, 0.015), (3.4, 0.34, 0.03), "ty_emi_amber" if lx > 44 else "ty_emi_cyan", bucket="raw")
            for side in (-1.0, 1.0):
                b.box((float(lx), side * 8.45, 0.015), (3.8, 0.24, 0.03), "ty_hazard_yellow", bucket="fine")
                b.box((float(lx), side * 7.80, 0.018), (1.8, 0.14, 0.03), "ty_emi_warm", bucket="raw")
        for side in (-1.0, 1.0):
            b.box((-2.0, side * 8.65, 4.52), (92.0, 1.95, 0.22), "ty_floor_deck_tile", bucket="heavy")
            b.box((-2.0, side * 7.66, 4.54), (92.0, 0.16, 0.26), "ty_hull_slate", bucket="mech")

        inner_portal = [(-9.4, 0.0), (9.4, 0.0), (9.4, 7.4), (6.6, 9.4), (-6.6, 9.4), (-9.4, 7.4)]
        for mx in (48.0, -54.0):
            outer8 = [(-11.0, 0.0), (11.0, 0.0), (11.0, 8.2), (7.6, 10.2), (-7.6, 10.2), (-11.0, 8.2)]
            b.hollow_frame_extrude(outer8, inner_portal, 2.4, axis="X", center=(mx, 0.0, 0.0), mat="ty_hull_gunmetal", bucket="heavy")
            f_out = [(-9.35, 0.04), (9.35, 0.04), (9.35, 7.35), (6.55, 9.35), (-6.55, 9.35), (-9.35, 7.35)]
            f_in  = [(-9.12, 0.04), (9.12, 0.04), (9.12, 7.22), (6.42, 9.14), (-6.42, 9.14), (-9.12, 7.22)]
            b.hollow_frame_extrude(f_out, f_in, 0.42, axis="X", center=(mx, 0.0, 0.0), mat="ty_emi_cyan", bucket="raw")
            if include_moving_parts:
                for side in (-1.0, 1.0):
                    b.chamfer_box((mx, side * 9.0, 4.4), (0.85, 1.65, 7.4), cut=0.20, mat="ty_hull_slate", bucket="heavy")
                    b.box((mx, side * 8.15, 4.4), (0.90, 0.16, 6.2), "ty_hazard_yellow", bucket="fine")

        # ==================================================================
        # D. STARBOARD CONNING TOWER ISLAND — DECK B (MESS & MEDBAY) + DECK D (BRIDGE)!
        # ==================================================================
        # Hollow Armored Island Lower Bastion enclosing Walkable Crew Mess & Fleet Sickbay (Z = 10.4..15.8 m)
        # Inner wall split cleanly around Deck B Elevator Lobby Gallery (X in [-7.6..-0.4]) so lift door is 100% open!
        b.chamfer_box((-4.0, -21.2, 13.2), (40.5, 1.45, 5.80), cut=0.35, mat="ty_hull_gunmetal", bucket="heavy",
                      rot=(math.radians(14.0), 0.0, 0.0))
        b.chamfer_box((+7.9, -10.3, 13.2), (16.6, 0.65, 5.80), cut=0.20, mat="ty_hull_gunmetal", bucket="heavy")
        b.chamfer_box((-15.9, -10.3, 13.2), (16.6, 0.65, 5.80), cut=0.20, mat="ty_hull_gunmetal", bucket="heavy")
        b.chamfer_box((-4.0,  -8.45, 13.2), (7.60, 0.45, 5.80), cut=0.14, mat="ty_hull_gunmetal", bucket="heavy")
        b.chamfer_box((-0.4,  -9.40, 13.2), (0.45, 2.20, 5.80), cut=0.10, mat="ty_hull_gunmetal", bucket="heavy")
        b.chamfer_box((-7.6,  -9.40, 13.2), (0.45, 2.20, 5.80), cut=0.10, mat="ty_hull_gunmetal", bucket="heavy")
        b.chamfer_box((+16.2, -15.6, 13.2), (1.20, 11.4, 5.80), cut=0.30, mat="ty_hull_gunmetal", bucket="heavy")
        b.chamfer_box((-23.8, -15.6, 13.2), (1.20, 11.4, 5.80), cut=0.30, mat="ty_hull_gunmetal", bucket="heavy")
        # Flush-Stepped Split Cool-Chalk Glacis Armor framing a Genuine Recessed (-0.21m) Island Radiator Louver Trench!
        # Replaces the old thick 1.25m concrete-billboard slab with sleek Polaris flush bevel cladding!
        # Lower bastion outer face sits at Y = -21.925 -> recessed carbon sits proud at -21.99, chalk plates flush at -22.20!
        b.chamfer_box((-15.2, -22.06, 13.4), (9.8,  0.28, 4.20), cut=0.14, mat="ty_hull_ceramic_white", bucket="plate",
                      rot=(math.radians(14.0), 0.0, 0.0))
        b.chamfer_box(( +2.6, -22.06, 13.4), (9.2,  0.28, 4.20), cut=0.14, mat="ty_hull_ceramic_white", bucket="plate",
                      rot=(math.radians(14.0), 0.0, 0.0))
        # Recessed dark carbon radiator louver trench between the split chalk plates (-10.0 .. -2.4)
        b.chamfer_box((-6.2, -21.95, 13.4), (7.2,  0.08, 3.60), cut=0.03, mat="ty_armor_carbon", bucket="mech",
                      rot=(math.radians(14.0), 0.0, 0.0))
        for lv_x in (-9.0, -7.6, -6.2, -4.8, -3.4):
            b.box((lv_x, -22.02, 13.4), (0.18, 0.12, 3.20), "ty_titanium_bare", bucket="mech",
                  rot=(math.radians(14.0), 0.0, 0.0))
        b.box((-6.2, -22.02, 11.95), (6.6, 0.06, 0.14), "ty_emi_amber", bucket="raw",
              rot=(math.radians(14.0), 0.0, 0.0))
        b.box((-6.5, -22.14, 11.75), (21.5, 0.14, 0.42), "ty_hull_accent_amber", bucket="fine",
              rot=(math.radians(14.0), 0.0, 0.0))
        b._atlas_quad(
            center=(-15.2, -22.25, 13.75),
            width=8.6,
            height=2.20,
            mat="ty_ship_registry",
            uv_rect=(0.0, 0.0, 1.0, 1.0),
            facing="-Y",
            tilt_x=math.radians(14.0),
            yaw_z=0.0,
            roll_y=0.0,
        )

        # Deck B Walkable Floor Slab (`Z = 10.40 m`, split cleanly around open elevator shaft at `(-4.0, -12.4)`!)
        b.box((+6.8,  -15.2, DECK_CREW_REACTOR_Z - 0.12), (18.2, 9.8, 0.24), "ty_floor_deck_tile", bucket="heavy")
        b.box((-14.6, -15.2, DECK_CREW_REACTOR_Z - 0.12), (18.2, 9.8, 0.24), "ty_floor_deck_tile", bucket="heavy")
        b.box((-4.0,  -17.2, DECK_CREW_REACTOR_Z - 0.12), (3.20, 6.2, 0.24), "ty_floor_deck_tile", bucket="heavy")
        # Watertight Deck B Mess & Medbay Interior Ceiling Slab (`Z = 15.35 m`, bottom Z = 15.15 m above light bars,
        # spanning X in [-24.0, +16.4], Y_bl in [-21.6, -10.2], split cleanly around open `bastion_main_lift` shaft
        # at `(-4.0, -12.4)` — calm matte architectural composite interior ceiling, zero exterior hull rivets!)
        b.box((+7.0,  -15.9, 15.35), (18.8, 11.4, 0.40), "ty_int_wall_mid", bucket="heavy")
        b.box((-14.8, -15.9, 15.35), (18.4, 11.4, 0.40), "ty_int_wall_mid", bucket="heavy")
        b.box((-4.0, -17.75, 15.35), (3.20, 7.70, 0.40), "ty_int_wall_mid", bucket="heavy")
        # Clean calm interior architectural wall liners inside Deck B Mess (forward bulkhead & outboard sloped wall)
        # so the interior reads like calm matte Star Citizen paneling while the outer armor shell stays untouched!
        b.box((+15.48, -15.3, 12.80), (0.12, 9.8, 4.75), "ty_int_wall_mid", bucket="plate")
        b.box((+6.8, -19.85, 12.80), (17.6, 0.14, 4.75), "ty_int_wall_mid", bucket="plate",
              rot=(math.radians(14.0), 0.0, 0.0))
        # Deck B Elevator Lobby Gallery Floor & Ceiling (`+Y_bl` side of shaft connecting Lift -> Mess & Medbay!)
        b.box((-4.0,   -9.75, DECK_CREW_REACTOR_Z - 0.12), (7.60, 2.50, 0.24), "ty_floor_deck_tile", bucket="heavy")
        b.box((-4.0,   -9.75, 15.20), (7.60, 2.50, 0.28), "ty_int_wall_mid", bucket="heavy")
        b.box((-4.0,   -9.75, 15.02), (5.20, 0.24, 0.08), "ty_emi_warm", bucket="raw")
        # Transverse armored transfer bridge connecting Deck B Medbay -> Reactor Cathedral at X = -22.2!
        b.box((-22.2,  -5.6, DECK_CREW_REACTOR_Z - 0.12), (4.20, 11.4, 0.24), "ty_floor_deck_tile", bucket="heavy")
        b.box((-22.2,  -5.6, 15.20), (4.20, 11.4, 0.30), "ty_int_wall_mid", bucket="heavy")

        # Furnished Fleet Crew Mess & Galley (`mess`, X in [-1.8..+14.8], Y_bl in [-19.6..-10.6], Z = 10.40 m!)
        for mx in (+2.0, +6.5, +11.0):
            # Long fleet mess dining tables (clean smooth composite tabletop — zero hull decals!) + flanking benches
            b.chamfer_box((mx, -15.4, DECK_CREW_REACTOR_Z + 0.78), (2.40, 1.10, 0.10), cut=0.04, mat="ty_int_wall_light", bucket="plate")
            b.box((mx, -15.4, DECK_CREW_REACTOR_Z + 0.38), (1.80, 0.30, 0.74), "ty_int_frame_dark", bucket="mech")
            for sy_b in (-0.92, +0.92):
                b.chamfer_box((mx, -15.4 + sy_b, DECK_CREW_REACTOR_Z + 0.46), (2.20, 0.42, 0.08), cut=0.02, mat="ty_fabric_seat", bucket="plate")
            # Secondary inboard booth tables & crew storage lockers along inner mess bulkhead (Y = -11.4)
            b.chamfer_box((mx, -11.6, DECK_CREW_REACTOR_Z + 0.78), (1.60, 0.85, 0.08), cut=0.03, mat="ty_int_wall_light", bucket="plate")
            b.box((mx, -11.6, DECK_CREW_REACTOR_Z + 0.38), (1.10, 0.24, 0.74), "ty_int_frame_dark", bucket="mech")
            b.chamfer_box((mx, -11.05, DECK_CREW_REACTOR_Z + 1.55), (1.80, 0.12, 0.72), cut=0.02, mat="ty_int_frame_dark", bucket="mech")
            b.box((mx, -11.12, DECK_CREW_REACTOR_Z + 1.55), (1.50, 0.03, 0.50), "ty_emi_cyan", bucket="raw")
            b.box((mx, -15.4, 15.10), (0.35, 6.40, 0.10), "ty_emi_warm", bucket="raw")
        # Forward Galley serving counter, ration dispensers & illuminated overhead menu gantry
        b.chamfer_box((+14.2, -15.2, DECK_CREW_REACTOR_Z + 0.55), (1.20, 6.80, 1.10), cut=0.06, mat="ty_int_wall_mid", bucket="heavy")
        b.box((+13.55, -15.2, DECK_CREW_REACTOR_Z + 1.12), (0.14, 6.40, 0.06), "ty_titanium_bare", bucket="mech")
        b.chamfer_box((+14.6, -15.2, DECK_CREW_REACTOR_Z + 2.45), (0.65, 6.60, 0.85), cut=0.05, mat="ty_int_frame_dark", bucket="heavy")
        b.box((+14.25, -15.2, DECK_CREW_REACTOR_Z + 2.02), (0.14, 6.00, 0.06), "ty_emi_warm", bucket="raw")

        # Furnished Armored Fleet Sickbay & Medbay (`medbay`, X in [-22.5..-6.2], Y_bl in [-19.6..-10.6], Z = 10.40 m!)
        for bx in (-9.2, -13.6, -18.0):
            # 3 Cryo-Medbeds w/ overhead diagnostic scanner arches, clinical cabinets & ceiling light bars!
            # Canonical bed_and_crew_bunk mattress surface Z = 0.52 m (plinth 0.00..0.38 + mattress 0.38..0.52)!
            b.chamfer_box((bx, -17.2, DECK_CREW_REACTOR_Z + 0.19), (2.30, 1.12, 0.38), cut=0.05, mat="ty_int_wall_light", bucket="plate")
            b.chamfer_box((bx, -17.2, DECK_CREW_REACTOR_Z + 0.45), (2.05, 0.86, 0.14), cut=0.04, mat="ty_fabric_bunk", bucket="plate")
            b.ring((bx, -17.2, DECK_CREW_REACTOR_Z + 1.45), 0.76, 0.62, 0.34, "ty_titanium_bare", segs=18, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
            b.box((bx, -17.2, DECK_CREW_REACTOR_Z + 2.15), (1.40, 0.12, 0.06), "ty_emi_cyan", bucket="raw")
            # Clinical supply cabinet & privacy glass divider between bays
            b.chamfer_box((bx + 1.95, -17.2, DECK_CREW_REACTOR_Z + 1.05), (0.14, 2.20, 2.10), cut=0.02, mat="ty_int_frame_dark", bucket="mech")
            b.box((bx + 1.95, -17.2, DECK_CREW_REACTOR_Z + 1.30), (0.04, 1.80, 1.25), "ty_glass_clear", bucket="raw")
            b.chamfer_box((bx, -19.2, DECK_CREW_REACTOR_Z + 1.15), (1.65, 0.55, 2.20), cut=0.04, mat="ty_int_wall_light", bucket="plate")
            b.box((bx, -15.2, 15.08), (0.35, 6.40, 0.10), "ty_emi_warm", bucket="raw")
        # Central surgical diagnostic console island & triage scrub counter
        b.chamfer_box((-13.6, -13.2, DECK_CREW_REACTOR_Z + 0.56), (3.40, 1.25, 1.12), cut=0.08, mat="ty_int_frame_dark", bucket="heavy")
        b.box((-13.6, -13.2, DECK_CREW_REACTOR_Z + 1.14), (2.60, 0.72, 0.04), "ty_emi_cyan", bucket="raw")
        b.chamfer_box((-19.2, -13.4, DECK_CREW_REACTOR_Z + 0.52), (1.80, 0.90, 1.04), cut=0.05, mat="ty_int_wall_light", bucket="plate")
        b.box((-19.2, -13.4, DECK_CREW_REACTOR_Z + 1.06), (1.40, 0.55, 0.04), "ty_titanium_bare", bucket="mech")

        # Pressurized Deck D Bridge Elevator Lobby & Approach Vestibule (Z = 16.20 m, X in [-5.6..+2.0]!)
        # Connects `bastion_main_lift` Deck D portal (-4.0, -10.85, 16.2) cleanly to `bst7_bridge_door` (+1.95, -12.4, 16.2)!
        b.box((-4.0,  -9.75, DECK_BRIDGE_Z - 0.14), (3.60, 2.60, 0.28), "ty_floor_deck_tile", bucket="heavy")
        b.box((-0.15, -11.95, DECK_BRIDGE_Z - 0.14), (4.60, 6.80, 0.28), "ty_floor_deck_tile", bucket="heavy")
        b.box((-1.80, -11.95, 19.92), (7.80, 7.20, 0.34), "ty_hull_gunmetal", bucket="heavy")
        b.box((-1.80,  -8.45, 18.08), (7.80, 0.36, 3.80), "ty_hull_gunmetal", bucket="heavy")
        b.box((-0.15, -15.35, 18.08), (4.60, 0.36, 3.80), "ty_hull_gunmetal", bucket="heavy")
        b.box((-5.60, -11.95, 18.08), (0.36, 7.20, 3.80), "ty_hull_gunmetal", bucket="heavy")
        b.box((-0.80, -11.95, 19.72), (4.40, 0.24, 0.06), "ty_emi_warm", bucket="raw")

        # Cantilevered Starboard Command Bridge Deck & Unobstructed 5.2m Panoramic Viewport (Deck D, Z = 16.20 m!)
        b.chamfer_box((9.2, -12.4, 15.85), (15.4, 13.0, 0.72), cut=0.65, mat="ty_hull_gunmetal", bucket="heavy")
        b.chamfer_box((9.2, -12.4, 16.14), (14.6, 12.2, 0.16), cut=0.55, mat="ty_floor_deck_tile", bucket="plate")
        for bx in (4.0, 9.2, 14.2):
            b.beam((bx, -10.4, 10.6), (bx, -6.4, 15.7), 0.92, 0.85, "ty_int_frame_dark", bucket="heavy")
            b.beam((bx, -10.2, 13.4), (bx, -6.8, 15.7), 0.50, 0.50, "ty_titanium_bare", bucket="mech")

        b_roof = [
            [(1.6,  -18.8, 19.95), (1.6,  -17.4, 21.35), (1.6,  -7.2, 21.35), (1.6,  -5.8, 19.95)],
            [(10.5, -18.6, 19.92), (10.5, -17.0, 21.25), (10.5, -7.4, 21.25), (10.5, -6.0, 19.92)],
            [(17.4, -16.6, 19.60), (17.4, -15.4, 20.65), (17.4, -9.2, 20.65), (17.4, -7.8, 19.60)],
        ]
        b.loft_sections(b_roof, mat="ty_hull_gunmetal", bucket="heavy")
        # Flush-seated bridge roof armor cap (NO floating slab gap, NO coplanar z-fighting!) w/ twin recessed roof louver bays
        b.chamfer_box((9.2, -12.4, 21.24), (12.8, 8.2, 0.24), cut=0.22, mat="ty_hull_ceramic_white", bucket="plate")
        for ry_r in (-14.4, -10.4):
            b.chamfer_box((8.8, ry_r, 21.35), (5.2, 1.35, 0.08), cut=0.04, mat="ty_armor_carbon", bucket="mech")
            for lv in range(-3, 4):
                b.box((8.8 + lv * 0.68, ry_r, 21.39), (0.14, 1.10, 0.04), "ty_titanium_bare", bucket="fine")
        b.box((17.0, -12.4, 20.15), (0.48, 7.4, 0.18), "ty_hull_accent_amber", bucket="fine")

        # Aft Sensor Boom Cantilevered Off Starboard Island Superstructure (supports aft relay mast!)
        boom_secs = [
            [(-10.5, -16.6, 23.0), (-10.5, -13.0, 23.0), (-10.5, -13.4, 24.8), (-10.5, -16.2, 24.8)],
            [(-24.0, -15.8, 23.3), (-24.0, -13.8, 23.3), (-24.0, -14.0, 24.5), (-24.0, -15.6, 24.5)],
            [(-36.5, -15.3, 23.5), (-36.5, -14.3, 23.5), (-36.5, -14.4, 24.2), (-36.5, -15.2, 24.2)],
        ]
        b.loft_sections(boom_secs, mat="ty_hull_gunmetal", bucket="heavy")
        b.chamfer_box((-23.5, -14.8, 24.65), (21.0, 1.45, 0.28), cut=0.14, mat="ty_hull_ceramic_white", bucket="plate")
        for sy_b in (-15.8, -13.8):
            b.beam((-18.5, sy_b, 20.6), (-29.5, sy_b, 23.5), 0.34, 0.34, "ty_int_frame_dark", bucket="mech")
            b.beam((-23.5, sy_b, 22.0), (-23.5, sy_b, 23.6), 0.28, 0.28, "ty_titanium_bare", bucket="fine")
        b.box((-36.8, -14.8, 23.85), (0.55, 0.55, 0.35), "ty_emi_red", bucket="raw")

        # Panoramic Smoked Capital Bridge Windshield (5.2m WIDE UNOBSTRUCTED CENTER PANE!)
        c_sill = [
            (2.0,  -6.30, 16.92), (11.5, -6.35, 16.88), (15.2, -7.80, 16.82), (16.75, -9.80, 16.76),
            (16.75,-15.00, 16.76), (15.2,-17.00, 16.82), (11.5,-18.45, 16.88), (2.0, -18.50, 16.92),
        ]
        c_brow = [
            (2.0,  -6.45, 19.85), (11.5, -6.55, 19.82), (15.0, -8.10, 19.72), (16.45, -10.05, 19.58),
            (16.45,-14.75, 19.58), (15.0,-16.70, 19.72), (11.5,-18.25, 19.82), (2.0, -18.35, 19.85),
        ]
        for i in range(len(c_sill) - 1):
            p0, p1 = c_sill[i], c_sill[i + 1]
            q0, q1 = c_brow[i], c_brow[i + 1]
            sm = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5)
            qm = ((q0[0] + q1[0]) * 0.5, (q0[1] + q1[1]) * 0.5)
            zs = (p0[2] + p1[2]) * 0.5
            zb = (q0[2] + q1[2]) * 0.5
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            slen = math.hypot(dx, dy)
            sang = math.atan2(dy, dx)
            ph = zs - 16.16
            b.chamfer_box((sm[0], sm[1], 16.16 + ph * 0.5), (slen + 0.24, 0.42, ph), cut=0.06,
                          mat="ty_int_frame_dark", bucket="heavy", rot=(0.0, 0.0, sang))
            b.box((sm[0], sm[1], zs), (slen + 0.26, 0.52, 0.16), "ty_hull_gunmetal", bucket="mech", rot=(0.0, 0.0, sang))
            b.box((qm[0], qm[1], zb + 0.08), (slen + 0.26, 0.46, 0.26), "ty_hull_gunmetal", bucket="mech", rot=(0.0, 0.0, sang))
            g_bm = b._bm("raw")
            v0, v1, v2, v3 = (g_bm.verts.new(Vector(pt)) for pt in (p0, p1, q1, q0))
            try:
                f = g_bm.faces.new([v0, v1, v2, v3])
                f.material_index = b.slot_idx["ty_canopy_glass"]
            except ValueError:
                pass
        for idx, (p, q) in enumerate(zip(c_sill, c_brow)):
            w_m = 0.22 if idx in (3, 4) else 0.28
            b.beam((p[0], p[1], p[2] - 0.06), (q[0], q[1], q[2] + 0.10), w_m, 0.34, "ty_int_frame_dark", bucket="heavy")
            b.beam((p[0], p[1], p[2] - 0.02), (q[0], q[1], q[2] + 0.06), w_m * 0.42, 0.38, "ty_titanium_bare", bucket="mech")

        for rx in (4.0, 7.2, 10.4, 13.6):
            b.box((rx, -12.4, 19.85), (0.36, 11.4, 0.24), "ty_int_frame_dark", bucket="heavy")
            b.box((rx + 0.24, -12.4, 19.78), (0.10, 8.8, 0.06), "ty_emi_warm", bucket="raw")
        for sy_off, fw in ((+3.65, 4.8), (-3.65, 4.8)):
            b.box((1.85, -12.4 + sy_off, 18.08), (0.36, fw, 3.80), "ty_int_frame_dark", bucket="heavy")
        b.box((1.85, -12.4, 19.30), (0.36, 2.60, 1.35), "ty_int_frame_dark", bucket="heavy")
        b.chamfer_box((5.6, -12.4, 16.37), (2.4, 2.8, 0.34), cut=0.28, mat="ty_hull_gunmetal", bucket="heavy")
        b.chamfer_box((9.5, -12.4, 16.24), (4.2, 4.2, 0.09), cut=0.65, mat="ty_hull_gunmetal", bucket="mech")
        b.ring((9.5, -12.4, 16.29), 1.98, 1.88, 0.024, "ty_emi_cyan", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8))

        # ==================================================================
        # E. PHYSICALIZED MULTI-DECK SHIP ELEVATOR SHAFT (`bastion_main_lift`)
        #    Open Vertical Shaft Spanning Z = 0.0 -> 19.6 m at (-4.0, -12.4)!
        # ==================================================================
        ex, ey = ELEVATOR_SHAFT_BL_XY
        shaft_h = 19.60
        for dx_c in (-1.42, +1.42):
            for dy_c in (-1.42, +1.42):
                b.chamfer_box((ex + dx_c, ey + dy_c, shaft_h * 0.5), (0.24, 0.24, shaft_h), cut=0.03,
                              mat="ty_int_frame_dark", bucket="heavy")
        # Back (-Y_bl outboard) and side (+/-X) armored shaft walls w/ vertical guide rails & hoist cables
        b.chamfer_box((ex, ey - 1.48, shaft_h * 0.5), (2.98, 0.18, shaft_h), cut=0.03, mat="ty_hull_gunmetal", bucket="heavy")
        for dx_s in (-1.48, +1.48):
            b.chamfer_box((ex + dx_s, ey, shaft_h * 0.5), (0.18, 2.94, shaft_h), cut=0.03, mat="ty_hull_gunmetal", bucket="heavy")
            b.beam((ex + dx_s * 0.90, ey, 0.0), (ex + dx_s * 0.90, ey, shaft_h), 0.11, 0.13, "ty_titanium_bare", bucket="mech")
            b.cylinder((ex + dx_s * 0.86, ey - 0.55, shaft_h * 0.5), 0.036, shaft_h, "ty_chrome_rod", segs=12, bucket="smooth")

        # Flush Elevator Portal Frames & Illuminated Floor Call Panels at ALL 3 Stops (0.0, 10.4, 16.2 m)!
        for fz in (DECK_HANGAR_Z, DECK_CREW_REACTOR_Z, DECK_BRIDGE_Z):
            b.chamfer_box((ex, ey + 1.46, fz + 3.05), (3.02, 0.28, 0.52), cut=0.04, mat="ty_hull_slate", bucket="heavy")
            b.box((ex, ey + 1.62, fz + 2.95), (2.05, 0.05, 0.12), "ty_emi_cyan", bucket="raw")
            # Wall call panel at exact Track E2 height `fz + 1.38 m`!
            b.chamfer_box((ex + 1.05, ey + 1.58, fz + 1.38), (0.36, 0.10, 0.56), cut=0.03, mat="ty_int_frame_dark", bucket="mech")
            b.box((ex + 1.05, ey + 1.64, fz + 1.46), (0.22, 0.03, 0.18), "ty_emi_cyan", bucket="raw")
            b.box((ex + 1.05, ey + 1.64, fz + 1.28), (0.14, 0.03, 0.08), "ty_emi_amber", bucket="raw")

        # Detailed Physicalized Capital Elevator Cab (`2.6 m x 2.6 m x 2.8 m`) parked at Deck A (`Z = 0.0 m`)!
        cz = DECK_HANGAR_Z
        b.chamfer_box((ex, ey, cz + 0.06), (2.54, 2.54, 0.12), cut=0.04, mat="ty_floor_grate", bucket="plate")
        b.chamfer_box((ex, ey, cz + 2.74), (2.54, 2.54, 0.14), cut=0.04, mat="ty_hull_slate", bucket="plate")
        b.box((ex, ey, cz + 2.65), (1.75, 1.75, 0.04), "ty_emi_warm", bucket="raw")
        b.chamfer_box((ex, ey - 1.22, cz + 1.40), (2.48, 0.10, 2.60), cut=0.02, mat="ty_int_wall_light", bucket="plate")
        for dx_w in (-1.22, +1.22):
            b.chamfer_box((ex + dx_w, ey, cz + 1.40), (0.10, 2.44, 2.60), cut=0.02, mat="ty_int_wall_light", bucket="plate")
            b.beam((ex + dx_w * 0.88, ey - 0.90, cz + 1.02), (ex + dx_w * 0.88, ey + 0.90, cz + 1.02),
                   0.05, 0.05, "ty_titanium_bare", bucket="mech")

        # ==================================================================
        # F. AFT ARMORED REACTOR CATHEDRAL + OPEN GRATED SUB-FLOOR TRENCH!
        # ==================================================================
        for side in (-1.0, 1.0):
            r_wall = [
                [(-23.5, side * 9.0, 10.4), (-23.5, side * 12.2, 10.4), (-23.5, side * 10.2, 16.8), (-23.5, side * 9.0, 16.8)],
                [(-49.5, side * 9.0, 10.4), (-49.5, side * 12.0, 10.4), (-49.5, side * 10.0, 16.6), (-49.5, side * 9.0, 16.6)],
            ]
            if side < 0:
                r_wall = [list(reversed(s)) for s in r_wall]
            b.loft_sections(r_wall, mat="ty_hull_gunmetal", bucket="heavy")
            b.chamfer_box((-36.5, side * 11.1, 13.6), (22.0, 0.55, 4.2), cut=0.25, mat="ty_hull_ceramic_white", bucket="plate",
                          rot=(side * math.radians(-16.0), 0.0, 0.0))
            b.box((-36.5, side * 11.55, 12.4), (18.0, 0.14, 0.45), "ty_hull_accent_amber", bucket="fine",
                  rot=(side * math.radians(-16.0), 0.0, 0.0))
            b.box((-36.5, side * 6.95, 13.54), (23.8, 3.70, 0.20), "ty_floor_deck_tile", bucket="heavy")
            b.box((-36.5, side * 5.12, 13.56), (23.8, 0.16, 0.24), "ty_hull_slate", bucket="mech")
            for px in (-45.0, -39.0, -33.0, -27.0):
                b.tube((px, side * 8.65, 10.55), (px, side * 8.65, 16.45), 0.12, "ty_pipe_power_amber", segs=14)
                b.tube((px + 0.42, side * 8.65, 10.55), (px + 0.42, side * 8.65, 16.45), 0.11, "ty_pipe_coolant_cyan", segs=14)

        react_roof = [
            [(-23.2, -10.2, 16.65), (-23.2, +10.2, 16.65), (-23.2, +7.6, 18.10), (-23.2, -7.6, 18.10)],
            [(-36.5, -10.2, 16.65), (-36.5, +10.2, 16.65), (-36.5, +7.8, 18.20), (-36.5, -7.8, 18.20)],
            [(-49.8, -10.0, 16.55), (-49.8, +10.0, 16.55), (-49.8, +7.2, 17.80), (-49.8, -7.2, 17.80)],
        ]
        b.loft_sections(react_roof, mat="ty_hull_gunmetal", bucket="heavy")
        # Split reactor cathedral roof slabs leaving recessed aft bay for bespoke `cdv7_bst_dorsal_radiator_spine_bay`!
        for side in (-1.0, 1.0):
            b.chamfer_box((-31.0, side * 4.5, 18.26), (12.0, 4.8, 0.42), cut=0.36, mat="ty_hull_ceramic_white", bucket="plate")
            b.box((-36.5, side * 7.1, 18.16), (18.5, 0.45, 0.16), "ty_hull_accent_amber", bucket="fine")

        b.box((-49.0, 0.0, 13.55), (0.85, 18.8, 6.40), "ty_int_frame_dark", bucket="heavy")
        for side in (-1.0, 1.0):
            b.box((-23.8, side * 5.2, 13.55), (0.65, 7.6, 6.40), "ty_int_frame_dark", bucket="heavy")
        b.box((-23.8, 0.0, 15.00), (0.65, 3.0, 3.50), "ty_int_frame_dark", bucket="heavy")
        b.box((-25.6, 0.0, 13.54), (3.2, 10.6, 0.20), "ty_floor_deck_tile", bucket="heavy")
        for rx in (-46.0, -41.0, -36.0, -31.0, -26.0):
            b.box((rx, 0.0, 16.42), (0.55, 17.8, 0.42), "ty_hull_gunmetal", bucket="heavy")
            b.box((rx, 0.0, 16.18), (0.22, 13.2, 0.08), "ty_emi_warm", bucket="raw")

        for side in (-1.0, 1.0):
            b.box((-36.5, side * 5.38, 10.30), (25.2, 7.25, 0.20), "ty_floor_deck_tile", bucket="heavy")
            b.box((-36.5, side * 1.78, 10.38), (24.4, 0.16, 0.10), "ty_hull_slate", bucket="mech")
            b.box((-36.5, side * 1.94, 10.41), (24.0, 0.10, 0.03), "ty_hazard_yellow", bucket="fine")
            b.box((-36.5, side * 1.74, 10.08), (24.8, 0.10, 0.56), "ty_int_frame_dark", bucket="heavy")
            b.tube((-47.5, side * 0.95, 10.04), (-25.0, side * 0.95, 10.04), 0.14, "ty_pipe_power_amber", segs=14)
            b.tube((-47.5, side * 0.45, 10.02), (-25.0, side * 0.45, 10.02), 0.12, "ty_pipe_coolant_cyan", segs=14)
            b.box((-36.5, side * 1.48, 10.16), (22.5, 0.08, 0.06), "ty_emi_amber" if side > 0 else "ty_emi_cyan", bucket="raw")
        b.box((-36.5, 0.0, 9.82), (25.2, 3.60, 0.10), "ty_armor_carbon", bucket="heavy")
        for jx in range(-47, -24, 2):
            b.box((float(jx), 0.0, 10.28), (0.14, 3.45, 0.16), "ty_int_frame_dark", bucket="mech")
        for gy_i in range(-7, 8):
            b.box((-36.5, gy_i * 0.22, 10.385), (23.6, 0.055, 0.03), "ty_floor_grate", bucket="fine")
        for gx_i in range(48):
            b.box((-47.6 + gx_i * 0.48, 0.0, 10.375), (0.045, 3.36, 0.028), "ty_hull_gunmetal", bucket="fine")

        hull_obj = b.finish(mats)
        project_herringbone_torus_uvs(hull_obj.data, uv_per_meter=0.50, cylindrical_wrap=False)
        return hull_obj

    # -----------------------------------------------------------------------
    # 2. SPLIT BLAST GATES & WALKABLE MULTI-DECK COLLISION (`bastion_v7_c.glb`)
    # -----------------------------------------------------------------------
    def _build_bastion_v7_split_hull_parts(
        partitioner: V7PartPartitioner,
        mats: dict[str, bpy.types.Material],
    ) -> None:
        """Builds Bastion V7's 6 armored hangar blast gates (bow/stern split leaves + broadside vertical gates)."""
        uv_proj = lambda mesh_data: project_herringbone_torus_uvs(mesh_data, uv_per_meter=0.50, cylindrical_wrap=False)

        # 4 Heavy Armored Bow & Stern Split-Leaf Hangar Blast Gates (parked OPEN in flank pockets -> slide +/-8.95 m to seal!)
        for portal_tag, mx in (("bow", +48.0), ("stern", -54.0)):
            for side, side_tag in ((+1.0, "port"), (-1.0, "stbd")):
                pname = f"hangar_{portal_tag}_door_{side_tag}"
                gb = ShipKitBuilder(f"bastion_v7_{pname}", slots=TY_SLOTS)
                cy = side * 13.65
                gb.chamfer_box((mx, cy, 4.45), (0.86, 9.40, 8.80), cut=0.18, mat="ty_hull_slate", bucket="heavy")
                for rz in (1.60, 4.45, 7.30):
                    gb.chamfer_box((mx, cy, rz), (1.02, 8.60, 0.44), cut=0.06, mat="ty_hull_gunmetal", bucket="mech")
                for ry_off in (-3.2, 0.0, +3.2):
                    gb.chamfer_box((mx, cy + ry_off, 4.45), (0.98, 0.42, 8.10), cut=0.05, mat="ty_int_frame_dark", bucket="mech")
                # Interlocking leading edge bezel + high-visibility hazard edge + amber status beacon
                lead_y = cy - side * 4.58
                gb.chamfer_box((mx, lead_y, 4.45), (0.94, 0.24, 8.50), cut=0.04, mat="ty_titanium_bare", bucket="mech")
                gb.box((mx, lead_y + side * 0.26, 4.45), (0.96, 0.20, 7.40), "ty_hazard_yellow", bucket="fine")
                gb.box((mx, lead_y + side * 0.62, 4.45), (0.96, 0.14, 2.60), "ty_emi_amber", bucket="raw")
                partitioner.add_builder(pname, gb, mats, uv_proj_fn=uv_proj)

        # 2 Heavy Armored Broadside Vertical-Slide Hangar Blast Gates (parked OPEN in upper transom -> slide -3.65 m Z to seal!)
        for side, side_tag in ((+1.0, "port"), (-1.0, "stbd")):
            pname = f"broadside_{side_tag}_door"
            gb = ShipKitBuilder(f"bastion_v7_{pname}", slots=TY_SLOTS)
            gb.push_tr((+14.5, side * 27.2, +8.80), (0.0, 0.0, side * math.radians(-14.0)))
            gb.chamfer_box((0.0, 0.0, 0.0), (8.80, 0.72, 3.65), cut=0.14, mat="ty_hull_slate", bucket="heavy")
            for dx_r in (-3.2, -1.1, +1.1, +3.2):
                gb.chamfer_box((dx_r, 0.0, 0.0), (0.38, 0.84, 3.30), cut=0.05, mat="ty_hull_gunmetal", bucket="mech")
            gb.chamfer_box((0.0, 0.0, -1.72), (8.60, 0.80, 0.24), cut=0.04, mat="ty_titanium_bare", bucket="mech")
            gb.box((0.0, side * 0.38, -1.42), (7.80, 0.06, 0.22), "ty_hazard_yellow", bucket="fine")
            gb.box((0.0, side * 0.39, -0.25), (3.40, 0.05, 0.14), "ty_emi_amber", bucket="raw")
            gb.pop_xform()
            partitioner.add_builder(pname, gb, mats, uv_proj_fn=uv_proj)

    def _build_bastion_v7_blast_gate_colliders(
        mats: dict[str, bpy.types.Material],
    ) -> dict[str, bpy.types.Object]:
        """Builds simple moving collision proxies (`block_simple` `_c.glb`) for all 6 Bastion blast gates."""
        out: dict[str, bpy.types.Object] = {}
        for portal_tag, mx in (("bow", +48.0), ("stern", -54.0)):
            for side, side_tag in ((+1.0, "port"), (-1.0, "stbd")):
                pname = f"hangar_{portal_tag}_door_{side_tag}"
                cb = ShipKitBuilder(f"bastion_v7_{pname}_collision", slots=TY_SLOTS)
                cb.box((mx, side * 13.65, 4.45), (0.90, 9.40, 8.80), "ty_armor_carbon", bucket="raw")
                out[pname] = cb.finish(mats)
        for side, side_tag in ((+1.0, "port"), (-1.0, "stbd")):
            pname = f"broadside_{side_tag}_door"
            cb = ShipKitBuilder(f"bastion_v7_{pname}_collision", slots=TY_SLOTS)
            cb.push_tr((+14.5, side * 27.2, +8.80), (0.0, 0.0, side * math.radians(-14.0)))
            cb.box((0.0, 0.0, 0.0), (8.80, 0.76, 3.65), "ty_armor_carbon", bucket="raw")
            cb.pop_xform()
            out[pname] = cb.finish(mats)
        return out

    def _build_bastion_v7_collision_mesh(
        mats: dict[str, bpy.types.Material],
        *,
        include_moving_parts: bool = True,
    ) -> bpy.types.Object:
        """Watertight multi-deck walkable interior + open `bastion_main_lift` shaft collision proxy."""
        cb = ShipKitBuilder("bastion_v7_collision", slots=TY_SLOTS)
        ex, ey = ELEVATOR_SHAFT_BL_XY
        # Deck A Hangar floor (-54..+48, Y in [-9.8..+9.8]) + Elevator Base Floor + Flight deck roof slab (Z = 9.85)
        cb.box((-3.0, 0.0, -0.25), (104.0, 20.0, 0.50), "ty_armor_carbon", bucket="raw")
        cb.box((ex, ey + 0.65, -0.25), (3.60, 4.60, 0.50), "ty_armor_carbon", bucket="raw")
        cb.box((-3.0, 0.0, +9.95), (102.0, 22.8, 0.90), "ty_armor_carbon", bucket="raw")
        # Port carrier flank (continuous) + Starboard flank SPLIT cleanly around open `bastion_main_lift` shaft & Hangar portal!
        cb.box((+20.0, +20.5, +5.40), (122.0, 21.5, 11.4), "ty_armor_carbon", bucket="raw")
        cb.box((+39.325, -20.5, +5.40), (83.35, 21.5, 11.4), "ty_armor_carbon", bucket="raw")
        cb.box((-23.325, -20.5, +5.40), (35.35, 21.5, 11.4), "ty_armor_carbon", bucket="raw")
        cb.box((ex, -22.65, +5.40), (3.30, 17.2, 11.4), "ty_armor_carbon", bucket="raw")
        for sy in (-1.0, +1.0):
            cb.box((-24.0, sy * 31.2, +5.20), (74.0, 14.5, 8.2), "ty_armor_carbon", bucket="raw")
            cb.box((-64.0, sy * 18.0, +5.50), (18.0, 22.0, 12.0), "ty_armor_carbon", bucket="raw")
        # Deep ventral reactor keel & 6 grounded landing gear columns down to -GEAR_M (omitted when split_parts=True!)
        cb.box((-8.0, 0.0, -7.20), (106.0, 20.0, 8.6), "ty_armor_carbon", bucket="raw")
        if include_moving_parts:
            for gx in (16.0, -12.0, -40.0):
                for sy in (-1.0, +1.0):
                    cb.box((gx, sy * 8.6, -12.0), (5.0, 3.2, 2.4), "ty_armor_carbon", bucket="raw")
        # Deck B Mess & Medbay floor SPLIT around open `bastion_main_lift` shaft + Lobby Gallery + Transfer Bridge!
        cb.box((+6.8,  -15.2, DECK_CREW_REACTOR_Z - 0.14), (18.2, 9.8, 0.28), "ty_armor_carbon", bucket="raw")
        cb.box((-14.6, -15.2, DECK_CREW_REACTOR_Z - 0.14), (18.2, 9.8, 0.28), "ty_armor_carbon", bucket="raw")
        cb.box((-4.0,  -17.2, DECK_CREW_REACTOR_Z - 0.14), (3.20, 6.2, 0.28), "ty_armor_carbon", bucket="raw")
        cb.box((-4.0,   -9.75, DECK_CREW_REACTOR_Z - 0.14), (7.60, 2.60, 0.28), "ty_armor_carbon", bucket="raw")
        cb.box((-22.2,  -5.6, DECK_CREW_REACTOR_Z - 0.14), (4.20, 11.4, 0.28), "ty_armor_carbon", bucket="raw")
        # Reactor Cathedral floor, mezzanine side catwalks, walls & roof
        cb.box((-36.5, 0.0, DECK_CREW_REACTOR_Z - 0.14), (25.5, 18.2, 0.28), "ty_armor_carbon", bucket="raw")
        for sy in (-1.0, +1.0):
            cb.box((-36.5, sy * 6.50, 13.50), (22.0, 4.80, 0.28), "ty_armor_carbon", bucket="raw")
            cb.box((-28.6, sy * 4.35, 13.50), (4.40, 2.20, 0.28), "ty_armor_carbon", bucket="raw")
        cb.box((-36.5, 0.0, +17.50), (26.5, 19.6, 1.40), "ty_armor_carbon", bucket="raw")
        # Starboard Command Bridge + Deck D Elevator Approach Vestibule floors & roof (leaving shaft open!)
        cb.box((-4.0,  -9.75, DECK_BRIDGE_Z - 0.16), (3.60, 2.60, 0.32), "ty_armor_carbon", bucket="raw")
        cb.box((-0.15, -11.95, DECK_BRIDGE_Z - 0.16), (4.60, 6.80, 0.32), "ty_armor_carbon", bucket="raw")
        cb.box((+9.2, -12.4, DECK_BRIDGE_Z - 0.16), (15.4, 13.0, 0.32), "ty_armor_carbon", bucket="raw")
        cb.box((+9.2, -12.4, +20.80), (15.4, 12.6, 1.20), "ty_armor_carbon", bucket="raw")
        # Open elevator shaft 3-wall enclosure (+Y_bl portal open at all 3 stops!)
        cb.box((ex, ey - 1.50, 9.80), (3.00, 0.24, 19.6), "ty_armor_carbon", bucket="raw")
        cb.box((ex - 1.50, ey, 9.80), (0.24, 3.00, 19.6), "ty_armor_carbon", bucket="raw")
        cb.box((ex + 1.50, ey, 9.80), (0.24, 3.00, 19.6), "ty_armor_carbon", bucket="raw")
        return cb.finish(mats)

    # -----------------------------------------------------------------------
    # 3. MASTER ASSEMBLY (39 BESPOKE CDV7_BST_* + FULL MULTI-DECK INTERIOR!)
    # -----------------------------------------------------------------------
    def _spawn(
        scene: bpy.types.Scene,
        mesh: bpy.types.Mesh,
        name: str,
        pos: tuple[float, float, float],
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = 1.0,
    ) -> bpy.types.Object:
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        obj.location = Vector(pos)
        obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
        obj.scale = (scale, scale, scale) if isinstance(scale, (int, float)) else tuple(float(s) for s in scale)
        return obj

    def _get_ty_mesh(part_id: str, mats: dict[str, bpy.types.Material], cache: dict[str, bpy.types.Mesh]) -> bpy.types.Mesh:
        key = f"bst7_ty__{part_id}"
        m = cache.get(key)
        if m is not None:
            return m
        obj, _sockets = build_ty_part(part_id, mats=mats, livery="standard")
        mesh = obj.data
        mesh.name = key
        mesh.use_fake_user = True
        bpy.data.objects.remove(obj, do_unlink=True)
        cache[key] = mesh
        return mesh

    def build_bastion_v7_scene(
        scene: bpy.types.Scene,
        kit_cache: dict[str, bpy.types.Mesh] | None = None,
        export_glb: bool = True,
        export_kit: bool = False,
        out_dir: str = BASTION_V7_OUT_DIR,
        split_parts: bool = False,
    ) -> tuple[list[bpy.types.Object], dict[str, Any]]:
        """Assembles Bastion V7 (156m monolithic hull + 39 bespoke cdv7_bst_* + 5-room multi-deck interior).

        When ``split_parts=True`` (opt-in Phase A Track A1), the 6 capital landing gear pads and
        6 bow/stern/broadside hangar blast gates (+ paired `block_simple` colliders) are partitioned
        under ``parts/bastion_v7_<part>.glb`` with zero triangle loss while default ``split_parts=False``
        remains 100% backwards-compatible monolithic.
        """
        os.makedirs(out_dir, exist_ok=True)
        ty_mats, kit_mats = build_bastion_v7_materials(out_dir)
        if kit_cache is None:
            kit_cache = {}

        if export_kit:
            _man, exported_meshes = build_and_export_varda_concord_v7_bespoke_kit(
                out_dir=VARDA_CONCORD_V7_EXT_OUT_DIR, mats=kit_mats, keep_meshes=True, only_prefix="cdv7_"
            )
            kit_cache.update(exported_meshes)

        partitioner: V7PartPartitioner | None = (
            V7PartPartitioner(build_bastion_v7_articulation_plan(), out_dir) if split_parts else None
        )
        objs: list[bpy.types.Object] = []
        used_ty_parts: set[str] = set()

        # 1. Monolithic Polaris x Idris Exterior Hull + Multi-Deck Interior Architecture & Main Lift Shaft
        hull_obj = _build_bastion_v7_exterior_hull_and_decks(ty_mats, include_moving_parts=not split_parts)
        objs.append(hull_obj)

        if partitioner is not None:
            _build_bastion_v7_split_hull_parts(partitioner, ty_mats)

        # 2. Place ALL 39 Ship-Specific Bespoke `cdv7_bst_*` Capital Assemblies (ZERO legacy sc_ext_* stamps!)
        for spec in BASTION_V7_BESPOKE_PLACEMENTS:
            if split_parts and spec["part_id"] == "cdv7_bst_prow_heavy_turret_barbette":
                # Guard all 7 baked static capital railgun barbettes when split_parts=True so articulated
                # `SM_bastion_v7_turret_heavy_{base,guns}` (6x) & `SM_bastion_v7_turret_stern_spine_{base,guns}`
                # mount cleanly without static barrel/gunhouse clipping.
                continue
            mesh = get_varda_concord_bespoke_part_mesh(spec["part_id"], kit_mats, kit_cache, prefix="cdv7")
            ob = _spawn(
                scene, mesh, f"bst7_bespoke_{spec['name']}",
                tuple(spec["pos"]), tuple(spec["rot_deg"]), tuple(spec["scale"]),
            )
            objs.append(ob)

        def place_ty(pid: str, pos, rot_deg=(0.0, 0.0, 0.0), scale=1.0, name=None, bucket: str | None = None):
            used_ty_parts.add(pid)
            mesh = _get_ty_mesh(pid, ty_mats, kit_cache)
            ob = _spawn(scene, mesh, name or f"bst7_{pid}", pos, rot_deg, scale)
            if partitioner is not None and bucket is not None:
                partitioner.add_object(bucket, ob)
            else:
                objs.append(ob)
            return ob

        # 3. Core Bow Spinal Cannons, Ventral Landing Gear Struts & Docking Airlocks
        for side, tag in ((+1.0, "port"), (-1.0, "stbd")):
            place_ty("ty_ext_gimbal_autocannon", (75.0, side * 14.5, 1.05), (0, 0, 0), scale=3.65, name=f"bst7_bow_gun_{tag}")
            place_ty("ty_ext_sensor_nose_array", (79.5, side * 12.6, 3.65), (0, 0, 0), scale=2.70, name=f"bst7_prow_sensor_{tag}")
            place_ty("ty_ext_airlock_docking_collar", (34.0, side * 25.4, 4.4), (-90.0 if side > 0 else 90.0, 0, 0),
                     scale=2.25, name=f"bst7_dock_{tag}")
            for ltag, gx in (("fwd", 16.0), ("mid", -12.0), ("aft", -40.0)):
                place_ty(
                    "ty_ext_landing_gear_strut",
                    (gx, side * 8.6, -GEAR_M),
                    (0, 0, 90),
                    scale=1.55,
                    name=f"bst7_gear_{ltag}_{tag}",
                    bucket=f"gear_{ltag}_{tag}",
                )

        # 4. Walkable Deck A: Through-Deck Cathedral Fighter Hangar (Z = 0.00 m)
        for bx in (-36.0, -12.0, +12.0, +36.0):
            for cy in (-3.2, +3.2):
                place_ty("ty_sys_cargo_mag_grid_2m", (bx, cy, 0.0), (0, 0, 0), scale=2.25, name=f"bst7_pad_{bx}_{cy}")
        for hx in range(-44, 45, 8):
            place_ty("ty_int_railing_safety_2m",      (float(hx), +7.75, 4.62), (0, 0, 0),   scale=(3.9, 1.2, 1.15))
            place_ty("ty_int_railing_safety_2m",      (float(hx), -7.75, 4.62), (0, 0, 180), scale=(3.9, 1.2, 1.15))
            place_ty("ty_int_wall_ribbed_2m",         (float(hx), +9.35, 0.0),  (0, 0, 0),   scale=(3.8, 1.2, 1.75))
            if abs(hx - (-4)) > 4:
                place_ty("ty_int_wall_ribbed_2m",     (float(hx), -9.35, 0.0),  (0, 0, 180), scale=(3.8, 1.2, 1.75))
            place_ty("ty_sys_conduit_power_run_2m",   (float(hx), +9.20, 3.65), (0, 0, 0),   scale=(3.8, 1.4, 1.4))
            place_ty("ty_sys_conduit_coolant_run_2m", (float(hx), -9.20, 3.65), (0, 0, 180), scale=(3.8, 1.4, 1.4))
        for jx in (-24.0, 0.0, +24.0):
            place_ty("ty_sys_conduit_junction_box", (jx, +9.15, 1.35), (0, 0, 0),   scale=1.35, name=f"bst7_hangar_jbox_p_{jx}")
            place_ty("ty_sys_conduit_junction_box", (jx, -9.15, 1.35), (0, 0, 180), scale=1.35, name=f"bst7_hangar_jbox_s_{jx}")
        # Twin Hangar-to-M_catwalk Access Stairs (Deck A Z=0.0 -> M_catwalk Z=4.62 m!)
        place_ty("ty_int_stairs_deck_flight_3m", (-32.0, +7.80, 0.0), (0, 0, 0), scale=(1.35, 1.05, 4.62 / 2.60), name="bst7_catwalk_stairs_p")
        place_ty("ty_int_stairs_deck_flight_3m", (-32.0, -7.80, 0.0), (0, 0, 0), scale=(1.35, 1.05, 4.62 / 2.60), name="bst7_catwalk_stairs_s")

        # 5. Walkable Deck B: Crew Mess Hall + Fleet Medbay Hardware (Z = 10.40 m)
        place_ty("ty_int_bulkhead_door_frame_2m", (-1.8, -14.8, DECK_CREW_REACTOR_Z), (0, 0, 0), scale=1.15, name="bst7_mess_door")
        place_ty("ty_int_bulkhead_door_frame_2m", (-6.2, -14.8, DECK_CREW_REACTOR_Z), (0, 0, 0), scale=1.15, name="bst7_medbay_door")
        for bkx in (+2.0, +6.5, +11.0):
            place_ty("ty_int_bunk_module_2m", (bkx, -18.8, DECK_CREW_REACTOR_Z), (0, 0, 180), scale=1.00, name=f"bst7_crew_bunk_{bkx}")
            place_ty("ty_int_wall_ribbed_2m", (bkx, -10.72, DECK_CREW_REACTOR_Z), (0, 0, 0), scale=(1.9, 1.0, 1.55), name=f"bst7_mess_wall_{bkx}")
            place_ty("ty_sys_conduit_power_run_2m", (bkx, -10.85, DECK_CREW_REACTOR_Z + 3.85), (0, 0, 0), scale=(1.9, 1.15, 1.15), name=f"bst7_mess_cond_{bkx}")
        place_ty("ty_sys_conduit_junction_box", (+13.2, -10.85, DECK_CREW_REACTOR_Z + 1.25), (0, 0, 0), scale=1.15, name="bst7_mess_jbox")
        for mdx in (-9.2, -13.6, -18.0):
            place_ty("ty_int_wall_ribbed_2m", (mdx, -10.72, DECK_CREW_REACTOR_Z), (0, 0, 0), scale=(1.9, 1.0, 1.55), name=f"bst7_medbay_wall_{mdx}")
            place_ty("ty_sys_conduit_coolant_run_2m", (mdx, -10.85, DECK_CREW_REACTOR_Z + 3.85), (0, 0, 0), scale=(1.9, 1.15, 1.15), name=f"bst7_medbay_cond_{mdx}")
        place_ty("ty_sys_conduit_junction_box", (-16.2, -10.85, DECK_CREW_REACTOR_Z + 1.25), (0, 0, 0), scale=1.15, name="bst7_medbay_jbox")
        place_ty("ty_sys_life_support_unit", (-19.8, -11.6, DECK_CREW_REACTOR_Z), (0, 0, 0), scale=1.10, name="bst7_medbay_lifesup")
        place_ty("ty_sys_avionics_blade_rack", (-8.5, -11.6, DECK_CREW_REACTOR_Z), (0, 0, 0), scale=1.08, name="bst7_medbay_diag_rack")

        # 6. Walkable Deck D: Starboard Conning Tower Command Bridge & CIC (100.0% UNOBSTRUCTED POV!)
        place_ty("ty_int_bulkhead_door_frame_2m", (1.95, -12.4, DECK_BRIDGE_Z), (0, 0, 0), scale=1.18, name="bst7_bridge_door")
        for gx in (3.6, 12.6):
            place_ty("ty_int_floor_grate_conduit_2m", (gx, -12.4, DECK_BRIDGE_Z), (0, 0, 0), scale=(1.15, 1.25, 1.0))
        place_ty("ty_bridge_holo_nav_table", (9.50, -12.4, 16.28), (0, 0, 0), scale=1.35, name="bst7_bridge_holo_table")
        place_ty("ty_cockpit_pilot_seat",    (5.60, -12.4, 16.54), (0, 0, -90), scale=1.00, name="bst7_captain_seat")

        place_ty("ty_cockpit_pilot_seat",         BRIDGE_SEAT_POS,       (0, 0, -90), scale=1.00, name="bst7_helm_seat")
        place_ty("ty_cockpit_hotas_and_throttle", (13.65, -12.4, 16.20), (0, 0, -90), scale=1.00, name="bst7_helm_hotas")
        place_ty("ty_cockpit_mfd_console_wrap",   (14.22, -12.4, 16.02), (0, 0, -90), scale=(1.08, 1.08, 0.94), name="bst7_helm_mfd")
        place_ty("ty_cockpit_overhead_breakers",  (13.60, -12.4, 19.42), (0, 0, -90), scale=1.10, name="bst7_helm_overhead")

        place_ty("ty_cockpit_pilot_seat",         (11.95,  -9.25, 16.20), (0, 0, -106), scale=1.00, name="bst7_atc_seat")
        place_ty("ty_cockpit_hotas_and_throttle", (12.24,  -9.33, 16.20), (0, 0, -106), scale=1.00, name="bst7_atc_hotas")
        place_ty("ty_cockpit_mfd_console_wrap",   (12.74,  -9.50, 16.20), (0, 0, -106), scale=1.06, name="bst7_atc_mfd")
        place_ty("ty_cockpit_pilot_seat",         (11.95, -15.55, 16.20), (0, 0, -74),  scale=1.00, name="bst7_weap_seat")
        place_ty("ty_cockpit_hotas_and_throttle", (12.24, -15.47, 16.20), (0, 0, -74),  scale=1.00, name="bst7_weap_hotas")
        place_ty("ty_cockpit_mfd_console_wrap",   (12.74, -15.30, 16.20), (0, 0, -74),  scale=1.06, name="bst7_weap_mfd")

        place_ty("ty_cockpit_pilot_seat",         (7.80,  -8.35, 16.20), (0, 0, -110), scale=1.0, name="bst7_cic_seat_p")
        place_ty("ty_cockpit_mfd_console_wrap",   (8.52,  -8.62, 16.20), (0, 0, -110), scale=1.0, name="bst7_cic_mfd_p")
        place_ty("ty_cockpit_pilot_seat",         (7.80, -16.45, 16.20), (0, 0, -70),  scale=1.0, name="bst7_cic_seat_s")
        place_ty("ty_cockpit_mfd_console_wrap",   (8.52, -16.18, 16.20), (0, 0, -70),  scale=1.0, name="bst7_cic_mfd_s")
        place_ty("ty_sys_avionics_blade_rack",    (2.55,  -9.35, 16.20), (0, 0, 90),   scale=1.15, name="bst7_bridge_avionics_p")
        place_ty("ty_sys_avionics_blade_rack",    (2.55, -15.45, 16.20), (0, 0, 90),   scale=1.15, name="bst7_bridge_avionics_s")
        place_ty("ty_sys_conduit_junction_box",   (2.45, -17.20, 17.35), (0, 0, 90),   scale=1.12, name="bst7_jbox_bridge")

        # 7. Walkable Deck B/C: Capital Engineering & Reactor Drive Cathedral (Z = 10.40 m / 13.64 m)
        place_ty("ty_int_bulkhead_door_frame_2m", (-23.8, 0.0, DECK_CREW_REACTOR_Z), (0, 0, 0), scale=1.15, name="bst7_reactor_door")
        place_ty("ty_sys_jump_drive_core",        (-43.2, 0.0, DECK_CREW_REACTOR_Z), (0, 0, 90), scale=2.15, name="bst7_capital_jump_core")
        for ay in (-5.8, -2.0, +2.0, +5.8):
            place_ty("ty_int_wall_ribbed_2m", (-48.45, ay, 10.40), (0, 0, 90), scale=(1.8, 1.0, 1.25))
            place_ty("ty_int_wall_ribbed_2m", (-48.45, ay, 13.62), (0, 0, 90), scale=(1.8, 1.0, 1.12))
        for cy in (-4.0, 0.0, +4.0):
            place_ty("ty_sys_conduit_power_run_2m",   (-48.40, cy, 13.25), (0, 0, 90), scale=(2.0, 1.3, 1.3))
            place_ty("ty_sys_conduit_coolant_run_2m", (-48.40, cy, 15.30), (0, 0, 90), scale=(2.0, 1.3, 1.3))

        place_ty("ty_sys_engine_room_manifold", (-38.8, +5.55, 10.40), (0, 0, 0),   scale=1.42, name="bst7_eng_manifold_port")
        place_ty("ty_sys_engine_room_manifold", (-38.8, -5.55, 10.40), (0, 0, 180), scale=1.42, name="bst7_eng_manifold_stbd")

        for bx, pid, bname in (
            (-34.2, "ty_sys_power_plant_bay", "bst7_pwr_p1"),
            (-32.2, "ty_sys_power_plant_bay", "bst7_pwr_p2"),
            (-30.2, "ty_sys_cooler_unit_bay", "bst7_clr_p"),
            (-28.2, "ty_sys_capacitor_bank_bay", "bst7_cap_p"),
        ):
            place_ty(pid, (bx, +7.65, 10.40), (0, 0, 0), scale=1.32, name=bname)
        for bx, pid, bname in (
            (-34.2, "ty_sys_power_plant_bay", "bst7_pwr_s1"),
            (-32.2, "ty_sys_shield_generator_bay", "bst7_shd_s"),
            (-30.2, "ty_sys_cooler_unit_bay", "bst7_clr_s"),
            (-28.2, "ty_sys_life_support_unit", "bst7_ls_s"),
        ):
            place_ty(pid, (bx, -7.65, 10.40), (0, 0, 180), scale=1.32, name=bname)

        for cx in (-45.0, -41.0, -37.0, -33.0, -29.0):
            place_ty("ty_sys_conduit_power_run_2m",   (cx, +8.50, 12.95), (0, 0, 0),   scale=(2.0, 1.35, 1.35))
            place_ty("ty_sys_conduit_coolant_run_2m", (cx, +8.50, 15.80), (0, 0, 0),   scale=(2.0, 1.35, 1.35))
            place_ty("ty_sys_conduit_power_run_2m",   (cx, -8.50, 12.95), (0, 0, 180), scale=(2.0, 1.35, 1.35))
            place_ty("ty_sys_conduit_coolant_run_2m", (cx, -8.50, 15.80), (0, 0, 180), scale=(2.0, 1.35, 1.35))
        place_ty("ty_sys_conduit_junction_box", (-35.8, +8.35, 11.65), (0, 0, 0),   scale=1.25, name="bst7_jbox_reactor_p")
        place_ty("ty_sys_conduit_junction_box", (-35.8, -8.35, 11.65), (0, 0, 180), scale=1.25, name="bst7_jbox_reactor_s")

        place_ty("ty_int_stairs_deck_flight_3m", (-28.6, +4.35, 10.40), (0, 0, 0), scale=(1.05, 1.08, 3.22 / 2.60), name="bst7_eng_stairs_p")
        place_ty("ty_int_stairs_deck_flight_3m", (-28.6, -4.35, 10.40), (0, 0, 0), scale=(1.05, 1.08, 3.22 / 2.60), name="bst7_eng_stairs_s")
        for mx in (-46.0, -42.0, -38.0, -34.0, -30.0):
            place_ty("ty_int_railing_safety_2m", (mx, +5.20, 13.64), (0, 0, 0),   scale=(2.0, 1.1, 1.1))
            place_ty("ty_int_railing_safety_2m", (mx, -5.20, 13.64), (0, 0, 180), scale=(2.0, 1.1, 1.1))
            place_ty("ty_int_wall_ribbed_2m",    (mx, +8.55, 13.64), (0, 0, 0),   scale=(2.0, 1.1, 1.12))
            place_ty("ty_int_wall_ribbed_2m",    (mx, -8.55, 13.64), (0, 0, 180), scale=(2.0, 1.1, 1.12))
        place_ty("ty_int_railing_safety_2m", (-27.1, 0.0, 13.64), (0, 0, -90), scale=(2.6, 1.1, 1.1))

        # 8. Hard Verification Audits (Zero-Clearcoat + 100.0% Capital Bridge BVH Sightline!)
        audit_objs = objs + (partitioner.all_part_objects() if partitioner is not None else [])
        bpy.context.view_layer.update()
        cc_audit = enforce_and_audit_zero_clearcoat_objs(audit_objs)
        if not cc_audit["zero_clearcoat_pass"]:
            raise RuntimeError(f"Bastion V7 clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")

        sightline_audit = audit_pilot_sightline(
            audit_objs,
            eye_pos=BRIDGE_EYE_POS,
            az_range_deg=(-24.0, 24.0),
            el_range_deg=(-7.0, 16.0),
            min_clear_dist=35.0,
        )
        if not sightline_audit["pass_100pct_clear"]:
            raise RuntimeError(f"Bastion V7 bridge BVH sightline BLOCKED: {sightline_audit['blockers']}")

        total_tris = 0
        all_mat_names: set[str] = set()
        bmin = [1e9, 1e9, 1e9]
        bmax = [-1e9, -1e9, -1e9]
        for ob in audit_objs:
            if ob.type == "MESH" and ob.data is not None:
                ob.data.calc_loop_triangles()
                total_tris += len(ob.data.loop_triangles)
                for m in ob.data.materials:
                    if m is not None:
                        all_mat_names.add(m.name)
                for c in ob.bound_box:
                    wc = ob.matrix_world @ Vector(c)
                    for i in range(3):
                        bmin[i] = min(bmin[i], float(wc[i]))
                        bmax[i] = max(bmax[i], float(wc[i]))

        glb_path = os.path.join(out_dir, "bastion_v7_hull_static.glb" if split_parts else "bastion_v7.glb")
        col_glb_path = os.path.join(out_dir, "bastion_v7_c.glb")
        glb_info: dict[str, Any] = {}
        col_glb_info: dict[str, Any] = {}
        articulation_export: dict[str, Any] | None = None

        if export_glb:
            if partitioner is None:
                export_objs_glb(objs, glb_path)
                glb_info = inspect_glb_materials(glb_path)

            col_obj = _build_bastion_v7_collision_mesh(ty_mats, include_moving_parts=not split_parts)
            gate_cols = _build_bastion_v7_blast_gate_colliders(ty_mats) if partitioner is not None else {}
            try:
                export_objs_glb([col_obj], col_glb_path)
                col_glb_info = inspect_glb_materials(col_glb_path)
                col_glb_info["valid_collision_mesh"] = True
                if partitioner is not None:
                    for g_name, g_col in gate_cols.items():
                        partitioner.add_collider_object(g_name, g_col)
                    articulation_export = partitioner.export_all(objs, expected_total_tris=total_tris)
                    glb_info = articulation_export.get("static_hull_glb_info") or {}
            finally:
                for tmp_col in [col_obj, *gate_cols.values()]:
                    if tmp_col is None:
                        continue
                    me_c = tmp_col.data
                    bpy.data.objects.remove(tmp_col, do_unlink=True)
                    if me_c is not None and me_c.users == 0:
                        bpy.data.meshes.remove(me_c)

        report = build_bastion_v7_report_dict(
            total_tris=total_tris,
            object_count=len(audit_objs),
            used_ty_parts=sorted(used_ty_parts),
            cc_audit=cc_audit,
            sightline_audit=sightline_audit,
            all_mat_names=sorted(all_mat_names),
            glb_info=glb_info,
            col_glb_info=col_glb_info,
            bmin=(bmin[0], bmin[1], bmin[2]),
            bmax=(bmax[0], bmax[1], bmax[2]),
            articulation_export=articulation_export,
        )

        if export_glb:
            rep_path = os.path.join(out_dir, "bastion_v7_report.json")
            with open(rep_path, "w", encoding="utf-8") as fh:
                json.dump(report, fh, indent=2)
            print(
                f"[build_bastion_v7] EXPORTED {glb_path} + bastion_v7_c.glb | {total_tris:,d} tris | "
                f"split_parts={split_parts} | {len(BASTION_V7_BESPOKE_PLACEMENTS)} bespoke cdv7_bst_* parts | "
                f"L={report['length']}m W={report['width']}m H={report['height']}m | "
                f"elevators={len(report['elevators'])} | "
                f"clearcoat_pass={cc_audit['zero_clearcoat_pass']} | "
                f"bridge_clear={sightline_audit['unobstructed_pct']}% (pass={sightline_audit['pass_100pct_clear']})",
                flush=True,
            )

        return audit_objs, report

    # -----------------------------------------------------------------------
    # 4. 6-ANGLE BRUTAL VISUAL INSPECTION STUDIO (< 240 KB EACH + 6-UP SHEET!)
    # -----------------------------------------------------------------------
    def _add_bastion_v7_interior_lights(scene: bpy.types.Scene) -> None:
        # Through-Deck Cathedral Hangar
        add_v7_point(scene, "B7_BowPortal",   (+48.5, 0.0, 4.5), 5400.0, (0.24, 0.80, 0.96), 2.5, hide_glossy=True)
        add_v7_point(scene, "B7_SternPortal", (-54.5, 0.0, 4.5), 5400.0, (0.24, 0.80, 0.96), 2.5, hide_glossy=True)
        # Starboard Conning Tower Command Bridge
        add_v7_point(scene, "B7_BridgeHolo", (9.50, -12.4, 17.80), 460.0, (0.24, 0.80, 0.96), 0.60, hide_glossy=True)
        add_v7_area(scene,  "B7_BridgeTop1", (6.5,  -12.4, 19.55), (9.5,  -12.4, 16.3), 540.0, (0.98, 0.94, 0.86), 4.0, 3.0, hide_glossy=True)
        add_v7_area(scene,  "B7_BridgeTop2", (12.8, -12.4, 19.45), (13.4, -12.4, 16.3), 460.0, (0.90, 0.95, 1.00), 3.8, 2.8, hide_glossy=True)
        add_v7_point(scene, "B7_HelmGlow",   (13.6, -12.4, 17.35), 130.0, (0.26, 0.82, 0.96), 0.40, hide_glossy=True)
        # Crew Mess & Medbay + Main Lift Lobby
        add_v7_area(scene,  "B7_MessLight",  ( +6.5, -15.2, 14.8), ( +6.5, -15.2, 10.4), 680.0, (0.98, 0.94, 0.84), 6.0, 3.5, hide_glossy=True)
        add_v7_area(scene,  "B7_MedLight",   (-14.0, -15.2, 14.8), (-14.0, -15.2, 10.4), 680.0, (0.90, 0.96, 1.00), 6.0, 3.5, hide_glossy=True)
        # Capital Reactor & Drive Cathedral
        add_v7_area(scene,  "B7_ReactTop1", (-31.5, 0.0, 15.95), (-33.5, 0.0, 10.4), 2800.0, (0.94, 0.96, 0.98), 7.5, 5.5, hide_glossy=True)
        add_v7_area(scene,  "B7_ReactTop2", (-41.5, 0.0, 15.95), (-41.0, 0.0, 10.6), 2600.0, (0.98, 0.94, 0.86), 7.5, 5.5, hide_glossy=True)
        add_v7_point(scene, "B7_JumpCore",  (-41.2,  0.0, 12.8), 1450.0, (0.24, 0.82, 0.98), 0.95, hide_glossy=True)
        add_v7_point(scene, "B7_ManPort",   (-38.8, +3.6, 12.6),  780.0, (0.24, 0.78, 0.96), 0.75, hide_glossy=True)
        add_v7_point(scene, "B7_ManStbd",   (-38.8, -3.6, 12.6),  780.0, (0.24, 0.78, 0.96), 0.75, hide_glossy=True)
        add_v7_point(scene, "B7_Trench1",   (-30.5,  0.0, 10.12), 260.0, (0.94, 0.68, 0.28), 0.45, hide_glossy=True)
        add_v7_point(scene, "B7_Trench2",   (-36.0,  0.0, 10.12), 280.0, (0.24, 0.80, 0.96), 0.45, hide_glossy=True)

    def render_bastion_v7_inspection_studio(
        scene: bpy.types.Scene,
        report: dict[str, Any],
        out_dir: str = BASTION_V7_OUT_DIR,
        samples: int = 96,
    ) -> dict[str, int]:
        """Renders all 6 brutal inspection JPEGs (< 240 KB) + 1 labeled 6-up contact sheet."""
        os.makedirs(out_dir, exist_ok=True)
        saved: dict[str, int] = {}

        with tempfile.TemporaryDirectory(prefix="bst7_studio_") as td:
            tmp_png = os.path.join(td, "frame.png")

            # 1. Hero Front-3/4 Polaris Atmospheric Capital Carrier
            print("[build_bastion_v7] Render [1/7]: 1_hero_3q_capital_carrier...", flush=True)
            cleanup_lights_and_cams(scene)
            configure_v7_cycles_agx(scene, 1340, 760, samples=samples, exposure=0.22)
            set_v7_warship_atmospheric_sky(scene, strength=1.78)
            add_v7_sun(scene, "B7_HeroSun", azimuth_deg=-52.0, elevation_deg=24.0, energy=7.0)
            add_v7_area(scene, "B7_CloudFill", (18.0, -32.0, -96.0), (0.0, 0.0, -2.0), 280000.0, (0.56, 0.68, 0.82), 120.0)
            _add_bastion_v7_interior_lights(scene)
            add_v7_camera(scene, (+144.0, -92.0, +33.0), (+4.0, -2.0, +4.0), lens=36.0, clip_end=4000.0)
            im_1 = render_to_rgb_u8(scene, tmp_png)

            # 2. Dorsal Macro (Recessed 0.55m Catapult Trenches, Radiator Canyons & Sunken Prow Railgun Barbettes!)
            print("[build_bastion_v7] Render [2/7]: 2_dorsal_catapult_and_radiator_macro...", flush=True)
            cleanup_lights_and_cams(scene)
            configure_v7_cycles_agx(scene, 1280, 760, samples=max(104, samples), exposure=0.24)
            set_v7_warship_atmospheric_sky(scene, strength=1.75)
            add_v7_sun(scene, "B7_DorsalSun", azimuth_deg=-56.0, elevation_deg=22.0, energy=7.2)
            _add_bastion_v7_interior_lights(scene)
            add_v7_camera(scene, (+58.0, -40.0, +32.0), (+22.0, -6.0, +10.5), lens=38.0, clip_end=3000.0)
            im_2 = render_to_rgb_u8(scene, tmp_png)

            # 3. Full 156m Profile & Ventral Keel Silhouette (Split-Prong Prow, Flying Buttresses & Island!)
            print("[build_bastion_v7] Render [3/7]: 3_profile_and_keel_silhouette...", flush=True)
            cleanup_lights_and_cams(scene)
            configure_v7_cycles_agx(scene, 1340, 720, samples=samples, exposure=0.22)
            set_v7_warship_atmospheric_sky(scene, strength=1.78)
            add_v7_sun(scene, "B7_ProfSun", azimuth_deg=-42.0, elevation_deg=21.0, energy=7.0)
            add_v7_area(scene, "B7_ProfFill", (0.0, -45.0, -88.0), (0.0, 0.0, -4.0), 260000.0, (0.56, 0.68, 0.82), 110.0)
            add_v7_camera(scene, (+4.0, -218.0, +10.0), (+2.0, 0.0, +4.0), lens=38.0, clip_end=4000.0)
            im_3 = render_to_rgb_u8(scene, tmp_png)

            # 4. Starboard Bridge Island, Fleet CIC Phased-Array, Broadside Portal & CIWS Gallery Macro!
            print("[build_bastion_v7] Render [4/7]: 4_island_bridge_and_ciws_macro...", flush=True)
            cleanup_lights_and_cams(scene)
            configure_v7_cycles_agx(scene, 1280, 760, samples=max(104, samples), exposure=0.24)
            set_v7_warship_atmospheric_sky(scene, strength=1.78)
            add_v7_sun(scene, "B7_IslSun", azimuth_deg=-48.0, elevation_deg=22.0, energy=7.2)
            _add_bastion_v7_interior_lights(scene)
            add_v7_camera(scene, (+52.0, -56.0, +24.5), (+6.0, -16.0, +14.0), lens=40.0, clip_end=3000.0)
            im_4 = render_to_rgb_u8(scene, tmp_png)

            # 5. Aft Monumental 6-Drive Heavy Armor Cowling Stern & Through-Deck Hangar Recovery Mouth!
            print("[build_bastion_v7] Render [5/7]: 5_aft_hex_drives_and_hangar...", flush=True)
            cleanup_lights_and_cams(scene)
            configure_v7_cycles_agx(scene, 1340, 760, samples=samples, exposure=0.22)
            set_v7_warship_atmospheric_sky(scene, strength=1.72)
            add_v7_sun(scene, "B7_SternSun", azimuth_deg=-124.0, elevation_deg=23.0, energy=7.0)
            add_v7_area(scene, "B7_SternFill", (-28.0, -24.0, -92.0), (-24.0, 0.0, -2.0), 240000.0, (0.56, 0.68, 0.82), 110.0)
            for side in (-1.0, 1.0):
                for ex, ey, ez in ((-74.0, side * 17.2, 7.6), (-70.2, side * 26.8, 4.5), (-69.6, side * 7.2, -6.3)):
                    add_v7_point(scene, f"B7_Ion_{ex}_{ey}", (ex, ey, ez), 15000.0, (0.24, 0.68, 1.0), 2.2)
            _add_bastion_v7_interior_lights(scene)
            add_v7_camera(scene, (-146.0, -84.0, +23.0), (-18.0, -2.0, +3.6), lens=32.5, clip_end=4000.0)
            im_5 = render_to_rgb_u8(scene, tmp_png)

            # 6A. 100.0% Unobstructed Capital Bridge Command POV overlooking BOTH sunlit bow prongs!
            print("[build_bastion_v7] Render [6/7]: 6A_capital_bridge_pov...", flush=True)
            cleanup_lights_and_cams(scene)
            configure_v7_cycles_agx(scene, 740, 560, samples=max(104, samples), exposure=0.30)
            set_v7_warship_atmospheric_sky(scene, strength=1.78)
            add_v7_sun(scene, "B7_BridgeSun", azimuth_deg=-28.0, elevation_deg=26.0, energy=6.8)
            _add_bastion_v7_interior_lights(scene)
            add_v7_camera(scene, (+8.80, -12.60, +18.70), (+56.0, -4.0, +9.6), lens=18.5, clip_start=0.05, clip_end=4000.0)
            im_6_pov = render_to_rgb_u8(scene, tmp_png)

            # 6B. Walkable Multi-Deck Reactor Cathedral Interior (Open Grated Conduit Trench + Jump Core!)
            print("[build_bastion_v7] Render [7/7]: 6B_reactor_cathedral_interior...", flush=True)
            cleanup_lights_and_cams(scene)
            configure_v7_cycles_agx(scene, 740, 560, samples=max(104, samples), exposure=0.42)
            set_v7_interior_world(scene, strength=0.22)
            _add_bastion_v7_interior_lights(scene)
            add_v7_area(scene, "B7_ReactFill", (-27.0, -1.8, 14.7), (-39.0, 1.5, 11.8), 1300.0, (0.94, 0.96, 0.98), 4.5, 3.0, hide_glossy=True)
            add_v7_camera(scene, (-26.8, -1.65, +12.92), (-42.5, +0.35, +11.35), lens=17.5, clip_start=0.05, clip_end=250.0)
            im_6_int = render_to_rgb_u8(scene, tmp_png)

        sa = report["sightline_audit"]
        im_6 = compose_2up_clean_split(
            "BASTION V7 // 100 PCT CLEAR BRIDGE POV + MULTI-DECK REACTOR CATHEDRAL",
            f"BVH {sa['unobstructed_pct']:.0f} PCT CLEAR",
            im_6_pov, "CAPITAL BRIDGE POV // OVERLOOKING BOTH SUNLIT BOW PRONGS",
            im_6_int, "REACTOR CATHEDRAL // OPEN GRATED TRENCH, JUMP CORE & MAIN LIFT",
        )

        sheet_6up = compose_6up_inspection_sheet(
            "BASTION V7 // CONCORD 156M BESPOKE CAPITAL CARRIER 6-ANGLE INSPECTION",
            (
                f"BASTION // CD-701 | {report['length']}M L x {report['width']}M W x {report['height']}M H | "
                f"{report['bespoke_ext_instances']} BESPOKE CDV7_BST PARTS | COAT=0.0 | LIFT=BASTION_MAIN_LIFT"
            ),
            [
                ("1. HERO FRONT-3/4 // POLARIS x IDRIS CARRIER", im_1),
                ("2. DORSAL MACRO // CATAPULTS, RADIATORS & PROW", im_2),
                ("3. FULL 156M PROFILE // KEEL & ISLAND", im_3),
                ("4. ISLAND MACRO // BRIDGE, CIC & CIWS", im_4),
                ("5. AFT 3/4 // 6-DRIVE COWLINGS & HANGAR", im_5),
                ("6. BRIDGE POV + REACTOR CATHEDRAL", im_6),
            ],
        )

        outputs = (
            ("1_hero_3q_capital_carrier", im_1, 232_000),
            ("2_dorsal_catapult_and_radiator_macro", im_2, 232_000),
            ("3_profile_and_keel_silhouette", im_3, 232_000),
            ("4_island_bridge_and_ciws_macro", im_4, 232_000),
            ("5_aft_hex_drives_and_hangar", im_5, 232_000),
            ("6_bridge_pov_and_interior", im_6, 232_000),
            ("sheet_6up", sheet_6up, 238_000),
        )
        for key, arr, lim in outputs:
            fpath = os.path.join(out_dir, BASTION_V7_INSPECTION_RENDERS[key])
            saved[key] = save_jpeg_under_limit(fpath, arr, max_bytes=lim, max_w=1396, max_h=920)

        print(
            "[build_bastion_v7] 6-Angle Inspection JPEGs (< 240 KB): "
            + " ".join(f"{k}={v // 1024}KB" for k, v in saved.items()),
            flush=True,
        )
        return saved

    def _parse_args() -> argparse.Namespace:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        ap = argparse.ArgumentParser(description="Build & Render Bastion V7 (Concord 156m Capital Carrier)")
        ap.add_argument("--out-dir", default=BASTION_V7_OUT_DIR)
        ap.add_argument("--samples", type=int, default=96)
        ap.add_argument("--no-render", action="store_true")
        ap.add_argument("--export-kit", action="store_true")
        ap.add_argument(
            "--split-parts",
            action="store_true",
            default=False,
            help="Opt-in Track A1 split export: emit 6 capital landing gear pads + 6 bow/stern/broadside hangar blast gates under parts/.",
        )
        return ap.parse_args(argv)

    def main() -> int:
        t0 = time.time()
        args = _parse_args()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        _objs, report = build_bastion_v7_scene(
            scene,
            export_glb=True,
            export_kit=args.export_kit,
            out_dir=args.out_dir,
            split_parts=args.split_parts,
        )
        if not args.no_render:
            render_bastion_v7_inspection_studio(scene, report, out_dir=args.out_dir, samples=args.samples)
        print(f"[build_bastion_v7] COMPLETE in {time.time() - t0:.1f}s!", flush=True)
        return 0


if __name__ == "__main__":
    if not _HAS_BLENDER:
        print("Run build_bastion_v7.py inside AWS Blender 5.2 via Tools/cloud_gpu.py!", file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main())
