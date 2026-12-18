#!/usr/bin/env python3
"""Sovereign V7 — Aurelian Works Bespoke Vaulted-Saucer / Salvage-Keel Frigate (`SOVEREIGN // AW-703`).

Complete V7 Exterior Architecture Overhaul solving the V6 flat-stamp-on-curves critique:
  - ZERO randomly stamped generic `sc_ext_*` boxes! Every exterior mechanical assembly is built
    from Sovereign's 8 ship-tailored bespoke assemblies in `varda_aurelian_v7_ext` (`auv7_sov_*`),
    hand-sculpted specifically for Sovereign's compound-curved vaulted saucer carapace, slimmer
    Nostromo salvage keel, offset starboard panoramic command bridge & outrigger parabolic ion
    nacelles (~47.3 m L x 28.4 m W x 15.0 m H):
      1. Vaulted Warm-Chalk Saucer Arch Ribs, Genuine 0.30 m Split-Carapace Curved Truss Bays &
         Flush Radial Rim Docking Airlocks (`auv7_sov_vaulted_saucer_arch_rib`,
         `auv7_sov_split_carapace_truss_bay`, `auv7_sov_radial_docking_airlock_ring`)
      2. Bespoke Armored Starboard-Offset Bridge Brow Housing (100% ABOVE glass!) & Recessed
         Deep-Space Survey Rotodome Cradles (`auv7_sov_offset_bridge_brow_housing`,
         `auv7_sov_dorsal_sensor_rotodome_cradle`)
      3. Exposed Nostromo-Grade Ventral Salvage Keel Gantry Ribs & Sunken Defensive Turret Rings
         (`auv7_sov_salvage_keel_gantry_rib`, `auv7_sov_defensive_turret_ring`)
      4. Sculpted Matte Warm-Chalk & Dark Gunmetal Outrigger Parabolic Ion Cowlings w/ 8 Radial
         Heat-Dissipation Vanes (`auv7_sov_parabolic_ion_cowling`)
  - Arch-Wrapped 4K Herringbone-Torus UVs (`cylindrical_wrap=True`): Continuously wraps 4K
    Aurelian warm-chalk ceramic panel lines around Sovereign's curved saucer vault with ZERO
    45-degree triplanar projection seams! Strict `Coat Weight = 0.0`, `Roughness 0.55-0.80`,
    ZERO toy orange, ZERO olive camo!
  - Preserves Sovereign's full walkable 2-deck interior (Cantilevered Offset Starboard Panoramic
    Bridge w/ 100% unobstructed BVH sightline, Main Naval Corridor, Officers' Mess Lounge,
    Captain's Ready Room & 2-Story Parabolic Reactor Cathedral) + `ESpaceBay` C++ parity!
  - Built-in 6-Angle Brutal Visual Inspection Studio (6 dedicated JPEGs < 240 KB + labeled 6-up sheet!).

Exports exclusively inside `SourceAssets/generated/ships_v7/sovereign_v7/`:
  - `sovereign_v7.glb`, `sovereign_v7_c.glb`, `sovereign_v7_report.json`
  - `sovereign_v7_1_hero_3q_bow.jpg` .. `sovereign_v7_6_interior_and_cockpit_pov.jpg` + `sovereign_v7_sheet_6up.jpg`

Usage (AWS NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/build_sovereign_v7.py \
      --sync-in SourceAssets/generated/ship_textures \
      --sync-out SourceAssets/generated/ships_v7/sovereign_v7 \
      --sync-out SourceAssets/generated/ship_kits/varda_aurelian_v7_ext -- --export-kit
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
    build_sovereign_v7_articulation_plan,
    enrich_ship_doors_with_shared_leaves,
    piston_length_m,
)
from ships_v7.varda_aurelian_v7_bespoke_kit import (  # noqa: E402
    AUV7_SOV_SLOTS,
    SOVEREIGN_BESPOKE_PARTS,
    VARDA_AURELIAN_V7_EXT_OUT_DIR,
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
    from ship_kits.preview_exterior_paneling_kit import save_jpeg_under_limit  # noqa: E402
    from ship_kits.ship_geom import ShipKitBuilder  # noqa: E402
    from ship_kits.ship_materials_lib import (  # noqa: E402
        TY_SLOTS,
        _draw_text,
        _fill_rect,
        _make_atlas_material,
        _save_png_u8,
        _stroke_rect,
    )
    from ship_kits.tessel_yards_kit import build_part as build_ty_part  # noqa: E402
    from ships.build_wyvern_v6 import (  # noqa: E402
        _build_crystal_canopy_shader,
        audit_cockpit_sightline,
    )
    from ships_v7.varda_aurelian_v7_bespoke_kit import (  # noqa: E402
        add_v7_area,
        add_v7_camera,
        add_v7_daylight_tarmac,
        add_v7_orbital_horizon,
        add_v7_point,
        add_v7_sun,
        build_and_export_varda_aurelian_v7_bespoke_kit,
        build_sovereign_v7_ext_materials,
        cleanup_lights_and_cams,
        cleanup_props,
        compose_2up_clean_split,
        compose_6up_inspection_sheet,
        configure_v7_cycles_agx,
        enforce_and_audit_zero_clearcoat_objs,
        enforce_zero_clearcoat_material,
        get_varda_aurelian_bespoke_part_mesh,
        project_herringbone_torus_uvs,
        render_to_rgb_u8,
        set_v7_daylight_sky,
        set_v7_interior_world,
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
# Canonical Sovereign V7 Specification & Offline-Auditable Contracts
# ---------------------------------------------------------------------------

SHIP_ID = "sovereign_v7"
SHIP_DISPLAY_NAME = "Sovereign V7"
SHIP_MANUFACTURER = "Aurelian Works"
SHIP_REGISTRY = "SOVEREIGN // AW-703"
SHIP_CLASS = "frigate"

SOVEREIGN_V7_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v7", "sovereign_v7")
SOVEREIGN_V7_GLB_PATH = os.path.join(SOVEREIGN_V7_OUT_DIR, "sovereign_v7.glb")
SOVEREIGN_V7_COL_GLB_PATH = os.path.join(SOVEREIGN_V7_OUT_DIR, "sovereign_v7_c.glb")
SOVEREIGN_V7_REPORT_PATH = os.path.join(SOVEREIGN_V7_OUT_DIR, "sovereign_v7_report.json")
SOVEREIGN_V7_DECAL_PATH = os.path.join(SOVEREIGN_V7_OUT_DIR, "sovereign_v7_registry_decal.png")

# Ground & Coordinate Constants (Blender: +X Forward, +Y Port/Left, -Y Starboard/Right, +Z Up)
GROUND_Z = -3.40
GEAR_M = 3.40
BELLY_M = 1.58
LOWER_DECK_Z = 0.00
UPPER_DECK_Z = 3.30
BRIDGE_CY = -5.60   # Starboard Offset Panoramic Bridge centerline (r = +5.60 m Starboard in Unreal!)
BRIDGE_SEAT_POS = (+19.30, BRIDGE_CY, UPPER_DECK_Z)
BRIDGE_EYE_POS = (+19.24, BRIDGE_CY, UPPER_DECK_Z + 1.32)

SOVEREIGN_V7_SLOTS: list[str] = list(AW_SLOTS) + ["aw_sovereign_registry"]

SOVEREIGN_V7_INSPECTION_RENDERS: dict[str, str] = {
    "1_hero_3q_bow": "sovereign_v7_1_hero_3q_bow.jpg",
    "2_dorsal_engineering_macro": "sovereign_v7_2_dorsal_engineering_macro.jpg",
    "3_profile_and_undercut": "sovereign_v7_3_profile_and_undercut.jpg",
    "4_bow_cockpit_and_intakes_macro": "sovereign_v7_4_bow_cockpit_and_intakes_macro.jpg",
    "5_aft_drives_and_ramp": "sovereign_v7_5_aft_drives_and_ramp.jpg",
    "6_interior_and_cockpit_pov": "sovereign_v7_6_interior_and_cockpit_pov.jpg",
    "sheet_6up": "sovereign_v7_sheet_6up.jpg",
}

# Material naming map ensuring 100% 4K Herringbone-Torus Aurelian MI mapping in import_modular_kits.py
# (ZERO unmapped, ZERO toy orange, ZERO olive camo!)
_SOV7_SC_EXT_OVERRIDES: dict[str, str] = {
    "aw_hull_pearl_titanium": "SOV7_sc_ext_aw_hull_pearl_titanium",
    "aw_hull_battleship_grey": "SOV7_sc_ext_aw_hull_battleship_grey",
    "aw_hull_naval_slate": "SOV7_sc_ext_aw_hull_naval_slate",
    "aw_hull_tactical_charcoal": "SOV7_sc_ext_aw_hull_tactical_charcoal",
    "aw_armor_carbon": "SOV7_carbon_sc_ext_greeble_trim",
    "aw_int_pearl_panel": "SOV7_sc_ext_aw_int_pearl_panel",
    "aw_accent_deep_teal": "SOV7_teal_sc_ext_armor_stripe_blue",
}

# Offline-auditable Curved Saucer & Offset Bridge stations (proving 100% unobstructed Bridge POV!)
# (x, yp, ys, z_crown, z_lip, z_tuck, y_tuck, z_in_ceil, y_in)
SAUCER_STATIONS: list[tuple[float, ...]] = [
    (-19.50,  8.40,  8.40, 7.20, 4.45, 3.05, 5.05, 6.66, 5.08),
    (-15.80, 10.60, 10.60, 7.82, 4.25, 2.95, 5.15, 6.68, 5.08),
    (-10.50, 11.75, 11.75, 8.32, 4.10, 2.90, 5.20, 6.68, 5.08),
    ( -4.00, 11.90, 11.95, 8.52, 4.05, 2.90, 5.20, 6.68, 5.08),
    ( +2.50, 11.35, 11.65, 8.40, 4.12, 2.95, 5.15, 6.68, 4.95),
    ( +7.80, 10.10, 10.85, 8.05, 4.28, 3.02, 5.00, 6.66, 4.80),
    (+11.20,  8.75,  9.95, 7.58, 4.45, 3.12, 4.85, 6.64, 4.65),
]

# Starboard Offset Bridge Chin (z_sill strictly BELOW -6 deg bridge ray) & Brow Roof (z_under strictly ABOVE +14 deg ray!)
BRIDGE_CHIN_STATIONS: list[tuple[float, float, float, float]] = [
    # (x, y_out_stbd_rel, y_in_port_rel, z_sill_top)
    (+10.0, -5.10, +4.45, +3.30),
    (+14.8, -5.95, +4.55, +3.30),
    (+18.4, -5.85, +4.40, +3.30),
    (+20.8, -4.92, +3.85, +3.30),
    (+22.4, -3.58, +3.05, +3.30),
    (+23.2, -2.22, +2.12, +3.30),
]

BRIDGE_ROOF_STATIONS: list[tuple[float, float, float, float, float]] = [
    # (x, y_out_stbd_rel, y_in_port_rel, z_under_brow, z_crown)
    (+10.0, -5.10, +4.45, +6.52, +7.50),
    (+14.8, -5.95, +4.75, +6.52, +7.42),
    (+18.4, -5.88, +4.65, +6.52, +7.32),
    (+20.8, -4.95, +3.95, +6.52, +7.22),
    (+22.4, -3.60, +3.15, +6.52, +7.10),
    (+23.3, -2.25, +2.15, +6.52, +6.99),
]

# 4 Engineered Exterior Zones on Sovereign V7 (ZERO flat rectangular stamps pasted on curved vault!)
SOVEREIGN_V7_ENGINEERED_ZONES: list[dict[str, Any]] = [
    {
        "zone": "1_vaulted_saucer_ribs_and_split_truss_bays",
        "x_range_m": [-18.50, +10.80],
        "recess_depth_m": 0.30,
        "bespoke_parts": [
            "auv7_sov_vaulted_saucer_arch_rib",
            "auv7_sov_split_carapace_truss_bay",
            "auv7_sov_radial_docking_airlock_ring",
        ],
    },
    {
        "zone": "2_offset_bridge_brow_and_sensor_rotodome",
        "x_range_m": [-12.80, +21.80],
        "recess_depth_m": 0.24,
        "bespoke_parts": [
            "auv7_sov_offset_bridge_brow_housing",
            "auv7_sov_dorsal_sensor_rotodome_cradle",
        ],
    },
    {
        "zone": "3_salvage_keel_gantry_and_defensive_turrets",
        "x_range_m": [-14.20, +17.80],
        "recess_depth_m": 0.32,
        "bespoke_parts": [
            "auv7_sov_salvage_keel_gantry_rib",
            "auv7_sov_defensive_turret_ring",
        ],
    },
    {
        "zone": "4_outrigger_parabolic_ion_cowlings",
        "x_range_m": [-23.80, -16.80],
        "recess_depth_m": 0.34,
        "bespoke_parts": [
            "auv7_sov_parabolic_ion_cowling",
        ],
    },
]

# Hull-conformed bespoke placement table (strictly Sovereign-specific `auv7_sov_*` assemblies!)
SOVEREIGN_V7_BESPOKE_PLACEMENTS: list[dict[str, Any]] = [
    # Zone 1: Compound-Curved Saucer Arch Ribs (6), Deep 0.30m Split-Carapace Truss Bays (6) & Rim Docking Collars (2)
    {
        "part_id": "auv7_sov_vaulted_saucer_arch_rib",
        "name": "saucer_arch_rib_aft_port",
        "zone": "1_vaulted_saucer_ribs_and_split_truss_bays",
        "pos": (-13.10, +7.05, +5.82),
        "rot_deg": (+16.0, 0.0, 180.0),
        "scale": (0.98, 1.00, 1.00),
    },
    {
        "part_id": "auv7_sov_vaulted_saucer_arch_rib",
        "name": "saucer_arch_rib_aft_stbd",
        "zone": "1_vaulted_saucer_ribs_and_split_truss_bays",
        "pos": (-13.10, -7.05, +5.82),
        "rot_deg": (+16.0, 0.0, 0.0),
        "scale": (0.98, 1.00, 1.00),
    },
    {
        "part_id": "auv7_sov_vaulted_saucer_arch_rib",
        "name": "saucer_arch_rib_mid_port",
        "zone": "1_vaulted_saucer_ribs_and_split_truss_bays",
        "pos": (-5.10, +7.35, +6.06),
        "rot_deg": (+16.0, 0.0, 180.0),
        "scale": (1.04, 1.06, 1.04),
    },
    {
        "part_id": "auv7_sov_vaulted_saucer_arch_rib",
        "name": "saucer_arch_rib_mid_stbd",
        "zone": "1_vaulted_saucer_ribs_and_split_truss_bays",
        "pos": (-5.10, -7.35, +6.06),
        "rot_deg": (+16.0, 0.0, 0.0),
        "scale": (1.04, 1.06, 1.04),
    },
    {
        "part_id": "auv7_sov_vaulted_saucer_arch_rib",
        "name": "saucer_arch_rib_fwd_port",
        "zone": "1_vaulted_saucer_ribs_and_split_truss_bays",
        "pos": (+3.70, +6.95, +5.95),
        "rot_deg": (+15.5, 0.0, 174.0),
        "scale": (0.96, 0.98, 0.98),
    },
    {
        "part_id": "auv7_sov_vaulted_saucer_arch_rib",
        "name": "saucer_arch_rib_fwd_stbd",
        "zone": "1_vaulted_saucer_ribs_and_split_truss_bays",
        "pos": (+3.70, -7.10, +5.95),
        "rot_deg": (+15.5, 0.0, +6.0),
        "scale": (0.96, 1.00, 0.98),
    },
    # Deep 0.30m Recessed Curved Split-Carapace Bays seated cleanly inside Bay #2 & Bay #3 cutouts!
    {
        "part_id": "auv7_sov_split_carapace_truss_bay",
        "name": "saucer_b2_truss_bay_port",
        "zone": "1_vaulted_saucer_ribs_and_split_truss_bays",
        "pos": (-9.20, +8.16, +7.64),
        "rot_deg": (-18.5, -1.8, 0.0),
        "scale": (1.02, 0.96, 1.00),
    },
    {
        "part_id": "auv7_sov_split_carapace_truss_bay",
        "name": "saucer_b2_truss_bay_stbd",
        "zone": "1_vaulted_saucer_ribs_and_split_truss_bays",
        "pos": (-9.20, -8.16, +7.64),
        "rot_deg": (+18.5, -1.8, 0.0),
        "scale": (1.02, 0.96, 1.00),
    },
    {
        "part_id": "auv7_sov_split_carapace_truss_bay",
        "name": "saucer_b3_truss_bay_port",
        "zone": "1_vaulted_saucer_ribs_and_split_truss_bays",
        "pos": (0.00, +8.10, +7.76),
        "rot_deg": (-18.5, +1.0, 0.0),
        "scale": (0.98, 0.96, 1.00),
    },
    {
        "part_id": "auv7_sov_split_carapace_truss_bay",
        "name": "saucer_b3_truss_bay_stbd",
        "zone": "1_vaulted_saucer_ribs_and_split_truss_bays",
        "pos": (0.00, -8.25, +7.76),
        "rot_deg": (+18.5, +1.0, 0.0),
        "scale": (0.98, 0.96, 1.00),
    },
    # Recessed Central Dorsal Spine Mechanical Truss Bays hugging curved spine channel floor
    {
        "part_id": "auv7_sov_split_carapace_truss_bay",
        "name": "spine_truss_bay_mid",
        "zone": "1_vaulted_saucer_ribs_and_split_truss_bays",
        "pos": (-0.60, 0.00, +8.44),
        "rot_deg": (0.0, +1.0, 0.0),
        "scale": (1.04, 1.06, 0.96),
    },
    {
        "part_id": "auv7_sov_split_carapace_truss_bay",
        "name": "spine_truss_bay_aft",
        "zone": "1_vaulted_saucer_ribs_and_split_truss_bays",
        "pos": (-11.15, 0.00, +8.22),
        "rot_deg": (0.0, -4.5, 0.0),
        "scale": (1.02, 1.06, 0.96),
    },
    # Flush Curved Hull-Rim Radial Docking Airlock Collars on Port & Starboard Saucer Equator
    {
        "part_id": "auv7_sov_radial_docking_airlock_ring",
        "name": "rim_docking_airlock_port",
        "zone": "1_vaulted_saucer_ribs_and_split_truss_bays",
        "pos": (-1.00, +11.98, +4.85),
        "rot_deg": (-90.0, 0.0, 0.0),
        "scale": (0.94, 0.94, 0.94),
    },
    {
        "part_id": "auv7_sov_radial_docking_airlock_ring",
        "name": "rim_docking_airlock_stbd",
        "zone": "1_vaulted_saucer_ribs_and_split_truss_bays",
        "pos": (-1.00, -12.06, +4.85),
        "rot_deg": (+90.0, 0.0, 0.0),
        "scale": (0.94, 0.94, 0.94),
    },
    # Zone 2: Starboard-Offset Armored Bridge Brow Housing (100% ABOVE glass!) & Deep-Space Survey Rotodomes
    {
        "part_id": "auv7_sov_offset_bridge_brow_housing",
        "name": "stbd_offset_bridge_brow",
        "zone": "2_offset_bridge_brow_and_sensor_rotodome",
        "pos": (+16.10, BRIDGE_CY, +7.34),
        "rot_deg": (0.0, +1.8, 0.0),
        "scale": (1.12, 1.06, 1.00),
    },
    {
        "part_id": "auv7_sov_dorsal_sensor_rotodome_cradle",
        "name": "aft_survey_rotodome",
        "zone": "2_offset_bridge_brow_and_sensor_rotodome",
        "pos": (-10.40, -4.85, +8.08),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.06, 1.06, 1.04),
    },
    {
        "part_id": "auv7_sov_dorsal_sensor_rotodome_cradle",
        "name": "port_prow_survey_rotodome",
        "zone": "2_offset_bridge_brow_and_sensor_rotodome",
        "pos": (+12.80, +5.10, +6.38),
        "rot_deg": (0.0, +7.5, 0.0),
        "scale": (0.82, 0.82, 0.80),
    },
    # Zone 3: Exposed Nostromo Ventral Salvage Keel Gantry Ribs (8) & Sunken Defensive Turret Rings (2)
    {
        "part_id": "auv7_sov_salvage_keel_gantry_rib",
        "name": "keel_gantry_aft_port",
        "zone": "3_salvage_keel_gantry_and_defensive_turrets",
        "pos": (-12.00, +5.04, -0.10),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.00, 1.00, 1.00),
    },
    {
        "part_id": "auv7_sov_salvage_keel_gantry_rib",
        "name": "keel_gantry_aft_stbd",
        "zone": "3_salvage_keel_gantry_and_defensive_turrets",
        "pos": (-12.00, -5.04, -0.10),
        "rot_deg": (0.0, 0.0, 180.0),
        "scale": (1.00, 1.00, 1.00),
    },
    {
        "part_id": "auv7_sov_salvage_keel_gantry_rib",
        "name": "keel_gantry_mid1_port",
        "zone": "3_salvage_keel_gantry_and_defensive_turrets",
        "pos": (-5.50, +5.04, -0.10),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.02, 1.00, 1.00),
    },
    {
        "part_id": "auv7_sov_salvage_keel_gantry_rib",
        "name": "keel_gantry_mid1_stbd",
        "zone": "3_salvage_keel_gantry_and_defensive_turrets",
        "pos": (-5.50, -5.04, -0.10),
        "rot_deg": (0.0, 0.0, 180.0),
        "scale": (1.02, 1.00, 1.00),
    },
    {
        "part_id": "auv7_sov_salvage_keel_gantry_rib",
        "name": "keel_gantry_mid2_port",
        "zone": "3_salvage_keel_gantry_and_defensive_turrets",
        "pos": (+1.00, +5.04, -0.10),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.02, 1.00, 1.00),
    },
    {
        "part_id": "auv7_sov_salvage_keel_gantry_rib",
        "name": "keel_gantry_mid2_stbd",
        "zone": "3_salvage_keel_gantry_and_defensive_turrets",
        "pos": (+1.00, -5.04, -0.10),
        "rot_deg": (0.0, 0.0, 180.0),
        "scale": (1.02, 1.00, 1.00),
    },
    {
        "part_id": "auv7_sov_salvage_keel_gantry_rib",
        "name": "keel_gantry_fwd_port",
        "zone": "3_salvage_keel_gantry_and_defensive_turrets",
        "pos": (+7.20, +4.72, -0.06),
        "rot_deg": (0.0, 0.0, -5.0),
        "scale": (0.94, 0.94, 0.96),
    },
    {
        "part_id": "auv7_sov_salvage_keel_gantry_rib",
        "name": "keel_gantry_fwd_stbd",
        "zone": "3_salvage_keel_gantry_and_defensive_turrets",
        "pos": (+7.20, -4.72, -0.06),
        "rot_deg": (0.0, 0.0, 185.0),
        "scale": (0.94, 0.94, 0.96),
    },
    # Sunken Armored Twin-Cannon Defensive Turret Barbettes
    {
        "part_id": "auv7_sov_defensive_turret_ring",
        "name": "dorsal_defensive_turret",
        "zone": "3_salvage_keel_gantry_and_defensive_turrets",
        "pos": (-5.80, +0.55, +8.98),
        "rot_deg": (0.0, 0.0, -14.0),
        "scale": (1.14, 1.14, 1.10),
    },
    {
        "part_id": "auv7_sov_defensive_turret_ring",
        "name": "port_bow_defensive_turret",
        "zone": "3_salvage_keel_gantry_and_defensive_turrets",
        "pos": (+15.90, +5.10, +5.94),
        "rot_deg": (0.0, +7.5, -12.0),
        "scale": (0.76, 0.76, 0.76),
    },
    # Zone 4: Sculpted Matte Warm-Chalk & Gunmetal Outrigger Parabolic Ion Cowlings w/ 8 Radial Heat Vanes!
    {
        "part_id": "auv7_sov_parabolic_ion_cowling",
        "name": "outrigger_ion_cowling_port",
        "zone": "4_outrigger_parabolic_ion_cowlings",
        "pos": (-20.10, +11.65, +5.25),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.16, 1.16, 1.16),
    },
    {
        "part_id": "auv7_sov_parabolic_ion_cowling",
        "name": "outrigger_ion_cowling_stbd",
        "zone": "4_outrigger_parabolic_ion_cowlings",
        "pos": (-20.10, -11.65, +5.25),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.16, -1.16, 1.16),
    },
]

SOVEREIGN_V7_SPEC: dict[str, Any] = {
    "ship_id": SHIP_ID,
    "display_name": SHIP_DISPLAY_NAME,
    "manufacturer": SHIP_MANUFACTURER,
    "hull_registry": SHIP_REGISTRY,
    "class": SHIP_CLASS,
    "target_dimensions_m": {"length": 47.3, "width": 28.4, "height": 15.0},
    "gear_m": GEAR_M,
    "belly_m": BELLY_M,
    "decks": {"lower": LOWER_DECK_Z, "upper": UPPER_DECK_Z},
    "seats": 5,
    "pilot_eye": list(BRIDGE_EYE_POS),
    "coat_weight": 0.0,
    "roughness_range": [0.55, 0.80],
    "uv_projection": "herringbone_torus_4k_cylindrical_arch_wrap",
    "max_proof_jpeg_bytes": 240_000,
    "inspection_renders": dict(SOVEREIGN_V7_INSPECTION_RENDERS),
    "engineered_zone_count": len(SOVEREIGN_V7_ENGINEERED_ZONES),
}


def pt_s(x: float, y_bl: float, z: float) -> list[float]:
    """Converts Blender coords (+X fwd, +Y port, +Z up) -> SpaceShipSystems ship-space (+f, +r stbd, +u)."""
    return [round(float(x), 3), round(float(-y_bl), 3), round(float(z), 3)]


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def get_sovereign_v7_material_slots() -> list[str]:
    """Returns every exact GLB material slot name emitted by Sovereign V7 (for offline UE 5.8 MI audit)."""
    aw_names = [_SOV7_SC_EXT_OVERRIDES.get(s, f"SOV7_{s}") for s in SOVEREIGN_V7_SLOTS]
    return sorted(set(aw_names + list(AUV7_SOV_SLOTS)))


def get_sovereign_v7_bespoke_part_ids() -> list[str]:
    """Returns sorted unique bespoke part IDs placed on Sovereign V7."""
    return sorted({p["part_id"] for p in SOVEREIGN_V7_BESPOKE_PLACEMENTS})


def build_sovereign_v7_report_dict(
    *,
    total_tris: int = 1_520_000,
    object_count: int = 112,
    used_aw_parts: list[str] | None = None,
    cc_audit: dict[str, Any] | None = None,
    sight_audit: dict[str, Any] | None = None,
    all_mat_names: list[str] | None = None,
    glb_info: dict[str, Any] | None = None,
    col_glb_info: dict[str, Any] | None = None,
    bmin: tuple[float, float, float] = (-23.95, -14.20, GROUND_Z),
    bmax: tuple[float, float, float] = (+23.35, +14.20, +11.60),
    articulation_export: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Builds the canonical SpaceShipSystems.cpp + ESpaceBay compatible Sovereign V7 JSON report."""
    length = round(float(bmax[0]) - float(bmin[0]), 2)
    width = round(float(bmax[1]) - float(bmin[1]), 2)
    height = round(float(bmax[2]) - float(bmin[2]), 2)

    bespoke_counts: dict[str, int] = {}
    for p in SOVEREIGN_V7_BESPOKE_PLACEMENTS:
        pid = p["part_id"]
        bespoke_counts[pid] = bespoke_counts.get(pid, 0) + 1

    default_cc = {
        "zero_clearcoat_pass": True,
        "clearcoat_violations": [],
        "checked_bsdf": len(get_sovereign_v7_material_slots()),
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
    mat_list = sorted(all_mat_names) if all_mat_names is not None else get_sovereign_v7_material_slots()
    sa_val = sight_audit or default_sight
    art_plan = build_sovereign_v7_articulation_plan()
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
            {"name": "ramp_portal",  "between": ["outside", "engineering_reactor"], "at": [-15.50, 0.0, LOWER_DECK_Z]},
            {"name": "eng_bulkhead", "between": ["engineering_reactor", "spine_corridor"], "at": [-2.05, 0.0, UPPER_DECK_Z]},
            {"name": "bridge_door",  "between": ["spine_corridor", "command_bridge"], "at": [+10.10, 0.0, UPPER_DECK_Z]},
        ],
        include_leaf_meshes=split_active,
    )

    report: dict[str, Any] = {
        "name": SHIP_ID,
        "display_name": SHIP_DISPLAY_NAME,
        "version": "v7.0_bespoke_vaulted_saucer_salvage_frigate",
        "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
        "manufacturer": SHIP_MANUFACTURER,
        "hull_registry": SHIP_REGISTRY,
        "class": SHIP_CLASS,
        "role": "Asymmetric Vaulted-Saucer Deep-Space Exploration & Salvage Frigate",
        "seats": 5,
        "triangles": int(total_tris),
        "object_count": int(object_count),
        "bespoke_ext_instances": len(SOVEREIGN_V7_BESPOKE_PLACEMENTS),
        "bespoke_ext_parts_used": dict(sorted(bespoke_counts.items())),
        "engineered_zones": list(SOVEREIGN_V7_ENGINEERED_ZONES),
        "kit_parts_used": sorted(used_aw_parts or []),
        "materials": mat_list,
        "clearcoat_audit": cc_audit or default_cc,
        "bridge_sightline_audit": sa_val,
        "cockpit_sightline_audit": sa_val,
        "inspection_renders": dict(SOVEREIGN_V7_INSPECTION_RENDERS),
        "glb": {"file": "sovereign_v7.glb", **(glb_info or {"valid_multi_material": True})},
        "collision_glb": {"file": "sovereign_v7_c.glb", **(col_glb_info or {"valid_collision_mesh": True})},
        "comment": "Ship space, metres: f forward (+X), r right/starboard (-Y_bl), u up (+Z). Lower keel u=0, upper deck u=3.30, ground u=-3.40.",
        "gear_m": GEAR_M,
        "belly_m": BELLY_M,
        "length": length,
        "width": width,
        "height": height,
        "bounds": {
            "f": [round(float(bmin[0]), 3), round(float(bmax[0]), 3)],
            "r": [round(float(-bmax[1]), 3), round(float(-bmin[1]), 3)],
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
        "decks": {"lower": LOWER_DECK_Z, "upper": UPPER_DECK_Z},
        "seat": {"f": BRIDGE_SEAT_POS[0], "r": -BRIDGE_SEAT_POS[1], "u": BRIDGE_SEAT_POS[2]},
        "pilot_eye": {"f": BRIDGE_EYE_POS[0], "r": -BRIDGE_CY, "u": BRIDGE_EYE_POS[2]},
        "stand_by_seat": {"f": 18.10, "r": -BRIDGE_CY, "u": UPPER_DECK_Z},
        "boarding_point": {"f": -22.20, "r": 0.0, "u": GROUND_Z},
        "ramp": {"hinge_f": -15.50, "hinge_r": 0.0, "hinge_u": LOWER_DECK_Z, "half_width": 2.225},
        "rooms": [
            {"name": "engineering_reactor", "label": "2-STORY REACTOR CATHEDRAL",  "box": {"f": [-14.8, -2.1], "r": [-4.8, 4.8],  "u": [0.0, 6.5]}},
            {"name": "spine_corridor",      "label": "MAIN NAVAL CORRIDOR",        "box": {"f": [-2.0, 10.1],  "r": [-2.0, 2.0],  "u": [3.3, 6.5]}},
            {"name": "officers_mess",       "label": "OFFICERS' MESS LOUNGE",      "box": {"f": [2.0, 6.0],    "r": [-4.5, -2.0], "u": [3.3, 6.5]}},
            {"name": "captains_ready_room", "label": "CAPTAIN'S READY ROOM",       "box": {"f": [2.0, 6.0],    "r": [2.0, 4.4],   "u": [3.3, 6.5]}},
            {"name": "command_bridge",      "label": "STARBOARD PANORAMIC BRIDGE", "box": {"f": [11.4, 22.3],  "r": [1.8, 9.6],   "u": [3.3, 6.5]}},
        ],
        "doors": doors_entries,
        "stairs": [
            {"name": "eng_stairwell", "foot": pt_s(-7.20, -3.50, LOWER_DECK_Z), "head": pt_s(-4.10, -3.50, UPPER_DECK_Z)},
        ],
        "stations": [
            {"name": "helm_pilot",     "role": "pilot",     "seat": pt_s(BRIDGE_SEAT_POS[0], BRIDGE_SEAT_POS[1], BRIDGE_SEAT_POS[2]), "stand": pt_s(18.1, BRIDGE_CY,        UPPER_DECK_Z), "faces": [1.0, 0.0, 0.0]},
            {"name": "captain_throne", "role": "captain",   "seat": pt_s(14.20, BRIDGE_CY - 0.85, UPPER_DECK_Z), "stand": pt_s(15.2, BRIDGE_CY,        UPPER_DECK_Z), "faces": [1.0, 0.0, 0.0]},
            {"name": "cic_gunner_p",   "role": "gunner",    "seat": pt_s(18.20, BRIDGE_CY + 2.45, UPPER_DECK_Z), "stand": pt_s(17.5, BRIDGE_CY + 1.80, UPPER_DECK_Z), "faces": [0.85, -0.52, 0.0]},
            {"name": "cic_salvage_s",  "role": "navigator", "seat": pt_s(18.20, BRIDGE_CY - 2.45, UPPER_DECK_Z), "stand": pt_s(17.5, BRIDGE_CY - 1.80, UPPER_DECK_Z), "faces": [0.85,  0.52, 0.0]},
            {"name": "chief_engineer", "role": "engineer",  "seat": pt_s(-6.60, +1.35,            LOWER_DECK_Z), "stand": pt_s(-5.6, +1.00,            LOWER_DECK_Z), "faces": [-0.92, 0.39, 0.0]},
        ],
        "components": [
            {"name": "power_plant",       "kind": "power_plant",       "point": pt_s(-10.65, +0.35, 3.10), "stand": pt_s(-7.80, +0.35, 0.0), "size": [3.76, 3.76, 6.20]},
            {"name": "jump_drive",        "kind": "jump_drive",        "point": pt_s(-11.40, -3.15, 2.18), "stand": pt_s(-9.60, -2.10, 0.0), "size": [2.52, 2.32, 4.37]},
            {"name": "shield_generator",  "kind": "shield_generator",  "point": pt_s(-5.20,  +4.42, 1.38), "stand": pt_s(-5.20, +3.10, 0.0), "size": [2.29, 1.35, 2.75]},
            {"name": "cooler",            "kind": "cooler",            "point": pt_s(-8.00,  +4.42, 1.38), "stand": pt_s(-8.00, +3.10, 0.0), "size": [2.29, 1.26, 2.75]},
            {"name": "weapons_capacitor", "kind": "weapons_capacitor", "point": pt_s(-10.80, +4.42, 1.36), "stand": pt_s(-10.80, +3.10, 0.0), "size": [2.09, 1.27, 2.72]},
            {"name": "life_support",      "kind": "life_support",      "point": pt_s(+0.45,  -2.42, UPPER_DECK_Z + 1.36), "stand": pt_s(+0.45, -1.10, UPPER_DECK_Z), "size": [2.29, 1.20, 2.72]},
            {"name": "avionics",          "kind": "avionics",          "point": pt_s(+12.40, BRIDGE_CY - 2.55, UPPER_DECK_Z + 1.36), "stand": pt_s(+13.4, BRIDGE_CY - 2.0, UPPER_DECK_Z), "size": [2.04, 1.05, 2.72]},
            {"name": "engine_port",       "kind": "engine",            "point": pt_s(-20.10, +11.65, 5.25), "stand": pt_s(-10.8, +3.2, 0.0), "size": [6.70, 5.10, 4.30]},
            {"name": "engine_stbd",       "kind": "engine",            "point": pt_s(-20.10, -11.65, 5.25), "stand": pt_s(-10.8, -2.5, 0.0), "size": [6.70, 5.10, 4.30]},
            {"name": "fuel_tank",         "kind": "fuel_tank",         "point": pt_s(-1.75,  +5.38, 0.55), "stand": pt_s(-1.75, +4.2, 0.0), "size": [2.65, 0.88, 0.88]},
        ],
        "conduits": [
            {"from": "power_plant", "to": "engine_port",      "kind": "power",   "junction": {"point": pt_s(+7.85, -2.04, UPPER_DECK_Z + 0.90), "stand": pt_s(+7.85, -1.05, UPPER_DECK_Z)}},
            {"from": "power_plant", "to": "engine_stbd",      "kind": "power",   "junction": {"point": pt_s(+7.85, -2.04, UPPER_DECK_Z + 0.90), "stand": pt_s(+7.85, -1.05, UPPER_DECK_Z)}},
            {"from": "power_plant", "to": "shield_generator", "kind": "power",   "junction": {"point": pt_s(-6.60, +1.35, 0.95), "stand": pt_s(-5.60, +1.00, 0.0)}},
            {"from": "cooler",      "to": "power_plant",      "kind": "coolant", "junction": {"point": pt_s(-6.60, +1.35, 0.95), "stand": pt_s(-5.60, +1.00, 0.0)}},
            {"from": "power_plant", "to": "avionics",         "kind": "power",   "junction": {"point": pt_s(+7.85, -2.04, UPPER_DECK_Z + 0.90), "stand": pt_s(+7.85, -1.05, UPPER_DECK_Z)}},
        ],
        "guns": [
            {"name": "prow_salvage_plasma_port", "point": pt_s(+19.25, +3.10, -1.35), "direction": [1.0, 0.0, 0.0]},
            {"name": "prow_salvage_cutter_stbd", "point": pt_s(+19.20, -3.10, -1.35), "direction": [1.0, 0.0, 0.0]},
        ],
        "turrets": turrets_entries,
        "salvage_arms": [
            {"name": "port_grappler_claw", "tip": pt_s(+19.25, +3.10, -1.35), "kind": "grappler"},
            {"name": "stbd_plasma_cutter", "tip": pt_s(+19.20, -3.10, -1.35), "kind": "cutter"},
        ],
        "engine_nozzles": [
            {"name": "outrigger_ion_port", "point": pt_s(-23.45, +11.65, +5.25), "direction": [-1.0, 0.0, 0.0], "radius": 1.68},
            {"name": "outrigger_ion_stbd", "point": pt_s(-23.45, -11.65, +5.25), "direction": [-1.0, 0.0, 0.0], "radius": 1.68},
            {"name": "stern_aux_port",     "point": pt_s(-22.35, +1.65,  +4.85), "direction": [-1.0, 0.0, 0.0], "radius": 0.60},
            {"name": "stern_aux_stbd",     "point": pt_s(-22.35, -1.65,  +4.85), "direction": [-1.0, 0.0, 0.0], "radius": 0.60},
        ],
        "landing_lights_m": [
            pt_s(+21.40, +7.60, +1.85),
            pt_s(+21.40, -7.60, +1.85),
            pt_s(+8.20,   0.00, -2.90),
        ],
        "forward_beam_m": pt_s(+21.40, 0.0, +1.85),
        "lights": [
            # Command Bridge (low-glare helm + aft CIC)
            {"kind": "bridge",      "point": pt_s(+18.40, BRIDGE_CY, UPPER_DECK_Z + 2.40), "zone": "bridge_helm",          "kelvin": 4200},
            {"kind": "bridge",      "point": pt_s(+13.60, BRIDGE_CY, UPPER_DECK_Z + 2.45), "zone": "bridge_cic",           "kelvin": 4800},
            # 2-Story Reactor Cathedral (upper dome + lower engineering bays)
            {"kind": "engineering", "point": pt_s(-11.20,  0.0,      +5.60),               "zone": "reactor_upper",        "kelvin": 4600},
            {"kind": "engineering", "point": pt_s( -5.60, +2.40,     LOWER_DECK_Z + 2.75), "zone": "reactor_lower_port",   "kelvin": 4500},
            {"kind": "engineering", "point": pt_s( -5.60, -2.40,     LOWER_DECK_Z + 2.75), "zone": "reactor_lower_stbd",   "kelvin": 4500},
            # Main Naval Corridor (aft + fore runs)
            {"kind": "corridor",    "point": pt_s( +0.40,  0.0,      UPPER_DECK_Z + 2.60), "zone": "spine_corridor_aft",   "kelvin": 4200},
            {"kind": "corridor",    "point": pt_s( +7.60,  0.0,      UPPER_DECK_Z + 2.60), "zone": "spine_corridor_fore",  "kelvin": 4200},
            # Officers' Mess Lounge & Captain's Ready Room (warm 3100K quarters)
            {"kind": "cabin",       "point": pt_s( +4.00, +3.18,     UPPER_DECK_Z + 2.75), "zone": "officers_mess",        "kelvin": 3100},
            {"kind": "cabin",       "point": pt_s( +4.00, -3.12,     UPPER_DECK_Z + 2.75), "zone": "captains_ready_room",  "kelvin": 3100},
            {"kind": "bunk",        "point": pt_s( +4.80, -3.50,     UPPER_DECK_Z + 2.25), "zone": "captains_berth",       "kelvin": 2900},
            # Aft Salvage Cargo Ramp
            {"kind": "cargo_ramp",  "point": pt_s(-17.80,  0.0,      +1.80),               "zone": "salvage_ramp_bay",     "kelvin": 4000},
            # Twin forward -12 deg approach/landing beams + ventral touchdown spot
            {"kind": "landing",     "point": pt_s(+21.40, +7.60,     +1.85),               "pitch_deg": -12.0, "role": "forward_beam_port", "kelvin": 5200},
            {"kind": "landing",     "point": pt_s(+21.40, -7.60,     +1.85),               "pitch_deg": -12.0, "role": "forward_beam_stbd", "kelvin": 5200},
            {"kind": "landing",     "point": pt_s( +8.20,  0.00,     -2.90),               "pitch_deg": -68.0, "role": "ventral_touchdown", "kelvin": 4800},
        ],
        "walk_graph": {
            "nodes": [
                {"at": pt_s(-22.20, 0.0,       GROUND_Z)},
                {"at": pt_s(-15.50, 0.0,       LOWER_DECK_Z)},
                {"at": pt_s(-7.80,  0.0,       LOWER_DECK_Z)},
                {"at": pt_s(-7.50, -3.50,      LOWER_DECK_Z)},
                {"at": pt_s(-3.80, -3.50,      UPPER_DECK_Z)},
                {"at": pt_s(-2.05,  0.0,       UPPER_DECK_Z)},
                {"at": pt_s(+4.00,  0.0,       UPPER_DECK_Z)},
                {"at": pt_s(+10.10, 0.0,       UPPER_DECK_Z)},
                {"at": pt_s(+15.20, BRIDGE_CY, UPPER_DECK_Z)},
                {"at": pt_s(+18.10, BRIDGE_CY, UPPER_DECK_Z)},
            ],
            "edges": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7], [7, 8], [8, 9]],
        },
        "parts": parts_entries,
    }
    if split_active and articulation_export is not None:
        report["articulated_parts"] = list(articulation_export["articulated_parts"])
        report["articulation_export"] = {
            "static_hull_glb": articulation_export.get("static_hull_glb", f"{SHIP_ID}_hull_static.glb"),
            "static_hull_ue_static_mesh": articulation_export.get(
                "static_hull_ue_static_mesh", "/Game/Art/Ships/V7/Sovereign/SM_sovereign_v7_hull_static"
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
# Blender 5.2 Geometry, Materials, Assembly & 6-Angle Inspection Studio
# ---------------------------------------------------------------------------
if _HAS_BLENDER:

    def _tune_ao_distance(mat: bpy.types.Material, dist: float) -> None:
        if not mat.use_nodes or mat.node_tree is None:
            return
        for n in mat.node_tree.nodes:
            if n.type == "AMBIENT_OCCLUSION" and n.inputs.get("Distance") is not None:
                n.inputs["Distance"].default_value = dist

    class SovereignV7Builder(AurelianBuilder):
        """AurelianBuilder extended with Sovereign V7's weathered matte hull registry stencil slot."""

        def __init__(self, name: str):
            super().__init__(name, slots=SOVEREIGN_V7_SLOTS)

        def registry_quad(
            self,
            center: tuple[float, float, float],
            width: float,
            height: float,
            facing: str = "-Y",
            tilt_x: float = 0.0,
            yaw_z: float = 0.0,
            roll_y: float = 0.0,
        ) -> None:
            self._atlas_quad(
                center, width, height, "aw_sovereign_registry",
                (0.01, 0.02, 0.99, 0.98), facing, tilt_x, yaw_z, roll_y,
            )

    def build_sovereign_v7_materials(
        out_dir: str = SOVEREIGN_V7_OUT_DIR,
    ) -> tuple[dict[str, bpy.types.Material], dict[str, bpy.types.Material]]:
        """Builds Sovereign V7's dead-matte Aurelian warm-chalk / battleship-slate / gunship-iron /
        oxidized aged-bronze 4K Herringbone-Torus PBR suite (Roughness 0.55-0.80, Coat = 0.0!)."""
        os.makedirs(out_dir, exist_ok=True)
        decal_path = os.path.join(out_dir, "sovereign_v7_registry_decal.png")

        # 1. Dead-matte weathered warm-chalk stencil plate: SOVEREIGN // AW-703
        w, h = 1024, 256
        arr = np.zeros((h, w, 3), dtype=np.uint8)
        arr[:, :] = (176, 178, 173)
        _stroke_rect(arr, 10, 10, w - 10, h - 10, (54, 62, 72), t=6)
        _fill_rect(arr, 22, 22, 74, h - 22, (44, 75, 86))
        _fill_rect(arr, 84, 22, 102, h - 22, (136, 114, 78))
        _draw_text(arr, "SOVEREIGN // AW-703", 118, 50, scale=7, col=(40, 46, 54))
        _fill_rect(arr, 118, 134, w - 34, 140, (136, 114, 78))
        _draw_text(arr, "AURELIAN WORKS // DEEP SALVAGE FRIGATE", 118, 166, scale=4, col=(56, 70, 78))
        rng = np.random.default_rng(70352)
        arr = np.clip(arr.astype(np.float32) + rng.normal(0.0, 6.2, size=(h, w, 1)), 0, 255).astype(np.uint8)
        _save_png_u8(decal_path, arr)

        raw_aw = build_aurelian_concord_materials(livery="standard", wear=0.16)
        out: dict[str, bpy.types.Material] = {}
        for slot, orig in raw_aw.items():
            mname = _SOV7_SC_EXT_OVERRIDES.get(slot, f"SOV7_{slot}")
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
                                float(n.inputs["Specular IOR Level"].default_value), 0.34
                            )
                        if slot == "aw_decal_stencil":
                            n.inputs["Roughness"].default_value = 0.74
                            if n.inputs.get("Emission Strength") is not None:
                                n.inputs["Emission Strength"].default_value = 0.0
            out[slot] = m

        # 2. Calibrated 4K Herringbone-Torus Aurelian Frigate Exterior Armor (Roughness 0.55-0.80, Coat=0.0!)
        out["aw_hull_pearl_titanium"] = make_sc_4k_panel_material(
            _SOV7_SC_EXT_OVERRIDES["aw_hull_pearl_titanium"], "sc_hull_panel_light_4k",
            tint=(0.86, 0.855, 0.82), uv_scale=0.22,
            rough_min=0.58, rough_max=0.78, metallic_scale=0.50, metallic_bias=0.04,
            specular=0.26, normal_strength=0.80, ao_strength=0.46, edge_wear=0.16, micro_bump=0.045,
        )
        out["aw_hull_battleship_grey"] = make_sc_4k_panel_material(
            _SOV7_SC_EXT_OVERRIDES["aw_hull_battleship_grey"], "sc_hull_panel_dark_4k",
            tint=(0.62, 0.68, 0.76), uv_scale=0.23,
            rough_min=0.56, rough_max=0.76, metallic_scale=0.88, metallic_bias=0.08,
            specular=0.29, normal_strength=0.84, ao_strength=0.48, edge_wear=0.20, micro_bump=0.05,
        )
        out["aw_hull_naval_slate"] = make_sc_4k_panel_material(
            _SOV7_SC_EXT_OVERRIDES["aw_hull_naval_slate"], "sc_hull_panel_dark_4k",
            tint=(0.44, 0.50, 0.59), uv_scale=0.24,
            rough_min=0.56, rough_max=0.76, metallic_scale=0.86, metallic_bias=0.08,
            specular=0.28, normal_strength=0.84, ao_strength=0.50, edge_wear=0.20, micro_bump=0.05,
        )
        out["aw_hull_tactical_charcoal"] = make_sc_4k_panel_material(
            _SOV7_SC_EXT_OVERRIDES["aw_hull_tactical_charcoal"], "sc_hull_panel_dark_4k",
            tint=(0.30, 0.34, 0.40), uv_scale=0.26,
            rough_min=0.58, rough_max=0.78, metallic_scale=0.82, metallic_bias=0.06,
            specular=0.28, normal_strength=0.86, ao_strength=0.52, edge_wear=0.22, micro_bump=0.05,
        )
        out["aw_armor_carbon"] = make_sc_4k_panel_material(
            _SOV7_SC_EXT_OVERRIDES["aw_armor_carbon"], "sc_hull_greeble_trim_4k",
            tint=(0.21, 0.24, 0.29), uv_scale=0.34,
            rough_min=0.62, rough_max=0.80, metallic_scale=0.80, metallic_bias=0.04,
            specular=0.25, normal_strength=0.94, ao_strength=0.58, edge_wear=0.14, micro_bump=0.06,
        )
        out["aw_accent_champagne_bronze"] = make_sc_4k_panel_material(
            "SOV7_aw_accent_champagne_bronze", "sc_hull_panel_light_4k",
            tint=(0.46, 0.36, 0.21), uv_scale=0.30,
            rough_min=0.55, rough_max=0.72, metallic_scale=1.10, metallic_bias=0.22,
            specular=0.30, normal_strength=0.72, ao_strength=0.48, edge_wear=0.18, micro_bump=0.045,
        )
        out["aw_accent_deep_teal"] = make_sc_4k_panel_material(
            _SOV7_SC_EXT_OVERRIDES["aw_accent_deep_teal"], "sc_hull_panel_light_4k",
            tint=(0.18, 0.34, 0.40), uv_scale=0.24,
            rough_min=0.58, rough_max=0.78, metallic_scale=0.45, metallic_bias=0.02,
            specular=0.26, normal_strength=0.76, ao_strength=0.48, edge_wear=0.18, micro_bump=0.045,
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
            _tune_ao_distance(out[k], 0.78)

        # Crystal-clear smoked armored bridge glass outside + 97% clear reflection-free inside Bridge POV!
        _build_crystal_canopy_shader(out["aw_bridge_glass_smoked"], stealth_tint=False)

        reg_mat = _make_atlas_material(
            "SOV7_aw_sovereign_registry", decal_path, emission_strength=0.0, roughness=0.74, base_mult=0.92,
        )
        if reg_mat.use_nodes:
            for n in reg_mat.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED" and n.inputs.get("Specular IOR Level") is not None:
                    n.inputs["Specular IOR Level"].default_value = 0.22
        enforce_zero_clearcoat_material(reg_mat)
        out["aw_sovereign_registry"] = reg_mat

        kit_mats = build_sovereign_v7_ext_materials(uv_scale=0.22, panel_normal_strength=0.84, ao_strength=0.48)
        for m in list(out.values()) + list(kit_mats.values()):
            enforce_zero_clearcoat_material(m)
        return out, kit_mats

    # -----------------------------------------------------------------------
    # 1. VAULTED CURVED SAUCER CARAPACE W/ GENUINE 0.30M SPLIT RECESSED BAYS!
    # -----------------------------------------------------------------------
    def _build_curved_saucer_upper_carapace(b: SovereignV7Builder) -> None:
        """Sculpts Sovereign V7's broad curved vaulted upper saucer carapace with GENUINE 0.30 m deep
        split-carapace mechanical cutouts cradling bespoke `auv7_sov_split_carapace_truss_bay` &
        compound-curved `auv7_sov_vaulted_saucer_arch_rib` assemblies!"""
        def _saucer_c_arch_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
            x, yp, ys, zc, zl, zt, y_tk, z_ic, y_in = st
            outer = [
                (x, -y_tk,      zt),
                (x, -ys * 0.84, zt + 0.34),
                (x, -ys * 1.00, zl),
                (x, -ys * 0.96, zl + 1.38),
                (x, -ys * 0.78, zc - 1.15),
                (x, -ys * 0.44, zc - 0.24),
                (x,  0.00,      zc + 0.14),
                (x, +yp * 0.44, zc - 0.24),
                (x, +yp * 0.78, zc - 1.15),
                (x, +yp * 0.96, zl + 1.38),
                (x, +yp * 1.00, zl),
                (x, +yp * 0.84, zt + 0.34),
                (x, +y_tk,      zt),
            ]
            inner = [
                (x, +y_in, zt + 0.15),
                (x, +y_in, z_ic),
                (x,  0.00, z_ic + 0.08),
                (x, -y_in, z_ic),
                (x, -y_in, zt + 0.15),
            ]
            return outer + inner

        b.loft_sections(
            [_saucer_c_arch_ring(st) for st in SAUCER_STATIONS],
            mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=True,
        )

        def _interp_saucer(xv: float) -> tuple[float, float, float, float, float]:
            for i in range(len(SAUCER_STATIONS) - 1):
                a, c = SAUCER_STATIONS[i], SAUCER_STATIONS[i + 1]
                if a[0] <= xv <= c[0]:
                    t = (xv - a[0]) / max(1e-6, c[0] - a[0])
                    return (
                        _lerp(a[1], c[1], t), _lerp(a[2], c[2], t),
                        _lerp(a[3], c[3], t), _lerp(a[4], c[4], t), _lerp(a[5], c[5], t),
                    )
            s = SAUCER_STATIONS[0] if xv < SAUCER_STATIONS[0][0] else SAUCER_STATIONS[-1]
            return (s[1], s[2], s[3], s[4], s[5])

        def _chalk_curved_bay(
            x0: float,
            x1: float,
            side: float,
            t_off: float = 0.28,
            thick: float = 0.30,
            mat: str = "aw_hull_pearl_titanium",
            u_min: float = 0.0,
            u_max: float = 1.0,
            n_arc: int = 9,
        ) -> None:
            """Swept super-elliptical curved warm-chalk saucer shell supporting partial `u_min..u_max`
            arcs to physically SPLIT the carapace around genuine 0.30m deep recessed mechanical bays!"""
            xs = [x0 + (x1 - x0) * (k / 4.0) for k in range(5)]
            secs = []
            for xv in xs:
                yp, ys, zc, zl, _zt = _interp_saucer(xv)
                ym = yp if side > 0 else ys
                z0 = zl + 0.12
                zh = (zc + 0.14) - z0
                y_base = ym * 1.005 + t_off
                y_top = ym * 0.16 + t_off * 0.4
                pts_o, pts_i = [], []
                for k in range(n_arc):
                    u = _lerp(u_min, u_max, k / max(1, n_arc - 1))
                    ang = u * (math.pi * 0.48)
                    cy = math.pow(max(0.0, math.cos(ang)), 0.84)
                    sz = math.pow(max(0.0, math.sin(ang)), 0.88)
                    yy = y_top + (y_base - y_top) * cy
                    zz = z0 + zh * sz
                    ny = max(0.14, cy)
                    nz = max(0.14, sz)
                    nl = math.hypot(ny, nz)
                    ny, nz = ny / nl, nz / nl
                    pts_o.append((xv, side * yy, zz))
                    pts_i.append((xv, side * (yy - ny * thick), zz - nz * thick))
                ring = pts_o + list(reversed(pts_i))
                secs.append(ring if side > 0 else list(reversed(ring)))
            b.loft_sections(secs, mat=mat, bucket="plate", cap_start=True, cap_end=True)

        # 4 Terraced Warm-Chalk Ceramic Carapace Shells w/ Genuine 0.30 m Deep Split Cutouts in Bays #2 & #3!
        for side in (-1.0, +1.0):
            # Bay #1 (aft): broad clean curved warm-chalk rest area
            _chalk_curved_bay(-18.6, -13.6, side, t_off=0.22, thick=0.28, mat="aw_hull_pearl_titanium")

            # Bay #2 (-12.6..-5.6): SPLIT around 0.30m deep recessed curved pocket (-11.6..-6.8, u=0.50..0.74)!
            _chalk_curved_bay(-12.6, -11.6, side, t_off=0.28, thick=0.30, mat="aw_hull_pearl_titanium")
            _chalk_curved_bay(-6.8,  -5.6,  side, t_off=0.28, thick=0.30, mat="aw_hull_pearl_titanium")
            _chalk_curved_bay(-11.6, -6.8,  side, t_off=0.28, thick=0.30, mat="aw_hull_pearl_titanium", u_min=0.00, u_max=0.50, n_arc=6)
            _chalk_curved_bay(-11.6, -6.8,  side, t_off=0.28, thick=0.30, mat="aw_hull_pearl_titanium", u_min=0.74, u_max=1.00, n_arc=4)
            _chalk_curved_bay(-11.55, -6.85, side, t_off=-0.02, thick=0.08, mat="aw_armor_carbon", u_min=0.48, u_max=0.76, n_arc=5)

            # Bay #3 (-4.6..+3.2): Flush inlaid naval-teal fascia (ZERO coplanar Z-fighting!) + SPLIT 0.30m deep cutout!
            _chalk_curved_bay(-4.60, -3.92, side, t_off=0.28, thick=0.30, mat="aw_hull_pearl_titanium")
            _chalk_curved_bay(-3.84, -2.54, side, t_off=0.28, thick=0.30, mat="aw_accent_deep_teal")
            _chalk_curved_bay(-2.46, -2.30, side, t_off=0.28, thick=0.30, mat="aw_hull_pearl_titanium")
            _chalk_curved_bay(+2.3,  +3.2,  side, t_off=0.28, thick=0.30, mat="aw_hull_pearl_titanium")
            _chalk_curved_bay(-2.3,  +2.3,  side, t_off=0.28, thick=0.30, mat="aw_hull_pearl_titanium", u_min=0.00, u_max=0.50, n_arc=6)
            _chalk_curved_bay(-2.3,  +2.3,  side, t_off=0.28, thick=0.30, mat="aw_hull_pearl_titanium", u_min=0.74, u_max=1.00, n_arc=4)
            _chalk_curved_bay(-2.25, +2.25, side, t_off=-0.02, thick=0.08, mat="aw_armor_carbon", u_min=0.48, u_max=0.76, n_arc=5)

            # Bay #4 (fore): broad clean curved warm-chalk rest area + flush recessed bow/stern RCS thruster wells
            _chalk_curved_bay(+4.2, +10.8, side, t_off=0.22, thick=0.28, mat="aw_hull_pearl_titanium")
            for rx_s, ry_s, rz_s in ((+8.4, 8.85, 4.95), (-15.8, 8.95, 4.85)):
                b.chamfer_box((rx_s, side * ry_s, rz_s), (1.35, 0.24, 0.72), cut=0.04, mat="aw_armor_carbon", bucket="mech")
                for dx_n in (-0.34, +0.34):
                    b.cylinder((rx_s + dx_n, side * (ry_s + 0.04), rz_s), 0.14, 0.16, "aw_titanium_bare", segs=14,
                               bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))

            # Deep overhanging naval-slate equator rub-rail belt & restrained oxidized aged-bronze pinstripe
            belt_xs = [-18.5, -14.5, -9.5, -3.5, +2.5, +7.5, +11.0]
            belt_secs = []
            for xv in belt_xs:
                yp, ys, _zc, zl, _zt = _interp_saucer(xv)
                ym = (yp if side > 0 else ys) + 0.24
                ring = [
                    (xv, side * (ym - 0.34), zl - 0.36),
                    (xv, side * (ym + 0.08), zl - 0.16),
                    (xv, side * (ym + 0.12), zl + 0.32),
                    (xv, side * (ym - 0.30), zl + 0.44),
                ]
                belt_secs.append(ring if side > 0 else list(reversed(ring)))
            b.loft_sections(belt_secs, mat="aw_hull_naval_slate", bucket="heavy", cap_start=True, cap_end=True)

            for k in range(len(belt_xs) - 1):
                x0, x1 = belt_xs[k], belt_xs[k + 1]
                p0, p1 = _interp_saucer(x0), _interp_saucer(x1)
                ym0 = (p0[0] if side > 0 else p0[1]) + 0.34
                ym1 = (p1[0] if side > 0 else p1[1]) + 0.34
                b.beam((x0, side * ym0, p0[3] + 0.10), (x1, side * ym1, p1[3] + 0.10), 0.075, 0.11,
                       "aw_accent_champagne_bronze", bucket="mech")

        # Carved 3D Recessed Central Dorsal Machinery Spine Channel conforming organically along saucer crown!
        spine_xs = [-17.0, -14.2, -10.5, -4.0, +2.5, +6.6, +9.4]
        bed_secs = []
        for xv in spine_xs:
            _yp, _ys, zc, _zl, _zt = _interp_saucer(xv)
            bed_secs.append([
                (xv, -1.55, zc - 0.12), (xv, +1.55, zc - 0.12),
                (xv, +1.55, zc + 0.04), (xv, -1.55, zc + 0.04),
            ])
        b.loft_sections(bed_secs, mat="aw_armor_carbon", bucket="heavy", cap_start=True, cap_end=True)

        for sy in (-1.0, +1.0):
            coam_secs, cap_secs = [], []
            for xv in spine_xs:
                _yp, _ys, zc, _zl, _zt = _interp_saucer(xv)
                r1 = [
                    (xv, sy * 1.24, zc - 0.08), (xv, sy * 2.12, zc - 0.18),
                    (xv, sy * 2.04, zc + 0.28), (xv, sy * 1.28, zc + 0.32),
                ]
                r2 = [
                    (xv, sy * 1.56, zc + 0.28), (xv, sy * 2.04, zc + 0.25),
                    (xv, sy * 1.98, zc + 0.35), (xv, sy * 1.60, zc + 0.37),
                ]
                coam_secs.append(r1 if sy > 0 else list(reversed(r1)))
                cap_secs.append(r2 if sy > 0 else list(reversed(r2)))
            b.loft_sections(coam_secs, mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=True)
            b.loft_sections(cap_secs, mat="aw_hull_pearl_titanium", bucket="plate", cap_start=True, cap_end=True)
            for k in range(len(spine_xs) - 1):
                x0, x1 = spine_xs[k], spine_xs[k + 1]
                z0, z1 = _interp_saucer(x0)[2] + 0.33, _interp_saucer(x1)[2] + 0.33
                b.beam((x0, sy * 1.26, z0), (x1, sy * 1.26, z1), 0.055, 0.055, "aw_accent_champagne_bronze", bucket="fine")

        for rx in (-13.6, -8.5, +2.0, +6.2, +9.1):
            zc = _interp_saucer(rx)[2]
            b.chamfer_box((rx, 0.0, zc + 0.18), (0.46, 3.60, 0.24), cut=0.06, mat="aw_hull_tactical_charcoal", bucket="mech")
            b.box((rx, 0.0, zc + 0.32), (0.18, 3.20, 0.03), "aw_accent_champagne_bronze", bucket="fine")

        # Elevated octagonal barbette plinth & offset aft starboard sensor terrace plinth
        b.chamfer_box((-5.80, +0.55, +8.68), (4.20, 4.20, 0.72), cut=0.92, mat="aw_hull_tactical_charcoal", bucket="heavy")
        b.chamfer_box((-5.80, +0.55, +9.02), (3.65, 3.65, 0.16), cut=0.78, mat="aw_accent_champagne_bronze", bucket="mech")
        b.chamfer_box((-10.40, -4.85, +7.65), (4.10, 3.40, 0.85), cut=0.45, mat="aw_hull_battleship_grey", bucket="heavy")
        b.box((-10.40, -4.85, +8.09), (3.50, 2.80, 0.05), "aw_accent_deep_teal", bucket="fine")
        b.registry_quad((+14.8, +7.65, +5.05), 2.80, 0.70, facing="+Y", tilt_x=-0.16, yaw_z=+0.18)

        # Curved underside structural ribs bracing wide saucer overhang into slimmer salvage keel
        for rib_x in (-15.5, -10.5, -5.5, -0.5, +4.5, +9.0):
            yp, ys, _zc, _zl, zt = _interp_saucer(rib_x)
            for side in (-1.0, +1.0):
                ym = yp if side > 0 else ys
                b.beam((rib_x, side * 5.05, +1.55), (rib_x, side * (ym * 0.90), zt + 0.42), 0.34, 0.42,
                       "aw_hull_tactical_charcoal", bucket="heavy")
                b.beam((rib_x, side * 5.15, +2.35), (rib_x, side * (ym * 0.72), zt + 0.12), 0.22, 0.26,
                       "aw_titanium_bare", bucket="mech")

    # -----------------------------------------------------------------------
    # 2. OFFSET STARBOARD PANORAMIC BRIDGE WING & PORT GRAVIMETRIC PROW
    # -----------------------------------------------------------------------
    def _build_asymmetric_bow_bridge_and_prow(b: SovereignV7Builder) -> None:
        """Sculpts Sovereign V7's asymmetric horseshoe bow: Starboard Cantilevered Panoramic Bridge
        (100% unobstructed Bridge POV!) balanced on Port by the Armored Gravimetric Sensor Prow."""
        by = BRIDGE_CY

        # A. Starboard Cantilevered Bridge Chin Deck (strictly <= Z=+3.30 m!)
        bridge_chin_secs = [
            [(+10.0, by - 4.75, +2.85), (+10.0, by - 5.10, +3.30), (+10.0, by + 4.45, +3.30),
             (+10.0, by + 4.10, +2.75), (+10.0, by + 2.40, +1.95), (+10.0, by - 2.80, +1.95)],
            [(+14.8, by - 5.55, +2.82), (+14.8, by - 5.95, +3.30), (+14.8, by + 4.55, +3.30),
             (+14.8, by + 4.20, +2.75), (+14.8, by + 2.25, +2.05), (+14.8, by - 3.25, +2.05)],
            [(+18.4, by - 5.45, +2.86), (+18.4, by - 5.85, +3.30), (+18.4, by + 4.40, +3.30),
             (+18.4, by + 4.05, +2.80), (+18.4, by + 2.05, +2.18), (+18.4, by - 3.10, +2.18)],
            [(+20.8, by - 4.55, +2.92), (+20.8, by - 4.92, +3.30), (+20.8, by + 3.85, +3.30),
             (+20.8, by + 3.55, +2.88), (+20.8, by + 1.75, +2.38), (+20.8, by - 2.45, +2.38)],
            [(+22.4, by - 3.25, +2.98), (+22.4, by - 3.58, +3.30), (+22.4, by + 3.05, +3.30),
             (+22.4, by + 2.75, +2.96), (+22.4, by + 1.35, +2.55), (+22.4, by - 1.65, +2.55)],
            [(+23.2, by - 1.95, +3.04), (+23.2, by - 2.22, +3.30), (+23.2, by + 2.12, +3.30),
             (+23.2, by + 1.88, +3.02), (+23.2, by + 0.92, +2.68), (+23.2, by - 1.05, +2.68)],
        ]
        b.loft_sections(bridge_chin_secs, mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=True)
        b.chamfer_box((+16.6, by, +3.24), (12.6, 10.2, 0.14), cut=1.95, mat="aw_deck_titanium_plate", bucket="plate")
        for dy_k in (-1.4, +1.4):
            b.beam((+11.2, by + dy_k, +0.45), (+18.6, by + dy_k, +2.28), 0.42, 0.56, "aw_hull_tactical_charcoal", bucket="heavy")
            b.beam((+12.2, by + dy_k, +1.35), (+20.4, by + dy_k, +2.62), 0.24, 0.30, "aw_titanium_bare", bucket="mech")

        # Overhanging Warm-Chalk Bridge Brow Roof Cap (strictly >= Z=+6.52 m, carrying bespoke brow housing!)
        bridge_roof_secs = [
            [(+10.0, by - 5.10, +6.52), (+10.0, by - 4.65, +7.34), (+10.0, by - 1.00, +7.50),
             (+10.0, by + 1.00, +7.50), (+10.0, by + 4.15, +7.34), (+10.0, by + 4.45, +6.52)],
            [(+14.8, by - 5.95, +6.52), (+14.8, by - 5.35, +7.26), (+14.8, by - 1.00, +7.42),
             (+14.8, by + 1.00, +7.42), (+14.8, by + 4.45, +7.22), (+14.8, by + 4.75, +6.52)],
            [(+18.4, by - 5.88, +6.52), (+18.4, by - 5.20, +7.16), (+18.4, by - 0.96, +7.32),
             (+18.4, by + 0.96, +7.32), (+18.4, by + 4.35, +7.14), (+18.4, by + 4.65, +6.52)],
            [(+20.8, by - 4.95, +6.52), (+20.8, by - 4.30, +7.08), (+20.8, by - 0.88, +7.22),
             (+20.8, by + 0.88, +7.22), (+20.8, by + 3.65, +7.06), (+20.8, by + 3.95, +6.52)],
            [(+22.4, by - 3.60, +6.52), (+22.4, by - 3.05, +6.98), (+22.4, by - 0.72, +7.10),
             (+22.4, by + 0.72, +7.10), (+22.4, by + 2.75, +6.96), (+22.4, by + 3.15, +6.52)],
            [(+23.3, by - 2.25, +6.52), (+23.3, by - 1.85, +6.90), (+23.3, by - 0.42, +6.99),
             (+23.3, by + 0.42, +6.99), (+23.3, by + 1.80, +6.88), (+23.3, by + 2.15, +6.52)],
        ]
        b.loft_sections(bridge_roof_secs, mat="aw_hull_pearl_titanium", bucket="plate", cap_start=True, cap_end=True)
        b.box((+22.9, by, +6.58), (0.30, 3.95, 0.08), "aw_accent_champagne_bronze", bucket="mech")

        # Pressurized Side & Aft Armored Bridge Enclosure Cheek Walls
        b.chamfer_box((+11.35, by - 2.35, +4.92), (0.36, 5.50, 3.30), cut=0.05, mat="aw_hull_battleship_grey", bucket="heavy")
        b.chamfer_box((+14.85, by - 5.38, +4.92), (9.60, 0.56, 3.30), cut=0.08, mat="aw_hull_pearl_titanium", bucket="heavy")
        b.box((+13.95, by - 5.68, +6.02), (6.80, 0.035, 0.20), "aw_accent_champagne_bronze", bucket="fine")
        b.box((+13.95, by - 5.68, +3.65), (6.80, 0.035, 0.32), "aw_accent_deep_teal", bucket="fine")
        b.registry_quad((+13.85, by - 5.70, +4.98), 3.30, 0.82, facing="-Y")
        b.chamfer_box((+14.95, by + 4.18, +4.92), (8.90, 0.48, 3.30), cut=0.08, mat="aw_hull_battleship_grey", bucket="heavy")
        b.chamfer_box((+11.20, -1.15, +3.18), (3.80, 4.80, 0.26), cut=0.20, mat="aw_deck_titanium_plate", bucket="plate")
        b.chamfer_box((+11.20, -1.15, +6.66), (3.80, 4.80, 0.28), cut=0.20, mat="aw_hull_battleship_grey", bucket="heavy")

        # Wide-Span Unobstructed Panoramic Bridge Glazing (ZERO mullions inside +/-35 deg -> 100.0% BVH clear!)
        # Replaces narrow-mullion kit bays whose internal pillars sat at +/-12 deg inside pilot's center cone.
        arc_cx = +17.50
        rx_g = 5.35
        ry_port = 4.25
        ry_stbd = 5.20
        ang_posts = (-68.0, -28.0, +28.0, +68.0)
        z_sill, z_mid, z_head = UPPER_DECK_Z + 0.72, UPPER_DECK_Z + 1.65, UPPER_DECK_Z + 3.16

        def _arc_pt(ang_rad: float, r_off: float, z_val: float) -> tuple[float, float, float]:
            ca, sa = math.cos(ang_rad), math.sin(ang_rad)
            ry_eff = ry_port if sa >= 0.0 else ry_stbd
            return (arc_cx + ca * (rx_g + r_off), by + sa * (ry_eff + r_off), z_val)

        for k in range(len(ang_posts) - 1):
            a0, a1 = math.radians(ang_posts[k]), math.radians(ang_posts[k + 1])
            n_sub = 6 if k == 1 else 4
            g_secs = []
            for s in range(n_sub + 1):
                ang = _lerp(a0, a1, s / n_sub)
                g_secs.append([
                    _arc_pt(ang, -0.10, z_sill),
                    _arc_pt(ang, +0.12, z_mid),
                    _arc_pt(ang, -0.04, z_head),
                ])
            b.loft_sections(g_secs, mat="aw_bridge_glass_smoked", bucket="raw",
                            cap_start=False, cap_end=False, closed_ring=False)

        for ang_d in ang_posts:
            ar = math.radians(ang_d)
            p_lo = _arc_pt(ar, -0.10, UPPER_DECK_Z)
            p_md = _arc_pt(ar, +0.12, z_mid)
            p_hi = _arc_pt(ar, -0.04, z_head + 0.06)
            b.beam(p_lo, p_md, 0.22, 0.22, "aw_int_slate_frame", bucket="heavy")
            b.beam(p_md, p_hi, 0.20, 0.20, "aw_int_slate_frame", bucket="heavy")
            b.beam(p_lo, p_md, 0.07, 0.26, "aw_accent_champagne_bronze", bucket="fine")
            b.beam(p_md, p_hi, 0.06, 0.24, "aw_accent_champagne_bronze", bucket="fine")

        # Low sculpted sill coaming & upper warm-cove brow trim strictly outside (-12 deg .. +24 deg) sight cone!
        for k in range(14):
            a0 = math.radians(_lerp(-68.0, +68.0, k / 14.0))
            a1 = math.radians(_lerp(-68.0, +68.0, (k + 1) / 14.0))
            b.beam(_arc_pt(a0, -0.12, UPPER_DECK_Z + 0.36), _arc_pt(a1, -0.12, UPPER_DECK_Z + 0.36),
                   0.34, 0.72, "aw_int_slate_frame", bucket="heavy")
            b.beam(_arc_pt(a0, -0.10, z_sill - 0.04), _arc_pt(a1, -0.10, z_sill - 0.04),
                   0.28, 0.08, "aw_hull_battleship_grey", bucket="mech")
            b.beam(_arc_pt(a0, -0.22, z_sill - 0.02), _arc_pt(a1, -0.22, z_sill - 0.02),
                   0.04, 0.04, "aw_accent_champagne_bronze", bucket="fine")
            b.beam(_arc_pt(a0, -0.06, z_head + 0.02), _arc_pt(a1, -0.06, z_head + 0.02),
                   0.24, 0.14, "aw_int_slate_frame", bucket="heavy")

        # B. Balancing Port Bow — Armored Gravimetric Survey Sensor Prow
        port_prow_secs = [
            [(+10.4, +1.85, +2.75), (+10.4, +1.85, +6.75), (+10.4, +4.80, +7.32),
             (+10.4, +8.45, +6.45), (+10.4, +9.15, +4.55), (+10.4, +7.65, +3.15), (+10.4, +4.80, +2.55)],
            [(+14.4, +1.85, +2.85), (+14.4, +1.85, +6.10), (+14.4, +4.65, +6.55),
             (+14.4, +7.65, +5.75), (+14.4, +8.15, +4.40), (+14.4, +6.65, +3.25), (+14.4, +4.45, +2.70)],
            [(+17.8, +2.35, +3.25), (+17.8, +2.35, +5.25), (+17.8, +4.65, +5.50),
             (+17.8, +6.55, +4.95), (+17.8, +6.80, +4.25), (+17.8, +5.65, +3.45), (+17.8, +4.10, +3.15)],
            [(+19.2, +3.05, +3.65), (+19.2, +3.05, +4.65), (+19.2, +4.65, +4.78),
             (+19.2, +5.65, +4.48), (+19.2, +5.80, +4.15), (+19.2, +5.05, +3.72), (+19.2, +4.05, +3.62)],
        ]
        b.loft_sections(port_prow_secs, mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=True)
        b.chamfer_box((+14.8, +5.10, +6.22), (6.40, 4.95, 0.30), cut=0.65, mat="aw_hull_pearl_titanium",
                      bucket="plate", rot=(0.0, 0.14, 0.0))
        b.box((+14.8, +5.10, +6.40), (4.60, 0.44, 0.03), "aw_accent_deep_teal", bucket="fine", rot=(0.0, 0.14, 0.0))
        b.chamfer_box((+19.35, +4.55, +4.18), (0.65, 2.25, 0.88), cut=0.14, mat="aw_hull_tactical_charcoal", bucket="heavy")
        b.cylinder((+19.72, +4.10, +4.20), 0.24, 0.22, "aw_accent_champagne_bronze", segs=22, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((+19.82, +4.10, +4.20), 0.16, 0.08, "aw_emi_cyan_holo", segs=20, bucket="raw",
                   rot=(0.0, math.pi * 0.5, 0.0))
        for az in (+3.95, +4.42):
            b.cylinder((+20.25, +5.15, az), 0.036, 1.85, "aw_titanium_bare", segs=12, bucket="smooth",
                       rot=(0.0, math.pi * 0.5, 0.0))

    # -----------------------------------------------------------------------
    # 3. RECESSED DEEP SALVAGE KEEL, ARTICULATED ARMS & LOWERED RAMP
    # -----------------------------------------------------------------------
    def _build_sovereign_v7_ramp_geometry(b: SovereignV7Builder) -> None:
        """Builds Sovereign V7's lowered aft salvage loading ramp (grounded at Z = -3.40 m!)."""
        p_hinge = Vector((-15.50, 0.0, -0.06))
        p_tip = Vector((-21.65, 0.0, GROUND_Z + 0.08))
        d_ramp = p_tip - p_hinge
        ramp_len = d_ramp.length
        ramp_pitch = math.atan2(d_ramp.z, -d_ramp.x)
        ramp_mid = (p_hinge + p_tip) * 0.5
        b.push_tr((ramp_mid.x, ramp_mid.y, ramp_mid.z), (0.0, ramp_pitch, 0.0))
        b.chamfer_box((0.0, 0.0, 0.0), (ramp_len, 4.45, 0.18), cut=0.04, mat="aw_deck_titanium_plate", bucket="heavy")
        for ci in range(12):
            cx = -ramp_len * 0.44 + ci * (ramp_len * 0.88 / 11.0)
            b.box((cx, 0.0, +0.105), (0.14, 3.85, 0.032), "aw_hull_tactical_charcoal", bucket="fine")
        for sy_curb in (-2.12, +2.12):
            b.chamfer_box((0.0, sy_curb, +0.14), (ramp_len * 0.96, 0.22, 0.26), cut=0.04,
                          mat="aw_hull_battleship_grey", bucket="mech")
            b.box((0.0, sy_curb * 0.95, +0.28), (ramp_len * 0.90, 0.05, 0.025), "aw_accent_champagne_bronze", bucket="fine")
        b.pop_xform()

    def _build_sovereign_v7_piston_x(pb: SovereignV7Builder, plen: float, barrel_r: float = 0.115) -> None:
        """Builds a +X-aligned two-stage Aurelian telescopic hydraulic piston using native `aw_*` slots."""
        xmid = plen * 0.54
        pb.tube((0.0, 0.0, 0.0), (xmid, 0.0, 0.0), barrel_r, "aw_hull_tactical_charcoal", segs=18, bucket="smooth")
        pb.tube((xmid - barrel_r * 1.1, 0.0, 0.0), (xmid + barrel_r * 0.5, 0.0, 0.0), barrel_r * 1.16, "aw_accent_champagne_bronze", segs=16, bucket="mech")
        pb.tube((xmid, 0.0, 0.0), (plen, 0.0, 0.0), barrel_r * 0.56, "aw_chrome_rod", segs=16, bucket="smooth")
        for ex in (0.0, plen):
            pb.sphere((ex, 0.0, 0.0), barrel_r * 0.90, "aw_titanium_bare", u_segs=12, v_segs=10, bucket="smooth")

    def _build_recessed_salvage_keel_and_arms(
        b: SovereignV7Builder,
        *,
        include_moving_parts: bool = True,
    ) -> None:
        """Sculpts Sovereign V7's slimmer recessed salvage keel core, twin articulated hydraulic
        salvage grappler & plasma-cutter arms, and lowered aft hydraulic cargo ramp."""
        keel_belly_secs = [
            [(-15.6, -3.95, -1.25), (-15.6, +3.95, -1.25), (-15.6, +5.05, -0.26), (-15.6, -5.05, -0.26)],
            [(-9.0,  -4.25, -1.58), (-9.0,  +4.25, -1.58), (-9.0,  +5.12, -0.26), (-9.0,  -5.12, -0.26)],
            [(+2.0,  -4.20, -1.58), (+2.0,  +4.20, -1.58), (+2.0,  +5.08, -0.26), (+2.0,  -5.08, -0.26)],
            [(+9.8,  -3.65, -1.32), (+9.8,  +3.65, -1.32), (+9.8,  +4.65, -0.24), (+9.8,  -4.65, -0.24)],
            [(+13.8, -2.55, -0.78), (+13.8, +2.55, -0.78), (+13.8, +3.45, +0.25), (+13.8, -3.45, +0.25)],
        ]
        b.loft_sections(keel_belly_secs, mat="aw_hull_tactical_charcoal", bucket="heavy", cap_start=True, cap_end=True)

        fwd_keel_secs = [
            [(+4.2,  -4.95, -0.26), (+4.2,  +4.95, -0.26), (+4.2,  +4.95, +3.08), (+4.2,  -4.95, +3.08)],
            [(+9.8,  -4.55, -0.24), (+9.8,  +4.55, -0.24), (+9.8,  +4.65, +3.02), (+9.8,  -4.65, +3.02)],
            [(+13.8, -3.40, +0.24), (+13.8, +3.40, +0.24), (+13.8, +3.55, +2.78), (+13.8, -3.55, +2.78)],
        ]
        b.loft_sections(fwd_keel_secs, mat="aw_hull_naval_slate", bucket="heavy", cap_start=True, cap_end=True)

        # Lower Keel Outer Pressure Bulkheads (bespoke `auv7_sov_salvage_keel_gantry_rib` bolts cleanly over flanks!)
        for side in (-1.0, +1.0):
            b.chamfer_box((-5.6, side * 4.98, +1.42), (20.0, 0.34, 3.36), cut=0.06,
                          mat="aw_hull_tactical_charcoal", bucket="heavy")
        b.chamfer_box((+4.4, 0.0, +3.08), (12.8, 10.2, 0.38), cut=0.06, mat="aw_hull_tactical_charcoal", bucket="heavy")
        for side in (-1.0, +1.0):
            b.chamfer_box((-15.50, side * 3.72, +1.50), (0.48, 2.55, 3.25), cut=0.06, mat="aw_hull_tactical_charcoal", bucket="heavy")
        b.chamfer_box((-15.50, 0.0, +3.18), (0.56, 9.80, 0.52), cut=0.08, mat="aw_hull_battleship_grey", bucket="heavy")
        b.stencil_quad((-15.80, 0.0, +3.18), 3.60, 0.22, region="hazard_chevrons", facing="-X")

        # Twin Underslung Articulated Hydraulic Salvage Grappler & Plasma-Cutter Arms
        for side in (-1.0, +1.0):
            sy = side * 2.85
            b.cylinder((+10.80, sy, -1.18), 0.78, 0.72, "aw_hull_battleship_grey", segs=22, bucket="heavy")
            b.ring((+10.80, sy, -1.52), 0.84, 0.62, 0.14, "aw_accent_champagne_bronze", segs=22, bucket="mech")

            p_sh = (+10.80, sy, -1.48)
            p_el = (+14.85, sy + side * 0.72, -1.96)
            p_wr = (+17.75, sy + side * 0.25, -1.35)
            b.beam(p_sh, p_el, 0.42, 0.50, "aw_hull_battleship_grey", bucket="heavy")
            b.beam((+11.20, sy, -0.96), (+13.95, sy + side * 0.56, -1.54), 0.16, 0.16, "aw_hull_tactical_charcoal", bucket="mech")
            b.cylinder((+13.20, sy + side * 0.42, -1.38), 0.068, 2.20, "aw_chrome_rod", segs=14, bucket="smooth",
                       rot=(0.0, math.pi * 0.5 + 0.18, side * 0.16))
            b.cylinder(p_el, 0.34, 0.68, "aw_hull_tactical_charcoal", segs=18, bucket="heavy", rot=(math.pi * 0.5, 0.0, 0.0))
            b.cylinder(p_el, 0.18, 0.78, "aw_accent_champagne_bronze", segs=16, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))

            b.beam(p_el, p_wr, 0.34, 0.38, "aw_hull_pearl_titanium", bucket="heavy")
            b.beam((+15.20, sy + side * 0.68, -2.28), (+17.20, sy + side * 0.36, -1.78), 0.11, 0.11, "aw_chrome_rod", bucket="mech")
            b.cylinder(p_wr, 0.28, 0.52, "aw_hull_tactical_charcoal", segs=18, bucket="heavy", rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((p_wr[0] + 0.24, p_wr[1], p_wr[2]), 0.32, 0.20, 0.10, "aw_accent_champagne_bronze", segs=18, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))

            if side > 0:
                for ang_d in (0.0, 120.0, 240.0):
                    ar = math.radians(ang_d)
                    cy, cz = math.cos(ar) * 0.24, math.sin(ar) * 0.24
                    j0 = (p_wr[0] + 0.28, p_wr[1] + cy, p_wr[2] + cz)
                    j1 = (p_wr[0] + 0.92, p_wr[1] + cy * 1.95, p_wr[2] + cz * 1.95)
                    j2 = (p_wr[0] + 1.48, p_wr[1] + cy * 0.85, p_wr[2] + cz * 0.85)
                    b.beam(j0, j1, 0.11, 0.14, "aw_hull_battleship_grey", bucket="mech")
                    b.beam(j1, j2, 0.09, 0.12, "aw_titanium_bare", bucket="mech")
                b.cylinder((p_wr[0] + 0.32, p_wr[1], p_wr[2]), 0.14, 0.08, "aw_emi_warm_cove", segs=16, bucket="raw",
                           rot=(0.0, math.pi * 0.5, 0.0))
            else:
                b.chamfer_box((p_wr[0] + 0.58, p_wr[1], p_wr[2]), (0.95, 0.56, 0.52), cut=0.10,
                              mat="aw_hull_battleship_grey", bucket="heavy")
                b.cylinder((p_wr[0] + 1.18, p_wr[1], p_wr[2]), 0.16, 0.55, "aw_titanium_heatblued", segs=18, bucket="mech",
                           rot=(0.0, math.pi * 0.5, 0.0))
                b.ring((p_wr[0] + 1.46, p_wr[1], p_wr[2]), 0.20, 0.11, 0.10, "aw_accent_champagne_bronze", segs=18, bucket="fine",
                       rot=(0.0, math.pi * 0.5, 0.0))
                b.cylinder((p_wr[0] + 1.44, p_wr[1], p_wr[2]), 0.10, 0.05, "aw_emi_cyan_holo", segs=16, bucket="raw",
                           rot=(0.0, math.pi * 0.5, 0.0))

        # Lowered Aft Ventral Cargo & Salvage Loading Ramp (grounded at Z = -3.40 m!)
        if include_moving_parts:
            _build_sovereign_v7_ramp_geometry(b)
            for sy_p in (-2.28, +2.28):
                b.beam((-15.55, sy_p, +2.35), (-18.60, sy_p, -1.65), 0.11, 0.11, "aw_chrome_rod", bucket="mech")
                b.beam((-15.55, sy_p, +2.35), (-16.85, sy_p, +0.62), 0.19, 0.19, "aw_hull_tactical_charcoal", bucket="mech")

        # Reinforced Quad Landing Gear Sponson Housings
        for gx, gy in ((+7.8, +5.8), (+7.8, -5.8), (-11.2, +6.3), (-11.2, -6.3)):
            b.chamfer_box((gx, gy, +1.05), (3.65, 2.55, 2.35), cut=0.28, mat="aw_hull_battleship_grey", bucket="heavy")
            b.chamfer_box((gx, gy, -0.18), (3.10, 2.25, 0.42), cut=0.24, mat="aw_hull_tactical_charcoal", bucket="heavy")
            b.beam((gx, gy * 0.72, +0.35), (gx, gy, +0.35), 0.55, 0.55, "aw_titanium_bare", bucket="heavy")

    # -----------------------------------------------------------------------
    # 4. SWEPT OUTRIGGER NACELLE PYLONS, STERN SPINE & INTERIOR SEALS
    # -----------------------------------------------------------------------
    def _build_outrigger_nacelle_pylons_and_stern(b: SovereignV7Builder) -> None:
        """Sculpts Sovereign V7's swept outrigger stern pylons carrying bespoke parabolic ion cowlings."""
        tail_secs = [
            [(-19.2, -5.6, +3.05), (-19.2, -7.8, +4.45), (-19.2, -4.8, +6.85), (-19.2, 0.0, +7.25),
             (-19.2, +4.8, +6.85), (-19.2, +7.8, +4.45), (-19.2, +5.6, +3.05)],
            [(-22.2, -3.4, +3.65), (-22.2, -4.6, +4.65), (-22.2, -2.9, +6.15), (-22.2, 0.0, +6.45),
             (-22.2, +2.9, +6.15), (-22.2, +4.6, +4.65), (-22.2, +3.4, +3.65)],
        ]
        b.loft_sections(tail_secs, mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=True)
        for sy_v in (-1.65, +1.65):
            b.ring((-22.35, sy_v, +4.85), 0.92, 0.62, 0.48, "aw_titanium_heatblued", segs=24, bucket="heavy",
                   rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((-22.20, sy_v, +4.85), 0.56, 0.14, "aw_emi_ion_cobalt", segs=22, bucket="raw",
                       rot=(0.0, math.pi * 0.5, 0.0))

        for side in (-1.0, +1.0):
            pylon_secs = [
                [(-12.2, side * 6.00, +4.60), (-15.8, side * 6.00, +6.25),
                 (-19.8, side * 6.00, +5.15), (-15.8, side * 6.00, +3.75)],
                [(-14.0, side * 8.85, +4.95), (-16.8, side * 8.85, +6.20),
                 (-20.6, side * 8.85, +5.25), (-16.8, side * 8.85, +4.10)],
                [(-15.6, side * 11.40, +5.05), (-17.8, side * 11.40, +6.05),
                 (-21.2, side * 11.40, +5.10), (-17.8, side * 11.40, +4.20)],
            ]
            b.loft_sections(
                pylon_secs if side < 0 else [list(reversed(s)) for s in pylon_secs],
                mat="aw_hull_pearl_titanium", bucket="heavy", cap_start=True, cap_end=True,
            )
            b.beam((-12.2, side * 6.00, +4.60), (-15.6, side * 11.40, +5.05), 0.24, 0.28,
                   "aw_accent_champagne_bronze", bucket="heavy")
            b.beam((-15.0, side * 5.20, +2.65), (-17.8, side * 11.40, +4.05), 0.42, 0.52,
                   "aw_hull_tactical_charcoal", bucket="heavy")
            # Sculpted Parabolic Forward Intake Cone feeding bespoke `auv7_sov_parabolic_ion_cowling`!
            nc_y = side * 11.65
            nc_z = +5.25
            nose_secs = [
                [(-17.0, nc_y - 2.18, nc_z - 1.72), (-17.0, nc_y + 2.18, nc_z - 1.72),
                 (-17.0, nc_y + 2.48, nc_z + 0.12), (-17.0, nc_y + 1.88, nc_z + 1.98),
                 (-17.0, nc_y - 1.88, nc_z + 1.98), (-17.0, nc_y - 2.48, nc_z + 0.12)],
                [(-14.4, nc_y - 1.65, nc_z - 1.25), (-14.4, nc_y + 1.65, nc_z - 1.25),
                 (-14.4, nc_y + 1.95, nc_z + 0.15), (-14.4, nc_y + 1.45, nc_z + 1.55),
                 (-14.4, nc_y - 1.45, nc_z + 1.55), (-14.4, nc_y - 1.95, nc_z + 0.15)],
                [(-12.4, nc_y - 0.85, nc_z - 0.65), (-12.4, nc_y + 0.85, nc_z - 0.65),
                 (-12.4, nc_y + 1.05, nc_z + 0.10), (-12.4, nc_y + 0.72, nc_z + 0.82),
                 (-12.4, nc_y - 0.72, nc_z + 0.82), (-12.4, nc_y - 1.05, nc_z + 0.10)],
            ]
            b.loft_sections(nose_secs, mat="aw_hull_pearl_titanium", bucket="plate", cap_start=True, cap_end=True)
            b.ring((-12.35, nc_y, nc_z + 0.10), 0.92, 0.56, 0.34, "aw_hull_tactical_charcoal", segs=22, bucket="heavy",
                   rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((-12.18, nc_y, nc_z + 0.10), 0.98, 0.88, 0.14, "aw_accent_champagne_bronze", segs=22, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))

    def _build_interior_architectural_seals(b: SovereignV7Builder) -> None:
        """Seals Officers' Mess, Captain's Ready Room & 2-Story Reactor Cathedral alcoves cleanly."""
        for rx in (+2.02, +5.98):
            b.chamfer_box((rx, +3.35, UPPER_DECK_Z + 1.64), (0.22, 2.75, 3.30), cut=0.03, mat="aw_int_slate_frame", bucket="heavy")
        b.chamfer_box((+4.00, +3.35, UPPER_DECK_Z + 3.24), (4.20, 2.75, 0.22), cut=0.03, mat="aw_int_slate_frame", bucket="heavy")

        for rx in (+2.02, +5.98):
            b.chamfer_box((rx, -3.35, UPPER_DECK_Z + 1.64), (0.22, 2.75, 3.30), cut=0.03, mat="aw_int_slate_frame", bucket="heavy")
        b.chamfer_box((+4.00, -3.35, UPPER_DECK_Z + 3.24), (4.20, 2.75, 0.22), cut=0.03, mat="aw_int_slate_frame", bucket="heavy")
        b.chamfer_box((+0.30, -3.22, UPPER_DECK_Z + 1.64), (3.40, 0.24, 3.30), cut=0.03, mat="aw_int_slate_frame", bucket="heavy")
        b.chamfer_box((+8.00, -2.85, UPPER_DECK_Z + 1.64), (3.80, 0.24, 3.30), cut=0.03, mat="aw_int_slate_frame", bucket="heavy")

        for side in (-1.0, +1.0):
            b.chamfer_box((-8.5, side * 3.45, -0.09), (13.0, 2.95, 0.18), cut=0.03, mat="aw_deck_titanium_plate", bucket="plate")
            b.chamfer_box((-8.5, side * 4.35, UPPER_DECK_Z - 0.10), (12.8, 1.35, 0.20), cut=0.03, mat="aw_deck_titanium_plate", bucket="plate")
        b.chamfer_box((-2.05, 0.0, +1.62), (0.32, 9.80, 3.30), cut=0.05, mat="aw_int_slate_frame", bucket="heavy")

    # -----------------------------------------------------------------------
    # 5. SPLIT MOVING PARTS & WALKABLE 2-DECK COLLISION PROXY (`sovereign_v7_c.glb`)
    # -----------------------------------------------------------------------
    def _build_sovereign_v7_split_hull_parts(
        partitioner: V7PartPartitioner,
        aw_mats: dict[str, bpy.types.Material],
    ) -> None:
        """Builds Sovereign V7's articulated salvage ramp, twin pistons (`+X`), and 4 capital gear bay doors."""
        uv_proj = lambda mesh_data: project_herringbone_torus_uvs(mesh_data, uv_per_meter=0.46, cylindrical_wrap=False)

        rb = SovereignV7Builder("sovereign_v7_ramp_salvage")
        _build_sovereign_v7_ramp_geometry(rb)
        partitioner.add_builder("ramp_salvage", rb, aw_mats, uv_proj_fn=uv_proj)

        for sy, pname in ((+1.0, "ramp_piston_port"), (-1.0, "ramp_piston_stbd")):
            plen = piston_length_m((-15.55, sy * 2.28, +2.35), (-18.60, sy * 2.28, -1.65))
            pb = SovereignV7Builder(f"sovereign_v7_{pname}")
            _build_sovereign_v7_piston_x(pb, plen, barrel_r=0.115)
            partitioner.add_builder(pname, pb, aw_mats)

        # 4 Hinged Capital Gear Bay Doors hanging open on outboard edges of the 4 gear sponsons
        for dname, gx, hy, side in (
            ("gear_fore_port_door", +7.80, +6.92, +1.0),
            ("gear_fore_stbd_door", +7.80, -6.92, -1.0),
            ("gear_aft_port_door", -11.20, +7.42, +1.0),
            ("gear_aft_stbd_door", -11.20, -7.42, -1.0),
        ):
            db = SovereignV7Builder(f"sovereign_v7_{dname}")
            db.chamfer_box((gx, hy, -1.46), (2.96, 0.14, 2.16), cut=0.03, mat="aw_hull_battleship_grey", bucket="heavy")
            db.chamfer_box((gx, hy - side * 0.06, -1.46), (2.68, 0.05, 1.88), cut=0.02, mat="aw_hull_tactical_charcoal", bucket="mech")
            for dx_rib in (-0.95, 0.0, +0.95):
                db.box((gx + dx_rib, hy - side * 0.09, -1.46), (0.14, 0.06, 1.84), "aw_titanium_bare", bucket="fine")
            db.cylinder((gx, hy, -0.38), 0.09, 2.86, "aw_accent_champagne_bronze", segs=16, bucket="mech",
                        rot=(0.0, math.pi * 0.5, 0.0))
            partitioner.add_builder(dname, db, aw_mats, uv_proj_fn=uv_proj)

    def _build_sovereign_v7_ramp_collision_mesh(aw_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        """Walkable moving collision proxy for Sovereign V7's aft salvage ramp (`sovereign_v7_ramp_salvage_c.glb`)."""
        cb = ShipKitBuilder("sovereign_v7_ramp_salvage_collision", slots=SOVEREIGN_V7_SLOTS)
        ramp_len = math.hypot(6.15, abs(GROUND_Z))
        ramp_pitch = math.atan2(abs(GROUND_Z), 6.15)
        cb.box((-18.58, 0.0, GROUND_Z * 0.5), (ramp_len, 4.45, 0.22), "aw_armor_carbon", bucket="raw",
               rot=(0.0, -ramp_pitch, 0.0))
        return cb.finish(aw_mats)

    def _build_sovereign_v7_collision_mesh(
        aw_mats: dict[str, bpy.types.Material],
        *,
        include_moving_parts: bool = True,
    ) -> bpy.types.Object:
        """Watertight walkable 2-deck interior + exterior collision proxy (`sovereign_v7_c.glb`)."""
        cb = ShipKitBuilder("sovereign_v7_collision", slots=SOVEREIGN_V7_SLOTS)
        # Lower deck Engineering Reactor floor + lowered Aft Salvage Ramp (omitted when split_parts=True!)
        cb.box((-8.50, 0.0, -0.30), (14.6, 10.2, 0.52), "aw_armor_carbon", bucket="raw")
        if include_moving_parts:
            ramp_len = math.hypot(6.15, abs(GROUND_Z))
            ramp_pitch = math.atan2(abs(GROUND_Z), 6.15)
            cb.box((-18.58, 0.0, GROUND_Z * 0.5), (ramp_len, 4.45, 0.22), "aw_armor_carbon", bucket="raw",
                   rot=(0.0, -ramp_pitch, 0.0))
        # Upper deck floor slab (Main Corridor + Mess + Ready Room + Starboard Offset Bridge + Reactor Mezzanine!)
        cb.box((+4.20, 0.0, UPPER_DECK_Z - 0.18), (12.8, 9.8, 0.34), "aw_armor_carbon", bucket="raw")
        cb.box((+16.6, BRIDGE_CY, UPPER_DECK_Z - 0.18), (12.8, 10.2, 0.34), "aw_armor_carbon", bucket="raw")
        # Port mezzanine continuous; Starboard mezzanine split cleanly around the stairwell opening (X in [-7.25, -4.05])
        # so ascending the stair ramp has full open headroom and steps flush onto the upper deck landing!
        cb.box((-8.50, +4.25, UPPER_DECK_Z - 0.16), (12.8, 1.85, 0.28), "aw_armor_carbon", bucket="raw")
        cb.box((-11.075, -4.25, UPPER_DECK_Z - 0.16), (7.65, 1.85, 0.28), "aw_armor_carbon", bucket="raw")
        cb.box((-3.075, -3.50, UPPER_DECK_Z - 0.16), (1.95, 3.35, 0.28), "aw_armor_carbon", bucket="raw")
        stair_len = math.hypot(3.20, UPPER_DECK_Z)
        stair_pitch = math.atan2(UPPER_DECK_Z, 3.20)
        cb.box((-5.65, -3.50, UPPER_DECK_Z * 0.5 - 0.10), (stair_len, 1.35, 0.22), "aw_armor_carbon", bucket="raw",
               rot=(0.0, -stair_pitch, 0.0))
        # Vaulted saucer upper carapace roof cap (leaving 2-story reactor atrium & upper deck open inside!)
        cb.box((-4.0, 0.0, +7.65), (30.0, 23.2, 1.50), "aw_armor_carbon", bucket="raw")
        cb.box((+16.6, BRIDGE_CY, +6.95), (12.8, 10.0, 0.78), "aw_armor_carbon", bucket="raw")
        # Outer keel walls + swept outrigger nacelles + quad landing gear columns (omitted when split_parts=True!)
        for sy in (-1.0, +1.0):
            cb.box((-5.6, sy * 5.20, +1.60), (20.2, 0.56, 3.40), "aw_armor_carbon", bucket="raw")
            cb.box((-18.2, sy * 11.65, +5.25), (10.8, 4.80, 4.20), "aw_armor_carbon", bucket="raw")
        if include_moving_parts:
            for gx, gy in ((+7.8, +5.8), (+7.8, -5.8), (-11.2, +6.3), (-11.2, -6.3)):
                cb.box((gx, gy, GROUND_Z * 0.5 - 0.10), (1.40, 1.40, abs(GROUND_Z) - 0.30), "aw_armor_carbon", bucket="raw")
        return cb.finish(aw_mats)

    # -----------------------------------------------------------------------
    # 6. KIT CACHES & MASTER ASSEMBLY
    # -----------------------------------------------------------------------
    def _get_aw_mesh(
        part_id: str,
        aw_mats: dict[str, bpy.types.Material],
        cache: dict[str, bpy.types.Mesh],
    ) -> bpy.types.Mesh:
        key = f"sov7_aw__{part_id}"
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

    def build_sovereign_v7_scene(
        scene: bpy.types.Scene,
        kit_cache: dict[str, bpy.types.Mesh] | None = None,
        export_glb: bool = True,
        export_kit: bool = False,
        out_dir: str = SOVEREIGN_V7_OUT_DIR,
        split_parts: bool = False,
    ) -> tuple[list[bpy.types.Object], dict[str, Any]]:
        """Assembles Sovereign V7 (vaulted saucer w/ arch-wrapped 4K UVs + 29 bespoke `auv7_sov_*` assemblies).

        When ``split_parts=True`` (opt-in Phase A Track A1), the 4 capital gear struts, 4 hinged
        gear bay doors, aft salvage ramp (+ walkable collider), and 2 telescopic ramp pistons are
        partitioned under ``parts/sovereign_v7_<part>.glb`` with zero triangle loss while default
        ``split_parts=False`` remains 100% backwards-compatible monolithic.
        """
        os.makedirs(out_dir, exist_ok=True)
        aw_mats, kit_mats = build_sovereign_v7_materials(out_dir)
        if kit_cache is None:
            kit_cache = {}

        if export_kit:
            _man, exported_meshes = build_and_export_varda_aurelian_v7_bespoke_kit(
                out_dir=VARDA_AURELIAN_V7_EXT_OUT_DIR, mats=kit_mats, keep_meshes=True, only_prefix="auv7_"
            )
            kit_cache.update(exported_meshes)

        partitioner: V7PartPartitioner | None = (
            V7PartPartitioner(build_sovereign_v7_articulation_plan(), out_dir) if split_parts else None
        )
        objs: list[bpy.types.Object] = []
        used_aw_parts: set[str] = set()

        # 1. Sculpted Vaulted Saucer + Salvage Keel + Offset Bridge + Pylons w/ Arch-Wrapped 4K UVs!
        b = SovereignV7Builder("sovereign_v7_hull_exterior")
        _build_curved_saucer_upper_carapace(b)
        _build_asymmetric_bow_bridge_and_prow(b)
        _build_recessed_salvage_keel_and_arms(b, include_moving_parts=not split_parts)
        _build_outrigger_nacelle_pylons_and_stern(b)
        _build_interior_architectural_seals(b)
        hull_obj = b.finish(aw_mats)
        project_herringbone_torus_uvs(
            hull_obj.data,
            uv_per_meter=0.46,
            cylindrical_wrap=True,
            arch_z_base=3.05,
            arch_radius_m=11.95,
        )
        objs.append(hull_obj)

        if partitioner is not None:
            _build_sovereign_v7_split_hull_parts(partitioner, aw_mats)

        # 2. Place All 29 Ship-Specific Bespoke `auv7_sov_*` Frigate Assemblies (ZERO generic stamps!)
        for spec in SOVEREIGN_V7_BESPOKE_PLACEMENTS:
            if split_parts and spec["part_id"] == "auv7_sov_defensive_turret_ring":
                # Guard both baked static defensive turret rings when split_parts=True so articulated
                # `SM_sovereign_v7_turret_{dorsal,port_bow}_defensive_{base,guns}` mount cleanly without clipping.
                continue
            mesh = get_varda_aurelian_bespoke_part_mesh(spec["part_id"], kit_mats, kit_cache, prefix="auv7")
            ob = _spawn(
                scene, mesh, f"sov7_bespoke_{spec['name']}",
                tuple(spec["pos"]), tuple(spec["rot_deg"]), tuple(spec["scale"]),
            )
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
            key = f"sov7_ty__{pid}"
            mesh = kit_cache.get(key)
            if mesh is None:
                obj_tmp, _sockets = build_ty_part(pid, mats=ty_aw_mats, livery="standard")
                mesh = obj_tmp.data
                mesh.name = key
                mesh.use_fake_user = True
                bpy.data.objects.remove(obj_tmp, do_unlink=True)
                kit_cache[key] = mesh
            ob = _spawn(scene, mesh, f"sov7_{name}", pos, rot_deg, scale)
            objs.append(ob)
            return ob

        def place_aw(
            pid: str,
            name: str,
            pos: tuple[float, float, float],
            rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
            scale: float | tuple[float, float, float] = 1.0,
            bucket: str | None = None,
        ) -> bpy.types.Object:
            used_aw_parts.add(pid)
            mesh = _get_aw_mesh(pid, aw_mats, kit_cache)
            ob = _spawn(scene, mesh, f"sov7_{name}", pos, rot_deg, scale)
            if partitioner is not None and bucket is not None:
                partitioner.add_object(bucket, ob)
            else:
                objs.append(ob)
            return ob

        # 3. Core Aurelian Frigate Hardware & Quad Grounded Heavy Landing Struts (Z = -3.400 m!)
        place_aw("aw_ext_conning_tower_radar_mast",    "aft_sensor_spire",  (-12.60, -4.85, +7.60), (0, 0, 0),   0.78)
        place_aw("aw_ext_escape_pod_launch_bank",      "port_escape_pods",  (+11.80, +8.45, +4.05), (0, 0, 166), 0.96)
        place_aw("aw_ext_prow_approach_chevron_block", "prow_chevron_arch", (+12.40, +0.45, +2.85), (0, 0, -90), 0.92)
        place_aw("aw_ext_vls_torpedo_silo_bay",        "dorsal_vls_probes", (+4.20,   0.00, +8.48), (0, 0, 0),   0.82)

        for lname, lx, ly, lrot in (
            ("gear_fore_port",  +7.80, +5.80, (0, 0, 0)),
            ("gear_fore_stbd",  +7.80, -5.80, (0, 0, 180)),
            ("gear_aft_port",  -11.20, +6.30, (0, 0, 0)),
            ("gear_aft_stbd",  -11.20, -6.30, (0, 0, 180)),
        ):
            lg = place_aw("aw_ext_capital_landing_strut", lname, (lx, ly, GROUND_Z), lrot, 0.98, bucket=lname)
            _ground_object_z(lg, GROUND_Z)

        # 4. Offset Starboard Panoramic Command Bridge (`aw_bridge_*`, Z = +3.30 m — 100% Clear POV!)
        # Wide-span glazing w/ mullions strictly outside +/-35 deg is sculpted in `_build_asymmetric_bow_bridge_and_prow`!
        place_aw("aw_int_naval_deck_grate_4m",    "bridge_deck_aft", (+14.8, BRIDGE_CY, UPPER_DECK_Z))
        place_aw("aw_int_naval_deck_grate_4m",    "bridge_deck_fwd", (+18.8, BRIDGE_CY, UPPER_DECK_Z))
        place_aw("aw_int_vaulted_ceiling_bay_4m", "bridge_ceil_aft", (+14.8, BRIDGE_CY, UPPER_DECK_Z))
        place_aw("aw_int_vaulted_ceiling_bay_4m", "bridge_ceil_fwd", (+18.8, BRIDGE_CY, UPPER_DECK_Z))

        place_aw("aw_bridge_fleet_holo_table",    "bridge_holo_table",  (+16.85, BRIDGE_CY,        UPPER_DECK_Z), (0, 0, -72))
        place_aw("aw_bridge_captains_throne",     "bridge_capt_throne", (+14.25, BRIDGE_CY - 1.10, UPPER_DECK_Z), (0, 0, -72))
        # Canonical seated pilot chair + HOTAS pedestal (scale=1.00, rake=16 deg, HOTAS +0.30 m fwd) behind naval helm wrap
        place_ty("ty_cockpit_pilot_seat",         "pilot_seat",         BRIDGE_SEAT_POS,                     (0, 0, -90), 1.00)
        place_ty("ty_cockpit_hotas_and_throttle", "pilot_hotas",        (+19.60, BRIDGE_CY, UPPER_DECK_Z),   (0, 0, -90), 1.00)
        place_aw("aw_bridge_helm_station_wrap",   "bridge_helm_wrap",   (+20.15, BRIDGE_CY, UPPER_DECK_Z),   (0, 0, -90), 1.00)
        place_aw("aw_bridge_cic_weapons_console", "bridge_cic_port",    (+18.20, BRIDGE_CY + 2.45, UPPER_DECK_Z), (0, 0, -122))
        place_aw("aw_bridge_cic_weapons_console", "bridge_cic_stbd",    (+18.20, BRIDGE_CY - 2.45, UPPER_DECK_Z), (0, 0, -58))
        place_aw("aw_bridge_overhead_status_bar", "bridge_status_bar",  (+18.25, BRIDGE_CY,        UPPER_DECK_Z + 2.94), (0, 0, -90))
        place_aw("aw_sys_cic_server_bank_s3",     "bridge_cic_servers", (+12.15, BRIDGE_CY - 3.85, UPPER_DECK_Z), (0, 0, -90))

        # 5. Main Upper Deck Corridor, Officers' Mess Lounge & Captain's Ready Room
        for cx in (+0.0, +4.0, +8.0):
            place_aw("aw_int_naval_deck_grate_4m",    f"spine_floor_{cx:+.0f}", (cx, 0.0, UPPER_DECK_Z))
            place_aw("aw_int_vaulted_ceiling_bay_4m", f"spine_ceil_{cx:+.0f}",  (cx, 0.0, UPPER_DECK_Z))

        place_aw("aw_int_naval_corridor_wall_4m",  "corr_wall_port_aft", (+0.0, +2.00, UPPER_DECK_Z))
        place_aw("aw_int_officers_mess_lounge_4m", "officers_mess",      (+4.0, +3.18, UPPER_DECK_Z))
        place_aw("aw_int_naval_corridor_wall_4m",  "corr_wall_port_fwd", (+8.0, +2.00, UPPER_DECK_Z))

        place_aw("aw_sys_life_support_plant_s3",    "bay_life_support",    (+0.45, -2.42, UPPER_DECK_Z), (0, 0, 180))
        place_aw("aw_int_captains_ready_room_4m",   "captains_ready_room", (+4.00, -3.12, UPPER_DECK_Z), (0, 0, 180))
        place_aw("aw_sys_breaker_switchboard_s3",   "bay_switchboard",     (+7.85, -2.04, UPPER_DECK_Z), (0, 0, 180))
        place_aw("aw_sys_capital_conduit_trunk_4m", "corr_trunk_aft",      (+0.00, -2.05, UPPER_DECK_Z + 2.66), (0, 0, 180))
        place_aw("aw_sys_capital_conduit_trunk_4m", "corr_trunk_fwd",      (+8.00, -2.05, UPPER_DECK_Z + 2.66), (0, 0, 180))

        place_aw("aw_int_armored_blast_bulkhead_4m", "bulkhead_eng_mezz",   (-2.05, 0.0, UPPER_DECK_Z))
        place_aw("aw_int_armored_blast_bulkhead_4m", "bulkhead_bridge_fwd", (+10.10, 0.0, UPPER_DECK_Z))

        # 6. 2-Story Engineering & Parabolic Reactor Cathedral (`Z = 0.00 .. +6.50 m`)
        for ex in (-4.5, -8.5, -12.5):
            place_aw("aw_int_naval_deck_grate_4m", f"eng_floor_{ex:+.0f}", (ex, 0.0, LOWER_DECK_Z))

        place_aw("aw_sys_reactor_cathedral_s3",    "reactor_cathedral_s3", (-10.65, +0.35, LOWER_DECK_Z), (0, 0, 18))
        place_aw("aw_sys_jump_drive_cathedral_s3", "jump_drive_s3",        (-11.40, -3.15, LOWER_DECK_Z), (0, 0, +62))
        place_aw("aw_sys_engine_control_console",  "engine_ctrl_console",  (-6.60,  +1.35, LOWER_DECK_Z), (0, 0, +114))

        place_aw("aw_sys_shield_array_s3",         "bay_shield_s3",     (-5.20,  +4.42, LOWER_DECK_Z), (0, 0, 0))
        place_aw("aw_sys_cryo_chiller_bank_s3",    "bay_cryo_s3",       (-8.00,  +4.42, LOWER_DECK_Z), (0, 0, 0))
        place_aw("aw_sys_turret_capacitor_s3",     "bay_capacitor_s3",  (-10.80, +4.42, LOWER_DECK_Z), (0, 0, 0))
        place_aw("aw_sys_capital_conduit_trunk_4m", "eng_trunk_port_1", (-6.00,  +4.78, +3.12), (0, 0, 0))
        place_aw("aw_sys_capital_conduit_trunk_4m", "eng_trunk_port_2", (-10.00, +4.78, +3.12), (0, 0, 0))

        for mx in (-5.5, -9.5, -13.0):
            place_aw("aw_int_naval_corridor_wall_4m", f"eng_up_wall_p_{mx:+.0f}", (mx, +4.82, UPPER_DECK_Z), (0, 0, 0))
            place_aw("aw_int_naval_corridor_wall_4m", f"eng_up_wall_s_{mx:+.0f}", (mx, -4.82, UPPER_DECK_Z), (0, 0, 180))
        place_aw("aw_int_hangar_gantry_catwalk_4m", "mezz_catwalk_port", (-9.60, +3.85, UPPER_DECK_Z), (0, 0, 0))
        place_aw("aw_int_hangar_gantry_catwalk_4m", "mezz_catwalk_stbd", (-10.40, -3.85, UPPER_DECK_Z), (0, 0, 180))
        place_aw("aw_int_double_deck_stairwell_4m", "eng_stairwell",     (-5.65, -3.50, LOWER_DECK_Z), (0, 0, 0),
                 (1.0, 1.0, UPPER_DECK_Z / 3.20))

        # 7. Hard Audits (Zero-Clearcoat + 3D BVH Offset Bridge Sightline) & GLB/Collision/Report Export
        audit_objs = objs + (partitioner.all_part_objects() if partitioner is not None else [])
        bpy.context.view_layer.update()
        cc_audit = enforce_and_audit_zero_clearcoat_objs(audit_objs)
        sight_audit = audit_cockpit_sightline(
            audit_objs,
            BRIDGE_EYE_POS,
            yaw_range_deg=(-24.0, +24.0),
            pitch_range_deg=(-6.0, +14.0),
            ignore_mat_substrings=("bridge_glass", "glass_clear", "canopy", "emi_"),
            max_dist=40.0,
        )

        if not cc_audit["zero_clearcoat_pass"]:
            raise RuntimeError(f"Sovereign V7 clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")
        if not sight_audit["center_cone_clear"] or float(sight_audit["clear_pct"]) < 95.0:
            raise RuntimeError(
                f"Sovereign V7 bridge BVH sightline FAILED: clear_pct={sight_audit['clear_pct']}% "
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

        glb_path = os.path.join(out_dir, "sovereign_v7_hull_static.glb" if split_parts else "sovereign_v7.glb")
        col_glb_path = os.path.join(out_dir, "sovereign_v7_c.glb")
        glb_info: dict[str, Any] = {}
        col_glb_info: dict[str, Any] = {}
        articulation_export: dict[str, Any] | None = None

        if export_glb:
            if partitioner is None:
                export_objs_glb(objs, glb_path)
                glb_info = inspect_glb_materials(glb_path)

            col_obj = _build_sovereign_v7_collision_mesh(aw_mats, include_moving_parts=not split_parts)
            ramp_col_obj = _build_sovereign_v7_ramp_collision_mesh(aw_mats) if partitioner is not None else None
            try:
                export_objs_glb([col_obj], col_glb_path)
                col_glb_info = inspect_glb_materials(col_glb_path)
                col_glb_info["valid_collision_mesh"] = True
                if partitioner is not None:
                    if ramp_col_obj is not None:
                        partitioner.add_collider_object("ramp_salvage", ramp_col_obj)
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

        report = build_sovereign_v7_report_dict(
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
            rep_path = os.path.join(out_dir, "sovereign_v7_report.json")
            with open(rep_path, "w", encoding="utf-8") as fh:
                json.dump(report, fh, indent=2)
            print(
                f"[build_sovereign_v7] EXPORTED {glb_path} + sovereign_v7_c.glb | {total_tris:,d} tris | "
                f"split_parts={split_parts} | {len(SOVEREIGN_V7_BESPOKE_PLACEMENTS)} bespoke auv7_sov_* parts | "
                f"L={report['length']}m W={report['width']}m H={report['height']}m | "
                f"clearcoat_pass={cc_audit['zero_clearcoat_pass']} | "
                f"bridge_clear={sight_audit['clear_pct']}% (center={sight_audit['center_cone_clear']})",
                flush=True,
            )

        return audit_objs, report

    # -----------------------------------------------------------------------
    # 7. 6-ANGLE BRUTAL VISUAL INSPECTION STUDIO (< 240 KB EACH + 6-UP SHEET!)
    # -----------------------------------------------------------------------
    def _add_sovereign_v7_interior_lights(scene: bpy.types.Scene) -> None:
        add_v7_area(scene, "S7_BridgeKey1", (+14.6, BRIDGE_CY - 1.2, UPPER_DECK_Z + 2.95),
                    (+17.2, BRIDGE_CY + 0.3, UPPER_DECK_Z + 1.0), 420.0, (1.0, 0.91, 0.78), 2.8, 1.8, hide_glossy=True)
        add_v7_area(scene, "S7_BridgeKey2", (+18.6, BRIDGE_CY, UPPER_DECK_Z + 2.88),
                    (+19.6, BRIDGE_CY, UPPER_DECK_Z + 1.0), 300.0, (0.94, 0.97, 1.0), 2.6, 1.4, hide_glossy=True)
        add_v7_point(scene, "S7_HoloCyan",  (+16.85, BRIDGE_CY, UPPER_DECK_Z + 1.48), 220.0, (0.14, 0.84, 1.0), 0.45, hide_glossy=True)
        add_v7_point(scene, "S7_HoloGold",  (+16.85, BRIDGE_CY, UPPER_DECK_Z + 1.32), 95.0,  (1.0, 0.68, 0.22), 0.25, hide_glossy=True)
        add_v7_point(scene, "S7_ThroneRim", (+13.40, BRIDGE_CY - 1.9, UPPER_DECK_Z + 2.15), 220.0, (1.0, 0.90, 0.76), 0.40, hide_glossy=True)
        for lx in (+0.0, +4.0, +8.0):
            add_v7_area(scene, f"S7_CorrTop_{lx:+.0f}", (lx, 0.0, UPPER_DECK_Z + 2.96),
                        (lx, 0.0, UPPER_DECK_Z), 260.0, (1.0, 0.92, 0.80), 2.4, 1.1, hide_glossy=True)
        add_v7_area(scene, "S7_MessWarm",  (+4.0, +2.75, UPPER_DECK_Z + 2.82), (+4.0, +2.90, UPPER_DECK_Z + 0.8), 360.0, (1.0, 0.90, 0.74), 2.6, 1.4, hide_glossy=True)
        add_v7_area(scene, "S7_ReadyWarm", (+4.0, -2.75, UPPER_DECK_Z + 2.82), (+4.0, -2.90, UPPER_DECK_Z + 0.8), 280.0, (1.0, 0.90, 0.76), 2.4, 1.3, hide_glossy=True)
        add_v7_area(scene, "S7_ReactTop1", (-6.2, -0.4, +5.95), (-8.5, +0.2, +1.5), 1450.0, (0.94, 0.96, 1.0), 4.6, 3.2, hide_glossy=True)
        add_v7_area(scene, "S7_ReactTop2", (-11.2, +0.2, +5.95), (-10.6, +0.3, +2.2), 1150.0, (1.0, 0.92, 0.80), 4.2, 3.0, hide_glossy=True)
        add_v7_area(scene, "S7_PortBays",  (-7.8, +1.0, +4.20), (-8.0, +4.2, +1.4), 760.0, (1.0, 0.93, 0.82), 4.0, 2.0, hide_glossy=True)
        add_v7_point(scene, "S7_ReactLo",  (-9.4, +0.35, +1.95), 520.0, (1.0, 0.58, 0.16), 0.65, hide_glossy=True)
        add_v7_point(scene, "S7_ReactHi",  (-9.4, +0.35, +4.45), 480.0, (1.0, 0.60, 0.18), 0.65, hide_glossy=True)
        add_v7_point(scene, "S7_JumpCore", (-10.2, -2.55, +2.15), 340.0, (0.36, 0.54, 1.0), 0.52, hide_glossy=True)
        add_v7_point(scene, "S7_Shield",   (-5.2, +3.35, +1.45), 160.0, (0.14, 0.84, 1.0), 0.38, hide_glossy=True)
        add_v7_point(scene, "S7_RampWarm", (-14.2, 0.0, +2.25), 460.0, (1.0, 0.90, 0.74), 0.60, hide_glossy=True)

    def render_sovereign_v7_inspection_studio(
        scene: bpy.types.Scene,
        report: dict[str, Any],
        out_dir: str = SOVEREIGN_V7_OUT_DIR,
        samples: int = 96,
    ) -> dict[str, int]:
        """Renders all 6 brutal inspection JPEGs (< 240 KB) + 1 labeled 6-up contact sheet."""
        os.makedirs(out_dir, exist_ok=True)
        saved: dict[str, int] = {}
        tarmac = add_v7_daylight_tarmac(scene, z_floor=GROUND_Z, pad_rx=32.0, pad_ry=24.0, slab_scale=0.10)

        with tempfile.TemporaryDirectory(prefix="sov7_studio_") as td:
            tmp_png = os.path.join(td, "frame.png")
            try:
                # 1. Hero Front-3/4 Daylight Tarmac
                print("[build_sovereign_v7] Render [1/7]: 1_hero_3q_bow...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 760, samples=samples, exposure=0.14)
                set_v7_daylight_sky(scene, strength=1.80)
                add_v7_sun(scene, "S7_HeroSun", azimuth_deg=-22.0, elevation_deg=23.0, energy=5.8)
                _add_sovereign_v7_interior_lights(scene)
                add_v7_camera(scene, (+44.0, -33.0, +10.8), (+1.0, -1.2, +2.60), lens=34.5)
                im_1 = render_to_rgb_u8(scene, tmp_png)

                # 2. Dorsal Engineering Macro (Vaulted Arch Ribs + 0.30m Split-Carapace Bays + Defensive Turret!)
                print("[build_sovereign_v7] Render [2/7]: 2_dorsal_engineering_macro...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1280, 760, samples=max(104, samples), exposure=0.15)
                set_v7_daylight_sky(scene, strength=1.75)
                add_v7_sun(scene, "S7_DorsalSun", azimuth_deg=-52.0, elevation_deg=21.0, energy=6.0)
                add_v7_camera(scene, (+10.8, -18.5, +16.2), (-4.0, -5.2, +7.6), lens=40.0)
                im_2 = render_to_rgb_u8(scene, tmp_png)

                # 3. Profile & Undercut Silhouette (Vaulted Saucer Overhang + Nostromo Salvage Keel Gantries + Arms!)
                print("[build_sovereign_v7] Render [3/7]: 3_profile_and_undercut...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 720, samples=samples, exposure=0.14)
                set_v7_daylight_sky(scene, strength=1.80)
                add_v7_sun(scene, "S7_ProfSun", azimuth_deg=-44.0, elevation_deg=22.0, energy=5.8)
                _add_sovereign_v7_interior_lights(scene)
                add_v7_camera(scene, (+0.5, -76.0, +3.4), (+0.0, 0.0, +2.85), lens=42.0)
                im_3 = render_to_rgb_u8(scene, tmp_png)

                # 4. Bow, Offset Starboard Bridge Brow Housing & Port Gravimetric Rotodome Macro!
                print("[build_sovereign_v7] Render [4/7]: 4_bow_cockpit_and_intakes_macro...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1280, 760, samples=max(104, samples), exposure=0.15)
                set_v7_daylight_sky(scene, strength=1.78)
                add_v7_sun(scene, "S7_BowSun", azimuth_deg=-26.0, elevation_deg=22.0, energy=5.8)
                _add_sovereign_v7_interior_lights(scene)
                add_v7_camera(scene, (+34.0, -17.5, +9.4), (+16.2, -3.4, +5.2), lens=38.0)
                im_4 = render_to_rgb_u8(scene, tmp_png)

                # 5. Aft 3/4 Outrigger Parabolic Ion Cowlings (8 Radial Heat Vanes!) & Lowered Salvage Ramp!
                print("[build_sovereign_v7] Render [5/7]: 5_aft_drives_and_ramp...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 760, samples=samples, exposure=0.14)
                set_v7_daylight_sky(scene, strength=1.80)
                add_v7_sun(scene, "S7_AftSun", azimuth_deg=-118.0, elevation_deg=23.0, energy=5.8)
                for ey in (-11.65, +11.65):
                    add_v7_point(scene, f"S7_Ion_{ey:+.0f}", (-24.1, ey, +5.25), 2400.0, (0.20, 0.66, 1.0), 1.2)
                _add_sovereign_v7_interior_lights(scene)
                add_v7_camera(scene, (-48.5, -30.5, +8.8), (-4.0, 0.0, +3.00), lens=32.5)
                im_5 = render_to_rgb_u8(scene, tmp_png)

                # 6A. Walkable 2-Story Parabolic Reactor Cathedral & Engineering Bay
                print("[build_sovereign_v7] Render [6/7]: 6A_reactor_cathedral...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 740, 560, samples=max(104, samples), exposure=0.42)
                set_v7_interior_world(scene, strength=0.24)
                _add_sovereign_v7_interior_lights(scene)
                add_v7_area(scene, "S7_EngFill", (-3.8, +0.8, +3.6), (-10.2, -0.4, +1.8), 520.0, (0.94, 0.96, 1.0), 2.8, 1.8, hide_glossy=True)
                add_v7_camera(scene, (-3.80, +0.90, +2.25), (-10.8, -0.75, +2.38), lens=17.0)
                im_6_int = render_to_rgb_u8(scene, tmp_png)
            finally:
                cleanup_props(tarmac)

            # 6B. Unobstructed Offset Starboard Panoramic Bridge POV (Orbital Ringed Planet Horizon!)
            print("[build_sovereign_v7] Render [7/7]: 6B_offset_bridge_pov...", flush=True)
            cleanup_lights_and_cams(scene)
            orb = add_v7_orbital_horizon(scene, planet_x=220.0)
            try:
                configure_v7_cycles_agx(scene, 740, 560, samples=max(104, samples), exposure=0.38)
                _add_sovereign_v7_interior_lights(scene)
                add_v7_camera(scene, (+17.85, BRIDGE_CY, UPPER_DECK_Z + 1.66), (+27.5, BRIDGE_CY, UPPER_DECK_Z + 1.32),
                              lens=15.8, clip_start=0.04, clip_end=1000.0)
                im_6_pov = render_to_rgb_u8(scene, tmp_png)
            finally:
                cleanup_props(orb)

        sa = report["bridge_sightline_audit"]
        im_6 = compose_2up_clean_split(
            "SOVEREIGN V7 // 2-STORY REACTOR CATHEDRAL + 100 PCT CLEAR BRIDGE POV",
            f"BRIDGE BVH {sa['clear_pct']} PCT CLEAR",
            im_6_int, "INTERIOR // 2-STORY PARABOLIC REACTOR CATHEDRAL, JUMP CORE & MEZZANINE",
            im_6_pov, f"OFFSET BRIDGE POV // PANORAMIC VIEW ARC ({sa['clear_rays']}/{sa['total_rays']} RAYS)",
        )

        sheet_6up = compose_6up_inspection_sheet(
            "SOVEREIGN V7 // BESPOKE VAULTED-SAUCER FRIGATE 6-ANGLE INSPECTION",
            (
                f"SOVEREIGN // AW-703 | {report['length']}M L x {report['width']}M W | "
                f"{report['bespoke_ext_instances']} BESPOKE AUV7_SOV PARTS | "
                f"COAT=0.0 | BRIDGE {sa['clear_pct']} PCT"
            ),
            [
                ("1. HERO FRONT-3/4 // VAULTED CHALK SAUCER", im_1),
                ("2. DORSAL MACRO // ARCH RIBS & 0.30M BAYS", im_2),
                ("3. PROFILE // NOSTROMO KEEL GANTRIES & ARMS", im_3),
                ("4. BOW MACRO // OFFSET BRIDGE BROW & ROTODOME", im_4),
                ("5. AFT 3/4 // PARABOLIC ION COWLINGS & RAMP", im_5),
                ("6. REACTOR CATHEDRAL + UNOBSTRUCTED BRIDGE POV", im_6),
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
            fpath = os.path.join(out_dir, SOVEREIGN_V7_INSPECTION_RENDERS[key])
            saved[key] = save_jpeg_under_limit(fpath, arr, max_bytes=lim, max_w=1396, max_h=920)

        print(
            "[build_sovereign_v7] 6-Angle Inspection JPEGs (< 240 KB): "
            + " ".join(f"{k}={v // 1024}KB" for k, v in saved.items()),
            flush=True,
        )
        return saved

    def _parse_args() -> argparse.Namespace:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        ap = argparse.ArgumentParser(description="Build & Render Sovereign V7 (Bespoke Vaulted-Saucer Frigate)")
        ap.add_argument("--out-dir", default=SOVEREIGN_V7_OUT_DIR)
        ap.add_argument("--samples", type=int, default=96)
        ap.add_argument("--no-render", action="store_true")
        ap.add_argument("--export-kit", action="store_true")
        ap.add_argument(
            "--split-parts",
            action="store_true",
            default=False,
            help="Opt-in Track A1 split export: emit salvage ramp (+ walkable collider), 2 pistons, 4 gear struts, and 4 gear doors under parts/.",
        )
        return ap.parse_args(argv)

    def main() -> int:
        t0 = time.time()
        args = _parse_args()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        _objs, report = build_sovereign_v7_scene(
            scene,
            export_glb=True,
            export_kit=args.export_kit,
            out_dir=args.out_dir,
            split_parts=args.split_parts,
        )
        if not args.no_render:
            render_sovereign_v7_inspection_studio(scene, report, out_dir=args.out_dir, samples=args.samples)
        print(f"[build_sovereign_v7] COMPLETE in {time.time() - t0:.1f}s!", flush=True)
        return 0


if __name__ == "__main__":
    if not _HAS_BLENDER:
        print("Run build_sovereign_v7.py inside AWS Blender 5.2 via Tools/cloud_gpu.py!", file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main())
