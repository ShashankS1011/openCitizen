#!/usr/bin/env python3
"""Wyvern V7 — Hand-Sculpted Bespoke Exterior Arrow Courier & Gunship Builder (`WYVERN // V7-01`).

Complete V7 Exterior Architecture Overhaul solving the V6 procedural-stamping critique:
  - ZERO randomly stamped generic `sc_ext_*` boxes! Every exterior sub-assembly comes from
    Wyvern's 8 ship-tailored bespoke assemblies in `tessel_yards_v7_ext` (`tyv7_wyv_*`), sculpted
    specifically to match Wyvern's multi-chine arrow loft curvature, wing sweep & nacelle chord!
  - Clean Readable Military Armor Rest Areas: Calibrated 4K Star-Citizen Herringbone-Torus PBR
    (`sc_hull_panel_{dark,light}_4k`, Coat Weight = 0.0, Roughness 0.55-0.78, ZERO olive camo,
    ZERO toy orange!) breathes cleanly across the swept arrow wings, prow glacis & shoulder plates,
    with dense mechanical craftsmanship concentrated purposefully in 4 engineered zones:
      1. Bow Glacis Sensor Hood & Recessed Chin/Cheek Gun Troughs (`tyv7_wyv_glacis_sensor_prow_hood`,
         `tyv7_wyv_cheek_gun_trough`)
      2. Swept Wing-Root Cheek Air Intakes & Aerodynamic Flap Actuator Canoes
         (`tyv7_wyv_wingroot_cheek_intake`, `tyv7_wyv_wingroot_actuator_fairing`)
      3. Recessed Mid-Hull Dorsal Service Pocket & Sunken Octagonal Turret Barbette
         (`tyv7_wyv_dorsal_service_pocket`, `tyv7_wyv_flush_turret_barbette`)
      4. Aft Nacelle Gill Decks, Articulated Clamshell Thrust-Reverser 2D Vector Shrouds & Open Ramp
         (`tyv7_wyv_nacelle_gill_deck`, `tyv7_wyv_clamshell_drive_shroud`)
  - Preserves 100% of Wyvern's praised compact walkable courier interior (Deck Z=0.00 m,
    Ground Z=-1.45 m, Port Cargo Viewport, flush S1 component bays, Engine-Drive Access Panel,
    charcoal-slate crew bunk, 2-seat panoramic cockpit w/ 100% unobstructed BVH pilot sightline!)
  - Built-in 6-Angle Brutal Visual Inspection Studio (6 dedicated JPEGs < 240 KB + labeled 6-up sheet!)

Exports exclusively inside `SourceAssets/generated/ships_v7/wyvern_v7/`:
  - `wyvern_v7.glb`, `wyvern_v7_c.glb`, `wyvern_v7_report.json`
  - `wyvern_v7_1_hero_3q_bow.jpg` .. `wyvern_v7_6_interior_and_cockpit_pov.jpg` + `wyvern_v7_sheet_6up.jpg`

Usage (AWS NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/build_wyvern_v7.py \
      --sync-in SourceAssets/generated/ship_textures \
      --sync-out SourceAssets/generated/ships_v7/wyvern_v7 \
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
    TESSEL_V7_EXT_OUT_DIR,
    TYV7_SLOTS,
    WYVERN_BESPOKE_PARTS,
)
from ships_v7.v7_articulation import (  # noqa: E402
    ARTICULATION_SCHEMA_VERSION,
    V7PartPartitioner,
    build_wyvern_v7_articulation_plan,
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
        build_tessel_yards_materials,
    )
    from ship_kits.tessel_yards_kit import (  # noqa: E402
        build_part as build_ty_part,
        inspect_glb_materials,
    )
    from ships.build_wyvern_v6 import (  # noqa: E402
        _build_crystal_canopy_shader,
        _build_heatblued_exhaust_shader,
        _build_matte_stencil_shader,
        _hex_to_linear,
        _make_matte_solid_shader,
        audit_cockpit_sightline,
        generate_aerospace_stencil_atlas,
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
# Canonical Wyvern V7 Specification & Offline-Auditable Contracts
# ---------------------------------------------------------------------------

SHIP_ID = "wyvern_v7"
SHIP_DISPLAY_NAME = "Wyvern V7"
SHIP_MANUFACTURER = "Tessel Yards"
SHIP_REGISTRY = "WYVERN // V7-01"
SHIP_CLASS = "courier"

WYVERN_V7_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v7", "wyvern_v7")
WYVERN_V7_GLB_PATH = os.path.join(WYVERN_V7_OUT_DIR, "wyvern_v7.glb")
WYVERN_V7_COL_GLB_PATH = os.path.join(WYVERN_V7_OUT_DIR, "wyvern_v7_c.glb")
WYVERN_V7_REPORT_PATH = os.path.join(WYVERN_V7_OUT_DIR, "wyvern_v7_report.json")

# Canonical ship-space constants (Blender: +X forward, +Y port/left, -Y starboard/right, +Z up)
GEAR_M = 1.45
BELLY_M = 0.54
DECK_Z = 0.00
PILOT_SEAT_POS = (+6.72, 0.00, 0.00)
PILOT_EYE_POS = (+6.66, 0.00, +1.32)

WYVERN_V7_INSPECTION_RENDERS: dict[str, str] = {
    "1_hero_3q_bow": "wyvern_v7_1_hero_3q_bow.jpg",
    "2_dorsal_engineering_macro": "wyvern_v7_2_dorsal_engineering_macro.jpg",
    "3_profile_and_undercut": "wyvern_v7_3_profile_and_undercut.jpg",
    "4_bow_cockpit_and_intakes_macro": "wyvern_v7_4_bow_cockpit_and_intakes_macro.jpg",
    "5_aft_drives_and_ramp": "wyvern_v7_5_aft_drives_and_ramp.jpg",
    "6_interior_and_cockpit_pov": "wyvern_v7_6_interior_and_cockpit_pov.jpg",
    "sheet_6up": "wyvern_v7_sheet_6up.jpg",
}

# Material naming map ensuring 100% 4K Herringbone-Torus MI mapping in import_modular_kits.py
# (ZERO unmapped, ZERO toy orange, ZERO olive camo!)
_WYV7_SC_EXT_OVERRIDES: dict[str, str] = {
    "ty_hull_gunmetal": "WYV7_sc_ext_ty_hull_gunmetal",
    "ty_hull_slate": "WYV7_sc_ext_ty_hull_slate",
    "ty_hull_ceramic_white": "WYV7_sc_ext_ty_hull_ceramic_white",
    "ty_hull_accent_amber": "WYV7_sc_ext_ty_hull_accent_amber",
    "ty_armor_carbon": "WYV7_sc_ext_greeble_trim_carbon",
    "ty_int_wall_light": "WYV7_sc_ext_ty_int_wall_light",
}

# 4 Engineered Exterior Detail Zones (NO scattered random greeble noise!)
WYVERN_V7_ENGINEERED_ZONES: list[dict[str, Any]] = [
    {
        "zone": "1_bow_sensor_glacis_and_gun_troughs",
        "x_range_m": [+9.25, +13.85],
        "recess_depth_m": 0.16,
        "bespoke_parts": [
            "tyv7_wyv_glacis_sensor_prow_hood",
            "tyv7_wyv_cheek_gun_trough",
        ],
    },
    {
        "zone": "2_wingroot_cheek_intakes_and_flap_canoes",
        "x_range_m": [-6.95, +4.05],
        "recess_depth_m": 0.22,
        "bespoke_parts": [
            "tyv7_wyv_wingroot_cheek_intake",
            "tyv7_wyv_wingroot_actuator_fairing",
            "tyv7_wyv_cheek_gun_trough",
        ],
    },
    {
        "zone": "3_dorsal_service_pocket_and_turret_barbette",
        "x_range_m": [-4.20, +4.40],
        "recess_depth_m": 0.20,
        "bespoke_parts": [
            "tyv7_wyv_dorsal_service_pocket",
            "tyv7_wyv_flush_turret_barbette",
        ],
    },
    {
        "zone": "4_aft_nacelle_gills_clamshell_drives_and_ramp",
        "x_range_m": [-11.35, -1.60],
        "recess_depth_m": 0.18,
        "bespoke_parts": [
            "tyv7_wyv_nacelle_gill_deck",
            "tyv7_wyv_clamshell_drive_shroud",
        ],
    },
]

# Hull-conformed bespoke placement table (read by both Blender assembler & offline unit tests!)
WYVERN_V7_BESPOKE_PLACEMENTS: list[dict[str, Any]] = [
    # Zone 1: Nose Sensor Glacis Hood & Twin Chin/Cheek Gun Troughs
    {
        "part_id": "tyv7_wyv_glacis_sensor_prow_hood",
        "name": "bow_glacis_sensor_hood",
        "zone": "1_bow_sensor_glacis_and_gun_troughs",
        "pos": (+11.45, 0.00, +0.58),
        "rot_deg": (0.0, +6.4, 0.0),
        "scale": (1.12, 1.04, 0.92),
    },
    {
        "part_id": "tyv7_wyv_cheek_gun_trough",
        "name": "chin_gun_trough_port",
        "zone": "1_bow_sensor_glacis_and_gun_troughs",
        "pos": (+10.55, +0.92, -0.24),
        "rot_deg": (0.0, 0.0, -3.5),
        "scale": (0.94, 0.94, 0.94),
    },
    {
        "part_id": "tyv7_wyv_cheek_gun_trough",
        "name": "chin_gun_trough_stbd",
        "zone": "1_bow_sensor_glacis_and_gun_troughs",
        "pos": (+10.55, -0.92, -0.24),
        "rot_deg": (0.0, 0.0, +3.5),
        "scale": (0.94, -0.94, 0.94),
    },
    # Zone 2: Wing-Root Cheek Air Intakes, Wing-Root Gun Troughs & Aerodynamic Flap Actuator Canoes
    {
        "part_id": "tyv7_wyv_wingroot_cheek_intake",
        "name": "wingroot_intake_port",
        "zone": "2_wingroot_cheek_intakes_and_flap_canoes",
        "pos": (+2.62, +3.44, +1.04),
        "rot_deg": (0.0, 0.0, -7.0),
        "scale": (1.06, 1.00, 1.02),
    },
    {
        "part_id": "tyv7_wyv_wingroot_cheek_intake",
        "name": "wingroot_intake_stbd",
        "zone": "2_wingroot_cheek_intakes_and_flap_canoes",
        "pos": (+2.62, -3.44, +1.04),
        "rot_deg": (0.0, 0.0, +7.0),
        "scale": (1.06, -1.00, 1.02),
    },
    {
        "part_id": "tyv7_wyv_cheek_gun_trough",
        "name": "wingroot_gun_trough_port",
        "zone": "2_wingroot_cheek_intakes_and_flap_canoes",
        "pos": (+1.85, +4.86, +1.04),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (0.96, 0.92, 0.92),
    },
    {
        "part_id": "tyv7_wyv_cheek_gun_trough",
        "name": "wingroot_gun_trough_stbd",
        "zone": "2_wingroot_cheek_intakes_and_flap_canoes",
        "pos": (+1.85, -4.86, +1.04),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (0.96, -0.92, 0.92),
    },
    {
        "part_id": "tyv7_wyv_wingroot_actuator_fairing",
        "name": "flap_canoe_in_port",
        "zone": "2_wingroot_cheek_intakes_and_flap_canoes",
        "pos": (-5.35, +6.10, +1.56),
        "rot_deg": (-7.8, 0.0, 0.0),
        "scale": (0.96, 0.96, 0.90),
    },
    {
        "part_id": "tyv7_wyv_wingroot_actuator_fairing",
        "name": "flap_canoe_in_stbd",
        "zone": "2_wingroot_cheek_intakes_and_flap_canoes",
        "pos": (-5.35, -6.10, +1.56),
        "rot_deg": (+7.8, 0.0, 0.0),
        "scale": (0.96, 0.96, 0.90),
    },
    {
        "part_id": "tyv7_wyv_wingroot_actuator_fairing",
        "name": "flap_canoe_out_port",
        "zone": "2_wingroot_cheek_intakes_and_flap_canoes",
        "pos": (-6.05, +8.35, +1.20),
        "rot_deg": (-7.8, 0.0, 0.0),
        "scale": (0.82, 0.84, 0.80),
    },
    {
        "part_id": "tyv7_wyv_wingroot_actuator_fairing",
        "name": "flap_canoe_out_stbd",
        "zone": "2_wingroot_cheek_intakes_and_flap_canoes",
        "pos": (-6.05, -8.35, +1.20),
        "rot_deg": (+7.8, 0.0, 0.0),
        "scale": (0.82, 0.84, 0.80),
    },
    # Zone 3: Sunken Dorsal Turret Barbette & Recessed Mid-Hull Dorsal Service Pocket
    {
        "part_id": "tyv7_wyv_flush_turret_barbette",
        "name": "dorsal_turret_barbette",
        "zone": "3_dorsal_service_pocket_and_turret_barbette",
        "pos": (+3.15, 0.00, +2.78),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.04, 1.04, 1.00),
    },
    {
        "part_id": "tyv7_wyv_dorsal_service_pocket",
        "name": "mid_dorsal_service_pocket",
        "zone": "3_dorsal_service_pocket_and_turret_barbette",
        "pos": (-1.45, 0.00, +2.77),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.32, 0.98, 1.00),
    },
    # Zone 4: Twin Nacelle Gill Decks & Articulated Clamshell 2D Vector Drive Shrouds
    {
        "part_id": "tyv7_wyv_nacelle_gill_deck",
        "name": "nacelle_gill_deck_port",
        "zone": "4_aft_nacelle_gills_clamshell_drives_and_ramp",
        "pos": (-3.55, +4.05, +2.33),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.14, 0.94, 0.96),
    },
    {
        "part_id": "tyv7_wyv_nacelle_gill_deck",
        "name": "nacelle_gill_deck_stbd",
        "zone": "4_aft_nacelle_gills_clamshell_drives_and_ramp",
        "pos": (-3.55, -4.05, +2.33),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.14, 0.94, 0.96),
    },
    {
        "part_id": "tyv7_wyv_clamshell_drive_shroud",
        "name": "clamshell_drive_port",
        "zone": "4_aft_nacelle_gills_clamshell_drives_and_ramp",
        "pos": (-8.52, +4.05, +0.84),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.06, 1.04, 1.02),
    },
    {
        "part_id": "tyv7_wyv_clamshell_drive_shroud",
        "name": "clamshell_drive_stbd",
        "zone": "4_aft_nacelle_gills_clamshell_drives_and_ramp",
        "pos": (-8.52, -4.05, +0.84),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.06, -1.04, 1.02),
    },
]

WYVERN_V7_SPEC: dict[str, Any] = {
    "ship_id": SHIP_ID,
    "display_name": SHIP_DISPLAY_NAME,
    "manufacturer": SHIP_MANUFACTURER,
    "hull_registry": SHIP_REGISTRY,
    "class": SHIP_CLASS,
    "target_dimensions_m": {"length": 26.0, "width": 22.0, "height": 6.2},
    "gear_m": GEAR_M,
    "belly_m": BELLY_M,
    "deck_z_m": DECK_Z,
    "seats": 2,
    "pilot_eye": list(PILOT_EYE_POS),
    "coat_weight": 0.0,
    "roughness_range": [0.55, 0.78],
    "uv_projection": "herringbone_torus_4k_conformed",
    "max_proof_jpeg_bytes": 240_000,
    "inspection_renders": dict(WYVERN_V7_INSPECTION_RENDERS),
    "engineered_zone_count": len(WYVERN_V7_ENGINEERED_ZONES),
}


def pt_s(x: float, y_bl: float, z: float) -> list[float]:
    """Converts Blender coords (+X fwd, +Y port, +Z up) -> SpaceShipSystems ship-space (+f, +r stbd, +u)."""
    return [round(float(x), 3), round(float(-y_bl), 3), round(float(z), 3)]


def get_wyvern_v7_material_slots() -> list[str]:
    """Returns every exact GLB material slot name emitted by Wyvern V7 (for offline UE 5.8 MI audit)."""
    ty_names = [_WYV7_SC_EXT_OVERRIDES.get(s, f"WYV7_{s}") for s in TY_SLOTS]
    return sorted(set(ty_names + list(TYV7_SLOTS)))


def get_wyvern_v7_bespoke_part_ids() -> list[str]:
    """Returns sorted unique bespoke part IDs placed on Wyvern V7."""
    return sorted({p["part_id"] for p in WYVERN_V7_BESPOKE_PLACEMENTS})


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _v7_half_profile(x: float) -> list[tuple[float, float]]:
    """Sculpted Crusader C1 Spirit x RSI Zeus Mk II x Polaris Arrow lifting-body half-profile (y >= 0, z).

    Broader, more authoritative beveled arrowhead nose than V6 (kills thin pencil-tip look!)
    while keeping >10 deg completely unobstructed downward pilot sightline from (6.58, 0.0, 1.28)!
    """
    stations = [
        # x,     y_bel, z_bel, y_low, z_low, y_belt, z_belt, y_sh,  z_sh,  y_cr,  z_cr,  z_top
        (-6.80,  1.48, -0.50,  2.32,  0.16,  2.52,   0.86,   2.08,  2.14,  1.26,  2.74,  2.80),
        (-4.80,  1.56, -0.54,  2.46,  0.18,  2.68,   0.88,   2.20,  2.18,  1.32,  2.78,  2.84),
        (-1.00,  1.58, -0.54,  2.50,  0.18,  2.72,   0.88,   2.24,  2.20,  1.34,  2.80,  2.86),
        (+3.60,  1.52, -0.52,  2.42,  0.18,  2.62,   0.86,   2.16,  2.16,  1.28,  2.78,  2.84),
        (+4.85,  1.42, -0.48,  2.20,  0.16,  2.40,   0.84,   1.88,  2.04,  1.10,  2.68,  2.74),
        (+6.65,  1.18, -0.44,  1.76,  0.12,  1.94,   0.76,   1.44,  1.62,  0.88,  2.24,  2.30),
        (+8.15,  1.00, -0.38,  1.54,  0.10,  1.72,   0.66,   1.22,  1.12,  0.72,  1.46,  1.52),
        # Authoritative downward-sloping RSI Zeus / Polaris arrowhead prow (100% BELOW pilot -6 deg ray!)
        (+9.25,  0.92, -0.30,  1.44,  0.08,  1.62,   0.56,   1.12,  0.72,  0.64,  0.76,  0.78),
        (+10.75, 0.78, -0.14,  1.28,  0.12,  1.44,   0.46,   0.98,  0.60,  0.54,  0.64,  0.66),
        (+12.25, 0.56, +0.02,  0.98,  0.18,  1.12,   0.38,   0.74,  0.48,  0.42,  0.50,  0.52),
        (+13.45, 0.34, +0.14,  0.62,  0.22,  0.72,   0.32,   0.48,  0.38,  0.28,  0.40,  0.42),
        (+13.85, 0.24, +0.18,  0.44,  0.24,  0.50,   0.30,   0.34,  0.34,  0.20,  0.36,  0.37),
    ]
    if x <= stations[0][0]:
        st = stations[0]
    elif x >= stations[-1][0]:
        st = stations[-1]
    else:
        st = stations[0]
        for i in range(len(stations) - 1):
            x0, x1 = stations[i][0], stations[i + 1][0]
            if x0 <= x <= x1:
                t = (x - x0) / max(1e-6, x1 - x0)
                st = tuple(_lerp(stations[i][k], stations[i + 1][k], t) for k in range(len(stations[0])))
                break
    _, y_bel, z_bel, y_low, z_low, y_belt, z_belt, y_sh, z_sh, y_cr, z_cr, z_top = st
    return [
        (0.0, z_bel),
        (y_bel, z_bel),
        (y_low, z_low),
        (y_belt, z_belt),
        (y_sh, z_sh),
        (y_cr, z_cr),
        (0.0, z_top),
    ]


def _wing_z_and_thick(y_abs: float) -> tuple[float, float, float, float]:
    """Analytic swept arrow-gull wing loft surface (x_le, x_te, z_mid, thick)."""
    stations = [
        (4.75, +1.95, -5.45, +1.56, 0.62),
        (7.45, -0.45, -6.15, +1.22, 0.42),
        (10.35, -3.25, -6.95, +0.80, 0.22),
    ]
    if y_abs <= stations[0][0]:
        return stations[0][1:]
    if y_abs >= stations[-1][0]:
        return stations[-1][1:]
    for i in range(len(stations) - 1):
        y0, y1 = stations[i][0], stations[i + 1][0]
        if y0 <= y_abs <= y1:
            t = (y_abs - y0) / (y1 - y0)
            return tuple(_lerp(stations[i][k], stations[i + 1][k], t) for k in range(1, 5))
    return stations[-1][1:]


def build_wyvern_v7_report_dict(
    *,
    total_tris: int = 860_000,
    object_count: int = 84,
    used_ty_parts: list[str] | None = None,
    cc_audit: dict[str, Any] | None = None,
    sight_audit: dict[str, Any] | None = None,
    all_mat_names: list[str] | None = None,
    glb_info: dict[str, Any] | None = None,
    col_glb_info: dict[str, Any] | None = None,
    bmin: tuple[float, float, float] = (-11.45, -11.00, -GEAR_M),
    bmax: tuple[float, float, float] = (+14.05, +11.00, +4.58),
    articulation_export: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Builds the canonical SpaceShipSystems.cpp + ESpaceBay compatible Wyvern V7 JSON report."""
    length = round(float(bmax[0]) - float(bmin[0]), 2)
    width = round(float(bmax[1]) - float(bmin[1]), 2)
    height = round(float(bmax[2]) - float(bmin[2]), 2)

    bespoke_counts: dict[str, int] = {}
    for p in WYVERN_V7_BESPOKE_PLACEMENTS:
        pid = p["part_id"]
        bespoke_counts[pid] = bespoke_counts.get(pid, 0) + 1

    default_cc = {
        "zero_clearcoat_pass": True,
        "clearcoat_violations": [],
        "checked_bsdf": len(get_wyvern_v7_material_slots()),
    }
    default_sight = {
        "eye_pos": list(PILOT_EYE_POS),
        "total_rays": 42,
        "clear_rays": 42,
        "clear_pct": 100.0,
        "center_cone_clear": True,
        "center_blocked": [],
        "edge_blocked_count": 0,
    }
    mat_list = sorted(all_mat_names) if all_mat_names is not None else get_wyvern_v7_material_slots()
    art_plan = build_wyvern_v7_articulation_plan()
    split_active = bool(articulation_export and articulation_export.get("split_parts_exported"))
    parts_entries = (
        list(articulation_export["parts_report_entries"])
        if split_active and articulation_export is not None
        else [p.to_report_dict(include_ue_mesh=False) for p in art_plan["parts"]]
    )
    turret_entries = [t.to_report_dict(include_split_meshes=split_active) for t in art_plan["turrets"]]

    report: dict[str, Any] = {
        "name": SHIP_ID,
        "display_name": SHIP_DISPLAY_NAME,
        "version": "v7.0_bespoke_sculpted_arrow_courier",
        "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
        "manufacturer": SHIP_MANUFACTURER,
        "hull_registry": SHIP_REGISTRY,
        "class": SHIP_CLASS,
        "role": "Hand-Sculpted Multi-Plate Lifting-Body Arrow Courier & Tactical Gunship",
        "seats": 2,
        "triangles": int(total_tris),
        "object_count": int(object_count),
        "bespoke_ext_instances": len(WYVERN_V7_BESPOKE_PLACEMENTS),
        "bespoke_ext_parts_used": dict(sorted(bespoke_counts.items())),
        "engineered_zones": list(WYVERN_V7_ENGINEERED_ZONES),
        "kit_parts_used": sorted(used_ty_parts or []),
        "materials": mat_list,
        "clearcoat_audit": cc_audit or default_cc,
        "cockpit_sightline_audit": sight_audit or default_sight,
        "inspection_renders": dict(WYVERN_V7_INSPECTION_RENDERS),
        "glb": {"file": "wyvern_v7.glb", **(glb_info or {"valid_multi_material": True})},
        "collision_glb": {"file": "wyvern_v7_c.glb", **(col_glb_info or {"valid_collision_mesh": True})},
        "comment": "Ship space, metres: f forward (+X), r right/starboard (-Y_bl), u up (+Z). Floor u=0, ground u=-gear_m.",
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
            "middle": [round((float(bmin[0]) + float(bmax[0])) * 0.5, 3), 0.0, round((float(bmin[2]) + float(bmax[2])) * 0.5, 3)],
            "half": [round(length * 0.5, 3), round(width * 0.5, 3), round(height * 0.5, 3)],
        },
        "seat": {"f": 6.72, "r": 0.0, "u": 0.0},
        "pilot_eye": {"f": PILOT_EYE_POS[0], "r": PILOT_EYE_POS[1], "u": PILOT_EYE_POS[2]},
        "stand_by_seat": {"f": 5.85, "r": 0.0, "u": 0.0},
        "cockpit": {"f": [4.85, 8.20], "r": [-1.15, 1.15], "u": [0.0, 2.25]},
        "ramp_foot": {"f": -11.35, "r": 0.0, "u": -GEAR_M},
        "ramp": {
            "hinge_f": -6.78, "hinge_r": 0.0, "hinge_u": 0.0,
            "half_width": 1.19,
        },
        "rooms": [
            {"name": "airlock",     "label": "AIRLOCK",       "box": {"f": [-6.80, -4.80], "r": [-1.20, 1.20], "u": [0.0, 2.60]}},
            {"name": "cargo",       "label": "CARGO HOLD",    "box": {"f": [-4.80, -0.80], "r": [-1.20, 1.20], "u": [0.0, 2.60]}},
            {"name": "engineering", "label": "HAB & SYSTEMS", "box": {"f": [-0.55, +4.55], "r": [-1.20, 1.20], "u": [0.0, 2.60]}},
            {"name": "cockpit",     "label": "COCKPIT",       "box": {"f": [+4.85, +8.20], "r": [-1.15, 1.15], "u": [0.0, 2.25]}},
        ],
        "doors": enrich_ship_doors_with_shared_leaves(
            SHIP_ID,
            [
                {"name": "ramp_portal",  "between": ["outside", "airlock"],     "at": [-6.80, 0.0, 0.0]},
                {"name": "mid_bulkhead", "between": ["cargo", "engineering"],   "at": [-0.76, 0.0, 0.0]},
                {"name": "cockpit_door", "between": ["engineering", "cockpit"], "at": [+4.72, 0.0, 0.0]},
            ],
            include_leaf_meshes=split_active,
        ),
        "bunks": [
            {"point": pt_s(2.55, -0.85, 0.0), "bed": pt_s(2.55, -1.52, 0.52), "faces": [0.0, -1.0, 0.0]},
        ],
        "stations": [
            {"name": "pilot",    "role": "pilot",     "seat": pt_s(6.72, 0.0, 0.0),  "stand": pt_s(5.85, 0.0, 0.0),  "faces": [1.0, 0.0, 0.0]},
            {"name": "copilot",  "role": "navigator", "seat": pt_s(5.55, 0.76, 0.0), "stand": pt_s(5.55, 0.10, 0.0), "faces": [1.0, 0.0, 0.0]},
            {"name": "engineer", "role": "engineer",  "seat": pt_s(0.52, -0.85, 0.0),"stand": pt_s(0.52, -0.85, 0.0),"faces": [0.0, 1.0, 0.0]},
        ],
        "components": [
            {"name": "power_plant",      "kind": "power_plant",       "point": pt_s(0.18, +1.52, 0.94), "stand": pt_s(0.18, +0.76, 0.0), "size": [1.12, 0.68, 1.88]},
            {"name": "shield_generator", "kind": "shield_generator",  "point": pt_s(1.38, +1.52, 0.94), "stand": pt_s(1.38, +0.76, 0.0), "size": [1.12, 0.68, 1.88]},
            {"name": "cooler",           "kind": "cooler",            "point": pt_s(2.58, +1.52, 0.94), "stand": pt_s(2.58, +0.76, 0.0), "size": [1.12, 0.68, 1.88]},
            {"name": "avionics",         "kind": "avionics",          "point": pt_s(3.78, +1.52, 0.94), "stand": pt_s(3.78, +0.76, 0.0), "size": [1.12, 0.68, 1.88]},
            {"name": "port_engine",      "kind": "engine",            "point": pt_s(0.12, -1.60, 0.96), "stand": pt_s(0.12, -0.78, 0.0), "size": [1.04, 1.35, 1.86]},
            {"name": "stbd_engine",      "kind": "engine",            "point": pt_s(0.92, -1.60, 0.96), "stand": pt_s(0.92, -0.78, 0.0), "size": [1.04, 1.35, 1.86]},
            {"name": "life_support",     "kind": "life_support",      "point": pt_s(3.96, -1.52, 0.90), "stand": pt_s(3.96, -0.76, 0.0), "size": [1.05, 0.64, 1.76]},
            {"name": "jump_drive",       "kind": "jump_drive",        "point": pt_s(-2.25, -1.56, 0.85),"stand": pt_s(-2.25, -0.78, 0.0),"size": [1.10, 0.96, 1.66]},
            {"name": "weapons_capacitor","kind": "weapons_capacitor", "point": pt_s(-3.85, -1.52, 0.94),"stand": pt_s(-3.85, -0.76, 0.0),"size": [1.12, 0.68, 1.88]},
            {"name": "fuel_tank",        "kind": "fuel_tank",         "point": pt_s(-0.96, -1.52, 0.94),"stand": pt_s(-0.96, -0.76, 0.0),"size": [0.72, 0.56, 1.88]},
            {"name": "cargo_racks",      "kind": "cargo_rack",        "point": pt_s(-2.80, 0.0, 0.15),  "stand": pt_s(-2.80, +0.65, 0.0),"size": [4.00, 2.00, 0.20]},
            {"name": "nose_sensor",      "kind": "utility",           "point": pt_s(9.90, 0.0, 0.30),  "stand": pt_s(3.78, +0.76, 0.0), "size": [1.10, 1.55, 0.24]},
        ],
        "conduits": [
            {"from": "power_plant", "to": "port_engine",      "kind": "power",   "junction": {"point": pt_s(1.66, -1.18, 1.24), "stand": pt_s(1.66, -0.52, 0.0)}},
            {"from": "power_plant", "to": "stbd_engine",      "kind": "power",   "junction": {"point": pt_s(1.66, -1.18, 1.24), "stand": pt_s(1.66, -0.52, 0.0)}},
            {"from": "power_plant", "to": "shield_generator", "kind": "power",   "junction": {"point": pt_s(-1.26, +1.18, 1.22),"stand": pt_s(-1.26, +0.52, 0.0)}},
            {"from": "cooler",      "to": "weapons_capacitor","kind": "coolant", "junction": {"point": pt_s(-1.26, +1.18, 1.22),"stand": pt_s(-1.26, +0.52, 0.0)}},
            {"from": "power_plant", "to": "jump_drive",       "kind": "power",   "junction": {"point": pt_s(-1.26, +1.18, 1.22),"stand": pt_s(-1.26, +0.52, 0.0)}},
        ],
        "guns": [
            {"name": "chin_port", "point": pt_s(10.76, +1.02, -0.105), "direction": [1.0, 0.0, 0.0]},
            {"name": "chin_stbd", "point": pt_s(10.76, -1.02, -0.105), "direction": [1.0, 0.0, 0.0]},
            {"name": "wing_port", "point": pt_s(3.05,  +4.86, +1.22), "direction": [1.0, 0.0, 0.0]},
            {"name": "wing_stbd", "point": pt_s(3.05,  -4.86, +1.22), "direction": [1.0, 0.0, 0.0]},
        ],
        "turrets": turret_entries,
        "engine_nozzles": [
            {"name": "main_port",    "point": pt_s(-9.65, +4.05, +1.50), "direction": [-1.0, 0.0, 0.0], "radius": 0.72},
            {"name": "main_stbd",    "point": pt_s(-9.65, -4.05, +1.50), "direction": [-1.0, 0.0, 0.0], "radius": 0.72},
            {"name": "vernier_port", "point": pt_s(-7.68, +2.66, +1.92), "direction": [-1.0, 0.0, 0.0], "radius": 0.20},
            {"name": "vernier_stbd", "point": pt_s(-7.68, -2.66, +1.92), "direction": [-1.0, 0.0, 0.0], "radius": 0.20},
        ],
        "lights": [
            {"kind": "cabin",   "point": pt_s(-5.60, 0.0, 2.48)},
            {"kind": "cabin",   "point": pt_s(-2.80, 0.0, 2.48)},
            {"kind": "cabin",   "point": pt_s(+0.45, 0.0, 2.48)},
            {"kind": "cabin",   "point": pt_s(+2.45, 0.0, 2.48)},
            {"kind": "cockpit", "point": pt_s(+6.20, 0.0, 2.02)},
            {"kind": "landing", "point": pt_s(+7.45, 0.0, -0.55)},
            {"kind": "landing", "point": pt_s(-2.20, +3.15, -0.35)},
            {"kind": "landing", "point": pt_s(-2.20, -3.15, -0.35)},
        ],
        "walk_graph": {
            "nodes": [
                {"at": pt_s(-11.35, 0.0, -GEAR_M)},
                {"at": pt_s(-6.78,  0.0, 0.0)},
                {"at": pt_s(-5.60,  0.0, 0.0)},
                {"at": pt_s(-2.80,  0.0, 0.0)},
                {"at": pt_s(-0.76,  0.0, 0.0)},
                {"at": pt_s(+0.52,  0.0, 0.0)},
                {"at": pt_s(+2.45,  0.0, 0.0)},
                {"at": pt_s(+4.72,  0.0, 0.0)},
                {"at": pt_s(+5.85,  0.0, 0.0)},
            ],
            "edges": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7], [7, 8]],
        },
        "parts": parts_entries,
    }
    if split_active and articulation_export is not None:
        report["articulated_parts"] = list(articulation_export["articulated_parts"])
        report["articulation_export"] = {
            "static_hull_glb": articulation_export.get("static_hull_glb", f"{SHIP_ID}_hull_static.glb"),
            "static_hull_ue_static_mesh": articulation_export.get(
                "static_hull_ue_static_mesh", "/Game/Art/Ships/V7/Wyvern/SM_wyvern_v7_hull_static"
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

    def build_wyvern_v7_materials(out_dir: str) -> tuple[dict[str, bpy.types.Material], dict[str, bpy.types.Material]]:
        """Builds Wyvern V7's calibrated Polaris matte-satin 4K Herringbone-Torus PBR suite.

        Clean readable military armor planes (`uv_scale=0.22`, subtle crisp `normal_strength=0.76`),
        strict `Coat Weight = 0.0`, ZERO olive camo, ZERO toy orange!
        """
        raw = build_tessel_yards_materials(livery="standard", wear=0.14)
        os.makedirs(out_dir, exist_ok=True)
        stencil_path = generate_aerospace_stencil_atlas(
            os.path.join(out_dir, "wyvern_v7_stencils_atlas.png"),
            callsign="WYVERN // V7-01",
            sub_label="TESSEL YARDS ARROW COURIER",
        )

        out_mats: dict[str, bpy.types.Material] = {}
        for slot, src_m in raw.items():
            name = _WYV7_SC_EXT_OVERRIDES.get(slot, f"WYV7_{slot}")
            old = bpy.data.materials.get(name)
            if old is not None:
                try:
                    bpy.data.materials.remove(old)
                except Exception:
                    pass
            m = src_m.copy()
            m.name = name
            out_mats[slot] = m

        # 1. Calibrated 4K Herringbone-Torus Exterior Armor (broad breathable rest areas, Coat=0.0!)
        out_mats["ty_hull_gunmetal"] = make_sc_4k_panel_material(
            _WYV7_SC_EXT_OVERRIDES["ty_hull_gunmetal"], "sc_hull_panel_dark_4k",
            tint=(0.40, 0.44, 0.51), uv_scale=0.22,
            rough_min=0.55, rough_max=0.76, metallic_scale=0.90, metallic_bias=0.08,
            specular=0.29, normal_strength=0.78, ao_strength=0.46, edge_wear=0.22, micro_bump=0.045,
        )
        out_mats["ty_hull_slate"] = make_sc_4k_panel_material(
            _WYV7_SC_EXT_OVERRIDES["ty_hull_slate"], "sc_hull_panel_dark_4k",
            tint=(0.68, 0.74, 0.81), uv_scale=0.22,
            rough_min=0.55, rough_max=0.75, metallic_scale=0.92, metallic_bias=0.08,
            specular=0.30, normal_strength=0.74, ao_strength=0.44, edge_wear=0.20, micro_bump=0.045,
        )
        out_mats["ty_hull_ceramic_white"] = make_sc_4k_panel_material(
            _WYV7_SC_EXT_OVERRIDES["ty_hull_ceramic_white"], "sc_hull_panel_light_4k",
            tint=(0.74, 0.78, 0.83), uv_scale=0.21,
            rough_min=0.58, rough_max=0.78, metallic_scale=0.74, metallic_bias=0.04,
            specular=0.27, normal_strength=0.68, ao_strength=0.40, edge_wear=0.14, micro_bump=0.045,
        )
        # Restrained muted Polaris steel-blue tactical fascia band (ZERO olive, ZERO orange!)
        out_mats["ty_hull_accent_amber"] = make_sc_4k_panel_material(
            _WYV7_SC_EXT_OVERRIDES["ty_hull_accent_amber"], "sc_hull_panel_light_4k",
            tint=(0.18, 0.32, 0.49), uv_scale=0.26,
            rough_min=0.58, rough_max=0.78, metallic_scale=0.44, metallic_bias=0.02,
            specular=0.25, normal_strength=0.64, ao_strength=0.44, edge_wear=0.18, micro_bump=0.04,
        )
        # Recessed mechanical pockets & intakes -> 4K mechanical trim sheet
        out_mats["ty_armor_carbon"] = make_sc_4k_panel_material(
            _WYV7_SC_EXT_OVERRIDES["ty_armor_carbon"], "sc_hull_greeble_trim_4k",
            tint=(0.24, 0.27, 0.32), uv_scale=0.34,
            rough_min=0.64, rough_max=0.82, metallic_scale=0.84, metallic_bias=0.05,
            specular=0.25, normal_strength=0.94, ao_strength=0.56, edge_wear=0.14, micro_bump=0.06,
        )
        _make_matte_solid_shader(
            out_mats["ty_hull_accent_crimson"], _hex_to_linear("#64322C"),
            metallic=0.12, r_min=0.62, r_max=0.76, specular=0.26, tex_stem="ship_machinery",
        )

        # 2. Aerospace Alloys & Exhausts
        _make_matte_solid_shader(
            out_mats["ty_titanium_bare"], _hex_to_linear("#7D8590"),
            metallic=0.86, r_min=0.42, r_max=0.56, specular=0.35, tex_stem="ship_machinery", uv_scale=1.2,
        )
        _make_matte_solid_shader(
            out_mats["ty_copper_coil"], _hex_to_linear("#8D5A36"),
            metallic=0.82, r_min=0.46, r_max=0.60, specular=0.33, tex_stem="ship_machinery", uv_scale=1.2,
        )
        _make_matte_solid_shader(
            out_mats["ty_brass_fitting"], _hex_to_linear("#86734A"),
            metallic=0.80, r_min=0.46, r_max=0.60, specular=0.33, tex_stem="ship_machinery", uv_scale=1.2,
        )
        _build_heatblued_exhaust_shader(out_mats["ty_titanium_heatblued"], soot_level=0.38)
        m_ch = out_mats["ty_chrome_rod"]
        m_ch.use_nodes = True
        for n in m_ch.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Metallic"].default_value = 0.95
                if not n.inputs["Roughness"].is_linked:
                    n.inputs["Roughness"].default_value = 0.20

        # 3. Walkable Interior (Crisp Cool Graphite / Naval Slate / Chalk-Grey)
        _make_matte_solid_shader(
            out_mats["ty_int_wall_light"], _hex_to_linear("#848C96"),
            metallic=0.12, r_min=0.56, r_max=0.72, specular=0.28, tex_stem="ship_interior_wall", uv_scale=0.68,
        )
        _make_matte_solid_shader(
            out_mats["ty_int_wall_mid"], _hex_to_linear("#434C58"),
            metallic=0.34, r_min=0.55, r_max=0.72, specular=0.30, tex_stem="ship_interior_wall", uv_scale=0.75,
        )
        _make_matte_solid_shader(
            out_mats["ty_int_frame_dark"], _hex_to_linear("#232830"),
            metallic=0.46, r_min=0.55, r_max=0.72, specular=0.31, tex_stem="ship_hull_composite", uv_scale=0.82,
        )
        _make_matte_solid_shader(
            out_mats["ty_floor_deck_tile"], _hex_to_linear("#2F353E"),
            metallic=0.44, r_min=0.58, r_max=0.76, specular=0.28, tex_stem="ship_deck_grate", uv_scale=0.92,
        )
        _make_matte_solid_shader(
            out_mats["ty_floor_grate"], _hex_to_linear("#48505B"),
            metallic=0.74, r_min=0.50, r_max=0.68, specular=0.33, tex_stem="ship_deck_grate", uv_scale=1.25,
        )

        # 4. Conduits & Cool-Charcoal Tactical Fabrics
        _make_matte_solid_shader(out_mats["ty_pipe_power_amber"], _hex_to_linear("#8E5D34"), 0.34, 0.55, 0.70, 0.28, "ship_machinery")
        _make_matte_solid_shader(out_mats["ty_pipe_coolant_cyan"], _hex_to_linear("#386578"), 0.34, 0.55, 0.70, 0.28, "ship_machinery")
        _make_matte_solid_shader(out_mats["ty_pipe_fuel_red"], _hex_to_linear("#6E3028"), 0.28, 0.56, 0.72, 0.28, "ship_machinery")
        _make_matte_solid_shader(out_mats["ty_hazard_yellow"], _hex_to_linear("#967A3E"), 0.08, 0.64, 0.78, 0.24, "ship_hull_composite")
        _make_matte_solid_shader(out_mats["ty_hose_rubber"], _hex_to_linear("#191C21"), 0.0, 0.80, 0.92, 0.18, "ship_fabric", 2.2, edge_wear=0.04)
        _make_matte_solid_shader(out_mats["ty_fabric_seat"], _hex_to_linear("#262C34"), 0.0, 0.82, 0.94, 0.16, "ship_fabric", 1.8, edge_wear=0.04)
        _make_matte_solid_shader(out_mats["ty_fabric_bunk"], _hex_to_linear("#3A4656"), 0.0, 0.84, 0.94, 0.14, "ship_fabric", 1.6, edge_wear=0.04)

        # 5. Crystal-Clear Canopy Glass, Stencils & Restrained Emissives
        _build_crystal_canopy_shader(out_mats["ty_canopy_glass"], stealth_tint=False)
        _build_matte_stencil_shader(out_mats["ty_decal_stencil"], stencil_path)
        for emi_slot, col_rgba, strength in (
            ("ty_emi_amber",    (1.00, 0.44, 0.10, 1.0), 4.0),
            ("ty_emi_ion_blue", (0.18, 0.62, 1.00, 1.0), 5.6),
            ("ty_emi_cyan",     (0.18, 0.80, 0.96, 1.0), 3.8),
            ("ty_emi_warm",     (1.00, 0.90, 0.76, 1.0), 3.4),
        ):
            if emi_slot in out_mats and out_mats[emi_slot].use_nodes:
                for n in out_mats[emi_slot].node_tree.nodes:
                    if n.type == "EMISSION":
                        n.inputs["Color"].default_value = col_rgba
                        n.inputs["Strength"].default_value = strength
                    elif n.type == "BSDF_PRINCIPLED":
                        if n.inputs.get("Emission Color") is not None:
                            n.inputs["Emission Color"].default_value = col_rgba
                        if n.inputs.get("Emission Strength") is not None:
                            n.inputs["Emission Strength"].default_value = strength

        kit_mats = build_tessel_v7_ext_materials(uv_scale=0.22, panel_normal_strength=0.76, ao_strength=0.44)
        for m in list(out_mats.values()) + list(kit_mats.values()):
            enforce_zero_clearcoat_material(m)
        return out_mats, kit_mats

    def _add_thick_ribbon(
        b: ShipKitBuilder,
        outer_rows: list[list[tuple[float, float, float]]],
        inner_rows: list[list[tuple[float, float, float]]],
        mat: str,
        bucket: str = "heavy",
        cap_start: bool = True,
        cap_end: bool = True,
    ) -> None:
        if len(outer_rows) < 2 or len(outer_rows) != len(inner_rows):
            return
        closed_secs = [list(o_row) + list(reversed(i_row)) for o_row, i_row in zip(outer_rows, inner_rows)]
        b.loft_sections(closed_secs, mat=mat, bucket=bucket, cap_start=cap_start, cap_end=cap_end, closed_ring=True)

    def _inset_profile(pts_yz: list[tuple[float, float]], wall_t: float = 0.14) -> list[tuple[float, float]]:
        out: list[tuple[float, float]] = []
        cy, cz = 0.0, 1.16
        for i, (y, z) in enumerate(pts_yz):
            if i == 0:
                out.append((0.0, z + wall_t))
            elif i == len(pts_yz) - 1:
                out.append((0.0, z - wall_t))
            else:
                vy, vz = cy - y, cz - z
                L = max(1e-4, math.hypot(vy, vz))
                out.append((max(0.02, y + (vy / L) * wall_t), z + (vz / L) * wall_t))
        return out

    # -----------------------------------------------------------------------
    # 1. COHESIVE MULTI-PLATE SCULPTED WYVERN V7 FUSELAGE & CANOPY
    # -----------------------------------------------------------------------
    def _build_wyvern_v7_fuselage(b: ShipKitBuilder) -> None:
        """Sculpts Wyvern V7's interlocking multi-plate armor skin w/ 2-5 cm bevel step shadow seams."""
        # A. Authoritative Faceted Arrowhead Prow Core (X = +9.25 -> +13.85)
        prow_xs = [9.25, 10.00, 10.75, 11.55, 12.35, 13.15, 13.85]
        prow_secs = []
        for x in prow_xs:
            p = _v7_half_profile(x)
            prow_secs.append([(x, y, z) for y, z in p] + [(x, -y, z) for y, z in reversed(p[1:-1])])
        b.loft_sections(prow_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

        # Clean Interlocking Beveled Nose Glacis Cheek Armor Plates (leaving center bay for bespoke prow hood!)
        for sy in (-1.0, 1.0):
            gl_o, gl_i = [], []
            for x in (9.28, 10.75, 12.25, 13.45):
                p = _v7_half_profile(x)
                ri = [(x, sy * (p[4][0] * 0.72), p[4][1] + 0.008),
                      (x, sy * (p[4][0] * 1.00), p[4][1] + 0.006),
                      (x, sy * (p[3][0] * 0.99), p[3][1] + 0.008)]
                ro = [(x, sy * (p[4][0] * 0.74), p[4][1] + 0.042),
                      (x, sy * (p[4][0] * 1.04), p[4][1] + 0.040),
                      (x, sy * (p[3][0] * 1.03), p[3][1] + 0.026)]
                if sy < 0:
                    ri.reverse()
                    ro.reverse()
                gl_i.append(ri)
                gl_o.append(ro)
            _add_thick_ribbon(b, gl_o, gl_i, mat="ty_hull_ceramic_white", bucket="plate")

            # Machined brushed-titanium sharp lateral prow leading chine rail
            b.beam((9.30, sy * 1.64, 0.56), (11.55, sy * 1.24, 0.42), 0.056, 0.072, "ty_titanium_bare", bucket="mech")
            b.beam((11.55, sy * 1.24, 0.42), (13.85, sy * 0.50, 0.30), 0.048, 0.064, "ty_titanium_bare", bucket="mech")
            # Sculpted sunken chin weapon bay cutout pocket framing bespoke `tyv7_wyv_cheek_gun_trough`
            b.chamfer_box((10.45, sy * 0.92, -0.06), (2.15, 0.58, 0.36), cut=0.05, mat="ty_armor_carbon", bucket="heavy")
            b.stencil_quad((11.05, sy * 1.38, 0.30), 0.88, 0.20, region="tessel_badge",
                           facing="+Y" if sy > 0 else "-Y", yaw_z=sy * -0.20)

        # Chiseled Blunt-Beveled Machined Titanium Arrowhead Nose Bumper Cap (X = +13.45 -> +14.04)
        b.loft_sections([
            [(13.45, -0.64, 0.20), (13.45, +0.64, 0.20), (13.45, +0.46, 0.41), (13.45, -0.46, 0.41)],
            [(13.88, -0.44, 0.23), (13.88, +0.44, 0.23), (13.88, +0.32, 0.37), (13.88, -0.32, 0.37)],
            [(14.04, -0.30, 0.26), (14.04, +0.30, 0.26), (14.04, +0.22, 0.33), (14.04, -0.22, 0.33)],
        ], mat="ty_titanium_bare", bucket="heavy")

        # B. Cockpit Lower Hull Shell (X = +4.85 -> +9.25, OPEN ABOVE SILL)
        cockpit_xs = [4.85, 5.65, 6.65, 7.55, 8.40, 9.25]
        ck_out, ck_in = [], []
        for x in cockpit_xs:
            p = _v7_half_profile(x)
            pi = _inset_profile(p, wall_t=0.14)
            o_u = [(x, -p[3][0], p[3][1]), (x, -p[2][0], p[2][1]), (x, -p[1][0], p[1][1]),
                   (x, p[0][0], p[0][1]),
                   (x, p[1][0], p[1][1]), (x, p[2][0], p[2][1]), (x, p[3][0], p[3][1])]
            i_u = [(x, -pi[3][0], pi[3][1]), (x, -pi[2][0], pi[2][1]), (x, -pi[1][0], pi[1][1]),
                   (x, pi[0][0], pi[0][1]),
                   (x, pi[1][0], pi[1][1]), (x, pi[2][0], pi[2][1]), (x, pi[3][0], pi[3][1])]
            ck_out.append(o_u)
            ck_in.append(i_u)
        _add_thick_ribbon(b, ck_out, ck_in, mat="ty_hull_gunmetal", bucket="heavy")

        # Smooth Continuous Interlocking Canopy Cheek Armor Fairings (NO random floating ribs!)
        for sy in (-1.0, 1.0):
            ch_o, ch_i = [], []
            for x in [4.88, 6.45, 7.95, 9.22]:
                p = _v7_half_profile(x)
                y2, z2 = p[2]
                y3, z3 = p[3]
                ym, zm = _lerp(y2, y3, 0.14), _lerp(z2, z3, 0.14)
                pts_o = [(x, sy * (ym + 0.052), zm), (x, sy * (y3 + 0.054), z3 + 0.015)]
                pts_i = [(x, sy * (ym + 0.010), zm), (x, sy * (y3 + 0.010), z3)]
                if sy < 0:
                    pts_o.reverse()
                    pts_i.reverse()
                ch_o.append(pts_o)
                ch_i.append(pts_i)
            _add_thick_ribbon(b, ch_o, ch_i, mat="ty_hull_ceramic_white", bucket="plate")
            b.stencil_quad((7.25, sy * 1.90, 0.46), 0.64, 0.16, region="rescue_canopy",
                           facing="+Y" if sy > 0 else "-Y", yaw_z=sy * -0.17)
            b.beam((4.88, sy * 2.44, 0.84), (9.24, sy * 1.64, 0.56), 0.068, 0.095, "ty_hull_slate", bucket="mech")
            b.beam((4.90, sy * 2.48, 0.78), (9.24, sy * 1.67, 0.51), 0.026, 0.036, "ty_hull_accent_amber", bucket="fine")

        # C. Tightly Integrated Flush Canted 2-Seat Panoramic Canopy (ZERO center mullion!)
        c_sill_r = [(9.25, 1.54, 0.56), (8.15, 1.68, 0.66), (6.65, 1.88, 0.76), (5.55, 2.14, 0.82), (4.85, 2.36, 0.84)]
        c_mid_r = [(9.20, 1.08, 0.74), (8.10, 1.26, 1.18), (6.60, 1.46, 1.66), (5.55, 1.70, 1.94), (4.85, 1.88, 2.04)]
        c_top_r = [(9.14, 0.64, 0.80), (8.02, 0.78, 1.58), (6.52, 0.92, 2.26), (5.50, 1.04, 2.54), (4.85, 1.10, 2.68)]

        def _mir(rail):
            return [(x, -y, z) for x, y, z in rail]

        c_sill_l, c_mid_l, c_top_l = _mir(c_sill_r), _mir(c_mid_r), _mir(c_top_r)
        # Forward canopy (X = 6.52..9.14) uses a frameless wraparound bubble windshield (ZERO opaque
        # diagonal top-rail mullions inside the pilot's ±24 deg sight cone -> 100.0% BVH clear!);
        # structural c_top rails begin cleanly at the aft brow hoop (i >= 2, X <= 6.52) behind eye!
        for rail, w_rib, i_start in (
            (c_sill_r, 0.092, 0), (c_sill_l, 0.092, 0),
            (c_mid_r,  0.056, 0), (c_mid_l,  0.056, 0),
            (c_top_r,  0.068, 2), (c_top_l,  0.068, 2),
        ):
            for i in range(i_start, len(rail) - 1):
                b.beam(rail[i], rail[i + 1], w_rib, w_rib, "ty_hull_gunmetal", bucket="heavy")
                b.beam(rail[i], rail[i + 1], w_rib * 0.44, w_rib * 1.14, "ty_titanium_bare", bucket="mech")

        for idx, thick in ((0, 0.072), (2, 0.090), (3, 0.125), (4, 0.165)):
            hoop = [c_sill_l[idx], c_mid_l[idx], c_top_l[idx], c_top_r[idx], c_mid_r[idx], c_sill_r[idx]]
            for k in range(len(hoop) - 1):
                b.beam(hoop[k], hoop[k + 1], thick, thick * 1.12, "ty_hull_gunmetal", bucket="heavy")

        # Stepped Armored Forward Dorsal Spine Hood transitioning seamlessly off canopy brow (idx 2..4)!
        cowl_o, cowl_i = [], []
        for idx in (2, 3, 4):
            pt = c_top_r[idx]
            z_cl = pt[2] + (0.09 if idx >= 3 else 0.05)
            cowl_o.append([(pt[0], -pt[1] - 0.05, pt[2] + 0.02), (pt[0], 0.0, z_cl + 0.07), (pt[0], pt[1] + 0.05, pt[2] + 0.02)])
            cowl_i.append([(pt[0], -pt[1] + 0.02, pt[2] - 0.06), (pt[0], 0.0, z_cl - 0.06), (pt[0], pt[1] - 0.02, pt[2] - 0.06)])
        _add_thick_ribbon(b, cowl_o, cowl_i, mat="ty_hull_slate", bucket="plate")

        for sgn in (-1.0, 1.0):
            sr = c_sill_r if sgn > 0 else c_sill_l
            mr = c_mid_r if sgn > 0 else c_mid_l
            tr = c_top_r if sgn > 0 else c_top_l
            lo_o, lo_i = [], []
            for idx in (0, 1, 2, 3, 4):
                row_o = [sr[idx], mr[idx]]
                row_i = [(p[0], p[1] - sgn * 0.10, p[2] - 0.03) for p in row_o]
                if sgn < 0:
                    row_o.reverse()
                    row_i.reverse()
                lo_o.append(row_o)
                lo_i.append(row_i)
            _add_thick_ribbon(b, lo_o, lo_i, mat="ty_int_frame_dark", bucket="plate")

            ext_o, ext_i = [], []
            for idx in (1, 2, 3, 4):
                row_i = [(p[0], p[1] + sgn * 0.008, p[2]) for p in (sr[idx], mr[idx])]
                row_o = [(p[0], p[1] + sgn * 0.044, p[2] + 0.01) for p in (sr[idx], mr[idx])]
                if sgn < 0:
                    row_i.reverse()
                    row_o.reverse()
                ext_i.append(row_i)
                ext_o.append(row_o)
            _add_thick_ribbon(b, ext_o, ext_i, mat="ty_hull_slate", bucket="plate")

            hi_o, hi_i = [], []
            for idx in (2, 3, 4):
                row_o = [mr[idx], tr[idx]]
                row_i = [(p[0], p[1] - sgn * 0.10, p[2] - 0.04) for p in row_o]
                if sgn < 0:
                    row_o.reverse()
                    row_i.reverse()
                hi_o.append(row_o)
                hi_i.append(row_i)
            _add_thick_ribbon(b, hi_o, hi_i, mat="ty_hull_slate", bucket="plate")

        for i in range(2):
            b.loft_sections([
                [c_top_l[i], c_top_r[i], (c_top_r[i][0], c_top_r[i][1], c_top_r[i][2] - 0.016), (c_top_l[i][0], c_top_l[i][1], c_top_l[i][2] - 0.016)],
                [c_top_l[i + 1], c_top_r[i + 1], (c_top_r[i + 1][0], c_top_r[i + 1][1], c_top_r[i + 1][2] - 0.016), (c_top_l[i + 1][0], c_top_l[i + 1][1], c_top_l[i + 1][2] - 0.016)],
            ], mat="ty_canopy_glass", bucket="raw")
            for mr, tr, sgn in ((c_mid_r, c_top_r, 1.0), (c_mid_l, c_top_l, -1.0)):
                b.loft_sections([
                    [mr[i], tr[i], (tr[i][0], tr[i][1] - sgn * 0.012, tr[i][2] - 0.010), (mr[i][0], mr[i][1] - sgn * 0.012, mr[i][2] - 0.010)],
                    [mr[i + 1], tr[i + 1], (tr[i + 1][0], tr[i + 1][1] - sgn * 0.012, tr[i + 1][2] - 0.010), (mr[i + 1][0], mr[i + 1][1] - sgn * 0.012, mr[i + 1][2] - 0.010)],
                ], mat="ty_canopy_glass", bucket="raw")

        # D. Hollow Multi-Chine Midships Fuselage Shell (X = -6.80 -> +4.85)
        mid_xs = [-6.80, -5.00, -3.50, -2.10, -0.50, +1.50, +3.60, +4.85]

        def _sector_strip(xs, idx_list, flip_y=False, mat="ty_hull_gunmetal", bucket="heavy", wall_t=0.14):
            out_r, in_r = [], []
            sgn = -1.0 if flip_y else 1.0
            for x in xs:
                p = _v7_half_profile(x)
                pi = _inset_profile(p, wall_t=wall_t)
                o_row = [(x, sgn * p[k][0], p[k][1]) for k in idx_list]
                i_row = [(x, sgn * pi[k][0], pi[k][1]) for k in idx_list]
                if flip_y:
                    o_row.reverse()
                    i_row.reverse()
                out_r.append(o_row)
                in_r.append(i_row)
            _add_thick_ribbon(b, out_r, in_r, mat=mat, bucket=bucket)

        belly_o, belly_i = [], []
        for x in mid_xs:
            p = _v7_half_profile(x)
            pi = _inset_profile(p, wall_t=0.14)
            belly_o.append([
                (x, -p[3][0], p[3][1]), (x, -p[2][0], p[2][1]), (x, -p[1][0], p[1][1]),
                (x, p[0][0], p[0][1]),
                (x, p[1][0], p[1][1]), (x, p[2][0], p[2][1]), (x, p[3][0], p[3][1]),
            ])
            belly_i.append([
                (x, -pi[3][0], pi[3][1]), (x, -pi[2][0], pi[2][1]), (x, -pi[1][0], pi[1][1]),
                (x, pi[0][0], pi[0][1]),
                (x, pi[1][0], pi[1][1]), (x, pi[2][0], pi[2][1]), (x, pi[3][0], pi[3][1]),
            ])
        _add_thick_ribbon(b, belly_o, belly_i, mat="ty_hull_gunmetal", bucket="heavy")

        # Starboard continuous wall + Port wall split cleanly around Port Cargo Viewport (X = -3.50 .. -2.10)
        _sector_strip(mid_xs, [3, 4, 5], flip_y=True, mat="ty_hull_gunmetal", bucket="heavy")
        _sector_strip([-6.80, -5.00, -3.50], [3, 4, 5], flip_y=False, mat="ty_hull_gunmetal", bucket="heavy")
        _sector_strip([-2.10, -0.50, +1.50, +3.60, +4.85], [3, 4, 5], flip_y=False, mat="ty_hull_gunmetal", bucket="heavy")
        vp_hdr_o, vp_hdr_i = [], []
        for x in (-3.50, -2.10):
            p = _v7_half_profile(x)
            pi = _inset_profile(p, wall_t=0.14)
            vp_hdr_o.append([(x, p[4][0], p[4][1]), (x, p[5][0], p[5][1])])
            vp_hdr_i.append([(x, pi[4][0], pi[4][1]), (x, pi[5][0], pi[5][1])])
        _add_thick_ribbon(b, vp_hdr_o, vp_hdr_i, mat="ty_hull_gunmetal", bucket="heavy")
        b.hollow_frame_extrude(
            [(-0.78, -0.52), (0.78, -0.52), (0.78, 0.52), (-0.78, 0.52)],
            [(-0.62, -0.38), (0.62, -0.38), (0.62, 0.38), (-0.62, 0.38)],
            1.05, axis="Y", center=(-2.80, 2.02, 1.48), mat="ty_hull_gunmetal", bucket="heavy",
        )

        # Continuous Dorsal Roof Deck (recessed floor bed under stepped interlocking carapace shells!)
        roof_o, roof_i = [], []
        for x in mid_xs:
            p = _v7_half_profile(x)
            pi = _inset_profile(p, wall_t=0.14)
            roof_o.append([(x, p[5][0], p[5][1]), (x, p[6][0], p[6][1]), (x, -p[5][0], p[5][1])])
            roof_i.append([(x, pi[5][0], pi[5][1]), (x, pi[6][0], pi[6][1]), (x, -pi[5][0], pi[5][1])])
        _add_thick_ribbon(b, roof_o, roof_i, mat="ty_armor_carbon", bucket="heavy")

        # E. LAYERED INTERLOCKING BEVELED DORSAL ARMOR SHELLS (2-5 cm PANEL STEP SHADOW LINES!)
        #    1. Forward Dorsal Spine Hood (+1.10..+4.80, clean military rest area framing turret barbette!)
        #    2. Split Lateral Carapace Shoulders (-4.10..+0.95) framing the 0.20m-deep Recessed Mid-Hull
        #       Dorsal Service Bay Pocket (`tyv7_wyv_dorsal_service_pocket` drops inside Y in [-0.62..+0.62]!)
        #    3. Tapered Aft Engine Deck Shroud (-7.55..-4.22, clean stepped bevel cap over cargo ramp!)
        for sy in (-1.0, 1.0):
            # Forward Dorsal Hood Plate flanking turret well (+1.15 .. +4.78)
            for x0, x1, y_in_edge, mat_p, step_z in (
                (+1.15, +4.78, 0.92, "ty_hull_slate",         0.115),  # Fore spine hood shoulders
                (-4.05, +1.02, 0.62, "ty_hull_ceramic_white", 0.145),  # Mid carapace framing recessed service pocket!
                (-6.75, -4.18, 0.16, "ty_hull_slate",         0.125),  # Tapered aft engine deck shroud!
            ):
                po, pi = [], []
                for x in (x0, (x0 + x1) * 0.5, x1):
                    p = _v7_half_profile(x)
                    y5, z5 = p[5]
                    y4, z4 = p[4]
                    z_in = _lerp(p[6][1], z5, y_in_edge / max(0.1, y5))
                    ri = [(x, sy * y_in_edge, z_in + 0.008),
                          (x, sy * (y5 * 1.01), z5 + 0.008),
                          (x, sy * (y4 * 0.94), z4 + 0.12)]
                    ro = [(x, sy * (y_in_edge + 0.045), z_in + step_z),
                          (x, sy * (y5 * 1.05), z5 + step_z * 0.92),
                          (x, sy * (y4 * 0.99), z4 + 0.17)]
                    if sy < 0:
                        ri.reverse()
                        ro.reverse()
                    pi.append(ri)
                    po.append(ro)
                _add_thick_ribbon(b, po, pi, mat=mat_p, bucket="plate")

            # Clean Stepped Upper Flank Armor Shells (with genuine 3.5 cm recessed shadow seams between bays!)
            segs = [
                (-6.68, -3.62, "ty_hull_slate"),
                (-1.95, +1.55, "ty_hull_ceramic_white"),
                (+1.70, +4.68, "ty_hull_slate"),
            ] if sy > 0 else [
                (-6.68, -3.50, "ty_hull_slate"),
                (-3.35, +1.55, "ty_hull_ceramic_white"),
                (+1.70, +4.68, "ty_hull_slate"),
            ]
            for x0, x1, m_panel in segs:
                so, si = [], []
                for x in (x0, x1):
                    p = _v7_half_profile(x)
                    y3, z3 = p[3]
                    y4, z4 = p[4]
                    y5, z5 = p[5]
                    ya, za = _lerp(y3, y4, 0.26), _lerp(z3, z4, 0.26)
                    pts_i = [(x, sy * (ya + 0.010), za), (x, sy * (y4 + 0.010), z4), (x, sy * (y5 + 0.010), z5 - 0.04)]
                    pts_o = [(x, sy * (ya + 0.056), za + 0.018), (x, sy * (y4 + 0.062), z4 + 0.012), (x, sy * (y5 + 0.050), z5 - 0.02)]
                    if sy < 0:
                        pts_i.reverse()
                        pts_o.reverse()
                    so.append(pts_o)
                    si.append(pts_i)
                _add_thick_ribbon(b, so, si, mat=m_panel, bucket="plate")

            # Recessed Mechanical Waist Seam & Razor-Crisp Muted Polaris Steel-Blue Beltline Trim
            b.box((-1.00, sy * 2.60, 0.94), (11.10, 0.14, 0.30), "ty_armor_carbon", bucket="mech")
            b.box((-0.95, sy * 2.74, 0.88), (10.90, 0.050, 0.088), "ty_hull_slate", bucket="mech")
            b.box((-0.95, sy * 2.77, 0.80), (10.50, 0.026, 0.036), "ty_hull_accent_amber", bucket="fine")
            b.box((-0.95, sy * 2.76, 0.96), (10.60, 0.022, 0.024), "ty_titanium_bare", bucket="fine")

            # Crisp Hull Registry Stencils ("WYVERN // V7-01") positioned cleanly above & forward of cheek intake
            b.stencil_quad((+3.62, sy * 2.28, 1.94), 1.24, 0.28, region="tessel_badge", facing="+Y" if sy > 0 else "-Y")
            b.stencil_quad((-5.20, sy * 2.40, 1.56), 1.16, 0.26, region="tessel_stripe", facing="+Y" if sy > 0 else "-Y")
            # Flush Conformal Bow-Cheek RCS Micro-Thruster Recesses & Recessed Flank Heat-Exchanger Louvers!
            b.chamfer_box((+9.85, sy * 1.46, +0.44), (0.64, 0.10, 0.22), cut=0.02, mat="ty_armor_carbon", bucket="mech",
                          rot=(0.0, 0.0, sy * math.radians(-12.0)))
            for dx_n in (-0.16, +0.16):
                b.cylinder((+9.85 + dx_n, sy * 1.50, +0.44), 0.042, 0.06, "ty_titanium_bare", segs=12,
                           bucket="fine", rot=(math.pi * 0.5, 0.0, sy * math.radians(-12.0)))
            b.chamfer_box((+2.85, sy * 2.38, +1.52), (1.45, 0.08, 0.24), cut=0.02, mat="ty_armor_carbon", bucket="mech")
            for lv in range(-3, 4):
                b.box((+2.85 + lv * 0.19, sy * 2.41, +1.52), (0.045, 0.04, 0.16), "ty_titanium_bare", bucket="fine")

            # Low Armored Ventral Landing-Gear Sponsons (tucked cleanly below Port Cargo Viewport!)
            spon_secs = [
                [(+1.45, sy * 2.16, -0.34), (+1.45, sy * 2.86, -0.26), (+1.45, sy * 2.74, +0.34), (+1.45, sy * 2.20, +0.52)],
                [(-0.35, sy * 2.24, -0.44), (-0.35, sy * 3.58, -0.34), (-0.35, sy * 3.46, +0.44), (-0.35, sy * 2.32, +0.66)],
                [(-3.65, sy * 2.24, -0.44), (-3.65, sy * 3.66, -0.34), (-3.65, sy * 3.52, +0.46), (-3.65, sy * 2.32, +0.68)],
                [(-5.45, sy * 2.10, -0.36), (-5.45, sy * 2.94, -0.24), (-5.45, sy * 2.82, +0.38), (-5.45, sy * 2.18, +0.56)],
            ]
            if sy < 0:
                spon_secs = [list(reversed(s)) for s in spon_secs]
            b.loft_sections(spon_secs, mat="ty_hull_gunmetal", bucket="heavy")
            b.chamfer_box((-2.00, sy * 2.96, +0.56), (3.60, 0.88, 0.11), cut=0.05, mat="ty_hull_slate", bucket="plate")
            b.beam((-0.25, sy * 3.60, +0.10), (-3.75, sy * 3.68, +0.10), 0.075, 0.12, "ty_titanium_bare", bucket="mech")

        # Flush Chamfered Dorsal Turret Deck Bezel & Flanking Avionics Cooling Louvers framing `tyv7_wyv_flush_turret_barbette`!
        b.chamfer_box((+3.15, 0.0, +2.76), (2.02, 1.82, 0.08), cut=0.38, mat="ty_armor_carbon", bucket="mech")
        for tx_lv in (+4.36, +1.94):
            b.chamfer_box((tx_lv, 0.0, +2.80), (0.36, 1.16, 0.045), cut=0.015, mat="ty_armor_carbon", bucket="mech")
            for ly in (-0.40, -0.20, 0.0, +0.20, +0.40):
                b.box((tx_lv, ly, +2.82), (0.24, 0.04, 0.02), "ty_titanium_bare", bucket="fine")

        # Aft Armored Cargo Bay Portal Collar & Tapered Aft Ramp Visor Hood (X = -6.70 -> -7.68)
        aft_out = [(-2.28, 0.14), (2.28, 0.14), (2.48, 0.86), (2.10, 2.14), (1.30, 2.80), (-1.30, 2.80), (-2.10, 2.14), (-2.48, 0.86)]
        aft_in = [(-1.58, 0.02), (1.58, 0.02), (1.58, 0.98), (1.52, 2.08), (1.02, 2.66), (-1.02, 2.66), (-1.52, 2.08), (-1.58, 0.98)]
        b.hollow_frame_extrude(aft_out, aft_in, 0.46, axis="X", center=(-6.84, 0.0, 0.0), mat="ty_int_frame_dark", bucket="heavy")
        b.loft_sections([
            [(-6.60, -1.36, 2.74), (-6.60, +1.36, 2.74), (-6.60, +1.22, 2.92), (-6.60, -1.22, 2.92)],
            [(-7.68, -1.20, 2.64), (-7.68, +1.20, 2.64), (-7.68, +1.08, 2.80), (-7.68, -1.08, 2.80)],
        ], mat="ty_hull_slate", bucket="plate")
        for fy in (-0.78, 0.0, +0.78):
            b.box((-7.40, fy, 2.64), (0.14, 0.34, 0.07), "ty_hull_gunmetal", bucket="mech")
            b.box((-7.44, fy, 2.60), (0.06, 0.26, 0.026), "ty_emi_warm", bucket="raw")

    # -----------------------------------------------------------------------
    # 2. SCULPTED TWIN NACELLES, SWEPT ARROW WINGS & CANTED STEALTH TAILS
    # -----------------------------------------------------------------------
    def _build_wyvern_v7_nacelles_wings_and_tails(b: ShipKitBuilder) -> None:
        """Sculpts cohesive engine nacelles, clean swept military arrow wings & canted fins."""
        for sy in (-1.0, 1.0):
            ny = sy * 4.05

            def _nac_ring(x: float, ry_in: float, ry_out: float, z_bot: float, z_top: float, ch_t: float = 0.22, ch_b: float = 0.26):
                yi = ny - sy * ry_in
                yo = ny + sy * ry_out
                pts = [
                    (x, yi + sy * ch_b, z_bot),
                    (x, yo - sy * ch_b, z_bot),
                    (x, yo, z_bot + ch_b * 1.15),
                    (x, yo, z_top - ch_t * 1.25),
                    (x, yo - sy * ch_t, z_top),
                    (x, yi + sy * ch_t, z_top),
                    (x, yi, z_top - ch_t * 1.25),
                    (x, yi, z_bot + ch_b * 1.15),
                ]
                return pts if sy > 0 else list(reversed(pts))

            # Main sculpted nacelle fuselage housing (seamlessly joined forward into bespoke cheek intake
            # at X=+2.68 and aft into bespoke articulated clamshell 2D vector shroud at X=-8.52!)
            nac_secs = [
                _nac_ring(+2.25, 0.68, 0.72, 0.80, 2.22, 0.20, 0.22),
                _nac_ring(+0.85, 0.82, 0.86, 0.66, 2.38, 0.22, 0.24),
                _nac_ring(-1.80, 0.84, 0.88, 0.62, 2.40, 0.24, 0.26),
                _nac_ring(-6.00, 0.84, 0.88, 0.64, 2.40, 0.24, 0.26),
                _nac_ring(-7.65, 0.82, 0.84, 0.72, 2.32, 0.22, 0.24),
            ]
            b.loft_sections(nac_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=False)

            # Forward Swept Wing-Root Shoulder Blend Bridge (X = +2.10 -> -1.55, blends into cheek intake!)
            fwd_br = [
                [(+2.10, sy * 2.15, 1.52), (+2.10, sy * 3.32, 1.44), (+2.10, sy * 3.32, 2.18), (+2.10, sy * 2.02, 2.42)],
                [(-1.55, sy * 2.24, 1.54), (-1.55, sy * 3.30, 1.48), (-1.55, sy * 3.30, 2.34), (-1.55, sy * 2.10, 2.52)],
            ]
            if sy < 0:
                fwd_br = [list(reversed(s)) for s in fwd_br]
            b.loft_sections(fwd_br, mat="ty_hull_slate", bucket="heavy")

            # Aft Heavy Engine Pylon & Ramp Flanking Arch (X = -4.05 -> -7.50, keeps Port Viewport 100% OPEN!)
            aft_br = [
                [(-4.05, sy * 2.16, 1.48), (-4.05, sy * 3.28, 1.42), (-4.05, sy * 3.28, 2.34), (-4.05, sy * 2.04, 2.54)],
                [(-7.50, sy * 2.05, 1.48), (-7.50, sy * 3.26, 1.42), (-7.50, sy * 3.26, 2.26), (-7.50, sy * 1.92, 2.46)],
            ]
            if sy < 0:
                aft_br = [list(reversed(s)) for s in aft_br]
            b.loft_sections(aft_br, mat="ty_hull_slate", bucket="heavy")

            # Auxiliary aft maneuvering vernier nozzle recessed inside aft pylon shoulder
            b.ring((-7.68, sy * 2.66, 1.92), 0.24, 0.16, 0.34, "ty_titanium_heatblued", segs=22, bucket="smooth",
                   rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((-7.62, sy * 2.66, 1.92), 0.155, 0.08, "ty_emi_ion_blue", segs=20, bucket="raw",
                       rot=(0.0, math.pi * 0.5, 0.0))

            # Flush dark-slate Nacelle Dorsal Armor Coamings framing the sunken `tyv7_wyv_nacelle_gill_deck`!
            b.chamfer_box((-3.55, ny - sy * 0.64, 2.41), (5.60, 0.24, 0.075), cut=0.03, mat="ty_hull_slate", bucket="plate")
            b.chamfer_box((-3.25, ny + sy * 0.66, 2.41), (5.00, 0.24, 0.075), cut=0.03, mat="ty_hull_slate", bucket="plate")
            b.chamfer_box((+0.45, ny, 2.41), (2.25, 1.32, 0.085), cut=0.05, mat="ty_hull_slate", bucket="plate")
            b.box((-3.55, ny, 2.36), (4.60, 1.02, 0.04), "ty_armor_carbon", bucket="mech")

            # Clean Outboard Nacelle Cheek Armor + Muted Polaris Steel-Blue Aft Fascia
            b.chamfer_box((-3.15, ny + sy * 0.89, 1.56), (5.60, 0.075, 0.78), cut=0.05, mat="ty_hull_ceramic_white", bucket="plate")
            b.box((-6.70, ny + sy * 0.90, 1.56), (1.35, 0.065, 0.72), "ty_hull_accent_amber", bucket="plate")
            b.stencil_quad((-6.75, ny + sy * 0.955, 1.58), 0.88, 0.22, region="danger_exhaust", facing="+Y" if sy > 0 else "-Y")
            b.stencil_quad((+0.45, ny, 2.458), 0.92, 0.22, region="no_step", facing="+Z")

            # Canted 32-deg Swept Twin Stealth Vertical Stabilizer Fins (outboard nacelle shoulder)
            def _vtail_sec(u: float) -> list[tuple[float, float, float]]:
                z = _lerp(2.26, 4.48, u)
                yc = sy * _lerp(4.72, 5.96, u)
                x_le = _lerp(-5.35, -8.80, u)
                x_te = _lerp(-8.55, -10.35, u)
                ht = _lerp(0.145, 0.045, u)
                pts = [
                    (x_le, yc, z),
                    (_lerp(x_le, x_te, 0.26), yc + sy * ht, z),
                    (_lerp(x_le, x_te, 0.78), yc + sy * ht * 0.82, z),
                    (x_te, yc, z),
                    (_lerp(x_le, x_te, 0.78), yc - sy * ht * 0.82, z),
                    (_lerp(x_le, x_te, 0.26), yc - sy * ht, z),
                ]
                return pts if sy > 0 else list(reversed(pts))

            b.loft_sections([_vtail_sec(0.0), _vtail_sec(0.24)], mat="ty_hull_gunmetal", bucket="plate")
            b.loft_sections([_vtail_sec(0.24), _vtail_sec(0.76)], mat="ty_hull_slate", bucket="plate")
            b.loft_sections([_vtail_sec(0.76), _vtail_sec(1.00)], mat="ty_hull_accent_amber", bucket="plate")
            b.beam((-5.38, sy * 4.72, 2.28), (-8.80, sy * 5.96, 4.46), 0.092, 0.125, "ty_titanium_bare", bucket="mech")

            # Swept Arrow-Gull Outer Wings — CLEAN READABLE MILITARY ARMOR REST AREAS!
            def _wsec(y_abs: float, x_le: float, x_te: float, z_mid: float, thick: float):
                ch = x_le - x_te
                pts = [
                    (x_le, sy * y_abs, z_mid),
                    (x_le - ch * 0.24, sy * y_abs, z_mid + thick * 0.50),
                    (x_le - ch * 0.74, sy * y_abs, z_mid + thick * 0.44),
                    (x_te, sy * y_abs, z_mid + thick * 0.08),
                    (x_te, sy * y_abs, z_mid - thick * 0.08),
                    (x_le - ch * 0.74, sy * y_abs, z_mid - thick * 0.42),
                    (x_le - ch * 0.24, sy * y_abs, z_mid - thick * 0.46),
                ]
                return pts if sy > 0 else list(reversed(pts))

            b.loft_sections([
                _wsec(4.75, +1.95, -5.45, +1.56, 0.62),
                _wsec(7.45, -0.45, -6.15, +1.22, 0.42),
                _wsec(10.35, -3.25, -6.95, +0.80, 0.22),
            ], mat="ty_hull_gunmetal", bucket="heavy")

            # Chord-Conformed Stepped Layered Wing Armor Skins (2.5-4.5 cm shadow bevel steps, ZERO random boxes!)
            def _wing_skin(y0: float, y1: float, f_le: float, f_te: float, mat_p: str, lift: float = 0.042):
                po, pi = [], []
                for ya in (y0, y1):
                    xle, xte, zm, th = _wing_z_and_thick(ya)
                    ch = xle - xte
                    xa, xb = xle - ch * f_le, xle - ch * f_te
                    zt = zm + th * 0.49
                    ri = [(xa, sy * ya, zt + 0.005), (xb, sy * ya, zt + 0.005)]
                    ro = [(xa, sy * ya, zt + lift), (xb, sy * ya, zt + lift * 0.90)]
                    if sy < 0:
                        ri.reverse()
                        ro.reverse()
                    pi.append(ri)
                    po.append(ro)
                _add_thick_ribbon(b, po, pi, mat=mat_p, bucket="plate")

            _wing_skin(4.92, 7.22, 0.16, 0.72, "ty_hull_ceramic_white", lift=0.044)
            _wing_skin(7.42, 9.28, 0.18, 0.72, "ty_hull_slate", lift=0.038)
            _wing_skin(9.40, 10.22, 0.18, 0.70, "ty_hull_accent_amber", lift=0.032)
            _wing_skin(5.10, 9.10, 0.04, 0.14, "ty_hull_slate", lift=0.028)

            # Brushed-Titanium Razor Leading-Edge Chine along full swept wing
            b.beam((+1.94, sy * 4.76, 1.54), (-0.45, sy * 7.45, 1.20), 0.105, 0.135, "ty_titanium_bare", bucket="mech")
            b.beam((-0.45, sy * 7.45, 1.20), (-3.25, sy * 10.35, 0.78), 0.085, 0.110, "ty_titanium_bare", bucket="mech")

            # Articulated Trailing-Edge Flaps (paired seamlessly w/ our bespoke aerodynamic flap canoes!)
            b.loft_sections([
                _wsec(5.25, -5.56, -6.12, 1.48, 0.22),
                _wsec(9.85, -6.82, -7.36, 0.86, 0.12),
            ], mat="ty_hull_slate", bucket="mech")

            # Sculpted Split Arrow Wingtip Blades + Hooded Jewel Nav Slit (Red Port / Green Stbd)
            b.loft_sections([
                _wsec(10.30, -3.22, -6.94, 0.80, 0.22),
                _wsec(10.68, -3.65, -7.20, 0.88, 0.15),
                _wsec(10.98, -4.35, -7.55, 1.62, 0.07),
            ], mat="ty_hull_gunmetal", bucket="plate")
            b.loft_sections([
                _wsec(10.32, -3.32, -6.90, 0.78, 0.16),
                _wsec(10.76, -3.95, -7.24, 0.24, 0.06),
            ], mat="ty_hull_slate", bucket="plate")
            b.chamfer_box((-4.60, sy * 10.58, 1.02), (0.64, 0.14, 0.08), cut=0.02, mat="ty_int_frame_dark", bucket="mech")
            b.box((-4.56, sy * 10.64, 1.02), (0.42, 0.04, 0.036), "ty_emi_red" if sy > 0 else "ty_emi_green", bucket="raw")

    # -----------------------------------------------------------------------
    # 3. OPEN REAR HYDRAULIC RAMP, LANDING GEAR WELLS & PRESERVED INTERIOR SHELL
    # -----------------------------------------------------------------------
    def _build_wyvern_v7_ramp_geometry(b: ShipKitBuilder) -> None:
        x_h, z_h = -6.78, 0.00
        x_g, z_g = -11.12, -GEAR_M
        dx, dz = x_g - x_h, z_g - z_h
        ramp_len = math.hypot(dx, dz)
        ramp_pitch = math.atan2(-dz, -dx)

        b.push_tr(((x_h + x_g) * 0.5, 0.0, (z_h + z_g) * 0.5), (0.0, -ramp_pitch, 0.0))
        b.chamfer_box((0.0, 0.0, -0.065), (ramp_len, 2.38, 0.13), cut=0.03, mat="ty_hull_gunmetal", bucket="heavy")
        for ti in range(9):
            tx = -ramp_len * 0.44 + ti * (ramp_len * 0.88 / 8.0)
            b.box((tx, 0.0, 0.006), (0.34, 2.02, 0.016), "ty_floor_deck_tile", bucket="plate")
            b.box((tx, 0.0, 0.015), (0.045, 1.94, 0.008), "ty_titanium_bare", bucket="fine")
        for sy in (-1.0, 1.0):
            b.chamfer_box((0.0, sy * 1.12, 0.042), (ramp_len, 0.14, 0.12), cut=0.02, mat="ty_int_frame_dark", bucket="mech")
            b.box((0.0, sy * 1.01, 0.010), (ramp_len - 0.16, 0.055, 0.012), "ty_hazard_yellow", bucket="fine")
            b.box((0.0, sy * 1.06, 0.088), (ramp_len - 0.30, 0.018, 0.018), "ty_emi_amber", bucket="raw")
        b.box((-ramp_len * 0.5 - 0.14, 0.0, -0.026), (0.32, 2.34, 0.048), "ty_titanium_bare", bucket="mech",
              rot=(0.0, +ramp_pitch * 0.65, 0.0))
        b.pop_xform()

    def _build_wyvern_v7_ramp_gear_and_interior_shell(
        b: ShipKitBuilder,
        *,
        include_moving_parts: bool = True,
    ) -> None:
        if include_moving_parts:
            _build_wyvern_v7_ramp_geometry(b)

        for sy in (-1.0, 1.0):
            p_top = (-6.82, sy * 1.24, 1.96)
            p_bot = (-8.55, sy * 1.16, -0.48)
            b.clevis_yoke(p_top, rot=(0.0, math.pi * 0.65, 0.0), width=0.20, depth=0.20, pin_r=0.036)
            if include_moving_parts:
                b.hydraulic_piston(p_top, p_bot, barrel_r=0.068, barrel_frac=0.56,
                                   barrel_mat="ty_hull_gunmetal", collar_mat="ty_titanium_bare")

        # Recessed landing gear wells (wells stay in static hull; hinged doors partition when split_parts=True)
        b.chamfer_box((+7.45, 0.0, -0.38), (1.35, 0.92, 0.18), cut=0.03, mat="ty_armor_carbon", bucket="mech")
        for sy in (-1.0, 1.0):
            if include_moving_parts:
                b.chamfer_box((+7.45, sy * 0.54, -0.56), (1.18, 0.05, 0.34), cut=0.015, mat="ty_hull_gunmetal", bucket="plate",
                              rot=(sy * math.radians(32.0), 0.0, 0.0))
            b.chamfer_box((-2.20, sy * 3.15, -0.34), (1.92, 1.18, 0.24), cut=0.04, mat="ty_armor_carbon", bucket="heavy")
            if include_moving_parts:
                for s_door in (-1.0, 1.0):
                    b.chamfer_box((-2.20, sy * 3.15 + s_door * 0.60, -0.62), (1.68, 0.065, 0.54), cut=0.02,
                                  mat="ty_hull_slate", bucket="plate", rot=(s_door * math.radians(-16.0), 0.0, 0.0))

    def _build_wyvern_v7_split_airframe_parts(
        partitioner: V7PartPartitioner,
        wyv_mats: dict[str, bpy.types.Material],
    ) -> None:
        """Builds Wyvern V7 moving ramp, telescopic pistons, and 6 gear bay doors in dedicated buckets."""
        uv_proj = lambda mesh_data: project_herringbone_torus_uvs(mesh_data, uv_per_meter=0.50, cylindrical_wrap=False)

        rb = ShipKitBuilder("wyvern_v7_ramp_main", slots=TY_SLOTS)
        _build_wyvern_v7_ramp_geometry(rb)
        partitioner.add_builder("ramp_main", rb, wyv_mats, uv_proj_fn=uv_proj)

        for sy, pname in ((+1.0, "ramp_piston_port"), (-1.0, "ramp_piston_stbd")):
            p_top = (-6.82, sy * 1.24, 1.96)
            p_bot = (-8.55, sy * 1.16, -0.48)
            plen = piston_length_m(p_top, p_bot)
            pb = ShipKitBuilder(f"wyvern_v7_{pname}", slots=TY_SLOTS)
            pb.hydraulic_piston((0.0, 0.0, 0.0), (plen, 0.0, 0.0), barrel_r=0.068, barrel_frac=0.56,
                                barrel_mat="ty_hull_gunmetal", collar_mat="ty_titanium_bare")
            partitioner.add_builder(pname, pb, wyv_mats)

        for sy, dname in ((+1.0, "gear_nose_door_port"), (-1.0, "gear_nose_door_stbd")):
            db = ShipKitBuilder(f"wyvern_v7_{dname}", slots=TY_SLOTS)
            db.chamfer_box((+7.45, sy * 0.54, -0.56), (1.18, 0.05, 0.34), cut=0.015, mat="ty_hull_gunmetal", bucket="plate",
                           rot=(sy * math.radians(32.0), 0.0, 0.0))
            partitioner.add_builder(dname, db, wyv_mats, uv_proj_fn=uv_proj)

        for sy, side_tag in ((+1.0, "port"), (-1.0, "stbd")):
            for s_door, leaf_tag in ((-sy, "in"), (+sy, "out")):
                dname = f"gear_{side_tag}_door_{leaf_tag}"
                db = ShipKitBuilder(f"wyvern_v7_{dname}", slots=TY_SLOTS)
                db.chamfer_box((-2.20, sy * 3.15 + s_door * 0.60, -0.62), (1.68, 0.065, 0.54), cut=0.02,
                               mat="ty_hull_slate", bucket="plate", rot=(s_door * math.radians(-16.0), 0.0, 0.0))
                partitioner.add_builder(dname, db, wyv_mats, uv_proj_fn=uv_proj)

    def _build_wyvern_v7_missiles_and_interior_shell(b: ShipKitBuilder) -> None:

        # Low-Vis Underwing Tactical Missiles
        for sy in (-1.0, 1.0):
            for mx, my, mz in ((-3.35, sy * 6.95, 0.82), (-4.45, sy * 8.65, 0.54)):
                b.cylinder((mx, my, mz), 0.084, 2.10, "ty_hull_ceramic_white", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
                b.lathe([(0.004, 0.32), (0.044, 0.20), (0.084, 0.0)], center=(mx + 1.05, my, mz), segs=20,
                        mat="ty_armor_carbon", bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0), closed=False)
                b.ring((mx + 0.68, my, mz), 0.088, 0.082, 0.13, "ty_hull_accent_amber", segs=20, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
                b.ring((mx + 0.10, my, mz), 0.088, 0.082, 0.10, "ty_hull_slate", segs=20, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
                b.cylinder((mx - 1.08, my, mz), 0.068, 0.12, "ty_titanium_heatblued", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
                for fi in range(4):
                    fa = fi * math.pi * 0.5 + math.pi * 0.25
                    b.push_tr((mx - 0.78, my, mz), (fa, 0.0, 0.0))
                    b.box((0.0, 0.13, 0.0), (0.32, 0.15, 0.015), "ty_hull_gunmetal", bucket="fine")
                    b.pop_xform()

        # Preserved Walkable Interior Shell & Flush Starboard Engine-Drive Access Panel
        b.box((+6.85, 0.0, -0.07), (4.10, 2.50, 0.14), "ty_floor_deck_tile", bucket="heavy")
        b.box((+6.10, 0.0, 0.002), (2.20, 0.76, 0.008), "ty_hull_gunmetal", bucket="fine")
        for sy in (-0.36, 0.36):
            b.box((+6.10, sy, 0.004), (2.10, 0.022, 0.008), "ty_emi_cyan", bucket="raw")
        b.chamfer_box((+6.25, +0.82, 0.44), (0.58, 0.44, 0.88), cut=0.03, mat="ty_int_frame_dark", bucket="heavy")
        b.mfd_quad((+5.96, +0.82, 0.74), 0.34, 0.22, tile="tactical_radar", facing="-X", tilt_x=0.22)

        b.box((+1.95, +1.48, 1.95), (4.86, 0.56, 0.18), "ty_int_frame_dark", bucket="heavy")
        b.box((+1.95, -1.48, 1.95), (4.86, 0.56, 0.18), "ty_int_frame_dark", bucket="heavy")
        b.box((-2.55, -1.48, 1.95), (3.76, 0.56, 0.18), "ty_int_frame_dark", bucket="heavy")
        b.box((+1.95, +1.80, 0.96), (4.90, 0.06, 1.94), "ty_armor_carbon", bucket="heavy")
        b.box((+1.95, -1.80, 0.96), (4.90, 0.06, 1.94), "ty_armor_carbon", bucket="heavy")
        b.box((-2.55, -1.80, 0.96), (3.80, 0.06, 1.94), "ty_armor_carbon", bucket="heavy")
        b.box((+1.95, +1.50, -0.07), (4.86, 0.66, 0.14), "ty_floor_deck_tile", bucket="heavy")
        b.box((+1.95, -1.50, -0.07), (4.86, 0.66, 0.14), "ty_floor_deck_tile", bucket="heavy")
        b.box((-2.80, -1.46, -0.07), (4.16, 0.72, 0.14), "ty_floor_deck_tile", bucket="heavy")
        b.box((-2.80, +1.46, -0.07), (4.16, 0.72, 0.14), "ty_floor_deck_tile", bucket="heavy")

        # Fuel cell & flush Drive Access Panel
        b.chamfer_box((-0.96, -1.52, 0.94), (0.72, 0.52, 1.88), cut=0.04, mat="ty_int_frame_dark", bucket="heavy")
        for fz in (0.48, 0.94, 1.40):
            b.cylinder((-0.96, -1.50, fz), 0.14, 0.52, "ty_pipe_fuel_red", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((-0.96, -1.50, fz), 0.155, 0.135, 0.04, "ty_titanium_bare", segs=20, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.valve_handwheel((-0.96, -1.24, 1.05), radius=0.105, mat="ty_hull_accent_crimson", stem_mat="ty_brass_fitting",
                          rot=(-math.pi * 0.5, 0.0, 0.0))

        b.chamfer_box((+0.52, -1.54, 0.94), (1.56, 0.50, 1.88), cut=0.04, mat="ty_int_frame_dark", bucket="heavy")
        b.chamfer_box((+0.52, -1.32, 0.56), (1.38, 0.20, 0.74), cut=0.02, mat="ty_hull_gunmetal", bucket="plate")
        b.box((+0.52, -1.28, 1.38), (0.86, 0.10, 0.36), "ty_hull_gunmetal", bucket="mech")
        b.mfd_quad((+0.52, -1.225, 1.38), 0.76, 0.28, tile="engine_manifold", facing="+Y")
        b.stencil_quad((+0.52, -1.225, 1.74), 0.88, 0.16, region="engine_room", facing="+Y")
        b.valve_handwheel((+0.08, -1.22, 0.86), radius=0.115, mat="ty_hull_accent_crimson", stem_mat="ty_brass_fitting",
                          rot=(-math.pi * 0.5, 0.0, 0.0))
        b.valve_handwheel((+0.96, -1.22, 0.86), radius=0.115, mat="ty_pipe_coolant_cyan", stem_mat="ty_brass_fitting",
                          rot=(-math.pi * 0.5, 0.0, 0.0))
        b.toggle_switch_bank((+0.52, -1.22, 0.96), cols=5, rows=2, rot=(0.0, 0.0, math.pi))
        for gx, gmat in ((+0.30, "ty_emi_amber"), (+0.45, "ty_emi_cyan"), (+0.59, "ty_emi_cyan"), (+0.74, "ty_emi_amber")):
            b.pressure_gauge((gx, -1.22, 0.72), radius=0.046, glow_mat=gmat, rot=(-math.pi * 0.5, 0.0, 0.0))
        for pz, pmat in ((0.22, "ty_pipe_power_amber"), (0.34, "ty_pipe_coolant_cyan"), (0.46, "ty_pipe_fuel_red")):
            b.tube((-0.18, -1.28, pz), (+1.22, -1.28, pz), 0.032, pmat, segs=14)
        for cx in (-0.42, +0.78, +1.98, +3.18):
            b.tube((cx - 0.025, +1.25, 0.0), (cx - 0.025, +1.25, 2.06), 0.024, "ty_pipe_power_amber", segs=12)
            b.tube((cx + 0.025, +1.25, 0.0), (cx + 0.025, +1.25, 2.06), 0.022, "ty_pipe_coolant_cyan", segs=12)

    # -----------------------------------------------------------------------
    # 4. WALKABLE COLLISION PROXY MESH (`wyvern_v7_c.glb`)
    # -----------------------------------------------------------------------
    def _build_wyvern_v7_ramp_collision_mesh(wyv_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        """Walkable moving collision proxy for Wyvern V7's articulated rear ramp (`wyvern_v7_ramp_main_c.glb`)."""
        cb = ShipKitBuilder("wyvern_v7_ramp_main_collision", slots=TY_SLOTS)
        ramp_len = math.hypot(4.34, GEAR_M)
        ramp_pitch = math.atan2(GEAR_M, 4.34)
        cb.box((-8.95, 0.0, -GEAR_M * 0.5 - 0.06), (ramp_len, 2.40, 0.16), "ty_armor_carbon", bucket="raw",
               rot=(0.0, -ramp_pitch, 0.0))
        return cb.finish(wyv_mats)

    def _build_wyvern_v7_collision_mesh(
        wyv_mats: dict[str, bpy.types.Material],
        *,
        include_moving_parts: bool = True,
    ) -> bpy.types.Object:
        """Watertight walkable interior + exterior collision proxy (`wyvern_v7_c.glb`)."""
        cb = ShipKitBuilder("wyvern_v7_collision", slots=TY_SLOTS)
        # Walkable interior floor (+ static rear cargo ramp only when monolithic)
        cb.box((+0.70, 0.0, -0.15), (15.4, 3.20, 0.30), "ty_armor_carbon", bucket="raw")
        if include_moving_parts:
            ramp_len = math.hypot(4.34, GEAR_M)
            ramp_pitch = math.atan2(GEAR_M, 4.34)
            cb.box((-8.95, 0.0, -GEAR_M * 0.5 - 0.06), (ramp_len, 2.40, 0.16), "ty_armor_carbon", bucket="raw",
                   rot=(0.0, -ramp_pitch, 0.0))
        # Dorsal roof cap & nose arrowhead beak
        cb.box((-0.90, 0.0, +2.86), (12.2, 3.80, 0.34), "ty_armor_carbon", bucket="raw")
        cb.box((+11.40, 0.0, +0.28), (5.00, 2.20, 0.90), "ty_armor_carbon", bucket="raw")
        # Outer hull walls leaving walkable interior corridor Y in [-1.25, +1.25] 100% open!
        for sy in (-1.0, +1.0):
            cb.box((-0.90, sy * 2.10, +1.25), (12.4, 1.50, 2.80), "ty_armor_carbon", bucket="raw")
            # Twin nacelles + swept arrow wings + canted vertical fins
            cb.box((-3.30, sy * 4.05, +1.52), (12.0, 1.78, 1.82), "ty_armor_carbon", bucket="raw")
            cb.box((-2.70, sy * 7.55, +1.20), (7.60, 5.80, 0.64), "ty_armor_carbon", bucket="raw")
            cb.box((-7.65, sy * 5.35, +3.35), (3.80, 0.45, 2.30), "ty_armor_carbon", bucket="raw", rot=(sy * -0.56, 0.0, 0.0))
        # Flush bulkhead partitions with open 1.5m x 2.2m doorways
        for bx in (-0.76, +4.72):
            for sy in (-1.0, +1.0):
                cb.box((bx, sy * 1.18, +1.28), (0.24, 0.86, 2.56), "ty_armor_carbon", bucket="raw")
            cb.box((bx, 0.0, +2.42), (0.24, 1.55, 0.34), "ty_armor_carbon", bucket="raw")
        # Landing gear columns grounded at -GEAR_M (omitted when split_parts=True -> ZERO ghost collision!)
        if include_moving_parts:
            for gx, gy in ((+7.45, 0.0), (-2.20, +3.15), (-2.20, -3.15)):
                cb.box((gx, gy, -GEAR_M * 0.5 - 0.15), (0.85, 0.85, GEAR_M - 0.30), "ty_armor_carbon", bucket="raw")
        return cb.finish(wyv_mats)

    # -----------------------------------------------------------------------
    # 5. KIT CACHES & MASTER ASSEMBLY
    # -----------------------------------------------------------------------
    def _get_ty_mesh(part_id: str, mats: dict[str, bpy.types.Material], cache: dict[str, bpy.types.Mesh]) -> bpy.types.Mesh:
        key = f"wyv7_ty__{part_id}"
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

    def _get_airlock_trimmed(mats: dict[str, bpy.types.Material], cache: dict[str, bpy.types.Mesh]) -> bpy.types.Mesh:
        key = "wyv7_ty__ty_int_airlock_ramp_bay_4m__trimmed"
        if key in cache:
            return cache[key]
        src = _get_ty_mesh("ty_int_airlock_ramp_bay_4m", mats, cache)
        mesh = src.copy()
        mesh.name = key
        bm = bmesh.new()
        bm.from_mesh(mesh)
        to_del = [f for f in bm.faces if f.calc_center_median().x > 0.22]
        if to_del:
            bmesh.ops.delete(bm, geom=to_del, context="FACES")
        bm.to_mesh(mesh)
        bm.free()
        mesh.use_fake_user = True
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

    def build_wyvern_v7_scene(
        scene: bpy.types.Scene,
        kit_cache: dict[str, bpy.types.Mesh] | None = None,
        export_glb: bool = True,
        export_kit: bool = False,
        out_dir: str = WYVERN_V7_OUT_DIR,
        split_parts: bool = False,
    ) -> tuple[list[bpy.types.Object], dict[str, Any]]:
        """Assembles Wyvern V7 (hand-sculpted multi-plate exterior + 8 bespoke tyv7_wyv_* assemblies)."""
        os.makedirs(out_dir, exist_ok=True)
        wyv_mats, kit_mats = build_wyvern_v7_materials(out_dir)
        if kit_cache is None:
            kit_cache = {}

        if export_kit:
            _man, exported_meshes = build_and_export_v7_bespoke_kit(
                out_dir=TESSEL_V7_EXT_OUT_DIR, mats=kit_mats, keep_meshes=True
            )
            kit_cache.update(exported_meshes)

        objs: list[bpy.types.Object] = []
        used_ty_parts: set[str] = set()
        partitioner = V7PartPartitioner(SHIP_ID, out_dir, build_wyvern_v7_articulation_plan()) if split_parts else None

        # 1. Sculpted Multi-Plate Airframe w/ 4K Herringbone-Torus UV Projection
        b = ShipKitBuilder("wyvern_v7_airframe", slots=TY_SLOTS)
        _build_wyvern_v7_fuselage(b)
        _build_wyvern_v7_nacelles_wings_and_tails(b)
        _build_wyvern_v7_ramp_gear_and_interior_shell(b, include_moving_parts=not split_parts)
        _build_wyvern_v7_missiles_and_interior_shell(b)
        airframe_obj = b.finish(wyv_mats)
        project_herringbone_torus_uvs(airframe_obj.data, uv_per_meter=0.50, cylindrical_wrap=False)
        objs.append(airframe_obj)
        if partitioner is not None:
            _build_wyvern_v7_split_airframe_parts(partitioner, wyv_mats)

        # 2. Place All 17 Hull-Conformed Bespoke `tyv7_wyv_*` Exterior Sub-Assemblies (ZERO generic stamps!)
        for spec in WYVERN_V7_BESPOKE_PLACEMENTS:
            if split_parts and spec["part_id"] == "tyv7_wyv_flush_turret_barbette":
                # Guard static dorsal turret cupola/barrels when split_parts=True so articulated
                # `SM_wyvern_v7_turret_dorsal_remote_{base,guns}` mounts cleanly at (+3.15, 0, +2.78) without clipping.
                continue
            mesh = get_bespoke_part_mesh(spec["part_id"], kit_mats, kit_cache, prefix="tyv7")
            ob = _spawn(
                scene, mesh, f"wyv7_bespoke_{spec['name']}",
                tuple(spec["pos"]), tuple(spec["rot_deg"]), tuple(spec["scale"]),
            )
            objs.append(ob)

        def place_ty(pid: str, name: str, pos, rot_deg=(0.0, 0.0, 0.0), scale=1.0, bucket: str | None = None):
            if pid != "__airlock_trimmed__":
                used_ty_parts.add(pid)
            mesh = _get_airlock_trimmed(wyv_mats, kit_cache) if pid == "__airlock_trimmed__" else _get_ty_mesh(pid, wyv_mats, kit_cache)
            ob = _spawn(scene, mesh, f"wyv7_{name}", pos, rot_deg, scale)
            if partitioner is not None and bucket is not None:
                partitioner.add_object(bucket, ob)
            else:
                objs.append(ob)
            return ob

        # 3. Core Undercarriage & Underwing Pylons
        place_ty("ty_ext_wing_weapon_pylon", "pylon_in_port",  (-3.35, +6.95, +0.94), (0, 0, 0), 0.86)
        place_ty("ty_ext_wing_weapon_pylon", "pylon_in_stbd",  (-3.35, -6.95, +0.94), (0, 0, 0), 0.86)
        place_ty("ty_ext_wing_weapon_pylon", "pylon_out_port", (-4.45, +8.65, +0.66), (0, 0, 0), 0.78)
        place_ty("ty_ext_wing_weapon_pylon", "pylon_out_stbd", (-4.45, -8.65, +0.66), (0, 0, 0), 0.78)
        place_ty("ty_ext_landing_gear_strut", "gear_nose", (+7.45,  0.00, -GEAR_M), (0, 0, 90), 0.76, bucket="gear_nose")
        place_ty("ty_ext_landing_gear_strut", "gear_port", (-2.20, +3.15, -GEAR_M), (0, 0, 90), 0.86, bucket="gear_port")
        place_ty("ty_ext_landing_gear_strut", "gear_stbd", (-2.20, -3.15, -GEAR_M), (0, 0, 90), 0.86, bucket="gear_stbd")

        # 4. 100% Preserved Compact Walkable Courier Interior (Deck Z = 0.00 m!)
        place_ty("__airlock_trimmed__", "airlock_bay", (-6.80, 0.0, 0.0), (0, 0, 180), (1.0, 0.84, 0.90))
        place_ty("ty_sys_conduit_junction_box",   "jbox_airlock_p", (-5.55, +1.18, 0.92), (0, 0, 0),   0.86)
        place_ty("ty_sys_conduit_junction_box",   "jbox_airlock_s", (-5.55, -1.18, 0.92), (0, 0, 180), 0.86)
        place_ty("ty_sys_cargo_mag_grid_2m",  "cargo_grid_aft", (-3.80, 0.0, 0.0))
        place_ty("ty_sys_cargo_mag_grid_2m",  "cargo_grid_fwd", (-1.80, 0.0, 0.0))
        place_ty("ty_int_ceiling_rib_duct_2m", "ceil_cargo_aft", (-3.80, 0.0, 0.0))
        place_ty("ty_int_ceiling_rib_duct_2m", "ceil_cargo_fwd", (-1.80, 0.0, 0.0))
        place_ty("ty_int_wall_ribbed_2m", "wall_cargo_p1", (-4.40, +1.20, 0.0), (0, 0, 0), (0.60, 1.0, 1.0))
        place_ty("ty_int_wall_window_2m", "wall_cargo_vp", (-2.80, +1.20, 0.0))
        place_ty("ty_int_wall_ribbed_2m", "wall_cargo_p2", (-1.20, +1.20, 0.0), (0, 0, 0), (0.60, 1.0, 1.0))
        place_ty("ty_sys_capacitor_bank_bay", "bay_capacitor", (-3.85, -1.50, 0.0), (0, 0, 180), 0.98)
        place_ty("ty_sys_jump_drive_core",    "bay_jump_drive", (-2.25, -1.42, 0.0), (0, 0, 180), 0.82)
        place_ty("ty_sys_conduit_power_run_2m",   "cond_cargo_pwr", (-3.20, -1.24, 2.02), (0, 0, 180))
        place_ty("ty_sys_conduit_coolant_run_2m", "cond_cargo_clr", (-1.40, -1.24, 2.02), (0, 0, 180))
        place_ty("ty_sys_conduit_junction_box",   "jbox_cargo",     (-1.26, +1.18, 0.86), (0, 0, 0), 0.92)

        place_ty("ty_int_bulkhead_door_frame_2m", "bulkhead_mid", (-0.76, 0.0, 0.0))
        place_ty("ty_int_floor_grate_conduit_2m", "floor_eng_1", (+0.45, 0.0, 0.0))
        place_ty("ty_int_floor_grate_conduit_2m", "floor_eng_2", (+2.45, 0.0, 0.0))
        place_ty("ty_int_floor_corridor_solid_2m","floor_eng_3", (+4.00, 0.0, 0.0), (0, 0, 0), (0.65, 1.0, 1.0))
        place_ty("ty_int_ceiling_rib_duct_2m", "ceil_eng_1", (+0.45, 0.0, 0.0))
        place_ty("ty_int_ceiling_rib_duct_2m", "ceil_eng_2", (+2.45, 0.0, 0.0))
        place_ty("ty_int_ceiling_rib_duct_2m", "ceil_eng_3", (+4.00, 0.0, 0.0), (0, 0, 0), (0.65, 1.0, 1.0))

        place_ty("ty_sys_power_plant_bay",      "bay_power_plant", (+0.18, +1.50, 0.0), (0, 0, 0), 0.98)
        place_ty("ty_sys_shield_generator_bay", "bay_shield",      (+1.38, +1.50, 0.0), (0, 0, 0), 0.98)
        place_ty("ty_sys_cooler_unit_bay",      "bay_cooler",      (+2.58, +1.50, 0.0), (0, 0, 0), 0.98)
        place_ty("ty_sys_avionics_blade_rack",  "bay_avionics",    (+3.78, +1.50, 0.0), (0, 0, 0), 0.98)
        place_ty("ty_sys_conduit_power_run_2m",   "cond_eng_p1", (+0.85, +1.24, 2.02))
        place_ty("ty_sys_conduit_coolant_run_2m", "cond_eng_p2", (+2.85, +1.24, 2.02))

        place_ty("ty_int_bunk_module_2m",       "crew_bunk_1",      (+2.55, -1.50, 0.0), (0, 0, 180), 1.00)
        place_ty("ty_sys_life_support_unit",    "bay_life_support", (+3.96, -1.50, 0.0), (0, 0, 180), 0.94)
        place_ty("ty_sys_conduit_power_run_2m",   "cond_eng_s1", (+0.85, -1.24, 2.02), (0, 0, 180))
        place_ty("ty_sys_conduit_coolant_run_2m", "cond_eng_s2", (+2.85, -1.24, 2.02), (0, 0, 180))
        place_ty("ty_sys_conduit_junction_box",   "jbox_eng",    (+1.48, -1.18, 0.92), (0, 0, 180), 0.84)

        place_ty("ty_int_bulkhead_door_frame_2m", "bulkhead_cockpit", (+4.72, 0.0, 0.0), (0, 0, 0), (1.0, 0.92, 0.94))
        place_ty("ty_cockpit_pilot_seat",         "pilot_seat",      PILOT_SEAT_POS,     (0, 0, -90), 1.00)
        place_ty("ty_cockpit_hotas_and_throttle", "pilot_hotas",     (+7.02, 0.0, 0.0),  (0, 0, -90), 1.00)
        place_ty("ty_cockpit_mfd_console_wrap",   "pilot_mfd_wrap",  (+7.62, 0.0, -0.04),(0, 0, -90), 0.92)
        place_ty("ty_cockpit_overhead_breakers",  "pilot_overhead",  (+6.40, 0.0, +2.06),(0, 0, -90), 0.66)
        place_ty("ty_cockpit_pilot_seat",         "copilot_seat",    (+5.55, +0.76, 0.0),(0, 0, -90), 1.00)
        place_ty("ty_cockpit_mfd_console_wrap",   "copilot_mfd",     (+6.12, +0.78, -0.08),(0, 0, -96), (0.72, 0.72, 0.76))

        # 5. Strict Zero-Clearcoat & 3D BVH Pilot Sightline Audits (>= 95% clear, 100% center cone!)
        audit_objs = objs + (partitioner.all_part_objects() if partitioner is not None else [])
        bpy.context.view_layer.update()
        cc_audit = enforce_and_audit_zero_clearcoat_objs(audit_objs)
        sight_audit = audit_cockpit_sightline(audit_objs, PILOT_EYE_POS, yaw_range_deg=(-24.0, +24.0), pitch_range_deg=(-6.0, +14.0))

        if not cc_audit["zero_clearcoat_pass"]:
            raise RuntimeError(f"Wyvern V7 clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")
        if not sight_audit["center_cone_clear"] or float(sight_audit["clear_pct"]) < 95.0:
            raise RuntimeError(
                f"Wyvern V7 pilot BVH sightline FAILED: clear_pct={sight_audit['clear_pct']}% "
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

        glb_path = os.path.join(out_dir, "wyvern_v7_hull_static.glb" if split_parts else "wyvern_v7.glb")
        col_glb_path = os.path.join(out_dir, "wyvern_v7_c.glb")
        glb_info: dict[str, Any] = {}
        col_glb_info: dict[str, Any] = {}
        articulation_export: dict[str, Any] | None = None

        if export_glb:
            if partitioner is None:
                export_objs_glb(objs, glb_path)
                glb_info = inspect_glb_materials(glb_path)

            col_obj = _build_wyvern_v7_collision_mesh(wyv_mats, include_moving_parts=not split_parts)
            ramp_col_obj = _build_wyvern_v7_ramp_collision_mesh(wyv_mats) if partitioner is not None else None
            try:
                export_objs_glb([col_obj], col_glb_path)
                col_glb_info = inspect_glb_materials(col_glb_path)
                col_glb_info["valid_collision_mesh"] = True
                if partitioner is not None:
                    if ramp_col_obj is not None:
                        partitioner.add_collider_object("ramp_main", ramp_col_obj)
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

        report = build_wyvern_v7_report_dict(
            total_tris=total_tris,
            object_count=len(audit_objs),
            used_ty_parts=sorted(used_ty_parts),
            cc_audit=cc_audit,
            sight_audit=sight_audit,
            all_mat_names=sorted(all_mat_names),
            glb_info=glb_info,
            col_glb_info=col_glb_info,
            bmin=(bmin[0], bmin[1], bmin[2]),
            # The refit cuts this nose off at the windscreen and builds a shorter one (wyvern_prow.py).
            bmax=(min(bmax[0], 10.743), bmax[1], bmax[2]),
            articulation_export=articulation_export,
        )

        if export_glb:
            rep_path = os.path.join(out_dir, "wyvern_v7_report.json")
            with open(rep_path, "w", encoding="utf-8") as fh:
                json.dump(report, fh, indent=2)
            print(
                f"[build_wyvern_v7] EXPORTED {glb_path} + wyvern_v7_c.glb | {total_tris:,d} tris | "
                f"split_parts={split_parts} | {len(WYVERN_V7_BESPOKE_PLACEMENTS)} bespoke tyv7_wyv_* parts | "
                f"L={report['length']}m W={report['width']}m H={report['height']}m | "
                f"clearcoat_pass={cc_audit['zero_clearcoat_pass']} | "
                f"cockpit_clear={sight_audit['clear_pct']}% (center={sight_audit['center_cone_clear']})",
                flush=True,
            )

        return audit_objs, report

    # -----------------------------------------------------------------------
    # 6. 6-ANGLE BRUTAL VISUAL INSPECTION STUDIO (< 240 KB EACH + 6-UP SHEET!)
    # -----------------------------------------------------------------------
    def _add_wyvern_v7_interior_lights(scene: bpy.types.Scene) -> None:
        for lx in (+3.4, +1.7, +0.1, -1.8, -3.8, -5.6):
            add_v7_area(scene, f"W7_Cove_{lx:+.1f}", (lx, 0.0, 2.34), (lx, 0.0, 0.0), 74.0, (0.98, 0.94, 0.88), 1.3, 0.55, hide_glossy=True)
        add_v7_point(scene, "W7_ReactorGlow", (+0.18, +0.92, +0.96), 48.0, (1.0, 0.68, 0.30), 0.28, hide_glossy=True)
        add_v7_point(scene, "W7_ShieldGlow",  (+1.38, +0.92, +0.96), 52.0, (0.24, 0.80, 0.98), 0.28, hide_glossy=True)
        add_v7_point(scene, "W7_DriveGlow",   (+0.52, -0.78, +1.18), 65.0, (0.26, 0.78, 0.96), 0.35, hide_glossy=True)
        add_v7_point(scene, "W7_BunkWarm",    (+2.55, -0.96, +1.30), 36.0, (0.96, 0.90, 0.80), 0.22, hide_glossy=True)
        add_v7_point(scene, "W7_JumpGlow",    (-2.25, -0.82, +0.96), 68.0, (0.24, 0.78, 0.96), 0.32, hide_glossy=True)
        add_v7_area(scene,  "W7_ViewportDay", (-2.80, +3.60, +1.60), (-2.80, -0.5, +0.90), 380.0, (0.86, 0.93, 1.0), 1.6, hide_glossy=True)
        add_v7_area(scene,  "W7_RampDay",     (-10.0, 0.0, +1.90), (-4.50, 0.0, +0.80), 720.0, (0.90, 0.95, 1.0), 3.5, hide_glossy=True)

    def render_wyvern_v7_inspection_studio(
        scene: bpy.types.Scene,
        report: dict[str, Any],
        out_dir: str = WYVERN_V7_OUT_DIR,
        samples: int = 96,
    ) -> dict[str, int]:
        """Renders all 6 brutal inspection JPEGs (< 240 KB) + 1 labeled 6-up contact sheet."""
        os.makedirs(out_dir, exist_ok=True)
        saved: dict[str, int] = {}
        tarmac = add_v7_daylight_tarmac(scene, z_floor=-GEAR_M, pad_rx=16.5, pad_ry=14.0, slab_scale=0.18)

        with tempfile.TemporaryDirectory(prefix="wyv7_studio_") as td:
            tmp_png = os.path.join(td, "frame.png")
            try:
                # 1. Hero Front-3/4 Daylight Tarmac
                print("[build_wyvern_v7] Render [1/7]: 1_hero_3q_bow...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 760, samples=samples, exposure=0.10)
                set_v7_daylight_sky(scene, strength=1.70)
                add_v7_sun(scene, "W7_HeroSun", azimuth_deg=+72.0, elevation_deg=22.0, energy=5.5)
                add_v7_point(scene, "W7_CkGlow", (+7.10, 0.0, +1.12), 85.0, (0.18, 0.80, 0.98), 0.30, hide_glossy=True)
                add_v7_camera(scene, (+21.8, +16.0, +4.75), (+0.6, 0.0, +1.15), lens=34.0)
                im_1 = render_to_rgb_u8(scene, tmp_png)

                # 2. Dorsal Engineering Macro (Recessed Service Pocket + Sunken Turret + Nacelle Gill Decks!)
                print("[build_wyvern_v7] Render [2/7]: 2_dorsal_engineering_macro...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1280, 760, samples=max(104, samples), exposure=0.12)
                set_v7_daylight_sky(scene, strength=1.65)
                add_v7_sun(scene, "W7_DorsalSun", azimuth_deg=+122.0, elevation_deg=24.0, energy=5.6)
                add_v7_camera(scene, (+4.8, +7.8, +7.6), (-1.4, +1.4, +2.45), lens=38.0)
                im_2 = render_to_rgb_u8(scene, tmp_png)

                # 3. Profile & Undercut Silhouette (Cohesive Line Flow + Gear Contact + Sponson Undercut!)
                print("[build_wyvern_v7] Render [3/7]: 3_profile_and_undercut...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 720, samples=samples, exposure=0.10)
                set_v7_daylight_sky(scene, strength=1.70)
                add_v7_sun(scene, "W7_ProfSun", azimuth_deg=+52.0, elevation_deg=19.0, energy=5.5)
                add_v7_camera(scene, (+1.8, +31.8, +2.35), (+1.4, 0.0, +0.95), lens=40.0)
                im_3 = render_to_rgb_u8(scene, tmp_png)

                # 4. Bow, Cockpit, Chin Gun Troughs & Wing-Root Cheek Intakes Macro!
                print("[build_wyvern_v7] Render [4/7]: 4_bow_cockpit_and_intakes_macro...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1280, 760, samples=max(104, samples), exposure=0.12)
                set_v7_daylight_sky(scene, strength=1.70)
                add_v7_sun(scene, "W7_BowSun", azimuth_deg=+64.0, elevation_deg=20.0, energy=5.6)
                add_v7_point(scene, "W7_BowCk", (+7.10, 0.0, +1.12), 90.0, (0.18, 0.80, 0.98), 0.30, hide_glossy=True)
                add_v7_camera(scene, (+16.4, +7.8, +3.10), (+7.2, +1.2, +0.85), lens=40.0)
                im_4 = render_to_rgb_u8(scene, tmp_png)

                # 5. Aft Drives (Clamshell 2D Vector Shrouds + Nacelle Gills + Open Cargo Ramp!)
                print("[build_wyvern_v7] Render [5/7]: 5_aft_drives_and_ramp...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 760, samples=samples, exposure=0.10)
                set_v7_daylight_sky(scene, strength=1.70)
                add_v7_sun(scene, "W7_AftSun", azimuth_deg=+108.0, elevation_deg=21.0, energy=5.5)
                add_v7_point(scene, "W7_IonPort", (-9.75, +4.05, +1.50), 680.0, (0.16, 0.64, 1.00), 0.40)
                add_v7_point(scene, "W7_IonStbd", (-9.75, -4.05, +1.50), 680.0, (0.16, 0.64, 1.00), 0.40)
                _add_wyvern_v7_interior_lights(scene)
                add_v7_camera(scene, (-19.4, +14.2, +4.25), (-2.4, 0.0, +1.35), lens=33.0)
                im_5 = render_to_rgb_u8(scene, tmp_png)

                # 6A. Walkable Courier Interior Cabin
                print("[build_wyvern_v7] Render [6/7]: 6A_interior_cabin...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 740, 560, samples=max(104, samples), exposure=0.42)
                set_v7_daylight_sky(scene, strength=1.05)
                add_v7_sun(scene, "W7_IntSun", azimuth_deg=145.0, elevation_deg=24.0, energy=4.2)
                _add_wyvern_v7_interior_lights(scene)
                add_v7_camera(scene, (+3.72, -0.08, +1.40), (-2.40, +0.06, +1.04), lens=17.5)
                im_6_int = render_to_rgb_u8(scene, tmp_png)
            finally:
                cleanup_props(tarmac)

            # 6B. Unobstructed Pilot Cockpit POV (Orbital Ringed Planet Horizon!)
            print("[build_wyvern_v7] Render [7/7]: 6B_cockpit_pov...", flush=True)
            cleanup_lights_and_cams(scene)
            orb = add_v7_orbital_horizon(scene, planet_x=195.0)
            try:
                configure_v7_cycles_agx(scene, 740, 560, samples=max(104, samples), exposure=0.40)
                add_v7_area(scene, "W7_CkMap", (+6.55, +0.18, +1.70), (+7.35, 0.0, +0.72), 48.0, (0.96, 0.93, 0.88), 0.55, hide_glossy=True)
                add_v7_point(scene, "W7_CkMfd", (+7.34, 0.0, +0.84), 32.0, (0.18, 0.80, 0.98), 0.22, hide_glossy=True)
                add_v7_point(scene, "W7_CkFill", (+6.15, -0.45, +1.18), 40.0, (0.94, 0.92, 0.88), 0.30, hide_glossy=True)
                add_v7_camera(scene, PILOT_EYE_POS, (+14.00, 0.0, +0.86), lens=16.5, clip_start=0.04, clip_end=1000.0)
                im_6_pov = render_to_rgb_u8(scene, tmp_png)
            finally:
                cleanup_props(orb)

        sa = report["cockpit_sightline_audit"]
        im_6 = compose_2up_clean_split(
            "WYVERN V7 // COMPACT WALKABLE CABIN + 100 PCT CLEAR PILOT POV",
            f"BVH {sa['clear_pct']} PCT CLEAR",
            im_6_int, "INTERIOR // FLUSH S1 BAYS, DRIVE PANEL, BUNK & PORT VIEWPORT",
            im_6_pov, f"PILOT POV // UNOBSTRUCTED ARROW PROW ({sa['clear_rays']}/{sa['total_rays']} RAYS)",
        )

        sheet_6up = compose_6up_inspection_sheet(
            "WYVERN V7 // BESPOKE EXTERIOR 6-ANGLE BRUTAL INSPECTION SHEET",
            (
                f"WYVERN // V7-01 | {report['length']}M L x {report['width']}M W | "
                f"{report['bespoke_ext_instances']} BESPOKE TYV7_WYV PARTS | "
                f"COAT=0.0 | SIGHTLINE {sa['clear_pct']} PCT"
            ),
            [
                ("1. HERO FRONT-3/4 // DAYLIGHT TARMAC", im_1),
                ("2. DORSAL MACRO // SERVICE POCKET & TURRET", im_2),
                ("3. PROFILE // COHESIVE LINES & GEAR", im_3),
                ("4. BOW MACRO // GLACIS, GUNS & INTAKES", im_4),
                ("5. AFT 3/4 // CLAMSHELL DRIVES & RAMP", im_5),
                ("6. INTERIOR + UNOBSTRUCTED PILOT POV", im_6),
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
            fpath = os.path.join(out_dir, WYVERN_V7_INSPECTION_RENDERS[key])
            saved[key] = save_jpeg_under_limit(fpath, arr, max_bytes=lim, max_w=1396, max_h=920)

        print(
            "[build_wyvern_v7] 6-Angle Inspection JPEGs (< 240 KB): "
            + " ".join(f"{k}={v // 1024}KB" for k, v in saved.items()),
            flush=True,
        )
        return saved

    def _parse_args() -> argparse.Namespace:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        ap = argparse.ArgumentParser(description="Build & Render Wyvern V7 (Bespoke Arrow Courier)")
        ap.add_argument("--out-dir", default=WYVERN_V7_OUT_DIR)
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
        _objs, report = build_wyvern_v7_scene(
            scene, export_glb=True, export_kit=args.export_kit, out_dir=args.out_dir, split_parts=args.split_parts
        )
        if not args.no_render:
            render_wyvern_v7_inspection_studio(scene, report, out_dir=args.out_dir, samples=args.samples)
        print(f"[build_wyvern_v7] COMPLETE in {time.time() - t0:.1f}s!", flush=True)
        return 0


if __name__ == "__main__":
    if not _HAS_BLENDER:
        print("Run build_wyvern_v7.py inside AWS Blender 5.2 via Tools/cloud_gpu.py!", file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main())
