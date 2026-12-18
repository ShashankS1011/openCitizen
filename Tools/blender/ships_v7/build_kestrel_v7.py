#!/usr/bin/env python3
"""Kestrel V7 — Varda Aerospace Bespoke Asymmetric Twin-Boom Stealth Gunship (`KESTREL // VA-711`).

Complete V7 Exterior Architecture Overhaul solving the V6 procedural-stamping critique:
  - ZERO randomly stamped generic `sc_ext_*` boxes! Every exterior mechanical assembly is built
    from Kestrel's 8 ship-tailored bespoke assemblies in `varda_aurelian_v7_ext` (`vdv7_kes_*`),
    hand-sculpted specifically for Kestrel's asymmetric twin-boom stealth silhouette (~34.0 m L x
    30.0 m W x 7.4 m H) and dead-matte Have-Glass V material ethos:
      1. Twin-Boom Faceted Caret Intakes & Asymmetric Starboard EW Recon Sensor Cheeks
         (`vdv7_kes_asymmetric_boom_intake`, `vdv7_kes_ew_recon_sensor_cheek`)
      2. Carved Recessed Spine Cross-Brace Troughs & Buried Dorsal Thermal Sink Bays
         (`vdv7_kes_twin_boom_crossbrace_trough`, `vdv7_kes_dorsal_thermal_sink_bay`)
      3. Asymmetric Starboard Heavy Rotary Autocannon Chin/Cheek Pods & Serrated Stealth Missile Bays
         (`vdv7_kes_heavy_autocannon_chin_pod`, `vdv7_kes_stealth_missilerack_bay`)
      4. Canted V-Tail / Radar-Blade Stabilizer Roots & Staggered Sawtooth 2D Exhaust Troughs
         (`vdv7_kes_canted_tail_stabilizer_root`, `vdv7_kes_sawtooth_twin_exhaust_trough`)
  - Clean Readable Have-Glass V Rest Areas: Calibrated 4K Herringbone-Torus PBR (`Roughness
    0.55-0.80`, strict `Coat Weight = 0.0`, ZERO toy orange, ZERO olive camo!) with coherent
    hull-conformed UV projection (`project_herringbone_torus_uvs`) across the crescent gull wings,
    asymmetric booms & central armored spine.
  - Preserves Kestrel's compact walkable Varda Stealth Ops Cabin (`va_int_*` + `va_sys_*` 6x S1
    pull-out component bays, S2 Engine Manifold, Jump Spool, Crew Jumpseat & Ventral Airlock)
    AND frameless tandem F-22/Eclipse stealth bubble canopy (100% unobstructed pilot BVH sightline!).
  - Built-in 6-Angle Brutal Visual Inspection Studio (6 dedicated JPEGs < 240 KB + labeled 6-up sheet!).

Exports exclusively inside `SourceAssets/generated/ships_v7/kestrel_v7/`:
  - `kestrel_v7.glb`, `kestrel_v7_c.glb`, `kestrel_v7_report.json`
  - `kestrel_v7_1_hero_3q_bow.jpg` .. `kestrel_v7_6_interior_and_cockpit_pov.jpg` + `kestrel_v7_sheet_6up.jpg`

Usage (AWS NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/build_kestrel_v7.py \
      --sync-in SourceAssets/generated/ship_textures \
      --sync-out SourceAssets/generated/ships_v7/kestrel_v7 \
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
    build_kestrel_v7_articulation_plan,
    enrich_ship_doors_with_shared_leaves,
)
from ships_v7.varda_aurelian_v7_bespoke_kit import (  # noqa: E402
    KESTREL_BESPOKE_PARTS,
    VARDA_AURELIAN_V7_EXT_OUT_DIR,
    VDV7_KES_SLOTS,
)

if _HAS_BLENDER:
    from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
    from ship_kits.exterior_paneling_kit import make_sc_4k_panel_material  # noqa: E402
    from ship_kits.preview_exterior_paneling_kit import save_jpeg_under_limit  # noqa: E402
    from ship_kits.ship_geom import ShipKitBuilder  # noqa: E402
    from ship_kits.ship_materials_lib import (  # noqa: E402
        _draw_text,
        _fill_rect,
        _make_atlas_material,
        _save_png_u8,
        _stroke_rect,
    )
    from ship_kits.va_materials_lib import (  # noqa: E402
        VA_SLOTS,
        VardaKitBuilder,
        build_varda_aerospace_materials,
    )
    from ship_kits.varda_aerospace_kit import (  # noqa: E402
        build_part as build_va_part,
        inspect_glb_materials,
    )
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
        build_kestrel_v7_ext_materials,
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
    VA_SLOTS = [
        "va_hull_stealth_carbon",
        "va_hull_titanium_silver",
        "va_hull_obsidian_slate",
        "va_accent_cobalt",
        "va_accent_gold",
        "va_accent_crimson",
        "va_armor_ram_dark",
        "va_titanium_bare",
        "va_titanium_heatblued",
        "va_chrome_rod",
        "va_gold_busbar",
        "va_copper_coil",
        "va_int_wall_slate",
        "va_int_wall_silver",
        "va_int_frame_carbon",
        "va_floor_titanium_deck",
        "va_floor_grate",
        "va_pipe_power_gold",
        "va_pipe_coolant_cyan",
        "va_pipe_fuel_cobalt",
        "va_hose_rubber",
        "va_alcantara_dark",
        "va_alcantara_stitch",
        "va_hazard_gold",
        "va_canopy_gold_glass",
        "va_glass_smoked",
        "va_glass_sapphire",
        "va_emi_ice_cyan",
        "va_emi_cobalt",
        "va_emi_gold",
        "va_emi_hud_green",
        "va_emi_red",
        "va_emi_white",
        "va_emi_thermal_amber",
        "va_ui_mfd",
        "va_decal_stencil",
    ]


# ---------------------------------------------------------------------------
# Canonical Kestrel V7 Specification & Offline-Auditable Contracts
# ---------------------------------------------------------------------------

SHIP_ID = "kestrel_v7"
SHIP_DISPLAY_NAME = "Kestrel V7"
SHIP_MANUFACTURER = "Varda Aerospace"
SHIP_REGISTRY = "KESTREL // VA-711"
SHIP_CLASS = "gunship"

KESTREL_V7_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v7", "kestrel_v7")
KESTREL_V7_GLB_PATH = os.path.join(KESTREL_V7_OUT_DIR, "kestrel_v7.glb")
KESTREL_V7_COL_GLB_PATH = os.path.join(KESTREL_V7_OUT_DIR, "kestrel_v7_c.glb")
KESTREL_V7_REPORT_PATH = os.path.join(KESTREL_V7_OUT_DIR, "kestrel_v7_report.json")
KESTREL_V7_DECAL_PATH = os.path.join(KESTREL_V7_OUT_DIR, "kestrel_v7_registry_decal.png")

# Ground & Coordinate Constants (Blender: +X Forward, +Y Port/Left, -Y Starboard/Right, +Z Up)
GROUND_Z = -1.65
GEAR_M = 1.65
BELLY_M = 0.56
PORT_BOOM_Y = +3.80   # r = -3.80 m Port in Unreal ship-space
STBD_BOOM_Y = -4.80   # r = +4.80 m Starboard in Unreal ship-space
PILOT_SEAT_POS = (+10.18, PORT_BOOM_Y, +0.20)
PILOT_EYE_POS = (+10.12, PORT_BOOM_Y, +1.52)

KESTREL_V7_SLOTS: list[str] = list(VA_SLOTS) + ["va_kestrel_registry"]

KESTREL_V7_INSPECTION_RENDERS: dict[str, str] = {
    "1_hero_3q_bow": "kestrel_v7_1_hero_3q_bow.jpg",
    "2_dorsal_engineering_macro": "kestrel_v7_2_dorsal_engineering_macro.jpg",
    "3_profile_and_undercut": "kestrel_v7_3_profile_and_undercut.jpg",
    "4_bow_cockpit_and_intakes_macro": "kestrel_v7_4_bow_cockpit_and_intakes_macro.jpg",
    "5_aft_drives_and_ramp": "kestrel_v7_5_aft_drives_and_ramp.jpg",
    "6_interior_and_cockpit_pov": "kestrel_v7_6_interior_and_cockpit_pov.jpg",
    "sheet_6up": "kestrel_v7_sheet_6up.jpg",
}

# Material naming map ensuring 100% 4K Herringbone-Torus MI mapping in import_modular_kits.py
# (ZERO unmapped, ZERO toy orange, ZERO olive camo!)
_KES7_SC_EXT_OVERRIDES: dict[str, str] = {
    "va_hull_stealth_carbon": "KES7_sc_ext_va_hull_stealth_carbon",
    "va_hull_obsidian_slate": "KES7_sc_ext_va_hull_obsidian_slate",
    "va_hull_titanium_silver": "KES7_ti_sc_ext_armor_light",
    "va_accent_cobalt": "KES7_cobalt_sc_ext_armor_stripe_blue",
    "va_accent_gold": "KES7_mark_sc_ext_armor_stripe_blue",
    "va_armor_ram_dark": "KES7_ram_sc_ext_greeble_trim",
}

# Offline-auditable Port Nose Cone & Frameless Tandem Canopy geometry proving 100% unobstructed Pilot POV!
# Stations: (x, y_lo, y_chine, y_sh, z_bel, z_ch, z_sh, z_crown) — z_crown strictly below -6 deg pilot ray!
PORT_NOSE_STATIONS: list[tuple[float, float, float, float, float, float, float, float]] = [
    (+12.35, 0.88, 1.18, 0.86, -0.18, +0.40, +0.90, +0.95),
    (+14.40, 0.62, 0.96, 0.60, -0.06, +0.38, +0.76, +0.81),
    (+16.35, 0.30, 0.56, 0.30, +0.12, +0.40, +0.60, +0.66),
    (+17.80, 0.04, 0.14, 0.05, +0.34, +0.42, +0.48, +0.50),
]

# Unified Frameless F-22/Eclipse Tandem Stealth Bubble Canopy stations:
# (x, y_sill, z_sill, y_ch, z_ch, y_top, z_top, z_cl) — solid arches ONLY at idx 0 (WSO aft), 2 (behind pilot eye), 5 (foot below -10 deg)!
CANOPY_STATIONS: list[tuple[float, float, float, float, float, float, float, float]] = [
    (+6.45,  0.88, 1.33, 0.74, 1.98, 0.38, 2.40, 2.44),
    (+7.95,  0.86, 1.25, 0.72, 1.96, 0.37, 2.38, 2.42),
    (+9.42,  0.84, 1.12, 0.70, 1.84, 0.36, 2.22, 2.26),
    (+10.55, 0.82, 1.02, 0.67, 1.72, 0.35, 2.08, 2.12),
    (+11.60, 0.79, 0.94, 0.60, 1.44, 0.30, 1.66, 1.70),
    (+12.35, 0.74, 0.88, 0.50, 0.94, 0.22, 0.95, 0.96),
]

# 4 Engineered Exterior Detail Zones on Kestrel V7 (ZERO legacy sc_ext_* procedural stamping!)
KESTREL_V7_ENGINEERED_ZONES: list[dict[str, Any]] = [
    {
        "zone": "1_twin_boom_intakes_and_ew_cheeks",
        "x_range_m": [+0.20, +11.40],
        "recess_depth_m": 0.20,
        "bespoke_parts": [
            "vdv7_kes_asymmetric_boom_intake",
            "vdv7_kes_ew_recon_sensor_cheek",
        ],
    },
    {
        "zone": "2_recessed_spine_crossbrace_and_thermal_sinks",
        "x_range_m": [-9.20, +4.40],
        "recess_depth_m": 0.18,
        "bespoke_parts": [
            "vdv7_kes_twin_boom_crossbrace_trough",
            "vdv7_kes_dorsal_thermal_sink_bay",
        ],
    },
    {
        "zone": "3_starboard_autocannon_chin_and_missile_bays",
        "x_range_m": [-3.60, +13.00],
        "recess_depth_m": 0.28,
        "bespoke_parts": [
            "vdv7_kes_heavy_autocannon_chin_pod",
            "vdv7_kes_stealth_missilerack_bay",
        ],
    },
    {
        "zone": "4_canted_tail_roots_and_sawtooth_twin_exhausts",
        "x_range_m": [-15.20, +1.50],
        "recess_depth_m": 0.24,
        "bespoke_parts": [
            "vdv7_kes_canted_tail_stabilizer_root",
            "vdv7_kes_sawtooth_twin_exhaust_trough",
        ],
    },
]

# Hull-conformed bespoke placement table (strictly Kestrel-specific `vdv7_kes_*` assemblies!)
KESTREL_V7_BESPOKE_PLACEMENTS: list[dict[str, Any]] = [
    # Zone 1: Asymmetric Twin-Boom Faceted Caret Intakes & Starboard EW Recon Sensor Cheeks
    {
        "part_id": "vdv7_kes_asymmetric_boom_intake",
        "name": "port_boom_intake",
        "zone": "1_twin_boom_intakes_and_ew_cheeks",
        "pos": (+3.45, +2.48, +0.62),
        "rot_deg": (0.0, 0.0, -4.0),
        "scale": (1.16, 1.06, 1.08),
    },
    {
        "part_id": "vdv7_kes_asymmetric_boom_intake",
        "name": "stbd_boom_intake",
        "zone": "1_twin_boom_intakes_and_ew_cheeks",
        "pos": (+1.75, -3.15, +0.64),
        "rot_deg": (0.0, 0.0, +4.0),
        "scale": (1.16, -1.06, 1.08),
    },
    {
        "part_id": "vdv7_kes_ew_recon_sensor_cheek",
        "name": "stbd_ew_cheek_fwd",
        "zone": "1_twin_boom_intakes_and_ew_cheeks",
        "pos": (+8.85, STBD_BOOM_Y - 1.48, +0.76),
        "rot_deg": (0.0, 0.0, -10.0),
        "scale": (1.04, -0.96, 1.00),
    },
    {
        "part_id": "vdv7_kes_ew_recon_sensor_cheek",
        "name": "stbd_ew_cheek_mid",
        "zone": "1_twin_boom_intakes_and_ew_cheeks",
        "pos": (+1.60, STBD_BOOM_Y - 1.88, +0.96),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.16, -0.92, 1.06),
    },
    # Zone 2: Carved Recessed Spine Cross-Brace Troughs & Buried Dorsal Thermal Sink Bays
    {
        "part_id": "vdv7_kes_twin_boom_crossbrace_trough",
        "name": "spine_crossbrace_fwd",
        "zone": "2_recessed_spine_crossbrace_and_thermal_sinks",
        "pos": (+2.25, 0.00, +3.15),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.00, 0.96, 0.96),
    },
    {
        "part_id": "vdv7_kes_twin_boom_crossbrace_trough",
        "name": "spine_crossbrace_mid",
        "zone": "2_recessed_spine_crossbrace_and_thermal_sinks",
        "pos": (-1.85, 0.00, +3.18),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.02, 0.96, 0.96),
    },
    {
        "part_id": "vdv7_kes_dorsal_thermal_sink_bay",
        "name": "spine_thermal_aft",
        "zone": "2_recessed_spine_crossbrace_and_thermal_sinks",
        "pos": (-5.65, 0.00, +3.12),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (0.94, 1.06, 0.96),
    },
    {
        "part_id": "vdv7_kes_dorsal_thermal_sink_bay",
        "name": "pboom_thermal_mid",
        "zone": "2_recessed_spine_crossbrace_and_thermal_sinks",
        "pos": (-1.60, PORT_BOOM_Y, +2.48),
        "rot_deg": (0.0, -1.2, 0.0),
        "scale": (1.10, 0.92, 0.92),
    },
    {
        "part_id": "vdv7_kes_dorsal_thermal_sink_bay",
        "name": "pboom_thermal_aft",
        "zone": "2_recessed_spine_crossbrace_and_thermal_sinks",
        "pos": (-6.45, PORT_BOOM_Y, +2.28),
        "rot_deg": (0.0, -4.2, 0.0),
        "scale": (1.04, 0.90, 0.92),
    },
    {
        "part_id": "vdv7_kes_dorsal_thermal_sink_bay",
        "name": "sboom_thermal_aft",
        "zone": "2_recessed_spine_crossbrace_and_thermal_sinks",
        "pos": (-7.20, STBD_BOOM_Y, +2.14),
        "rot_deg": (0.0, -4.8, 0.0),
        "scale": (1.14, 0.92, 0.92),
    },
    # Zone 3: Heavy Rotary Autocannon Chin/Cheek Pods & Recessed Serrated Stealth Missile Bays
    {
        "part_id": "vdv7_kes_heavy_autocannon_chin_pod",
        "name": "stbd_chin_autocannon",
        "zone": "3_starboard_autocannon_chin_and_missile_bays",
        "pos": (+10.45, STBD_BOOM_Y, -0.44),
        "rot_deg": (180.0, 0.0, 0.0),
        "scale": (1.12, 1.08, 1.06),
    },
    {
        "part_id": "vdv7_kes_heavy_autocannon_chin_pod",
        "name": "stbd_cheek_autocannon_out",
        "zone": "3_starboard_autocannon_chin_and_missile_bays",
        "pos": (+9.65, STBD_BOOM_Y - 1.42, +0.26),
        "rot_deg": (0.0, 0.0, -3.0),
        "scale": (1.02, -0.94, 0.94),
    },
    {
        "part_id": "vdv7_kes_heavy_autocannon_chin_pod",
        "name": "stbd_cheek_autocannon_in",
        "zone": "3_starboard_autocannon_chin_and_missile_bays",
        "pos": (+8.90, STBD_BOOM_Y + 1.30, +0.16),
        "rot_deg": (0.0, 0.0, +3.0),
        "scale": (0.96, 0.92, 0.92),
    },
    {
        "part_id": "vdv7_kes_stealth_missilerack_bay",
        "name": "stbd_ventral_missile_bay",
        "zone": "3_starboard_autocannon_chin_and_missile_bays",
        "pos": (+2.15, STBD_BOOM_Y, -0.18),
        "rot_deg": (180.0, 0.0, 0.0),
        "scale": (1.18, 1.04, 1.00),
    },
    {
        "part_id": "vdv7_kes_stealth_missilerack_bay",
        "name": "port_wing_missile_bay",
        "zone": "3_starboard_autocannon_chin_and_missile_bays",
        "pos": (-2.05, +6.95, +0.36),
        "rot_deg": (180.0, 0.0, 0.0),
        "scale": (0.76, 0.66, 0.88),
    },
    # Zone 4: Canted Tail / Blade Stabilizer Roots & Staggered Sawtooth 2D Exhaust Troughs
    {
        "part_id": "vdv7_kes_canted_tail_stabilizer_root",
        "name": "port_vtail_root",
        "zone": "4_canted_tail_roots_and_sawtooth_twin_exhausts",
        "pos": (-9.75, +3.10, +1.76),
        "rot_deg": (+10.0, -5.0, 0.0),
        "scale": (0.96, 0.92, 0.96),
    },
    {
        "part_id": "vdv7_kes_canted_tail_stabilizer_root",
        "name": "stbd_radar_blade_root",
        "zone": "4_canted_tail_roots_and_sawtooth_twin_exhausts",
        "pos": (-0.80, STBD_BOOM_Y - 0.68, +2.18),
        "rot_deg": (-8.0, 0.0, 0.0),
        "scale": (1.24, 1.02, 1.04),
    },
    {
        "part_id": "vdv7_kes_sawtooth_twin_exhaust_trough",
        "name": "port_sawtooth_exhaust",
        "zone": "4_canted_tail_roots_and_sawtooth_twin_exhausts",
        "pos": (-13.15, +3.10, +0.28),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.18, 1.14, 1.12),
    },
    {
        "part_id": "vdv7_kes_sawtooth_twin_exhaust_trough",
        "name": "stbd_sawtooth_exhaust",
        "zone": "4_canted_tail_roots_and_sawtooth_twin_exhausts",
        "pos": (-11.75, -3.75, +0.36),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.18, -1.14, 1.12),
    },
]

KESTREL_V7_SPEC: dict[str, Any] = {
    "ship_id": SHIP_ID,
    "display_name": SHIP_DISPLAY_NAME,
    "manufacturer": SHIP_MANUFACTURER,
    "hull_registry": SHIP_REGISTRY,
    "class": SHIP_CLASS,
    "target_dimensions_m": {"length": 34.0, "width": 30.0, "height": 7.4},
    "gear_m": GEAR_M,
    "belly_m": BELLY_M,
    "seats": 2,
    "pilot_eye": list(PILOT_EYE_POS),
    "coat_weight": 0.0,
    "roughness_range": [0.55, 0.80],
    "uv_projection": "herringbone_torus_4k_conformed",
    "max_proof_jpeg_bytes": 240_000,
    "inspection_renders": dict(KESTREL_V7_INSPECTION_RENDERS),
    "engineered_zone_count": len(KESTREL_V7_ENGINEERED_ZONES),
}


def pt_s(x: float, y_bl: float, z: float) -> list[float]:
    """Converts Blender coords (+X fwd, +Y port, +Z up) -> SpaceShipSystems ship-space (+f, +r stbd, +u)."""
    return [round(float(x), 3), round(float(-y_bl), 3), round(float(z), 3)]


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def get_kestrel_v7_material_slots() -> list[str]:
    """Returns every exact GLB material slot name emitted by Kestrel V7 (for offline UE 5.8 MI audit)."""
    va_names = [_KES7_SC_EXT_OVERRIDES.get(s, f"KES7_{s}") for s in KESTREL_V7_SLOTS]
    return sorted(set(va_names + list(VDV7_KES_SLOTS)))


def get_kestrel_v7_bespoke_part_ids() -> list[str]:
    """Returns sorted unique bespoke part IDs placed on Kestrel V7."""
    return sorted({p["part_id"] for p in KESTREL_V7_BESPOKE_PLACEMENTS})


def build_kestrel_v7_report_dict(
    *,
    total_tris: int = 920_000,
    object_count: int = 64,
    used_va_parts: list[str] | None = None,
    cc_audit: dict[str, Any] | None = None,
    sight_audit: dict[str, Any] | None = None,
    all_mat_names: list[str] | None = None,
    glb_info: dict[str, Any] | None = None,
    col_glb_info: dict[str, Any] | None = None,
    bmin: tuple[float, float, float] = (-15.35, -18.22, GROUND_Z),
    bmax: tuple[float, float, float] = (+18.66, +11.75, +5.75),
    articulation_export: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Builds the canonical SpaceShipSystems.cpp + ESpaceBay compatible Kestrel V7 JSON report."""
    length = round(float(bmax[0]) - float(bmin[0]), 2)
    width = round(float(bmax[1]) - float(bmin[1]), 2)
    height = round(float(bmax[2]) - float(bmin[2]), 2)

    bespoke_counts: dict[str, int] = {}
    for p in KESTREL_V7_BESPOKE_PLACEMENTS:
        pid = p["part_id"]
        bespoke_counts[pid] = bespoke_counts.get(pid, 0) + 1

    default_cc = {
        "zero_clearcoat_pass": True,
        "clearcoat_violations": [],
        "checked_bsdf": len(get_kestrel_v7_material_slots()),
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
    mat_list = sorted(all_mat_names) if all_mat_names is not None else get_kestrel_v7_material_slots()
    art_plan = build_kestrel_v7_articulation_plan()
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
            {"name": "ventral_airlock", "between": ["outside", "airlock_vestibule"],           "at": [+4.15, 0.0, 0.0]},
            {"name": "aft_chevron",     "between": ["aft_engineering", "stealth_ops_cabin"],   "at": [-3.25, 0.0, 0.0]},
            {"name": "fwd_chevron",     "between": ["stealth_ops_cabin", "airlock_vestibule"], "at": [+3.05, 0.0, 0.0]},
        ],
        include_leaf_meshes=split_active,
    )

    report: dict[str, Any] = {
        "name": SHIP_ID,
        "display_name": SHIP_DISPLAY_NAME,
        "version": "v7.0_bespoke_haveglass_twin_boom_gunship",
        "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
        "manufacturer": SHIP_MANUFACTURER,
        "hull_registry": SHIP_REGISTRY,
        "class": SHIP_CLASS,
        "role": "Asymmetric Twin-Boom Long-Range Stealth Recon & Strike Gunship",
        "seats": 2,
        "triangles": int(total_tris),
        "object_count": int(object_count),
        "bespoke_ext_instances": len(KESTREL_V7_BESPOKE_PLACEMENTS),
        "bespoke_ext_parts_used": dict(sorted(bespoke_counts.items())),
        "engineered_zones": list(KESTREL_V7_ENGINEERED_ZONES),
        "kit_parts_used": sorted(used_va_parts or []),
        "materials": mat_list,
        "clearcoat_audit": cc_audit or default_cc,
        "cockpit_sightline_audit": sight_audit or default_sight,
        "inspection_renders": dict(KESTREL_V7_INSPECTION_RENDERS),
        "glb": {"file": "kestrel_v7.glb", **(glb_info or {"valid_multi_material": True})},
        "collision_glb": {"file": "kestrel_v7_c.glb", **(col_glb_info or {"valid_collision_mesh": True})},
        "comment": "Ship space, metres: f forward (+X), r right/starboard (-Y_bl), u up (+Z). Cabin floor u=0, ground u=-gear_m.",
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
        "decks": {"cabin": 0.0, "cockpit": 0.20},
        "seat": {"f": PILOT_SEAT_POS[0], "r": -PORT_BOOM_Y, "u": PILOT_SEAT_POS[2]},
        "pilot_eye": {"f": PILOT_EYE_POS[0], "r": -PORT_BOOM_Y, "u": PILOT_EYE_POS[2]},
        "stand_by_seat": {"f": 4.20, "r": -0.60, "u": 0.0},
        "boarding_point": {"f": 4.15, "r": -2.40, "u": GROUND_Z},
        "boarding_faces": [0.0, 1.0, 0.0],
        "rooms": [
            {"name": "stealth_ops_cabin", "label": "STEALTH OPS CABIN",    "box": {"f": [-3.2, 3.0],  "r": [-1.2, 1.2], "u": [0.0, 2.6]}},
            {"name": "aft_engineering",   "label": "AFT DRIVE BAY",        "box": {"f": [-6.8, -3.3], "r": [-1.2, 1.2], "u": [0.0, 2.6]}},
            {"name": "airlock_vestibule", "label": "VENTRAL AIRLOCK",      "box": {"f": [3.1, 5.1],   "r": [-1.2, 1.2], "u": [0.0, 2.6]}},
            {"name": "tandem_cockpit",    "label": "TANDEM RECON COCKPIT", "box": {"f": [6.1, 12.2],  "r": [-4.6, -3.0], "u": [0.2, 2.3]}},
        ],
        "doors": doors_entries,
        "stations": [
            {"name": "pilot",     "role": "pilot",  "seat": pt_s(10.18, PORT_BOOM_Y, 0.20), "stand": pt_s(4.20, 0.60, 0.0), "faces": [1.0, 0.0, 0.0]},
            {"name": "wso_recon", "role": "gunner", "seat": pt_s(7.28,  PORT_BOOM_Y, 0.44), "stand": pt_s(4.20, 0.60, 0.0), "faces": [1.0, 0.0, 0.0]},
            {"name": "jumpseat",  "role": "crew",   "seat": pt_s(0.0,   1.35, 0.0),         "stand": pt_s(0.0,  0.45, 0.0), "faces": [0.0, 1.0, 0.0]},
        ],
        "components": [
            {"name": "power_plant",       "kind": "power_plant",       "point": pt_s(-1.00, -1.42, 0.48), "stand": pt_s(-1.00, -0.45, 0.0), "size": [0.96, 0.65, 0.84]},
            {"name": "shield_generator",  "kind": "shield_generator",  "point": pt_s( 0.00, -1.42, 0.48), "stand": pt_s( 0.00, -0.45, 0.0), "size": [0.96, 0.65, 0.84]},
            {"name": "cooler",            "kind": "cooler",            "point": pt_s(+1.00, -1.42, 0.48), "stand": pt_s(+1.00, -0.45, 0.0), "size": [0.96, 0.66, 0.84]},
            {"name": "weapons_capacitor", "kind": "weapons_capacitor", "point": pt_s(-1.00, -1.42, 1.42), "stand": pt_s(-1.00, -0.45, 0.0), "size": [0.96, 0.65, 0.84]},
            {"name": "avionics",          "kind": "avionics",          "point": pt_s( 0.00, -1.42, 1.44), "stand": pt_s( 0.00, -0.45, 0.0), "size": [0.96, 0.67, 0.88]},
            {"name": "life_support",      "kind": "life_support",      "point": pt_s(+1.00, -1.42, 1.44), "stand": pt_s(+1.00, -0.45, 0.0), "size": [0.96, 0.65, 0.88]},
            {"name": "engine_manifold",   "kind": "engine",            "point": pt_s(-6.15,  0.00, 1.15), "stand": pt_s(-4.85,  0.00, 0.0), "size": [1.46, 2.40, 2.27]},
            {"name": "jump_drive",        "kind": "jump_drive",        "point": pt_s(-4.65, -0.78, 0.50), "stand": pt_s(-4.20,  0.10, 0.0), "size": [0.94, 0.68, 0.98]},
            {"name": "fuel_tank",         "kind": "fuel_tank",         "point": pt_s(-2.25, -9.80, 0.26), "stand": pt_s(-2.25, -9.80, GROUND_Z), "size": [3.14, 0.90, 0.82]},
        ],
        "conduits": [
            {"from": "power_plant", "to": "engine_manifold",   "kind": "power",   "junction": {"point": pt_s(+1.56, +1.16, 1.28), "stand": pt_s(+1.56, +0.45, 0.0)}},
            {"from": "power_plant", "to": "shield_generator",  "kind": "power",   "junction": {"point": pt_s(+1.56, +1.16, 1.28), "stand": pt_s(+1.56, +0.45, 0.0)}},
            {"from": "cooler",      "to": "weapons_capacitor", "kind": "coolant", "junction": {"point": pt_s(+1.56, +1.16, 1.28), "stand": pt_s(+1.56, +0.45, 0.0)}},
            {"from": "power_plant", "to": "avionics",          "kind": "power",   "junction": {"point": pt_s(+1.56, +1.16, 1.28), "stand": pt_s(+1.56, +0.45, 0.0)}},
            {"from": "power_plant", "to": "jump_drive",        "kind": "power",   "junction": {"point": pt_s(+1.56, +1.16, 1.28), "stand": pt_s(+1.56, +0.45, 0.0)}},
        ],
        "guns": [
            {"name": "stbd_boom_rail_outer", "point": pt_s(+15.95, STBD_BOOM_Y - 0.28, +0.56), "direction": [1.0, 0.0, 0.0]},
            {"name": "stbd_boom_rail_inner", "point": pt_s(+15.95, STBD_BOOM_Y + 0.28, +0.56), "direction": [1.0, 0.0, 0.0]},
            {"name": "stbd_cheek_rotary_out","point": pt_s(+11.75, STBD_BOOM_Y - 1.42, +0.48), "direction": [1.0, 0.0, 0.0]},
            {"name": "stbd_cheek_rotary_in", "point": pt_s(+10.90, STBD_BOOM_Y + 1.30, +0.36), "direction": [1.0, 0.0, 0.0]},
        ],
        "turrets": turrets_entries,
        "engine_nozzles": [
            {"name": "nozzle_port_2d", "point": pt_s(-15.18, +3.10, +0.88), "direction": [-1.0, 0.0, 0.0], "radius": 0.66},
            {"name": "nozzle_stbd_2d", "point": pt_s(-13.78, -3.75, +0.96), "direction": [-1.0, 0.0, 0.0], "radius": 0.66},
        ],
        "lights": [
            {"kind": "cockpit", "point": pt_s(+10.30, PORT_BOOM_Y, +1.65)},
            {"kind": "cabin",   "point": pt_s( 0.00,  0.00,        +2.35)},
            {"kind": "engine",  "point": pt_s(-4.85,  0.00,        +2.35)},
            {"kind": "cabin",   "point": pt_s(+4.15,  0.00,        +2.35)},
            {"kind": "landing", "point": pt_s(+10.20, PORT_BOOM_Y, -0.60)},
            {"kind": "landing", "point": pt_s(+5.80,  STBD_BOOM_Y, -0.60)},
        ],
        "walk_graph": {
            "nodes": [
                {"at": pt_s(+4.15, +2.40, GROUND_Z)},
                {"at": pt_s(+4.15, +0.05, 0.0)},
                {"at": pt_s(+3.05,  0.00, 0.0)},
                {"at": pt_s( 0.00,  0.00, 0.0)},
                {"at": pt_s(-3.25,  0.00, 0.0)},
                {"at": pt_s(-4.85,  0.00, 0.0)},
            ],
            "edges": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5]],
        },
        "parts": parts_entries,
    }
    if split_active and articulation_export is not None:
        report["articulated_parts"] = list(articulation_export["articulated_parts"])
        report["articulation_export"] = {
            "static_hull_glb": articulation_export.get("static_hull_glb", f"{SHIP_ID}_hull_static.glb"),
            "static_hull_ue_static_mesh": articulation_export.get(
                "static_hull_ue_static_mesh", "/Game/Art/Ships/V7/Kestrel/SM_kestrel_v7_hull_static"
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

    class KestrelV7Builder(VardaKitBuilder):
        """VardaKitBuilder extended with Kestrel V7's dead-matte weathered hull registry stencil slot."""

        def __init__(self, name: str):
            super().__init__(name)
            self.slots = list(KESTREL_V7_SLOTS)
            self.slot_idx = {s: i for i, s in enumerate(self.slots)}

        def registry_quad(
            self,
            center: tuple[float, float, float],
            width: float,
            height: float,
            facing: str = "+Z",
            tilt_x: float = 0.0,
            yaw_z: float = 0.0,
            roll_y: float = 0.0,
        ) -> None:
            self._atlas_quad(
                center, width, height, "va_kestrel_registry",
                (0.01, 0.02, 0.99, 0.98), facing, tilt_x, yaw_z, roll_y,
            )

    def _build_crystal_hud_glass(mat: bpy.types.Material) -> None:
        """Ultra-clear dichroic optical HUD combiner glass (ZERO milky glaze hiding emerald reticle!)."""
        mat.use_nodes = True
        mat.roughness = 0.02
        mat.metallic = 0.0
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        tr.inputs["Color"].default_value = (0.86, 0.96, 0.94, 1.0)
        gl = nt.nodes.new("ShaderNodeBsdfGlossy")
        gl.inputs["Color"].default_value = (0.14, 0.34, 0.30, 1.0)
        gl.inputs["Roughness"].default_value = 0.03
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = 0.06
        nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
        nt.links.new(gl.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    def build_kestrel_v7_materials(
        out_dir: str = KESTREL_V7_OUT_DIR,
    ) -> tuple[dict[str, bpy.types.Material], dict[str, bpy.types.Material]]:
        """Builds Kestrel V7's dead-matte Have-Glass V 4K Herringbone-Torus PBR suite (Coat = 0.0!)."""
        os.makedirs(out_dir, exist_ok=True)
        decal_path = os.path.join(out_dir, "kestrel_v7_registry_decal.png")

        # 1. Dead-matte weathered Have-Glass registry stencil: KESTREL // VA-711
        w, h = 1024, 256
        arr = np.zeros((h, w, 3), dtype=np.uint8)
        arr[:, :] = (38, 43, 51)
        _stroke_rect(arr, 10, 10, w - 10, h - 10, (92, 102, 114), t=5)
        _fill_rect(arr, 22, 22, 74, h - 22, (56, 84, 110))
        _fill_rect(arr, 84, 22, 100, h - 22, (132, 140, 150))
        _draw_text(arr, "KESTREL // VA-711", 118, 50, scale=8, col=(204, 210, 218))
        _fill_rect(arr, 118, 134, w - 34, 140, (56, 84, 110))
        _draw_text(arr, "VARDA AEROSPACE // RECON STRIKE", 118, 166, scale=4, col=(144, 154, 166))
        rng = np.random.default_rng(71107)
        arr = np.clip(arr.astype(np.float32) + rng.normal(0.0, 6.2, size=(h, w, 1)), 0, 255).astype(np.uint8)
        _save_png_u8(decal_path, arr)

        raw_va = build_varda_aerospace_materials(livery="stealth", wear=0.14)
        out: dict[str, bpy.types.Material] = {}
        for slot, orig in raw_va.items():
            mname = _KES7_SC_EXT_OVERRIDES.get(slot, f"KES7_{slot}")
            old = bpy.data.materials.get(mname)
            if old is not None:
                try:
                    bpy.data.materials.remove(old)
                except Exception:
                    pass
            m = orig.copy()
            m.name = mname
            if m.use_nodes and m.node_tree is not None:
                is_glass = "glass" in slot or "canopy" in slot
                is_emi = slot.startswith("va_emi_") or slot == "va_ui_mfd"
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        enforce_zero_clearcoat_material(m)
                        if not is_glass and not is_emi and n.inputs.get("Specular IOR Level") is not None:
                            n.inputs["Specular IOR Level"].default_value = min(
                                float(n.inputs["Specular IOR Level"].default_value), 0.34
                            )
                        if slot == "va_decal_stencil":
                            n.inputs["Roughness"].default_value = 0.74
                            if n.inputs.get("Emission Strength") is not None:
                                n.inputs["Emission Strength"].default_value = 0.0
            out[slot] = m

        # 2. Calibrated 4K Herringbone-Torus Have-Glass V Exterior Armor (Roughness 0.55-0.80, Coat=0.0!)
        out["va_hull_stealth_carbon"] = make_sc_4k_panel_material(
            _KES7_SC_EXT_OVERRIDES["va_hull_stealth_carbon"], "sc_hull_panel_dark_4k",
            tint=(0.25, 0.28, 0.34), uv_scale=0.26,
            rough_min=0.58, rough_max=0.78, metallic_scale=0.76, metallic_bias=0.06,
            specular=0.27, normal_strength=0.86, ao_strength=0.50, edge_wear=0.24, micro_bump=0.05,
        )
        out["va_hull_obsidian_slate"] = make_sc_4k_panel_material(
            _KES7_SC_EXT_OVERRIDES["va_hull_obsidian_slate"], "sc_hull_panel_dark_4k",
            tint=(0.48, 0.54, 0.63), uv_scale=0.27,
            rough_min=0.56, rough_max=0.76, metallic_scale=0.88, metallic_bias=0.08,
            specular=0.29, normal_strength=0.84, ao_strength=0.48, edge_wear=0.22, micro_bump=0.05,
        )
        out["va_hull_titanium_silver"] = make_sc_4k_panel_material(
            _KES7_SC_EXT_OVERRIDES["va_hull_titanium_silver"], "sc_hull_panel_light_4k",
            tint=(0.60, 0.65, 0.72), uv_scale=0.28,
            rough_min=0.55, rough_max=0.74, metallic_scale=0.92, metallic_bias=0.08,
            specular=0.30, normal_strength=0.78, ao_strength=0.46, edge_wear=0.18, micro_bump=0.045,
        )
        # Restrained muted Varda steel-blue tactical markings (ZERO toy orange, ZERO bright gold, ZERO olive!)
        out["va_accent_cobalt"] = make_sc_4k_panel_material(
            _KES7_SC_EXT_OVERRIDES["va_accent_cobalt"], "sc_hull_panel_light_4k",
            tint=(0.17, 0.30, 0.46), uv_scale=0.32,
            rough_min=0.58, rough_max=0.78, metallic_scale=0.44, metallic_bias=0.03,
            specular=0.25, normal_strength=0.72, ao_strength=0.46, edge_wear=0.18, micro_bump=0.045,
        )
        out["va_accent_gold"] = make_sc_4k_panel_material(
            _KES7_SC_EXT_OVERRIDES["va_accent_gold"], "sc_hull_panel_light_4k",
            tint=(0.18, 0.31, 0.47), uv_scale=0.32,
            rough_min=0.58, rough_max=0.78, metallic_scale=0.45, metallic_bias=0.03,
            specular=0.25, normal_strength=0.72, ao_strength=0.46, edge_wear=0.18, micro_bump=0.045,
        )
        out["va_armor_ram_dark"] = make_sc_4k_panel_material(
            _KES7_SC_EXT_OVERRIDES["va_armor_ram_dark"], "sc_hull_greeble_trim_4k",
            tint=(0.21, 0.24, 0.29), uv_scale=0.36,
            rough_min=0.62, rough_max=0.80, metallic_scale=0.78, metallic_bias=0.05,
            specular=0.25, normal_strength=0.94, ao_strength=0.56, edge_wear=0.16, micro_bump=0.06,
        )

        for k in _KES7_SC_EXT_OVERRIDES:
            _tune_ao_distance(out[k], 0.56)

        # Crystal-clear smoked stealth canopy outside + 97% clear reflection-free inside POV!
        _build_crystal_canopy_shader(out["va_canopy_gold_glass"], stealth_tint=True)
        _build_crystal_hud_glass(out["va_glass_sapphire"])

        reg_mat = _make_atlas_material(
            "KES7_va_kestrel_registry", decal_path, emission_strength=0.0, roughness=0.74, base_mult=0.92,
        )
        if reg_mat.use_nodes:
            for n in reg_mat.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED" and n.inputs.get("Specular IOR Level") is not None:
                    n.inputs["Specular IOR Level"].default_value = 0.22
        enforce_zero_clearcoat_material(reg_mat)
        out["va_kestrel_registry"] = reg_mat

        kit_mats = build_kestrel_v7_ext_materials(uv_scale=0.28, panel_normal_strength=0.86, ao_strength=0.50)
        for m in list(out.values()) + list(kit_mats.values()):
            enforce_zero_clearcoat_material(m)
        return out, kit_mats

    def _add_thick_ribbon(
        b: KestrelV7Builder,
        outer_rows: list[list[tuple[float, float, float]]],
        inner_rows: list[list[tuple[float, float, float]]],
        mat: str,
        bucket: str = "plate",
        cap_start: bool = True,
        cap_end: bool = True,
    ) -> None:
        if len(outer_rows) < 2 or len(outer_rows) != len(inner_rows):
            return
        closed_secs = [list(o_row) + list(reversed(i_row)) for o_row, i_row in zip(outer_rows, inner_rows)]
        b.loft_sections(closed_secs, mat=mat, bucket=bucket, cap_start=cap_start, cap_end=cap_end, closed_ring=True)

    # -----------------------------------------------------------------------
    # 1. CENTRAL ARMORED SPINE WITH CARVED 3D RECESSED CROSS-BRACE CHANNEL
    # -----------------------------------------------------------------------
    def _build_central_armored_spine(b: KestrelV7Builder) -> None:
        """Sculpts Kestrel V7's curved central fuselage bridge with a carved recessed dorsal spine
        channel cradling bespoke `vdv7_kes_twin_boom_crossbrace_trough` & thermal sink bays.

        Strictly hollow around walkable Varda Stealth Ops Cabin cavity:
          X in [-6.85, +5.25], Y in [-1.82, +2.05], Z in [-0.26, +2.74]
        """
        cabin_stations = [
            (-7.60, +3.65, -3.95, -0.46, +0.62, +3.02, +1.86, -1.86, -0.28, +2.76),
            (-5.20, +3.85, -4.15, -0.52, +0.58, +3.14, +1.86, -1.86, -0.28, +2.76),
            (-1.80, +3.95, -4.25, -0.54, +0.56, +3.20, +2.06, -1.86, -0.28, +2.76),
            (+1.80, +3.90, -4.10, -0.52, +0.56, +3.18, +2.06, -1.86, -0.28, +2.76),
            (+4.80, +3.75, -3.75, -0.48, +0.54, +3.04, +1.86, -1.86, -0.28, +2.76),
            (+6.20, +3.45, -3.15, -0.38, +0.52, +2.72, +1.65, -1.55, -0.24, +2.65),
        ]

        def _hollow_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
            x, yp, ys, zb, zc, zt, yip, yis, zib, zit = st
            outer = [
                (x, ys * 0.48, zb),
                (x, ys * 0.88, zb + 0.24),
                (x, ys,        zc),
                (x, ys * 0.86, zc + 1.15),
                (x, ys * 0.48, zt - 0.10),
                (x, -0.68,     zt),
                (x, +0.68,     zt),
                (x, yp * 0.48, zt - 0.08),
                (x, yp * 0.86, zc + 1.12),
                (x, yp,        zc),
                (x, yp * 0.88, zb + 0.24),
                (x, yp * 0.48, zb),
            ]
            inner = [
                (x, yip, zib),
                (x, yip, zit),
                (x, 0.0, zit + 0.04),
                (x, yis, zit),
                (x, yis, zib),
            ]
            return outer + inner

        b.loft_sections(
            [_hollow_ring(st) for st in cabin_stations],
            mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True,
        )

        def _interp_spine(xv: float) -> tuple[float, float, float]:
            for i in range(len(cabin_stations) - 1):
                a, c = cabin_stations[i], cabin_stations[i + 1]
                if a[0] <= xv <= c[0]:
                    t = (xv - a[0]) / max(1e-6, c[0] - a[0])
                    return (_lerp(a[1], c[1], t), _lerp(a[2], c[2], t), _lerp(a[5], c[5], t))
            s = cabin_stations[0] if xv < cabin_stations[0][0] else cabin_stations[-1]
            return (s[1], s[2], s[5])

        # Recessed dark RAM bed lining the central dorsal machinery spine channel
        bed_o, bed_i = [], []
        for xv in (-7.20, -5.20, -1.80, +1.80, +4.65):
            _yp, _ys, zt = _interp_spine(xv)
            bed_i.append([(xv, -0.66, zt - 0.01), (xv, +0.66, zt - 0.01)])
            bed_o.append([(xv, -0.64, zt + 0.015), (xv, +0.64, zt + 0.015)])
        _add_thick_ribbon(b, bed_o, bed_i, mat="va_armor_ram_dark", bucket="mech")

        # Twin sleek clean-rest stepped dorsal carapace armor shoulders flanking the carved trench!
        for sy in (-1.0, +1.0):
            for x0, x1, m_slot in (
                (-7.25, -4.15, "va_hull_obsidian_slate"),
                (-3.95, +0.15, "va_hull_obsidian_slate"),
                (+0.35, +4.45, "va_hull_titanium_silver" if sy < 0 else "va_hull_obsidian_slate"),
            ):
                po, pi = [], []
                for xv in (x0, (x0 + x1) * 0.5, x1):
                    yp, ys, zt = _interp_spine(xv)
                    y_sh = abs(yp if sy > 0 else ys) * 0.50
                    ri = [(xv, sy * 0.62, zt - 0.015), (xv, sy * y_sh, zt - 0.14), (xv, sy * (y_sh + 0.34), zt - 0.30)]
                    ro = [(xv, sy * 0.68, zt + 0.145), (xv, sy * (y_sh + 0.05), zt + 0.068), (xv, sy * (y_sh + 0.38), zt - 0.18)]
                    if sy < 0:
                        ri.reverse()
                        ro.reverse()
                    pi.append(ri)
                    po.append(ro)
                _add_thick_ribbon(b, po, pi, mat=m_slot, bucket="plate")

            b.sawtooth_edge((-1.40, sy * 2.02, +3.18), 9.4, tooth_w=0.34, tooth_d=0.12, thick=0.020,
                            mat="va_hull_titanium_silver", rot=(0.0, 0.0, 0.0 if sy > 0 else math.pi))
            b.box((-1.50, sy * 1.16, +3.305), (8.20, 0.22, 0.022), "va_accent_cobalt", bucket="fine")

        b.chamfer_box((+4.58, 0.0, +3.16), (0.36, 1.44, 0.18), cut=0.05, mat="va_hull_obsidian_slate", bucket="mech")
        b.chamfer_box((-7.36, 0.0, +3.10), (0.36, 1.44, 0.18), cut=0.05, mat="va_hull_obsidian_slate", bucket="mech")
        b.registry_quad((+2.15, +1.05, +3.322), 2.25, 0.56, facing="+Z", tilt_x=-0.02, yaw_z=0.0)

        # Clean Sculpted Forward Central Prow Glacis (X = +5.95 .. +10.65)
        fwd_center_secs = [
            [
                (+5.95, -3.05, -0.38), (+5.95, -3.35, +0.52), (+5.95, -2.55, +1.96),
                (+5.95,  0.00, +2.84), (+5.95, +2.75, +2.02), (+5.95, +3.55, +0.52), (+5.95, +3.05, -0.38),
            ],
            [
                (+7.80, -2.40, -0.26), (+7.80, -2.75, +0.44), (+7.80, -1.90, +1.46),
                (+7.80,  0.20, +2.08), (+7.80, +2.65, +1.50), (+7.80, +3.18, +0.44), (+7.80, +2.68, -0.26),
            ],
            [
                (+9.45, -1.62, -0.14), (+9.45, -1.98, +0.34), (+9.45, -1.28, +0.94),
                (+9.45,  0.40, +1.28), (+9.45, +2.45, +1.02), (+9.45, +2.90, +0.36), (+9.45, +2.28, -0.14),
            ],
            [
                (+10.65, -0.85, +0.04), (+10.65, -1.15, +0.26), (+10.65, -0.55, +0.50),
                (+10.65, +0.55, +0.62), (+10.65, +1.85, +0.52), (+10.65, +2.15, +0.26), (+10.65, +1.55, +0.04),
            ],
        ]
        b.loft_sections(fwd_center_secs, mat="va_hull_obsidian_slate", bucket="heavy", cap_start=True, cap_end=True)
        b.beam((+10.65, -1.12, +0.26), (+10.65, +2.12, +0.26), 0.13, 0.16, "va_hull_titanium_silver", bucket="heavy")
        b.box((+9.15, +0.30, +1.36), (1.10, 2.05, 0.025), "va_accent_cobalt", bucket="fine", rot=(0.0, 0.34, 0.0))

        # Aft Engine Transition Tail (X = -12.9 .. -7.5)
        aft_center_secs = [
            [
                (-7.50, -3.90, -0.44), (-7.50, -4.10, +0.62), (-7.50, -3.10, +2.05),
                (-7.50,  0.00, +3.02), (-7.50, +3.00, +2.05), (-7.50, +3.70, +0.62), (-7.50, +3.50, -0.44),
            ],
            [
                (-9.60, -3.95, -0.24), (-9.60, -4.25, +0.68), (-9.60, -3.35, +1.85),
                (-9.60,  0.00, +2.68), (-9.60, +3.25, +1.88), (-9.60, +3.85, +0.66), (-9.60, +3.55, -0.26),
            ],
            [
                (-11.40, -3.75, +0.02), (-11.40, -4.15, +0.76), (-11.40, -3.20, +1.62),
                (-11.40,  0.20, +2.12), (-11.40, +3.30, +1.70), (-11.40, +3.85, +0.64), (-11.40, +3.45, -0.06),
            ],
            [
                (-12.90, -1.45, +0.28), (-12.90, -2.05, +0.72), (-12.90, -1.25, +1.34),
                (-12.90, +1.10, +1.68), (-12.90, +3.20, +1.48), (-12.90, +3.65, +0.62), (-12.90, +3.25, +0.08),
            ],
        ]
        b.loft_sections(aft_center_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

        # Ventral Belly Keel Armor & Airlock Collar Well (strictly below cabin floor Z = -0.26)
        b.chamfer_box((-0.6, 0.0, -0.54), (11.6, 3.50, 0.24), cut=0.24, mat="va_armor_ram_dark", bucket="heavy")
        b.chamfer_box((+4.20, +0.20, -0.56), (2.40, 2.40, 0.20), cut=0.32, mat="va_hull_obsidian_slate", bucket="mech")

    # -----------------------------------------------------------------------
    # 2. PORT TANDEM COCKPIT BOOM (FRAMELESS F-22/ECLIPSE BUBBLE CANOPY!)
    # -----------------------------------------------------------------------
    def _build_port_tandem_cockpit_boom(b: KestrelV7Builder) -> None:
        """Sculpts Kestrel V7's PORT Predatory Tandem Cockpit & Recon Boom (Y_bl = +3.80 m)."""
        yc = PORT_BOOM_Y

        # 1. Razor-Tapered Stealth Nose Cone strictly below -6 deg pilot downward sightline!
        nose_secs = [
            [
                (x, yc - ylo, zbel), (x, yc - ych, zch), (x, yc - ysh, zsh),
                (x, yc, zcr),
                (x, yc + ysh, zsh), (x, yc + ych, zch), (x, yc + ylo, zbel),
            ]
            for (x, ylo, ych, ysh, zbel, zch, zsh, zcr) in PORT_NOSE_STATIONS
        ]
        b.loft_sections(nose_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

        for sy in (-1.0, 1.0):
            b.beam((+12.40, yc + sy * 1.18, +0.44), (+16.35, yc + sy * 0.56, +0.42), 0.10, 0.11,
                   "va_hull_titanium_silver", bucket="heavy")
            b.beam((+16.35, yc + sy * 0.56, +0.42), (+17.80, yc + sy * 0.14, +0.44), 0.072, 0.080,
                   "va_hull_titanium_silver", bucket="mech")
        b.cylinder((+18.22, yc, +0.44), 0.025, 0.88, "va_titanium_bare", segs=14, bucket="smooth",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.chamfer_box((+14.15, yc, +0.91), (1.35, 0.82, 0.022), cut=0.012, mat="va_accent_cobalt",
                      bucket="plate", rot=(0.0, 0.11, 0.0))
        b.registry_quad((+13.95, yc + 0.80, +0.74), 1.85, 0.44, facing="+Y", tilt_x=-0.42, yaw_z=-0.16)

        # 2. Hollow U-Shaped Tandem Cockpit Tub (X = +5.10 .. +12.40 m, OPEN ABOVE SILL & LOW FORWARD LIP!)
        # Forward sill slopes smoothly down to Z = +0.88 m (below -10 deg!) with cap_end=False so NO flat vertical bulkhead blocks the HUD!
        tub_stations = [
            (+5.10, 1.48, -0.34, +0.52, +1.36, 0.80, +0.40),
            (+7.20, 1.44, -0.32, +0.52, +1.28, 0.80, +0.42),
            (+9.20, 1.36, -0.28, +0.48, +1.08, 0.78, +0.18),
            (+11.20, 1.26, -0.22, +0.46, +0.94, 0.76, +0.18),
            (+12.40, 1.18, -0.18, +0.40, +0.88, 0.72, +0.18),
        ]

        def _tub_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
            x, yo, zb, zc, zs, yi, zf = st
            return [
                (x, yc - yi, zs), (x, yc - yo * 0.78, zs + 0.02), (x, yc - yo, zc),
                (x, yc - yo * 0.78, zb + 0.12), (x, yc, zb), (x, yc + yo * 0.78, zb + 0.12),
                (x, yc + yo, zc), (x, yc + yo * 0.78, zs + 0.02), (x, yc + yi, zs),
                (x, yc + yi, zf), (x, yc - yi, zf),
            ]

        b.loft_sections([_tub_ring(st) for st in tub_stations], mat="va_hull_stealth_carbon",
                        bucket="heavy", cap_start=True, cap_end=False)
        # Flush cockpit deck plinth pad at Z = +0.20 m grounding pilot seat & HOTAS pedestal (0.00 m deck clearance!)
        b.box((+10.35, yc, +0.19), (1.80, 1.48, 0.02), "va_floor_titanium_deck", bucket="plate")
        # Low recessed glare-shield shelf strictly below Z = 0.88 m sealing cockpit footwell cleanly
        b.chamfer_box((+12.28, yc, +0.52), (0.30, 1.44, 0.68), cut=0.04, mat="va_hull_stealth_carbon", bucket="heavy")
        for sy in (-1.0, 1.0):
            b.beam((+5.20, yc + sy * 1.44, +0.52), (+12.40, yc + sy * 1.18, +0.40), 0.11, 0.13,
                   "va_hull_titanium_silver", bucket="heavy")
            b.beam((+5.60, yc + sy * 0.88, +1.30), (+12.32, yc + sy * 0.76, +0.89), 0.082, 0.092,
                   "va_hull_obsidian_slate", bucket="mech")

        # 3. Unified Frameless F-22/Eclipse Tandem Stealth Bubble Canopy (100% Clear Pilot Sightline!)
        glass_secs = [
            [
                (x, yc + ys, zs), (x, yc + ych, zch), (x, yc + yt, zt),
                (x, yc, zcl),
                (x, yc - yt, zt), (x, yc - ych, zch), (x, yc - ys, zs),
            ]
            for (x, ys, zs, ych, zch, yt, zt, zcl) in CANOPY_STATIONS
        ]
        b.loft_sections(glass_secs, mat="va_canopy_gold_glass", bucket="raw",
                        cap_start=False, cap_end=False, closed_ring=False)

        # Solid arches strictly behind pilot eye (idx 0, 2) + razor nose seal below -6 deg ray (idx 5)
        for idx, bw in ((0, 0.088), (2, 0.072), (5, 0.042)):
            x, ys, zs, ych, zch, yt, zt, zcl = CANOPY_STATIONS[idx]
            arch = [
                (x, yc - ys, zs), (x, yc - ych, zch), (x, yc - yt, zt),
                (x, yc, zcl),
                (x, yc + yt, zt), (x, yc + ych, zch), (x, yc + ys, zs),
            ]
            for k in range(len(arch) - 1):
                b.beam(arch[k], arch[k + 1], bw, bw * 1.12, "va_hull_obsidian_slate", bucket="heavy")
                if idx != 5:
                    b.beam(arch[k], arch[k + 1], bw * 0.45, bw * 1.24, "va_hull_titanium_silver", bucket="fine")

        for sy in (-1.0, +1.0):
            for i in range(len(CANOPY_STATIONS) - 1):
                a, c = CANOPY_STATIONS[i], CANOPY_STATIONS[i + 1]
                b.beam((a[0], yc + sy * a[1], a[2]), (c[0], yc + sy * c[1], c[2]),
                       0.056, 0.056, "va_hull_obsidian_slate", bucket="mech")
            for i in range(2):
                a, c = CANOPY_STATIONS[i], CANOPY_STATIONS[i + 1]
                b.beam((a[0], yc + sy * a[3], a[4]), (c[0], yc + sy * c[3], c[4]),
                       0.042, 0.046, "va_hull_obsidian_slate", bucket="mech")

        # Aft turtledeck fairing behind WSO headrest
        turtle_secs = [
            [(+2.85, yc - 1.28, +1.36), (+2.85, yc - 1.06, +2.06), (+2.85, yc - 0.56, +2.60),
             (+2.85, yc + 0.56, +2.60), (+2.85, yc + 1.06, +2.06), (+2.85, yc + 1.28, +1.36)],
            [(+5.45, yc - 0.94, +1.36), (+5.45, yc - 0.78, +1.92), (+5.45, yc - 0.40, +2.36),
             (+5.45, yc + 0.40, +2.36), (+5.45, yc + 0.78, +1.92), (+5.45, yc + 0.94, +1.36)],
            [(+6.45, yc - 0.90, +1.33), (+6.45, yc - 0.75, +1.98), (+6.45, yc - 0.38, +2.42),
             (+6.45, yc + 0.38, +2.42), (+6.45, yc + 0.75, +1.98), (+6.45, yc + 0.90, +1.33)],
        ]
        b.loft_sections(turtle_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

        # 4. Port Boom Aft Body & Carved Recessed Thermal Sink Channel (X = -12.60 .. +5.30 m)
        port_aft_secs = [
            [(-12.60, yc - 1.15, +0.02), (-12.60, yc - 1.45, +0.62), (-12.60, yc - 1.15, +1.48),
             (-12.60, yc - 0.52, +1.64), (-12.60, yc + 0.52, +1.64), (-12.60, yc + 1.08, +1.44),
             (-12.60, yc + 1.38, +0.62), (-12.60, yc + 1.05, +0.02)],
            [(-7.80, yc - 1.45, -0.34), (-7.80, yc - 1.75, +0.62), (-7.80, yc - 1.38, +1.98),
             (-7.80, yc - 0.56, +2.24), (-7.80, yc + 0.56, +2.24), (-7.80, yc + 1.24, +1.92),
             (-7.80, yc + 1.62, +0.62), (-7.80, yc + 1.26, -0.34)],
            [(-1.50, yc - 1.55, -0.44), (-1.50, yc - 1.85, +0.58), (-1.50, yc - 1.42, +2.22),
             (-1.50, yc - 0.58, +2.50), (-1.50, yc + 0.58, +2.50), (-1.50, yc + 1.28, +2.10),
             (-1.50, yc + 1.66, +0.58), (-1.50, yc + 1.32, -0.44)],
            [(+2.80, yc - 1.44, -0.38), (+2.80, yc - 1.68, +0.56), (+2.80, yc - 1.28, +2.06),
             (+2.80, yc - 0.56, +2.48), (+2.80, yc + 0.56, +2.48), (+2.80, yc + 1.22, +2.00),
             (+2.80, yc + 1.56, +0.56), (+2.80, yc + 1.24, -0.38)],
            [(+5.30, yc - 1.32, -0.34), (+5.30, yc - 1.54, +0.54), (+5.30, yc - 1.16, +1.86),
             (+5.30, yc - 0.50, +2.20), (+5.30, yc + 0.50, +2.20), (+5.30, yc + 1.16, +1.82),
             (+5.30, yc + 1.48, +0.54), (+5.30, yc + 1.18, -0.34)],
        ]
        b.loft_sections(port_aft_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

        def _port_boom_z(xv: float) -> float:
            pts = [(-12.60, 1.64), (-7.80, 2.24), (-1.50, 2.50), (+2.80, 2.48)]
            for i in range(len(pts) - 1):
                if pts[i][0] <= xv <= pts[i + 1][0]:
                    t = (xv - pts[i][0]) / (pts[i + 1][0] - pts[i][0])
                    return _lerp(pts[i][1], pts[i + 1][1], t)
            return pts[0][1] if xv < pts[0][0] else pts[-1][1]

        pb_o, pb_i = [], []
        for xv in (-10.4, -7.8, -1.5, +2.2):
            zb = _port_boom_z(xv)
            pb_i.append([(xv, yc - 0.54, zb - 0.01), (xv, yc + 0.54, zb - 0.01)])
            pb_o.append([(xv, yc - 0.52, zb + 0.015), (xv, yc + 0.52, zb + 0.015)])
        _add_thick_ribbon(b, pb_o, pb_i, mat="va_armor_ram_dark", bucket="mech")

        for sy in (-1.0, +1.0):
            co, ci = [], []
            for xv in (-10.5, -7.8, -1.5, +2.4):
                zb = _port_boom_z(xv)
                ri = [(xv, yc + sy * 0.52, zb - 0.005), (xv, yc + sy * 0.96, zb - 0.16)]
                ro = [(xv, yc + sy * 0.56, zb + 0.140), (xv, yc + sy * 1.00, zb - 0.04)]
                if sy < 0:
                    ri.reverse()
                    ro.reverse()
                ci.append(ri)
                co.append(ro)
            _add_thick_ribbon(b, co, ci, mat="va_hull_obsidian_slate", bucket="plate")

        b.chamfer_box((-3.8, yc + 1.62, +0.96), (8.2, 0.08, 0.86), cut=0.03, mat="va_hull_obsidian_slate", bucket="plate")
        b.box((-3.8, yc + 1.67, +1.22), (6.2, 0.025, 0.18), "va_accent_cobalt", bucket="fine")
        b.beam((-11.8, yc + 1.42, +0.62), (+4.8, yc + 1.50, +0.54), 0.13, 0.15, "va_hull_titanium_silver", bucket="heavy")

    # -----------------------------------------------------------------------
    # 3. STARBOARD HEAVY WEAPONS & E-WAR SENSOR BOOM
    # -----------------------------------------------------------------------
    def _build_starboard_weapons_sensor_boom(b: KestrelV7Builder) -> None:
        """Sculpts Kestrel V7's heavy STARBOARD Asymmetric Weapons & E-WAR Sensor Boom (Y_bl = -4.80 m)."""
        yc = STBD_BOOM_Y

        stbd_secs = [
            [(-11.40, yc - 1.22, +0.16), (-11.40, yc - 1.56, +0.74), (-11.40, yc - 1.18, +1.64),
             (-11.40, yc - 0.54, +1.80), (-11.40, yc + 0.54, +1.80), (-11.40, yc + 1.32, +1.68),
             (-11.40, yc + 1.78, +0.74), (-11.40, yc + 1.38, +0.12)],
            [(-5.80, yc - 1.48, -0.34), (-5.80, yc - 1.92, +0.66), (-5.80, yc - 1.42, +2.06),
             (-5.80, yc - 0.58, +2.28), (-5.80, yc + 0.58, +2.28), (-5.80, yc + 1.58, +2.10),
             (-5.80, yc + 2.02, +0.66), (-5.80, yc + 1.58, -0.36)],
            [(+1.80, yc - 1.54, -0.36), (+1.80, yc - 2.02, +0.64), (+1.80, yc - 1.46, +2.14),
             (+1.80, yc - 0.60, +2.36), (+1.80, yc + 0.60, +2.36), (+1.80, yc + 1.62, +2.16),
             (+1.80, yc + 2.06, +0.64), (+1.80, yc + 1.60, -0.36)],
            [(+8.40, yc - 1.32, -0.24), (+8.40, yc - 1.72, +0.58), (+8.40, yc - 1.24, +1.76),
             (+8.40, yc - 0.52, +1.94), (+8.40, yc + 0.52, +1.94), (+8.40, yc + 1.32, +1.74),
             (+8.40, yc + 1.64, +0.58), (+8.40, yc + 1.28, -0.24)],
            [(+11.80, yc - 0.88, -0.06), (+11.80, yc - 1.24, +0.52), (+11.80, yc - 0.86, +1.28),
             (+11.80, yc - 0.38, +1.40), (+11.80, yc + 0.38, +1.40), (+11.80, yc + 0.86, +1.28),
             (+11.80, yc + 1.20, +0.52), (+11.80, yc + 0.88, -0.06)],
            [(+13.60, yc - 0.42, +0.18), (+13.60, yc - 0.68, +0.50), (+13.60, yc - 0.44, +0.86),
             (+13.60, yc - 0.16, +0.95), (+13.60, yc + 0.16, +0.95), (+13.60, yc + 0.44, +0.86),
             (+13.60, yc + 0.68, +0.50), (+13.60, yc + 0.42, +0.18)],
        ]
        b.loft_sections(stbd_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

        def _stbd_aft_z(xv: float) -> float:
            pts = [(-11.40, 1.80), (-5.80, 2.28), (-3.80, 2.30)]
            for i in range(len(pts) - 1):
                if pts[i][0] <= xv <= pts[i + 1][0]:
                    t = (xv - pts[i][0]) / (pts[i + 1][0] - pts[i][0])
                    return _lerp(pts[i][1], pts[i + 1][1], t)
            return pts[0][1] if xv < pts[0][0] else pts[-1][1]

        sb_o, sb_i = [], []
        for xv in (-10.6, -7.8, -5.8, -4.1):
            zb = _stbd_aft_z(xv)
            sb_i.append([(xv, yc - 0.54, zb - 0.01), (xv, yc + 0.54, zb - 0.01)])
            sb_o.append([(xv, yc - 0.52, zb + 0.015), (xv, yc + 0.52, zb + 0.015)])
        _add_thick_ribbon(b, sb_o, sb_i, mat="va_armor_ram_dark", bucket="mech")

        for sy in (-1.0, +1.0):
            co, ci = [], []
            for xv in (-10.6, -5.8, -4.0):
                zb = _stbd_aft_z(xv)
                ri = [(xv, yc + sy * 0.52, zb - 0.005), (xv, yc + sy * 1.05, zb - 0.14)]
                ro = [(xv, yc + sy * 0.56, zb + 0.140), (xv, yc + sy * 1.08, zb - 0.02)]
                if sy < 0:
                    ri.reverse()
                    ro.reverse()
                ci.append(ri)
                co.append(ro)
            _add_thick_ribbon(b, co, ci, mat="va_hull_obsidian_slate", bucket="plate")

        # Armored gun prow muzzle collar + twin long-range rail/autocannon barrels
        b.chamfer_box((+13.55, yc, +0.54), (0.36, 1.12, 0.64), cut=0.10, mat="va_armor_ram_dark", bucket="heavy")
        for dy_b in (-0.28, +0.28):
            b.cylinder((+14.55, yc + dy_b, +0.56), 0.072, 1.95, "va_hull_obsidian_slate", segs=18, bucket="mech",
                       rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((+15.65, yc + dy_b, +0.56), 0.048, 0.65, "va_titanium_heatblued", segs=16, bucket="fine",
                       rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((+15.92, yc + dy_b, +0.56), 0.068, 0.044, 0.14, "va_titanium_bare", segs=16, bucket="fine",
                   rot=(0.0, math.pi * 0.5, 0.0))

        b.beam((-10.8, yc - 1.58, +0.72), (+11.8, yc - 1.24, +0.52), 0.14, 0.16, "va_hull_titanium_silver", bucket="heavy")
        for sy in (-1.0, +1.0):
            ro_s, ri_s = [], []
            for xv, z_top in ((+3.2, 2.26), (+6.6, 2.04), (+9.6, 1.66)):
                ri = [(xv, yc + sy * 0.44, z_top - 0.02), (xv, yc + sy * 0.92, z_top - 0.18)]
                ro = [(xv, yc + sy * 0.48, z_top + 0.10), (xv, yc + sy * 0.96, z_top - 0.08)]
                if sy < 0:
                    ri.reverse()
                    ro.reverse()
                ri_s.append(ri)
                ro_s.append(ro)
            _add_thick_ribbon(b, ro_s, ri_s, mat="va_hull_obsidian_slate", bucket="plate")
        b.box((+6.4, yc - 0.72, +2.06), (3.80, 0.24, 0.025), "va_accent_cobalt", bucket="fine", rot=(0.0, 0.09, 0.0))
        b.registry_quad((+6.2, yc - 1.66, +1.36), 2.30, 0.54, facing="-Y", tilt_x=0.38)

        # Towering Folding High-Gain E-WAR Radar Blade Fin (Iconic Kestrel Asymmetric Silhouette!)
        fin_hinge_y = yc - 0.68
        for hx in (-2.4, -0.6, +1.2):
            b.cylinder((hx, fin_hinge_y, +2.46), 0.15, 0.82, "va_titanium_bare", segs=20, bucket="mech",
                       rot=(0.0, math.pi * 0.5, 0.0))
        fin_secs = [
            (+2.45, +2.55, -0.35, -3.90,  0.00, 0.24),
            (+3.45, +1.35, -1.05, -4.45, -0.18, 0.19),
            (+4.55, -0.15, -1.90, -4.95, -0.38, 0.14),
            (+5.55, -1.75, -2.85, -5.25, -0.56, 0.08),
        ]
        blade_rings = []
        for z, xle, xm, xte, yoff, ht in fin_secs:
            yy = fin_hinge_y + yoff
            blade_rings.append([(xle, yy, z), (xm, yy - ht, z), (xte, yy, z), (xm, yy + ht, z)])
        b.loft_sections(blade_rings, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)
        b.beam((+2.55, fin_hinge_y, +2.45), (-1.75, fin_hinge_y - 0.56, +5.55), 0.12, 0.14,
               "va_hull_titanium_silver", bucket="heavy")
        b.chamfer_box((-1.55, fin_hinge_y - 0.31, +4.05), (3.10, 0.34, 0.42), cut=0.04,
                      mat="va_accent_cobalt", bucket="plate", rot=(0.17, 0.0, 0.0))
        b.chamfer_box((-3.35, fin_hinge_y - 0.56, +5.60), (3.55, 0.24, 0.22), cut=0.06,
                      mat="va_hull_obsidian_slate", bucket="mech")
        b.box((-1.58, fin_hinge_y - 0.56, +5.60), (0.14, 0.16, 0.12), "va_emi_ice_cyan", bucket="raw")

    # -----------------------------------------------------------------------
    # 4. 2.2:1 ASYMMETRIC CRESCENT GULL WINGS & WALKABLE CABIN SHELL
    # -----------------------------------------------------------------------
    def _build_asymmetric_crescent_gull_wings(b: KestrelV7Builder) -> None:
        """Sculpts Kestrel V7's clean breathable 2.2:1 Asymmetric Crescent Gull Wings & interior shell."""
        def _wing_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
            y, xle, xc, xte, zle, zt, zb, zte = st
            return [(xle, y, zle), (xc, y, zt), (xte, y, zte), (xc, y, zb)]

        # 1. Starboard Long High-Altitude Recon Crescent Wing (Y = -5.6 -> -18.15 m)
        stbd_wing_stations = [
            (-5.60,  +5.40, +0.40, -6.20,  +0.58, +1.56, +0.06, +0.52),
            (-7.60,  +3.60, -0.60, -6.60,  +0.84, +1.46, +0.44, +0.78),
            (-9.80,  +1.40, -1.95, -7.20,  +1.12, +1.56, +0.78, +1.04),
            (-13.40, -2.20, -4.55, -8.50,  +0.62, +0.94, +0.40, +0.58),
            (-17.20, -6.10, -7.65, -9.85,  +0.10, +0.30,  0.00, +0.08),
            (-18.15, -7.50, -8.55, -10.25, -0.46, -0.30, -0.50, -0.44),
        ]
        b.loft_sections([_wing_ring(st) for st in stbd_wing_stations], mat="va_hull_stealth_carbon",
                        bucket="heavy", cap_start=True, cap_end=True)
        for i in range(len(stbd_wing_stations) - 1):
            a, c = stbd_wing_stations[i], stbd_wing_stations[i + 1]
            b.beam((a[1], a[0], a[4]), (c[1], c[0], c[4]), 0.13 if i < 3 else 0.085,
                   0.14 if i < 3 else 0.095, "va_hull_titanium_silver", bucket="heavy")

        # Flush Stepped Wing-Conformed Aerospace Armor Plates + Recessed Cooling Louvers & RCS Wells (Starboard Crescent Wing!)
        b.chamfer_box((-2.25, -9.80, +1.02), (6.40, 0.94, 0.64), cut=0.14, mat="va_hull_obsidian_slate", bucket="heavy")
        b.box((-1.60, -9.80, +1.355), (4.60, 0.36, 0.025), "va_accent_cobalt", bucket="fine")
        stbd_inlay = []
        for y_i, xle_i, xc_i, xte_i, zle_i, zt_i, _zb_i, zte_i in stbd_wing_stations[1:4]:
            xa, za = _lerp(xle_i, xc_i, 0.48), _lerp(zle_i, zt_i, 0.48)
            xb, zb_u = _lerp(xc_i, xte_i, 0.46), _lerp(zt_i, zte_i, 0.46)
            stbd_inlay.append(list(reversed([
                (xa, y_i, za + 0.005), (xc_i, y_i, zt_i + 0.005), (xb, y_i, zb_u + 0.005),
                (xb, y_i, zb_u + 0.036), (xc_i, y_i, zt_i + 0.038), (xa, y_i, za + 0.036),
            ])))
        b.loft_sections(stbd_inlay, mat="va_hull_obsidian_slate", bucket="plate", cap_start=True, cap_end=True)
        # Recessed thermal louver pocket & conformal RCS thruster well on starboard crescent wing
        b.chamfer_box((-1.15, -7.65, +1.44), (2.20, 0.72, 0.05), cut=0.02, mat="va_armor_ram_dark", bucket="mech",
                      rot=(-0.10, 0.0, 0.0))
        for lv in range(-3, 4):
            b.box((-1.15 + lv * 0.28, -7.65, +1.465), (0.06, 0.56, 0.022), "va_titanium_bare", bucket="fine")
        b.chamfer_box((-5.20, -14.10, +0.86), (0.68, 0.44, 0.045), cut=0.015, mat="va_armor_ram_dark", bucket="mech",
                      rot=(0.14, 0.0, 0.40))
        for dx_n in (-0.15, +0.15):
            b.cylinder((-5.20 + dx_n, -14.10, +0.88), 0.044, 0.028, "va_titanium_bare", segs=12, bucket="fine")
        b.box((-8.15, -18.18, -0.40), (0.62, 0.06, 0.08), "va_emi_hud_green", bucket="raw")

        # 2. Port Short Aggressive Strike Winglet (Y = +4.6 -> +10.75 m)
        port_wing_stations = [
            (+4.60,  +3.80, -0.60, -6.80, +0.54, +1.48, +0.06, +0.50),
            (+6.80,  +1.60, -1.90, -7.20, +0.76, +1.32, +0.42, +0.72),
            (+9.20,  -1.20, -3.70, -7.90, +0.48, +0.84, +0.28, +0.46),
            (+10.75, -3.35, -5.00, -8.35, +0.24, +0.46, +0.14, +0.22),
        ]
        b.loft_sections([list(reversed(_wing_ring(st))) for st in port_wing_stations],
                        mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)
        for i in range(len(port_wing_stations) - 1):
            a, c = port_wing_stations[i], port_wing_stations[i + 1]
            b.beam((a[1], a[0], a[4]), (c[1], c[0], c[4]), 0.125, 0.135, "va_hull_titanium_silver", bucket="heavy")

        b.chamfer_box((-2.20, +6.95, +0.76), (5.20, 0.76, 0.54), cut=0.12, mat="va_hull_obsidian_slate", bucket="heavy")
        b.box((-2.10, +6.95, +1.045), (3.80, 0.32, 0.025), "va_accent_cobalt", bucket="fine")
        port_inlay = []
        for y_i, xle_i, xc_i, xte_i, zle_i, zt_i, _zb_i, zte_i in port_wing_stations[1:3]:
            xa, za = _lerp(xle_i, xc_i, 0.48), _lerp(zle_i, zt_i, 0.48)
            xb, zb_u = _lerp(xc_i, xte_i, 0.46), _lerp(zt_i, zte_i, 0.46)
            port_inlay.append([
                (xa, y_i, za + 0.005), (xc_i, y_i, zt_i + 0.005), (xb, y_i, zb_u + 0.005),
                (xb, y_i, zb_u + 0.034), (xc_i, y_i, zt_i + 0.036), (xa, y_i, za + 0.034),
            ])
        b.loft_sections(port_inlay, mat="va_hull_obsidian_slate", bucket="plate", cap_start=True, cap_end=True)
        # Conformal recessed RCS pocket on port winglet
        b.chamfer_box((-3.85, +9.30, +0.82), (0.64, 0.42, 0.042), cut=0.015, mat="va_armor_ram_dark", bucket="mech",
                      rot=(-0.16, 0.0, -0.40))
        for dx_n in (-0.14, +0.14):
            b.cylinder((-3.85 + dx_n, +9.30, +0.84), 0.042, 0.026, "va_titanium_bare", segs=12, bucket="fine")
        b.box((-4.55, +10.78, +0.28), (0.58, 0.06, 0.08), "va_emi_red", bucket="raw")

        # 3. Structural Landing Gear Wheel-Well Sponsons
        for gx, gy, gw in (
            (+10.20, PORT_BOOM_Y, 0.92),
            (-4.60,  PORT_BOOM_Y, 1.04),
            (-3.80,  STBD_BOOM_Y, 1.04),
            (+5.80,  STBD_BOOM_Y, 0.92),
        ):
            b.chamfer_box((gx, gy, -0.22), (1.75, gw, 0.44), cut=0.12, mat="va_armor_ram_dark", bucket="heavy")
            b.ring((gx, gy, -0.44), 0.36, 0.22, 0.10, "va_titanium_bare", segs=18, bucket="mech")

        # 4. Walkable Varda Stealth Ops Cabin Enclosure Bulkheads (100% preserved!)
        b.chamfer_box((0.0, -1.44, +0.96), (3.16, 0.64, 0.06), cut=0.015, mat="va_int_frame_carbon", bucket="plate")
        b.chamfer_box((0.0, -1.80, +1.30), (3.44, 0.12, 2.66), cut=0.02, mat="va_int_frame_carbon", bucket="heavy")
        b.chamfer_box((0.0, -1.48, +2.24), (3.24, 0.66, 0.62), cut=0.03, mat="va_int_wall_slate", bucket="plate")
        for sx_end in (-1.68, +1.68):
            b.chamfer_box((sx_end, -1.46, +1.30), (0.24, 0.66, 2.62), cut=0.03, mat="va_int_frame_carbon", bucket="heavy")
        b.chamfer_box((-7.15, 0.0, +1.32), (0.24, 3.60, 2.86), cut=0.04, mat="va_int_frame_carbon", bucket="heavy")
        b.chamfer_box((+5.25, -0.55, +1.32), (0.22, 2.50, 2.84), cut=0.04, mat="va_int_wall_slate", bucket="heavy")
        b.chamfer_box((+5.10, +1.42, +0.16), (1.40, 1.15, 0.32), cut=0.04, mat="va_floor_titanium_deck", bucket="plate")

    # -----------------------------------------------------------------------
    # 5. SPLIT VENTRAL AIRLOCK HATCH & WALKABLE COLLISION PROXY (`kestrel_v7_c.glb`)
    # -----------------------------------------------------------------------
    def _build_kestrel_v7_ventral_hatch_part(
        partitioner: V7PartPartitioner,
        va_mats: dict[str, bpy.types.Material],
    ) -> None:
        """Builds Kestrel V7's articulated ventral airlock pressure hatch (open downward from aft hinge)."""
        uv_proj = lambda mesh_data: project_herringbone_torus_uvs(mesh_data, uv_per_meter=0.50, cylindrical_wrap=False)
        hb = KestrelV7Builder("kestrel_v7_ventral_airlock_hatch")
        # Built hanging open (-5 deg fwd of vertical) below hinge (+3.15, +0.05, -0.58) so clearance stays above GROUND_Z (-1.65)
        hb.push_tr((+3.15, +0.05, -0.58), (0.0, math.radians(-5.0), 0.0))
        hb.chamfer_box((0.0, 0.0, -0.50), (0.10, 1.24, 1.00), cut=0.024, mat="va_hull_stealth_carbon", bucket="heavy")
        hb.chamfer_box((-0.048, 0.0, -0.50), (0.026, 1.12, 0.88), cut=0.012, mat="va_hull_obsidian_slate", bucket="plate")
        hb.chamfer_box((+0.046, 0.0, -0.50), (0.024, 1.16, 0.92), cut=0.012, mat="va_int_frame_carbon", bucket="mech")
        for rz in (-0.20, -0.50, -0.80):
            hb.box((+0.058, 0.0, rz), (0.018, 1.04, 0.048), "va_titanium_bare", bucket="fine")
        for sy_dog in (-0.56, +0.56):
            hb.box((+0.032, sy_dog, -0.96), (0.055, 0.08, 0.065), "va_titanium_bare", bucket="fine")
        hb.box((0.0, 0.0, -0.02), (0.12, 1.18, 0.06), "va_titanium_bare", bucket="mech")
        hb.box((+0.056, 0.0, -0.92), (0.014, 0.42, 0.022), "va_emi_ice_cyan", bucket="raw")
        hb.pop_xform()
        partitioner.add_builder("ventral_airlock_hatch", hb, va_mats, uv_proj_fn=uv_proj)

    def _build_kestrel_v7_ventral_hatch_collision_mesh(
        va_mats: dict[str, bpy.types.Material],
    ) -> bpy.types.Object:
        """Moving simple-block collision proxy for Kestrel V7's ventral airlock hatch (`kestrel_v7_ventral_airlock_hatch_c.glb`)."""
        cb = ShipKitBuilder("kestrel_v7_ventral_airlock_hatch_collision", slots=KESTREL_V7_SLOTS)
        cb.push_tr((+3.15, +0.05, -0.58), (0.0, math.radians(-5.0), 0.0))
        cb.box((0.0, 0.0, -0.50), (0.14, 1.24, 1.00), "va_armor_ram_dark", bucket="raw")
        cb.pop_xform()
        return cb.finish(va_mats)

    def _build_kestrel_v7_collision_mesh(
        va_mats: dict[str, bpy.types.Material],
        *,
        include_moving_parts: bool = True,
    ) -> bpy.types.Object:
        """Watertight walkable interior + exterior collision proxy (`kestrel_v7_c.glb`)."""
        cb = ShipKitBuilder("kestrel_v7_collision", slots=KESTREL_V7_SLOTS)
        # Walkable central cabin floor & roof (keeping Y <= +1.2 solid under airlock vestibule while opening port ladder well!)
        cb.box((-1.65, 0.0, -0.24), (10.1, 4.40, 0.44), "va_armor_ram_dark", bucket="raw")
        cb.box((+4.15, -0.50, -0.24), (1.50, 3.40, 0.44), "va_armor_ram_dark", bucket="raw")
        cb.box((+5.40, 0.0, -0.24), (1.00, 4.40, 0.44), "va_armor_ram_dark", bucket="raw")
        cb.box((-0.90, 0.0, +2.98), (13.6, 4.40, 0.42), "va_armor_ram_dark", bucket="raw")
        cb.box((-0.90, -2.55, +1.32), (13.4, 1.40, 2.80), "va_armor_ram_dark", bucket="raw")
        # Port cabin wall split around ventral airlock boarding ladder opening (X in [+3.4,+4.9] open!)
        cb.box((-2.10, +2.55, +1.32), (11.0, 1.40, 2.80), "va_armor_ram_dark", bucket="raw")
        cb.box((+5.35, +2.55, +1.32), (0.90, 1.40, 2.80), "va_armor_ram_dark", bucket="raw")
        # Port tandem cockpit boom & Starboard heavy weapons boom
        cb.box((+1.50, PORT_BOOM_Y, +0.96), (29.5, 2.80, 2.20), "va_armor_ram_dark", bucket="raw")
        cb.box((+0.80, STBD_BOOM_Y, +0.96), (26.5, 3.20, 2.40), "va_armor_ram_dark", bucket="raw")
        # Asymmetric 2.2:1 crescent gull wings & towering radar blade fin
        cb.box((-2.80, -11.80, +0.64), (8.80, 12.60, 0.64), "va_armor_ram_dark", bucket="raw")
        cb.box((-2.20, +7.65,  +0.78), (6.40, 6.20,  0.56), "va_armor_ram_dark", bucket="raw")
        cb.box((-1.60, STBD_BOOM_Y - 0.90, +4.00), (5.20, 0.48, 3.20), "va_armor_ram_dark", bucket="raw")
        # Quad grounded landing struts (omitted when split_parts=True -> ZERO ghost collision!)
        if include_moving_parts:
            for gx, gy in ((+10.20, PORT_BOOM_Y), (-4.60, PORT_BOOM_Y), (-3.80, STBD_BOOM_Y), (+5.80, STBD_BOOM_Y)):
                cb.box((gx, gy, GROUND_Z * 0.5 - 0.15), (0.85, 0.85, abs(GROUND_Z) - 0.30), "va_armor_ram_dark", bucket="raw")
        return cb.finish(va_mats)

    # -----------------------------------------------------------------------
    # 6. KIT CACHES & MASTER ASSEMBLY
    # -----------------------------------------------------------------------
    def _get_va_mesh(
        part_id: str,
        va_mats: dict[str, bpy.types.Material],
        cache: dict[str, bpy.types.Mesh],
    ) -> bpy.types.Mesh:
        key = f"kes7_va__{part_id}"
        m = cache.get(key)
        if m is not None:
            return m
        obj, _sockets = build_va_part(part_id, mats=va_mats, livery="stealth")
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

    def build_kestrel_v7_scene(
        scene: bpy.types.Scene,
        kit_cache: dict[str, bpy.types.Mesh] | None = None,
        export_glb: bool = True,
        export_kit: bool = False,
        out_dir: str = KESTREL_V7_OUT_DIR,
        split_parts: bool = False,
    ) -> tuple[list[bpy.types.Object], dict[str, Any]]:
        """Assembles Kestrel V7 (Have-Glass V twin-boom gunship + 19 bespoke `vdv7_kes_*` assemblies).

        When ``split_parts=True`` (opt-in Phase A Track A1), the 4 asymmetric gear struts,
        retractable boarding ladder, and hinged ventral airlock hatch (+ simple collider) are
        exported under ``parts/kestrel_v7_<part>.glb`` with zero triangle loss while default
        ``split_parts=False`` remains 100% backwards-compatible monolithic.
        """
        os.makedirs(out_dir, exist_ok=True)
        va_mats, kit_mats = build_kestrel_v7_materials(out_dir)
        if kit_cache is None:
            kit_cache = {}

        if export_kit:
            _man, exported_meshes = build_and_export_varda_aurelian_v7_bespoke_kit(
                out_dir=VARDA_AURELIAN_V7_EXT_OUT_DIR, mats=kit_mats, keep_meshes=True, only_prefix="vdv7_"
            )
            kit_cache.update(exported_meshes)

        partitioner: V7PartPartitioner | None = (
            V7PartPartitioner(build_kestrel_v7_articulation_plan(), out_dir) if split_parts else None
        )
        objs: list[bpy.types.Object] = []
        used_va_parts: set[str] = set()

        # 1. Sculpted Asymmetric Twin-Boom Airframe w/ 4K Herringbone-Torus UV Projection
        b = KestrelV7Builder("kestrel_v7_airframe")
        _build_central_armored_spine(b)
        _build_port_tandem_cockpit_boom(b)
        _build_starboard_weapons_sensor_boom(b)
        _build_asymmetric_crescent_gull_wings(b)
        airframe_obj = b.finish(va_mats)
        project_herringbone_torus_uvs(airframe_obj.data, uv_per_meter=0.50, cylindrical_wrap=False)
        objs.append(airframe_obj)

        if partitioner is not None:
            _build_kestrel_v7_ventral_hatch_part(partitioner, va_mats)

        # 2. Place All 19 Hull-Conformed Bespoke `vdv7_kes_*` Exterior Assemblies (ZERO generic stamps!)
        for spec in KESTREL_V7_BESPOKE_PLACEMENTS:
            if split_parts and spec["name"] == "stbd_chin_autocannon":
                # Guard ONLY the articulated ventral chin turret pod at (+10.45, STBD_BOOM_Y, -0.44) when
                # split_parts=True (replaced by `SM_kestrel_v7_turret_stbd_chin_rotary_pod_{base,guns}`),
                # keeping Kestrel's 2 fixed starboard cheek guns intact!
                continue
            mesh = get_varda_aurelian_bespoke_part_mesh(spec["part_id"], kit_mats, kit_cache, prefix="vdv7")
            ob = _spawn(
                scene, mesh, f"kes7_bespoke_{spec['name']}",
                tuple(spec["pos"]), tuple(spec["rot_deg"]), tuple(spec["scale"]),
            )
            objs.append(ob)

        def place_va(
            pid: str,
            name: str,
            pos: tuple[float, float, float],
            rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
            scale: float | tuple[float, float, float] = 1.0,
            bucket: str | None = None,
        ) -> bpy.types.Object:
            used_va_parts.add(pid)
            mesh = _get_va_mesh(pid, va_mats, kit_cache)
            ob = _spawn(scene, mesh, f"kes7_{name}", pos, rot_deg, scale)
            if partitioner is not None and bucket is not None:
                partitioner.add_object(bucket, ob)
            else:
                objs.append(ob)
            return ob

        # 3. Core Varda Structural Airframe Hardware & Quad Grounded Stealth Landing Struts
        place_va("va_ext_chin_eoir_sensor_pod", "chin_eoir_port",      (+13.20, PORT_BOOM_Y, -0.26), (0, 0, 0), 1.38)
        place_va("va_ext_cantilever_v_tail_fin","vtail_port_aft",      (-9.85,  +2.75, +1.82),       (0, 0, 0), 1.68)
        place_va("va_ext_swept_wingtip_rcs",    "wingtip_rcs_port",    (-5.45, +11.10, +0.16),       (0, 0, 0), 1.32)
        place_va("va_ext_external_service_pod", "recon_pod_stbd_wing", (-2.25,  -9.80, -0.08),       (0, 0, 0), 1.22)
        place_va("va_ext_lerx_chine_strake",    "lerx_stbd_root",      (+5.35,  -6.30, +0.36),       (0, 0, 0), 1.48)

        for g_name, gx, gy, gscale in (
            ("gear_nose_port", +10.20, PORT_BOOM_Y, 1.06),
            ("gear_main_port",  -4.60, PORT_BOOM_Y, 1.10),
            ("gear_main_stbd",  -3.80, STBD_BOOM_Y, 1.10),
            ("gear_fore_stbd",  +5.80, STBD_BOOM_Y, 1.06),
        ):
            g_ob = place_va("va_ext_stealth_landing_gear", g_name, (gx, gy, GROUND_Z), (0, 0, 90), gscale, bucket=g_name)
            _ground_object_z(g_ob, GROUND_Z)

        # 4. Tandem Twin-Seat Stealth Cockpit (`va_cockpit_*` on Port Boom — 100% Unobstructed Pilot POV!)
        # Canonical ergonomic standards: scale=1.00, effective backrest rake=16 deg (30 - 14), HOTAS +0.30 m fwd!
        place_va("va_cockpit_ejection_seat",     "pilot_seat",      PILOT_SEAT_POS,               (0, -14, -90), 1.00)
        place_va("va_cockpit_sidestick_hotas",   "pilot_hotas",     (+10.48, PORT_BOOM_Y, +0.20), (0, 0, -90),   1.00)
        place_va("va_cockpit_holo_hud_dash",     "pilot_hud_dash",  (+11.12, PORT_BOOM_Y, +0.18), (0, 0, -90),   0.80)
        place_va("va_cockpit_ejection_seat",     "wso_seat",        (+7.28,  PORT_BOOM_Y, +0.44), (0, -14, -90), 1.00)
        place_va("va_cockpit_wso_rear_station",  "wso_console",     (+8.32,  PORT_BOOM_Y, +0.44), (0, 0, -90),  0.92)
        place_va("va_cockpit_avionics_firewall", "cockpit_firewall",(+6.15,  PORT_BOOM_Y, +0.42), (0, 0, -90),  0.96)

        # 5. Walkable Twin-Crew Varda Stealth Ops Cabin (`va_int_*` + `va_sys_*` — 100% Preserved!)
        for cx in (-6.0, -4.0, -2.0, 0.0, +2.0, +4.0):
            place_va("va_int_floor_grate_spine_2m",     f"cabin_floor_{cx:+.0f}", (cx, 0.0, 0.0))
            place_va("va_int_ceiling_stealth_spine_2m", f"cabin_ceil_{cx:+.0f}",  (cx, 0.0, 0.0))

        place_va("va_int_corridor_stealth_rib_2m", "wall_port_aft1", (-6.0, +1.20, 0.0))
        place_va("va_int_corridor_stealth_rib_2m", "wall_port_aft2", (-4.0, +1.20, 0.0))
        place_va("va_int_corridor_stealth_rib_2m", "wall_port_mid",  (-2.0, +1.20, 0.0))
        place_va("va_int_crew_jumpseat_pod_2m",    "crew_jumpseat",  ( 0.0, +1.56, 0.0))
        place_va("va_int_corridor_stealth_rib_2m", "wall_port_fwd",  (+2.0, +1.20, 0.0))
        place_va("va_sys_conduit_flush_run_2m",    "conduit_port",   (+2.0, +1.18, +0.62))
        place_va("va_sys_relay_fuse_panel",        "fuse_panel_port",(+1.56, +1.16, +0.96))

        place_va("va_int_corridor_stealth_rib_2m", "wall_stbd_aft1", (-6.0, -1.20, 0.0), (0, 0, 180))
        place_va("va_int_corridor_stealth_rib_2m", "wall_stbd_aft2", (-4.0, -1.20, 0.0), (0, 0, 180))
        place_va("va_int_corridor_stealth_rib_2m", "wall_stbd_mid",  (-2.0, -1.20, 0.0), (0, 0, 180))
        place_va("va_sys_conduit_flush_run_2m",    "conduit_stbd_lo",(-2.0, -1.18, +0.62), (0, 0, 180))
        place_va("va_int_corridor_stealth_rib_2m", "wall_stbd_fwd",  (+4.0, -1.20, 0.0), (0, 0, 180))
        place_va("va_sys_conduit_flush_run_2m",    "conduit_stbd_hi",( 0.0, -1.20, +2.04), (0, 0, 180))

        rack_xs = (-1.00, 0.00, +1.00)
        lo_mods = ("va_sys_power_core_s1", "va_sys_shield_emitter_s1", "va_sys_cryo_cooler_s1")
        hi_mods = ("va_sys_capacitor_cell_s1", "va_sys_recon_avionics_pack", "va_sys_life_support_compact")
        for rx, lo_id, hi_id in zip(rack_xs, lo_mods, hi_mods):
            place_va(lo_id, f"bay_{lo_id}", (rx, -1.42, +0.06), (0, 0, 180))
            place_va(hi_id, f"bay_{hi_id}", (rx, -1.42, +1.00), (0, 0, 180))

        place_va("va_int_bulkhead_chevron_door_2m", "bulkhead_aft_eng", (-3.25, 0.0, 0.0))
        place_va("va_int_bulkhead_chevron_door_2m", "bulkhead_fwd_air", (+3.05, 0.0, 0.0))
        place_va("va_sys_engine_manifold_s2",       "engine_manifold_s2", (-6.15,  0.00, 0.0), (0, 0, +90))
        place_va("va_sys_jump_spool_s1",            "jump_spool_s1",      (-4.65, -0.78, 0.0), (0, 0, +135))
        place_va("va_sys_conduit_flush_run_2m",     "conduit_aft_port",   (-4.80, +1.18, +2.04))
        place_va("va_sys_relay_fuse_panel",         "fuse_panel_aft",     (-4.65, +1.16, +0.96))
        place_va("va_sys_relay_fuse_panel",         "fuse_panel_airlock", (+4.15, -1.16, +0.96), (0, 0, 180))
        place_va("va_int_airlock_ventral_collar",   "ventral_airlock",    (+4.15, +0.05, -0.52), (0, 0, 0), 1.0)
        lad_ob = place_va(
            "va_int_boarding_ladder_retractable",
            "boarding_ladder",
            (+4.15, +1.85, GROUND_Z),
            (0, 0, 180),
            0.92,
            bucket="boarding_ladder",
        )
        _ground_object_z(lad_ob, GROUND_Z)

        # 6. Strict Zero-Clearcoat & 3D BVH Pilot Sightline Audits + GLB/Collision/Report Export
        audit_objs = objs + (partitioner.all_part_objects() if partitioner is not None else [])
        bpy.context.view_layer.update()
        cc_audit = enforce_and_audit_zero_clearcoat_objs(audit_objs)
        sight_audit = audit_cockpit_sightline(
            audit_objs,
            PILOT_EYE_POS,
            yaw_range_deg=(-24.0, +24.0),
            pitch_range_deg=(-6.0, +14.0),
            ignore_mat_substrings=("canopy", "glass", "emi_"),
            max_dist=30.0,
        )

        if not cc_audit["zero_clearcoat_pass"]:
            raise RuntimeError(f"Kestrel V7 clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")
        if not sight_audit["center_cone_clear"] or float(sight_audit["clear_pct"]) < 95.0:
            raise RuntimeError(
                f"Kestrel V7 pilot BVH sightline FAILED: clear_pct={sight_audit['clear_pct']}% "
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

        glb_path = os.path.join(out_dir, "kestrel_v7_hull_static.glb" if split_parts else "kestrel_v7.glb")
        col_glb_path = os.path.join(out_dir, "kestrel_v7_c.glb")
        glb_info: dict[str, Any] = {}
        col_glb_info: dict[str, Any] = {}
        articulation_export: dict[str, Any] | None = None

        if export_glb:
            if partitioner is None:
                export_objs_glb(objs, glb_path)
                glb_info = inspect_glb_materials(glb_path)

            col_obj = _build_kestrel_v7_collision_mesh(va_mats, include_moving_parts=not split_parts)
            hatch_col_obj = _build_kestrel_v7_ventral_hatch_collision_mesh(va_mats) if partitioner is not None else None
            try:
                export_objs_glb([col_obj], col_glb_path)
                col_glb_info = inspect_glb_materials(col_glb_path)
                col_glb_info["valid_collision_mesh"] = True
                if partitioner is not None:
                    if hatch_col_obj is not None:
                        partitioner.add_collider_object("ventral_airlock_hatch", hatch_col_obj)
                    articulation_export = partitioner.export_all(objs, expected_total_tris=total_tris)
                    glb_info = articulation_export.get("static_hull_glb_info") or {}
            finally:
                for tmp_col in (col_obj, hatch_col_obj):
                    if tmp_col is None:
                        continue
                    me_c = tmp_col.data
                    bpy.data.objects.remove(tmp_col, do_unlink=True)
                    if me_c is not None and me_c.users == 0:
                        bpy.data.meshes.remove(me_c)

        report = build_kestrel_v7_report_dict(
            total_tris=total_tris,
            object_count=len(audit_objs),
            used_va_parts=sorted(used_va_parts),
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
            rep_path = os.path.join(out_dir, "kestrel_v7_report.json")
            with open(rep_path, "w", encoding="utf-8") as fh:
                json.dump(report, fh, indent=2)
            print(
                f"[build_kestrel_v7] EXPORTED {glb_path} + kestrel_v7_c.glb | {total_tris:,d} tris | "
                f"split_parts={split_parts} | {len(KESTREL_V7_BESPOKE_PLACEMENTS)} bespoke vdv7_kes_* parts | "
                f"L={report['length']}m W={report['width']}m H={report['height']}m | "
                f"clearcoat_pass={cc_audit['zero_clearcoat_pass']} | "
                f"cockpit_clear={sight_audit['clear_pct']}% (center={sight_audit['center_cone_clear']})",
                flush=True,
            )

        return audit_objs, report

    # -----------------------------------------------------------------------
    # 7. 6-ANGLE BRUTAL VISUAL INSPECTION STUDIO (< 240 KB EACH + 6-UP SHEET!)
    # -----------------------------------------------------------------------
    def _add_kestrel_v7_interior_lights(scene: bpy.types.Scene) -> None:
        add_v7_point(scene, "K7_PilotHUD",  (+10.85, PORT_BOOM_Y, +1.18), 32.0, (0.20, 0.92, 0.58), 0.18, hide_glossy=True)
        add_v7_point(scene, "K7_PilotFill", (+10.05, PORT_BOOM_Y + 0.35, +1.68), 64.0, (0.90, 0.95, 1.0), 0.28, hide_glossy=True)
        add_v7_point(scene, "K7_WSOGlow",   (+8.15,  PORT_BOOM_Y, +1.36), 44.0, (0.24, 0.80, 0.96), 0.22, hide_glossy=True)
        add_v7_point(scene, "K7_WSOFill",   (+7.10,  PORT_BOOM_Y + 0.32, +1.85), 76.0, (0.92, 0.96, 1.0), 0.30, hide_glossy=True)
        for lx in (-2.0, 0.0, +2.0):
            add_v7_area(scene, f"K7_SpineTop_{lx:+.0f}", (lx, 0.0, 2.28), (lx, 0.0, 0.0), 95.0, (0.86, 0.94, 1.0), 1.4, 0.55, hide_glossy=True)
        add_v7_area(scene, "K7_RackWash", (0.0, +0.35, 1.72), (0.0, -1.35, 0.92), 165.0, (0.94, 0.97, 1.0), 2.6, 0.85, hide_glossy=True)
        add_v7_point(scene, "K7_Jumpseat",   (0.0, +0.85, 1.56), 115.0, (0.86, 0.94, 1.0), 0.32, hide_glossy=True)
        add_v7_point(scene, "K7_EngMan",     (-4.95, 0.0, 1.38), 260.0, (0.18, 0.68, 1.0), 0.45, hide_glossy=True)
        add_v7_point(scene, "K7_PowerWarm",  (-1.00, -0.82, 0.56), 55.0, (0.96, 0.74, 0.34), 0.28, hide_glossy=True)
        add_v7_point(scene, "K7_TrenchGlow", (0.0, 0.0, -0.05), 38.0, (0.20, 0.84, 1.0), 0.24, hide_glossy=True)

    def render_kestrel_v7_inspection_studio(
        scene: bpy.types.Scene,
        report: dict[str, Any],
        out_dir: str = KESTREL_V7_OUT_DIR,
        samples: int = 96,
    ) -> dict[str, int]:
        """Renders all 6 brutal inspection JPEGs (< 240 KB) + 1 labeled 6-up contact sheet."""
        os.makedirs(out_dir, exist_ok=True)
        saved: dict[str, int] = {}
        tarmac = add_v7_daylight_tarmac(scene, z_floor=GROUND_Z, pad_rx=22.0, pad_ry=20.0, slab_scale=0.14)

        with tempfile.TemporaryDirectory(prefix="kes7_studio_") as td:
            tmp_png = os.path.join(td, "frame.png")
            try:
                # 1. Hero Front-3/4 Daylight Tarmac
                print("[build_kestrel_v7] Render [1/7]: 1_hero_3q_bow...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 760, samples=samples, exposure=0.16)
                set_v7_daylight_sky(scene, strength=1.80)
                add_v7_sun(scene, "K7_HeroSun", azimuth_deg=+84.0, elevation_deg=22.0, energy=6.0)
                _add_kestrel_v7_interior_lights(scene)
                add_v7_camera(scene, (+32.0, +21.5, +8.4), (+0.5, -2.2, +1.15), lens=34.0)
                im_1 = render_to_rgb_u8(scene, tmp_png)

                # 2. Dorsal Engineering Macro (Spine Crossbrace Troughs + Buried Thermal Sink Bays!)
                print("[build_kestrel_v7] Render [2/7]: 2_dorsal_engineering_macro...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1280, 760, samples=max(104, samples), exposure=0.18)
                set_v7_daylight_sky(scene, strength=1.75)
                add_v7_sun(scene, "K7_DorsalSun", azimuth_deg=+122.0, elevation_deg=20.0, energy=6.2)
                add_v7_camera(scene, (+6.2, +9.8, +7.2), (-2.2, +1.0, +2.65), lens=38.0)
                im_2 = render_to_rgb_u8(scene, tmp_png)

                # 3. Profile & Undercut Silhouette (Asymmetric Booms + Chin Rotary Pod + Missile Bay + Gear!)
                print("[build_kestrel_v7] Render [3/7]: 3_profile_and_undercut...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 720, samples=samples, exposure=0.16)
                set_v7_daylight_sky(scene, strength=1.80)
                add_v7_sun(scene, "K7_ProfSun", azimuth_deg=-48.0, elevation_deg=20.0, energy=6.0)
                add_v7_camera(scene, (+1.5, -50.0, +2.40), (+0.5, -2.0, +1.25), lens=40.0)
                im_3 = render_to_rgb_u8(scene, tmp_png)

                # 4. Bow, Frameless Tandem Canopy, Boom Intakes & Starboard EW Sensor Cheek Macro!
                print("[build_kestrel_v7] Render [4/7]: 4_bow_cockpit_and_intakes_macro...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1280, 760, samples=max(104, samples), exposure=0.18)
                set_v7_daylight_sky(scene, strength=1.78)
                add_v7_sun(scene, "K7_BowSun", azimuth_deg=+68.0, elevation_deg=21.0, energy=6.0)
                _add_kestrel_v7_interior_lights(scene)
                add_v7_camera(scene, (+22.4, +11.8, +4.4), (+8.2, +0.4, +1.10), lens=38.0)
                im_4 = render_to_rgb_u8(scene, tmp_png)

                # 5. Aft 3/4 Staggered Sawtooth 2D Exhaust Troughs + Canted Tail Roots + Gull Wings!
                print("[build_kestrel_v7] Render [5/7]: 5_aft_drives_and_ramp...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 760, samples=samples, exposure=0.16)
                set_v7_daylight_sky(scene, strength=1.80)
                add_v7_sun(scene, "K7_AftSun", azimuth_deg=-104.0, elevation_deg=22.0, energy=6.0)
                add_v7_point(scene, "K7_IonPort", (-15.10, +3.10, +0.88), 860.0, (0.18, 0.66, 1.00), 0.42)
                add_v7_point(scene, "K7_IonStbd", (-13.70, -3.75, +0.96), 860.0, (0.18, 0.66, 1.00), 0.42)
                _add_kestrel_v7_interior_lights(scene)
                add_v7_camera(scene, (-31.5, -19.5, +6.8), (-2.0, -1.8, +1.25), lens=31.0)
                im_5 = render_to_rgb_u8(scene, tmp_png)

                # 6A. Walkable Varda Stealth Ops Cabin
                print("[build_kestrel_v7] Render [6/7]: 6A_stealth_ops_cabin...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 740, 560, samples=max(104, samples), exposure=0.46)
                set_v7_interior_world(scene, strength=0.24)
                _add_kestrel_v7_interior_lights(scene)
                add_v7_area(scene, "K7_CabinFill", (+2.20, +0.15, +1.85), (-2.0, -0.35, +1.0), 85.0, (0.88, 0.95, 1.0), 1.4, 0.9, hide_glossy=True)
                add_v7_camera(scene, (+2.38, +0.26, +1.36), (-4.60, -0.18, +1.10), lens=20.0)
                im_6_int = render_to_rgb_u8(scene, tmp_png)
            finally:
                cleanup_props(tarmac)

            # 6B. Unobstructed Tandem Pilot-Eye Cockpit POV (Orbital Ringed Planet Horizon!)
            print("[build_kestrel_v7] Render [7/7]: 6B_tandem_pilot_pov...", flush=True)
            cleanup_lights_and_cams(scene)
            orb = add_v7_orbital_horizon(scene, planet_x=210.0)
            try:
                configure_v7_cycles_agx(scene, 740, 560, samples=max(104, samples), exposure=0.42)
                add_v7_area(scene, "K7_CkMap", (+10.35, PORT_BOOM_Y + 0.16, +1.76), (+11.15, PORT_BOOM_Y, +0.86), 44.0, (0.94, 0.96, 1.0), 0.52, hide_glossy=True)
                add_v7_point(scene, "K7_CkMfd", (+10.95, PORT_BOOM_Y, +0.96), 28.0, (0.18, 0.88, 0.72), 0.20, hide_glossy=True)
                add_v7_point(scene, "K7_CkFill", (+9.85, PORT_BOOM_Y - 0.35, +1.32), 34.0, (0.88, 0.92, 0.98), 0.28, hide_glossy=True)
                add_v7_camera(scene, PILOT_EYE_POS, (+18.50, PORT_BOOM_Y, +1.14), lens=17.0, clip_start=0.04, clip_end=1000.0)
                im_6_pov = render_to_rgb_u8(scene, tmp_png)
            finally:
                cleanup_props(orb)

        sa = report["cockpit_sightline_audit"]
        im_6 = compose_2up_clean_split(
            "KESTREL V7 // WALKABLE STEALTH OPS CABIN + 100 PCT CLEAR PILOT POV",
            f"BVH {sa['clear_pct']} PCT CLEAR",
            im_6_int, "INTERIOR // 6X S1 RACK, S2 DRIVE MANIFOLD, JUMP SPOOL & AIRLOCK",
            im_6_pov, f"TANDEM PILOT POV // FRAMELESS F-22 CANOPY ({sa['clear_rays']}/{sa['total_rays']} RAYS)",
        )

        sheet_6up = compose_6up_inspection_sheet(
            "KESTREL V7 // BESPOKE HAVE-GLASS GUNSHIP 6-ANGLE INSPECTION SHEET",
            (
                f"KESTREL // VA-711 | {report['length']}M L x {report['width']}M W | "
                f"{report['bespoke_ext_instances']} BESPOKE VDV7_KES PARTS | "
                f"COAT=0.0 | SIGHTLINE {sa['clear_pct']} PCT"
            ),
            [
                ("1. HERO FRONT-3/4 // HAVE-GLASS TWIN-BOOM", im_1),
                ("2. DORSAL MACRO // CROSSBRACE & THERMAL SINKS", im_2),
                ("3. PROFILE // CHIN ROTARY POD & MISSILE BAY", im_3),
                ("4. BOW MACRO // FRAMELESS CANOPY, INTAKES & EW", im_4),
                ("5. AFT 3/4 // SAWTOOTH 2D EXHAUSTS & TAIL ROOTS", im_5),
                ("6. STEALTH OPS CABIN + UNOBSTRUCTED PILOT POV", im_6),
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
            fpath = os.path.join(out_dir, KESTREL_V7_INSPECTION_RENDERS[key])
            saved[key] = save_jpeg_under_limit(fpath, arr, max_bytes=lim, max_w=1396, max_h=920)

        print(
            "[build_kestrel_v7] 6-Angle Inspection JPEGs (< 240 KB): "
            + " ".join(f"{k}={v // 1024}KB" for k, v in saved.items()),
            flush=True,
        )
        return saved

    def _parse_args() -> argparse.Namespace:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        ap = argparse.ArgumentParser(description="Build & Render Kestrel V7 (Bespoke Twin-Boom Stealth Gunship)")
        ap.add_argument("--out-dir", default=KESTREL_V7_OUT_DIR)
        ap.add_argument("--samples", type=int, default=96)
        ap.add_argument("--no-render", action="store_true")
        ap.add_argument("--export-kit", action="store_true")
        ap.add_argument(
            "--split-parts",
            action="store_true",
            default=False,
            help="Opt-in Track A1 split export: emit 4 gear struts, boarding ladder, and ventral airlock hatch under parts/.",
        )
        return ap.parse_args(argv)

    def main() -> int:
        t0 = time.time()
        args = _parse_args()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        _objs, report = build_kestrel_v7_scene(
            scene,
            export_glb=True,
            export_kit=args.export_kit,
            out_dir=args.out_dir,
            split_parts=args.split_parts,
        )
        if not args.no_render:
            render_kestrel_v7_inspection_studio(scene, report, out_dir=args.out_dir, samples=args.samples)
        print(f"[build_kestrel_v7] COMPLETE in {time.time() - t0:.1f}s!", flush=True)
        return 0


if __name__ == "__main__":
    if not _HAS_BLENDER:
        print("Run build_kestrel_v7.py inside AWS Blender 5.2 via Tools/cloud_gpu.py!", file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main())
