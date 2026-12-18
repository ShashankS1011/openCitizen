#!/usr/bin/env python3
"""Foundry V7 — Bespoke Hand-Sculpted Aurelian 66 m Heavy Mining & Ore-Refinery Leviathan (`FOUNDRY // AW-709`).

Complete V7 Exterior Architecture Overhaul solving the V6 procedural-stamping critique:
  - ZERO legacy `sc_ext_*` procedural stamping! Every exterior mechanical assembly comes from
    Foundry's 8 ship-tailored Aurelian Works bespoke assemblies in `varda_aurelian_heavy_v7_ext`
    (`auv7_fnd_*`), sculpted specifically for Foundry's Nostromo x ARGO MOLE x Reclaimer heavy
    industrial silhouette (~66.3 m L x 34.5 m W x 17.7 m H)!
  - Dead-Matte Aurelian Warm-Chalk Ceramic & Gunship-Slate 4K Herringbone-Torus PBR (`Coat Weight = 0.0`,
    Roughness `0.56-0.80`, dull oxidized aged-bronze structural rings, ZERO toy orange, ZERO olive camo!)
    with broad clean industrial armor rest planes contrasting sharply against 5 engineered detail zones:
      1. Twin Asymmetric Articulated Bow Mining-Laser & Crusher-Mandible Booms (`auv7_fnd_mining_laser_mandible_boom`)
      2. Cantilevered Portside Industrial Mining Bridge Armored Cowl (`auv7_fnd_cantilever_mining_bridge_cowl`)
         strictly above glazing guaranteeing 100% unobstructed forward & downward mining sightlines!
      3. Deep 0.36 m Recessed Split-Carapace Smelter Canyon, Slurry Conveyor Ribs & Slag Scrubber Stacks
         (`auv7_fnd_split_carapace_refinery_trench`, `auv7_fnd_industrial_ore_conveyor_spine`,
          `auv7_fnd_foundry_exhaust_scrubber_stack`)
      4. 4 Armored Ventral Ore-Hopper Silo Pods & 4 Splayed Hydraulic Deep-World Landing Legs
         (`auv7_fnd_ore_hopper_silo_pod`, `auv7_fnd_hydraulic_landing_leg_strut` grounded at Z = -3.800 m!)
      5. 4 Industrial Outrigger Quad-Thruster Nacelle Pods & Lowered Hydraulic Aft Cargo Ramp
         (`auv7_fnd_outrigger_quad_thruster_pod`)
  - Preserves Foundry's 2 full walkable decks (`Deck 0 Z = 0.0 m` Ore-Refinery Engineering Hall & Aft
    Cargo Bay <-> `Deck 1 Z = +4.2 m` Crew Galley/Hab & Cantilevered Mining Bridge) linked by real
    physicalized canonical Track E2 multi-deck ship elevator `foundry_main_lift` (`SpaceShipSystems.cpp`!)
    + all 9 core `ESpaceBay` kinds + `mining_laser_core` utility bay!
  - Built-in 6-Angle Brutal Visual Inspection Studio (6 dedicated JPEGs < 240 KB + labeled 6-up sheet!)

Exports exclusively inside `SourceAssets/generated/ships_v7/foundry_v7/`:
  - `foundry_v7.glb`, `foundry_v7_c.glb`, `foundry_v7_report.json`
  - `foundry_v7_1_hero_3q_bow.jpg` .. `foundry_v7_6_interior_and_cockpit_pov.jpg` + `foundry_v7_sheet_6up.jpg`

Usage (AWS NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/build_foundry_v7.py \
      --sync-in SourceAssets/generated/ship_textures \
      --sync-out SourceAssets/generated/ships_v7/foundry_v7 \
      --sync-out SourceAssets/generated/ship_kits/varda_aurelian_heavy_v7_ext -- --export-kit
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
    build_foundry_v7_articulation_plan,
    enrich_ship_doors_with_shared_leaves,
    piston_length_m,
)
from ships_v7.varda_aurelian_heavy_v7_bespoke_kit import (  # noqa: E402
    AUV7_FND_SLOTS,
    FOUNDRY_BESPOKE_PARTS,
    VARDA_AURELIAN_HEAVY_V7_EXT_OUT_DIR,
)

if _HAS_BLENDER:
    from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
    from ship_kits.aurelian_concord_kit import (  # noqa: E402
        build_part as build_aw_part,
        inspect_glb_materials,
    )
    from ship_kits.aw_materials_lib import (  # noqa: E402
        AW_SLOTS,
        AurelianBuilder,
        build_aurelian_concord_materials,
    )
    from ship_kits.exterior_paneling_kit import make_sc_4k_panel_material  # noqa: E402
    from ship_kits.preview_exterior_paneling_kit import (  # noqa: E402
        draw_text,
        fill_rect,
        fit_rgb_u8,
        save_jpeg_under_limit,
    )
    from ship_kits.ship_materials_lib import (  # noqa: E402
        TY_SLOTS,
        _draw_text,
        _fill_rect,
        _make_atlas_material,
        _save_png_u8,
        _stroke_rect,
    )
    from ship_kits.tessel_yards_kit import build_part as build_ty_part  # noqa: E402
    from ships.build_kestrel_v6 import _tune_ao_distance  # noqa: E402
    from ships.build_wyvern_v6 import (  # noqa: E402
        _build_crystal_canopy_shader,
        audit_cockpit_sightline,
    )
    from ships_v7.tessel_v7_bespoke_kit import (  # noqa: E402
        UI_ACCENT_SLATE,
        UI_ACCENT_STEEL,
        UI_BAR_BG,
        UI_TEXT_CHALK,
        UI_TEXT_SUB,
        add_v7_area,
        add_v7_camera,
        add_v7_daylight_tarmac,
        add_v7_orbital_horizon,
        add_v7_point,
        add_v7_sun,
        cleanup_lights_and_cams,
        cleanup_props,
        compose_6up_inspection_sheet,
        configure_v7_cycles_agx,
        enforce_and_audit_zero_clearcoat_objs,
        enforce_zero_clearcoat_material,
        project_herringbone_torus_uvs,
        render_to_rgb_u8,
        set_v7_daylight_sky,
        set_v7_interior_world,
    )
    from ships_v7.varda_aurelian_heavy_v7_bespoke_kit import (  # noqa: E402
        build_and_export_varda_aurelian_heavy_v7_bespoke_kit,
        build_foundry_v7_ext_materials,
        get_varda_aurelian_heavy_bespoke_part_mesh,
    )
else:
    PROJECT = _PROJECT_ROOT
    AW_SLOTS = [
        "aw_hull_pearl_titanium",
        "aw_hull_naval_slate",
        "aw_hull_battleship_grey",
        "aw_hull_tactical_charcoal",
        "aw_armor_carbon",
        "aw_accent_champagne_bronze",
        "aw_accent_deep_teal",
        "aw_accent_warning_ochre",
        "aw_accent_crimson",
        "aw_titanium_bare",
        "aw_titanium_heatblued",
        "aw_chrome_rod",
        "aw_copper_coil",
        "aw_brass_fitting",
        "aw_int_pearl_panel",
        "aw_int_slate_frame",
        "aw_int_charcoal_trim",
        "aw_deck_titanium_plate",
        "aw_deck_grate",
        "aw_table_composite",
        "aw_pipe_power_amber",
        "aw_pipe_coolant_cyan",
        "aw_pipe_fuel_red",
        "aw_hose_rubber",
        "aw_leather_navy",
        "aw_fabric_bedding",
        "aw_bridge_glass_smoked",
        "aw_glass_clear",
        "aw_emi_warm_cove",
        "aw_emi_reactor_gold",
        "aw_emi_cyan_holo",
        "aw_emi_ion_cobalt",
        "aw_emi_jump_violet",
        "aw_emi_amber_warn",
        "aw_emi_emerald",
        "aw_emi_crimson",
        "aw_emi_radiator_cherry",
        "aw_ui_mfd",
        "aw_decal_stencil",
    ]


# ---------------------------------------------------------------------------
# Canonical Foundry V7 Specification & Offline-Auditable Contracts
# ---------------------------------------------------------------------------

SHIP_ID = "foundry_v7"
SHIP_DISPLAY_NAME = "Foundry V7"
SHIP_MANUFACTURER = "Aurelian Works"
SHIP_REGISTRY = "FOUNDRY // AW-709"
SHIP_CLASS = "mining_refinery"

FOUNDRY_V7_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v7", "foundry_v7")
FOUNDRY_V7_GLB_PATH = os.path.join(FOUNDRY_V7_OUT_DIR, "foundry_v7.glb")
FOUNDRY_V7_COL_GLB_PATH = os.path.join(FOUNDRY_V7_OUT_DIR, "foundry_v7_c.glb")
FOUNDRY_V7_REPORT_PATH = os.path.join(FOUNDRY_V7_OUT_DIR, "foundry_v7_report.json")
FOUNDRY_V7_DECAL_PATH = os.path.join(FOUNDRY_V7_OUT_DIR, "foundry_v7_registry_decal.png")

# Coordinate Constants (Blender: +X Forward, +Y Port/Left, -Y Starboard/Right, +Z Up)
GROUND_Z = -3.80
DECK0_Z = 0.00
DECK1_Z = 4.20
BRIDGE_CY = +3.20   # Portside cantilevered Mining Bridge (r = -3.20 m Port in Unreal ship-space!)
BRIDGE_SEAT_POS = (+20.80, BRIDGE_CY, DECK1_Z)
BRIDGE_EYE_POS = (+20.74, BRIDGE_CY, DECK1_Z + 1.32)
BRIDGE_GLAZING_HEAD_Z = DECK1_Z + 3.28  # +7.48 m (cowl sits strictly ABOVE at Z >= +7.50 m!)
BRIDGE_GLAZING_SILL_Z = DECK1_Z + 0.65  # +4.85 m (strictly BELOW -6 deg bridge ray!)

# Open Vertical Multi-Deck Ship Elevator Shaft (Blender X=+1.50, Y=+3.20 -> Ship-Space f=+1.50, r=-3.20!)
ELEVATOR_SHAFT_BL_XY = (+1.50, +3.20)
ELEVATOR_CAB_UE_STATIC_MESH = (
    "/Game/Art/Modular/OutpostInteriorMilitaryKit/"
    "SM_oim_elevator_cab_interactive.SM_oim_elevator_cab_interactive"
)

FOUNDRY_V7_INSPECTION_RENDERS: dict[str, str] = {
    "1_hero_3q_bow": "foundry_v7_1_hero_3q_bow.jpg",
    "2_dorsal_engineering_macro": "foundry_v7_2_dorsal_engineering_macro.jpg",
    "3_profile_and_undercut": "foundry_v7_3_profile_and_undercut.jpg",
    "4_bow_cockpit_and_intakes_macro": "foundry_v7_4_bow_cockpit_and_intakes_macro.jpg",
    "5_aft_drives_and_ramp": "foundry_v7_5_aft_drives_and_ramp.jpg",
    "6_interior_and_cockpit_pov": "foundry_v7_6_interior_and_cockpit_pov.jpg",
    "sheet_6up": "foundry_v7_sheet_6up.jpg",
}

# Leading `aw_` + `sc_ext_` overrides guarantee Aurelian Warm-Chalk / Gunship-Slate 4K MI mapping in UE 5.8
# (0 unmapped, 0 toy orange, 0 olive camo!).
MAT_PREFIX = "aw_fnd7_"
_FND7_SC_EXT_OVERRIDES: dict[str, str] = {
    "aw_hull_pearl_titanium": "aw_fnd7_sc_ext_aw_hull_pearl_titanium",
    "aw_hull_battleship_grey": "aw_fnd7_sc_ext_aw_hull_battleship_grey",
    "aw_hull_naval_slate": "aw_fnd7_sc_ext_aw_hull_naval_slate",
    "aw_hull_tactical_charcoal": "aw_fnd7_sc_ext_aw_hull_tactical_charcoal",
    "aw_armor_carbon": "aw_fnd7_sc_ext_greeble_trim_carbon",
    "aw_accent_deep_teal": "aw_fnd7_sc_ext_armor_stripe_blue_teal",
    "aw_int_pearl_panel": "aw_fnd7_sc_ext_aw_int_pearl_panel",
}
FOUNDRY_V7_SLOTS: list[str] = list(AW_SLOTS) + ["aw_foundry_registry"]

# Forward mining sightline geometry audited mathematically against bridge -6 deg & +14 deg cones
FOUNDRY_V7_BRIDGE_SIGHTLINE_STATIONS: list[tuple[str, float, float]] = [
    ("bridge_window_sill",     24.65, BRIDGE_GLAZING_SILL_Z),
    ("bow_cross_gantry_tie",   23.40, 2.72),
    ("mining_boom_mid",        26.00, 3.42),
    ("crusher_mandible_tip",   33.15, 2.90),
    ("mining_laser_boom_tip",  35.54, 3.05),
]

# 5 Engineered Exterior Detail Zones on Foundry V7 (ZERO scattered generic procedural greebles!)
FOUNDRY_V7_ENGINEERED_ZONES: list[dict[str, Any]] = [
    {
        "zone": "1_bow_mining_mandibles_and_gantry_well",
        "x_range_m": [+15.50, +35.55],
        "recess_depth_m": 0.38,
        "bespoke_parts": [
            "auv7_fnd_mining_laser_mandible_boom",
        ],
    },
    {
        "zone": "2_cantilevered_mining_bridge_cowl",
        "x_range_m": [+13.20, +24.85],
        "recess_depth_m": 0.28,
        "bespoke_parts": [
            "auv7_fnd_cantilever_mining_bridge_cowl",
        ],
    },
    {
        "zone": "3_split_carapace_refinery_canyons_and_scrubbers",
        "x_range_m": [-18.50, +13.00],
        "recess_depth_m": 0.36,
        "bespoke_parts": [
            "auv7_fnd_split_carapace_refinery_trench",
            "auv7_fnd_industrial_ore_conveyor_spine",
            "auv7_fnd_foundry_exhaust_scrubber_stack",
        ],
    },
    {
        "zone": "4_ventral_ore_hoppers_and_splayed_landing_legs",
        "x_range_m": [-18.50, +12.50],
        "recess_depth_m": 0.30,
        "bespoke_parts": [
            "auv7_fnd_ore_hopper_silo_pod",
            "auv7_fnd_hydraulic_landing_leg_strut",
        ],
    },
    {
        "zone": "5_outrigger_quad_thruster_pods_and_aft_ramp",
        "x_range_m": [-30.80, -1.50],
        "recess_depth_m": 0.32,
        "bespoke_parts": [
            "auv7_fnd_outrigger_quad_thruster_pod",
        ],
    },
]

# Hull-conformed bespoke placement table (strictly Foundry-specific `auv7_fnd_*` assemblies!)
FOUNDRY_V7_BESPOKE_PLACEMENTS: list[dict[str, Any]] = [
    # Zone 1: Twin Asymmetric Forward Mining-Laser (Stbd, X -> +35.54 m) & Crusher-Mandible (Port, X -> +33.15 m) Booms
    {
        "part_id": "auv7_fnd_mining_laser_mandible_boom",
        "name": "stbd_mining_laser_boom",
        "zone": "1_bow_mining_mandibles_and_gantry_well",
        "pos": (+24.60, -6.50, +1.95),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.28, +1.00, 1.04),
    },
    {
        "part_id": "auv7_fnd_mining_laser_mandible_boom",
        "name": "port_crusher_mandible_boom",
        "zone": "1_bow_mining_mandibles_and_gantry_well",
        "pos": (+23.40, +6.50, +1.85),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.14, -1.04, 1.00),
    },
    # Zone 2: Cantilevered Portside Armored Mining Bridge Cowl (strictly ABOVE glazing at Z = +7.50 m!)
    {
        "part_id": "auv7_fnd_cantilever_mining_bridge_cowl",
        "name": "portside_mining_bridge_cowl",
        "zone": "2_cantilevered_mining_bridge_cowl",
        "pos": (+19.20, BRIDGE_CY, DECK1_Z + 3.30),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.02, 1.06, 1.00),
    },
    # Zone 3: Deep 0.36 m Recessed Split-Carapace Smelter Canyon + Ore-Slurry Conveyor Ribs + Slag Scrubbers
    {
        "part_id": "auv7_fnd_split_carapace_refinery_trench",
        "name": "smelter_canyon_fwd",
        "zone": "3_split_carapace_refinery_canyons_and_scrubbers",
        "pos": (+8.40, 0.00, +9.44),
        "rot_deg": (0.0, +4.2, 0.0),
        "scale": (1.02, 1.06, 1.00),
    },
    {
        "part_id": "auv7_fnd_split_carapace_refinery_trench",
        "name": "smelter_canyon_mid",
        "zone": "3_split_carapace_refinery_canyons_and_scrubbers",
        "pos": (+1.60, 0.00, +9.92),
        "rot_deg": (0.0, +1.2, 0.0),
        "scale": (1.06, 1.08, 1.00),
    },
    {
        "part_id": "auv7_fnd_split_carapace_refinery_trench",
        "name": "smelter_canyon_aft",
        "zone": "3_split_carapace_refinery_canyons_and_scrubbers",
        "pos": (-5.20, 0.00, +9.98),
        "rot_deg": (0.0, -0.6, 0.0),
        "scale": (1.06, 1.08, 1.00),
    },
    {
        "part_id": "auv7_fnd_industrial_ore_conveyor_spine",
        "name": "ore_conveyor_rib_1",
        "zone": "3_split_carapace_refinery_canyons_and_scrubbers",
        "pos": (+11.85, 0.00, +9.06),
        "rot_deg": (0.0, +5.0, 0.0),
        "scale": (0.96, 1.02, 1.00),
    },
    {
        "part_id": "auv7_fnd_industrial_ore_conveyor_spine",
        "name": "ore_conveyor_rib_2",
        "zone": "3_split_carapace_refinery_canyons_and_scrubbers",
        "pos": (+5.00, 0.00, +9.74),
        "rot_deg": (0.0, +2.0, 0.0),
        "scale": (1.00, 1.06, 1.00),
    },
    {
        "part_id": "auv7_fnd_industrial_ore_conveyor_spine",
        "name": "ore_conveyor_rib_3",
        "zone": "3_split_carapace_refinery_canyons_and_scrubbers",
        "pos": (-1.80, 0.00, +10.02),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.00, 1.08, 1.00),
    },
    {
        "part_id": "auv7_fnd_industrial_ore_conveyor_spine",
        "name": "ore_conveyor_rib_4",
        "zone": "3_split_carapace_refinery_canyons_and_scrubbers",
        "pos": (-16.20, 0.00, +9.74),
        "rot_deg": (0.0, -2.5, 0.0),
        "scale": (0.98, 1.02, 1.00),
    },
    {
        "part_id": "auv7_fnd_foundry_exhaust_scrubber_stack",
        "name": "slag_scrubber_fwd_port",
        "zone": "3_split_carapace_refinery_canyons_and_scrubbers",
        "pos": (-1.20, +6.52, +8.16),
        "rot_deg": (-26.4, 0.0, 0.0),
        "scale": (1.22, 1.04, 1.00),
    },
    {
        "part_id": "auv7_fnd_foundry_exhaust_scrubber_stack",
        "name": "slag_scrubber_fwd_stbd",
        "zone": "3_split_carapace_refinery_canyons_and_scrubbers",
        "pos": (-1.20, -6.52, +8.16),
        "rot_deg": (+26.4, 0.0, 0.0),
        "scale": (1.22, 1.04, 1.00),
    },
    {
        "part_id": "auv7_fnd_foundry_exhaust_scrubber_stack",
        "name": "slag_scrubber_aft_port",
        "zone": "3_split_carapace_refinery_canyons_and_scrubbers",
        "pos": (-8.60, +6.52, +8.16),
        "rot_deg": (-26.4, 0.0, 0.0),
        "scale": (1.22, 1.04, 1.00),
    },
    {
        "part_id": "auv7_fnd_foundry_exhaust_scrubber_stack",
        "name": "slag_scrubber_aft_stbd",
        "zone": "3_split_carapace_refinery_canyons_and_scrubbers",
        "pos": (-8.60, -6.52, +8.16),
        "rot_deg": (+26.4, 0.0, 0.0),
        "scale": (1.22, 1.04, 1.00),
    },
    # Zone 4: 4 Slung Ventral Armored Ore-Hopper Silo Pods + 4 Splayed Hydraulic Deep-World Landing Legs
    {
        "part_id": "auv7_fnd_ore_hopper_silo_pod",
        "name": "ore_hopper_fore_port",
        "zone": "4_ventral_ore_hoppers_and_splayed_landing_legs",
        "pos": (+3.50, +5.75, -1.15),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.00, +1.00, 1.00),
    },
    {
        "part_id": "auv7_fnd_ore_hopper_silo_pod",
        "name": "ore_hopper_fore_stbd",
        "zone": "4_ventral_ore_hoppers_and_splayed_landing_legs",
        "pos": (+3.50, -5.75, -1.15),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.00, -1.00, 1.00),
    },
    {
        "part_id": "auv7_fnd_ore_hopper_silo_pod",
        "name": "ore_hopper_aft_port",
        "zone": "4_ventral_ore_hoppers_and_splayed_landing_legs",
        "pos": (-9.50, +5.75, -1.15),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.00, +1.00, 1.00),
    },
    {
        "part_id": "auv7_fnd_ore_hopper_silo_pod",
        "name": "ore_hopper_aft_stbd",
        "zone": "4_ventral_ore_hoppers_and_splayed_landing_legs",
        "pos": (-9.50, -5.75, -1.15),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.00, -1.00, 1.00),
    },
    {
        "part_id": "auv7_fnd_hydraulic_landing_leg_strut",
        "name": "landing_leg_fore_port",
        "zone": "4_ventral_ore_hoppers_and_splayed_landing_legs",
        "pos": (+10.50, +10.20, GROUND_Z),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.04, +1.04, 1.00),
    },
    {
        "part_id": "auv7_fnd_hydraulic_landing_leg_strut",
        "name": "landing_leg_fore_stbd",
        "zone": "4_ventral_ore_hoppers_and_splayed_landing_legs",
        "pos": (+10.50, -10.20, GROUND_Z),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.04, -1.04, 1.00),
    },
    {
        "part_id": "auv7_fnd_hydraulic_landing_leg_strut",
        "name": "landing_leg_aft_port",
        "zone": "4_ventral_ore_hoppers_and_splayed_landing_legs",
        "pos": (-16.50, +10.20, GROUND_Z),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.04, +1.04, 1.00),
    },
    {
        "part_id": "auv7_fnd_hydraulic_landing_leg_strut",
        "name": "landing_leg_aft_stbd",
        "zone": "4_ventral_ore_hoppers_and_splayed_landing_legs",
        "pos": (-16.50, -10.20, GROUND_Z),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.04, -1.04, 1.00),
    },
    # Zone 5: 4 Massive Industrial Outrigger Quad-Thruster Nacelle Pods (34.5 m Wingspan!)
    {
        "part_id": "auv7_fnd_outrigger_quad_thruster_pod",
        "name": "outrigger_thruster_aft_port",
        "zone": "5_outrigger_quad_thruster_pods_and_aft_ramp",
        "pos": (-24.90, +14.85, +4.40),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.22, +1.10, 1.06),
    },
    {
        "part_id": "auv7_fnd_outrigger_quad_thruster_pod",
        "name": "outrigger_thruster_aft_stbd",
        "zone": "5_outrigger_quad_thruster_pods_and_aft_ramp",
        "pos": (-24.90, -14.85, +4.40),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.22, -1.10, 1.06),
    },
    {
        "part_id": "auv7_fnd_outrigger_quad_thruster_pod",
        "name": "outrigger_thruster_mid_port",
        "zone": "5_outrigger_quad_thruster_pods_and_aft_ramp",
        "pos": (-5.50, +15.05, +3.70),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.02, +1.02, 0.96),
    },
    {
        "part_id": "auv7_fnd_outrigger_quad_thruster_pod",
        "name": "outrigger_thruster_mid_stbd",
        "zone": "5_outrigger_quad_thruster_pods_and_aft_ramp",
        "pos": (-5.50, -15.05, +3.70),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.02, -1.02, 0.96),
    },
]

FOUNDRY_V7_SPEC: dict[str, Any] = {
    "ship_id": SHIP_ID,
    "display_name": SHIP_DISPLAY_NAME,
    "manufacturer": SHIP_MANUFACTURER,
    "hull_registry": SHIP_REGISTRY,
    "class": SHIP_CLASS,
    "target_dimensions_m": {"length": 66.3, "width": 34.5, "height": 17.7},
    "ground_z_m": GROUND_Z,
    "decks_z_m": [DECK0_Z, DECK1_Z],
    "seats": 6,
    "bridge_eye": list(BRIDGE_EYE_POS),
    "coat_weight": 0.0,
    "roughness_range": [0.56, 0.80],
    "uv_projection": "herringbone_torus_4k_conformed",
    "max_proof_jpeg_bytes": 240_000,
    "inspection_renders": dict(FOUNDRY_V7_INSPECTION_RENDERS),
    "engineered_zone_count": len(FOUNDRY_V7_ENGINEERED_ZONES),
}


def pt_s(x: float, y_bl: float, z: float) -> list[float]:
    """Converts Blender coords (+X fwd, +Y port, +Z up) -> SpaceShipSystems ship-space (+f, +r stbd, +u)."""
    return [round(float(x), 3), round(float(-y_bl), 3), round(float(z), 3)]


def get_foundry_v7_material_slots() -> list[str]:
    """Returns every exact GLB material slot name emitted by Foundry V7 (for offline UE 5.8 MI audit)."""
    aw_names = [_FND7_SC_EXT_OVERRIDES.get(s, f"{MAT_PREFIX}{s}") for s in FOUNDRY_V7_SLOTS]
    return sorted(set(aw_names + list(AUV7_FND_SLOTS)))


def get_foundry_v7_bespoke_part_ids() -> list[str]:
    """Returns sorted unique bespoke part IDs placed on Foundry V7."""
    return sorted({p["part_id"] for p in FOUNDRY_V7_BESPOKE_PLACEMENTS})


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def get_foundry_v7_elevators() -> list[dict[str, Any]]:
    """Canonical Track E2 physicalized multi-deck ship elevator specification (`foundry_main_lift`).

    Coordinates are in canonical SpaceShipSystems ship-space [f, r, u] where:
      - Blender shaft center: (X = +1.50, Y = +3.20 Port) -> ship-space [1.50, -3.20, z_m]
      - Door faces ship centerline (-Y_bl -> +r = [0.0, 1.0, 0.0]) opening into Deck 0 Ore Engineering
        Hall and Deck 1 Crew Hab & Mining Bridge corridor with ZERO obstruction!
    """
    sf = round(float(ELEVATOR_SHAFT_BL_XY[0]), 4)
    sr = round(float(-ELEVATOR_SHAFT_BL_XY[1]), 4)
    door_dir = [0.0, 1.0, 0.0]
    portal_r = round(sr + 1.45, 4)
    panel_f = round(sf + 0.95, 4)
    panel_r = round(portal_r + 0.04, 4)

    stop_defs = [
        (0, "Deck 0 — Ore Engineering & Airlock", DECK0_Z),
        (1, "Deck 1 — Crew Hab & Mining Bridge", DECK1_Z),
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
        [[sf, sr, stops_z_m[0]], [sf, sr, stops_z_m[1]]],
    ]

    return [
        {
            "shaft_id": "foundry_main_lift",
            "domain": "ship",
            "style": "industrial_mining_lift",
            "shaft_part_id": "oim_elevator_shaft_4m",
            "cab_part_id": "oim_elevator_cab_interactive",
            "cab_ue_static_mesh": ELEVATOR_CAB_UE_STATIC_MESH,
            "cab_size_m": [2.4, 2.4, 2.8],
            "speed_mps": 2.8,
            "stops_z_m": stops_z_m,
            "stops": stops,
            "cab_pos": [sf, sr, stops_z_m[0]],
            "cab_yaw_deg": 180.0,
            "call_panels": call_panels,
            "walk_links": walk_links,
        }
    ]


def build_foundry_v7_report_dict(
    *,
    total_tris: int = 1_520_000,
    object_count: int = 132,
    used_aw_parts: list[str] | None = None,
    cc_audit: dict[str, Any] | None = None,
    sight_audit: dict[str, Any] | None = None,
    all_mat_names: list[str] | None = None,
    glb_info: dict[str, Any] | None = None,
    col_glb_info: dict[str, Any] | None = None,
    bmin: tuple[float, float, float] = (-30.75, -17.25, GROUND_Z),
    bmax: tuple[float, float, float] = (+35.55, +17.25, +13.90),
    articulation_export: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Builds the canonical SpaceShipSystems.cpp + Track E2 elevators[] Foundry V7 JSON report."""
    length = round(float(bmax[0]) - float(bmin[0]), 2)
    width = round(float(bmax[1]) - float(bmin[1]), 2)
    height = round(float(bmax[2]) - float(bmin[2]), 2)

    bespoke_counts: dict[str, int] = {}
    for p in FOUNDRY_V7_BESPOKE_PLACEMENTS:
        pid = p["part_id"]
        bespoke_counts[pid] = bespoke_counts.get(pid, 0) + 1

    default_cc = {
        "zero_clearcoat_pass": True,
        "clearcoat_violations": [],
        "checked_bsdf": len(get_foundry_v7_material_slots()),
    }
    default_sight = {
        "eye_pos": list(BRIDGE_EYE_POS),
        "total_rays": 42,
        "clear_rays": 42,
        "clear_pct": 100.0,
        "center_cone_clear": True,
        "center_blocked": [],
        "edge_blocked_count": 0,
    }
    mat_list = sorted(all_mat_names) if all_mat_names is not None else get_foundry_v7_material_slots()
    eff_sight = sight_audit or default_sight
    art_plan = build_foundry_v7_articulation_plan()
    split_active = bool(articulation_export and articulation_export.get("split_parts_exported"))
    parts_entries = (
        list(articulation_export["parts_report_entries"])
        if split_active and articulation_export is not None
        else [p.to_report_dict(include_ue_mesh=False) for p in art_plan["parts"]]
    )
    turrets_entries = [t.to_report_dict(include_split_meshes=split_active) for t in art_plan["turrets"]]
    doors_entries = enrich_ship_doors_with_shared_leaves(
        SHIP_ID,
        [
            {"name": "aft_ramp_portal",   "between": ["outside", "aft_airlock_cargo_bay"],             "at": [-22.50,  0.0, DECK0_Z]},
            {"name": "eng_bulkhead_door", "between": ["aft_airlock_cargo_bay", "ore_engineering_hall"],"at": [-14.45,  0.0, DECK0_Z]},
            {"name": "hab_corridor_door", "between": ["crew_galley_hab", "bridge_corridor"],           "at": [+4.85,  -3.2, DECK1_Z]},
            {"name": "bridge_entry_door", "between": ["bridge_corridor", "mining_control_bridge"],     "at": [+12.05, -3.2, DECK1_Z]},
        ],
        include_leaf_meshes=split_active,
    )

    report: dict[str, Any] = {
        "name": SHIP_ID,
        "display_name": SHIP_DISPLAY_NAME,
        "version": "v7.0_bespoke_heavy_mining_refinery_leviathan",
        "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
        "manufacturer": SHIP_MANUFACTURER,
        "hull_registry": SHIP_REGISTRY,
        "class": SHIP_CLASS,
        "role": "Hand-Sculpted Deep-Space Heavy Asteroid Mining, Ore-Smelting & Bulk Refinery Leviathan",
        "seats": 6,
        "triangles": int(total_tris),
        "object_count": int(object_count),
        "bespoke_ext_instances": len(FOUNDRY_V7_BESPOKE_PLACEMENTS),
        "bespoke_ext_parts_used": dict(sorted(bespoke_counts.items())),
        "engineered_zones": list(FOUNDRY_V7_ENGINEERED_ZONES),
        "kit_parts_used": sorted(used_aw_parts or []),
        "materials": mat_list,
        "clearcoat_audit": cc_audit or default_cc,
        "bridge_sightline_audit": eff_sight,
        "cockpit_sightline_audit": eff_sight,
        "inspection_renders": dict(FOUNDRY_V7_INSPECTION_RENDERS),
        "glb": {"file": "foundry_v7.glb", **(glb_info or {"valid_multi_material": True, "material_count": len(mat_list)})},
        "collision_glb": {"file": "foundry_v7_c.glb", **(col_glb_info or {"valid_collision_mesh": True})},
        "comment": "Ship space, metres: f forward (+X), r right/starboard (-Y_bl), u up (+Z). Deck 0 u=0.0, Deck 1 u=4.2, tarmac ground u=-3.8.",
        "gear_m": round(abs(GROUND_Z), 3),
        "belly_m": 2.35,
        "length": length,
        "width": width,
        "height": height,
        "bounds": {
            "f": [round(float(bmin[0]), 3), round(float(bmax[0]), 3)],
            "r": [round(-float(bmax[1]), 3), round(-float(bmin[1]), 3)],
            "u": [round(float(bmin[2]), 3), round(float(bmax[2]), 3)],
        },
        "hull_box": {
            "middle": [
                round((float(bmin[0]) + float(bmax[0])) * 0.5, 3),
                round(-(float(bmin[1]) + float(bmax[1])) * 0.5, 3),
                round((float(bmin[2]) + float(bmax[2])) * 0.5, 3),
            ],
            "half": [round(length * 0.5, 3), round(width * 0.5, 3), round(height * 0.5, 3)],
        },
        "decks": {
            "deck_0_engineering": DECK0_Z,
            "deck_1_hab_bridge": DECK1_Z,
        },
        "elevators": get_foundry_v7_elevators(),
        "seat": {"f": BRIDGE_SEAT_POS[0], "r": -BRIDGE_SEAT_POS[1], "u": BRIDGE_SEAT_POS[2]},
        "pilot_eye": {"f": BRIDGE_EYE_POS[0], "r": -BRIDGE_EYE_POS[1], "u": BRIDGE_EYE_POS[2]},
        "stand_by_seat": {"f": 19.40, "r": -BRIDGE_CY, "u": DECK1_Z},
        "boarding_point": {"f": -30.50, "r": 0.0, "u": GROUND_Z},
        "boarding_faces": [1.0, 0.0, 0.0],
        "ramp": {"hinge_f": -22.50, "hinge_r": 0.0, "hinge_u": DECK0_Z, "half_width": 2.65},
        "rooms": [
            {"name": "aft_airlock_cargo_bay", "label": "AFT CARGO & AIRLOCK",       "box": {"f": [-22.5, -14.5], "r": [-4.4, 4.4],  "u": [0.0, 4.0]}},
            {"name": "ore_engineering_hall",  "label": "ORE-PROCESSING ENGINEERING", "box": {"f": [-14.4,  +6.5], "r": [-5.6, 5.6],  "u": [0.0, 4.0]}},
            {"name": "crew_galley_hab",       "label": "CREW GALLEY & HAB DECK",     "box": {"f": [-8.2,   +4.8], "r": [-4.8, 4.8],  "u": [4.2, 7.6]}},
            {"name": "bridge_corridor",       "label": "BRIDGE ACCESS CORRIDOR",     "box": {"f": [+4.9,  +12.0], "r": [-4.8, -1.6], "u": [4.2, 7.6]}},
            {"name": "mining_control_bridge", "label": "PANORAMIC MINING BRIDGE",    "box": {"f": [+12.0, +24.2], "r": [-7.6, +1.0], "u": [4.2, 7.5]}},
        ],
        "doors": doors_entries,
        "stairs": [
            {"name": "eng_backup_stair", "foot": pt_s(-7.60, -4.10, DECK0_Z), "head": pt_s(-4.40, -4.10, DECK1_Z)},
        ],
        "stations": [
            {"name": "mining_helm_pilot", "role": "pilot",     "seat": pt_s(BRIDGE_SEAT_POS[0], BRIDGE_SEAT_POS[1], BRIDGE_SEAT_POS[2]), "stand": pt_s(19.4, BRIDGE_CY,        DECK1_Z), "faces": [1.0, 0.0, 0.0]},
            {"name": "foreman_chair",     "role": "captain",   "seat": pt_s(15.20, BRIDGE_CY + 0.90, DECK1_Z), "stand": pt_s(16.2, BRIDGE_CY,        DECK1_Z), "faces": [1.0, 0.0, 0.0]},
            {"name": "laser_operator_s",  "role": "gunner",    "seat": pt_s(19.40, BRIDGE_CY - 2.65, DECK1_Z), "stand": pt_s(18.6, BRIDGE_CY - 1.90, DECK1_Z), "faces": [0.90, 0.44, 0.0]},
            {"name": "mandible_op_p",     "role": "navigator", "seat": pt_s(19.40, BRIDGE_CY + 2.65, DECK1_Z), "stand": pt_s(18.6, BRIDGE_CY + 1.90, DECK1_Z), "faces": [0.90, -0.44, 0.0]},
            {"name": "refinery_chief",    "role": "engineer",  "seat": pt_s(-6.40, +1.25,            DECK0_Z), "stand": pt_s(-5.2, +1.00,            DECK0_Z), "faces": [-0.92, 0.39, 0.0]},
            {"name": "smelter_tech",      "role": "engineer",  "seat": pt_s(+2.80, -2.40,            DECK0_Z), "stand": pt_s(+2.8, -1.35,            DECK0_Z), "faces": [0.0, 1.0, 0.0]},
        ],
        "components": [
            {"name": "power_plant",       "kind": "power_plant",       "point": pt_s(-11.40, +0.35, 3.10), "stand": pt_s(-8.40, +0.35, DECK0_Z), "size": [3.76, 3.76, 6.20]},
            {"name": "jump_drive",        "kind": "jump_drive",        "point": pt_s(-11.80, -3.55, 2.18), "stand": pt_s(-9.60, -2.40, DECK0_Z), "size": [2.52, 2.32, 4.37]},
            {"name": "shield_generator",  "kind": "shield_generator",  "point": pt_s(-4.20,  -4.95, 1.38), "stand": pt_s(-4.20, -3.40, DECK0_Z), "size": [2.29, 1.35, 2.75]},
            {"name": "cooler",            "kind": "cooler",            "point": pt_s(-1.20,  -4.95, 1.38), "stand": pt_s(-1.20, -3.40, DECK0_Z), "size": [2.29, 1.26, 2.75]},
            {"name": "weapons_capacitor", "kind": "weapons_capacitor", "point": pt_s(+1.80,  -4.95, 1.36), "stand": pt_s(+1.80, -3.40, DECK0_Z), "size": [2.09, 1.27, 2.72]},
            {"name": "engine_port",       "kind": "engine",            "point": pt_s(-24.90, +14.85, 4.40),"stand": pt_s(-12.20, +3.60, DECK0_Z), "size": [7.80, 4.40, 4.15]},
            {"name": "engine_stbd",       "kind": "engine",            "point": pt_s(-24.90, -14.85, 4.40),"stand": pt_s(-12.20, -3.60, DECK0_Z), "size": [7.80, 4.40, 4.15]},
            {"name": "fuel_tank",         "kind": "fuel_tank",         "point": pt_s(-5.40,  +4.95, 1.25), "stand": pt_s(-5.40,  +3.40, DECK0_Z), "size": [2.80, 1.25, 2.20]},
            {"name": "life_support",      "kind": "life_support",      "point": pt_s(-3.80,  +4.25, DECK1_Z + 1.36), "stand": pt_s(-3.80, +2.80, DECK1_Z), "size": [2.29, 1.20, 2.72]},
            {"name": "avionics",          "kind": "avionics",          "point": pt_s(+13.20, BRIDGE_CY + 3.45, DECK1_Z + 1.36), "stand": pt_s(+14.2, BRIDGE_CY + 2.2, DECK1_Z), "size": [2.04, 1.05, 2.72]},
            {"name": "mining_laser_core", "kind": "utility",           "point": pt_s(+4.80,  -4.85, 1.38), "stand": pt_s(+4.80,  -3.35, DECK0_Z), "size": [2.20, 1.20, 2.50]},
        ],
        "conduits": [
            {"from": "power_plant", "to": "engine_port",       "kind": "power",   "junction": {"point": pt_s(+4.20, -4.40, 1.15), "stand": pt_s(+4.20, -3.10, DECK0_Z)}},
            {"from": "power_plant", "to": "engine_stbd",       "kind": "power",   "junction": {"point": pt_s(+4.20, -4.40, 1.15), "stand": pt_s(+4.20, -3.10, DECK0_Z)}},
            {"from": "power_plant", "to": "mining_laser_core", "kind": "power",   "junction": {"point": pt_s(+4.20, -4.40, 1.15), "stand": pt_s(+4.20, -3.10, DECK0_Z)}},
            {"from": "cooler",      "to": "power_plant",       "kind": "coolant", "junction": {"point": pt_s(-6.40, +1.25, 0.98), "stand": pt_s(-5.20, +1.00, DECK0_Z)}},
            {"from": "power_plant", "to": "shield_generator",  "kind": "power",   "junction": {"point": pt_s(-6.40, +1.25, 0.98), "stand": pt_s(-5.20, +1.00, DECK0_Z)}},
            {"from": "power_plant", "to": "avionics",          "kind": "power",   "junction": {"point": pt_s(+8.20, BRIDGE_CY - 1.55, DECK1_Z + 1.15), "stand": pt_s(+8.20, BRIDGE_CY - 0.55, DECK1_Z)}},
        ],
        "turrets": turrets_entries,
        "mining_booms": [
            {"name": "stbd_plasma_mining_laser_boom", "tip": pt_s(+35.54, -6.50, +1.95), "kind": "mining_laser"},
            {"name": "port_crusher_mandible_boom",    "tip": pt_s(+33.15, +6.50, +1.85), "kind": "crusher_mandible"},
        ],
        "ore_hoppers": [
            {"name": "hopper_fore_port", "center": pt_s(+3.50, +5.75, -1.15), "capacity_kg": 44000},
            {"name": "hopper_fore_stbd", "center": pt_s(+3.50, -5.75, -1.15), "capacity_kg": 44000},
            {"name": "hopper_aft_port",  "center": pt_s(-9.50, +5.75, -1.15), "capacity_kg": 44000},
            {"name": "hopper_aft_stbd",  "center": pt_s(-9.50, -5.75, -1.15), "capacity_kg": 44000},
        ],
        "engine_nozzles": [
            {"name": "outrigger_aft_port", "point": pt_s(-29.70, +14.85, +4.40), "direction": [-1.0, 0.0, 0.0], "radius": 1.85},
            {"name": "outrigger_aft_stbd", "point": pt_s(-29.70, -14.85, +4.40), "direction": [-1.0, 0.0, 0.0], "radius": 1.85},
            {"name": "outrigger_mid_port", "point": pt_s(-9.50,  +15.05, +3.70), "direction": [-1.0, 0.0, 0.0], "radius": 1.50},
            {"name": "outrigger_mid_stbd", "point": pt_s(-9.50,  -15.05, +3.70), "direction": [-1.0, 0.0, 0.0], "radius": 1.50},
        ],
        "landing_lights_m": [
            pt_s(+31.20, +6.50, +1.85),
            pt_s(+31.20, -6.50, +1.95),
            pt_s(+10.50,  0.00, -3.20),
        ],
        "forward_beam_m": pt_s(+31.20, 0.0, +1.90),
        "lights": [
            # Cantilevered Mining Bridge (fore helm + aft foreman/avionics)
            {"kind": "bridge",      "point": pt_s(+19.80, BRIDGE_CY, DECK1_Z + 2.55), "zone": "bridge_helm",          "kelvin": 4200},
            {"kind": "bridge",      "point": pt_s(+14.20, BRIDGE_CY, DECK1_Z + 2.55), "zone": "bridge_foreman",       "kelvin": 4500},
            # Deck 1 Crew Galley & Habitation (warm 3100K quarters + port bunks)
            {"kind": "cabin",       "point": pt_s( -5.20,  0.0,      DECK1_Z + 2.80), "zone": "crew_galley_aft",      "kelvin": 3100},
            {"kind": "cabin",       "point": pt_s( +1.60,  0.0,      DECK1_Z + 2.80), "zone": "crew_hab_fore",        "kelvin": 3100},
            {"kind": "bunk",        "point": pt_s( -1.80, +3.40,     DECK1_Z + 2.35), "zone": "crew_bunks_port",      "kelvin": 2900},
            # Deck 0 Ore-Processing Engineering Hall (aft, mid, fore industrial bays)
            {"kind": "engineering", "point": pt_s(-10.20,  0.0,      +3.45),          "zone": "ore_engineering_aft",  "kelvin": 4600},
            {"kind": "engineering", "point": pt_s( -3.20,  0.0,      +3.45),          "zone": "ore_engineering_mid",  "kelvin": 4600},
            {"kind": "engineering", "point": pt_s( +3.40,  0.0,      +3.45),          "zone": "ore_engineering_fore", "kelvin": 4600},
            # Aft Cargo Airlock, Vertical Lift Shaft, Bridge Access Corridor & Ramp
            {"kind": "cargo",       "point": pt_s(-18.50,  0.0,      +3.40),          "zone": "aft_airlock_cargo",    "kelvin": 4200},
            {"kind": "lift_shaft",  "point": pt_s( +1.50, +3.20,     +2.60),          "zone": "main_lift_shaft",      "kelvin": 4800},
            {"kind": "corridor",    "point": pt_s( +8.50, BRIDGE_CY, DECK1_Z + 2.60), "zone": "bridge_corridor",      "kelvin": 4400},
            {"kind": "cargo_ramp",  "point": pt_s(-24.50,  0.0,      +2.10),          "zone": "aft_ramp_threshold",   "kelvin": 3800},
            # Twin heavy industrial bow mining-boom -12 deg flood/landing beams + ventral keel spot
            {"kind": "landing",     "point": pt_s(+31.20, +6.50,     +1.85),          "pitch_deg": -12.0, "role": "mining_boom_flood_port", "kelvin": 4500},
            {"kind": "landing",     "point": pt_s(+31.20, -6.50,     +1.95),          "pitch_deg": -12.0, "role": "mining_boom_flood_stbd", "kelvin": 4500},
            {"kind": "landing",     "point": pt_s(+10.50,  0.00,     -3.20),          "pitch_deg": -68.0, "role": "ventral_keel_touchdown", "kelvin": 4200},
        ],
        "walk_graph": {
            "nodes": [
                {"at": pt_s(-30.50,  0.0,       GROUND_Z)},
                {"at": pt_s(-22.50,  0.0,       DECK0_Z)},
                {"at": pt_s(-18.50,  0.0,       DECK0_Z)},
                {"at": pt_s(-14.45,  0.0,       DECK0_Z)},
                {"at": pt_s(-5.20,   0.0,       DECK0_Z)},
                {"at": pt_s(+1.50,  +1.75,      DECK0_Z)},
                {"at": pt_s(+1.50,  +3.20,      DECK0_Z)},
                {"at": pt_s(+1.50,  +3.20,      DECK1_Z)},
                {"at": pt_s(+1.50,  +1.75,      DECK1_Z)},
                {"at": pt_s(+3.60,  +1.20,      DECK1_Z)},
                {"at": pt_s(+4.85,  BRIDGE_CY,  DECK1_Z)},
                {"at": pt_s(+12.05, BRIDGE_CY,  DECK1_Z)},
                {"at": pt_s(+19.40, BRIDGE_CY,  DECK1_Z)},
            ],
            "edges": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7], [7, 8], [8, 9], [9, 10], [10, 11], [11, 12]],
        },
        "parts": parts_entries,
    }
    if split_active and articulation_export is not None:
        report["articulated_parts"] = list(articulation_export["articulated_parts"])
        report["articulation_export"] = {
            "static_hull_glb": articulation_export.get("static_hull_glb", f"{SHIP_ID}_hull_static.glb"),
            "static_hull_ue_static_mesh": articulation_export.get(
                "static_hull_ue_static_mesh", "/Game/Art/Ships/V7/Foundry/SM_foundry_v7_hull_static"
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
# Blender 5.2 Geometry, Materials, Audits & 6-Angle Inspection Studio
# ---------------------------------------------------------------------------
if _HAS_BLENDER:

    class FoundryV7Builder(AurelianBuilder):
        """AurelianBuilder extended with Foundry V7's dead-matte weathered industrial registry stencil."""

        def __init__(self, name: str):
            super().__init__(name, slots=FOUNDRY_V7_SLOTS)

        def registry_quad(
            self,
            center: tuple[float, float, float],
            width: float,
            height: float,
            facing: str = "+Y",
            tilt_x: float = 0.0,
            yaw_z: float = 0.0,
            roll_y: float = 0.0,
        ) -> None:
            self._atlas_quad(
                center, width, height, "aw_foundry_registry",
                (0.01, 0.02, 0.99, 0.98), facing, tilt_x, yaw_z, roll_y,
            )

    def build_foundry_v7_materials(
        out_dir: str = FOUNDRY_V7_OUT_DIR,
    ) -> tuple[dict[str, bpy.types.Material], dict[str, bpy.types.Material]]:
        """Builds Foundry V7's dead-matte Aurelian warm-chalk & gunship-slate 4K PBR suite + kit shaders."""
        os.makedirs(out_dir, exist_ok=True)
        decal_path = os.path.join(out_dir, "foundry_v7_registry_decal.png")

        # 1. Dead-matte weathered industrial stencil plate: FOUNDRY // AW-709 (ZERO toy orange!)
        w, h = 1024, 256
        arr = np.zeros((h, w, 3), dtype=np.uint8)
        arr[:, :] = (172, 174, 168)
        _stroke_rect(arr, 10, 10, w - 10, h - 10, (48, 54, 62), t=6)
        _fill_rect(arr, 22, 22, 74, h - 22, (54, 62, 72))
        _fill_rect(arr, 84, 22, 104, h - 22, (130, 106, 70))
        _draw_text(arr, "FOUNDRY // AW-709", 120, 48, scale=7, col=(34, 40, 48))
        _fill_rect(arr, 120, 134, w - 34, 140, (130, 106, 70))
        _draw_text(arr, "AURELIAN WORKS // ORE REFINERY MK-VII", 120, 166, scale=4, col=(56, 64, 72))
        rng = np.random.default_rng(70977)
        arr = np.clip(arr.astype(np.float32) + rng.normal(0.0, 6.2, size=(h, w, 1)), 0, 255).astype(np.uint8)
        _save_png_u8(decal_path, arr)

        raw_aw = build_aurelian_concord_materials(livery="standard", wear=0.18)
        out: dict[str, bpy.types.Material] = {}
        for slot, orig in raw_aw.items():
            mname = _FND7_SC_EXT_OVERRIDES.get(slot, f"{MAT_PREFIX}{slot}")
            old = bpy.data.materials.get(mname)
            if old is not None:
                try:
                    bpy.data.materials.remove(old)
                except Exception:
                    pass
            m = orig.copy()
            m.name = mname
            if m.use_nodes and m.node_tree is not None:
                is_glass = "glass" in slot
                is_emi = slot.startswith("aw_emi_") or slot == "aw_ui_mfd"
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        enforce_zero_clearcoat_material(m)
                        if not is_glass and not is_emi and n.inputs.get("Specular IOR Level") is not None:
                            n.inputs["Specular IOR Level"].default_value = min(
                                float(n.inputs["Specular IOR Level"].default_value), 0.32
                            )
                        if slot == "aw_decal_stencil":
                            n.inputs["Roughness"].default_value = 0.76
                            if n.inputs.get("Emission Strength") is not None:
                                n.inputs["Emission Strength"].default_value = 0.0
            out[slot] = m

        # 2. Calibrated 4K Herringbone-Torus Aurelian Exterior Armor (broad breathable industrial rest planes!)
        out["aw_hull_pearl_titanium"] = make_sc_4k_panel_material(
            _FND7_SC_EXT_OVERRIDES["aw_hull_pearl_titanium"], "sc_hull_panel_light_4k",
            tint=(0.83, 0.82, 0.78), uv_scale=0.19,
            rough_min=0.60, rough_max=0.78, metallic_scale=0.48, metallic_bias=0.04,
            specular=0.25, normal_strength=0.80, ao_strength=0.46, edge_wear=0.18, micro_bump=0.045,
        )
        out["aw_hull_battleship_grey"] = make_sc_4k_panel_material(
            _FND7_SC_EXT_OVERRIDES["aw_hull_battleship_grey"], "sc_hull_panel_dark_4k",
            tint=(0.54, 0.60, 0.68), uv_scale=0.20,
            rough_min=0.56, rough_max=0.76, metallic_scale=0.86, metallic_bias=0.08,
            specular=0.28, normal_strength=0.82, ao_strength=0.48, edge_wear=0.22, micro_bump=0.048,
        )
        out["aw_hull_naval_slate"] = make_sc_4k_panel_material(
            _FND7_SC_EXT_OVERRIDES["aw_hull_naval_slate"], "sc_hull_panel_dark_4k",
            tint=(0.38, 0.44, 0.52), uv_scale=0.22,
            rough_min=0.56, rough_max=0.76, metallic_scale=0.86, metallic_bias=0.08,
            specular=0.28, normal_strength=0.82, ao_strength=0.50, edge_wear=0.22, micro_bump=0.048,
        )
        out["aw_hull_tactical_charcoal"] = make_sc_4k_panel_material(
            _FND7_SC_EXT_OVERRIDES["aw_hull_tactical_charcoal"], "sc_hull_panel_dark_4k",
            tint=(0.25, 0.29, 0.35), uv_scale=0.24,
            rough_min=0.60, rough_max=0.78, metallic_scale=0.84, metallic_bias=0.06,
            specular=0.27, normal_strength=0.84, ao_strength=0.52, edge_wear=0.24, micro_bump=0.05,
        )
        out["aw_armor_carbon"] = make_sc_4k_panel_material(
            _FND7_SC_EXT_OVERRIDES["aw_armor_carbon"], "sc_hull_greeble_trim_4k",
            tint=(0.19, 0.22, 0.27), uv_scale=0.32,
            rough_min=0.64, rough_max=0.80, metallic_scale=0.80, metallic_bias=0.04,
            specular=0.24, normal_strength=0.96, ao_strength=0.58, edge_wear=0.14, micro_bump=0.06,
        )
        out["aw_accent_champagne_bronze"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}aw_accent_champagne_bronze", "sc_hull_panel_light_4k",
            tint=(0.44, 0.34, 0.20), uv_scale=0.28,
            rough_min=0.56, rough_max=0.72, metallic_scale=1.08, metallic_bias=0.20,
            specular=0.29, normal_strength=0.76, ao_strength=0.48, edge_wear=0.18, micro_bump=0.045,
        )
        out["aw_accent_deep_teal"] = make_sc_4k_panel_material(
            _FND7_SC_EXT_OVERRIDES["aw_accent_deep_teal"], "sc_hull_panel_light_4k",
            tint=(0.17, 0.31, 0.38), uv_scale=0.24,
            rough_min=0.58, rough_max=0.76, metallic_scale=0.45, metallic_bias=0.02,
            specular=0.25, normal_strength=0.74, ao_strength=0.46, edge_wear=0.18, micro_bump=0.045,
        )
        for k in (
            "aw_hull_pearl_titanium",
            "aw_hull_battleship_grey",
            "aw_hull_naval_slate",
            "aw_hull_tactical_charcoal",
            "aw_armor_carbon",
            "aw_accent_champagne_bronze",
            "aw_accent_deep_teal",
        ):
            _tune_ao_distance(out[k], 0.80)

        _build_crystal_canopy_shader(out["aw_bridge_glass_smoked"], stealth_tint=False)

        reg_mat = _make_atlas_material(
            f"{MAT_PREFIX}aw_foundry_registry",
            decal_path,
            emission_strength=0.0,
            roughness=0.76,
            base_mult=0.92,
        )
        if reg_mat.use_nodes:
            for n in reg_mat.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED" and n.inputs.get("Specular IOR Level") is not None:
                    n.inputs["Specular IOR Level"].default_value = 0.22
        enforce_zero_clearcoat_material(reg_mat)
        out["aw_foundry_registry"] = reg_mat

        # 3. Bespoke Foundry V7 Kit Shaders (`aw_auv7_sc_ext_*`, Coat Weight = 0.0!)
        kit_mats = build_foundry_v7_ext_materials(uv_scale=0.21, panel_normal_strength=0.86, ao_strength=0.50)

        for m in list(out.values()) + list(kit_mats.values()):
            enforce_zero_clearcoat_material(m)
        return out, kit_mats

    # -----------------------------------------------------------------------
    # 1. VAULTED BROAD ORE-PROCESSING DORSAL SPINE & SPLIT CARAPACE
    # -----------------------------------------------------------------------
    def _build_ore_processing_spine_and_carapace(b: FoundryV7Builder) -> None:
        """Sculpts Foundry V7's broad vaulted warm-chalk & gunship-slate ore-processing carapace
        (X = -22.8 .. +15.5 m) carving deep 0.36 m central smelter canyon & 0.32 m scrubber pockets!"""
        hull_stations = [
            (-22.8,  7.40,  9.20, 4.90, 3.65, 5.10, 7.80),
            (-16.5,  8.60,  9.80, 4.75, 3.55, 5.75, 7.85),
            (-8.5,   9.10, 10.05, 4.65, 3.50, 5.85, 7.85),
            (+1.5,   9.00,  9.95, 4.65, 3.50, 5.80, 7.85),
            (+9.5,   8.35,  9.45, 4.70, 3.55, 5.40, 7.80),
            (+15.5,  7.40,  8.55, 4.85, 3.65, 5.05, 7.75),
        ]

        def _carapace_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
            x, yw, zt, zl, ztk, yi, zit = st
            outer = [
                (x, -yi - 0.85, ztk),
                (x, -yw * 0.92, zl - 0.35),
                (x, -yw,        zl + 0.55),
                (x, -yw * 0.88, zt - 1.35),
                (x, -yw * 0.54, zt - 0.20),
                (x, -1.85,      zt),
                (x, +1.85,      zt),
                (x, +yw * 0.54, zt - 0.20),
                (x, +yw * 0.88, zt - 1.35),
                (x, +yw,        zl + 0.55),
                (x, +yw * 0.92, zl - 0.35),
                (x, +yi + 0.85, ztk),
            ]
            inner = [
                (x, +yi, ztk + 0.15),
                (x, +yi, zit),
                (x,  0.0, zit + 0.10),
                (x, -yi, zit),
                (x, -yi, ztk + 0.15),
            ]
            return outer + inner

        b.loft_sections(
            [_carapace_ring(st) for st in hull_stations],
            mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=False,
        )

        def _interp_hull(xv: float) -> tuple[float, float, float]:
            for i in range(len(hull_stations) - 1):
                a, c = hull_stations[i], hull_stations[i + 1]
                if a[0] <= xv <= c[0]:
                    t = (xv - a[0]) / max(1e-6, c[0] - a[0])
                    return (_lerp(a[1], c[1], t), _lerp(a[2], c[2], t), _lerp(a[3], c[3], t))
            s = hull_stations[0] if xv < hull_stations[0][0] else hull_stations[-1]
            return (s[1], s[2], s[3])

        spine_xs = [-21.5, -15.5, -8.5, -1.5, +5.5, +12.5]
        bed_secs = []
        for xv in spine_xs:
            _yw, zt, _zl = _interp_hull(xv)
            bed_secs.append([
                (xv, -1.85, zt - 0.08), (xv, +1.85, zt - 0.08),
                (xv, +1.82, zt + 0.04), (xv, -1.82, zt + 0.04),
            ])
        b.loft_sections(bed_secs, mat="aw_armor_carbon", bucket="heavy", cap_start=True, cap_end=True)

        for sy in (-1.0, +1.0):
            # Broad clean matte warm-chalk split-carapace shoulder plates flanking the 0.36 m smelter canyon!
            coam_secs = []
            for xv in spine_xs:
                _yw, zt, _zl = _interp_hull(xv)
                ring = [
                    (xv, sy * 1.78, zt - 0.04),
                    (xv, sy * 4.88, zt - 0.24),
                    (xv, sy * 4.68, zt + 0.26),
                    (xv, sy * 1.84, zt + 0.36),
                ]
                coam_secs.append(ring if sy > 0 else list(reversed(ring)))
            b.loft_sections(coam_secs, mat="aw_hull_pearl_titanium", bucket="heavy", cap_start=True, cap_end=True)

            for k in range(len(spine_xs) - 1):
                x0, x1 = spine_xs[k], spine_xs[k + 1]
                b.beam((x0, sy * 1.84, _interp_hull(x0)[1] + 0.37), (x1, sy * 1.84, _interp_hull(x1)[1] + 0.37),
                       0.075, 0.075, "aw_accent_champagne_bronze", bucket="mech")

            # Split outer shoulder carapace framing the 0.32 m recessed slag-scrubber pockets (`X = -14.5..+4.5`)
            b.chamfer_box((-18.2, sy * 6.55, +8.35), (7.10, 3.05, 0.36), cut=0.14,
                          mat="aw_hull_pearl_titanium", bucket="heavy", rot=(sy * -0.46, 0.0, 0.0))
            b.chamfer_box((+9.7,  sy * 6.35, +8.25), (10.10, 3.05, 0.36), cut=0.14,
                          mat="aw_hull_pearl_titanium", bucket="heavy", rot=(sy * -0.46, 0.0, 0.0))
            b.chamfer_box((-4.8, sy * 8.45, +6.35), (26.5, 1.35, 2.35), cut=0.24,
                          mat="aw_hull_pearl_titanium", bucket="heavy", rot=(sy * -0.20, 0.0, 0.0))
            b.chamfer_box((-5.0, sy * 6.50, +8.10), (18.9, 2.65, 0.10), cut=0.04,
                          mat="aw_armor_carbon", bucket="mech", rot=(sy * -0.46, 0.0, 0.0))

            # Heavy naval-slate equator rub-rail belt + aged-bronze stripe + FOUNDRY // AW-709 hull stencil!
            b.chamfer_box((-4.2, sy * 9.05, +4.95), (34.5, 0.72, 0.92), cut=0.14, mat="aw_hull_naval_slate", bucket="heavy")
            b.box((-4.2, sy * 9.43, +5.15), (30.0, 0.04, 0.22), "aw_accent_champagne_bronze", bucket="fine")
            b.box((-4.2, sy * 9.43, +4.65), (30.0, 0.04, 0.24), "aw_accent_deep_teal", bucket="fine")
            b.registry_quad((-2.5, sy * 9.46, +6.35), 4.80, 1.18, facing="+Y" if sy > 0 else "-Y")
            # Flush Armored Flank Collar Bulkhead seating docking collar / escape pod bank cleanly at X = -14.5!
            b.chamfer_box((-14.50, sy * 8.98, +5.25), (3.45, 0.62, 3.20), cut=0.28, mat="aw_hull_tactical_charcoal", bucket="heavy")
            # Flush Transverse Armored Rib Straps & Recessed Heat-Exchanger Louver Slots breaking up mid-hull dark carapace!
            for rx_r in (-11.5, -4.5, +2.5):
                b.chamfer_box((rx_r, sy * 6.52, +8.16), (0.68, 2.80, 0.14), cut=0.04,
                              mat="aw_hull_naval_slate", bucket="mech", rot=(sy * -0.46, 0.0, 0.0))
            for lx_v in (-10.5, +3.5):
                b.chamfer_box((lx_v, sy * 9.26, +7.18), (3.80, 0.16, 0.48), cut=0.04,
                              mat="aw_armor_carbon", bucket="mech", rot=(sy * -0.20, 0.0, 0.0))
                for lv in range(-3, 4):
                    b.box((lx_v + lv * 0.48, sy * 9.33, +7.18), (0.11, 0.06, 0.34), "aw_titanium_bare", bucket="fine",
                          rot=(sy * -0.20, 0.0, 0.0))
            # Conformal Bow Mandible Shoulder RCS Thruster Recesses
            b.chamfer_box((+13.8, sy * 7.85, +4.95), (1.30, 0.24, 0.64), cut=0.04, mat="aw_armor_carbon", bucket="mech")
            for dx_n in (-0.34, +0.34):
                b.cylinder((+13.8 + dx_n, sy * 7.98, +4.95), 0.12, 0.16, "aw_titanium_bare", segs=12,
                           bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))

        # Elevated Dorsal Ore-Survey Radar Mast Plinth at X = -12.8 (mast peaks at Z = +13.90 m -> 17.7 m H!)
        b.chamfer_box((-12.8, 0.0, +10.35), (5.20, 4.20, 1.05), cut=0.55, mat="aw_hull_battleship_grey", bucket="heavy")
        b.chamfer_box((-12.8, 0.0, +10.92), (4.40, 3.40, 0.14), cut=0.36, mat="aw_accent_champagne_bronze", bucket="mech")

    # -----------------------------------------------------------------------
    # 2. CANTILEVERED PORTSIDE MINING BRIDGE & BOW ORE-INTAKE GANTRY WELL
    # -----------------------------------------------------------------------
    def _build_mining_bridge_and_gantry_well(b: FoundryV7Builder) -> None:
        """Sculpts Foundry V7's cantilevered Portside Mining Bridge (100% unobstructed forward &
        downward sightline!) and open bow ore-intake crusher gantry well."""
        by = BRIDGE_CY

        chin_secs = [
            [(+11.8, by - 4.4, +3.65), (+11.8, by - 4.7, +4.20), (+11.8, by + 4.7, +4.20), (+11.8, by + 4.4, +3.65), (+11.8, by, +2.85)],
            [(+16.5, by - 4.8, +3.65), (+16.5, by - 5.1, +4.20), (+16.5, by + 5.1, +4.20), (+16.5, by + 4.8, +3.65), (+16.5, by, +2.92)],
            [(+21.4, by - 4.5, +3.72), (+21.4, by - 4.8, +4.20), (+21.4, by + 4.8, +4.20), (+21.4, by + 4.5, +3.72), (+21.4, by, +3.10)],
            [(+24.6, by - 3.0, +3.85), (+24.6, by - 3.3, +4.20), (+24.6, by + 3.3, +4.20), (+24.6, by + 3.0, +3.85), (+24.6, by, +3.40)],
        ]
        b.loft_sections(chin_secs, mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=True)
        b.chamfer_box((+18.2, by, DECK1_Z - 0.08), (12.8, 9.4, 0.16), cut=1.20, mat="aw_deck_titanium_plate", bucket="plate")

        # Heavy canted under-bridge structural steel cantilever struts bracing bridge over bow gantry well
        for dy_s in (-2.2, +2.2):
            b.beam((+12.2, by + dy_s, +1.60), (+21.2, by + dy_s, +3.35), 0.48, 0.56, "aw_hull_tactical_charcoal", bucket="heavy")
            b.beam((+13.8, by + dy_s, +2.50), (+23.2, by + dy_s, +3.65), 0.26, 0.30, "aw_titanium_bare", bucket="mech")

        # Bridge Aft & Side Cheek Bulkheads + FOUNDRY // AW-709 Bridge Stencil (roof cowl is bespoke `auv7_fnd_cantilever_mining_bridge_cowl`!)
        # Pass 2: extend side cheeks forward to X=+21.42 so they seal tightly against the +/-68 deg curved bridge glass pillars (zero vertical gap!).
        b.chamfer_box((+12.0, by - 3.15, DECK1_Z + 1.68), (0.42, 3.10, 3.36), cut=0.06, mat="aw_hull_battleship_grey", bucket="heavy")
        b.chamfer_box((+12.0, by + 3.15, DECK1_Z + 1.68), (0.42, 3.10, 3.36), cut=0.06, mat="aw_hull_battleship_grey", bucket="heavy")
        b.chamfer_box((+16.66, by + 4.86, DECK1_Z + 1.68), (9.52, 0.58, 3.36), cut=0.08, mat="aw_hull_pearl_titanium", bucket="heavy")
        b.chamfer_box((+16.66, by - 4.86, DECK1_Z + 1.68), (9.52, 0.58, 3.36), cut=0.08, mat="aw_hull_pearl_titanium", bucket="heavy")
        b.registry_quad((+16.2, by + 5.19, DECK1_Z + 1.75), 3.60, 0.88, facing="+Y")
        # Clean inner ceiling liner sealing bridge top beneath bespoke cowl (`Z = +7.48 m`) + recessed brow intake baffle
        b.chamfer_box((+18.2, by, DECK1_Z + 3.30), (12.0, 8.80, 0.14), cut=1.10, mat="aw_int_slate_frame", bucket="plate")
        b.chamfer_box((+14.8, by, DECK1_Z + 3.88), (1.80, 8.20, 0.92), cut=0.14, mat="aw_hull_tactical_charcoal", bucket="heavy")
        for bvy in (-2.6, -1.3, 0.0, +1.3, +2.6):
            b.chamfer_box((+15.62, by + bvy, DECK1_Z + 3.86), (0.28, 0.92, 0.62), cut=0.04, mat="aw_armor_carbon", bucket="mech")

        # Wide-Span Panoramic Industrial Mining Bridge Glazing (mullions STRICTLY at +/-29 deg & +/-68 deg!)
        arc_cx, arc_cy, arc_r = +19.20, by, 5.45
        ang_posts = (-68.0, -29.0, +29.0, +68.0)
        z_sill, z_mid, z_head = BRIDGE_GLAZING_SILL_Z, DECK1_Z + 1.15, BRIDGE_GLAZING_HEAD_Z
        for k in range(len(ang_posts) - 1):
            a0, a1 = math.radians(ang_posts[k]), math.radians(ang_posts[k + 1])
            n_sub = 6 if k == 1 else 4
            g_secs = []
            for s in range(n_sub + 1):
                ang = _lerp(a0, a1, s / n_sub)
                ca, sa = math.cos(ang), math.sin(ang)
                g_secs.append([
                    (arc_cx + ca * (arc_r - 0.14), arc_cy + sa * (arc_r - 0.14), z_sill),
                    (arc_cx + ca * (arc_r + 0.12), arc_cy + sa * (arc_r + 0.12), z_mid),
                    (arc_cx + ca * (arc_r - 0.04), arc_cy + sa * (arc_r - 0.04), z_head),
                ])
            b.loft_sections(g_secs, mat="aw_bridge_glass_smoked", bucket="raw",
                            cap_start=False, cap_end=False, closed_ring=False)

        for ang_d in ang_posts:
            ar = math.radians(ang_d)
            ca, sa = math.cos(ar), math.sin(ar)
            p_lo = (arc_cx + ca * (arc_r - 0.14), arc_cy + sa * (arc_r - 0.14), DECK1_Z)
            p_md = (arc_cx + ca * (arc_r + 0.12), arc_cy + sa * (arc_r + 0.12), z_mid)
            p_hi = (arc_cx + ca * (arc_r - 0.04), arc_cy + sa * (arc_r - 0.04), z_head + 0.06)
            b.beam(p_lo, p_md, 0.24, 0.24, "aw_hull_tactical_charcoal", bucket="heavy")
            b.beam(p_md, p_hi, 0.22, 0.22, "aw_hull_tactical_charcoal", bucket="heavy")
        for k in range(12):
            a0 = math.radians(_lerp(-70.0, +70.0, k / 12.0))
            a1 = math.radians(_lerp(-70.0, +70.0, (k + 1) / 12.0))
            b.beam(
                (arc_cx + math.cos(a0) * (arc_r - 0.10), arc_cy + math.sin(a0) * (arc_r - 0.10), z_sill - 0.10),
                (arc_cx + math.cos(a1) * (arc_r - 0.10), arc_cy + math.sin(a1) * (arc_r - 0.10), z_sill - 0.10),
                0.24, 0.42, "aw_hull_naval_slate", bucket="heavy",
            )

        # Starboard Bow Sensor & Ore-Assay Counterweight Cheek
        b.chamfer_box((+15.6, -5.85, +5.85), (6.60, 4.30, 3.30), cut=0.45, mat="aw_hull_battleship_grey", bucket="heavy")
        b.chamfer_box((+15.6, -5.85, +7.65), (5.80, 3.80, 0.42), cut=0.35, mat="aw_hull_pearl_titanium", bucket="plate")
        b.box((+15.6, -8.04, +5.85), (5.20, 0.04, 0.34), "aw_accent_champagne_bronze", bucket="fine")

        # Recessed Open Bow Ore-Intake Crusher Gantry Well & Boom Root Shoulders
        b.chamfer_box((+16.5, 0.0, +0.95), (3.40, 8.60, 1.95), cut=0.22, mat="aw_armor_carbon", bucket="heavy")
        b.chamfer_box((+18.1, 0.0, +1.05), (0.65, 5.40, 1.45), cut=0.12, mat="aw_hull_tactical_charcoal", bucket="heavy")
        for rz in (+0.65, +1.45):
            b.cylinder((+18.45, 0.0, rz), 0.28, 4.90, "aw_titanium_heatblued", segs=20, bucket="mech",
                       rot=(math.pi * 0.5, 0.0, 0.0))
        b.box((+18.25, 0.0, +1.05), (0.14, 4.60, 0.68), "aw_emi_amber_warn", bucket="raw")
        for sy_b in (-6.50, +6.50):
            b.chamfer_box((+16.2, sy_b, +1.90), (4.20, 3.90, 3.20), cut=0.35, mat="aw_hull_tactical_charcoal", bucket="heavy")
        # Low cross-boom gantry tie-beams strictly below bridge sightlines (Z <= 2.72 m!)
        # Pass 2: upgraded forward spreader into heavy chamfered industrial gantry cross-beam with flanged clamps!
        b.beam((+19.8, -5.8, +2.55), (+19.8, +5.8, +2.55), 0.56, 0.48, "aw_hull_tactical_charcoal", bucket="heavy")
        b.chamfer_box((+23.4, 0.0, +2.42), (0.76, 11.4, 0.44), cut=0.09, mat="aw_hull_battleship_grey", bucket="heavy")
        b.chamfer_box((+23.4, 0.0, +2.42), (0.94, 2.60, 0.52), cut=0.08, mat="aw_armor_carbon", bucket="mech")
        for sy_c in (-4.85, -1.65, +1.65, +4.85):
            b.chamfer_box((+23.4, sy_c, +2.42), (0.86, 0.42, 0.54), cut=0.05, mat="aw_hull_tactical_charcoal", bucket="mech")
        for sy_e in (-5.45, +5.45):
            b.chamfer_box((+23.4, sy_e, +2.42), (1.18, 0.54, 0.62), cut=0.07, mat="aw_accent_champagne_bronze", bucket="mech")

    # -----------------------------------------------------------------------
    # 3. SMELTER KEEL, SPLAYED HIP TRUSSES, OUTRIGGER PYLONS & AFT CARGO RAMP
    # -----------------------------------------------------------------------
    def _build_foundry_v7_ramp_geometry(b: FoundryV7Builder) -> None:
        """Builds Foundry V7's lowered aft hydraulic cargo & ore-hauler ramp (grounded X=-30.5, Z=-3.80!)."""
        ramp_len = math.hypot(7.90, 3.80)
        ramp_pitch = math.atan2(3.80, 7.90)
        b.chamfer_box((-26.45, 0.0, -1.96), (ramp_len, 5.20, 0.24), cut=0.06,
                      mat="aw_deck_titanium_plate", bucket="plate", rot=(0.0, -ramp_pitch, 0.0))
        for sy in (-1.0, +1.0):
            b.beam((-22.50, sy * 2.55, +0.10), (-30.35, sy * 2.55, -3.72), 0.18, 0.34, "aw_hull_battleship_grey", bucket="heavy")
        b.chamfer_box((-30.40, 0.0, -3.75), (0.70, 5.25, 0.10), cut=0.03, mat="aw_titanium_bare", bucket="mech")

    def _build_foundry_v7_piston_x(pb: FoundryV7Builder, plen: float, barrel_r: float = 0.125) -> None:
        """Builds a +X-aligned two-stage Aurelian heavy hydraulic ramp piston using native `aw_*` slots."""
        xmid = plen * 0.54
        pb.tube((0.0, 0.0, 0.0), (xmid, 0.0, 0.0), barrel_r, "aw_hull_tactical_charcoal", segs=18, bucket="smooth")
        pb.tube((xmid - barrel_r * 1.1, 0.0, 0.0), (xmid + barrel_r * 0.5, 0.0, 0.0), barrel_r * 1.16, "aw_accent_champagne_bronze", segs=16, bucket="mech")
        pb.tube((xmid, 0.0, 0.0), (plen, 0.0, 0.0), barrel_r * 0.56, "aw_chrome_rod", segs=16, bucket="smooth")
        for ex in (0.0, plen):
            pb.sphere((ex, 0.0, 0.0), barrel_r * 0.90, "aw_titanium_bare", u_segs=12, v_segs=10, bucket="smooth")

    def _build_keel_pylons_and_aft_ramp(
        b: FoundryV7Builder,
        *,
        include_moving_parts: bool = True,
    ) -> None:
        """Sculpts Foundry V7's muscular dark-iron smelter keel, 4 splayed landing hip trusses,
        4 stout outrigger thruster pylons & lowered aft hydraulic cargo ramp (grounded at Z=-3.80!)."""
        b.chamfer_box((-5.2, 0.0, -0.34), (36.8, 12.2, 0.68), cut=0.55, mat="aw_hull_tactical_charcoal", bucket="heavy")
        for sy in (-1.0, +1.0):
            b.chamfer_box((-4.5, sy * 6.05, +1.95), (36.5, 0.58, 4.20), cut=0.10, mat="aw_hull_tactical_charcoal", bucket="heavy")
            for rx in (-20.0, -15.0, -10.0, -5.0, 0.0, +5.0, +10.0):
                b.chamfer_box((rx, sy * 6.38, +1.95), (0.48, 0.54, 4.10), cut=0.06, mat="aw_hull_battleship_grey", bucket="heavy")
                if rx < +10.0:
                    b.beam((rx, sy * 6.48, +0.25), (rx + 5.0, sy * 6.48, +3.65), 0.16, 0.18, "aw_titanium_bare", bucket="mech")
                    b.beam((rx, sy * 6.48, +3.65), (rx + 5.0, sy * 6.48, +0.25), 0.14, 0.16, "aw_hull_battleship_grey", bucket="mech")

            # 2 Splayed Landing Leg Outrigger Hip Trusses per flank (`X = +10.5 & -16.5, Y = +/-10.2`)
            for lx in (+10.50, -16.50):
                b.beam((lx, sy * 6.10, +2.65), (lx, sy * 9.80, +0.55), 1.15, 1.35, "aw_hull_battleship_grey", bucket="heavy")
                b.beam((lx, sy * 6.00, +0.35), (lx, sy * 9.80, -0.15), 0.65, 0.72, "aw_hull_tactical_charcoal", bucket="heavy")
                b.chamfer_box((lx, sy * 9.85, +0.42), (2.45, 2.25, 1.15), cut=0.28, mat="aw_hull_pearl_titanium", bucket="heavy")

            # A. Stout Aft Outrigger Pylon (`Y = +/-7.2 .. +/-13.0 m`, cradling bespoke aft thruster pod!)
            pylon_secs = [
                [(-17.8, sy * 7.20, +4.45), (-21.8, sy * 7.20, +6.35), (-25.8, sy * 7.20, +5.15), (-21.8, sy * 7.20, +3.35)],
                [(-19.2, sy * 10.6, +4.35), (-22.6, sy * 10.6, +6.15), (-26.2, sy * 10.6, +5.05), (-22.6, sy * 10.6, +3.40)],
                [(-20.4, sy * 12.8, +4.25), (-23.4, sy * 12.8, +5.95), (-26.4, sy * 12.8, +4.95), (-23.4, sy * 12.8, +3.45)],
            ]
            b.loft_sections(
                pylon_secs if sy < 0 else [list(reversed(s)) for s in pylon_secs],
                mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=True,
            )
            for dx_c in (-1.20, +1.20):
                b.beam((-21.8 + dx_c, sy * 7.8, +6.36), (-23.2 + dx_c, sy * 12.6, +6.04),
                       0.64, 0.30, "aw_hull_pearl_titanium", bucket="plate")
            b.beam((-21.8, sy * 7.8, +6.08), (-23.2, sy * 12.6, +5.76), 1.65, 0.14, "aw_armor_carbon", bucket="mech")

            # B. Stout Midship Heavy Outrigger Pylon (`X = -5.5 m, Y = +/-8.2 .. +/-13.0 m`!)
            b.beam((-5.5, sy * 8.20, +4.55), (-5.5, sy * 13.00, +3.70), 3.60, 1.85, "aw_hull_battleship_grey", bucket="heavy")
            b.beam((-5.5, sy * 8.00, +2.10), (-5.5, sy * 12.60, +3.10), 0.75, 0.85, "aw_hull_tactical_charcoal", bucket="heavy")

        # Aft Cargo/Airlock Portal Frame (center Y in [-2.65, +2.65], Z in [0.0, 3.80] OPEN!) + Sealed Upper Stern Bulkhead + Lowered Ramp
        for sy in (-1.0, +1.0):
            b.chamfer_box((-22.50, sy * 4.45, +1.95), (0.64, 3.45, 4.10), cut=0.10, mat="aw_hull_tactical_charcoal", bucket="heavy")
        b.chamfer_box((-22.50, 0.0, +3.95), (0.72, 11.8, 0.62), cut=0.10, mat="aw_hull_battleship_grey", bucket="heavy")
        b.stencil_quad((-22.90, 0.0, +3.95), 4.60, 0.28, region="hazard_chevrons", facing="-X")
        # Pass 2: Heavy armored recessed upper stern bulkhead sealing the carapace arch above the cargo ramp (Z = 4.15..8.05 m!)
        b.chamfer_box((-22.22, 0.0, +6.10), (0.58, 10.60, 3.95), cut=0.14, mat="aw_hull_battleship_grey", bucket="heavy")
        b.chamfer_box((-22.46, 0.0, +6.25), (0.28, 7.60, 2.55), cut=0.12, mat="aw_hull_tactical_charcoal", bucket="heavy")
        for ry in (-3.6, -1.8, 0.0, +1.8, +3.6):
            b.chamfer_box((-22.58, ry, +6.10), (0.34, 0.26, 3.72), cut=0.04, mat="aw_hull_naval_slate", bucket="mech")
        for sy in (-2.70, +2.70):
            b.chamfer_box((-22.62, sy, +6.35), (0.24, 1.45, 1.55), cut=0.06, mat="aw_armor_carbon", bucket="mech")
            b.box((-22.76, sy, +4.42), (0.06, 0.88, 0.16), "aw_emi_warm_cove", bucket="raw")
        b.box((-22.62, 0.0, +5.10), (0.14, 7.20, 0.18), "aw_accent_champagne_bronze", bucket="fine")

        # Lowered Aft Hydraulic Cargo & Ore-Hauler Ramp (X = -22.5, Z = 0.0 -> grounded X = -30.5, Z = -3.80!)
        if include_moving_parts:
            _build_foundry_v7_ramp_geometry(b)
            for sy in (-1.0, +1.0):
                b.beam((-22.40, sy * 2.65, +2.65), (-26.90, sy * 2.62, -1.75), 0.12, 0.12, "aw_chrome_rod", bucket="smooth")

    # -----------------------------------------------------------------------
    # 4. 2 WALKABLE DECKS + PHYSICALIZED MULTI-DECK SHIP ELEVATOR (`foundry_main_lift`)
    # -----------------------------------------------------------------------
    def _build_decks_and_physicalized_elevator(b: FoundryV7Builder) -> None:
        """Builds Foundry V7's 2 walkable deck slabs, flush bulkhead walls & real open vertical
        elevator shaft (`foundry_main_lift`, Deck 0 Z=0.0 m <-> Deck 1 Z=4.2 m)!"""
        ex, ey = ELEVATOR_SHAFT_BL_XY
        # Deck 1 structural floor slab PHYSICALLY SPLIT around open elevator shaft (`X=[0.1,2.9], Y=[1.8,4.6]`)
        # AND open backup stairwell cutout (`X=[-7.9,-4.3], Y=[-4.85,-3.35]`) so BOTH lift & stairs are walkable!
        b.chamfer_box((-6.10, +1.20, DECK1_Z - 0.12), (4.60, 9.00, 0.24), cut=0.04, mat="aw_deck_titanium_plate", bucket="plate")
        b.chamfer_box((-6.10, -5.28, DECK1_Z - 0.12), (4.60, 0.85, 0.24), cut=0.03, mat="aw_deck_titanium_plate", bucket="plate")
        b.chamfer_box((-1.85, 0.0,   DECK1_Z - 0.12), (3.90, 11.4, 0.24), cut=0.04, mat="aw_deck_titanium_plate", bucket="plate")
        b.chamfer_box((+7.45, 0.0,   DECK1_Z - 0.12), (9.10, 11.4, 0.24), cut=0.04, mat="aw_deck_titanium_plate", bucket="plate")
        b.chamfer_box((+1.50, -1.95, DECK1_Z - 0.12), (2.82, 7.50, 0.24), cut=0.03, mat="aw_deck_titanium_plate", bucket="plate")
        b.chamfer_box((+1.50, +5.15, DECK1_Z - 0.12), (2.82, 1.10, 0.24), cut=0.03, mat="aw_deck_titanium_plate", bucket="plate")
        # Safety guardrail framing the Deck 1 backup stairwell opening
        b.beam((-7.90, -3.32, DECK1_Z + 1.02), (-4.25, -3.32, DECK1_Z + 1.02), 0.055, 0.055, "aw_accent_champagne_bronze", bucket="mech")
        b.beam((-7.90, -3.32, DECK1_Z + 0.52), (-4.25, -3.32, DECK1_Z + 0.52), 0.038, 0.038, "aw_int_slate_frame", bucket="mech")
        for px in (-7.90, -6.10, -4.25):
            b.beam((px, -3.32, DECK1_Z), (px, -3.32, DECK1_Z + 1.04), 0.055, 0.055, "aw_int_slate_frame", bucket="mech")

        for sy in (-1.0, +1.0):
            b.chamfer_box((-5.0, sy * 3.80, DECK0_Z - 0.10), (26.0, 3.80, 0.20), cut=0.03, mat="aw_deck_titanium_plate", bucket="plate")

        # Aft Cargo & EVA Airlock Bay Outfitting (`aft_airlock_cargo_bay`, X in [-22.5..-14.5], Y in [-4.4..+4.4], Z = 0..4.0!)
        # Bolted ore cargo pallets, mining crates & pressurized EVA suit lockers flanking the central haul lane!
        for cx_p in (-20.4, -17.6):
            # Port & Starboard heavy ore-crate stacks on bolted pallet frames (central Y in [-2.2..+2.2] 100% open!)
            b.chamfer_box((cx_p, +3.35, 0.58), (1.95, 1.35, 1.12), cut=0.08, mat="aw_hull_naval_slate", bucket="heavy")
            b.chamfer_box((cx_p, +3.35, 1.48), (1.45, 1.05, 0.68), cut=0.06, mat="aw_hull_battleship_grey", bucket="plate")
            b.box((cx_p, +2.66, 0.58), (1.60, 0.04, 0.12), "aw_accent_warning_ochre", bucket="fine")
            b.chamfer_box((cx_p, -3.35, 0.58), (1.95, 1.35, 1.12), cut=0.08, mat="aw_hull_tactical_charcoal", bucket="heavy")
            b.box((cx_p, -2.66, 0.58), (1.60, 0.04, 0.12), "aw_accent_champagne_bronze", bucket="fine")
        # Aft Airlock EVA Suit & Mining Hardsuit Lockers near ramp entry
        for lx_e in (-21.8, -15.6):
            for sy_e in (-1.0, +1.0):
                b.chamfer_box((lx_e, sy_e * 3.85, 1.18), (0.85, 0.68, 2.34), cut=0.04, mat="aw_int_slate_frame", bucket="heavy")
                b.box((lx_e, sy_e * 3.49, 2.05), (0.55, 0.03, 0.10), "aw_emi_cyan_holo", bucket="raw")

        # Deck 0 Port-Side Ore-Assay Workbench & Tool Wall (`ore_engineering_hall` port flank density!)
        b.chamfer_box((-1.60, +4.45, 0.52), (3.60, 1.05, 1.04), cut=0.05, mat="aw_int_slate_frame", bucket="heavy")
        b.chamfer_box((-1.60, +4.45, 1.06), (3.70, 1.12, 0.06), cut=0.02, mat="aw_titanium_bare", bucket="plate")
        b.chamfer_box((-1.60, +4.88, 1.88), (3.40, 0.16, 0.85), cut=0.03, mat="aw_hull_tactical_charcoal", bucket="mech")
        b.box((-1.60, +4.78, 1.88), (2.60, 0.03, 0.42), "aw_emi_cyan_holo", bucket="raw")

        # Deck 1 Crew Galley & Hab Center Dining Table, Benches & Crew Footlockers (`crew_galley_hab`, Z = 4.20 m!)
        for tx_h in (-5.60, -1.60):
            b.chamfer_box((tx_h, +0.90, DECK1_Z + 0.78), (2.20, 1.10, 0.08), cut=0.05, mat="aw_table_composite", bucket="plate")
            b.box((tx_h, +0.90, DECK1_Z + 0.39), (1.50, 0.32, 0.74), "aw_int_slate_frame", bucket="heavy")
            for sy_hb in (-0.88, +0.88):
                b.chamfer_box((tx_h, +0.90 + sy_hb, DECK1_Z + 0.46), (2.05, 0.42, 0.08), cut=0.02, mat="aw_leather_navy", bucket="plate")
        for lx_h in (-7.20, -5.80, -1.60):
            b.chamfer_box((lx_h, +4.35, DECK1_Z + 1.15), (1.05, 0.65, 2.28), cut=0.04, mat="aw_int_pearl_panel", bucket="plate")
            b.box((lx_h, +4.01, DECK1_Z + 1.98), (0.65, 0.03, 0.08), "aw_accent_champagne_bronze", bucket="fine")

        b.chamfer_box((-14.45, -3.55, +1.95), (0.36, 4.10, 4.00), cut=0.04, mat="aw_int_slate_frame", bucket="heavy")
        b.chamfer_box((-14.45, +3.55, +1.95), (0.36, 4.10, 4.00), cut=0.04, mat="aw_int_slate_frame", bucket="heavy")
        b.chamfer_box((-8.35, 0.0, DECK1_Z + 0.55), (0.28, 10.6, 1.10), cut=0.04, mat="aw_int_slate_frame", bucket="heavy")
        b.box((-8.35, 0.0, DECK1_Z + 2.05), (0.08, 9.40, 1.90), "aw_glass_clear", bucket="raw")

        b.chamfer_box((+8.45, BRIDGE_CY + 1.85, DECK1_Z + 1.70), (7.20, 0.28, 3.40), cut=0.04, mat="aw_int_slate_frame", bucket="heavy")
        b.chamfer_box((+8.45, BRIDGE_CY - 1.85, DECK1_Z + 1.70), (7.20, 0.28, 3.40), cut=0.04, mat="aw_int_slate_frame", bucket="heavy")

        # PHYSICALIZED MULTI-DECK SHIP ELEVATOR SHAFT (`foundry_main_lift`, Z = 0.0 .. +7.6 m!)
        shaft_h = 7.60
        for dx_c in (-1.32, +1.32):
            for dy_c in (-1.32, +1.32):
                b.chamfer_box((ex + dx_c, ey + dy_c, shaft_h * 0.5), (0.22, 0.22, shaft_h), cut=0.03,
                              mat="aw_hull_tactical_charcoal", bucket="heavy")
        b.chamfer_box((ex, ey + 1.38, shaft_h * 0.5), (2.78, 0.16, shaft_h), cut=0.03, mat="aw_int_slate_frame", bucket="heavy")
        for dx_s in (-1.38, +1.38):
            b.chamfer_box((ex + dx_s, ey, shaft_h * 0.5), (0.16, 2.74, shaft_h), cut=0.03, mat="aw_int_slate_frame", bucket="heavy")
            b.beam((ex + dx_s * 0.90, ey, 0.0), (ex + dx_s * 0.90, ey, shaft_h), 0.10, 0.12, "aw_titanium_bare", bucket="mech")
            b.cylinder((ex + dx_s * 0.86, ey + 0.55, shaft_h * 0.5), 0.032, shaft_h, "aw_chrome_rod", segs=12, bucket="smooth")

        for _fl_idx, fz in ((0, DECK0_Z), (1, DECK1_Z)):
            b.chamfer_box((ex, ey - 1.36, fz + 3.05), (2.82, 0.26, 0.52), cut=0.04, mat="aw_hull_battleship_grey", bucket="heavy")
            b.box((ex, ey - 1.50, fz + 2.95), (1.85, 0.04, 0.12), "aw_emi_cyan_holo", bucket="raw")
            # Illuminated Floor Call Panel at exact Track E2 height `z + 1.38 m`!
            b.chamfer_box((ex + 0.95, ey - 1.48, fz + 1.38), (0.34, 0.10, 0.54), cut=0.03, mat="aw_hull_tactical_charcoal", bucket="mech")
            b.box((ex + 0.95, ey - 1.54, fz + 1.46), (0.20, 0.03, 0.18), "aw_emi_cyan_holo", bucket="raw")
            b.box((ex + 0.95, ey - 1.54, fz + 1.28), (0.14, 0.03, 0.08), "aw_emi_amber_warn", bucket="raw")

        # Detailed Industrial Elevator Cab (`2.4 m x 2.4 m x 2.8 m`) parked cleanly at Deck 0 (`Z = 0.0`)
        cz = DECK0_Z
        b.chamfer_box((ex, ey, cz + 0.06), (2.34, 2.34, 0.12), cut=0.04, mat="aw_deck_grate", bucket="plate")
        b.chamfer_box((ex, ey, cz + 2.74), (2.34, 2.34, 0.14), cut=0.04, mat="aw_hull_battleship_grey", bucket="plate")
        b.box((ex, ey, cz + 2.65), (1.60, 1.60, 0.04), "aw_emi_warm_cove", bucket="raw")
        b.chamfer_box((ex, ey + 1.12, cz + 1.40), (2.28, 0.10, 2.60), cut=0.02, mat="aw_int_pearl_panel", bucket="plate")
        for dx_w in (-1.12, +1.12):
            b.chamfer_box((ex + dx_w, ey, cz + 1.40), (0.10, 2.24, 2.60), cut=0.02, mat="aw_int_pearl_panel", bucket="plate")
            b.beam((ex + dx_w * 0.88, ey - 0.85, cz + 1.02), (ex + dx_w * 0.88, ey + 0.85, cz + 1.02),
                   0.05, 0.05, "aw_accent_champagne_bronze", bucket="mech")
        b.chamfer_box((ex + 0.96, ey - 0.82, cz + 1.32), (0.12, 0.36, 0.56), cut=0.02, mat="aw_hull_tactical_charcoal", bucket="mech")
        b.box((ex + 0.89, ey - 0.82, cz + 1.40), (0.02, 0.22, 0.24), "aw_emi_cyan_holo", bucket="raw")

    # -----------------------------------------------------------------------
    # 5. SPLIT MOVING PARTS & WALKABLE 2-DECK + ELEVATOR COLLISION (`foundry_v7_c.glb`)
    # -----------------------------------------------------------------------
    def _build_foundry_v7_split_hull_parts(
        partitioner: V7PartPartitioner,
        aw_mats: dict[str, bpy.types.Material],
    ) -> None:
        """Builds Foundry V7's articulated aft cargo ramp + twin telescopic pistons (`+X` forward)."""
        uv_proj = lambda mesh_data: project_herringbone_torus_uvs(mesh_data, uv_per_meter=0.38, cylindrical_wrap=False)

        rb = FoundryV7Builder("foundry_v7_aft_cargo_ramp")
        _build_foundry_v7_ramp_geometry(rb)
        partitioner.add_builder("aft_cargo_ramp", rb, aw_mats, uv_proj_fn=uv_proj)

        for sy, pname in ((+1.0, "ramp_piston_port"), (-1.0, "ramp_piston_stbd")):
            plen = piston_length_m((-22.40, sy * 2.65, +2.65), (-26.90, sy * 2.62, -1.75))
            pb = FoundryV7Builder(f"foundry_v7_{pname}")
            _build_foundry_v7_piston_x(pb, plen, barrel_r=0.125)
            partitioner.add_builder(pname, pb, aw_mats)

    def _build_foundry_v7_ramp_collision_mesh(aw_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        """Walkable moving collision proxy for Foundry V7's aft cargo ramp (`foundry_v7_aft_cargo_ramp_c.glb`)."""
        cb = FoundryV7Builder("foundry_v7_aft_cargo_ramp_collision")
        ramp_len = math.hypot(7.90, 3.80)
        ramp_pitch = math.atan2(3.80, 7.90)
        cb.box((-26.45, 0.0, -1.96), (ramp_len, 5.25, 0.26), "aw_armor_carbon", bucket="raw", rot=(0.0, -ramp_pitch, 0.0))
        return cb.finish(aw_mats)

    def _build_foundry_v7_collision_mesh(
        aw_mats: dict[str, bpy.types.Material],
        *,
        include_moving_parts: bool = True,
    ) -> bpy.types.Object:
        """Watertight walkable 2-deck + open elevator shaft + exterior collision proxy (`foundry_v7_c.glb`)."""
        cb = FoundryV7Builder("foundry_v7_collision")
        ex, ey = ELEVATOR_SHAFT_BL_XY
        cb.box((-7.5, 0.0, -0.18), (31.0, 11.8, 0.36), "aw_armor_carbon", bucket="raw")
        if include_moving_parts:
            ramp_len = math.hypot(7.90, 3.80)
            ramp_pitch = math.atan2(3.80, 7.90)
            cb.box((-26.45, 0.0, -1.96), (ramp_len, 5.25, 0.26), "aw_armor_carbon", bucket="raw", rot=(0.0, -ramp_pitch, 0.0))
        # Deck 1 floor slab SPLIT around open elevator shaft (`X in [+0.1, +2.9], Y in [+1.8, +4.6]`)
        # AND open backup stairwell cutout (`X in [-7.9, -4.3], Y in [-4.85, -3.35]`)!
        cb.box((-6.10, +1.20, DECK1_Z - 0.14), (4.60, 9.00, 0.28), "aw_armor_carbon", bucket="raw")
        cb.box((-6.10, -5.28, DECK1_Z - 0.14), (4.60, 0.85, 0.28), "aw_armor_carbon", bucket="raw")
        cb.box((-1.85, 0.0,   DECK1_Z - 0.14), (3.90, 11.4, 0.28), "aw_armor_carbon", bucket="raw")
        cb.box((+7.45, 0.0,   DECK1_Z - 0.14), (9.10, 11.4, 0.28), "aw_armor_carbon", bucket="raw")
        cb.box((+1.50, -1.95, DECK1_Z - 0.14), (2.82, 7.50, 0.28), "aw_armor_carbon", bucket="raw")
        cb.box((+1.50, +5.15, DECK1_Z - 0.14), (2.82, 1.10, 0.28), "aw_armor_carbon", bucket="raw")
        stair_len = math.hypot(3.40, DECK1_Z)
        stair_pitch = math.atan2(DECK1_Z, 3.40)
        cb.box((-6.00, -4.10, DECK1_Z * 0.5 - 0.10), (stair_len, 1.35, 0.22), "aw_armor_carbon", bucket="raw",
               rot=(0.0, -stair_pitch, 0.0))
        cb.box((+18.2, BRIDGE_CY, DECK1_Z - 0.14), (12.8, 9.4, 0.28), "aw_armor_carbon", bucket="raw")
        cb.box((+18.2, BRIDGE_CY, +7.95), (12.8, 9.4, 0.85), "aw_armor_carbon", bucket="raw")
        cb.box((-4.0, 0.0, +9.10), (38.0, 16.4, 1.80), "aw_armor_carbon", bucket="raw")
        for sy in (-1.0, +1.0):
            cb.box((-4.0, sy * 7.25, +4.20), (38.0, 2.80, 8.80), "aw_armor_carbon", bucket="raw")
            cb.box((-24.9, sy * 14.85, +4.40), (9.6, 4.6, 4.3), "aw_armor_carbon", bucket="raw")
            cb.box((-5.5,  sy * 15.05, +3.70), (7.8, 4.2, 3.6), "aw_armor_carbon", bucket="raw")
            cb.box((-3.0,  sy * 5.75,  -1.15), (22.0, 3.5, 3.4), "aw_armor_carbon", bucket="raw")
        cb.box((+25.4, -6.50, +1.95), (20.2, 3.4, 3.1), "aw_armor_carbon", bucket="raw")
        cb.box((+23.8, +6.50, +1.85), (18.6, 3.5, 3.0), "aw_armor_carbon", bucket="raw")
        cb.box((ex, ey + 1.40, 3.80), (2.80, 0.20, 7.60), "aw_armor_carbon", bucket="raw")
        cb.box((ex - 1.40, ey, 3.80), (0.20, 2.80, 7.60), "aw_armor_carbon", bucket="raw")
        cb.box((ex + 1.40, ey, 3.80), (0.20, 2.80, 7.60), "aw_armor_carbon", bucket="raw")
        if include_moving_parts:
            for lx in (+10.50, -16.50):
                for sy in (-1.0, +1.0):
                    cb.box((lx, sy * 10.20, (GROUND_Z + 0.4) * 0.5), (2.4, 2.4, abs(GROUND_Z) + 0.4), "aw_armor_carbon", bucket="raw")
        return cb.finish(aw_mats)

    # -----------------------------------------------------------------------
    # 6. KIT CACHES & MASTER ASSEMBLY
    # -----------------------------------------------------------------------
    def _get_aw_mesh(part_id: str, aw_mats: dict[str, bpy.types.Material], cache: dict[str, bpy.types.Mesh]) -> bpy.types.Mesh:
        key = f"fnd7_aw__{part_id}"
        m = cache.get(key)
        if m is not None:
            return m
        obj, _sockets = build_aw_part(part_id, mats=aw_mats, livery="standard")
        mesh = obj.data
        mesh.name = key
        mesh.use_fake_user = True
        bpy.data.objects.remove(obj, do_unlink=True)
        cache[key] = mesh
        return mesh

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

    def _ground_object_z(obj: bpy.types.Object, target_z: float) -> None:
        bpy.context.view_layer.update()
        corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        min_z = min(v.z for v in corners)
        obj.location.z += target_z - min_z

    def build_foundry_v7_scene(
        scene: bpy.types.Scene,
        kit_cache: dict[str, bpy.types.Mesh] | None = None,
        export_glb: bool = True,
        export_kit: bool = False,
        out_dir: str = FOUNDRY_V7_OUT_DIR,
        split_parts: bool = False,
    ) -> tuple[list[bpy.types.Object], dict[str, Any]]:
        """Assembles Foundry V7 (Aurelian 66.3 m 2-deck heavy mining leviathan + 8 bespoke auv7_fnd_* parts).

        When ``split_parts=True`` (opt-in Phase A Track A1), the 4 splayed hydraulic landing legs,
        aft cargo ramp (+ walkable collider), and twin telescopic ramp pistons are partitioned into
        ``parts/foundry_v7_<part>.glb`` with zero triangle loss while default ``split_parts=False``
        remains 100% backwards-compatible monolithic.
        """
        os.makedirs(out_dir, exist_ok=True)
        aw_mats, kit_mats = build_foundry_v7_materials(out_dir)
        if kit_cache is None:
            kit_cache = {}

        if export_kit:
            _man, exported_meshes = build_and_export_varda_aurelian_heavy_v7_bespoke_kit(
                out_dir=VARDA_AURELIAN_HEAVY_V7_EXT_OUT_DIR,
                mats=kit_mats,
                keep_meshes=True,
                only_prefix="auv7_",
            )
            kit_cache.update(exported_meshes)

        partitioner: V7PartPartitioner | None = (
            V7PartPartitioner(build_foundry_v7_articulation_plan(), out_dir) if split_parts else None
        )
        objs: list[bpy.types.Object] = []
        used_aw_parts: set[str] = set()

        # 1. Sculpted Heavy Mining Vessel Hull + Open Vertical Elevator Shaft + 4K Herringbone-Torus UVs
        b = FoundryV7Builder("foundry_v7_hull_exterior")
        _build_ore_processing_spine_and_carapace(b)
        _build_mining_bridge_and_gantry_well(b)
        _build_keel_pylons_and_aft_ramp(b, include_moving_parts=not split_parts)
        _build_decks_and_physicalized_elevator(b)
        hull_obj = b.finish(aw_mats)
        project_herringbone_torus_uvs(hull_obj.data, uv_per_meter=0.38, cylindrical_wrap=False)
        objs.append(hull_obj)

        if partitioner is not None:
            _build_foundry_v7_split_hull_parts(partitioner, aw_mats)

        # 2. Place All 26 Hull-Conformed Bespoke `auv7_fnd_*` Exterior Assemblies (ZERO generic stamps!)
        _leg_bucket_map = {
            "landing_leg_fore_port": "gear_fore_port",
            "landing_leg_fore_stbd": "gear_fore_stbd",
            "landing_leg_aft_port": "gear_aft_port",
            "landing_leg_aft_stbd": "gear_aft_stbd",
        }
        for spec in FOUNDRY_V7_BESPOKE_PLACEMENTS:
            mesh = get_varda_aurelian_heavy_bespoke_part_mesh(spec["part_id"], kit_mats, kit_cache, prefix="fnd7")
            ob = _spawn(
                scene, mesh, f"fnd7_bespoke_{spec['name']}",
                tuple(spec["pos"]), tuple(spec["rot_deg"]), tuple(spec["scale"]),
            )
            if spec["part_id"] == "auv7_fnd_hydraulic_landing_leg_strut":
                _ground_object_z(ob, GROUND_Z)
            leg_bucket = _leg_bucket_map.get(spec["name"])
            if partitioner is not None and leg_bucket is not None:
                partitioner.add_object(leg_bucket, ob)
            else:
                objs.append(ob)

        def _build_ty_to_aw_mats(mats_aw: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Material]:
            mapping = {
                "ty_hull_ceramic_white": "aw_hull_pearl_titanium",
                "ty_hull_gunmetal": "aw_hull_naval_slate",
                "ty_hull_slate": "aw_hull_battleship_grey",
                "ty_hull_accent_amber": "aw_accent_champagne_bronze",
                "ty_hull_accent_crimson": "aw_accent_crimson",
                "ty_armor_carbon": "aw_armor_carbon",
                "ty_titanium_bare": "aw_titanium_bare",
                "ty_titanium_heatblued": "aw_titanium_heatblued",
                "ty_chrome_rod": "aw_chrome_rod",
                "ty_copper_coil": "aw_copper_coil",
                "ty_brass_fitting": "aw_accent_champagne_bronze",
                "ty_int_wall_light": "aw_int_pearl_panel",
                "ty_int_wall_mid": "aw_int_slate_frame",
                "ty_int_frame_dark": "aw_int_charcoal_trim",
                "ty_floor_deck_tile": "aw_deck_titanium_plate",
                "ty_floor_grate": "aw_deck_grate",
                "ty_pipe_power_amber": "aw_pipe_power_amber",
                "ty_pipe_coolant_cyan": "aw_pipe_coolant_cyan",
                "ty_pipe_fuel_red": "aw_pipe_fuel_red",
                "ty_hose_rubber": "aw_hose_rubber",
                "ty_fabric_seat": "aw_leather_navy",
                "ty_fabric_bunk": "aw_fabric_bedding",
                "ty_hazard_yellow": "aw_accent_warning_ochre",
                "ty_canopy_glass": "aw_bridge_glass_smoked",
                "ty_glass_clear": "aw_glass_clear",
                "ty_emi_cyan": "aw_emi_cyan_holo",
                "ty_emi_amber": "aw_emi_amber_warn",
                "ty_emi_warm": "aw_emi_warm_cove",
                "ty_emi_red": "aw_emi_crimson",
                "ty_emi_green": "aw_emi_emerald",
                "ty_emi_ion_blue": "aw_emi_ion_cobalt",
                "ty_emi_radiator_cherry": "aw_emi_radiator_cherry",
                "ty_ui_mfd": "aw_ui_mfd",
                "ty_decal_stencil": "aw_decal_stencil",
            }
            fallback = mats_aw["aw_int_slate_frame"]
            return {slot: mats_aw.get(mapping.get(slot, ""), fallback) for slot in TY_SLOTS}

        ty_aw_mats = _build_ty_to_aw_mats(aw_mats)

        def place_ty(
            pid: str,
            name: str,
            pos: tuple[float, float, float],
            rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
            scale: float | tuple[float, float, float] = 1.0,
        ) -> bpy.types.Object:
            key = f"fnd7_ty__{pid}"
            mesh = kit_cache.get(key)
            if mesh is None:
                obj_tmp, _sockets = build_ty_part(pid, mats=ty_aw_mats, livery="standard")
                mesh = obj_tmp.data
                mesh.name = key
                mesh.use_fake_user = True
                bpy.data.objects.remove(obj_tmp, do_unlink=True)
                kit_cache[key] = mesh
            ob = _spawn(scene, mesh, f"fnd7_{name}", pos, rot_deg, scale)
            objs.append(ob)
            return ob

        def place_aw(
            pid: str,
            name: str,
            pos: tuple[float, float, float],
            rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
            scale: float | tuple[float, float, float] = 1.0,
        ) -> bpy.types.Object:
            used_aw_parts.add(pid)
            mesh = _get_aw_mesh(pid, aw_mats, kit_cache)
            ob = _spawn(scene, mesh, f"fnd7_{name}", pos, rot_deg, scale)
            objs.append(ob)
            return ob

        # 3. Core Aurelian Survey Mast, Point-Defense CIWS & Flank Umbilical/Escape Pods
        place_aw("aw_ext_conning_tower_radar_mast",  "ore_survey_mast",  (-12.80,  0.00, +10.95), (0, 0, 0),   0.78)
        if not split_parts:
            # Guard baked static CIWS turrets when split_parts=True so articulated
            # `SM_foundry_v7_turret_{dorsal_mining_defense_ciws,stbd_prow_point_defense}_{base,guns}` mount without clipping.
            place_aw("aw_ext_ciws_point_defense_turret", "dorsal_ciws",      (-2.40,   0.00, +10.22), (0, 0, 0),   0.96)
            place_aw("aw_ext_ciws_point_defense_turret", "stbd_prow_ciws",   (+13.50, -5.80, +7.86),  (0, 0, 0),   0.94)
        place_aw("aw_ext_naval_docking_umbilical",   "port_dock_collar", (-14.50, +9.15, +5.10),  (-90, 0, 0), 0.92)
        place_aw("aw_ext_escape_pod_launch_bank",    "stbd_escape_pods", (-14.50, -9.05, +5.10),  (0, 0, 180), 0.96)

        # 4. Deck 1 (Z = +4.20 m): Cantilevered Panoramic Mining Bridge, Crew Hab & Bridge Corridor
        for bx in (+14.4, +18.4, +21.6):
            place_aw("aw_int_naval_deck_grate_4m",    f"bridge_deck_{bx:+.1f}", (bx, BRIDGE_CY, DECK1_Z))
            place_aw("aw_int_vaulted_ceiling_bay_4m", f"bridge_ceil_{bx:+.1f}", (bx, BRIDGE_CY, DECK1_Z))
        # Canonical seated pilot chair + HOTAS pedestal (scale=1.00, rake=16 deg, HOTAS +0.30 m fwd) behind naval helm wrap
        place_ty("ty_cockpit_pilot_seat",         "pilot_seat",          BRIDGE_SEAT_POS,                    (0, 0, -90),  1.00)
        place_ty("ty_cockpit_hotas_and_throttle", "pilot_hotas",         (+21.10, BRIDGE_CY,        DECK1_Z), (0, 0, -90), 1.00)
        place_aw("aw_bridge_helm_station_wrap",   "bridge_helm_wrap",    (+21.65, BRIDGE_CY,        DECK1_Z), (0, 0, -90), 1.00)
        place_aw("aw_bridge_fleet_holo_table",    "bridge_ore_holo",     (+17.85, BRIDGE_CY,        DECK1_Z), (0, 0, -90))
        place_aw("aw_bridge_captains_throne",     "bridge_foreman",      (+15.20, BRIDGE_CY + 0.90, DECK1_Z), (0, 0, -90))
        place_aw("aw_bridge_cic_weapons_console", "bridge_laser_cic",    (+19.40, BRIDGE_CY - 2.65, DECK1_Z), (0, 0, -58))
        place_aw("aw_bridge_cic_weapons_console", "bridge_mandible_cic", (+19.40, BRIDGE_CY + 2.65, DECK1_Z), (0, 0, -122))
        place_aw("aw_bridge_overhead_status_bar", "bridge_status_bar",   (+20.60, BRIDGE_CY,        DECK1_Z + 2.84), (0, 0, -90))
        place_aw("aw_sys_cic_server_bank_s3",     "bay_avionics_s3",     (+13.20, BRIDGE_CY + 3.45, DECK1_Z), (0, 0, -90))

        for hx in (-5.5, -1.5, +2.5):
            place_aw("aw_int_naval_deck_grate_4m",    f"hab_floor_{hx:+.1f}", (hx, -0.60, DECK1_Z))
            place_aw("aw_int_vaulted_ceiling_bay_4m", f"hab_ceil_{hx:+.1f}",  (hx, -0.60, DECK1_Z))
        place_aw("aw_int_officers_mess_lounge_4m", "crew_galley_lounge", (-1.80, -3.55, DECK1_Z), (0, 0, 180))
        place_aw("aw_int_captains_ready_room_4m",  "crew_hab_quarters",  (+2.40, -3.55, DECK1_Z), (0, 0, 180))
        place_aw("aw_int_naval_corridor_wall_4m",  "hab_wall_port_aft",  (-6.20, +4.72, DECK1_Z), (0, 0, 0))
        place_aw("aw_int_naval_corridor_wall_4m",  "hab_wall_port_mid",  (-1.80, +4.72, DECK1_Z), (0, 0, 0))
        place_aw("aw_int_naval_corridor_wall_4m",  "hab_wall_stbd_aft",  (-6.00, -4.72, DECK1_Z), (0, 0, 180))
        place_aw("aw_sys_capital_conduit_trunk_4m","hab_trunk_port",     (-4.20, +4.55, DECK1_Z + 2.75), (0, 0, 0))
        place_aw("aw_sys_breaker_switchboard_s3",  "hab_switchboard",    (-6.60, +4.25, DECK1_Z), (0, 0, 0))
        place_aw("aw_sys_life_support_plant_s3",   "bay_life_support_s3",(-3.80, +4.25, DECK1_Z), (0, 0, 0))

        for cx in (+6.5, +10.0):
            place_aw("aw_int_naval_deck_grate_4m",    f"bcorr_floor_{cx:+.1f}", (cx, BRIDGE_CY, DECK1_Z))
            place_aw("aw_int_vaulted_ceiling_bay_4m", f"bcorr_ceil_{cx:+.1f}",  (cx, BRIDGE_CY, DECK1_Z))
        place_aw("aw_int_armored_blast_bulkhead_4m", "door_hab_corridor", (+4.85,  BRIDGE_CY, DECK1_Z))
        place_aw("aw_int_armored_blast_bulkhead_4m", "door_bridge_entry", (+12.05, BRIDGE_CY, DECK1_Z))
        place_aw("aw_sys_breaker_switchboard_s3",    "corr_switchboard",  (+8.20,  BRIDGE_CY - 1.55, DECK1_Z), (0, 0, 180))

        # 5. Deck 0 (Z = 0.00 m): Aft Airlock Cargo Bay, Ore-Processing Engineering Hall & All S2/S3 Bays
        for ax in (-20.5, -16.5):
            place_aw("aw_int_vaulted_ceiling_bay_4m", f"cargo_ceil_{ax:+.1f}",   (ax, 0.0,   DECK0_Z))
            place_aw("aw_int_naval_corridor_wall_4m", f"cargo_wall_p_{ax:+.1f}", (ax, +4.35, DECK0_Z), (0, 0, 0))
            place_aw("aw_int_naval_corridor_wall_4m", f"cargo_wall_s_{ax:+.1f}", (ax, -4.35, DECK0_Z), (0, 0, 180))
        place_aw("aw_sys_capital_conduit_trunk_4m", "cargo_trunk_p",   (-18.5, +4.20, +3.18), (0, 0, 0))
        place_aw("aw_sys_capital_conduit_trunk_4m", "cargo_trunk_s",   (-18.5, -4.20, +3.18), (0, 0, 180))
        place_aw("aw_sys_breaker_switchboard_s3",   "cargo_airlock_sb",(-16.2, -3.95, DECK0_Z), (0, 0, 180))

        for ex in (-18.5, -14.5, -10.5, -6.5, -2.5, +1.5, +5.0):
            place_aw("aw_int_naval_deck_grate_4m", f"d0_floor_{ex:+.1f}", (ex, 0.0, DECK0_Z))
        place_aw("aw_int_armored_blast_bulkhead_4m", "door_eng_airlock", (-14.45, 0.0, DECK0_Z))
        place_aw("aw_sys_reactor_cathedral_s3",      "bay_reactor_s3",   (-11.40, +0.35, DECK0_Z), (0, 0, 18))
        place_aw("aw_sys_jump_drive_cathedral_s3",   "bay_jump_drive_s3",(-11.80, -3.55, DECK0_Z), (0, 0, +62))
        place_aw("aw_sys_engine_control_console",    "eng_ctrl_console", (-6.40,  +1.25, DECK0_Z), (0, 0, +114))
        place_aw("aw_sys_shield_array_s3",           "bay_shield_s3",    (-4.20, -4.95, DECK0_Z), (0, 0, 180))
        place_aw("aw_sys_cryo_chiller_bank_s3",      "bay_cooler_s3",    (-1.20, -4.95, DECK0_Z), (0, 0, 180))
        place_aw("aw_sys_turret_capacitor_s3",       "bay_capacitor_s3", (+1.80, -4.95, DECK0_Z), (0, 0, 180))
        place_aw("aw_sys_breaker_switchboard_s3",    "bay_mining_laser", (+4.80, -4.85, DECK0_Z), (0, 0, 180))
        place_aw("aw_sys_cryo_chiller_bank_s3",      "bay_fuel_tank_s3", (-5.40, +4.95, DECK0_Z), (0, 0, 0))
        for tx in (-4.0, 0.0, +4.0):
            place_aw("aw_sys_capital_conduit_trunk_4m", f"eng_trunk_s_{tx:+.0f}", (tx, -5.25, +3.18), (0, 0, 180))
            place_aw("aw_sys_capital_conduit_trunk_4m", f"eng_trunk_p_{tx:+.0f}", (tx, +5.25, +3.18), (0, 0, 0))
        for wx in (-9.5, -1.5, +4.5):
            place_aw("aw_int_naval_corridor_wall_4m", f"eng_wall_p_{wx:+.1f}", (wx, +5.35, DECK0_Z), (0, 0, 0))
        place_aw("aw_int_double_deck_stairwell_4m", "eng_backup_stair", (-6.00, -4.10, DECK0_Z), (0, 0, 0),
                 (1.0, 1.0, DECK1_Z / 3.20))

        # 6. Strict Zero-Clearcoat & 3D BVH Mining Bridge Sightline Audits (100% clear!)
        audit_objs = objs + (partitioner.all_part_objects() if partitioner is not None else [])
        bpy.context.view_layer.update()
        cc_audit = enforce_and_audit_zero_clearcoat_objs(audit_objs)
        sight_audit = audit_cockpit_sightline(
            audit_objs,
            BRIDGE_EYE_POS,
            yaw_range_deg=(-24.0, +24.0),
            pitch_range_deg=(-6.0, +14.0),
            ignore_mat_substrings=("bridge_glass", "glass_clear", "canopy", "emi_"),
            max_dist=50.0,
        )

        if not cc_audit["zero_clearcoat_pass"]:
            raise RuntimeError(f"Foundry V7 clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")
        if not sight_audit["center_cone_clear"] or float(sight_audit["clear_pct"]) < 95.0:
            raise RuntimeError(
                f"Foundry V7 bridge BVH sightline FAILED: clear_pct={sight_audit['clear_pct']}% "
                f"center={sight_audit['center_cone_clear']} blocked={sight_audit['center_blocked']}"
            )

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

        glb_path = os.path.join(out_dir, "foundry_v7_hull_static.glb" if split_parts else "foundry_v7.glb")
        col_glb_path = os.path.join(out_dir, "foundry_v7_c.glb")
        glb_info: dict[str, Any] = {}
        col_glb_info: dict[str, Any] = {}
        articulation_export: dict[str, Any] | None = None

        if export_glb:
            if partitioner is None:
                export_objs_glb(objs, glb_path)
                glb_info = inspect_glb_materials(glb_path)

            col_obj = _build_foundry_v7_collision_mesh(aw_mats, include_moving_parts=not split_parts)
            ramp_col_obj = _build_foundry_v7_ramp_collision_mesh(aw_mats) if partitioner is not None else None
            try:
                export_objs_glb([col_obj], col_glb_path)
                col_glb_info = inspect_glb_materials(col_glb_path)
                col_glb_info["valid_collision_mesh"] = True
                if partitioner is not None:
                    if ramp_col_obj is not None:
                        partitioner.add_collider_object("aft_cargo_ramp", ramp_col_obj)
                    articulation_export = partitioner.export_all(objs, expected_total_tris=total_tris)
                    glb_info = articulation_export.get("static_hull_glb_info") or {}
            finally:
                for tmp_col in (col_obj, ramp_col_obj):
                    if tmp_col is None:
                        continue
                    me_c = tmp_col.data
                    bpy.data.objects.remove(tmp_col, do_unlink=True)
                    if me_c is not None and me_c.users == 0:
                        bpy.data.meshes.remove(me_c)

        report = build_foundry_v7_report_dict(
            total_tris=total_tris,
            object_count=len(audit_objs),
            used_aw_parts=sorted(used_aw_parts),
            cc_audit=cc_audit,
            sight_audit=sight_audit,
            all_mat_names=sorted(all_mat_names),
            glb_info=glb_info,
            col_glb_info=col_glb_info,
            bmin=(bmin[0], bmin[1], bmin[2]),
            bmax=(bmax[0], bmax[1], bmax[2]),
            articulation_export=articulation_export,
        )

        if export_glb:
            rep_path = os.path.join(out_dir, "foundry_v7_report.json")
            with open(rep_path, "w", encoding="utf-8") as fh:
                json.dump(report, fh, indent=2)
            print(
                f"[build_foundry_v7] EXPORTED {glb_path} + foundry_v7_c.glb | {total_tris:,d} tris | "
                f"split_parts={split_parts} | {len(FOUNDRY_V7_BESPOKE_PLACEMENTS)} bespoke auv7_fnd_* parts | "
                f"L={report['length']}m W={report['width']}m H={report['height']}m | "
                f"elevators={len(report['elevators'])} | "
                f"clearcoat_pass={cc_audit['zero_clearcoat_pass']} | "
                f"bridge_clear={sight_audit['clear_pct']}% (center={sight_audit['center_cone_clear']})",
                flush=True,
            )

        return audit_objs, report

    # -----------------------------------------------------------------------
    # 7. 6-ANGLE BRUTAL VISUAL INSPECTION STUDIO (< 240 KB EACH + 6-UP SHEET!)
    # -----------------------------------------------------------------------
    def _add_foundry_v7_interior_lights(scene: bpy.types.Scene) -> None:
        add_v7_area(scene, "F7_BridgeKey1", (+16.5, BRIDGE_CY - 1.0, DECK1_Z + 2.95),
                    (+19.5, BRIDGE_CY, DECK1_Z + 1.0), 460.0, (1.0, 0.92, 0.80), 3.0, 1.8, hide_glossy=True)
        add_v7_area(scene, "F7_BridgeKey2", (+20.5, BRIDGE_CY, DECK1_Z + 2.88),
                    (+21.5, BRIDGE_CY, DECK1_Z + 1.0), 340.0, (0.94, 0.97, 1.0), 2.8, 1.5, hide_glossy=True)
        add_v7_point(scene, "F7_HoloCyan",  (+17.85, BRIDGE_CY, DECK1_Z + 1.48), 240.0, (0.14, 0.84, 1.0), 0.45, hide_glossy=True)
        for lx in (-4.0, +0.5, +7.5):
            add_v7_area(scene, f"F7_D1Top_{lx:+.1f}", (lx, 0.0 if lx < 4 else BRIDGE_CY, DECK1_Z + 2.95),
                        (lx, 0.0 if lx < 4 else BRIDGE_CY, DECK1_Z), 280.0, (1.0, 0.92, 0.80), 2.4, 1.2, hide_glossy=True)
        add_v7_area(scene, "F7_EngTop1", (-5.5, 0.0, +3.75), (-5.5, 0.0, +0.5), 1150.0, (0.95, 0.96, 1.0), 5.0, 3.2, hide_glossy=True)
        add_v7_area(scene, "F7_EngTop2", (+1.5, -1.2, +3.75), (+1.5, -2.5, +1.0), 920.0, (1.0, 0.93, 0.82), 4.6, 2.8, hide_glossy=True)
        add_v7_area(scene, "F7_ReactHi", (-11.0, 0.0, +6.60), (-11.0, 0.0, +2.0), 1550.0, (1.0, 0.90, 0.76), 4.5, 3.2, hide_glossy=True)
        add_v7_point(scene, "F7_ReactGlow", (-10.2, +0.35, +2.45), 540.0, (1.0, 0.58, 0.16), 0.65, hide_glossy=True)
        ex, ey = ELEVATOR_SHAFT_BL_XY
        add_v7_point(scene, "F7_ElevCab",   (ex, ey, DECK0_Z + 2.25), 260.0, (1.0, 0.94, 0.84), 0.36, hide_glossy=True)
        add_v7_point(scene, "F7_ElevLobby", (ex, ey - 2.35, DECK0_Z + 2.45), 360.0, (0.92, 0.96, 1.0), 0.45, hide_glossy=True)
        add_v7_point(scene, "F7_ElevTop",   (ex, ey, DECK1_Z + 2.40), 240.0, (0.90, 0.95, 1.0), 0.40, hide_glossy=True)
        add_v7_point(scene, "F7_RampWarm",  (-21.2, 0.0, +2.45), 480.0, (1.0, 0.90, 0.74), 0.65, hide_glossy=True)

    def _cover_crop_rgb(arr: np.ndarray, out_w: int, out_h: int) -> np.ndarray:
        h, w, _ = arr.shape
        target_ar = out_w / float(out_h)
        src_ar = w / float(h)
        if src_ar > target_ar:
            new_w = max(2, int(round(h * target_ar)))
            x0 = (w - new_w) // 2
            cropped = arr[:, x0:x0 + new_w]
        else:
            new_h = max(2, int(round(w / target_ar)))
            y0 = (h - new_h) // 2
            cropped = arr[y0:y0 + new_h, :]
        return fit_rgb_u8(cropped, out_w, out_h, bg=(14, 17, 22))

    def _compose_foundry_3up_interior(
        title: str,
        badge: str,
        panels: list[tuple[np.ndarray, str]],
        out_w: int = 1380,
        out_h: int = 620,
    ) -> np.ndarray:
        pad = 8
        header_h = 44
        cap_h = 24
        pw = (out_w - pad * 4) // 3
        ph = out_h - header_h - cap_h - pad * 2
        canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
        canvas[:, :] = (13, 16, 21)

        fill_rect(canvas, 0, 0, out_w, header_h, UI_BAR_BG)
        fill_rect(canvas, 0, header_h - 3, out_w, header_h, UI_ACCENT_STEEL)
        draw_text(canvas, title, 14, 14, scale=2, col=UI_TEXT_CHALK)
        draw_text(canvas, badge, out_w - len(badge) * 12 - 14, 14, scale=2, col=UI_TEXT_SUB)

        for idx, (im, lbl) in enumerate(panels[:3]):
            x0 = pad + idx * (pw + pad)
            y0 = header_h + pad
            canvas[y0:y0 + ph, x0:x0 + pw] = _cover_crop_rgb(im, pw, ph)
            ly = y0 + ph
            fill_rect(canvas, x0, ly, x0 + pw, ly + cap_h, UI_BAR_BG)
            fill_rect(canvas, x0, ly, x0 + 5, ly + cap_h, UI_ACCENT_STEEL if idx == 0 else UI_ACCENT_SLATE)
            draw_text(canvas, lbl, x0 + 10, ly + 8, scale=1, col=UI_TEXT_CHALK)
        return canvas

    def render_foundry_v7_inspection_studio(
        scene: bpy.types.Scene,
        report: dict[str, Any],
        out_dir: str = FOUNDRY_V7_OUT_DIR,
        samples: int = 96,
    ) -> dict[str, int]:
        """Renders all 6 brutal inspection JPEGs (< 240 KB) + 1 labeled 6-up contact sheet."""
        os.makedirs(out_dir, exist_ok=True)
        saved: dict[str, int] = {}
        tarmac = add_v7_daylight_tarmac(scene, z_floor=GROUND_Z, pad_rx=44.0, pad_ry=30.0, slab_scale=0.09)

        with tempfile.TemporaryDirectory(prefix="fnd7_studio_") as td:
            tmp_png = os.path.join(td, "frame.png")
            try:
                # 1. Hero Front-3/4 Daylight Tarmac
                print("[build_foundry_v7] Render [1/8]: 1_hero_3q_bow...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 760, samples=samples, exposure=0.14)
                set_v7_daylight_sky(scene, strength=1.80)
                add_v7_sun(scene, "F7_HeroSun", azimuth_deg=+44.0, elevation_deg=24.0, energy=5.8)
                _add_foundry_v7_interior_lights(scene)
                add_v7_camera(scene, (+58.0, +42.0, +15.8), (+2.5, 0.0, +3.40), lens=34.0)
                im_1 = render_to_rgb_u8(scene, tmp_png)

                # 2. Dorsal Engineering Macro (0.36 m Split-Carapace Smelter Canyon, Conveyor Ribs & Scrubbers!)
                print("[build_foundry_v7] Render [2/8]: 2_dorsal_engineering_macro...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1280, 760, samples=max(104, samples), exposure=0.16)
                set_v7_daylight_sky(scene, strength=1.72)
                add_v7_sun(scene, "F7_DorsalSun", azimuth_deg=+58.0, elevation_deg=21.0, energy=6.0)
                add_v7_camera(scene, (+13.5, +18.2, +18.6), (-3.0, +3.0, +9.10), lens=40.0)
                im_2 = render_to_rgb_u8(scene, tmp_png)

                # 3. Profile & Undercut Silhouette (Twin Booms, 4 Ore Hoppers, Splayed Hydraulic Legs!)
                print("[build_foundry_v7] Render [3/8]: 3_profile_and_undercut...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 720, samples=samples, exposure=0.14)
                set_v7_daylight_sky(scene, strength=1.80)
                add_v7_sun(scene, "F7_ProfSun", azimuth_deg=+48.0, elevation_deg=22.0, energy=5.8)
                _add_foundry_v7_interior_lights(scene)
                add_v7_camera(scene, (+2.0, +96.0, +4.6), (+2.0, 0.0, +3.80), lens=44.0)
                im_3 = render_to_rgb_u8(scene, tmp_png)

                # 4. Bow Mining Mandibles, Gantry Well & Cantilevered Mining Bridge Cowl Macro!
                print("[build_foundry_v7] Render [4/8]: 4_bow_cockpit_and_intakes_macro...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1280, 760, samples=max(104, samples), exposure=0.16)
                set_v7_daylight_sky(scene, strength=1.75)
                add_v7_sun(scene, "F7_BowSun", azimuth_deg=+36.0, elevation_deg=23.0, energy=5.8)
                _add_foundry_v7_interior_lights(scene)
                add_v7_camera(scene, (+42.5, +18.5, +11.2), (+21.0, +1.5, +3.80), lens=38.0)
                im_4 = render_to_rgb_u8(scene, tmp_png)

                # 5. Aft 3/4 (4 Industrial Outrigger Quad-Thruster Pods + Lowered Hydraulic Aft Cargo Ramp!)
                print("[build_foundry_v7] Render [5/8]: 5_aft_drives_and_ramp...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 760, samples=samples, exposure=0.14)
                set_v7_daylight_sky(scene, strength=1.80)
                add_v7_sun(scene, "F7_AftSun", azimuth_deg=-118.0, elevation_deg=23.0, energy=5.8)
                for ey in (-14.85, +14.85):
                    add_v7_point(scene, f"F7_Ion_{ey:+.0f}", (-29.8, ey, +4.40), 2600.0, (0.20, 0.66, 1.0), 1.3)
                _add_foundry_v7_interior_lights(scene)
                add_v7_camera(scene, (-64.0, -38.0, +13.5), (-6.0, 0.0, +3.80), lens=32.0)
                im_5 = render_to_rgb_u8(scene, tmp_png)

                # 6B. Deck 0 Ore-Processing Engineering Hall
                print("[build_foundry_v7] Render [6/8]: 6B_ore_engineering_hall...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 640, 560, samples=samples, exposure=0.42)
                set_v7_interior_world(scene, strength=0.24)
                _add_foundry_v7_interior_lights(scene)
                add_v7_camera(scene, (+3.20, +0.90, +2.05), (-10.8, -1.20, +2.10), lens=17.5)
                im_6_eng = render_to_rgb_u8(scene, tmp_png)

                # 6C. Physicalized Multi-Deck Elevator Shaft & Cab (`foundry_main_lift`)
                print("[build_foundry_v7] Render [7/8]: 6C_multi_deck_elevator...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 640, 560, samples=samples, exposure=0.44)
                set_v7_interior_world(scene, strength=0.24)
                _add_foundry_v7_interior_lights(scene)
                ex, ey = ELEVATOR_SHAFT_BL_XY
                add_v7_camera(scene, (ex - 2.40, ey - 4.10, +1.95), (ex + 0.35, ey + 0.25, +1.55), lens=20.0)
                im_6_elev = render_to_rgb_u8(scene, tmp_png)
            finally:
                cleanup_props(tarmac)

            # 6A. Unobstructed Cantilevered Mining Bridge POV (Orbital Horizon + Mining Mandibles!)
            print("[build_foundry_v7] Render [8/8]: 6A_mining_bridge_pov...", flush=True)
            cleanup_lights_and_cams(scene)
            orb = add_v7_orbital_horizon(scene, planet_x=235.0)
            try:
                configure_v7_cycles_agx(scene, 700, 560, samples=max(104, samples), exposure=0.38)
                _add_foundry_v7_interior_lights(scene)
                add_v7_camera(scene, (+19.45, BRIDGE_CY, DECK1_Z + 1.68), (+33.5, BRIDGE_CY - 1.2, DECK1_Z + 0.45),
                              lens=16.0, clip_start=0.04, clip_end=1000.0)
                im_6_pov = render_to_rgb_u8(scene, tmp_png)
            finally:
                cleanup_props(orb)

        sa = report["bridge_sightline_audit"]
        im_6 = _compose_foundry_3up_interior(
            "FOUNDRY V7 // CANTILEVER BRIDGE POV, ORE REFINERY HALL & LIFT SHAFT",
            f"BVH {sa['clear_pct']} PCT | 2-DECK LIFT",
            [
                (im_6_pov,  f"BRIDGE POV // {sa['clear_rays']}/{sa['total_rays']} CLEAR"),
                (im_6_eng,  "DECK 0 // ORE ENGINEERING + S2/S3 BAYS"),
                (im_6_elev, "ELEVATOR // FOUNDRY_MAIN_LIFT (0M-4.2M)"),
            ],
        )

        sheet_6up = compose_6up_inspection_sheet(
            "FOUNDRY V7 // BESPOKE EXTERIOR 6-ANGLE BRUTAL INSPECTION SHEET",
            (
                f"FOUNDRY // AW-709 | {report['length']}M L x {report['width']}M W x {report['height']}M H | "
                f"{report['bespoke_ext_instances']} BESPOKE AUV7_FND PARTS | "
                f"COAT=0.0 | BRIDGE {sa['clear_pct']} PCT"
            ),
            [
                ("1. HERO FRONT-3/4 // WARM-CHALK TARMAC", im_1),
                ("2. DORSAL MACRO // 0.36M SMELTER CANYON", im_2),
                ("3. PROFILE // BOOMS, HOPPERS & LEGS", im_3),
                ("4. BOW MACRO // MANDIBLES & BRIDGE COWL", im_4),
                ("5. AFT 3/4 // OUTRIGGER PODS & RAMP", im_5),
                ("6. BRIDGE POV + REFINERY + MAIN LIFT", im_6),
            ],
        )

        outputs = (
            ("1_hero_3q_bow", im_1, 232_000),
            ("2_dorsal_engineering_macro", im_2, 232_000),
            ("3_profile_and_undercut", im_3, 232_000),
            ("4_bow_cockpit_and_intakes_macro", im_4, 232_000),
            ("5_aft_drives_and_ramp", im_5, 232_000),
            ("6_interior_and_cockpit_pov", im_6, 232_000),
            ("sheet_6up", sheet_6up, 238_000),
        )
        for key, arr, lim in outputs:
            fpath = os.path.join(out_dir, FOUNDRY_V7_INSPECTION_RENDERS[key])
            saved[key] = save_jpeg_under_limit(fpath, arr, max_bytes=lim, max_w=1396, max_h=920)

        print(
            "[build_foundry_v7] 6-Angle Inspection JPEGs (< 240 KB): "
            + " ".join(f"{k}={v // 1024}KB" for k, v in saved.items()),
            flush=True,
        )
        return saved

    def _parse_args() -> argparse.Namespace:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        ap = argparse.ArgumentParser(description="Build & Render Foundry V7 (Bespoke Heavy Mining Refinery)")
        ap.add_argument("--out-dir", default=FOUNDRY_V7_OUT_DIR)
        ap.add_argument("--samples", type=int, default=96)
        ap.add_argument("--no-render", action="store_true")
        ap.add_argument("--export-kit", action="store_true")
        ap.add_argument(
            "--split-parts",
            action="store_true",
            default=False,
            help="Opt-in Track A1 split export: emit 4 hydraulic landing legs, aft cargo ramp (+ walkable collider), and 2 pistons under parts/.",
        )
        return ap.parse_args(argv)

    def main() -> int:
        t0 = time.time()
        args = _parse_args()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        _objs, report = build_foundry_v7_scene(
            scene,
            export_glb=True,
            export_kit=args.export_kit,
            out_dir=args.out_dir,
            split_parts=args.split_parts,
        )
        if not args.no_render:
            render_foundry_v7_inspection_studio(scene, report, out_dir=args.out_dir, samples=args.samples)
        print(f"[build_foundry_v7] COMPLETE in {time.time() - t0:.1f}s!", flush=True)
        return 0


if __name__ == "__main__":
    if not _HAS_BLENDER:
        print("Run build_foundry_v7.py inside AWS Blender 5.2 via Tools/cloud_gpu.py!", file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main())
