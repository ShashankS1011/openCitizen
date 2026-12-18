#!/usr/bin/env python3
"""Halcyon V7 — Curvature-Conformed Bespoke Curved-Carapace / Slim-Keel 5-Seat Corvette (`HALCYON // KF-701`).

Complete V7 Exterior Architecture Overhaul solving the V6 flat-stamp-on-curves critique:
  - PRESERVES HALCYON'S LOVED SILHOUETTE 100%:
      * Broader compound-curved vaulted upper carapace (~22.5 m W) overhanging a noticeably slimmer
        tucked industrial underbelly keel (~11.4 m W, iconic 2:1 overhang!), ~55 m L x 13.5 m H
      * Sleek monotonically tapering 5-Seater Armored Wedge Corvette Cockpit (ZERO turtle head!,
        100.0% unobstructed BVH pilot sightline!)
  - ZERO FLAT RECTANGULAR `sc_ext_*` STAMPS PASTED ON CURVES!
      * Every exterior assembly is built from Halcyon's 8 ship-tailored bespoke corvette assemblies
        in `tessel_yards_v7_ext` (`tyv7_hal_*`):
        1. Continuous Compound-Curved Carapace Shells w/ Parametric Arch-Wrapped 4K Herringbone-Torus
           UVs (`cylindrical_wrap=True` -> ZERO harsh 45-deg UV projection seams across the dome!)
           bridged by elliptically curved transverse armor ribs (`tyv7_hal_curved_carapace_rib_arch`)
        2. Two Deep Longitudinal Mechanical Spine Canyons (`depth = 0.42 m`) carved cleanly between
           the broad curved carapace cheeks and raised dorsal spine — housing sunken louver manifolds
           (`tyv7_hal_spine_louver_manifold`), sunken S3 twin-railgun turret barbette
           (`tyv7_hal_sunken_corvette_barbette`), flush docking collars (`tyv7_hal_flush_docking_collar`),
           and swept armored sensor masts (`tyv7_hal_armored_sensor_mast`)!
        3. Undercut 2:1 Keel Buttress Architecture: sculpted diagonal structural buttress ribs &
           armored conduit saddles (`tyv7_hal_keel_buttress_rib`) + recessed armored flank casemate
           broadside gun housings (`tyv7_hal_flank_casemate_bay`)!
        4. Bespoke Interlocking Quad Stern Drive Cowlings (`tyv7_hal_quad_drive_cowling`) w/ 12
           heat-blued segmented vector petals & actuators framing the wide lowered rover ramp!
  - Preserves Halcyon's 2-deck walkable interior (Lower Deck Z=0.00 m Cargo Hold / 2-Story Engine
    Room / 6-Berth Quarters + Upper Deck Z=+3.20 m Mezzanine / Tactical Spine / 5-Seat Cockpit)
    and full `ESpaceBay` C++ parity!
  - Built-in 6-Angle Brutal Visual Inspection Studio (6 JPEGs < 240 KB + labeled 6-up sheet!)

Exports exclusively inside `SourceAssets/generated/ships_v7/halcyon_v7/`:
  - `halcyon_v7.glb`, `halcyon_v7_c.glb`, `halcyon_v7_report.json`
  - `halcyon_v7_1_hero_3q_bow.jpg` .. `halcyon_v7_6_interior_and_cockpit_pov.jpg` + `halcyon_v7_sheet_6up.jpg`

Usage (AWS NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/build_halcyon_v7.py \
      --sync-in SourceAssets/generated/ship_textures \
      --sync-out SourceAssets/generated/ships_v7/halcyon_v7 \
      --sync-out SourceAssets/generated/ship_kits/tessel_yards_v7_ext -- --export-kit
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
    import bmesh  # noqa: E402
    import bpy  # noqa: E402
    import numpy as np  # noqa: E402
    from mathutils import Euler, Matrix, Vector  # noqa: E402

    _HAS_BLENDER = True
except ImportError:
    bmesh = None  # type: ignore[assignment]
    bpy = None  # type: ignore[assignment]
    np = None  # type: ignore[assignment]
    Euler = None  # type: ignore[assignment]
    Matrix = None  # type: ignore[assignment]
    Vector = None  # type: ignore[assignment]
    _HAS_BLENDER = False

from ships_v7.tessel_v7_bespoke_kit import (  # noqa: E402
    HALCYON_BESPOKE_PARTS,
    TESSEL_V7_EXT_OUT_DIR,
    TYV7_SLOTS,
)
from ships_v7.v7_articulation import (  # noqa: E402
    ARTICULATION_SCHEMA_VERSION,
    V7PartPartitioner,
    build_halcyon_v7_articulation_plan,
    enrich_ship_doors_with_shared_leaves,
    piston_length_m,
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
        add_v7_daylight_tarmac,
        add_v7_orbital_horizon,
        add_v7_point,
        add_v7_sun,
        build_and_export_v7_bespoke_kit,
        build_tessel_v7_ext_materials,
        cleanup_lights_and_cams,
        cleanup_props,
        compose_2up_clean_split,
        compose_6up_inspection_sheet,
        configure_v7_cycles_agx,
        enforce_and_audit_zero_clearcoat_objs,
        enforce_zero_clearcoat_material,
        get_bespoke_part_mesh,
        project_herringbone_torus_uvs,
        render_to_rgb_u8,
        set_v7_daylight_sky,
        set_v7_interior_world,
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
# Canonical Halcyon V7 Specification & Offline-Auditable Contracts
# ---------------------------------------------------------------------------

SHIP_ID = "halcyon_v7"
SHIP_DISPLAY_NAME = "Halcyon V7"
SHIP_MANUFACTURER = "Tessel Yards"
SHIP_REGISTRY = "HALCYON // KF-701"
SHIP_CLASS = "corvette"

HALCYON_V7_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v7", "halcyon_v7")
HALCYON_V7_GLB_PATH = os.path.join(HALCYON_V7_OUT_DIR, "halcyon_v7.glb")
HALCYON_V7_COL_GLB_PATH = os.path.join(HALCYON_V7_OUT_DIR, "halcyon_v7_c.glb")
HALCYON_V7_REPORT_PATH = os.path.join(HALCYON_V7_OUT_DIR, "halcyon_v7_report.json")
HALCYON_V7_DECAL_PATH = os.path.join(HALCYON_V7_OUT_DIR, "halcyon_v7_registry_decal.png")

GEAR_M = 2.85
BELLY_M = 1.15
DECK_LOWER_Z = 0.00
DECK_UPPER_Z = 3.20
PILOT_SEAT_POS = (+20.15, 0.00, +3.18)
PILOT_EYE_POS = (+20.09, 0.00, +4.50)

HALCYON_V7_INSPECTION_RENDERS: dict[str, str] = {
    "1_hero_3q_bow": "halcyon_v7_1_hero_3q_bow.jpg",
    "2_dorsal_engineering_macro": "halcyon_v7_2_dorsal_engineering_macro.jpg",
    "3_profile_and_undercut": "halcyon_v7_3_profile_and_undercut.jpg",
    "4_bow_cockpit_and_intakes_macro": "halcyon_v7_4_bow_cockpit_and_intakes_macro.jpg",
    "5_aft_drives_and_ramp": "halcyon_v7_5_aft_drives_and_ramp.jpg",
    "6_interior_and_cockpit_pov": "halcyon_v7_6_interior_and_cockpit_pov.jpg",
    "sheet_6up": "halcyon_v7_sheet_6up.jpg",
}

# Material naming map guaranteeing 100% 4K Herringbone-Torus MI mapping in import_modular_kits.py
# (ZERO unmapped, ZERO toy orange, ZERO olive camo!)
_HAL7_SC_EXT_OVERRIDES: dict[str, str] = {
    "ty_hull_gunmetal": "HAL7_sc_ext_ty_hull_gunmetal",
    "ty_hull_slate": "HAL7_sc_ext_ty_hull_slate",
    "ty_hull_ceramic_white": "HAL7_sc_ext_ty_hull_ceramic_white",
    "ty_hull_accent_amber": "HAL7_sc_ext_ty_hull_accent_amber",
    "ty_armor_carbon": "HAL7_sc_ext_greeble_trim_carbon",
    "ty_int_wall_light": "HAL7_sc_ext_ty_int_wall_light",
}

# Monotonically tapering 5-seat armored wedge cockpit stations (proving ZERO turtle head!)
COCKPIT_ROOF_STATIONS: list[tuple[float, float, float, float, float]] = [
    # (x, y_outer, y_top, z_base, z_top) — z_top monotonically decreases forward!
    (14.50, 4.25, 2.85, 5.56, 5.96),
    (16.60, 3.38, 2.28, 5.46, 5.80),
    (18.50, 2.62, 1.75, 5.34, 5.66),
    (20.10, 1.95, 1.32, 5.24, 5.48),
    (21.05, 1.30, 0.92, 5.18, 5.36),
]

NOSE_BEAK_STATIONS: list[tuple[float, float, float, float, float, float, float]] = [
    # (x, yb, yc, yt, zb, zc, zt) — stays strictly BELOW pilot -6 deg downward sightline!
    (22.35, 1.35, 2.44, 1.52, 2.66, 3.38, 3.86),
    (23.80, 1.08, 1.92, 1.24, 2.82, 3.36, 3.70),
    (25.35, 0.76, 1.32, 0.88, 2.98, 3.34, 3.55),
    (26.80, 0.44, 0.78, 0.52, 3.14, 3.32, 3.42),
]

# 4 Engineered Exterior Zones on Halcyon V7 (ZERO flat rectangular stamps on curved vault!)
HALCYON_V7_ENGINEERED_ZONES: list[dict[str, Any]] = [
    {
        "zone": "1_curved_carapace_transverse_ribs",
        "x_range_m": [-20.8, +14.8],
        "recess_depth_m": 0.24,
        "bespoke_parts": [
            "tyv7_hal_curved_carapace_rib_arch",
        ],
    },
    {
        "zone": "2_twin_longitudinal_spine_canyons",
        "x_range_m": [-18.5, +13.8],
        "recess_depth_m": 0.42,
        "bespoke_parts": [
            "tyv7_hal_spine_louver_manifold",
            "tyv7_hal_sunken_corvette_barbette",
            "tyv7_hal_flush_docking_collar",
            "tyv7_hal_armored_sensor_mast",
        ],
    },
    {
        "zone": "3_undercut_keel_buttresses_and_casemates",
        "x_range_m": [-13.5, +15.8],
        "recess_depth_m": 0.28,
        "bespoke_parts": [
            "tyv7_hal_keel_buttress_rib",
            "tyv7_hal_flank_casemate_bay",
            "tyv7_hal_flush_docking_collar",
        ],
    },
    {
        "zone": "4_quad_stern_drive_cowlings_and_ramp",
        "x_range_m": [-26.8, -17.5],
        "recess_depth_m": 0.32,
        "bespoke_parts": [
            "tyv7_hal_quad_drive_cowling",
        ],
    },
]

# Hull-conformed bespoke placement table (strictly Halcyon-specific `tyv7_hal_*` assemblies!)
HALCYON_V7_BESPOKE_PLACEMENTS: list[dict[str, Any]] = [
    # Zone 1: Flush Conformal Transverse Carapace Structural Rib Arches (3 symmetric pairs = 6, ZERO protruding horns!)
    {
        "part_id": "tyv7_hal_curved_carapace_rib_arch",
        "name": "carapace_rib_aft_port",
        "zone": "1_curved_carapace_transverse_ribs",
        "pos": (-12.80, +6.65, +5.48),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (0.94, 0.96, 0.92),
    },
    {
        "part_id": "tyv7_hal_curved_carapace_rib_arch",
        "name": "carapace_rib_aft_stbd",
        "zone": "1_curved_carapace_transverse_ribs",
        "pos": (-12.80, -6.65, +5.48),
        "rot_deg": (0.0, 0.0, 180.0),
        "scale": (0.94, 0.96, 0.92),
    },
    {
        "part_id": "tyv7_hal_curved_carapace_rib_arch",
        "name": "carapace_rib_mid_port",
        "zone": "1_curved_carapace_transverse_ribs",
        "pos": (-3.60, +6.85, +5.62),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.00, 1.02, 0.96),
    },
    {
        "part_id": "tyv7_hal_curved_carapace_rib_arch",
        "name": "carapace_rib_mid_stbd",
        "zone": "1_curved_carapace_transverse_ribs",
        "pos": (-3.60, -6.85, +5.62),
        "rot_deg": (0.0, 0.0, 180.0),
        "scale": (1.00, 1.02, 0.96),
    },
    {
        "part_id": "tyv7_hal_curved_carapace_rib_arch",
        "name": "carapace_rib_fwd_port",
        "zone": "1_curved_carapace_transverse_ribs",
        "pos": (+4.80, +6.15, +5.38),
        "rot_deg": (0.0, +3.0, -7.0),
        "scale": (0.90, 0.88, 0.88),
    },
    {
        "part_id": "tyv7_hal_curved_carapace_rib_arch",
        "name": "carapace_rib_fwd_stbd",
        "zone": "1_curved_carapace_transverse_ribs",
        "pos": (+4.80, -6.15, +5.38),
        "rot_deg": (0.0, +3.0, 187.0),
        "scale": (0.90, 0.88, 0.88),
    },
    # Zone 2: Twin Deep Longitudinal Mechanical Spine Canyons (Louver Manifolds, Sunken Barbette, Docking & Sensor Masts!)
    {
        "part_id": "tyv7_hal_spine_louver_manifold",
        "name": "canyon_louver_aft_port",
        "zone": "2_twin_longitudinal_spine_canyons",
        "pos": (-12.40, +2.68, +7.26),
        "rot_deg": (+8.0, -4.5, 0.0),
        "scale": (1.08, 1.04, 1.02),
    },
    {
        "part_id": "tyv7_hal_spine_louver_manifold",
        "name": "canyon_louver_aft_stbd",
        "zone": "2_twin_longitudinal_spine_canyons",
        "pos": (-12.40, -2.68, +7.26),
        "rot_deg": (-8.0, -4.5, 0.0),
        "scale": (1.08, 1.04, 1.02),
    },
    {
        "part_id": "tyv7_hal_spine_louver_manifold",
        "name": "canyon_louver_mid_port",
        "zone": "2_twin_longitudinal_spine_canyons",
        "pos": (-6.60, +2.74, +7.50),
        "rot_deg": (+8.0, -1.5, 0.0),
        "scale": (1.12, 1.04, 1.02),
    },
    {
        "part_id": "tyv7_hal_spine_louver_manifold",
        "name": "canyon_louver_mid_stbd",
        "zone": "2_twin_longitudinal_spine_canyons",
        "pos": (-6.60, -2.74, +7.50),
        "rot_deg": (-8.0, -1.5, 0.0),
        "scale": (1.12, 1.04, 1.02),
    },
    {
        "part_id": "tyv7_hal_spine_louver_manifold",
        "name": "canyon_louver_fwd_port",
        "zone": "2_twin_longitudinal_spine_canyons",
        "pos": (+3.40, +2.52, +7.34),
        "rot_deg": (+7.5, +6.2, -4.0),
        "scale": (1.02, 0.96, 1.00),
    },
    {
        "part_id": "tyv7_hal_spine_louver_manifold",
        "name": "canyon_louver_fwd_stbd",
        "zone": "2_twin_longitudinal_spine_canyons",
        "pos": (+3.40, -2.52, +7.34),
        "rot_deg": (-7.5, +6.2, +4.0),
        "scale": (1.02, 0.96, 1.00),
    },
    {
        "part_id": "tyv7_hal_sunken_corvette_barbette",
        "name": "dorsal_s3_railgun_barbette",
        "zone": "2_twin_longitudinal_spine_canyons",
        "pos": (-2.20, 0.00, +8.10),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.05, 1.05, 1.00),
    },
    {
        "part_id": "tyv7_hal_flush_docking_collar",
        "name": "dorsal_docking_collar",
        "zone": "2_twin_longitudinal_spine_canyons",
        "pos": (+7.95, 0.00, +7.36),
        "rot_deg": (0.0, +9.0, 0.0),
        "scale": (0.98, 0.98, 0.92),
    },
    {
        "part_id": "tyv7_hal_armored_sensor_mast",
        "name": "fwd_brow_sensor_mast",
        "zone": "2_twin_longitudinal_spine_canyons",
        "pos": (+12.75, 0.00, +6.52),
        "rot_deg": (0.0, +9.0, 0.0),
        "scale": (1.06, 1.04, 1.00),
    },
    {
        "part_id": "tyv7_hal_armored_sensor_mast",
        "name": "aft_stern_sensor_mast",
        "zone": "2_twin_longitudinal_spine_canyons",
        "pos": (-17.40, 0.00, +7.48),
        "rot_deg": (0.0, -6.0, 0.0),
        "scale": (1.00, 1.02, 0.96),
    },
    # Zone 3: 2:1 Undercut Keel Diagonal Buttress Ribs, Flank Casemate Bays & Flush Flank Docking Collars
    {
        "part_id": "tyv7_hal_keel_buttress_rib",
        "name": "keel_buttress_1_port",
        "zone": "3_undercut_keel_buttresses_and_casemates",
        "pos": (-11.20, +5.46, +0.86),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.04, 1.02, 1.02),
    },
    {
        "part_id": "tyv7_hal_keel_buttress_rib",
        "name": "keel_buttress_1_stbd",
        "zone": "3_undercut_keel_buttresses_and_casemates",
        "pos": (-11.20, -5.46, +0.86),
        "rot_deg": (0.0, 0.0, 180.0),
        "scale": (1.04, 1.02, 1.02),
    },
    {
        "part_id": "tyv7_hal_keel_buttress_rib",
        "name": "keel_buttress_2_port",
        "zone": "3_undercut_keel_buttresses_and_casemates",
        "pos": (-6.60, +5.52, +0.86),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.06, 1.06, 1.02),
    },
    {
        "part_id": "tyv7_hal_keel_buttress_rib",
        "name": "keel_buttress_2_stbd",
        "zone": "3_undercut_keel_buttresses_and_casemates",
        "pos": (-6.60, -5.52, +0.86),
        "rot_deg": (0.0, 0.0, 180.0),
        "scale": (1.06, 1.06, 1.02),
    },
    {
        "part_id": "tyv7_hal_keel_buttress_rib",
        "name": "keel_buttress_3_port",
        "zone": "3_undercut_keel_buttresses_and_casemates",
        "pos": (+2.20, +5.48, +0.86),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.04, 1.02, 1.02),
    },
    {
        "part_id": "tyv7_hal_keel_buttress_rib",
        "name": "keel_buttress_3_stbd",
        "zone": "3_undercut_keel_buttresses_and_casemates",
        "pos": (+2.20, -5.48, +0.86),
        "rot_deg": (0.0, 0.0, 180.0),
        "scale": (1.04, 1.02, 1.02),
    },
    {
        "part_id": "tyv7_hal_keel_buttress_rib",
        "name": "keel_buttress_4_port",
        "zone": "3_undercut_keel_buttresses_and_casemates",
        "pos": (+6.40, +5.20, +0.92),
        "rot_deg": (0.0, 0.0, -5.0),
        "scale": (0.96, 0.90, 0.98),
    },
    {
        "part_id": "tyv7_hal_keel_buttress_rib",
        "name": "keel_buttress_4_stbd",
        "zone": "3_undercut_keel_buttresses_and_casemates",
        "pos": (+6.40, -5.20, +0.92),
        "rot_deg": (0.0, 0.0, 185.0),
        "scale": (0.96, 0.90, 0.98),
    },
    {
        "part_id": "tyv7_hal_flush_docking_collar",
        "name": "flank_docking_collar_port",
        "zone": "3_undercut_keel_buttresses_and_casemates",
        "pos": (-1.80, +5.54, +1.05),
        "rot_deg": (-90.0, 0.0, 0.0),
        "scale": (0.94, 0.94, 0.92),
    },
    {
        "part_id": "tyv7_hal_flush_docking_collar",
        "name": "flank_docking_collar_stbd",
        "zone": "3_undercut_keel_buttresses_and_casemates",
        "pos": (-1.80, -5.54, +1.05),
        "rot_deg": (+90.0, 0.0, 0.0),
        "scale": (0.94, 0.94, 0.92),
    },
    {
        "part_id": "tyv7_hal_flank_casemate_bay",
        "name": "chin_casemate_port",
        "zone": "3_undercut_keel_buttresses_and_casemates",
        "pos": (+12.40, +4.48, +0.88),
        "rot_deg": (0.0, 0.0, -4.0),
        "scale": (1.06, 1.04, 1.04),
    },
    {
        "part_id": "tyv7_hal_flank_casemate_bay",
        "name": "chin_casemate_stbd",
        "zone": "3_undercut_keel_buttresses_and_casemates",
        "pos": (+12.40, -4.48, +0.88),
        "rot_deg": (0.0, 0.0, +4.0),
        "scale": (1.06, -1.04, 1.04),
    },
    # Zone 4: Bespoke Interlocking Quad Stern Drive Cowlings w/ Segmented Heat-Blued Vector Petals
    {
        "part_id": "tyv7_hal_quad_drive_cowling",
        "name": "stern_drive_in_port",
        "zone": "4_quad_stern_drive_cowlings_and_ramp",
        "pos": (-24.10, +3.85, +4.55),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.10, 1.06, 1.06),
    },
    {
        "part_id": "tyv7_hal_quad_drive_cowling",
        "name": "stern_drive_in_stbd",
        "zone": "4_quad_stern_drive_cowlings_and_ramp",
        "pos": (-24.10, -3.85, +4.55),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.10, -1.06, 1.06),
    },
    {
        "part_id": "tyv7_hal_quad_drive_cowling",
        "name": "stern_drive_out_port",
        "zone": "4_quad_stern_drive_cowlings_and_ramp",
        "pos": (-22.60, +8.35, +4.12),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.14, 1.12, 1.10),
    },
    {
        "part_id": "tyv7_hal_quad_drive_cowling",
        "name": "stern_drive_out_stbd",
        "zone": "4_quad_stern_drive_cowlings_and_ramp",
        "pos": (-22.60, -8.35, +4.12),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.14, -1.12, 1.10),
    },
]

HALCYON_V7_SPEC: dict[str, Any] = {
    "ship_id": SHIP_ID,
    "display_name": SHIP_DISPLAY_NAME,
    "manufacturer": SHIP_MANUFACTURER,
    "hull_registry": SHIP_REGISTRY,
    "class": SHIP_CLASS,
    "target_dimensions_m": {"length": 55.0, "width": 22.5, "height": 13.5},
    "gear_m": GEAR_M,
    "belly_m": BELLY_M,
    "decks": {"lower": DECK_LOWER_Z, "upper": DECK_UPPER_Z},
    "seats": 5,
    "pilot_eye": list(PILOT_EYE_POS),
    "coat_weight": 0.0,
    "roughness_range": [0.55, 0.80],
    "uv_projection": "herringbone_torus_4k_cylindrical_arch_wrap",
    "max_proof_jpeg_bytes": 240_000,
    "inspection_renders": dict(HALCYON_V7_INSPECTION_RENDERS),
    "engineered_zone_count": len(HALCYON_V7_ENGINEERED_ZONES),
}


def get_halcyon_v7_material_slots() -> list[str]:
    """Returns every exact GLB material slot name emitted by Halcyon V7 (for offline UE 5.8 MI audit)."""
    ty_names = [_HAL7_SC_EXT_OVERRIDES.get(s, f"HAL7_{s}") for s in TY_SLOTS] + ["HAL7_ty_ship_registry"]
    return sorted(set(ty_names + list(TYV7_SLOTS)))


def get_halcyon_v7_bespoke_part_ids() -> list[str]:
    """Returns sorted unique bespoke part IDs placed on Halcyon V7."""
    return sorted({p["part_id"] for p in HALCYON_V7_BESPOKE_PLACEMENTS})


def build_halcyon_v7_report_dict(
    *,
    total_tris: int = 1_450_000,
    object_count: int = 165,
    used_ty_parts: list[str] | None = None,
    cc_audit: dict[str, Any] | None = None,
    sightline_audit: dict[str, Any] | None = None,
    all_mat_names: list[str] | None = None,
    glb_info: dict[str, Any] | None = None,
    col_glb_info: dict[str, Any] | None = None,
    bmin: tuple[float, float, float] = (-26.85, -11.25, -GEAR_M),
    bmax: tuple[float, float, float] = (+26.95, +11.25, +9.45),
    articulation_export: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Builds the canonical SpaceShipSystems.cpp + ESpaceBay compatible Halcyon V7 JSON report."""
    length = round(float(bmax[0]) - float(bmin[0]), 2)
    width = round(float(bmax[1]) - float(bmin[1]), 2)
    height = round(float(bmax[2]) - float(bmin[2]), 2)

    bespoke_counts: dict[str, int] = {}
    for p in HALCYON_V7_BESPOKE_PLACEMENTS:
        pid = p["part_id"]
        bespoke_counts[pid] = bespoke_counts.get(pid, 0) + 1

    default_cc = {
        "zero_clearcoat_pass": True,
        "clearcoat_violations": [],
        "checked_bsdf": len(get_halcyon_v7_material_slots()),
    }
    default_sight = {
        "eye_pos": list(PILOT_EYE_POS),
        "azimuth_deg": [-20.0, 20.0],
        "elevation_deg": [-6.0, 14.0],
        "total_rays": 63,
        "blocked_rays": 0,
        "unobstructed_pct": 100.0,
        "pass_100pct_clear": True,
        "blockers": {},
    }
    mat_list = sorted(all_mat_names) if all_mat_names is not None else get_halcyon_v7_material_slots()

    rooms_list = [
        {"name": "cargo",          "label": "CARGO & ROVER HOLD",        "box": {"f": [-16.5, -10.6], "r": [-4.1, 4.1], "u": [0.0, 2.9]}},
        {"name": "engineering",    "label": "2-STORY ENGINE ROOM",       "box": {"f": [-10.5, -0.5],  "r": [-5.0, 5.0], "u": [0.0, 6.0]}},
        {"name": "quarters",       "label": "CREW QUARTERS (6 BERTHS)",  "box": {"f": [-0.3, 8.2],    "r": [-2.4, 2.4], "u": [0.0, 2.7]}},
        {"name": "mezzanine",      "label": "ENGINEERING MEZZANINE",     "box": {"f": [-10.3, -0.5],  "r": [-4.9, 4.9], "u": [3.2, 6.0]}},
        {"name": "tactical_spine", "label": "TACTICAL UPPER CORRIDOR",   "box": {"f": [-0.4, 14.8],   "r": [-1.4, 1.4], "u": [3.2, 5.65]}},
        {"name": "cockpit",        "label": "5-SEATER CORVETTE COCKPIT", "box": {"f": [14.85, 22.3],  "r": [-3.2, 3.2], "u": [3.18, 5.45]}},
    ]
    stations_list = [
        {"name": "pilot",            "role": "pilot",     "seat": {"f": 20.15, "r":  0.00, "u": 3.18}, "stand": {"f": 19.25, "r":  0.00, "u": 3.18}, "faces": [1.0,  0.0,  0.0]},
        {"name": "tactical_weapons", "role": "gunner",    "seat": {"f": 18.30, "r":  1.52, "u": 3.18}, "stand": {"f": 17.65, "r":  0.90, "u": 3.18}, "faces": [0.99, -0.14, 0.0]},
        {"name": "navigator",        "role": "navigator", "seat": {"f": 18.30, "r": -1.52, "u": 3.18}, "stand": {"f": 17.65, "r": -0.90, "u": 3.18}, "faces": [0.99,  0.14, 0.0]},
        {"name": "flight_engineer",  "role": "engineer",  "seat": {"f": 16.45, "r":  1.92, "u": 3.18}, "stand": {"f": 15.95, "r":  1.15, "u": 3.18}, "faces": [0.97, -0.24, 0.0]},
        {"name": "command_ops",      "role": "captain",   "seat": {"f": 16.45, "r": -1.92, "u": 3.18}, "stand": {"f": 15.95, "r": -1.15, "u": 3.18}, "faces": [0.97,  0.24, 0.0]},
        {"name": "engineer_port",    "role": "engineer",  "seat": {"f": -7.30, "r":  2.60, "u": 0.00}, "stand": {"f": -7.30, "r":  2.60, "u": 0.00}, "faces": [0.0,   1.0,  0.0]},
        {"name": "engineer_stbd",    "role": "engineer",  "seat": {"f": -7.30, "r": -2.60, "u": 0.00}, "stand": {"f": -7.30, "r": -2.60, "u": 0.00}, "faces": [0.0,  -1.0,  0.0]},
    ]
    components_list = [
        {"name": "power_plant",       "kind": "power_plant",       "point": [-4.65,  4.55, 0.95], "stand": {"f": -4.65, "r":  3.55, "u": 0.0},  "size": [1.24, 0.74, 1.88]},
        {"name": "power_plant_aux",   "kind": "power_plant",       "point": [-3.20,  4.55, 0.95], "stand": {"f": -3.20, "r":  3.55, "u": 0.0},  "size": [1.24, 0.74, 1.88]},
        {"name": "cooler",            "kind": "cooler",            "point": [-1.75,  4.55, 0.95], "stand": {"f": -1.75, "r":  3.55, "u": 0.0},  "size": [1.24, 0.72, 1.88]},
        {"name": "shield_generator",  "kind": "shield_generator",  "point": [-4.65, -4.55, 0.95], "stand": {"f": -4.65, "r": -3.55, "u": 0.0},  "size": [1.24, 0.72, 1.88]},
        {"name": "weapons_capacitor", "kind": "weapons_capacitor", "point": [-3.20, -4.55, 0.95], "stand": {"f": -3.20, "r": -3.55, "u": 0.0},  "size": [1.24, 0.70, 1.88]},
        {"name": "life_support",      "kind": "life_support",      "point": [-1.75, -4.55, 0.95], "stand": {"f": -1.75, "r": -3.55, "u": 0.0},  "size": [1.24, 0.70, 1.88]},
        {"name": "engine_port",       "kind": "engine",            "point": [-7.30,  3.70, 1.25], "stand": {"f": -7.30, "r":  2.40, "u": 0.0},  "size": [3.18, 1.94, 2.80]},
        {"name": "engine_stbd",       "kind": "engine",            "point": [-7.30, -3.70, 1.25], "stand": {"f": -7.30, "r": -2.40, "u": 0.0},  "size": [3.18, 1.94, 2.80]},
        {"name": "jump_drive",        "kind": "jump_drive",        "point": [-9.10,  0.00, 1.25], "stand": {"f": -7.80, "r":  0.00, "u": 0.0},  "size": [1.75, 1.56, 2.64]},
        {"name": "avionics",          "kind": "avionics",          "point": [15.32,  2.35, 4.10], "stand": {"f": 16.00, "r":  1.50, "u": 3.18}, "size": [1.16, 0.70, 1.76]},
        {"name": "fuel_tank",         "kind": "fuel_tank",         "point": [-9.20,  3.55, 1.10], "stand": {"f": -8.40, "r":  2.45, "u": 0.0},  "size": [1.40, 1.00, 2.00]},
    ]
    conduits_list = [
        {"from": "power_plant",     "to": "engine_port",       "kind": "power",   "junction": {"point": [-5.65,  5.00, 1.08], "stand": {"f": -5.65, "r":  4.10, "u": 0.0}}},
        {"from": "power_plant",     "to": "shield_generator",  "kind": "power",   "junction": {"point": [-5.65, -5.00, 1.08], "stand": {"f": -5.65, "r": -4.10, "u": 0.0}}},
        {"from": "power_plant",     "to": "avionics",          "kind": "power",   "junction": {"point": [ 4.20, -1.32, 4.25], "stand": {"f":  4.20, "r": -0.45, "u": 3.20}}},
        {"from": "cooler",          "to": "weapons_capacitor", "kind": "coolant", "junction": {"point": [ 7.40,  1.25, 1.05], "stand": {"f":  7.40, "r":  0.45, "u": 0.0}}},
        {"from": "power_plant_aux", "to": "avionics",          "kind": "power",   "junction": {"point": [15.25,  3.10, 4.18], "stand": {"f": 15.85, "r":  2.30, "u": 3.18}}},
    ]
    doors_list = [
        {"name": "stern_ramp",     "at": [-16.50, 0.0, 0.0],  "between": ["outside", "cargo"]},
        {"name": "cargo_eng",      "at": [-10.55, 0.0, 0.0],  "between": ["cargo", "engineering"]},
        {"name": "eng_quarters",   "at": [-0.45,  0.0, 0.0],  "between": ["engineering", "quarters"]},
        {"name": "mezz_corridor",  "at": [-0.45,  0.0, 3.20], "between": ["mezzanine", "tactical_spine"]},
        {"name": "cockpit_door",   "at": [14.85,  0.0, 3.18], "between": ["tactical_spine", "cockpit"]},
        {"name": "airlock_port",   "at": [-1.80,  5.54, 1.05],"between": ["outside", "engineering"]},
        {"name": "airlock_stbd",   "at": [-1.80, -5.54, 1.05],"between": ["outside", "engineering"]},
    ]
    engine_nozzles_list = [
        {"name": "main_port_inner", "point": [-26.4,  3.85, 4.55], "direction": [-1.0, 0.0, 0.0], "radius": 1.48},
        {"name": "main_stbd_inner", "point": [-26.4, -3.85, 4.55], "direction": [-1.0, 0.0, 0.0], "radius": 1.48},
        {"name": "main_port_outer", "point": [-25.0,  8.35, 4.12], "direction": [-1.0, 0.0, 0.0], "radius": 1.56},
        {"name": "main_stbd_outer", "point": [-25.0, -8.35, 4.12], "direction": [-1.0, 0.0, 0.0], "radius": 1.56},
    ]
    ramp_spec = {"hinge_f": -16.5, "hinge_r": 0.0, "hinge_u": 0.0, "width": 4.4, "foot": [-22.6, 0.0, -GEAR_M]}
    art_plan = build_halcyon_v7_articulation_plan()
    split_active = bool(articulation_export and articulation_export.get("split_parts_exported"))
    parts_entries = (
        list(articulation_export["parts_report_entries"])
        if split_active and articulation_export is not None
        else [p.to_report_dict(include_ue_mesh=False) for p in art_plan["parts"]]
    )
    turret_entries = [t.to_report_dict(include_split_meshes=split_active) for t in art_plan["turrets"]]
    doors_entries = enrich_ship_doors_with_shared_leaves(SHIP_ID, doors_list, include_leaf_meshes=split_active)

    report: dict[str, Any] = {
        "name": SHIP_ID,
        "display_name": SHIP_DISPLAY_NAME,
        "version": "v7.0_bespoke_curved_carapace_corvette",
        "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
        "manufacturer": SHIP_MANUFACTURER,
        "hull_registry": SHIP_REGISTRY,
        "class": SHIP_CLASS,
        "role": "Curved-Carapace / Slim-Keel 5-Seat Armored Gunship Corvette",
        "triangles": int(total_tris),
        "object_count": int(object_count),
        "bespoke_ext_instances": len(HALCYON_V7_BESPOKE_PLACEMENTS),
        "bespoke_ext_parts_used": dict(sorted(bespoke_counts.items())),
        "engineered_zones": list(HALCYON_V7_ENGINEERED_ZONES),
        "kit_parts_used": sorted(used_ty_parts or []),
        "materials": mat_list,
        "clearcoat_audit": cc_audit or default_cc,
        "sightline_audit": sightline_audit or default_sight,
        "inspection_renders": dict(HALCYON_V7_INSPECTION_RENDERS),
        "glb": {"file": "halcyon_v7.glb", **(glb_info or {"valid_multi_material": True})},
        "collision_glb": {"file": "halcyon_v7_c.glb", **(col_glb_info or {"valid_collision_mesh": True})},
        "length": length,
        "width": width,
        "height": height,
        "gear_m": GEAR_M,
        "belly_m": BELLY_M,
        "bounds": {
            "f": [round(float(bmin[0]), 2), round(float(bmax[0]), 2)],
            "r": [round(float(bmin[1]), 2), round(float(bmax[1]), 2)],
            "u": [round(float(bmin[2]), 2), round(float(bmax[2]), 2)],
        },
        "hull_box": {
            "middle": [round((float(bmin[0]) + float(bmax[0])) * 0.5, 2), 0.0, round((float(bmin[2]) + float(bmax[2])) * 0.5, 2)],
            "half": [round(length * 0.5, 2), round(width * 0.5, 2), round(height * 0.5, 2)],
        },
        "decks": {"lower": DECK_LOWER_Z, "upper": DECK_UPPER_Z},
        "seat": {"f": PILOT_SEAT_POS[0], "r": PILOT_SEAT_POS[1], "u": PILOT_SEAT_POS[2]},
        "pilot_eye": {"f": PILOT_EYE_POS[0], "r": PILOT_EYE_POS[1], "u": PILOT_EYE_POS[2]},
        "stand_by_seat": {"f": 19.25, "r": 0.0, "u": 3.18},
        "boarding_point": {"f": -22.6, "r": 0.0, "u": -GEAR_M},
        "ramp": ramp_spec,
        "ramps": [ramp_spec],
        "cockpit": {
            "type": "5_seat_armored_wedge_corvette_cockpit",
            "seat_count": 5,
            "box": {"f": [14.85, 22.3], "r": [-3.2, 3.2], "u": [3.18, 5.45]},
            "pilot_eye": {"f": PILOT_EYE_POS[0], "r": PILOT_EYE_POS[1], "u": PILOT_EYE_POS[2]},
        },
        "walk_bounds": {
            "overall": {"f": [-16.5, 22.3], "r": [-5.0, 5.0], "u": [0.0, 6.0]},
            "rooms": rooms_list,
        },
        "rooms": rooms_list,
        "doors": doors_entries,
        "hatches": doors_entries,
        "stairs": [{"name": "engineering_mezzanine", "foot": [-5.20, 2.05, 0.0], "head": [-2.50, 2.05, 3.20]}],
        "bunks": [
            {"point": [1.2,  0.95, 0.0], "bed": [1.2,  1.85, 0.52], "faces": [0.0,  1.0, 0.0]},
            {"point": [3.8,  0.95, 0.0], "bed": [3.8,  1.85, 0.52], "faces": [0.0,  1.0, 0.0]},
            {"point": [6.4,  0.95, 0.0], "bed": [6.4,  1.85, 0.52], "faces": [0.0,  1.0, 0.0]},
            {"point": [1.2, -0.95, 0.0], "bed": [1.2, -1.85, 0.52], "faces": [0.0, -1.0, 0.0]},
            {"point": [3.8, -0.95, 0.0], "bed": [3.8, -1.85, 0.52], "faces": [0.0, -1.0, 0.0]},
            {"point": [6.4, -0.95, 0.0], "bed": [6.4, -1.85, 0.52], "faces": [0.0, -1.0, 0.0]},
        ],
        "stations": stations_list,
        "seats": stations_list[:5],
        "components": components_list,
        "systems": components_list,
        "conduits": conduits_list,
        "turrets": turret_entries,
        "guns": [
            {"name": "chin_casemate_port", "point": [16.8,  4.48, 0.90], "direction": [1.0, 0.0, 0.0]},
            {"name": "chin_casemate_stbd", "point": [16.8, -4.48, 0.90], "direction": [1.0, 0.0, 0.0]},
        ],
        "engine_nozzles": engine_nozzles_list,
        "engines": engine_nozzles_list,
        "lights": [
            {"kind": "cockpit", "point": [18.8, 0.0, 5.25]},
            {"kind": "cabin",   "point": [ 5.5, 0.0, 5.40]},
            {"kind": "cabin",   "point": [ 3.8, 0.0, 2.55]},
            {"kind": "engine",  "point": [-5.5, 0.0, 5.70]},
            {"kind": "cargo",   "point": [-13.5, 0.0, 2.70]},
            {"kind": "landing", "point": [26.8,  0.30, 3.30]},
            {"kind": "landing", "point": [26.8, -0.30, 3.30]},
        ],
        "walk_graph": {
            "nodes": [
                {"at": [-22.6, 0.0, -GEAR_M]},
                {"at": [-16.5, 0.0, 0.0]},
                {"at": [-13.5, 0.0, 0.0]},
                {"at": [-10.55, 0.0, 0.0]},
                {"at": [-5.5, 0.0, 0.0]},
                {"at": [-0.45, 0.0, 0.0]},
                {"at": [+3.8, 0.0, 0.0]},
                {"at": [-2.5, +2.05, 3.20]},
                {"at": [-0.45, 0.0, 3.20]},
                {"at": [+7.0, 0.0, 3.20]},
                {"at": [+14.85, 0.0, 3.18]},
                {"at": [+19.25, 0.0, 3.18]},
            ],
            "edges": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [4, 7], [7, 8], [8, 9], [9, 10], [10, 11]],
        },
        "parts": parts_entries,
    }
    if split_active and articulation_export is not None:
        report["articulated_parts"] = list(articulation_export["articulated_parts"])
        report["articulation_export"] = {
            "static_hull_glb": articulation_export.get("static_hull_glb", f"{SHIP_ID}_hull_static.glb"),
            "static_hull_ue_static_mesh": articulation_export.get(
                "static_hull_ue_static_mesh", "/Game/Art/Ships/V7/Halcyon/SM_halcyon_v7_hull_static"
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

    def _build_halcyon_v7_registry_material(out_dir: str) -> bpy.types.Material:
        os.makedirs(out_dir, exist_ok=True)
        decal_path = os.path.join(out_dir, "halcyon_v7_registry_decal.png")
        w, h = 1024, 256
        arr = np.zeros((h, w, 3), dtype=np.uint8)
        arr[:, :] = (66, 74, 84)
        _stroke_rect(arr, 8, 8, w - 8, h - 8, (30, 36, 44), t=6)
        _fill_rect(arr, 18, 18, 72, h - 18, (54, 84, 118))
        _fill_rect(arr, 80, 18, 96, h - 18, (28, 34, 42))
        _draw_text(arr, "HALCYON // KF-701", 118, 48, scale=8, col=(212, 218, 226))
        _fill_rect(arr, 118, 134, w - 36, 140, (54, 84, 118))
        _draw_text(arr, "TESSEL YARDS MK-VII CORVETTE", 118, 164, scale=4, col=(164, 174, 186))
        rng = np.random.default_rng(70701)
        arr = np.clip(arr.astype(np.float32) + rng.normal(0.0, 6.0, size=(h, w, 1)), 0, 255).astype(np.uint8)
        _save_png_u8(decal_path, arr)
        m = _make_atlas_material("HAL7_ty_ship_registry", decal_path, emission_strength=0.0, roughness=0.70, base_mult=0.90)
        enforce_zero_clearcoat_material(m)
        return m

    def build_halcyon_v7_materials(out_dir: str) -> tuple[dict[str, bpy.types.Material], dict[str, bpy.types.Material]]:
        """Builds Halcyon V7's calibrated Polaris matte-satin 4K Herringbone-Torus PBR suite (Coat=0.0!)."""
        raw = build_tessel_yards_materials(livery="standard", wear=0.14)
        ty_mats: dict[str, bpy.types.Material] = {}
        for slot, src_m in raw.items():
            name = _HAL7_SC_EXT_OVERRIDES.get(slot, f"HAL7_{slot}")
            old = bpy.data.materials.get(name)
            if old is not None:
                try:
                    bpy.data.materials.remove(old)
                except Exception:
                    pass
            m = src_m.copy()
            m.name = name
            ty_mats[slot] = m

        # Calibrated naval corvette 4K Herringbone-Torus plating (broad 10m military armor rhythm, Coat=0.0!)
        ty_mats["ty_hull_gunmetal"] = make_sc_4k_panel_material(
            _HAL7_SC_EXT_OVERRIDES["ty_hull_gunmetal"], "sc_hull_panel_dark_4k",
            tint=(0.56, 0.60, 0.67), uv_scale=0.20,
            rough_min=0.55, rough_max=0.78, metallic_scale=0.94, metallic_bias=0.08,
            specular=0.29, normal_strength=0.84, ao_strength=0.48, edge_wear=0.20, micro_bump=0.05,
        )
        ty_mats["ty_hull_ceramic_white"] = make_sc_4k_panel_material(
            _HAL7_SC_EXT_OVERRIDES["ty_hull_ceramic_white"], "sc_hull_panel_light_4k",
            tint=(0.68, 0.72, 0.77), uv_scale=0.19,
            rough_min=0.58, rough_max=0.80, metallic_scale=0.84, metallic_bias=0.06,
            specular=0.27, normal_strength=0.76, ao_strength=0.44, edge_wear=0.16, micro_bump=0.045,
        )
        ty_mats["ty_hull_slate"] = make_sc_4k_panel_material(
            _HAL7_SC_EXT_OVERRIDES["ty_hull_slate"], "sc_hull_panel_dark_4k",
            tint=(0.82, 0.87, 0.94), uv_scale=0.20,
            rough_min=0.55, rough_max=0.76, metallic_scale=0.96, metallic_bias=0.08,
            specular=0.30, normal_strength=0.80, ao_strength=0.46, edge_wear=0.20, micro_bump=0.05,
        )
        # Muted Polaris steel-blue beltline fascia band (ZERO olive camo, ZERO toy orange!)
        ty_mats["ty_hull_accent_amber"] = make_sc_4k_panel_material(
            _HAL7_SC_EXT_OVERRIDES["ty_hull_accent_amber"], "sc_hull_panel_light_4k",
            tint=(0.24, 0.38, 0.54), uv_scale=0.24,
            rough_min=0.58, rough_max=0.78, metallic_scale=0.52, metallic_bias=0.02,
            specular=0.25, normal_strength=0.70, ao_strength=0.46, edge_wear=0.18, micro_bump=0.045,
        )
        # Deep recessed spine canyons & underbelly structural wells -> 4K mechanical trim sheet!
        ty_mats["ty_armor_carbon"] = make_sc_4k_panel_material(
            _HAL7_SC_EXT_OVERRIDES["ty_armor_carbon"], "sc_hull_greeble_trim_4k",
            tint=(0.26, 0.29, 0.34), uv_scale=0.30,
            rough_min=0.66, rough_max=0.84, metallic_scale=0.66, metallic_bias=0.04,
            specular=0.23, normal_strength=0.92, ao_strength=0.58, edge_wear=0.12, micro_bump=0.06,
        )
        ty_mats["ty_floor_deck_tile"] = make_sc_4k_panel_material(
            "HAL7_ty_floor_deck_tile", "sc_hull_panel_dark_4k",
            tint=(0.56, 0.60, 0.65), uv_scale=0.42,
            rough_min=0.62, rough_max=0.80, metallic_scale=0.64, metallic_bias=0.05,
            specular=0.24, normal_strength=0.80, ao_strength=0.52, edge_wear=0.14, micro_bump=0.05,
        )
        ty_mats["ty_canopy_glass"] = make_smoked_military_canopy_glass("HAL7_ty_canopy_glass")
        ty_mats["ty_ship_registry"] = _build_halcyon_v7_registry_material(out_dir)

        for k in ("ty_hull_gunmetal", "ty_hull_ceramic_white", "ty_hull_slate", "ty_hull_accent_amber", "ty_armor_carbon"):
            _tune_material_ao_distance(ty_mats[k], 0.72)

        kit_mats = build_tessel_v7_ext_materials(uv_scale=0.20, panel_normal_strength=0.80, ao_strength=0.46)
        for m in list(ty_mats.values()) + list(kit_mats.values()):
            enforce_zero_clearcoat_material(m)
        return ty_mats, kit_mats

    # -----------------------------------------------------------------------
    # 1. CURVATURE-CONFORMED HALCYON V7 EXTERIOR HULL (2 DEEP SPINE CANYONS!)
    # -----------------------------------------------------------------------
    def _build_halcyon_v7_ramp_geometry(b: ShipKitBuilder) -> None:
        ramp_dx, ramp_dz = 6.05, GEAR_M
        ramp_len = math.hypot(ramp_dx, ramp_dz)
        ramp_ang = math.atan2(-ramp_dz, ramp_dx)
        b.push_tr((-16.5 - ramp_dx * 0.5, 0.0, -ramp_dz * 0.5), (0.0, ramp_ang, 0.0))
        b.chamfer_box((0.0, 0.0, -0.12), (ramp_len, 4.40, 0.24), cut=0.06, mat="ty_hull_gunmetal", bucket="heavy")
        for rx in (-2.2, -0.75, 0.75, 2.2):
            b.box((rx, 0.0, 0.01), (1.28, 3.80, 0.03), "ty_floor_deck_tile", bucket="plate")
        for side in (-1.0, 1.0):
            b.box((0.0, side * 2.08, 0.08), (ramp_len, 0.24, 0.20), "ty_int_frame_dark", bucket="mech")
            b.box((0.0, side * 1.92, 0.02), (ramp_len - 0.3, 0.14, 0.03), "ty_hazard_yellow", bucket="fine")
            b.box((0.0, side * 1.96, 0.16), (ramp_len - 0.6, 0.05, 0.05), "ty_emi_warm", bucket="raw")
        b.pop_xform()

    def _build_halcyon_v7_split_hull_parts(
        partitioner: V7PartPartitioner,
        mats: dict[str, bpy.types.Material],
    ) -> None:
        """Builds Halcyon V7 wide stern rover ramp and twin telescopic pistons into dedicated buckets."""
        slots = list(TY_SLOTS) + ["ty_ship_registry"]
        rb = ShipKitBuilder("halcyon_v7_stern_ramp", slots=slots)
        _build_halcyon_v7_ramp_geometry(rb)
        partitioner.add_builder(
            "stern_ramp",
            rb,
            mats,
            uv_proj_fn=lambda md: project_herringbone_torus_uvs(
                md, uv_per_meter=0.50, cylindrical_wrap=True, arch_z_base=2.40, arch_radius_m=10.8
            ),
        )
        for side, pname in ((+1.0, "ramp_piston_port"), (-1.0, "ramp_piston_stbd")):
            p_top = (-16.4, side * 2.25, 2.35)
            p_bot = (-20.4, side * 2.15, -1.45)
            plen = piston_length_m(p_top, p_bot)
            pb = ShipKitBuilder(f"halcyon_v7_{pname}", slots=slots)
            pb.hydraulic_piston((0.0, 0.0, 0.0), (plen, 0.0, 0.0), barrel_r=0.14, barrel_frac=0.55)
            partitioner.add_builder(pname, pb, mats)

    def _build_halcyon_v7_exterior_hull(
        mats: dict[str, bpy.types.Material],
        *,
        include_moving_parts: bool = True,
    ) -> bpy.types.Object:
        """Sculpts Halcyon V7's compound-curved vaulted carapace, twin deep longitudinal mechanical
        spine canyons, 2:1 undercut keel, sleek 5-seat armored wedge prow & open stern rover ramp."""
        slots = list(TY_SLOTS) + ["ty_ship_registry"]
        b = ShipKitBuilder("halcyon_v7_hull_exterior", slots=slots)

        # ==============================================================
        # A. BROAD COMPOUND-CURVED VAULTED UPPER CARAPACE (X = -21.8 .. +15.0)
        # ==============================================================
        upper_stations = [
            (-21.8,  9.20, 6.50, 2.55, 5.20, 6.20, 5.45),
            (-18.5, 10.25, 7.05, 2.40, 5.45, 6.22, 5.45),
            (-14.0, 10.70, 7.42, 2.35, 5.45, 6.25, 5.45),
            (-8.5,  10.85, 7.62, 2.35, 5.45, 6.25, 5.45),
            (-2.0,  10.75, 7.65, 2.35, 5.45, 6.25, 5.45),
            (+3.5,  10.05, 7.45, 2.38, 5.30, 6.20, 5.30),
            (+8.0,   8.40, 6.96, 2.44, 4.75, 6.08, 4.55),
            (+12.0,  6.55, 6.40, 2.52, 4.00, 5.90, 3.65),
            (+15.0,  5.15, 5.88, 2.58, 3.45, 5.66, 3.30),
        ]

        def _upper_c_arch_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
            x, ym, zc, zb, y_tuck, z_ic, y_in = st
            outer = [
                (x, -y_tuck,        zb),
                (x, -ym * 0.86,     zb + 0.30),
                (x, -ym * 1.00,     zb + 1.32),
                (x, -ym * 0.96,     zb + 2.45),
                (x, -ym * 0.78,     zc - 1.02),
                (x, -ym * 0.44,     zc - 0.22),
                (x,  0.0,           zc + 0.08),
                (x, +ym * 0.44,     zc - 0.22),
                (x, +ym * 0.78,     zc - 1.02),
                (x, +ym * 0.96,     zb + 2.45),
                (x, +ym * 1.00,     zb + 1.32),
                (x, +ym * 0.86,     zb + 0.30),
                (x, +y_tuck,        zb),
            ]
            inner = [
                (x, +y_in, zb + 0.15),
                (x, +y_in, z_ic),
                (x,  0.0,  z_ic + 0.08),
                (x, -y_in, z_ic),
                (x, -y_in, zb + 0.15),
            ]
            return outer + inner

        # Dark structural sub-hull forming the recessed bed of BOTH deep longitudinal spine canyons!
        b.loft_sections(
            [_upper_c_arch_ring(st) for st in upper_stations],
            mat="ty_armor_carbon", bucket="heavy", cap_start=True, cap_end=True,
        )

        def _interp_upper(x_val: float) -> tuple[float, float, float, float]:
            for i in range(len(upper_stations) - 1):
                a, c = upper_stations[i], upper_stations[i + 1]
                if a[0] <= x_val <= c[0]:
                    t = (x_val - a[0]) / max(1e-5, c[0] - a[0])
                    return (
                        x_val,
                        a[1] + (c[1] - a[1]) * t,
                        a[2] + (c[2] - a[2]) * t,
                        a[3] + (c[3] - a[3]) * t,
                    )
            s = upper_stations[0] if x_val < upper_stations[0][0] else upper_stations[-1]
            return (x_val, s[1], s[2], s[3])

        def _curved_carapace_cheek(
            x_list: list[tuple[float, float, float, float]],
            side: float,
            u0: float = 0.00,
            u1: float = 0.82,
            t_off: float = 0.28,
            thick: float = 0.26,
            mat: str = "ty_hull_ceramic_white",
        ) -> None:
            """Unbroken continuous compound-curved carapace cheek armor band (`u in [0.00..0.82]`).
            Stopping cleanly at `u1 = 0.82` (Y ~= +/-3.55 m) carves TWO deep, engineered
            longitudinal mechanical spine canyons flanking the central armored dorsal spine —
            ZERO flat rectangular Lego blocks pasted onto the curved flank!"""
            secs = []
            n_arc = 9
            for x, ym, zc, zb in x_list:
                z0 = zb + 1.54
                zh = (zc + 0.10) - z0
                y_outer_base = ym * 0.998 + t_off
                y_crown = ym * 0.16 + t_off * 0.5
                pts_out, pts_in = [], []
                for k in range(n_arc):
                    u = u0 + (u1 - u0) * k / (n_arc - 1)
                    ang = u * (math.pi * 0.48)
                    cy = math.pow(max(0.0, math.cos(ang)), 0.86)
                    sz = math.pow(max(0.0, math.sin(ang)), 0.88)
                    yy = y_crown + (y_outer_base - y_crown) * cy
                    zz = z0 + zh * sz
                    ny, nz = max(0.14, cy), max(0.14, sz)
                    nl = math.hypot(ny, nz)
                    ny, nz = ny / nl, nz / nl
                    pts_out.append((x, side * yy, zz))
                    pts_in.append((x, side * (yy - ny * thick), zz - nz * thick))
                ring = pts_out + list(reversed(pts_in))
                secs.append(ring if side > 0 else list(reversed(ring)))
            b.loft_sections(secs, mat=mat, bucket="plate", cap_start=True, cap_end=True)

        # 6 Continuous Interlocking Curved Carapace Armor Bays (clean rest areas separated by 4 cm seams!)
        carapace_bays = [
            (-21.0, -15.2, 0.00, 0.84, "ty_hull_slate"),
            (-14.6,  -9.0, 0.00, 0.80, "ty_hull_ceramic_white"),
            ( -8.4,  -3.8, 0.00, 0.80, "ty_hull_ceramic_white"),
            ( -3.2,  +4.6, 0.00, 0.80, "ty_hull_ceramic_white"),
            ( +5.2, +10.4, 0.00, 0.84, "ty_hull_slate"),
            (+10.8, +15.1, 0.00, 0.92, "ty_hull_gunmetal"),
        ]
        for side in (-1.0, 1.0):
            for x0, x1, u0, u1, mat_c in carapace_bays:
                xs = [x0 + (x1 - x0) * k / 4.0 for k in range(5)]
                pts = [_interp_upper(xx) for xx in xs]
                _curved_carapace_cheek(pts, side, u0=u0, u1=u1, t_off=0.28, thick=0.26, mat=mat_c)

            # Stepped Longitudinal Canyon Rim Coaming Lip crowning the inboard cliff of each curved cheek!
            rim_secs = []
            for xx in (-18.5, -13.0, -6.5, 0.0, +6.5, +11.2):
                _, ym, zc, _ = _interp_upper(xx)
                yr = side * max(2.85, ym * 0.345)
                ring = [
                    (xx, yr, zc - 0.14),
                    (xx, yr + side * 0.42, zc - 0.24),
                    (xx, yr + side * 0.34, zc + 0.16),
                    (xx, yr - side * 0.04, zc + 0.18),
                ]
                rim_secs.append(ring if side > 0 else list(reversed(ring)))
            b.loft_sections(rim_secs, mat="ty_hull_slate", bucket="plate")

            # Sweeping Lower Overhang Curved Chine Skirt hugging the dramatic 2:1 undercut
            skirt_secs = []
            for xx in (-21.0, -16.0, -10.0, -3.5, +2.5, +8.0, +12.2, +15.0):
                _, ym, _, zb = _interp_upper(xx)
                ring = [
                    (xx, side * (ym * 0.85), zb + 0.16),
                    (xx, side * (ym * 1.035), zb + 1.32),
                    (xx, side * (ym * 1.015), zb + 1.66),
                    (xx, side * (ym * 0.84), zb + 0.48),
                ]
                skirt_secs.append(ring if side > 0 else list(reversed(ring)))
            b.loft_sections(skirt_secs, mat="ty_hull_slate", bucket="heavy")

            # Razor-Crisp Muted Polaris Steel-Blue Beltline Band hugging the chine contour
            stripe_secs = []
            for xx in (-18.5, -11.0, -3.0, +4.0, +10.2, +14.8):
                _, ym, _, zb = _interp_upper(xx)
                ring = [
                    (xx, side * (ym * 1.022), zb + 1.50),
                    (xx, side * (ym * 1.046), zb + 1.56),
                    (xx, side * (ym * 1.032), zb + 1.88),
                    (xx, side * (ym * 1.004), zb + 1.84),
                ]
                stripe_secs.append(ring if side > 0 else list(reversed(ring)))
            b.loft_sections(stripe_secs, mat="ty_hull_accent_amber", bucket="fine")

            # Flush Recessed Armored Flank Porthole Slit Windows (conformed +22 deg flush w/ carapace — ZERO protruding nubs!)
            for wx in (-7.2, -4.6, -2.0, +0.6, +3.2, +5.8):
                _, ym, _, zb = _interp_upper(wx)
                _, ym_f, _, _ = _interp_upper(wx + 0.5)
                _, ym_b, _, _ = _interp_upper(wx - 0.5)
                yaw = side * math.atan2(ym_f - ym_b, 1.0)
                wy = side * (ym * 0.968 + 0.04)
                wz = zb + 2.38
                b.push_tr((wx, wy, wz), (side * math.radians(+22.0), 0.0, yaw))
                b.chamfer_box((0.0, 0.0, 0.0), (1.30, 0.14, 0.50), cut=0.06, mat="ty_int_frame_dark", bucket="mech")
                b.box((0.0, side * 0.03, 0.0), (1.04, 0.10, 0.30), "ty_armor_carbon", bucket="fine")
                b.box((0.0, side * 0.06, 0.0), (0.94, 0.03, 0.20), "ty_emi_warm", bucket="raw")
                b.box((0.0, side * 0.08, 0.0), (1.00, 0.02, 0.28), "ty_canopy_glass", bucket="raw")
                b.box((0.0, side * 0.09, 0.0), (0.06, 0.03, 0.30), "ty_titanium_bare", bucket="fine")
                b.pop_xform()

            # Flush Conformal Bow & Stern Shoulder RCS Quad-Thruster Pockets (recessed cleanly into hull cheek!)
            for rx_h, ry_h, rz_h in ((+16.6, 4.10, 3.65), (-18.2, 7.85, 4.95)):
                b.chamfer_box((rx_h, side * ry_h, rz_h), (1.10, 0.18, 0.52), cut=0.04, mat="ty_armor_carbon", bucket="mech")
                for dx_n in (-0.28, +0.28):
                    b.cylinder((rx_h + dx_n, side * (ry_h + 0.03), rz_h), 0.10, 0.14, "ty_titanium_bare", segs=12,
                               bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))

            # Flush-Recessed Hull Registry Frame ("HALCYON // KF-701") hugging the curved carapace slope!
            b.push_tr((-1.0, side * 11.10, 4.02), (side * math.radians(+22.0), 0.0, 0.0))
            b.chamfer_box((0.0, -side * 0.04, 0.0), (4.68, 0.09, 0.84), cut=0.05, mat="ty_int_frame_dark", bucket="mech")
            b.pop_xform()
            b._atlas_quad(
                center=(-1.0, side * 11.14, 4.02),
                width=4.46,
                height=0.72,
                mat="ty_ship_registry",
                uv_rect=(0.0, 0.0, 1.0, 1.0),
                facing="+Y" if side > 0 else "-Y",
                tilt_x=side * math.radians(+22.0),
                yaw_z=0.0,
                roll_y=0.0,
            )

        # ==============================================================
        # B. RAISED CENTRAL ARMORED DORSAL SPINE FORMING TWIN LONGITUDINAL CANYONS!
        # ==============================================================
        spine_stations = [
            (-20.4, 1.65, 6.72, 7.46),
            (-14.5, 1.80, 7.28, 7.92),
            (-7.5,  1.85, 7.50, 8.16),
            (-1.2,  1.92, 7.52, 8.20),
            (+4.8,  1.78, 7.24, 7.90),
            (+9.8,  1.62, 6.66, 7.22),
            (+14.6, 1.42, 5.86, 6.30),
            (+18.2, 1.18, 5.44, 5.76),
        ]
        spine_secs = [
            [(x, -hw, zb), (x, +hw, zb), (x, +hw * 0.82, zt), (x, 0.0, zt + 0.12), (x, -hw * 0.82, zt)]
            for x, hw, zb, zt in spine_stations
        ]
        b.loft_sections(spine_secs, mat="ty_hull_gunmetal", bucket="heavy")

        # Stepped chalk-grey interlocking dorsal spine crown armor plates (clean military rest bands!)
        for x0, x1, z0, z1 in ((-15.5, -5.2, 7.82, 8.16), (+0.6, +6.2, 8.12, 7.70)):
            b.loft_sections([
                [(x0, -1.32, z0), (x0, +1.32, z0), (x0, +1.12, z0 + 0.16), (x0, -1.12, z0 + 0.16)],
                [(x1, -1.32, z1), (x1, +1.32, z1), (x1, +1.12, z1 + 0.16), (x1, -1.12, z1 + 0.16)],
            ], mat="ty_hull_ceramic_white", bucket="plate")

        # ==============================================================
        # C. SLEEK INTEGRATED 5-SEAT ARMORED CORVETTE WEDGE COCKPIT PROW!
        #    (X = +14.8 .. +26.8 m — MONOTONICALLY TAPERING, ZERO TURTLE HEAD!)
        # ==============================================================
        prow_lower_stations = [
            (14.8,  5.15, 4.18, 3.40, 2.56, 3.55, 4.10),
            (17.2,  4.35, 3.45, 2.80, 2.48, 3.48, 4.04),
            (19.6,  3.52, 2.65, 2.15, 2.50, 3.44, 4.00),
            (21.6,  2.78, 1.98, 1.60, 2.60, 3.40, 3.96),
            (22.55, 2.38, 1.48, 1.32, 2.68, 3.38, 3.94),
        ]
        prow_lower_rings = [
            [
                (x, -yb, zb), (x, +yb, zb), (x, +yc, zc), (x, +ys, zs - 0.08),
                (x, +ys * 0.90, 3.12), (x, -ys * 0.90, 3.12), (x, -ys, zs - 0.08), (x, -yc, zc),
            ]
            for x, yc, ys, yb, zb, zc, zs in prow_lower_stations
        ]
        b.loft_sections(prow_lower_rings, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

        # Tapered Armored Nose Glacis Beak ahead of windshield (X = +22.35 .. +26.80 m)
        nose_beak_rings = [
            [(x, -yb, zb), (x, +yb, zb), (x, +yc, zc), (x, +yt, zt), (x, 0.0, zt + 0.03), (x, -yt, zt), (x, -yc, zc)]
            for x, yb, yc, yt, zb, zc, zt in NOSE_BEAK_STATIONS
        ]
        b.loft_sections(nose_beak_rings, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

        # Flanking stepped chalk-grey nose glacis plates framing a clean recessed dark center sensor seam
        for side in (-1.0, 1.0):
            n_plate = [
                [(22.55, side * 0.42, 3.86), (22.55, side * 1.44, 3.84), (22.55, side * 1.34, 3.95), (22.55, side * 0.48, 3.97)],
                [(24.60, side * 0.34, 3.64), (24.60, side * 1.06, 3.62), (24.60, side * 0.96, 3.73), (24.60, side * 0.38, 3.75)],
                [(26.55, side * 0.18, 3.45), (26.55, side * 0.56, 3.44), (26.55, side * 0.48, 3.52), (26.55, side * 0.22, 3.53)],
            ]
            if side < 0:
                n_plate = [list(reversed(s)) for s in n_plate]
            b.loft_sections(n_plate, mat="ty_hull_ceramic_white", bucket="plate")

            cheek_secs = [
                [(14.8, side * 4.20, 3.95), (14.8, side * 5.26, 3.52), (14.8, side * 5.02, 4.35), (14.8, side * 3.96, 4.45)],
                [(18.2, side * 3.12, 3.92), (18.2, side * 4.08, 3.46), (18.2, side * 3.85, 4.18), (18.2, side * 2.98, 4.26)],
                [(21.5, side * 2.02, 3.86), (21.5, side * 2.86, 3.42), (21.5, side * 2.66, 3.98), (21.5, side * 1.92, 4.04)],
                [(25.6, side * 0.88, 3.56), (25.6, side * 1.26, 3.32), (25.6, side * 1.14, 3.58), (25.6, side * 0.82, 3.62)],
            ]
            if side < 0:
                cheek_secs = [list(reversed(s)) for s in cheek_secs]
            b.loft_sections(cheek_secs, mat="ty_hull_slate", bucket="plate")

            b_stripe = [
                [(14.8, side * 5.14, 3.64), (14.8, side * 5.30, 3.70), (14.8, side * 5.24, 3.96), (14.8, side * 5.06, 3.92)],
                [(19.8, side * 3.50, 3.52), (19.8, side * 3.64, 3.56), (19.8, side * 3.58, 3.78), (19.8, side * 3.44, 3.74)],
                [(25.8, side * 1.18, 3.36), (25.8, side * 1.28, 3.40), (25.8, side * 1.22, 3.52), (25.8, side * 1.12, 3.48)],
            ]
            if side < 0:
                b_stripe = [list(reversed(s)) for s in b_stripe]
            b.loft_sections(b_stripe, mat="ty_hull_accent_amber", bucket="fine")

            # Integrated recessed bow landing headlights & hooded amber prow marker slits
            b.box((26.86, side * 0.30, 3.30), (0.08, 0.18, 0.07), "ty_emi_warm", bucket="raw")
            b.box((23.60, side * 1.88, 3.56), (0.72, 0.06, 0.04), "ty_emi_amber", bucket="raw",
                  rot=(0.0, 0.0, side * -0.28))

        b.chamfer_box((26.78, 0.0, 3.30), (0.28, 0.90, 0.22), cut=0.05, mat="ty_armor_carbon", bucket="mech")
        for cx, cw, cz in ((17.2, 4.2, 2.44), (20.4, 3.0, 2.52), (23.4, 1.9, 2.74)):
            b.chamfer_box((cx, 0.0, cz), (2.2, cw, 0.18), cut=0.18, mat="ty_armor_carbon", bucket="plate")

        # Sleek Low-Profile Monotonically Tapered Cockpit Roof Hood
        croof_secs = [
            [(x, -yo, zb), (x, +yo, zb), (x, +yo * 0.88, zt - 0.16), (x, +yt * 0.65, zt),
             (x, 0.0, zt + 0.08), (x, -yt * 0.65, zt), (x, -yo * 0.88, zt - 0.16)]
            for x, yo, yt, zb, zt in COCKPIT_ROOF_STATIONS
        ]
        b.loft_sections(croof_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

        ccap_secs = [
            [(x, -yt * 0.68, zt - 0.02), (x, +yt * 0.68, zt - 0.02), (x, +yt * 0.50, zt + 0.14),
             (x, 0.0, zt + 0.19), (x, -yt * 0.50, zt + 0.14)]
            for x, _, yt, _, zt in COCKPIT_ROOF_STATIONS[:-1]
        ]
        b.loft_sections(ccap_secs, mat="ty_hull_ceramic_white", bucket="plate")

        for side in (-1.0, 1.0):
            sh_secs = [
                [(14.4, side * 3.20, 3.88), (14.4, side * 5.15, 3.88), (14.4, side * 4.42, 5.68), (14.4, side * 3.05, 5.68)],
                [(16.4, side * 3.08, 4.02), (16.4, side * 4.00, 4.02), (16.4, side * 3.40, 5.48), (16.4, side * 2.86, 5.48)],
            ]
            if side < 0:
                sh_secs = [list(reversed(s)) for s in sh_secs]
            b.loft_sections(sh_secs, mat="ty_hull_slate", bucket="heavy")

        # Raked 5-Pane Smoked Armored Corvette Windshield (100% UNOBSTRUCTED 2.5m Center Pane!)
        sill_pts = [
            (16.25, +3.30, 4.10), (18.70, +2.68, 4.04), (21.15, +1.96, 3.96), (22.45, +1.25, 3.92),
            (22.45, -1.25, 3.92), (21.15, -1.96, 3.96), (18.70, -2.68, 4.04), (16.25, -3.30, 4.10),
        ]
        brow_pts = [
            (16.25, +3.02, 5.46), (18.35, +2.44, 5.36), (20.10, +1.76, 5.26), (20.92, +1.18, 5.18),
            (20.92, -1.18, 5.18), (20.10, -1.76, 5.26), (18.35, -2.44, 5.36), (16.25, -3.02, 5.46),
        ]
        for i in range(len(sill_pts) - 1):
            p0, p1 = sill_pts[i], sill_pts[i + 1]
            q0, q1 = brow_pts[i], brow_pts[i + 1]
            sm = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5)
            qm = ((q0[0] + q1[0]) * 0.5, (q0[1] + q1[1]) * 0.5)
            zs, zb = (p0[2] + p1[2]) * 0.5, (q0[2] + q1[2]) * 0.5
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            slen, sang = math.hypot(dx, dy), math.atan2(dy, dx)
            ph = zs - 3.12
            b.chamfer_box((sm[0], sm[1], 3.12 + ph * 0.5), (slen + 0.14, 0.30, ph), cut=0.04,
                          mat="ty_int_frame_dark", bucket="heavy", rot=(0.0, 0.0, sang))
            b.box((sm[0], sm[1], zs), (slen + 0.16, 0.34, 0.10), "ty_hull_gunmetal", bucket="mech", rot=(0.0, 0.0, sang))
            b.box((qm[0], qm[1], zb + 0.05), (slen + 0.16, 0.32, 0.14), "ty_hull_gunmetal", bucket="mech", rot=(0.0, 0.0, sang))
            g_bm = b._bm("raw")
            v0, v1, v2, v3 = (g_bm.verts.new(Vector(p)) for p in (p0, p1, q1, q0))
            try:
                f = g_bm.faces.new([v0, v1, v2, v3])
                f.material_index = b.slot_idx["ty_canopy_glass"]
            except ValueError:
                pass

        for idx, (p, q) in enumerate(zip(sill_pts, brow_pts)):
            w_m = 0.11 if idx in (3, 4) else (0.15 if idx in (2, 5) else 0.22)
            b.beam((p[0], p[1], p[2] - 0.04), (q[0], q[1], q[2] + 0.06), w_m, 0.20, "ty_int_frame_dark", bucket="heavy")
            b.beam((p[0], p[1], p[2] - 0.02), (q[0], q[1], q[2] + 0.04), w_m * 0.42, 0.23, "ty_titanium_bare", bucket="mech")

        cockpit_floor_poly = [
            (14.80, -3.50), (17.20, -3.05), (19.60, -2.38), (21.60, -1.72), (22.30, -1.22),
            (22.30, +1.22), (21.60, +1.72), (19.60, +2.38), (17.20, +3.05), (14.80, +3.50),
        ]
        b.extrude_poly(cockpit_floor_poly, 0.16, axis="Z", center=(0.0, 0.0, 3.10), mat="ty_floor_deck_tile", bucket="heavy")
        for rx, rw, rz in ((16.2, 5.6, 5.44), (17.9, 4.6, 5.36), (19.5, 3.5, 5.26)):
            b.box((rx, 0.0, rz), (0.20, rw, 0.12), "ty_int_frame_dark", bucket="mech")
            b.box((rx + 0.14, 0.0, rz - 0.04), (0.05, rw * 0.68, 0.03), "ty_emi_warm", bucket="raw")

        # ==============================================================
        # D. SLIM TUCKED INDUSTRIAL UNDERBELLY KEEL & 2:1 OVERHANG STEP!
        #    (Clean armored keel flanks bridged by bespoke `tyv7_hal_keel_buttress_rib` — ZERO fence posts!)
        # ==============================================================
        for side in (-1.0, 1.0):
            u_flank = [
                (-16.8, 4.30, 4.95, 4.65, -0.35, 0.65, 2.55),
                (-13.8, 4.85, 5.55, 5.35, -1.35, 0.45, 2.55),
                (-6.0,  5.18, 5.68, 5.48, -1.55, 0.45, 2.55),
                (+3.0,  5.18, 5.65, 5.45, -1.55, 0.45, 2.55),
                (+8.5,  3.85, 5.25, 5.00, -1.35, 0.55, 2.55),
            ]
            uf_secs = []
            for x, y_in, y_out, y_top, zb, zm, zt in u_flank:
                pts = [(x, side * y_in, zb), (x, side * y_out, zm), (x, side * y_top, zt), (x, side * y_in, zt)]
                uf_secs.append(pts if side > 0 else list(reversed(pts)))
            b.loft_sections(uf_secs, mat="ty_hull_gunmetal", bucket="heavy")

            # Continuous Heavy Armored Hydraulic & Coolant Trunks nestled deep under the 2:1 overhang
            b.tube((-12.2, side * 6.08, 2.12), (+7.2, side * 5.82, 2.12), 0.13, "ty_hull_slate", segs=12)
            b.tube((-12.2, side * 6.48, 2.20), (+7.2, side * 6.20, 2.20), 0.085, "ty_copper_coil", segs=10)
            b.tube((-12.2, side * 6.84, 2.26), (+7.2, side * 6.52, 2.26), 0.075, "ty_titanium_bare", segs=10)

            # Flush Retracted Landing-Skid Sponson Bays
            spon_secs = [
                [(-14.2, side * 5.2, -1.25), (-14.2, side * 7.6, -1.20), (-14.2, side * 7.2, -0.25), (-14.2, side * 5.2, -0.15)],
                [(-12.2, side * 5.3, -1.48), (-12.2, side * 8.3, -1.36), (-12.2, side * 7.9, -0.18), (-12.2, side * 5.3, -0.04)],
                [(-4.5,  side * 5.3, -1.48), (-4.5,  side * 8.3, -1.36), (-4.5,  side * 7.9, -0.18), (-4.5,  side * 5.3, -0.04)],
                [(-2.2,  side * 5.2, -1.25), (-2.2,  side * 7.2, -1.18), (-2.2,  side * 6.8, -0.30), (-2.2,  side * 5.2, -0.18)],
            ]
            if side < 0:
                spon_secs = [list(reversed(s)) for s in spon_secs]
            b.loft_sections(spon_secs, mat="ty_hull_slate", bucket="heavy")
            b.chamfer_box((-8.3, side * 6.85, -0.08), (8.6, 2.15, 0.18), cut=0.18, mat="ty_hull_ceramic_white", bucket="plate")
            b.chamfer_box((-8.3, side * 8.20, -0.78), (0.95, 0.18, 0.26), cut=0.05, mat="ty_int_frame_dark", bucket="mech")
            b.box((-8.3, side * 8.29, -0.78), (0.64, 0.04, 0.11), "ty_emi_red" if side > 0 else "ty_emi_green", bucket="raw")
            for gx in (-11.6, -4.8):
                b.chamfer_box((gx, side * 7.10, -1.28), (2.4, 1.85, 0.56), cut=0.14, mat="ty_armor_carbon", bucket="heavy")

        belly_floor = [
            [(-16.8, -3.8, -0.35), (-16.8, +3.8, -0.35), (-16.8, +4.4, -0.16), (-16.8, -4.4, -0.16)],
            [(-13.6, -4.4, -1.48), (-13.6, +4.4, -1.48), (-13.6, +5.4, -0.16), (-13.6, -5.4, -0.16)],
            [(-5.0,  -4.6, -1.62), (-5.0,  +4.6, -1.62), (-5.0,  +5.5, -0.16), (-5.0,  -5.5, -0.16)],
            [(+5.5,  -4.5, -1.60), (+5.5,  +4.5, -1.60), (+5.5,  +5.4, -0.16), (+5.5,  -5.4, -0.16)],
            [(+8.8,  -3.9, -1.35), (+8.8,  +3.9, -1.35), (+8.8,  +4.9, -0.16), (+8.8,  -4.9, -0.16)],
        ]
        b.loft_sections(belly_floor, mat="ty_hull_gunmetal", bucket="heavy")
        for kx in (-10.0, -4.0, +2.0, +6.5):
            b.chamfer_box((kx, 0.0, -1.62), (3.2, 5.8, 0.22), cut=0.20, mat="ty_hull_slate", bucket="plate")
        b.ring((2.8, 0.0, -1.64), 1.95, 1.28, 0.34, "ty_int_frame_dark", segs=8, bucket="heavy")
        for side in (-1.0, 1.0):
            b.chamfer_box((7.8, side * 2.85, -1.20), (2.5, 1.75, 0.62), cut=0.14, mat="ty_armor_carbon", bucket="heavy")

        # Forward sweeping curved chin cradle (seamlessly cradling bespoke `tyv7_hal_flank_casemate_bay`!)
        chin_curve = [
            [(8.6,  -3.95, -1.36), (8.6,  +3.95, -1.36), (8.6,  +4.95, +0.55), (8.6,  +4.75, +2.55), (8.6,  -4.75, +2.55), (8.6,  -4.95, +0.55)],
            [(10.8, -3.55, -0.88), (10.8, +3.55, -0.88), (10.8, +4.42, +0.78), (10.8, +4.25, +2.58), (10.8, -4.25, +2.58), (10.8, -4.42, +0.78)],
            [(13.0, -2.90, +0.05), (13.0, +2.90, +0.05), (13.0, +3.72, +1.18), (13.0, +3.72, +2.60), (13.0, -3.72, +2.60), (13.0, -3.72, +1.18)],
            [(15.0, -2.30, +1.35), (15.0, +2.30, +1.35), (15.0, +3.18, +1.96), (15.0, +3.38, +2.60), (15.0, -3.38, +2.60), (15.0, -3.18, +1.96)],
            [(16.4, -1.85, +2.28), (16.4, +1.85, +2.28), (16.4, +2.75, +2.45), (16.4, +2.92, +2.58), (16.4, -2.92, +2.58), (16.4, -2.75, +2.45)],
        ]
        b.loft_sections(chin_curve, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

        # ==============================================================
        # E. BROAD OVERHANGING CURVED STERN TRANSOM BRIDGING BESPOKE QUAD DRIVES!
        # ==============================================================
        transom_secs = [
            [(-18.8, -9.8, 2.50), (-18.8, +9.8, 2.50), (-18.8, +10.2, 4.40), (-18.8, +8.4, 6.25), (-18.8, 0.0, 6.95), (-18.8, -8.4, 6.25), (-18.8, -10.2, 4.40)],
            [(-21.8, -9.4, 2.55), (-21.8, +9.4, 2.55), (-21.8, +9.8,  4.25), (-21.8, +8.0, 5.95), (-21.8, 0.0, 6.45), (-21.8, -8.0, 5.95), (-21.8, -9.8,  4.25)],
            [(-23.6, -7.8, 2.68), (-23.6, +7.8, 2.68), (-23.6, +8.2,  4.10), (-23.6, +6.6, 5.55), (-23.6, 0.0, 5.90), (-23.6, -6.6, 5.55), (-23.6, -8.2,  4.10)],
        ]
        b.loft_sections(transom_secs, mat="ty_hull_gunmetal", bucket="heavy")

        for side in (-1.0, 1.0):
            # Sleek interlocking stern dorsal radiator collar bridging transom to bespoke quad cowlings!
            b.chamfer_box((-19.2, side * 6.05, 6.18), (4.6, 2.45, 0.34), cut=0.18, mat="ty_hull_slate", bucket="heavy",
                          rot=(side * math.radians(-12.0), math.radians(-5.0), 0.0))
            b.chamfer_box((-21.6, side * 8.35, 2.18), (4.8, 2.30, 0.34), cut=0.16, mat="ty_armor_carbon", bucket="heavy")

        # ==============================================================
        # F. INTERNAL ARCHITECTURAL LINERS & WIDE FLUSH STERN ROVER RAMP
        # ==============================================================
        b.box((-5.5, 0.0, 6.06), (10.4, 10.8, 0.16), "ty_int_frame_dark", bucket="heavy")
        for rx in (-9.5, -7.5, -5.5, -3.5, -1.5):
            b.box((rx, 0.0, 5.92), (0.34, 10.4, 0.26), "ty_hull_gunmetal", bucket="heavy")
            b.box((rx, 0.0, 5.78), (0.14, 7.6, 0.05), "ty_emi_warm", bucket="raw")
        for side in (-1.0, 1.0):
            b.box((-5.5, side * 4.20, 3.12), (10.0, 2.30, 0.16), "ty_floor_deck_tile", bucket="heavy")
            b.box((-5.5, side * 3.06, 3.14), (10.0, 0.14, 0.18), "ty_hull_slate", bucket="mech")
        b.box((-1.35, 0.0, 3.12), (2.05, 6.20, 0.16), "ty_floor_deck_tile", bucket="heavy")
        b.box((-2.34, 0.0, 3.14), (0.14, 6.10, 0.18), "ty_hull_slate", bucket="mech")

        if include_moving_parts:
            _build_halcyon_v7_ramp_geometry(b)
            for side in (-1.0, 1.0):
                b.hydraulic_piston((-16.4, side * 2.25, 2.35), (-20.4, side * 2.15, -1.45), barrel_r=0.14, barrel_frac=0.55)

        # Flush Armored Aft Cargo Ramp Portal Frame + Overhead Floodlights
        b.chamfer_box((-17.6, 0.0, 2.95), (3.4, 5.8, 0.55), cut=0.16, mat="ty_hull_gunmetal", bucket="heavy")
        for side in (-1.0, 1.0):
            b.chamfer_box((-17.5, side * 2.95, 1.35), (3.2, 0.62, 3.05), cut=0.14, mat="ty_int_frame_dark", bucket="heavy")
            b.box((-19.2, side * 1.85, 2.66), (0.14, 0.58, 0.08), "ty_emi_warm", bucket="raw")

        hull_obj = b.finish(mats)
        # Curvature-conformed elliptical arch-wrapped 4K Herringbone-Torus UVs (ZERO harsh 45-deg seam lines!)
        project_herringbone_torus_uvs(
            hull_obj.data, uv_per_meter=0.50, cylindrical_wrap=True, arch_z_base=2.40, arch_radius_m=10.8
        )
        return hull_obj

    def _build_halcyon_v7_interior_bulkheads(mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        b = ShipKitBuilder("halcyon_v7_interior_shell", slots=TY_SLOTS)

        def _partition_with_door(x: float, half_w: float, z0: float, z1: float, door_hw: float = 1.15, door_h: float = 2.42):
            thick = 0.28
            flank_w = max(0.2, half_w - door_hw)
            for side in (-1.0, 1.0):
                b.box((x, side * (door_hw + flank_w * 0.5), (z0 + z1) * 0.5),
                      (thick, flank_w, z1 - z0), "ty_int_frame_dark", bucket="heavy")
                b.box((x + 0.15, side * (door_hw + flank_w * 0.5), (z0 + z1) * 0.5),
                      (0.06, flank_w - 0.16, (z1 - z0) - 0.24), "ty_int_wall_mid", bucket="plate")
                b.box((x - 0.15, side * (door_hw + flank_w * 0.5), (z0 + z1) * 0.5),
                      (0.06, flank_w - 0.16, (z1 - z0) - 0.24), "ty_int_wall_mid", bucket="plate")
            if z1 > z0 + door_h + 0.05:
                lh = z1 - (z0 + door_h)
                b.box((x, 0.0, z0 + door_h + lh * 0.5), (thick, door_hw * 2.04, lh), "ty_int_frame_dark", bucket="heavy")

        _partition_with_door(-10.55, 5.25, 0.0, 6.06, door_hw=1.25, door_h=2.50)
        _partition_with_door(-0.45,  5.25, 0.0, 3.08, door_hw=1.18, door_h=2.48)
        _partition_with_door(-0.45,  5.25, 3.14, 6.06, door_hw=1.18, door_h=2.48)
        _partition_with_door(14.85,  3.45, 3.12, 5.64, door_hw=1.10, door_h=2.36)
        b.box((8.45, 0.0, 1.45), (0.30, 7.2, 2.95), "ty_int_frame_dark", bucket="heavy")

        for side in (-1.0, 1.0):
            b.box((-5.5, side * 5.30, 3.04), (10.3, 0.22, 6.12), "ty_int_frame_dark", bucket="heavy")
            for rx in (-8.6, -5.5, -2.4):
                b.tube((rx, side * 5.08, 0.15), (rx, side * 5.08, 5.88), 0.075, "ty_pipe_power_amber", segs=14)
                b.tube((rx + 0.26, side * 5.08, 0.15), (rx + 0.26, side * 5.08, 5.88), 0.068, "ty_pipe_coolant_cyan", segs=14)
                b.box((rx + 0.13, side * 5.00, 3.16), (0.62, 0.24, 0.24), "ty_hull_gunmetal", bucket="mech")

        b.box((-13.55, 0.0, 2.98), (6.1, 8.8, 0.18), "ty_int_frame_dark", bucket="heavy")
        for side in (-1.0, 1.0):
            b.box((-13.55, side * 4.30, 1.48), (6.1, 0.22, 3.00), "ty_int_frame_dark", bucket="heavy")
        # Cargo Hold overhead warm strip lights & bolted outer-flank cargo crates/EVA lockers (central 4.4m rover lane open!)
        for cx_l in (-14.8, -12.4):
            b.box((cx_l, 0.0, 2.86), (0.28, 5.6, 0.06), "ty_emi_warm", bucket="raw")
            for side in (-1.0, 1.0):
                b.chamfer_box((cx_l, side * 3.25, 0.56), (1.65, 1.05, 1.10), cut=0.06, mat="ty_hull_slate", bucket="heavy")
                b.box((cx_l, side * 2.71, 0.56), (1.30, 0.04, 0.10), "ty_hazard_yellow", bucket="fine")
        # Crew Quarters forward rec/mess console & personal crew footlockers at X = +7.95
        b.chamfer_box((+7.85, 0.0, 0.52), (0.85, 2.40, 1.04), cut=0.05, mat="ty_int_wall_mid", bucket="heavy")
        b.box((+7.42, 0.0, 1.56), (0.06, 1.55, 0.62), "ty_emi_cyan", bucket="raw")

        b.chamfer_box((17.90, 0.0, 3.19), (5.2, 1.25, 0.025), cut=0.18, mat="ty_hull_slate", bucket="plate")
        for side in (-1.0, 1.0):
            b.box((17.90, side * 0.64, 3.205), (4.8, 0.03, 0.015), "ty_emi_cyan", bucket="raw")
        return b.finish(mats)

    # -----------------------------------------------------------------------
    # 2. WALKABLE 2-DECK COLLISION PROXY MESH (`halcyon_v7_c.glb`)
    # -----------------------------------------------------------------------
    def _build_halcyon_v7_ramp_collision_mesh(mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        """Walkable moving collision proxy for Halcyon V7's wide stern rover ramp (`halcyon_v7_stern_ramp_c.glb`)."""
        cb = ShipKitBuilder("halcyon_v7_stern_ramp_collision", slots=TY_SLOTS)
        ramp_len = math.hypot(6.05, GEAR_M)
        ramp_ang = math.atan2(-GEAR_M, 6.05)
        cb.box((-19.52, 0.0, -GEAR_M * 0.5 - 0.12), (ramp_len, 4.45, 0.24), "ty_armor_carbon", bucket="raw",
               rot=(0.0, ramp_ang, 0.0))
        return cb.finish(mats)

    def _build_halcyon_v7_collision_mesh(
        mats: dict[str, bpy.types.Material],
        *,
        include_moving_parts: bool = True,
    ) -> bpy.types.Object:
        """Watertight walkable 2-deck interior + exterior collision proxy (`halcyon_v7_c.glb`)."""
        cb = ShipKitBuilder("halcyon_v7_collision", slots=TY_SLOTS)
        # Lower deck walkable floor (-16.5..+8.4) (+ static stern rover ramp only when monolithic)
        cb.box((-4.1, 0.0, -0.18), (25.2, 10.6, 0.36), "ty_armor_carbon", bucket="raw")
        if include_moving_parts:
            ramp_len = math.hypot(6.05, GEAR_M)
            ramp_ang = math.atan2(-GEAR_M, 6.05)
            cb.box((-19.52, 0.0, -GEAR_M * 0.5 - 0.12), (ramp_len, 4.45, 0.24), "ty_armor_carbon", bucket="raw",
                   rot=(0.0, ramp_ang, 0.0))
        # Upper deck walkable floor (+0.0..+22.4 at Z=+3.08) + Mezzanine side ledges + Stair Landing & Ramp
        cb.box((+10.8, 0.0, +3.04), (23.2, 6.8, 0.24), "ty_armor_carbon", bucket="raw")
        for sy in (-1.0, 1.0):
            cb.box((-5.5, sy * 4.15, +3.06), (10.0, 2.35, 0.22), "ty_armor_carbon", bucket="raw")
            cb.box((-1.6, sy * 2.05, +3.06), (2.80, 2.30, 0.22), "ty_armor_carbon", bucket="raw")
        stair_len = math.hypot(2.70, 3.20)
        stair_pitch = math.atan2(3.20, 2.70)
        cb.box((-3.85, +2.05, 1.55), (stair_len, 1.25, 0.20), "ty_armor_carbon", bucket="raw",
               rot=(0.0, -stair_pitch, 0.0))
        # Outer vaulted upper carapace shell (leaving 2-deck interior cavities 100% navigable!)
        cb.box((-3.0, 0.0, +7.65), (36.8, 12.2, 0.90), "ty_armor_carbon", bucket="raw")
        for sy in (-1.0, 1.0):
            cb.box((-3.2, sy * 8.10, +4.90), (36.8, 5.60, 4.80), "ty_armor_carbon", bucket="raw")
            cb.box((-4.0, sy * 5.60, +1.05), (25.0, 0.80, 3.60), "ty_armor_carbon", bucket="raw")
            cb.box((-22.8, sy * 6.00, +4.30), (6.4, 6.60, 3.10), "ty_armor_carbon", bucket="raw")
        # Sleek wedge cockpit roof & tapered nose beak
        cb.box((+18.2, 0.0, +5.65), (6.6, 5.4, 0.45), "ty_armor_carbon", bucket="raw")
        cb.box((+24.5, 0.0, +3.25), (4.8, 3.4, 1.15), "ty_armor_carbon", bucket="raw")
        # 6 Landing gear columns grounded cleanly at -GEAR_M (omitted when split_parts=True -> ZERO ghost collision!)
        if include_moving_parts:
            for gx, gy in ((-11.6, +7.10), (-11.6, -7.10), (-4.8, +7.10), (-4.8, -7.10), (+7.8, +2.85), (+7.8, -2.85)):
                cb.box((gx, gy, -GEAR_M * 0.5 - 0.40), (1.45, 1.45, GEAR_M - 0.80), "ty_armor_carbon", bucket="raw")
        return cb.finish(mats)

    # -----------------------------------------------------------------------
    # 3. MASTER ASSEMBLY (BESPOKE TYV7_HAL_* EXTERIOR + 2-DECK INTERIOR!)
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
        key = f"hal7_ty__{part_id}"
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

    def build_halcyon_v7_scene(
        scene: bpy.types.Scene,
        kit_cache: dict[str, bpy.types.Mesh] | None = None,
        export_glb: bool = True,
        export_kit: bool = False,
        out_dir: str = HALCYON_V7_OUT_DIR,
        split_parts: bool = False,
    ) -> tuple[list[bpy.types.Object], dict[str, Any]]:
        """Assembles Halcyon V7 (curved carapace + 32 bespoke tyv7_hal_* placements + 2-deck interior)."""
        os.makedirs(out_dir, exist_ok=True)
        ty_mats, kit_mats = build_halcyon_v7_materials(out_dir)
        if kit_cache is None:
            kit_cache = {}

        if export_kit:
            _man, exported_meshes = build_and_export_v7_bespoke_kit(
                out_dir=TESSEL_V7_EXT_OUT_DIR, mats=kit_mats, keep_meshes=True
            )
            kit_cache.update(exported_meshes)

        objs: list[bpy.types.Object] = []
        used_ty_parts: set[str] = set()
        partitioner = V7PartPartitioner(SHIP_ID, out_dir, build_halcyon_v7_articulation_plan()) if split_parts else None

        # 1. Curvature-Conformed Exterior Hull + Interior Bulkhead Shell
        hull_obj = _build_halcyon_v7_exterior_hull(ty_mats, include_moving_parts=not split_parts)
        objs.append(hull_obj)
        if partitioner is not None:
            _build_halcyon_v7_split_hull_parts(partitioner, ty_mats)
        int_shell_obj = _build_halcyon_v7_interior_bulkheads(ty_mats)
        objs.append(int_shell_obj)

        # 2. Place All 32 Ship-Specific Bespoke `tyv7_hal_*` Corvette Assemblies (ZERO generic stamps!)
        for spec in HALCYON_V7_BESPOKE_PLACEMENTS:
            if split_parts and spec["part_id"] == "tyv7_hal_sunken_corvette_barbette":
                # Guard static dorsal S3 railgun barbette/barrels when split_parts=True so articulated
                # `SM_halcyon_v7_turret_dorsal_s3_railgun_{base,guns}` mounts cleanly at (-2.2, 0, +8.1) without clipping.
                continue
            mesh = get_bespoke_part_mesh(spec["part_id"], kit_mats, kit_cache, prefix="tyv7")
            ob = _spawn(
                scene, mesh, f"hal7_bespoke_{spec['name']}",
                tuple(spec["pos"]), tuple(spec["rot_deg"]), tuple(spec["scale"]),
            )
            objs.append(ob)

        def place_ty(pid: str, pos, rot_deg=(0.0, 0.0, 0.0), scale=1.0, name=None, bucket: str | None = None):
            used_ty_parts.add(pid)
            mesh = _get_ty_mesh(pid, ty_mats, kit_cache)
            ob = _spawn(scene, mesh, name or f"hal7_{pid}", pos, rot_deg, scale)
            if partitioner is not None and bucket is not None:
                partitioner.add_object(bucket, ob)
            else:
                objs.append(ob)
            return ob

        # 3. Core Ventral Turret, Chin Sensor & 6 Wide-Stance Landing Gear Struts (Grounded at Z = -2.85 m!)
        if not split_parts:
            # Guard baked static ventral turret housing when split_parts=True so articulated
            # `SM_halcyon_v7_turret_ventral_belly_{base,guns}` mounts cleanly at (2.8, 0, -1.66) without clipping.
            place_ty("ty_ext_dorsal_turret_housing", (2.8, 0.0, -1.66), (180, 0, 0), scale=1.58, name="hal7_turret_ventral")
        place_ty("ty_ext_sensor_nose_array",     (20.4, 0.0, 2.50), (180, 0, 0), scale=1.18, name="hal7_prow_chin_sensor")
        for tag, gx, gy, sc in (
            ("aft_port_1", -11.6, +7.10, 1.45),
            ("aft_stbd_1", -11.6, -7.10, 1.45),
            ("aft_port_2",  -4.8, +7.10, 1.45),
            ("aft_stbd_2",  -4.8, -7.10, 1.45),
            ("fwd_port",    +7.8, +2.85, 1.40),
            ("fwd_stbd",    +7.8, -2.85, 1.40),
        ):
            place_ty("ty_ext_landing_gear_strut", (gx, gy, -GEAR_M), (0, 0, 90), scale=sc, name=f"hal7_gear_{tag}", bucket=f"gear_{tag}")

        # 4. Preserved Lower Deck Walkable Interior (Z = 0.00 m: Cargo Hold, 2-Story Engine Room & Quarters)
        place_ty("ty_int_airlock_ramp_bay_4m", (-15.9, 0.0, 0.0), (0, 0, 180), scale=1.12, name="hal7_stern_airlock")
        for cx in (-14.4, -12.4):
            for cy in (-2.0, 0.0, 2.0):
                place_ty("ty_sys_cargo_mag_grid_2m", (cx, cy, 0.0))
        for wx in (-14.6, -12.6):
            place_ty("ty_int_wall_ribbed_2m", (wx, +3.95, 0.0))
            place_ty("ty_int_wall_ribbed_2m", (wx, -3.95, 0.0), (0, 0, 180))
            place_ty("ty_sys_conduit_power_run_2m",   (wx, +3.85, 2.32))
            place_ty("ty_sys_conduit_coolant_run_2m", (wx, -3.85, 2.32), (0, 0, 180))
        place_ty("ty_sys_conduit_junction_box", (-13.5, +3.82, 1.15))
        place_ty("ty_sys_conduit_junction_box", (-13.5, -3.82, 1.15), (0, 0, 180))
        place_ty("ty_int_bulkhead_door_frame_2m", (-10.55, 0.0, 0.0), name="hal7_door_cargo_eng")

        for ex in (-9.5, -7.5, -5.5, -3.5, -1.5):
            place_ty("ty_int_floor_grate_conduit_2m",  (ex,  0.0,  0.0))
            place_ty("ty_int_floor_corridor_solid_2m", (ex, +2.40, 0.0))
            place_ty("ty_int_floor_corridor_solid_2m", (ex, -2.40, 0.0))
            place_ty("ty_int_floor_corridor_solid_2m", (ex, +4.30, 0.0))
            place_ty("ty_int_floor_corridor_solid_2m", (ex, -4.30, 0.0))

        place_ty("ty_sys_engine_room_manifold", (-7.3, +3.70, 0.0), (0, 0, 0),   scale=1.12, name="hal7_eng_port")
        place_ty("ty_sys_engine_room_manifold", (-7.3, -3.70, 0.0), (0, 0, 180), scale=1.12, name="hal7_eng_stbd")
        place_ty("ty_sys_jump_drive_core",      (-9.1,  0.0,  0.0), (0, 0, 90),  scale=1.35, name="hal7_jump_core")

        for ay in (-3.2, +3.2):
            place_ty("ty_int_wall_ribbed_2m", (-10.32, ay, 0.0),  (0, 0, 90), scale=(1.15, 1.0, 1.15))
            place_ty("ty_int_wall_ribbed_2m", (-10.32, ay, 3.20), (0, 0, 90), scale=(1.15, 1.0, 1.05))
        place_ty("ty_sys_conduit_power_run_2m",   (-10.35, -1.6, 3.85), (0, 0, 90), scale=(1.6, 1.1, 1.1))
        place_ty("ty_sys_conduit_coolant_run_2m", (-10.35, +1.6, 3.85), (0, 0, 90), scale=(1.6, 1.1, 1.1))
        place_ty("ty_sys_conduit_power_run_2m",   (-10.35,  0.0, 4.75), (0, 0, 90), scale=(2.8, 1.1, 1.1))
        place_ty("ty_sys_conduit_junction_box",   (-10.32, -2.0, 1.15), (0, 0, 90))

        place_ty("ty_sys_power_plant_bay",      (-4.65, +4.55, 0.0), (0, 0, 0),   scale=1.08, name="hal7_bay_power_1")
        place_ty("ty_sys_power_plant_bay",      (-3.20, +4.55, 0.0), (0, 0, 0),   scale=1.08, name="hal7_bay_power_2")
        place_ty("ty_sys_cooler_unit_bay",      (-1.75, +4.55, 0.0), (0, 0, 0),   scale=1.08, name="hal7_bay_cooler")
        place_ty("ty_sys_shield_generator_bay", (-4.65, -4.55, 0.0), (0, 0, 180), scale=1.08, name="hal7_bay_shield")
        place_ty("ty_sys_capacitor_bank_bay",   (-3.20, -4.55, 0.0), (0, 0, 180), scale=1.08, name="hal7_bay_capacitor")
        place_ty("ty_sys_life_support_unit",    (-1.75, -4.55, 0.0), (0, 0, 180), scale=1.08, name="hal7_bay_lifesup")

        for cx in (-8.6, -6.6, -4.6, -2.6):
            place_ty("ty_sys_conduit_power_run_2m",   (cx, +5.05, 2.38))
            place_ty("ty_sys_conduit_coolant_run_2m", (cx, +5.05, 2.74))
            place_ty("ty_sys_conduit_power_run_2m",   (cx, -5.05, 2.38), (0, 0, 180))
            place_ty("ty_sys_conduit_coolant_run_2m", (cx, -5.05, 2.74), (0, 0, 180))
        place_ty("ty_sys_conduit_junction_box", (-5.65, +5.00, 1.08))
        place_ty("ty_sys_conduit_junction_box", (-5.65, -5.00, 1.08), (0, 0, 180))

        place_ty("ty_int_stairs_deck_flight_3m", (-3.85, +2.05, 0.0), (0, 0, 0), scale=(1.0, 1.0, 3.20 / 2.60))
        place_ty("ty_int_bulkhead_door_frame_2m", (-0.45, 0.0, 0.0))

        for qx in (0.8, 2.8, 4.8, 6.8):
            place_ty("ty_int_floor_grate_conduit_2m", (qx, 0.0, 0.0))
            place_ty("ty_int_ceiling_rib_duct_2m",    (qx, 0.0, 0.0))
        for bx in (1.2, 3.8, 6.4):
            place_ty("ty_int_bunk_module_2m", (bx, +1.85, 0.0))
            place_ty("ty_int_bunk_module_2m", (bx, -1.85, 0.0), (0, 0, 180))
        place_ty("ty_sys_conduit_junction_box", (7.4, +1.25, 1.05))

        # 5. Preserved Upper Deck Walkable Interior (Z = +3.20 m) + Sleek 5-Seater Corvette Cockpit!
        for mx in (-9.2, -7.2, -5.2, -3.2):
            place_ty("ty_int_railing_safety_2m",      (mx, +3.12, 3.20))
            place_ty("ty_int_railing_safety_2m",      (mx, -3.12, 3.20), (0, 0, 180))
            place_ty("ty_int_wall_ribbed_2m",         (mx, +4.95, 3.20))
            place_ty("ty_int_wall_ribbed_2m",         (mx, -4.95, 3.20), (0, 0, 180))
            place_ty("ty_sys_conduit_power_run_2m",   (mx, +4.85, 5.22))
            place_ty("ty_sys_conduit_coolant_run_2m", (mx, -4.85, 5.22), (0, 0, 180))
        place_ty("ty_int_railing_safety_2m", (-2.30, -2.05, 3.20), (0, 0, -90))
        place_ty("ty_int_railing_safety_2m", (-2.30,  0.00, 3.20), (0, 0, -90))
        place_ty("ty_sys_conduit_junction_box", (-6.2, +4.85, 4.35))
        place_ty("ty_sys_conduit_junction_box", (-6.2, -4.85, 4.35), (0, 0, 180))

        place_ty("ty_int_bulkhead_door_frame_2m", (-0.45, 0.0, 3.20))
        for sx in (0.8, 2.8, 4.8, 6.8, 8.8, 10.8, 12.8, 13.8):
            place_ty("ty_int_floor_grate_conduit_2m", (sx, 0.0, 3.20))
            place_ty("ty_int_ceiling_rib_duct_2m",    (sx, 0.0, 3.20))
            use_win = sx in (2.8, 6.8, 10.8)
            place_ty("ty_int_wall_window_2m" if use_win else "ty_int_wall_ribbed_2m", (sx, +1.35, 3.20))
            place_ty("ty_int_wall_window_2m" if use_win else "ty_int_wall_ribbed_2m", (sx, -1.35, 3.20), (0, 0, 180))
        place_ty("ty_sys_avionics_blade_rack",  (8.4,  +1.55, 3.20))
        place_ty("ty_sys_avionics_blade_rack",  (1.8,  -1.55, 3.20), (0, 0, 180))
        place_ty("ty_sys_conduit_junction_box", (4.2,  -1.32, 4.25), (0, 0, 180))
        place_ty("ty_sys_conduit_junction_box", (12.2, +1.32, 4.25))

        # Tight 5-Seater Armored Wedge Corvette Cockpit (100% unobstructed forward sightline!)
        place_ty("ty_int_bulkhead_door_frame_2m", (14.85, 0.0, 3.18), (0, 0, 0), scale=(1.0, 1.0, 0.94))
        place_ty("ty_cockpit_pilot_seat",         PILOT_SEAT_POS,       (0, 0, -90), scale=1.00, name="pilot_seat")
        place_ty("ty_cockpit_hotas_and_throttle", (20.45, 0.0, 3.18),   (0, 0, -90), scale=1.00, name="pilot_hotas")
        place_ty("ty_cockpit_mfd_console_wrap",   (20.96, 0.0, 3.06),   (0, 0, -90), scale=(1.00, 1.00, 0.92))
        place_ty("ty_cockpit_overhead_breakers",  (19.35, 0.0, 5.14),   (0, 0, -90), scale=0.86)

        place_ty("ty_cockpit_pilot_seat",         (18.30, +1.52, 3.18), (0, 0, -98), scale=1.00)
        place_ty("ty_cockpit_hotas_and_throttle", (18.60, +1.48, 3.18), (0, 0, -98), scale=1.00)
        place_ty("ty_cockpit_mfd_console_wrap",   (19.04, +1.40, 3.18), (0, 0, -98), scale=0.94)
        place_ty("ty_cockpit_pilot_seat",         (18.30, -1.52, 3.18), (0, 0, -82), scale=1.00)
        place_ty("ty_cockpit_hotas_and_throttle", (18.60, -1.48, 3.18), (0, 0, -82), scale=1.00)
        place_ty("ty_cockpit_mfd_console_wrap",   (19.04, -1.40, 3.18), (0, 0, -82), scale=0.94)

        place_ty("ty_cockpit_pilot_seat",         (16.45, +1.92, 3.18), (0, 0, -104), scale=1.00)
        place_ty("ty_cockpit_mfd_console_wrap",   (17.12, +1.76, 3.18), (0, 0, -104), scale=0.92)
        place_ty("ty_cockpit_pilot_seat",         (16.45, -1.92, 3.18), (0, 0, -76),  scale=1.00)
        place_ty("ty_cockpit_mfd_console_wrap",   (17.12, -1.76, 3.18), (0, 0, -76),  scale=0.92)
        place_ty("ty_sys_avionics_blade_rack",    (15.32, +2.35, 3.18), (0, 0, 90),   scale=0.94)
        place_ty("ty_sys_avionics_blade_rack",    (15.32, -2.35, 3.18), (0, 0, 90),   scale=0.94)
        place_ty("ty_sys_conduit_junction_box",   (15.25, +3.10, 4.18), (0, 0, 90),   scale=0.92)

        # 6. Hard Audits (Zero-Clearcoat + 100% BVH Pilot Sightline) & GLB Export
        audit_objs = objs + (partitioner.all_part_objects() if partitioner is not None else [])
        bpy.context.view_layer.update()
        cc_audit = enforce_and_audit_zero_clearcoat_objs(audit_objs)
        if not cc_audit["zero_clearcoat_pass"]:
            raise RuntimeError(f"Halcyon V7 clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")

        sightline_audit = audit_pilot_sightline(
            audit_objs, eye_pos=PILOT_EYE_POS, az_range_deg=(-20.0, 20.0), el_range_deg=(-6.0, 14.0), min_clear_dist=14.0
        )
        if not sightline_audit["pass_100pct_clear"]:
            raise RuntimeError(f"Halcyon V7 pilot BVH sightline BLOCKED: {sightline_audit['blockers']}")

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

        glb_path = os.path.join(out_dir, "halcyon_v7_hull_static.glb" if split_parts else "halcyon_v7.glb")
        col_glb_path = os.path.join(out_dir, "halcyon_v7_c.glb")
        glb_info: dict[str, Any] = {}
        col_glb_info: dict[str, Any] = {}
        articulation_export: dict[str, Any] | None = None

        if export_glb:
            if partitioner is None:
                export_objs_glb(objs, glb_path)
                glb_info = inspect_glb_materials(glb_path)

            col_obj = _build_halcyon_v7_collision_mesh(ty_mats, include_moving_parts=not split_parts)
            ramp_col_obj = _build_halcyon_v7_ramp_collision_mesh(ty_mats) if partitioner is not None else None
            try:
                export_objs_glb([col_obj], col_glb_path)
                col_glb_info = inspect_glb_materials(col_glb_path)
                col_glb_info["valid_collision_mesh"] = True
                if partitioner is not None:
                    if ramp_col_obj is not None:
                        partitioner.add_collider_object("stern_ramp", ramp_col_obj)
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

        report = build_halcyon_v7_report_dict(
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
            rep_path = os.path.join(out_dir, "halcyon_v7_report.json")
            with open(rep_path, "w", encoding="utf-8") as fh:
                json.dump(report, fh, indent=2)
            print(
                f"[build_halcyon_v7] EXPORTED {glb_path} + halcyon_v7_c.glb | {total_tris:,d} tris | "
                f"split_parts={split_parts} | {len(HALCYON_V7_BESPOKE_PLACEMENTS)} bespoke tyv7_hal_* parts | "
                f"L={report['length']}m W={report['width']}m H={report['height']}m | "
                f"clearcoat_pass={cc_audit['zero_clearcoat_pass']} | "
                f"sightline_clear={sightline_audit['unobstructed_pct']}% (pass={sightline_audit['pass_100pct_clear']})",
                flush=True,
            )

        return audit_objs, report

    # -----------------------------------------------------------------------
    # 4. 6-ANGLE BRUTAL VISUAL INSPECTION STUDIO (< 240 KB EACH + 6-UP SHEET!)
    # -----------------------------------------------------------------------
    def _add_halcyon_v7_interior_lights(scene: bpy.types.Scene) -> None:
        add_v7_area(scene, "H7_CkTop1", (17.2, 0.0, 5.28), (18.2, 0.0, 3.2), 190.0, (0.94, 0.96, 1.0), 2.0, 1.6, hide_glossy=True)
        add_v7_area(scene, "H7_CkTop2", (19.6, 0.0, 5.10), (20.4, 0.0, 3.2), 160.0, (0.90, 0.95, 1.0), 1.6, 1.2, hide_glossy=True)
        add_v7_point(scene, "H7_PilotMfd", (20.6, 0.0, 4.05), 75.0, (0.24, 0.80, 0.96), 0.30, hide_glossy=True)
        add_v7_point(scene, "H7_PortMfd",  (18.7, +1.4, 4.00), 60.0, (0.24, 0.80, 0.96), 0.25, hide_glossy=True)
        add_v7_point(scene, "H7_StbdMfd",  (18.7, -1.4, 4.00), 60.0, (0.94, 0.72, 0.36), 0.25, hide_glossy=True)
        add_v7_area(scene, "H7_EngTop1", (-3.8, 0.0, 5.64), (-4.8, 0.0, 0.2), 860.0, (0.95, 0.96, 0.98), 4.6, 3.2, hide_glossy=True)
        add_v7_area(scene, "H7_EngTop2", (-8.0, 0.0, 5.64), (-7.5, 0.0, 0.5), 760.0, (0.98, 0.94, 0.86), 4.0, 3.0, hide_glossy=True)
        add_v7_point(scene, "H7_EngPort", (-7.3, +2.45, 1.55), 290.0, (0.24, 0.76, 0.94), 0.55, hide_glossy=True)
        add_v7_point(scene, "H7_EngStbd", (-7.3, -2.45, 1.55), 290.0, (0.24, 0.76, 0.94), 0.55, hide_glossy=True)
        add_v7_point(scene, "H7_Jump",    (-8.3,  0.0,  1.50), 360.0, (0.28, 0.84, 0.98), 0.55, hide_glossy=True)
        add_v7_point(scene, "H7_React",   (-3.9, +3.45, 1.15), 190.0, (0.94, 0.70, 0.34), 0.45, hide_glossy=True)
        add_v7_point(scene, "H7_Shield",  (-3.9, -3.45, 1.15), 190.0, (0.26, 0.80, 0.96), 0.45, hide_glossy=True)

    def render_halcyon_v7_inspection_studio(
        scene: bpy.types.Scene,
        report: dict[str, Any],
        out_dir: str = HALCYON_V7_OUT_DIR,
        samples: int = 96,
    ) -> dict[str, int]:
        """Renders all 6 brutal inspection JPEGs (< 240 KB) + 1 labeled 6-up contact sheet."""
        os.makedirs(out_dir, exist_ok=True)
        saved: dict[str, int] = {}
        tarmac = add_v7_daylight_tarmac(scene, z_floor=-GEAR_M, pad_rx=33.0, pad_ry=18.0, slab_scale=0.06)

        with tempfile.TemporaryDirectory(prefix="hal7_studio_") as td:
            tmp_png = os.path.join(td, "frame.png")
            try:
                # 1. Hero Front-3/4 Daylight Tarmac
                print("[build_halcyon_v7] Render [1/7]: 1_hero_3q_bow...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 760, samples=samples, exposure=0.14)
                set_v7_daylight_sky(scene, strength=1.80)
                add_v7_sun(scene, "H7_HeroSun", azimuth_deg=+68.0, elevation_deg=24.0, energy=5.8)
                _add_halcyon_v7_interior_lights(scene)
                add_v7_camera(scene, (+46.0, +27.5, +11.8), (+1.5, 0.0, +2.6), lens=35.0)
                im_1 = render_to_rgb_u8(scene, tmp_png)

                # 2. Dorsal Engineering Macro (Curved Ribs + Twin Spine Canyons + Sunken S3 Railgun Barbette!)
                print("[build_halcyon_v7] Render [2/7]: 2_dorsal_engineering_macro...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1280, 760, samples=max(104, samples), exposure=0.14)
                set_v7_daylight_sky(scene, strength=1.75)
                add_v7_sun(scene, "H7_DorsalSun", azimuth_deg=+118.0, elevation_deg=22.0, energy=5.8)
                add_v7_camera(scene, (+9.5, +15.2, +16.4), (-3.8, +1.5, +7.2), lens=38.0)
                im_2 = render_to_rgb_u8(scene, tmp_png)

                # 3. Profile & Undercut Silhouette (Broad Curved Carapace + 2:1 Keel Buttresses + Gear Contact!)
                print("[build_halcyon_v7] Render [3/7]: 3_profile_and_undercut...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 720, samples=samples, exposure=0.14)
                set_v7_daylight_sky(scene, strength=1.80)
                add_v7_sun(scene, "H7_ProfSun", azimuth_deg=+52.0, elevation_deg=20.0, energy=5.8)
                add_v7_camera(scene, (+2.5, +64.5, +4.2), (+1.2, 0.0, +2.6), lens=40.0)
                im_3 = render_to_rgb_u8(scene, tmp_png)

                # 4. Bow, Sleek 5-Seat Wedge Cockpit, Sensor Mast & Flank Casemate Bay Macro!
                print("[build_halcyon_v7] Render [4/7]: 4_bow_cockpit_and_intakes_macro...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1280, 760, samples=max(104, samples), exposure=0.15)
                set_v7_daylight_sky(scene, strength=1.78)
                add_v7_sun(scene, "H7_BowSun", azimuth_deg=+64.0, elevation_deg=22.0, energy=5.8)
                _add_halcyon_v7_interior_lights(scene)
                add_v7_camera(scene, (+33.5, +14.8, +7.2), (+16.8, +1.6, +3.4), lens=40.0)
                im_4 = render_to_rgb_u8(scene, tmp_png)

                # 5. Aft Quad Stern Drive Cowlings, Segmented Heat-Blued Petals & Open Rover Ramp!
                print("[build_halcyon_v7] Render [5/7]: 5_aft_drives_and_ramp...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 760, samples=samples, exposure=0.14)
                set_v7_daylight_sky(scene, strength=1.80)
                add_v7_sun(scene, "H7_AftSun", azimuth_deg=-112.0, elevation_deg=22.0, energy=5.8)
                for sy in (-3.85, +3.85):
                    add_v7_point(scene, f"H7_IonIn_{sy:+.1f}", (-26.5, sy, +4.55), 1400.0, (0.18, 0.66, 1.0), 0.65)
                for sy in (-8.35, +8.35):
                    add_v7_point(scene, f"H7_IonOut_{sy:+.1f}", (-25.2, sy, +4.12), 1400.0, (0.18, 0.66, 1.0), 0.65)
                _add_halcyon_v7_interior_lights(scene)
                add_v7_camera(scene, (-46.5, -24.5, +9.8), (-14.5, 0.0, +3.1), lens=34.0)
                im_5 = render_to_rgb_u8(scene, tmp_png)

                # 6A. Walkable 2-Story Engine Room Interior
                print("[build_halcyon_v7] Render [6/7]: 6A_engine_room...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 740, 560, samples=max(104, samples), exposure=0.38)
                set_v7_interior_world(scene, strength=0.22)
                _add_halcyon_v7_interior_lights(scene)
                add_v7_camera(scene, (-1.15, +0.40, +2.10), (-8.50, -0.35, +1.55), lens=18.5)
                im_6_int = render_to_rgb_u8(scene, tmp_png)
            finally:
                cleanup_props(tarmac)

            # 6B. Unobstructed 5-Seat Corvette Cockpit Pilot POV (Orbital Ringed Planet Horizon!)
            print("[build_halcyon_v7] Render [7/7]: 6B_corvette_cockpit_pov...", flush=True)
            cleanup_lights_and_cams(scene)
            orb = add_v7_orbital_horizon(scene, planet_x=235.0)
            try:
                configure_v7_cycles_agx(scene, 740, 560, samples=max(104, samples), exposure=0.40)
                add_v7_area(scene, "H7_PovTop", (18.8, 0.0, 5.10), (20.4, 0.0, 3.3), 120.0, (0.94, 0.96, 1.0), 1.8, 1.4, hide_glossy=True)
                add_v7_point(scene, "H7_PovMfd", (20.6, 0.0, 4.02), 60.0, (0.22, 0.82, 0.96), 0.25, hide_glossy=True)
                add_v7_camera(scene, PILOT_EYE_POS, (+29.50, 0.0, +4.12), lens=17.5, clip_start=0.04, clip_end=1200.0)
                im_6_pov = render_to_rgb_u8(scene, tmp_png)
            finally:
                cleanup_props(orb)

        sa = report["sightline_audit"]
        im_6 = compose_2up_clean_split(
            "HALCYON V7 // 2-STORY ENGINE ROOM + 5-SEAT CORVETTE COCKPIT POV",
            f"BVH {sa['unobstructed_pct']} PCT CLEAR",
            im_6_int, "INTERIOR // 2-STORY ENGINE ROOM, MANIFOLDS, JUMP CORE & MEZZANINE",
            im_6_pov, f"5-SEAT WEDGE COCKPIT POV // 100 PCT CLEAR ({sa['total_rays'] - sa['blocked_rays']}/{sa['total_rays']} RAYS)",
        )

        sheet_6up = compose_6up_inspection_sheet(
            "HALCYON V7 // BESPOKE CURVED-CARAPACE CORVETTE 6-ANGLE INSPECTION",
            (
                f"HALCYON // KF-701 | {report['length']}M L x {report['width']}M W | "
                f"{report['bespoke_ext_instances']} BESPOKE TYV7_HAL PARTS | "
                f"COAT=0.0 | SIGHTLINE {sa['unobstructed_pct']} PCT"
            ),
            [
                ("1. HERO FRONT-3/4 // CURVED CARAPACE & PROW", im_1),
                ("2. DORSAL MACRO // RIBS, CANYONS & BARBETTE", im_2),
                ("3. PROFILE // 2:1 UNDERCUT KEEL & BUTTRESSES", im_3),
                ("4. BOW MACRO // 5-SEAT WEDGE & CASEMATES", im_4),
                ("5. AFT 3/4 // QUAD VECTOR DRIVES & RAMP", im_5),
                ("6. 2-STORY ENGINE ROOM + COCKPIT POV", im_6),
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
            fpath = os.path.join(out_dir, HALCYON_V7_INSPECTION_RENDERS[key])
            saved[key] = save_jpeg_under_limit(fpath, arr, max_bytes=lim, max_w=1396, max_h=920)

        print(
            "[build_halcyon_v7] 6-Angle Inspection JPEGs (< 240 KB): "
            + " ".join(f"{k}={v // 1024}KB" for k, v in saved.items()),
            flush=True,
        )
        return saved

    def _parse_args() -> argparse.Namespace:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        ap = argparse.ArgumentParser(description="Build & Render Halcyon V7 (Bespoke Curved-Carapace Corvette)")
        ap.add_argument("--out-dir", default=HALCYON_V7_OUT_DIR)
        ap.add_argument("--samples", type=int, default=96)
        ap.add_argument("--no-render", action="store_true")
        ap.add_argument("--export-kit", action="store_true")
        ap.add_argument("--split-parts", action="store_true")
        return ap.parse_args(argv)

    def main() -> int:
        t0 = time.time()
        args = _parse_args()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        _objs, report = build_halcyon_v7_scene(
            scene, export_glb=True, export_kit=args.export_kit, out_dir=args.out_dir, split_parts=args.split_parts
        )
        if not args.no_render:
            render_halcyon_v7_inspection_studio(scene, report, out_dir=args.out_dir, samples=args.samples)
        print(f"[build_halcyon_v7] COMPLETE in {time.time() - t0:.1f}s!", flush=True)
        return 0


if __name__ == "__main__":
    if not _HAS_BLENDER:
        print("Run build_halcyon_v7.py inside AWS Blender 5.2 via Tools/cloud_gpu.py!", file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main())
