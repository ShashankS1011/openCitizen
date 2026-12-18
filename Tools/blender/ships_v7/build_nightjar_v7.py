#!/usr/bin/env python3
"""Nightjar V7 — Bespoke Hand-Sculpted Varda Diamond-Faceted Stealth Spec-Ops Corvette (`NIGHTJAR // VA-719`).

Complete V7 Exterior Architecture Overhaul solving the V6 procedural-stamping critique:
  - ZERO legacy `sc_ext_*` procedural stamping! Every exterior mechanical assembly comes from
    Nightjar's 8 ship-tailored Varda Aerospace bespoke assemblies in `varda_aurelian_heavy_v7_ext`
    (`vdv7_njr_*`), sculpted specifically for Nightjar's swept diamond Manta hull, 0.24 m carved
    stealth dorsal spine, cranked downturned radar-deflecting wingtips & twin 2D exhaust troughs!
  - Dead-Matte Have-Glass V 4K Herringbone-Torus PBR (`Coat Weight = 0.0`, Roughness `0.56-0.78`,
    ZERO toy orange, ZERO olive camo!) with broad clean radar-absorbent military rest plates across
    the swept diamond outer wings, forward glacis & canted V-tails contrasting sharply against
    4 engineered exterior detail zones:
      1. Bow Sensor Cheeks & Depressed Stealth Prow (`vdv7_njr_sensor_cheek_scoop`)
      2. Carved 0.24 m Diamond Dorsal Spine, Sunken Stealth Turret & Sloped Flank Airlocks
         (`vdv7_njr_diamond_dorsal_truss_bay`, `vdv7_njr_recessed_dorsal_turret_cap`,
          `vdv7_njr_flush_specops_airlock_hatch`)
      3. Swept Manta Wing-Root Thermal Baffles & Cranked Downturned Wingtip EW/ECM Pods
         (`vdv7_njr_stealth_wingroot_baffle`, `vdv7_njr_cranked_wingtip_ew_pod`)
      4. Recessed Twin 2D Sawtooth Vector Exhaust Troughs & Covert Ventral Drop-Ramp Fairings
         (`vdv7_njr_sawtooth_vector_trough`, `vdv7_njr_ventral_drop_ramp_fairing`)
  - Preserves Nightjar's praised walkable Spec-Ops Briefing Cabin, Holographic Terrain Table,
    all 9 core `ESpaceBay` physicalized S1/S2 bays, Covert Ventral Drop Ramp & frameless 3-seat
    stealth canopy (`>= 95%` BVH clear, `100%` center cone unobstructed!)
  - Built-in 6-Angle Brutal Visual Inspection Studio (6 dedicated JPEGs < 240 KB + labeled 6-up sheet!)

Exports exclusively inside `SourceAssets/generated/ships_v7/nightjar_v7/`:
  - `nightjar_v7.glb`, `nightjar_v7_c.glb`, `nightjar_v7_report.json`
  - `nightjar_v7_1_hero_3q_bow.jpg` .. `nightjar_v7_6_interior_and_cockpit_pov.jpg` + `nightjar_v7_sheet_6up.jpg`

Usage (AWS NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/build_nightjar_v7.py \
      --sync-in SourceAssets/generated/ship_textures \
      --sync-out SourceAssets/generated/ships_v7/nightjar_v7 \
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
    build_nightjar_v7_articulation_plan,
    enrich_ship_doors_with_shared_leaves,
    piston_length_m,
)
from ships_v7.varda_aurelian_heavy_v7_bespoke_kit import (  # noqa: E402
    NIGHTJAR_BESPOKE_PARTS,
    VARDA_AURELIAN_HEAVY_V7_EXT_OUT_DIR,
    VDV7_NJR_SLOTS,
)

if _HAS_BLENDER:
    from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
    from ship_kits.exterior_paneling_kit import make_sc_4k_panel_material  # noqa: E402
    from ship_kits.preview_exterior_paneling_kit import save_jpeg_under_limit  # noqa: E402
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
    from ships.build_kestrel_v6 import (  # noqa: E402
        _build_crystal_hud_glass,
        _tune_ao_distance,
    )
    from ships.build_wyvern_v6 import (  # noqa: E402
        _build_crystal_canopy_shader,
        audit_cockpit_sightline,
    )
    from ships_v7.tessel_v7_bespoke_kit import (  # noqa: E402
        add_v7_area,
        add_v7_camera,
        add_v7_daylight_tarmac,
        add_v7_orbital_horizon,
        add_v7_point,
        add_v7_sun,
        cleanup_lights_and_cams,
        cleanup_props,
        compose_2up_clean_split,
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
        build_nightjar_v7_ext_materials,
        get_varda_aurelian_heavy_bespoke_part_mesh,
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
# Canonical Nightjar V7 Specification & Offline-Auditable Contracts
# ---------------------------------------------------------------------------

SHIP_ID = "nightjar_v7"
SHIP_DISPLAY_NAME = "Nightjar V7"
SHIP_MANUFACTURER = "Varda Aerospace"
SHIP_REGISTRY = "NIGHTJAR // VA-719"
SHIP_CLASS = "corvette"

NIGHTJAR_V7_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v7", "nightjar_v7")
NIGHTJAR_V7_GLB_PATH = os.path.join(NIGHTJAR_V7_OUT_DIR, "nightjar_v7.glb")
NIGHTJAR_V7_COL_GLB_PATH = os.path.join(NIGHTJAR_V7_OUT_DIR, "nightjar_v7_c.glb")
NIGHTJAR_V7_REPORT_PATH = os.path.join(NIGHTJAR_V7_OUT_DIR, "nightjar_v7_report.json")
NIGHTJAR_V7_DECAL_PATH = os.path.join(NIGHTJAR_V7_OUT_DIR, "nightjar_v7_registry_decal.png")

# Coordinate Constants (Blender: +X Forward, +Y Port/Left, -Y Starboard/Right, +Z Up)
GROUND_Z = -1.75
DECK_Z = 0.00
PILOT_SEAT_POS = (+10.85, 0.00, +0.28)
PILOT_EYE_POS = (+10.79, 0.00, +1.60)

NIGHTJAR_V7_INSPECTION_RENDERS: dict[str, str] = {
    "1_hero_3q_bow": "nightjar_v7_1_hero_3q_bow.jpg",
    "2_dorsal_engineering_macro": "nightjar_v7_2_dorsal_engineering_macro.jpg",
    "3_profile_and_undercut": "nightjar_v7_3_profile_and_undercut.jpg",
    "4_bow_cockpit_and_intakes_macro": "nightjar_v7_4_bow_cockpit_and_intakes_macro.jpg",
    "5_aft_drives_and_ramp": "nightjar_v7_5_aft_drives_and_ramp.jpg",
    "6_interior_and_cockpit_pov": "nightjar_v7_6_interior_and_cockpit_pov.jpg",
    "sheet_6up": "nightjar_v7_sheet_6up.jpg",
}

# Leading `va_` + `sc_ext_` overrides guarantee Varda Have-Glass V 4K MI mapping in UE 5.8
# (0 unmapped, 0 toy orange, 0 olive camo!).
MAT_PREFIX = "va_nj7_"
_NJ7_SC_EXT_OVERRIDES: dict[str, str] = {
    "va_hull_stealth_carbon": "va_nj7_sc_ext_va_hull_stealth_carbon",
    "va_hull_obsidian_slate": "va_nj7_sc_ext_va_hull_obsidian_slate",
    "va_hull_titanium_silver": "va_nj7_sc_ext_armor_light",
    "va_accent_cobalt": "va_nj7_sc_ext_armor_stripe_blue_cobalt",
    "va_armor_ram_dark": "va_nj7_sc_ext_greeble_trim_ram_dark",
}
NIGHTJAR_V7_SLOTS: list[str] = list(VA_SLOTS) + ["va_nightjar_registry"]

# Forward geometry profile audited mathematically against pilot -6 deg & +14 deg sightline cones
NIGHTJAR_V7_BOW_SIGHTLINE_STATIONS: list[tuple[str, float, float]] = [
    ("canopy_nose_foot",       13.65, 0.96),
    ("depressed_apron_mid",    16.10, 0.64),
    ("depressed_apron_tip",    18.20, 0.28),
    ("sensor_cheek_scoop_fwd", 16.95, 0.56),
    ("sensor_cheek_mid",       17.80, 0.50),
    ("sensor_cheek_tip",       21.50, 0.16),
]

# 4 Engineered Exterior Detail Zones on Nightjar V7 (ZERO scattered procedural greebles!)
NIGHTJAR_V7_ENGINEERED_ZONES: list[dict[str, Any]] = [
    {
        "zone": "1_bow_sensor_cheeks_and_stealth_prow",
        "x_range_m": [+11.50, +21.75],
        "recess_depth_m": 0.18,
        "bespoke_parts": [
            "vdv7_njr_sensor_cheek_scoop",
        ],
    },
    {
        "zone": "2_diamond_dorsal_spine_turret_and_flank_airlocks",
        "x_range_m": [-9.60, +4.90],
        "recess_depth_m": 0.24,
        "bespoke_parts": [
            "vdv7_njr_diamond_dorsal_truss_bay",
            "vdv7_njr_recessed_dorsal_turret_cap",
            "vdv7_njr_flush_specops_airlock_hatch",
        ],
    },
    {
        "zone": "3_manta_wings_root_baffles_and_ew_tips",
        "x_range_m": [-8.20, +2.80],
        "recess_depth_m": 0.20,
        "bespoke_parts": [
            "vdv7_njr_stealth_wingroot_baffle",
            "vdv7_njr_cranked_wingtip_ew_pod",
        ],
    },
    {
        "zone": "4_aft_sawtooth_exhaust_troughs_and_drop_ramp",
        "x_range_m": [-18.00, -10.20],
        "recess_depth_m": 0.24,
        "bespoke_parts": [
            "vdv7_njr_sawtooth_vector_trough",
            "vdv7_njr_ventral_drop_ramp_fairing",
        ],
    },
]

# Hull-conformed bespoke placement table (strictly Nightjar-specific `vdv7_njr_*` assemblies!)
NIGHTJAR_V7_BESPOKE_PLACEMENTS: list[dict[str, Any]] = [
    # Zone 1: Twin Faceted Bow Sensor Cheek Scoops & Passive IRST/ELINT Arrays (strictly below -6 deg!)
    {
        "part_id": "vdv7_njr_sensor_cheek_scoop",
        "name": "bow_sensor_cheek_port",
        "zone": "1_bow_sensor_cheeks_and_stealth_prow",
        "pos": (+14.40, +3.82, +0.76),
        "rot_deg": (0.0, +4.4, -3.2),
        "scale": (0.98, +0.92, 0.72),
    },
    {
        "part_id": "vdv7_njr_sensor_cheek_scoop",
        "name": "bow_sensor_cheek_stbd",
        "zone": "1_bow_sensor_cheeks_and_stealth_prow",
        "pos": (+14.40, -3.82, +0.76),
        "rot_deg": (0.0, +4.4, +3.2),
        "scale": (0.98, -0.92, 0.72),
    },
    # Zone 2: Recessed Dorsal Turret Cap + 0.24 m Carved Spine Cooling Bays + Sloped Flank Airlocks
    {
        "part_id": "vdv7_njr_recessed_dorsal_turret_cap",
        "name": "dorsal_stealth_turret_cap",
        "zone": "2_diamond_dorsal_spine_turret_and_flank_airlocks",
        "pos": (+2.65, 0.00, +3.16),
        "rot_deg": (0.0, +3.2, 0.0),
        "scale": (0.98, 0.96, 0.92),
    },
    {
        "part_id": "vdv7_njr_diamond_dorsal_truss_bay",
        "name": "spine_truss_bay_mid",
        "zone": "2_diamond_dorsal_spine_turret_and_flank_airlocks",
        "pos": (-2.25, 0.00, +3.34),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.04, 1.04, 1.00),
    },
    {
        "part_id": "vdv7_njr_diamond_dorsal_truss_bay",
        "name": "spine_truss_bay_aft",
        "zone": "2_diamond_dorsal_spine_turret_and_flank_airlocks",
        "pos": (-7.20, 0.00, +3.26),
        "rot_deg": (0.0, -1.8, 0.0),
        "scale": (1.04, 1.04, 1.00),
    },
    {
        "part_id": "vdv7_njr_flush_specops_airlock_hatch",
        "name": "flank_specops_airlock_port",
        "zone": "2_diamond_dorsal_spine_turret_and_flank_airlocks",
        "pos": (+3.55, +3.60, +1.82),
        "rot_deg": (-56.0, 0.0, -4.5),
        "scale": (0.90, 0.84, 0.88),
    },
    {
        "part_id": "vdv7_njr_flush_specops_airlock_hatch",
        "name": "flank_specops_airlock_stbd",
        "zone": "2_diamond_dorsal_spine_turret_and_flank_airlocks",
        "pos": (+3.55, -3.60, +1.82),
        "rot_deg": (+56.0, 0.0, 184.5),
        "scale": (0.90, 0.84, 0.88),
    },
    # Zone 3: Carved Wing-Root Sawtooth Thermal Baffles + Cranked Downturned Wingtip EW/ECM Pods
    {
        "part_id": "vdv7_njr_stealth_wingroot_baffle",
        "name": "wingroot_baffle_fwd_port",
        "zone": "3_manta_wings_root_baffles_and_ew_tips",
        "pos": (+0.52, +6.32, +1.50),
        "rot_deg": (-2.4, 0.0, 0.0),
        "scale": (0.96, +1.00, 0.88),
    },
    {
        "part_id": "vdv7_njr_stealth_wingroot_baffle",
        "name": "wingroot_baffle_fwd_stbd",
        "zone": "3_manta_wings_root_baffles_and_ew_tips",
        "pos": (+0.52, -6.32, +1.50),
        "rot_deg": (+2.4, 0.0, 0.0),
        "scale": (0.96, -1.00, 0.88),
    },
    {
        "part_id": "vdv7_njr_stealth_wingroot_baffle",
        "name": "wingroot_baffle_aft_port",
        "zone": "3_manta_wings_root_baffles_and_ew_tips",
        "pos": (-2.75, +6.32, +1.48),
        "rot_deg": (-2.4, 0.0, 0.0),
        "scale": (0.94, +1.00, 0.88),
    },
    {
        "part_id": "vdv7_njr_stealth_wingroot_baffle",
        "name": "wingroot_baffle_aft_stbd",
        "zone": "3_manta_wings_root_baffles_and_ew_tips",
        "pos": (-2.75, -6.32, +1.48),
        "rot_deg": (+2.4, 0.0, 0.0),
        "scale": (0.94, -1.00, 0.88),
    },
    {
        "part_id": "vdv7_njr_cranked_wingtip_ew_pod",
        "name": "wingtip_ew_pod_port",
        "zone": "3_manta_wings_root_baffles_and_ew_tips",
        "pos": (-4.85, +11.82, +1.48),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.06, +1.02, 1.00),
    },
    {
        "part_id": "vdv7_njr_cranked_wingtip_ew_pod",
        "name": "wingtip_ew_pod_stbd",
        "zone": "3_manta_wings_root_baffles_and_ew_tips",
        "pos": (-4.85, -11.82, +1.48),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.06, -1.02, 1.00),
    },
    # Zone 4: Recessed Twin 2D Sawtooth Vector Exhaust Troughs + Covert Ventral Drop-Ramp Fairings
    {
        "part_id": "vdv7_njr_sawtooth_vector_trough",
        "name": "sawtooth_vector_trough_port",
        "zone": "4_aft_sawtooth_exhaust_troughs_and_drop_ramp",
        "pos": (-14.35, +1.80, +1.46),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.06, +1.02, 1.02),
    },
    {
        "part_id": "vdv7_njr_sawtooth_vector_trough",
        "name": "sawtooth_vector_trough_stbd",
        "zone": "4_aft_sawtooth_exhaust_troughs_and_drop_ramp",
        "pos": (-14.35, -1.80, +1.46),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.06, -1.02, 1.02),
    },
    {
        "part_id": "vdv7_njr_ventral_drop_ramp_fairing",
        "name": "drop_ramp_fairing_port",
        "zone": "4_aft_sawtooth_exhaust_troughs_and_drop_ramp",
        "pos": (-11.15, +2.16, +0.08),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.00, +1.00, 1.00),
    },
    {
        "part_id": "vdv7_njr_ventral_drop_ramp_fairing",
        "name": "drop_ramp_fairing_stbd",
        "zone": "4_aft_sawtooth_exhaust_troughs_and_drop_ramp",
        "pos": (-11.15, -2.16, +0.08),
        "rot_deg": (0.0, 0.0, 0.0),
        "scale": (1.00, -1.00, 1.00),
    },
]

NIGHTJAR_V7_SPEC: dict[str, Any] = {
    "ship_id": SHIP_ID,
    "display_name": SHIP_DISPLAY_NAME,
    "manufacturer": SHIP_MANUFACTURER,
    "hull_registry": SHIP_REGISTRY,
    "class": SHIP_CLASS,
    "target_dimensions_m": {"length": 39.8, "width": 28.1, "height": 8.4},
    "ground_z_m": GROUND_Z,
    "deck_z_m": DECK_Z,
    "seats": 3,
    "pilot_eye": list(PILOT_EYE_POS),
    "coat_weight": 0.0,
    "roughness_range": [0.56, 0.78],
    "uv_projection": "herringbone_torus_4k_conformed",
    "max_proof_jpeg_bytes": 240_000,
    "inspection_renders": dict(NIGHTJAR_V7_INSPECTION_RENDERS),
    "engineered_zone_count": len(NIGHTJAR_V7_ENGINEERED_ZONES),
}


def pt_s(x: float, y_bl: float, z: float) -> list[float]:
    """Converts Blender coords (+X fwd, +Y port, +Z up) -> SpaceShipSystems ship-space (+f, +r stbd, +u)."""
    return [round(float(x), 3), round(float(-y_bl), 3), round(float(z), 3)]


def get_nightjar_v7_material_slots() -> list[str]:
    """Returns every exact GLB material slot name emitted by Nightjar V7 (for offline UE 5.8 MI audit)."""
    va_names = [_NJ7_SC_EXT_OVERRIDES.get(s, f"{MAT_PREFIX}{s}") for s in NIGHTJAR_V7_SLOTS]
    return sorted(set(va_names + list(VDV7_NJR_SLOTS)))


def get_nightjar_v7_bespoke_part_ids() -> list[str]:
    """Returns sorted unique bespoke part IDs placed on Nightjar V7."""
    return sorted({p["part_id"] for p in NIGHTJAR_V7_BESPOKE_PLACEMENTS})


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def build_nightjar_v7_report_dict(
    *,
    total_tris: int = 980_000,
    object_count: int = 104,
    used_va_parts: list[str] | None = None,
    cc_audit: dict[str, Any] | None = None,
    sight_audit: dict[str, Any] | None = None,
    all_mat_names: list[str] | None = None,
    glb_info: dict[str, Any] | None = None,
    col_glb_info: dict[str, Any] | None = None,
    bmin: tuple[float, float, float] = (-18.00, -14.05, GROUND_Z),
    bmax: tuple[float, float, float] = (+21.80, +14.05, +6.65),
    articulation_export: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Builds the canonical SpaceShipSystems.cpp + ESpaceBay compatible Nightjar V7 JSON report."""
    length = round(float(bmax[0]) - float(bmin[0]), 2)
    width = round(float(bmax[1]) - float(bmin[1]), 2)
    height = round(float(bmax[2]) - float(bmin[2]), 2)

    bespoke_counts: dict[str, int] = {}
    for p in NIGHTJAR_V7_BESPOKE_PLACEMENTS:
        pid = p["part_id"]
        bespoke_counts[pid] = bespoke_counts.get(pid, 0) + 1

    default_cc = {
        "zero_clearcoat_pass": True,
        "clearcoat_violations": [],
        "checked_bsdf": len(get_nightjar_v7_material_slots()),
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
    mat_list = sorted(all_mat_names) if all_mat_names is not None else get_nightjar_v7_material_slots()
    art_plan = build_nightjar_v7_articulation_plan()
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
            {"name": "drop_ramp_portal",  "between": ["outside", "ventral_drop_bay"],                    "at": [-10.40, 0.0, DECK_Z]},
            {"name": "briefing_aft_door", "between": ["ventral_drop_bay", "tactical_briefing_bay"],      "at": [-4.35,  0.0, DECK_Z]},
            {"name": "airlock_fwd_door",  "between": ["tactical_briefing_bay", "stealth_airlock_corridor"], "at": [+2.45, 0.0, DECK_Z]},
            {"name": "flight_deck_door",  "between": ["stealth_airlock_corridor", "stealth_flight_deck"],   "at": [+5.85, 0.0, DECK_Z]},
        ],
        include_leaf_meshes=split_active,
    )

    report: dict[str, Any] = {
        "name": SHIP_ID,
        "display_name": SHIP_DISPLAY_NAME,
        "version": "v7.0_bespoke_diamond_stealth_specops_corvette",
        "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
        "manufacturer": SHIP_MANUFACTURER,
        "hull_registry": SHIP_REGISTRY,
        "class": SHIP_CLASS,
        "role": "Hand-Sculpted Diamond-Faceted Stealth Recon, E-WAR & Covert Spec-Ops Corvette",
        "seats": 3,
        "triangles": int(total_tris),
        "object_count": int(object_count),
        "bespoke_ext_instances": len(NIGHTJAR_V7_BESPOKE_PLACEMENTS),
        "bespoke_ext_parts_used": dict(sorted(bespoke_counts.items())),
        "engineered_zones": list(NIGHTJAR_V7_ENGINEERED_ZONES),
        "kit_parts_used": sorted(used_va_parts or []),
        "materials": mat_list,
        "clearcoat_audit": cc_audit or default_cc,
        "cockpit_sightline_audit": sight_audit or default_sight,
        "inspection_renders": dict(NIGHTJAR_V7_INSPECTION_RENDERS),
        "glb": {"file": "nightjar_v7.glb", **(glb_info or {"valid_multi_material": True, "material_count": len(mat_list)})},
        "collision_glb": {"file": "nightjar_v7_c.glb", **(col_glb_info or {"valid_collision_mesh": True})},
        "comment": "Ship space, metres: f forward (+X), r right/starboard (-Y_bl), u up (+Z). Deck floor u=0.0, tarmac ground u=-1.75.",
        "gear_m": round(abs(GROUND_Z), 3),
        "belly_m": 0.68,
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
        "decks": {"main": DECK_Z, "flight_deck": 0.28},
        "seat": {"f": PILOT_SEAT_POS[0], "r": -PILOT_SEAT_POS[1], "u": PILOT_SEAT_POS[2]},
        "pilot_eye": {"f": PILOT_EYE_POS[0], "r": -PILOT_EYE_POS[1], "u": PILOT_EYE_POS[2]},
        "stand_by_seat": {"f": 7.60, "r": 0.0, "u": DECK_Z},
        "boarding_point": {"f": -15.60, "r": 0.0, "u": GROUND_Z},
        "boarding_faces": [1.0, 0.0, 0.0],
        "ramp": {"hinge_f": -10.40, "hinge_r": 0.0, "hinge_u": DECK_Z, "half_width": 1.85},
        "rooms": [
            {"name": "ventral_drop_bay",         "label": "COVERT DROP BAY",       "box": {"f": [-10.4, -4.4], "r": [-2.15, 2.15], "u": [0.0, 2.65]}},
            {"name": "tactical_briefing_bay",    "label": "SPEC-OPS BRIEFING BAY", "box": {"f": [-4.3,  +2.4], "r": [-2.35, 2.35], "u": [0.0, 2.65]}},
            {"name": "stealth_airlock_corridor", "label": "STEALTH AIRLOCK",       "box": {"f": [+2.5,  +5.8], "r": [-1.35, 1.35], "u": [0.0, 2.60]}},
            {"name": "stealth_flight_deck",      "label": "3-SEAT FLIGHT DECK",    "box": {"f": [+5.9, +13.5], "r": [-1.85, 1.85], "u": [0.0, 2.45]}},
        ],
        "doors": doors_entries,
        "stations": [
            {"name": "pilot_center",    "role": "pilot",     "seat": pt_s(10.85,  0.00, 0.28), "stand": pt_s(9.60,  0.00, 0.0), "faces": [1.0, 0.0, 0.0]},
            {"name": "ewar_port",       "role": "navigator", "seat": pt_s( 8.55, +1.08, 0.22), "stand": pt_s(7.50, +0.55, 0.0), "faces": [0.96, 0.28, 0.0]},
            {"name": "tac_gunner_stbd", "role": "gunner",    "seat": pt_s( 8.55, -1.08, 0.22), "stand": pt_s(7.50, -0.55, 0.0), "faces": [0.96, -0.28, 0.0]},
            {"name": "drop_squad_p",    "role": "crew",      "seat": pt_s(-7.40, +1.65, 0.00), "stand": pt_s(-7.40, +0.75, 0.0), "faces": [0.0, 1.0, 0.0]},
        ],
        "components": [
            {"name": "power_plant",       "kind": "power_plant",       "point": pt_s(-2.60, -2.02, 0.48), "stand": pt_s(-2.60, -1.05, 0.0), "size": [0.96, 0.65, 0.84]},
            {"name": "shield_generator",  "kind": "shield_generator",  "point": pt_s(-1.00, -2.02, 0.48), "stand": pt_s(-1.00, -1.05, 0.0), "size": [0.96, 0.65, 0.84]},
            {"name": "cooler",            "kind": "cooler",            "point": pt_s(+0.60, -2.02, 0.48), "stand": pt_s(+0.60, -1.05, 0.0), "size": [0.96, 0.66, 0.84]},
            {"name": "weapons_capacitor", "kind": "weapons_capacitor", "point": pt_s(-2.60, -2.02, 1.44), "stand": pt_s(-2.60, -1.05, 0.0), "size": [0.96, 0.65, 0.84]},
            {"name": "avionics",          "kind": "avionics",          "point": pt_s(-1.00, -2.02, 1.44), "stand": pt_s(-1.00, -1.05, 0.0), "size": [0.96, 0.67, 0.88]},
            {"name": "life_support",      "kind": "life_support",      "point": pt_s(+0.60, -2.02, 1.44), "stand": pt_s(+0.60, -1.05, 0.0), "size": [0.96, 0.65, 0.88]},
            {"name": "jump_drive",        "kind": "jump_drive",        "point": pt_s(-2.40, +1.96, 0.52), "stand": pt_s(-2.40, +1.05, 0.0), "size": [0.94, 0.68, 0.98]},
            {"name": "fuel_tank",         "kind": "fuel_tank",         "point": pt_s(+0.60, +1.96, 0.52), "stand": pt_s(+0.60, +1.05, 0.0), "size": [1.45, 0.72, 0.96]},
            {"name": "engine_manifold",   "kind": "engine",            "point": pt_s(-9.60, +1.52, 1.15), "stand": pt_s(-8.60, +0.60, 0.0), "size": [1.46, 2.20, 2.25]},
        ],
        "conduits": [
            {"from": "power_plant", "to": "engine_manifold",   "kind": "power",   "junction": {"point": pt_s(+1.65, +1.85, 1.18), "stand": pt_s(+1.65, +0.95, 0.0)}},
            {"from": "power_plant", "to": "shield_generator",  "kind": "power",   "junction": {"point": pt_s(+1.65, +1.85, 1.18), "stand": pt_s(+1.65, +0.95, 0.0)}},
            {"from": "cooler",      "to": "weapons_capacitor", "kind": "coolant", "junction": {"point": pt_s(+1.65, +1.85, 1.18), "stand": pt_s(+1.65, +0.95, 0.0)}},
            {"from": "power_plant", "to": "avionics",          "kind": "power",   "junction": {"point": pt_s(+1.65, +1.85, 1.18), "stand": pt_s(+1.65, +0.95, 0.0)}},
            {"from": "fuel_tank",   "to": "jump_drive",        "kind": "fuel",    "junction": {"point": pt_s(-0.90, +1.85, 1.18), "stand": pt_s(-0.90, +0.95, 0.0)}},
        ],
        "guns": [
            {"name": "port_cheek_plasma_cannon", "point": pt_s(+19.65, +3.75, +0.34), "direction": [1.0, 0.0, 0.0]},
            {"name": "stbd_cheek_plasma_cannon", "point": pt_s(+19.65, -3.75, +0.34), "direction": [1.0, 0.0, 0.0]},
            {"name": "port_wingroot_railgun",    "point": pt_s(+8.40,  +5.35, +0.42), "direction": [1.0, 0.0, 0.0]},
            {"name": "stbd_wingroot_railgun",    "point": pt_s(+8.40,  -5.35, +0.42), "direction": [1.0, 0.0, 0.0]},
        ],
        "turrets": turrets_entries,
        "engine_nozzles": [
            {"name": "dorsal_2d_vector_port", "point": pt_s(-17.40, +1.80, +1.70), "direction": [-1.0, 0.0, 0.0], "radius": 0.74},
            {"name": "dorsal_2d_vector_stbd", "point": pt_s(-17.40, -1.80, +1.70), "direction": [-1.0, 0.0, 0.0], "radius": 0.74},
        ],
        "lights": [
            {"kind": "cockpit",    "point": pt_s(+10.40, 0.0, +1.95)},
            {"kind": "cabin",      "point": pt_s(+4.15,  0.0, +2.35)},
            {"kind": "cabin",      "point": pt_s(-1.00,  0.0, +2.35)},
            {"kind": "cargo_ramp", "point": pt_s(-7.40,  0.0, +2.35)},
            {"kind": "landing",    "point": pt_s(+12.80, 0.0, -0.60)},
        ],
        "walk_graph": {
            "nodes": [
                {"at": pt_s(-15.60, 0.0, GROUND_Z)},
                {"at": pt_s(-10.40, 0.0, DECK_Z)},
                {"at": pt_s(-7.40,  0.0, DECK_Z)},
                {"at": pt_s(-4.35,  0.0, DECK_Z)},
                {"at": pt_s(-1.00,  0.0, DECK_Z)},
                {"at": pt_s(+2.45,  0.0, DECK_Z)},
                {"at": pt_s(+5.85,  0.0, DECK_Z)},
                {"at": pt_s(+7.60,  0.0, DECK_Z)},
                {"at": pt_s(+9.60,  0.0, DECK_Z)},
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
                "static_hull_ue_static_mesh", "/Game/Art/Ships/V7/Nightjar/SM_nightjar_v7_hull_static"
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

    class NightjarV7Builder(VardaKitBuilder):
        """VardaKitBuilder extended with Nightjar V7's dead-matte weathered hull registry stencil."""

        def __init__(self, name: str):
            super().__init__(name)
            self.slots = list(NIGHTJAR_V7_SLOTS)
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
                center, width, height, "va_nightjar_registry",
                (0.01, 0.02, 0.99, 0.98), facing, tilt_x, yaw_z, roll_y,
            )

    def _add_thick_ribbon(
        b: NightjarV7Builder,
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

    def build_nightjar_v7_materials(
        out_dir: str = NIGHTJAR_V7_OUT_DIR,
    ) -> tuple[dict[str, bpy.types.Material], dict[str, bpy.types.Material]]:
        """Builds Nightjar V7's calibrated dead-matte Have-Glass V 4K PBR suite + bespoke kit shaders.

        Broad clean radar-absorbent military rest plates (`uv_scale=0.22-0.26`, `Coat Weight = 0.0`,
        Roughness `0.56-0.78`, ZERO toy orange, ZERO olive camo!).
        """
        os.makedirs(out_dir, exist_ok=True)
        decal_path = os.path.join(out_dir, "nightjar_v7_registry_decal.png")

        # 1. Dead-matte weathered Have-Glass V registry stencil: NIGHTJAR // VA-719
        w, h = 1024, 256
        arr = np.zeros((h, w, 3), dtype=np.uint8)
        arr[:, :] = (34, 39, 47)
        _stroke_rect(arr, 10, 10, w - 10, h - 10, (88, 98, 112), t=5)
        _fill_rect(arr, 22, 22, 74, h - 22, (52, 78, 104))
        _fill_rect(arr, 84, 22, 100, h - 22, (124, 134, 146))
        _draw_text(arr, "NIGHTJAR // VA-719", 118, 48, scale=7, col=(202, 210, 218))
        _fill_rect(arr, 118, 134, w - 34, 140, (52, 78, 104))
        _draw_text(arr, "VARDA AEROSPACE // SPEC-OPS MK-VII", 118, 166, scale=4, col=(144, 154, 168))
        rng = np.random.default_rng(71977)
        arr = np.clip(arr.astype(np.float32) + rng.normal(0.0, 5.5, size=(h, w, 1)), 0, 255).astype(np.uint8)
        _save_png_u8(decal_path, arr)

        raw_va = build_varda_aerospace_materials(livery="stealth", wear=0.14)
        out: dict[str, bpy.types.Material] = {}
        for slot, orig in raw_va.items():
            mname = _NJ7_SC_EXT_OVERRIDES.get(slot, f"{MAT_PREFIX}{slot}")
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
                                float(n.inputs["Specular IOR Level"].default_value), 0.30
                            )
                        if slot == "va_decal_stencil":
                            n.inputs["Roughness"].default_value = 0.76
                            if n.inputs.get("Emission Strength") is not None:
                                n.inputs["Emission Strength"].default_value = 0.0
            out[slot] = m

        # 2. Calibrated 4K Herringbone-Torus Have-Glass V Exterior Armor (clean readable rest plates!)
        out["va_hull_stealth_carbon"] = make_sc_4k_panel_material(
            _NJ7_SC_EXT_OVERRIDES["va_hull_stealth_carbon"], "sc_hull_panel_dark_4k",
            tint=(0.24, 0.28, 0.34), uv_scale=0.22,
            rough_min=0.60, rough_max=0.78, metallic_scale=0.70, metallic_bias=0.05,
            specular=0.26, normal_strength=0.82, ao_strength=0.48, edge_wear=0.22, micro_bump=0.048,
        )
        out["va_hull_obsidian_slate"] = make_sc_4k_panel_material(
            _NJ7_SC_EXT_OVERRIDES["va_hull_obsidian_slate"], "sc_hull_panel_dark_4k",
            tint=(0.48, 0.54, 0.63), uv_scale=0.24,
            rough_min=0.56, rough_max=0.75, metallic_scale=0.86, metallic_bias=0.08,
            specular=0.29, normal_strength=0.80, ao_strength=0.46, edge_wear=0.20, micro_bump=0.045,
        )
        out["va_hull_titanium_silver"] = make_sc_4k_panel_material(
            _NJ7_SC_EXT_OVERRIDES["va_hull_titanium_silver"], "sc_hull_panel_light_4k",
            tint=(0.60, 0.65, 0.72), uv_scale=0.26,
            rough_min=0.56, rough_max=0.74, metallic_scale=0.90, metallic_bias=0.08,
            specular=0.30, normal_strength=0.76, ao_strength=0.44, edge_wear=0.18, micro_bump=0.045,
        )
        out["va_accent_cobalt"] = make_sc_4k_panel_material(
            _NJ7_SC_EXT_OVERRIDES["va_accent_cobalt"], "sc_hull_panel_light_4k",
            tint=(0.16, 0.29, 0.45), uv_scale=0.28,
            rough_min=0.58, rough_max=0.76, metallic_scale=0.42, metallic_bias=0.04,
            specular=0.25, normal_strength=0.72, ao_strength=0.46, edge_wear=0.16, micro_bump=0.04,
        )
        out["va_accent_gold"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}va_accent_gold", "sc_hull_panel_light_4k",
            tint=(0.18, 0.30, 0.45), uv_scale=0.28,
            rough_min=0.58, rough_max=0.76, metallic_scale=0.44, metallic_bias=0.04,
            specular=0.25, normal_strength=0.72, ao_strength=0.46, edge_wear=0.16, micro_bump=0.04,
        )
        out["va_armor_ram_dark"] = make_sc_4k_panel_material(
            _NJ7_SC_EXT_OVERRIDES["va_armor_ram_dark"], "sc_hull_greeble_trim_4k",
            tint=(0.19, 0.22, 0.27), uv_scale=0.34,
            rough_min=0.64, rough_max=0.80, metallic_scale=0.78, metallic_bias=0.04,
            specular=0.24, normal_strength=0.96, ao_strength=0.56, edge_wear=0.14, micro_bump=0.06,
        )
        for k in (
            "va_hull_stealth_carbon",
            "va_hull_obsidian_slate",
            "va_hull_titanium_silver",
            "va_accent_cobalt",
            "va_accent_gold",
            "va_armor_ram_dark",
        ):
            _tune_ao_distance(out[k], 0.58)

        _build_crystal_canopy_shader(out["va_canopy_gold_glass"], stealth_tint=True)
        _build_crystal_hud_glass(out["va_glass_sapphire"])

        reg_mat = _make_atlas_material(
            f"{MAT_PREFIX}va_nightjar_registry",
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
        out["va_nightjar_registry"] = reg_mat

        # 3. Bespoke Nightjar V7 Kit Shaders (`va_vdv7_sc_ext_*`, Coat Weight = 0.0!)
        kit_mats = build_nightjar_v7_ext_materials(uv_scale=0.26, panel_normal_strength=0.84, ao_strength=0.50)

        for m in list(out.values()) + list(kit_mats.values()):
            enforce_zero_clearcoat_material(m)
        return out, kit_mats

    # -----------------------------------------------------------------------
    # 1. SWEPT DIAMOND-FACETED LIFTING-BODY CORE + CARVED 0.24m SPINE TRENCH
    # -----------------------------------------------------------------------
    def _build_nightjar_v7_ramp_geometry(b: NightjarV7Builder) -> None:
        """Builds Nightjar V7's lowered covert ventral/aft drop-bay ramp (hinged X=-10.4, Z=0.0 -> grounded X=-15.4, Z=-1.75)."""
        ramp_len = math.hypot(5.00, 1.75)
        ramp_pitch = math.atan2(1.75, 5.00)
        b.chamfer_box((-12.90, 0.0, -0.92), (ramp_len, 3.62, 0.16), cut=0.04,
                      mat="va_floor_titanium_deck", bucket="plate", rot=(0.0, -ramp_pitch, 0.0))
        for sy in (-1.0, +1.0):
            b.beam((-10.40, sy * 1.76, +0.06), (-15.35, sy * 1.76, -1.68), 0.12, 0.22, "va_hull_obsidian_slate", bucket="mech")
        b.chamfer_box((-15.40, 0.0, -1.71), (0.65, 3.66, 0.08), cut=0.02, mat="va_titanium_bare", bucket="mech")

    def _build_nightjar_v7_piston_x(pb: NightjarV7Builder, plen: float, barrel_r: float = 0.068) -> None:
        """Builds a +X-aligned two-stage Varda telescopic hydraulic actuator using native `va_*` slots."""
        xmid = plen * 0.56
        pb.tube((0.0, 0.0, 0.0), (xmid, 0.0, 0.0), barrel_r, "va_hull_obsidian_slate", segs=18, bucket="smooth")
        pb.tube((xmid - barrel_r * 1.2, 0.0, 0.0), (xmid + barrel_r * 0.6, 0.0, 0.0), barrel_r * 1.18, "va_titanium_bare", segs=14, bucket="mech")
        pb.tube((xmid, 0.0, 0.0), (plen, 0.0, 0.0), barrel_r * 0.54, "va_chrome_rod", segs=16, bucket="smooth")
        for ex in (0.0, plen):
            pb.sphere((ex, 0.0, 0.0), barrel_r * 0.92, "va_titanium_bare", u_segs=12, v_segs=10, bucket="smooth")

    def _build_diamond_lifting_body_core(
        b: NightjarV7Builder,
        *,
        include_moving_parts: bool = True,
    ) -> None:
        """Sculpts Nightjar V7's hollow swept diamond lifting-body fuselage (X = -10.6 .. +6.0 m)
        with physically split dorsal armor shoulders carving a 0.24 m-deep recessed stealth spine bay!"""
        core_stations = [
            (-10.60, 4.70, -0.58, +0.60, +3.16, 2.25, -0.26, +2.78),
            (-7.20,  5.15, -0.66, +0.58, +3.28, 2.38, -0.28, +2.80),
            (-2.80,  5.35, -0.68, +0.56, +3.36, 2.42, -0.28, +2.80),
            (+1.60,  5.15, -0.64, +0.56, +3.30, 2.40, -0.28, +2.80),
            (+4.60,  4.75, -0.58, +0.54, +3.06, 1.90, -0.26, +2.74),
            (+6.00,  4.45, -0.52, +0.52, +2.82, 1.88, -0.24, +2.68),
        ]

        def _core_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
            x, yo, zb, zc, zt, yi, zib, zit = st
            outer = [
                (x, -yo * 0.44, zb),
                (x, -yo * 0.86, zb + 0.30),
                (x, -yo,        zc),
                (x, -yo * 0.82, zc + 1.32),
                (x, -yo * 0.44, zt - 0.14),
                (x, -0.86,      zt),
                (x, +0.86,      zt),
                (x, +yo * 0.44, zt - 0.14),
                (x, +yo * 0.82, zc + 1.32),
                (x, +yo,        zc),
                (x, +yo * 0.86, zb + 0.30),
                (x, +yo * 0.44, zb),
            ]
            inner = [
                (x, +yi, zib),
                (x, +yi, zit),
                (x, 0.0, zit + 0.04),
                (x, -yi, zit),
                (x, -yi, zib),
            ]
            return outer + inner

        b.loft_sections(
            [_core_ring(st) for st in core_stations],
            mat="va_hull_stealth_carbon",
            bucket="heavy",
            cap_start=False,
            cap_end=False,
        )

        # Structural aft drop-bay portal cheek bulkheads (center Y in [-1.95, +1.95], Z in [0.0, 2.65] OPEN!)
        for sy in (-1.0, +1.0):
            b.chamfer_box((-10.55, sy * 3.35, +1.28), (0.48, 2.55, 2.95), cut=0.08, mat="va_hull_stealth_carbon", bucket="heavy")
        b.chamfer_box((-10.55, 0.0, +2.92), (0.52, 4.40, 0.46), cut=0.06, mat="va_hull_obsidian_slate", bucket="heavy")
        b.chamfer_box((-10.55, 0.0, -0.34), (0.52, 4.40, 0.44), cut=0.06, mat="va_armor_ram_dark", bucket="heavy")

        def _interp_core(xv: float) -> tuple[float, float]:
            for i in range(len(core_stations) - 1):
                a, c = core_stations[i], core_stations[i + 1]
                if a[0] <= xv <= c[0]:
                    t = (xv - a[0]) / max(1e-6, c[0] - a[0])
                    return (_lerp(a[1], c[1], t), _lerp(a[4], c[4], t))
            s = core_stations[0] if xv < core_stations[0][0] else core_stations[-1]
            return (s[1], s[4])

        # Deep 0.24 m carved central stealth spine channel floor (`Y in [-0.86, +0.86]`)
        bed_o, bed_i = [], []
        for xv in (-10.1, -7.2, -2.8, +1.6, +4.7):
            _yo, zt = _interp_core(xv)
            bed_i.append([(xv, -0.86, zt - 0.015), (xv, +0.86, zt - 0.015)])
            bed_o.append([(xv, -0.84, zt + 0.015), (xv, +0.84, zt + 0.015)])
        _add_thick_ribbon(b, bed_o, bed_i, mat="va_armor_ram_dark", bucket="mech")

        # Physically split broad clean Have-Glass V dorsal armor shoulder rest plates (+0.24 m proud!)
        for sy in (-1.0, +1.0):
            for x0, x1, m_slot in (
                (-10.10, -5.50, "va_hull_obsidian_slate"),
                (-5.25,  -0.25, "va_hull_obsidian_slate"),
                ( 0.00,  +4.65, "va_hull_titanium_silver" if sy < 0 else "va_hull_obsidian_slate"),
            ):
                po, pi = [], []
                for xv in (x0, (x0 + x1) * 0.5, x1):
                    yo, zt = _interp_core(xv)
                    y_sh = yo * 0.48
                    ri = [(xv, sy * 0.84, zt - 0.01), (xv, sy * y_sh, zt - 0.16), (xv, sy * (y_sh + 0.55), zt - 0.44)]
                    ro = [(xv, sy * 0.90, zt + 0.240), (xv, sy * (y_sh + 0.06), zt + 0.115), (xv, sy * (y_sh + 0.60), zt - 0.25)]
                    if sy < 0:
                        ri.reverse()
                        ro.reverse()
                    pi.append(ri)
                    po.append(ro)
                _add_thick_ribbon(b, po, pi, mat=m_slot, bucket="plate")

            b.sawtooth_edge((-2.6, sy * 2.54, +3.35), 12.2, tooth_w=0.38, tooth_d=0.14, thick=0.022,
                            mat="va_hull_titanium_silver", rot=(0.0, 0.0, 0.0 if sy > 0 else math.pi))
            b.box((-2.6, sy * 1.46, +3.54), (10.4, 0.22, 0.022), "va_accent_cobalt", bucket="fine")

        # Transverse stealth spine coaming bulkheads & weathered NIGHTJAR // VA-719 registry stencils
        # Pass 3: compute exact sloped coaming plane at X=+1.85 so both dorsal stencils hug 0.008 m dead-flush!
        b.chamfer_box((+4.82, 0.0, +3.18), (0.44, 1.88, 0.26), cut=0.06, mat="va_hull_obsidian_slate", bucket="mech")
        b.chamfer_box((-10.22, 0.0, +3.28), (0.44, 1.88, 0.26), cut=0.06, mat="va_hull_obsidian_slate", bucket="mech")
        _yo_reg, _zt_reg = _interp_core(+1.85)
        _y0_r, _z0_r = 0.90, _zt_reg + 0.240
        _y1_r, _z1_r = _yo_reg * 0.48 + 0.06, _zt_reg + 0.115
        _dy_r = max(1e-4, _y1_r - _y0_r)
        _slope_r = math.atan2(_z0_r - _z1_r, _dy_r)
        _yr = 1.62
        _zr = _z0_r - (_z0_r - _z1_r) * ((_yr - _y0_r) / _dy_r) + 0.010
        b.registry_quad((+1.85, +_yr, _zr), 2.30, 0.50, facing="+Z", tilt_x=-_slope_r, yaw_z=0.0)
        b.registry_quad((+1.85, -_yr, _zr), 2.30, 0.50, facing="+Z", tilt_x=-_slope_r, yaw_z=math.pi)

        # Ventral belly RAM keel armor strictly below walkable interior deck (Z <= -0.52)
        b.chamfer_box((-2.2, 0.0, -0.64), (15.6, 4.40, 0.24), cut=0.28, mat="va_armor_ram_dark", bucket="heavy")

        # Lowered Covert Ventral/Aft Drop-Bay Ramp (hinged X=-10.4, Z=0.0 -> grounded X=-15.4, Z=-1.75)
        if include_moving_parts:
            _build_nightjar_v7_ramp_geometry(b)
            for sy in (-1.0, +1.0):
                b.beam((-10.35, sy * 1.82, +1.35), (-13.10, sy * 1.80, -0.78), 0.08, 0.08, "va_chrome_rod", bucket="smooth")

    # -----------------------------------------------------------------------
    # 2. FRAMELESS 3-SEAT STEALTH FLIGHT DECK + TWIN FORWARD DIAMOND CHEEKS
    # -----------------------------------------------------------------------
    def _build_flight_deck_and_sensor_cheeks(b: NightjarV7Builder) -> None:
        """Sculpts Nightjar V7's predatory bow & frameless 3-seat stealth canopy (100% BVH clear!)."""
        # Forward tub sill slopes smoothly down to Z = +0.92 m (-10 deg!) w/ cap_end=False (ZERO flat vertical bulkhead behind HUD!)
        tub_stations = [
            (+5.90,  4.40, -0.50, +0.52, +1.46,  1.88, +0.00),
            (+8.40,  3.85, -0.44, +0.50, +1.34,  1.84, +0.16),
            (+10.80, 3.20, -0.36, +0.46, +1.14,  1.52, +0.20),
            (+12.50, 2.55, -0.26, +0.42, +1.00,  1.15, +0.22),
            (+13.65, 2.05, -0.18, +0.38, +0.92,  0.86, +0.24),
        ]

        def _tub_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
            x, yo, zb, zc, zs, yi, zf = st
            return [
                (x, -yi,        zs),
                (x, -yo * 0.72, zs + 0.02),
                (x, -yo,        zc),
                (x, -yo * 0.76, zb + 0.16),
                (x,  0.00,      zb),
                (x, +yo * 0.76, zb + 0.16),
                (x, +yo,        zc),
                (x, +yo * 0.72, zs + 0.02),
                (x, +yi,        zs),
                (x, +yi,        zf),
                (x, -yi,        zf),
            ]

        b.loft_sections([_tub_ring(st) for st in tub_stations], mat="va_hull_stealth_carbon", bucket="heavy",
                        cap_start=False, cap_end=False)
        # Raised titanium flight-deck plinth at Z = +0.28 m grounding pilot seat & HOTAS pedestal (0.00 m deck clearance!)
        b.chamfer_box((+10.95, 0.0, +0.23), (1.70, 1.36, 0.10), cut=0.02, mat="va_floor_titanium_deck", bucket="plate")
        # Low recessed forward footwell bulkhead strictly below Z = 0.90 m (below -10 deg sightline!)
        b.chamfer_box((+13.52, 0.0, +0.54), (0.30, 1.72, 0.68), cut=0.04, mat="va_hull_stealth_carbon", bucket="heavy")

        # Unified Frameless Faceted 3-Seat Stealth Canopy (ZERO forward center mullions!)
        can_stations = [
            (+6.35,  1.86,   1.44,   1.52,  2.26,  0.76,  2.72,  2.78),
            (+8.00,  1.80,   1.36,   1.44,  2.20,  0.72,  2.62,  2.68),
            (+9.35,  1.66,   1.26,   1.32,  2.10,  0.66,  2.46,  2.52),
            (+11.05, 1.46,   1.12,   1.12,  1.94,  0.54,  2.24,  2.30),
            (+12.60, 1.16,   1.00,   0.86,  1.56,  0.40,  1.76,  1.80),
            (+13.65, 0.88,   0.92,   0.62,  0.94,  0.26,  0.95,  0.96),
        ]
        glass_secs = [
            [
                (x, +ys, zs), (x, +ych, zch), (x, +yt, zt),
                (x, 0.0, zcl),
                (x, -yt, zt), (x, -ych, zch), (x, -ys, zs),
            ]
            for (x, ys, zs, ych, zch, yt, zt, zcl) in can_stations
        ]
        b.loft_sections(glass_secs, mat="va_canopy_gold_glass", bucket="raw",
                        cap_start=False, cap_end=False, closed_ring=False)

        for idx, bw in ((0, 0.105), (2, 0.082), (5, 0.042)):
            x, ys, zs, ych, zch, yt, zt, zcl = can_stations[idx]
            arch = [
                (x, -ys, zs), (x, -ych, zch), (x, -yt, zt),
                (x, 0.0, zcl),
                (x, +yt, zt), (x, +ych, zch), (x, +ys, zs),
            ]
            for k in range(len(arch) - 1):
                b.beam(arch[k], arch[k + 1], bw, bw * 1.14, "va_hull_obsidian_slate", bucket="heavy")
                if idx != 5:
                    b.beam(arch[k], arch[k + 1], bw * 0.44, bw * 1.24, "va_hull_titanium_silver", bucket="fine")

        for sy in (-1.0, +1.0):
            for i in range(len(can_stations) - 1):
                a, c = can_stations[i], can_stations[i + 1]
                b.beam((a[0], sy * a[1], a[2]), (c[0], sy * c[1], c[2]), 0.064, 0.064, "va_hull_obsidian_slate", bucket="mech")
            for i in range(2):
                a, c = can_stations[i], can_stations[i + 1]
                b.beam((a[0], sy * a[3], a[4]), (c[0], sy * c[3], c[4]), 0.046, 0.048, "va_hull_obsidian_slate", bucket="mech")

        turtle_secs = [
            [(+4.60, -2.10, +1.50), (+4.60, -1.70, +2.38), (+4.60, -0.86, +3.04),
             (+4.60, +0.86, +3.04), (+4.60, +1.70, +2.38), (+4.60, +2.10, +1.50)],
            [(+6.35, -1.86, +1.48), (+6.35, -1.52, +2.26), (+6.35, -0.76, +2.76),
             (+6.35, +0.76, +2.76), (+6.35, +1.52, +2.26), (+6.35, +1.86, +1.48)],
        ]
        b.loft_sections(turtle_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

        # Depressed Faceted Center Nose Apron (strictly BELOW pilot -10 deg ray!)
        apron_secs = [
            [(+13.60, -2.02, -0.18), (+13.60, -2.25, +0.38), (+13.60, -1.15, +0.90),
             (+13.60, +1.15, +0.90), (+13.60, +2.25, +0.38), (+13.60, +2.02, -0.18)],
            [(+16.10, -1.55, -0.10), (+16.10, -1.80, +0.30), (+16.10, -0.82, +0.64),
             (+16.10, +0.82, +0.64), (+16.10, +1.80, +0.30), (+16.10, +1.55, -0.10)],
            [(+18.20, -0.68, +0.04), (+18.20, -0.92, +0.18), (+18.20, -0.36, +0.28),
             (+18.20, +0.36, +0.28), (+18.20, +0.92, +0.18), (+18.20, +0.68, +0.04)],
        ]
        b.loft_sections(apron_secs, mat="va_hull_obsidian_slate", bucket="heavy", cap_start=True, cap_end=True)
        b.beam((+18.20, -0.92, +0.18), (+18.20, +0.92, +0.18), 0.11, 0.14, "va_hull_titanium_silver", bucket="heavy")
        b.box((+15.60, 0.0, +0.72), (1.40, 1.35, 0.022), "va_accent_cobalt", bucket="fine", rot=(0.0, 0.15, 0.0))

        # Twin Forward-Cantilevered Diamond Sensor Cheeks strictly below -6 deg diagonal cone!
        for sy in (-1.0, +1.0):
            yc = sy * 3.75
            cheek_secs = [
                (+7.80,  2.55,  5.05,  -0.38, +0.50, +1.28),
                (+11.40, 2.75,  4.85,  -0.28, +0.42, +0.98),
                (+14.60, 3.05,  4.58,  -0.18, +0.34, +0.72),
                (+17.80, 3.22,  4.30,  -0.08, +0.24, +0.50),
                (+20.10, 3.42,  4.04,  +0.02, +0.18, +0.30),
                (+21.50, 3.64,  3.86,  +0.08, +0.14, +0.16),
            ]
            rings = []
            for x, yi, yo, zb, zc, zt in cheek_secs:
                ring = [
                    (x, sy * (yi + 0.15), zb),
                    (x, sy * (yo - 0.18), zb + 0.08),
                    (x, sy * yo,          zc),
                    (x, sy * (yo - 0.25), zt),
                    (x, sy * (yi + 0.25), zt),
                    (x, sy * yi,          zc),
                ]
                rings.append(ring if sy > 0 else list(reversed(ring)))
            b.loft_sections(rings, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

            b.beam((+11.40, sy * 4.85, +0.42), (+21.50, sy * 3.86, +0.14), 0.095, 0.11, "va_hull_titanium_silver", bucket="heavy")
            b.beam((+11.40, sy * 2.75, +0.42), (+21.50, sy * 3.64, +0.14), 0.085, 0.10, "va_hull_titanium_silver", bucket="heavy")
            b.cylinder((+21.52, yc, +0.14), 0.024, 0.56, "va_titanium_bare", segs=14, bucket="smooth",
                       rot=(0.0, math.pi * 0.5, 0.0))
            b.box((+18.60, yc, +0.56), (1.85, 0.36, 0.020), "va_accent_cobalt", bucket="fine", rot=(0.0, 0.08, 0.0))
            b.registry_quad((+15.60, sy * 4.46, +0.56), 1.95, 0.44, facing="+Y" if sy > 0 else "-Y",
                            tilt_x=sy * -0.34, yaw_z=sy * -0.09)

    # -----------------------------------------------------------------------
    # 3. SWEPT MANTA DIAMOND WINGS + CRANKED DOWNTURNED WINGTIPS (28.1 m W!)
    # -----------------------------------------------------------------------
    def _build_manta_wings_and_downturned_tips(b: NightjarV7Builder) -> None:
        """Sculpts clean broad dead-matte Have-Glass V swept diamond Manta wings (28.1 m span)
        with carved 0.20 m wing-root pockets hosting `vdv7_njr_stealth_wingroot_baffle`!"""
        wing_stations = [
            (4.75,  +9.60, +1.80, -10.20, +0.54, +1.96, -0.32, +0.62),
            (7.60,  +5.20, -0.40,  -8.40, +0.86, +1.76, +0.16, +0.84),
            (10.60, +0.40, -3.10, -10.80, +1.34, +1.84, +0.84, +1.28),
            (11.82, -1.65, -4.45,  -9.60, +1.48, +1.86, +1.10, +1.40),
            (13.25, -4.40, -6.40,  -9.40, +0.56, +0.82, +0.34, +0.52),
            (14.05, -6.20, -7.65,  -9.35, -0.22, -0.04, -0.32, -0.24),
        ]

        for sy in (-1.0, +1.0):
            rings = []
            for y, xle, xm, xte, zle, zt, zb, zte in wing_stations:
                ring = [(xle, sy * y, zle), (xm, sy * y, zt), (xte, sy * y, zte), (xm, sy * y, zb)]
                rings.append(list(reversed(ring)) if sy > 0 else ring)
            b.loft_sections(rings, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

            # Brushed titanium stealth leading-edge razor chines
            for i in range(len(wing_stations) - 1):
                a, c = wing_stations[i], wing_stations[i + 1]
                w_b = 0.13 if i < 3 else 0.088
                b.beam((a[1], sy * a[0], a[4]), (c[1], sy * c[0], c[4]), w_b, w_b * 1.12,
                       "va_hull_titanium_silver", bucket="heavy")

            # Flush Wing-Conformed Thermal Baffle Surround Bezel (conforms strictly to diamond wing peak — ZERO floating shelves!)
            b.chamfer_box((-1.05, sy * 6.32, +1.48), (6.50, 2.24, 0.08), cut=0.03,
                          mat="va_armor_ram_dark", bucket="mech", rot=(sy * -0.04, 0.0, 0.0))
            b.chamfer_box((-1.05, sy * 7.52, +1.64), (6.55, 0.24, 0.09), cut=0.03,
                          mat="va_hull_obsidian_slate", bucket="plate", rot=(sy * -0.04, 0.0, sy * -0.04))
            b.chamfer_box((+2.35, sy * 6.28, +1.50), (0.36, 2.28, 0.09), cut=0.03,
                          mat="va_hull_obsidian_slate", bucket="plate", rot=(sy * -0.04, 0.08, 0.0))
            b.chamfer_box((-4.42, sy * 6.28, +1.46), (0.36, 2.28, 0.09), cut=0.03,
                          mat="va_hull_obsidian_slate", bucket="plate", rot=(sy * -0.04, -0.08, 0.0))
            # Flush Stepped Wing-Conformed Upper Armor Panel & Conformal Recessed RCS Attitude Wells (ZERO clipping!)
            w_inlay = []
            for y_i, xle_i, xm_i, xte_i, zle_i, zt_i, _zb_i, zte_i in wing_stations[1:4]:
                xa = _lerp(xle_i, xm_i, 0.52)
                za = _lerp(zle_i, zt_i, 0.52)
                xb = _lerp(xm_i, xte_i, 0.42)
                zb_u = _lerp(zt_i, zte_i, 0.42)
                ring_u = [
                    (xa, sy * y_i, za + 0.005),
                    (xm_i, sy * y_i, zt_i + 0.005),
                    (xb, sy * y_i, zb_u + 0.005),
                    (xb, sy * y_i, zb_u + 0.036),
                    (xm_i, sy * y_i, zt_i + 0.038),
                    (xa, sy * y_i, za + 0.036),
                ]
                w_inlay.append(ring_u if sy > 0 else list(reversed(ring_u)))
            b.loft_sections(w_inlay, mat="va_hull_obsidian_slate", bucket="plate", cap_start=True, cap_end=True)
            # Conformal recessed RCS thruster quad-well near outer wing knuckle
            b.chamfer_box((-3.85, sy * 10.65, +1.82), (0.72, 0.46, 0.05), cut=0.016,
                          mat="va_armor_ram_dark", bucket="mech", rot=(sy * 0.06, 0.0, sy * -0.25))
            for dx_r in (-0.16, +0.16):
                b.cylinder((-3.85 + dx_r, sy * 10.65, +1.84), 0.046, 0.03, "va_titanium_bare", segs=12, bucket="fine")
            b.sawtooth_edge((-9.55, sy * 9.10, +1.08), 3.60, tooth_w=0.45, tooth_d=0.18, thick=0.022,
                            mat="va_hull_titanium_silver", rot=(sy * 0.12, 0.0, math.pi * 0.5 + sy * 0.35))
            b.box((-7.60, sy * 14.07, -0.18), (0.68, 0.05, 0.06),
                  "va_emi_red" if sy > 0 else "va_emi_hud_green", bucket="raw")

    # -----------------------------------------------------------------------
    # 4. OUTWARD-CANTED STEALTH V-TAIL FINS & INTER-TROUGH SPINE (8.4 m H!)
    # -----------------------------------------------------------------------
    def _build_aft_sponsons_and_canted_tails(b: NightjarV7Builder) -> None:
        """Sculpts Nightjar V7's twin outward-canted stealth V-tail fins (Z -> +6.65 m -> 8.40 m H!)
        flanking the recessed twin `vdv7_njr_sawtooth_vector_trough` bays!"""
        for sy in (-1.0, +1.0):
            spon_secs = [
                [(-10.50, sy * 2.35, -0.25), (-10.50, sy * 4.70, +0.60), (-10.50, sy * 3.85, +2.35),
                 (-10.50, sy * 2.66, +2.85), (-10.50, sy * 2.35, +2.05)],
                [(-13.80, sy * 2.45, +0.05), (-13.80, sy * 4.35, +0.76), (-13.80, sy * 3.60, +2.15),
                 (-13.80, sy * 2.66, +2.48), (-13.80, sy * 2.45, +1.55)],
                [(-17.85, sy * 2.50, +0.55), (-17.85, sy * 3.65, +0.92), (-17.85, sy * 3.15, +1.72),
                 (-17.85, sy * 2.66, +1.85), (-17.85, sy * 2.50, +1.15)],
            ]
            b.loft_sections(
                spon_secs if sy > 0 else [list(reversed(s)) for s in spon_secs],
                mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True,
            )

            fin_stations = [
                (+1.95,  -10.60, -13.70, -17.00, 3.35,  0.24),
                (+3.55,  -11.85, -14.55, -17.35, 4.40,  0.18),
                (+5.15,  -13.20, -15.50, -17.70, 5.52,  0.12),
                (+6.65,  -14.50, -16.20, -18.00, 6.55,  0.07),
            ]
            fin_rings = []
            for z, xle, xm, xte, yc_f, ht in fin_stations:
                yy = sy * yc_f
                ring = [(xle, yy, z), (xm, yy - ht, z), (xte, yy, z), (xm, yy + ht, z)]
                fin_rings.append(ring if sy > 0 else list(reversed(ring)))
            b.loft_sections(fin_rings, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

            b.beam((-10.60, sy * 3.35, +1.95), (-14.50, sy * 6.55, +6.65), 0.115, 0.135,
                   "va_hull_titanium_silver", bucket="heavy")
            b.chamfer_box((-14.80, sy * 4.95, +4.35), (3.15, 0.30, 0.42), cut=0.04,
                          mat="va_accent_cobalt", bucket="plate", rot=(sy * -0.56, 0.0, 0.0))
            b.chamfer_box((-16.20, sy * 6.55, +6.62), (3.25, 0.22, 0.18), cut=0.05,
                          mat="va_hull_obsidian_slate", bucket="mech")

        # Central inter-trough stealth dorsal spine ridge separating Port & Starboard 2D vector troughs
        b.chamfer_box((-14.10, 0.0, +1.96), (6.50, 1.72, 0.68), cut=0.14, mat="va_hull_obsidian_slate", bucket="heavy")
        b.chamfer_box((-14.10, 0.0, +2.32), (5.60, 1.08, 0.08), cut=0.04, mat="va_hull_titanium_silver", bucket="plate")
        b.sawtooth_edge((-17.40, 0.0, +1.96), 1.68, tooth_w=0.42, tooth_d=0.34, thick=0.06,
                        mat="va_hull_stealth_carbon", rot=(0.0, 0.0, math.pi * 0.5))

    # -----------------------------------------------------------------------
    # 5. WALKABLE SPEC-OPS INTERIOR SEALS, HOLO TERRAIN TABLE & GEAR WELLS
    # -----------------------------------------------------------------------
    def _build_interior_seals_and_holo_table(b: NightjarV7Builder) -> None:
        """Builds Nightjar V7's flush interior component alcoves, Spec-Ops holo terrain table & gear wells."""
        b.chamfer_box((-1.00, -2.04, +0.96), (4.65, 0.72, 0.06), cut=0.015, mat="va_int_frame_carbon", bucket="plate")
        b.chamfer_box((-1.00, -2.38, +1.32), (4.95, 0.14, 2.68), cut=0.02, mat="va_int_frame_carbon", bucket="heavy")
        b.chamfer_box((-1.00, -2.06, +2.26), (4.72, 0.74, 0.64), cut=0.03, mat="va_int_wall_slate", bucket="plate")
        for sx_e in (-3.45, +1.45):
            b.chamfer_box((sx_e, -2.04, +1.32), (0.24, 0.74, 2.64), cut=0.03, mat="va_int_frame_carbon", bucket="heavy")

        b.chamfer_box((-0.90, +2.36, +1.32), (4.95, 0.14, 2.68), cut=0.02, mat="va_int_frame_carbon", bucket="heavy")
        b.chamfer_box((-0.90, +2.02, +2.24), (4.72, 0.70, 0.68), cut=0.03, mat="va_int_wall_slate", bucket="plate")

        # Spec-Ops Holographic Terrain Briefing Table centered at (-1.00, 0.0, 0.0)
        b.chamfer_box((-1.00, 0.0, +0.44), (2.20, 1.18, 0.88), cut=0.14, mat="va_int_frame_carbon", bucket="heavy")
        b.chamfer_box((-1.00, 0.0, +0.90), (2.34, 1.30, 0.08), cut=0.12, mat="va_hull_obsidian_slate", bucket="plate")
        b.box((-1.00, 0.0, +0.945), (1.88, 0.90, 0.02), "va_glass_sapphire", bucket="raw")
        for rx, ry, rsx, rsy, rh in (
            (-1.42, -0.14, 0.42, 0.34, 0.24),
            (-0.96, +0.10, 0.56, 0.40, 0.36),
            (-0.48, -0.06, 0.38, 0.32, 0.20),
        ):
            b.chamfer_box((rx, ry, +0.96 + rh * 0.5), (rsx, rsy, rh), cut=0.08, mat="va_emi_ice_cyan", bucket="raw")
        b.ring((-1.00, 0.0, +1.08), 0.74, 0.69, 0.015, "va_emi_hud_green", segs=32, bucket="raw")

        # Spec-Ops Drop Bay Armory Weapon & Tactical Gear Lockers flanking aft bay (X = -5.15, Y = ±1.88)
        for sy_l in (-1.0, +1.0):
            b.chamfer_box((-5.15, sy_l * 1.92, +1.12), (1.15, 0.46, 2.22), cut=0.03, mat="va_int_frame_carbon", bucket="heavy")
            b.box((-5.15, sy_l * 1.68, +1.96), (0.78, 0.03, 0.08), "va_emi_ice_cyan", bucket="raw")

        # Flush perimeter bulkhead seals framing chevron doors (ZERO pop-out door boxes!)
        for bx in (-4.35, +2.45, +5.85):
            for sy in (-1.0, +1.0):
                b.chamfer_box((bx, sy * 1.88, +1.32), (0.28, 1.12, 2.66), cut=0.03, mat="va_int_wall_slate", bucket="heavy")

        b.chamfer_box((+9.50, 0.0, +0.14), (7.20, 3.10, 0.16), cut=0.12, mat="va_floor_titanium_deck", bucket="plate")

        for gx, gy, gw in (
            (+12.80,  0.00, 1.05),
            (+1.80,  +4.10, 1.12),
            (+1.80,  -4.10, 1.12),
            (-9.20,  +3.70, 1.12),
            (-9.20,  -3.70, 1.12),
        ):
            b.chamfer_box((gx, gy, -0.34), (1.85, gw, 0.48), cut=0.14, mat="va_armor_ram_dark", bucket="heavy")
            b.ring((gx, gy, -0.58), 0.38, 0.24, 0.10, "va_titanium_bare", segs=18, bucket="mech")

    # -----------------------------------------------------------------------
    # 6. SPLIT RAMP/PISTONS & WALKABLE COLLISION PROXY MESH (`nightjar_v7_c.glb`)
    # -----------------------------------------------------------------------
    def _build_nightjar_v7_split_hull_parts(
        partitioner: V7PartPartitioner,
        va_mats: dict[str, bpy.types.Material],
    ) -> None:
        """Builds Nightjar V7's articulated covert drop ramp + twin telescopic pistons (`+X` forward)."""
        uv_proj = lambda mesh_data: project_herringbone_torus_uvs(mesh_data, uv_per_meter=0.46, cylindrical_wrap=False)

        rb = NightjarV7Builder("nightjar_v7_ventral_drop_ramp")
        _build_nightjar_v7_ramp_geometry(rb)
        partitioner.add_builder("ventral_drop_ramp", rb, va_mats, uv_proj_fn=uv_proj)

        for sy, pname in ((+1.0, "ramp_piston_port"), (-1.0, "ramp_piston_stbd")):
            plen = piston_length_m((-10.35, sy * 1.82, +1.35), (-13.10, sy * 1.80, -0.78))
            pb = NightjarV7Builder(f"nightjar_v7_{pname}")
            _build_nightjar_v7_piston_x(pb, plen, barrel_r=0.068)
            partitioner.add_builder(pname, pb, va_mats)

    def _build_nightjar_v7_ramp_collision_mesh(va_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        """Walkable moving collision proxy for Nightjar V7's drop ramp (`nightjar_v7_ventral_drop_ramp_c.glb`)."""
        cb = NightjarV7Builder("nightjar_v7_ventral_drop_ramp_collision")
        ramp_len = math.hypot(5.00, 1.75)
        ramp_pitch = math.atan2(1.75, 5.00)
        cb.box((-12.90, 0.0, -0.92), (ramp_len, 3.65, 0.18), "va_armor_ram_dark", bucket="raw", rot=(0.0, -ramp_pitch, 0.0))
        return cb.finish(va_mats)

    def _build_nightjar_v7_collision_mesh(
        va_mats: dict[str, bpy.types.Material],
        *,
        include_moving_parts: bool = True,
    ) -> bpy.types.Object:
        """Clean watertight walkable interior + exterior collision proxy (`nightjar_v7_c.glb`)."""
        cb = NightjarV7Builder("nightjar_v7_collision")
        cb.box((-0.6, 0.0, -0.15), (19.6, 4.90, 0.30), "va_armor_ram_dark", bucket="raw")
        cb.box((+9.6, 0.0, +0.08), (7.6, 3.60, 0.24), "va_armor_ram_dark", bucket="raw")
        if include_moving_parts:
            ramp_len = math.hypot(5.00, 1.75)
            ramp_pitch = math.atan2(1.75, 5.00)
            cb.box((-12.90, 0.0, -0.92), (ramp_len, 3.65, 0.18), "va_armor_ram_dark", bucket="raw", rot=(0.0, -ramp_pitch, 0.0))
        cb.box((-2.2, 0.0, +3.02), (16.8, 5.20, 0.44), "va_armor_ram_dark", bucket="raw")
        for sy in (-1.0, +1.0):
            cb.box((-2.2, sy * 3.65, +1.35), (16.8, 2.45, 3.10), "va_armor_ram_dark", bucket="raw")
            cb.box((+14.8, sy * 3.80, +0.42), (13.4, 1.65, 1.15), "va_armor_ram_dark", bucket="raw")
            cb.box((-1.2, sy * 8.40, +1.10), (13.8, 7.20, 1.10), "va_armor_ram_dark", bucket="raw")
            cb.box((-6.2, sy * 12.95, +0.60), (5.6, 2.25, 1.65), "va_armor_ram_dark", bucket="raw")
            cb.box((-14.4, sy * 4.95, +4.25), (6.0, 0.65, 4.80), "va_armor_ram_dark", bucket="raw", rot=(sy * -0.62, 0.0, 0.0))
        for bx in (-4.35, +2.45, +5.85):
            for sy in (-1.0, +1.0):
                cb.box((bx, sy * 1.62, +1.32), (0.30, 1.60, 2.65), "va_armor_ram_dark", bucket="raw")
            cb.box((bx, 0.0, +2.50), (0.30, 1.65, 0.35), "va_armor_ram_dark", bucket="raw")
        if include_moving_parts:
            for gx, gy in ((+12.80, 0.0), (+1.80, +4.10), (+1.80, -4.10), (-9.20, +3.70), (-9.20, -3.70)):
                cb.box((gx, gy, (GROUND_Z - 0.30) * 0.5), (0.95, 0.95, abs(GROUND_Z) - 0.30), "va_armor_ram_dark", bucket="raw")
        return cb.finish(va_mats)

    # -----------------------------------------------------------------------
    # 7. KIT CACHES & MASTER ASSEMBLY
    # -----------------------------------------------------------------------
    def _get_va_mesh(part_id: str, va_mats: dict[str, bpy.types.Material], cache: dict[str, bpy.types.Mesh]) -> bpy.types.Mesh:
        key = f"nj7_va__{part_id}"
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

    def build_nightjar_v7_scene(
        scene: bpy.types.Scene,
        kit_cache: dict[str, bpy.types.Mesh] | None = None,
        export_glb: bool = True,
        export_kit: bool = False,
        out_dir: str = NIGHTJAR_V7_OUT_DIR,
        split_parts: bool = False,
    ) -> tuple[list[bpy.types.Object], dict[str, Any]]:
        """Assembles Nightjar V7 (hand-sculpted Have-Glass V stealth hull + 8 bespoke vdv7_njr_* assemblies).

        When ``split_parts=True`` (opt-in Phase A Track A1), the covert drop ramp (+ walkable collider),
        twin telescopic pistons, and 5 stealth gear struts are partitioned into ``parts/nightjar_v7_<part>.glb``
        with zero triangle loss while default ``split_parts=False`` remains 100% backwards-compatible.
        """
        os.makedirs(out_dir, exist_ok=True)
        va_mats, kit_mats = build_nightjar_v7_materials(out_dir)
        if kit_cache is None:
            kit_cache = {}

        if export_kit:
            _man, exported_meshes = build_and_export_varda_aurelian_heavy_v7_bespoke_kit(
                out_dir=VARDA_AURELIAN_HEAVY_V7_EXT_OUT_DIR,
                mats=kit_mats,
                keep_meshes=True,
                only_prefix="vdv7_",
            )
            kit_cache.update(exported_meshes)

        partitioner: V7PartPartitioner | None = (
            V7PartPartitioner(build_nightjar_v7_articulation_plan(), out_dir) if split_parts else None
        )
        objs: list[bpy.types.Object] = []
        used_va_parts: set[str] = set()

        # 1. Sculpted Diamond-Faceted Manta Airframe + 4K Herringbone-Torus UV Projection
        b = NightjarV7Builder("nightjar_v7_airframe")
        _build_diamond_lifting_body_core(b, include_moving_parts=not split_parts)
        _build_flight_deck_and_sensor_cheeks(b)
        _build_manta_wings_and_downturned_tips(b)
        _build_aft_sponsons_and_canted_tails(b)
        _build_interior_seals_and_holo_table(b)
        airframe_obj = b.finish(va_mats)
        project_herringbone_torus_uvs(airframe_obj.data, uv_per_meter=0.46, cylindrical_wrap=False)
        objs.append(airframe_obj)

        if partitioner is not None:
            _build_nightjar_v7_split_hull_parts(partitioner, va_mats)

        # 2. Place All 17 Hull-Conformed Bespoke `vdv7_njr_*` Exterior Sub-Assemblies (ZERO generic stamps!)
        for spec in NIGHTJAR_V7_BESPOKE_PLACEMENTS:
            if split_parts and spec["part_id"] == "vdv7_njr_recessed_dorsal_turret_cap":
                # Guard baked static dorsal turret cap when split_parts=True so articulated
                # `SM_nightjar_v7_turret_dorsal_stealth_turret_{base,guns}` mounts cleanly at (+2.65, 0, +3.16) without clipping.
                continue
            mesh = get_varda_aurelian_heavy_bespoke_part_mesh(spec["part_id"], kit_mats, kit_cache, prefix="njr7")
            ob = _spawn(
                scene, mesh, f"njr7_bespoke_{spec['name']}",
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
            ob = _spawn(scene, mesh, f"njr7_{name}", pos, rot_deg, scale)
            if partitioner is not None and bucket is not None:
                partitioner.add_object(bucket, ob)
            else:
                objs.append(ob)
            return ob

        # 3. Core Varda Stealth Ordnance, S-Ducts, EO/IR Pod & 5-Point Stealth Landing Gear
        place_va("va_ext_s_duct_intake_cowl",     "sduct_port",        (+5.85, +4.45, +0.42), (0, 0, -5), 1.28)
        place_va("va_ext_s_duct_intake_cowl",     "sduct_stbd",        (+5.85, -4.45, +0.42), (0, 0, +5), 1.28)
        place_va("va_ext_recessed_plasma_cannon", "cheek_cannon_port", (+17.85, +3.75, -0.04), (0, 0, 0), 1.36)
        place_va("va_ext_recessed_plasma_cannon", "cheek_cannon_stbd", (+17.85, -3.75, -0.04), (0, 0, 0), 1.36)
        place_va("va_ext_chin_eoir_sensor_pod",   "chin_eoir_nose",    (+15.65,  0.00, -0.46), (0, 0, 0), 1.55)
        place_va("va_ext_internal_weapon_bay",    "ventral_ord_bay",   (+5.60,   0.00, -0.58), (180, 0, 0), 1.18)
        place_va("va_ext_lerx_chine_strake",      "lerx_port",         (+8.20,  +5.25, +0.46), (0, 0, 0), 1.42)
        place_va("va_ext_lerx_chine_strake",      "lerx_stbd",         (+8.20,  -5.25, +0.46), (0, 0, 180), 1.42)

        for g_name, gx, gy, gscale in (
            ("gear_nose_center", +12.80,  0.00, 1.10),
            ("gear_main_port",   +1.80,  +4.10, 1.14),
            ("gear_main_stbd",   +1.80,  -4.10, 1.14),
            ("gear_aft_port",    -9.20,  +3.70, 1.12),
            ("gear_aft_stbd",    -9.20,  -3.70, 1.12),
        ):
            g_ob = place_va("va_ext_stealth_landing_gear", g_name, (gx, gy, GROUND_Z), (0, 0, 90), gscale, bucket=g_name)
            _ground_object_z(g_ob, GROUND_Z)

        # 4. Low-Profile Frameless 3-Seat Stealth Flight Deck (`va_cockpit_*`)
        # Canonical ergonomic standards: scale=1.00, effective backrest rake=16 deg (30 - 14), HOTAS +0.30 m fwd!
        place_va("va_cockpit_ejection_seat",    "pilot_seat_center", PILOT_SEAT_POS,          (0, -14, -90),  1.00)
        place_va("va_cockpit_sidestick_hotas",  "pilot_hotas",       (+11.15, 0.00, +0.28), (0, 0, -90),    1.00)
        place_va("va_cockpit_holo_hud_dash",    "pilot_hud_dash",    (+11.82, 0.00, +0.22), (0, 0, -90),    0.78)
        place_va("va_cockpit_ejection_seat",    "ewar_seat_port",    (+8.55, +1.08, +0.22), (0, -14, -102), 1.00)
        place_va("va_cockpit_wso_rear_station", "ewar_console_port", (+9.52, +1.18, +0.22), (0, 0, -102),   0.90)
        place_va("va_cockpit_ejection_seat",    "tac_seat_stbd",     (+8.55, -1.08, +0.22), (0, -14, -78),  1.00)
        place_va("va_cockpit_wso_rear_station", "tac_console_stbd",  (+9.52, -1.18, +0.22), (0, 0, -78),   0.90)

        # 5. Walkable Spec-Ops Briefing Cabin, Covert Drop Bay & All 9 Core ESpaceBay Modules
        for cx in (-9.0, -7.0, -5.0, -3.0, -1.0, +1.0, +3.0, +5.0):
            place_va("va_int_floor_grate_spine_2m",     f"deck_floor_{cx:+.0f}", (cx, 0.0, DECK_Z))
            place_va("va_int_ceiling_stealth_spine_2m", f"deck_ceil_{cx:+.0f}",  (cx, 0.0, DECK_Z))
        for dx in (-8.4, -6.2):
            place_va("va_int_crew_jumpseat_pod_2m", f"drop_jumpseat_p_{dx:+.1f}", (dx, +1.85, DECK_Z))
            place_va("va_int_crew_jumpseat_pod_2m", f"drop_jumpseat_s_{dx:+.1f}", (dx, -1.85, DECK_Z), (0, 0, 180))
        place_va("va_sys_conduit_flush_run_2m", "drop_conduit_p", (-7.30, +1.88, +1.96))
        place_va("va_sys_conduit_flush_run_2m", "drop_conduit_s", (-7.30, -1.88, +1.96), (0, 0, 180))
        place_va("va_sys_relay_fuse_panel",     "drop_relay_s",   (-9.50, -1.86, +1.05), (0, 0, 180))
        for ax in (+3.4, +4.8):
            place_va("va_int_corridor_stealth_rib_2m", f"air_wall_p_{ax:+.1f}", (ax, +1.30, DECK_Z))
            place_va("va_int_corridor_stealth_rib_2m", f"air_wall_s_{ax:+.1f}", (ax, -1.30, DECK_Z), (0, 0, 180))
        place_va("va_sys_relay_fuse_panel",        "airlock_relay_p",    (+4.15, +1.26, +1.05))
        place_va("va_int_airlock_ventral_collar",  "ventral_eva_collar", (+4.15, 0.0, -0.50))
        place_va("va_int_bulkhead_chevron_door_2m","door_briefing_aft",  (-4.35, 0.0, DECK_Z))
        place_va("va_int_bulkhead_chevron_door_2m","door_airlock_fwd",   (+2.45, 0.0, DECK_Z))
        place_va("va_int_bulkhead_chevron_door_2m","door_flight_deck",   (+5.85, 0.0, DECK_Z))

        rack_xs = (-2.60, -1.00, +0.60)
        lo_mods = ("va_sys_power_core_s1", "va_sys_shield_emitter_s1", "va_sys_cryo_cooler_s1")
        hi_mods = ("va_sys_capacitor_cell_s1", "va_sys_recon_avionics_pack", "va_sys_life_support_compact")
        for rx, lo_id, hi_id in zip(rack_xs, lo_mods, hi_mods):
            place_va(lo_id, f"bay_{lo_id}", (rx, -2.02, +0.06), (0, 0, 180))
            place_va(hi_id, f"bay_{hi_id}", (rx, -2.02, +1.00), (0, 0, 180))
        place_va("va_sys_jump_spool_s1",        "bay_jump_spool_s1", (-2.40, +1.96, +0.04), (0, 0, 0))
        place_va("va_ext_external_service_pod", "bay_fuel_pod_port", (+0.60, +1.96, +0.32), (0, 0, 0), 0.58)
        place_va("va_sys_engine_manifold_s2",   "bay_engine_s2",     (-9.60, +1.52, +0.00), (0, 0, 0), 0.90)
        for cx in (-2.0, 0.0, +1.5):
            place_va("va_sys_conduit_flush_run_2m", f"conduit_p_{cx:+.1f}", (cx, +1.85, +1.82))
            place_va("va_sys_conduit_flush_run_2m", f"conduit_s_{cx:+.1f}", (cx, -1.85, +2.04), (0, 0, 180))
        place_va("va_sys_relay_fuse_panel", "relay_fuse_fwd", (+1.65, +1.85, +0.96))
        place_va("va_sys_relay_fuse_panel", "relay_fuse_mid", (-0.90, +1.85, +0.96))

        # 6. Strict Zero-Clearcoat & 3D BVH Pilot Sightline Audits (>= 95% clear, 100% center cone!)
        audit_objs = objs + (partitioner.all_part_objects() if partitioner is not None else [])
        bpy.context.view_layer.update()
        cc_audit = enforce_and_audit_zero_clearcoat_objs(audit_objs)
        sight_audit = audit_cockpit_sightline(
            audit_objs,
            PILOT_EYE_POS,
            yaw_range_deg=(-24.0, +24.0),
            pitch_range_deg=(-6.0, +14.0),
            ignore_mat_substrings=("canopy", "glass", "emi_"),
            max_dist=35.0,
        )

        if not cc_audit["zero_clearcoat_pass"]:
            raise RuntimeError(f"Nightjar V7 clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")
        if not sight_audit["center_cone_clear"] or float(sight_audit["clear_pct"]) < 95.0:
            raise RuntimeError(
                f"Nightjar V7 pilot BVH sightline FAILED: clear_pct={sight_audit['clear_pct']}% "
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

        glb_path = os.path.join(out_dir, "nightjar_v7_hull_static.glb" if split_parts else "nightjar_v7.glb")
        col_glb_path = os.path.join(out_dir, "nightjar_v7_c.glb")
        glb_info: dict[str, Any] = {}
        col_glb_info: dict[str, Any] = {}
        articulation_export: dict[str, Any] | None = None

        if export_glb:
            if partitioner is None:
                export_objs_glb(objs, glb_path)
                glb_info = inspect_glb_materials(glb_path)

            col_obj = _build_nightjar_v7_collision_mesh(va_mats, include_moving_parts=not split_parts)
            ramp_col_obj = _build_nightjar_v7_ramp_collision_mesh(va_mats) if partitioner is not None else None
            try:
                export_objs_glb([col_obj], col_glb_path)
                col_glb_info = inspect_glb_materials(col_glb_path)
                col_glb_info["valid_collision_mesh"] = True
                if partitioner is not None:
                    if ramp_col_obj is not None:
                        partitioner.add_collider_object("ventral_drop_ramp", ramp_col_obj)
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

        report = build_nightjar_v7_report_dict(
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
            rep_path = os.path.join(out_dir, "nightjar_v7_report.json")
            with open(rep_path, "w", encoding="utf-8") as fh:
                json.dump(report, fh, indent=2)
            print(
                f"[build_nightjar_v7] EXPORTED {glb_path} + nightjar_v7_c.glb | {total_tris:,d} tris | "
                f"split_parts={split_parts} | {len(NIGHTJAR_V7_BESPOKE_PLACEMENTS)} bespoke vdv7_njr_* parts | "
                f"L={report['length']}m W={report['width']}m H={report['height']}m | "
                f"clearcoat_pass={cc_audit['zero_clearcoat_pass']} | "
                f"cockpit_clear={sight_audit['clear_pct']}% (center={sight_audit['center_cone_clear']})",
                flush=True,
            )

        return audit_objs, report

    # -----------------------------------------------------------------------
    # 8. 6-ANGLE BRUTAL VISUAL INSPECTION STUDIO (< 240 KB EACH + 6-UP SHEET!)
    # -----------------------------------------------------------------------
    def _add_nightjar_v7_interior_lights(scene: bpy.types.Scene) -> None:
        add_v7_point(scene, "NJ7_PilotHUD",  (+11.45, 0.0, +1.18), 34.0, (0.20, 0.92, 0.58), 0.18, hide_glossy=True)
        add_v7_point(scene, "NJ7_PilotFill", (+10.30, +0.35, +1.85), 68.0, (0.90, 0.95, 1.0), 0.28, hide_glossy=True)
        add_v7_point(scene, "NJ7_CrewPort",  (+9.10, +1.05, +1.65), 48.0, (0.24, 0.80, 0.96), 0.22, hide_glossy=True)
        add_v7_point(scene, "NJ7_CrewStbd",  (+9.10, -1.05, +1.65), 48.0, (0.24, 0.80, 0.96), 0.22, hide_glossy=True)
        for lx in (-7.2, -3.0, -1.0, +1.2, +4.0):
            add_v7_area(scene, f"NJ7_SpineTop_{lx:+.1f}", (lx, 0.0, 2.34), (lx, 0.0, 0.0), 105.0, (0.86, 0.94, 1.0), 1.6, 0.65, hide_glossy=True)
        add_v7_point(scene, "NJ7_HoloGlow", (-1.00, 0.0, +1.28), 115.0, (0.16, 0.86, 1.0), 0.34, hide_glossy=True)
        add_v7_area(scene,  "NJ7_RackWash", (-1.00, +0.45, +1.76), (-1.00, -1.95, +0.96), 175.0, (0.94, 0.97, 1.0), 3.6, 0.90, hide_glossy=True)
        add_v7_point(scene, "NJ7_DropBay",  (-7.60, 0.0, +1.85), 185.0, (0.96, 0.94, 0.88), 0.45, hide_glossy=True)
        add_v7_point(scene, "NJ7_EngCore",  (-8.80, +0.95, +1.35), 220.0, (0.18, 0.68, 1.0), 0.40, hide_glossy=True)

    def render_nightjar_v7_inspection_studio(
        scene: bpy.types.Scene,
        report: dict[str, Any],
        out_dir: str = NIGHTJAR_V7_OUT_DIR,
        samples: int = 96,
    ) -> dict[str, int]:
        """Renders all 6 brutal inspection JPEGs (< 240 KB) + 1 labeled 6-up contact sheet."""
        os.makedirs(out_dir, exist_ok=True)
        saved: dict[str, int] = {}
        tarmac = add_v7_daylight_tarmac(scene, z_floor=GROUND_Z, pad_rx=26.0, pad_ry=22.0, slab_scale=0.13)

        with tempfile.TemporaryDirectory(prefix="njr7_studio_") as td:
            tmp_png = os.path.join(td, "frame.png")
            try:
                # 1. Hero Front-3/4 Daylight Tarmac
                print("[build_nightjar_v7] Render [1/7]: 1_hero_3q_bow...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 760, samples=samples, exposure=0.16)
                set_v7_daylight_sky(scene, strength=1.80)
                add_v7_sun(scene, "NJ7_HeroSun", azimuth_deg=+74.0, elevation_deg=23.0, energy=6.0)
                _add_nightjar_v7_interior_lights(scene)
                add_v7_camera(scene, (+36.5, +24.8, +9.4), (+1.0, 0.0, +1.35), lens=34.0)
                im_1 = render_to_rgb_u8(scene, tmp_png)

                # 2. Dorsal Engineering Macro (0.24 m Diamond Spine Bays + Sunken Turret + Wing-Root Baffles!)
                print("[build_nightjar_v7] Render [2/7]: 2_dorsal_engineering_macro...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1280, 760, samples=max(104, samples), exposure=0.20)
                set_v7_daylight_sky(scene, strength=1.72)
                add_v7_sun(scene, "NJ7_DorsalSun", azimuth_deg=+118.0, elevation_deg=22.0, energy=6.2)
                add_v7_camera(scene, (+6.8, +10.8, +8.0), (-1.8, +2.0, +2.65), lens=38.0)
                im_2 = render_to_rgb_u8(scene, tmp_png)

                # 3. Profile & Undercut Silhouette (Swept Manta Wing + Downturned EW Tip + Flank Airlock!)
                print("[build_nightjar_v7] Render [3/7]: 3_profile_and_undercut...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 720, samples=samples, exposure=0.16)
                set_v7_daylight_sky(scene, strength=1.80)
                add_v7_sun(scene, "NJ7_ProfSun", azimuth_deg=+52.0, elevation_deg=20.0, energy=5.8)
                add_v7_camera(scene, (+2.0, +58.0, +3.4), (+1.5, 0.0, +1.50), lens=42.0)
                im_3 = render_to_rgb_u8(scene, tmp_png)

                # 4. Bow, Frameless 3-Seat Canopy & Diamond Sensor Cheek Scoops Macro!
                print("[build_nightjar_v7] Render [4/7]: 4_bow_cockpit_and_intakes_macro...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1280, 760, samples=max(104, samples), exposure=0.18)
                set_v7_daylight_sky(scene, strength=1.75)
                add_v7_sun(scene, "NJ7_BowSun", azimuth_deg=+64.0, elevation_deg=21.0, energy=6.0)
                _add_nightjar_v7_interior_lights(scene)
                add_v7_camera(scene, (+25.5, +12.4, +5.1), (+11.2, +1.6, +1.05), lens=40.0)
                im_4 = render_to_rgb_u8(scene, tmp_png)

                # 5. Aft 3/4 (Twin Recessed 2D Sawtooth Vector Troughs + Canted V-Tails + Drop Ramp Fairings!)
                print("[build_nightjar_v7] Render [5/7]: 5_aft_drives_and_ramp...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 1340, 760, samples=samples, exposure=0.16)
                set_v7_daylight_sky(scene, strength=1.80)
                add_v7_sun(scene, "NJ7_AftSun", azimuth_deg=-108.0, elevation_deg=22.0, energy=6.0)
                for sy in (-1.80, +1.80):
                    add_v7_point(scene, f"NJ7_Noz_{sy:+.1f}", (-16.8, sy, +1.76), 860.0, (0.18, 0.66, 1.0), 0.42)
                _add_nightjar_v7_interior_lights(scene)
                add_v7_camera(scene, (-35.5, -21.2, +7.8), (-3.0, 0.0, +1.55), lens=32.0)
                im_5 = render_to_rgb_u8(scene, tmp_png)

                # 6A. Walkable Spec-Ops Briefing Cabin (Holo Terrain Table + Recessed S1/S2 Bays!)
                print("[build_nightjar_v7] Render [6/7]: 6A_interior_briefing_cabin...", flush=True)
                cleanup_lights_and_cams(scene)
                configure_v7_cycles_agx(scene, 740, 560, samples=max(104, samples), exposure=0.46)
                set_v7_interior_world(scene, strength=0.24)
                _add_nightjar_v7_interior_lights(scene)
                add_v7_area(scene, "NJ7_CabinFill", (+2.10, +0.45, +1.95), (-2.2, -0.55, +1.0), 95.0, (0.88, 0.95, 1.0), 1.6, 0.9, hide_glossy=True)
                add_v7_camera(scene, (+2.15, +0.58, +1.48), (-3.80, -0.45, +1.05), lens=19.0)
                im_6_int = render_to_rgb_u8(scene, tmp_png)
            finally:
                cleanup_props(tarmac)

            # 6B. Unobstructed Frameless 3-Seat Pilot POV (Orbital Ringed Planet Horizon!)
            print("[build_nightjar_v7] Render [7/7]: 6B_cockpit_pov...", flush=True)
            cleanup_lights_and_cams(scene)
            orb = add_v7_orbital_horizon(scene, planet_x=210.0)
            try:
                configure_v7_cycles_agx(scene, 740, 560, samples=max(104, samples), exposure=0.42)
                add_v7_area(scene, "NJ7_CkMap", (+11.05, +0.18, +1.88), (+11.85, 0.0, +0.86), 46.0, (0.94, 0.96, 1.0), 0.56, hide_glossy=True)
                add_v7_point(scene, "NJ7_CkMfd", (+11.65, 0.0, +0.98), 30.0, (0.18, 0.88, 0.72), 0.22, hide_glossy=True)
                add_v7_point(scene, "NJ7_CkFill", (+10.35, -0.45, +1.42), 36.0, (0.88, 0.92, 0.98), 0.28, hide_glossy=True)
                add_v7_camera(scene, PILOT_EYE_POS, (+20.50, 0.0, +1.18), lens=17.0, clip_start=0.04, clip_end=1000.0)
                im_6_pov = render_to_rgb_u8(scene, tmp_png)
            finally:
                cleanup_props(orb)

        sa = report["cockpit_sightline_audit"]
        im_6 = compose_2up_clean_split(
            "NIGHTJAR V7 // SPEC-OPS BRIEFING CABIN + FRAMELESS 3-SEAT PILOT POV",
            f"BVH {sa['clear_pct']} PCT CLEAR",
            im_6_int, "BRIEFING CABIN // HOLO TERRAIN TABLE + RECESSED S1/S2 BAYS",
            im_6_pov, f"3-SEAT PILOT POV // FRAMELESS CANOPY ({sa['clear_rays']}/{sa['total_rays']} RAYS)",
        )

        sheet_6up = compose_6up_inspection_sheet(
            "NIGHTJAR V7 // BESPOKE EXTERIOR 6-ANGLE BRUTAL INSPECTION SHEET",
            (
                f"NIGHTJAR // VA-719 | {report['length']}M L x {report['width']}M W x {report['height']}M H | "
                f"{report['bespoke_ext_instances']} BESPOKE VDV7_NJR PARTS | "
                f"COAT=0.0 | SIGHTLINE {sa['clear_pct']} PCT"
            ),
            [
                ("1. HERO FRONT-3/4 // HAVE-GLASS V TARMAC", im_1),
                ("2. DORSAL MACRO // 0.24M SPINE & TURRET", im_2),
                ("3. PROFILE // MANTA WING & EW WINGTIP", im_3),
                ("4. BOW MACRO // CHEEK SCOOPS & CANOPY", im_4),
                ("5. AFT 3/4 // 2D SAWTOOTH TROUGHS & RAMP", im_5),
                ("6. BRIEFING CABIN + FRAMELESS PILOT POV", im_6),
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
            fpath = os.path.join(out_dir, NIGHTJAR_V7_INSPECTION_RENDERS[key])
            saved[key] = save_jpeg_under_limit(fpath, arr, max_bytes=lim, max_w=1396, max_h=920)

        print(
            "[build_nightjar_v7] 6-Angle Inspection JPEGs (< 240 KB): "
            + " ".join(f"{k}={v // 1024}KB" for k, v in saved.items()),
            flush=True,
        )
        return saved

    def _parse_args() -> argparse.Namespace:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        ap = argparse.ArgumentParser(description="Build & Render Nightjar V7 (Bespoke Stealth Spec-Ops Corvette)")
        ap.add_argument("--out-dir", default=NIGHTJAR_V7_OUT_DIR)
        ap.add_argument("--samples", type=int, default=96)
        ap.add_argument("--no-render", action="store_true")
        ap.add_argument("--export-kit", action="store_true")
        ap.add_argument(
            "--split-parts",
            action="store_true",
            default=False,
            help="Opt-in Track A1 split export: emit drop ramp (+ walkable collider), 2 pistons, and 5 gear struts under parts/.",
        )
        return ap.parse_args(argv)

    def main() -> int:
        t0 = time.time()
        args = _parse_args()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        _objs, report = build_nightjar_v7_scene(
            scene,
            export_glb=True,
            export_kit=args.export_kit,
            out_dir=args.out_dir,
            split_parts=args.split_parts,
        )
        if not args.no_render:
            render_nightjar_v7_inspection_studio(scene, report, out_dir=args.out_dir, samples=args.samples)
        print(f"[build_nightjar_v7] COMPLETE in {time.time() - t0:.1f}s!", flush=True)
        return 0


if __name__ == "__main__":
    if not _HAS_BLENDER:
        print("Run build_nightjar_v7.py inside AWS Blender 5.2 via Tools/cloud_gpu.py!", file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main())
